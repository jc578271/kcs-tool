# Phase 6: Audit Pack and One Core - Context

**Gathered:** 2026-09-05
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 6 starts from the completed DWG → quantity → lift → dossier run tree delivered by Phases 1–5. It adds a reconstructable audit view over those persisted facts, a fail-closed self-test against both approved K95/K98 golden cases, and one shared operation path exposed through CLI and MCP for Antigravity.

The phase ends when every accepted m³ can be replayed from a self-contained audit snapshot, every official DWG commit or XLSM/PDF promotion is blocked by a fresh passing golden gate plus the existing approval gates, and equivalent CLI/MCP calls produce the same canonical business payload. Diagnostic drafts may still be produced while a run is paused, but they remain visibly non-final.

This phase does not add PDF/image ingest, Civil 3D objects, new earthwork categories, payment workbooks, batch processing, a web service, or a second calculation/geometry kernel. AutoCAD and Excel remain native hosts; Antigravity orchestrates them rather than the KCS MCP server nesting other MCP servers.

</domain>

<decisions>
## Implementation Decisions

### Self-contained audit
- **D-01:** The accepted audit artifact is one self-contained `audit.json`, not a manifest that requires the original run directory and not a copied evidence folder. It embeds the snapshots needed to reconstruct the result while source binaries remain represented by identity, path, size, and SHA-256 rather than copied into JSON. — **Reversibility:** costly — once audit files and tests consume this container, changing to a multi-file contract requires schema migration or compatibility readers.
- **D-02:** Include only the effective geometry chain that contributed to results: selected source entity IDs and ordered coordinates, confirmed role assignments, accepted repairs/closures/lobes, resulting component polygons, exclusions, and full-precision areas. Do not embed unused entities from the whole discovered CAD region.
- **D-03:** Permit a clearly non-final `audit-DRAFT.json` while checkpoints remain unresolved. Create an immutable accepted `audit.json` only after source, section/lift/dossier approvals and golden verification all pass; never silently overwrite an accepted audit.
- **D-04:** Store a step trace for every reported quantity. Each AEA interval/series records `L`, `A1`, `A2`, full-precision `V`, the formula, profile/rounding policy, and displayed value. Lift and workbook projections retain their applicable station/lift/component/sheet/cell identities so the first divergent step is visible without recomputing from totals alone.

### Golden fail-closed gate
- **D-05:** Run both committed golden cases—K95 `Km30+620–Km30+800` and K98 `Km30+087–Km30+220`—before every official DWG commit and every accepted XLSM/PDF promotion, regardless of the current run's K class. Also expose an explicit verification operation so the user can run the gate early. Draft/staging outputs do not become official merely because they can be generated before this gate.
- **D-06:** On mismatch, persist a complete `golden_report.json`. CLI output shows the first mismatch, total mismatch count, and report path; MCP returns the same status plus the structured mismatch collection. Do not require repeated runs to discover one mismatch at a time and do not flood normal CLI output with the full report.
- **D-07:** Each mismatch uses a typed domain locator. AEA mismatches identify series and `from`/`to` stations; lift mismatches identify station/section, lift index, side, and component where applicable; workbook mismatches identify sheet and cell. When a value spans multiple layers, retain every applicable locator rather than forcing all failures into an Excel-cell coordinate.
- **D-08:** A golden failure blocks the run recoverably and is persisted in the audit trail, but it must not reuse the permanent source-tamper lock. Official writes remain refused until a fresh verification against the current core/configuration and fixture identities passes; that later pass may reopen the same run and supersedes, but does not erase, the failed verification history.

