# Completed QRAT telemetry experiment

This record was retrieved through the authenticated IBM SDK after an actual
project-tagged hardware job completed. It is not a simulator or test fixture.

| Field | Value |
|---|---|
| IBM job | `dce2bq5orb1c738t8q20` |
| Backend | `ibm_kingston` |
| Created (UTC) | 2026-12-11 16:33:44.990347 |
| Finished (UTC) | 2026-12-11 16:34:18.848729 |
| Shots | 1,024 per setting; 6,144 total |
| Reported QPU charge time | 4 seconds |
| Normalized record SHA-256 | `9f6fe5f3fbabda867e3dbe97f8af2874153a6b4852963f2fe210adfbc6400637` |

CHSH is **2.68359375**. Same-outcome agreement is **97.8515625%** in Z and
**98.14453125%** in X. Counts and correlations are recomputed from all recorded
bitstrings; mismatches are retained. This is a two-qubit hardware demonstration,
not a loophole-free Bell test, entropy certification or quantum advantage result.

## Durable display

`frontend/public/quantum/latest.json` stores the normalized experiment and exact
JSON record string with its SHA-256. It is embedded into the browser build and
copied into the Vercel function package. Browser startup displays the saved
record without an API request. SHA-256 and count validation run before live or
browser-cached records replace it. A newer verified record is cached locally;
failed requests do not clear currently displayed measurements.

A Vercel cold start loads the validated saved record when credentials are missing
or IBM is unavailable. Connection status and check times remain separate from
measurement provenance. Raw download and Verify operate on the exact displayed
record, including while offline.

The four cards report total shots, CHSH, Z agreement and X agreement. They do not
present a disconnected specimen runtime as having an available entropy balance.
Bell/CHSH shots are never inserted into the clone entropy pool; that pool requires
a distinct Hadamard job and persistent consumption state.

## Reproduction and update

Source circuits are in `quantum/circuits/`. Submission uses six transpiled
settings, optimization level 1, 1,024 shots each and a 60-second execution cap on
the configured instance. Reproducing the procedure does not reproduce its random
bitstrings or hardware noise.

An authorized operator can retrieve a newer completed project experiment with
`python -m quantum.dashboard_sync --once`, review it, then run
`python scripts/snapshot_telemetry.py`. Staging verifies the snapshot before
deployment. Invalid snapshots block a new deployment instead of replacing the
previous verified record.

The hash proves integrity relative to the saved record. Compare the job ID in
IBM Workloads for account provenance; SHA-256 is not an IBM signature. Synthetic
contract fixtures remain explicitly labeled and separate under `tests/`.
