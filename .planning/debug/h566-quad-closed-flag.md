---
status: resolved
trigger: "H566 Quet X/cao do rejects all three native candidates as polyline khong dong and produces 0 successful objects"
created: 2026-10-25
updated: 2026-10-26
---

## Current Focus
hypothesis: The user's latest native log proves both local labels are numeric 207.06 with signed dX -0.25, at different geometric Y values. The user explicitly requested the higher-position text. Quick 261026-egg now selects the unique highest bbox-midpoint Y after the unchanged eligibility and numeric filters; this supersedes the blanket two-numeric refusal.
test: All five offline checkers PASS. The supplied coordinates select 264E7F9 / raw 207.06 / Htim 207.060 in both enumeration orders. Highest-Y ties within 1e-6 and shared ownership still refuse; signed offsets, geometry-Y versus numeric value, order independence, diagnostics, source immutability and zero pick prompts are covered. Parent reran KL checker and git diff --check successfully.
next_action: The user now confirms that horizontal distances and elevations compute in AutoCAD. The original no-coordinates issue is resolved by this user report; exact native CSV values and broader cases have not been independently audited. A separate label-registration failure at Km35+700 is tracked in h566-register-proxy-block.md, not a renewed TK-selection failure.

## Symptoms
expected: Three eligible quadrilaterals should report upper-left/right x and elevation; real non-quadrilaterals must still be reported and skipped.
actual: All three report polyline khong dong; CSV has blank X/H fields, 0 accepted, 3 skipped.
error: Handles 296F72C, 296F726 on 566_CPDG_LDXKC and 296F71F on 566_CPDG_TC, station Km 36 + 779.98.
timeline: First native use of the newly implemented Quet X/cao do button.
repro: H566 -> Tinh KL -> Quet X/cao do -> pick two window corners -> save new CSV.

## Evidence
- User supplied native console log and CSV templates/that_khe/TN_KM35-KM40_  TKKTPD.csv. CSV read-only inspection confirms all three rows have the closure error and no coordinates. Legacy encoding is present; do not rewrite it.
- autolisp/hoang_566.lsp:5502-5507: quoted vla-get-Closed read compared with the numeric literal -1, with the read error and the "open" verdict sharing one branch.
- WITHDRAWN 2026-10-26: an earlier note in this session claimed `:vlax-true` equals -1 and blamed the quoted accessor for the failure. Both claims were unsupported; the quoted accessor is legal and the symbol/number mismatch is the defect.
- autolisp/hoang_566.lsp:178: existing shared tb-closed-p uses (= (vla-get-Closed obj) :vlax-true).
- scripts/check_kl_export.py is the existing bounded behavioral evaluator/harness. All five offline scripts passed for the initial feature, not native proof.
- CORRECTED 2026-10-26: `:vlax-true` is NOT interchangeable with the raw number -1 for `vla-get-*`. The documented Closed idiom compares `(vla-get-Closed obj)` with `:vlax-true` (Autodesk ActiveX Reference GUID-139FAA7F-D679-4C04-B0AB-0299730C1A34), and an archived AutoLISP discussion distinguishes `vlax-get` numeric -1/0 from `vla-get-*` returning `:vlax-true`/`:vlax-false`. In-repo contract proof: `tb-closed-p` (line 178) compares `(vla-get-Closed obj)` with `:vlax-true`, and `h566-read` code 60 compares `(vla-get-Visible obj)` with `:vlax-false`; the KL area export only counts what `tb-closed-p` accepts. `(/= cl -1)` is therefore a different, always-failing test on a closed object.
- 2026-10-26: `templates/that_khe/cpdg/raw/TN_KM36_TKKTPD.csv` was produced 2026-10-21 from the same unmodified `templates/that_khe/TN_KM35-KM40_  TKKTPD.dwg` (mtime 2026-10-19) and reports 3.360 / 2.100 m2 on 566_CPDG_LDXKC / 566_CPDG_TC at Km36+779.98, the exact station and layers of the three rejected handles. This is supporting context only: an aggregated area does not prove any individual handle's Closed state, and no native object was re-read.
- 2026-10-26: The offline evaluator previously stored `:vlax-true` as -1, so `(/= cl -1)` and `(/= cl :vlax-true)` were indistinguishable offline and the defect could not be reproduced. The host now models both constants as distinct `VlaxSymbol` values, and Boolean getters (`Closed`, `Visible`) return them.
- 2026-10-26: With that host model, a source copy of `ltq-shape` whose only change is `:vlax-true` -> `-1` rejects a genuinely closed quad while the real source accepts it (case_quad_hardening 5c).

