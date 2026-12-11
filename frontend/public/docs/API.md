> Observation edition: video upload (POST /api/videos) and URL import
> (POST /api/videos/import) have been removed. Only the curated original recording
> can be registered with POST /api/videos/reference. Scientific pose/annotation
> ingestion remains an operator API, with no upload controls on the website.

# Public API

FastAPI serves interactive OpenAPI documentation at `/docs` and schema at
`/openapi.json`. Except health and signed media URLs, HTTP resources require
`Authorization: Bearer <IMMORTAL_API_TOKEN>`. The token is an operator credential;
this release is a single-operator laboratory, not a multi-tenant public upload
service. Never expose write endpoints as anonymously trusted input.

| Method / path | Function |
|---|---|
| GET `/api/health` | Service, database and hardware-only mode |
| GET `/api/observatory` | Public persistent epoch, server time, duration and video hash |
| GET `/api/overview` | Actual persisted specimens, videos, pose/model manifests, jobs, tasks, events, buffer size |
| POST `/api/specimens` | Create a specimen with `name` |
| POST `/api/specimens/{id}/clone` | Independent clone ID, history and stream namespace |
| POST `/api/specimens/{id}/clones` | Atomic idempotent cohort: `count`, `name_prefix`, `mode`, `request_id` |
| GET `/api/specimens/{id}/lineage` | Root-to-branch ancestry and origin snapshots |
| GET `/api/specimens/{id}/audit-bundle` | Events, raw records, bit provenance and exact replay verification |
| POST `/api/specimens/{id}/mode` | `mode`: mirror, learning, immortal; optional `model_id` |
| POST `/api/specimens/{id}/video/{video_id}` | Attach an observed recording |
| GET `/api/specimens/{id}/predict?at=SECONDS` | Model forecast from measured history, no quantum spend |
| POST `/api/specimens/{id}/step` | Attempt one due independent decision, atomically consuming hardware bits |
| POST `/api/specimens/{id}/independence` | Schedule `{ "at": UNIX_UTC_SECONDS }` |
| GET `/api/specimens/{id}/verification` | Linked event history and measurement-consumption consistency |
| POST `/api/videos/reference` | Register the included, checksum-verified CC BY laboratory video |
| GET `/api/media/{video_id}` | Video range responses; requires expiring `expires` and HMAC `signature` query parameters |
| POST `/api/videos/{id}/poses` | Validated `immortal.pose/v1` JSON matching the source video hash |
| GET `/api/poses/{id}` | Integrity-checked pose download |
| PUT `/api/videos/{id}/annotations` | Replace `{intervals:[{start,end,state,reviewed}]}`; no overlaps |
| GET `/api/videos/{id}/annotations` | Saved intervals |
| POST `/api/models/train` | `{video_ids, specimen_id?, name?, epochs?, window?}`; real worker task |
| GET `/api/models/{id}/metrics` | Actual held-out metrics |
| POST `/api/quantum/jobs` | `{kind:"hadamard"|"bell",qubits,shots,backend?}`; new physical hardware request |
| GET `/api/quantum/jobs/{id}/raw` | Exact stored raw record with `X-Content-SHA256` |
| GET `/api/quantum/consumption` | Extracted-bit IDs, job IDs, raw provenance and consuming specimen/decision |

Immortal Mode requires an attached trained model and sufficient buffered hardware
bits. It never becomes a simulation when prerequisites are absent. An exhausted
decision returns `{paused:true,reason:...}` and records a pause without partial
bit consumption. Only one outstanding hardware request is accepted, preventing
accidental button-click duplication.

## WebSockets

Connect to `/ws` from an explicitly allowed origin. The first message within five
seconds is `{"token":"<operator-token>"}`. The server then sends a current database
snapshot every second. The API token is not placed in the WebSocket URL. It is not
an IBM credential. A disconnected socket is labeled disconnected by the UI.

## Example requests

```sh
curl http://127.0.0.1:8000/api/health
curl -H "Authorization: Bearer $IMMORTAL_API_TOKEN" http://127.0.0.1:8000/api/overview
```

For scripts, read credentials from an environment or secret manager. Do not put
literal secrets in shell history, committed examples, notebook outputs or URLs.
Uploaded filenames are replaced with server-generated UUID names; arbitrary file
system paths cannot be fetched through the API.
