# Classical branch protocol and quantum measurement audit

## State boundary

A branch is a classical record, not a quantum state. Let H be the parent history,
x its virtual position, b its last activity, M a hashed learned model, and h the
parent event head. A fork snapshots (H, x, b, M, h), generates a distinct specimen
ID and begins a new event chain. Active clips, deadlines, consumed measurement IDs
and scheduled independence flags are excluded. Siblings share their starting
context; different measurement rows do not guarantee different visible actions.

The parent row is locked while creating a cohort. The child origin commits the
parent ID, head, sequence, model hash, inherited state and its canonical digest.
The parent receives a `clone_batch_created` event listing every child. A retry
with the same `request_id` and arguments returns those same child IDs without
consuming entropy or creating another event. Reusing that key with different
arguments returns HTTP 409. All cohort creation changes commit or roll back
as one transaction. No new database table or schema migration is required.

## Conditional decision

For each due independent branch, the trained model computes p(activity | H).
Largest-remainder quantization maps p to nonnegative integer weights whose total
is 1,000,000. The sampler reads k = ceil(log2(total)) bits per proposal and rejects
values outside [0, total). Accepted intervals select an activity. A second exact
integer rejection draw selects one observed training-partition clip of that
activity. Probabilities, class order, candidate count/index and an entropy-value
digest are recorded. Generated placement is labeled separately from observations.

A proposal may consume more than 20 bits because of rejection. The cohort creation
check of 20 available Hadamard bits per branch is a minimum readiness gate, not a
guarantee that every subsequent decision completes. At runtime exhaustion rolls
back every partially read bit and records a pause in a separate transaction.

## Entropy eligibility

Only completed `ibm-hardware` Hadamard jobs are eligible. Adjacent non-overlapping
shot pairs are processed per qubit: equal pairs are discarded; 01 maps to zero;
10 maps to one. Each extracted bit retains shot indices, qubit and extractor
version. Bell/CHSH measurements are correlated demonstrations and are ineligible.
The Von Neumann assumption is stationary independent bias; arbitrary correlations
and adversarial entropy guarantees are not solved by this extractor.

Specimen and bit rows use PostgreSQL row locks. `SKIP LOCKED` prevents concurrent
transactions from claiming the same row. `(job_id, offset)` is unique, remote job
IDs are unique, and every spent bit has one decision ID and one specimen ID.
Training remains a single-worker service; these locking guarantees do not imply
a distributed training scheduler or cryptographically certified randomness.

## Cohort request

```http
POST /api/specimens/PARENT_ID/clones
Authorization: Bearer OPERATOR_TOKEN
Content-Type: application/json

{"count":4,"name_prefix":"QRAT branch","mode":"mirror","request_id":"experiment-a-cohort-01"}
```

`count` is 1?16. `mode` is `mirror` or `immortal`. The independent mode requires an
attached trained checkpoint and eligible unconsumed measurements. An untrained
cohort request is rejected; no placeholder model is created. A UUID request ID
is coordination metadata, never an entropy source for behavioral selection.

`GET /api/specimens/ID/lineage` returns root-to-leaf ancestry. The endpoint checks
cycles and bounds ancestry depth. `GET /api/specimens/ID/audit-bundle` returns
`immortal.branch-audit/v1` containing the branch head, lineage, complete events,
consumed measurement rows and relevant raw hardware records. These endpoints
require the operator token and are supplied by the persistent FastAPI runtime.
The read-only Vercel adapter does not claim to host them.

## Offline verification

```sh
python -m verification.verify --bundle specimen.branch-audit.json
```

The verifier checks event hashes and branch identity, snapshot digests, canonical
raw-record hashes, job IDs, source eligibility, counts, raw-to-extracted-bit
mapping, duplicate rows/offsets, decision ownership and complete consumption.
It replays both rejection draws in recorded bit order and checks the selected
activity/clip index and exact number of bits read. Tampering or incomplete records
produce `valid: false` and a nonzero CLI exit code.

This proves internal record consistency and reproducibility of the classical
sampler given its input records. SHA-256 alone cannot independently prove IBM
hardware origin. Compare remote job IDs and backend metadata with your IBM
account. Hash-linked history is tamper-evident relative to a retained trusted
head, not an immutable blockchain. Ancestor hashes in a bundle are references;
independently audit ancestor bundles to validate the entire lineage.
