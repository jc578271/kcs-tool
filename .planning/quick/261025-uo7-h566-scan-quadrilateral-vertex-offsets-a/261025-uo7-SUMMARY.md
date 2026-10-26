---
phase: quick-261025-uo7
plan: "01"
status: complete
native_uat: partial_user_confirmation
subsystem: autolisp
tags: [h566, kl, csv, read-only, quadrilateral]
key-files:
  created: []
  modified:
    - autolisp/hoang_566.lsp
    - autolisp/hoang_566.dcl
    - scripts/check_kl_export.py
decisions:
  - Upper pair is the two endpoints of the actual upper edge (each left/right side's unique higher endpoint), not the two globally largest Y values.
  - x = vertex X - registered axis X; H = numeric Text TK + vertex Y - registered upper-guide Y; 1 m per drawing unit in both axes.
  - Text TK is read as one whole signed decimal; cpg-flat digit scavenging is never used.
  - Text TK labels are gathered once across the whole drawing, then owned per row by the existing calibration plus a row band built from all registrations in that X column.
metrics:
  duration: offline session
  completed: 2026-10-25
  actuals:
    tasks: 2
    commits: 0
---

# Quick 261025-uo7: H566 read-only upper-vertex X/elevation scan

## One-liner

Tính KL gains a "Quét X/cao độ" button that writes a new, read-only CSV with the signed x and engineering H of each closed four-corner outline's actual upper edge, using the operator's existing Text TK value and registered dóng/TK datum, and refuses every ambiguous or invalid object with an attributable reason.

## What was implemented

### UI and dispatch

- `autolisp/hoang_566.dcl:268-273` — one button row in `lt_gui`, key `op_quad_coords`, label `Quét X/cao độ`.
- `autolisp/hoang_566.lsp:4526` — literal `action_tile "op_quad_coords" "(gui-request \"kl\" \"\" \"quad\")"` in `lt-gui-actions`; no other callback style introduced.
- `autolisp/hoang_566.lsp:6014` — one dispatch arm in `c:H566`: `gui-snap-save` then `lt-gui-quad-run`. Existing `run` path and `cpg-export` are untouched.

### Report engine (`autolisp/hoang_566.lsp:5364-5964`)

| Location | Item |
| --- | --- |
| 5373 | `ltq-txt` — textual CSV field kept formula-safe (leading whitespace then `=`, `+`, `-`, `@`; a genuinely signed numeric text stays numeric); CR/LF preserved for quoting |
| 5395 | `ltq-csv` — report-local field join that quotes separator, quote, CR and LF (old `cpg-csv`/area export untouched) |
| 5412 | `ltq-tknum` — whole `vl-string-trim`-ed label, optional sign, one decimal separator, magnitude via `cpg-allnum`/`cpg-num` |
| 5438-5475 | `ltq-opp-pair` / `ltq-upper-pair` — opposite edges as left/right sides: separated X ranges, one unique higher endpoint per side, those endpoints adjacent, ordered left-to-right; exactly one pair required |
| 5485 | `ltq-shape` — native `AcDbPolyline`/`AcDb2dPolyline`, closed, ActiveX `h566-polyverts`, exactly 4 vertices, no bulge, WCS plane (OCS `(0,0,1)`), distinct corners, no straight corner, no crossing nonadjacent edge (`cp-reg-seg-cross`), nonzero shoelace area |
| 5607-5629 | `ltq-space-of` / `ltq-local-rows` — OwnerID-based drawing space; unknown space never matches, so rows cannot mix layouts |
| 5631 | `ltq-tks` — current-space (`410`) visible TK gather; any unreadable label or ssget failure stops the whole report instead of silently licensing another height |
| 5664-5735 | `ltq-tk-for`, `ltq-tk-own`, `ltq-shared`, `ltq-entries` — ownership by `cpg-tk-off` (1e-6), local row band from all same-space registrations in that column, shared-label test across **all** same-space registrations (window not used to narrow datum authority) |
| 5737 | `ltq-bind` — radius admission then nearest XY; a strictly nearer row clears an earlier far tie; a tie at the winning distance refuses |
| 5767-5783 | `ltq-station`, `ltq-token` — station comes from the durable registration payload (`nth 12`), never a live text read; identity token survives a failed handle read |
| 5785-5811 | `ltq-line` — 13 CSV fields, textual fields sanitized; refused objects keep station, layer, handle, reached TK handle/raw, Xtim/Ytim and blank coordinates |
| 5813-5873 | `ltq-one` — exact selected-layer membership recheck plus native filter; per-object guard; hidden skipped, visible locked reported |
| 5875-6042 | `ltq-report` — global stop on missing layer/calibration/CTAB/registration/labels; 410-pinned candidate scan (`ssget` failure stops, never empty); per-object space + entries; per-object catch yields one identified blank row; station in command-line rejection; new destination only; `sep=` + header + one row per object; `getfiled`/`open`/`close` failures are refusals |
| 6044-6081 | `lt-gui-quad-run` — `lt-gui-run` validation set (Lý trình layer, `*LT-KL*`, Text TK layer, `cpg-tk-off`), two-corner `vl-catch-all-apply` prompts, `(trans p 1 0)`, common `*CPDG-RAD*` |

Formula used, full precision, three decimals only at display:

```
x = Xvertex - axis_X(registration)
H = text_tk_number + Yvertex - top_Y(registration)
```

## Test evidence (all run, offline only)

| Command | Result |
| --- | --- |
| `uv run --no-sync python -X utf8 scripts/check_kl_export.py` | PASS — RED first (missing `op_quad_coords`), then GREEN |
| `uv run --no-sync python -X utf8 scripts/check_h566_activex.py` | PASS |
| `uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py` | PASS |
| `uv run --no-sync python -X utf8 scripts/check_low_line.py` | PASS |
| `uv run --no-sync python -X utf8 scripts/check_h566_registration_perf.py` | PASS |
| `git diff --check` | exit 0, no output |

`scripts/check_kl_export.py:1698` `case_lt_gui_quad_coords` drives the real dialog callback (`out.scripts = [["op_quad_coords"], []]` through `c:H566`), not a direct helper call. It asserts:

- exact DCL key/label and literal `action_tile`; `lt-gui-quad-run` reachable from `c:H566`;
- two different registered rows in one X column (axis 0, tops 100 and -20) each take their own Text TK by band, with signed `-3.25` and comma `0,75` accepted and 3-decimal output;
- a zero elevation row reports `0.000`, not blank;
- sloped top where the two globally largest Y values are on the left side still reports the true edge `(96,120)-(104,70)`; reversed/rotated start vertex gives identical values;
- visible locked layer is read; hidden entity and off-layer HATCH are absent from the CSV;
- refusals with blank coordinates and attributable reason: HATCH, open, bulge, fitted POLYLINE, 5 vertices, duplicate corner, collinear corner, bow-tie, Coordinates read failure, ObjectName read failure, missing TK, two TK on one row, non-numeric TK, radius-scope miss;
- 18 rows total, 13 columns, `sep=,`, `out.closed == 1`;
- source entity table and areas deep-equal before/after, no created/edited entities, and the existing `cpg-export` output is byte-identical before/after the new scan;
- cancellation at either prompt, existing destination, failed open and failed write each write nothing and report; failed write still closes the stream.

`scripts/check_kl_export.py:1968` `case_quad_hardening` adds the review-driven cases listed below (station edit/erase, bind order/tie, other-space overlap, midpoint neighbour, unreadable duplicate label, per-object property failure, formula/newline fields). Both cases passed in the final run.

Host stubs extended only for the actual native surface used: `findfile`, `getfiled` destination, `open` failure, `write-line` failure, `close` counting (`scripts/check_kl_export.py:977-981`, plus `file_path`/`existing`/`open_fail`/`write_raises`/`closed` on the run record at 315-319). No calculation was duplicated in Python.

## Encoding / contract preservation

- `autolisp/hoang_566.lsp` and `autolisp/hoang_566.dcl` remain UTF-8 with one BOM and CRLF only; `load_source()` asserts this on every run and the DCL bytes are asserted in the new case.
- Reads stay ActiveX-only (`h566-polyverts`, `vla-get-ObjectName`, `vla-get-Closed`, `h566-read`); no `entget`.
- No registration schema, `h566-polyverts`, `tb-closed-p`, `bc-records`, `cp-reg-dongs` or `cpg-export` contract was changed.
- No drawing edit, annotation, marker write, Excel/CAD/MCP call, or workbook write.

## Corrections after coordinator review

Local self-check only; no external peer review was run and no review agent was invoked.

- Station identity now comes from the registration payload (`nth 12`). Regression edits and erases the live station entity after registration and still expects the original station in CSV.
- `ltq-bind`/`ltq-one` localize `row`; a strictly nearer row clears an earlier far tie, and a tie at the winning distance refuses. Regression covers far-tie-then-nearest in both registration orders plus a real nearest tie.
- The report is confined to the current drawing space: `CTAB` gates candidates and labels via `410`, and each object only uses registrations/bands whose OwnerID matches its own. Regression puts an overlapping quad and TK label in `Layout1` while working in Model, and asserts only the model object is reported (with its model TK, not the overlapping one).
- An unreadable label or TK `ssget` failure stops the whole report with a diagnostic; regression has one readable and one unreadable duplicate label and expects no file, no rows.
- A metadata/visibility failure on one candidate (e.g. `Visible`) is caught per object into one identified blank row (handle preserved, or a printed entity token when the handle read also fails); a later valid sibling still reports. Exact selected-layer membership is rechecked, and the command-line rejection now names the station.
- Text fields are formula-safe and line-break-safe through `ltq-csv`/`ltq-txt`; numeric coordinate/Htim fields stay numeric (negative values valid). Regression uses a registered station `=HYPERLINK("x")` and a raw TK containing a newline.
- Label ownership is computed across **all** same-space registrations, not only in-window rows. Regression places a TK label exactly on the inclusive band midpoint of two same-X registrations where only one row is in the window; the object is refused as shared instead of accepting the shown row's datum.
- `ltq-trim` was removed in favour of native `vl-string-trim`; the bounded evaluator got a one-line stub instead of a production reimplementation.
- Final coordinator regression first failed for a floating model viewport (`CTAB=Layout1`, `CVPORT=2`). The report now uses effective model space whenever CVPORT > 1, and checks the current paper layout only when CVPORT = 1; the behavioral check passes.
- TK ownership is cached once per OwnerID for the duration of this report, instead of being rebuilt for every candidate. An instrumented multi-object check asserts at most one ownership build per space; no cross-command cache is kept.
- Final coordinator guards stop explicitly on failed TK enumeration/visibility reads and unknown registration OwnerID. Candidate iteration variables are local. All five named offline checker commands passed on the corrected feature; `check_kl_export.py` and `git diff --check` were rerun after the last fail-closed marker guard and passed. Native UAT remains pending.

## Native failure follow-up — 2026-10-26

The first native run failed: handles `296F72C`, `296F726` and `296F71F` at `Km 36 + 779.98` were all reported as `polyline không đóng`; zero objects received X/elevation values. Root cause: the closure guard compared the `vla-get-Closed` VLAX Boolean symbol with the numeric literal `-1`, which native `vla-get-*` never returns, so every genuinely closed outline failed; it also conflated a read failure with a known-open outline. The fix compares with `:vlax-true` as `tb-closed-p` does and reports a failed read distinctly. The initial offline PASS results above did not establish native acceptance, and no native object has been re-read. Follow-up evidence, the correction and the RED/GREEN regression are tracked in `.planning/debug/h566-quad-closed-flag.md`. The supplied CSV remains read-only; native retest of these three handles is still required.

### Second native attempt and follow-up

The user reran after the Closed correction: the two LDXKC objects now reach the raw-count gate (5 and 6 vertices), and the TC object reaches the datum gate (6 matching Text TK labels). Zero objects still computed. The follow-up recognizes geometric four-sided outlines with redundant strictly-collinear vertices or one repeated closing endpoint, without changing their boundary; true extra corners, backtracks, crossings, duplicates and raw bulges remain refusals. Ambiguous TK now prompts for an explicit per-row operator pick from the matched candidates; Enter/Esc skips. The same selected label is reused for that row's objects and remains audited in the CSV. New geometry and six-label selection regressions pass, as do the five named offline checkers. The supplied logs do not prove the native 5/6 vertices are redundant; native retest after these follow-up changes remains pending. See the debug file for RED/GREEN details.

### User correction: automatic Text TK discovery required

The user explicitly rejected the added per-row TK selection: the report must automatically find the numeric Text TK using the already-saved horizontal offset to the registered axis. The manual-choice follow-up described above is superseded, not accepted native behaviour. `ltq-tk-pick` and all TK selection prompts are removed. The current resolver requires the saved signed relation `registered axis - TK alignment X = saved TK offset`, the same drawing space, and the local row band built from same-column Lý trình headings including unregistered neighbouring sections. A single registration therefore no longer opens its band over all six TK labels. Exactly one numeric local match provides Htim; genuine local duplicates or read uncertainty still refuse rather than guess. `case_quad_tk_auto` covers saved offsets 0/+2.5/-2.5, restart without sample ENAMEs, durable identity, other layouts/columns, duplicate refusal, unreadable neighbouring-heading stop, source immutability and zero pick prompts; all five offline checkers PASS after the final guard. No additional calibration input/schema was added. Native end-to-end UAT remains pending.

### Further native ambiguity and numeric-first correction

A later native run now passes geometry for all three objects but still reports two local TK candidates and zero accepted objects. The user asks how many texts match saved dX `-0.25`; the older log cannot establish the actual saved value, raw labels or a whole-space count. `ltq-entries` now tests uniqueness among numeric local heights, not all readable text annotations. One numeric plus one nonnumeric text resolves automatically; two genuine numeric heights remain refused. `ltq-diags` prints once per row: actual saved dX with `Xtim - XText` sign convention, expected Text X, whole-space/local/numeric counts and refused candidates' handle/raw/dX/X/Y/classification. New mixed/numeric/all-nonnumeric and signed -0.25/wrong-side +0.25 regressions PASS; all five named offline checkers PASS after final changes. No native Text TK was read here; the two real labels and end-to-end result remain unverified.

### User-approved higher-position selection — 2026-10-26

The subsequent native diagnostic log identifies both numeric local candidates as raw `207.06` with signed dX `-0.25`: `1BCD7CE` at bbox-midY `2442067.0812231` and `264E7F9` at `2442070.6812231`. The user explicitly requested `chọn text nằm cao hơn`. Quick `261026-egg` implements the unique highest bbox-midpoint-Y rule after the unchanged signed-X, local-row, space and numeric filters. This supersedes the blanket two-numeric refusal above; highest-Y ties within 1e-6 and shared ownership still refuse, with no lower fallback or manual pick. The actual-coordinate regression selects `264E7F9` / Htim `207.060` in both orders. All five offline checkers PASS; native acceptance of this latest change is still pending. See `../261026-egg-h566-ch-n-text-tk-c-v-tr-y-cao-nh-t-tron/261026-egg-SUMMARY.md`.

### Native user confirmation — 2026-10-26

The user subsequently reports `đã tính được, khoảng cách và cao độ`: the original no-coordinate failure is resolved in their native run. No new coordinate CSV was supplied for independent value/rounding audit, so this is partial native confirmation, not acceptance of every test case. A separate label-registration refusal at Km35+700 is being investigated in `.planning/debug/h566-register-proxy-block.md`.

## Known limitations

- Native AutoCAD has **partial user confirmation** that X/elevation now computes after the earlier failed attempts. Automated PASS results above are still bounded-evaluator/host-stub evidence; no independent native numeric audit or full edge-case acceptance is claimed.
- The upper pair is defined for genuinely four-sided outlines. Redundant strictly-collinear vertices and one repeated closing endpoint preserve the same boundary; real extra corners, bent tops, arcs and two-pair ambiguities are refused rather than approximated.
- Only the WCS-aligned plane (OCS normal `(0,0,1)`) is supported; other extrusion planes are refused.
- The scan refuses an existing destination path; overwriting an approved CSV is deliberately not offered.
- One TK label shared by multiple same-space registrations is ambiguous even when only one of those registrations is in the scan window.
- Text TK must be one whole signed decimal (dot or comma). Unsupported inline MTEXT formatting or extra non-numeric content is reported, not interpreted.
- `commits: 0` — the operator's dispatch explicitly prohibited stage/commit/push; HEAD remains `7e0bb797f20d6fc5038cd25cd4f5b371a78837de`.
