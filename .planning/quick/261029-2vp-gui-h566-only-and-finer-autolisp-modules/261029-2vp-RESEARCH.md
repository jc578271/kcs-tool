# Quick 261029-2vp — Chỉ còn `H566` và chia module AutoLISP mịn hơn: Research

**Researched:** 2026-10-29
**Domain:** AutoLISP (AutoCAD), manifest loader, offline source reader
**Confidence:** MEDIUM (mã nguồn đọc trực tiếp là HIGH; cơ chế hủy lệnh native là ASSUMED)

## Summary

Baseline hiện tại: entry `autolisp/hoang_566.lsp` (205 dòng) nạp 12 module theo một
manifest literal `*H566-MODULES*`; toàn bộ chương trình là 11.281 dòng, **483 defun**,
**14 form mức 0**, **10 lệnh `c:`**. Trong 10 lệnh chỉ `c:H566` là cửa vào GUI; 7 lệnh
còn lại được gọi nội bộ từ đúng một `cond` trong `gui-op`, và 2 lệnh (`c:BOCAT`,
`c:CPDGX`) không có caller nào trong Lisp.

Việc cần làm là **đổi tên 9 defun lệnh thành hàm private** (`h566-op-*`), sửa đúng
7 callsite dispatch, rồi **giữ nguyên byte thân hàm** trong khi chia lại thành 43
module theo inputs/screens/actions/functions/utils. Không đổi DCL, không đổi hình học,
không đổi logic DAP.

Điểm chặn quan trọng: bộ đọc offline hiện chứng minh bảo toàn bằng cách **ghép byte
các module theo manifest** (`scripts/check_cpdg_boundary.py:694-712`). Với cách chia
theo tính năng (không còn là các khoảng liền mạch), phép ghép byte sẽ sai thứ tự và
phải thay bằng chứng minh **theo từng defun** (tên sau map + thân byte-identical) cộng
với **thứ tự 14 form mức 0**. Đây là thay đổi bắt buộc, không phải nới lỏng test.

**Khuyến nghị chính:** 3 task — (1) đổi tên 9 lệnh + dispatcher + retired-name sweep
trong loader; (2) chia 43 module theo bảng dưới, giữ nguyên thân hàm/BOM/CRLF;
(3) chuyển `--compare-ref` sang proof theo defun và cập nhật các assertion chuỗi.

## Task Constraints (từ yêu cầu và CLAUDE.md)

- Chỉ `c:H566` là lệnh công khai. Không alias lệnh cũ. Không thêm tab/tính năng GUI.
- Không chạy CAD/DWG/Excel/GUI/MCP/COM; không sửa nguồn ngoài `autolisp/` + `scripts/`
  đọc nguồn + README. Không tuyên bố đã kiểm chứng native.
- Giữ nguyên `hoang_566.dcl`; giữ BOM UTF-8 + CRLF cho mọi file `.lsp`; tên biến
  loader scoped như hiện tại.
- `autolisp.md`: `cp-dap-pt` phải giữ nguyên thứ tự Taluy + Đáy đắp vào `out`, rồi
  `(setq ub (bc-union out))`, một lượt gom; không đổi hộp/tia/zoom.
- Ba lỗi baseline (`cpdg`, `activex`, `registration perf`) **không sửa**.

## 1. Lệnh công khai hiện tại và map đổi tên

10 defun `c:` (đo trực tiếp từ nguồn, `scratch/span_scan.out`):

