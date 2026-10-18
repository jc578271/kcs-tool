# Quick Task 261018-v1f: CPDG Excel export (TC + LDXKC, with lý trình) - Research

**Researched:** 2026-10-18
**Domain:** AutoLISP read-only export on the open drawing
**Confidence:** HIGH for repo integration and AutoLISP built-ins; MEDIUM for the dóng/outline geometry rule (no drawing was read)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- Người dùng chọn hai layer: layer chữ lý trình, và layer dóng tk.
- Dóng tk chỉ đi qua tim tuyến của mặt cắt. Không lấy tâm khung của bao LDXKC/TC làm mốc lý trình.
- Mỗi chữ lý trình gắn với dóng có khoảng cách ngang X nhỏ nhất. Không dùng khoảng cách Euclid tới bao.
- Bao LDXKC và bao TC của mặt cắt mà dóng đó đi qua tim nhận cùng lý trình đó.
- Mỗi dòng là một mặt cắt: lý trình, diện tích LDXKC, diện tích TC.
- Thêm khối lượng giữa hai mặt cắt liền nhau, tính riêng LDXKC và riêng TC, công thức (A1+A2)/2×L. L là hiệu lý trình thật, không phải lưới đều.
- Không lọc theo một đoạn Km nhập thêm.
- Một lệnh AutoLISP trên bản vẽ đang mở. Lệnh tự ghi CSV để Excel mở được.
- Không gọi Python. Không ghi xlsx. Không đụng file xlsm mẫu.

### Claude's Discretion
- Tên lệnh, cửa sổ chọn, thứ tự dòng, và cách xử lý dóng không có chữ hoặc không có bao.
- Độ chính xác khi ghi số, dấu phân cách CSV cho Excel tiếng Việt.
- Cách lấy diện tích bao kín đã có trên 566_CPDG_LDXKC và 566_CPDG_TC.

### Deferred Ideas (OUT OF SCOPE)
- Không có mục deferred riêng. Không thêm bộ lọc Km, không xuất xlsx/xlsm, không đụng hình học.
</user_constraints>

## Project Constraints (from CLAUDE.md)

| Directive | How this research complies |
|-----------|----------------------------|
| Windows local, AutoCAD + Office are the real environment | AutoLISP only; Registry-driven separators; no WSL/Python dependency in the command |
| Source files read-only; outputs are always new copies | `c:CPDGX` is read-only on the drawing and writes only the user-chosen CSV; no `entmod`/`entdel`/`entmake` |
| One calculation core, no second numeric path | The CSV formula mirrors `calc.py`; it is documented as a parallel export, not a golden source. No Python/MCP path is added |
| Auditability: every number names its source, formula and decision | Columns expose station text, metres, `L`, both areas, both volumes, and a `Ghi chu` for missing/duplicate data |
| Never save or mutate the source DWG / never touch the xlsm template | No DWG write, no xlsx, no xlsm, no `SAVE`/`QSAVE` |
| Quantities use documented rounding (`ROUND_HALF_UP`, 2 dp report cells) | Fixed formatter with an explicit half-up epsilon; CSV keeps 3 dp areas / 6 dp volumes and rounds only at the report cell |
| No new packages / no pandas / no extra framework | Zero new dependencies; AutoLISP built-ins + existing helpers |
| `PYTHONUTF8=1` for Python on this machine | Used in the checker/test command |
| Do not drive AutoCAD from the agent | Host APPLOAD + command run is a manual UAT checkpoint only |
| GSD workflow enforcement | Work is delivered as a quick-task plan/research, not as direct ad-hoc edits |

## Summary

The export is a small append to `autolisp/hoang_566.lsp`: one new command (`c:CPDGX`) that asks for the station-text layer and the dóng layer (reusing `cp-ask-lays`), reads the two existing CPDG result layers, binds each station text and each closed outline to its nearest dóng by horizontal X, sorts by lý trình, and writes an ASCII CSV with the same AEA formula as `src/kcs_core/calc.py`. It never edits the drawing, never opens a DWG, never calls Python, and never writes an xlsx.

