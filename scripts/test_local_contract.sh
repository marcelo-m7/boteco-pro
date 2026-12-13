#!/bin/sh
# Disposable CI only. Separate compose project, no production secrets.
set -eu
cd "$(dirname "$0")/.."
if [ "${GITHUB_ACTIONS:-}" != true ]; then
    echo "This runner is reserved for ephemeral GitHub Actions runners." >&2
    exit 1
fi
root=$(pwd)
export ODOO_ADDONS_DIR="$root/odoo/addons"
# Compose project name overrides the name in compose.yaml.
export COMPOSE_PROJECT_NAME="boteco-contract-${GITHUB_RUN_ID:?}-${GITHUB_RUN_ATTEMPT:?}"
umask 077
tmp=$(mktemp -d)
cleanup() {
    unset BOTECOPRO_TEST_API_KEY
    (cd "$root/infra" && docker compose down -v) || true
    rm -rf "$tmp"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
cd "$root/infra"
make prepare
make init ODOO_INIT_MODULES=boteco_base
make up
make smoke
docker compose exec -T odoo mkdir -m 700 /tmp/boteco-fixture
docker compose exec -T odoo /entrypoint.sh odoo shell -d boteco_contract_test --no-http < "$root/odoo/tests/seed_contract.py"
docker compose exec -T odoo cat /tmp/boteco-fixture/fixture.json > "$tmp/fixture.json"
BOTECOPRO_TEST_API_KEY=$(docker compose exec -T odoo cat /tmp/boteco-fixture/api-key)
export BOTECOPRO_TEST_API_KEY
docker compose exec -T odoo rm -f /tmp/boteco-fixture/api-key
# Restart after seed to avoid stale registry/credential state.
docker compose restart odoo
make smoke
cd "$root"
python3 scripts/odoo_local_contract.py --origin https://localhost:8443 \
    --fixture "$tmp/fixture.json" --ca-file infra/.artifacts/tls/localhost.pem
# The cleanup trap destroys the synthetic DB and key regardless of result.
