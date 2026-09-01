---
schema_version: 1
open_count: 1
waived_count: 0
fixed_count: 0
total_count: 1
last_updated: 2026-09-01T07:33:18.073Z
---

# Broken Windows Ledger

> Cross-phase defect register. With `workflow.windows_enforce` enabled, `/gsd-ship` blocks while `open_count > 0`.
> Waive with `gsd-tools windows waive <id> "<reason>"` (reason required).
> Mark fixed with `gsd-tools windows fixed <id>`.

| id | phase | kind | file | line | description | status | reason | recorded_at | resolved_at |
|----|-------|------|------|------|-------------|--------|--------|-------------|-------------|
| 1 | 03 | lint-warning | tests/test_area.py | 4 | pre-existing ruff F401: unused 'import json' in test_area.py (predates 03-08; out of scope) | open |  | 2026-09-01T07:33:18.073Z |  |

````json
[
  {
    "id": 1,
    "kind": "lint-warning",
    "phase": "03",
    "file": "tests/test_area.py",
    "line": 4,
    "description": "pre-existing ruff F401: unused 'import json' in test_area.py (predates 03-08; out of scope)",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-01T07:33:18.073Z",
    "resolved_at": null
  }
]
````
