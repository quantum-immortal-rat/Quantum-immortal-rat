# Quantum Immortal Rat ($QRAT)

**An autonomous digital colony and a research testbed for general intelligence.**

QRAT studies what happens when digital agents share a world, act on persistent
goals, and pass information to one another. The hosted colony advances on a
schedule. Residents take turns, respond to their neighbors, and change shared
resources inside the simulation.

[Watch the Living Colony](https://qrat.life/colony?view=life) ·
[Explore Colony After Hours](https://qrat.life/colony?view=overnight)

## What to watch

- **Shared decisions.** Residents act on the colony's current state, and later
  turns can respond to what earlier agents did.
- **Handoffs you can replay.** A scout plans a route through South District. A
  follower receives the waypoints and attempts the route. Watch the result from
  street level, overhead, or on the route map.
- **Traceable behavior.** Rat7M motion supplies a measured reference. Saved IBM
  hardware measurements can be traced to the replay decisions that use them.

The next research question is whether a new digital rat can inherit learned
traits from a predecessor and keep using them when its surroundings change.
Testing that across several generations and habitats would show which traits
transfer and which depend on the original environment.

## Research source

This repository covers the reproducible observation and branching pipeline
behind QRAT, including timestamped rat motion, conditional behavior models, and
auditable branches sampled with IBM quantum measurements.

**Observatory:** https://qrat.life

**Source:** https://github.com/quantum-immortal-rat/Quantum-immortal-rat

The preserved object is a computational state: a measured motion history,
model checkpoint, branch lineage, generated decisions and their source records.
The system does not demonstrate consciousness transfer, biological immortality,
quantum state cloning, or a quantum computational advantage.

## Runtime capability matrix

| Capability | Public Vercel observatory | Full FastAPI + PostgreSQL + worker |
|---|---|---|
| Live physical camera | Placeholder; no broadcast configured | Requires an actual camera integration |
| Archived Rat7M motion and licensed rig | Measured reference replay | Available after media reproduction |
| Body, head and limb synchronization | Published 3D markers, with gaps | Same reference; imported 2D poses supported |
| Session and playback after refresh | Shared persistent epoch | Same clock contract |
| IBM connection / project telemetry | Server-only, read-only SDK | Read-only connector and worker |
| Clone cohorts / lineage / audit bundles | Requires connected HTTPS runtime | Implemented and tested |
| Conditional learned behavior | Requires trained checkpoint | Worker training from reviewed labels |
| Hardware-sampled branch decisions | Requires connected runtime | Finite Hadamard bits, atomic consumption |

The public deployment does not host PostgreSQL, model training or the persistent
specimen worker. `/api/health` exposes those capabilities explicitly. No trained
checkpoint is prefilled. A verified QRAT hardware experiment is bundled so its
charts survive refreshes, cold starts and IBM outages. See the actual results in
[EXPERIMENTS.md](docs/EXPERIMENTS.md). No unrelated reference data is substituted.

## Architecture

```mermaid
flowchart LR
  Video[Licensed recording] --> Pose[Timestamped measured pose]
  Pose --> Viewer[Video-time rig retargeting]
  Pose --> Labels[Reviewed behavioral intervals]
  Labels --> GRU[PyTorch GRU / held-out evaluation]
  GRU --> Model[Hashed checkpoint and observed motion clips]
  IBM[IBM physical QPU] --> Raw[Raw shots / counts / job ID / SHA-256]
  Raw --> Extract[Hadamard-only finite extraction]
  Extract --> DB[(PostgreSQL measurement rows)]
  Model --> Fork[Immutable parent snapshot / clone cohort]
  Fork --> Decision[Conditional state and clip selection]
  DB --> Decision
  Decision --> Commit[Atomic bit spend / state / hash-linked event]
  Commit --> Audit[Offline exact decision replay]
```

## What makes a branch reproducible

A clone inherits only classical history, position, behavior and model/video
references. Its origin event commits the parent history head, parent sequence,
canonical state digest and model digest. Active motion, decision IDs and consumed
entropy are excluded. Cohorts contain 1?16 branches and use an idempotency key:
retrying the same request returns the same cohort; changing its arguments is a
conflict. A parent fork event links every child.

For an independent decision, the GRU predicts a conditional activity
probability vector. Largest-remainder quantization produces integer weights
summing to 1,000,000. Rejection sampling consumes a finite hardware-bit stream to
select the activity and one observed training clip. PostgreSQL locks the specimen
and unused measurement rows with `FOR UPDATE SKIP LOCKED`. Every drawn bit,
including rejected draws, commits with the new state and event, or the entire
decision rolls back. There is no PRNG or simulator fallback.

Audit bundles contain events, extraction provenance, exact raw hardware records
and sampler parameters. The verifier reconstructs extraction, checks count/memory
consistency and hashes, detects reused measurements, and replays both draws.
See [the cloning protocol](docs/CLONING.md) and [quantum methodology](docs/QUANTUM.md).

## Observation data

The physical panel is a live-camera placeholder. No prerecorded video is played
or presented as live. The digital reference independently replays archived motion;
it is not a live digital twin. Quantum charts describe separate completed QPU
experiments and do not measure biological quantum effects.

The archived reference uses Rat7M Subject 5 / Days 1 and 2 / Camera 6: 130 unique source
segments, approximately 4 hours 10 minutes 45 seconds before the program repeats.
The source MP4s are encoded with 120 FPS timing, but the original study documents
30 Hz capture. Packet timestamps and durations are multiplied by four to restore
that documented timing. All 451,349 original frames are retained without
re-encoding, at 1328 x 1048. The timing reference and distinction between encoded
and capture rates are preserved in `models/rat7m-video-provenance.json`.

The archived dataset is QRAT / ARENA-06. Each recording day stays in original frame order,
and its boundary is identified by the session label. Motion parts load successively, and the archive clock wraps to its beginning. Refreshes use the
shared program phase. The digital rat now fits 18 published 3D surface markers
on its head, spine, shoulders, elbows, distal arms, hips, knees and shins at the
archive's 30 Hz clock. Root height, upright posture, head orientation and four limb
chains follow the measured 3D data. Missing points remain missing; missing torso
frames retain the last fitted pose. There is no generated walk or idle loop.

MATCH uses the original camera intrinsics/extrinsics and source-image aspect;
turn it off to orbit the model. MARKERS displays the measured points and links.
The artist mesh is fitted to surface markers; it is not a scan of this rat.
Anatomical joint centres, paw tips/fingers and tail shape remain estimates.
Optical lens distortion is not applied to the matched render. Pixel-perfect
appearance and unmeasured movements are not claimed. Source rights, hashes and
attribution are in [ASSETS.md](docs/ASSETS.md) and `models/`.

The elapsed session and playback phase use `models/observatory.json`, not page
mount time. `/api/observatory` supplies server time; the browser uses a monotonic
clock between synchronizations and retains a local fallback anchor. Refreshing
or reopening the page does not create a new observatory session.

## Local setup

Use Python 3.11, Node 24 and PostgreSQL 18 (or Docker Compose). `package-lock.json`
locks JavaScript; tested Python direct versions are in `requirements.lock`.

```sh
python -m venv .venv
# Activate the environment for your shell.
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e '.[dev,learning,quantum]'
npm ci
npm run build
```

Copy `.env.example` to `.env`. Configure a PostgreSQL URL and a unique operator
token of at least 32 characters. Configure IBM credentials only if using hardware.
Keep `.env`, `.data`, private recordings and model checkpoints out of Git.

```sh
alembic upgrade head
uvicorn backend.app:app --host 127.0.0.1 --port 8000 --no-access-log
# Separate terminal:
python -m backend.worker
```

On Windows with PostgreSQL 18 installed, `scripts/start_local_postgres.py` creates
only a project-owned cluster on port 55439 and generates local credentials.
`Start-ImmortalRat.cmd` resumes that database, the API, worker and read-only IBM
refresh using the saved configuration. It submits no hardware job.

Docker alternative: set `POSTGRES_PASSWORD` and `IMMORTAL_API_TOKEN` in `.env`,
then run `docker compose up --build -d` and open http://localhost:8080.

Reproduce the long video and measured reference pose (requires FFmpeg and source
downloads):

```sh
python scripts/reproduce_rat7m.py
python scripts/prepare_rat7m_pose.py
python scripts/prepare_rat7m_3d.py
```

The checksum-verified long video stays in `.data/`; it is served separately from
GitHub source. See [deployment](docs/DEPLOYMENT.md) for persistent volume setup and
Vercel's isolated public release staging.

## Real branch workflow

1. Register the checksum-verified recording and import its matching pose.
2. Save human-reviewed activity intervals. Marker coordinates alone are not
   behavioral labels.
3. Queue worker training and inspect held-out metrics. No accuracy is fabricated.
4. Submit an operator-authorized Hadamard batch to your configured IBM instance.
   Wait for actual completion and extraction; Bell/CHSH data cannot fund branches.
5. Create a mirror cohort or request independent branches once a model and enough
   unconsumed hardware bits exist.
6. Export each branch audit and verify it offline.

```sh
python scripts/clone_cohort.py --parent SPECIMEN_ID --count 4 --mode mirror
python -m verification.verify --bundle branch-audit.json
```

For exact authenticated request contracts see [API.md](docs/API.md), the generated
[OpenAPI schema](docs/openapi.json), and [CLONING.md](docs/CLONING.md).

## Verification

```sh
pytest
python scripts/test_postgres.py
npm test
npm run build
python scripts/verify_assets.py
```

CI runs frontend checks, migration checks, isolated API tests, real PostgreSQL
transaction tests and asset validation. Quantum SDK and entropy fixtures in tests
are explicitly synthetic and never displayed as research results. A passing
contract test is not a completed IBM hardware experiment. Browser/GPU inspection
and container launch require their respective environments.

## Repository map

| Path | Responsibility |
|---|---|
| `frontend/src/` | Observatory clock, measured pose sampling, rig and charts |
| `backend/` | Authenticated API, cohort snapshots, persistence, worker |
| `behavior/` | Training, chronological splits, conditional inference |
| `quantum/` | IBM adapter, extraction, rejection sampler, telemetry validation |
| `verification/` | Canonical hashing, event chains, raw-record and branch replay |
| `vision/` | DLC/SLEAP import, smoothing and explicit missing landmarks |
| `deploy/vercel/` | Slim server-side read-only IBM functions |
| `tests/` | Integrity, rollback, disjoint consumption and SDK contracts |

Code is MIT licensed. The third-party video and rat model retain their CC BY 4.0
licenses and attribution. See [security](SECURITY.md),
[contributing](CONTRIBUTING.md), and [reproducibility](docs/REPRODUCIBILITY.md).

### Orientation fitting limits

The display resolves ambiguous marker-derived roll by keeping the belly oriented
toward the floor while preserving the measured forward direction and pitch.
Collapsed or nearly parallel marker axes retain the previous reliable rotation.
This visual constraint does not alter source measurements or reconstruct genuine
rolling behavior. Rearing remains supported.

## Research release

See [the research report](docs/RESEARCH-PACKAGE.md) for methods, scope, limitations
and offline reproduction. The release is experimental software, not peer reviewed.
Run `python scripts/research_verify.py` for offline checks without credentials.
