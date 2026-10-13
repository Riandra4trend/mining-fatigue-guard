# Architecture

Mining Fatigue Guard has three running parts and one shared contract. A cab agent on each haul truck decides and sounds the cab alarm on its own and queues events; a central API at the site stores them once, turns them into alerts and serves the control room; a dashboard shows the alerts, the fleet and the shift report live. A simulator stands in for the cameras, the operators and the trucks.

```
 cab (one per truck)                                          site server
 +--------------------------------------------------+         +------------------------------------------+
 | frames --> landmarks --> EAR, MAR, head pose      |         | POST /api/v1/ingest/events  (device token)|
 |              |              |                     |  HTTP   |   validate each event, store once by key  |
 |              |      calibration (shift start)     | ------> |   rebuild the episode's alert             |
 |              |              v                     | outbox  |   push alert.upserted over WebSocket      |
 |        phone detector  fatigue rules (PERCLOS,    |         | POST /api/v1/ingest/heartbeat (latest)    |
 |        (3 Hz)          microsleep, nod, yawn,     |         | GET  /api/v1/edge/config  (ETag version)  |
 |              \         eyes off road)             |         | alerts, acknowledgement, shelving         |
 |               \             |                     |         | fleet status, shift report, retention     |
 |                +--> state machine --> cab alarm   |         +-------------------+----------------------+
 | telemetry --> zones, speed, harsh, no-stop        |                             | WebSocket + REST
 |                      |                            |                             v
 |                 episodes --> SQLite outbox        |         dashboard: alarm queue, pit map, trucks,
 +--------------------------------------------------+         alert detail, shift report, thresholds
```

## Components

| Part | Code | Responsibility |
| --- | --- | --- |
| Contracts | `contracts/guard_contracts/` | Pydantic models for events, heartbeats and the edge configuration; the alarm catalogue (`catalog.py`); bounded thresholds (`config.py`); site geometry and the synthetic site "Pit Bukit Merah" (`demo_site.py`); the JSON log schema with redaction (`logs.py`); the product version (`version.py`) |
| Frame sources and landmarks | `edge/edge_agent/landmarks/` | `FrameSource` and `LandmarkProvider` interfaces; OpenCV webcam and video sources; MediaPipe Face Landmarker (Tasks API) behind the interface; a synthetic landmark stream rendered from a parametric 3D face through a pinhole camera |
| Signal math | `edge/edge_agent/signals/` | Eye aspect ratio, mouth aspect ratio, head pose with OpenCV `solvePnP` (SQPnP) against a generic face model |
| Fatigue rules | `edge/edge_agent/fatigue/` | Calibration, eye closure episodes with hysteresis, blink statistics, time-weighted PERCLOS, yawns, eyes off road and nodding relative to the calibrated forward pose |
| Phone detection | `edge/edge_agent/objects/`, `edge/edge_agent/runtime/distraction.py` | `ObjectDetector` interface; YOLOX-Nano (Apache-2.0) through ONNX Runtime; a synthetic detector; the phone-use rule |
| Alarm | `edge/edge_agent/alarm/` | NORMAL, CAUTION, ALARM state machine; episodes with occurrence counts and cooldown; cab outputs (terminal, Windows speaker, GPIO stub) |
| Compliance | `edge/edge_agent/compliance/` | Zone membership with a GNSS accuracy gate and an exit buffer, zone speed limits, harsh braking and acceleration corrected for road grade, stops in no-stop zones |
| Delivery | `edge/edge_agent/delivery/` | SQLite outbox with idempotency keys, priorities, exponential backoff with jitter and dead letters; the HTTP uplink; configuration polling |
| Runtime | `edge/edge_agent/runtime/` | The per-frame pipeline, event building, the agent loop with a delivery thread, the cab `GET /health`, the debug viewer bridge |
| Central API | `central/central_api/` | Device and supervisor tokens (hashed), ingest, alerts, acknowledgement, shelving, fleet status, shift report, versioned thresholds, retention, WebSocket hub |
| Dashboard | `dashboard/src/` | Routes in `routes/`, logic in `lib/` and `_hooks/`, copy in `messages/` (English and Bahasa Indonesia), tokens in `styles/tokens.css` |
| Simulator | `simulator/fleet_sim/` | Operators (faces and behaviour), haul cycles on the synthetic pit, coverage gaps, the demo, the synthetic evaluation |

## Data flow

