# Mining Fatigue Guard

In-cab fatigue and driving-compliance monitoring for haul trucks in open-pit mines, with a control-room console. A camera agent in each cab turns face landmarks into fatigue signals against the operator's own baseline, sounds the cab alarm itself, checks telemetry against zone rules, and queues every event in a store-and-forward outbox; a central API stores events idempotently, builds one alert per episode, runs the acknowledgement and shelving workflow and pushes everything live to a dashboard. It is a prototype on synthetic data; `docs/status.md` says what is and is not validated.

| Path | What | Stack |
| --- | --- | --- |
| `contracts/guard_contracts/` | Everything that crosses a process boundary: events, heartbeats, thresholds, the alarm catalogue, site geometry, the demo site and roster, the log schema, the version | Python 3.12, Pydantic |
| `edge/edge_agent/` | Cab agent: frame sources, landmark providers (synthetic, MediaPipe), signal math, calibration, fatigue rules, phone detection (synthetic, YOLOX through ONNX Runtime), alarm state machine, compliance rules, outbox and uplink, health endpoint, debug viewer | Python 3.12, NumPy, OpenCV, MediaPipe, ONNX Runtime, SQLite |
| `central/central_api/` | Control-room API: device ingest, alerts, acknowledgement, shelving, fleet status, shift report, versioned thresholds, retention, WebSocket push | Python 3.12, FastAPI, SQLAlchemy, SQLite |
| `simulator/fleet_sim/` | Synthetic fleet (faces, behaviour, haul cycles, coverage gaps), the demo, the synthetic evaluation | Python 3.12, NumPy |
| `dashboard/` | Control-room console: alarm queue, pit map, trucks, alert detail, shift report, thresholds, English and Bahasa Indonesia | React 19, TypeScript, Vite, TanStack Router and Query, ts-pattern, ts-belt, Vitest, Biome, Playwright |
| `e2e/` | The simulator through the real edge pipeline to the real central API, in process and over real sockets | pytest |
| `docs/` | Architecture, design system, privacy, API, status with the evaluation, screenshots | Markdown |

## Read this before you write

| Before | Read |
| --- | --- |
| Any `.ts` or `.tsx`, including a one-line change | `C:/Users/riand/Project/AI/standard/.claude/skills/ts-conventions/SKILL.md`, the full ruleset, summarised below |
| A change to signal math, calibration, the state machine or episodes | `docs/architecture.md` (key decisions), then the module docstrings in `edge/edge_agent/fatigue/` and `edge/edge_agent/alarm/`; rerun `npm run evaluate` |
| Anything that crosses a process boundary | `contracts/guard_contracts/`. Cab agents update later than the central API, so a change must stay readable by older agents |
| An endpoint, a WebSocket message or an error code | `docs/api.md`, then `central/central_api/errors.py` and `central/central_api/messages.py` |
| Anything that stores, sends or shows images, faces or operator data | `docs/privacy.md` |
| Colours, type, spacing or a new component | `docs/design-system.md` and `dashboard/src/styles/tokens.css` |
| User-facing copy | `dashboard/src/messages/<feature>/en.ts` and `id.ts` (both, or the parity test fails) |

## Safety rules of this product

- The cab alarm is decided and sounded on the cab. Nothing on that path may wait for the network, the disk or the control room (`edge/edge_agent/runtime/pipeline.py` sets the output before it queues anything)
- One episode is one alert. A repeat raises the occurrence count; it never opens a second alert inside the cooldown
- Only kinds the catalogue marks `shelvable` can be shelved, shelving is time-limited and has a reason, and it never touches the cab alarm. Microsleeps, head nods, rising eye closure and stops in no-stop zones are never shelvable
- The operator baseline is measured at shift start and frozen for the shift; a calibration far below the stored baseline is flagged, never trusted
- Thresholds are bounded in `contracts/guard_contracts/config.py`, so no setting can switch a detector off

## TypeScript rules (from the standard)

