---
phase: quick-261026-egg
plan: "01"
type: execute
wave: 1
depends_on: []
files_modified:
  - autolisp/hoang_566.lsp
  - scripts/check_kl_export.py
autonomous: true
requirements: [QUICK-261026-egg]
estimate:
  tokens: 12000
  raw_tokens: 12000
  tasks: 1
  confidence: low
must_haves:
  truths:
    - "Eligible numeric TK labels resolve to the unique highest bbox-midpoint Y, not the greatest parsed elevation."
    - "Highest-Y ties within 1e-6 and shared ownership refuse without a TK pick or recalibration."
    - "Diagnostics identify the selected handle/raw/midY and highest-position-Y rule; CSV retains chosen handle/raw/Htim."
    - "Existing geometry, CSV safety, source-readonly behavior, BOM/CRLF and unrelated uncommitted changes survive."
  artifacts:
    - path: autolisp/hoang_566.lsp
      provides: Consistent geometric TK selection in entries and diagnostics
    - path: scripts/check_kl_export.py
      provides: Offline highest-Y and genuine ambiguity regressions
  key_links:
    - from: ltq-tk-for
      to: ltq-entries and ltq-diags
      via: Existing signed-X/space/row eligibility followed by one shared highest-Y rule
    - from: ltq-entries
      to: ltq-line
      via: Existing entry tuple and final shared-ownership veto
---

<objective>
Implement D-01: DATA_START chọn text nằm cao hơn DATA_END. Quét X/cao độ selects the UNIQUE highest geometric bbox midpoint Y among eligible local numeric TK candidates. Deliver one offline-tested implementation task; no host interaction or commits.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
</execution_context>

<context>
@autolisp/hoang_566.lsp
@scripts/check_kl_export.py
Quick workflow is already initialized. Scope is only the two files above. Existing working-tree edits are intentional inputs, not cleanup targets. Discovery level 0: reuse bc-mid, ltq-tknum, ltq-tk-for and the existing bounded evaluator; no dependencies or host setup.
</context>

<tasks>
<task type="tracer" tdd="true">
  <name>Select and audit the unique geometrically highest local numeric TK</name>
  <files>autolisp/hoang_566.lsp, scripts/check_kl_export.py</files>
  <behavior>
    - Real signed-offset case: station Km36+779.98, axisX 445245.7542094, saved tkoff -0.25, expected textX 445246.0042094; raw 207.06 at midpoint Y 2442067.0812231/handle 1BCD7CE and Y 2442070.6812231/handle 264E7F9 selects 264E7F9, Htim 207.060, raw 207.06 in either candidate order.
    - Higher geometric Y wins even with a lower parsed numeric value. Taller text must be ranked by bbox midpoint, not top edge or insertion Y. Non-numeric text above all numbers does not compete; zero, negative and comma-decimal numbers remain valid.
    - Exact and within-1e-6 ties at the actual maximum Y refuse in either order; differences beyond tolerance select the highest. An earlier lower-Y tie does not poison a later unique higher candidate. Include a tolerance-chain permutation to prove order independence.
    - Wrong-side signed-X impostors, other columns/layouts/owners and neighbouring row labels stay excluded; selected shared labels still fail closed. No-numeric/no-hit refusals remain attributable.
    - Multiple numeric matches with a unique top produce successful CSV and explicit selection diagnostics, not an ambiguous-looking numeric-count-only report. Genuine top ties show refusal and candidate evidence.
  </behavior>
  <action>
First record the current diff and run the existing five checkers plus git diff --check as a baseline; preserve all pre-existing edits. Add failing regressions in case_quad_tk_auto using the real LISP evaluator and synthetic drawing only. Cover the real coordinates/handles and both enumeration orders, and exercise the GUI-to-report-to-entry-to-CSV path; any fixture translation must retain the real signed-X relation and logged Y/handle evidence.

