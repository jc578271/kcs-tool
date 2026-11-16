"""Thin argparse driver over kcs_core. No business logic here; the same core
functions are wrapped by the MCP driver in Phase 6."""

import argparse
import json
import sys
from pathlib import Path

from kcs_core.ops import (
    exit_code as _envelope_exit_code,
)
from kcs_core.ops import (
    envelope,
    op_areas,
    op_audit_export,
    op_check,
    op_culvert_convention_approve,
    op_culvert_convention_propose,
    op_culvert_convention_units,
    op_culvert_edit,
    op_culvert_extract_approve,
    op_culvert_operand_approve,
    op_culvert_grid_edit,
    op_culvert_grid_propose,
    op_culvert_inventory,
    op_culvert_output_build,
    op_culvert_output_export,
    op_culvert_output_release,
    op_culvert_purchase_compute,
    op_culvert_reconcile_adjust,
    op_culvert_reconcile_approve,
    op_culvert_reconcile_propose,
    op_culvert_ocr_grid_propose,
    op_culvert_ocr_propose,
    op_culvert_ocr_switch_propose,
    op_culvert_propose,
    op_culvert_region_decide,
    op_culvert_reference_close,
    op_culvert_reference_verify,
    op_culvert_region_propose,
    op_culvert_reject,
    op_culvert_rule_approve,
    op_culvert_rule_discover_kgm,
    op_culvert_rule_propose,
    op_culvert_scope_approve,
    op_culvert_scope_propose,
    op_culvert_takeoff_approve,
    op_culvert_takeoff_compute,
    op_culvert_takeoff_edit,
    op_culvert_takeoff_exclusions,
    op_culvert_takeoff_propose,
    op_culvert_xlsx_read,
    op_confirm,
    op_discover,
    op_dossier_approve_manifest,
    op_dossier_approve_pdf,
    op_dossier_checking,
    op_dossier_fill,
    op_dossier_manifest,
    op_dossier_pdf,
    op_dossier_select,
    op_eval_catalog,
    op_eval_designate,
    op_eval_gold_sheet,
    op_eval_host_log,
    op_eval_lock,
    op_eval_parity,
    op_eval_report,
    op_eval_score,
    op_ingest,
    op_lift_approve_range,
    op_lift_approve_section,
    op_lift_commit,
    op_lift_preview,
    op_ocr_setup,
    op_ocr_status,
    op_pending,
    op_remaining,
    op_pdf_calibration_approve,
    op_pdf_calibration_propose,
    op_pdf_geometry_approve,
    op_pdf_geometry_propose,
    op_pdf_join,
    op_pdf_pages,
    op_pdf_paths,
    op_pdf_reject,
    op_pdf_regions,
    op_pdf_raster_draft,
    op_pdf_select_primary,
    op_pdf_volume,
    op_pipe_catalog,
    op_pipe_extract_pdf,
    op_pipe_ordering,
    op_pipe_rows,
    op_pipe_scan,
    op_pipe_volume,
    op_pipe_vision_prepare,
    op_pipe_vision_draft,
    op_repair_accept,
    op_repair_propose,
    op_repair_reject,
    op_start,
    op_verify_golden,
    op_volume,
)
from kcs_core.station import Ambiguous, NamedPeg, Station, parse_station
from kcs_core import workspace as workspace_paths


def _cmd_start(args: argparse.Namespace) -> int:
    resolve = {}
    for item in args.resolve_station or []:
        orig, eq, metres = item.partition("=")
        if not eq:
            print(f"invalid --resolve-station (expected ORIG=METRES): {item}", file=sys.stderr)
            return 1
        resolve[orig.strip()] = metres.strip()
    return render_envelope(
        op_start(
            args.source,
            label=args.label,
            stations=args.station,
            resolve_station=resolve,
            role=args.role,
            root=getattr(args, "workspace_root", None),
        )
    )


def _cmd_parse_station(args: argparse.Namespace) -> int:
    res = parse_station(args.text)
    if isinstance(res, Station):
        print(f"{res.original}: {res.metres} m")
        return 0
    if isinstance(res, Ambiguous):
        opts = ", ".join(f"{s.metres} m" for s in res.interpretations)
        print(f"{res.original}: AMBIGUOUS -> {opts}", file=sys.stderr)
        return 2
    if isinstance(res, NamedPeg):
        print(f"{res.original}: named peg requires an explicit value", file=sys.stderr)
        return 2
    print(f"{res.original}: {res.reason}", file=sys.stderr)
    return 2


def _cmd_check(args: argparse.Namespace) -> int:
    return render_envelope(op_check(args.run))


def _cmd_pending(args: argparse.Namespace) -> int:
    """kcs pending --run: the decision-gate lister (D-12, D-13). Prints the
    full envelope JSON (the pending list is the payload); exit 0 ok, 1 error,
    2 paused-or-locked — the same contract as kcs check."""
    env = op_pending(args.run)
    print(json.dumps(env, ensure_ascii=False, indent=2))
    return _envelope_exit_code(env["status"])


def render_envelope(env: dict) -> int:
    """Shared ops-envelope render (D-06/D-10): artifact paths on stdout, errors
    on stderr. Never dumps the full mismatches list to stdout. Blocked prints
    the first mismatch, the mismatch count and the report path; paused prints
    'paused' plus one unresolved line per checkpoint. Returns the exit code."""
    data = env.get("data") or {}
    for artifact in env["artifacts"]:
        print(artifact)
    if isinstance(data, str):
        print(data)  # scalar payloads (kcs check status) render as one line
    for err in env["errors"]:
        print(err, file=sys.stderr)
    if env["status"] == "blocked":
        first = data.get("first_mismatch")
        if first:
            print(
                f"first mismatch: {first['location']} expected "
                f"{first['expected_display']} got {first['actual_display']}"
            )
        print(f"mismatch_count: {data.get('mismatch_count', 0)}")
    elif env["status"] == "paused":
        print("paused")
        for cp in env["checkpoints"]:
            print(f"unresolved: {cp}")
    return _envelope_exit_code(env["status"])


def _cmd_verify(args: argparse.Namespace) -> int:
    """kcs verify --run DIR: the same op_verify_golden the MCP tool calls."""
    return render_envelope(op_verify_golden(args.run))


def _cmd_audit(args: argparse.Namespace) -> int:
    """kcs audit --run DIR: build the audit pack from persisted artifacts."""
    return render_envelope(op_audit_export(args.run))


def _cmd_ingest(args: argparse.Namespace) -> int:
    return render_envelope(
        op_ingest(
            args.run,
            args.source,
            sheet=args.sheet,
            station_col=args.station_col,
            area_pairs=args.area,
        )
    )


def _cmd_volume(args: argparse.Namespace) -> int:
    return render_envelope(op_volume(args.run, args.start, args.end, series=args.series))


def _cmd_lift(args: argparse.Namespace) -> int:
    section_id = args.section[0] if args.section else None
    if args.preview:
        return render_envelope(
            op_lift_preview(
                args.run,
                section_id,
                envelope_json=args.envelope_json,
                upper_ref=args.upper_ref,
                centerline=args.centerline,
                override=args.override,
                reference_confirmed=args.reference_confirmed,
                centerline_confirmed=args.centerline_confirmed,
            )
        )
    if args.approve_section:
        return render_envelope(op_lift_approve_section(args.run, section_id, args.reviewer))
    if args.approve_range:
        return render_envelope(
            op_lift_approve_range(args.run, args.range_id, reviewer=args.reviewer)
        )
    return render_envelope(
        op_lift_commit(
            args.run, section_ids=args.section, range_id=args.range_id, output=args.output
        )
    )


def _cmd_remaining(args: argparse.Namespace) -> int:
    return render_envelope(
        op_remaining(
            args.run,
            args.map,
            args.k_region,
            k_areas=args.k_areas,
            start=args.start,
            end=args.end,
            finalize=args.finalize,
        )
    )


