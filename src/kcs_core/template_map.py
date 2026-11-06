"""05-03 KCS template map: fail-closed selection, structural fingerprint, and
mapped cell-diff (DOC-01, D-03, D-05, D-06, D-07, D-08, D-10).

Headless contracts for the 05-04 Excel COM fill. No Excel host is touched here:
templates are inspected read-only through openpyxl (keep_vba=True, data_only=False)
and zipfile, never saved. Quantity comparisons happen only via
GoldenProfile.round_report (2 dp, ROUND_HALF_UP) so a mapped core-versus-Excel
comparison uses the same quantization as every other report cell (D-03, D-16).

Rules enforced in this module from the phase decisions:
- Template selection is exact-or-prompt: an empty candidate list raises, only a
  nearer different range is never auto-picked (D-06), and an explicit path must
  pass classify + fingerprint + capacity (D-07, D-08) with no override.
- validate_fingerprint collects every D-08 mismatch into one list; select_template
  raises a single TemplateMapError carrying that list.
- cell_diff walks the core mapping's insertion order and reports the first plus
  every remaining mapped mismatch; totals-only agreement is insufficient (D-03).

Path resolution: callers provide a search root inside the run owner's workspace;
committed fingerprint fixtures remain repository-local. Runtime output trees and
escaping links are excluded from template discovery.
"""

import json
import os
import re
import stat
import zipfile
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

import openpyxl
from openpyxl.utils import coordinate_to_tuple

from kcs_core.golden import GoldenProfile
from kcs_core.station import Station, parse_station