1. A frame arrives (15 fps in the demo). The landmark provider returns six points per eye, eight around the inner lips and six for head pose, or nothing when no face is found
2. `SignalExtractor` computes EAR, MAR and head pose. During the first 30 s of the shift `CalibrationStep` collects them; afterwards `FatigueMonitor` judges them against the operator's baseline
3. Every third of a second the object detector runs and `PhoneUseMonitor` updates
4. The active conditions go to `AlarmStateMachine`. The cab output is set on the same frame, before anything is written to disk
5. On a state change or a new alarm-level condition, `EpisodeTracker` produces an `episode_opened`, `episode_updated` or `episode_cleared` event; `EventFactory` attaches the position, the zone, the measurements, the worst values of the episode, a 12 s signal trace and, only when site policy allows, a snapshot, then commits it to the outbox with a fresh idempotency key and the next sequence number
6. Telemetry (5 Hz) goes through `ComplianceEngine`; overspeed and no-stop stops become episodes, harsh motion becomes a one-off record
7. The uplink thread sends due outbox batches (critical first). Each event in a batch gets its own answer: accepted, duplicate or rejected. Accepted and duplicate settle the event, rejected dead-letters it, and anything else (no answer, timeout, 5xx, 401, 429) leaves the batch for a retry with backoff
8. The central API stores the event, rebuilds the episode's alert from all its events ordered by the cab's sequence numbers, and pushes `alert.upserted` to every connected dashboard. Records push `event.recorded`; heartbeats update the truck and push `truck.updated`
9. A supervisor acknowledges (who, when, radio call, stop truck, operator swap or false alarm with a note) or shelves a nuisance alarm point; both are pushed live and kept in the history

## Key decisions

### Decide in the cab, send only the event

The alarm decision, the cab output and the outbox are on the frame path; the network is on a separate thread that shares only the SQLite file and two single-value slots with it (`edge/edge_agent/runtime/agent.py`). A pit network that drops for minutes therefore delays the control room, never the cab alarm. No frame leaves the cab: an event carries numbers, the signal trace and, at most, one downscaled snapshot.

### A personal baseline, frozen for the shift

A fixed EAR threshold fails across faces, glasses and camera angles: the synthetic operators in this repository calibrate to open-eye EARs from 0.22 to 0.35, so a textbook 0.20 threshold would sit almost on top of a narrow-eyed operator's open eyes. `Calibrator` (`edge/edge_agent/fatigue/calibration.py`) measures the open-eye EAR (median of forward-facing frames), the closed-eye EAR (the deepest frame of each blink), the resting mouth and the forward head pose, which absorbs the camera mounting angle. The baseline is not adapted afterwards, because one that kept learning would slowly accept drowsy eyes as normal. A new calibration whose eyes are more than 25 percent less open than the operator's stored baseline is flagged (`calibration_suspect`) and the stored baseline is used instead. Until calibration finishes, eye closure is judged against a population baseline so a microsleep in the first 30 s still sounds the cab; the head rules wait for a real forward pose.

### Eye closure only where it can be judged

Looking down at the dashboard lowers the eyelids much as drowsiness does, and a turned head foreshortens the eyes. `FatigueMonitor` therefore judges eye closure only inside a forward cone (yaw under 30 degrees, pitch above minus 22 degrees, relative to calibration); outside it the frame counts for neither PERCLOS nor blinks. The head rules cover that space instead: a fast head drop that follows closing eyes is a nod (critical), the same drop with open eyes is a look down, which the eyes-off-road rule handles after 2 s while the truck moves.

### Signals with hysteresis and time weighting

An eye closure starts at 80 percent closure and only ends after two consecutive frames below 60 percent, so one noisy frame cannot split a microsleep into two blinks (`fatigue/closure.py`). Both ends are timed where the closure crossed its threshold, interpolated between the frames around it: timed on frames, a duration could gain up to a frame period, and at 10 fps a 0.45 s slow blink would become a 0.55 s microsleep. The microsleep is raised while the eyes are still closed, as soon as the closure has lasted 0.5 s, rather than when they reopen. PERCLOS is time weighted over a 60 s window, caps each sample's weight at 0.5 s and is withheld until half the window holds usable frames, so dropped frames and moments without a face do not bias it (`fatigue/perclos.py`).

### One alarm per episode, each with a response

The state machine (`alarm/state_machine.py`) enters ALARM on the frame an alarm-level condition appears, holds it at least 3 s, steps down through CAUTION and needs 15 s of quiet before NORMAL. `EpisodeTracker` turns the spell into one episode: a repeat raises the occurrence count, and a new trigger within 60 s of the clear reopens the same episode. The catalogue (`contracts/guard_contracts/catalog.py`) follows ANSI/ISA-18.2: only kinds that need a timely response (microsleep, head nod, eyes off road, phone use, rising PERCLOS, operator not visible, overspeed, no-stop stop) are acknowledged alarms; slow blinks, yawning and harsh braking are records for coaching. On the central side an acknowledged alert that escalates to a higher priority or another occurrence comes back as re-alarmed and needs a new acknowledgement, and the earlier acknowledgements stay in its history (`central/central_api/services/alerts.py`).

