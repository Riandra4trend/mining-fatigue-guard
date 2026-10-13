# Mining Fatigue Guard

Haul-truck operators in Indonesian open-pit coal mines drive 10 to 12 hour shifts, many of them at night. Microsleeps and lapses (eyes off the road, a phone in the hand, speeding on a ramp, stopping where a loaded truck can hit you) cause serious incidents, and the supervisors in the control room cannot watch every cab. This prototype puts the decision in the cab, where a camera agent sounds the alarm as soon as the eyes have stayed closed for half a second, and gives the control room one live queue where every alarm is seen, acknowledged with an action, and never lost when the pit network drops.

It is a working prototype on synthetic data: no real camera, operator, truck or site has been involved. `docs/status.md` says exactly what is built, tested and not validated.

![Live control room](docs/screenshots/01-live-control-room.png)

## What it does

- **In the cab** (`edge/`): face landmarks from MediaPipe Face Landmarker or a synthetic stream; eye and mouth aspect ratios and head pose (`solvePnP`); a per-operator baseline calibrated at shift start and frozen for the shift; PERCLOS over a sliding window, blink duration, microsleeps (eyes closed 0.5 s or more), yawning, nodding off, eyes off the road for 2 s; phone use from a YOLOX-Nano ONNX detector; zone speed limits, grade-corrected harsh braking and stops in no-stop zones from GNSS and accelerometer telemetry; a NORMAL, CAUTION, ALARM state machine with hysteresis that turns each spell into one episode; the cab alarm (speaker, terminal or a GPIO-style stub); a SQLite store-and-forward outbox with idempotency keys and backoff; heartbeats; a debug viewer
- **At the site** (`central/`): device-authenticated, idempotent ingest that rebuilds one alert per episode; the alarm queue; acknowledgement with who, when and the action taken; re-alarm on escalation; time-limited shelving of nuisance alarms; fleet status from heartbeats; a per-shift report by hour of shift and by operator; versioned thresholds served to the cabs; retention; WebSocket push
- **In the control room** (`dashboard/`): the live alarm queue (unacknowledged critical alarms blink), an SVG pit map with zones and trucks, the truck list, the acknowledge and shelve dialogs with the signal trace around the event, an alert detail page, the shift report, fleet health and a threshold editor, in English and Bahasa Indonesia, from 390 px phones to 1440 px desktops
- **For the demo and the tests** (`simulator/`): ten synthetic trucks on an invented open-pit coal mine, "Pit Bukit Merah", with operators who blink, glance at mirrors, talk, yawn, grow drowsy, doze off, look down and pick up a phone, haul cycles with speeding, hard braking and a stop on the ramp, and pit coverage gaps

## Screens

Captured with Playwright from the running demo at 1440 x 900, on synthetic data (`npm run screenshots`):

- `docs/screenshots/01-live-control-room.png`: the live alarm queue with two unacknowledged critical alarms (a head nod and a stop in a no-stop zone), an overspeed warning, a shelved camera fault, the pit map and the trucks
- `docs/screenshots/02-acknowledge-alarm.png`: acknowledging the head nod, with the suggested response, the 12 s signal trace from the cab and the action taken
- `docs/screenshots/03-alert-detail.png`: one alert with its causes, signal trace, measurements and episode timeline
- `docs/screenshots/04-shift-report.png`: the night shift by hour of shift and by operator, with the response figures
- `docs/screenshots/05-fleet-health.png`: heartbeats, link state (one truck out of coverage), open and shelved alarms, the outbox backlog and the configuration and agent version of each cab

## Architecture

```
cab agent (per truck)                        central API (site server)              dashboard
camera -> landmarks -> fatigue + phone rules  POST events (idempotent)  ---------->  alarm queue, pit map,
GNSS + IMU -> zone, speed, braking rules  ->  POST heartbeat (latest)      WebSocket  trucks, alert detail,
state machine -> cab alarm (no network)       GET config (versioned)    <----------  shift report, thresholds
episodes -> SQLite outbox -> HTTP uplink      alerts, acks, shelving, reports, retention (SQLite)
```

The cab never waits for the network to warn the operator; the network only decides how soon the control room sees it. `docs/architecture.md` describes the components, the data flow and the reasons behind each decision; `docs/api.md` lists the endpoints; `docs/design-system.md` the "Control room" design; `docs/privacy.md` what leaves the cab and how long anything is kept.