| # | Defun hiện tại | File:dòng | Dòng | Caller |
|---|---|---|---:|---|
| 1 | `c:BOCAT` | `autolisp/commands/bocat.lsp:469` | 174 | **không có** |
| 2 | `c:CPDGX` | `autolisp/commands/csv-export.lsp:793` | 9 | **không có** |
| 3 | `c:BIENK98` | `autolisp/commands/k98-side.lsp:155` | 238 | `gui-op` |
| 4 | `c:DANHCAP` | `autolisp/commands/trim.lsp:1442` | 217 | `gui-op` |
| 5 | `c:CPDG` | `autolisp/functions/boundary-output.lsp:871` | 1 | `gui-op` |
| 6 | `c:BOK98` | `autolisp/functions/boundary-output.lsp:872` | 1 | `gui-op` |
| 7 | `c:BOLOPDAP` | `autolisp/functions/boundary-output.lsp:873` | 1 | `gui-op` |
| 8 | `c:GIUAK98` | `autolisp/functions/registration.lsp:946` | 254 | `gui-op` |
| 9 | `c:H566DONGTK` | `autolisp/functions/sections.lsp:885` | 109 | `gui-op` |
| 10 | `c:H566` | `autolisp/screens/quantities.lsp:1149` | 59 | **GIỮ** (APPLOAD/người dùng) |

Map private tối thiểu (một tiền tố, không đụng tên helper hiện có
`h566-object|live-p|stop|kind|rgb|width|read|polyverts|tail|read|retag`,
`h566-perf`, `h566-radius-p`):

```lisp
c:BOCAT      -> h566-op-bocat
c:CPDGX      -> h566-op-cpdgx
c:BIENK98    -> h566-op-bienk98
c:DANHCAP    -> h566-op-danhcap
c:CPDG       -> h566-op-cpdg
c:BOK98      -> h566-op-bok98
c:BOLOPDAP   -> h566-op-bolopdap
c:GIUAK98    -> h566-op-giuak98
c:H566DONGTK -> h566-op-dongtk
c:H566       -> không đổi
```

**Callsite Lisp duy nhất** — `gui-op` (`autolisp/screens/dialogs.lsp:615-621`):

```lisp
( (= key "giuak98") (c:GIUAK98) )
( (= key "bienk98") (c:BIENK98) )
( (= key "danhcap") (c:DANHCAP) )
( (= key "dongtk") (c:H566DONGTK) )
( (= key "bok98") (c:BOK98) )
( (= key "bolopdap") (c:BOLOPDAP) )
( T (c:CPDG) )
```

Chỉ đổi tên hàm trong 7 dòng; **giữ nguyên key string** (`"giuak98"`, `"dongtk"`, …),
whitelist `member` ở `dialogs.lsp:590-591`, và các `action_tile` string
(`dialogs.lsp:391-428`). Toàn bộ callback DCL là string tĩnh `"(gui-request ...)"`,
không có quoted-symbol callback hay dispatch động nào khác — đã kiểm tra 33
`action_tile` trong đúng 1 file.

**Không có caller nào khác** trong `autolisp/`. `c:BOCAT`/`c:CPDGX` sau khi đổi tên
thành hàm private sẽ không còn điểm vào (vẫn giữ thân hàm; `bc-*`, `cpg-export` vẫn
được dùng bởi DAP và `lt-gui-run` qua `dialogs.lsp:1315`).

**Caller ngoài Lisp phải sửa** (không được bỏ assertion, chỉ đổi tên):

