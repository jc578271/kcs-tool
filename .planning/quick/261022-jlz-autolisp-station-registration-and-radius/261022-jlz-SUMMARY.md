---
quick_id: 261022-jlz
slug: autolisp-station-registration-and-radius
status: complete
date: 2026-10-22
files_changed:
  - autolisp/hoang_566.dcl
  - autolisp/hoang_566.lsp
  - scripts/check_kl_export.py
  - scripts/check_cpdg_boundary.py
  - scripts/check_low_line.py (unchanged; re-run only)
checks:
  check_kl_export: pass
  check_cpdg_boundary: pass
  check_low_line: pass
---

# Quick 261022-jlz: Đăng ký ở tab Lý trình, bán kính chỉ cho Vẽ hình / Tính KL

> **Correction (debug h566-register-match, 2026-10-22).** Việc chuyển ô "Bán kính"
> khỏi Lý trình sang Vẽ hình/Tính KL là **hiểu sai của chúng tôi**; người dùng
> chưa từng duyệt thiết kế đó. Trạng thái đúng: **một** ô `v_rad`/`f_rad` nằm ở
> `station_gui` (Lý trình) và chỉ nơi đó sửa được bán kính. `kcs_gui` và `lt_gui`
> đọc `*CPDG-RAD*` đã lưu để lọc đối tượng, không có ô nhập. Các bullet DCL/GUI
> bên dưới đã được sửa theo trạng thái này.

## Việc đã làm

### DCL (`autolisp/hoang_566.dcl`)

- `station_gui`: giữ **một** row "Bán kính" (`v_rad`/`f_rad`), thêm row nút `op_dangky` nhãn "Đăng ký".
- `kcs_gui`: bỏ nút `op_giuak98`; không có ô "Bán kính" (chỉ đọc `*CPDG-RAD*`).
- `lt_gui`: không có ô "Bán kính" (chỉ đọc `*CPDG-RAD*`).
- Kết quả: đúng 1 ô `v_rad`/`f_rad` ở Lý trình, 0 ô ở Vẽ hình/Tính KL; `op_giuak98` không còn.

### LSP (`autolisp/hoang_566.lsp`)

- **Marker `H566REG`**: `cp-reg-app` (`regapp` idempotent qua `tblsearch "APPID"`) và `cp-reg-xdata` trả đúng một cặp `(-3 ("H566REG" (1000 . "TK")))`. Các pline copy trong `c:GIUAK98` được `entmake` kèm cặp này. Không dùng `entmod` sau đó, nên `kg-limit-copy`/EXTEND không làm mất marker.
- **Resolver tách khỏi radius**:
  - `cp-st-gs (recs)` — danh sách `(dx rec)` của guide hữu hạn.
  - `cp-st-resolve (box tlay gs)` — phần ghép text↔guide, `off`/`tkoff` luôn lấy từ `*cpdg-off*`/`*cpdg-tk-off*`; bỏ điều kiện radius dương và 2 lần lọc `cpg-disk`; `box` chỉ là bộ lọc tuỳ chọn (nil = cả bản vẽ).
  - `cp-st-dongs (box tlay dlay)` — wrapper mỏng `(cp-st-resolve box tlay (cp-st-gs (bc-records dlay)))`, chỉ còn dùng cho Đăng ký (scan layer nguồn).
  - `cp-reg-dongs (box tlay)` / `cp-reg-cens (box tlay)` — chỉ scan guide có marker `H566REG`; `cp-reg-dongs` trả row `((dx y) ename)`, `cp-reg-cens` trả `(dx y)`. `cp-st-cens` đã xoá (hết caller).
- **Đăng ký không dùng radius**: `kg-row-band` với `rad` nil lấy band từ midpoint các hàng lý trình liền kề; `kg-bnd-set (recs band skip)` chọn boundary theo giao box Y với band thay cho đĩa radius. `c:GIUAK98` gọi band nil và `cp-st-dongs` với layer nguồn; `*CPDG-RAD*` không còn tham gia.
- **Vẽ hình / Tính KL đọc registered guide**: `DANHCAP`, `BIENK98`, `c:CPDG` đổi `cp-st-cens` → `cp-reg-cens`. `cpg-export` bỏ tham số `dlay`, bỏ scan `bc-records dlay` và check XLINE/RAY; `drows`/`dall` lấy từ `cp-reg-dongs`/`cp-reg-recs`; mỗi registered row cho một tâm riêng, CSV vẫn gộp theo dx như cũ. Đã cập nhật `lt-gui-run` (`(cpg-export tlay klays box *CPDG-RAD* off)`) và `c:CPDGX`.
- **GUI wiring**: `station-gui-actions` có `op_dangky` → `(gui-request "station" "giuak98" "op")` **và** `f_rad` → `(gui-request "station" "Bán kính" "pick")`; `station-gui-fill` hiển thị `v_rad`. `gui-actions` bỏ `op_giuak98` và không còn `f_rad`/`v_rad`; `lt-gui-actions`/`lt-gui-fill` cũng không còn ô bán kính.
- **Sửa lỗi phát sinh khi chạy harness**:
  - `cpg-tim-near`: tie-break xác định (X nhỏ hơn) khi hai dóng cùng khoảng cách, không phụ thuộc thứ tự scan.
  - `kg-row-band`: guard nil cho `max`/`min` khi một phía band mở.
  - `kg-limit-copy`: band mở dùng `±1e12` cho `kg-clip-y` để copy không bị xoá oan.
  - `cp-st-resolve`: dedupe cùng X khác hàng bằng Y gần nhất, nhưng giữ cả hai nếu Y chồng nhau (đó là ambiguity thật trong cùng hàng).

### Harness