def _cmd_dossier(args: argparse.Namespace) -> int:
    if args.checking:
        return render_envelope(op_dossier_checking(args.run, draft=True if args.draft else None))
    if args.select:
        return render_envelope(
            op_dossier_select(
                args.run,
                args.start,
                args.end,
                args.k_class,
                templates_root=args.templates,
                template=args.template,
            )
        )
    if args.fill:
        return render_envelope(
            op_dossier_fill(
                args.run,
                args.range_id,
                args.k_class,
                args.start,
                args.end,
                templates_root=args.templates,
                template=args.template,
            )
        )
    if args.manifest:
        return render_envelope(
            op_dossier_manifest(args.run, template=args.template, staged=args.staged)
        )
    if args.approve_manifest:
        return render_envelope(op_dossier_approve_manifest(args.run, args.reviewer))
    if args.pdf:
        return render_envelope(op_dossier_pdf(args.run, args.range_id, staged=args.staged))
    return render_envelope(
        op_dossier_approve_pdf(
            args.run,
            args.range_id,
            args.start,
            args.end,
            args.template,
            staged=args.staged,
            pdf_path=args.pdf_path,
            reviewer=args.reviewer,
        )
    )


def _cmd_discover(args: argparse.Namespace) -> int:
    return render_envelope(op_discover(args.run, args.dxf, args.region, assign=args.assign))


def _cmd_pdf(args: argparse.Namespace) -> int:
    """kcs pdf: route to exactly one PDF/image ingest op (D-01..D-14)."""
    if args.pages:
        return render_envelope(op_pdf_pages(args.run, args.source))
    if args.draft:
        return render_envelope(
            op_pdf_raster_draft(args.run, args.section, args.drafts, args.proposer)
        )
    if args.edit:
        return render_envelope(
            op_pdf_geometry_propose(
                args.run, None, 0, None, None, section=args.section, edit=args.edit
            )
        )
    if args.region:
        return render_envelope(op_pdf_regions(args.run, args.source, args.page, args.rect))
    if args.join:
        return render_envelope(op_pdf_join(args.run, args.source, args.page, args.rect, args.ids))
    if args.primary:
        return render_envelope(op_pdf_select_primary(args.run, args.ids, section=args.section))
    if args.calibrate:
        return render_envelope(
            op_pdf_calibration_propose(
                args.run,
                args.source,
                args.page,
                args.section,
                args.rect,
                args.anchors,
                external=args.external,
                locator=args.locator,
                kind=args.kind,
                station=args.station,
            )
        )
    if args.approve_calibration:
        return render_envelope(
            op_pdf_calibration_approve(args.run, args.section, reviewer=args.reviewer)
        )
    if args.reject_calibration:
        return render_envelope(
            op_pdf_reject(
                args.run, args.section, args.reason, reviewer=args.reviewer, driver="cli"
            )
        )
    if args.paths:
        return render_envelope(op_pdf_paths(args.run, args.source, args.page, args.rect))
    if args.geometry:
        return render_envelope(
            op_pdf_geometry_propose(
                args.run,
                args.source,
                args.page,
                args.rect,
                args.picks,
                section=args.section,
                station=args.station,
                lobes=args.lobes,
            )
        )
    if args.approve_geometry:
        return render_envelope(
            op_pdf_geometry_approve(
                args.run, args.section, reviewer=args.reviewer, lobes=args.lobes
            )
        )
    return render_envelope(op_pdf_volume(args.run, args.start, args.end, series=args.series))


def _cmd_confirm(args: argparse.Namespace) -> int:
    return render_envelope(op_confirm(args.run, args.summary))


def _cmd_culvert(args: argparse.Namespace) -> int:
    """kcs culvert: route to exactly one culvert evidence op (Phase 09,
    MAP-05, MAP-06, PDF-02, PDF-03)."""
    if args.inventory:
        return render_envelope(op_culvert_inventory(args.run, args.source))
    if args.xlsx:
        return render_envelope(
            op_culvert_xlsx_read(args.run, args.source, sheet=args.sheet)
        )
    if args.propose_scope:
        return render_envelope(op_culvert_scope_propose(args.run))
    if args.approve_scope:
        return render_envelope(
            op_culvert_scope_approve(
                args.run,
                args.reviewer,
                args.component,
                include_ids=args.include_ids,
                exclude_ids=args.exclude_ids,
            )
        )
    if args.region:
        return render_envelope(
            op_culvert_region_propose(
                args.run, args.source, args.page, args.rect, region_id=args.region_id
            )
        )
    if args.keep_region or args.drop_region:
        return render_envelope(
            op_culvert_region_decide(
                args.run, args.region_id, "keep" if args.keep_region else "drop"
            )
        )
    if args.propose_grid:
        return render_envelope(op_culvert_grid_propose(args.run, args.region_id))
    if args.edit_grid:
        return render_envelope(
            op_culvert_grid_edit(args.run, args.grid_id, args.edits)
        )
    if args.propose:
        return render_envelope(
            op_culvert_propose(
                args.run, args.source, args.page, args.rect, region_id=args.region_id
            )
        )
    if args.approve_extract:
        return render_envelope(
            op_culvert_extract_approve(
                args.run, args.evidence_id, args.reviewer, field_ids=args.field_ids
            )
        )
    if args.reject:
        return render_envelope(
            op_culvert_reject(args.run, args.evidence_id, args.reason, reviewer=args.reviewer)
        )
    if args.batch_edit:
        return render_envelope(op_culvert_edit(args.run, args.evidence_id, args.patches))
    if args.propose_convention:
        return render_envelope(op_culvert_convention_propose(args.run, args.evidence_id))
    if args.approve_convention:
        return render_envelope(
            op_culvert_convention_approve(args.run, args.evidence_id, args.reviewer)
        )
    if args.convention_units:
        return render_envelope(
            op_culvert_convention_units(
                args.run, args.region_id or args.evidence_id, args.units
            )
        )
    if args.approve_operand:
        return render_envelope(
            op_culvert_operand_approve(
                args.run, args.evidence_id, args.reviewer, field_ids=args.field_ids
            )
        )
    if args.takeoff_propose:
        return render_envelope(op_culvert_takeoff_propose(args.run, args.bindings))
    if args.takeoff_compute:
        return render_envelope(op_culvert_takeoff_compute(args.run))
    if args.takeoff_approve:
        return render_envelope(
            op_culvert_takeoff_approve(args.run, args.scope_id, args.reviewer)
        )
    if args.takeoff_edit:
        return render_envelope(op_culvert_takeoff_edit(args.run, args.patches))
    if args.takeoff_exclusions:
        return render_envelope(op_culvert_takeoff_exclusions(args.run, args.items))
    if args.rule_propose:
        return render_envelope(
            op_culvert_rule_propose(args.run, args.kind, rules=args.rules)
        )
    if args.rule_discover_kgm:
        return render_envelope(op_culvert_rule_discover_kgm(args.run))
    if args.rule_approve:
        return render_envelope(
            op_culvert_rule_approve(args.run, args.kind, args.reviewer)
        )
    if args.ocr_propose:
        return render_envelope(
            op_culvert_ocr_propose(
                args.run, args.region_id, tessdata_dir=args.tessdata_dir, dpi=args.dpi
            )
        )
    if args.reconcile_propose:
        return render_envelope(op_culvert_reconcile_propose(args.run))
    if args.reconcile_approve:
        return render_envelope(
            op_culvert_reconcile_approve(
                args.run, args.group_id, args.reviewer, row_ids=args.row_ids
            )
        )
    if args.reconcile_adjust:
        return render_envelope(
            op_culvert_reconcile_adjust(
                args.run,
                args.row_id,
                args.value,
                args.reviewer,
                note=args.note or "",
                role=args.role or "display_only",
            )
        )
    if args.purchase_compute:
        return render_envelope(op_culvert_purchase_compute(args.run))
    if args.reference_close:
        return render_envelope(op_culvert_reference_close(args.run, args.reviewer))
    if args.reference_verify:
        return render_envelope(op_culvert_reference_verify(args.run))
    if args.output_build:
        return render_envelope(op_culvert_output_build(args.run))
    if args.output_export:
        return render_envelope(op_culvert_output_export(args.run, args.export_id))
    if args.output_release:
        return render_envelope(
            op_culvert_output_release(
                args.run, args.export_id, args.reviewer, driver="cli"
            )
        )
    if args.ocr_switch:
        return render_envelope(op_culvert_ocr_switch_propose(args.run, args.region_id))
    if args.ocr_grid:
        return render_envelope(
            op_culvert_ocr_grid_propose(
                args.run, args.region_id, tessdata_dir=args.tessdata_dir, dpi=args.dpi
            )
        )
    return render_envelope(op_culvert_edit(args.run, args.evidence_id, args.patches))


