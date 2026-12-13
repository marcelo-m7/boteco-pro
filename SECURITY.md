# Security policy

Report suspected vulnerabilities privately to the repository maintainers (use GitHub private vulnerability reporting if enabled). Do not publish credentials, exploitable customer details or sensitive logs in public issues. Product maintainers must define their supported versions and incident contact.

Use least privilege, scoped and rotated credentials, protected deployment environments, encrypted transport, dependency review and isolated test data. Never commit secrets, even in examples. Review authentication, authorization and tenant boundaries before changes ship. Revoke and rotate exposed credentials; removing them from the current Git tree is not sufficient.

Keep CI tokens read-only unless a job explicitly requires writes. Never execute untrusted PR code with deployment secrets. Verify component provenance and pin external actions to reviewed immutable SHAs.
