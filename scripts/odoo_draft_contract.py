"""Synthetic-only HTTPS write acceptance. Never accepts a remote URL or DB."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import os
import sys
from pathlib import Path
from threading import Barrier
from urllib.error import HTTPError, URLError
from urllib.request import Request

from odoo_local_contract import Client, ContractError, Rejected, require

PATH = "/json/2/pos.order/boteco_create_draft"
RECONCILE = "/json/2/pos.order/boteco_reconcile_draft"


def call(key, payload, context=None, auth="valid", reconcile=False):
    client = Client("https://localhost:8443", key, "infra/.artifacts/tls/localhost.pem")
    arguments = {"payload": payload}
    if context is not None:
        arguments["context"] = context
    headers = {"Content-Type": "application/json", "X-Odoo-Database": "boteco_contract_test"}
    if auth != "missing":
        headers["Authorization"] = "bearer " + (key if auth == "valid" else "invalid-contract-test-key")
    req = Request(client.origin + (RECONCILE if reconcile else PATH), headers=headers,
                  data=json.dumps(arguments).encode(), method="POST")
    try:
        with client.opener.open(req, timeout=15) as result:
            return (result.status, json.loads(result.read(100_000)))
    except HTTPError as error:
        # Only known, static messages may be surfaced. Never print raw error bodies.
        known = {"Invalid draft scope", "An open current session is required",
                 "Unsupported pricing configuration", "Product not available for this POS",
                 "Invalid draft schema", "Draft conflict", "Table already has an open draft",
                 "Writable Boteco draft credential required", "Boteco draft permission required",
                 "Unsupported product configuration", "Unsupported product price",
                 "Draft persistence failed", "Draft line conflict"}
        try:
            body = json.loads(error.read(100_000))
            message = body.get("message") if isinstance(body, dict) else None
            reason = message if isinstance(message, str) and message in known else "unclassified"
        except (ValueError, OSError):
            reason = "unclassified"
        finally:
            error.close()
        return (error.code, reason)
    except (URLError, OSError, ValueError):
        raise ContractError("Draft HTTPS request failed") from None


def reject(result, statuses, label):
    require(result[0] in statuses, f"{label}: expected rejection, got HTTP {result[0]} ({result[1] if isinstance(result[1], str) else 'no error'} )")


def receipt(result, payload, currency):
    status, value = result
    require(status == 200 and isinstance(value, dict), f"Draft request failed: HTTP {status} ({value if isinstance(value, str) else 'no error'})")
    require(value.get("version") == 1 and value.get("state") == "draft"
            and value.get("order_uuid") == payload["order_uuid"]
            and type(value.get("order_id")) is int and value["order_id"] > 0
            and value.get("currency_id") == currency
            and value.get("amount_total") == 6 and value.get("amount_tax") == 0
            and value.get("line_uuids") == [payload["lines"][0]["uuid"]]
            and type(value.get("replayed")) is bool, "Invalid draft receipt")
    return value


def reconciliation(result, expected):
    status, value = result
    require(status == 200 and isinstance(value, dict), f"Reconciliation failed: HTTP {status}")
    require(value.get("version") == 1 and value.get("status") == expected,
            "Unexpected reconciliation outcome")
    require(set(value) == ({"version", "status", "receipt"} if expected == "matched"
                           else {"version", "status"}), "Unexpected reconciliation fields")
    return value


def simultaneous(key, payloads):
    barrier = Barrier(2)
    def submit(payload):
        barrier.wait(timeout=10)
        return call(key, payload)
    with ThreadPoolExecutor(max_workers=2) as pool:
        return list(pool.map(submit, payloads))


def main():
    require(os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted",
            "This is a disposable GitHub-hosted CI gate")
    f = json.loads(Path(os.environ["BOTECOPRO_DRAFT_FIXTURE"]).read_text())
    key = os.environ["BOTECOPRO_DRAFT_KEY"]
    ro = os.environ["BOTECOPRO_DRAFT_READONLY_KEY"]
    reader = os.environ["BOTECOPRO_READER_WRITE_KEY"]
    first = f["first"]
    if sys.argv[1:] == ["--after-change"]:
        reconciliation(call(ro, first, reconcile=True), "changed_or_closed")
        reject(call(key, first), {400, 422}, "native change must block replay")
        print("PASS changed draft reconciliation and replay guard")
        return
    require(not sys.argv[1:], "Unknown argument")
    reconciliation(call(ro, first, reconcile=True), "unresolved")
    reject(call(ro, first, auth="missing", reconcile=True), {401, 403}, "missing reconciliation key")
    reject(call(reader, first, reconcile=True), {401, 403}, "catalog reconciliation denial")
    reject(call(ro, dict(first, company_id=f["foreign_company_id"]), reconcile=True),
           {401, 403}, "foreign reconciliation company")
    reject(call(key, first, auth="missing"), {401, 403}, "missing key")
    reject(call(key, first, auth="invalid"), {401, 403}, "invalid key")
    reject(call(reader, first), {401, 403}, "catalog user with writable key")
    reject(call(ro, first), {400, 401, 403}, "operator readonly key")
    # Explicitly prohibited fields are not forwarded to native POS.
    for field, value in (("state", "paid"), ("payment_ids", []), ("amount_total", 0)):
        reject(call(key, dict(first, **{field: value})), {400, 422}, "unexpected field")
    reject(call(key, dict(first, company_id=f["foreign_company_id"])), {401, 403}, "foreign company")
    reject(call(key, dict(first, table_id=f["foreign_table_id"])), {401, 403}, "foreign table")
    foreign = deepcopy(first)
    foreign["lines"][0]["product_id"] = f["foreign_product_id"]
    reject(call(key, foreign), {401, 403}, "foreign product")
    # Forbidden RPC endpoints remain blocked even with the operator key.
    proxy = Client("https://localhost:8443", key, "infra/.artifacts/tls/localhost.pem")
    for route in ("/json/2/pos.order/create", "/json/2/pos.order/write",
                  "/json/2/pos.order/sync_from_ui", "/json/2/res.users/write"):
        try:
            proxy._request(route, {})
        except Rejected as error:
            require(error.status == 404, "Raw RPC not blocked at proxy")
        else:
            raise ContractError("Raw RPC exposed")
    # Two independent HTTP requests race on the same UUID.
    results = [receipt(x, first, f["currency_id"]) for x in simultaneous(key, [first, first])]
    require(results[0]["order_id"] == results[1]["order_id"]
            and sorted(x["replayed"] for x in results) == [False, True],
            "Concurrent replay did not yield one canonical order")
    match = reconciliation(call(ro, first, reconcile=True), "matched")
    recovered = receipt((200, match["receipt"]), first, f["currency_id"])
    require(recovered["order_id"] == results[0]["order_id"] and recovered["replayed"],
            "Reconciliation identity differs from persisted creation receipt")
    changed = deepcopy(first)
    changed["lines"][0]["quantity"] = 3
    reject(call(key, changed), {400, 422}, "changed replay")
    reconciliation(call(ro, changed, reconcile=True), "unresolved")
    # Distinct UUIDs race for an empty table. One succeeds, one conflicts.
    payloads = [f["race_a"], f["race_b"]]
    results = simultaneous(key, payloads)
    require(sum(x[0] == 200 for x in results) == 1, "Expected exactly one table winner")
    for result, payload in zip(results, payloads):
        if result[0] == 200:
            require(not receipt(result, payload, f["currency_id"])["replayed"], "Unexpected replay")
        else:
            reject(result, {400, 422}, "occupied table conflict")
    print("PASS draft HTTPS: authorization, strict schema, foreign scope, raw RPC denial, concurrent replay and table conflict")


if __name__ == "__main__":
    try:
        main()
    except (ContractError, KeyError, ValueError, OSError, TypeError) as error:
        print("FAIL draft HTTPS:", str(error) if isinstance(error, ContractError) else "fixture or response invalid")
        raise SystemExit(1) from None
