"""Independent persisted-state verification in Odoo shell."""
import json
from pathlib import Path

assert env.cr.dbname == "boteco_contract_test"
f = json.loads(Path("/tmp/boteco-fixture/draft.json").read_text())
orders = env["pos.order"].search([])
assert len(orders) == 2, "Expected two persisted draft orders"
for order in orders:
    assert order.state == "draft" and order.user_id.id == f["operator_id"]
    assert order.amount_total == 6 and order.amount_tax == 0
    assert len(order.lines) == 1 and order.lines.qty == 2
    assert not order.payment_ids and not order.account_move and not order.to_invoice
    payload = next(p for p in (f["first"], f["race_a"], f["race_b"]) if p["order_uuid"] == order.uuid)
    assert order.table_id.id == payload["table_id"]
    assert order.lines.uuid == payload["lines"][0]["uuid"]
    assert order.lines.product_id.id == payload["lines"][0]["product_id"]
assert len(orders.table_id) == 2
assert f["first"]["order_uuid"] in orders.mapped("uuid")
assert not env["pos.payment"].search_count([])
print("PASS independent persisted state: two drafts, two lines, zero payments or invoices")