Two findings dominate the plan:

1. **The machine is `en-US`**, not Vietnamese locale: `sList = ","`, `sDecimal = "."`, `LocaleName = "en-US"` `[VERIFIED: reg query HKCU\Control Panel\International, 2026-10-18]`. Hard-coding `;` and decimal comma would mis-parse every number in this Excel. Read `sList`/`sDecimal` at run time with `vl-registry-read` and format accordingly; write `sep=<sList>` as the first line.
2. **The current `c:CPDG` is the U-scan version at the lisp's last commit `44e24d3` (branch HEAD `6b0dde1`), not the CIRCLE-anchor version described by the r1b SUMMARY.** One layer per role; results land on `566_CPDG_LDXKC` / `566_CPDG_TC` `[VERIFIED: autolisp/hoang_566.lsp:4941-4944, 4991-4997]`. The export must be built against this code, and the stale SUMMARY must not be used as the contract.

**Primary recommendation:** `c:CPDGX` in `hoang_566.lsp`; closed-outline area from `vlax-curve-getArea`; station grammar mirrored from `src/kcs_core/station.py`; CSV written with the Windows locale separators, 3 dp areas and 6 dp volumes, no intermediate rounding.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Read station text / dóng / outlines | AutoCAD host (AutoLISP) | — | Only the host can read the open DWG; no Python in the locked scope |
| Station parsing | AutoLISP helper | Mirrors `src/kcs_core/station.py` | One grammar, two implementations; the Lisp cannot import Python |
| Closed-outline area | AutoCAD ActiveX (`vlax-curve-getArea`) | — | Analytic area including bulges; do not re-implement |
| AEA volume | AutoLISP helper | Mirrors `src/kcs_core/calc.py` | Same formula, same actual-station L; doubles instead of Decimal |
| CSV formatting / separators | AutoLISP helper | Windows registry (`sList`, `sDecimal`) | Matches the Excel that will open the file |
| File I/O | AutoLISP `open`/`write-line`/`close` | `getfiled` Save dialog | No Python, no COM, no xlsx |

## Standard Stack

No package is added. Everything needed is already in AutoLISP / ActiveX and the repo.

| Capability | Use | Why |
|------------|-----|-----|
| Read entities | `ssget "X"`, `entget`, `bc-records`, `bc-ent-box` | Existing, tested helpers; `bc-ent-box` returns `(ent minx miny maxx maxy)` in WCS |
| Exact layer match | `bc-lay-has` / `bc-lay-esc` | Case-insensitive; escapes `, * ? ~` before an `ssget` filter |
| Closed check | `tb-closed-p` | Existing helper for LWPOLYLINE/POLYLINE |
| Outline area | `(vlax-curve-getArea (vlax-ename->vla-object en))` | Autodesk-documented, one call, includes arc bulges `[CITED: help.autodesk.com/cloudhelp/2023/ENU/AutoCAD-AutoLISP-Reference/files/GUID-93C0A361-465A-400F-B26E-04E914242290.htm]` |
| Layer picker | `cp-ask-lays` | Existing one-object picker used by `c:CPDG` |
| File write | `open` / `write-line` / `close` | Documented AutoLISP file I/O `[CITED: help.autodesk.com/cloudhelp/2027/ENU/AutoCAD-AutoLISP-Reference/files/GUID-089A323F-21FF-4337-99A9-375758E23BA4.htm]` |
| Locale | `vl-registry-read "HKEY_CURRENT_USER\\Control Panel\\International"` `sList` / `sDecimal` | The exact separators Excel will use on this machine |

## Architecture Patterns

### Recommended Flow

