---
status: offline_fix_verified
trigger: 'Command: APPLOAD; hoang_566.lsp successfully loaded.; H566: không xác định được thư mục chứa hoang_566.lsp. Đặt *H566-LOAD-ROOT* bằng thư mục autolisp rồi APPLOAD lại. Người dùng: lỗi gì đây? fix cho tôi'
created: 2026-10-29
updated: 2026-10-29
native_uat: pending
---

## Current Focus

hypothesis: The resolver only uses `findfile` support-path results and current-profile APPLOAD history; when both omit a normally APPLOADed `C:/h566/hoang_566.lsp`, it has no canonical-install fallback and returns nil.
test: Run the new focused loader-only regression, then full offline layout/routing coverage against the real parsed Lisp helpers.
expecting: The canonical no-discovery fixture loads all 44 modules in manifest order; existing unique history/support, explicit-root, conflict, preflight, order, load-error and reload checks remain intact.
bug_class: bohrbug (deterministic resolver branch)
next_action: offline verification is complete; keep native APPLOAD acceptance pending for the parent and do not deploy, archive or commit.
reasoning_checkpoint:
  hypothesis: "h566-loader-root returns nil for the supported ordinary install because it only collects findfile support-path and current-profile history candidates; it never checks documented C:/h566 when both sources yield none."
  confirming_evidence:
    - "The resolver source emits the reported diagnostic only after its support lookup and current product/profile history scan leave dirs nil; there is no canonical candidate."
    - "The real parsed loader failed the new complete C:/h566 fixture with both support and history empty, emitting the exact reported diagnostic (exit code 1)."
    - "Read-only comparison confirmed the installed C:/h566 entry and all 44 manifest modules are byte-identical to the checkout and complete."
  falsification_test: "With no support/history result, the loader-only command must load all 44 canonical module paths in manifest order; with one discovered noncanonical root plus a present canonical tree, it must still use the single discovered root, while existing multiple-root tests refuse ambiguity."
  fix_rationale: "Only call h566-loader-push for documented C:/h566 when support/history leave dirs empty. This reuses existing existence checks, preserves unique discovered-root behavior and existing conflict refusal, and leaves module preflight/order/error handling untouched."
  blind_spots: "No native AutoCAD call was made, so native findfile and APPLOAD-history timing are unobserved; the human log does not independently record the selected absolute entry path. Native acceptance remains pending."
  candidate_causes:
    - "code: the resolver has no deterministic canonical-install candidate"
    - "environment/config: the APPLOAD-selected entry may be outside support results and not yet present in the active product/profile history"
    - "data: the report lacks the selected absolute path, while C:/h566 is confirmed as the complete canonical installation"
  and_gate: "yes — the symptom branch requires no explicit override and no usable candidate from either support-path lookup or current-profile history, while the canonical fallback is absent."

## Evidence

- timestamp: 2026-10-29
  checked: `h566-loader-root` and callers in `autolisp/hoang_566.lsp`
  found: When no explicit root is set, root discovery calls `h566-loader-push` for `(findfile "hoang_566.lsp")`, then scans only current product/profile APPLOAD history. The no-candidate branch emits the exact user-reported diagnostic. The only production caller is `h566-loader-run`, invoked once at entry load; module preflight/load sequencing is downstream and unchanged.
  implication: Entry evaluation can succeed while module loading is refused solely because neither supported discovery source yielded a root.
- timestamp: 2026-10-29
  checked: `autolisp/README.md` deployment contract and existing `loader_checks` in `scripts/check_cpdg_boundary.py`
  found: The documented default complete installation is the contents of `autolisp/` directly under `C:/h566/`; the README says that absent support/history discovery requires manual `*H566-LOAD-ROOT*`. Existing offline coverage tests unique history/support discovery and conflicting roots, but explicitly asserts that the loader has no `C:/h566` fallback and does not cover the empty-discovery canonical-install case.
  implication: Deterministic handling of the documented canonical install is a supported missing path, while the test must retain noncanonical history/support and conflict behaviors.
- timestamp: 2026-10-29
  checked: actual read-only `C:/h566` tree against current source manifest and entry
  found: The installed entry and all 44 manifest modules exist; both manifest order and every entry/module file's bytes match the source checkout. The installed entry has the same resolver and no canonical fallback.
  implication: `C:/h566` is not a speculative path; it is the documented, complete, current installation, and the missing default handling applies to the exact code present there. The human log still does not independently state which absolute entry path was selected.