### Shelving with limits

A supervisor may shelve an alarm point, one truck and one alarm kind, for 15 minutes to 4 hours with a reason, when equipment keeps raising it: a camera knocked off its bracket, a lens covered in dust. Only kinds marked `shelvable` qualify, and the four that can mean a person asleep or a truck stopped in a traffic lane never do. While shelved, new alerts of that point are stored and listed but stay out of the queue; when the time runs out a background check announces it and the alarms return without anyone having to remember (`central/central_api/services/shelving.py`, `central/central_api/background.py`). The cab alarm is never affected.

### Store and forward, exactly once

Every event is committed to the outbox before any attempt to send it (`edge/edge_agent/delivery/outbox.py`): write-ahead logging with full sync, an idempotency key generated once and reused on every retry, a sequence number that survives restarts, priority by severity, and equal-jitter exponential backoff (half the step fixed, half random, capped at five minutes) so a fleet that reconnects together does not retry in lockstep. The central API checks the key and also holds a unique constraint on it, so even two concurrent retries store one row. Because each alert is rebuilt from all events of its episode in the cab's sequence order, retries, duplicates and out-of-order arrival all produce the same alert. An event that arrives more than 60 s after it happened keeps its own time and is marked late. The end-to-end test drops a quarter of the requests and a fifth of the responses after the server stored the batch, and checks that every queued event is stored exactly once.

### Telemetry corrected for ramps and GNSS

On a 10 percent descent gravity puts about 0.1 g on the accelerometer's forward axis, which reads like braking. `HarshMotionRule` removes the grade of the surveyed ramp for the direction of travel, low-pass filters the signal, needs it past 0.2 g for 0.4 s and confirms it with a drop in GNSS speed (`compliance/rules.py`). Zone membership switches at the boundary on entry but needs 5 m beyond it to leave, and a fix with an accuracy worse than 15 m holds the previous membership instead of guessing (`compliance/zones.py`).

### Phone use from imperfect detections

YOLOX-Nano runs three times a second, not on every frame. One detection proves little, so the rule needs a phone close to the operator (the face box widened to where hands hold a phone) in 60 percent of the runs over 2 s while the truck moves, and clears only after four runs in a row without one (`edge/edge_agent/objects/phone.py`). A phone used while parked raises nothing. Ultralytics weights were not used because of their AGPL licence.

### Thresholds versioned, bounded and applied live

Supervisors edit thresholds from the dashboard; each save is a new version (`central/central_api/services/config.py`). Every value has bounds and cross-checks (a clear level below its trigger level, a phone window that holds at least four detector runs), so a typo cannot switch a detector off. Cabs poll with the version as an ETag, apply a new version without losing what their detectors are tracking (a closure in progress, the PERCLOS window) and report the version they run in every heartbeat; the operator baseline stays frozen.

### Live updates without losing the thread

The WebSocket token travels in the first message rather than the URL, so it never reaches access logs. Each dashboard has a bounded queue; one that stops reading is dropped and reconnects instead of growing server memory, and a closed dashboard is noticed at once rather than at the next ping (`central/central_api/api/ws.py`). The dashboard applies pushed alerts and trucks straight into its query cache and refetches the rest.

## Synthetic data

There is no real footage in this repository. The face model (`edge/edge_agent/landmarks/face_model.py`) projects a parametric 3D face through a pinhole camera; behaviour (`landmarks/behaviour.py`) schedules blinks, slow blinks, glances, talking, yawns, occlusions, microsleeps with and without a nod, looks down and phone use, each with ground truth; the synthetic detector misses one phone frame in five and reports a false phone in about one frame in 500. The simulator drives ten trucks through haul cycles on "Pit Bukit Merah", an invented open-pit coal mine with a 10 percent ramp, two no-stop zones, loading points, a crusher, a waste dump and a workshop. The demo replays the shift so far at full speed, catches up with the real clock, and only then schedules its live script (`simulator/fleet_sim/scenario.py`), so the episodes meant for the control room happen in front of it rather than during the catch-up.

## Not built

These would come with a pilot, and none of them exists here: a near-infrared cab camera and its illuminator, a landmark model validated on in-cab footage, a rugged cab computer with a watchdog, PostgreSQL with migrations instead of SQLite, the site's identity provider instead of demo tokens, TLS between cab and server, and integration with the site's fleet management and radio systems.