def _cmd_pipe(args: argparse.Namespace) -> int:
    """kcs pipe: source images, proposal DRAFT, or existing human-gated routes."""
    if args.prepare_vision or args.vision_draft:
        if args.run or args.workspace is None:
            return render_envelope(envelope("error", errors=[
                "vision operations require explicit --workspace and no --run"
            ]))
        if args.prepare_vision:
            if not all((args.source, args.cache, args.packet, args.page)):
                return render_envelope(envelope("error", errors=[
                    "--prepare-vision requires --source, --cache, --packet and repeatable --page"
                ]))
            return render_envelope(op_pipe_vision_prepare(
                args.source, args.cache, args.packet, args.page, root=args.workspace_root, dpi=args.dpi
            ))
        if not all((args.packet, args.proposals, args.xlsx, args.evidence)):
            return render_envelope(envelope("error", errors=[
                "--vision-draft requires --packet, --proposals JSON file, --xlsx and --evidence"
            ]))
        return render_envelope(op_pipe_vision_draft(
            args.packet, args.proposals, args.xlsx, args.evidence, root=args.workspace_root
        ))
    if args.extract_pdf:
        if args.run:
            return render_envelope(envelope("error", errors=["--run is not allowed with --extract-pdf"]))
        if args.workspace is None:
            return render_envelope(envelope("error", errors=["--extract-pdf requires explicit --workspace"]))
        if not all((args.source, args.xlsx, args.evidence, args.cache)):
            return render_envelope(envelope("error", errors=["--extract-pdf requires --source PDF, --xlsx, --evidence and --cache"]))
        return render_envelope(
            op_pipe_extract_pdf(
                args.source, args.xlsx, args.evidence, args.cache, root=args.workspace_root
            )
        )
    if args.order_from_reference:
        if args.run:
            return render_envelope(envelope("error", errors=["--run is not allowed with --order-from-reference"]))
        if args.workspace is None:
            return render_envelope(envelope("error", errors=["--order-from-reference requires explicit --workspace"]))
        if not args.reference or not args.source or not args.xlsx:
            return render_envelope(envelope("error", errors=["--order-from-reference requires --reference, --source PDF and --xlsx output"]))
        return render_envelope(
            op_pipe_ordering(
                args.reference, args.source, args.xlsx,
                root=args.workspace_root, profile=args.profile,
            )
        )
    if args.catalog:
        if not args.source or not args.xlsx:
            return render_envelope(
                envelope("error", errors=["--catalog requires --source and --xlsx"])
            )
        return render_envelope(
            op_pipe_catalog(args.source, args.xlsx, root=args.workspace_root)
        )
    if not args.run:
        return render_envelope(
            envelope("error", errors=["--run is required unless --catalog"])
        )
    if args.scan:
        if not args.source:
            return render_envelope(
                envelope(
                    "error",
                    errors=["--scan requires --source (a source recorded by kcs start, D-08)"],
                )
            )
        return render_envelope(op_pipe_scan(args.run, args.source))
    if args.rows is not None:
        return render_envelope(op_pipe_rows(args.run, args.rows))
    return render_envelope(op_pipe_volume(args.run))


def _cmd_ocr(args: argparse.Namespace) -> int:
    """kcs ocr --status / --setup: the live OCR capability diagnostic (PDF-08,
    D-09) and the permissioned per-user tessdata install support (D-09..D-12).
    Prints the full five-key envelope JSON — the diagnostic payload IS the
    deliverable — with the same exit contract as kcs pending."""
    if args.setup:
        env = op_ocr_setup(confirm=args.confirm, tessdata_dir=args.tessdata_dir)
        print(json.dumps(env, ensure_ascii=False, indent=2))
        return _envelope_exit_code(env["status"])
    env = op_ocr_status(args.tessdata_dir)
    print(json.dumps(env, ensure_ascii=False, indent=2))
    return _envelope_exit_code(env["status"])


def _cmd_cham(args: argparse.Namespace) -> int:
    """Count TimeMark trips after validating the workspace and sidecar paths."""
    try:
        day = workspace_paths.validate_cham_day(args.workspace_root, args.day)
    except workspace_paths.WorkspaceError as exc:
        return render_envelope(envelope("error", errors=exc.errors))

    from kcs_cli import cham

    try:
        return cham.run(day)
    except cham.OcrError as exc:
        print(str(exc), file=sys.stderr)
        return 1


def _cmd_areas(args: argparse.Namespace) -> int:
    return render_envelope(op_areas(args.run))


def _cmd_eval(args: argparse.Namespace) -> int:
    """kcs eval --run DIR --catalog | --report | --designate | --gold-sheet |
    --lock: the independent-acceptance adapters (EVAL-01, D-01, D-02, D-04, D-09,
    D-10). Each calls the SAME op the matching MCP eval_* tool calls — no
    recompute and no second rule set in the adapter."""
    if args.catalog:
        return render_envelope(op_eval_catalog(args.run))
    if args.designate:
        return render_envelope(
            op_eval_designate(args.run, [str(p) for p in args.source or []], args.group)
        )
    if args.gold_sheet:
        return render_envelope(op_eval_gold_sheet(args.run, args.output))
    if args.lock:
        return render_envelope(op_eval_lock(args.run, args.reviewer))
    if args.score:
        return render_envelope(op_eval_score(args.run))
    if args.host_log:
        return render_envelope(op_eval_host_log(args.run, args.db))
    if args.parity_table:
        return render_envelope(op_eval_parity(args.run))
    return render_envelope(op_eval_report(args.run))


