---
quick_id: 261024-0hr
status: complete
completed: 2026-10-24
baseline: 0cb3acd
commit: 1dc3b9c
verification: offline_pass
native_uat: pending
mode: inline_no_agents_no_commit
---

# Full H566 ActiveX/GetXData migration

Implemented the user's selected scope: remove every production `entget` call, not merely the XDATA reads. A recursive source search of `autolisp/` finds no occurrences. `GetXData` reads H566REG; geometry, text, style, visibility, identity and ownership use the appropriate ActiveX APIs. The shared adapter requests only fields its caller needs; its pairs are never passed to entity `entmod`.

## Changes

- LINE endpoints use StartPoint/EndPoint. Lightweight/heavy polylines use Coordinates/GetBulge with their existing OCS conventions; fitted control vertices are refused as straight geometry. Closed/Type handle curve flags.
- TEXT alignment uses InsertionPoint or TextAlignmentPoint and WCS-to-entity-OCS conversion; MTEXT uses InsertionPoint and complete TextString. Layer, handle, height, style, true color, visibility and exact OwnerID are read as requested.
- Marker reads have no native-reader fallback. A failed API/envelope/metadata read aborts the complete marker scan, including an unreadable out-of-zone duplicate. Successful no-app remains distinct. A new dot failing read-back is deleted and its registration row fails without retiring previous valid markers.
- Liveness allows erased remembered samples; if ENAME conversion fails for a main entity still in the native selection, stop instead of silently omitting that source. The extra selection runs only on conversion failure.
- Output retagging uses Layer/Color setters. Clipping a new straight LW copy uses Coordinates/SetBulge, preserving its identity, other metadata and XDATA. The only remaining `entmod` is the existing layer-table update, fed by `tblsearch`, not partial entity data.
- Post-BOUNDARY enumeration intersects the exact `entnext` tail with a main-entity selection, avoiding undocumented VERTEX/SEQEND COM support and unanchored walks. Missing/dead anchors produce no outputs; counts/retagging concern main output entities only.
- Shared synthetic host/evaluator now model these API reads, output arguments and setters. Performance guards count actual ActiveX/geometry calls rather than vacuously counting the removed API. Registration mutation guards intercept the actual setters.

## Verification

All commands below completed successfully on the final production/test changes:

| Command | Result |
|---|---|
| `uv run --no-sync python -X utf8 scripts/check_h566_activex.py` | PASS |
| `uv run --no-sync python -X utf8 scripts/check_kl_export.py` | PASS |
| `uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py` | PASS |
| `uv run --no-sync python -X utf8 scripts/check_low_line.py` | PASS |
| `git diff --check` | PASS |

The focused check originally failed on the production native-reader reference. Its final coverage includes selective property reads, LINE endpoints, signed bulges/heavy coordinates, fitted/closed polylines, variable width, text alignment/content/OCS, live-source conversion/property failures, liveness, exact owner identity, and copy-only clipping with style/normal/OTHER XDATA preserved. An initial variable-width assertion incorrectly expected `[]` instead of the evaluator's `None` representation of AutoLISP `nil`; correcting that assertion required no width implementation change.

Existing checks retain marker order/XYZ/schema/pairing, global duplicate invalidation, zone AND radius admission, strict Text TK evidence, all label-placement attempts, source OFF/frozen/deleted consumer behavior, source immutability, output ownership/cleanup and bounded mocked Undo behavior. Synthetic operation counts and mocked Undo closure are not native performance or Undo evidence.

Integrity: LSP has one UTF-8 BOM, 8845 CRLF and zero bare LF; unchanged DCL has one BOM, 348 CRLF and zero bare LF. `src/kcs_cli/main.py` SHA256 remains `ac77c591e67351ae5d86c5e333d526b6cf20ed7183d8768626e8fbdd1c4d6689`.

## Boundaries and remaining acceptance

No AutoCAD, DWG, GUI, host COM/MCP, external AI CLI or peer/agent was accessed. No push, reset, checkout or stash. No dependencies added. A one-time ignored `scratch/` migration script was used during implementation; it is non-idempotent and does not represent the final corrected source, so must not be rerun.

GSD plan/execution stayed inline under the existing no-agent boundary. Implementation initially skipped staging/commit and recorded the task as `uncommitted`. After the user explicitly requested `commit all` on 2026-10-24, all seven changed files were committed on v1.4 as `1dc3b9c` (`refactor(autolisp): replace all entget reads with ActiveX`). All four offline checkers were rerun and passed before committing. The GSD fast state entry records this execution commit; no push was performed.

Manual acceptance remains pending: APPLOAD the final LSP on a disposable work copy, verify registration, registered-circle drawing, CPDG/K98/quantity results, styles, clearance, current space, failure cleanup and actual Undo restoration; record native timings. Earlier GetXData-only timing confirmation does not verify this broader migration. All host checkpoints remain manual.
