---
status: partial
phase: 13-independent-acceptance-and-agy-e2e
source: 13-01-SUMMARY.md, 13-02-SUMMARY.md, 13-03-SUMMARY.md, 13-04-SUMMARY.md, 13-05-SUMMARY.md, 13-06-SUMMARY.md, 13-07-SUMMARY.md, 13-08-SUMMARY.md, 13-09-SUMMARY.md, 13-10-SUMMARY.md, 13-11-SUMMARY.md, 13-12-SUMMARY.md, 13-13-SUMMARY.md
started: 2026-09-21T01:11:52Z
updated: 2026-09-21T02:05:00Z
---

## Current Test
<!-- OVERWRITE each test - shows where we are -->

[testing paused — 3 items outstanding]

## Tests

<!-- 40 entries below (result: pass, source: automated) are deterministically
     covered by passing tests in their coverage block — recorded, not presented. -->

### 1. D1 — no designated hold-out reports accuracy_not_demonstrated
expected: A run with no designated hold-out reports accuracy_not_demonstrated through the catalogue, the op envelope (paused, D-01 checkpoint) and the CLI
result: pass
source: automated
coverage_id: D1

### 2. D2 — acceptance report pair with the D-10 table
expected: The acceptance report opens with the D-10 per-requirement status table, ships as a new Markdown + new xlsx (Trạng thái / Điểm / Lỗi), writes no PDF and refuses to overwrite itself
result: pass
source: automated
coverage_id: D2

### 3. D3 — CLI and MCP agree after normalize_payload
expected: CLI kcs eval --catalog and MCP eval_catalog agree with op_eval_catalog after normalize_payload on status, data.label, checkpoints and errors
result: pass
source: automated
coverage_id: D3

### 4. Wave 0 contract names exist and still collect (RED by design)
expected: The Wave 0 contract names for the lock (13-02), scorer (13-03) and host-log/report/parity (13-04) work exist and collect, still RED by design
result: pass
evidence: The named Wave-0 contracts exist and now pass — `pytest -k "catalog_unlocked_accuracy_not_demonstrated or parity_eval_catalog or typed_tools_not_dispatcher or parity_eval_gold_sheet or parity_eval_lock or parity_eval_score_cannot_score"` → 6 passed. The "still RED by design" wording is historical: they went GREEN when 13-02/13-03/13-04 landed, which is the contract's intended trajectory.

### 5. D1 — designate_sources hashes paths and refuses KM122
expected: designate_sources records the engineer's hold-out paths hashed (never copied), seeds the answer rows, and refuses a KM122 path as hold-out; the catalogue is preparing until lock
result: pass
source: automated
coverage_id: D1

### 6. D2 — gold sheet has empty answer cells
expected: write_gold_sheet writes a NEW workbook with the eight engineer-facing columns and EMPTY answer cells, no extractor value in the bytes, and refuses an existing path or a .xlsm; ingest_gold_sheet reads it back with an empty cell staying unanswered
result: pass
source: automated
coverage_id: D2

### 7. D3 — lock_catalog requires recheck, filled sheet, moved-bytes fail closed
expected: lock_catalog requires the D-04 recheck, the ingested filled sheet and an answer in every scored field, and a hold-out whose bytes moved fails closed as source_hash_mismatch without re-baselining the stored sha256
result: pass
source: automated
coverage_id: D3

### 8. D4 — CLI/MCP reach the same ops; reviewer gate refuses generic identity
expected: CLI --designate/--gold-sheet/--lock and MCP eval_designate/eval_gold_sheet/eval_lock reach the same ops; --lock ingests and records the D-04 recheck and the reviewer gate refuses a missing or generic identity
result: pass
source: automated
coverage_id: D4

### 9. EVAL-01 flagged probe — 2+2 stays a recommendation; `none` is honest
expected: EVAL-01 flagged probe: the 2+2 collection milestone stays a recommendation, and designate_sources records whatever the engineer names — including none, which is the honest accuracy_not_demonstrated
result: pass
evidence: `evidence/D-01-sources.md` states verbatim that "The 2 vector + 2 real scan collection milestone is a recommendation for preparation, not a delivery gate this plan had to satisfy", and records the engineer's `none`. Tool side confirmed by 13-02 D1 (no minimum count enforced; an empty designation stays `accuracy_not_demonstrated`) and by `catalog.sources: []` in `evidence/EVAL-01-catalog.md`.