```
c:CPDGX
  pick station-text layer (cp-ask-lays) ─┐
  pick dóng layer       (cp-ask-lays) ─┤
                                       ▼
  ssget "X" TEXT,MTEXT on text layer → entget group 1 → cpg-flat → cpg-station-m (metres)
  ssget "X" LINE/POLYLINE on dóng layer → bc-ent-box → x = box centre
  bc-records ("566_CPDG_LDXKC" "566_CPDG_TC") → tb-closed-p → vlax-curve-getArea
                                       ▼
  text  → nearest dóng by |text.x  - dong.x|   (one text per dóng)
  bao   → nearest dóng by |outline.x - dong.x| (sum all closed outlines per layer per dóng)
                                       ▼
  rows sorted by metres; duplicate metres deduped and reported
                                       ▼
  row i>0: L = m[i]-m[i-1]; KL = L*(A1+A2)/2 (full precision)
                                       ▼
  getfiled "csv" → open "w" → sep=<sList> → rows → close
  print counts, missing-data warnings, output path
```

### Where the code goes

- `autolisp/hoang_566.lsp`: append helpers and `(defun c:CPDGX ...)` after `c:CPDG` (file currently ends at `c:CPDG`, line 5184).
- `scripts/check_cpdg_boundary.py`: extend the offline checker (encoding, read-only, formula, pure-helper evaluation).
- No DCL change: the locked scope asks for a command with two layer picks, not a GUI row. Do not add a `cpdg_gui` control.
- No `src/` change: the Lisp cannot call Python; the CSV is a parallel export, not the golden path.

### Binding rule (prescriptive)

- `text.x` = centre of the TEXT/MTEXT **bounding box** via `bc-ent-box` (WCS), not DXF group 10. This sidesteps TEXT's OCS vs MTEXT's WCS difference and is alignment-independent.
- `dong.x` = centre of the dóng's bounding box (`bc-mid it 0`), which is exact for a vertical LINE.
- Both bind with `abs (x - dong.x)` — the user's horizontal-X rule applied consistently.
- Ties (two dóngs equidistant) keep the first in ascending-X order and print a warning; never guess silently.
- The rule assumes one dóng per section at a **distinct X**. If sections are stacked in Y at the same X, the rule cannot distinguish them; report `trùng X` and stop rather than attach outlines to the wrong section.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Area of a closed polyline with arc bulges | Green's theorem + arc-segment corrections | `vlax-curve-getArea` | The native call already includes bulges; hand arithmetic is where sign and sagitta bugs live |
| Entity bounding box | Vertex walk + bulge expansion | `bc-ent-box` | Already returns `(ent minx miny maxx maxy)`; used by CPDG/BOCAT |
| Layer-filtered gathering | A second `ssget` loop per role | `bc-records` + `bc-lay-has` | Existing filter, exact-name check, wildcard escaping |
| Station grammar | A new "find any number" parser | Mirror `station.py`'s Km-plus / Km-compact / bare-compact | One accepted grammar; unparseable text must be refused, not coerced |
| Number formatting | `rtos` with locale assumptions, or `fix (* v 1e6)` | Split integer/fraction, half-up, then join with `sDecimal` | `fix` is 32-bit; scaled areas/volumes can overflow |
| Separator discovery | Hard-coded `;` + decimal comma | `vl-registry-read sList/sDecimal` | The actual machine is `en-US` (`, .`); a hard-coded Vietnamese pair breaks it |
| File encoding | Writing Vietnamese into a legacy MBCS file | ASCII-only CSV content | ASCII is identical in MBCS and UTF-8; diacritics buy nothing in a data file |

## Matching `compute_aea`

The repo contract is exactly:

```python
length = m2 - m1
volume = length * (a1 + a2) / Decimal(2)   # src/kcs_core/calc.py:180-181
```

The Lisp can match the **method**:

