---
status: awaiting_native_reload_check
trigger: "Mở rộng biên K98 đọc 13 biên nhưng từ chối bien-day-noi-mo-hoac-khong-o-giua; người dùng muốn kéo hai cạnh biên lên như screenshots/7.png."
created: 2026-10-30
updated: 2026-10-31
---

## Current Focus

hypothesis: CONFIRMED selection bug — side mode iterates every side-bearing source and copies both upper-terminal chains, producing 6 polylines including the middle K98 object. User explicitly wants only TWO outward, floor-adjacent side edges from the TWO outer K98 objects per registered section; extension must follow the actual edge at the floor, not an upper terminal edge/bend.
next_action: User must explicitly LOAD the four verified files from C:/h566 in the SAME drawing/session used for the test (station-roles, k98-layers, k98-side, bienk98), then run H566 on a disposable copy and report the load marker plus result. Disk contents are already current; do not ask for another copy or rewrite geometry. Runtime function definitions are not observable from this session, so stale in-memory functions/other override remain hypotheses, not confirmed facts.

## Repeated six-output log after the two-output fix (2026-10-31)

- User reports the same 6-output/10-skip log, still wrong as screenshots/8.png. No native approval; no direct runtime access by this session.
- Read-only comparison NOW: both source/action files in C:/h566 are byte-identical to the repository. Current hashes: k98-side.lsp 620500435803c4f7ce3ff3d080732bac4621695e1ca8968d9be79225eda202eb; bienk98.lsp d70f5e101cb3d7ccac7d03305842d21f38c12c7c41e92acb4f316c74e76b4efe. station-roles.lsp and k98-layers.lsp are also byte-identical.
- Only one disk definition of kb-extend-run, cp-k98-class and h566-op-morongbienk98 was found under C:/h566. No install files were written.
- Current code selects at most two classed objects per station bucket, one output per chosen object. The 6-output/10-skip count matches the superseded both-sides/all-profiles path rather than that two-output contract. The pasted log has one registered station; actual in-memory definitions and bucket count have not been queried. Explicit same-document loads are the next verification step, not a confirmed native fix.

## Native creation works, selection is wrong (2026-10-31)

