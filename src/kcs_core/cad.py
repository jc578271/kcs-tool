"""CAD ingest: parse a working DXF into a plain dataclass IR. The core never
opens a DWG (ING-03, D-01); the working DXF is a new file under the run. The
AutoCAD host is orchestrated by Antigravity, never nested here (D-01 host
contract)."""

import ezdxf
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from kcs_core.run import verify_sources

# Documented Antigravity steps that produce the working DXF. A constant, not a
# live MCP client (host/core split).
HOST_SEQUENCE = (
    "drawing/open (source DWG, read-only)",
    "drawing/get_variables INSUNITS and MEASUREMENT",
    "drawing/save_as_dxf to run/work (new file)",
)


class CadError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


@dataclass(frozen=True)
class Vertex:
    x: Decimal
    y: Decimal
    bulge: Decimal


@dataclass
class CadEntity:
    handle: str
    dxftype: str
    layer: str
    aci: int
    linetype: str
    closed: bool
    points: list[Vertex]
    text: str | None = None
    insert: tuple | None = None


@dataclass
class DxfModel:
    path: Path
    insunits: int | None
    measurement: int | None
    entities: list[CadEntity]


# Flattening sagitta for bulged LWPOLYLINE/POLYLINE arc segments, in metres —
# the same unit MappingProfile.units uses (D-09, CR-04). Passed to ezdxf
# flattening, never a bare undocumented numeric literal.
ARC_SAGITTA = Decimal("0.1")


def _densify_virtual(subentities) -> list[Vertex]:
    """Walk ezdxf LINE/ARC virtual sub-entities in order, replacing every bulged
    segment with ordered flattened samples (CR-04, ING-03). A straight LINE emits
    its start vertex (its end only when it is the last sub-entity); an ARC emits
    its flattened samples. A sample duplicating the previously emitted joint is
    omitted. Segment start and end order are preserved; the original bulged chord
    pair is not retained as a tail in front of the samples."""
    subs = list(subentities)
    vertices: list[Vertex] = []
    last: Vertex | None = None
    for i, sub in enumerate(subs):
        if sub.dxftype() == "LINE":
            samples = [(sub.dxf.start.x, sub.dxf.start.y)]
            if i == len(subs) - 1:
                samples.append((sub.dxf.end.x, sub.dxf.end.y))
        elif sub.dxftype() == "ARC":
            samples = [(p[0], p[1]) for p in sub.flattening(float(ARC_SAGITTA))]
        else:
            continue
        for x, y in samples:
            v = Vertex(Decimal(str(x)), Decimal(str(y)), Decimal(0))
            if last is not None and v.x == last.x and v.y == last.y:
                continue
            vertices.append(v)
            last = v
    return vertices


def _lwpolyline_vertices(e) -> list[Vertex]:
    return _densify_virtual(e.virtual_entities())


def _line_vertices(e) -> list[Vertex]:
    return [
        Vertex(Decimal(str(e.dxf.start.x)), Decimal(str(e.dxf.start.y)), Decimal(0)),
        Vertex(Decimal(str(e.dxf.end.x)), Decimal(str(e.dxf.end.y)), Decimal(0)),
    ]


def _polyline_vertices(e) -> list[Vertex]:
    # Densify old-style POLYLINE vertex bulge exactly like a LWPOLYLINE via ezdxf
    # virtual_entities() (yields LINE/ARC honoring VERTEX bulge, including the
    # last-to-first bulged segment when closed) so arcs are not stored as chords
    # (CR-04, ING-03). Vertex bulge is never coerced to 0 before densify.
    return _densify_virtual(e.virtual_entities())


def parse_dxf(path: Path) -> DxfModel:
    errors: list[str] = []
    suffix = path.suffix.lstrip(".").lower()
    if suffix == "dwg":
        errors.append(f"refusing to parse a DWG in-process: {path} (suffix .dwg)")
    if errors:
        raise CadError(errors)
    doc = ezdxf.readfile(path)
    insunits = doc.header.get("$INSUNITS", None)
    measurement = doc.header.get("$MEASUREMENT", None)
    entities: list[CadEntity] = []
    for e in doc.modelspace():
        t = e.dxftype()
        if t == "LWPOLYLINE":
            entities.append(
                CadEntity(
                    handle=e.dxf.handle,
                    dxftype=t,
                    layer=e.dxf.layer,
                    aci=e.dxf.color,
                    linetype=e.dxf.linetype,
                    closed=e.closed,
                    points=_lwpolyline_vertices(e),
                )
            )
        elif t == "LINE":
            entities.append(
                CadEntity(
                    handle=e.dxf.handle,
                    dxftype=t,
                    layer=e.dxf.layer,
                    aci=e.dxf.color,
                    linetype=e.dxf.linetype,
                    closed=False,
                    points=_line_vertices(e),
                )
            )
        elif t == "POLYLINE":
            entities.append(
                CadEntity(
                    handle=e.dxf.handle,
                    dxftype=t,
                    layer=e.dxf.layer,
                    aci=e.dxf.color,
                    linetype=e.dxf.linetype,
                    closed=e.is_closed,
                    points=_polyline_vertices(e),
                )
            )
        elif t == "TEXT":
            insert = e.dxf.insert
            entities.append(
                CadEntity(
                    handle=e.dxf.handle,
                    dxftype=t,
                    layer=e.dxf.layer,
                    aci=e.dxf.color,
                    linetype=e.dxf.linetype,
                    closed=False,
                    points=[],
                    text=e.dxf.text,
                    insert=(Decimal(str(insert.x)), Decimal(str(insert.y))),
                )
            )
    return DxfModel(path=path, insunits=insunits, measurement=measurement, entities=entities)


def require_working_dxf(run_dir: Path, dxf_path: Path) -> Path:
    """Hash-guard the recorded sources, then confirm the parse target is a new
    .dxf under the run directory (ING-03, T-03-01)."""
    errors: list[str] = []
    status = verify_sources(run_dir)
    if status != "active":
        errors.append(f"run is {status}; refusing to parse a working DXF")
    resolved = dxf_path.resolve()
    run_root = run_dir.resolve()
    if not resolved.is_relative_to(run_root):
        errors.append(f"working DXF must live under the run directory: {dxf_path}")
    if resolved.suffix.lower() != ".dxf":
        errors.append(f"working DXF must have a .dxf suffix: {dxf_path}")
    if errors:
        raise CadError(errors)
    return resolved