| File:dòng | Nội dung phải đổi |
|---|---|
| `scripts/check_cpdg_boundary.py:697-712` | bỏ so khớp `joined_bytes == expected`; thay proof theo defun (mục 4) |
| `scripts/check_cpdg_boundary.py:709` | `... == 10` → đúng **1** lệnh `c:` và phải là `c:H566` |
| `scripts/check_cpdg_boundary.py:989` | `body(name)` closure → áp map trước `defun_span` |
| `scripts/check_cpdg_boundary.py:1046-1047` | `"(c:H566DONGTK)"` → `"(h566-op-dongtk)"`; `body("c:H566DONGTK")` qua map |
| `scripts/check_cpdg_boundary.py:1054-1055` | `body("c:CPDG")`, `body("c:BOK98")` qua map |
| `scripts/check_cpdg_boundary.py:1105` | danh sách `c:BIENK98`, `c:DANHCAP` qua map |
| `scripts/check_cpdg_boundary.py:1108,1122,1391` | `body("c:GIUAK98"/"c:H566"/"c:CPDGX")` qua map |
| `scripts/check_kl_export.py:89-91` | `body(name)` → `name = ev.rename(name)` (một chỗ, phủ hầu hết caller) |
| `scripts/check_kl_export.py:144` | HELPERS literal `c:CPDGX c:H566 c:H566DONGTK` → tên private (giữ `c:H566`) |
| `scripts/check_kl_export.py:1698,1799,7913` | key `h["c:giuak98"]` → `h["h566-op-giuak98"]` |
| `scripts/check_kl_export.py:6203,6209-6210` | chuỗi dispatch `(c:GIUAK98)`… → `(h566-op-*)` (vẫn đủ 7 callsite) |
| `scripts/check_kl_export.py:6232,6905-6908,7312,7358,7364,7371,7805,7965-7984` | body/text assertion theo tên cũ → map hoặc tên mới |
| `scripts/check_kl_export.py:2041` | `"lt-gui-quad-run" in body("c:H566")` — giữ, `c:H566` không đổi |
| `scripts/check_low_line.py:270,376` | `body("c:DANHCAP")` → map (dùng `kl.load_source`) |
| `scripts/check_h566_registration_perf.py:215` | `h["c:giuak98"]` → `h["h566-op-giuak98"]` |
| `autolisp/README.md:7-22` | bảng module + tên lệnh |

Chi tiết: `check_low_line.py` và `check_h566_registration_perf.py` gọi
`kl.load_source()/kl.without_defun`, nên chỉ cần map trong `check_kl_export.load_source`
là chúng tự đúng. Thêm một hằng dùng chung:

```python
DEFUN_RENAMES = {
    "c:bocat": "h566-op-bocat", "c:cpdgx": "h566-op-cpdgx",
    "c:bienk98": "h566-op-bienk98", "c:danhcap": "h566-op-danhcap",
    "c:cpdg": "h566-op-cpdg", "c:bok98": "h566-op-bok98",
    "c:bolopdap": "h566-op-bolopdap", "c:giuak98": "h566-op-giuak98",
    "c:h566dongtk": "h566-op-dongtk",
}
def rename(name): return DEFUN_RENAMES.get(name.lower(), name)
```

Lưu ý: `defun_span` tìm `(defun {name} ` trên text đã strip comment; tên mới không
chứa ký tự đặc biệt nên dùng lại nguyên cơ chế.

## 2. Hủy tên lệnh cũ khi nạp lại trong cùng phiên

Vấn đề: xóa `defun c:X` khỏi nguồn **không** làm `X` biến mất trong một phiên AutoCAD
đã nạp bản cũ; người dùng vẫn gõ được và nó chạy thân hàm cũ.

- `(setq c:X nil)` **không** được dùng: chỉ đặt value cell, không gỡ đăng ký lệnh.
- AutoLISP Reference có `vl-acad-undefun` để hủy một defun đã định nghĩa
  `[CITED: help.autodesk.com ... GUID-65E4D9A2-AD28-4C5A-9E5B-2B4D9C0F0F1E]`. Trang
  không fetch được trong phiên này (404/JS), và ghi chú về "command list" của nó
  **chưa đọc được**, nên toàn bộ hành vi gỡ khỏi danh sách lệnh là `[ASSUMED]`.
- Cách tối thiểu, không rủi ro dữ liệu: sau khi `h566-loader-load-all` trả T, loader
  gọi một sweep có guard:

```lisp
(setq *H566-RETIRED-COMMANDS*
  '(c:BOCAT c:CPDGX c:BIENK98 c:DANHCAP c:CPDG
    c:BOK98 c:BOLOPDAP c:GIUAK98 c:H566DONGTK))

(defun h566-loader-retire (/ sym)
  (foreach sym *H566-RETIRED-COMMANDS*
    (vl-catch-all-apply 'vl-acad-undefun (list sym)))
  (princ "\nH566: đã thử gỡ 9 tên lệnh cũ; chỉ phiên mới chắc chắn không còn."))
```

  Sweep **không** đụng `*H566-LOAD-OK*` và không được in "thành công". Chỉ gỡ đúng 9
  tên của package này, không đụng lệnh khác.
