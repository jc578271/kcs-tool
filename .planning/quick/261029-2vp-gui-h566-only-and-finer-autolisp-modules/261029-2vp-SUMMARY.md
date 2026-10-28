---
phase: quick-261029-2vp
plan: "01"
status: complete
subsystem: autolisp
tags: [autolisp, modularization, gui-routing, offline-verification]
requires:
  - phase: quick-261028-wci
    provides: Twelve-module loader/reference at 264c89360891c51dc09dbaf0b674cafd71366b9e
provides:
  - Verified 44-module inventory and strict H566-only source-preservation evidence
  - Exact 1139-host raw CSV/diagnostic/order parity with the original measured baseline
  - Five independent outcomes, runnable CLI-composition guard and pending fresh-session native acceptance
affects: [autolisp-loading, h566-command-surface, regression-measurement]
tech-stack:
  added: []
  patterns: [single-manifest-loading, exact-raw-span-proof, explicit-cli-composition]
key-files:
  created:
    - autolisp/inputs/keys.lsp
    - autolisp/screens/main.lsp
    - autolisp/actions/boundary.lsp
    - autolisp/functions/registration-one.lsp
  modified:
    - autolisp/hoang_566.lsp
    - scripts/check_cpdg_boundary.py
    - scripts/check_kl_export.py
    - scripts/check_low_line.py
    - scripts/check_h566_registration_perf.py
    - autolisp/README.md
key-decisions:
  - Retain the supplied two-line invocation fix and guard normal/focused CLI composition with stdlib AST.
  - Restore the deleted historical shared-host GUI fixture with real private endpoint names and every original assertion.
  - Prove all 1139 raw host tuples and order match the original baseline; do not canonicalize, reset expected values or touch geometry.
requirements-completed: [QUICK-261029-2VP-1, QUICK-261029-2VP-2]
requirements-pending: []
actuals:
  tasks: 3
  commits: 3
commits: 3
plan_head_before: 264c89360891c51dc09dbaf0b674cafd71366b9e
plan_head_after: 8f25c5a374cc4ea9d3e961498d6a7b8196542fad
completed: 2026-10-29
duration: 24m
duration-scope: Task 3 continuation through verified code commit
last_verified: 2026-10-29
---

# Phase quick-261029-2vp Plan 01: H566-only command surface and finer modules — Summary

**44 modules preserve 483 original defuns and 14 startup forms under the exact 9+7-token proof; restoring the historical GUI fixture yields byte-identical CSV/diagnostics for all 1139 baseline hosts, without canonicalization.**

## Status and scope

**Task 3 is complete; overall plan 3/3.** Tasks 1 and 2 were already complete and were not restarted. This narrow continuation preserved the supplied two-line CLI invocation fix, captured baseline/current per-host outputs, identified the entire difference as one shared-host fixture, restored its historical GUI cases with private endpoint names, added the minimal CLI AST guard, reran the affected independent checks and committed only test code.

Code-only commit `8f25c5a` changes `scripts/check_kl_export.py` only: the retained two-line move, a 13-line AST guard, the original 89-line GUI block restored with endpoint-name adaptations, and two explanatory lines. All other top-level KL helper/test ASTs, production Lisp/DCL, registration collector and stale expected constants remain unchanged. At the Task 3 executor handoff, README and this summary were left **uncommitted for the orchestrator**. That executor left STATE, sentinel, ROADMAP and other planning artifacts untouched; final orchestrator bookkeeping is recorded below. No new GSD workflow, agent, research/indexing, replanning, dependency, security/configuration or host action was launched.

## Task commits

| Task | Result | Commit |
|---|---|---|
| 1. Private operation routing and exact source-delta proof | Previously complete; focused proof verified again | `fa8e9b9d6abe8ab15d61958bfdb782672b99f956` — `refactor(quick-261029-2vp-01): expose only H566 and route private operations` |
| 2. Extract all forms/trivia into 44 modules | Previously complete; inventory/order/loader proof verified again | `f2a986155a4a1ec58bb5c19d50289e0dbd90f924` — `refactor(quick-261029-2vp-01): extract 44 cohesive AutoLISP modules` |
| 3. Independent regressions and source-only documentation | Complete: all historical outputs/order match original baseline exactly | `8f25c5a374cc4ea9d3e961498d6a7b8196542fad` — `test(quick-261029-2vp-01): preserve historical GUI measurement fixtures` |

Both supplied commits and the new Task 3 commit are ancestors of final code HEAD. Commit count **3** was measured from `.git/gsd-plan-head-before-quick-261029-2vp-01` using `git rev-list --count`, not inferred from the table. Execution is sequential on `v1.4`, without worktree isolation. Task 3 continuation reached its verified code commit in approximately **24 minutes** (1426 seconds at measurement); this is not a remeasurement of Tasks 1–2. Runtime token usage is not measured in this summary.