- User log: created and EXTENDed 6 polylines, skipped 10 sources. User confirms drawing now occurs but not at the requested edges.
- Exact clarification: `tôi muốn 2 biên ở gần đáy 2 object k98 ngoài cùng. nó đang extend giáp đỉnh và extend luôn k98 nằm ở giữa`.
- Qualitative screenshot: screenshots/8.png (Image #30); no metric/source vertices inferred from pixels.
- Clarified target is exactly one outward, bottom-adjacent side per outer source, two total per registered section. Middle sources and the inward side of each outer object are not targets. The earlier per-object two-upper-chain assumption was assistant-generated and is superseded, not an acceptance requirement.
- Existing shared cp-k98-class (station-roles.lsp:145-251) marks the two farthest eligible objects from calibrated TK as LDXKC and other objects TC, refusing cutoff ties. kb-bottom already selects the actual outward lowest uncovered floor edge/endpoint. Reuse these contracts without altering CPDG or the original bottom command.

## Two-output side contract (2026-10-31, supersedes the 6/8-output oracles)

- Native now creates and EXTENDs 6 polylines with 10 skipped, but the user reports the wrong edges: the extension follows the top and the middle K98 object is included. The clarified target is one outward, floor-adjacent side from each of the TWO outer K98 objects per section, two total.
- Selection reuses the shared role rule and the bottom helper; cp-k98-class, kb-floors/kb-bottom and the bottom command are untouched:
  - kb-side-read resolves one source to (segments layer elevation handle) or refuses with a specific reason. Read only.
  - kb-side-bearing marks a source side-bearing only when it has a floor-like edge AND a non-floor edge, so an all-floor stroke (the real 2748996) can never win outer classification.
  - Eligible side-bearing sources of one station bucket are classified by the existing cp-k98-class; only its LDXKC pair is used. TC/middle objects are not targets and produce no output.
  - kb-side-sign reuses the bottom rule: entirely left of the calibrated TK is -1, entirely right is +1, spanning refuses.
  - kb-side-out takes kb-bottom's outward floor end for that side and copies the single real source segment incident to it (exact endpoint match, no join tolerance), requiring it to rise from the floor end. Zero or several candidates refuse (`bien-khong-co-canh-goc-day`, `bien-nhieu-canh-goc-day`, `bien-canh-goc-day-khong-huong-len`), each with en/layer/side.
  - The copy is a two-vertex PLINE from the floor endpoint to the real side point; only its upper end is extended by the unchanged EXTEND/readback path. Nothing snaps, joins or invents geometry, and no arbitrary vertical is drawn.
- Skips count source objects: `cnt-skip = items - specs`, so a station of five sources with two outer outputs reports three skipped.
- RED/GREEN through actual parsed Lisp and the real command body, on a synthetic fixture (labelled synthetic, not a trace of the drawing): left outer U with a bend near its top, middle inverted U, right outer U with a bend near its top, plus an in-scope all-floor source below the base. GREEN: exactly 2 outputs, chains (-10,-20)->(-10,-18) and (16,-20)->(16,-18); one EXTEND whose tokens are exactly those two ENAMEs; `bỏ qua 3 biên`; sources, prior result and layer table unchanged; identical under reversed vertex order. RED with the role filter temporarily widened to accept TC: 4 outputs (`4 != 2`), i.e. the middle objects reappear exactly as the user reported. The old near-top tangent endpoints (-11.06666667,-18) and (17.06666667,-18) are asserted absent, so the fixture discriminates the floor-adjacent segment from the terminal tangent.
- Refusal retained: an eligible outer source whose outward floor end has no real side segment refuses `bien-khong-co-canh-goc-day [en=.. layer=.. side=..]` with zero output and no write. An all-floor batch creates nothing, issues no EXTEND, reports `bỏ qua 4 biên` and `Không có gì để vẽ`.
- Offline evaluator note (harness only, not production): its bounded evaluator copies the environment for helper calls, so functions that set `*CP-K98-WHY*` must be listed in check_kl_export.py's global-defun set; kb-side-read and kb-side-out were added there. In native AutoLISP the setq always propagates.
- Final completion cleanup: removed the now-unused kb-side-chains and its old refusal builder after tracing every caller. The exact native flat-source regression now exercises the live kb-side-read/kb-side-bearing path, not dead legacy code. kb-side-num is used by the current floor-end diagnostic. Foreach variables are local. Empty eligibility skips without invoking cp-k98-class's no-object error. The source module is back under the layout limit; no checker exception was added, and scripts/check_cpdg_boundary.py is byte-identical to HEAD.
- Final verification: static PASS (47 files, 183 ms); K98SideExtensionTests OK (3 tests, 10.187 s), including restored open-type/layer/color, exact upper pick tokens, Undo/sysvar/persisted-input restoration assertions; GUI-routing-only PASS (also exercises existing DAP GUI/topology host-stub cases); layout-only PASS (46 modules/536 defuns, loader and negative cases); git diff --check clean. Source helper and action have one BOM and 300/394 CRLF respectively, no bare LF. No full KL, host operation, deployment or commit. The combined check command exceeded its 60s foreground window, completed in the background with exit 0, and its output was read only after the completion notification.
- Residual unknown: the other native sources and the exact user drawing. Native acceptance is PENDING; the two-output geometry is not claimed as the user's drawing.

## Offline fix for the real input (2026-10-31)

- Replay through the actual parsed helpers: a Drawing holding only the logged source (exact handle, layer, both coordinates, n=1) now returns nil chains with `*CP-K98-WHY*` nil, and the entity is unchanged. RED with the previous guard reproduced the user's line character for character: `bien-day-noi-mo-hoac-khong-o-giua [first-horizontal last-horizontal ; en=2748996 layer=TK-DBO-1803-Mc kết cấu nền mã 3 type=LWPOLYLINE first=0 last=0 n=1 precision=8; edges=(431853.75434913,2442082.30852976)>(431856.15420945,2442082.18218087)]`. GREEN after: no chains, no reason, no write.
- Contract now: `kb-side-chains` counts floor-like edges (`nf`). If every edge is floor-like under the existing `|dx| >= |dy|` and length > 1e-8 test, the source has no side; the function returns nil with the reason left empty (`noside`). The worker in bienk98.lsp counts exactly that case into `cnt-skip`. Every other nil case already carries a specific reason, and that reason is preserved verbatim, so ambiguous profiles still refuse loudly.
- Not skipped, still hard refusals: non-polyline, closed, non-planar, unreadable elevation, no segments, no floor-like edge (`bien-khong-tim-thay-day-noi`), mixed/no-side edge sets that still reach the terminal-horizontal guard, fewer than two retained vertices, top edge not upward, ownership/space, capture/radius, missing layer, readback failure.
- One edge case stays a refusal by design: a flat stroke plus a degenerate zero-length edge is not all-floor, so it reaches the terminal-horizontal guard with diagnostics rather than being skipped. No real input has shown that shape.
- The logged sloping stroke is not treated as a side, not extended, not joined or snapped, and no connecting geometry is invented. The two-terminal-chain extraction for eligible profiles, kb-floors/kb-bottom, the bottom button, EXTEND/upper-only readback and source protection are untouched.
- Batch evidence: adding an in-scope floor-only source to the positive batch keeps the same 8 side outputs, the same copied bottoms, and one EXTEND whose tokens are exactly those 8; `bỏ qua 1 biên` is printed and the flat source and the prior output are unchanged. A batch of four floor-only strokes creates nothing, issues no EXTEND, prints `bỏ qua 4 biên` and `Không có gì để vẽ`, and is not reported as success.
- Final batch oracle pins EVERY output vertex, not just copied bases: the extra flat source is in the captured station/radius but below all copied bases (y=-40), so its virtual boundary under preserved EDGEMODE=1 cannot introduce a different upward stop. All 8 exact output chains still match the original oracle, and every source/prior result is unchanged. No harness or geometry assertion was weakened. All-floor skipping also requires `not bad`, preserving the explicit continuity refusal.
- Final verification: `python -X utf8 scripts/check_autolisp.py` PASS (47 files, 187 ms); `uv run --no-sync python -X utf8 -m unittest scripts.check_kl_export.K98SideExtensionTests` OK (3 tests, 11.407 s, including exact native source and survey-scale diagnostic text); `uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py --layout-only` PASS (46 modules, 532 defuns, loader/layout negative cases); `git diff --check` clean. Both Lisp files preserve BOM/CRLF. No full KL or host execution.
- Residual unknown: the other 12 native sources. They may contain a genuine ambiguous profile, which must still refuse with its diagnostic; they may also be floor-only strokes, which now skip. Native acceptance is PENDING.

## Native diagnostic received (2026-10-31)

- User reports `first-horizontal last-horizontal; en=2748996; layer=TK-DBO-1803-Mc kết cấu nền mã 3; type=LWPOLYLINE; first=0 last=0 n=1`.
- Ordered source edge: `(431853.75434913,2442082.30852976) > (431856.15420945,2442082.18218087)`.
- This edge has positive horizontal span about 2.4 and vertical change about -0.12635. Under the existing classifier it is a horizontal/bottom-like stroke and contains no side chain to extend. It is not evidence of an invalid whole station.
- Native still creates nothing because one such source vetoes all 13. The previous assumption that every source entity must itself contain two terminal sides is disproven by this actual input; do not infer additional unreported source coordinates.

## Reopened after native retest (2026-10-30)

- User reloaded 46 modules from C:\h566 and still got the same refusal after reading 13 K98 sources, 0 skipped. Native acceptance FAILED; the historical synthetic GREEN below is not a successful native fix.
- Read-only byte comparison: repo autolisp/functions/k98-side.lsp and C:\h566\functions\k98-side.lsp are identical (SHA256 fc6e2d33df4a478c6320fcd7e4ea005b107e5f5d2ba321f133bdc9f82353ed8f); action files are also identical (SHA256 5d473c0bc33dc8ede83ec5ea3af143589d4a903b6342b5ee49e646f1ce405765). No deployment/copy was performed by this session.
- The present guard combines bad continuity with horizontal terminal indices under one message. The log alone does not distinguish these branches or identify the source/vertices; do not call the actual cause confirmed until that distinction is established.

## Offline diagnosis stage (2026-10-31) — ordering hypothesis disproven, diagnostics added

- Prior hypotheses that are now closed, not carried forward:
  - Stale deployment — closed earlier by byte-identical files; not retested and not the cause.
  - Synthetic stepped-connector fix — PASSED synthetically, FAILED natively; retained only as history, never as acceptance.
  - Reversed/non-continuous `tb-segs` order — DISPROVEN by reading the actual production reader, not by another fixture. `h566-polyverts` (autolisp/utils/entities.lsp:99-115) emits exactly one `(point bulge)` entry per vertex in entity order; `tb-segs` (autolisp/functions/trim-weld.lsp:93-120) pairs consecutive entries and returns them in order; `kb-src-segs` (autolisp/functions/k98-side.lsp:109-117) only re-tags each segment with its layer, preserving that order. Consequence: for every type kb-side-chains accepts (LWPOLYLINE / POLYLINE), the `(equal (cadr prev) (car sa))` continuity test is true by construction, so the `segment-order` branch is unreachable. The refusal must come from `first <= 0` or `last >= (1- n)`, i.e. the native source's first and/or last edge is predominantly horizontal (|dx| >= |dy|, longer than 1e-8). The third guard, `null first`, has its own message (`bien-khong-tim-thay-day-noi`) and is therefore not the reported key.
  - "Harness source stub differs from production" — not reproducible: `K98SideExtensionTests` drives `c:h566` through the parsed `kb-src-segs` / `tb-segs` / `h566-polyverts` on entity DXF pairs, and the standalone `kb-src-segs` oracle at scripts/check_kl_export.py:8344-8354 exercises the same path. The one remaining unknown is the user's actual vertex order/content, not the code path.
- What was changed (diagnostics only, no geometry): `kb-side-chains` now requests DXF 5 with its existing `h566-read` (no extra host query), and on the side guard sets `*CP-K98-WHY*` to `bien-day-noi-mo-hoac-khong-o-giua [<branch>...; en=<handle> layer=<layer> type=<type> first=<i> last=<i> n=<count> precision=8; edges=(x,y)>(x,y)...]` through new read-only helpers `kb-side-num` / `kb-side-refusal`. Branch labels are `segment-order`, `first-horizontal`, `last-horizontal` (both labels are printed when both ends are horizontal). Coordinates use native `(rtos v 2 8)` in drawing units. `LUPREC` is overridden; `DIMZIN` may suppress zeroes without changing the numeric value. The original scaled-`fix` draft was replaced before handoff because AutoLISP's 32-bit integer range cannot hold ordinary drawing coordinates multiplied by 1e8. The machine-readable prefix and the action's printed sentence are unchanged, and nothing is emitted on success.
- RED: with the pre-fix refusal line temporarily restored and the new assertions in place, `uv run --no-sync python -X utf8 -m unittest scripts.check_kl_export.K98SideExtensionTests` failed with exactly `Không mở rộng biên K98: bien-day-noi-mo-hoac-khong-o-giua. Chưa sửa hình học.` — i.e. the new assertions are sensitive to the diagnostics and the bare key is what native currently shows.
- GREEN: with the fix restored, the same command passes. The last-horizontal oracle now asserts `last-horizontal` present, `first-horizontal` absent, `type=LWPOLYLINE`, `first=1 last=3 n=4`, `en=`/`precision=8`, and the full ordered edge dump; a second oracle for a profile whose first edge is the floor asserts `first-horizontal` present, `last-horizontal` absent, `first=0 last=0 n=3`. Both still create zero entities and leave every source unchanged.
- NOT verified: native AutoCAD behaviour, and any geometry fix. The 13 native sources' vertices remain unknown, so whether a horizontal terminal edge is a legitimate side boundary (and which side should be copied) is undecided. No second geometric heuristic was added. Native UAT is pending and must not be auto-approved.

## Symptoms

expected: NEW open PLINE overlays along the two side boundaries of K98, continued upward as in screenshots/7.png; preserve the source, bends/base and existing bottom operation.
actual: The captured station reads 13 K98 source objects, then creates nothing.
errors: Không mở rộng biên K98: bien-day-noi-mo-hoac-khong-o-giua. Chưa sửa hình học.
timeline: First reported native use of quick task 261030-ovt after its offline checks passed; native acceptance was never claimed.
reproduction: H566 > Mở rộng biên K98 > capture station region. User log confirms registration/capture completes; rejection occurs before entity creation/EXTEND. Cancelling the first selection was handled separately and is not the reported defect.

## Constraints

Use Haiku. Keep investigation and fix narrow; no new dependency or geometry framework. No DWG/AutoCAD/COM/MCP/GUI/deploy; no git add/commit. Preserve unrelated uncommitted work and the separate static checker/hook. Read docs/autolisp.md before Lisp edits. One focused RED/GREEN regression through actual parsed Lisp plus static checks; no repeated full KL runs. Native user verification remains pending.

## Eliminated

- Capture/registration or station ownership: the user log reads 13 K98 sources, 0 skipped, and the refusal key is emitted only by kb-side-chains; bienk98.lsp:171 clears every spec on one refusal, so all sources were dropped.
- First-selection Cancel: handled separately by the action and not reported as the defect.
- Source protection/readback cleanup: the refusal precedes any entmake, so no new entity or old output was touched.

## Evidence

- autolisp/functions/k98-side.lsp:147-164 (pre-fix) called kb-floors, which classifies all horizontal-ish edges globally, and then required that whole set to be exactly one contiguous run strictly interior to the polyline (first > 0, last < n-1, no floor after a non-floor). Any stepped or repeated connecting run set `bien-day-noi-mo-hoac-khong-o-giua`.
- autolisp/actions/bienk98.lsp:153-209 calls kb-side-chains per captured/station-owned source and clears all specifications on one refusal.
- scripts/check_kl_export.py:7177-7192 previously encoded a multiple-floor source as refused; it now requires the two terminal side copies with explicit synthetic coordinates. The old refusal oracle was an implementation assumption, not the user's feature definition.
- screenshots/7.png is qualitative reference only. No source vertices, scale or entity membership are available from this screenshot; never infer exact drawing geometry or compute quantities from it.
- RED (old helper, updated regression): focused suite created 0 of 8 and logged exactly `Không mở rộng biên K98: bien-day-noi-mo-hoac-khong-o-giua. Chưa sửa hình học.` for the synthetic stepped connecting run — the reported native key reproduced offline.
- GREEN (new helper): the same focused suite passes; the two terminal chains are copied and extended upward only, middle floor-like runs are neither copied nor extended, sources and the prior H566_K98 output are unchanged.

## Prior synthetic resolution — superseded by native retest failure

reasoning_checkpoint:
  hypothesis: "Side identity was taken from kb-floors' global floor classification instead of the ordered terminal edges, so a stepped/non-unique connecting run refused the entire batch."
  confirming_evidence:
    - "Pre-fix kb-side-chains:147-164 required first>0, last<n-1 and no floor after a non-floor; the synthetic stepped profile reproduces the exact native error with 0 created."
    - "The failing source reached the floor-run guard after the type/open/plane checks; the synthetic ordered, contiguous stepped profile isolates that guard. The actual vertices and topology of all 13 sources have not been inspected."
    - "bienk98.lsp:205-209 discards all specs on the first refusal, matching the user log ('đọc 13 biên … bỏ qua 0 biên' then no drawing)."
  falsification_test: "If the terminal steep runs alone identified both sides, the updated regression would create both copies on the stepped profile; it did after the fix and not before."
  fix_rationale: "The two copied sides are the consecutive non-horizontal runs at the ordered ends. Middle step/floor runs are never side candidates, so they can neither refuse the profile nor be copied/extended. kb-floors/kb-bottom and the bottom route are untouched."
  blind_spots: "No AutoCAD was run. The fixture is synthetic; the exact 13-source native drawing is unavailable. If the real failing source's ordered end is itself horizontal, this fix still refuses (the steep run adjacent to that end is empty) and its vertices would be needed to decide further."
  candidate_causes:
    - "code: kb-side-chains required one interior contiguous kb-floors run (autolisp/functions/k98-side.lsp:147-164)"
    - "data: the exact native vertices remain unknown; stepped/non-unique connecting runs reproduce the error, while horizontal ordered ends remain another possible trigger"
    - "environment: none required — the refusal is deterministic offline"
  and_gate: "Single cause; no conjunction needed. The refusal key has one producer and the fixture reproduces it."

root_cause: kb-side-chains (autolisp/functions/k98-side.lsp) asked kb-floors which edges were "floor" globally and then required that set to be exactly one contiguous run strictly inside the open polyline. A profile whose connecting run steps or holds several horizontal-ish segments made the floor set non-contiguous (or reach an end), so the function returned `bien-day-noi-mo-hoac-khong-o-giua`; bienk98.lsp treats one refusal as fatal and cleared all 13 specs before any entity was created.
fix: kb-side-chains now derives the sides from the ordered edge list alone: it records the first and last predominantly-horizontal edge (same |dx| >= |dy| and length > 1e-8 test kb-floors uses) and copies the edges before the first and after the last. Middle step/floor runs are never side candidates. kb-floors, kb-bottom and the bottom route are unchanged.
changed_contract:
  - "A profile with multiple or stepped horizontal-ish runs now yields exactly the two terminal steep chains; middle runs are neither copied nor extended."
  - "An ordered end that is itself horizontal (first floor at index 0 or last at the final edge) still refuses and still creates nothing; its diagnostic is now `bien-day-noi-mo-hoac-khong-o-giua` (previously the flat top reached the later `bien-dau-tren-khong-huong-len` check). A profile with no horizontal-ish edge keeps `bien-khong-tim-thay-day-noi`."
  - "Unchanged: open straight planar polyline only, both chains >= 2 retained vertices, lower-to-higher ordering, upward-pointing top edge, copy readback, EXTEND, source/old-output protection."
verification: OFFLINE ONLY. RED with the pre-fix helper: `uv run --no-sync python -X utf8 -m unittest scripts.check_kl_export.K98SideExtensionTests` → 0 != 8 created, note `Không mở rộng biên K98: bien-day-noi-mo-hoac-khong-o-giua. Chưa sửa hình học.` GREEN after the fix: same command PASS (8 created; stepped chains (0,-20)→(0,-18) and (3,-20)→(3,-18); flat-end case still refuses; sources and prior output unchanged). `python -X utf8 scripts/check_autolisp.py` PASS (47 files). k98-side.lsp keeps one UTF-8 BOM and CRLF-only (288 CRLF, 0 bare LF). `git diff --check` clean. Native AutoCAD UAT NOT performed: offline PASS is not native acceptance, and the synthetic fixture is not the user's drawing.
files_changed: [autolisp/functions/k98-side.lsp, scripts/check_kl_export.py, .planning/debug/k98-side-floor-refusal.md]

offline_stage_2026_10_31:
  stage: "Real-input fix plus diagnostics. The prior root_cause above explains the pre-fix synthetic case; it is NOT the native root cause and is superseded by the confirmed single-edge source."
  proven: "The user's exact source is one floor-like edge with no side (n=1, first=last=0), replayed through the actual parsed reader. The emitted segment list is continuous by construction for LWPOLYLINE/POLYLINE, so the refusal was a terminal-horizontal guard, not a segment-order error."
  not_proven: "The geometry of the other 12 native sources. It is not inferred from this one log."
  change: "k98-side.lsp: a source whose every edge is floor-like returns nil with no reason (noside); kb-side-refusal diagnostics are retained for real ambiguity. bienk98.lsp: nil chains with no reason increments cnt-skip instead of refusing, and a specific reason is preserved verbatim, never overwritten."
  red_green: "RED with the pre-fix guard reproduced the native line exactly, including en=2748996, layer, first=0 last=0 n=1 and both edges. GREEN: helper replay returns nil with no reason and an unchanged source; positive batch plus an in-scope flat source keeps the same 8 exact side outputs and one EXTEND whose tokens are those 8, with bỏ qua 1 biên; a four-flat batch creates nothing, issues no EXTEND, prints bỏ qua 4 biên and Không có gì để vẽ."
  checks: "python -X utf8 scripts/check_autolisp.py PASS (47 files, 190 ms); focused K98SideExtensionTests OK (3 tests, 11.5 s); git diff --check clean; k98-side.lsp and bienk98.lsp BOM once, CRLF-only (323 / 375 CRLF, 0 bare LF)."
  blocked_on: "None offline. The user's native retest on a disposable copy is the next step."
  native_uat: "PENDING. Not acceptance. No deployment, no commit, no AutoCAD run by this session."
