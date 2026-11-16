"""KCS MCP server (RUN-01, D-09, D-10): typed FastMCP tools over kcs_core.ops.

One @mcp.tool per INTEGRATE capability in COVERAGE.md — no generic operation
dispatcher (D-09), no nested AutoCAD/Excel MCP (T-06-12). Every tool wraps one
kcs_core.ops.op_* and returns json.dumps(envelope, ensure_ascii=False) so
Decimal strings survive (GP-5); all logging goes to stderr because stdout is
the JSON-RPC session (T-06-05). Proposal tools return the D-11 triple already
on their op envelope; official approval tools require an explicit reviewer and
pass driver="mcp" (D-14)."""

import json
import logging
import sys
from datetime import datetime

from mcp.server.fastmcp import Context, FastMCP
from pydantic import BaseModel

from kcs_core import ops
from kcs_core.profile import summary_hash

mcp = FastMCP("kcs")


class Probe(BaseModel):
    """Elicitation schema for host_probe (D-02): one primitive ack field, the
    minimal form an agent client could auto-answer and a human would see."""

    ack: bool


def _dumps(envelope: dict) -> str:
    return json.dumps(envelope, ensure_ascii=False)


# ---------------------------------------------------------------------------
# run lifecycle
# ---------------------------------------------------------------------------


@mcp.tool()
def start(
    sources: list[str],
    label: str | None = None,
    stations: list[str] | None = None,
    resolve_station: dict[str, str] | None = None,
    role: str | None = None,
    root: str | None = None,
) -> str:
    """Start a new immutable run; returns the standard envelope."""
    return _dumps(
        ops.op_start(
            sources,
            label=label,
            stations=stations,
            resolve_station=resolve_station,
            role=role,
            root=root,
        )
    )


@mcp.tool()
def check(run: str) -> str:
    """Verify recorded sources are unchanged (paused on the tamper lock)."""
    return _dumps(ops.op_check(run))


@mcp.tool()
def ingest(
    run: str,
    source: str,
    station_col: str,
    sheet: str | None = None,
    area_pairs: list[str] | None = None,
) -> str:
    """Ingest a tidy tabular source (area_pairs items are ALIAS=COL strings)."""
    return _dumps(
        ops.op_ingest(run, source, sheet=sheet, station_col=station_col, area_pairs=area_pairs)
    )


@mcp.tool()
def volume(run: str, start: str, end: str, series: list[str] | None = None) -> str:
    """Compute AEA volumes for a chainage range and persist volume.json."""
    return _dumps(ops.op_volume(run, start, end, series=series))


# ---------------------------------------------------------------------------
# CAD sections
# ---------------------------------------------------------------------------


@mcp.tool()
def discover(run: str, dxf: str, region: str, assign: str | None = None) -> str:
    """Propose sections in a CAD region ("xmin,ymin,xmax,ymax"); assign is the
    run-relative role-assignment JSON when given."""
    return _dumps(ops.op_discover(run, dxf, region, assign=assign))


@mcp.tool()
def confirm(run: str, summary_path: str) -> str:
    """Confirm one complete section summary JSON (the human checkpoint)."""
    return _dumps(ops.op_confirm(run, summary_path))


@mcp.tool()
def repair_propose(run: str, section: str | None = None) -> str:
    """Persist repair proposals for one section (D-11 proposal; returns the
    summary/canonical_payload/payload_hash triple)."""
    return _dumps(ops.op_repair_propose(run, section))


@mcp.tool()
def repair_accept(run: str, proposal_id: str | None = None) -> str:
    """Apply one persisted repair proposal."""
    return _dumps(ops.op_repair_accept(run, proposal_id))


@mcp.tool()
def repair_reject(
    run: str, proposal_id: str | None = None, path: str = "exclude", reason: str | None = None
) -> str:
    """Reject one persisted repair proposal (path: exclude|repick)."""
    return _dumps(ops.op_repair_reject(run, proposal_id, path=path, reason=reason))


@mcp.tool()
def areas(run: str, section: str | None = None) -> str:
    """Compute per-section per-kind areas (all confirmed sections by default)."""
    return _dumps(ops.op_areas(run, section))


# ---------------------------------------------------------------------------
# quantities
# ---------------------------------------------------------------------------


@mcp.tool()
def remaining(
    run: str,
    map_path: str,
    k_region: list[str],
    k_areas: str | None = None,
    start: str | None = None,
    end: str | None = None,
    finalize: bool = False,
) -> str:
    """Reconstruct nền-only remaining quantities over approved k_region ids."""
    return _dumps(
        ops.op_remaining(
            run,
            map_path,
            k_region,
            k_areas=k_areas,
            start=start,
            end=end,
            finalize=finalize,
        )
    )


# ---------------------------------------------------------------------------
# lift (D-11: preview / approve / commit are separate tools)
# ---------------------------------------------------------------------------


@mcp.tool()
def lift_preview(
    run: str,
    section_id: str | None = None,
    envelope_json: str | None = None,
    upper_ref: str | None = None,
    centerline: str | None = None,
    override: str | None = None,
    reference_confirmed: bool = False,
    centerline_confirmed: bool = False,
) -> str:
    """Write one section's lift preview (D-11 proposal; returns the
    summary/canonical_payload/payload_hash triple)."""
    return _dumps(
        ops.op_lift_preview(
            run,
            section_id,
            envelope_json=envelope_json,
            upper_ref=upper_ref,
            centerline=centerline,
            override=override,
            reference_confirmed=reference_confirmed,
            centerline_confirmed=centerline_confirmed,
        )
    )


@mcp.tool()
def lift_approve_section(run: str, reviewer: str, section_id: str | None = None) -> str:
    """Approve one section's persisted lift preview (official; explicit
    reviewer required, driver=mcp, D-14)."""
    return _dumps(ops.op_lift_approve_section(run, section_id, reviewer, driver="mcp"))


@mcp.tool()
def lift_approve_range(
    run: str, reviewer: str, range_id: str | None = None, section_ids: list[str] | None = None
) -> str:
    """Approve the whole lift range gate (official; explicit reviewer required,
    driver=mcp, D-14)."""
    return _dumps(
        ops.op_lift_approve_range(
            run, range_id, section_ids=section_ids, reviewer=reviewer, driver="mcp"
        )
    )


@mcp.tool()
def lift_commit(
    run: str,
    range_id: str | None = None,
    section_ids: list[str] | None = None,
    output: str | None = None,
) -> str:
    """Write commit.json after all gates pass (official; driver=mcp). Core
    never draws the DWG (D-16) — the host draws on a save-copy."""
    return _dumps(ops.op_lift_commit(run, section_ids, range_id, output=output, driver="mcp"))