- Kết luận trung thực để ghi README: phiên AutoCAD mới chỉ có `H566`; phiên đã nạp bản
  cũ cần người dùng kiểm tra lại bằng `!`/danh sách lệnh, hoặc khởi động lại. Đây là
  điểm cần xác nhận native thủ công, không có bằng chứng offline.

## 3. Bản đồ 43 module (đề xuất)

Quy tắc: mỗi file giữ **nguyên vẹn từng defun** (không sửa thân), mục tiêu 200–400
dòng, trần mềm 400. Thứ tự manifest phải giữ thứ tự tương đối gốc để 14 form mức 0
(và 11 demo tự kiểm chạy lúc load) vẫn đúng phụ thuộc.

| # | File mới | Nguồn (dòng) | ~Dòng | Nội dung |
|---:|---|---|---:|---|
| 1 | `utils/entities.lsp` | core L1-149 | 149 | `h566-object…h566-retag`, `(vl-load-com)` |
| 2 | `inputs/keys.lsp` | dialogs L62-156 | 95 | `gui-common-keys`, `gui-text-keys`, `gui-multi-keys`, `gui-seed`, `gui-row-put`, `gui-field-layers`, `gui-lay-count(-fill)`, `gui-dx-text`, `gui-lay-get` |
| 3 | `inputs/layers.lsp` | dialogs L158-317 | 160 | `gui-lay-put/add`, `gui-field-pick/bind`, `gui-lay-add-live`, `gui-clear-field` |
| 4 | `inputs/region.lsp` | dialogs L497-583 | 87 | `gui-picked`, `gui-zone-has`, `gui-mid`, `gui-capture`, `cp-window-ssget` |
| 5 | `screens/main.lsp` | dialogs L12-59, L377-396, L447-495; quantities L1149-1207 | 175 | `gui-path`, `tb-noi-lab`, `gui-request/page/tabs`, `gui-show`, `gui-src`, **`c:H566`** |
| 6 | `screens/station.lsp` | dialogs L321-370, L412-422, L438-445, L1145-1252 | 177 | tab `station_gui`: `gui-dong-dx`, `gui-tk-dx*`, `gui-stat*`, `station-gui-actions/fill`, `cpg-dong*` |
| 7 | `screens/pld.lsp` | dialogs L398-410, L431-436, L589-635 | 66 | tab `kcs_gui`: `gui-actions`, `gui-fill`, `gui-op` |
| 8 | `screens/kl.lsp` | dialogs L424-429, L1257-1322; quantities L1075-1147 | 141 | tab `lt_gui`: `lt-gui-actions/fill/seed/rows/stat/run`, `lt-gui-quad-run` |
| 9 | `screens/layers.lsp` | dialogs L640-771 | 132 | `layers_gui`: `gui-lay-show`, `gui-lay-loop`, `gui-clear-all` |
| 10 | `screens/conflict.lsp` | dialogs L823-927 | 105 | `common_conflict`: `gui-mig-*`, `gui-conflict-show` |
| 11 | `screens/snapshot.lsp` | dialogs L773-818, L931-1142 | 255 | `cp-gui-names/join/lay-of/pick-layer`, `gui-snap-*` (trừ form cuối) |
| 12 | `actions/giuak98.lsp` | registration L946-1199 | 254 | `h566-op-giuak98` |
| 13 | `actions/bienk98.lsp` | k98-side L155-392 | 238 | `h566-op-bienk98` |
| 14 | `actions/danhcap.lsp` | trim L1442-1658 | 217 | `h566-op-danhcap` |
| 15 | `actions/dongtk.lsp` | sections L885-993 | 109 | `h566-op-dongtk` |
| 16 | `actions/boundary.lsp` | boundary-output L382-402, L409-873 | **484** | `cp-undo-ready/close`, `cp-bo-run`, 3 wrapper `h566-op-cpdg/bok98/bolopdap` |
| 17 | `actions/bocat.lsp` | bocat L469-642 | 174 | `h566-op-bocat` |
| 18 | `functions/trim-select.lsp` | trim L14-413 | 400 | `tb-pick…tb-link` |
| 19 | `functions/trim-weld.lsp` | trim L416-803 | 388 | `tb-along…tb-weld` |
| 20 | `functions/trim-repair.lsp` | trim L806-1209 | 404 | `tb-weld-demo…tb-walk` |
| 21 | `functions/lowline-run.lsp` | trim L1214-1440 | 227 | `tb-low-bands…tb-red-poly`, `h566-perf` |
| 22 | `functions/k98-side.lsp` | k98-side L21-153 | 133 | `kb-*` |
| 23 | `functions/bocat-pack.lsp` | bocat L1-269 | 269 | `bc-in…bc-lay-esc` |
| 24 | `functions/bocat-records.lsp` | bocat L271-467 | 197 | `bc-lay-has…bc-lay-only` |
| 25 | `functions/kg-chain.lsp` | registration L12-316 | 305 | `kg-*` + `kg-low-end-demo`, `kg-keep-demo` forms |
| 26 | `functions/registration-record.lsp` | registration L321-420 | 100 | `h566-radius-p`, `cp-reg-app…cp-reg-com-ed` |
| 27 | `functions/registration-box.lsp` | registration L425-796 | 372 | `cp-reg-top…cp-reg-tag-put` |
| 28 | `functions/geometry-core.lsp` | geometry L13-363 | 351 | `cp-inside(-demo)`, `cp-curve-segs…` |
| 29 | `functions/geometry-boundary.lsp` | geometry L365-758 | 394 | `cp-free…cp-bo-try` |
| 30 | `functions/geometry-zoom.lsp` | geometry L760-1020 | 261 | `cp-bo-one…cp-gui-demo` |
| 31 | `functions/station-roles.lsp` | sections L1-251 | 251 | `cp-role-items…cp-k98-class` |
| 32 | `functions/k98-class.lsp` | sections L254-417 | 164 | `cp-u-cell…cp-st-ev` |
| 33 | `functions/station-resolve.lsp` | sections L432-781 | 350 | `cp-st-resolve…cp-reg-recs` |
| 34 | `functions/k98-layers.lsp` | sections L793-884 + L995-1302 | 400 | `cp-reg-space-p…cp-reg-in-zone`, `cp-cens-box…cp-k98-bot-jobs` |
| 35 | `functions/dap-jobs.lsp` | dap-sources L1-396 | 396 | `cp-dap-items…cp-dap-audit-end` |
| 36 | `functions/dap-audit.lsp` | dap-sources L398-480 | 83 | `cp-dap-audit` |
| 37 | `functions/boundary-records.lsp` | boundary-output L1-379 | 379 | `cp-grp-at…cp-wall-items` |
| 38 | `functions/csv-parse.lsp` | csv-export L1-392 | 392 | `cpg-ati…cpg-csv-f` |
| 39 | `functions/csv-export.lsp` | csv-export L395-801 | **407** | `cpg-csv…cpg-export`, `cpg-safe-lay`, `h566-op-cpdgx`, **`(gui-snap-once)` cuối cùng** |
| 40 | `functions/quantity-parse.lsp` | quantities L12-247 | 236 | `ltq-txt…ltq-log-angles` |
| 41 | `functions/quantity-shapes.lsp` | quantities L255-428 | 174 | `ltq-shape…ltq-tks` |
| 42 | `functions/quantity-rows.lsp` | quantities L435-812 | 378 | `ltq-sts…ltq-one` |
| 43 | `functions/quantity-report.lsp` | quantities L817-1070 | 254 | `ltq-report` |

