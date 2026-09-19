# Deferred items (Phase 13)

Out-of-scope findings discovered while executing this phase. Not fixed here.

- `tests/test_kcs_mcp.py:1129` — `ruff check` reports E741 (`l = (Decimal(str(last[0])), ...)`
  in the `_pdf_pick` helper). Pre-existing since `dec9eee` (phase 07-01), untouched by 13-04
  and outside its diff, so it was not renamed. Rename `l` → `last_pt` when that helper is
  next edited.
- `src/kcs_core/culvert.py:1655` and `src/kcs_core/culvert_reconcile.py:313` — `ruff check`
  reports E741 (`for l in labels`). Both pre-existing at the plan base `bd4b1f8`, outside 13-05's
  hunks in those two files. Rename when those loops are next touched.
- `ruff check src tests` reports 34 findings (E741/F401/F811) repo-wide, all pre-existing. `ruff`
  is not a gate in this repo, so none were touched (`--fix` would sweep unrelated files).
