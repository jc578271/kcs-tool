---
status: resolved
trigger: "H566 mở rộng đáy K98: dong-hang-khong-xac-dinh; đọc 13 đáy, bỏ qua 13 biên; người dùng nhắc K98 có nhiều layer."
created: 2026-10-31
updated: 2026-10-31
---

## Current Focus

hypothesis: Confirmed OFFLINE eligibility defect: floor-only lift connectors whose endpoints belong to one real K98 profile were counted as separate bottom candidates, tying the 2nd/3rd cutoff. Distinct bottom sources must remain distinct, including those with the same layer, side and X gap.
next_action: None for the reported defect. On 2026-10-31 the user explicitly replied `đã được lỗi tại sao?` (it works now; what caused the error?), confirming the latest revision works for their tested H566 bottom-extension run. This is scoped native success, not acceptance of every drawing, geometry variant or other command.

## Genuine user evidence

- Initial capture/registration succeeds: 771 markers, one matched station zone.
- Error: `Không phân loại được đáy K98: dong-hang-khong-xac-dinh. mở rộng đáy k98 dừng, chưa sửa hình học.`
- Counts: `mở rộng đáy k98 đọc 13 đáy K98, bỏ qua 13 biên.` No drawing is created or saved.
- After the FIRST floorless-source filter, user retested and reported the SAME failure, adding `vãn chưa được, nên nhớ k98 có nhiều layer`.
- That retest FAILED. It is not approval, and there is no evidence that stale loading caused it.
- The exact source identities and vertices selected in the current bottom run remain unknown.

## Constraints

- Work started through gsd-debug and continued via gsd-debug continue. docs/autolisp.md read before Lisp changes.
- No AutoCAD, GUI, DWG reads/exports, COM, host MCP, deployment, out-of-repo copying, git staging/commit/push.
- Native checkpoints belong to the user; offline success is not native acceptance.
- Keep station/captured-zone/space/source identities and real ambiguity refusals. No snapping, gap widening, invented geometry or arbitrary ranking tiebreakers.
- Source-identity contract in quick 261021-s6y supersedes the old 261020-krl plan: each selected bottom source remains an object; even same-side LDXKC objects remain separate. Do not merge disconnected U sources or TC halves.

## Investigation and rejected hypotheses

- Producer: actions/bienk98.lsp calls kb-out-sides, reports its *CP-K98-WHY*, and counts items minus specs. A classification refusal explains the exact 13/13 count before any mutation.
- Shared cp-k98-class refuses a tie at the 2nd/3rd projected-gap cutoff. The refusal itself is intentional, not something to disable.
- kb-out-sides has one live caller, the bottom branch in bienk98.lsp. Shared cp-k98-class also serves other commands and is unchanged.
- FIRST offline fix excluded valid floorless strokes while still validating invalid members. This fixes a reproducible defect but FAILED the user's native case, so it is not the native diagnosis.
- REJECTED, NOT SHIPPED: grouping by (layer, side, X gap) alone. This merges disconnected real U sources and can hide genuine cutoff ambiguity. A regression caught merged source segments; explicit equal-gap/disconnected-U coverage now prevents it. The prototype's non-local foreach variables were also removed with the prototype.
- Per-layer classification alone is insufficient: separate lift connectors exist inside a single layer. The user's many-layer reminder is not permission to extend two objects on every layer or silently alter CPDG/SIDE contracts.
- GitNexus had no usable AutoLISP index; callers and flow were traced with Grep/Read.

## Archived-source evidence (NOT the current bottom station)

`logs.txt` is an untracked archived DAP audit, not a DWG read and not proof of current selection. It contains 13 source polylines on two K98 layers:

- `TK-DBO-1803-Mc kết cấu nền mã 3`: profiles 27423BD and 27423B9, plus three lift connectors attached to explicit vertices of each profile.
- `TK-DBO-1801-Mc kết cấu nền mã 1`: profile 27423B5, plus four attached lift connectors.
- The eight mã 3 entities share a near-TK gap of 8; the five mã 1 entities have gap 4.5 for analytical axis X=436032.517407774. Ranking every entity therefore reproduces dong-hang-khong-xac-dinh.
- Audit coordinates show exact XYZ endpoint contacts for the connectors and real lower floors on their parent profiles. A matching layer/gap by itself is NOT sufficient evidence of this relationship.
- Actual archived source vertices were replayed through parsed production Lisp with an analytical station centre/radius. OLD shared raw ranking: same refusal. NEW eligibility: exactly the original profiles 27423B9 (-1) and 27423BD (+1), their OWN segment lists unchanged.
- Exact replay floors: left inner (436024.517407774,2443086.709845013) / outer (436021.967407774,2443086.607845013); right inner (436040.517407774,2443086.709845013) / outer (436043.067407774,2443086.607845013). All 13 original synthetic-host entities unchanged.
- This establishes a mechanism on archived real source geometry, not acceptance of the user's current native bottom run. No dependency on the untracked log was added to committed tests.

## Final implementation

- `autolisp/functions/k98-side.lsp`, new read-only predicate kb-lift-p: a floor-only candidate can be skipped as an internal lift ONLY if every endpoint exactly matches an original vertex of one side-bearing source on the same layer and in the same drawing space, and ALL its segments are covered by a lower floor of that source according to existing kb-floors. No proximity, same-gap grouping or source reconstruction.
- `kb-out-sides`: validate every captured station member via cp-k98-ok before filtering. Skip floorless sources and only proven internal lifts. Classify the remaining ORIGINAL records with unchanged cp-k98-class. Standalone flat bottoms, centre-crossing TC sources and disconnected real U sources remain candidates. Copies receive only the selected original source's own segments. Preserve named invalid-source/outward refusals and no-partial-output station propagation.
- All foreach variables local; comparison work is bounded to the captured station bucket; no drawing-wide peer search, cache/index or new dependency.
- CPDG, Bo K98, DAP, SIDE and shared cp-k98-class unchanged.

## Verification

- RED: improved parsed-Lisp regression failed on the rejected grouping prototype because the output segment list contained a separate lift source; original-source identity was lost.
- GREEN: `uv run --no-sync python -X utf8 -m unittest scripts.check_kl_export.K98SideExtensionTests` — final 5 tests OK (18.590 s), with multi-layer eligibility, live bottom action, exact output layer/vertices, independent source lists, source preservation, standalone flat-bottom support, near-contact 5e-7/layer/space/duplicate-bottom refusal, disconnected same-gap U refusal, cross-layer cutoff ties, within-layer ties and two-station fail-closed behavior.
- Archived-source one-off replay — PASS, 13 source entities, two exact original profiles/floors, sources unchanged; analytical station refs only.
- `check_autolisp.py` — PASS, 47 files, 187 ms.
- `check_cpdg_boundary.py --layout-only` — PASS, 46 modules, 537 defuns, loader/negative cases; k98-side.lsp 343 lines.
- `check_low_line.py` — PASS; unchanged Nối nét thấp behavior, capture/registration and source protections.
- Encoding check — one BOM, 343 CRLF, zero bare LF. No staged changes.
- `git diff --check` — clean at final focused verification.
- Full `uv run --no-sync python -X utf8 scripts/check_kl_export.py` — completed with exit 0, all PASS output, after the final production-code change. Completion notification and output verified. Covers retained classification/own-source, station capture, outward ends, CPDG/K98/DAP and GUI/state protections. The additional standalone-flat unit assertion also passed in the final focused run.
- Native outcome: the first revision FAILED; after the final revision and full offline PASS, the user explicitly confirmed `đã được lỗi tại sao?` on 2026-10-31. The reported bottom-extension case is RESOLVED. No actual source dump, exact native output vertices or broader acceptance was supplied, and this session itself performed no host run/deployment.

## Files changed

- autolisp/functions/k98-side.lsp
- scripts/check_kl_export.py
- .planning/debug/h566-k98-bottom-collinear.md
