# Phase 3: Confirmed DWG Geometry - Context

**Gathered:** 2026-08-30
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 3 starts from a Phase 1 immutable run whose DWG source is still hash-valid. Antigravity uses AutoCAD MCP to open that source without QSAVE and export a working DXF beneath the run. The tool inventories cross-sections inside a user-selected CAD region, proposes station identities and line roles, persists a per-project mapping profile, and requires an explicit review of each section's exact source entities and topology.

The phase produces inspectable per-station geometry and areas for existing-design, existing-as-built, design-as-built, and confirmed K-layer regions. Unanswered checkpoints keep the run paused; unclosed, self-intersecting, ambiguous, or explicitly excluded geometry stays on a named exception list and never enters approved results.

This phase does not generate new K95/K98 lift boundaries, hatch or label an output DWG, calculate remaining-versus-prior-lot quantities, fill dossiers, or ingest PDF/images. Those remain in Phases 4, 5, and 7.

</domain>

<decisions>
## Implementation Decisions

### Section discovery
- **D-01:** One discovery operation is bounded by a CAD region selected by the user. Do not inventory the whole drawing or rely only on a requested station range.
- **D-02:** Within that region, the tool proposes an ordered cross-section list from station text and nearby geometry, then requires confirmation before any section is approved. If a section lacks one unique parseable label, the tool may suggest the nearest plausible label, but it must be visibly low-confidence and explicitly confirmed; it is never accepted silently.
- **D-03:** If an entity belongs to two proposed section regions, block both sections until the user adjusts the regions or explicitly assigns the entity. The same source entity must not be counted in both sections.

### Mapping profile and role confirmation
- **D-04:** A per-project layer/color/linetype profile proposes candidate entities only. A profile match never approves an existing, design, as-built, or K-boundary role automatically.
- **D-05:** Review one complete section summary that lists every proposed role, exact source entity IDs, and visual/geometric evidence. One approval confirms that complete summary; changing any selected entity, role, closure, or repair invalidates the approval and requires review again.
- **D-06:** A correction made during section review is a run-local override by default. It changes the reusable profile only when the user explicitly promotes the correction into a new profile version. The run records an immutable snapshot/version of the profile actually used.
- **D-07:** A genuinely absent role may be confirmed as `not applicable` with a reason. Area kinds that depend on that role remain unavailable, but independently complete role pairs in the same section may still be computed.

### Repair outcomes and paused runs
- **D-08:** The tool may propose only minimal local repairs: bridging a small endpoint gap or trimming/extending to one unambiguous intersection. Each proposal shows exact before/after coordinates. It must not reconstruct or reshape a longer boundary.
- **D-09:** The maximum small-gap tolerance is a project-profile value with explicit drawing units. A run may override it before scanning; the exact profile value or override is persisted with the geometry result.
- **D-10:** Rejecting a repair leaves two explicit paths: re-pick replacement entities, or exclude the affected area/section with a named reason. Rejection never triggers an automatic fallback or invented geometry.
- **D-11:** Confirmed valid sections may expose clearly labeled provisional per-section areas while another section has an unanswered checkpoint. The run remains paused, and no final aggregate or CAD/Excel write is allowed until required checkpoints are resolved.

### Area construction and grouping
- **D-12:** When one area kind has multiple disconnected valid regions, return their sum as the section total while retaining every component polygon, stable component ID, and individual full-precision area.
- **D-13:** When confirmed role lines cross, split them at the intersections into simple lobes, present every lobe for confirmation, and sum the approved components. Never use signed netting that allows opposite lobes to cancel.
- **D-14:** If paired role lines do not meet at the left or right end, propose exact tie points or short closure segments and require confirmation. Do not close automatically against the section-region edge or silently connect nearest endpoints.
- **D-15:** Every K-layer region has a user-confirmed K95/K98 class and stable region ID. The tool may suggest bottom-to-top order, but order and class are not authoritative until confirmed; nearby CAD text is preserved as provenance rather than used as the sole identity.
- **D-16:** Only simple, valid polygons produced from confirmed entities, closures, lobes, and approved repairs enter approved areas. Invalid components remain named exceptions; they are never repaired with a silent `make_valid`, dropped as slivers, or included partially.

### Claude's Discretion
- Exact CLI command names, JSON filenames/schema details, and preview rendering, provided the states and approvals above are explicit, persisted, replayable, and inspectable.
- Exact section-proposal scoring, stable ID syntax, and profile file format. Candidate confidence must remain advisory and must never bypass confirmation.
- Numeric geometry epsilon and initial sample-profile tolerance after the sample DWG census, provided units and the effective value are visible and recorded and no positive-area component is silently discarded.
- The smallest AutoCAD MCP orchestration needed to create the working DXF, provided the source DWG is never QSAVE'd and the core never opens DWG directly.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase scope and inherited contracts
- `.planning/ROADMAP.md` § "Phase 3: Confirmed DWG Geometry" — Fixed goal, requirements, success criteria, dependency, and phase boundary.
- `.planning/REQUIREMENTS.md` § `ING-03`, `MAP-01`–`MAP-04`, `GEO-01`, `GEO-02` — DWG-copy ingest, profile and confirmation requirements, checkpoint behavior, area outputs, and invalid-geometry exclusion.
- `.planning/PROJECT.md` § "Constraints" and "Key Decisions" — Source immutability, auditability, one calculation core, Windows/AutoCAD locality, and K95/K98-only scope.
- `.planning/phases/01-immutable-kcs-run/01-CONTEXT.md` — Inherited run directory, source identity/hash guard, canonical station identity, and no-source-copy contracts.
- `.planning/phases/02-golden-aea-quantities/02-CONTEXT.md` — Inherited full-precision `Decimal`, area-series provenance, fail-closed validation, and downstream AEA input expectations.

