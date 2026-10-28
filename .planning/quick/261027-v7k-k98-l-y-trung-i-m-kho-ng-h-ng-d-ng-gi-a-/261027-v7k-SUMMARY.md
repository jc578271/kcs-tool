---
phase: quick-261027-v7k
plan: "01"
status: complete
implementation: complete
native_uat: pending
committed: false
subsystem: autolisp
requirements: [QUICK-261027-V7K]
tags: [k98, midpoint, straight-contours, registration, offline-regression]
requires:
  - Existing working-tree K98 floor, role, registration, exclusion and bo lifecycle helpers
provides:
  - K98 seeds halfway across a positive same-X gap to the actual pre-run CPDG bottom
  - Fail-closed ownership/geometry guards and local continuation regression coverage
affects: [BOK98, gui-op-bok98, check_kl_export]
tech-stack:
  added: []
  patterns: [per-run actual-edge cache, registered OwnerID matching, real-defun synthetic-host regression]
key-files:
  created: []
  modified:
    - autolisp/hoang_566.lsp
    - scripts/check_kl_export.py
key-decisions:
  - Associate the complete pre-run result snapshot before K98 job production; never let a later producer clear snapshot ownership refusal.
  - Determine CPDG bottom from actual straight closing segments with a ray originating below all actual vertices; a ray from K98 detects blockers only.
  - Rank eligible bottoms by vertical distance before testing the signed gap; require gap greater than 2e-6 and midpoint clearance greater than 1e-6.
  - Keep missing/nonpositive/unsafe gaps local, but refuse the entire request for ambiguous geometry or unknown ownership.
metrics:
  duration: approximately 45 minutes
  completed: 2026-10-27
actuals:
  tokens: 9481
  tasks: 2
  commits: 0
plan_head_before: d6244f15f3a4799edff6822a390b1f3ce75536fc
plan_head_after: d6244f15f3a4799edff6822a390b1f3ce75536fc
---

# Quick 261027-v7k Plan 01: K98 Actual-Floor Midpoint Summary

**K98 now uses the midpoint between its connected floor and the actual pre-run CPDG bottom at the same X, without mistaking an upward contour exit for its bottom or bypassing a nearer invalid surface.**

Both implementation tasks are complete. Completion here is **offline implementation completion only**. Native AutoCAD/DWG/GUI/BOUNDARY/UNDO UAT remains **pending**. No Git staging, commit, branch, reset, stash, checkout, push, source drawing access or native-host operation was performed. STATE/ROADMAP/sentinel/config completion remains with the parent.

## Task Results

| Task | Result | Commit |
| --- | --- | --- |
| 1 — Wire the actual pre-run CPDG bottom into K98 midpoint jobs | Complete; narrow-gap RED and worker/GUI GREEN | None, explicitly prohibited |
| 2 — Signed gap, nearest surface, identity, continuation and offline regressions | Complete; registered-owner RED, focused/full GREEN | None, explicitly prohibited |

### Production helpers and call sites

- `autolisp/hoang_566.lsp:8712`, `cp-k98-bot`: keeps its existing signed-offset utility behavior and connected/sloped floor algorithm. Production passes `0.0`. Competing/disconnected floors set `day-k98-khong-duy-nhat` without clearing an existing refusal; an empty floor remains a local miss.
- `autolisp/hoang_566.lsp:8750`, new `cp-k98-cpdg-cache`: privately caches `(station CPDG-role record OwnerID actual-edges)` once per run. Uses only the two pre-run CPDG layers, registered marker ownership, visible closed straight contours and `kg-segs` including the actual closing edge. Reuses `cp-reg-seg-cross`/`cp-hit` to reject degenerate, overlapping or self-intersecting contours. Unknown marker/result ownership refuses globally.
- `autolisp/hoang_566.lsp:8797`, new `cp-k98-cpdg-floor`: determines the first actual upward intersection from below every real vertex. Filters by actual edge X ranges; no bbox height, contour-centre height, sampled curve chords or arbitrary wall evidence.
- `autolisp/hoang_566.lsp:8813`, new `cp-k98-midgap`: matches station, CPDG role and OwnerID, ranks bottoms before sign filtering, rejects ties, and applies the positive-gap and actual point/window/disk/clearance gates. `cp-inside`, `cp-hit` and the ray from K98 prevent starting in/on or crossing another eligible contour. That second ray is never bottom evidence.
- `autolisp/hoang_566.lsp:8858`, `cp-k98-bot-jobs(items, cens, rad, rows, outrows)`: classifies the complete U population before local floor/gap skips. Preserves the public five-element job shape and logs local skips. A refusal is not reset by this producer or a subsequent classifier.
- `autolisp/hoang_566.lsp:9474`, `cp-bo-run`, production call around `9642`: K98 associates `old-out` with `cp-out-buckets` before producing jobs and checks refusal before calling the producer. DAP retains its original post-jobs association order. The full snapshot, including prior K98 contours, still serves `cp-k98-taken`. All-skipped K98 returns before layer creation/UNDO.
- Existing LSP definitions changed: **only `cp-k98-bot`, `cp-k98-bot-jobs`, `cp-bo-run`**. DAP producers, low-line, classifier, registration, exclusions and native lifecycle definitions were not modified.

