# QRAT research software package

Version 0.2.2 | 14 December 2026 | Technical report, not peer reviewed

Creator: Quantum Immortal Rat contributors

Source: https://github.com/quantum-immortal-rat/Quantum-immortal-rat

## Abstract

Quantum Immortal Rat (QRAT) is experimental research software connecting archived
rat motion, a visual skeleton, classical behavioral branching, and recorded IBM
quantum measurements. This release preserves source code, measurement records,
asset provenance, and verification instructions. It demonstrates software
reproducibility and inspection of a saved two-qubit experiment. It does not
establish a validated animal digital twin, consciousness transfer, biological
immortality, certified randomness, or quantum computational advantage.

## Scope of this release

The software snapshot is the GitHub research release, not an export of production
server settings. The public website can run a different presentation version.
No live animal camera, production database, operator credentials, learned model
checkpoint, or new hardware job is included. The release contains published
reference motion and a licensed artist mesh, not a scan of an individual animal.

## Data and methods

### Archived motion and visualization

The Rat7M reference is Subject 5, Days 1 and 2, Camera 6. Original source
identifiers and checksums are retained in models/rat7m-video-provenance.json.
The export maps millimetres/Z-up coordinates to metres/Y-up using (x,z,-y).
Eighteen surface markers describe head, spine, shoulders, hips and limbs.
Missing coordinates remain missing; short interpolation is distinguished from
recorded samples. No anatomical accuracy score has been established.

The video files encode 120 FPS timing, whereas the source study reports 30 Hz
capture. The project's documented derivative rescales packet timing by four.
The joined archive contains 451,349 frames across two recording days, about
4 hours 10 minutes 45 seconds. This is not an uninterrupted live experiment.
Large original recordings are obtained through the reproduction scripts rather
than treated as newly collected QRAT data.

The Brown Rat mesh by vinish.dev is an artist rig, licensed CC BY 4.0.
Surface markers are not anatomical joint centres. Paw tips, fingers, tail and
parts of body shape are estimates. Retargeting is a visual modification.
For ambiguous roll, the renderer selects a floor-facing belly while preserving
the measured forward direction and pitch. Nearly parallel or collapsed axes
retain the prior reliable orientation. This constraint prevents inverted fits
but cannot reconstruct genuine rolling. It must not be interpreted as a
correction to the source measurements. See docs/ASSETS.md for attribution.

### Classical behavior and lineage

The optional full runtime stores pose references, reviewed labels, model
checkpoints, parent-child lineage and hash-linked events. Learned conditional
activity probabilities are quantized into integer weights totaling 1,000,000;
finite-bit rejection sampling selects actions and observed motion clips.
Independent branches require a trained model, PostgreSQL and unused hardware
measurements. The archived Bell demonstration does not supply those bits.
The release reports no held-out real-animal behavior accuracy, comparison with
a classical baseline, or independent biological validation.

### Quantum measurement record

The bundled record identifies IBM job dce2bq5orb1c738t8q20 on ibm_kingston,
completed on 11 December 2026. Its six settings contain 1,024 shots each:
Z and X same-basis Bell measurements plus four CHSH settings. Circuit sources
are in quantum/circuits/. The record was saved by the project's SDK ingestion
workflow. This package can verify its bytes and internal consistency; it cannot
independently authenticate IBM's backend or the account's job history.

For a setting, E = (N00 + N11 - N01 - N10) / N. The displayed statistic is
S = abs(E00 + E01 + E10 - E11). Recalculation from the saved bitstrings gives
S = 2.68359375, Z agreement = 97.8515625%, and X agreement = 98.14453125%.
All mismatches are retained. The six settings total 6,144 recorded shots.
These are descriptive results for one saved job, not a replication study,
loophole-free Bell test, entropy certificate or quantum advantage benchmark.
Shots are not rat measurements and encode no animal consciousness.

The normalized JSON record has SHA-256:

9f6fe5f3fbabda867e3dbe97f8af2874153a6b4852963f2fe210adfbc6400637

SHA-256 provides integrity relative to these bytes, not an IBM signature.
The independent branch pipeline uses separate Hadamard batches. Its
non-overlapping Von Neumann extraction assumes stationary independent bias;
it does not remove arbitrary correlations or certify adversarial security.

## Reproduction

First extract the source archive. Use Python 3.11 and Node.js 24. No IBM
credentials, database or network requests are needed for this first check:

    python scripts/research_verify.py

The verifier checks the exact saved raw-record hash, six circuit names,
bitstrings and counts, recomputes correlations and agreements, and checks the
bundled marker manifest and each binary part. It also checks the GLB and
reference-video provenance hashes. A failed check exits with an error.

To run frontend and worker checks and create a local build:

    npm ci
    npm test
    npm run build

For Python tests, create a virtual environment and install the documented
dependencies. The learning tests use PyTorch; quantum SDK tests require the
quantum extra. Follow README.md for setup. Then run:

    python -m pytest
    python scripts/verify_assets.py

The default Python test run uses temporary SQLite fixtures. PostgreSQL
transaction checks are a separate validation layer; see the CI workflow and
scripts/test_postgres.py. Do not point tests at a production database.
Submitting new IBM jobs is optional, separately authorized, may use account
quota and will not reproduce identical random bitstrings or device noise.

## Validation and unresolved work

The release preparation runs frontend, worker, Python, build and asset checks.
Machine-readable outcomes are included in validation.json with command exits
and software versions. Passing tests validates software contracts and fixtures,
not scientific claims about a particular rat. Synthetic fixtures remain labeled
and separate from the saved project telemetry.

Not yet established: independent reproduction; pose reconstruction error against
held-out anatomical ground truth; whole-session or animal-held-out behavior
performance; quantitative foot sliding/mesh accuracy; a benefit of quantum
sampling over classical randomness; and biological or consciousness continuity.
Future work should preregister evaluation criteria, use held-out sessions,
include classical baselines, and report failure cases and corrections.

## Rights, ethics, funding and citation

Project source and documentation use the repository MIT license. Third-party
data, video and model files retain their own licenses and attribution; consult
docs/ASSETS.md and models/*provenance.json. This package reports secondary use of
published data and no newly performed animal experiment. It makes no claim of
animal ethics approval for future data collection, institutional affiliation,
external endorsement or awarded grant funding. The QRAT name and token branding
are not evidence of scientific validity; financial claims are outside scope.

Cite the versioned software using CITATION.cff, and separately cite source data
and the model authors. A repository DOI identifies an archived object; it is not
peer review or certification. The record creator is a collective project name;
no individual credential or affiliation is asserted. AI assistance was used to
prepare code, documentation and this release package; no independent expert
review is represented by that assistance.

## References

1. Dunn et al. (2021). Geometric deep learning enables 3D kinematic profiling
   across species and environments. Nature Methods 18, 564-573.
   https://doi.org/10.1038/s41592-021-01106-6
2. Rat7M video and motion capture collection.
   https://doi.org/10.6084/m9.figshare.c.5295370.v3
3. Martinez et al. (2022), eLife 74929, Video 1. Archived reference video,
   not the Rat7M motion source. https://doi.org/10.7554/eLife.74929
4. vinish.dev. Brown Rat, CC BY 4.0.
   https://vinish.dev/free-3d-models/rabbits-mice-and-squirrels#brown-rat
5. Project methods and records: docs/QUANTUM.md, docs/EXPERIMENTS.md,
   docs/CLONING.md and frontend/public/quantum/latest.json in this release.
