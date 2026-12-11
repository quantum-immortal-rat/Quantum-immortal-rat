# Architecture

```mermaid
flowchart LR
 V[Authorized prerecorded video] --> O[Offline OpenCV + DLC / SLEAP]
 O --> P[Timestamped measured 2D pose]
 P --> M[Video-time mirror and estimated skeletal lifting]
 P --> T[Reviewed labels + PyTorch GRU training]
 T --> C[Hashed checkpoint / holdout metrics / observed clips]
 Q[IBM physical QPU] --> R[Raw job record / SHA-256 / timestamps]
 R --> E[Hadamard-only Von Neumann extraction]
 E --> B[PostgreSQL finite bit buffer]
 C --> S[Conditional behavior distribution]
 B --> S
 S --> A[Atomic specimen decision + consumed bit IDs]
 A --> H[Persistent clone state and hash-linked history]
 H --> W[FastAPI + authenticated WebSocket snapshots]
 W --> F[React Three Fiber laboratory interface]
```

## Processes and boundaries

- `frontend/`: React/Vite/Three.js. Reads video timestamps, interpolates short
  pose gaps, projects image coordinates to an explicitly estimated ground plane,
  and retargets measured paws/head/tail to a licensed skinned GLB rig. No idle
  clip is passed off as observed behavior. The camera follows translation while
  retaining user orbit and zoom control.
- `backend/`: authenticated FastAPI resources and PostgreSQL state. Authorized
  media uses expiring HMAC links; pose, raw quantum and event downloads are
  integrity checked. SQLite is development-only.
- `vision/`: offline tracker adapters, actual video metadata, finite-confidence
  filtering, smoothing and bounded interpolation. Trained trackers are external
  prerequisites; inferred depth is not labeled measured.
- `behavior/`: GRU learning and safe, hash-checked `weights_only=True` loading.
- `quantum/`: explicit-instance IBM hardware SDK adapter and finite sampling.
- `backend.worker`: one process for persisted training tasks, hardware submission
  and polling, conditional independence events and specimen decisions.
- `verification/`: canonical JSON, SHA-256 result hashes, timestamped linked
  events and offline consistency checks.

## Modes

**Mirror:** uses the video playback timestamp and imported matching pose. With
no pose, the reference rig is static and labeled untracked. Occluded landmarks
are missing, interpolated only over short gaps, or held at the last displayed rig
pose rather than assigned fabricated measurements.

**Learning:** permits annotation and actual worker training. Forecasting requires
a trained model. The `/predict` endpoint uses measured history up to the selected
video timestamp; forecasts are labeled predicted, not observed.

**Immortal:** model probabilities sample a state using consumed hardware bits.
Another hardware draw chooses an observed training-partition motion segment of
that state. It is placed in the virtual arena and its features extend the
specimen's temporal context. This version is conditional motion-segment synthesis,
not a high-fidelity musculoskeletal simulator or unrestricted neural pose decoder.
No generic walk/run/groom/sleep animation loop substitutes for missing data.

**Clone:** creates a separate specimen and immutable origin event referencing the
parent's history head. It copies learned context and position but not an active
motion loop or a consumed stream. Each clone can independently enter Mirror,
Learning or Immortal Mode. Independent samples can still produce the same state;
independence is not a promise that every visible action differs.

## Atomicity and persistence

Each generated decision locks its specimen row and available measurement rows.
PostgreSQL `FOR UPDATE SKIP LOCKED` prevents simultaneous consumers from reusing
rows. Selection, every consumed/rejected draw's bit IDs, state update, event
sequence and event hash commit together. Insufficient entropy rolls the entire
decision back. A separate transaction records a pause; no partial bit spend is
hidden. Pausing retains the last motion/state instead of generating a fallback.

The initial schema is an Alembic revision. Production requires migrations to be
current before API/worker startup. Run one worker per deployment; this release
does not claim a distributed multi-worker training scheduler.

## Digital independence

A scheduled event is evaluated once by the worker. If a model and hardware bits
are available, mode changes and a preserved-state digest are recorded. If not,
Mirror Mode remains active and a blocked event is recorded. There is no theatrical
countdown that pretends the transition succeeded. Reschedule explicitly after
fixing prerequisites.