### Checker integration

- `scripts/check_kl_export.py:136`: loads all three new actual Lisp helpers in `HELPERS`.
- `drawing_host` initializes the refusal global to native-equivalent nil and evaluates the refusal-writing helpers through `global_defun`; it does not replace their geometry with Python midpoint logic.
- `scripts/check_kl_export.py:3377`, `k98_site`: K98-only positive fixtures contain actual CPDG contours. The shared `bo_site` is unchanged.
- `scripts/check_kl_export.py:3507`, `case_bo_k98`: narrow-gap tracer, real worker, GUI capture/wrapper, colors, full-population roles, prior-output exclusion and source immutability. Direct utility-offset assertions remain explicitly utility tests.
- Actual concave-contour exclusion coverage is retained using a prior K98 concave contour. Its bbox contains the seed but its actual region does not. CPDG centre-seed regression uses an independent unchanged `bo_site`, so new K98 CPDG evidence cannot contaminate that test.
- `scripts/check_kl_export.py:3717`, new `case_k98_midgap_guard`, called by `main` at `4686`.
- Existing Python definitions changed: **only `drawing_host`, `case_bo_k98`, `main`**; added only `k98_site` and `case_k98_midgap_guard`. Existing DAP and low-line tests were preserved.

## RED / GREEN Evidence

All commands ran from `D:/cty566/kcs-tool` using the existing environment and `--no-sync`; no installation or new dependency was needed.

### Task 1 — narrow positive gap

**RED command, exit 1, before production changes:**

```bash
PYTHONUTF8=1 uv run --no-sync python -X utf8 -c 'import runpy; c=runpy.run_path("D:/cty566/kcs-tool/scripts/check_kl_export.py"); c["case_bo_k98"]()'
```

Target assertion: `K98 narrow-gap midpoint` in `case_bo_k98` (line 3499 at RED time).

- Actual geometry: lin K98 floor `(-1.5, -20.0, 0)`, pre-run TC CPDG bottom `Y=-19.984575`.
- Required request: exactly `(-1.5, -19.9922875, 0)`.
- Observed old requests: `[[-8.0, -19.9, 0.0], [1.5, -19.9, 0.0], [12.0, -19.9, 0.0]]`.
- The fixed rise placed lin inside CPDG and skipped the one eligible narrow-gap source while emitting jobs lacking CPDG evidence.
- Semantic assessment: the actual `cp-bo-run` executed and the planned seed/request assertion failed; this was not a load, discovery, syntax or fixture failure.

**Final GREEN:** the same command exits **0**, emits the midpoint PASS message, and observes the actual synthetic worker output. GUI wrapper, role layers, ACI 6, source immutability and actual-contour/prior-result exclusion assertions also pass.

### Task 2 — unknown registered OwnerID

**RED command, exit 1, before the corresponding guard fix:**

```bash
PYTHONUTF8=1 uv run --no-sync python -X utf8 -c 'import runpy; c=runpy.run_path("D:/cty566/kcs-tool/scripts/check_kl_export.py"); c["case_k98_midgap_guard"]()'
```

The registered marker's OwnerID was unreadable while CPDG geometry and layer were valid. The real cache returned `None` with refusal `None`, silently turning unknown ownership into missing local evidence. Expected refusal: `khong-doc-duoc-owner-tram-k98`.

Observed assertion output:

```text
AssertionError: ('unknown registered OwnerID must refuse, not become a local missing floor', None, None)
```

Semantic assessment: a real cache/ownership assertion failed for the intended integrity rule. Added explicit registered-owner validation; no geometry guard was weakened.

