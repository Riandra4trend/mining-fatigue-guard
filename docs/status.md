# Status

Prototype. Everything below was built and run on synthetic data on one Windows development machine. No real cab, camera, operator, truck, network or site has been involved, and no number here describes real-world performance.

## Implemented

- Cab agent: frame sources (webcam and video through OpenCV, a synthetic landmark stream), MediaPipe Face Landmarker (Tasks API, video mode) behind a `LandmarkProvider` interface, EAR, MAR and head pose (`solvePnP`, SQPnP), per-operator calibration frozen for the shift with a drift check against the stored baseline, eye closure with hysteresis and threshold crossings interpolated between frames, blink rate and slow blinks, time-weighted PERCLOS, microsleeps raised while the eyes are still closed, yawning, nodding off, eyes off the road, operator not visible, phone use from YOLOX-Nano (ONNX Runtime) or a synthetic detector
- Compliance on telemetry: zone membership with a GNSS accuracy gate and an exit buffer, zone speed limits, harsh braking and acceleration corrected for the ramp grade and confirmed by GNSS speed, stops in no-stop zones
- Alarm: NORMAL, CAUTION, ALARM state machine with hysteresis, minimum durations and cooldowns; one episode per spell with an occurrence count; cab outputs for a Windows speaker, a terminal and a GPIO-style stub; an on-screen debug viewer with landmarks, signals, the state and detected phones
- Delivery: SQLite outbox (write-ahead log, full sync) with idempotency keys, sequence numbers that survive restarts, priorities, exponential backoff with jitter, dead letters, batch splitting on validation errors and pruning of confirmed events; heartbeats; configuration polling with an ETag
- Privacy: no frame leaves the cab; events carry numbers and a 12 s signal trace; snapshots only under the site policy (off by default, face-blurred, or evidence)
- Central API: hashed device and supervisor tokens, per-event validated idempotent ingest, one alert per episode rebuilt from its events in cab order, late-delivery marking, the alarm queue, acknowledgement with actions and notes, re-alarm on escalation, time-limited shelving with automatic expiry, fleet status with online, delayed and offline links, the shift report by hour of shift and operator with ISA-18.2 figures, versioned and bounded thresholds, retention, WebSocket push, one error envelope
- Dashboard: sign-in, live alarm queue with acknowledge and shelve dialogs, SVG pit map, truck list, alert detail with signal trace and timeline, fleet health, shift report with charts, threshold viewer and editor, system status, English and Bahasa Indonesia, loading, empty and error states, 390 to 1440 px layouts
- Simulator: ten synthetic trucks and operators on an invented mine, behaviour with ground truth, haul cycles, coverage gaps, a demo that replays the shift so far and then runs live, a demo control room that acknowledges and shelves, the synthetic evaluation below
- Operations: `GET /health` on the central API, the cab agent and the dashboard with the product version; JSON logs with redaction; Dockerfiles and a compose file (validated, never started here); a CI workflow (written, never run here)

## Tested, and how

Run locally with `npm run ci` on 2026-10-14: 176 Python tests (pytest) and 53 dashboard tests (Vitest) passed and none was skipped, with both model files downloaded; Ruff, the repository text rules, Biome, mypy strict, tsc, the production build and the compose file check were clean. The automated tests cover:

- Signal math against geometry with known answers: EAR and MAR formulas, scale invariance, head pose recovered from rendered faces within 0.05 degrees, under landmark noise within 5 degrees at the 95th percentile (`edge/tests/test_signal_math.py`)
- Calibration across eye shapes, camera angles and distances, rejection of missing faces and implausible ratios, drift detection (`edge/tests/test_calibration.py`)
- Eye closure hysteresis, microsleep timing, the same microsleep decision at 10, 15 and 30 fps, blink statistics, PERCLOS weighting, coverage and eviction (`edge/tests/test_closure_perclos.py`); head pose rules and yawning (`edge/tests/test_head_and_yawn.py`)
- State machine hysteresis, minimum durations, one alarm per episode, cooldown reopening, escalation (`edge/tests/test_alarm_state.py`); cab outputs (`edge/tests/test_cab_outputs.py`)
- Geofences, speed rules, grade-corrected harsh braking, no-stop stops (`edge/tests/test_compliance.py`)
- Outbox idempotency, restarts, priorities, backoff, settlement of accepted, duplicate and rejected events, retries on 5xx, 401 and 429, batch splitting, the delivery thread (`edge/tests/test_outbox_uplink.py`, `edge/tests/test_agent_worker.py`)
- YOLOX decoding on hand-built tensors, the real model on an empty frame when downloaded, the phone rule on imperfect detections (`edge/tests/test_objects.py`)
- The whole cab pipeline on synthetic streams: microsleep latency, no false alarms in normal driving, narrow eyes, calibration during a microsleep, a drowsy calibration, compliance episodes, phone use, live threshold changes (`edge/tests/test_pipeline.py`, `edge/tests/test_pipeline_phone_config.py`)
- Central ingest, idempotency, validation per event, late and out-of-order delivery, heartbeats, acknowledgement, re-alarm, shelving and its expiry, fleet connectivity, the shift report and flood counting, thresholds, retention, WebSocket push (`central/tests/`)
- End to end: three simulated cabs through the real edge pipeline to the real central API over a link that drops a quarter of the requests and a fifth of the responses; every queued event stored exactly once, every episode one alert, pushed live and acknowledged (`e2e/test_end_to_end.py`); the same over real sockets with uvicorn and a WebSocket client, and a dashboard that leaves before signing in (`e2e/test_live_server.py`)
- Simulator: reproducible scenarios, scripted driving moments, drowsy spells, a live script that starts when the fleet really goes live, and the evaluation itself (`simulator/tests/test_simulator.py`)
- Dashboard: queue order, blinking rule, shelved alerts, chips, metrics, trace geometry, map label placement, formatting, live message handling, the acknowledge form, the alert card, the threshold formatting, token contrast and palette, Indonesian copy parity (`dashboard/src/**/*.test.ts(x)`)