### 10. D1 — score() judges the extractor_original snapshot only
expected: score() judges the extractor_original snapshot only, matches one-to-one and returns cannot_score with null ratios on a zero denominator
result: pass
source: automated
coverage_id: D1

### 11. D2 — vector/scan groups score separately under simultaneous thresholds
expected: Vector/scan groups and label/table series score separately with simultaneous thresholds; sample limits, gt_correct and the manual share are reported beside them
result: pass
source: automated
coverage_id: D2

### 12. D3 — score history append-only; gold dispute is a ticket
expected: Score history is append-only (a later pass never erases a failed row) and a D-16 gold dispute is a ticket beside the locked gold, never an edit of it
result: pass
source: automated
coverage_id: D3

### 13. D4 — eval_score on op/CLI/MCP agree; unlocked and cannot_score pause
expected: eval_score is on op, CLI and MCP and all three agree after normalize_payload; unlocked and cannot_score stay paused
result: pass
source: automated
coverage_id: D4

### 14. The measured EVAL-02 hold-out numbers
expected: The measured EVAL-02 hold-out numbers themselves (exactness >= 0.98 vector / 0.95 scan and coverage >= 0.80 / 0.70 on the independent samples)
result: blocked
blocked_by: third-party
reason: "No independent hold-out exists to measure on. D-01 was answered `none` at 13-06 and again at 13-09, so nothing was designated, nothing was locked and no `run/eval/scores.json` exists (`evidence/EVAL-02-report.md`: catalog.sources [], reviewer null, gold_sheet null, gold.json absent). EVAL-02 stays `not_measured` and REQUIREMENTS.md stays Pending. This is not a code defect — the requirement is blocked on the engineer naming independent vector and real-scan documents."

### 15. D1 — Lỗi sheet rows grouped file → page → region
expected: Lỗi sheet rows are grouped file -> page -> region and carry error_class, gold, extractor_original, local gold locator, local extractor locator and a run-relative image path
result: pass
source: automated
coverage_id: D1

### 16. D2 — region clips are new hashed PNGs, never overwritten
expected: Region clips are NEW hashed PNG files under run/eval/regions, rendered from the recorded rect of a source whose bytes still hash, and an existing clip is refused rather than overwritten
result: pass
source: automated
coverage_id: D2

### 17. D3 — evidence_links hashes every local artefact, uploads nothing
expected: evidence_links hashes every local artefact the acceptance rests on (catalogue, gold, scores, host log, report pair, every region PNG) and nothing is uploaded
result: pass
source: automated
coverage_id: D3

### 18. D4 — EVAL-03 bound to the release gate through one call
expected: EVAL-03 is bound to the release gate through one call: verify_reference closed, official_blockers empty and the culvert_release token current, with a missing export staying not_measured and every failed leg staying preparing
result: pass
source: automated
coverage_id: D4

### 19. D5 — D-10 table derives EVAL-01/02/03 from artefacts
expected: The D-10 table derives EVAL-01 from catalog.status, EVAL-02 from scores.json and EVAL-03 from the release gate, and a locked catalogue / closed reference can no longer leave the 13-01 tracer Status in place
result: pass
source: automated
coverage_id: D5

### 20. D6 — gold dispute printed as a ticket, gold.json untouched
expected: A D-16 gold dispute is printed as a ticket section of the report and never rewrites the locked gold.json
result: pass
source: automated
coverage_id: D6

### 21. D7 — host call record extracted read-only, store byte-identical
expected: The host's own call record is extracted read-only from the AGY conversation store and labelled printable_string_not_schema_stable, leaving the store byte-identical
result: pass
source: automated
coverage_id: D7

### 22. D8 — parity_table names the first diverging step
expected: parity_table compares the two recorded step lists step by step, drops only the transport keys and names the first diverging step; op/CLI/MCP all route through it (RUN-02)
result: pass
source: automated
coverage_id: D8

### 23. The real AGY host evidence itself
expected: The real AGY host evidence itself: a real host session's screenshots plus a REAL closed OFFICIAL set end-to-end (the plan's two flagged assumptions)
result: blocked
blocked_by: third-party
reason: "Both halves are prerequisites only the host/engineer can supply. `evidence/screenshots/vector/` and `evidence/screenshots/scan/` hold `.gitkeep` only — S1–S5 are recorded as NAMED GAPs in `evidence/AGY-vector.md` §3, not reconstructed. No closed OFFICIAL set exists: `evidence/EVAL-03-official.md` re-verified that no `run/culvert/reference.json`, no `staging/*/export.json` and no `culvert_release` ledger row exist under `runs/`. AGY-02 stays `pending_host_evidence`."

