"""LAY-01/LAY-02 K95/K98 lift-band geometry and the DWG write gate.

Cut K98 bands first, downward from the confirmed upper reference by configured
thickness and independent left/right extents; then cut K95 bands down to the
envelope base (K95 width follows the envelope, not a fixed half-width, per the
Tong hop sample). Geometry enters shapely only at the clip boundary; every
thickness/area/width leaves as Decimal. Nothing here renders or writes a DWG;
assert_lift_writable only refuses unapproved/out-of-scope output (LAY-02).
"""

from dataclasses import dataclass
from decimal import Decimal
from json import loads
from pathlib import Path

import ezdxf
import shutil
from shapely import is_valid, is_valid_reason
from shapely.geometry import Polygon

from kcs_core.area import AreaError
from kcs_core.golden_gate import GoldenGateError, assert_official_writable
from kcs_core.profile import official_provenance, summary_hash, token_valid
from kcs_core.run import verify_sources

# Antigravity host steps that consume commit.json to produce one new DWG at the
# output path. A documented constant, not a live client: the core only emits
# instructions and never writes or opens a DWG (D-16, T-04-01). Do not list a
# step that saves to the source drawing.
LIFT_HOST_SEQUENCE = (
    "AutoCAD drawing/open a new blank drawing or SaveAs copy of a non-source"
    " template (never drawing/open on the source DWG)",
    "for each commit.json component: draw the boundary hatch on its layer and place"
    " the label text at the component centroid (label + component_id from the JSON)",
    "drawing/save to the commit output_path (one new DWG copy; never one file per"
    " section and never the recorded source)",
)

# Overlay layers (D-14 / D-15). Layer names are host cosmetics; component_id is
# the stable traceable identity stored on the DXF entity.
LAYER_K98 = "KCS_K98"
LAYER_K95 = "KCS_K95"
LAYER_ENVELOPE = "KCS_ENVELOPE"
LAYER_REFERENCE = "KCS_REF"
LAYER_CENTERLINE = "KCS_TIM"
LAYER_SOURCE = "KCS_SOURCE"
_K98_ACI = 1
_K95_ACI = 5


class LiftError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


@dataclass
class LiftProfile:
    """Sample-derived K98/K95 defaults (A1, D-07, D-10). left_extent and
    right_extent are independent fields with the same default."""

    k98_lift_count: int
    k98_lift_thickness: Decimal
    k95_lift_thickness: Decimal
    left_extent: Decimal
    right_extent: Decimal
    overrides: dict | None = None  # applied section overrides, explicit in preview (D-08)


_ALLOWED_OVERRIDES = (
    "k98_lift_count",
    "k98_lift_thickness",
    "k95_lift_thickness",
    "left_extent",
    "right_extent",
)


def apply_section_override(profile: LiftProfile, override: dict) -> LiftProfile:
    """Return a NEW LiftProfile with the allowed fields replaced by the override
    dict (D-08). Never mutates the input profile. Records the applied overrides so
    the preview canonical JSON shows exactly which fields a D-07 run changed; any
    change moves summary_hash and invalidates a prior approval token (T-04-05)."""
    params = {
        "k98_lift_count": profile.k98_lift_count,
        "k98_lift_thickness": profile.k98_lift_thickness,
        "k95_lift_thickness": profile.k95_lift_thickness,
        "left_extent": profile.left_extent,
        "right_extent": profile.right_extent,
    }
    applied: dict = {}
    for key, raw in override.items():
        if key not in _ALLOWED_OVERRIDES:
            continue
        if key == "k98_lift_count":
            value = int(Decimal(str(raw)))
        else:
            value = Decimal(str(raw))
        params[key] = value
        applied[key] = str(value)
    return LiftProfile(
        k98_lift_count=params["k98_lift_count"],
        k98_lift_thickness=params["k98_lift_thickness"],
        k95_lift_thickness=params["k95_lift_thickness"],
        left_extent=params["left_extent"],
        right_extent=params["right_extent"],
        overrides=applied if applied else None,
    )


@dataclass
class LiftComponent:
    component_id: str
    k_class: str
    lift_index: int
    side: str
    thickness_actual: Decimal
    thickness_configured: Decimal
    width_target: Decimal
    width_achieved: Decimal
    area: Decimal
    partial: bool
    warnings: list[str]
    geometry: object = None  # clipped shapely geometry, kept for the DXF overlay


