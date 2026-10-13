## Type

<!-- one: new feat | refactor | fix | chore -->

- [ ] New feature / Refactor / Bug fix / Chore

## Summary

<!-- One short paragraph: what this PR does and why. -->

## Changelog

<!-- Human-readable, one verb-leading bullet per line. No implementation detail. -->

- Added ...
- Fixed ...

## Migration / Env

<!-- Write "None" if not applicable. -->

- [ ] Database change (central SQLite schema, `central/central_api/models.py`)
- [ ] Contract change in `contracts/` that cab agents already in trucks must keep understanding
- [ ] New or renamed env vars (documented in `.env.example`)
- [ ] Threshold defaults changed (`contracts/guard_contracts/config.py`), with the reason in the summary
- [ ] None

Notes: ...

## Breaking Changes / Feature Impact

- None

## Version

<!-- Every PR bumps the root package.json version: patch for fix/chore/docs, minor for feature/refactor, major for breaking. -->

- [ ] Root `package.json` version bumped: `0.0.0` -> `0.0.0`

## Verification

- [ ] `npm run check` passes (Ruff, text rules, Biome, mypy, tsc)
- [ ] `npm run test` passes (pytest, including end to end, and Vitest)
- [ ] `npm run build` passes
- [ ] `npm run evaluate` re-run and `docs/status.md` updated when detection or alarm logic changed

## Follow-up

- None