- one row per station, sorted ascending by real metres;
- `L = m2 - m1` from the station text, never a fixed grid;
- `V = L * (A1 + A2) / 2.0` with no intermediate rounding;
- report rounding is 2 dp ROUND_HALF_UP, and only at the report cell. The CSV is a data export, so write **3 dp areas and 6 dp volumes** and let Excel round; pre-rounding intervals and then summing changes the total (`sum-then-round` ≠ `round-then-sum`).

It cannot match **bit-for-bit**:

- AutoLISP uses doubles; `calc.py` uses `Decimal`.
- `vlax-curve-getArea` returns the analytic polyline area (bulges included); the Python path densifies arcs and uses shapely `Polygon.area` (`src/kcs_core/area.py`). The two inputs differ by a tiny amount.

Therefore: compare at the 2 dp report cell, never by string equality; document that the CSV is a parallel double-precision computation, not a golden fixture.

Units: the project's own fixture is `$INSUNITS 6` (metres) — `tests/fixtures/bvhc_dot13_excerpt.dxf:910-912`. Still read `(getvar "INSUNITS")`: if 4 (mm) or 5 (cm), convert areas to m² before writing; if 0, print "giả định mét" and proceed; if anything else, warn and write raw drawing units. Do not silently label mm² as m².

## CSV for the actual Excel

Verified on this machine (read-only registry query, 2026-10-18):

| Setting | Value |
|---------|-------|
| `HKCU\Control Panel\International\LocaleName` | `en-US` |
| `sList` (Excel delimiter) | `,` |
| `sDecimal` (Excel decimal) | `.` |

So the default target is **comma-delimited, dot-decimal** — not the Vietnamese `;`/`,` pair. Implement:

```lisp
(setq sep (vl-registry-read "HKEY_CURRENT_USER\\Control Panel\\International" "sList"))
(setq dec (vl-registry-read "HKEY_CURRENT_USER\\Control Panel\\International" "sDecimal"))
(if (or (/= (type sep) 'STR) (= sep "") (= sep dec)) (setq sep ","))
(if (or (/= (type dec) 'STR) (= dec "")) (setq dec "."))
```

Then: first line `sep=<sep>`; header and every row joined with `sep`; numbers formatted with `dec`. Quote a field only when it contains `sep` or `"` (double the quote). Header in ASCII: `Ly trinh | Ly trinh (m) | DT LDXKC (m2) | DT TC (m2) | L (m) | KL LDXKC (m3) | KL TC (m3) | Ghi chu`.

Why ASCII: the `open` encoding argument is tied to the Unicode engine, and Autodesk's pages disagree on the gate (`open` says "LISPSYS 1 or 2 enables Unicode"; the compatibility page says `0` and `2` are MBCS and `1` is Unicode). Do not depend on that. ASCII content is byte-identical under every engine and removes the BOM question entirely; the station text is flattened to `[KkMm0-9+.,]` anyway, so no Vietnamese can reach a cell. If Vietnamese headers are ever wanted, gate on `(getvar "LISPSYS") = 1` and open with `"utf8-bom"`.

`sep=` is an Excel-open hint, not a standards directive: verify once in the host UAT by double-clicking the file. If it is not honoured, the registry values already match the machine's Excel, so the file still opens correctly here.

## Common Pitfalls