## Constraints
- Already inside /gsd-debug. Preserve current uncommitted quick 261025-uo7 and all other changes. No git stage/commit/push, source CAD/CSV writes, DWG reads, host/MCP/Excel calls, external review service, or automatic checkpoint approval.
- Confirmed user choices remain: actual upper-edge left/right vertices, numeric Text TK as Htim at registered upper-guide Y, registered axis as Xtim, both axes 1 metre/unit.
- Do not bypass closure validation, repair shapes, add guessed elevations, or silently accept read errors. No speculative helper refactoring.
- Leave native retest pending; do not claim the real three objects or their heights succeeded without fresh user evidence.

## Eliminated
- hypothesis: The quoted accessor `'vla-get-Closed` passed to `vl-catch-all-apply` fails to resolve on the native host, producing an error object that the gate reads as "not closed".
  evidence: `vl-catch-all-apply` legally accepts a quoted function symbol, and the bounded evaluator resolves it through the environment accessor exactly as it does the other quoted getters in this file. No native evidence showed the read itself failing; the documented VLAX Boolean representation difference fully explains all three rejections without it. The lambda form is supported by the evaluator but is not proven necessary, so the source keeps the minimal quoted getter.
  timestamp: 2026-10-26
- hypothesis: The three native polylines are simply open, so the gate is behaving as designed.
  evidence: The comparison defect reproduces on a known-closed synthetic outline, so an always-failing test explains the rejections without assuming the data is open. Supporting context only (not per-handle proof): `templates/that_khe/cpdg/raw/TN_KM36_TKKTPD.csv` was written 2026-10-21 from the same unmodified DWG (mtime 2026-10-19) and reports 3.360 / 2.100 m2 on 566_CPDG_LDXKC / 566_CPDG_TC at Km36+779.98, the station and layers of the rejected handles; an aggregated area does not establish any individual handle's Closed state.
  timestamp: 2026-10-26

## Follow-up: native rerun after Closed fix — 2026-10-26

### Native evidence supplied by the user

- `296F72C`, layer `566_CPDG_LDXKC`: `cần đúng 4 đỉnh, có 5`.
- `296F726`, layer `566_CPDG_LDXKC`: `cần đúng 4 đỉnh, có 6`.
- `296F71F`, layer `566_CPDG_TC`: `nhiều Text TK cùng hàng (6)`.
- All at `Km 36 + 779.98`; zero accepted, three skipped. This confirms progress beyond the old Closed gate, not end-to-end acceptance.
- The first destination was refused because it existed. The second log names `templates/that_khe/cpdg/TN_KM35-KM40_  TKKTPD.csv`, whereas the separately pasted path points to the older CSV in its parent directory. A read of the new logged path did not find a local file in this session; this follow-up relies on the pasted native log, not an invented CSV inspection.

### Follow-up code changes

