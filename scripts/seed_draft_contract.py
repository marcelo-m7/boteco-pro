"""Second-stage fixture, only for the disposable Odoo shell."""
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
from uuid import uuid4

from odoo import Command

assert env.cr.dbname == "boteco_contract_test"
root = Path("/tmp/boteco-fixture")
f = json.loads((root / "fixture.json").read_text())
assert not env["res.users"].search_count([("login", "=", "boteco.draft.contract")])
assert env["ir.module.module"].search_count([("name", "=", "boteco_draft"), ("state", "=", "installed")]) == 1
company = env["res.company"].browse(f["company_id"])
config = env["pos.config"].with_company(company).browse(f["pos_id"])
assert config.company_id == company
assert not config.current_session_id
# A normal POS may have no explicit pricelist; v1 requires one.
pricelist = env["product.pricelist"].with_company(company).create({
    "name": "Boteco QA pricelist", "company_id": company.id,
    "currency_id": config.currency_id.id,
})
config.write({"cash_rounding": False, "use_presets": False,
              "use_pricelist": True, "pricelist_id": pricelist.id,
              "available_pricelist_ids": [Command.set(pricelist.ids)]})
# The native UI explicitly rejects SUPERUSER_ID outside test mode.
# Open the disposable session as a dedicated synthetic POS manager.
manager = env["res.users"].create({
    "name": "Boteco Session QA", "login": "boteco.session.contract",
    "company_id": company.id, "company_ids": [Command.set(company.ids)],
    "group_ids": [Command.set(env.ref("point_of_sale.group_pos_manager").ids)],
})
manager_config = config.with_user(manager).with_context(allowed_company_ids=company.ids)
manager_config.open_ui()
session = manager_config.current_session_id
assert session
session.set_opening_control(0, None)
session = session.sudo()
assert session.state == "opened"
assert config.pricelist_id == pricelist and pricelist.currency_id == config.currency_id
assert not config.cash_rounding and not config.use_presets
product = env["product.product"].with_company(company).browse(f["product_ids"][0])
product.write({"list_price": 3, "taxes_id": [Command.clear()]})
assert config.pricelist_id._get_product_price(product, 2) == 3
table = env["restaurant.table"].browse(f["table_id"])
table2 = table.copy({"table_number": table.table_number + 1})
assert table2.floor_id == table.floor_id and table2.id != table.id
group = env.ref("boteco_draft.group_draft_operator")
operator = env["res.users"].create({
    "name": "Boteco Draft QA", "login": "boteco.draft.contract",
    "company_id": company.id, "company_ids": [Command.set(company.ids)],
    "group_ids": [Command.set(group.ids)],
})
reader = env["res.users"].search([("login", "=", "boteco.contract")], limit=1)
assert reader
config.boteco_draft_user_ids = [Command.set(operator.ids)]
def key(user, name, readonly):
    return env["res.users.apikeys"].with_user(user).sudo()._generate(
        "rpc", name, datetime.now() + timedelta(minutes=30), readonly=readonly,
    )
def payload(table_id):
    return {"version": 1, "order_uuid": str(uuid4()), "company_id": company.id,
            "pos_id": config.id, "session_id": session.id, "table_id": table_id,
            "lines": [{"uuid": str(uuid4()), "product_id": product.id, "quantity": 2, "note": "synthetic QA"}]}
data = {"first": payload(table.id), "race_a": payload(table2.id),
        "race_b": payload(table2.id), "operator_id": operator.id,
        "foreign_company_id": f["foreign_company_id"], "foreign_table_id": f["foreign_table_id"],
        "foreign_product_id": f["foreign_product_id"], "currency_id": config.currency_id.id}
for name, value in (
    ("draft.json", json.dumps(data)),
    ("operator-key", key(operator, "Disposable draft operator", False)),
    ("operator-readonly-key", key(operator, "Disposable draft readonly", True)),
    ("reader-write-key", key(reader, "Disposable catalog negative", False)),
):
    fd = os.open(root / name, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w") as stream:
        stream.write(value + "\n")
env.cr.commit()
print("Draft fixture created; credentials not printed")