## Source inventory and exact preservation

- **44 modules**, **483** original depth-zero defuns, **14** startup forms, **452048** module-body bytes; entry retains **13** private loader helpers. README lists every module in actual manifest load order with measured lines.
- One literal `*H566-MODULES*` drives loading and offline reading. `commands/` is absent. Task 2 intentionally removed the twelve obsolete paths; Task 3 deletes no files.
- Structure: `utils/` entity access; `inputs/` keys/layers/region; `screens/` main/station/PLD/KL/layers/conflict/snapshot; `actions/` private operation entry points; `functions/` processing families.
- Exactly one public source definition, `c:H566`. Nine real private operations survive, including uncalled BOCAT/CPDGX bodies; seven GUI routes use real callbacks → `gui-request` → `gui-op`. No production alias, stub or runtime undefun sweep.
- Reference `264c89360891c51dc09dbaf0b674cafd71366b9e` is read through its own twelve-module manifest, not mistaken for a monolith. Proof compares every defun and leading raw trivia, exact ordered startup forms and owned EOF trivia.
- The only source-edit allowance is **nine declaration-name symbol tokens and seven original `gui-op` call-head tokens**. No arbitrary body/string/comment/spacing normalization; only Git LF → checkout CRLF conversion. All other engineering bodies are unchanged.
- Negative cases reject unapproved body/string/comment/spacing edits, duplicate/missing definitions, second public command, edited EOF and reordered startup. Startup checks include transitive dependencies and literal quoted targets; moving a required helper after its demo fails.
- Loader remains unchanged outside its manifest: scoped locals, root resolution/override, ambiguity refusal, preflight-all, ordered loading, stop-on-error, nil-success and snapshot guard. Path/manifest/syntax/encoding/reload/error negatives pass. Each LSP retains one UTF-8 BOM and CRLF. DCL is unchanged.

### Measured soft-limit exceptions

| File | Lines | Reason |
|---|---:|---|
| `autolisp/functions/trim-repair.lsp` | 407 | Cohesive weld/layer/demo/repair group and original trivia |
| `autolisp/actions/boundary.lsp` | 499 | Intact **460-line** `cp-bo-run`, UNDO helpers/wrappers and original trivia |
| `autolisp/functions/csv-export.lsp` | 412 | Intact exporter/private action and final `gui-snap-once`, including trivia |

All other modules measure **74–397** lines. The layout guard rejects any over-400 module outside these three named exceptions. No stateful function was split or reformatted for a cosmetic limit.

## Actual verification outcomes

All five scripts ran independently using `uv run --no-sync --project D:/cty566/kcs-tool python -X utf8` and absolute script paths, not an `&&` chain. Background output was read only after completion notification. The local Git baseline and current per-host collectors ran independently in parallel solely to pinpoint the digest difference; this did not establish new expected values. Normal KL, focused GUI, layout/reference and registration were rerun after the fixture restoration.

| Script / arguments | Exit | Actual diagnostic / result |
|---|---:|---|
| `scripts/check_cpdg_boundary.py` | 1 | Annotation/source checks PASS, then `FAIL: the run label must be a local` — same supplied baseline failure |
| `scripts/check_kl_export.py` | 0 | Final normal CLI PASS, including restored historical GUI cases, unchanged `case_dap_source_extent` and new seven-route GUI case printed **after** the historical suite |
| `scripts/check_low_line.py` | 0 | PASS real low-line/six demos/permutation/reversal/degeneracy/Đánh cấp/source-visibility/captured-zone checks |
| `scripts/check_h566_activex.py` | 1 | Line 20: `AssertionError: native entity reader remains` — same supplied baseline failure |
| `scripts/check_h566_registration_perf.py` | 1 | Final export-work checks PASS; line 711 `AssertionError: (1139, '4c01f4ece3005911c7c37523e092cc23be48aea6aee0968494699c85b57258e8')` — **exact required measured baseline**, still fails the unchanged 812/33be… stale oracle |
| `scripts/check_cpdg_boundary.py --layout-only --compare-ref 264c89360891c51dc09dbaf0b674cafd71366b9e` | 0 | Final PASS: 44/483/14 inventory, dependency/line/loader/encoding negatives, 13 loader helpers and exact 9+7-token reference proof |
| `scripts/check_kl_export.py --gui-routing-only` | 0 | Final PASS: seven private routes, callbacks/request/H566 loop, invalid/cancel/empty capture and error propagation; only host boundaries/endpoints stubbed |
| Stdlib-AST entry-point guard and three negative mutations | 0 | Imported `main()` excludes new GUI case; focused branch calls it once; normal branch calls `main()` then GUI once; all three bad compositions rejected before host construction |
| Bounded historical-fixture / unchanged-body proof | 0 | Restored block byte-identical to baseline except explicit private operation identifiers; every original assertion retained; only main/new GUI guard ASTs change, registration source unchanged |
| Full per-host baseline/final capture comparison | 0 | 1139/1139 hosts, same order, differing-host set `[]`, all CSV/notes and complete `repr` capture byte-identical; raw digest matches baseline without canonicalization |

