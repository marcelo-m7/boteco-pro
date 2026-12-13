"""Simulate a native edit in the isolated CI database; never run in production."""
import json
from pathlib import Path

assert env.cr.dbname == "boteco_contract_test"
f = json.loads(Path("/tmp/boteco-fixture/draft.json").read_text())
order = env["pos.order"].search([("uuid", "=", f["first"]["order_uuid"])])
assert len(order) == 1 and order.state == "draft"
assert len(order.lines) == 1 and order.lines.qty == 2
assert not order.payment_ids and not order.account_move
order.lines.qty = 3
env.cr.commit()
print("Synthetic native draft edit committed")