**GREEN:** this case and its final expanded matrix exit **0**. The added survey-coordinate exact-threshold/narrow-gap checks also pass without requiring another production change.

### Implementation/fixture iterations (not claimed as RED evidence)

Intermediate task commands returned exit 1 while developing the change for the following specific reasons, all resolved before final GREEN:

1. An extra closing parenthesis in the new midpoint helper; located and removed.
2. The bounded evaluator supports binary comparisons; expressed the same actual-X interval predicate as two binary comparisons, preserving geometry semantics.
3. The new direct refusal-writing floor helper encountered an uninitialized evaluator global; initialized the synthetic host global to nil, not a reset inside the production helper.
4. Moving concave exclusion coverage to prior K98 correctly meant its LDXKC layer already existed; updated the new-layer expectation to TC-only while retaining both output-role/color assertions.
5. An initially too-low test window excluded the registration itself; changed the fixture so the registered station remains admitted while the actual CPDG floor point is outside the window.
6. An initial edge counter also counted unchanged `cp-out-at`/`cp-pocket` geometry reads. Inspected `cp-curve-segs`: those reads are legitimate existing exclusion/boundary work. Scoped the counter to actual floor-cache preparation and separately asserted exactly one cache invocation, one gather, one result snapshot, one result bucketing pass and one preparation edge read per CPDG record.

An exploratory fixture-state probe also returned exit 1 because the fixture's layer dictionary is `lay_state`, not `layers`; this was not test evidence or a production failure.

## Final Verification

| Command/check | Exit | Result |
| --- | --- | --- |
| Task 1 command above, final source | 0 | PASS |
| Task 2 standalone matrix, final source | 0 | PASS |
| Planned combined targeted command below, final source | 0 | All five cases PASS |
| Full `check_kl_export.py`, timeout 600000 ms | 0 | PASS, including `main` invocation of the new case |
| Full `check_low_line.py`, timeout 600000 ms | 0 | PASS, checker file unchanged |
| `git diff --check -- autolisp/hoang_566.lsp scripts/check_kl_export.py` | 0 | No whitespace errors |
| Definition-scope and preservation assertions | 0 | Only allowed implementation definitions changed; protected fingerprints match |

```bash
PYTHONUTF8=1 uv run --no-sync python -X utf8 -c 'import runpy; c=runpy.run_path("D:/cty566/kcs-tool/scripts/check_kl_export.py"); c["case_k98_midgap_guard"](); c["case_bo_k98_colors"](); c["case_bo_lopdap"](); c["case_dap_complete_cell"](); c["case_dap_bottom_guard"]()'
PYTHONUTF8=1 uv run --no-sync python -X utf8 D:/cty566/kcs-tool/scripts/check_kl_export.py
PYTHONUTF8=1 uv run --no-sync python -X utf8 D:/cty566/kcs-tool/scripts/check_low_line.py
```

The full KL suite was rerun after adding the final survey threshold assertion; both full runs exited 0. No redundant baseline full run was performed. Git emitted its informational LF-to-CRLF warning for the Python file; `diff --check` still exited 0, and LSP/DCL byte format was independently verified.

### Focused coverage retained/added

- Positive gaps `0.015425`, `0.05`, `0.1`, `0.4`; zero, negative, `1e-6`, exact `2e-6`; survey-sized narrow and exact-threshold cases.
- Connected split/sloped K98 floor, sloped CPDG floor queried at K98 X rather than its own centre, shared joint vertex, reversed vertices and contour enumeration, coordinates near `(439000,2443000)`.
- Concave notch actual height versus bbox minimum, bbox-only false evidence, actual no-intersection, curved/bulged and self-crossed contour refusal.
- Near positive, negative, zero and too-close surfaces paired with farther positive surfaces; CPDG top-above/bottom-below-or-at K98 trap; start-inside contour and separate upper-lobe obstruction even when the farther midpoint lies outside the blocker; equal-distance contour refusal in both orders.
- Wrong role, same-layout/different OwnerID, other layout, hidden contour, outside captured set, prior K98/non-CPDG result, actual point outside window or disk despite bbox admission; wrong registered station. Wrong near evidence is tested both with valid farther evidence and without it.
- Two registered stations with missing K98 floor, missing CPDG, nonpositive gap and valid jobs together, reversed source/station enumeration, same surviving valid request set and unchanged full-population classification.
- Output ownership ambiguity cannot be erased by the producer/classifier; competing K98 floors remain `day-k98-khong-duy-nhat`; an existing refusal survives direct producer/helper calls.
- All-skipped/error cases assert no boundary command, no UNDO commands, no output and no layer mutation. Valid cases assert result layers stay out of boundary wall sets and freeze every original/prior contour.
- Existing DAP midpoint/complete-cell/locked-visible-bottom/diagnostic cases, low-line, CPDG ACI 4, K98 ACI 6/no inherited TrueColor, registration/captured-zone, busy/owned-UNDO and source-immutability coverage all pass offline.

