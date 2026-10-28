# Quick Task: Split the AutoLISP monolith into small files

**Researched:** 2026-10-28
**Domain:** AutoLISP file layout, load-time semantics, offline regression harness
**Confidence:** HIGH for the current code layout and harness; MEDIUM for native AutoCAD load behavior (not run here)

## Summary

There is exactly **one monolith**: `autolisp/hoang_566.lsp` — **11,076 lines / 451,963 bytes / 483 top-level `defun`s** — plus `autolisp/hoang_566.dcl` (396 lines, unchanged by this task). `[VERIFIED: measured byte/line scan this session]` There is no build, installer, or packaging script that consumes the Lisp tree; only five offline Python checks read it. `[VERIFIED: `grep` over repo excluding `.planning/`]`

The safe split is **purely mechanical and contiguous**: cut the monolith at verified top-level boundaries into 12 modules under `autolisp/src/`, and replace `hoang_566.lsp` with a ~50-line native loader. No function body, name, or geometric logic changes. The strongest proof of a clean cut is `concat(modules minus per-file BOM) == original minus BOM`, byte-for-byte.

**Primary recommendation:** keep the APPLOAD target at `autolisp/hoang_566.lsp` and the DCL beside it (so `gui-path` keeps working), and make the loader resolve its own folder via `findfile` → APPLOAD registry history (the exact mechanism `gui-path` already uses), then `(load ...)` each module with a clear fail-closed message.

## Current state (verified)

| Item | Value |
|---|---|
| Lisp source | `autolisp/hoang_566.lsp`, 11,076 lines, 451,963 B, UTF-8 **BOM** + **CRLF** only |
| DCL | `autolisp/hoang_566.dcl`, 396 lines, 6,784 B, BOM + CRLF |
| Top-level `defun` | 483 (489 textual incl. 6 nested `*error*` handlers) |
| Top-level non-defun forms | 14: `(vl-load-com)`; 11 demo self-checks; `(setq *cp-in-err* nil)`; `(gui-snap-once)` `[VERIFIED: depth-0 parse, lines listed below]` |
| Commands | `c:DANHCAP`, `c:BIENK98`, `c:BOCAT`, `c:GIUAK98`, `c:H566`, `c:H566DONGTK`, `c:CPDG`, `c:BOK98`, `c:BOLOPDAP`, `c:CPDGX` |
| Dialogs | `station_gui`, `kcs_gui`, `lt_gui`, `layers_gui`, `common_conflict` in one DCL, loaded by string key `[VERIFIED: autolisp/hoang_566.dcl:1,142,272,329,364; hoang_566.lsp:4507,4518]` |
| Offline consumers | `scripts/check_cpdg_boundary.py`, `check_kl_export.py`, `check_low_line.py`, `check_h566_activex.py`, `check_h566_registration_perf.py` |

## Load flow and load-time side effects

`gui-path` resolves the DCL in this order — the same order the new loader must use for its own folder:

```lisp
(setq dcl (findfile "C:/h566/hoang_566.dcl"))
(setq lsp (findfile "hoang_566.lsp"))
(setq dcl (findfile (strcat (vl-filename-directory lsp) "/hoang_566.dcl")))
(setq dcl (findfile "hoang_566.dcl"))
```
then the APPLOAD history:
```lisp
(setq key (strcat "HKEY_CURRENT_USER\\" key "\\Profiles\\" prof "\\Dialogs\\Appload\\History"))
(setq raw (vl-registry-read key (strcat "File" (itoa n))))
```
`[VERIFIED: autolisp/hoang_566.lsp:4063-4101]`

This registry path is the only mechanism here that survives **APPLOAD with an absolute path outside the support search path** (the actual working mode; debug artifacts show `APPLOAD D:/cty566/kcs-tool/autolisp/hoang_566.lsp`).

AutoLISP resolves function calls at **call time**, not definition time, so module ordering only matters for the 14 top-level forms. The live file proves this: `lt-gui-run` calls `cpg-export` ~5,300 lines later `[VERIFIED: autolisp/hoang_566.lsp:5365 calls cpg-export defined at :10681]`.

Top-level side effects to preserve, all adjacent to their demo:
`983, 1120, 1536, 3014, 3121, 4422, 6654, 7603, 9752, 10452, 10547` (self-checks), `7355 (setq *cp-in-err* nil)`, `11076 (gui-snap-once)`. None crosses a proposed cut, so no cross-module ordering dependency is introduced.

## Recommended structure (exact contiguous boundaries)

Cut lines are verified at parenthesis depth 0. Ranges are inclusive and cover 1–11076 with no gap or overlap.