# ---------------------------------------------------------------------------
# dossier (D-11: staging vs approval are separate tools)
# ---------------------------------------------------------------------------


@mcp.tool()
def dossier_checking(run: str, draft: bool | None = None) -> str:
    """Write the per-station checking workbook (DRAFT-marked when draft)."""
    return _dumps(ops.op_dossier_checking(run, draft=draft))


@mcp.tool()
def dossier_select(
    run: str,
    start: str | None = None,
    end: str | None = None,
    k_class: str | None = None,
    templates_root: str | None = None,
    template: str | None = None,
) -> str:
    """Fingerprint-gated K95/K98 template selection."""
    return _dumps(
        ops.op_dossier_select(
            run, start, end, k_class, templates_root=templates_root, template=template
        )
    )


@mcp.tool()
def dossier_fill(
    run: str,
    range_id: str | None = None,
    k_class: str | None = None,
    start: str | None = None,
    end: str | None = None,
    templates_root: str | None = None,
    template: str | None = None,
) -> str:
    """Clone+fill the matching template into dossier/staging (staging only)."""
    return _dumps(
        ops.op_dossier_fill(
            run,
            range_id,
            k_class,
            start,
            end,
            templates_root=templates_root,
            template=template,
        )
    )


@mcp.tool()
def dossier_manifest(run: str, template: str | None = None, staged: str | None = None) -> str:
    """Build the ordered print manifest (D-11 proposal; returns the
    summary/canonical_payload/payload_hash triple)."""
    return _dumps(ops.op_dossier_manifest(run, template=template, staged=staged))


@mcp.tool()
def dossier_approve_manifest(run: str, reviewer: str) -> str:
    """Approve the current print_manifest.json content-bound (official;
    explicit reviewer required, driver=mcp, D-14)."""
    return _dumps(ops.op_dossier_approve_manifest(run, reviewer, driver="mcp"))


@mcp.tool()
def dossier_pdf(run: str, range_id: str | None = None, staged: str | None = None) -> str:
    """Export the staged combined print-set PDF (staging; gated on approvals)."""
    return _dumps(ops.op_dossier_pdf(run, range_id, staged=staged))


@mcp.tool()
def dossier_approve_pdf(
    run: str,
    reviewer: str,
    range_id: str | None = None,
    start: str | None = None,
    end: str | None = None,
    template: str | None = None,
    staged: str | None = None,
    pdf_path: str | None = None,
) -> str:
    """Approve the staged PDF then promote the XLSM/PDF pair (official;
    explicit reviewer required, driver=mcp, D-14)."""
    return _dumps(
        ops.op_dossier_approve_pdf(
            run,
            range_id,
            start,
            end,
            template,
            staged=staged,
            pdf_path=pdf_path,
            reviewer=reviewer,
            driver="mcp",
        )
    )


# ---------------------------------------------------------------------------
# golden gate + audit
# ---------------------------------------------------------------------------


@mcp.tool()
def verify_golden(run: str) -> str:
    """Verify a run's tabular data against both committed golden fixtures
    (K95 + K98); returns the standard envelope, status blocked on mismatch."""
    return _dumps(ops.op_verify_golden(run))


@mcp.tool()
def audit_export(run: str) -> str:
    """Build the audit pack from persisted run artifacts (draft while any gate
    is unresolved); returns the standard envelope."""
    return _dumps(ops.op_audit_export(run))


# ---------------------------------------------------------------------------
# PDF/image ingest (ING-05; D-01..D-14)
# ---------------------------------------------------------------------------


@mcp.tool()
def pdf_pages(run: str, source: str) -> str:
    """List PDF/image pages with sizes, word counts and thumbnails; no vector
    extraction at this step (D-01)."""
    return _dumps(ops.op_pdf_pages(run, source))


@mcp.tool()
def pdf_regions(run: str, source: str, page: int, rect: str) -> str:
    """Mark a region rectangle on one page ("xmin,ymin,xmax,ymax" in page
    space); the source is never saved (D-02)."""
    return _dumps(ops.op_pdf_regions(run, source, page, rect))


@mcp.tool()
def pdf_calibration_propose(
    run: str,
    source: str,
    page: int,
    section: str,
    rect: str,
    anchors: str,
    external: str | None = None,
    locator: str | None = None,
    kind: str | None = None,
    station: str | None = None,
) -> str:
    """Derive the section-local calibration proposal (anchors JSON with h,
    real_distance, v, real_delta, tim, datum, datum_elev); D-11 triple on data
    (D-14 step 1 proposal). external/locator/kind attach the D-08 evidence from
    a recorded run source; the marked anchors stay mandatory. station is the
    optional explicit station original (a D-03 user correction over the
    strictly-inside proposal; a title-block range is never the identity)."""
    return _dumps(
        ops.op_pdf_calibration_propose(
            run,
            source,
            page,
            section,
            rect,
            anchors,
            external=external,
            locator=locator,
            kind=kind,
            station=station,
        )
    )


@mcp.tool()
def pdf_calibration_approve(run: str, reviewer: str, section: str) -> str:
    """Approve the persisted calibration proposal (official; explicit reviewer
    required, driver=mcp, D-14)."""
    return _dumps(ops.op_pdf_calibration_approve(run, section, reviewer, driver="mcp"))


@mcp.tool()
def pdf_paths(run: str, source: str, page: int, rect: str) -> str:
    """Candidate vector paths clipped to a region; stroke style is evidence,
    never a role (D-09)."""
    return _dumps(ops.op_pdf_paths(run, source, page, rect))


@mcp.tool()
def pdf_raster_draft(run: str, section: str, drafts: str, proposer: str) -> str:
    """Register Antigravity raster point drafts (drafts JSON: list of
    {line_id, points, confidence}) as UNTRUSTED proposals; a host proposal
    never authorizes compute (D-10)."""
    return _dumps(ops.op_pdf_raster_draft(run, section, drafts, proposer))


@mcp.tool()
def pdf_geometry_propose(
    run: str,
    source: str,
    page: int,
    rect: str,
    picks: str,
    section: str | None = None,
    station: str | None = None,
    edit: str | None = None,
    lobes: str | None = None,
) -> str:
    """Normalize picked paths into a summary proposal (picks JSON: list of
    {path_id, role, confidence}); D-11 triple on data (D-14 step 2 proposal).
    edit is the optional D-11 line-point payload {role, add, delete, change}
    on section — it requires a fresh geometry approval and writes no token.
    lobes is the optional comma-separated confirmed lobe ids from the
    proposal's lobe_candidates (D-13, G-07-2)."""
    return _dumps(
        ops.op_pdf_geometry_propose(
            run,
            source,
            page,
            rect,
            picks,
            section=section,
            station=station,
            edit=edit,
            lobes=lobes,
        )
    )