1. **MTEXT formatting codes.** Group 1 of MTEXT is raw (`\P`, `{}`, `\fArial|b0;`, `\H2.5x;`). Flatten by keeping only `K k M m 0-9 + . ,` and dropping spaces before parsing; never feed the raw string to `atof`.
2. **TEXT vs MTEXT insertion points.** TEXT group 10 is OCS; MTEXT group 10 is WCS. Use the bounding-box centre (`bc-ent-box`) for both and the problem disappears.
3. **32-bit `fix` overflow.** `(fix (* area 1e6))` overflows for large areas/volumes. Split: `ip = (fix v)`, `frac = (fix (+ (* (- v ip) scale) 0.5 (* scale 1e-9)))`, handle a carry when `frac = scale`, then pad `frac` to `n` digits. Test a 1e9-scale value in the checker.
4. **Float half-up.** `1.225*100 = 122.49999999999999` rounds down with a naive `+0.5`. Add a scale-relative epsilon (`+ 0.5 + scale*1e-9`) and test `1.225 @ 2 dp -> 1.23`; this matches Excel ROUND / the project's `ROUND_HALF_UP` policy. Comment the epsilon as a float workaround.
5. **Open or self-intersecting outlines.** Require `tb-closed-p` and `getArea > 0`; skip and count the rest. Do not write a 0 for a missing outline.
6. **More than one boundary per pick.** `-BOUNDARY` can create several entities at one point (islands). Sum every closed outline on the role layer bound to that dóng, and put the count in `Ghi chu`.
7. **Stale outlines.** The export reads whatever is on `566_CPDG_LDXKC`/`566_CPDG_TC`; it cannot know which run produced them. Print per-station outline counts so a duplicate/old set is visible; do not pretend to validate freshness.
8. **Station text in a block/ATTRIB.** `ssget` on `TEXT,MTEXT` cannot see attributes inside an `INSERT`. If no station text is found on the picked layer, say so explicitly and name the likely cause (explode or pick the real text layer).
9. **Dóng type.** `bc-records` gathers LINE/LWPOLYLINE/POLYLINE/ARC/CIRCLE/ELLIPSE/SPLINE but **not** `XLINE`/`RAY`. A true XLINE/RAY has no usable finite bbox; either refuse it with a named message or read DXF 10/11 directly. Do not silently produce an empty dóng list.
10. **Duplicate stations.** Two texts can parse to the same metres. Keep the first after sorting, print the duplicate pair, and never emit two row keys that would create a zero-length interval.
11. **Stacked sections.** The whole rule is X-based. If two dóngs share the same X, stop with a message instead of assigning outlines arbitrarily.
12. **Locale hard-coding.** The machine is `en-US`; a `;`/comma CSV would turn `30087.000` into a text cell or a wrong number. Registry detection is the fix.
13. **CSV injection.** Flattening + station grammar means a cell can never start with `=`, `+`, `-`, or `@`; notes are our own ASCII strings. Do not add a free-text column from the drawing.
14. **Encoding gate in the repo.** The checker requires exactly one UTF-8 BOM and CRLF-only in `hoang_566.lsp`; new lines must preserve both.
15. **Stale r1b documentation.** The r1b SUMMARY describes a CIRCLE-anchor flow that the lisp's last commit `44e24d3` replaced with the U-scan flow. Build against the current `c:CPDG`, not the SUMMARY.

## Code Examples

### Area of a closed outline

```lisp
;; Source: Autodesk vlax-curve-getArea (VLA-object, Real or nil)
(defun cpg-area (en / obj a)
  (setq obj (vlax-ename->vla-object en))
  (setq a (vl-catch-all-apply 'vlax-curve-getArea (list obj)))
  (if (or (vl-catch-all-error-p a) (not (numberp a)) (<= a 0.0)) nil a)
)
```

### AEA and fixed formatting

```lisp
;; V = L * (A1 + A2) / 2, same as src/kcs_core/calc.py:181
(defun cpg-aea (a1 a2 L) (* L (/ (+ a1 a2) 2.0)))

;; half-up, no 32-bit overflow, decimal char from sDecimal
(defun cpg-fixed (v n dec / sign ip frac scale s)
  (setq sign (if (< v 0.0) "-" "") v (abs v))
  (setq ip (fix v))
  (setq scale (expt 10.0 n))
  (setq frac (fix (+ (* (- v ip) scale) 0.5 (* scale 1e-9))))
  (if (>= frac scale) (setq ip (1+ ip) frac 0))   ; carry, e.g. 1.9999999 @ 6 dp
  (setq s (itoa (fix frac)))
  (while (< (strlen s) n) (setq s (strcat "0" s)))
  (strcat sign (itoa ip) dec s)
)
```

