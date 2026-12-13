"""Read-only acceptance probe for the disposable Boteco Pro Odoo 20 fixture."""

import argparse
import json
import math
import os
from pathlib import Path
import ssl
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import (
    HTTPRedirectHandler, HTTPSHandler, ProxyHandler, Request, build_opener,
)


DATABASE = "boteco_contract_test"
LOGIN = "boteco.contract"
ALLOWED_CALLS = {
    ("res.users", "context_get"),
    ("res.users", "search_read"),
    ("res.company", "search_read"),
    ("pos.config", "search_read"),
    ("pos.category", "search_read"),
    ("product.product", "search_read"),
    ("product.product", "search_count"),
    ("restaurant.floor", "search_read"),
    ("restaurant.table", "search_read"),
}
POS_FIELDS = [
    "id", "name", "company_id", "active", "limit_categories",
    "iface_available_categ_ids", "module_pos_restaurant",
    "current_session_state", "currency_id", "pricelist_id",
    "available_pricelist_ids", "use_pricelist", "payment_method_ids",
    "current_session_id",
]
PRODUCT_FIELDS = [
    "id", "display_name", "lst_price", "product_tmpl_id", "default_code",
    "barcode", "uom_id", "currency_id", "pos_categ_ids", "write_date",
]
FIXTURE_IDS = (
    "company_id", "foreign_company_id", "pos_id", "foreign_pos_id",
    "category_id", "floor_id", "foreign_floor_id", "table_id",
    "foreign_table_id", "foreign_product_id",
)


class ContractError(RuntimeError):
    """A safe diagnostic: never includes credentials or server response bodies."""


class Rejected(ContractError):
    def __init__(self, status):
        super().__init__(f"Unexpected HTTP status {status}")
        self.status = status


def require(condition, label):
    if not condition:
        raise ContractError(label)


def positive_id(value):
    return type(value) is int and value > 0


def load_fixture(data):
    require(isinstance(data, dict), "Fixture must be a JSON object")
    require(set(data) == set(FIXTURE_IDS) | {"product_ids"}, "Invalid fixture keys")
    require(all(positive_id(data[key]) for key in FIXTURE_IDS), "Invalid fixture IDs")
    products = data["product_ids"]
    require(isinstance(products, list) and 2 <= len(products) <= 20,
            "Fixture must declare 2–20 local products")
    require(all(positive_id(item) for item in products)
            and len(set(products)) == len(products), "Invalid product IDs")
    for primary, foreign in (("company_id", "foreign_company_id"),
                             ("pos_id", "foreign_pos_id"),
                             ("floor_id", "foreign_floor_id"),
                             ("table_id", "foreign_table_id")):
        require(data[primary] != data[foreign], "Fixture isolation IDs must differ")
    require(data["foreign_product_id"] not in products, "Foreign product overlaps fixture")
    return data