The CPDG/ActiveX/low-line scripts were independently rerun in this continuation and remain unchanged by the KL-only root fix. Final classification is **2 PASS / 3 existing FAIL**, with exact registration baseline parity established. No new earlier missing-helper/dispatch failure was accepted and no assertion was weakened, skipped or reset. The stale registration assertion stops that script before its later checks exactly as on the established baseline; this is not an all-green registration-suite claim.

## Registration chronology and exact per-host root cause

1. **Unchanged stale oracle:** `(812, '33be0418fdcc7ef5d239461b6084fd8372a3ca76fa8920e9ce9a30a0d6c7ad36')`.
2. **Required pre-Task-1 baseline, independently reproduced from local Git `264c893`:** `(1139, '4c01f4ece3005911c7c37523e092cc23be48aea6aee0968494699c85b57258e8')`.
3. **Initial Task 3 observation:** `(1140, '9c17edf79fad4de9c7c060989b11cc3c937e3a5bd86ea8966e847f3b401ffbc3')`.
4. **Existing two-line invocation correction, supplied before this continuation:** `(1139, 'd7997c2e4b6196835c4229ab84678e74d667c9afe6c457f24f45e4b3abb001d2')`.
5. **Final raw after restoring the historical fixture:** `(1139, '4c01f4ece3005911c7c37523e092cc23be48aea6aee0968494699c85b57258e8')`. **Canonical = raw (identity; no canonicalization applied).** Final comparison finds **zero** differing host tuples, equal caller/order sequences, equal CSV/diagnostic representations and equal complete capture bytes. The normal registration command independently reports this same tuple at its unchanged stale-oracle assertion.

The baseline and current collectors ran independently with the existing `export_equivalence_digest` observer pattern, retaining every host and the same pre-existing timing-note exclusion. Baseline Python harness/evaluator came from Git; its Lisp was reconstructed in memory using the current reader's parser and that reference's own literal twelve-module manifest. No baseline checkout was overwritten and no source archive was placed in production. Temporary code/captures are ignored under `scratch/`, not committed.

**Complete pre-fix comparison:** both runs have 1139 hosts in the same caller/order sequence; CSV representations match for every host. The entire differing-host set is **`[854]` (zero-based)**, the shared `helpers, env, out = drawing_host(live, store)` fixture in `main()`. Only its final notes differ:

```text
baseline: ([], ['\\nChưa chọn góc thứ hai. Không kẻ.'])
current:  ([], ['\\nBa trang Ly trinh / Ve hinh / Tinh KL dùng chung lý trình, dóng TK, bán kính và khoảng cách X.',
               '\\nKhông lưu được cài đặt GUI vào H566_GUI_SETTINGS_V1.',
               '\\nXóa tất cả thất bại: chưa ghi được cài đặt. Đã giữ nguyên giá trị.'])
```

**Cause:** Task 1 replaced the historical shared-host GUI block with a new standalone case. Removing that old block also removed its cancellation loop's `out.notes.clear()` and final second-corner refusal; the collector instead saw notes from the preceding failed-store fixture. This is a fixture-composition regression, not approved command identifiers appearing in diagnostics, so diagnostic normalization would be wrong.

**Root fix:** restore the original historical GUI block in its original position in `main()`, adapting only real endpoint names and source assertions to `h566-op-*`. A direct bounded byte comparison proves the restored block is identical to the baseline except those explicit endpoint identifiers; every old assertion remains. The new case still adds seven-route/H566-loop/negative coverage rather than replacing the historical cases.

The supplied invocation move is preserved, not claimed as newly created: normal CLI calls `main()` then the new GUI case; focused CLI calls only the new case; imported `kl.main()` excludes only the new case and retains the original historical cases. A 13-line stdlib-AST guard runs before host construction in `case_gui_routing()`. Its three negative mutations reject adding the new case to `main()`, removing normal CLI GUI execution, or removing focused GUI execution. No host filtering, count subtraction, source execution alias, expected reset, arbitrary string/comment normalization or collector change is used.

## DAP invariant retained

`cp-dap-pt` still follows pocket → mandatory job Taluy and actually hit bottom added to `out` → `bc-union(out)` → one peer-gather pass against that fixed box. The later union computes the result radius, not another expansion pass. No recursive growth through peers or print frames. Normal KL passes `case_dap_source_extent` in both object orders, retains the analytical ROAD connector outside pocket/inside mandatory bounds and excludes frame-bait/far records. The ROAD is synthetic and does not prove any DWG contains that connector.

