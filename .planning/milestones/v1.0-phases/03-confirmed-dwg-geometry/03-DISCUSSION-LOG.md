# Phase 3: Confirmed DWG Geometry - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-08-30
**Phase:** 3-Confirmed DWG Geometry
**Areas discussed:** Section discovery, Profile + roles, Repair outcomes, Area grouping

The user selected all four proposed gray areas for discussion and chose to write context after four decision questions in each area.

---

## Section discovery

### How should cross-sections first enter the review workflow?

| Option | Description | Selected |
|--------|-------------|----------|
| Propose then confirm (Recommended) | Detect station labels and nearby geometry, present an ordered section list, then require confirmation before any section can be computed. | ✓ |
| User defines windows | The user identifies each station and its drawing window first; the tool only inspects geometry inside those explicit bounds. | |
| Manual entity picking | The user selects all relevant entities for each section from the outset; highest control but most repetitive. | |

**User's choice:** Propose then confirm.
**Notes:** None.

### What should happen when a proposed section has no unique, parseable station label?

| Option | Description | Selected |
|--------|-------------|----------|
| Hold as unresolved (Recommended) | Keep it in the section list, require the user to link it to a recorded station or enter an explicit station, and forbid computation meanwhile. | |
| Suggest nearest label | Attach the nearest plausible label as a low-confidence proposal that still needs explicit confirmation. | ✓ |
| Omit the section | Leave it out of the working set until the user explicitly adds it later. | |

**User's choice:** Suggest nearest label.
**Notes:** The suggestion remains low-confidence and requires explicit confirmation.

### What should bound one discovery operation in a large DWG?

| Option | Description | Selected |
|--------|-------------|----------|
| Selected CAD region (Recommended) | The user selects one drawing region or section band, and discovery proposes every section inside it; avoids unrelated plan/profile geometry. | ✓ |
| Requested station range | Scan the drawing but retain only sections whose proposed labels fall inside the requested chainage range. | |
| Whole drawing | Build one inventory of every detected cross-section in the DWG before the user chooses what to process. | |

**User's choice:** Selected CAD region.
**Notes:** None.

### If one entity falls inside two proposed section regions, how should discovery handle it?

| Option | Description | Selected |
|--------|-------------|----------|
| Block both sections (Recommended) | Mark the shared entity and both proposals unresolved until the user adjusts the regions or assigns the entity explicitly; never count it twice. | ✓ |
| Suggest nearest section | Propose the section whose center or label is nearest, visibly flag the choice, and require confirmation. | |
| Allow shared membership | Let the same source entity belong to both sections when the user confirms each section independently. | |

**User's choice:** Block both sections.
**Notes:** None.

---

## Profile + roles

### What authority should a mapping profile have when it matches layer, color, and linetype?

| Option | Description | Selected |
|--------|-------------|----------|
| Propose candidates only (Recommended) | Use profile rules to highlight likely entities, but no role becomes approved until the user confirms that section. | ✓ |
| Pre-assign then confirm | Assign matching entities to roles automatically, then let the user approve or correct the complete section mapping. | |
| Strict automatic mapping | Treat profile matches as authoritative and ask only about unmatched or conflicting entities. | |

**User's choice:** Propose candidates only.
**Notes:** None.

### How should the user confirm the proposed roles inside one section?

| Option | Description | Selected |
|--------|-------------|----------|
| Approve section summary (Recommended) | Show every role with exact entity IDs and visual evidence, then approve the complete section once; any later edit invalidates that approval. | ✓ |
| Approve each role | Require a separate confirmation for existing, design, as-built, and each K boundary before the section is approved. | |
| Confirm in a grid | Review several sections in one table and confirm each row from the same screen while retaining a separate approval per section. | |

**User's choice:** Approve section summary.
**Notes:** None.

### When the user corrects a profile-proposed role on one section, how should that affect the reusable profile?

| Option | Description | Selected |
|--------|-------------|----------|
| Run override; explicit new version (Recommended) | Keep the correction local to this run unless the user explicitly promotes it into a new profile version; the run records the exact profile snapshot used. | ✓ |
| Update profile immediately | Change the active profile as soon as the correction is confirmed, so later sections use the new rule. | |
| Never update from review | Treat every correction as section-local; profile editing is a separate manual operation outside section review. | |

**User's choice:** Run override; explicit new version.
**Notes:** None.

### How should a genuinely absent role, such as no K boundary at a particular section, be recorded?

| Option | Description | Selected |
|--------|-------------|----------|
| Explicit not-applicable (Recommended) | The user confirms the role is absent with a reason; dependent area kinds remain unavailable, while independently complete area pairs may still be computed. | ✓ |
| Exclude whole section | A section missing any expected role cannot produce any approved area. | |
| Require every role | Keep the section pending until an entity is assigned to every configured role, with no not-applicable state. | |

**User's choice:** Explicit not-applicable.
**Notes:** None.