### 24. D1 — SDK accept maps to mechanism elicitation
expected: _elicited_evidence maps the installed SDK's accept into mechanism elicitation with the message hash and round-trip time, and maps decline, cancel, no session and any raise to agent_param with the outcome recorded
result: pass
source: automated
coverage_id: D1

### 25. D2 — accepted block rides all tokens verbatim
expected: An accepted block rides the extract, operand, convention, scope, refusal, takeoff, rule, reconcile and STEP-1 reference-close tokens verbatim, and the CLI keeps the honest agent_param default
result: pass
source: automated
coverage_id: D2

### 26. D3 — cancelled round-trip is not an accept; unbacked claim refused
expected: The release gate stores a cancelled round-trip as a cancel with human_confirmed false, and an unbacked human_confirmed=true is refused with no row written — the official_provenance guard is unchanged
result: pass
source: automated
coverage_id: D3

### 27. D4 — EVAL-01 lock records the round-trip outcome
expected: The EVAL-01 catalogue lock records the round-trip outcome on catalog.json (accept verbatim, unbacked claim refused with the catalogue still unlocked) and eval_lock over MCP runs the round-trip itself
result: pass
source: automated
coverage_id: D4

### 28. D5 — E2E tools are async+ctx, names unchanged, drivers agree
expected: Every E2E tool of the approve/close/release/lock path is an async MCP tool taking ctx with a matching op that accepts human_evidence, tool names unchanged, and the three drivers still agree (RUN-02)
result: pass
source: automated
coverage_id: D5

### 29. A real AGY session's accept on these tools
expected: A REAL AGY session's accept on these tools (the plan's flagged assumption: what the live host returns on an approve round-trip)
result: blocked
blocked_by: third-party
reason: "The one live round-trip that was driven returned `cancel`, not `accept` — `evidence/AGY-mcp-cache.md` §3 quotes `runs/20260909-162008-agy-01-tracer/host_probe.json` verbatim (`\"elicitation\": \"cancel\"`, at 2026-09-20T16:19:21.907567+07:00). It is recorded explicitly as a throwaway elicitation probe, not a business approve. Whether the live host returns `accept` on a business approve round-trip is only observable at the AGY host."

### 30. D1 — D-01 recorded as the engineer's standalone `none`
expected: D-01 is recorded as the engineer's standalone `none`: their verbatim resume signal is quoted, no sample was invented, and KM122 is recorded only as role development
result: pass
source: automated
coverage_id: D1

### 31. D2 — catalogue paused accuracy_not_demonstrated, no bytes in git
expected: The catalogue is paused `accuracy_not_demonstrated` with empty sources[] and the named blocker, and no source bytes are in git
result: pass
source: automated
coverage_id: D2

### 32. D3 — EVAL-02 recorded not_measured, no lock performed
expected: EVAL-02 is recorded as not_measured with the D-10 per-requirement table quoted verbatim and no lock performed
result: pass
source: automated
coverage_id: D3

### 33. Honesty contract — `none` honoured, nothing invented or pre-filled
expected: The honesty contract itself: `none` was treated as a successful outcome, no hold-out path was invented, no gold answer was pre-filled from extractor output, and no waiting label was presented as an acceptance pass
result: pass
evidence: `evidence/EVAL-01-catalog.md` records `sources: []`, `reviewer: null`, `recheck: null`, `gold_sheet: null`, `gold: []`; `evidence/EVAL-02-report.md` records no `run/eval/scores.json` and no `run/eval/gold.json`. The report's own closing note states there is no general PASS word, and the D-10 table shows EVAL-01 `accuracy_not_demonstrated` with EVAL-02/EVAL-03/AGY-02/RUN-02 `not_measured`. The `version` string and `catalog.json` sha256 are byte-identical to 13-06's, confirming nothing was quietly designated in between.

### 34. D1 — agy MCP cache freshness measured against the source
expected: The agy MCP cache freshness is measured against the source: 58 cached schemas vs 84 @mcp.tool() functions with the exact 26 missing tools listed, the kcs registry entry verified against GEMINI.md, and the live host count named as a gap
result: pass
source: automated
coverage_id: D1
note: This coverage text is stale. 13-11 found the "58 cached schemas / 26 missing tools" figure was fabricated prose and corrected `evidence/AGY-mcp-cache.md` to the measured 84 cached schemas, all written 2026-09-20 16:17 (fresh, not stale). See test 54.