### Shared CLI/MCP surface
- **D-09:** Expose one typed MCP tool per business operation, covering the existing start/check/ingest/volume/discover/confirm/repair/areas/remaining/lift/dossier capabilities plus verify and audit. Do not use one generic `operation + payload` dispatcher and do not collapse checkpoints into opaque multi-step workflow tools. Exact tool names may follow the corresponding CLI vocabulary. — **Reversibility:** costly — Antigravity tool definitions become a consumed external contract, so regrouping or renaming them later requires client migration.
- **D-10:** Every MCP operation returns a consistent structured envelope with `status`, `data`, `artifacts`, `checkpoints`, and `errors`. CLI commands call the same shared operation functions and render that result as concise stdout/stderr plus exit codes; MCP must not call or parse CLI text. — **Reversibility:** costly — Antigravity and parity tests will consume the envelope fields as a stable response contract.
- **D-11:** Proposal/preview and approval remain separate operations. A proposal tool returns the human-readable summary, canonical payload, and payload hash; only a later explicit `approve_*` operation may append an approval token. No MCP tool may generate and approve a checkpoint in the same call, and MCP must support the complete approval flow rather than forcing the user to switch to CLI.
- **D-12:** Same-core parity means canonical business payload equality, not totals-only equality and not transport byte equality. For identical inputs, core-direct, CLI, and MCP paths must yield the same Decimal strings, station/interval rows, geometry/lift components, content hashes, and persisted artifact contents after excluding only declared environment/transport metadata such as invocation driver, timestamps, and path presentation.

### Approval provenance
- **D-13:** Embed the full append-only approval/rejection history and also derive the currently effective decision for every gate. The audit must let a reader see both what happened and which token licenses the present result; it may not retain only the latest valid token or leave the user to interpret an unannotated raw ledger.
- **D-14:** An official approval requires an explicitly entered reviewer identity. Persist the timezone-aware timestamp, invocation driver (`cli` or `mcp`), tool/core version, gate, and action alongside that reviewer. Do not infer the reviewer from the Windows account and do not accept the existing generic default `human` as sufficient provenance for a new official decision.
- **D-15:** Classify every decision as `effective`, `superseded`, `rejected`, or `stale` and state the reason. For stale/superseded entries, retain the approved hash and the current/replacing hash or decision identity that caused invalidation; a bare `valid: false` is insufficient.
- **D-16:** Persist the compact summary shown to the user, the canonical payload they approved, and its hash at decision time. Do not keep only a hash that depends on reconstructing later state, and do not store the full Antigravity/chat transcript in the audit.

### Claude's Discretion
- Exact audit schema keys, deterministic ordering, schema-version number, canonicalization helper names, and draft filename collision strategy, provided `audit.json` remains self-contained, inspectable, stable, and never overwrites an accepted artifact.
- Exact persisted representation of the recoverable golden-block state and current core/config fingerprint, provided a stale passing verification cannot license a changed implementation or fixture.
- Exact MCP module/server entry point and individual tool names, provided there is a discoverable typed tool per business operation and the response envelope above stays consistent.
- Exact concise CLI wording and Antigravity display formatting for audit/golden/checkpoint summaries.
- How legacy approval records that lack new provenance fields are represented; missing facts must be labeled unknown/legacy rather than invented.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase scope and inherited contracts
- `.planning/ROADMAP.md` § "Phase 6: Audit Pack and One Core" — Fixed goal, dependencies, requirements, and four success criteria.
- `.planning/REQUIREMENTS.md` § `AUD-01`, `AUD-02`, `RUN-01` — Required audit content, golden failure diagnostics, and shared CLI/MCP/Antigravity core.
- `.planning/PROJECT.md` § "Constraints" and "Key Decisions" — Source immutability, full auditability, approved rounding, one calculation core, and host boundaries.
- `.planning/phases/02-golden-aea-quantities/02-CONTEXT.md` — Inherited Decimal/AEA/interpolation/rounding rules and exact displayed-golden authority.
- `.planning/phases/03-confirmed-dwg-geometry/03-CONTEXT.md` — Inherited entity/component provenance, repairs, exclusions, section summaries, and content-bound approvals.
- `.planning/phases/04-remaining-quantities-and-lift-cut/04-CONTEXT.md` — Inherited remaining-quantity traces, lift components, preview hashes, section approvals, and final DWG range gate.
- `.planning/phases/05-kcs-dossier-export/05-CONTEXT.md` — Inherited core-versus-Excel authority, cell-diff behavior, print/PDF approvals, output hashes, and accepted-pair promotion.
- `.claude/CLAUDE.md` — Authoritative shared-core/host split and MCP constraints: Python core, SDK FastMCP 1.x, AutoCAD/Excel externally orchestrated, no nested MCP and no second calculation path.