- Components are `const X: FC<TProps> = (props): ReactElement =>`, props read as `props.x`, never destructured in the parameter list
- Arrow functions only; every function declares its return type
- No plain strings: copy lives in `dashboard/src/messages/<feature>/` as `SCREAMING_SNAKE` `as const` objects in English and Bahasa Indonesia; domain keys, API paths and query keys live in `dashboard/src/shared/`
- `T` prefix for types, `I` for interfaces, `E` for enums and error classes (`EApiError`)
- `ts-pattern` instead of `if`/`else` chains, `switch` and nested ternaries; `@mobily/ts-belt` (`A`, `D`, `G`) instead of native array and object methods
- Files stay under 200 lines; logic lives in `_hooks/` and `lib/`, components render
- No comments in TypeScript; Biome formats and lints
- Log through `dashboard/src/lib/logger.ts`, never `console` directly

## Python rules

- Type hints everywhere (`mypy --strict` passes), Pydantic at boundaries, small modules, `ruff` clean, pytest
- No `print` in application code: log through the standard `logging` module, configured by `guard_contracts.logs`, with values in `extra=` fields
- Expected failures are typed errors (`central/central_api/errors.py`), mapped once at the HTTP boundary to `{"error": {"code", "message", "details", "request_id"}}`; a client never receives exception text
- API copy lives in `central/central_api/messages.py`, cab copy in `edge/edge_agent/messages.py`

## Logging and version

- One JSON object per line with `ts`, `level`, `service`, `version`, `env`, `logger`, `msg`, the request id when one is bound, then the fields; tokens, names, phone numbers and e-mail addresses are masked (`contracts/guard_contracts/logs.py`, `dashboard/src/lib/logger.ts`)
- A failure that can repeat in a loop (per frame, per retry) goes through `guard_contracts.log_throttle.ThrottledLogger`
- The root `package.json` holds the single product version; Python reads it through `guard_contracts.version`, the dashboard build through Vite's `define`. The central API, the cab agent and the dashboard serve it at `GET /health`
- Every change bumps that version in the same commit: patch for a fix, chore or docs change, minor for a feature, major for a breaking change

## Data must be synthetic and labelled

Every operator, supervisor, truck, device, site and number in fixtures and in the demo is fictional, and the dashboard labels its data as synthetic. No real company is presented as a customer, and no measured figure is quoted without its synthetic conditions.

## No em dashes

The em dash (U+2014) and the en dash (U+2013) are not used anywhere in this repository: not in code, comments, docs, UI copy, test names or fixtures. Rewrite the sentence with a comma, a colon, a semicolon, parentheses or a full stop. `scripts/check_text.py` enforces it as part of `npm run lint`.

## List items do not end with a full stop

A bullet or a numbered item carries no closing full stop, even when it is a full sentence. An item made of several sentences keeps the full stops between them and drops only the last one. The same script enforces it for Markdown.

## Commands

Every command is reachable through `make` (`make help`), and each target delegates to the npm script of the same purpose in the root `package.json`. On Windows without make, use `npm run <name>`: `setup`, `lint`, `typecheck`, `check`, `test`, `build`, `ci`, `demo`, `dashboard`, `evaluate`, `screenshots`, `models`, `compose:check`. Tests run offline once dependencies are installed, with no Docker, GPU, model file or API key; keep test runs to two workers (`vitest --maxWorkers=2`, no pytest-xdist).

## Commits and pull requests

Branch off `main`, keep the branch short-lived, and squash-merge once CI is green. Fill `.github/PULL_REQUEST_TEMPLATE.md` section by section and review with `.github/PULL_REQUEST_REVIEW_TEMPLATE.md`. Commits are authored by the account that owns the work, and commits and pull requests carry no AI attribution of any kind.

## Where these rules live

This file is the single source of truth for agent instructions and is vendor-neutral. `CLAUDE.md` is a one-line stub that imports it (`@AGENTS.md`). Edit this file, never the stub.