### 35. D5 — EVAL-03's three legs checked; not_measured with CARRY-04
expected: EVAL-03's three legs were checked directly: no culvert run, no closed reference.json and no staged export set exist under runs/, so EVAL-03 is not_measured with CARRY-04 named and verify_reference left uncalled
result: pass
source: automated
coverage_id: D5

### 36. A real host-log extract from a real AGY conversation store
expected: A real host-log extract was produced from a real AGY conversation store: db_sha256 022fe488…, 16 rows across 7 kcs tools, extraction_kind printable_string_not_schema_stable, with a git-visible hashed copy and a named finding that every envelope is null
result: pass
evidence: Verified on disk — `evidence/AGY-host-log-5d380689.json` has `db_sha256: 022fe4886184b0a58ffb11dbcfa70e0d97a754adf1823d33136b2a6b0d15833c`, `extraction_kind: printable_string_not_schema_stable`, 7 distinct kcs tools (pending, start, check, pdf_pages, pdf_regions, pdf_calibration_propose, host_probe), all envelopes null, and it is tracked in git.
note: The declared row count is wrong. The artefact has **15** rows, not 16. 13-11 identified this and made the artefact the authority; every evidence file (`AGY-vector.md` §2, `D-15-envelope.md`) now says 15. The only surviving "16" is `evidence/AGY-vector.md` §2a's copied-forward 13-07 quote. Not treated as a gap — the deliverable itself is met and the correction already landed downstream.

### 37. The live AGY vector walk, screenshots and parity table
expected: The live AGY vector walk, its S1–S5 host screenshots and its end-of-run CLI parity table, recorded as named gaps with their unblock paths and with no image or log reconstructed
result: pass
evidence: `evidence/AGY-vector.md` records `this_session_vector: no_vector_run`, a named-gap block with missing input and unblock path, S1–S5 tabulated as NAMED GAP each, `no_parity_table` with `diverging_step: none`, and the explicit rule that a tool-preview PNG does not satisfy S1–S5 and missing screenshots are named, not reconstructed. `find evidence/screenshots -type f` → only the two `.gitkeep` files.

### 38. The scan case discharged as no_independent_scan
expected: The scan case is discharged as no_independent_scan after a live ocr_status showed vie+eng ready, with no raster twin or PNG render substituted and the vector pack untouched
result: pass
evidence: `evidence/AGY-scan.md` records `this_session_scan: no_independent_scan` with the reasoning that `ocr_not_ready` does not apply because `op_ocr_status` reports `vie: true`, `eng: true`, `smoke.ok: true`. It names the on-disk inventory (four vector PDFs and one purchase-order raster JPEG, none a clear box-culvert BOQ scan), states no raster twin or PNG render was substituted, and leaves the vector pack untouched.

### 39. D1 — score() matches a real extractor evidence_id
expected: score() matches a real extractor evidence_id (14bcd090-p1-1) to designate-style gold f-1 on the same hold-out source+page
result: pass
source: automated
coverage_id: D1

### 40. D2 — correct non-numeric label scores exact
expected: A correct non-numeric gold label (C30) scores exact when extractor_original.raw matches, with an empty snapshot value
result: pass
source: automated
coverage_id: D2

### 41. D3 — non-designated path proposal omitted
expected: A proposal from a non-designated path is omitted from score() — not extra_proposal, not a group record
result: pass
source: automated
coverage_id: D3

### 42. D4 — gold-empty extras group does not vote cannot_score
expected: A gold-empty extras group does not vote overall cannot_score; a group with gold and no reading is still scored
result: pass
source: automated
coverage_id: D4

### 43. D5 — synthetic scorer suite and whole project suite still pass
expected: The 13-03 synthetic scorer suite and the whole project suite still pass on the patched score()
result: pass
source: automated
coverage_id: D5

### 44. Plan 13-08 — all deliverables auto-covered, please confirm
expected: |
  Every 13-08 deliverable is already covered by a passing test; confirm nothing
  is missing:
  - D1 score() matches a real extractor evidence_id (14bcd090-p1-1) to
    designate-style gold f-1 on the same hold-out source+page →
    tests/test_eval.py#test_score_matches_real_extractor_id
  - D2 A correct non-numeric gold label (C30) scores exact when
    extractor_original.raw matches, with an empty snapshot value →
    tests/test_eval.py#test_score_label_raw_exact_for_non_numeric
  - D3 A proposal from a non-designated path is omitted from score() — not
    extra_proposal, not a group record →
    tests/test_eval.py#test_score_ignores_non_holdout_sources
  - D4 A gold-empty extras group does not vote overall cannot_score; a group
    with gold and no reading is still scored →
    tests/test_eval.py#test_score_groups_without_gold_do_not_vote
  - D5 The 13-03 synthetic scorer suite and the whole project suite still pass
    on the patched score() → PYTHONUTF8=1 uv run python -m pytest -q (574 passed)