- `scripts/check_kl_export.py`
  - Stub host mới: `regapp` + `tblsearch "APPID"`, `entget` chỉ trả `-3` khi được hỏi, `entmake` lưu `-3`, `entmod` giữ `-3` vắng mặt, `entdel`, `ssget "X"`/`Drawing.match` hiểu filter `(-3 ("H566REG"))`.
  - Helper contract mới: thêm `cp-st-gs`, `cp-st-resolve`, `cp-reg-recs`, `cp-reg-dongs`, `cp-reg-cens`, `cp-reg-app`, `cp-reg-xdata`, `kg-st-band`, `kg-band-meet`; bỏ `cp-st-cens`.
  - Mọi fixture export/gt-run đăng ký guide trước khi chạy; `cpg-export` gọi 5 tham số.
  - Case mới: `c:GIUAK98` với `*CPDG-RAD*` nil vẫn tạo 2 copy có `H566REG`; sau khi xoá hết entity layer dóng nguồn, `cp-reg-dongs` vẫn trả đúng 2 tâm từ copy đã đánh dấu (guide không đánh dấu bị bỏ qua).
  - Case resolver: cùng một guide resolve được với rad 5.0, 60.0 và nil.
  - Assert DCL: có `op_dangky`, không có `op_giuak98`, đúng 1 `v_rad`/`f_rad` và nằm ở Lý trình; callback/fill bán kính chỉ ở `station-gui-actions`/`station-gui-fill`.
- `scripts/check_cpdg_boundary.py`: sửa bộ assert cũ đã lệch contract (bỏ `cpdg_gui`/`cp-gui-seed`/`cp-gui-rows`/`lt-gui-bind`, `cp-st-cens`, XLINE/RAY, `cpg-export` 4 tham số; thêm assert `H566REG`, `cp-reg-*`, band-based `kg-bnd-set`, `gui-seed`/`cp-gui-demo` hiện tại, builtin `equal` cho evaluator).
- `scripts/check_low_line.py`: không sửa.

## Kết quả check (chạy đúng lệnh yêu cầu)

```text
$ uv run --no-sync python -X utf8 scripts/check_kl_export.py
PASS: nine station-local guide copies: both endpoints, overlapping radii, opaque PICKSET, complete native EXTEND phases, finite edges, final copy clipping and failed-limit deletion; sources unchanged and one undo group closed
OFFLINE ONLY: bounded helper evaluation with host stubs; AutoCAD was not run and no drawing or live entity was read
exit 0
```

```text
$ uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py
PASS: CPDG seeds each open U center on its own LDXKC or TC layers; exact layer filter, one source gather, pre-run output snapshot; wall exclusions; owned, changed, closed group required for U; source curves untouched; WCS pick/zoom conversion; CPDGX reads dóng X and closed outlines and writes a read-only CSV; station grammar, X binding, AEA intervals, units, locale separators; the Ly Trinh tab writes one CSV for a picked KL list, and every KL layer keeps its own blank-or-area and interval volume
OFFLINE ONLY: bounded helper evaluation with host stubs; AutoCAD was not run, no drawing or geometry was read, and no native BOUNDARY/UNDO result was verified
exit 0
```

```text
$ uv run --no-sync python -X utf8 scripts/check_low_line.py
PASS: real low-line defuns: reverse-ray CCW junction choice on west/east/south/oblique arrivals and wraparound, deterministic equal-angle tie, all six tb-low-demo cases, permutation/reversal invariance, and empty/degenerate/split/tolerance/loop/reset shapes
OFFLINE ONLY: bounded helper evaluation with a local angle/last stub; AutoCAD was not run and no drawing or DWG was read. Host UAT pending.
exit 0
```

Encoding: cả `hoang_566.lsp` và `hoang_566.dcl` vẫn đúng 1 BOM UTF-8, CRLF-only (0 bare LF).

## Khác với plan

1. **Band thay radius đổi ngữ nghĩa clipping**: copy giờ trải từ midpoint hàng này tới midpoint hàng kề (thay vì cửa sổ ±radius). Vùng chỉ có một hàng lý trình thì band mở hai phía và copy giữ nguyên toàn bộ guide nguồn (trước đây bị cắt theo radius). Đây là hệ quả trực tiếp của việc bỏ radius khỏi Đăng ký; harness đã cập nhật theo (axis span `(0,249)…(1449,1800)`, single-row scan `(0.0, 1800.0)`, EXTEND 5 lần, boundary set `ibot/ifoot/itop/iwander/jfinite/jfoot`).
2. **Dedupe cùng X khác hàng** (không nằm trong plan): cùng một dóng có thể xuất hiện ở hai hàng với band mở; thay vì báo ambiguity, giữ copy gần Y của nhãn hơn. Y chồng nhau vẫn là ambiguity thật và giữ cả hai.
3. **Tie-break `cpg-tim-near`**: thêm chọn X nhỏ hơn khi hai dóng cùng khoảng cách, để kết quả không phụ thuộc thứ tự entity.
4. **`check_cpdg_boundary.py` phải sửa nhiều hơn dự kiến**: file này đã lệch contract từ trước (FAIL sẵn ở `cp-gui-seed`/`cp-gui-rows` và nhiều assert cũ). Đã sửa để phản ánh code hiện tại; evaluator dùng chung với `check_kl_export.py` giữ nguyên.
5. Không thêm registry/dict lưu trạng thái — marker XDATA trên pline là đủ như plan.

## Còn lại

- Host UAT trong AutoCAD (chưa chạy, đúng phạm vi plan): Đăng ký ở tab Lý trình → pline mới có XDATA `H566REG`; layoff layer dóng nguồn; Vẽ hình / Tính KL vẫn ra đúng tâm + bán kính.
- Chưa commit (theo yêu cầu).
