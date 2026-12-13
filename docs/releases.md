# Releases and deployment

Version each component independently (SemVer or its native ecosystem convention). Tag a parent release only after testing the exact combination of component commits and contracts. Parent Git tags identify source compatibility, not a guarantee of deployed artifact provenance.

For every deployment record the parent revision, component commit IDs, artifact digests/checksums, migration versions, environment and validation results. Build once, promote immutable artifacts, and avoid deploying floating branches or image tags. Keep secrets and environment-specific data out of Git.

Use staged rollouts, health checks, explicit migration plans, backups and tested recovery procedures. For irreversible schema changes use a forward recovery plan; rolling back an image alone does not roll back a database.

For a new product:
- Define supported environments and release approvals.
- Add integration tests for critical flows, negative authorization cases, compatibility, retries and outages as relevant.
- Document rollback, backup restoration and monitoring.
- Verify staging before production and record deployment evidence.

No deployment workflow is enabled by this template.
