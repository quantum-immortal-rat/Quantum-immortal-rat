# Quantum methodology

## What the hardware does

Hadamard batches prepare each qubit with H and measure in the computational basis.
Bell demonstrations prepare H(q0), CX(q0,q1) and measure both. Qiskit transpiles the
circuit to a selected operational **physical** IBM backend. The configured instance
CRN and plan are checked; no alternative account or paid plan is silently chosen.
Every job is capped at 60 execution seconds. IBM queue time is separate and has no
guaranteed start time on the shared scheduler.

The worker sends no laboratory footage, pose sequence, behavioral model, specimen
identity or consciousness representation to IBM. IBM runs the stated circuits and
returns classical measurements. Their role is stochastic action sampling, not
training the rat or reconstructing its body.

## Credentials and source tracking

Configure `IMMORTAL_IBM_API_KEY`, `IMMORTAL_IBM_INSTANCE`, and the intended
`IMMORTAL_IBM_PLAN` only on the server. The website accepts an operator token, never
an IBM key. SDK credentials are not saved to account files or committed. Error
messages omit SDK exception contents to avoid credential leakage.

Each request gets a unique reconciliation tag before submission. The worker looks
for an existing matching tagged job before creating another request, reducing
duplicate submissions after network failure. Inspect IBM Workloads before retrying
an ambiguous submission. Completed job ID, backend, requested circuit, shots,
retrieval time, reported execution timestamps/usage, raw memory and counts are stored.
Only authenticated SDK retrieval populates production buffers. There is no raw
JSON endpoint that accepts a user's claim that measurements came from hardware.

## Finite extraction and sampling

Only Hadamard batches supply independent-behavior buffers. Correlated Bell results
are displayed as demonstrations and supply zero consumable bits.

Per qubit, the extractor uses non-overlapping adjacent-shot pairs:

| Pair | Output |
|---|---|
| 00 or 11 | Discard |
| 01 | 0 |
| 10 | 1 |

Every output records both raw shot indices, the qubit index and extractor version.
This Von Neumann method reduces a stationary independent Bernoulli bias; **it does
not certify entropy, remove arbitrary correlations, or guarantee an adversarially
secure randomness source**. The actual raw-one fraction and full distribution are
reported. Hardware errors, crosstalk and temporal drift can remain.

Model probabilities are normalized and quantized to integer weights totaling one
million using a largest-remainder rule. Integer rejection sampling from the finite
bit stream selects an interval; it avoids modulo bias when the underlying bits are
unbiased. Quantization is documented rather than disguised as perfect real-valued
sampling. A second rejection sample selects an observed motion segment.

All bits read, including rejected draws, are consumed and traced if the decision
commits. If any required bit is unavailable, the entire transaction rolls back,
the specimen pauses, and an event records the reason. No simulated, pseudorandom,
time-seeded, repeating or recycled bit stream is substituted.

## Verification boundaries

SHA-256 verifies the integrity of a particular stored raw record and each event
chain. It is not an independent IBM-signed hardware attestation. Check the job ID
and backend in your IBM account for external provenance. Tests that mock the SDK
are clearly synthetic contract tests, not actual quantum experiments. The app
starts with no asserted hardware results or performance claims.

No quantum performance advantage, biological immortality, or transfer of animal
consciousness has been demonstrated by this system. Quantum immortality is a
narrative inspiration, not the scientific outcome of these circuits.

## Persistent dashboard refresh

Run python -m quantum.dashboard_sync continuously. It reloads server-only IBM
credentials from .env, reads only jobs tagged IMMORTAL-RAT-TELEMETRY-v1, checks
physical-hardware provenance and all six count/memory arrays, and atomically
publishes complete normalized results. No automatic jobs are submitted.

An operator can explicitly submit one six-setting Open Plan job with
python -m quantum.dashboard_sync --submit-once (1024 shots per circuit, maximum
60 seconds execution; rejects duplicate pending telemetry jobs). This reference
Bell/CHSH stream is never consumed as independent behavioral entropy.

The browser polls /api/telemetry every 30 seconds. Only this project's six-setting
hardware experiments are displayed. A completed QRAT experiment is bundled as
the saved verified record. No third-party reference data is substituted.
The Vercel adapter retrieves results directly with server-only production Secrets;
the native connector can publish to an optional authenticated Worker deployment.
Connection timestamps disclose staleness. SDK failures retain the last verified
project record in the function package and browser cache; they never synthesize
outcomes. Actual results and retention behavior are documented in EXPERIMENTS.md.

See CLONING.md for branch snapshots, exact decision replay and raw-measurement
provenance verification. These operations branch classical model state; they do
not clone an unknown quantum state or transfer consciousness.