@mcp.tool()
def pdf_geometry_approve(run: str, reviewer: str, section: str, lobes: str | None = None) -> str:
    """Approve the geometry proposal and set units_confirmed (official;
    explicit reviewer required, driver=mcp, D-14). lobes is the optional
    comma-separated confirmed lobe ids, validated then written before the
    geometry token hashes the summary (D-13, D-14, G-07-2)."""
    return _dumps(
        ops.op_pdf_geometry_approve(run, section, reviewer, driver="mcp", lobes=lobes)
    )


@mcp.tool()
def pdf_volume(run: str, start: str, end: str, series: list[str] | None = None) -> str:
    """AEA volume over confirmed PDF sections via the unchanged kernel; paused
    until every section carries approved calibration and geometry tokens."""
    return _dumps(ops.op_pdf_volume(run, start, end, series=series))


@mcp.tool()
def pdf_join(run: str, source: str, page: int, rect: str, ids: list[str]) -> str:
    """Inspect several candidate path ids as ONE logical line in the given
    order; a gapped join fails closed with the gap strings, no invented
    vertex (D-12, G-07-6)."""
    return _dumps(ops.op_pdf_join(run, source, page, rect, ids))


@mcp.tool()
def pdf_select_primary(run: str, canonical_id: str, section: str) -> str:
    """Name the primary section among candidates sharing one canonical station;
    the others become excluded traceable references (D-04)."""
    return _dumps(ops.op_pdf_select_primary(run, canonical_id, section))


# ---------------------------------------------------------------------------
# decision ops (08-03/08-04: reject D-04, pending D-12/D-13, host probe D-02)
# ---------------------------------------------------------------------------


@mcp.tool()
def pdf_reject(run: str, section: str, reason: str, reviewer: str) -> str:
    """Record one calibration-proposal rejection as an append-only
    approvals.json decision row (official; explicit reviewer required,
    driver=mcp, D-04/D-14)."""
    return _dumps(ops.op_pdf_reject(run, section, reason, reviewer=reviewer, driver="mcp"))


@mcp.tool()
def pending(run: str) -> str:
    """List decision gates awaiting a human decision, read from persisted run
    artifacts only; a locked run reports the lock (D-12, D-13)."""
    return _dumps(ops.op_pending(run))


# ---------------------------------------------------------------------------
# culvert evidence (Phase 09, ING-07, MAP-05, MAP-06)
# ---------------------------------------------------------------------------


@mcp.tool()
def culvert_inventory(run: str, source: str) -> str:
    """Classify every page of a recorded PDF source into run/culvert/pages.json
    (PDF-02): vector_text/vector_path/image_table/mixed/image_or_scan/empty
    classes, ocr_needed flags, raw identity labels and BOQ-raster region
    records; an image table is never reported as read."""
    return _dumps(ops.op_culvert_inventory(run, source))


@mcp.tool()
def culvert_xlsx_read(run: str, source: str, sheet: str | None = None) -> str:
    """Read one recorded culvert XLSX source as per-cell evidence (ING-08,
    D-08..D-12): dual-open with openpyxl distinguishes value/formula/cached,
    the Tokenizer lists direct operands, column roles are proposed from header
    text only (the filename is never consulted, D-11) and issue cells are
    grouped by cause into run/culvert/issues.json (a supplement never approves
    the group, D-12). The workbook is never saved, external links are never
    updated and Excel COM is never called (D-10)."""
    return _dumps(ops.op_culvert_xlsx_read(run, source, sheet=sheet))


@mcp.tool()
def culvert_scope_propose(run: str) -> str:
    """Propose the culvert scope (PDF-03, D-01, D-02): PDF page items plus one
    item per recorded xlsx/xlsm sheet, grouped by component with foreign/
    leftover identity kept in suspect[]; nothing is confirmed."""
    return _dumps(ops.op_culvert_scope_propose(run))


@mcp.tool()
async def culvert_scope_approve(
    run: str,
    reviewer: str,
    component: str,
    include_ids: list[str],
    exclude_ids: list[str],
    ctx: Context,
) -> str:
    """Confirm one culvert scope component (official; explicit reviewer
    required, driver=mcp, D-04): only that component's confirmed/include/exclude
    are rewritten and the token hashes that component's slice of scope.json.
    The D-05 host round-trip outcome rides the token (AGY-02)."""
    return _dumps(
        ops.op_culvert_scope_approve(
            run,
            reviewer,
            component,
            include_ids=include_ids,
            exclude_ids=exclude_ids,
            driver="mcp",
            human_evidence=await _elicited_evidence(
                ctx,
                f"Duyệt phạm vi {component}? / Approve the {component} scope component?",
            ),
        )
    )


@mcp.tool()
def culvert_region_propose(
    run: str, source: str, page: int, rect: str, region_id: str | None = None
) -> str:
    """Propose one culvert region (D-03, D-07): the render-space rect is stored
    as rect_render and derotated as rect_unrotated beside a preview PNG under
    run/culvert/regions; a whole-page rect stays pending — keep/drop the region
    before extract (D-03)."""
    return _dumps(
        ops.op_culvert_region_propose(run, source, page, rect, region_id=region_id)
    )


@mcp.tool()
def culvert_region_decide(run: str, region_id: str, decision: str) -> str:
    """Write one culvert region decision keep/drop (D-03): keep is granted only
    from proposed; drop from proposed/pending/kept deletes nothing — detail
    extract via region_id then runs only on a kept region."""
    return _dumps(ops.op_culvert_region_decide(run, region_id, decision))


@mcp.tool()
def culvert_grid_propose(run: str, region_id: str) -> str:
    """Propose one vector table grid from a kept region (PDF-05, D-05):
    find_tables clipped to the region's unrotated rect proposes row/col cells
    with per-cell locators plus the title/unit rows; unclear structure (no
    table, or a page-frame/title-block table) stays status pending and cannot
    be extract-approved. Nothing is approved (D-11)."""
    return _dumps(ops.op_culvert_grid_propose(run, region_id, driver="mcp"))


