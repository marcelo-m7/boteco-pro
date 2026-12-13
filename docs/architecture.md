# Architecture

The superproject is the integration boundary, not a shared application runtime. Use independent component repositories where release cadence, permissions or technology justify it. Prefer a modular monolith inside each component; split services only when necessary.

## Product-specific decisions (fill in when creating a product)

| Concern | Decision |
| --- | --- |
| Product scope | TBD |
| Components and owners | TBD |
| Data ownership / source of truth | TBD |
| Trust boundaries and tenancy | TBD |
| Deployment environments | TBD |
| Availability and recovery objectives | TBD |
| External integrations and compliance | TBD |

Document interfaces, authentication, failure behavior, migrations and compatibility guarantees in contracts/ and ADRs. For distributed writes, explicitly assess idempotency, retries, reconciliation and transactional outbox needs. A component release must not silently break a pinned ecosystem release.

For an edge/cloud product, specify offline behavior, local versus central data ownership, recovery and legal constraints. Operational continuity is not proof of fiscal compliance.