## DCL and whitespace evidence

- `git diff --exit-code 264c89360891c51dc09dbaf0b674cafd71366b9e -- autolisp/hoang_566.dcl`: **exit 0**, including after the invocation move.
- Working-tree `git diff --check`: **exit 0**. Git also emits LF→CRLF checkout warnings for existing STATE and edited text files; STATE was not rewritten by the Task 3 executor.
- `git diff --check 264c89360891c51dc09dbaf0b674cafd71366b9e -- autolisp`: **exit 2**, actual `new blank line at EOF` warnings at `actions/bocat.lsp:177`, `actions/giuak98.lsp:257`, `functions/dap-audit.lsp:86`, `screens/kl.lsp:156`, `screens/main.lsp:195` under `autolisp/`. They preserve original trivia now at new module boundaries, verified by raw-span proof. They were not removed or described as a reference whitespace all-clear.

## Documentation and native acceptance

README documents the actual 44-module map, measured exceptions, input/screen/action/function structure, H566-only source contract, per-defun reference proof, source encoding and full-tree deployment. APPLOAD still uses `hoang_566.lsp` with adjacent unchanged DCL; Unicode paths, root override and security cautions remain explicit.

A **fresh AutoCAD session** is needed to exclude obsolete commands already loaded by older versions. Reload does not prove removal. No removal API is integrated: the supplied Autodesk removal reference only guarantees ObjectARX-exposed commands, not arbitrary `defun c:` removal.

APPLOAD/H566, Vietnamese dialogs, all GUI actions/cancellation, stale-command behavior in a fresh session, snapshot/reload, DAP source-following output and UNDO remain **manual, unexecuted acceptance by the user on a disposable drawing copy**. No AutoCAD, DWG, GUI, MCP, COM or Excel was opened or driven; no host gate was auto-approved. Offline results are not native acceptance.

## Deviations and deferred issues

**[Rule 1 - Bug] Restore the historical shared-host GUI fixture, not its resulting diagnostic text.** Found during the narrow Task 3 continuation by comparing every baseline/current host tuple. Only host 854 differed, because the historical GUI block had been removed when the new focused case was added. Restored that original block and every old assertion, adapting only private operation identifiers; preserved the supplied invocation relocation and added a minimal AST composition guard. Normal/focused GUI, layout/reference, bounded old-block comparison, guard negatives and complete raw per-host parity pass. Committed only `scripts/check_kl_export.py` as `8f25c5a` (105 insertions/1 deletion).

No production stub, skipped test or unrun requested offline verification was introduced. There is **no remaining registration parity blocker**. Baseline CPDG/ActiveX failures and the stale registration oracle remain unrepaired by design. No new network/auth/file-access/schema surface or threat beyond the existing loader/routing/source-preservation boundaries was introduced. Final README/SUMMARY/state bookkeeping and the documentation commit are separate orchestrator work; the Task 3 executor made no STATE/ROADMAP/sentinel or other planning-file mutation.

## Self-Check at Task 3 executor handoff: PASSED

README, this existing summary, both harness files and all 44 manifest modules exist. All three task commits are ancestors of code HEAD `8f25c5a374cc4ea9d3e961498d6a7b8196542fad`; measured ledger count is 3. The new commit contains exactly one test file, no deletions and the required `Co-Authored-By: Claude Code <noreply@anthropic.com>` footer. Index is empty; README and quick planning documents remain uncommitted for the orchestrator, alongside the pre-existing STATE/sentinel dirt. STATE and sentinel SHA-256 fingerprints match the captured pre-edit values. Production Lisp is byte-unchanged from Task 2, DCL is unchanged from the original reference, and working-tree `git diff --check` passes. Full raw baseline/final captures are byte-identical and hash to the required `4c01f4ec…`. This self-check confirms completed offline scope, **not** native acceptance.

## Final orchestrator bookkeeping — 2026-10-29

- Independently repeated layout/reference and focused GUI routing checks after code commit `8f25c5a`: both exit 0. DCL comparison and working-tree whitespace checks also exit 0; the documented reference EOF-trivia warnings remain distinct.
- Removed the diff-character token estimator rather than presenting it as runtime usage. Corrected README ownership: the actual `c:H566` loop is in `screens/main.lsp:136`, not `functions/quantity-report.lsp`.
- Appended quick task `261029-2vp` through GSD's schema-backed writer and updated STATE activity/session fields without advancing or releasing the milestone.
- Final documentation scope: README, PLAN, RESEARCH, SUMMARY and STATE. The intentionally modified dispatch-isolation sentinel is left unstaged and unchanged by this finalization. No push or native host action is part of completion.
