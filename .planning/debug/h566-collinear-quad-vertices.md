---
status: resolved
trigger: "trong autolisp, trong phần tính khoảng cách và cao độ, hiện tại có lỗi nếu object có nhiều hơn 4 đỉnh, nhưng có vài đỉnh nằm trong một đường thẳng, thì nó vẫn báo lỗi, fix cho tôi"
created: 2026-10-26
updated: 2026-10-26
---

## Current Focus

hypothesis: The raw cross-product tolerance in ltq-mid-p rejects floating-point representations of points snapped onto straight edges at native drawing coordinates.
test: Execute actual ltq-shape and ltq-mid-p Lisp defuns through the existing bounded evaluator, including near-endpoint snaps and the closing seam.
expecting: Redundant on-edge vertices reduce to the same four-corner outline; real bends and malformed geometry remain refused; source entities stay unchanged.
next_action: Offline fix and all five checker runs complete; native AutoCAD UAT not run. Leave changes uncommitted for the user to reload and try.

## Symptoms

expected: Accept valid four-sided objects with additional collinear vertices without modifying the source object.
actual: Some objects with more than four stored vertices are refused in the distance/elevation feature.
errors: Exact user error not supplied; reproduced "cần đúng 4 đỉnh, có 5 góc thực sau kiểm tra (5 đỉnh gốc)".
reproduction: H566 > Tính KL > Quét X/cao độ, closed zero-bulge outline with an additional vertex snapped onto a sloped edge.
timeline: Not supplied; investigation used the current source.

## Constraints

- GSD debug entry invoked before edits; changes remain uncommitted. No commit or push requested.
- Offline only: no AutoCAD, Excel, DWG, GUI or native-host operations; no user checkpoint approval assumed.
- Fix the shared predicate, reuse the existing evaluator/check scripts, and preserve geometry refusal gates.
- GitNexus has no kcs-tool index; callers traced with Grep instead.

## Eliminated

- hypothesis: A separate raw vertex-count gate rejects every >4-vertex object.
  evidence: ltq-norm4 already cyclically removes redundant vertices; exact small-coordinate raw5/raw6, reversed winding and closing-seam cases pass. No second distance/elevation validator exists.
- hypothesis: The heavy POLYLINE path uses a different validator.
  evidence: Both native 2D polyline types use the same ltq-shape -> ltq-norm4 -> ltq-mid-p chain.
- hypothesis: Closure, bulge or duplicate checks cause this reproduced error.
  evidence: Those paths have different diagnostics; the native-scale on-edge case reaches the actual-corner-count gate.

## Evidence

- timestamp: 2026-10-26
  checked: Full call chain and callers
  found: lt-gui-quad-run -> ltq-report -> ltq-one -> ltq-shape -> ltq-norm4 -> ltq-mid-p. The only caller of ltq-mid-p is ltq-norm4; the only caller of ltq-norm4 is ltq-shape; ltq-one is the only caller of ltq-shape.
  implication: Correcting the shared predicate covers the feature without caller changes.
- timestamp: 2026-10-26
  checked: Native-scale reproduction through the real Lisp evaluator
  found: On an edge from (445245.7542094,2442067.0812231) to (445255.7542094,2442087.0812231), interpolated points at t=1/3 and 2/3 give cross products of magnitude approximately 1.164e-9; the original absolute 1e-9 bound rejects them although the four-corner outline passes.
  implication: Cross product has area units and needs length normalization to express a positional tolerance.
- timestamp: 2026-10-26
  checked: Initial angular candidate, max(1e-9, 1e-9*|ab|*|bc|)
  found: This passes middle-of-edge cases but still rejects interpolated on-edge points at t=1e-5, 1e-4 and 0.9999. Extended case_ltq_shape_normalize fails at t=1e-5 with the same five-corner error.
  implication: Multiplying the two subedge lengths makes the tolerance too small near an endpoint; this candidate was superseded, not shipped.
- timestamp: 2026-10-26
  checked: Chord-length tolerance, max(1e-9, 1e-9*|ac|)
  found: The actual ltq-shape regression passes at t=1e-5, 1e-4, 1/3, 2/3 and 0.9999 both within an edge and across the last/first seam. A near-endpoint 1e-7 bend and genuine five/six-corner shapes remain refused, along with arcs, duplicates, backtracks and bow-ties. Source entities are asserted unchanged.
  implication: A 1e-9 perpendicular-distance tolerance handles rounding independently of the redundant vertex's position; the legacy area floor preserves short-edge behavior.
- timestamp: 2026-10-26
  checked: Expanded export digest and patch hygiene
  found: export_equivalence_digest() returns (633, '656f58880b82a2b67eb82552bf4bdc35873cd5b499ba6599f8d52955f7c7ff76'). git diff --check passes. Lisp retains one UTF-8 BOM; the Lisp and both check scripts retain CRLF-only line endings.
  implication: Frozen digest updated for the extra regression host scenarios; complete final checker rerun pending.

## Resolution

root_cause: ltq-mid-p compared an area-valued cross product with an absolute 1e-9 bound. Floating-point rounding at native drawing magnitudes prevented legitimate redundant vertices from being removed, leaving more than four apparent corners.
fix: Compare abs(cross(ab,bc)) with max(1e-9, 1e-9*distance(a,c)), i.e. perpendicular distance to the full chord with the legacy area floor. Keep the positive-dot backtracking test and all existing closure, bulge, duplicate, OCS, turn and crossing gates. No entity modification, new helper, dependency or caller change.
verification: Final actual-Lisp normalization regression PASS, including near-endpoint and closing-seam snaps and a genuine near-endpoint bend. All five final commands `uv run --no-sync python -X utf8 scripts/<checker>` exit 0: check_kl_export.py, check_h566_activex.py, check_cpdg_boundary.py, check_low_line.py, check_h566_registration_perf.py. The final performance/export checker verifies the frozen 633-host digest and all existing CSV/refusal byte oracles; git diff --check passes. Native AutoCAD UAT NOT run; the user's exact DWG objects were not opened. No commits or pushes.
files_changed:
  - autolisp/hoang_566.lsp
  - scripts/check_kl_export.py
  - scripts/check_h566_registration_perf.py
  - .planning/debug/h566-collinear-quad-vertices.md
