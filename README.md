# Monynha Ecosystem Template

A lightweight, stack-neutral Git superproject for Monynha Softwares products composed of independently versioned repositories.

## Quick start

Create a new repository from this template (or copy its tracked files into a new repository), rename this README and adapt the architecture document. Register only real component repositories:

```sh
git submodule add git@github.com:YOUR_OWNER/YOUR_PRODUCT-app.git app
git submodule add git@github.com:YOUR_OWNER/YOUR_PRODUCT-website.git website
git submodule add git@github.com:YOUR_OWNER/YOUR_PRODUCT-odoo.git odoo
git submodule add git@github.com:YOUR_OWNER/YOUR_PRODUCT-infra.git infra
git commit -m "feat: register ecosystem components"
```

The paths and URLs above are examples, not required components. Git records exact commit IDs in the parent repository; .gitmodules records the paths and remotes. Do not duplicate those references in another manifest.

Clone an existing product with `git clone --recurse-submodules <repository-url>` or run `make bootstrap` after cloning normally. You need Git, GNU Make and Python 3.9+; Docker Compose is optional. Authenticate separately for private component repositories.

| Command | Purpose |
| --- | --- |
| make bootstrap | Checkout the pinned component revisions |
| make check | Validate Git metadata and run template unit tests (no component checkout required) |
| make doctor | Verify that all component revisions are initialized and match the pins |
| make status | Inspect parent and component revisions |
| make test / lint / build | Run the corresponding Make targets in all registered components |
| make dev / logs / down | Control an optional product-owned Compose environment |

Component repositories expose their own Makefile targets (test, lint, build); missing targets fail explicitly. A product without any registered components runs only the template checks. Define a real compose.yaml in the product root before using the Compose commands; no services are prescribed here.

## Repository layout

```text
.github/           CI and pull request convention
contracts/         Shared API and event specifications
docs/              Architecture, development, release and ADR guidance
scripts/           Small dependency-free workspace helper
tests/             Template tests; product integration tests belong here
AGENTS.md          Repository-wide engineering rules
Makefile           Common developer interface
.gitmodules        Component remotes and paths (initially empty)
```

The superproject owns cross-component contracts, integration tests and compatible release pins. Each component owns its implementation, dependency lockfiles, tests, pipeline and releases. Keep product-specific infrastructure in its own repository.

Read [architecture](docs/architecture.md), [development](docs/development.md), [release process](docs/releases.md), and [security](SECURITY.md). See [ADR 0001](docs/adr/0001-polyrepo.md) for the default design decision.

This template does not deploy anything, create child repositories, define a product license or configure GitHub repository settings. Choose these explicitly for each product. Template improvements do not automatically propagate to repositories created from it; apply them via reviewed PRs.
