# Reproducibility and verification

## Source and assets

Use the lock files and record the Git commit. Run `python scripts/verify_assets.py`
to compare the bundled recording and GLB with their verified provenance hashes.
Check their original licenses before redistributing modifications.

For each new recording retain its source/permission, original checksum, codec,
dimensions, fps and duration. Keep original video immutable; work on a compressed
derivative only if its relation and checksum are recorded separately.

## Pose

Retain trained tracker weights/configuration, tool versions, exact body-part mapping
and output file. Export `immortal.pose/v1` with video hash and preprocessing settings.
Inspect representative frames, occlusions and confidence. Do not silently label
interpolated points observed or estimated floor height measured depth. For rigorous
3D reconstruction use calibrated multiple cameras and independent validation.

## Model

Retain reviewed annotations, source pose hashes, seed, window, preprocessing,
train/validation/test partitioning, checkpoint hash and `.metrics.json` output.
The complete held-out metrics and training loss history are saved in PostgreSQL.
Do not select models by test score or report synthetic unit-test scores as specimen
accuracy. Whole-session/animal holdout is preferable to within-video holdout.

## Quantum records

Each completed raw record contains IBM job ID, backend, circuit, shots, full memory,
counts, hardware-reported timestamps/usage and retrieval time. Its canonical JSON
bytes are hashed and retained. Check:

```sh
python -m verification.verify --raw quantum-raw.json --sha256 EXPECTED_SHA256
python -m verification.verify --events specimen-verification.json
```

The first command checks bitstring/count consistency and byte integrity. Compare
the job in IBM Workloads to assess external hardware provenance. The second checks
specimen event order, timestamp consistency, payload hashes and linked history.
The API verification response additionally checks consumed bit IDs against events.
Every extracted bit records its two raw shot indices and qubit. A bit belongs to
at most one committed decision/specimen, and rejected samples are recorded too.

## Tests

`pytest` tests smoothing gaps, missing landmarks, schema rejection, exact integer
sampling, linked-history tampering, authenticated resources, media capabilities,
pose/video mismatch, actual GRU training on synthetic fixtures, atomic consumption,
clone separation, WebSocket authentication and SDK ingestion/idempotency. Mocked
SDK fixtures are explicitly labeled test-only and never inserted into production.

`python scripts/test_postgres.py` repeats API/transaction checks in isolated,
randomly named schemas of the configured PostgreSQL database, then removes only
those test schemas. `npm test` checks timestamp interpolation, no extrapolation,
pose validation and body placement. `npm run build` type-checks and bundles.

None of these software checks independently validates a specific rat's biological
behavior. That requires appropriate real footage, labels, calibrated observations,
held-out experiments and domain review.