| Path | Holds |
| --- | --- |
| `contracts/guard_contracts/` | Events, heartbeats, thresholds, the alarm catalogue, site geometry, the log schema, the version |
| `edge/edge_agent/` | The cab agent |
| `central/central_api/` | The central API |
| `simulator/fleet_sim/` | The synthetic fleet, the demo and the evaluation |
| `dashboard/` | The control-room dashboard |
| `e2e/` | Simulator through the edge pipeline to the central API |
| `scripts/` | Model download, repository text checks |

## Run it on Windows

Requirements: Node 24, npm 11 and [uv](https://docs.astral.sh/uv/). uv installs Python 3.12 (pinned in `.python-version`). `make` is optional: every target is an npm script.

```powershell
uv python install 3.12
npm run setup            # uv sync (Python workspace) and npm ci (dashboard)
npm run models           # optional: MediaPipe Face Landmarker and YOLOX-Nano into models/ (about 7 MB)
```

The demo runs the central API and a simulated fleet in one process. It first replays the shift so far ("backfill") and then keeps the fleet live in real time. In the first minutes of the live part a short script gives the control room something to act on: a nodding microsleep, a phone in the hand, a look down, a speeder, a stop on the ramp and a camera that keeps losing its operator.

```powershell
npm run demo -- --backfill-minutes 120 --live-minutes 120   # central API on http://127.0.0.1:8000
npm run dashboard                                            # second terminal: http://localhost:5173
```

Sign in with the demo access code `demo-supervisor-ana` (a second supervisor uses `demo-supervisor-ana-2`). These demo codes are hashed into the local SQLite database by the demo; any real use sets `CENTRAL_DEMO_SUPERVISOR_TOKEN` and `CENTRAL_DEMO_DEVICE_TOKEN_PREFIX` (see `.env.example`). If port 8000 is taken, pass `--port 8010` to the demo and set `$env:VITE_CENTRAL_URL = "http://127.0.0.1:8010"` before `npm run dashboard`.

Other entry points:

```powershell
npm run central          # central API alone (uses data/central.db)
npm run seed             # create the demo roster, devices and supervisor codes
npm run simulate         # a live fleet against a running central API
npm run edge             # one cab agent on the synthetic stream against the central API
npm run edge -- --source webcam --show   # a real webcam with MediaPipe (needs npm run models)
npm run viewer           # the cab debug viewer on the synthetic stream
```

## Test it

```powershell
npm run test             # pytest (contracts, edge, central, simulator, end to end) then Vitest
npm run lint             # Ruff, the repository text rules, Biome
npm run typecheck        # mypy strict and tsc
npm run build            # production build of the dashboard
npm run ci               # all of the above plus the compose file check
npm run evaluate         # synthetic evaluation, written into docs/status.md
npm run screenshots      # docs/screenshots from a running dashboard (Playwright)
```

Tests need no Docker, GPU, model file or API key. The two tests that use a real model file are skipped when it is missing. `docker-compose.yml` describes a container demo (central API, simulator, dashboard behind nginx on port 8080); `npm run compose:check` validates it without starting anything.

## Status

On synthetic data (8 synthetic operators, 15 microsleeps each, 15 fps), the calibrated pipeline detected 120 of 120 microsleeps with a median latency of 0.55 s from the moment the eyes were 80 percent closed, and raised no false microsleep in 8 hours of normal driving, where a fixed EAR threshold of 0.20 raised 95. These numbers describe the logic on clean synthetic landmarks only. Real cameras, faces, night-time infrared images, cab vibration and real fatigue have not been tested; see `docs/status.md`. On 2026-10-14, `npm run ci` passed with 176 Python tests and 53 dashboard tests.

## Models and licences

| File | Source | Licence |
| --- | --- | --- |
| `models/face_landmarker.task` | MediaPipe Face Landmarker, float16 bundle version 1 | Apache License 2.0 |
| `models/yolox_nano.onnx` | YOLOX-Nano (COCO), YOLOX release 0.1.1rc0 | Apache License 2.0 |

`scripts/download_models.py` pins both by SHA-256. Ultralytics YOLO weights are not used because they are AGPL-3.0. The Face Mesh model card lists life-critical decisions as out of scope, which is one more reason this is a prototype.

All names, trucks, devices and the mine in this repository are fictional.
