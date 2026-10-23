---
status: awaiting_human_verify
trigger: "tốc độ đăng ký chậm, có cải thiện cái này được không?"
created: 2026-10-23
updated: 2026-10-24
offline_verification: passed
native_uat: pending
---

## Current Focus

hypothesis: CONFIRMED offline — dot verification used named-app entget and overlapping obstacle geometry was decoded for every tag retry; intersection tests continued after the first blocker. The native dominant registration stage is still unmeasured. The supplied marker read is already fast (62 candidates, fallback=0, raw/decode at the timer's 0.000s resolution), and rejection logs alone do not locate the delay.
test: Implemented GetXData dot read-back with safe fallback, lazy geometry reuse scoped to one tag-placement call, and short-circuit segment hits. New regressions went RED on the old code, then all three checkers passed with unchanged identity/clearance/output safeguards. Added native registration phase timings, including sample calibration before resolver processing.
expecting: Preserve exact station/guide/Text TK identity, original upper endpoint vs calibrated axis, source visibility and immutability, all 32 real tag-clearance attempts, failed-attempt cleanup, repeat ownership and one-command Undo. No persistent geometry cache and no tolerance widening. Native speedup is NOT claimed yet.
next_action: User manually APPLOADs the updated LSP on a work copy and repeats H566 -> Đăng ký. Confirm [doc-it-lap] and return phase timings, success/refusal counts and geometry/Undo observations. No host, staging or commit is performed by this session.

## Symptoms / Native Evidence

expected: Multi-section H566 Đăng ký completes faster without changing accepted/rejected sections or source geometry.
actual: User reports slow registration. Supplied log registers 42 sections, reports many station-X and signed Text TK-X mismatches, and refuses KM121+380.00 because all 32 H566 label positions are blocked by A210BE/LWPOLYLINE on Diachat TN.
errors: No crash. Some guides remain unregistered; refusal diagnostics are data, not permission to relax geometric checks.
timeline: Reported after the user confirmed GetXData fixed registered-centre reading and explicitly committed that work (b185ac8, c0e46f4).
reproduction: User manually runs H566 -> captured window -> Đăng ký on the KM121 drawing. No native elapsed registration total was supplied. ZOOM 0.031s/0.031s/0.000s, marker selection 0.125s, names/raw/decode 0.000s.

## Boundaries

- Source/offline only; no AutoCAD, DWG, GUI, host COM/MCP, external AI CLI or peer-host access. No new/replacement agents; prior cancelled agent remains cancelled.
- No staging, commit, push, reset, checkout or stash. Prior commit-all authorization is complete.
- Native checkpoints stay manual; never infer geometry/Undo acceptance from command output alone.
- Preserve source-read policy, H566REG V2, original handles/layers/XYZ, exact captured-zone and circle/radius consumers, current-layer/current-space/Undo/error cleanup.
- Preserve one UTF-8 BOM and CRLF in LSP/DCL; do not touch src/kcs_cli/main.py (SHA256 ac77c591e67351ae5d86c5e333d526b6cf20ed7183d8768626e8fbdd1c4d6689).

## Related Sessions

- h566-drawing-still-slow.md: GetXData bulk marker reader; user-confirmed centre stage 20.704s -> 0.219s, not a registration benchmark.
- h566-many-sections-slow.md: existing command-local obstacle boxes and evidence reuse; real tag sizes and stale-marker cache safety are mandatory.

## Evidence

- Initial working tree clean on v1.4 at c0e46f4. GSD debug initialized with @opengsd/gsd-core 1.18.0.
- Caller trace: GUI Đăng ký -> c:GIUAK98 -> cp-st-dongs/cp-st-resolve, one obstacle-box cache and cp-reg-marks, then cp-reg-one per resolved row. cp-reg-one -> cp-reg-dot twice + cp-reg-tag-put -> cp-reg-blocker/cp-reg-obst-p up to 32 times.
- Baseline cp-reg-dot verified each new SOLID with named-app entget. Baseline cp-reg-obst-p read overlapping entities and tb-segs anew for every label attempt. These were code-level repeated reads, not yet proven native dominant stages.

## Fix / Offline Verification — 2026-10-24

- cp-reg-dot reuses cp-reg-com-ed (GetXData/metadata) to verify its newly created owned SOLID. API or invalid-envelope failure falls back to named-app entget. A successful read lacking H566REG still deletes the undurable dot, as before. No source-guide read policy or schema change.
- cp-reg-tag-put dynamically binds *REG-GEOM* for this single placement call only. cp-reg-obst-p lazily decodes an object only after its real box overlaps a candidate, retains its straight segments including the closing edge, and reuses them across retries. Nil/unsupported/error geometry remains a conservative whole-box blocker. The next tag call starts fresh, and normal/Esc unwinding releases the cache. Nothing persists across sections/commands.
- Segment traversal now stops at the first intersection with vl-some; bbox padding, actual text boxes, obstacle ordering/first-blocker identity, all 32 placements and atomic failure cleanup are unchanged. No heuristic search radius or obstacle exclusion.
- RED normal-dot regression: old code issued one named-app entget instead of zero. GREEN direct/wrapped COM output uses zero entget; forced API/wrong-app errors use exactly one named-app fallback; missing XDATA deletes the created dot.
- RED blocked-polyline regression: 32 decodes, 4128 segment tests, 32 actual tag creations/removals. GREEN: one decode, 32 segment tests, still 32 tag creations/removals and the same Diachat TN refusal. These are bounded synthetic work counts, NOT native speed factors.
- Straight/curved/filled/decoding-error obstacles remain blocked conservatively. A second call using changed geometry on the same entity succeeds at the first valid position (two edge tests), proving the cache does not escape its call. Injected Escape after the first blocked attempt confirms a populated cache unwinds.
- Existing mixed-size old tag, wide current text, closing-edge/frame, source immutability/visibility, duplicated ownership, repeat registration, failed-dot/tag cleanup and Undo/consumer tests all pass. X/TK mismatch resolver is untouched.
- Registration now prints doc-mau-va-hieu-chuan, ghep-ly-trinh-dong-TextTK, mo-Undo-va-doc-hop-vat-can, doc-marker-cu, tao-cham-va-dat-nhan, dong-Undo-va-tra-cai-dat and tong-dang-ky. The total encloses all phases and is not additive. GUI timing begins at command entry; command-line timing can include manual prompt waits. The many-section command regression requires these labels with a numeric synthetic clock; this checks instrumentation, not native speed.
- Final commands PASS: uv run --no-sync python -X utf8 scripts/check_kl_export.py; scripts/check_cpdg_boundary.py; scripts/check_low_line.py; git diff --check. LSP one BOM, 8804 CRLF, zero bare LF; DCL one BOM, 348 CRLF, zero bare LF. Protected CLI hash unchanged. No host access, agent dispatch, staging, commit or push.

## Native UAT — pending

User manually APPLOADs autolisp/hoang_566.lsp on a disposable work copy and repeats the SAME registration window/samples. Confirm bat-dau-dang-ky [doc-it-lap], return all registration timing lines (especially calibration, matching, obstacle boxes and label creation), accepted/refused counts, tag clearance and one-command Undo observations. The original log reports 42 accepted sections and blocked KM121+380.00; do not silently admit that blocked row or mismatch rows for speed. There is no native registration elapsed-time baseline or speedup result yet. No host checkpoint is auto-approved.
