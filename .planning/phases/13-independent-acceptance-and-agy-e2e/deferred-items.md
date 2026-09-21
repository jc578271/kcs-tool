# Deferred items (Phase 13)

Engineer close 2026-09-21 (`Nguyễn Lê Hoàng`): remaining acceptance/host work goes to a later version. Not measured here.

- EVAL-01 — independent hold-out lock (vector + real scan, not KM122). Catalog stays `accuracy_not_demonstrated`.
- EVAL-02 — measured exactness/coverage on that hold-out. Stays `not_measured`.
- EVAL-03 — OFFICIAL `culvert_release` + line-level reference match. KM122+212 remains DRAFT. Do not mint a release to close this.
- AGY-02 — live AGY vector+scan walks, S1–S5 screenshots, business accept, case-level CLI parity, host-UI tool count. MCP `kcs` is already configured.
- WR-06 — tautological `test_thresholds_simultaneous_and`.
- WR-07 — `_first_status_object` accepts any `status` key.
- WR-08 — `EVIDENCE_ARTEFACTS` omits `parity.json`.
- WR-09 — leftover-unlink not planted in the empty-steps test.
- unused `write_region_image` (WINDOWS #18 / WR-02).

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