Ghi chú bảng:
- `commands/` bị xóa hoàn toàn. 43 file đều có nội dung thật; không tạo thư mục rỗng,
  không file một-hàm.
- Hai file vượt trần mềm: `actions/boundary.lsp` 484 do **`cp-bo-run` 460 dòng không
  thể chia** (đây là exception duy nhất được phép); `functions/csv-export.lsp` 407 vì
  gộp `cpg-safe-lay` + wrapper 9 dòng thay vì tạo file 30 dòng vô nghĩa.
  `functions/trim-repair.lsp` 404 (4 dòng trên trần) — có thể cắt tại `tb-xing` nếu
  muốn tuyệt đối ≤400, nhưng không bắt buộc.
- Hàm dài nhất giữ nguyên: `cp-bo-run` 460, `cpg-export` 361, `h566-op-giuak98` 254,
  `ltq-report` 254, `h566-op-bienk98` 238, `h566-op-danhcap` 217, `cp-st-resolve` 208.
- `k98-layers.lsp` gộp hai khoảng rời vì `h566-op-dongtk` nằm giữa; vẫn giữ nguyên
  từng defun và đủ 400 dòng.
- Thư mục `screens/` bám đúng 5 dialog có thật trong DCL: `station_gui` →
  `screens/station.lsp`; `kcs_gui` → `screens/pld.lsp`; `lt_gui` →
  `screens/kl.lsp`; `layers_gui` → `screens/layers.lsp`; `common_conflict` →
  `screens/conflict.lsp`. `screens/main.lsp` là vòng đời dialog + `c:H566`.
  **Không đổi `hoang_566.dcl`.**

