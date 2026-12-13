# Development workflow

1. Clone the superproject with recursive submodules; run make check and make doctor.
2. Open a product-level issue for cross-component work. Link component issues and PRs.
3. In a component, create a branch from the intended base before making changes (the pinned checkout normally has a detached HEAD). Run native tests, commit and push.
4. Open component PRs; coordinate compatible API and schema changes. Merge component changes only after their own checks. Verify commits are reachable on remote branches or tags.
5. On a parent feature branch, checkout the intended component commits and stage their paths with git add. Review git diff --cached --submodule=log. Include contract and integration-test changes.
6. Open a parent PR and run the integration gates; merge only after compatibility is demonstrated.

Never use git submodule update --remote as a release mechanism: it follows moving branches. Bootstrap checks out recorded revisions and may change clean component checkouts; inspect git status inside components and preserve work on branches first. Do not use --force.

## GitHub setup

For every product configure a protected default branch, review and CI requirements as appropriate, restricted deployment environments, CODEOWNERS based on real ownership, and least-privilege tokens. Enable secret scanning and dependency alerts where available. Do not assume these settings are inherited from a template.

The supplied CI validates only the parent workspace and its tests. For real product E2E tests, add a separate integration workflow that checks out pinned submodules using a scoped read-only GitHub App installation token or SSH deploy credentials when needed. The default GITHUB_TOKEN does not automatically grant access to other private repositories. Never expose those credentials to untrusted PR code; run privileged integration only on trusted refs or approved environments. Keep native component CI independent.

Components should provide make test, make lint and make build. These targets may wrap the stack's native commands. Parent tests are not a substitute for application or integration tests.

## Tooling móvel preservado

Consultar [scripts/README.md](../scripts/README.md) para diagnóstico de Flutter/Android, verificação de builds, jornada sintética e evidências locais. `make tooling-test` requer o submodule `app/` inicializado; roda também na CI do workspace. `make check` continua independente da toolchain Flutter/Android. Não usar logs/capturas em repos públicos sem revisão.

## Primeiro ambiente Odoo local

Usar o [gate de aceitação](../contracts/odoo-local.md) como interface de integração entre addons, infra e Flutter. O probe e os testes unitários ficam no superproject; a fixture Odoo e o stack devem viver nos respetivos subrepos. A execução real é opt-in, sem credenciais de produção, não está na CI normal.