- timestamp: 2026-10-29
  checked: knowledge base and offline test routing
  found: `.planning/debug/knowledge-base.md` is absent, so there is no prior resolution candidate. `scripts/check_cpdg_boundary.py --layout-only` invokes `loader_checks`; its stubs model `findfile` and profile history and include no per-test coverage output.
  implication: No KB hypothesis exists and SBFL is unavailable; deterministic direct reproduction is the relevant Bohrbug route. A focused `--loader-only` route can isolate the new regression, followed by the required full offline layout route.
- timestamp: 2026-10-29
  checked: RED regression command `uv run --project D:/cty566/kcs-tool --no-sync python -X utf8 D:/cty566/kcs-tool/scripts/check_cpdg_boundary.py --loader-only`
  found: Exit code 1; `FAIL: canonical APPLOAD failed` with the exact unresolved-root diagnostic, although the fixture supplied the complete 44-module C:/h566 layout and empty support-path/history sources.
  implication: The offline regression reproduces the deterministic missing canonical fallback before the AutoLISP change.
- timestamp: 2026-10-29
  checked: focused loader-only regression after an initial unconditional canonical candidate
  found: Exit code 1; a unique noncanonical APPLOAD-history root plus a complete canonical tree was treated as two candidates and refused. The README contract says one distinct discovered root is used; this unconditional implementation would regress alternate installs.
  implication: Canonical handling must be a fallback only when support/history discovery yields no roots, not an always-added candidate.
- timestamp: 2026-10-29
  checked: focused loader-only regression after making canonical insertion conditional on empty dirs
  found: Exit code 0; all loader root/preflight/order/error/reload checks passed, including complete canonical load with no discovery, custom-root precedence when uniquely discovered, and conflicting-root refusal.
  implication: The minimal conditional fallback satisfies the missing path without changing established discovery precedence or safety behavior.
- timestamp: 2026-10-29
  checked: final focused loader regression after README and boundary-neighbor updates
  found: `uv run --project D:/cty566/kcs-tool --no-sync python -X utf8 D:/cty566/kcs-tool/scripts/check_cpdg_boundary.py --loader-only` exited 0 and printed the loader root/preflight/order/error/reload PASS line.
  implication: Canonical success, no-candidate refusal, incomplete-tree zero-load preflight, unique-root precedence, conflict refusal, module order and failure handling are exercised offline.
- timestamp: 2026-10-29
  checked: final full offline layout suite
  found: `uv run --project D:/cty566/kcs-tool --no-sync python -X utf8 D:/cty566/kcs-tool/scripts/check_cpdg_boundary.py --layout-only` exited 0; 44 modules, 494 depth-zero defuns, startup dependencies, loader control flow and layout negative cases all passed; output explicitly says AutoCAD was not run.
  implication: Full offline loader/layout invariants remain green; no claim is made about native APPLOAD.
- timestamp: 2026-10-29
  checked: in-memory no-fallback mutant against the focused loader regression
  found: Removing the canonical-candidate branch from the parsed entry made the canonical fixture fail with the unresolved-root diagnostic; the UTF-8 command exited 0 with `PASS: in-memory no-fallback mutant killed`.
  implication: The regression asserts the root-cause behavior and detects removal of the fix; no source file was changed for this check.
- timestamp: 2026-10-29
  checked: user-provided APPLOAD output
  found: Entry file reported as loaded, followed by H566's unresolved-root diagnostic rather than a module-specific load error.
  implication: APPLOAD's success message did not establish that any manifest modules had loaded.
- timestamp: 2026-10-29
  checked: actual remove-and-restore verification
  found: Temporarily removed only the canonical fallback line; the focused regression returned exit 1 with the original unresolved-root diagnostic. Restored the exact line; focused and full layout suites both exited 0.
  implication: The fallback itself caused the corrected result; the code was returned to its verified form without staging or stash operations.
- timestamp: 2026-10-29
  checked: final AutoLISP byte format and installed-tree preservation
  found: Source entry has one UTF-8 BOM, 240 CRLF line endings, and zero bare LF/lone CR. Read-only C:/h566 entry has one BOM and 237 CRLF line endings and matches the HEAD entry after checkout newline conversion.
  implication: Required encoding is preserved; no installed file was written or deployed.
- timestamp: 2026-10-29
  checked: final diff hygiene and staged digest
  found: `git diff --check` passed. The task's README, loader and focused script changes remain unstaged; staged diff SHA-256 is `81a218143578dd6721417e58f66523f3aed145618e0eaac22bb92153dc8304d7`, identical to the initial read-only digest.
  implication: Pre-existing staged/user work remains unchanged; no index mutation occurred.
- timestamp: 2026-10-29
  checked: host boundary
  found: No AutoCAD, GUI, COM, MCP, DWG, deployment or AutoCAD setting operation was performed. The full layout command also reported `AutoCAD was not run`.
  implication: Native APPLOAD, trust policy and real profile-history timing remain unverified and are explicitly pending.

