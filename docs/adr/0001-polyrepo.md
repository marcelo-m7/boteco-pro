# ADR 0001 — Polyrepo with a Git superproject

Status: Accepted as template default; reassess for each product.

## Context

Products may include mobile apps, websites, backend modules and infrastructure with different release cycles and access requirements.

## Decision

Use native Git submodules to reference exact component revisions. Keep integration contracts, coordination docs and integration tests in the parent. Use independent component CI and parent compatibility gates. No duplicate repository manifest or orchestration framework is needed initially.

## Consequences

Reproducible source combinations and independent releases; cross-component changes require coordinated PRs, explicit pin updates and access to private repositories. Git submodule checkout may produce detached HEAD. A monorepo is a valid alternative where atomic changes dominate; revisit if coordination costs outweigh independence.
