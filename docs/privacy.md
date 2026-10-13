# Privacy and retention

A camera pointed at a person's face for a whole shift is intrusive, so the design keeps as little as it can and keeps it where it is needed. This page describes what the prototype does; a real deployment needs a data protection impact assessment with the site, the operators' representatives and counsel under Indonesia's personal data protection law (UU PDP, Law No. 27 of 2022) before any camera is switched on.

## What stays in the cab

- Camera frames exist only in memory, one at a time. Nothing records or stores video
- The face landmarks of each frame become a handful of numbers (eye and mouth ratios, head angles) and are then discarded
- The operator's baseline (open and closed eye ratio, resting mouth ratio, forward head pose, the number of samples) is kept in the cab's SQLite file, keyed by operator ID, so the next calibration can be checked against it (`edge/edge_agent/storage/baselines.py`). It contains no image and no landmark coordinates
- The outbox keeps each event until the central API confirms it; the delivery thread deletes confirmed events after 24 hours (`edge/edge_agent/runtime/agent.py`)

## What leaves the cab

- Events: kind, severity, times, position and zone, measurements, the worst values of the episode and a 12 s signal trace of eye closure and head angles at 5 Hz (`edge/edge_agent/trace.py`)
- Heartbeats: state, calibration status, whether a face is in view, position, PERCLOS, outbox depth and versions
- Snapshots only when the site policy, set centrally and served to every cab, allows it (`edge/edge_agent/privacy.py`):
  - `off` (the default): no image at all
  - `blurred`: one JPEG per critical episode, downscaled to 320 px wide, with the face region (the landmarks' box widened by 60 percent) pixelated and blurred; when no face was located the whole image is blurred, because a blur that misses the face protects nobody
  - `evidence`: the same downscaled JPEG without the blur, which a site must switch on explicitly

The system does not recognise faces. The operator is known from the cab login (the roster), not from the image.

## What the central API keeps

| Data | Kept for | Setting |
| --- | --- | --- |
| Snapshots | 7 days, then removed from their events | `CENTRAL_SNAPSHOT_RETENTION_DAYS` |
| Events, finished alerts and their acknowledgements, ended shelves | 180 days | `CENTRAL_EVENT_RETENTION_DAYS` |
| Alerts still waiting for a response | Until finished, with all their events, whatever their age | |
| Truck status | Only the latest heartbeat per truck | |
| Operators | ID, display name (given name and initial in the demo) and crew | |
| Supervisor and device credentials | SHA-256 hashes only, never the token | |

The retention pass runs at start and then every hour (`central/central_api/services/retention.py`, `central/central_api/background.py`), and on demand with `uv run python -m central_api purge`.

## Logs

Every log line goes through a redaction filter (`contracts/guard_contracts/logs.py`) that masks values under secret or personal keys (tokens, authorization headers, cookies, names, phone numbers, e-mail addresses) and scrubs bearer tokens, e-mail addresses and Indonesian phone numbers out of free text. The dashboard logger does the same for its fields (`dashboard/src/lib/logger.ts`). Redaction is a safety net: code does not log personal data on purpose.

## Open questions for a deployment

- The legal basis for processing (occupational safety, employment contract, consent) and how operators are informed
- Whether fatigue events count as health data under UU PDP and which extra safeguards follow
- Who may see an operator's fatigue history, for how long, and whether it may be used for discipline
- Where the central server is hosted (on site, or an Indonesian region) and who administers it
- The snapshot policy, decided with the operators' representatives
