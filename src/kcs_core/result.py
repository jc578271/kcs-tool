"""Result dataclasses and JSON writers. Every Decimal serializes as a string
(D-14); ensure_ascii=False preserves Vietnamese headers/sheets (ING-06). Files
land only under the run directory."""

import json
from decimal import Decimal
from pathlib import Path

from kcs_core.calc import InterpolatedRow, IntervalResult, VolumeResult
from kcs_core.station import Station
from kcs_core.tabular import SeriesMapping, TabularMapping, TabularTable, TableRow


def _to_dict(obj):
    if isinstance(obj, Decimal):
        return str(obj)
    if isinstance(obj, Station):
        return {
            "original": obj.original,
            "metres": str(obj.metres),
            "canonical_id": obj.canonical_id,
        }
    if isinstance(obj, SeriesMapping):
        return {
            "alias": obj.alias,
            "column": obj.column,
            "header": obj.header,
            "address": obj.address,
            "sheet": obj.sheet,
        }
    if isinstance(obj, TabularMapping):
        return {
            "sheet": obj.sheet,
            "station_col": obj.station_col,
            "areas": [_to_dict(a) for a in obj.areas],
        }
    if isinstance(obj, TableRow):
        return {
            "station": _to_dict(obj.station),
            "areas": {k: str(v) for k, v in obj.areas.items()},
            "provenance": obj.provenance,
        }
    if isinstance(obj, TabularTable):
        return {"mapping": _to_dict(obj.mapping), "rows": [_to_dict(r) for r in obj.rows]}
    if isinstance(obj, IntervalResult):
        return {
            "from_m": str(obj.from_m),
            "to_m": str(obj.to_m),
            "length": str(obj.length),
            "a1": str(obj.a1),
            "a2": str(obj.a2),
            "volume": str(obj.volume),
        }
    if isinstance(obj, InterpolatedRow):
        return {
            "metres": str(obj.metres),
            "kind": obj.kind,
            "left_station": str(obj.left_station),
            "right_station": str(obj.right_station),
            "ratio": str(obj.ratio),
            "areas": {k: str(v) for k, v in obj.areas.items()},
        }
    if isinstance(obj, VolumeResult):
        return {
            "range_start": obj.range_start,
            "range_end": obj.range_end,
            "mapping": _to_dict(obj.mapping),
            "profile_version": obj.profile_version,
            "formula": obj.formula,
            "stations": [_to_dict(s) for s in obj.stations],
            "interpolated": [_to_dict(i) for i in obj.interpolated],
            "intervals": {k: [_to_dict(i) for i in v] for k, v in obj.intervals.items()},
            "totals_full": {k: str(v) for k, v in obj.totals_full.items()},
            "totals_displayed": {k: str(v) for k, v in obj.totals_displayed.items()},
        }
    return obj


def _dump(path: Path, obj) -> None:
    path.write_text(
        json.dumps(_to_dict(obj), ensure_ascii=False, indent=2), encoding="utf-8"
    )


def write_tabular(run_dir: Path, table: TabularTable) -> Path:
    path = run_dir / "tabular.json"
    _dump(path, table)
    return path


def write_volume(run_dir: Path, result: VolumeResult) -> Path:
    path = run_dir / "volume.json"
    _dump(path, result)
    return path


def load_tabular(run_dir: Path) -> TabularTable:
    """Reconstruct a TabularTable from the persisted tabular.json so the volume
    command can compute without re-reading the source."""
    data = json.loads((run_dir / "tabular.json").read_text(encoding="utf-8"))
    m = data["mapping"]
    mapping = TabularMapping(
        sheet=m["sheet"],
        station_col=m["station_col"],
        areas=[
            SeriesMapping(a["alias"], a["column"], a["header"], a["address"], a.get("sheet"))
            for a in m["areas"]
        ],
    )
    rows = []
    for r in data["rows"]:
        st = Station(
            r["station"]["original"],
            Decimal(r["station"]["metres"]),
            r["station"]["canonical_id"],
        )
        rows.append(
            TableRow(
                station=st,
                areas={k: Decimal(v) for k, v in r["areas"].items()},
                provenance=r["provenance"],
            )
        )
    return TabularTable(mapping=mapping, rows=rows)