def local_origin(value):
    """Only direct HTTPS loopback origins; no remote hosts, credentials or paths."""
    try:
        parsed = urlsplit(value)
        require(parsed.scheme == "https"
                and parsed.hostname in {"localhost", "127.0.0.1", "::1"}
                and not parsed.username and not parsed.password
                and "@" not in parsed.netloc
                and parsed.path in {"", "/"} and not parsed.query
                and not parsed.fragment and parsed.port in range(1, 65536),
                "Use an explicit HTTPS loopback origin with port")
        require(value == f"https://{parsed.netloc}" or
                value == f"https://{parsed.netloc}/", "Invalid origin")
        return f"https://{parsed.netloc}"
    except ValueError:
        raise ContractError("Invalid local origin") from None


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Client:
    def __init__(self, origin, api_key, ca_file=None):
        self.origin = local_origin(origin)
        require(isinstance(api_key, str) and api_key.strip()
                and all(33 <= ord(char) <= 126 for char in api_key),
                "Set a dedicated BOTECOPRO_TEST_API_KEY")
        self._api_key = api_key
        # Default verification remains enabled (including hostname). No proxies or redirects.
        context = ssl.create_default_context(cafile=ca_file)
        self.opener = build_opener(ProxyHandler({}), NoRedirect(),
                                   HTTPSHandler(context=context))

    def _request(self, path, payload=None, auth="valid"):
        headers = {"Accept": "application/json", "User-Agent": "BotecoPro local contract"}
        if payload is not None:
            headers.update({"Content-Type": "application/json; charset=utf-8",
                            "X-Odoo-Database": DATABASE})
            if auth == "valid":
                headers["Authorization"] = "bearer " + self._api_key
            elif auth == "invalid":
                headers["Authorization"] = "bearer invalid-contract-test-key"
        request = Request(self.origin + path, headers=headers,
                          data=None if payload is None else json.dumps(payload).encode(),
                          method="GET" if payload is None else "POST")
        try:
            with self.opener.open(request, timeout=15) as response:
                body = response.read(2_000_001)
                require(len(body) <= 2_000_000, "Response exceeded contract size limit")
                return json.loads(body)
        except HTTPError as error:
            error.close()
            raise Rejected(error.code) from None
        except (URLError, OSError, ValueError):
            raise ContractError("Local HTTPS or JSON request failed") from None

    def version(self):
        return self._request("/web/version")

    def call(self, model, method, payload=None, auth="valid"):
        require((model, method) in ALLOWED_CALLS, "Method is outside read-only allowlist")
        require(auth in {"valid", "invalid", "missing"}, "Unsupported authentication mode")
        return self._request(f"/json/2/{model}/{method}", payload or {}, auth)


def rows(value, fields):
    require(isinstance(value, list) and all(isinstance(row, dict)
            and set(fields).issubset(row) and positive_id(row.get("id"))
            for row in value), "Invalid search_read response")
    require(len({row["id"] for row in value}) == len(value), "Duplicate response IDs")
    return value


def relation(value):
    return value[0] if isinstance(value, list) and len(value) == 2 and positive_id(value[0]) else None


def denied(call, allow_empty=False):
    try:
        result = call()
    except Rejected as error:
        require(error.status in {401, 403}, "Expected authorization rejection")
        return
    require(allow_empty and result == [], "Authorization or isolation check failed")