### Station grammar to mirror

```python
_KM_PLUS = re.compile(r"^Km\s*(\d+)\s*\+\s*(\d+)([.,]\d+)?$", re.I)
_KM_COMPACT = re.compile(r"^Km\s*(\d{5,6})([.,]\d+)?$", re.I)
_BARE_COMPACT = re.compile(r"^(\d{5,6})([.,]\d+)?$")
```

`Km30+087 -> 30087`, `Km30+763,93 -> 30763.93`, `Km30087 -> 30087`. Anything else is unparseable and skipped with a count; never coerce a bare ambiguous `30.087`.

### CSV write

```lisp
(setq fp (open path "w"))
(if fp
  (progn
    (write-line (strcat "sep=" sep) fp)
    (write-line (cpg-csv header sep) fp)
    (foreach row rows (write-line (cpg-csv row sep) fp))
    (close fp)
  )
)
```

No `command`, no `entmod`, no `entdel`, no undo group; the command is strictly read-only.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|-------------|-----------|---------|----------|
| AutoCAD | APPLOAD + command | ✓ | 2025 | — |
| Excel | open the CSV | ✓ | Office16 | — |
| Python | offline checker only | ✓ | 3.12.10 | — |
| uv | offline checker | ✓ | 0.11.28 | `python -X utf8` directly |
| Windows locale keys | CSV separators | ✓ | en-US: `,` / `.` | defaults `,` / `.` |
| AutoCAD MCP | not used | — | — | manual APPLOAD (host UAT) |

**Missing with no fallback:** none. Host APPLOAD/command execution is a manual checkpoint; do not drive AutoCAD from the agent.

## Validation Architecture

### Test framework

| Property | Value |
|----------|-------|
| Framework | `scripts/check_cpdg_boundary.py` (offline Lisp source/helper checker) + pytest for the rest of the repo |
| Config file | none — the checker is the harness |
| Quick run | `PYTHONUTF8=1 uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py` |
| Full suite | `PYTHONUTF8=1 uv run python -m pytest -q --tb=short` |

### Checks the plan must add

- [ ] `c:CPDGX` exists, balanced, and is read-only: no `entmod`, `entdel`, `entmake`, `command`, `vla-put-*`, `vla-delete`.
- [ ] Two `cp-ask-lays` calls; `bc-records` over exactly `566_CPDG_LDXKC` and `566_CPDG_TC`; `tb-closed-p`; `vlax-curve-getArea`; `vl-load-com`.
- [ ] `getfiled` + `open` + `write-line` + `close`; first written line is `sep=`.
- [ ] AEA formula `(* L (/ (+ a1 a2) 2.0))` present; rows sorted before the interval loop.
- [ ] Registry reads for `sList`/`sDecimal`.
- [ ] Pure-helper evaluation: `Km30+087 -> 30087`, `Km30+763,93 -> 30763.93`, `Km30087 -> 30087`, garbage -> nil; nearest-dóng tie behavior; `1.225 @ 2dp -> 1.23`; a 1e9-scale fixed format does not overflow.

### Manual host UAT (user-run, not automated)

1. APPLOAD on a disposable drawing copy; confirm the load-time demos stay silent.
2. Run `CPDGX`, pick the station-text layer and the dóng layer, save a CSV.
3. Compare one station's LDXKC/TC area with AutoCAD's `AREA`/object property; confirm `vlax-curve-getArea` includes the bulge.
4. Hand-check one interval: `L*(A1+A2)/2`.
5. Double-click the CSV in Excel: columns split, numbers are numeric (not text), and the delimiter/decimal match the machine.

## Security Domain

`security_enforcement` is true (absent = enabled).