@mcp.tool()
def culvert_ocr_grid_propose(
    run: str,
    region_id: str,
    tessdata_dir: str | None = None,
    dpi: int | None = None,
) -> str:
    """Propose one OCR table grid from a KEPT region (PDF-07): pass-1 words
    grouped into rows/cols on the Phase 09 grids/ store with method=ocr, the
    required per-cell uncertainty from the ONE D-01 light pass and an
    extractor_original snapshot of ALL cells; holes stay empty, find_tables is
    never called on the raster and a missing OCR runtime is a named error —
    approve rides the existing culvert_extract gate (D-08)."""
    return _dumps(
        ops.op_culvert_ocr_grid_propose(
            run, region_id, tessdata_dir=tessdata_dir, dpi=dpi, driver="mcp"
        )
    )


@mcp.tool()
def culvert_grid_edit(run: str, grid_id: str, edits: list[dict]) -> str:
    """Apply D-06 structure edits (split/merge/reassign) to one stored grid:
    the grid JSON is rewritten so prior extract tokens go stale (MAP-06); no
    ledger row is appended, no empty cell is filled and the source PDF is never
    touched (T-09-02)."""
    return _dumps(ops.op_culvert_grid_edit(run, grid_id, edits, driver="mcp"))


@mcp.tool()
def culvert_propose(
    run: str,
    source: str | None = None,
    page: int = 0,
    rect: str | None = None,
    region_id: str | None = None,
) -> str:
    """Propose culvert evidence fields from vector PDF words inside a
    render-space rect ("xmin,ymin,xmax,ymax", derotated before use), or through
    a KEPT region_id: one proposal JSON per word with raw token, Decimal value
    when numeric and an unrotated_mediabox locator; nothing is approved
    (D-03, D-11). A region whose status is not kept is refused (D-03)."""
    return _dumps(ops.op_culvert_propose(run, source, page, rect, driver="mcp", region_id=region_id))


@mcp.tool()
def ocr_status(tessdata_dir: str | None = None) -> str:
    """Live OCR capability diagnostic (PDF-08, D-09): engine, pymupdf version,
    resolved tessdata dir, vie/eng traineddata presence and a smoke OCR only
    when both language files exist. NOT run-scoped — every call observes the
    machine now; missing components are data.missing with status ok plus a
    next action, never a cached 'not installed' note and never a confidence
    field (D-05, D-09..D-11)."""
    return _dumps(ops.op_ocr_status(tessdata_dir))


@mcp.tool()
def ocr_setup(confirm: bool = False, tessdata_dir: str | None = None) -> str:
    """Permissioned per-user tessdata install support (PDF-08, D-09..D-12):
    confirm=false is the dry-run — the planned per-user dest, the two official
    tesseract-ocr/tessdata_fast URLs and dest paths behind an ocr_setup
    permission checkpoint; no network call and nothing written. confirm=true
    downloads ONLY vie.traineddata and eng.traineddata into the per-user dir
    (no setx, no admin, no drawing bytes leave the machine), records
    url/tag/size/sha256/checked_at provenance in ocr.json beside the dest and
    re-runs ocr_status, then carries an ocr_trial checkpoint inviting a small
    kept-region trial — never an auto-picked page, file or run (D-12). Scan ops
    can never reach this (D-09); an unwritable dest stops, no elevation (D-11)."""
    return _dumps(ops.op_ocr_setup(confirm=confirm, tessdata_dir=tessdata_dir))


@mcp.tool()
def culvert_ocr_propose(
    run: str,
    region_id: str,
    tessdata_dir: str | None = None,
    dpi: int | None = None,
) -> str:
    """Propose culvert OCR label fields from a KEPT region (PDF-07): one
    proposal per recognised word with method=ocr, pass-1 readings and the
    locator.ocr transform chain; nothing is approved (D-03, D-11) and the
    existing culvert_extract gate rides the checkpoint (D-08). A missing OCR
    runtime is a named error envelope — never ok with an empty evidence list
    (PDF-08). The op never installs anything (D-09)."""
    return _dumps(
        ops.op_culvert_ocr_propose(
            run, region_id, tessdata_dir=tessdata_dir, dpi=dpi, driver="mcp"
        )
    )


@mcp.tool()
def culvert_ocr_switch_propose(run: str, region_id: str) -> str:
    """D-04 ask-first vector->OCR switch (PDF-09): read the VECTOR words of a
    KEPT region; mojibake words (U+FFFD) produce run/culvert/ocr/{region_id}
    .switch.json (method_from vector, method_to ocr) and a checkpoint pointing
    at culvert_ocr_propose — the tool ASKS and waits, no OCR runs here, no
    method-ocr proposal is written by this tool and this is NOT an approve
    gate or an automatic fallback (D-04)."""
    return _dumps(ops.op_culvert_ocr_switch_propose(run, region_id, driver="mcp"))


@mcp.tool()
async def culvert_extract_approve(
    run: str, evidence_id: str, reviewer: str, field_ids: list[str], ctx: Context
) -> str:
    """Approve one culvert extract proposal (official; explicit reviewer
    required, driver=mcp, MAP-05). field_ids is the explicit field list (D-14):
    unknown ids error naming candidates and omitted fields stay proposed. The
    D-05 host round-trip runs first and its outcome rides the ledger row — only
    a host `accept` certifies a human action (AGY-02)."""
    return _dumps(
        ops.op_culvert_extract_approve(
            run,
            evidence_id,
            reviewer,
            field_ids=field_ids,
            driver="mcp",
            human_evidence=await _elicited_evidence(
                ctx, f"Duyệt trích xuất {evidence_id}? / Approve extract {evidence_id}?"
            ),
        )
    )


@mcp.tool()
async def culvert_reject(
    run: str, evidence_id: str, reason: str, reviewer: str, ctx: Context
) -> str:
    """Record one culvert extract refusal as an append-only approvals.json row
    (official; explicit reviewer required, driver=mcp, MAP-05/D-04). The D-05
    round-trip outcome rides the row; a cancel is recorded as cancel and is
    never coerced into an accept (AGY-02)."""
    return _dumps(
        ops.op_culvert_reject(
            run,
            evidence_id,
            reason,
            reviewer=reviewer,
            driver="mcp",
            human_evidence=await _elicited_evidence(
                ctx, f"Từ chối trích xuất {evidence_id}? / Refuse extract {evidence_id}?"
            ),
        )
    )


@mcp.tool()
def culvert_edit(run: str, evidence_id: str, patches: dict | list[dict]) -> str:
    """Rewrite one culvert proposal in place (patches keys value/raw/status/
    conflict_group) or — when patches is a LIST of {id, op, payload} — run the
    D-15 batch edit: every id is validated before anything is applied, a
    before/after preview rides the envelope and the artifact is rewritten so
    prior tokens go stale; no ledger row is appended — edit is not an approve
    (MAP-06, D-15, D-16)."""
    return _dumps(ops.op_culvert_edit(run, evidence_id, patches, driver="mcp"))