### Golden authorities
- `tests/golden/k95_km30620_km30800.json` — Approved K95 interval/display fixture for the required Phase 6 self-test.
- `tests/golden/k98_km30087_km30220.json` — Approved K98 interval/display fixture for the required Phase 6 self-test.
- `tests/test_golden.py` — Current executable contract for `GoldenProfile`, exact string comparison, and mismatch diagnostics.
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/01 Ho so KCS/02 Dap nen K95/04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm` — Accepted sample workbook behind the K95 displayed authority and cell identities.
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/01 Ho so KCS/03 Dap K98/04-1_1 KCS dap K98 Km30087-Km30220 dot 13.xlsm` — Accepted sample workbook behind the K98 displayed authority and cell identities.

No separate Phase 6 `SPEC.md` or ADR exists. The roadmap/requirements, decisions above, inherited contexts, and committed golden fixtures are the authority.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/kcs_core/run.py`: `run.json`, `sha256_file()`, and `verify_sources()` already provide source identity and the permanent source-tamper gate. Golden blocking must remain a separate recoverable state.
- `src/kcs_core/result.py`: central Decimal-as-string/UTF-8 serialization and the existing run-local JSON artifacts provide most audit inputs; aggregation should reuse these canonical shapes instead of reparsing source files.
- `src/kcs_core/golden.py`: `GoldenProfile`, `GoldenMismatch`, and `compare_to_fixture()` hold the one rounding policy and current first-mismatch comparison path; Phase 6 needs a collection/report layer without introducing new arithmetic.
- `src/kcs_core/profile.py`: `summary_hash()` and `token_valid()` are the established canonical-content binding mechanism for approvals and can underpin audit/golden identities.
- `src/kcs_core/area.py` and `src/kcs_core/lift.py`: approved/excluded components, write gates, preview identities, and range tokens already expose the geometry/lift evidence the audit must retain.
- `src/kcs_core/dossier.py`: `checking_blocked()`, `assert_dossier_writable()`, atomic JSON sidecars, full cell-diff reporting, manifest/PDF approvals, and promoted output hashes are direct patterns and audit inputs.
- `src/kcs_cli/main.py`: the current CLI covers the complete Phase 1–5 surface and already states that Phase 6 will add MCP; there is currently no `src/kcs_mcp/` implementation.

### Established Patterns
- Business arithmetic stays in `kcs_core`; adapters parse/validate transport data and render the same domain result.
- Every source read is hash-guarded, every quantitative Decimal is serialized as a string, and missing/unapproved data never becomes an accepted zero.
- Approval ledgers are append-only and content-hash-bound; later changed content invalidates prior consent rather than silently carrying it forward.
- Diagnostic artifacts may exist before acceptance, but official DWG/XLSM/PDF writes are separately gated and never overwrite sources or prior accepted outputs.
- Existing CLI handlers contain some operation orchestration in addition to argument parsing. The shared CLI/MCP path should move only that reusable orchestration into minimal core/application functions rather than duplicating it in a second adapter.

### Integration Points
- Audit generation reads the persisted `run.json`, tabular/volume/area/remaining/lift/preview/commit/dossier artifacts and all approval ledgers; it must not reopen DWG/XLSM or recompute through a parallel path.
- One shared official-write guard should combine the existing source/checkpoint gates with the fresh golden-verification gate, then be called by both DWG commit creation and accepted dossier promotion.
- CLI and the new stdio MCP server call the same operation functions. Antigravity consumes MCP envelopes and continues to call AutoCAD/Excel host integrations externally where native application work is required.
- Parity tests should invoke core-direct, CLI, and MCP paths over the same fixture run, normalize only declared transport metadata, and compare the complete canonical payload/artifact contents.
- Final `audit.json` must include hashes/identities of promoted DWG/XLSM/PDF outputs and the exact approval/golden states that licensed them; draft audit exposes unresolved checkpoints instead of pretending completion.

</code_context>

<specifics>
## Specific Ideas

- Visible artifacts discussed by name are `audit-DRAFT.json`, immutable `audit.json`, and complete `golden_report.json`.
- The preferred golden failure experience is: concise first failure plus count in CLI, structured full collection in MCP/JSON, with domain locators rather than one free-form location string.
- The MCP envelope is explicitly `status`, `data`, `artifacts`, `checkpoints`, and `errors`.
- Approval records retain the user-facing summary and canonical payload/hash, but deliberately exclude full chat transcripts and automatically harvested Windows usernames.
- Both K95 and K98 golden fixtures gate every official commit, even when the current run produces only one K class.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 6-Audit Pack and One Core*
*Context gathered: 2026-09-05*