| File | Old lines | Size | Dominant content |
|---|---|---|---|
| `autolisp/hoang_566.lsp` | new | ~50 lines | loader only (APPLOAD entry kept) |
| `autolisp/src/00-core.lsp` | 1–149 | 7.0 KB | `h566-*` entget/COM readers, `(vl-load-com)` |
| `autolisp/src/10-trim.lsp` | 150–1807 | 58.0 KB | `tb-*`, demos, `c:DANHCAP` |
| `autolisp/src/20-k98-side.lsp` | 1808–2207 | 17.4 KB | `kb-*`, `c:BIENK98` |
| `autolisp/src/30-bocat.lsp` | 2208–2850 | 23.4 KB | `bc-*` box packing, `c:BOCAT` |
| `autolisp/src/40-register.lsp` | 2851–4050 | 53.0 KB | `kg-*`, `cp-reg-*`, `c:GIUAK98` |
| `autolisp/src/50-screens.lsp` | 4051–5373 | 50.6 KB | `gui-path`, `gui-*`, layer list dialog, snapshot |
| `autolisp/src/60-report.lsp` | 5374–6581 | 54.7 KB | `ltq-*` KL report, `c:H566` dialog loop |
| `autolisp/src/70-geom.lsp` | 6582–7608 | 32.9 KB | `cp-inside/hit/seed`, `cp-bo-*`, zoom |
| `autolisp/src/80-sections.lsp` | 7609–8915 | 56.1 KB | `cp-role/cell/k98-*`, `c:H566DONGTK` |
| `autolisp/src/85-dap.lsp` | 8916–9396 | 23.2 KB | `cp-dap-items/hit/jobs/audit` |
| `autolisp/src/90-output.lsp` | 9397–10273 | 47.0 KB | `cp-out-*`, DAP path/valid/accept, `cp-bo-run`, `c:CPDG/BOK98/BOLOPDAP` |
| `autolisp/src/95-export.lsp` | 10274–11076 | 28.8 KB | `cpg-*` station parsing/AEA/CSV, `c:CPDGX`, `(gui-snap-once)` |
| `autolisp/hoang_566.dcl` | unchanged | 6.6 KB | keep here so `gui-path` needs no edit |

These slices sum to **451,960 B**, exactly the original 451,963 B minus its 3-byte BOM (verified by re-joining the slices). `[VERIFIED: byte scan this session]`

Each module keeps **one UTF-8 BOM + CRLF only** (Vietnamese layer/dialog strings would be mis-decoded without a BOM). Filenames stay ASCII.

Optional, only after the contiguous split is proven: move `cp-dap-path/span/covers/valid/accept/taken` (9537–9676) into `85-dap.lsp` to keep the mandatory DAP invariant in one file, and move `c:H566` next to `50-screens`. Both are depth-0, top-level-free moves, but they break byte-exact concat proof — defer.

## Native loader (no libraries, no renames)

Keep the APPLOAD target and DCL where they are. Loader outline:

```lisp
(vl-load-com)                       ; required before vlax-product-key

(defun h566-home ( / lsp key prof n raw hit)
  ;; same order as gui-path: C:/h566, findfile, APPLOAD history
  ... )
(defun h566-load-file (dir name / path res)
  (setq path (strcat dir "/src/" name))
  (setq res (vl-catch-all-apply 'load (list path)))
  (if (vl-catch-all-error-p res)
    (progn (princ (strcat "\nH566: thiếu/lỗi module " path " — "
                          (vl-catch-all-error-message res)
                          "\nKhông nạp tiếp. Không tắt SECURELOAD; thêm "
                          dir " vào TRUSTEDPATHS rồi APPLOAD lại."))
           nil)
    T))
(setq *H566-MODULES* '("00-core.lsp" "10-trim.lsp" ... "95-export.lsp"))
(setq *H566-HOME* (h566-home))
(if *H566-HOME*
  (progn (setq *H566-OK* T)
         (foreach m *H566-MODULES*
           (if (and *H566-OK* (not (h566-load-file *H566-HOME* m))) (setq *H566-OK* nil))))
  (princ "\nH566: không xác định được thư mục chứa hoang_566.lsp. APPLOAD bằng đường dẫn tuyệt đối."))
```

Rules: `(vl-load-com)` must run in the loader (before home resolution); stop at the first missing module (no half-loaded command set); re-loading on a second APPLOAD is safe because defun redefinition is idempotent and `gui-snap-once` is guarded by `*H566-GUI-LOADED*` `[VERIFIED: autolisp/hoang_566.lsp:5139-5146]`.

`*H566-MODULES*` is the single source of truth: the Python checks parse it from the entry file instead of duplicating the list.

## Offline regression impact (small, contained)

| Script | How it reads source today | Minimal change |
|---|---|---|
| `check_cpdg_boundary.py` | own `SRC.read_bytes()` + one-BOM/CRLF/balance asserts (478–489) | add `load_lsp_text()`: parse `*H566-MODULES*` from the entry, read each file, assert one BOM + CRLF **per file**, strip BOMs, join; replace 480–483 |
| `check_kl_export.py` | `load_source()` 80–96; plus a direct whole-file read at **2550** | use `ev.load_lsp_text()` in both places |
| `check_h566_activex.py` | direct read + whole-file `entget` regex (19–20) | use `ev.load_lsp_text()` (otherwise modules silently escape the scan) |
| `check_low_line.py`, `check_h566_registration_perf.py` | call `kl.load_source()` | no change |