### Thứ tự manifest

Giữ thứ tự tương đối gốc giữa các nhóm: `utils/entities` (chứa `(vl-load-com)` đầu
tiên) → trim → danhcap → k98-side → bienk98 → bocat → registration/kg → giuak98 →
inputs/screens → quantities → geometry → sections → dap → boundary → csv-parse →
csv-export (chứa `(gui-snap-once)` cuối). 11 demo tự kiểm giữ trong module sở hữu
hàm chúng kiểm (`tb-*`, `kg-*`, `gui-stat-demo`, `cp-inside-demo`, `cp-gui-demo`,
`cp-fix-demo`, `cpg-bind-demo`, `cpg-disk-demo`), nên thứ tự trên thoả mọi phụ thuộc
load-time. `(setq *cp-in-err* nil)` giữ trong module geometry tương ứng.

## 4. Bộ đọc offline: thay đổi tối thiểu nhưng không yếu đi

Hiện tại `--compare-ref` chứng minh bằng `joined_bytes == expected`
(`scripts/check_cpdg_boundary.py:694-712`) và `ref_defuns == mod_defuns` theo thứ tự.
Cách chia theo tính năng làm cả hai sai, nên thay bằng proof mạnh hơn:

1. Đọc reference blob → `ref_defuns` (483 tên) + `ref_others` (14 form) + map
   name→body text.
2. Đọc các module → `mod_defuns`; áp `DEFUN_RENAMES` để lấy tên gốc; assert:
   - đúng 483 tên gốc, **không trùng**, tập = tập reference;
   - **thân từng defun byte-identical** với reference (đây là phần thay thế phép ghép
     byte; mạnh hơn vì không phụ thuộc thứ tự file);
   - chỉ có **1** defun bắt đầu bằng `c:` và tên đúng là `c:H566`;
   - 9 tên cũ **không tồn tại** dưới dạng `c:`;
   - 14 form mức 0 giữ nguyên nội dung và **đúng thứ tự tương đối**;
   - không có file `.lsp` nào ngoài manifest (`_module_texts` đã assert sẵn) và không
     có defun trùng tên giữa các module (đã assert sẵn).
3. `--layout-only` tiếp tục in số module/defun/form (không hard-code 483) — chỉ đổi
   dòng `10 commands` thành `1 command`.

Không được nới: vẫn phải fail nếu thân hàm đổi, nếu xuất hiện lệnh thứ hai, nếu form
đổi thứ tự, hoặc nếu còn file lạ. Ba lỗi baseline (`KL`, `low line` PASS;
`cpdg`, `activex`, `registration`) giữ nguyên.

## 5. Pitfalls

- **Đổi tên trong thân hàm**: chỉ đổi `defun c:X` và 7 dòng `gui-op`; mọi lời gọi nội
  bộ khác dùng helper, không gọi `(c:X)`. Grep lại `(c:` sau khi sửa phải rỗng.