- `ltq-norm4` reduces only one repeated closing endpoint and strictly-between collinear vertices. Every raw bulge is checked first. A simple identical four-corner boundary is then checked by the existing plane, corner, crossing, area and upper-edge gates. A true pentagon/hexagon, backtrack, arc or nonadjacent duplicate is still rejected. No actual native coordinates were supplied, so this does not assert that the real 5/6-vertex objects qualify.
- `ltq-tk-pick` lets the native operator explicitly select one of multiple already-matched TK candidates for that registered row. It never chooses the nearest/first/highest label or invents a vertical calibration. Wrong-layer/space/noncandidate selections retry; Enter/Esc skip. A single candidate remains automatic. The chosen handle, raw text and parsed Htim stay in the existing CSV columns, and one per-row choice is reused across its objects. Shared-label refusal across registrations is unchanged.
- Distinct diagnostics remain: raw versus actual corner counts on a failed normalized outline; unchosen ambiguous datum versus actual invalid numeric TK.

### Follow-up regression evidence

- `case_ltq_shape_normalize`: true four-sided raw5/raw6, reversed/rotated outlines and repeated closing point accepted; genuine five/six corners, bulges on removable points, backtracks, duplicates and bow-ties rejected; source table unchanged.
- `case_quad_tk_choice`: one registered row plus six same-X labels and two objects. RED before the change: `AssertionError: [['tk2']]` (explicit datum choice remained unused). GREEN after the change: selected `-3,25` yields Htim `-3.250`, both top heights `-8.250`, and the selected label handle/raw text on both rows. Station and other-layout picks retry; Enter/Esc skip with blank coordinates; source table unchanged. The original ambiguous-TK regression explicitly declines the new prompt and retains its refusal assertion.
- Re-run: `check_kl_export.py`, `check_h566_activex.py`, `check_cpdg_boundary.py`, `check_low_line.py`, `check_h566_registration_perf.py` all PASS (offline only); `git diff --check` exit 0. The KL checker also asserts UTF-8 BOM and CRLF preservation.
- No CAD/DWG/GUI/MCP/Excel operations, source CSV writes, stage, commit or push. Native UAT after these follow-up changes is still pending.

## Automatic TK correction — 2026-10-26

The user clarified: `bạn phải tự tìm text tk là cao độ dựa vào khoảng cách ngang đến tim tuyến đã đăng ký trước đó (khoảng cách ngang đến tim cũng đã được lưu)`. The manual `ltq-tk-pick` follow-up above was a rejected approach, not approved behaviour; its helper, call site and choice regression have now been removed.

### Current automatic rule

- `ltq-sts` reads station-like headings on the existing Lý trình layers in the effective layout once, including unregistered sections. It records alignment X, bounding box, entity identity and OwnerID. Read/visibility/space uncertainty stops the report rather than dropping a possible row boundary.
- `ltq-st-col` gets the station column and row reference from the durable source station handle when live; otherwise it uses `registered axis - saved station offset` and the registered centre Y. Existing station and TK signed offsets remain independent.
- `ltq-tk-for` uses `registered axis - Text TK alignment X = saved Text TK offset` within 1e-6, the local row band from same-column station headings, and the same drawing space. This stops one registration from treating an entire six-section column as one row.
- Exactly one matching numeric label provides Htim. No label, malformed text, a genuine local duplicate or shared ownership is reported and skipped, never guessed. Handle/raw TK/Htim remain in the existing CSV fields. Ownership remains cached once per space.
- No TK selection prompt, no new calibration fields and no geometry/formula changes. Boolean and identical-boundary quadrilateral fixes remain intact.

### Automatic regression evidence