@mcp.tool()
def culvert_convention_propose(run: str, region_id: str) -> str:
    """Propose the per-region/column convention table (unit, decimal mark,
    grouping, diameter symbol) for one culvert evidence record: units are
    CONFIRMED by a later approve, never values (PDF-06, D-13, D-11)."""
    return _dumps(ops.op_culvert_convention_propose(run, region_id))


@mcp.tool()
async def culvert_convention_approve(
    run: str, region_id: str, reviewer: str, ctx: Context
) -> str:
    """Approve one convention table (official; explicit reviewer required,
    driver=mcp, MAP-05): approving conventions approves NO value and writes no
    extract or operand row (PDF-06, D-13, T-09-01). The D-05 host round-trip
    outcome rides the token (AGY-02)."""
    return _dumps(
        ops.op_culvert_convention_approve(
            run,
            region_id,
            reviewer,
            driver="mcp",
            human_evidence=await _elicited_evidence(
                ctx,
                f"Duyệt quy ước vùng {region_id}? / Approve region {region_id} conventions?",
            ),
        )
    )


@mcp.tool()
async def culvert_operand_approve(
    run: str, evidence_id: str, reviewer: str, field_ids: list[str], ctx: Context
) -> str:
    """Approve the operand reading of extract-confirmed fields of one evidence
    record (official; driver=mcp, MAP-05): gated on a token_valid
    culvert_convention row for the same region (PDF-06, D-13) and refused while
    the record's conflict_group still disagrees — both values stay stored
    (D-14, D-16, T-09-05). The D-05 host round-trip outcome rides the token
    (AGY-02)."""
    return _dumps(
        ops.op_culvert_operand_approve(
            run,
            evidence_id,
            reviewer,
            field_ids=field_ids,
            driver="mcp",
            human_evidence=await _elicited_evidence(
                ctx, f"Duyệt toán hạng {evidence_id}? / Approve operands {evidence_id}?"
            ),
        )
    )


@mcp.tool()
def culvert_takeoff_propose(run: str, bindings: list[dict] | None = None) -> str:
    """Propose the takeoff line groups (CUL-01, D-01, D-02): every group names
    one of the closed FORMULAS and one binding per parameter role, so a cached
    workbook total can never stand in for a formula. Nothing is approved here
    (D-11); each group rides its own culvert_takeoff checkpoint keyed by
    scope_id (D-16)."""
    return _dumps(ops.op_culvert_takeoff_propose(run, bindings))


@mcp.tool()
def culvert_takeoff_compute(run: str) -> str:
    """Compute the takeoff lines over approved operands (CUL-01, CUL-07): the
    displayed value comes from the token_valid per-unit rounding row only, and
    while that rule is still pending every computable line is a full-precision
    Decimal string flagged chưa chốt with no final total (D-14). Missing
    operands stay a named state, never a 0 (CUL-05)."""
    return _dumps(ops.op_culvert_takeoff_compute(run))


@mcp.tool()
async def culvert_takeoff_approve(
    run: str, scope_id: str, reviewer: str, ctx: Context
) -> str:
    """Approve ONE line group (official; explicit reviewer required, driver=mcp,
    MAP-05): the culvert_takeoff row hashes exactly that persisted group, so a
    later role, formula or rule change stale-dates this scope alone and every
    other group stays pending — one approve never completes the culvert
    (D-16, MAP-06). The D-05 host round-trip outcome rides the row (AGY-02)."""
    return _dumps(
        ops.op_culvert_takeoff_approve(
            run,
            scope_id,
            reviewer,
            driver="mcp",
            human_evidence=await _elicited_evidence(
                ctx, f"Duyệt tổ hợp {scope_id}? / Approve takeoff group {scope_id}?"
            ),
        )
    )


@mcp.tool()
def culvert_takeoff_edit(run: str, patches: list[dict] | None = None) -> str:
    """Batch-edit the takeoff line groups (D-15, MAP-06): every {scope_id, op,
    payload} patch is validated against the persisted groups FIRST, so an unknown
    scope_id or op refuses the whole list and nothing is half-rewritten. A
    rewritten group re-hashes its own culvert_takeoff token, so the edit
    stale-dates that scope alone. No ledger row — an edit is not an approval
    (D-11)."""
    return _dumps(ops.op_culvert_takeoff_edit(run, patches))


@mcp.tool()
def culvert_takeoff_exclusions(run: str, items: list[dict] | None = None) -> str:
    """List the identities observed in the dossier that are NOT culvert geometry
    (CUL-08, D-16): vữa M100, móng giật cấp C25, a foreign identity or a workbook
    adjustment literal. Each item carries its own status
    (observed_out_of_scope | adjustment_note) and source locator; only the four
    listing keys are stored, so an exclusion is never a quantity and compute
    omits every listed identity from the totals."""
    return _dumps(ops.op_culvert_takeoff_exclusions(run, items))


@mcp.tool()
def culvert_rule_propose(
    run: str, kind: str, rules: list[dict] | None = None
) -> str:
    """Propose ONE rule table kind — kg/m, conversion, rounding or purchase
    (D-07, D-12, D-13, DOC-05). For rounding or purchase with no caller rules
    the survey of the persisted run evidence IS the proposal: rounding candidate
    {unit, step, basis, examples} rows with no places and no mode, purchase
    candidates with no basis, loss allowance, commercial bar length or rounding
    mode; an empty survey writes rules [] and the checkpoint asks. No ledger row
    (D-11)."""
    return _dumps(ops.op_culvert_rule_propose(run, kind, rules=rules))


@mcp.tool()
def culvert_rule_discover_kgm(run: str) -> str:
    """D-07 discovery of the diameter→kg/m table in the engineer's document set
    (CUL-05): the pairs are read from the PERSISTED run/culvert/xlsx cell
    records only — never a freshly opened workbook, never a standard or
    theoretical weight — and written to rules/kgm.json as a PROPOSAL with the
    source locator of every paired cell. A table in the dossier is never an
    approval: this appends no ledger row and approval stays culvert_rule_approve
    with kind kgm (D-11)."""
    return _dumps(ops.op_culvert_rule_discover_kgm(run))