- **Manifest trùng/thiếu**: `_module_texts` assert không file lạ và không defun trùng;
  xóa `commands/` phải xóa cả file trên đĩa, không chỉ bỏ khỏi manifest.
- **BOM/CRLF**: mỗi file mới cần đúng một BOM và CRLF; loader và AutoLISP đọc UTF-8.
  Không dùng công cụ ghi mặc định LF.
- **`(gui-snap-once)`**: phải nằm ở module cuối manifest; đừng để nó chạy trước khi
  `gui-snap-*` được nạp.
- **Không gộp file chỉ để đạt số lượng**: các nhóm 66–100 dòng ở trên là đơn vị tính
  năng thật (tab PLD, layers subdialog, audit DAP…), không phải file giả.
- **Không sửa DCL**: mọi control key và `action_tile` giữ nguyên.

## Assumptions Log

| # | Claim | Risk if wrong |
|---|---|---|
| A1 | `vl-acad-undefun` tồn tại và gỡ được defun `c:*` khỏi phiên; gỡ khỏi danh sách lệnh là chưa chứng minh | Phiên reload vẫn còn lệnh cũ → cần khởi động lại; sweep có guard nên không gây lỗi |
| A2 | Thứ tự 14 form là ràng buộc load-time duy nhất (README hiện hành) | Nếu có phụ thuộc load-time khác, manifest order ở mục 3 có thể sai; phát hiện bằng demo tự kiểm khi nạp |
| A3 | Không có caller ngoài repo (menu/ribbon/script người dùng) gọi 9 lệnh cũ | Người dùng mất điểm vào BOCAT/CPDGX; đã nêu rõ trong README |

## Orchestrator correction — native removal and scope

The official Autodesk page was fetched successfully after this report:
https://help.autodesk.com/cloudhelp/2022/ENU/AutoCAD-AutoLISP-Reference/files/GUID-81CEB01F-8A57-4465-A4F9-CE2E357D692B.htm
It documents `vl-acad-undefun` as making a function unavailable to ObjectARX applications;
it does NOT establish removal from ordinary AutoLISP calls or command-line invocation.
The assertions above that `setq` cannot remove a command and that an undefun sweep
removes command registrations are unproven. Do NOT implement the speculative sweep.
The required contract is that the new source exposes exactly `c:H566`; document a
fresh AutoCAD session as necessary to exclude stale commands from a prior version.
Native acceptance remains manual. No additional host API integration is needed.

The proposed file/range table is an organization sketch, not a complete extraction
manifest. Build coverage from all current depth-zero forms, checking that every
original function and startup form is owned exactly once; do not drop functions
that a suggested range omitted. Preserve bodies modulo only the nine declared
command renames and seven `gui-op` references. Reordering whole definitions is
allowed where required by cohesive folders, but retain all startup-form content,
relative order and availability of dependencies before any load-time demo executes.

## Task recommendations (1–3 task)

1. **Đổi tên lệnh + dispatch + sweep loader** — 9 defun, 7 dòng `gui-op`, danh sách
   `*H566-RETIRED-COMMANDS*` + `h566-loader-retire` (guarded, không đổi load flag),
   cập nhật comment loader (bỏ câu "no command is cleared"), cập nhật README.
2. **Chia 43 module theo bảng mục 3** — tạo đúng các file, xóa `commands/`, cập nhật
   `*H566-MODULES*` theo thứ tự mục 3, giữ BOM/CRLF và nguyên thân hàm.
3. **Chuyển proof offline sang theo-defun + cập nhật assertion tên** — mục 1 và 4;
   chạy lại 5 bộ kiểm tra, kỳ vọng đúng baseline (KL/low-line PASS; 3 lỗi cũ FAIL).

Native verification vẫn thủ công: APPLOAD entry, gõ `H566`, nạp lại và kiểm tra danh
sách lệnh chỉ còn `H566`, chạy ca DAP + UNDO, kiểm tra hộp thoại tiếng Việt.