def run_contract(client, fixture):
    f = load_fixture(fixture)
    version = client.version()
    require(isinstance(version, dict) and str(version.get("version", "")).startswith("20."),
            "Expected Odoo 20 web/version")
    for auth in ("missing", "invalid"):
        denied(lambda: client.call("res.users", "context_get", auth=auth))
    identity = client.call("res.users", "context_get")
    require(isinstance(identity, dict) and positive_id(identity.get("uid")), "Missing user identity")
    user_fields = ["id", "name", "login", "company_id", "company_ids", "lang", "tz"]
    users = rows(client.call("res.users", "search_read", {
        "domain": [["id", "=", identity["uid"]]], "fields": user_fields, "limit": 1,
    }), user_fields)
    require(len(users) == 1 and users[0]["id"] == identity["uid"]
            and users[0]["login"] == LOGIN
            and relation(users[0]["company_id"]) == f["company_id"]
            and users[0]["company_ids"] == [f["company_id"]], "Unexpected fixture identity or company scope")

    ctx = {"allowed_company_ids": [f["company_id"]]}

    def read(model, domain, fields, limit=100, **kwargs):
        return rows(client.call(model, "search_read", {
            "domain": domain, "fields": fields, "context": ctx, "limit": limit, **kwargs,
        }), fields)

    companies = read("res.company", [["id", "=", f["company_id"]]],
                     ["id", "name", "currency_id", "country_id"])
    require([row["id"] for row in companies] == [f["company_id"]], "Company not readable")
    configs = read("pos.config", [["active", "=", True], ["company_id", "=", f["company_id"]]], POS_FIELDS)
    require([row["id"] for row in configs] == [f["pos_id"]], "Expected exactly one fixture POS")
    pos = configs[0]
    require(relation(pos["company_id"]) == f["company_id"] and pos["active"] is True
            and pos["module_pos_restaurant"] is True and pos["limit_categories"] is True
            and pos["iface_available_categ_ids"] == [f["category_id"]], "Unexpected POS configuration")
    categories = read("pos.category", [["id", "in", pos["iface_available_categ_ids"]]],
                      ["id", "name", "parent_id"], order="sequence,id")
    require([row["id"] for row in categories] == [f["category_id"]], "Category not readable")

    domain = [["active", "=", True], ["product_tmpl_id.available_in_pos", "=", True],
              ["product_tmpl_id.pos_categ_ids", "in", pos["iface_available_categ_ids"]]]
    count = client.call("product.product", "search_count", {"domain": domain, "context": ctx})
    require(type(count) is int and count == len(f["product_ids"]), "Catalog count mismatch")
    products = []
    for offset in range(0, count, 2):
        products.extend(read("product.product", domain, PRODUCT_FIELDS, limit=2,
                             offset=offset, order="id"))
    require([row["id"] for row in products] == sorted(f["product_ids"]),
            "Catalog pagination, identity or scope mismatch")
    for product in products:
        price = product["lst_price"]
        require(type(price) in {int, float} and math.isfinite(price)
                and isinstance(product["display_name"], str) and product["display_name"]
                and f["category_id"] in product["pos_categ_ids"], "Invalid catalog metadata")

    floors = read("restaurant.floor", [["pos_config_ids", "in", [f["pos_id"]]]],
                  ["id", "name", "pos_config_ids"], order="sequence,id")
    require([row["id"] for row in floors] == [f["floor_id"]]
            and floors[0]["pos_config_ids"] == [f["pos_id"]], "Unexpected restaurant floor")
    tables = read("restaurant.table", [["active", "=", True], ["floor_id", "in", [f["floor_id"]]]],
                  ["id", "table_number", "seats", "floor_id", "active"], order="floor_id,table_number,id")
    require([row["id"] for row in tables] == [f["table_id"]]
            and relation(tables[0]["floor_id"]) == f["floor_id"]
            and positive_id(tables[0]["table_number"]) and tables[0]["active"] is True,
            "Unexpected restaurant table")

    # Do not rely solely on client-supplied domains; attempt direct reads of known foreign IDs.
    for model, key in (("res.company", "foreign_company_id"), ("pos.config", "foreign_pos_id"),
                       ("product.product", "foreign_product_id"), ("restaurant.floor", "foreign_floor_id"),
                       ("restaurant.table", "foreign_table_id")):
        for companies in ([f["company_id"]], [f["foreign_company_id"]]):
            denied(lambda: client.call(model, "search_read", {
                "domain": [["id", "=", f[key]]], "fields": ["id"],
                "context": {"allowed_company_ids": companies}, "limit": 1,
            }), allow_empty=True)
    return {"products": count, "categories": len(categories), "floors": len(floors),
            "tables": len(tables), "foreign_read_checks": 10}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", required=True, help="HTTPS loopback URL with port")
    parser.add_argument("--fixture", type=Path, required=True, help="Synthetic registry IDs (no secrets)")
    parser.add_argument("--ca-file", help="Trusted local CA certificate, if needed")
    args = parser.parse_args(argv)
    try:
        fixture = load_fixture(json.loads(args.fixture.read_text(encoding="utf-8")))
        client = Client(args.origin, os.environ.get("BOTECOPRO_TEST_API_KEY"), args.ca_file)
        print("PASS local Odoo contract:", json.dumps(run_contract(client, fixture), sort_keys=True))
    except ContractError as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, KeyError, OverflowError):
        print("FAIL: invalid fixture, TLS configuration or response schema", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