@mcp.tool()
async def culvert_rule_approve(run: str, kind: str, reviewer: str, ctx: Context) -> str:
    """Approve ONE rule table kind (official; explicit reviewer required,
    driver=mcp, MAP-05): the culvert_rule row hashes the stored
    rules/{kind}.json, so a kg/m edit never stale-dates the rounding approval
    and editing a table stale-dates its own row and every dependent line
    (D-07, D-12, MAP-06). The D-05 host round-trip outcome rides the row
    (AGY-02)."""
    return _dumps(
        ops.op_culvert_rule_approve(
            run,
            kind,
            reviewer,
            driver="mcp",
            human_evidence=await _elicited_evidence(
                ctx, f"Duyệt bảng quy tắc {kind}? / Approve the {kind} rule table?"
            ),
        )
    )


@mcp.tool()
def culvert_convention_units(
    run: str, region_id: str, units: list[dict] | str
) -> str:
    """Record the engineer's UNIT on one stored convention table (D-13, 11-05):
    units is a list of {column_id, unit} (or one unit name for a single-column
    table) and every unit/column_id is validated FIRST against the closed
    CONVENTION_UNITS set and the stored table — an unknown name refuses the
    whole call and writes nothing. The table is rewritten with a before/after
    preview, so the convention token and every operand view over it must be
    re-approved (MAP-06); this is an EDIT — no ledger row and no approval is
    recorded (D-11)."""
    return _dumps(
        ops.op_culvert_convention_units(run, region_id, units, driver="mcp")
    )


@mcp.tool()
def culvert_reconcile_propose(run: str) -> str:
    """Propose the identity-keyed BVTC-bóc tách reconciliation rows into
    run/culvert/reconcile/rows.json (REC-01, D-01): one row per comparable line
    with BOTH sides and their own locators, the exact Decimal difference and a
    status. Pairing is by material + component + unit + sorted scope ids, never
    by a value or a workbook filename, and a missing side stays JSON null with a
    named reason rather than a 0 (D-16). This is a PROPOSAL: each row group rides
    a culvert_reconcile checkpoint and no ledger row is appended (D-11)."""
    return _dumps(ops.op_culvert_reconcile_propose(run))


@mcp.tool()
def culvert_output_build(run: str) -> str:
    """Build the quantity + reconciliation workbook (DOC-04) as a NEW .xlsx under
    run/culvert/output/staging/<export_id>/ — selected by its export id, never by
    newest-file mtime. It stays DRAFT while any culvert accepted condition is
    unresolved: every sheet carries a DRAFT page header and a repeating banner
    row, the Chưa giải sheet lists the unresolved rows, and the op reports paused
    (exit 2). There is no force/skip argument here or on the CLI (DOC-07, D-16,
    T-12-04)."""
    return _dumps(ops.op_culvert_output_build(run))


@mcp.tool()
async def culvert_reconcile_approve(
    run: str,
    group_id: str,
    reviewer: str,
    ctx: Context,
    row_ids: list[str] | str | None = None,
) -> str:
    """Approve ONE reconcile group into approvals.json (REC-02, D-04): the token
    content-hashes that group's slice of run/culvert/reconcile/rows.json, so
    editing any member stale-dates this group and only this group. row_ids KEEPS
    only the rows the engineer names — a row left out is deselected, stays
    pending and leaves the group hash. The official reviewer gate runs first and
    there is no skip/force argument (D-14, T-12-04). The D-05 host round-trip
    outcome rides the token (AGY-02)."""
    return _dumps(
        ops.op_culvert_reconcile_approve(
            run,
            group_id,
            reviewer,
            row_ids=row_ids,
            driver="mcp",
            human_evidence=await _elicited_evidence(
                ctx, f"Duyệt nhóm đối chiếu {group_id}? / Approve group {group_id}?"
            ),
        )
    )


@mcp.tool()
def culvert_reconcile_adjust(
    run: str,
    row_id: str,
    value: str,
    reviewer: str | None = None,
    note: str = "",
    role: str = "display_only",
) -> str:
    """Record an approved adjustment in its OWN column on ONE named row (REC-02,
    D-03): row_id is a row_id or the scope_id that addresses exactly one row —
    anything else refuses the whole call (T-12-03). value is a Decimal string and
    role names what the after-adjustment column is for (display_only, design,
    purchase_base, reference_expected). Only rows.json is rewritten; takeoff
    results are never touched and no ledger row is appended (D-11)."""
    return _dumps(
        ops.op_culvert_reconcile_adjust(
            run, row_id, value, reviewer, note=note, role=role
        )
    )


@mcp.tool()
def culvert_purchase_compute(run: str) -> str:
    """Compute the purchase/order quantities into
    run/culvert/reconcile/purchase.json (DOC-05): one row per
    material/spec/unit/basis group over the CONFIRMED reconcile scope, with the
    loss allowance, the commercial stock length and the rounding mode/step read
    from the approved `purchase` rule table — bvtc and takeoff are never mixed in
    one row and `takeoff.compute` is never called, so an order quantity never
    replaces a design or takeoff quantity (D-05, D-06). A rule row that leaves a
    decision field unset, or demand that cannot be attributed to exactly one
    approved rule (a takeoff line carrying a procurement role included, WR-02),
    stays pending and NAMES why: nothing is defaulted to 0 %, to a bar length or
    to ROUNDUP, the remainder is arithmetic residue only and never a cutting plan,
    and there is no purchase store, purchase approve op or skip flag
    (D-07, D-08, T-12-04)."""
    return _dumps(ops.op_culvert_purchase_compute(run))


@mcp.tool()
async def culvert_reference_close(run: str, reviewer: str, ctx: Context) -> str:
    """Close the ONE versioned reference set of the whole mandatory scope into
    run/culvert/reference.json (REC-03, D-13, D-15 step 1): every mandatory row
    needs both sides, a currently effective culvert_reconcile decision, an
    expected whose role is bvtc or after_adjustment, a locator carrying the source
    sha256 it came from, and every rule table present must be approved-and-current.
    Anything missing rewrites the set as `preparing` with the blockers and closes
    nothing — a filename, a purchase count and an unresolved conflict are never
    authority. The official reviewer gate runs first and there is no skip/force
    argument. Closing is STEP 1: it writes no release token and licenses no file
    (D-15). The D-05 host round-trip outcome rides the STEP-1 token (AGY-02)."""
    return _dumps(
        ops.op_culvert_reference_close(
            run,
            reviewer,
            driver="mcp",
            human_evidence=await _elicited_evidence(
                ctx,
                "Chốt bộ tham chiếu? / Close the reference set as the golden?",
            ),
        )
    )