def _cmd_repair(args: argparse.Namespace) -> int:
    if args.propose:
        return render_envelope(op_repair_propose(args.run, args.section))
    if args.reject:
        return render_envelope(
            op_repair_reject(args.run, args.proposal_id, path=args.path, reason=args.reason)
        )
    return render_envelope(op_repair_accept(args.run, args.proposal_id))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kcs")
    parser.add_argument(
        "--workspace", type=Path, help="job workspace (before the subcommand)"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_start = sub.add_parser("start", help="start a new immutable run")
    p_start.add_argument("--source", action="append", required=True, type=Path)
    p_start.add_argument("--label")
    p_start.add_argument("--role")
    p_start.add_argument("--station", action="append")
    p_start.add_argument(
        "--resolve-station",
        action="append",
        metavar="ORIG=METRES",
        help="explicit metre value for an Ambiguous or NamedPeg station; repeatable",
    )
    p_start.set_defaults(func=_cmd_start)

    p_ps = sub.add_parser("parse-station", help="parse a station string")
    p_ps.add_argument("text")
    p_ps.set_defaults(func=_cmd_parse_station)

    p_check = sub.add_parser("check", help="verify recorded sources are unchanged")
    p_check.add_argument("--run", required=True, help="run dir path or run_id under workspace/runs/")
    p_check.set_defaults(func=_cmd_check)

    p_verify = sub.add_parser(
        "verify", help="verify the run against both committed golden fixtures"
    )
    p_verify.add_argument("--run", required=True, help="run dir path or run_id under workspace/runs/")
    p_verify.set_defaults(func=_cmd_verify)

    p_audit = sub.add_parser("audit", help="build the audit pack from persisted run artifacts")
    p_audit.add_argument("--run", required=True, help="run dir path or run_id under workspace/runs/")
    p_audit.set_defaults(func=_cmd_audit)

    p_ingest = sub.add_parser("ingest", help="ingest a tidy tabular source into the run")
    p_ingest.add_argument("--run", required=True, help="run dir path or run_id under workspace/runs/")
    p_ingest.add_argument("--source", required=True, type=Path)
    p_ingest.add_argument("--sheet")
    p_ingest.add_argument("--station-col", required=True)
    p_ingest.add_argument(
        "--area",
        action="append",
        required=True,
        metavar="ALIAS=COL",
        help="area column mapping; repeatable",
    )
    p_ingest.set_defaults(func=_cmd_ingest)

    p_volume = sub.add_parser("volume", help="compute AEA volumes for a chainage range")
    p_volume.add_argument("--run", required=True, help="run dir path or run_id under workspace/runs/")
    p_volume.add_argument("--start", required=True)
    p_volume.add_argument("--end", required=True)
    p_volume.add_argument(
        "--series",
        action="append",
        metavar="ALIAS",
        help="area alias to compute; repeatable, default all ingested aliases",
    )
    p_volume.set_defaults(func=_cmd_volume)

    p_remaining = sub.add_parser("remaining", help="reconstruct nền-only remaining quantities")
    p_remaining.add_argument("--run", required=True, help="run dir path or run_id under workspace/runs/")
    p_remaining.add_argument("--map", required=True, type=Path, help="UTF-8 JSON column-role map")
    p_remaining.add_argument(
        "--k-region",
        action="append",
        required=True,
        metavar="REGION_ID",
        help="selected approved k_region area id; repeatable",
    )
    p_remaining.add_argument(
        "--k-areas",
        type=Path,
        help="JSON object region_id -> string Decimal; default load approved "
        "k_region areas from areas.json",
    )
    p_remaining.add_argument(
        "--finalize",
        action="store_true",
        help="require an approved overrun token before writing volume",
    )
    p_remaining.add_argument("--start", help="range start; also computes AEA")
    p_remaining.add_argument("--end", help="range end; also computes AEA")
    p_remaining.set_defaults(func=_cmd_remaining)

    p_lift = sub.add_parser("lift", help="generate/preview/approve/commit a K95/K98 lift cut")
    p_lift.add_argument("--run", required=True, help="run dir path or run_id under workspace/runs/")
    p_lift.add_argument(
        "--section",
        action="append",
        metavar="SECTION_ID",
        help="section id(s), e.g. sec-30087; repeatable, used for --approve-section"
        " and (optionally) the --commit target list",
    )
    action = p_lift.add_mutually_exclusive_group(required=True)
    action.add_argument(
        "--preview", action="store_true", help="write previews/{section_id}.json + .dxf"
    )
    action.add_argument(
        "--approve-section", action="store_true", help="approve one section's preview"
    )
    action.add_argument("--approve-range", action="store_true", help="approve the whole range gate")
    action.add_argument(
        "--commit", action="store_true", help="write commit.json after all gates pass"
    )
    p_lift.add_argument("--range-id", help="range id; required with --approve-range/--commit")
    p_lift.add_argument(
        "--output", type=Path, help="output DWG path (under the run, .dwg); --commit"
    )
    p_lift.add_argument("--override", type=Path, help="JSON section override merged before preview")
    p_lift.add_argument(
        "--reviewer", default=None, help="reviewer name for approval tokens (required)"
    )
    p_lift.add_argument(
        "--envelope-json", type=Path, help="JSON list of [x,y] rings (--preview only)"
    )
    p_lift.add_argument("--upper-ref", help="upper reference elevation (Decimal string)")
    p_lift.add_argument("--centerline", help="centerline x (Decimal string)")
    p_lift.add_argument("--reference-confirmed", action="store_true")
    p_lift.add_argument("--centerline-confirmed", action="store_true")
    p_lift.set_defaults(func=_cmd_lift)

    p_discover = sub.add_parser("discover", help="propose sections in a CAD region")
    p_discover.add_argument("--run", required=True, help="run dir path or run_id under workspace/runs/")
    p_discover.add_argument("--dxf", required=True, type=Path, help="working DXF path")
    p_discover.add_argument("--region", required=True, help="xmin,ymin,xmax,ymax")
    p_discover.add_argument(
        "--assign",
        type=Path,
        help="path to a JSON object handle->section_id; copied into run_dir/assignments.json",
    )
    p_discover.set_defaults(func=_cmd_discover)

    p_confirm = sub.add_parser("confirm", help="confirm one complete section summary")
    p_confirm.add_argument("--run", required=True, help="run dir path or run_id under workspace/runs/")
    p_confirm.add_argument("--section", required=True, help="section id, e.g. sec-30620")
    p_confirm.add_argument("--summary", required=True, type=Path, help="input summary JSON")
    p_confirm.set_defaults(func=_cmd_confirm)

    p_areas = sub.add_parser("areas", help="compute per-section per-kind areas")
    p_areas.add_argument("--run", required=True, help="run dir path or run_id under workspace/runs/")
    p_areas.add_argument("--section", help="section id; default all confirmed sections")
    p_areas.set_defaults(func=_cmd_areas)

    p_repair = sub.add_parser("repair", help="propose, accept, or reject a repair")
    p_repair.add_argument("--run", required=True, help="run dir path or run_id under workspace/runs/")
    p_repair.add_argument("--proposal-id", help="required with --accept or --reject")
    accept_reject = p_repair.add_mutually_exclusive_group(required=True)
    accept_reject.add_argument("--accept", action="store_true", help="apply the proposal")
    accept_reject.add_argument("--reject", action="store_true", help="reject the proposal")
    accept_reject.add_argument(
        "--propose", action="store_true", help="persist repairs.json for one section"
    )
    p_repair.add_argument("--section", help="section id; required with --propose")
    p_repair.add_argument("--reason", help="required with --reject")
    p_repair.add_argument(
        "--path",
        choices=["exclude", "repick"],
        default="exclude",
        help="reject path; default exclude",
    )
    p_repair.set_defaults(func=_cmd_repair)

    p_dossier = sub.add_parser("dossier", help="export KCS dossier artifacts")
    p_dossier.add_argument("--run", required=True, help="run dir path or run_id under workspace/runs/")
    dossier_action = p_dossier.add_mutually_exclusive_group(required=True)
    dossier_action.add_argument(
        "--checking", action="store_true", help="write the per-station checking workbook (xlsx)"
    )
    dossier_action.add_argument(
        "--select",
        action="store_true",
        help="select the matching K95/K98 template (fingerprint-gated)",
    )
    dossier_action.add_argument(
        "--fill",
        action="store_true",
        help="clone+fill the matching template into dossier/staging (cell-diff gated)",
    )
    dossier_action.add_argument(
        "--manifest", action="store_true", help="build the ordered print manifest (macro print set)"
    )
    dossier_action.add_argument(
        "--approve-manifest",
        action="store_true",
        help="approve the current print_manifest.json (content-bound)",
    )
    dossier_action.add_argument(
        "--pdf",
        action="store_true",
        help="export the staged combined print-set PDF (gated on approvals)",
    )
    dossier_action.add_argument(
        "--approve-pdf",
        action="store_true",
        help="approve the staged PDF then promote the XLSM/PDF pair",
    )
    p_dossier.add_argument("--start", help="chainage range start")
    p_dossier.add_argument("--end", help="chainage range end")
    p_dossier.add_argument("--k-class", choices=["K95", "K98"], help="K class")
    p_dossier.add_argument("--range-id", help="range id; required with --fill/--pdf/--approve-pdf")
    p_dossier.add_argument(
        "--templates", type=Path, help="workspace template search root (default run workspace)"
    )
    p_dossier.add_argument(
        "--template",
        type=Path,
        help="explicit template path (--select/--fill/--manifest/--approve-pdf)",
    )
    p_dossier.add_argument(
        "--draft",
        action="store_true",
        help="force DRAFT marking; default auto when the run is unresolved",
    )
    p_dossier.add_argument(
        "--staged", type=Path, help="staged .xlsm path (default latest under dossier/staging)"
    )
    p_dossier.add_argument(
        "--pdf-path", type=Path, help="staged .pdf path (--approve-pdf; default latest)"
    )
    p_dossier.add_argument(
        "--reviewer", default=None, help="reviewer name for approval tokens (required)"
    )
    p_dossier.set_defaults(func=_cmd_dossier)

    p_pdf = sub.add_parser(
        "pdf", help="PDF/image ingest: pages, regions, calibration, paths, geometry, volume"
    )
    p_pdf.add_argument("--run", required=True, help="run dir path or run_id under workspace/runs/")
    pdf_action = p_pdf.add_mutually_exclusive_group(required=True)
    pdf_action.add_argument("--pages", action="store_true", help="list pages + thumbnails (D-01)")
    pdf_action.add_argument(
        "--region", action="store_true", help="mark a region rectangle on one page (D-02)"
    )
    pdf_action.add_argument(
        "--draft",
        action="store_true",
        help="register Antigravity raster point drafts, untrusted until geometry "
        "approval (D-10); needs --section, --drafts, --proposer",
    )
    pdf_action.add_argument(
        "--edit",
        help="line-point edit payload JSON {role, add, delete, change} on --section; "
        "stale-dates the geometry approval only (D-11)",
    )
    pdf_action.add_argument(
        "--join",
        action="store_true",
        help="inspect several fragment ids as ONE logical line in --ids order; gaps "
        "route through the repair flow, no invented vertex (D-12)",
    )
    pdf_action.add_argument(
        "--primary",
        action="store_true",
        help="name the primary section for a canonical station; others become excluded "
        "references (D-04); needs --section and --ids <canonical>",
    )
    pdf_action.add_argument(
        "--calibrate",
        action="store_true",
        help="derive the section-local calibration proposal (D-05..D-08)",
    )
    pdf_action.add_argument(
        "--approve-calibration",
        action="store_true",
        help="approve the persisted calibration proposal (D-14 step 1)",
    )
    pdf_action.add_argument(
        "--reject-calibration",
        action="store_true",
        help="record the rejection as an append-only decision row with --reason "
        "and --reviewer (D-04)",
    )
    pdf_action.add_argument(
        "--paths", action="store_true", help="candidate vector paths in a region (D-09)"
    )
    pdf_action.add_argument(
        "--geometry", action="store_true", help="normalize picks into a summary proposal (D-13)"
    )
    pdf_action.add_argument(
        "--approve-geometry",
        action="store_true",
        help="approve the geometry proposal, units_confirmed=True (D-14 step 2)",
    )
    pdf_action.add_argument(
        "--volume", action="store_true", help="AEA volume over confirmed PDF sections"
    )
    p_pdf.add_argument("--source", type=Path, help="PDF/image source path (read-only)")
    p_pdf.add_argument("--page", type=int, default=0, help="page index, 0-based")
    p_pdf.add_argument("--rect", help="region rect xmin,ymin,xmax,ymax in page space")
    p_pdf.add_argument("--section", help="section id, e.g. pdf-p0-30620")
    p_pdf.add_argument(
        "--station", help="explicit station text (a scan without words proposes none, D-03)"
    )
    p_pdf.add_argument(
        "--anchors",
        help="calibration anchors JSON: h, real_distance, v, real_delta, tim, datum, datum_elev",
    )
    p_pdf.add_argument(
        "--external",
        type=Path,
        help="external document path carrying an unreadable dimension value "
        "(--calibrate; must be a recorded run source, D-08)",
    )
    p_pdf.add_argument("--locator", help="page/cell locator of the external value (D-08)")
    p_pdf.add_argument(
        "--kind",
        help="external measure kind: horizontal_distance or vertical_delta (D-08)",
    )
    p_pdf.add_argument(
        "--picks", help="path picks JSON: list of {path_id, role, confidence} (D-09)"
    )
    p_pdf.add_argument(
        "--lobes",
        help="comma-separated confirmed lobe ids from the geometry proposal "
        "(--geometry/--approve-geometry; D-13, G-07-2)",
    )
    p_pdf.add_argument(
        "--drafts", help="raster drafts JSON: list of {line_id, points, confidence} (D-10)"
    )
    p_pdf.add_argument("--proposer", default=None, help="who proposed the raster drafts (D-10)")
    p_pdf.add_argument(
        "--ids",
        help="comma-separated ids: fragment path ids for --join, canonical station id "
        "for --primary",
    )
    p_pdf.add_argument("--start", help="range start (--volume)")
    p_pdf.add_argument("--end", help="range end (--volume)")
    p_pdf.add_argument(
        "--series", action="append", help="area kind to compute; repeatable (--volume)"
    )
    p_pdf.add_argument(
        "--reviewer", default=None, help="reviewer name for approval tokens (required)"
    )
    p_pdf.add_argument(
        "--reason", help="rejection reason (--reject-calibration; required, D-04)"
    )
    p_pdf.set_defaults(func=_cmd_pdf)

    p_culvert = sub.add_parser(
        "culvert",
        help="culvert evidence (Phase 09), takeoff (Phase 11) and reconciliation/"
        "output (Phase 12): propose fields, extract-approve, reject, edit, "
        "propose/compute/approve/edit takeoff lines, list exclusions, "
        "propose/approve/discover rule tables, propose reconciliation rows and "
        "build the DRAFT quantity workbook",
    )
    p_culvert.add_argument("--run", required=True, help="run dir path or run_id under workspace/runs/")
    culvert_action = p_culvert.add_mutually_exclusive_group(required=True)
    culvert_action.add_argument(
        "--inventory",
        action="store_true",
        help="classify every page of --source into run/culvert/pages.json "
        "(vector_text/vector_path/image_table/mixed/image_or_scan/empty, PDF-02)",
    )
    culvert_action.add_argument(
        "--xlsx",
        action="store_true",
        help="read one recorded XLSX source (--source, optional --sheet) as "
        "per-cell evidence: value/formula/cached distinguished, Tokenizer "
        "operands, header role proposals and cause-grouped issues "
        "(ING-08, D-08..D-12); never saves or recalculates (D-10)",
    )
    culvert_action.add_argument(
        "--propose-scope",
        action="store_true",
        help="propose the per-component scope from pages.json and recorded "
        "xlsx/xlsm sheets; foreign identity stays suspect (PDF-03, D-01, D-02)",
    )
    culvert_action.add_argument(
        "--approve-scope",
        action="store_true",
        help="confirm ONE component (--component) with --reviewer and explicit "
        "--include-ids/--exclude-ids; other components stay unconfirmed (D-04)",
    )
    culvert_action.add_argument(
        "--propose",
        action="store_true",
        help="propose evidence fields from vector PDF words in --rect, or through "
        "a kept --region-id (D-03)",
    )
    culvert_action.add_argument(
        "--region",
        action="store_true",
        help="propose one region from --rect (render space) with a preview PNG "
        "under run/culvert/regions; a whole-page rect stays pending (D-03)",
    )
    culvert_action.add_argument(
        "--keep-region",
        action="store_true",
        help="mark --region-id kept so detail extract may use it (D-03)",
    )
    culvert_action.add_argument(
        "--drop-region",
        action="store_true",
        help="mark --region-id dropped; nothing already extracted is deleted (D-03)",
    )
    culvert_action.add_argument(
        "--approve-extract",
        action="store_true",
        help="approve the persisted extract proposal with --reviewer and --field-ids "
        "(MAP-05, D-14); a grid_id approves its cell ids (PDF-05)",
    )
    culvert_action.add_argument(
        "--propose-grid",
        action="store_true",
        help="propose the vector table grid of a kept --region-id: row/col cells "
        "with per-cell locators plus title/unit rows (PDF-05, D-05)",
    )
    culvert_action.add_argument(
        "--edit-grid",
        action="store_true",
        help="apply --edits (JSON list: split/merge/reassign) to --grid-id; the "
        "grid JSON is rewritten so prior tokens go stale (D-06, MAP-06)",
    )
    culvert_action.add_argument(
        "--reject",
        action="store_true",
        help="record the refusal with --reason and --reviewer (MAP-05, D-04)",
    )
    culvert_action.add_argument(
        "--edit",
        action="store_true",
        help="rewrite --patches (JSON object, keys value/raw/status/conflict_group) "
        "on --evidence-id; no token, stale-dates prior ones (MAP-06, D-16)",
    )
    culvert_action.add_argument(
        "--batch-edit",
        action="store_true",
        help="apply --patches (JSON LIST of {id, op: set_value|set_raw|drop|"
        "set_conflict_group, payload}) to --evidence-id: every id validated "
        "first, before/after preview, no token (D-15, D-16, MAP-06)",
    )
    culvert_action.add_argument(
        "--propose-convention",
        action="store_true",
        help="propose the per-region/column convention table for --evidence-id: "
        "unit, decimal/grouping marks, diameter symbol (PDF-06, D-13)",
    )
    culvert_action.add_argument(
        "--approve-convention",
        action="store_true",
        help="confirm the convention table with --reviewer: approves NO value, "
        "no extract/operand row (PDF-06, D-13, MAP-05)",
    )
    culvert_action.add_argument(
        "--convention-units",
        action="store_true",
        help="record the engineer's UNIT on the stored convention table of "
        "--region-id (or --evidence-id) from --units (JSON list of "
        "{column_id, unit}, or one unit name for a single-column table): every "
        "unit must be in the closed CONVENTION_UNITS set and every column_id "
        "must exist, otherwise nothing is written; the table is rewritten with "
        "a before/after preview and no approval is recorded (D-13, MAP-06)",
    )
    culvert_action.add_argument(
        "--approve-operand",
        action="store_true",
        help="approve operand reading of --field-ids on an extract-confirmed "
        "--evidence-id with --reviewer; gated on a confirmed convention "
        "(PDF-06, D-14, D-16)",
    )
    culvert_action.add_argument(
        "--takeoff-propose",
        action="store_true",
        help="propose the takeoff line groups from --bindings (JSON list of "
        "{scope_id, material, component, formula, roles}): the formula is one of "
        "the named set over role-bearing operands and a proposal approves nothing "
        "(CUL-01, D-01, D-11)",
    )
    culvert_action.add_argument(
        "--takeoff-compute",
        action="store_true",
        help="compute the takeoff lines over approved operands into "
        "run/culvert/takeoff/results.json; without an approved rounding table the "
        "values stay full-precision and flagged chưa chốt with no final total "
        "(CUL-01, CUL-07, D-14)",
    )
    culvert_action.add_argument(
        "--takeoff-approve",
        action="store_true",
        help="approve ONE takeoff line group --scope-id with --reviewer; every "
        "other group stays pending and one approve never completes the culvert "
        "(D-16)",
    )
    culvert_action.add_argument(
        "--takeoff-edit",
        action="store_true",
        help="batch-edit the takeoff line groups with --patches (JSON list of "
        "{scope_id, op: set_role|set_formula|set_note|set_dot_ids|drop, payload}); "
        "every patch is validated first and a rewritten group re-hashes its own "
        "culvert_takeoff token (D-15, MAP-06)",
    )
    culvert_action.add_argument(
        "--takeoff-exclusions",
        action="store_true",
        help="list identities observed in the dossier that are NOT culvert "
        "geometry from --items (JSON list of {identity, status, locator, note}) "
        "into run/culvert/takeoff/exclusions.json; each is a state with its "
        "source locator, omitted from every total and never a 0 (CUL-08, D-16)",
    )
    culvert_action.add_argument(
        "--rule-propose",
        action="store_true",
        help="propose the --kind rule table (kgm/conversion/rounding); for "
        "rounding without --rules the D-13 survey of the persisted evidence store "
        "IS the proposal and selects no places or mode (D-07, D-12, D-13)",
    )
    culvert_action.add_argument(
        "--rule-discover-kgm",
        action="store_true",
        help="D-07 discovery: pair every diameter cell with the numeric cell "
        "beside it in the persisted run/culvert/xlsx records and propose "
        "run/culvert/rules/kgm.json with source locators; a discovered table is "
        "never approved here, no standard weight is substituted and an empty "
        "scan proposes no row (CUL-05)",
    )
    culvert_action.add_argument(
        "--rule-approve",
        action="store_true",
        help="approve the --kind rule table with --reviewer; a later edit "
        "stale-dates it and every dependent line (D-07, D-12, D-13, MAP-06)",
    )
    culvert_action.add_argument(
        "--reconcile-propose",
        action="store_true",
        help="propose the identity-keyed BVTC/bóc tách reconciliation rows into "
        "run/culvert/reconcile/rows.json: two sides with their locators, the "
        "exact difference and a status per line (REC-01, D-01). Pairing is a "
        "proposal — this never approves a group, and a missing side stays empty "
        "rather than 0 (D-16)",
    )
    culvert_action.add_argument(
        "--reconcile-approve",
        action="store_true",
        help="approve ONE reconcile group (--group-id, official --reviewer) into "
        "approvals.json: the token content-hashes that group's slice of rows.json, "
        "so editing any member stale-dates the group and only that group (REC-02, "
        "D-04). --row-ids keeps only the rows the engineer names; a row left out "
        "is deselected, stays pending and leaves the hash",
    )
    culvert_action.add_argument(
        "--reconcile-adjust",
        action="store_true",
        help="record an approved adjustment in its own column on ONE named row "
        "(--row-id + --value; optional --role/--note, REC-02, D-03): rows.json is "
        "rewritten and takeoff results are never touched. This is an edit — no "
        "ledger row is appended (D-11)",
    )
    culvert_action.add_argument(
        "--purchase-compute",
        action="store_true",
        help="compute the purchase/order quantities into "
        "run/culvert/reconcile/purchase.json (DOC-05): one row per "
        "material/spec/unit/basis group over the CONFIRMED reconcile scope, with "
        "the loss allowance, the commercial stock length and the rounding read "
        "from the approved --kind purchase rule table. A missing decision field "
        "or a demand row that cannot be attributed to exactly one approved rule "
        "stays pending and names why — nothing is defaulted to 0 %%, to a bar "
        "length or to ROUNDUP, and there is no skip flag (D-05..D-08)",
    )
    culvert_action.add_argument(
        "--reference-close",
        action="store_true",
        help="close the ONE versioned reference set of the whole mandatory scope "
        "into run/culvert/reference.json (REC-03, D-13): every mandatory row needs "
        "both sides, a currently effective group decision, a locator-bearing "
        "expected and a source sha256, so a set that is missing anything is "
        "rewritten as `preparing` with the blockers instead of closing a part and "
        "calling it the culvert's golden. Needs --reviewer (D-14). This is D-15 "
        "STEP 1: it licenses no file and never writes a release token",
    )
    culvert_action.add_argument(
        "--reference-verify",
        action="store_true",
        help="compare the closed reference set with what the run displays now "
        "(REC-03): the first divergent row (expected vs displayed, or a pinned "
        "source sha that moved) fails and names the row, the values and the "
        "locator. A set that is not closed reports paused with its blockers",
    )
    culvert_action.add_argument(
        "--output-build",
        action="store_true",
        help="build the quantity + reconciliation workbook (DOC-04) as a NEW "
        ".xlsx under run/culvert/output/staging/<export_id>/; it stays DRAFT "
        "(page header, banner row, Chưa giải sheet) while any culvert condition "
        "is unresolved and reports paused — there is no skip flag (DOC-07, D-16)",
    )
    culvert_action.add_argument(
        "--output-export",
        action="store_true",
        help="export the staged workbooks of ONE --export-id to PDF through "
        "Excel COM (SaveAs FileFormat 57) and read each PDF back with pymupdf "
        "against the workbook it came from — DRAFT marker, Chưa giải list and an "
        "identity token. An existing pdf is refused and nothing is promoted: the "
        "release gate is its own step (DOC-06, DOC-07, D-15)",
    )
    culvert_action.add_argument(
        "--output-release",
        action="store_true",
        help="release the WHOLE staged set of ONE --export-id (run/culvert/"
        "output/staging/<export_id>/) as the accepted set: both workbooks and "
        "both PDFs are re-hashed against what the export recorded, the audit the "
        "set will carry must already be acceptable, and the refusals of a "
        "reference set that is not closed, a missing or stale purchase rule, any "
        "pending purchase group and a member whose bytes moved are named in one "
        "paused envelope — no partial set is ever promoted and an accepted set is "
        "never overwritten. This is D-15 STEP 2 and needs --reviewer (D-14): a "
        "closed reference set licenses no file, and there is no skip flag",
    )
    culvert_action.add_argument(
        "--ocr-propose",
        action="store_true",
        help="OCR label proposals from a kept --region-id (PDF-07): one "
        "proposal per recognised word with method=ocr plus the ONE D-01 "
        "light pass (readings, uncertainty reasons and the original/processed "
        "clip pair under run/culvert/ocr/); missing OCR runtime is a named "
        "error and this never installs anything (D-09)",
    )
    culvert_action.add_argument(
        "--ocr-switch",
        action="store_true",
        help="D-04 ask-first vector->OCR switch for a kept --region-id: "
        "mojibake vector words (U+FFFD) are written to a switch record and "
        "the tool ASKS before any OCR runs — no OCR here, no approve gate, "
        "no auto fallback (PDF-09, D-04)",
    )
    culvert_action.add_argument(
        "--ocr-grid",
        action="store_true",
        help="OCR table grid from a kept --region-id (PDF-07): pass-1 words "
        "grouped into rows/cols on the grids/ store with method=ocr, required "
        "per-cell uncertainty from the ONE light pass and the original "
        "extractor snapshot; holes stay empty and find_tables is never run on "
        "the raster — approve rides the existing culvert_extract gate",
    )
    p_culvert.add_argument(
        "--source",
        type=Path,
        help="source path (read-only; --propose/--inventory PDF, --xlsx XLSX)",
    )
    p_culvert.add_argument(
        "--sheet",
        help="xlsx sheet name to read (--xlsx; every sheet when omitted, ING-08)",
    )
    p_culvert.add_argument(
        "--component",
        choices=["body", "headwall", "lining", "joint", "unclassified"],
        help="scope component (--approve-scope; required, D-04)",
    )
    p_culvert.add_argument(
        "--include-ids",
        help="comma-separated scope item ids to include (--approve-scope; D-14 explicit list)",
    )
    p_culvert.add_argument(
        "--exclude-ids",
        help="comma-separated scope item ids to exclude (--approve-scope)",
    )
    p_culvert.add_argument("--page", type=int, default=0, help="page index, 0-based (--propose)")
    p_culvert.add_argument(
        "--rect", help="render-space rect xmin,ymin,xmax,ymax (--propose/--region; derotated before use)"
    )
    p_culvert.add_argument(
        "--region-id",
        help="culvert region id (--region optional auto id; --keep-region/"
        "--drop-region and --propose through a kept region require it, D-03)",
    )
    p_culvert.add_argument(
        "--grid-id",
        help="culvert grid id, one grid per kept region (--edit-grid; PDF-05)",
    )
    p_culvert.add_argument(
        "--edits",
        help='edits JSON list string, e.g. \'[{"op":"split","rows":[0]}]\' '
        "(--edit-grid; D-06)",
    )
    p_culvert.add_argument("--evidence-id", help="culvert evidence id (approve/reject/edit)")
    p_culvert.add_argument(
        "--export-id",
        default=None,
        help="the export id the build recorded (run/culvert/output/staging/"
        "<export_id>/export.json) — an export set is selected by THIS id, never "
        "by newest-file mtime (--output-export; DOC-06, Pitfall 8)",
    )
    p_culvert.add_argument(
        "--tessdata-dir",
        help="explicit tessdata directory (--ocr-propose; the per-user resolve "
        "order applies otherwise, D-09..D-11)",
    )
    p_culvert.add_argument(
        "--dpi", type=int, help="OCR render dpi (--ocr-propose; default 300)"
    )
    p_culvert.add_argument(
        "--field-ids",
        help="comma-separated field ids to approve (--approve-extract; D-14 explicit list)",
    )
    p_culvert.add_argument(
        "--patches",
        help="patches JSON string: object with keys value/raw/status/conflict_group "
        "(--edit), list of {id, op, payload} (--batch-edit) or list of {scope_id, "
        "op, payload} (--takeoff-edit; MAP-06, D-15, D-16)",
    )
    p_culvert.add_argument(
        "--items",
        help="exclusion items JSON list {identity, status, locator, note} "
        "(--takeoff-exclusions; CUL-08, D-16)",
    )
    p_culvert.add_argument(
        "--bindings",
        help="takeoff bindings JSON list (--takeoff-propose; CUL-01, D-01)",
    )
    p_culvert.add_argument(
        "--scope-id",
        help="takeoff line-group id {material}-{component}-{end_or_group} "
        "(--takeoff-approve; D-16)",
    )
    p_culvert.add_argument(
        "--kind",
        choices=["kgm", "conversion", "rounding", "purchase"],
        help="rule table kind (--rule-propose/--rule-approve; D-07, D-12, D-13, "
        "DOC-05: the four names of takeoff.RULE_KINDS, purchase included)",
    )
    p_culvert.add_argument(
        "--units",
        help="convention units JSON (--convention-units): list of {column_id, "
        "unit} or one unit name (D-13)",
    )
    p_culvert.add_argument(
        "--rules",
        help="caller rules JSON list (--rule-propose): an override of the D-13 "
        "survey, persisted as given",
    )
    p_culvert.add_argument(
        "--group-id",
        help="reconcile group id from rows.json (--reconcile-approve; REC-02, D-04)",
    )
    p_culvert.add_argument(
        "--row-ids",
        help="reconcile row ids to KEEP in the group as a JSON list or "
        "comma-separated list (--reconcile-approve): a row not named is "
        "deselected and stays pending (D-04)",
    )
    p_culvert.add_argument(
        "--row-id",
        help="the ONE reconcile row_id or scope_id an adjustment lands on "
        "(--reconcile-adjust; anything else refuses, T-12-03)",
    )
    p_culvert.add_argument(
        "--value",
        help="adjustment value as a Decimal string (--reconcile-adjust; REC-02)",
    )
    p_culvert.add_argument(
        "--role",
        help="what the after-adjustment column is for (--reconcile-adjust): "
        "display_only (default), design, purchase_base, reference_expected (D-03)",
    )
    p_culvert.add_argument(
        "--note", help="basis note recorded with an adjustment (--reconcile-adjust)"
    )
    p_culvert.add_argument(
        "--reviewer", default=None, help="reviewer name for approval tokens (required)"
    )
    p_culvert.add_argument("--reason", help="rejection reason (--reject; required, D-04)")
    p_culvert.set_defaults(func=_cmd_culvert)

    p_pipe = sub.add_parser(
        "pipe",
        help="circular-culvert (cống tròn): raster scan, confirmed volume, or a "
        "title-sheet catalog to a new .xlsx (diameter, chainage, barrels — not m3)",
    )
    p_pipe.add_argument(
        "--run", help="run dir path or run_id under workspace/runs/ (not used by --catalog)"
    )
    pipe_action = p_pipe.add_mutually_exclusive_group(required=True)
    pipe_action.add_argument(
        "--scan",
        action="store_true",
        help="classify every page of a recorded PDF and export an image_or_scan "
        "page as a preview PNG under run/culvert/pipe_scan/pages/ (needs --source)",
    )
    pipe_action.add_argument(
        "--rows",
        help="JSON list of human rows (row_id, confirmed, scale, inner_diameter_m, "
        "wall_thickness_m, length_m, count) to store verbatim; a path-like or "
        "duplicate row_id writes nothing",
    )
    pipe_action.add_argument(
        "--volume",
        action="store_true",
        help="compute volume.json from the stored rows: confirmed rows only, "
        "total_m3 null when the included set is empty",
    )
    pipe_action.add_argument(
        "--catalog",
        action="store_true",
        help="read short CỐNG TRÒN title sheets and write a new .xlsx index; "
        "not concrete m3; do not page through the PDF in a scratch script",
    )
    pipe_action.add_argument(
        "--order-from-reference", action="store_true",
        help="import reference XLSX rows and write an unapproved DRAFT (not PDF extraction)",
    )
    pipe_action.add_argument(
        "--extract-pdf", action="store_true",
        help="disabled OCR-only takeoff; use --prepare-vision then --vision-draft",
    )
    pipe_action.add_argument(
        "--prepare-vision", action="store_true",
        help="prepare source PNGs from existing OCR locators; AGY reads the actual images",
    )
    pipe_action.add_argument(
        "--vision-draft", action="store_true",
        help="validate image-linked host proposals and publish an unapproved XLSX",
    )
    p_pipe.add_argument("--packet", help="new scratch/ packet directory for prepare; packet.json for draft")
    p_pipe.add_argument("--proposals", help="workspace scratch/ JSON file matching packet proposal-schema.json")
    p_pipe.add_argument("--page", type=int, action="append", help="one-based page; repeat for a source-image batch")
    p_pipe.add_argument("--dpi", type=int, default=180, help="source image DPI, 72..300 (default 180)")
    p_pipe.add_argument("--source", help="workspace-relative PDF source path")
    p_pipe.add_argument("--xlsx", help="new .xlsx path under workspace out/")
    p_pipe.add_argument("--evidence", help="new validation/proposal directory under workspace scratch/")
    p_pipe.add_argument("--cache", help="exact existing scratch/ OCR cache namespace containing page-NNNN.json")
    p_pipe.add_argument("--reference", help="reference .xlsx for --order-from-reference")
    p_pipe.add_argument("--profile", help="explicit conditional profile ID for reference DRAFT")
    p_pipe.set_defaults(func=_cmd_pipe)

    p_pending = sub.add_parser(
        "pending",
        help="list decision gates awaiting a human from persisted artifacts "
        "(D-12, D-13); locked runs report the lock",
    )
    p_pending.add_argument("--run", required=True, help="run dir path or run_id under workspace/runs/")
    p_pending.set_defaults(func=_cmd_pending)

    p_ocr = sub.add_parser(
        "ocr",
        help="OCR runtime: live capability status and per-user setup (PDF-08, D-09)",
    )
    ocr_action = p_ocr.add_mutually_exclusive_group(required=True)
    ocr_action.add_argument(
        "--status",
        action="store_true",
        help="observe the OCR runtime on this machine NOW: engine, pymupdf "
        "version, tessdata dir, vie/eng traineddata presence and a smoke OCR "
        "when both files exist; missing components get a next action (PDF-08, D-09)",
    )
    ocr_action.add_argument(
        "--setup",
        action="store_true",
        help="permissioned per-user tessdata install support (D-09..D-12): "
        "dry-run lists the dest, the two official tesseract-ocr/tessdata_fast "
        "URLs and dest paths behind an ocr_setup checkpoint; nothing is "
        "downloaded or written without --confirm, and scan ops never install",
    )
    p_ocr.add_argument(
        "--confirm",
        action="store_true",
        help="with --setup: perform the download of the two traineddata files "
        "after the dry-run plan was approved (D-09/D-10)",
    )
    p_ocr.add_argument(
        "--tessdata-dir",
        help="explicit tessdata directory to observe or fill (default resolve "
        "order, D-09..D-11)",
    )
    p_ocr.set_defaults(func=_cmd_ocr)

    p_eval = sub.add_parser(
        "eval",
        help="independent acceptance (Phase 13, EVAL-01, D-01, D-09, D-10): "
        "prepare the scoring catalogue that must be locked before any evaluation, "
        "and write the per-requirement acceptance report (Markdown + new xlsx, "
        "never a PDF)",
    )
    p_eval.add_argument("--run", required=True, help="run dir path or run_id under workspace/runs/")
    eval_action = p_eval.add_mutually_exclusive_group(required=True)
    eval_action.add_argument(
        "--catalog",
        action="store_true",
        help="write/refresh run/eval/catalog.json and report it paused with its "
        "blockers; a run with no designated hold-out is accuracy_not_demonstrated, "
        "never a measured pass (EVAL-01, D-01, D-10)",
    )
    eval_action.add_argument(
        "--report",
        action="store_true",
        help="write run/eval/report.md + run/eval/report.xlsx, opening with the "
        "D-10 per-requirement status table; no PDF for this report (D-09, D-10)",
    )
    eval_action.add_argument(
        "--designate",
        action="store_true",
        help="designate the independent hold-out sources (needs --source and "
        "--group); the catalogue stays preparing until it is locked (D-01)",
    )
    p_eval.add_argument(
        "--source",
        action="append",
        type=Path,
        help="a hold-out source to designate with --designate; repeatable, hashed "
        "not copied (D-01)",
    )
    p_eval.add_argument(
        "--group",
        choices=["vector", "scan"],
        help="the group the --designate sources are scored in (EVAL-02)",
    )
    eval_action.add_argument(
        "--gold-sheet",
        action="store_true",
        help="write the BLANK answer sheet (needs --output) with empty answer "
        "cells the engineer fills from the source (D-02, D-03)",
    )
    p_eval.add_argument(
        "--output",
        type=Path,
        help="the new workbook path for --gold-sheet; an existing file is refused "
        "(D-16)",
    )
    eval_action.add_argument(
        "--lock",
        action="store_true",
        help="ingest the filled answer sheet, record the D-04 recheck from "
        "--reviewer and lock the catalogue; there is no skip or force flag (D-04)",
    )
    p_eval.add_argument(
        "--reviewer",
        help="the engineer making the --lock recheck; the generic identity 'human' "
        "is refused (D-04, D-14)",
    )
    eval_action.add_argument(
        "--score",
        action="store_true",
        help="score the LOCKED hold-out on the extractor's original readings, write "
        "run/eval/scores.json and append run/eval/score_history.json; an empty "
        "denominator is cannot_score and stays paused, never a hundred (EVAL-02, "
        "D-13)",
    )
    eval_action.add_argument(
        "--host-log",
        action="store_true",
        help="extract the host's own record of the calls it made from the AGY "
        "conversation store given by --db; the store is read-only and the extract "
        "is labelled printable_string_not_schema_stable (AGY-02, D-07)",
    )
    p_eval.add_argument(
        "--db",
        type=Path,
        help="the AGY conversation sqlite for --host-log, opened mode=ro and never "
        "written (T-13-01)",
    )
    eval_action.add_argument(
        "--parity-table",
        action="store_true",
        help="compare the recorded CLI and MCP step lists of this run and name the "
        "first diverging step; a missing list pauses instead of inventing a "
        "comparison, and nothing is replayed (RUN-02, D-08)",
    )
    p_eval.set_defaults(func=_cmd_eval)

    p_cham = sub.add_parser("cham", help="count TimeMark trips from a day folder")
    p_cham.add_argument(
        "day",
        type=Path,
        help="day folder inside the selected workspace, e.g. xe_may/images/2026-11-06",
    )
    p_cham.set_defaults(func=_cmd_cham)

    return parser


def _reconfigure_utf8() -> None:
    """Make console prints safe for Vietnamese paths (WR-07).

    Run dir slugs and labels keep original Unicode (ING-06 ensure_ascii False), so
    printing them to a cp1252 console (the Windows default) raises
    UnicodeEncodeError. Reconfiguring stdout/stderr to UTF-8 once in the driver
    fixes every subcommand without the user needing PYTHONUTF8=1.
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError, OSError):
            # not a TextIOWrapper (e.g. redirected/captured), or encoding rejected
            pass


def main(argv: list[str] | None = None) -> int:
    _reconfigure_utf8()
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command in ("parse-station", "ocr"):
        return args.func(args)

    invocation = Path.cwd()
    try:
        if args.command == "start":
            args.workspace_root = workspace_paths.resolve_workspace(
                args.workspace, cwd=invocation
            )
        elif getattr(args, "run", None):
            run_dir = workspace_paths.resolve_run(
                args.run, workspace=args.workspace, cwd=invocation
            )
            args.run = str(run_dir)
            args.workspace_root = workspace_paths.workspace_for_run(run_dir)
        else:
            args.workspace_root = workspace_paths.resolve_workspace(
                args.workspace, cwd=invocation
            )
    except workspace_paths.WorkspaceError as e:
        return render_envelope(envelope("error", errors=e.errors))
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
