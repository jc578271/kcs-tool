# Deferred items (Phase 13)

Out-of-scope findings discovered while executing this phase. Not fixed here.

- `tests/test_kcs_mcp.py:1129` — `ruff check` reports E741 (`l = (Decimal(str(last[0])), ...)`
  in the `_pdf_pick` helper). Pre-existing since `dec9eee` (phase 07-01), untouched by 13-04
  and outside its diff, so it was not renamed. Rename `l` → `last_pt` when that helper is
  next edited.
