# Deferred items (phase 09)

Out-of-scope discoveries logged during execution, per the executor deviation
rules (SCOPE BOUNDARY). None of these block the phase; they are pre-existing
issues in files touched by later plans or in 09-02 code.

| # | Logged by | Kind | Where | Issue | Why deferred |
|---|-----------|------|-------|-------|--------------|
| 1 | 09-05 Task 2 | lint-warning | src/kcs_core/culvert.py:1103 (propose_scope, 09-02 code) | ruff E741 "Ambiguous variable name: `l`" in the identity-label join | Pre-existing before plan 09-05 (was culvert.py:1098 before the 09-05 lines shifted it); not introduced or made worse by 09-05; no pre-commit hooks run ruff, so nothing blocked. Fix is a one-word rename whenever 09-02's propose_scope is next edited. |
| 2 | 09-07 Task 2 | pytest-warning | full suite (uv run pytest -q) | 11 PytestUnraisableExceptionWarning resource warnings in the full-suite run (414 passed, 0 failed) | Pre-existing test fixture hygiene; not introduced by 09-07 (docs-only plan, no source change); warnings do not fail the suite and fixing them is out of the plan's scope. |