| ASVS Category | Applies | Control |
|---------------|---------|---------|
| V2 Authentication | no | Local read-only command |
| V3 Session Management | no | — |
| V4 Access Control | no | — |
| V5 Input Validation | yes | Closed station grammar; closed-outline filter; exact layer match; unparseable input skipped and reported |
| V6 Cryptography | no | — |

| Threat | STRIDE | Mitigation |
|--------|--------|------------|
| CSV formula injection from drawing text | Tampering | Flatten to `[KkMm0-9+.,]`; notes are command-owned ASCII; no free-text column |
| Drawing mutation by the export | Tampering | No `entmod`/`entdel`/`entmake`/`command`; checker asserts it |
| Wrong-section binding | Tampering | Horizontal-X rule, tie warnings, duplicate-X stop, per-station counts |
| Silent unit error | Tampering | Read `INSUNITS`; convert mm/cm; warn on unitless/unknown |
| Garbled CSV in Excel | Tampering | Registry separators; ASCII content; host UAT double-click |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Each section has one dóng at a distinct X; sections are not stacked at the same X | Binding rule | Outlines attach to the wrong station; mitigated by a duplicate-X stop |
| A2 | The only closed polylines near a dóng on the two result layers are that section's outlines | Binding rule | A legend/sample outline is summed in; mitigated by per-station counts |
| A3 | Station labels are standalone TEXT/MTEXT on the picked layer, not attributes inside a block | Pitfalls | No rows exported; mitigated by an explicit "no text found" message |
| A4 | `vlax-curve-getArea` includes arc bulges and matches AutoCAD's AREA for the outline | Don't Hand-Roll | Area error; verify once in host UAT |
| A5 | Drawings are in metres (`INSUNITS 6`), as the project fixture is | Units | 1e6 area error; mitigated by reading INSUNITS |
| A6 | `vl-registry-read` is available in the user's AutoCAD | CSV | Fall back to `,`/`.` (the verified machine values) |
| A7 | `-BOUNDARY` creates closed polylines (not regions) with the current CPDG settings | Area gathering | Region entities skipped; count them and report |
| A8 | `sep=` is honoured by the user's Excel | CSV | The registry values still match this machine; host UAT verifies |

## Open Questions

1. **Total row?** CONTEXT asks for per-station rows plus interval volumes, not a total. Recommend no total row; the user can sum in Excel.
2. **Include `L (m)`?** Recommend yes — it makes the AEA checkable in one glance and costs one column.
3. **Sum multiple outlines per role per station?** Recommend sum, with `Ghi chu` naming the count. The current CPDG can create several boundaries per role.
4. **Vietnamese headers?** Recommend ASCII headers to keep the file encoding-proof; if the user insists, gate on `LISPSYS 1` and write `utf8-bom`.

## Sources

### Primary (HIGH confidence)
- `src/kcs_core/calc.py:177-184` — actual-station L and `V = L*(A1+A2)/2` at full precision (read this session).
- `src/kcs_core/station.py:18-23` — station grammar (read this session).
- `autolisp/hoang_566.lsp:4870` — `c:CPDG`; `:4941-4944` role→result-layer mapping; `:4991-4997` U-scan seeding; `:4286-4288` `-BOUNDARY`; `:2277-2283` `bc-records`; `:1930-1934` `bc-ent-box`; `:2162-2167` `bc-lay-has`; `:2149-2160` `bc-lay-esc` (read this session).
- `scripts/check_cpdg_boundary.py:263-265` — one UTF-8 BOM, CRLF-only gate (read this session).
- `tests/fixtures/bvhc_dot13_excerpt.dxf:910-912` — `$INSUNITS 70 6` (metres).
- `git log`: the lisp's last commit is `44e24d3` "fix(cpdg): seed each U center from one layer per role" (branch HEAD `6b0dde1`); the r1b SUMMARY's CIRCLE-anchor flow is stale. The offline checker is green on this source.

### Verbatim source-of-truth quotes