## Preservation Evidence

Initial working source files were identical to their staged versions: both unstaged diffs were empty (`MD5 d41d8cd98f00b204e9800998ecf8427e`). The existing staged changes were therefore the authoritative baseline; they were neither restored from HEAD nor staged/overwritten by this execution.

| Fingerprint | Before | After |
| --- | --- | --- |
| `git ls-files -s` MD5 | `00103773dbb3a93bd2d721a8e1fb8698` | Same |
| Staged LSP diff MD5 | `6c89cd7ff84546b9ed7e82e6a9e12737` | Same |
| Staged KL checker diff MD5 | `07578f8e9c968ad913030f14a1d59246` | Same |
| LSP bytes MD5 | `5c10782ae2c0d801fad93d815239fb56` | `35fadfe3a7cd5612ccfe71ddd0f68163` |
| KL checker bytes MD5 | `c3fb5370340e2a371b7cc10ddf34d307` | `6ea515bc02d40d81234a9a5ee7860e2a` |
| DCL bytes MD5 | `853e0801c35dabbc6781ddcf1833ee56` | Same |
| Low-line checker bytes MD5 | `fb3e7475c864f9f3478dcbcae295fea7` | Same |
| STATE bytes MD5 | `11533f903e6269c83e6c7f540cc71669` | Same |
| ROADMAP bytes MD5 | `8f3b2ea1c4870e8716a3723ee0af9b35` | Same |
| Isolation sentinel bytes MD5 | `94c41ae39b81225ad44da9659dba5a00` | Same |

- LSP retains exactly one UTF-8 BOM and pure CRLF: **10714 LF / 10714 CRLF**, versus 10591/10591 initially. DCL remains one BOM and 396/396, unchanged.
- Branch remains `v1.4`; HEAD remains `d6244f15f3a4799edff6822a390b1f3ce75536fc`.
- Measured new commits: `git rev-list --count d6244f15f3a4799edff6822a390b1f3ce75536fc..HEAD` = **0**, intentional per authorization. No Git ledger/index writes or documentation commit was attempted.
- Actuals use the realized two-source-file diff against the staged baseline: **37921 characters / 4 = 9480.25**, ceiling 9481 estimated tokens, not runtime/harness tokens. This excludes preexisting staged edits and the SUMMARY itself.
- New implementation changes remain unstaged in the two allowed source files. The only newly written planning artifact is this required SUMMARY.

## Deviations and Deferred Items

- No feature-scope or architectural deviations; no dependency changes. The task-2 registered-marker OwnerID guard is the planned fail-closed integrity mitigation, exposed by RED and added inline.
- Per-task commits, state/roadmap updates and generic executor metadata commits were deliberately not performed because this quick's explicit boundaries prohibit them; the parent owns completion bookkeeping.
- Known unrelated baseline issue: standalone `scripts/check_cpdg_boundary.py` has the preexisting `cp-log-tag` assertion failure at HEAD. Its standalone checker was **not run, not fixed and not claimed PASS**. The existing evaluator module is imported normally by the authorized KL checker.
- Native UAT is **pending**, not auto-approved: AutoCAD/DWG/GUI/native BOUNDARY, real colors and one-native-UNDO behavior were not exercised. All verification here uses existing bounded synthetic hosts and actual Lisp defuns.
- No stubs, TODO/FIXME placeholders or new security-relevant network/auth/file-output surfaces were introduced. No authorization gate was bypassed and no user decision is pending for implementation.

## Self-Check: PASSED

Read-only final checks exited 0: this SUMMARY exists at the required path; both implementation files exist and match the recorded final fingerprints; DCL and the low-line checker match their untouched baseline fingerprints; HEAD and Git index remain unchanged, with zero commits. Final `git diff --check` also exited 0. No state updates or Git mutations follow this check.