@dataclass
class _Lift:
    lift_class: str  # K98 | K95
    lift_index: int  # 1-based within the class, upper reference down
    thickness: Decimal
    thickness_actual: Decimal
    partial: bool
    components: list[LiftComponent]
    warnings: list[str]


@dataclass
class LiftSection:
    section_id: str
    upper_ref_y: Decimal
    centerline_x: Decimal
    profile_snapshot: dict
    lifts: list[_Lift]
    warnings: list[str]


def _clip_side(envelope, band_top, band_bottom, cl_f, side, extent) -> object:
    """Intersect the envelope with the side slab clipped to the configured
    extent (L: [cl-extent, cl]; R: [cl, cl+extent]) across the band's y range."""
    if side == "L":
        xmin, xmax = cl_f - float(extent), cl_f
    else:
        xmin, xmax = cl_f, cl_f + float(extent)
    box = Polygon(
        [
            (xmin, float(band_bottom)),
            (xmax, float(band_bottom)),
            (xmax, float(band_top)),
            (xmin, float(band_top)),
        ]
    )
    return envelope.intersection(box)


def _polygons(geom) -> list:
    if geom is None or geom.is_empty:
        return []
    t = geom.geom_type
    if t.startswith("Multi") or t == "GeometryCollection":
        out: list = []
        for g in geom.geoms:
            out.extend(_polygons(g))
        return out
    if t == "Polygon":
        return [geom]
    return []


_AREA_QUANT = Decimal("0.000000000001")  # 1e-12 float-serialization floor


def _area_sum(polys) -> Decimal:
    """Sum polygon areas, quantized to a fine 1e-12 floor then normalized so the
    shapely float artifact (8.5 x 0.15 -> 1.2750000000000001) never breaks Decimal
    equality or leaks trailing zeros into the preview. Far finer than the 2 dp
    report cell (GoldenProfile), so it is not rounding."""
    total = sum((Decimal(str(p.area)) for p in polys), Decimal(0))
    return total.quantize(_AREA_QUANT).normalize()