`defun_span` works unchanged on concatenated text (offsets align because `strip_lisp` preserves length). `case_dap_source_extent` `[VERIFIED: scripts/check_kl_export.py:4449, wired at :5460]` keeps passing because it resolves real defuns by name from the combined text.

## Pitfalls

1. **Module not found under APPLOAD absolute path.** `findfile "hoang_566.lsp"` only searches the support path/CWD. Must fall back to the APPLOAD `History` registry key, exactly as `gui-path` does. `[VERIFIED: autolisp/hoang_566.lsp:4067-4101]`
2. **AutoCAD security prompt.** `load` of a path outside `TRUSTEDPATHS` triggers the file-loading security check. Do **not** set `SECURELOAD=0`; instruct the user to trust `autolisp/` once. `[ASSUMED — native behavior not run this session]`
3. **Lost BOM on a module** silently corrupts Vietnamese string literals (`"Nối nét thấp"`, `"Đáy đắp"`, dialog labels). Enforce one BOM + CRLF per file in the harness.
4. **Cutting mid-defun.** A single misplaced line yields an unbalanced module that still loads (error swallowed by `vl-catch-all-apply`). The byte-exact concat check is the guard.
5. **A module added to the loader but not to the Python list** (or vice versa) makes offline checks pass while missing real code. Parse the loader list instead of duplicating it.
6. **Partial load leaves stale commands** from a previous APPLOAD. Fail closed with a named message rather than continuing.
7. **DAP invariant.** This task must not touch `cp-dap-pt`, `cp-pocket`, `bc-union`, or their bounds. `autolisp.md` remains mandatory: peer bound from `bc-union(out)` after mandatory Taluy + actual bottom, one pass, no recursive expansion, no validation relaxation. `[VERIFIED: autolisp.md:9-27,38-44]`

## Validation

Offline (allowed; no AutoCAD/DWG/Excel/MCP/GUI):

```bash
uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py
uv run --no-sync python -X utf8 scripts/check_kl_export.py
uv run --no-sync python -X utf8 scripts/check_low_line.py
uv run --no-sync python -X utf8 scripts/check_h566_activex.py
uv run --no-sync python -X utf8 scripts/check_h566_registration_perf.py
```

Add to the harness (cheap, directly targeted):

- **Cut integrity:** `b"".join(read(f)[3:] for f in modules) == original[3:]` (byte-for-byte).
- **Function preservation:** committed `autolisp/defun-inventory.txt` with the 483 sorted top-level names; assert set equality and count 483. No renames allowed.
- **Load-time preservation:** each of the 11 demo self-check names appears exactly once as `(vl-catch-all-apply '<demo> nil)`; `(vl-load-com)` and `(gui-snap-once)` appear exactly once.
- **Module-list agreement:** every file named in `*H566-MODULES*` exists; no extra `src/*.lsp` is unlisted.

Native AutoCAD verification is **manual and not performed**; never report it as passed.

## Recommended tasks

1. **Mechanical contiguous split + loader.** Create the 12 modules at the exact ranges above (one BOM + CRLF each), replace `autolisp/hoang_566.lsp` with the loader, leave `hoang_566.dcl` untouched. Prove byte-exact concat.
2. **Point the five offline checks at the split tree.** Implement `load_lsp_text()` in `check_cpdg_boundary.py` (parsing `*H566-MODULES*`), switch `check_kl_export.py` (two sites) and `check_h566_activex.py`; run all five scripts.
3. **Preservation guard.** Add `autolisp/defun-inventory.txt` plus the cut-integrity / inventory / module-list asserts; confirm `case_dap_source_extent` still passes.

Overall complexity: **mechanical but high-volume** (11k lines, 483 defuns). Risk is clerical, not design; the byte-exact concat check reduces it to near zero. Do not combine with functional edits.

## Assumptions log

| # | Claim | Risk if wrong |
|---|---|---|
| A1 | AutoCAD honors a per-file UTF-8 BOM in `.lsp` (as the current single file relies on) | Vietnamese literals decode incorrectly in a module |
| A2 | `load` of a file in the APPLOAD folder is covered by the folder trust the user already granted | extra manual TRUSTEDPATHS step |
| A3 | APPLOAD by absolute path records the file under `...\Dialogs\Appload\History` | loader cannot self-locate; needs support path |

## Sources

- `autolisp/hoang_566.lsp` — measured layout, `gui-path` (4063–4101), dialogs (4507–4518), forward ref (5365/10681), snapshot (5139–5146) — read this session.
- `autolisp/hoang_566.dcl` — dialog blocks (1, 142, 272, 329, 364).
- `scripts/check_cpdg_boundary.py` (13, 478–489, 522–525), `scripts/check_kl_export.py` (77–96, 2550, 4449, 5460), `scripts/check_h566_activex.py` (19–20), `scripts/check_low_line.py`, `scripts/check_h566_registration_perf.py` (215, 413, 583).
- `autolisp.md` (mandatory DAP rules, regression commands).
- GitNexus: kcs-tool is **not indexed**; impact analysis is live text/call-site only.
