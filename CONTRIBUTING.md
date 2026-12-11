# Contributing

Use Python 3.11, Node 24 and an isolated PostgreSQL test database. Read README.md
and docs/CLONING.md before changing sampling or branch state. Run pytest, npm test,
npm run build and scripts/verify_assets.py. Run scripts/test_postgres.py for
changes to transactions, cloning or measurement consumption.

Add regression tests for the behavior being changed. Mark all synthetic pose,
model and hardware fixtures as test-only. Never publish fixture metrics as
experimental results. Do not add a simulator or PRNG fallback to hardware-only
runtime paths. Preserve explicit missing landmarks and source hashes.

Do not commit .env, .data, credentials, private recordings or trained checkpoints.
Report credential/security issues through the private process in SECURITY.md.
Document dependency changes and scientific assumptions. Include reproducible
commands and distinguish local tests from actual IBM execution in pull requests.