def generate_lifts(
    envelope,
    profile: LiftProfile,
    *,
    upper_ref_y: Decimal,
    centerline_x: Decimal,
    reference_confirmed: bool,
    centerline_confirmed: bool,
    section_id: str,
) -> LiftSection:
    errors: list[str] = []
    if reference_confirmed is not True:
        errors.append(
            f"section {section_id}: reference not confirmed (reference_confirmed must be True) [D-05]"
        )
    if centerline_confirmed is not True:
        errors.append(
            f"section {section_id}: centerline not confirmed (centerline_confirmed must be True) [D-09]"
        )
    if errors:
        raise LiftError(errors)
    if envelope is None or envelope.is_empty or not is_valid(envelope):
        reason = "empty envelope" if envelope is None or envelope.is_empty else is_valid_reason(envelope)
        raise LiftError(
            [f"section {section_id}: {reason} (LAY-01 empty, D-12, T-04-03)"]
        )

    cl_f = float(centerline_x)
    minx, miny, maxx, maxy = envelope.bounds
    base_y = Decimal(str(miny))
    k98_thick = profile.k98_lift_thickness
    k95_thick = profile.k95_lift_thickness

    def build_band(
        k_class, lift_index, band_seq, partial, thickness_actual, thickness_cfg,
        top, bottom, ext_left, ext_right,
    ):
        components: list[LiftComponent] = []
        lift_warnings: list[str] = []
        for side, extent in (("L", ext_left), ("R", ext_right)):
            geom = _clip_side(envelope, top, bottom, cl_f, side, extent)
            polys = _polygons(geom)
            if not polys:
                continue
            area = _area_sum(polys)
            minxx, _mny, maxxx, _mxy = geom.bounds
            achieved = Decimal(str(maxxx - minxx))
            if achieved < extent - Decimal("1e-9"):
                lift_warnings.append(
                    f"{side} shortfall: achieved width {achieved} < target {extent} (D-11)"
                )
            components.append(
                LiftComponent(
                    component_id=f"{section_id}:{k_class}-L{band_seq:02d}-{side}",
                    k_class=k_class,
                    lift_index=lift_index,
                    side=side,
                    thickness_actual=thickness_actual,
                    thickness_configured=thickness_cfg,
                    width_target=extent,
                    width_achieved=achieved,
                    area=area,
                    partial=partial,
                    warnings=list(lift_warnings),
                    geometry=geom,
                )
            )
        if not components:
            return None, lift_warnings
        return (
            _Lift(k_class, lift_index, thickness_cfg, thickness_actual, partial, components, lift_warnings),
            lift_warnings,
        )

    lifts: list[_Lift] = []
    section_warnings: list[str] = []
    class_seq = {"K98": 0, "K95": 0}
    band_seq = 0

    # K98 bands, top down (D-11).
    for i in range(1, profile.k98_lift_count + 1):
        top = upper_ref_y - Decimal(i - 1) * k98_thick
        bottom = top - k98_thick
        class_seq["K98"] += 1
        band_seq += 1
        band, w = build_band(
            "K98", class_seq["K98"], band_seq, False, k98_thick, k98_thick,
            top, bottom, profile.left_extent, profile.right_extent,
        )
        if band is not None:
            lifts.append(band)
        section_warnings.extend(w)

    # K95 bands down to the envelope base; width follows the envelope (full-side
    # extents so the slab is clipped by the envelope, not by a fixed half-width).
    remaining_top = upper_ref_y - Decimal(profile.k98_lift_count) * k98_thick
    depth = remaining_top - base_y
    k95_left = Decimal(str(cl_f - minx))
    k95_right = Decimal(str(maxx - cl_f))
    full_count = int(depth // k95_thick)
    for j in range(full_count):
        top = remaining_top - Decimal(j) * k95_thick
        bottom = top - k95_thick
        class_seq["K95"] += 1
        band_seq += 1
        band, w = build_band(
            "K95", class_seq["K95"], band_seq, False, k95_thick, k95_thick,
            top, bottom, k95_left, k95_right,
        )
        if band is not None:
            lifts.append(band)
        section_warnings.extend(w)

    rem = depth - Decimal(full_count) * k95_thick
    if rem > Decimal("0"):
        top = base_y + rem
        bottom = base_y
        class_seq["K95"] += 1
        band_seq += 1
        band, w = build_band(
            "K95", class_seq["K95"], band_seq, True, rem, k95_thick,
            top, bottom, k95_left, k95_right,
        )
        if band is not None:
            lifts.append(band)
        section_warnings.extend(w)

    if not lifts:
        section_warnings.append(
            f"section {section_id}: no lift components after clip (LAY-02 empty)"
        )

    profile_snapshot = {
        "k98_lift_count": profile.k98_lift_count,
        "k98_lift_thickness": str(profile.k98_lift_thickness),
        "k95_lift_thickness": str(profile.k95_lift_thickness),
        "left_extent": str(profile.left_extent),
        "right_extent": str(profile.right_extent),
        "override": _canon(profile.overrides) if profile.overrides else None,
    }
    return LiftSection(section_id, upper_ref_y, centerline_x, profile_snapshot, lifts, section_warnings)


def _canon(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {str(k): _canon(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_canon(v) for v in value]
    return value


def _geom_rings(geometry) -> list:
    """Exterior coordinate rings of a component's geometry as string coordinates,
    for the D-14 parameter table and commit instructions (D-15)."""
    out: list = []
    for poly in _polygons(geometry):
        out.append([[str(x), str(y)] for x, y in poly.exterior.coords])
    return out


def _chain_ring(polylines) -> list[tuple[Decimal, Decimal]]:
    """Chain polylines sharing endpoints into one ordered closed ring; refuses
    when the confirmed handles never close (fail closed, D-14)."""
    segs = [list(pts) for pts in polylines]
    ring = segs.pop(0)
    if ring[0] == ring[-1]:
        return ring
    while segs:
        end = ring[-1]
        for i, seg in enumerate(segs):
            if seg[0] == end:
                ring.extend(seg[1:])
                break
            if seg[-1] == end:
                ring.extend(list(reversed(seg[:-1])))
                break
        else:
            raise LiftError(
                ["confirmed section entities do not chain into a closed envelope ring (D-14)"]
            )
        segs.pop(i)
    if ring[-1] != ring[0]:
        raise LiftError(
            ["confirmed section entities do not form a closed envelope ring (D-14)"]
        )
    return ring


def confirmed_section_envelope(summary) -> tuple[list[tuple[Decimal, Decimal]], Decimal, Decimal]:
    """Derive (ring, upper_ref_y, centerline_x) from a confirmed section summary
    for the driver-supplied preview path (no explicit ring given): the
    existing/design/k-boundary/closure polylines chain into one closed ring,
    upper_ref_y is the ring top and centerline_x the ring mid-x. The confirm
    checkpoint is the human license for this derivation (D-14). Bulged segments
    flatten to chords here — the explicit --envelope-json path is authoritative
    when arc shape matters."""
    ents = summary.get("entities") or {}
    roles = summary.get("roles") or {}
    handles: list[str] = []
    for role in ("existing", "design", "k-boundary", "as-built"):
        handles.extend(h for h in (roles.get(role) or []) if h in ents)
    handles.extend(summary.get("closures") or [])
    polylines: list[list[tuple[Decimal, Decimal]]] = []
    for h in handles:
        pts = [
            (Decimal(str(p["x"])), Decimal(str(p["y"])))
            for p in ((ents.get(h) or {}).get("points") or [])
        ]
        if len(pts) >= 2:
            polylines.append(pts)
    if not polylines:
        raise LiftError(
            [f"section {summary.get('section_id')}: no confirmed polylines to derive "
             f"the envelope from (D-14)"]
        )
    ring = _chain_ring(polylines)
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    return ring, max(ys), (min(xs) + max(xs)) / 2


def preview_canonical(section) -> dict:
    """Canonical, hashable preview payload with Decimals serialized as strings
    and every D-14 table field (D-08, D-13). Accepts a LiftSection or an
    already-canonical dict (the override-invalidation test feeds a dict)."""
    if isinstance(section, dict):
        return _canon(dict(section))
    components: list[dict] = []
    clipped = False
    for band in section.lifts:
        for comp in band.components:
            shortfall = comp.width_achieved < comp.width_target
            clipped = clipped or shortfall
            components.append(
                {
                    "component_id": comp.component_id,
                    "k_class": comp.k_class,
                    "lift_index": comp.lift_index,
                    "side": comp.side,
                    "configured_thickness": str(comp.thickness_configured),
                    "actual_thickness": str(comp.thickness_actual),
                    "width_target": str(comp.width_target),
                    "width_achieved": str(comp.width_achieved),
                    "area": str(comp.area),
                    "partial": comp.partial,
                    "clipped": shortfall,
                    "warnings": list(comp.warnings),
                    "geometry": _geom_rings(comp.geometry) if comp.geometry is not None else [],
                }
            )
    return {
        "section_id": section.section_id,
        "upper_ref_y": str(section.upper_ref_y),
        "centerline_x": str(section.centerline_x),
        "profile": _canon(section.profile_snapshot),
        "left_extent": str(section.profile_snapshot["left_extent"]),
        "right_extent": str(section.profile_snapshot["right_extent"]),
        "configured_thickness": str(section.profile_snapshot["k98_lift_thickness"]),
        "actual_thickness": str(
            max([Decimal(c["actual_thickness"]) for c in components], default=Decimal(0))
        ),
        "width_target": str(section.profile_snapshot["left_extent"]),
        "width_achieved": str(
            min([Decimal(c["width_achieved"]) for c in components], default=Decimal(0))
        ),
        "partial": [c["component_id"] for c in components if c["partial"]],
        "clipped": clipped,
        "components": components,
        "lifts": [
            {
                "lift_class": band.lift_class,
                "lift_index": band.lift_index,
                "thickness": str(band.thickness),
                "thickness_actual": str(band.thickness_actual),
                "partial": band.partial,
                "components": [
                    {
                        "component_id": comp.component_id,
                        "k_class": comp.k_class,
                        "lift_index": comp.lift_index,
                        "side": comp.side,
                        "thickness_actual": str(comp.thickness_actual),
                        "thickness_configured": str(comp.thickness_configured),
                        "width_target": str(comp.width_target),
                        "width_achieved": str(comp.width_achieved),
                        "area": str(comp.area),
                        "partial": comp.partial,
                        "clipped": comp.width_achieved < comp.width_target,
                        "warnings": comp.warnings,
                    }
                    for comp in band.components
                ],
                "warnings": _canon(band.warnings),
            }
            for band in section.lifts
        ],
        "warnings": _canon(section.warnings),
    }


def assert_lift_writable(
    run_dir: Path,
    section_ids=None,
    range_id: str | None = None,
    output_path: Path | None = None,
) -> None:
    """Refuse a lift DWG write until sources verify, every target section has a
    persisted preview and a valid lift token, Phase 3 confirm tokens and the
    range gate pass, and the output stays under run_dir with a .dwg suffix and
    never equals a recorded source (LAY-02, D-13, D-16, T-04-01). Never writes.
    """
    section_ids = list(section_ids or [])
    status = verify_sources(run_dir)
    if status != "active":
        raise LiftError([f"run is {status}; refusing to write a lift DWG (D-13)"])

    approvals_path = run_dir / "lift_approvals.json"
    tokens = loads(approvals_path.read_text(encoding="utf-8")) if approvals_path.exists() else []
    for sid in section_ids:
        preview_file = run_dir / "previews" / f"{sid}.json"
        if not preview_file.exists():
            raise LiftError([f"no persisted preview for section {sid} (D-16)"])
        section_tokens = [
            t for t in tokens if t.get("section") == sid and t.get("approved") is True
        ]
        if not section_tokens:
            raise LiftError([f"no approved lift token for section {sid} (D-13)"])
        canonical = loads(preview_file.read_text(encoding="utf-8"))
        if not any(token_valid(t, canonical) for t in section_tokens):
            raise LiftError([f"section {sid} approval does not match its preview (D-13)"])

    # Phase 3 confirm tokens, the lift range gate (when range_id is given) and
    # the fresh both-fixture golden gate still gate CAD writes (MAP-04, D-16,
    # D-05). AreaError is re-raised by assert_official_writable itself.
    try:
        assert_official_writable(run_dir, range_id=range_id)
    except (AreaError, GoldenGateError) as e:
        raise LiftError(list(e.errors)) from e

    if output_path is not None:
        op = Path(output_path)
        op = op if op.is_absolute() else (run_dir / op)
        resolved = op.resolve()
        manifest = loads((run_dir / "run.json").read_text(encoding="utf-8"))
        for rec in manifest.get("sources", []):
            if resolved == Path(rec["path"]).resolve():
                raise LiftError([f"output path {resolved} is a recorded source (T-04-01)"])
        if not resolved.is_relative_to(run_dir.resolve()):
            raise LiftError([f"output path {resolved} escapes the run directory (T-04-02)"])
        if resolved.suffix.lower() != ".dwg":
            raise LiftError([f"output path must end in .dwg: {resolved}"])
    return None


def _resolve_output(run_dir: Path, output_path) -> Path:
    """Normalize a commit output path against the run directory (T-04-02)."""
    op = Path(str(output_path))
    return op if op.is_absolute() else run_dir / op


def _target_section_ids(run_dir: Path) -> list[str]:
    """Discovered (non-excluded) section ids that own a lift preview (D-16)."""
    path = run_dir / "sections.json"
    if not path.exists():
        raise LiftError(["no sections.json; run kcs discover first"])
    data = loads(path.read_text(encoding="utf-8"))
    return [s["section_id"] for s in data.get("sections", []) if not s.get("excluded")]


def range_canonical(run_dir: Path, section_ids) -> dict:
    """Canonical dict {section_id: preview hash} for the range gate (D-16)."""
    canonical: dict = {}
    for sid in section_ids:
        preview_file = run_dir / "previews" / f"{sid}.json"
        if not preview_file.exists():
            raise LiftError([f"no persisted preview for section {sid} (D-16)"])
        canonical[sid] = summary_hash(loads(preview_file.read_text(encoding="utf-8")))
    return canonical


def section_approval_token(
    run_dir: Path, section_id: str, reviewer: str = "human", driver: str = "cli"
) -> dict:
    """A lift section token bound to its preview content hash (D-13, T-04-05),
    carrying the D-14 provenance fields (gate/action match the audit classifier
    key lift:approve:{sid})."""
    preview_file = run_dir / "previews" / f"{section_id}.json"
    if not preview_file.exists():
        raise LiftError([f"no persisted preview for section {section_id} (D-16)"])
    canonical = loads(preview_file.read_text(encoding="utf-8"))
    return {
        "section": section_id,
        "summary_hash": summary_hash(canonical),
        "approved": True,
        **official_provenance(
            gate="lift",
            action="approve",
            summary_text=f"lift preview for section {section_id} approved for DWG commit",
            canonical_payload=canonical,
            reviewer=reviewer,
            driver=driver,
        ),
    }


def range_approval_token(
    run_dir: Path,
    range_id: str,
    section_ids=None,
    reviewer: str = "human",
    driver: str = "cli",
) -> dict:
    """A range token bound to the canonical {section_id: preview hash} for the
    requested range; the only token that licenses the DWG write (D-13, D-16).
    gate/action stay range/range to match the audit classifier key lift:range."""
    section_ids = list(section_ids) if section_ids else _target_section_ids(run_dir)
    canonical = range_canonical(run_dir, section_ids)
    return {
        "gate": "range",
        "range": range_id,
        "summary_hash": summary_hash(canonical),
        "approved": True,
        **official_provenance(
            gate="range",
            action="range",
            summary_text=(
                f"lift range {range_id} approved for DWG commit "
                f"({len(section_ids)} sections)"
            ),
            canonical_payload=canonical,
            reviewer=reviewer,
            driver=driver,
        ),
    }


def build_commit_instructions(
    run_dir: Path, section_ids, range_id: str, output_path
) -> dict:
    """After assert_lift_writable passes, emit one atomic instruction payload for
    a single new DWG copy at output_path covering every listed section (LAY-02,
    D-16). Loads each section's persisted preview canonical (never the
    overwrite-only preview.json) for components and geometry; never opens a DWG."""
    section_ids = list(section_ids or _target_section_ids(run_dir))
    output = _resolve_output(run_dir, output_path)
    assert_lift_writable(run_dir, section_ids=section_ids, range_id=range_id, output_path=output)
    sections: list[dict] = []
    components: list[dict] = []
    for sid in section_ids:
        preview_file = run_dir / "previews" / f"{sid}.json"
        canonical = loads(preview_file.read_text(encoding="utf-8"))
        sections.append(
            {
                "section_id": sid,
                "profile": canonical.get("profile"),
                "clipped": canonical.get("clipped", False),
            }
        )
        for comp in canonical.get("components", []):
            k_class = comp.get("k_class", "K95")
            layer = LAYER_K98 if k_class == "K98" else LAYER_K95
            components.append(
                {
                    "component_id": comp["component_id"],
                    "k_class": k_class,
                    "lift_index": comp["lift_index"],
                    "side": comp["side"],
                    "thickness_actual": comp["actual_thickness"],
                    "width_target": comp["width_target"],
                    "width_achieved": comp["width_achieved"],
                    "area": comp["area"],
                    "partial": comp["partial"],
                    "clipped": comp["clipped"],
                    "layer": layer,
                    "label": f"{k_class}-L{comp['lift_index']:02d}-{comp['side']} "
                    f"t={comp['actual_thickness']}",
                    "hatch": "SOLID",
                    "geometry": comp.get("geometry", []),
                }
            )
    return {
        "output_path": str(output),
        "sections": sections,
        "components": components,
        "host_sequence": list(LIFT_HOST_SEQUENCE),
    }


def overlay_identity(section, envelope) -> tuple[list, list]:
    """Derive the D-14 reference line (horizontal at upper_ref_y across the
    envelope) and centerline (vertical at centerline_x across the envelope)."""
    minx, miny, maxx, maxy = envelope.bounds
    up = float(section.upper_ref_y)
    cx = float(section.centerline_x)
    return ([(minx, up), (maxx, up)], [(cx, miny), (cx, maxy)])


def _poly_centroid(geometry) -> tuple[float, float]:
    centroid = geometry.centroid
    return float(centroid.x), float(centroid.y)


def write_preview_dxf(
    run_dir: Path,
    section,
    envelope,
    reference_line,
    centerline_coords,
    source_polylines=None,
) -> Path:
    """Write run_dir/previews/{section_id}.dxf (plus a last-written preview.dxf
    copy) — the D-14 visual overlay. The envelope boundary and upper-reference
    line ARE the confirmed source/reference identity; TIM/centerline_coords is
    the confirmed centerline. Draws each component boundary + SOLID hatch on
    KCS_K98 (ACI 1) or KCS_K95 (ACI 5) and a label at the component centroid
    (D-15). Optional Phase 3 confirmed source polylines draw on KCS_SOURCE.
    Never reads or writes a .dwg; no matplotlib/Pillow (A5)."""
    doc = ezdxf.new()
    doc.header["$INSUNITS"] = 6  # metres
    doc.header["$MEASUREMENT"] = 1  # metric
    if "KCS" not in doc.appids:
        doc.appids.add("KCS")

    for lyr_name, clr in [
        (LAYER_ENVELOPE, 7),
        (LAYER_REFERENCE, 3),
        (LAYER_CENTERLINE, 6),
        (LAYER_K98, _K98_ACI),
        (LAYER_K95, _K95_ACI),
        (LAYER_SOURCE, 2),
    ]:
        if lyr_name not in doc.layers:
            doc.layers.add(lyr_name, color=clr)

    # Set active viewport so CAD viewers open directly centered on the section
    bounds = None
    if envelope is not None and not envelope.is_empty:
        bounds = envelope.bounds
    elif reference_line is not None and len(reference_line) > 0:
        xs = [float(p[0]) for p in reference_line]
        ys = [float(p[1]) for p in reference_line]
        bounds = (min(xs), min(ys), max(xs), max(ys))

    if bounds:
        min_x, min_y, max_x, max_y = bounds
        center_x = (min_x + max_x) / 2.0
        center_y = (min_y + max_y) / 2.0
        width = max(max_x - min_x, 1.0)
        height = max(max_y - min_y, 0.5)
        vp_height = max(height * 2.0, width * 0.7)
        for vp in doc.viewports:
            if vp.dxf.name == "*Active":
                vp.dxf.center = (center_x, center_y, 0.0)
                vp.dxf.height = vp_height

    msp = doc.modelspace()

    # D-14 source identity: the confirmed fill envelope boundary.
    if envelope is not None and not envelope.is_empty:
        msp.add_lwpolyline(
            [(float(x), float(y)) for x, y in envelope.exterior.coords][:-1],
            close=True,
            dxfattribs={"layer": LAYER_ENVELOPE, "color": 7},
        )
    if reference_line is not None:
        msp.add_lwpolyline(
            [(float(Decimal(str(p[0]))), float(Decimal(str(p[1])))) for p in reference_line],
            dxfattribs={"layer": LAYER_REFERENCE, "color": 3},
        )
    if centerline_coords is not None:
        msp.add_lwpolyline(
            [(float(Decimal(str(p[0]))), float(Decimal(str(p[1])))) for p in centerline_coords],
            dxfattribs={"layer": LAYER_CENTERLINE, "color": 6},
        )
    if source_polylines:
        for ring in source_polylines:
            msp.add_lwpolyline(
                [(float(Decimal(str(p[0]))), float(Decimal(str(p[1])))) for p in ring],
                dxfattribs={"layer": LAYER_SOURCE, "color": 2},
            )

    for lift in section.lifts:
        layer = LAYER_K98 if lift.lift_class == "K98" else LAYER_K95
        color = _K98_ACI if lift.lift_class == "K98" else _K95_ACI
        for comp in lift.components:
            _draw_component(msp, comp, layer, color)

    previews = run_dir / "previews"
    previews.mkdir(parents=True, exist_ok=True)
    path = previews / f"{section.section_id}.dxf"
    doc.saveas(path)
    shutil.copy2(path, run_dir / "preview.dxf")
    return path


def _draw_component(msp, comp, layer, color) -> None:
    polys = _polygons(comp.geometry)
    if not polys:
        return
    cx, cy = _poly_centroid(comp.geometry)
    for poly in polys:
        ring = [(float(x), float(y)) for x, y in poly.exterior.coords]
        msp.add_lwpolyline(ring[:-1], close=True, dxfattribs={"layer": layer, "color": color})
        hatch = msp.add_hatch(dxfattribs={"layer": layer, "color": color})
        hatch.set_pattern_fill("SOLID")
        hatch.paths.add_polyline_path(ring, is_closed=True)
    label = f"{comp.k_class}-L{comp.lift_index:02d}-{comp.side} t={comp.thickness_actual}"
    text = msp.add_text(label, dxfattribs={"layer": layer, "color": color, "height": 0.08})
    text.dxf.insert = (cx, cy)
    text.set_xdata("KCS", [(1001, "KCS"), (1000, comp.component_id)])
