---
phase: quick-261029-oi3
plan: "01"
status: complete
date: 2026-10-29
commit: uncommitted
native_uat: pending
files_modified:
  - autolisp/actions/boundary.lsp
  - autolisp/functions/dap-audit.lsp
  - scripts/check_kl_export.py
---

# DAP: local Taluy view on the first pass

## Delivered

- DAP calls the existing `cp-dap-view-box(job, grp)` and `cp-zoom-box` before its sole native BOUNDARY request per eligible job.
- The box follows the actual Taluy, clipped local bottom and real closure peers. The existing minimum 0.5 m / 5% maximum-span padding is unchanged; the view is not centred tightly on the seed.
- Removed the station-centred 2R first view, the 51-line bounded retry block, retry locals and retry messages.
- A missing fit, unconfirmed zoom or missing live ownership anchor sends no request, inspects no owned tail and halts further jobs through the existing fail-closed path.
- Seed, source identities/order, source-admission radius, native BOUNDARY arguments, HPGAPTOL handling, strict acceptance, owned cleanup, timing, Undo and opening-view restoration remain guarded. CPDG/K98 retain `cp-zoom-pt`.
- `dap-audit.lsp` changes only the helper's obsolete retry comment; its fitted-box implementation is unchanged.

## Regression evidence

Executor RED: the new protocol assertion failed on the old implementation because its first native request had no preceding local window zoom. GREEN after implementation.

Parent reran these commands successfully after the executor completed:

| Check | Result |
| --- | --- |
| `uv run --no-sync python -X utf8 scripts/check_kl_export.py` | PASS |
| `uv run --no-sync python -X utf8 scripts/check_low_line.py` | PASS |
| `uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py --layout-only` | PASS |
| `uv run --no-sync python -X utf8 scripts/check_kl_export.py --gui-routing-only` | PASS |
| `git diff --check` | PASS |
| One UTF-8 BOM and CRLF in both changed AutoLISP files | PASS |

Focused coverage within the full KL run includes:

- Exactly one local `ZOOM _W` before one native request; no retry on rejection or cancellation.
- Zero requests and no owned-tail reads on no-fit, busy-zoom and missing-anchor cases, including a second job that must not run.
- Source immutability, native seed/set/token identity, sysvar/Undo handling and one opening-view restoration.
- Entered radii 60/150 leave the local view and request unchanged where the admitted sources are identical.
- The source-derived Cọc 53 fitted oracle remains approximately 20.760 × 10.019 m before padding; long-bottom/frame inflation and exact duplicate-source inflation remain excluded.
- The actual wrong Cọc 53 contour is still rejected at its missing Taluy berm; no geometry acceptance was relaxed.

These are offline Lisp/host-stub and geometry checks, not native AutoCAD resolution or approved quantities. The durable capture fixture is a minimal source subset, not all 40 captured members.

The previously recorded full-script failures in `check_cpdg_boundary.py`, `check_h566_activex.py` and `check_h566_registration_perf.py` were not rerun or changed by this task; the PASS above for CPDG is specifically `--layout-only`.

## Workflow and remaining checkpoint

- Executor completed both planned tasks sequentially. It returned its summary inline; the parent created this artifact and updated STATE tracking.
- No staging, commits, pushes, deployment, AutoCAD/GUI/COM/MCP host actions or source-drawing changes were performed. Existing staged work remains separate from this task's unstaged changes.
- HEAD observed during parent verification: `f4c58b84118523f512f3252918ccaf54266589e8`; it is not a commit for this task.
- Native first-pass acceptance remains pending. The user's earlier success confirmed the prior local-view retry only, not this new first-pass arrangement.
- Deployment is manual: update `actions/boundary.lsp` and `functions/dap-audit.lsp` under the existing complete `C:/h566` installation, then APPLOAD `C:/h566/hoang_566.lsp`. Confirm the reported Cọc 53 case and comfortable framing manually on a work copy.

## Plan deviations

- The plan's approximate nil-request handling needed an explicit acceptance guard: when fit/zoom/anchor refuses a request, `cp-dap-accept` must not turn nil into a zero-count owned-tail inspection. The executor added that guard and regressions.
- Commits were intentionally omitted because they were not authorized.