class TemplateMapError(Exception):
    """Domain error with an errors: list[str] (same shape as ReconcileError)."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


_PRINT_OUT = re.compile(r'Sheets\("([^"]+)"\)\.PrintOut')
_KM_TOKEN = re.compile(r"Km\s*\d+\+\d+(?:[.,]\d+)?|Km\s*\d{5,6}(?:[.,]\d+)?", re.I)


@dataclass
class Fingerprint:
    """Structural fingerprint of a K95/K98 template (D-08).

    k_class, sheet_count, sheets, print_set, print_areas, has_vba, package_parts,
    identity, station_table, required_sheets, writable_inputs, derived_formulas,
    defined_names, capacity_rows, capacity_lifts mirror the committed
    template_fingerprint_{k95|k98}.json fixture key shapes.
    """

    k_class: str
    sheet_count: int
    sheets: list[str]
    print_set: list[str]
    print_areas: dict[str, str | None]
    has_vba: bool
    package_parts: dict[str, int]
    identity: dict
    station_table: str
    required_sheets: list[str]
    writable_inputs: list[dict]
    derived_formulas: dict[str, list[dict]]
    defined_names: list[str]
    capacity_rows: int
    capacity_lifts: int

    @classmethod
    def from_expected(cls, expected: dict) -> "Fingerprint":
        """Build a Fingerprint directly from a fixture-shaped expected dict."""
        return cls(
            k_class=expected["k_class"],
            sheet_count=len(expected["sheets"]),
            sheets=list(expected["sheets"]),
            print_set=list(expected["print_set"]),
            print_areas=dict(expected.get("print_areas", {})),
            has_vba=expected["has_vba"],
            package_parts=dict(expected.get("package_parts", {})),
            identity=dict(expected.get("identity", {})),
            station_table=expected.get("station_table", ""),
            required_sheets=list(expected.get("required_sheets", [])),
            writable_inputs=[
                dict(wi) for wi in expected.get("writable_inputs", [])
            ],
            derived_formulas={
                role: [dict(c) for c in cells]
                for role, cells in expected.get("derived_formulas", {}).items()
            },
            defined_names=list(expected.get("defined_names", [])),
            capacity_rows=expected.get("capacity_rows", 0),
            capacity_lifts=expected.get("capacity_lifts", 0),
        )


@dataclass
class CellDiff:
    """One mapped core-versus-Excel cell mismatch after report rounding (D-03)."""

    sheet: str
    ref: str
    core: str
    excel: str


@dataclass
class CellDiffReport:
    """first is the first mismatch; diffs lists every mismatch in map-walk order.

    Totals-only agreement is insufficient (D-03): a per-station or interval
    L/V mismatch is reported even when totals match.
    """

    first: CellDiff | None
    diffs: list[CellDiff] = field(default_factory=list)


def _fixture_path(k_class: str) -> Path:
    k = k_class.upper()
    candidates = [
        Path(__file__).resolve().parent / "tests" / "fixtures"
        / f"template_fingerprint_{k}.json",
        Path(__file__).resolve().parents[2] / "tests" / "fixtures"
        / f"template_fingerprint_{k}.json",
    ]
    for p in candidates:
        if p.exists():
            return p
    raise TemplateMapError(
        [f"missing template fingerprint fixture for {k_class} (D-08)"]
    )


def load_cell_map(k_class: str, expected: dict | None = None) -> dict:
    """Return the committed fixture cell map for k_class (writable_inputs,
    derived_formulas including interval_length/interval_volume/printed_total/
    per_station_area, defined_names, package_parts, capacity_rows,
    capacity_lifts). 05-04 mapped_projection calls this; it must not rediscover
    cells. An explicit `expected` dict wins."""
    if expected is not None:
        return expected
    return json.loads(_fixture_path(k_class).read_text(encoding="utf-8"))


def classify_template(path: Path) -> str | None:
    """K95/K98/None from a parent folder name (I3).

    The matcher scans each parent folder name for the K95 token 'Dap nen K95'
    (rejecting any name carrying the excluded le/thay/Dao tokens) or the K98
    token 'Dap K98' (rejecting any name carrying the le token). lề, đào and
    thay đất are out of this phase (T-05-02)."""
    path = Path(path)
    for parent in path.parents:
        name = parent.name
        if "Dap nen K95" in name and not any(x in name for x in ("le", "thay", "Dao")):
            return "K95"
        if "Dap K98" in name and "le" not in name:
            return "K98"
    return None


def parse_range_from_name(path: Path) -> tuple[str, str] | None:
    """Extract the start/end station originals from a template filename.

    Accepts both ``Km30+620 - Km30+800`` and ``Km30087-Km30220``. Only Km-prefixed
    tokens that parse to a Station (never an ambiguous bare-int like ``13``) are
    used; the first two distinct tokens are start then end."""
    tokens = _KM_TOKEN.findall(Path(path).name)
    stations: list[str] = []
    seen: set[str] = set()
    for tok in tokens:
        key = re.sub(r"\s+", "", tok).lower()
        if key in seen:
            continue
        seen.add(key)
        if isinstance(parse_station(tok), Station):
            stations.append(tok)
    if not stations:
        return None
    if len(stations) == 1:
        return stations[0], stations[0]
    return stations[0], stations[1]


def _metres(label) -> Decimal | None:
    res = parse_station(str(label))
    return res.metres if isinstance(res, Station) else None


def _range_matches(path: Path, start: str, end: str) -> bool:
    pr = parse_range_from_name(path)
    if not pr:
        return False
    start_m = _metres(start)
    end_m = _metres(end)
    file_s, file_e = pr
    if start_m is None or end_m is None:
        return False
    # Km30+087 and Km30087 share canonical metres (D-12).
    return _metres(file_s) == start_m and _metres(file_e) == end_m


def _print_set_from_workbook(wb) -> list[str]:
    """Ordered print set from the ``code in`` sheet's A1 VBA ``Sub lnloc()``.

    D-10 / DOC-01: the template's own print list is authoritative, not the
    worksheet tab order and not a guessed universal K95/K98 list. Read-only;
    never save. An empty result is a later mismatch (DOC-02), never a fallback.
    Operates on an already-open workbook so fingerprint() can reuse its single
    load (review I5)."""
    code = wb["code in"] if "code in" in wb.sheetnames else None
    text = code["A1"].value or "" if code else ""
    return list(_PRINT_OUT.findall(str(text)))


def print_set_from_macro(template: Path) -> list[str]:
    """Ordered print set from the ``code in`` sheet's A1 VBA ``Sub lnloc()``.

    Thin open-load-call-close wrapper around _print_set_from_workbook; public
    behavior unchanged (test_template_selection pins it)."""
    wb = openpyxl.load_workbook(template, keep_vba=True, data_only=False)
    try:
        return _print_set_from_workbook(wb)
    finally:
        wb.close()


def _in_bounds(ws, ref: str) -> bool:
    """True when a single-cell ref lies within the worksheet's used bounds.

    openpyxl Worksheet has no ``__contains__``, so ``ref in ws`` iterates row
    tuples and is always False — the old membership gate made every live set
    structurally empty (gap 1, DOC-01). A row/column bounds test sees live
    cells; an out-of-bounds ref is dropped (fail-closed)."""
    try:
        row, col = coordinate_to_tuple(ref)
    except Exception:
        return False
    return row <= ws.max_row and col <= ws.max_column


def _station_capacity(writable_inputs: list[dict]) -> tuple[int, int]:
    """capacity_rows = distinct rows among live-present writable cells whose
    role is station_input or station_area; capacity_lifts = distinct rows among
    live-present lift_input cells (gap 2).

    The old L-column heuristic counted non-empty sample-data rows and matched no
    real template (the committed K95 value 82 matched none of the six samples,
    which all carry 29 station rows). Counting distinct mapped rows from the
    live-filtered writable set fingerprint() already builds makes capacity a
    property of the mapped band, so data rows compare against mapped cells
    (review C3)."""
    station_rows: set[int] = set()
    lift_rows: set[int] = set()
    for wi in writable_inputs:
        role = wi.get("role")
        try:
            row, _ = coordinate_to_tuple(wi.get("ref", ""))
        except Exception:
            continue
        if role in ("station_input", "station_area"):
            station_rows.add(row)
        elif role == "lift_input":
            lift_rows.add(row)
    return len(station_rows), len(lift_rows)


def fingerprint(template: Path) -> Fingerprint:
    """Live structural fingerprint of a K95/K98 template (D-08, T-05-01).

    Reads package parts via zipfile namelist, worksheets/print areas/defined
    names via read-only openpyxl, and the print set from the code-in macro.
    Never saves (T-05-01). Live writable_inputs are the mapped writable cells
    that are not formulas; derived_formulas collect only cells whose value is a
    formula string (starts with '=') so a formula turned into a plain value is
    caught by validate_fingerprint (D-08 mapped formulas)."""
    template = Path(template)
    zname: list[str] = []
    if template.suffix.lower() == ".xlsm":
        try:
            with zipfile.ZipFile(template) as z:
                zname = z.namelist()
        except (zipfile.BadZipFile, OSError):
            zname = []
    has_vba = "xl/vbaProject.bin" in zname
    package_parts = {
        "ctrlProps": sum(1 for n in zname if "ctrlProps" in n),
        "ole": sum(1 for n in zname if "embeddings/oleObject" in n),
        "externalLinks": sum(1 for n in zname if "externalLinks" in n),
        "printerSettings": sum(1 for n in zname if "printerSettings" in n),
    }

    wb = openpyxl.load_workbook(template, keep_vba=True, data_only=False)
    try:
        sheets = list(wb.sheetnames)
        k_class = classify_template(template) or ""
        expected = load_cell_map(k_class) if k_class else {}

        print_set = _print_set_from_workbook(wb)
        print_areas: dict[str, str | None] = {}
        for name in print_set:
            ws = wb[name] if name in sheets else None
            print_areas[name] = ws.print_area if (ws is not None and ws.print_area) else None

        defined_names: list[str] = []
        try:
            names = wb.defined_names
            values = names.values() if hasattr(names, "values") else names
            defined_names = [getattr(dn, "name", str(dn)) for dn in values]
        except Exception:
            defined_names = []

        writable_inputs: list[dict] = []
        for wi in expected.get("writable_inputs", []):
            sheet, ref = wi.get("sheet"), wi.get("ref")
            ws = wb[sheet] if sheet in sheets else None
            if ws is None or not _in_bounds(ws, ref):
                continue
            val = ws[ref].value
            if isinstance(val, str) and val.startswith("="):
                continue  # a writable input must not be a formula
            writable_inputs.append(dict(wi))

        derived_formulas: dict[str, list[dict]] = {
            role: []
            for role in ("per_station_area", "interval_length",
                         "interval_volume", "printed_total")
        }
        for role, cells in expected.get("derived_formulas", {}).items():
            out: list[dict] = []
            for cell in cells:
                sheet, ref = cell.get("sheet"), cell.get("ref")
                ws = wb[sheet] if sheet in sheets else None
                if ws is None or not _in_bounds(ws, ref):
                    continue
                val = ws[ref].value
                if isinstance(val, str) and val.startswith("="):
                    out.append({"sheet": sheet, "ref": ref})
            derived_formulas[role] = out

        capacity_rows, capacity_lifts = _station_capacity(writable_inputs)
    finally:
        wb.close()

    return Fingerprint(
        k_class=k_class,
        sheet_count=len(sheets),
        sheets=sheets,
        print_set=print_set,
        print_areas=print_areas,
        has_vba=has_vba,
        package_parts=package_parts,
        identity=dict(expected.get("identity", {})),
        station_table=expected.get("station_table", ""),
        required_sheets=list(expected.get("required_sheets", [])),
        writable_inputs=writable_inputs,
        derived_formulas=derived_formulas,
        defined_names=defined_names,
        capacity_rows=capacity_rows,
        capacity_lifts=capacity_lifts,
    )


def _writable_key(wi: dict) -> tuple[str, str]:
    return wi.get("sheet", ""), wi.get("ref", "")


def validate_fingerprint(fp: Fingerprint, expected: dict) -> list[str]:
    """Collect every D-08 mismatch into one list (never raise; no override).

    Compares k_class, required sheets, writable inputs, derived formulas (each
    per_station_area/interval_length/interval_volume/printed_total role and cell),
    defined names, print set, print areas, station table, has_vba, package parts,
    and station/lift capacity against the expected fixture dict."""
    errors: list[str] = []
    exp_class = expected.get("k_class")
    if exp_class and fp.k_class != exp_class:
        errors.append(f"k_class mismatch: expected {exp_class}, got {fp.k_class} (D-08)")

    for name in expected.get("required_sheets", []):
        if name not in fp.sheets:
            errors.append(f"missing required sheet: {name} (D-08)")

    expected_w = [_writable_key(wi) for wi in expected.get("writable_inputs", [])]
    live_w = {_writable_key(wi) for wi in fp.writable_inputs}
    for key in expected_w:
        if key not in live_w:
            errors.append(f"missing writable input {key[0]}!{key[1]} (D-08)")

    for role, cells in expected.get("derived_formulas", {}).items():
        live = {(c.get("sheet"), c.get("ref")) for c in fp.derived_formulas.get(role, [])}
        if role not in fp.derived_formulas:
            errors.append(f"missing derived formula role: {role} (D-08)")
        for cell in cells:
            key = (cell.get("sheet"), cell.get("ref"))
            if key not in live:
                errors.append(f"missing derived formula {role} {key[0]}!{key[1]} (D-08)")

    live_names = set(fp.defined_names)
    for name in expected.get("defined_names", []):
        if name not in live_names:
            errors.append(f"missing defined name: {name} (D-08)")

    exp_print = expected.get("print_set", [])
    if fp.print_set != exp_print:
        errors.append(
            f"print set mismatch: expected {exp_print}, got {fp.print_set} (D-10)"
        )
    for name in fp.print_set:
        if not fp.print_areas.get(name):
            errors.append(f"missing print area for {name} (D-12)")

    if not fp.station_table:
        errors.append("missing station table (D-08)")

    exp_vba = expected.get("has_vba")
    if fp.has_vba != exp_vba:
        errors.append(f"has_vba mismatch: expected {exp_vba}, got {fp.has_vba} (D-08)")

    exp_parts = expected.get("package_parts", {})
    for part in ("ctrlProps", "ole", "externalLinks", "printerSettings"):
        if fp.package_parts.get(part) != exp_parts.get(part):
            errors.append(
                f"package_parts.{part} mismatch: expected {exp_parts.get(part)}, "
                f"got {fp.package_parts.get(part)} (D-08)"
            )

    if fp.capacity_rows < expected.get("capacity_rows", 0):
        errors.append(
            f"capacity_rows {fp.capacity_rows} below expected "
            f"{expected.get('capacity_rows', 0)} (D-08/D-07)"
        )
    if fp.capacity_rows <= 0:
        errors.append("capacity_rows must be greater than 0 (D-08)")
    if fp.capacity_lifts < expected.get("capacity_lifts", 0):
        errors.append(
            f"capacity_lifts {fp.capacity_lifts} below expected "
            f"{expected.get('capacity_lifts', 0)} (D-08/D-07)"
        )
    return errors


def _fingerprint_gate(
    path: Path, k_class: str, expected: dict, station_count: int, lift_count: int
) -> None:
    """Fingerprint + capacity gate (D-08, D-07). Raises TemplateMapError listing
    every structural mismatch or any capacity shortfall; there is no override.

    D-07 lift capacity is a property of lift-bearing maps only (review W5): a
    station-grain map that maps no lift_input cells never demands lift capacity,
    so lift_count is not a template demand for it. The station_count gate is
    unchanged."""
    if classify_template(path) != k_class:
        raise TemplateMapError([f"template {path} is not a {k_class} template (D-08)"])
    fp = fingerprint(path)
    errors = validate_fingerprint(fp, expected)
    if station_count > fp.capacity_rows:
        errors.append(
            f"requested station_count {station_count} exceeds capacity_rows "
            f"{fp.capacity_rows} (D-07)"
        )
    has_lift_inputs = any(
        wi.get("role") == "lift_input" for wi in expected.get("writable_inputs", [])
    )
    if has_lift_inputs and lift_count > fp.capacity_lifts:
        errors.append(
            f"requested lift_count {lift_count} exceeds capacity_lifts "
            f"{fp.capacity_lifts} (D-07)"
        )
    if errors:
        raise TemplateMapError(errors)


_RUNTIME_ROOTS = {"runs", "out", "scratch", "logs", "screenshots"}


def _is_reparse(path: Path) -> bool:
    try:
        info = path.lstat()
    except OSError:
        return False
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        return True
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction and is_junction())


def _within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def _template_candidates(root: Path):
    """Walk regular template files without following escaping links or run output."""
    root = Path(root).resolve(strict=True)
    if not root.is_dir() or root.name.casefold() in _RUNTIME_ROOTS:
        return
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    path = Path(entry.path)
                    try:
                        is_dir = entry.is_dir(follow_symlinks=False)
                        is_file = entry.is_file(follow_symlinks=False)
                    except OSError as exc:
                        raise TemplateMapError([f"cannot inspect template candidate {path}: {exc}"]) from exc
                    if _is_reparse(path):
                        resolved = path.resolve(strict=False)
                        if not _within(resolved, root):
                            raise TemplateMapError(
                                [f"template candidate escapes template search root: {path}"]
                            )
                        if path.suffix.lower() == ".xlsm" and path.is_file():
                            yield path
                        continue
                    if is_dir:
                        if current == root and path.name.casefold() in _RUNTIME_ROOTS:
                            continue
                        stack.append(path)
                    elif is_file and path.suffix.lower() == ".xlsm":
                        if not _within(path.resolve(strict=True), root):
                            raise TemplateMapError(
                                [f"template candidate escapes template search root: {path}"]
                            )
                        yield path
        except OSError as exc:
            raise TemplateMapError([f"cannot inspect template search root {current}: {exc}"]) from exc


def select_template(
    templates_root: Path,
    k_class: str,
    start: str,
    end: str,
    explicit: Path | None = None,
    station_count: int = 0,
    lift_count: int = 0,
    expected: dict | None = None,
) -> Path:
    """Fail-closed template selection (D-06, D-07, D-08, D-10).

    - explicit is fingerprint-gated and must be the same class; never the
      nearest range.
    - Otherwise exactly one exact K-class + range match auto-selects after the
      fingerprint + capacity gate.
    - Zero exact matches collects same-class candidates that pass the gate and
      raises requiring an explicit path.
    - Multiple exact matches raises listing them.
    An empty candidate list raises TemplateMapError, never an auto-picked
    neighbour (D-06).

    `expected` overrides the committed cell map (load_cell_map already accepts
    the override); it selects which map validates, never bypassing the gate."""
    k_class = k_class.upper()
    root_lexical = Path(os.path.abspath(templates_root))
    try:
        templates_root = root_lexical.resolve(strict=True)
    except OSError as exc:
        raise TemplateMapError([f"template search root is unavailable: {root_lexical}"]) from exc
    if not templates_root.is_dir():
        raise TemplateMapError([f"template search root is not a directory: {templates_root}"])
    expected = load_cell_map(k_class, expected)

    if explicit is not None:
        path = Path(explicit)
        if not path.is_absolute():
            path = root_lexical / path
        lexical_path = Path(os.path.abspath(path))
        if not _within(lexical_path, root_lexical) or not _within(
            path.resolve(strict=False), templates_root
        ):
            raise TemplateMapError([f"explicit template is outside the selection root: {path}"])
        _fingerprint_gate(path, k_class, expected, station_count, lift_count)
        return path

    paths = list(_template_candidates(templates_root))
    exact = [
        path for path in paths
        if "~$" not in path.name
        and classify_template(path) == k_class
        and _range_matches(path, start, end)
    ]
    if len(exact) == 1:
        _fingerprint_gate(exact[0], k_class, expected, station_count, lift_count)
        return exact[0]
    if len(exact) > 1:
        raise TemplateMapError(
            [
                "multiple exact templates match "
                f"{start}..{end}: {[str(p) for p in exact]} (D-06); pass explicit"
            ]
        )

    same_class: list[Path] = []
    for path in paths:
        if "~$" in path.name or classify_template(path) != k_class:
            continue
        try:
            _fingerprint_gate(path, k_class, expected, station_count, lift_count)
            same_class.append(path)
        except TemplateMapError:
            continue
    raise TemplateMapError(
        [
            "no exact template matches "
            f"{start}..{end} (D-06); compatible same-class candidates: "
            + ", ".join(str(p) for p in same_class)
            + " — pass explicit"
        ]
    )


def _report_str(value, profile: GoldenProfile) -> str:
    """Quantize one mapped cell to the report policy before string compare (D-03).

    None stays None (None-versus-None is not a diff); a non-numeric value is
    compared by its raw string."""
    if value is None:
        return "None"
    try:
        return str(profile.round_report(Decimal(str(value))))
    except Exception:
        return str(value)


def cell_diff(core: dict, excel: dict, profile=None) -> CellDiffReport:
    """Report first plus every remaining mapped core-versus-Excel difference
    (D-03, D-05). Map-walk order is the core mapping's insertion order, not
    sorted by magnitude (DOC-01 ordering).

    core/excel are sheet -> ref -> value. Both sides quantize with
    GoldenProfile.round_report before string compare; equal post-round values
    (1.234 vs 1.23 vs 1.230) are not diffs and a 0.01 gap after round_report is
    (D-03 adjacency). Per-station areas, interval L/V, and printed totals are
    ordinary mapped refs — no totals-only shortcut."""
    profile = profile or GoldenProfile()
    diffs: list[CellDiff] = []
    excel_sheets = excel if isinstance(excel, dict) else {}
    for sheet in core:
        excel_map = excel_sheets.get(sheet, {}) if isinstance(excel_sheets.get(sheet), dict) else {}
        for ref, core_val in core[sheet].items():
            excel_val = excel_map.get(ref) if ref in excel_map else None
            c = _report_str(core_val, profile)
            e = _report_str(excel_val, profile)
            if c != e:
                diffs.append(CellDiff(sheet=sheet, ref=ref, core=c, excel=e))
    return CellDiffReport(first=diffs[0] if diffs else None, diffs=diffs)
