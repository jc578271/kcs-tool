# Deferred Items — Phase 03

Items discovered during execution but left to a future fix because they are out
of scope for the plan in which they were found.

| Item | Source | Deferred At | Notes |
|------|--------|-------------|-------|
| `tests/test_area.py` line 4: `import json` is unused (ruff F401). Pre-existing since 03-05, unrelated to 03-08 changes. | ruff scan during 03-08 | 2026-09-01 | Trivial cleanup; do not touch in an unrelated plan commit. Also in `.planning/WINDOWS.md` as `lint-warning`. |
