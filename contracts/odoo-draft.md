# Controlled draft HTTPS acceptance

Experimental PR candidate; not enabled on any production instance. Separate GitHub-hosted runner installs the optional addon and seeds a disposable database. Default infrastructure remains read-only. Only the ephemeral checkout adds the exact draft-create route after the read-only proxy smoke. Keys are short-lived and masked; all volumes are destroyed on exit.

Tests exercise missing/invalid credentials, a writable catalog-reader key, a read-only operator key, forbidden payload fields, foreign company/table/product, raw RPC rejection, two simultaneous requests with the same UUID, changed replay and two distinct UUIDs racing for the same table. Independent ORM verification checks persisted drafts, quantities, ownership and absence of payments/invoices.

This is create-only, not collaborative editing, offline queueing, production hardening, fiscal compliance or device/LAN validation. Do not merge the parent candidate before the addon has passed these gates and the final merged addon SHA has been pinned.
