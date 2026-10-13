# Central API

FastAPI service in `central/central_api/`. `npm run openapi` writes the full OpenAPI document to `docs/openapi.json`; this page is the short version for humans.

Every request carries `Authorization: Bearer <token>`: a device token for the cab endpoints, a supervisor token for the control-room endpoints. Only SHA-256 hashes of tokens are stored. Every response carries `X-Request-ID` (taken from the request when it looks sane, otherwise generated), and every log line written for the request carries it too.

## Errors

Every failure has one shape, produced in one place (`central/central_api/errors.py`):

```json
{"error": {"code": "already_acknowledged", "message": "Another supervisor has already acknowledged this alert.", "details": null, "request_id": "3f2c..."}}
```

`message` is fallback copy from `central/central_api/messages.py`; the dashboard shows its own copy per code. A client never receives exception text, SQL or stack traces.

| Status | Code | When |
| --- | --- | --- |
| 401 | `unauthenticated` | Missing or unknown token, or the wrong kind of token for the endpoint |
| 403 | `device_mismatch` | A heartbeat for another device or truck |
| 404 | `not_found` | Unknown alert, shelf, truck or route |
| 409 | `already_acknowledged` | The alert was acknowledged by someone else first |
| 409 | `not_acknowledgeable` | A record or advisory, which needs no acknowledgement |
| 409 | `not_shelvable` | A kind that may never be shelved, or an advisory |
| 409 | `already_shelved` | The truck and kind are already shelved |
| 409 | `shelf_ended` | Unshelving a shelf that has already ended |
| 413 | `batch_too_large` | More than 50 events in one request (`details.max`) |
| 422 | `validation_error` | Invalid fields; `details` is a list of `{loc, msg}` |
| 500 | `internal_error` | Anything unexpected; the cause is logged under the request id |

Inside an event batch, each event is judged on its own and answered with `accepted`, `duplicate` or `rejected` plus a code (`validation_error`, `device_mismatch`, `unknown_truck`), so one bad event never costs the rest of the batch.

## Health

| Method and path | Answer |
| --- | --- |
| `GET /health` and `GET /api/v1/health` | `{"status": "ok", "service": "central", "version": "0.1.0", "database": "ok", "dashboards_connected": 1, "time": "..."}` |

The cab agent serves its own `GET /health` (state, calibration, outbox depth, configuration version, product version) on `EDGE_HEALTH_PORT`, and the dashboard serves `GET /health` with its build version.

## Cab devices

| Method and path | Body and answer |
| --- | --- |
| `POST /api/v1/ingest/events` | `{"events": [EdgeEvent, ...]}` (at most 50) answers `{"results": [{"idempotency_key", "status", "code"}]}`. Stored once per idempotency key; the episode's alert is rebuilt and pushed |
| `POST /api/v1/ingest/heartbeat` | A `Heartbeat`; an older heartbeat arriving after a newer one is ignored. Answers `{"status": "ok"}` |
| `GET /api/v1/edge/config` | The current `EdgeConfig` (thresholds, snapshot policy, heartbeat interval, site layout) with `ETag: "<version>"`; `304` when `If-None-Match` names the current version |

The event and heartbeat models are in `contracts/guard_contracts/events.py`, the configuration in `contracts/guard_contracts/config.py`.

## Control room

| Method and path | Answer |
| --- | --- |
| `GET /api/v1/session` | The signed-in supervisor, the site name and the product version |
| `GET /api/v1/alerts?scope=open` | The queue: alerts waiting for a response and not shelved, unacknowledged first, then priority, then fresh before late, then the longest wait |
| `GET /api/v1/alerts?scope=shelved` | Alerts hidden by an active shelf |
| `GET /api/v1/alerts?scope=recent&limit=100` | Every alert of the last 12 hours, newest first, including advisories and closed ones |
| `GET /api/v1/alerts/{id}` | The alert with its signal trace, episode timeline, acknowledgement history and snapshot (when one exists) |
| `POST /api/v1/alerts/{id}/acknowledge` | `{"action": "radio_call" or "stop_truck" or "operator_swap" or "false_alarm", "note": "..."}`; a false alarm needs a note. Records who and when |
| `POST /api/v1/alerts/{id}/shelve` | `{"minutes": 15 to 240, "reason": "at least five characters"}` shelves the alert's truck and kind |
| `GET /api/v1/shelves` | Active shelves with the number of alerts each one hides |
| `POST /api/v1/shelves/{id}/unshelve` | Ends a shelf early; its alerts return to the queue |
| `GET /api/v1/trucks` and `GET /api/v1/trucks/{id}` | Every truck with its last heartbeat, link (online, delayed after 30 s, offline after 120 s; an offline truck's state is `unknown`), open and shelved alarm counts |
| `GET /api/v1/events?truck_id=&kind=&limit=` | Raw events, newest first |
| `GET /api/v1/site` | The site layout: zones, roads, labels, bounds |
| `GET /api/v1/reports/shift?shift=night&day=2026-10-13` | Alerts and records by hour of shift and by operator, response times, actions, floods and shelving for one shift in site time (WIB) |
| `GET /api/v1/config` | The current threshold version, who set it, and how many reporting cabs run it |
| `PUT /api/v1/config` | `{"fatigue", "alarm", "compliance", "snapshot_policy"}` creates the next version; out-of-range or contradictory values answer `422` with the field path in `details` |

## WebSocket

`GET /api/v1/ws`. The first message from the dashboard must be `{"type": "auth", "token": "<supervisor token>"}`, so the token never appears in a URL or an access log. A missing or invalid token (or no first message within 5 s) gets `{"type": "error", "code": "unauthenticated", "message"}` and close code `4401`; a dashboard that leaves before signing in is let go without an answer.

| Message | Sent when |
| --- | --- |
| `{"type": "ready", "version", "supervisor"}` | After a valid token |
| `{"type": "alert.upserted", "alert"}` | An alert was created, escalated, cleared, acknowledged, shelved or unshelved |
| `{"type": "truck.updated", "truck"}` | A heartbeat changed a truck |
| `{"type": "event.recorded", "event"}` | A record arrived (harsh braking or acceleration, a flagged calibration) |
| `{"type": "config.updated", "config"}` | A supervisor saved new thresholds |
| `{"type": "shelf.updated", "shelf"}` | A shelf started, was ended early, or ran out |
| `{"type": "ping"}` | After 20 s without other messages |

A dashboard that stops reading is disconnected with close code `1013` rather than buffered without limit; it reconnects with backoff and refetches.