result: pass
evidence: All five named tests exist and pass. `PYTHONUTF8=1 uv run python -m pytest -q` → **580 passed** (574 at 13-08, +1 from 13-12, +2 from 13-13 — growth only, no regression). No 13-08 deliverable is uncovered.

### 45. D1 — D-01 recorded as this plan's standalone `none`
expected: D-01 is recorded as this plan's standalone `none`: the verbatim resume signal is quoted, the 13-06 answer is kept as history without being inherited, and KM122 is recorded only as role development
result: pass
source: automated
coverage_id: D1

### 46. D2 — catalogue paused, lock not run, no source bytes in git
expected: The catalogue is paused `accuracy_not_demonstrated` with empty sources[] and the named blocker, lock was not run, and no source bytes are in git
result: pass
source: automated
coverage_id: D2

### 47. D3 — EVAL-02 not_measured on the skipped-none branch
expected: EVAL-02 is recorded as not_measured on the skipped-none branch with the D-10 per-requirement table quoted verbatim and no lock performed
result: pass
source: automated
coverage_id: D3

### 48. Honesty contract — no reviewer invented, `none` honoured
expected: The honesty contract itself: `none` was treated as a successful outcome, no hold-out path was invented, no gold answer was pre-filled from extractor output, no reviewer was invented, and no waiting label was presented as an acceptance pass
result: pass
evidence: `evidence/EVAL-02-report.md` §"The D-04 branch taken: skipped-none" states explicitly that no blank answer sheet was written (`catalog.gold_sheet` null), no answer cell was filled by anyone from any source, no D-04 recheck happened (`catalog.recheck` null), no reviewer was recorded and none was invented (`catalog.reviewer` null), and `kcs eval --lock`/`--score` were not run so no `scores.json` and no `gold.json` exist. The D-10 label discipline table records `measured_pass` as "**not claimed anywhere**". `evidence/D-01-sources.md` records the two `none` answers agree but that "agreement is not inheritance".

### 49. D1 — the still-blocked answer is quoted verbatim
expected: The engineer's still-blocked answer is quoted verbatim and the blocking-human branch is executed as written, with the label owned by the engineer rather than by the executor
result: pass
source: automated
coverage_id: D1

### 50. D2 — D-10 EVAL-03 row not_measured with unresolved_critical quoted
expected: The D-10 EVAL-03 row is recorded as not_measured with the unresolved_critical payload quoted on its no-export-id branch, and the three legs are tabulated with leg 3 failing and legs 1-2 unreached
result: pass
source: automated
coverage_id: D2

### 51. D3 — 13-04 and Phase 12 mechanism tests untouched and green
expected: The existing 13-04 and Phase 12 mechanism tests still pass with no test edits, no second predicate, no xfail and an untouched tests/golden/
result: pass
source: automated
coverage_id: D3

### 52. Honesty contract — no KM122 digit, reference or release token invented
expected: The honesty contract itself: no KM122 conflict digit was invented, no partial reference was closed, no release token was minted, no totals-only agreement was offered as line-level authority, and not_measured was not presented as an acceptance pass
result: pass
evidence: `evidence/EVAL-03-official.md` re-runs the five direct read-only checks (no culvert run, no `reference.json`, no `staging/*/export.json`, no `culvert_release` ledger row, `verify_reference` not called) and quotes `unresolved_critical('runs', None)` verbatim with `ok: false`. It states no C30/đá dăm/C25 digit was invented, no partial reference was closed, no release token was minted, no total is offered in place of line-level authority, and `requirements mark-complete` was not run (REQUIREMENTS.md stays Pending).

### 53. D-10 cells derive from artefacts, never hardcode not_measured
expected: requirement_rows derives the AGY-02 cell from run/eval/host_log.json and the RUN-02 cell from run/eval/parity.json. An absent artefact reads not_measured; a present one reads pending_host_evidence; neither can ever read measured_pass, and op_eval_parity persists the parity table through the dossier atomic writer
result: pass
evidence: `pytest -k "requirement_rows_agy_from_host_log or requirement_rows_run02_from_parity or requirement_rows_run02_empty_steps_not_measured"` → all pass. `src/kcs_core/eval.py` `requirement_rows` reads `host_log_path`/`parity_path`; `src/kcs_core/ops.py` `op_eval_parity` writes `run/eval/parity.json` and lists it in artifacts.

