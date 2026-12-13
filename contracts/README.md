# Shared contracts

Add real OpenAPI, JSON Schema or equivalent specifications when components need a shared interface. Do not invent placeholder endpoints. Each contract has an owner, version, consumers, compatibility rules and examples using synthetic data.

Treat the parent as the canonical source for cross-component contracts; generate clients where justified, and validate both provider and consumer behavior in CI. Prefer additive changes and explicit deprecation windows.