- `case_quad_tk_auto` replaces `case_quad_tk_choice`: one registered station plus five unregistered neighbouring headings and six same-X TK labels yields the correct label automatically for saved offsets 0, +2.5 and -2.5, with zero native pick prompts and two objects sharing one ownership build.
- A fresh test host has no sample ENAMEs, only persisted registrations/scalars. Saved station X also resolves the column after source erasure; edits preserve the durable station identity in output. Other columns/layouts do not compete; a genuine same-band duplicate remains refused; missing source and missing station offset remain ambiguous, not guessed.
- Parent added an unreadable-neighbour regression. RED: a TextString read error on a neighbouring heading was silently skipped and generated CSV ambiguity rows. GREEN: `ltq-sts` now reports read failure and stops before a file prompt/write; no possible boundary is silently discarded.
- After the final guard: `uv run --no-sync python -X utf8` on `scripts/check_kl_export.py`, `scripts/check_h566_activex.py`, `scripts/check_cpdg_boundary.py`, `scripts/check_low_line.py`, `scripts/check_h566_registration_perf.py` all PASS; `git diff --check` exit 0. KL checker asserts single BOM and CRLF. No native UAT, DWG/CSV source changes, stage, commit or push.

## Further native evidence: two local TK candidates

The next native run reports `nhiều Text TK cùng hàng (2); không xác định được cao độ tim` for all three handles `296F72C`, `296F726`, `296F71F` at `Km 36 + 779.98`, with zero computed objects. This is evidence that all three now pass the closure and four-corner geometry gates, but automatic numeric datum ownership is still not accepted. The user asks how many Text TK have horizontal distance to the registered tim/dóng of `-0.25`.

The pasted log only proves that two objects passed the current local matching predicate; it does not identify either raw text/handle/coordinates or show the actual stored signed offset. It cannot establish a whole-drawing count or confirm both are numeric elevations. The code's convention is `dX = Xregistered axis - XText TK`, so `dX = -0.25` places Text TK at `Xaxis + 0.25`. Numeric filtering and once-per-row candidate diagnostics are being implemented to answer the next native log without a manual picker or guessed choice.

### Numeric-first correction and diagnostics (offline completed)

- `ltq-entries` now parses readable local candidates as whole signed numeric heights before uniqueness: one numeric candidate is automatic even if a readable nonnumeric annotation shares its X/band; two numeric candidates remain a blank-coordinate refusal; all-nonnumeric evidence reports `Text TK không phải số`. Unreadable-label and shared-ownership fail-closed guards remain unchanged.
- `ltq-diags` prints once per row via the report cache: registered Xtim, actual saved `tkoff`, the explicit convention `dX = Xtim - XText`, expected Text X, whole-space same-X count, local-row count and numeric-local count. Refused rows list each local candidate's handle, literal raw text, computed dX, alignment X, bbox-mid Y and numeric classification. It does not hard-code -0.25 or claim native counts not measured. Parent localized the new loop variable and uses a literal printed string for raw candidate text.
- `case_quad_tk_auto` now covers one numeric plus one nonnumeric label (RED under old count semantics; GREEN numeric selection), two numeric labels (refused with details), all nonnumeric (clear refusal), saved -0.25 with a +0.25 wrong-side impostor excluded, neighboring row exclusion, diagnostic values and exactly one row diagnostic for three geometry objects. Source data remains unchanged and no TK pick is possible.
- All five named offline checkers PASS after the final changes; `git diff --check` exit 0. BOM/CRLF assertions pass. No AutoCAD/DWG/GUI/MCP/Excel call, native count, source CSV write, stage, commit or push. The real two candidate values remain unknown until the new diagnostic log is run in AutoCAD.

## Higher-position policy authorized — 2026-10-26

The user supplied the next native diagnostics: Xtim `445245.7542094`, saved tkoff `-0.25`, expected Text X `445246.0042094`, six same-X labels in the space and two numeric labels in the local row. Both local labels read `207.06`: handle `1BCD7CE` at bbox-midY `2442067.0812231`, and `264E7F9` at `2442070.6812231`. Both have dX `-0.25`; taking an unsigned offset is not the cause. The predicate remains `abs((axisX - textX) - savedtkoff) <= 1e-6`, preserving the sign of the actual offset.