### 54. Cache claim corrected to the measured truth (84, fresh)
expected: evidence/AGY-mcp-cache.md states the measured AGY CLI cache truth — 84 cached schemas all written 2026-09-20 16:17 (fresh, not the fabricated "58 stale / 26 missing tools"), and live_host_tool_count stays not_observed because a filesystem count never upgrades a host-UI observation
result: pass
evidence: `evidence/AGY-mcp-cache.md` §2 table and its stale-cache baseline both read **84**, all written `2026-09-20 16:17`, cross-checked four ways (84 files on disk, 84 `@mcp.tool()` decorators, `len(INTEGRATE_TOOLS)` == 84, server set == INTEGRATE_TOOLS). `live_host_tool_count: not_observed` appears verbatim, and §6 "What this file does NOT claim" states the filesystem count does not upgrade the host-UI observation.

### 55. An empty comparison cannot print the RUN-02 pass cell
expected: A CLI/MCP comparison of two empty step lists reports RUN-02 as not_measured, not measured_pass, and op_eval_parity pauses on an empty table, writes no parity.json and unlinks a leftover one so a stale pass table cannot survive
result: pass
evidence: `test_requirement_rows_run02_empty_steps_not_measured` passes; it drives `op_eval_parity` with both step lists `[]`, plants a `match: true, n_steps: 0` file, and asserts the D-10 cell is `not_measured` in both beats. RED evidence recorded in 13-12 (the pre-fix run returned `{'status': 'ok', 'data': {'match': True, 'n_steps': 0}}`), GREEN commit `2144c5e`.

### 56. Blank gold page matches; sourceless reading is omitted
expected: Designate gold whose page is blank matches a reading from any page of that source (the real f-1 ↔ 14bcd090-p1-1 case), a grid cell locator inherits its grid's source/page at read time, and a reading that still records no source is omitted from the hold-out rather than kept as an extra proposal
result: pass
evidence: `test_score_matches_designate_blank_gold_page` and `test_score_grid_cell_without_source_is_not_holdout` both pass. RED evidence recorded in 13-13 (the pre-fix runs returned `[None]` and `['14bcd090-p1-1', 'beefcafe-p1-1']`), GREEN commits `11e9cd1` and `7874ef9`.

## Summary

total: 56
passed: 53
issues: 0
pending: 0
skipped: 0
blocked: 3

## Gaps

[none — 0 issues. The 3 blocked checkpoints (14, 23, 29) are prerequisite gates, not code defects, so they are not gaps.]

## Blocked — prerequisite gates

- truth: "The measured EVAL-02 hold-out numbers (exactness >= 0.98 vector / 0.95 scan, coverage >= 0.80 / 0.70)"
  test: 14
  blocked_by: third-party
  reason: "D-01 answered `none` twice (13-06, 13-09): no independent hold-out was designated, so nothing was locked and no scores.json exists. EVAL-02 stays not_measured; REQUIREMENTS.md stays Pending."
  unblock: "The engineer names independent vector and real-scan documents, then runs designate → gold sheet → fill → recheck → lock → score."

- truth: "The real AGY host evidence: a real host session's screenshots plus a REAL closed OFFICIAL set end-to-end"
  test: 23
  blocked_by: third-party
  reason: "S1–S5 are named gaps (evidence/screenshots/*/ hold .gitkeep only) and no closed OFFICIAL set exists — no run/culvert/reference.json, no staging/*/export.json and no culvert_release ledger row under runs/. AGY-02 stays pending_host_evidence."
  unblock: "Drive the AGY vector walk at the host and capture S1–S5; resolve CARRY-04 KM122 conflicts and close an OFFICIAL set."

- truth: "A REAL AGY session's accept on the approval/close/release/lock tools"
  test: 29
  blocked_by: third-party
  reason: "The one live round-trip driven returned `cancel`, recorded verbatim in runs/20260909-162008-agy-01-tracer/host_probe.json as a throwaway elicitation probe, not a business approve. The in-process contract is proven (13-05 D1–D5 automated); only the live host's accept response is unobserved."
  unblock: "Run a real AGY business approve round-trip and record its envelope."