@mcp.tool()
def culvert_reference_verify(run: str) -> str:
    """Compare the closed reference set with what the run displays now (REC-03):
    each pinned row's side and the source sha256 its locator names are re-read,
    and the FIRST divergence fails naming the row, the expected value, the
    displayed value and the locator. A set that is not closed is not a golden and
    reports paused with its blockers. No reviewer gate — reading approves
    nothing."""
    return _dumps(ops.op_culvert_reference_verify(run))


@mcp.tool()
def culvert_output_export(run: str, export_id: str) -> str:
    """Export the staged workbooks of ONE export id to PDF and check them
    (DOC-06, DOC-07): the host converts through office.export_pdf only (SaveAs
    FileFormat 57) because the layout, print areas and DRAFT markers are already
    on the workbook, and each PDF is read back with pymupdf against the workbook
    it came from — DRAFT marker, Chưa giải list and at least one identity/material
    token, so a silent host drop is an error and never a pass. The set is
    selected by export_id, never by newest-file mtime; an existing pdf is
    refused, no file is promoted and no approvals row is written — the
    whole-set release gate is its own step and there is no skip/force argument
    here or on the CLI (DOC-06, D-15, T-12-04)."""
    return _dumps(ops.op_culvert_output_export(run, export_id))


@mcp.tool()
async def culvert_output_release(
    run: str, export_id: str, reviewer: str, ctx: Context
) -> str:
    """Release the WHOLE staged set of ONE export id as the accepted OFFICIAL set
    (DOC-07, D-14, D-15 step 2): both workbooks and both PDFs are re-hashed
    against what the export recorded, the audit the set will carry is built from
    persisted artefacts only, and a reference set that is not closed or whose
    step-1 token no longer hashes it, a missing or stale purchase rule table, ONE
    pending purchase group, a member whose bytes moved and a missing content check
    are all named in a paused envelope. Nothing is promoted until every condition
    holds and a `culvert_release` decision covers those exact file hashes; an
    accepted set is never overwritten, and a member that fails afterwards leaves
    no partial set. The reviewer gate runs first and there is deliberately no
    skip/force argument here or on the CLI — this tool IS the gate (T-12-04,
    T-12-05). The D-05 host round-trip outcome rides the release decision
    (AGY-02)."""
    return _dumps(
        ops.op_culvert_output_release(
            run,
            export_id,
            reviewer,
            driver="mcp",
            human_evidence=await _elicited_evidence(
                ctx,
                f"Phát hành bộ OFFICIAL {export_id}? / Release set {export_id} as OFFICIAL?",
            ),
        )
    )


@mcp.tool()
def eval_catalog(run: str) -> str:
    """Prepare (or refresh) the scoring catalogue `run/eval/catalog.json` before
    any evaluation (EVAL-01, D-01). A catalogue with no designated hold-out is
    `accuracy_not_demonstrated` and the envelope is PAUSED with the blocker as its
    checkpoint — never ok, because nothing is measured yet (D-10). This tool
    approves nothing: locking the catalogue is a separate, human-rechecked step
    and there is no skip or force argument here or on the CLI (T-13-03)."""
    return _dumps(ops.op_eval_catalog(run))


@mcp.tool()
def eval_report(run: str) -> str:
    """Write the acceptance report as a NEW Markdown file plus a NEW `.xlsx`
    under `run/eval/`, opening with the D-10 per-requirement status table
    (conclusion, evidence, blockers) for EVAL-01/02/03, AGY-02 and RUN-02
    (EVAL-01, D-09, D-10). `paused` while EVAL-01 is still
    accuracy_not_demonstrated: writing the report measures nothing, so ok never
    means the acceptance passed. No PDF is produced for this report (D-09) and
    an existing report path is refused — a corrected report is a new file."""
    return _dumps(ops.op_eval_report(run))


@mcp.tool()
def eval_designate(run: str, source: list[str], group: str) -> str:
    """Designate the independent hold-out sources of this run, hashed and never
    copied (EVAL-01, D-01). The envelope is always PAUSED: designating a sample
    measures nothing, so it is never ok. A KM122 path is refused — it is the
    development set, never the independent hold-out (T-13-02)."""
    return _dumps(ops.op_eval_designate(run, source, group))


@mcp.tool()
def eval_gold_sheet(run: str, output: str | None = None) -> str:
    """Write the engineer's BLANK answer sheet as a new workbook (EVAL-01, D-02,
    D-03). ok means one thing: the blank sheet now exists. Its answer cells are
    EMPTY — no extractor reading is offered as a suggested answer, because a
    pre-filled sheet would make the extractor the judge of its own answers."""
    return _dumps(ops.op_eval_gold_sheet(run, output))


@mcp.tool()
async def eval_lock(run: str, reviewer: str, ctx: Context) -> str:
    """Ingest the engineer's FILLED answer sheet, record that reviewer as the
    D-04 recheck and LOCK the scoring catalogue (EVAL-01, D-01, D-04). ok means
    the catalogue is locked; a missing sheet, a missing recheck or an empty
    required cell is PAUSED with the named blocker. There is deliberately no skip
    or force argument on this tool or the CLI — this tool IS the gate (T-13-03).
    The D-05 host round-trip outcome is recorded on the locked catalogue
    (AGY-02)."""
    return _dumps(
        ops.op_eval_lock(
            run,
            reviewer,
            human_evidence=await _elicited_evidence(
                ctx, "Khóa bộ chấm điểm? / Lock the scoring catalogue?"
            ),
        )
    )


@mcp.tool()
def eval_score(run: str) -> str:
    """Score the locked hold-out on the extractor's ORIGINAL readings and append the
    pass to the append-only score history (EVAL-02, D-13, D-14). ok means the score
    artefact exists AND every scored group met BOTH its exactness and coverage
    thresholds; an empty denominator is `cannot_score` and a group under a threshold
    is `below_threshold` — both PAUSED with the named group, never ok and never a
    hundred. An unlocked catalogue is paused too, and no failed pass is ever
    relabelled."""
    return _dumps(ops.op_eval_score(run))


@mcp.tool()
def eval_host_log(run: str, db: str) -> str:
    """Extract the host's OWN record of the calls it made from the AGY
    conversation store (AGY-02, D-07). ok means the extract was RECORDED — never
    that a human confirmed anything; the store is opened read-only (`mode=ro`) and
    is byte-identical afterwards, and the artefact labels its rows
    `printable_string_not_schema_stable` because the conversation payload has no
    schema to read (T-13-01)."""
    return _dumps(ops.op_eval_host_log(run, db))


