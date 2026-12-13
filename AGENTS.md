# Engineering instructions

- Prefer KISS, DRY, YAGNI, functional design and the native tools of each stack. Avoid frameworks or services without a demonstrated need.
- Read this file, README, architecture, contracts and relevant component instructions before modifying the product. Component instructions specialize the global rules.
- Keep responsibilities and ownership explicit. Do not copy component source into the superproject or edit gitlinks without reviewing the corresponding component changes.
- Work on short-lived branches. Commit and push component changes to their own repositories, open PRs, and update the parent pins to reachable commits. Never force-push shared branches or commit in detached HEAD.
- Backward compatibility, authorization, tenant isolation, data integrity and accessible UX are requirements. Document incompatible changes and migrations.
- Do not expose credentials, real customer data or production logs. Use least privilege; never deploy or alter production data merely to validate a change.
- Run make check and relevant component and integration tests. Report exact commands, results, unresolved blockers and deployment status. Do not claim tests were run if they were not.
- Keep docs and contracts synchronized with actual behavior. Use ADRs for consequential decisions, not routine changes.

## Boteco Pro

- Preserve the direct Odoo Online MVP until local integration is independently verified. Do not silently redirect devices or change production credentials.
- Use the existing Flutter/Odoo models and native toolchains; do not introduce a parallel accounting engine.
- Distinguish non-fiscal local drafts, operational orders, payments, legal documents and accounting synchronization. Fiscal writes require explicit validated gates.
- Only reference public component repositories in this public superproject; do not expose private repository names, operational topology, customer data or secrets.
