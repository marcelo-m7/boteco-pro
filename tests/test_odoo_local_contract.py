import io
import json
import ssl
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from scripts.odoo_local_contract import (
    Client, ContractError, DATABASE, LOGIN, NoRedirect, POS_FIELDS,
    PRODUCT_FIELDS, Rejected, load_fixture, local_origin, run_contract,
)


FIXTURE = {
    "company_id": 1, "foreign_company_id": 2,
    "pos_id": 11, "foreign_pos_id": 12, "category_id": 21,
    "floor_id": 31, "foreign_floor_id": 32,
    "table_id": 41, "foreign_table_id": 42,
    "product_ids": [51, 52, 53], "foreign_product_id": 54,
}


class FixtureClient:
    """Deterministic fake; the real Odoo acceptance is explicitly separate."""
    def __init__(self):
        self.calls = []
        self.leak = False
        self.bad_auth = False
        self.bad_price = False
        self.duplicate_page = False
        self.bad_context = False
        self.wrong_user = False

    def version(self):
        return {"version": "19.0"}

    def call(self, model, method, payload=None, auth="valid"):
        payload = payload or {}
        self.calls.append((model, method, payload, auth))
        if auth != "valid":
            if self.bad_auth:
                return {"uid": 99}
            raise Rejected(401)
        if method == "context_get":
            return {"uid": 99}
        if model == "res.users":
            return [{"id": 99, "name": "Fixture", "login": "wrong" if self.wrong_user else LOGIN,
                     "company_id": [1, "A"], "company_ids": [1, 2] if self.bad_context else [1],
                     "lang": "en_US", "tz": False}]
        if method == "search_count":
            return 3
        fields = payload["fields"]
        if fields == ["id"]:
            if self.leak and model == "restaurant.table":
                return [{"id": 42}]
            if payload["context"]["allowed_company_ids"] == [2]:
                raise Rejected(403)
            return []
        if model == "res.company":
            return [{"id": 1, "name": "A", "currency_id": [1, "EUR"], "country_id": False}]
        if model == "pos.config":
            row = dict.fromkeys(POS_FIELDS, False)
            row.update(id=11, name="Test POS", company_id=[1, "A"], active=True,
                       module_pos_restaurant=True, limit_categories=True,
                       iface_available_categ_ids=[21])
            return [row]
        if model == "pos.category":
            return [{"id": 21, "name": "Category", "parent_id": False}]
        if model == "product.product":
            offset = payload["offset"]
            ids = [51, 52, 53][offset:offset + payload["limit"]]
            if self.duplicate_page and offset:
                ids = [51]
            result = []
            for item in ids:
                product = dict.fromkeys(PRODUCT_FIELDS, False)
                product.update(id=item, display_name="Product", lst_price="bad" if self.bad_price else 2.5,
                               pos_categ_ids=[21])
                result.append(product)
            return result
        if model == "restaurant.floor":
            return [{"id": 31, "name": "Floor", "pos_config_ids": [11]}]
        if model == "restaurant.table":
            return [{"id": 41, "table_number": 1, "seats": 4, "floor_id": [31, "Floor"], "active": True}]
        raise AssertionError("Unexpected call")


class ContractTests(unittest.TestCase):
    def test_vertical_and_negative_checks(self):
        client = FixtureClient()
        self.assertEqual(run_contract(client, FIXTURE), {
            "products": 3, "categories": 1, "floors": 1, "tables": 1,
            "foreign_read_checks": 10,
        })
        self.assertEqual([p["offset"] for model, _, p, _ in client.calls
                          if model == "product.product" and "offset" in p], [0, 2])
        self.assertEqual([auth for _, _, _, auth in client.calls[:2]], ["missing", "invalid"])

    def test_fails_closed_for_auth_schema_pagination_identity_and_isolation(self):
        for flag in ("leak", "bad_auth", "bad_price", "duplicate_page", "bad_context", "wrong_user"):
            with self.subTest(flag=flag):
                client = FixtureClient()
                setattr(client, flag, True)
                with self.assertRaises(ContractError):
                    run_contract(client, FIXTURE)

    def test_fixture_requires_two_distinct_companies_and_products(self):
        for change in ({"foreign_company_id": 1}, {"product_ids": [51, 51]},
                       {"foreign_product_id": 51}, {"pos_id": True}, {"extra": "secret"}):
            with self.subTest(change=change), self.assertRaises(ContractError):
                load_fixture({**FIXTURE, **change})

    def test_origin_requires_https_loopback_and_explicit_port(self):
        for valid in ("https://localhost:8443", "https://127.0.0.1:8443/", "https://[::1]:8443"):
            self.assertTrue(local_origin(valid).startswith("https://"))
        for invalid in ("http://localhost:8443", "https://localhost", "https://example.com:8443",
                        "https://key@localhost:8443", "https://localhost:8443/path",
                        "https://localhost:8443?token=x", "https://localhost:99999",
                        "https://localhost:8443#x", "https://localhost.evil:8443"):
            with self.subTest(invalid=invalid), self.assertRaises(ContractError):
                local_origin(invalid)

    def test_transport_uses_tls_database_header_and_never_redirects_or_writes(self):
        with patch("scripts.odoo_local_contract.build_opener") as build:
            client = Client("https://localhost:8443", "synthetic-key")
            handlers = build.call_args.args
            self.assertEqual(handlers[0].proxies, {})
            self.assertIsInstance(handlers[1], NoRedirect)
            self.assertIsNone(handlers[1].redirect_request(None, None, 302, "", {}, "https://elsewhere"))
            self.assertTrue(handlers[2]._context.check_hostname)
            self.assertEqual(handlers[2]._context.verify_mode, ssl.CERT_REQUIRED)
            response = build.return_value.open.return_value.__enter__.return_value
            response.read.return_value = b'{"uid":99}'
            client.call("res.users", "context_get")
            request = build.return_value.open.call_args.args[0]
            self.assertEqual(request.get_header("Authorization"), "bearer synthetic-key")
            self.assertEqual(request.get_header("X-odoo-database"), DATABASE)
            self.assertEqual(json.loads(request.data), {})
            self.assertEqual(request.get_method(), "POST")
            client.call("res.users", "context_get", auth="missing")
            self.assertIsNone(build.return_value.open.call_args.args[0].get_header("Authorization"))
            with self.assertRaises(ContractError):
                client.call("pos.order", "create")
            self.assertEqual(build.return_value.open.call_count, 2)

    def test_http_failure_does_not_expose_server_body(self):
        with patch("scripts.odoo_local_contract.build_opener") as build:
            client = Client("https://localhost:8443", "synthetic-key")
            build.return_value.open.side_effect = HTTPError(
                "https://localhost:8443", 403, "secret error", {}, io.BytesIO(b"secret body")
            )
            with self.assertRaises(Rejected) as caught:
                client.call("res.users", "context_get")
            self.assertNotIn("secret", str(caught.exception))
            self.assertEqual(caught.exception.status, 403)


if __name__ == "__main__":
    unittest.main()