@mcp.tool()
def eval_parity(run: str) -> str:
    """Compare the CLI and MCP step lists this run recorded and name the FIRST
    diverging step after the normalize_payload transport exclusions and nothing
    else (RUN-02, D-08). ok means the two drivers agreed on every compared
    status/data/errors/checkpoints; a divergence is PAUSED with the step named, and
    a missing step list pauses too. This tool replays nothing, so it can never mint
    a second approval."""
    return _dumps(ops.op_eval_parity(run))


def _agent_param(action: str, detail: str | None = None) -> dict:
    """The honest default: no host round-trip confirmed anything (D-01, D-02).
    The outcome is still recorded, so a decline reads as a decline — and a probe
    `cancel` is recorded as cancel, never coerced into an accept."""
    elicitation = {"action": action}
    if detail:
        elicitation["detail"] = detail[:500]
    return {
        "mechanism": "agent_param",
        "human_confirmed": False,
        "elicitation": elicitation,
    }


async def _elicited_evidence(ctx: Context, message: str) -> dict:
    """Map one MCP elicitation round-trip into the `human_evidence` block
    `profile.official_provenance` certifies (AGY-02, D-05).

    Only the host's own `accept` sets human_confirmed true, and only together
    with the round-trip's message hash and time — the core still refuses an
    unbacked claim. Decline, cancel, no session and an exception (a client
    without elicitation raises "Method not found") all stay agent_param with the
    outcome recorded: an agent parameter or a driver label is never a human
    action, and a cancelled probe is not a business accept (T-13-01)."""
    if getattr(ctx, "session", None) is None:
        return _agent_param("error", "no MCP session: elicitation is unavailable")
    try:
        result = await ctx.elicit(message, Probe)
    except Exception as e:  # e.g. "Method not found" from a client without it
        return _agent_param("error", str(e))
    action = str(getattr(result, "action", "") or "")
    if action != "accept":
        return _agent_param(action or "error")
    return {
        "mechanism": "elicitation",
        "human_confirmed": True,
        "elicitation": {
            "action": "accept",
            "message_hash": summary_hash({"message": message}),
            "at": datetime.now().astimezone().isoformat(),
        },
    }


@mcp.tool()
async def host_probe(run: str, ctx: Context, root: str | None = None) -> str:
    """Probe the connected client for MCP elicitation support and record the
    observation verbatim into runs/<run>/host_probe.json (MAP-07, D-02, D-11).
    ok means the observation was RECORDED — never that a human confirmed
    anything; an agent summary or a driver label is not host evidence (D-11)
    and a missing elicitation channel stays human_needed with no local
    fallback (D-02)."""
    declared = None
    if ctx.session is not None and ctx.session.client_params is not None:
        declared = ctx.session.client_params.capabilities.elicitation is not None
    try:
        result = await ctx.elicit(
            "Xác nhận con người: bạn có thấy biểu mẫu này không? / Human confirm: "
            "do you see this form?",
            Probe,
        )
        probe = {"elicitation": result.action, "client": {"declared_by_client": declared}}
        data = getattr(result, "data", None)
        if data is not None:
            probe["ack"] = bool(getattr(data, "ack", None))
    except Exception as e:  # e.g. "Method not found" from a client without elicitation
        probe = {
            "elicitation": "error",
            "detail": str(e)[:500],
            "client": {"declared_by_client": declared},
        }
    return _dumps(ops.op_host_probe(run, probe, root=root))


# ---------------------------------------------------------------------------
# circular culvert (cống tròn) raster scan — quick 260925-f9a/fw5
# ---------------------------------------------------------------------------


@mcp.tool()
def pipe_scan(run: str, source: str) -> str:
    """Classify every page of a recorded PDF and export image_or_scan pages as
    preview PNGs under run/culvert/pipe_scan/pages/ (T-pipe-01/T-pipe-02). The
    page pixels are evidence only: metres stays null and nothing is OCR'd or
    measured here (D-05)."""
    return _dumps(ops.op_pipe_scan(run, source))


@mcp.tool()
def pipe_rows(run: str, rows: str) -> str:
    """Store the human-entered pipe rows and volume only the confirmed ones
    (T-pipe-02). `rows` is a JSON list STRING of row objects, not a filesystem
    path: the core parses it, so the tool never opens it. A row enters the
    quantity only when a person has set scale and the four metre dimensions."""
    return _dumps(ops.op_pipe_rows(run, rows))


@mcp.tool()
def pipe_volume(run: str) -> str:
    """The circular-pipe quantity: the Decimal annulus of the CONFIRMED rows in
    rows.json, summed into total_m3 (T-pipe-03). This is the pipe volume, not
    the K95/K98 AEA `volume` tool, and it opens no PDF — an empty included set
    gives total_m3 null, never zero."""
    return _dumps(ops.op_pipe_volume(run))


@mcp.tool()
def pipe_vision_prepare(
    source: str, cache: str, packet: str, pages: list[int], root: str, dpi: int = 180
) -> str:
    """Prepare a new source-image packet using an exact existing OCR cache namespace.

    pages are one-based. Read returned PNGs using the host's native image tool,
    not OCR engineering guesses. No model is called and nothing is approved.
    """
    return _dumps(ops.op_pipe_vision_prepare(source, cache, packet, pages, root=root, dpi=dpi))


@mcp.tool()
def pipe_vision_draft(
    packet: str, proposals: dict, xlsx: str, evidence: str, root: str
) -> str:
    """Validate image-linked observations using the packet's proposal-schema.json.

    Source/image hashes and citation bounds must match. Output is a new ordinary
    XLSX DRAFT, never an engineering approval or an automatically computed total.
    """
    return _dumps(ops.op_pipe_vision_draft(packet, proposals, xlsx, evidence, root=root))


@mcp.tool()
def pipe_ordering(
    reference: str, source: str, xlsx: str, root: str, profile: str | None = None
) -> str:
    """Create a reference-import DRAFT; page claims and quantities remain unapproved."""
    return _dumps(
        ops.op_pipe_ordering(reference, source, xlsx, root=root, profile=profile)
    )


@mcp.tool()
def pipe_catalog(source: str, xlsx: str, root: str | None = None) -> str:
    """Write a new .xlsx title-sheet index within one selected workspace.

    Relative source/output paths are workspace-relative. Pass root explicitly;
    MCP has no server-wide selected workspace. Output must be new and not beside
    the source PDF. This is not concrete m3 and does not OCR.
    """
    return _dumps(ops.op_pipe_catalog(source, xlsx, root=root))


def main() -> None:
    """Run the MCP server on stdio transport (stderr logging only)."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stderr)],
    )
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