### Geometry and host guidance
- `.claude/CLAUDE.md` — Authoritative stack and host/core boundary: AutoCAD MCP exports a working DXF; ezdxf parses DXF; Shapely owns 2D geometry; source DWG remains untouched.
- `.planning/research/STACK.md` — AutoCAD MCP/DXF/ezdxf/Shapely integration details and the prohibition on native DWG handling in the core.
- `.planning/research/FEATURES.md` § `TS-03`–`TS-05`, `TS-08`, `TS-09`, `TS-21`, `TS-23`, `CP-03`, `CP-04` — Mapping proposals, per-section role gates, required area kinds, geometry exceptions, and provenance expectations.
- `.planning/research/PITFALLS.md` — Required cautions for units and independent H/V scale, section/station grouping, role ambiguity, bulges and topology, crossing/overlap behavior, and layer/component totals.
- `.planning/research/ARCHITECTURE.md` § "Standard Architecture", "Canonical Intermediate Model", and gate model — Pure core, versioned geometry IR, source handles, provenance, and offline fixture seam. Where older adapter recommendations conflict, `.claude/CLAUDE.md` wins.

### Canonical sample artifacts
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/02 Ban ve hoan cong/BVHC dao dap dot 13.dwg` — Authoritative sample drawing for the layer/color/linetype census, `$INSUNITS` and known-dimension checks, section discovery, and one committed DXF/JSON fixture extraction.
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/02 Ban ve hoan cong/plot.log` — Evidence that plot scales differ and must not be treated as model-space geometry scale.
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/02 Ban ve hoan cong/BVHC dao dap dot 13.csv` — Three-point offset/elevation corroboration only; not a CAD role legend or complete geometry source.

No separate Phase 3 `SPEC.md` or ADR exists.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/kcs_core/run.py`: `verify_sources()` is the mandatory hash guard before opening the recorded DWG, and the existing run directory is the destination for the working DXF and geometry artifacts.
- `src/kcs_core/station.py`: existing station parsing and canonical `Decimal` metre identity should own every confirmed or suggested section label; do not create a CAD-specific station parser.
- `src/kcs_core/result.py`: established UTF-8 JSON writing and `Decimal`-as-string conventions can be extended for geometry, component, exception, and approval records.
- `src/kcs_core/calc.py`: the AEA kernel already consumes per-station area series at full precision. Confirmed Phase 3 areas should feed that one numeric path rather than create a second volume implementation.
- `src/kcs_cli/main.py`: existing `_resolve_run()` and thin `argparse` command handlers are the integration pattern for new geometry commands.

### Established Patterns
- Validate the complete request and report all detectable errors rather than emitting a partial approved artifact.
- Business rules live in `kcs_core`; CLI only parses arguments and reports paths/errors. AutoCAD MCP remains an external host orchestrated by Antigravity, not a nested dependency of the core.
- Generated files live beneath the run tree, quantitative values remain `Decimal` strings in JSON, Vietnamese text remains UTF-8, and every source read starts with `verify_sources()`.
- Tests use small direct pytest cases and committed offline fixtures. Geometry tests must run without AutoCAD after one controlled sample DXF/JSON extraction.
- `pyproject.toml` currently has only openpyxl at runtime; Phase 3 should add only the already-approved ezdxf and exact Shapely dependencies required by the host/core contract.

### Integration Points
- AutoCAD MCP opens the recorded DWG read-only and exports a new working DXF under the run; `kcs_core` begins at that DXF plus recorded source identity.
- Geometry ingest joins the existing run manifest and canonical stations, then writes confirmed per-section geometry/area artifacts that the current AEA path can consume.
- Phase 4 consumes the confirmed K-region IDs, polygons, role picks, and profile snapshot to generate lift boundaries and an approved annotated DWG copy.
- Phase 6 consumes entity IDs, component polygons, repair decisions, exceptions, profile versions, and approval records for the reconstructable audit and shared MCP surface.

</code_context>

<specifics>
## Specific Ideas

- Discovery begins with a user-selected CAD rectangle or region, then presents an ordered proposal list rather than forcing entity-by-entity picking from the start.
- A nearest-station suggestion is useful, but it should look visibly tentative and name the source text/distance evidence that produced it.
- The section approval view should make exact entity handles, role assignments, not-applicable reasons, closure points, repairs, lobes, and K-region IDs inspectable together before one section-level approval.
- Provisional results are useful for checking progress, but must be unmistakably different from a complete approved result and must not unlock writes.
- Suggested K-region ordering may be bottom-to-top; class and stable identity still require user confirmation, with original CAD labels retained as provenance.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 3-Confirmed DWG Geometry*
*Context gathered: 2026-08-30*
