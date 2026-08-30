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


def _lwpolyline_vertices(e) -> list[Vertex]:
    raw = list(e.get_points("xyb"))
    vertices = [
        Vertex(Decimal(str(x)), Decimal(str(y)), Decimal(str(b))) for x, y, b in raw
    ]
    # Densify bulged segments so arcs are not stored as chords (Pitfall 2).
    if any(b != 0 for _, _, b in raw):
        arc_points = []
        for sub in e.virtual_entities():
            if sub.dxftype() == "ARC":
                for p in sub.flattening(0.1):
                    arc_points.append(
                        Vertex(Decimal(str(p[0])), Decimal(str(p[1])), Decimal(0))
                    )
        vertices = vertices + arc_points
    return vertices


def _line_vertices(e) -> list[Vertex]:
    return [
        Vertex(Decimal(str(e.dxf.start.x)), Decimal(str(e.dxf.start.y)), Decimal(0)),
        Vertex(Decimal(str(e.dxf.end.x)), Decimal(str(e.dxf.end.y)), Decimal(0)),
    ]


def _polyline_vertices(e) -> list[Vertex]:
    return [
        Vertex(Decimal(str(v.dxf.location.x)), Decimal(str(v.dxf.location.y)), Decimal(0))
        for v in e.vertices
    ]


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
