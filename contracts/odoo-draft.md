# Controlled draft HTTPS acceptance

Experimental PR candidate; not enabled on any production instance. Separate GitHub-hosted runner installs the optional addon and seeds a disposable database. Default infrastructure remains read-only. Only the ephemeral checkout adds the exact draft-create route after the read-only proxy smoke. Keys are short-lived and masked; all volumes are destroyed on exit.

Tests exercise missing/invalid credentials, a writable catalog-reader key, a read-only operator key, forbidden payload fields, foreign company/table/product, raw RPC rejection, two simultaneous requests with the same UUID, changed replay and two distinct UUIDs racing for the same table. Independent ORM verification checks persisted drafts, quantities, ownership and absence of payments/invoices.

This is create-only, not collaborative editing, offline queueing, production hardening, fiscal compliance or device/LAN validation. Do not merge the parent candidate before the addon has passed these gates and the final merged addon SHA has been pinned.

## Reconciliation gate

Candidate adds only the exact reconciliation route in the disposable proxy, accepting the original request with an operator read-only key. Tests check unknown identity, matching original receipt, changed payload, unauthorized catalog reader and foreign company. After the initial independent persistence check, the fixture changes one draft quantity through native ORM, requires a changed outcome and rejected create replay, then verifies that exactly two drafts remain with expected quantities and zero payments/invoices. Neither route is enabled in the production proxy. A matched result is a point-in-time state, not a guarantee against later native edits.