Per D-01, replace the numeric-count-equals-one decision in ltq-entries (currently near 5903) with highest-position-Y selection AFTER unchanged ltq-tk-for eligibility and ltq-tknum validation. Share a small pure helper with ltq-diags (near 5863), adding its name to HELPERS. Suggested concrete contract: ltq-tk-top(hits) returns (numeric-candidates top-candidates). Find the actual maximum bc-mid(box,1) first, then collect numeric candidates within absolute Y difference <=1e-6 of that maximum; only one top candidate succeeds. Use two passes so traversal order and chained near-ties cannot affect the result. Preserve the existing entry tuple, nonnumeric/no-hit evidence, and ltq-tk-own/ltq-shared final veto across ALL same-space registrations; never fall back to a lower candidate after an ownership refusal. Keep abs((axisX - textX) - savedtkoff) <=1e-6 unchanged, with its sign intact.

Update ltq-diags and obsolete comments to describe the same rule. Retain signed-X, row and numeric counts and candidate evidence; on every unique selection print the rule name highest-position-Y plus selected handle, raw text and bbox-midY at existing seven-decimal precision, including when numeric count exceeds one. Distinguish geometric selection from final acceptance; ties must not report a selected winner. CSV keeps its existing schema and chosen handle/raw/Htim fields, with no geometry or coordinate calculation changes.

Adjust old assertions that reject unequal-Y numeric duplicates to expect the unique highest candidate, including the erased-station/open-band fixture if its unchanged eligibility admits multiple Y values; retain separate same-Y ambiguity coverage instead of retaining the obsolete count rule. Preserve all genuine ambiguity, visibility, numeric validation, ownership, unreadable-data and geometry/CSV safety tests. Keep the LSP exactly one UTF-8 BOM with CRLF-only line endings and avoid whole-file formatting. Modify no other repository files. Do not call AutoCAD, DWG readers, MCP, GUI or Excel; do not write source CSVs. Do not stage, commit, push, reset or discard existing changes, regardless of generic workflow defaults.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 scripts/check_kl_export.py && uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py && uv run --no-sync python -X utf8 scripts/check_low_line.py && uv run --no-sync python -X utf8 scripts/check_h566_activex.py && uv run --no-sync python -X utf8 scripts/check_h566_registration_perf.py && git diff --check</automated>
  </verify>
  <done>All five offline checkers and git diff --check pass; 264E7F9 is selected with preserved audit fields in both orders, geometric-Y/numeric-value disagreement chooses geometric Y, top ties refuse, diagnostics explain the selected rule/handle/raw/midY, and all unchanged eligibility, ownership, source-readonly and BOM/CRLF checks remain passing. Only the two scoped files receive implementation edits; existing work remains intact and nothing is staged or committed.</done>
</task>
</tasks>

<threat_model>
## Trust boundaries and STRIDE
| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-261026-egg-01 | Tampering | TK text/geometry to engineering CSV | high | mitigate | Validate numeric input, preserve signed-X/space/row filters and shared-ownership veto, refuse top ties; verify selected audit fields offline. |
| T-261026-egg-02 | Tampering | Existing source and working tree | high | mitigate | Read-only synthetic host, scoped edits preserving existing work and LSP encoding; no host calls or source CSV writes. |
| T-261026-egg-SC | Tampering | Package installation | high | accept | No package installation; use existing uv environment with --no-sync. |
</threat_model>

<source_audit>
GOAL: quick-request highest geometric Y — covered by task 1.
REQ: QUICK-261026-egg, including safety, audit and regression cases — covered by task 1; no roadmap requirement IDs supplied for this quick task.
RESEARCH: no phase RESEARCH.md supplied; existing-source/evaluator approach and constraints covered by task 1.
CONTEXT: D-01 and coordinator diagnostic clarification — covered by task 1; no deferred features added.
</source_audit>

<verification>
Run the task's automated command from the repository root. Review the incremental diff against the starting dirty-tree baseline for only the intended two-file changes. Verification is offline only; it does not claim native-host validation.
</verification>

<success_criteria>
Unique highest geometric-Y selection, fail-closed top ties and ownership, trustworthy selection diagnostics/audit, all five checker passes, clean whitespace check, preserved source bytes/conventions and unrelated work; no host calls or staging/commits.
</success_criteria>

<output>
Return implementation outcome and verification results to the parent executor workflow; no additional report files or commits are authorized by this task.
</output>
