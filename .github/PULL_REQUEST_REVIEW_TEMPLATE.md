## Severity Legend

- **P0**: Blocker, must fix before merge
- **P1**: High, fix or explicitly track before merge
- **P2**: Medium, fix in this PR or a quick follow-up
- **P3**: Low, optional cleanup

Keep all four sections. Order findings P0 to P3 and write "None." if a table is empty.

## 1. Functional

Correctness, alarm behaviour (one alarm per episode, no flood, cab alarm never waits for the network), privacy (no video leaves the cab, snapshots follow the site policy), security, performance and tests.

| Severity | Scope | File | Finding | Fix |
|----------|-------|------|---------|-----|
| P1 | This PR | `path:line` | ... | ... |

## 2. Clean Code

Follow `AGENTS.md`, including the TypeScript conventions for new and touched `.ts`/`.tsx` files and the logging and error policy.

| Severity | Scope | File | Finding | Fix |
|----------|-------|------|---------|-----|
| P3 | Existing feature | `path:line` | ... | ... |

## 3. Feature Suggestions

| Scope | Suggestion | Why |
|-------|------------|-----|
| This PR | ... | ... |

## 4. Confirmation

- [x] 1. `path:line`: ...; Intent: ...; Risk / impact: ...
