# Phase 1: Immutable KCS Run - Context

**Gathered:** 2026-08-27
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 1 creates a new local KCS run from an explicit list of source files without modifying or copying those sources. It records stable source identity and hashes, establishes the run directory and lifecycle, and parses station identity while preserving original Vietnamese text.

This phase does not inspect CAD geometry or workbook contents, calculate areas or volumes, create working DXF/XLSM copies, or export dossiers. Those capabilities remain in later roadmap phases.

</domain>

<decisions>
## Implementation Decisions

### Run directory and identity
- **D-01:** Create runs beneath `./runs/` in the current working directory. The current working directory—not the source file's parent—is the run root context.
- **D-02:** Name each run directory with a timestamp followed by a human-readable label, for example `20260827-143512-dot13-km30-32`.
- **D-03:** Derive the default label from the current working directory name, with an explicit label override available when needed.
- **D-04:** Every `start` operation creates a new run. It must never reuse, resume, or write into a prior run, even when the source set is identical.

### Source declaration and validation
- **D-05:** Users explicitly list every source file included in a run. Do not recursively scan the current folder or require a separate manifest input format.
- **D-06:** Infer the broad file type from its extension (`DWG`, `XLSM`, `PDF`, `XLSX`, or `CSV`). A business role such as `drawing` or `k98_template` is optional at run creation.
- **D-07:** Validate the entire source list before finalizing a run. If any requested file is missing, unreadable, or unsupported, report every detected problem and do not create a completed run.
- **D-08:** Deduplicate repeated references to the same resolved path. Preserve distinct paths as distinct source records even when their SHA-256 hashes match.

### Station identity
- **D-09:** User-facing results show both the exact original station string and its normalized value in metres.
- **D-10:** Never guess an ambiguous station string such as `30.087`. Pause for explicit user confirmation, record the selected interpretation, and do not complete the affected operation until resolved.
- **D-11:** A named peg such as `30-NC27` or `30-31` must be supplied with an explicit numeric station value; never infer its location from the label or neighboring stations.
- **D-12:** Different spellings that normalize to the same metre value share one canonical station identity. Preserve every original spelling together with its source and row/location provenance.

### Source changes after run creation
- **D-13:** Recompute and compare source hashes before every later step that reads a source.
- **D-14:** If content at the recorded path has a different hash, lock the old run against further processing and require a new run. Never re-baseline the source identity inside the old run.
- **D-15:** A renamed or moved source also requires a new run, even when its content hash is unchanged. The original path is part of source identity; Phase 1 has no relink or automatic hash-search behavior.
- **D-16:** Do not archive full source copies inside the run. Store source path, size, and SHA-256; later phases create only the working copies they specifically require.

### Claude's Discretion
- Exact CLI option names and JSON filenames/schema, provided they implement the decisions above.
- Timestamp timezone notation, slug sanitization, and the smallest collision suffix needed to guarantee that every start creates a unique directory.
- Internal hashing chunk size, temporary-directory mechanics, and error-message formatting.
- Representation of a pending ambiguous-station confirmation, provided it is explicit, persisted, replayable, and never silently resolved.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase scope and requirements
- `.planning/ROADMAP.md` § "Phase 1: Immutable KCS Run" — Fixed phase boundary, goal, and success criteria.
- `.planning/REQUIREMENTS.md` § `ING-01`, `ING-02`, `ING-06` — Source immutability, accepted station forms, and Vietnamese text preservation.
- `.planning/PROJECT.md` § "Constraints" and "Key Decisions" — Project-wide source safety, auditability, Windows locality, and one-core constraints.

### Authoritative implementation constraints
- `.claude/CLAUDE.md` — Current approved technology stack and host/core boundaries; overrides older research recommendations where they conflict.
- `.planning/research/STACK.md` — Python/Windows/UTF-8 foundations and standard-library facilities relevant to run creation and hashing.

### Sample-derived failure modes
- `.planning/research/PITFALLS.md` § "Station parsing", "Locale, Unicode paths", and "DWG mutations" — Concrete source-overwrite, station-ambiguity, path, and Unicode traps observed in the sample package.

No separate Phase 1 `SPEC.md` or ADR exists.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- No application source, `pyproject.toml`, or tests exist yet; Phase 1 is the first implementation slice.
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/` supplies real Windows paths, Vietnamese labels, mixed station spellings, and all supported source extensions for fixtures and acceptance checks.
- Existing planning research already records sample-derived parser and source-safety edge cases; reuse those facts rather than inventing new station grammar.

### Established Patterns
- Project instructions lock Python 3.12, `uv`, a `src/` layout, stdlib filesystem/hash primitives, UTF-8 Windows handling, and a shared core used by later CLI/MCP drivers.
- Sources are read-only legal/approved artifacts. New working or output files must live under the run tree and never beside or over the recorded source path.
- Use the minimum module structure needed for this phase; there is no existing abstraction layer to preserve and no need for adapters, interfaces, or a database yet.

### Integration Points
- The run manifest and station identity produced here become inputs to Phase 2 tabular quantity processing and every later audit record.
- Later DWG and XLSM adapters must request working copies under the run directory and must call the same source-hash guard before reading recorded sources.
- CLI entry points should remain thin so the same Phase 1 functions can be wrapped by the MCP driver in Phase 6 without creating a second behavior path.

</code_context>

<specifics>
## Specific Ideas

- Target folder shape: `./runs/20260827-143512-<current-folder-label>/`.
- Show station identity in an inspectable pair such as original `Km30087` plus normalized `30087 m`.
- Ambiguous `30.087` must present interpretations for confirmation rather than being treated automatically as either metres or `Km30+087`.
- Named peg example: preserve `30-NC27` while requiring its explicit numeric value such as `30763.93`.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 1-Immutable KCS Run*
*Context gathered: 2026-08-27*
