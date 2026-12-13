#!/bin/sh
# Disposable CI only. Separate compose project, no production secrets.
set -eu
cd "$(dirname "$0")/.."
if [ "${GITHUB_ACTIONS:-}" != true ] || [ "${RUNNER_ENVIRONMENT:-}" != github-hosted ]; then
    echo "This runner is reserved for ephemeral GitHub Actions runners." >&2
    exit 1
fi
root=$(pwd)
export ODOO_ADDONS_DIR="$root/odoo/addons"
# Compose project name overrides the name in compose.yaml.
export COMPOSE_PROJECT_NAME="boteco-contract-${GITHUB_RUN_ID:?}-${GITHUB_RUN_ATTEMPT:?}"
umask 077
tmp=$(mktemp -d)
ca_installed=0
ca_path="/usr/local/share/ca-certificates/boteco-ci-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}.crt"
cleanup() {
    unset BOTECOPRO_TEST_API_KEY ODOO_ONLINE_API_KEY
    if [ "$ca_installed" = 1 ]; then
        sudo rm -f "$ca_path"
        sudo update-ca-certificates --fresh >/dev/null
    fi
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
test -n "$BOTECOPRO_TEST_API_KEY"
export BOTECOPRO_TEST_API_KEY
# Mask the generated test credential in runner output.
printf '::add-mask::%s\n' "$BOTECOPRO_TEST_API_KEY"
docker compose exec -T odoo rm -f /tmp/boteco-fixture/api-key
# Restart after seed to avoid stale registry/credential state.
docker compose restart odoo
make smoke
cd "$root"
python3 scripts/odoo_local_contract.py --origin https://localhost:8443 \
    --fixture "$tmp/fixture.json" --ca-file infra/.artifacts/tls/localhost.pem
# Flutter uses the OS trust store. Trust only this ephemeral test certificate
# on the GitHub-hosted runner; never use a badCertificateCallback.
if [ "${BOTECOPRO_CI_FLUTTER_SMOKE:-0}" = 1 ]; then
    sudo install -m 0644 infra/.artifacts/tls/localhost.pem "$ca_path"
    ca_installed=1
    sudo update-ca-certificates >/dev/null
    (
        cd app
        ODOO_ONLINE_URL=https://localhost:8443 \
        ODOO_ONLINE_USERNAME=boteco.contract \
        ODOO_ONLINE_API_KEY="$BOTECOPRO_TEST_API_KEY" \
        NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1 \
        flutter test --no-pub test/odoo_live_smoke_test.dart --reporter expanded
    )
fi
# The cleanup trap destroys the synthetic DB and key regardless of result.