```
src/kcs_core/calc.py:180-181
            length = m2 - m1  # actual station difference (D-08)
            volume = length * (a1 + a2) / Decimal(2)  # full precision (D-14)

src/kcs_core/station.py:18-21
_KM_PLUS = re.compile(r"^Km\s*(\d+)\s*\+\s*(\d+)([.,]\d+)?$", re.I)
_KM_COMPACT = re.compile(r"^Km\s*(\d{5,6})([.,]\d+)?$", re.I)
_BARE_COMPACT = re.compile(r"^(\d{5,6})([.,]\d+)?$")
_BARE_AMBIG = re.compile(r"^(\d{1,3})([.,]\d+)$")

autolisp/hoang_566.lsp:4942-4943
      (if ldx (setq roles (cons (list "566_CPDG_LDXKC" ldx) roles)))
      (if tc (setq roles (cons (list "566_CPDG_TC" tc) roles)))

autolisp/hoang_566.lsp:4991-4997
              (foreach role roles
                (setq outlay (car role) lays (cadr role))
                (foreach it (cp-role-items box lays (cadr gather))
                  (if (setq seed (cp-u-pt it))
                    (setq jobs (cons (list outlay seed) jobs))
                  )
                )
              )

autolisp/hoang_566.lsp:4288
  (command "_.-BOUNDARY" (trans pt 0 1) "")

scripts/check_cpdg_boundary.py:264-265
    assert raw.startswith(b"\xef\xbb\xbf") and raw.count(b"\xef\xbb\xbf") == 1, "one BOM required"
    assert raw.count(b"\n") == raw.count(b"\r\n"), "CRLF only"

tests/fixtures/bvhc_dot13_excerpt.dxf:910-912
$INSUNITS
 70
6

HKCU\Control Panel\International (reg query, 2026-10-18)
    sList    REG_SZ    ,
    sDecimal    REG_SZ    .
    LocaleName    REG_SZ    en-US
```

### Secondary (MEDIUM confidence)
- Autodesk, `vlax-curve-getArea` — `(vlax-curve-getArea curve-obj)`, VLA-object, returns Real or nil, Windows only: `https://help.autodesk.com/cloudhelp/2023/ENU/AutoCAD-AutoLISP-Reference/files/GUID-93C0A361-465A-400F-B26E-04E914242290.htm`
- Autodesk, `open` — `(open filename mode [encoding])`, `"utf8"` / `"utf8-bom"`, added AutoCAD 2021: `https://help.autodesk.com/cloudhelp/2027/ENU/AutoCAD-AutoLISP-Reference/files/GUID-089A323F-21FF-4337-99A9-375758E23BA4.htm`
- Autodesk LISPSYS — `0 and 2 = MBCS (legacy), 1 = Unicode`; initial value 1: `https://help.autodesk.com/view/OARX/2025/ENU/?guid=GUID-31FD1A96-C002-434E-8684-63D50BE0CF94` and the 2022 system-variable page.
- Windows registry `HKCU\Control Panel\International` — read-only query this session: `LocaleName=en-US`, `sList=,`, `sDecimal=.`.
- Excel separator/locale behavior (secondary): `https://compararhojasdecalculo.com/en/csv-separator-comma-or-semicolon/`, `https://www.ablebits.com/office-addins-blog/change-excel-csv-delimiter/`.

### Tertiary (LOW confidence)
- `sep=<delimiter>` first-line behavior — widely used, not fetched from an official Microsoft page in this session; verify by double-clicking the CSV in the host UAT.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — no new packages; built-ins and existing helpers were read.
- Architecture: HIGH for repo integration; MEDIUM for the geometric binding rule (no drawing was opened by design).
- Pitfalls: HIGH for encoding/locale/overflow; MEDIUM for MTEXT/attribute edge cases.

**Research date:** 2026-10-18
**Valid until:** 2026-11-17 (30 days; stable host behavior)