---

## Repair outcomes

### What kinds of topology repair may the tool propose?

| Option | Description | Selected |
|--------|-------------|----------|
| Minimal local repair (Recommended) | Only bridge a small endpoint gap or trim/extend to one unambiguous intersection, showing exact before/after coordinates; never reshape a whole line. | ✓ |
| Broader boundary rebuild | Allow the tool to reconstruct a longer missing or conflicting boundary when surrounding geometry suggests the intended shape. | |
| No generated repairs | Detect and explain defects, but require the user to re-pick or edit geometry manually. | |

**User's choice:** Minimal local repair.
**Notes:** None.

### How should the maximum small-gap tolerance be chosen?

| Option | Description | Selected |
|--------|-------------|----------|
| Profile default + run override (Recommended) | Store a project-specific tolerance with drawing units, allow an explicit override before scanning, and record the exact value used. | ✓ |
| Infer from drawing | Estimate a tolerance from section scale and typical segment spacing, then ask the user to confirm it. | |
| Set each location | Do not use one threshold; ask the user for an allowed distance whenever a gap is found. | |

**User's choice:** Profile default + run override.
**Notes:** None.

### After the user rejects a proposed repair, what choices should remain?

| Option | Description | Selected |
|--------|-------------|----------|
| Re-pick or exclude (Recommended) | Let the user select replacement entities or explicitly exclude the affected area/section with a named reason; rejection alone never invents a fallback. | ✓ |
| Exclude automatically | Immediately place the affected section on the exception list when a repair is rejected. | |
| Keep pending only | Leave the checkpoint unresolved until the user accepts a repair; do not offer an explicit exclusion outcome. | |

**User's choice:** Re-pick or exclude.
**Notes:** None.

### While one section still has an unanswered repair checkpoint, what may the user see from already valid sections?

| Option | Description | Selected |
|--------|-------------|----------|
| Provisional partial results (Recommended) | Show clearly labeled per-section areas for confirmed valid sections, but keep the run paused and forbid any final aggregate or CAD/Excel write. | ✓ |
| No calculations yet | Do not compute or show any areas until every selected section has resolved all checkpoints. | |
| Finalize valid subset | Allow confirmed sections to become a complete result set while unresolved sections remain excluded from that result. | |

**User's choice:** Provisional partial results.
**Notes:** None.

---

## Area grouping

### When one confirmed area type consists of multiple disconnected valid regions, how should its section result be represented?

| Option | Description | Selected |
|--------|-------------|----------|
| Sum and retain components (Recommended) | Return one section total while preserving every component's polygon, stable ID, and individual area for review and audit. | ✓ |
| Require one region | Treat multiple components as ambiguous and block that area type until the user reduces it to one polygon. | |
| Largest region only | Use the largest component as the result and list smaller components as ignored exceptions. | |

**User's choice:** Sum and retain components.
**Notes:** None.

### If two confirmed role lines cross and create several simple lobes, what should happen?

| Option | Description | Selected |
|--------|-------------|----------|
| Split and confirm lobes (Recommended) | Polygonize at the crossings, show every valid lobe separately, and require confirmation before summing; never cancel opposite lobes through signed netting. | ✓ |
| Exclude area type | Treat any crossing between the two role lines as invalid and place that area type on the exception list. | |
| Use signed net area | Assign orientation signs and return one net value, allowing lobes on opposite sides to cancel. | |

**User's choice:** Split and confirm lobes.
**Notes:** None.

### When the two role lines do not meet at their left or right ends, how should the area be closed?

| Option | Description | Selected |
|--------|-------------|----------|
| Confirm tie points (Recommended) | Propose exact left/right tie points or short closure segments and require the user to confirm them as part of that area's topology. | ✓ |
| Connect nearest endpoints | Automatically join the closest endpoints after role confirmation, provided the distance is within the configured gap tolerance. | |
| Use section-region edges | Close the polygon against the selected CAD region's left and right boundaries. | |

**User's choice:** Confirm tie points.
**Notes:** None.

### How should multiple K-layer regions at one station be identified in results?

| Option | Description | Selected |
|--------|-------------|----------|
| Confirmed class + stable ID (Recommended) | The tool may suggest bottom-to-top order, but the user confirms each region's K95/K98 class and stable ID; preserve any source label only as provenance. | ✓ |
| Use source labels | Use nearby CAD text exactly as each region's identity, requiring unique labels in the drawing. | |
| Infer order automatically | Name regions from vertical order and mapped boundary roles without a separate per-region identity confirmation. | |

**User's choice:** Confirmed class + stable ID.
**Notes:** None.

---

## Claude's Discretion

The user did not delegate any additional product-behavior choice. CONTEXT.md leaves only technical naming, storage, scoring, rendering, epsilon, and orchestration details to planning, bounded by the decisions above.

## Deferred Ideas

None — discussion stayed within Phase 3 scope.
