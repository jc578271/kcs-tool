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

from shapely import is_valid, is_valid_reason
from shapely.geometry import Polygon

from kcs_core.area import AreaError, assert_writable
from kcs_core.profile import token_valid
from kcs_core.run import verify_sources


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


def preview_canonical(section) -> dict:
    """Canonical, hashable preview payload with Decimals serialized as strings
    (D-08, D-13). Accepts a LiftSection or an already-canonical dict (the
    override-invalidation test feeds a dict)."""
    if isinstance(section, dict):
        return _canon(dict(section))
    return {
        "section_id": section.section_id,
        "upper_ref_y": str(section.upper_ref_y),
        "centerline_x": str(section.centerline_x),
        "profile": _canon(section.profile_snapshot),
        "left_extent": str(section.profile_snapshot["left_extent"]),
        "right_extent": str(section.profile_snapshot["right_extent"]),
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
    """Refuse a lift DWG write until sources verify, an approved lift range gate
    exists, every target section's preview is persisted, the output stays under
    run_dir with a .dwg suffix and never equals a recorded source, and Phase 3
    confirm tokens still pass (LAY-02, D-13, D-16, T-04-01). Never writes.
    """
    section_ids = list(section_ids or [])
    status = verify_sources(run_dir)
    if status != "active":
        raise LiftError([f"run is {status}; refusing to write a lift DWG (D-13)"])

    approvals_path = run_dir / "lift_approvals.json"
    tokens = loads(approvals_path.read_text(encoding="utf-8")) if approvals_path.exists() else []
    approved_range = any(
        t.get("approved") is True and (t.get("gate") == "range" or "range" in t)
        for t in tokens
    )
    if not approved_range:
        raise LiftError(
            [f"missing or unapproved lift range gate: {range_id or '(none)'} (D-13, D-16, T-04-01)"]
        )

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

    # Phase 3 confirm tokens still gate CAD writes (MAP-04).
    try:
        assert_writable(run_dir)
    except AreaError as e:
        raise LiftError(list(e.errors)) from e
    return None