The user then explicitly requested `chọn text nằm cao hơn`. Quick `261026-egg` adds the shared pure `ltq-tk-top` rule for entries and diagnostics: first find the actual maximum geometric bbox-midpoint Y among eligible numeric labels, then count its ties within 1e-6. One highest label wins; top ties and shared ownership still refuse, without falling back to a lower label. Numeric elevation magnitude does not rank candidates. The selected handle/raw/midY and `highest-position-Y` rule are logged.

The real-coordinate synthetic regression selects `264E7F9` / raw `207.06` / Htim `207.060` in both orders. All five named offline checkers and `git diff --check` PASS, including tolerance-chain permutations, geometric-versus-numeric ranking, eligibility and ownership refusals, immutable source data and no TK pick. These results do not establish native end-to-end success; that rerun remains pending. No stage, commit, push, host action or source CSV write.

## Native calculation confirmation — 2026-10-26

The user subsequently states `đã tính được, khoảng cách và cao độ`. This resolves the reported no-coordinate/no-height symptom by genuine native user feedback. No new coordinate CSV was supplied, so exact values, rounding and full edge-case acceptance remain unaudited. Their accompanying log reports a separate registration-label obstruction at Km35+700; that issue is tracked independently in `h566-register-proxy-block.md`.

## Resolution (original Closed gate)
root_cause: "ltq-shape compared the value returned by vla-get-Closed with the numeric literal -1: (or (vl-catch-all-error-p cl) (/= cl -1)). Native vla-get-* returns the VLAX Boolean symbols :vlax-true / :vlax-false (numeric -1/0 is what vlax-get returns), so (/= cl -1) is true even for a genuinely closed polyline. Every candidate was therefore reported as 'polyline không đóng'. The same single branch also made a property-read failure indistinguishable from a known-open outline, which is why the native log looked like three open polylines. The quoted accessor passed to vl-catch-all-apply is legal and was not the cause; this was confirmed against the documented Closed idiom and the in-repo tb-closed-p contract."
fix: "ltq-shape keeps the minimal quoted getter (vl-catch-all-apply 'vla-get-Closed (list obj)), compares the result with the documented :vlax-true symbol exactly as tb-closed-p does, and splits the two outcomes: a failed read is reported as 'không đọc được trạng thái đóng polyline (Closed)' while a real :vlax-false still reports 'polyline không đóng'. No object is closed, repaired or mutated; every other geometric check (type, vertices, bulge, OCS normal, duplicates, collinearity, bow-tie, area, upper-pair uniqueness) is unchanged."
verification: "RED/GREEN in the existing bounded evaluator. The host now models :vlax-true/:vlax-false as distinct VlaxSymbol values instead of -1/0, and both Boolean getters (Closed, Visible) return them. RED: case_quad_hardening 5c redefines ltq-shape from the real source with only :vlax-true replaced by -1 and asserts it rejects a genuinely closed quad with 'polyline không đóng' - the exact old comparison. GREEN on the real source: the same closed quad is accepted, a real open outline is still rejected, and case 5b still reports a Closed read failure distinctly with blank coordinates while a later valid sibling reports OK. Commands: `uv run --no-sync python -X utf8 scripts/check_kl_export.py` PASS; `scripts/check_h566_activex.py` PASS; `scripts/check_cpdg_boundary.py` PASS; `scripts/check_low_line.py` PASS; `scripts/check_h566_registration_perf.py` PASS; `git diff --check` exit 0 (only the pre-existing repo LF/CRLF advisory warnings). Source still has exactly one UTF-8 BOM and CRLF only (9709 CRLF / 9709 LF). NOT proven: the three native objects were not re-read; no AutoCAD, DWG, MCP, GUI or Excel operation was performed. Native retest remains pending."
files_changed:
  - autolisp/hoang_566.lsp
  - scripts/check_kl_export.py
  - scripts/check_cpdg_boundary.py
  - .planning/debug/h566-quad-closed-flag.md
  - .planning/quick/261025-uo7-h566-scan-quadrilateral-vertex-offsets-a/261025-uo7-SUMMARY.md
  - .planning/STATE.md
