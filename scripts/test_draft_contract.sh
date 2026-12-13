#!/bin/sh
# Separate, disposable write rehearsal. Never used by local or production startup.
set -eu
cd "$(dirname "$0")/.."
test "${GITHUB_ACTIONS:-}" = true
test "${RUNNER_ENVIRONMENT:-}" = github-hosted
root=$(pwd)
export ODOO_ADDONS_DIR="$root/odoo/addons"
export COMPOSE_PROJECT_NAME="boteco-draft-${GITHUB_RUN_ID:?}-${GITHUB_RUN_ATTEMPT:?}"
umask 077
tmp=$(mktemp -d)
cleanup() {
    unset BOTECOPRO_DRAFT_KEY BOTECOPRO_DRAFT_READONLY_KEY BOTECOPRO_READER_WRITE_KEY
    (cd "$root/infra" && docker compose down -v) || true
    rm -rf "$tmp"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
cd "$root/infra"
make prepare
make init ODOO_INIT_MODULES=boteco_base,boteco_draft
make up
make smoke
docker compose exec -T odoo mkdir -m 700 /tmp/boteco-fixture
docker compose exec -T odoo /entrypoint.sh odoo shell -d boteco_contract_test --no-http < "$root/odoo/tests/seed_contract.py"
docker compose exec -T odoo /entrypoint.sh odoo shell -d boteco_contract_test --no-http < "$root/scripts/seed_draft_contract.py"
docker compose exec -T odoo cat /tmp/boteco-fixture/draft.json > "$tmp/draft.json"
BOTECOPRO_DRAFT_KEY=$(docker compose exec -T odoo cat /tmp/boteco-fixture/operator-key)
BOTECOPRO_DRAFT_READONLY_KEY=$(docker compose exec -T odoo cat /tmp/boteco-fixture/operator-readonly-key)
BOTECOPRO_READER_WRITE_KEY=$(docker compose exec -T odoo cat /tmp/boteco-fixture/reader-write-key)
for key in "$BOTECOPRO_DRAFT_KEY" "$BOTECOPRO_DRAFT_READONLY_KEY" "$BOTECOPRO_READER_WRITE_KEY"; do
    test -n "$key"
    printf '::add-mask::%s\n' "$key"
done
unset key
export BOTECOPRO_DRAFT_KEY BOTECOPRO_DRAFT_READONLY_KEY BOTECOPRO_READER_WRITE_KEY
docker compose exec -T odoo rm -f /tmp/boteco-fixture/api-key /tmp/boteco-fixture/operator-key /tmp/boteco-fixture/operator-readonly-key /tmp/boteco-fixture/reader-write-key
# Only this ephemeral checkout receives the write route, after the read-only smoke.
python3 - <<'PY'
from pathlib import Path
p = Path("nginx.conf")
s = p.read_text()
needle = "    location / { return 404; }"
assert s.count(needle) == 1
p.write_text(s.replace(needle, """    location = /json/2/pos.order/boteco_reconcile_draft {
        limit_except POST { deny all; }
        client_max_body_size 64k;
        proxy_pass http://odoo:8069;
    }
    location = /json/2/pos.order/boteco_create_draft {
        limit_except POST { deny all; }
        client_max_body_size 64k;
        proxy_pass http://odoo:8069;
    }
""" + needle))
PY
docker compose restart odoo
docker compose exec -T tls nginx -t
docker compose exec -T tls nginx -s reload
curl --noproxy '*' --ipv4 --fail --silent --show-error --retry 30 --retry-all-errors --retry-delay 2 --max-time 10 --cacert .artifacts/tls/localhost.pem https://localhost:8443/web/version >/dev/null
cd "$root"
BOTECOPRO_DRAFT_FIXTURE="$tmp/draft.json" python3 scripts/odoo_draft_contract.py
cd "$root/infra"
docker compose exec -T odoo /entrypoint.sh odoo shell -d boteco_contract_test --no-http < "$root/scripts/verify_draft_contract.py"

# Mutate one synthetic draft as native Odoo, then check read-only recovery.
docker compose exec -T odoo /entrypoint.sh odoo shell -d boteco_contract_test --no-http < "$root/scripts/mutate_draft_contract.py"
cd "$root"
BOTECOPRO_DRAFT_FIXTURE="$tmp/draft.json" python3 scripts/odoo_draft_contract.py --after-change
cd "$root/infra"
docker compose exec -T -e BOTECOPRO_DRAFT_CHANGED=1 odoo /entrypoint.sh odoo shell -d boteco_contract_test --no-http < "$root/scripts/verify_draft_contract.py"
