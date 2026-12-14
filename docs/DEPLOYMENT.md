# Deployment and operations

## Vercel deployment

The public observation dashboard is hosted at https://immortal-rat.vercel.app.
The physical panel is a camera placeholder with no active broadcast and no
prerecorded playback. The digital panel replays archived Rat7M 3D motion on the
licensed rig; it is not synchronized to a live animal. The dashboard also includes
verified project charts and a read-only server-side IBM reader.
Existing archived media reproduction/staging remains available for research;
those files are not loaded by the physical panel.
IBM refresh runs on demand and caches reads for 30 seconds. It never submits a
job. It only displays newly completed six-setting jobs tagged
`IMMORTAL-RAT-TELEMETRY-v1`; unrelated IBM experiments remain separate.

Production Secrets configured in the Vercel project are `IMMORTAL_IBM_API_KEY`,
`IMMORTAL_IBM_INSTANCE` and `IMMORTAL_IBM_PLAN`. None uses a `VITE_` prefix or is
bundled into public files. Do not upload the local `.env`, PostgreSQL connection
URL, publisher credentials or operator token to the static public directory.

To reproduce the deployment:

```powershell
npm run build
.\.venv\Scripts\python.exe scripts\prepare_vercel.py
vercel link --yes --project immortal-rat --cwd .data\vercel-release
# Configure the three production Secrets through Vercel or stdin, then:
vercel deploy --prod --yes --cwd .data\vercel-release
```

The staging script uses an explicit public-file allowlist and checksum-verifies
the video. `.vercelignore` excludes environment files. Python 3.12 and a slim
Qiskit SDK function serve `/api/health`, `/api/telemetry` and
`/api/telemetry/raw`. A verified QRAT record is bundled into the browser and
function package. The raw endpoint retains it through cold starts and outages;
live refreshes replace it only after passing integrity validation.

Persistent specimen operations (learning, cloning, independent behavior and
hardware-batch submission) still require the full FastAPI service, PostgreSQL,
artifact storage and worker described below. `/api/health` declares
`specimen_runtime: false`, and unsupported operator calls return an explicit
503. Connect a separate HTTPS runtime through Operator connection once hosted.
No untrained behavior is presented as working merely because the site is live.

The shared session clock is `models/observatory.json`. Its epoch is copied into
the Vercel function package by `prepare_vercel.py`. Preserve this file across
releases; resetting it intentionally starts a new observatory session.

## Full stack

Run commands from the project directory or set `IMMORTAL_PROJECT_ROOT` to its
absolute path. The API resolves licensed assets, observatory configuration and
built frontend against this root even when Python code is installed into
site-packages. The Docker backend uses `/app` as its working directory.

Use `docker compose up --build -d` after replacing `.env.example` placeholders.
Compose runs PostgreSQL 18, a non-root Python API, one non-root Python worker and
an Nginx frontend/proxy. PostgreSQL and storage are separate persistent volumes.
Only the web port is bound, to `127.0.0.1:8080` by default. A production TLS
reverse proxy must expose the intended host explicitly; configure allowed origins
to that exact HTTPS origin. Do not publish a database port.

The API checks production settings: PostgreSQL/psycopg, a unique 32+ character
operator token, explicit CORS origins, hardware-only quantum mode and a current
Alembic schema. Credentials are backend environment variables. Use a secret manager
for remote deployment; never embed IBM or operator keys in the JS build.

The frontend can be hosted separately (including a private Sites deployment), but
the Python API, worker and PostgreSQL require a compatible server/container host.
Sites' static frontend hosting is not presented as hosting the Python backend.
Use an HTTPS API URL in the connection dialog; browsers block mixed-content HTTP
requests from hosted HTTPS pages. The hosted frontend can still inspect authorized
local video and pose without sending those files to its static host.

## Versioned database

```sh
alembic upgrade head
```

The initial revision freezes the table/index/foreign-key definitions. Back up before
future migrations. API and worker refuse outdated production schemas. Development
tests can initialize isolated schemas directly. Do not run a schema downgrade on a
live specimen store without an explicit recovery plan.

## Worker behavior

Run one `python -m backend.worker` process. It processes persisted training requests,
submits/polls IBM jobs, evaluates due independence events and advances due Immortal
specimens. The API remains responsive during training. Restarted training tasks
are marked failed rather than silently re-executed. Hardware submission uses
reconciliation tags; do not submit replacements before inspecting IBM Workloads.
SDK exception contents are not displayed, because they may contain credentials.

This release intentionally does not claim a distributed multi-worker scheduler.
The single worker uses PostgreSQL atomic transactions for specimen generation,
and WebSocket snapshots read the same shared database.

## Media and limits

- Video upload and URL import are disabled in the observation edition.
- Pose JSON limit: 64 MB by default.
- Imported URLs require explicit trusted-host allowlisting, HTTPS/443, public
  address checks and no redirects. Apply egress restrictions as an additional
  deployment boundary; do not allowlist attacker-controlled hosts.
- Media URLs expire after 15 minutes and support range requests. Refresh the
  overview/reselect a recording if its media link has expired.
- Access logs omit query arguments, keeping signed media capabilities out of logs.
- No endpoint serves arbitrary storage paths or returns IBM credential values.

## Backups and restore

Back up PostgreSQL and the storage volume together; checkpoints and raw records
are referenced by the database. Record a backup time and hashes. Test restoring
to an isolated environment, then run specimen event-chain verification, raw-result
hash verification and checkpoint hash validation before resuming generation.
Never reuse already-consumed measurement rows after a partial restore.

## Native Windows development

`scripts/start_local_postgres.py` owns only `.data/postgres` and port 55439. It uses
SCRAM and a non-superuser application role. To stop that project cluster:

```powershell
& 'C:\Program Files\PostgreSQL\18\bin\pg_ctl.exe' -D .data\postgres stop -m fast
```

Stop the project's API and worker terminals separately. This command does not
target a system PostgreSQL service. `.data/local-postgres-credentials.json` and
`.env` are private local files excluded from Git and deployment archives.

## Verification limits

The repository includes automated unit, API, SDK-contract and actual PostgreSQL
tests plus CI. An environment without Docker cannot validate a container launch;
native runtime checks do not substitute for a container smoke test. Browser/GPU
visual QA should include video playback, aspect-ratio overlay alignment, pause,
seek, rig orientation, material modes, camera orbit/zoom, mobile layout, keyboard
access, curated footage and WebSocket reconnection before a public production launch.