Manually: the demo ran a ten-truck synthetic night shift (backfilled from 18:00) against the dashboard, and four of the screenshots in `docs/screenshots/` were captured from it with Playwright a few minutes after it went live; the live control room view comes from a second run with a one-hour backfill, captured the same way. The dashboard layouts were checked at 390, 600, 721, 1100 and 1440 px for horizontal overflow.

## Synthetic evaluation

<!-- evaluation:start -->

Synthetic data only. Measured with `npm run evaluate` on 2026-10-14: 8 synthetic operators whose calibrated open-eye EAR ranged from 0.22 to 0.35 (different eye openings, camera angles and landmark noise), 15 injected microsleeps each (0.6 to 2.5 s of closed eyes), 7 phone uses each (5 to 10 s, with the synthetic detector missing one frame in five), 60 minutes of normal driving each (blinks, slow blinks, mirror glances, radio talk, yawns, brief occlusions, a false phone detection in about one frame in 500), at 15 fps with the default thresholds.

| Measure | Calibrated pipeline | Fixed EAR threshold 0.20, no calibration |
| --- | --- | --- |
| Microsleeps detected | 120 of 120 | 120 of 120 |
| Detection latency from eye closure, median | 0.55 s | 0.48 s |
| Detection latency, 95th percentile | 0.55 s | 0.55 s |
| Detection latency, worst case | 0.61 s | 0.75 s |
| Cab alarm latency from eye closure (any alarm cause), median | 0.55 s | not applicable |
| False microsleeps in 8.0 h of normal driving | 0 (0.0 per hour) | 95 (11.9 per hour) |
| Phone use detected | 56 of 56 | not applicable |
| Phone-use alarm delay from the phone coming into view, median | 1.20 s | not applicable |
| Phone-use alarm delay, worst case | 3.40 s | not applicable |
| False phone-use alarms in normal driving | 0 (0.0 per hour) | not applicable |
| Cab alarms in normal driving | 0 (0.0 per hour) | not measured |
| Control-room alerts needing acknowledgement in normal driving | 0 (0.0 per hour) | not measured |
| Advisories (recorded, no acknowledgement) in normal driving | 1 (0.1 per hour) | not measured |

Latency runs from the moment the synthetic eyelids reach 80 percent closure. The 0.5 s microsleep definition is part of every latency, so about 0.5 s is the floor and the rest is frame timing. The phone-use delay is set by the rule itself: a phone in 60 percent of the detector runs over 2 s. These figures say the logic works as designed on clean synthetic inputs; they say nothing about a real camera, real faces, a real phone detector or real fatigue.

<!-- evaluation:end -->

What the comparison shows: on these synthetic faces a fixed threshold catches the injected microsleeps too, but it also fires about 12 times an hour in normal driving, where no microsleep was injected; the per-operator baseline did not fire once. That gap, not the absolute numbers, is the result worth keeping.

## Not validated

- Landmark accuracy on real faces, at night under near-infrared light, through tinted safety glasses, with cab vibration and with the camera angles of a real cab
- Missed microsleeps and false alarms on real operators, which only a supervised pilot can measure
- Alarm latency on cab hardware; the synthetic pipeline runs on a desktop CPU
- The YOLOX-Nano phone detector on cab images: only its decoding and wiring are tested, never its accuracy
- MediaPipe and the webcam path on a live camera: the integration test only checks that the model loads and finds no face in empty frames
- GNSS accuracy near high walls, real accelerometers, real haul roads, real pit network coverage
- The control-room workflow with real supervisors, radio procedures and the site's fatigue management plan
- Operator acceptance and the privacy arrangements under UU PDP (see `docs/privacy.md`)
- Production operation: TLS, the site's identity provider, PostgreSQL, backups, monitoring, the Docker images (written, never built or started here), the CI workflow (never run)

## Known limits

- SQLite on both sides, and one process for the central API; the models avoid SQLite-only features but no migration tooling exists yet
- Demo tokens are hashed bearer tokens issued by a seed command; there are no user accounts, roles or token rotation
- Calibration is 30 s of looking forward at the start of the shift; an operator who starts the shift already drowsy is only caught by the drift check if a stored baseline exists
- Eye closure is not judged when the head is turned or lowered past the forward cone; nodding and eyes-off-road rules cover that space instead
- The evaluation runs at 15 fps. Closure timing is interpolated between frames so it does not depend on the frame rate, and the tracker is tested at 10, 15 and 30 fps, but the full evaluation has not been repeated at other frame rates
- Speed limits, zones and grades come from a hand-drawn synthetic site layout; no survey data or real map is used
- The demo's acknowledgement times and actions come from a scripted stand-in for the control room, so the response figures in a demo shift report describe that script
- Dashboard copy exists in English and Bahasa Indonesia; the cab viewer and the API fallback messages are English only