## Symptoms

expected: APPLOAD the complete hoang_566.lsp installation normally, without manually setting H566-LOAD-ROOT each time.
actual: AutoCAD reports the entry loaded, then H566 refuses to load modules because it cannot determine the entry directory.
errors: H566: không xác định được thư mục chứa hoang_566.lsp. Đặt *H566-LOAD-ROOT* bằng thư mục autolisp rồi APPLOAD lại.
reproduction: User runs APPLOAD and selects hoang_566.lsp. The installation discussed in this session is C:/h566; this report does not explicitly reconfirm the selected absolute path.
timeline: Reported 2026-10-29 after modular loader and DAP updates. Earlier in this session manual root override was offered; exact first occurrence is unknown.

## Boundaries

- Debug/fix loader and its focused regression only; do not rework DAP geometry, zoom, marker removal, tolerances or engineering validation.
- Read and follow docs/autolisp.md before AutoLISP changes. Preserve UTF-8 BOM/CRLF.
- Retain complete-install preflight, ambiguity refusal, module-order/failure handling and explicit root override. Do not silently weaken SECURELOAD, TRUSTEDPATHS or support paths.
- No AutoCAD/GUI/COM/MCP host actions, DWG access, deployment or automatic native approval.
- No staging, commits, pushes, branch changes, resets or stashes. Preserve all existing staged/unstaged work.
- Native acceptance is a later manual checkpoint; offline tests cannot establish it.

## Eliminated

- hypothesis: Always add the canonical C:/h566 directory alongside all support/history candidates and rely on the existing ambiguity refusal.
  evidence: A focused loader test with one uniquely discovered noncanonical history root and a complete canonical tree then returned the multiple-directory refusal instead of using the single known root. This regressed alternate supported installs.
  timestamp: 2026-10-29

## Resolution

root_cause: The resolver had no deterministic candidate for the documented complete `C:/h566` install. When no explicit root was set and neither support-path `findfile` nor current product/profile APPLOAD history produced a candidate, it emitted the reported diagnostic before module preflight. The human log does not independently record the selected absolute entry path; native lookup behavior remains unobserved.
fix: If ordinary support/history discovery yields no root, probe only `C:/h566/hoang_566.lsp` through existing `h566-loader-push`. A uniquely discovered noncanonical root remains authoritative; multiple discovered roots still fail closed. Complete-module preflight, module order, abort-on-module-error and explicit override are unchanged.
verification:
  target_test:
    result: pass
    command: "uv run --project D:/cty566/kcs-tool --no-sync python -X utf8 D:/cty566/kcs-tool/scripts/check_cpdg_boundary.py --loader-only"
    red_before_fix: "exit 1; exact unresolved-root diagnostic with complete canonical fixture and empty support/history"
    green_after_fix: "exit 0; root/preflight/order/error/reload checks passed, including canonical 44-module order, incomplete canonical zero-load refusal, no-install refusal, custom-root precedence and conflict refusal"
  mutation_check:
    result: skipped
    reason_if_skipped: "No dedicated Stryker/AutoLISP mutation runner is configured."
  manual_mutant_probe:
    result: pass
    mutant_killed: true
    evidence: "In-memory no-fallback mutant triggered the exact unresolved-root failure; the actual temporary revert-and-reconfirm also returned RED, then GREEN after restoration."
  no_op_deletion:
    result: pass
    deletion_justified_by_rca: true
  adjacent_tests:
    result: pass
    suites_run:
      - "uv run --project D:/cty566/kcs-tool --no-sync python -X utf8 D:/cty566/kcs-tool/scripts/check_cpdg_boundary.py --layout-only"
      - "44-module layout, 494 defuns, startup dependency checks, loader control flow, layout-negative checks"
  revert_and_reconfirm:
    result: pass
    bug_returned_on_revert: true
    fixed_on_reapply: true
    evidence: "After final green checks, temporarily removed only the canonical fallback line with Edit; the loader-only regression returned exit 1 and the exact unresolved-root diagnostic. Restored the exact line; loader-only and full layout suites both passed. No index/stash operation was used."
  guardrail_verdict: accepted
files_changed:
  - D:/cty566/kcs-tool/autolisp/hoang_566.lsp
  - D:/cty566/kcs-tool/autolisp/README.md
  - D:/cty566/kcs-tool/scripts/check_cpdg_boundary.py
oracle_type: derived
prevention: "The prior offline loader test explicitly prohibited C:/h566 and only covered support/history positives, so it locked in the missing behavior. The loader regression now covers canonical complete/partial/absent boundaries, custom-root precedence and ambiguity; README and loader comments document the fallback."
native_uat: pending
