---
quick_id: 261022-jlz
slug: autolisp-station-registration-and-radius
date: 2026-10-22
type: quick
models:
  planner: inline (main session, planner subagent stopped by user)
---

# Plan: Đăng ký mặt cắt ở tab Lý trình + bán kính chỉ cho Vẽ hình/Tính KL

## Goal

1. Nút "dóng TK" (op_giuak98) chuyển từ tab Vẽ hình sang tab Lý trình, đổi tên **Đăng ký**.
2. Giữ duy nhất ô nhập "Bán kính" ở tab Lý trình, dùng chung giá trị cho Vẽ hình và Tính KL. Bán kính không lọc text/object hoặc ảnh hưởng Đăng ký trong tab Lý trình (Đăng ký chạy được khi radius nil); chỉ áp dụng cho object ở Vẽ hình (DANHCAP/BIENK98/CPDG) và Tính KL (cpg-export).

   Correction 2026-10-22: bản plan ban đầu tự ý chuyển input sang hai tab kia do hiểu sai yêu cầu; người dùng đã sửa rõ vị trí input phải giữ tại Lý trình. Xem `.planning/debug/h566-register-match.md` cho hồi quy ghép dóng.
3. Vẽ hình + Tính KL tự detect mặt cắt đã đăng ký = (chữ lý trình + dóng TK **mới** do Đăng ký vẽ + text TK) → tâm hình tròn, áp radius cho object. KHÔNG scan dóng TK nguồn (sẽ bị layoff).

## Non-goals

- Không đổi CPA/Python core, không chạm DWG/AutoCAD/Excel.
- Không thêm registry/dict lưu trữ riêng — marker XDATA `H566REG` ngay trên pline copy là đủ (sống sót qua save/reopen, undo là xóa pline nên marker tự biến mất).

## Files

- `autolisp/hoang_566.dcl` — dời nút Đăng ký; giữ duy nhất ô Bán kính ở Lý trình.
- `autolisp/hoang_566.lsp` — marker + resolver + 3 call-site swap + cpg-export + GUI wiring.
- `scripts/check_kl_export.py`, `scripts/check_cpdg_boundary.py`, `scripts/check_low_line.py` — cập nhật theo contract mới.

## Design (traced from source)

### 1. Marker H566REG (persistent, per-entity)

- `regapp "H566REG"` (idempotent) trước lần vẽ đầu; xdata `(-3 ("H566REG" (1000 . "TK")))` gắn vào entmake của copy trong c:GIUAK98 (3264). entmake với xdata → không cần entmod sau EXTEND/kg-limit-copy (native entmod không đụng xdata không có trong list).
- `cp-reg-recs`: `ssget "X" ((0 . "LWPOLYLINE") (-3 ("H566REG")))` + gui-zone-has + bc-ent-box → records (en x0 y0 x1 y1). Không bao giờ chạm layer dóng nguồn.

### 2. Tách resolver, bỏ radius khỏi Đăng ký

- `cp-st-gs (recs)` — (dx rec) cho mọi guide hữu hạn (rút từ cp-st-dongs hiện tại).
- `cp-st-resolve (box tlay gs)` — phần thân text-walk của cp-st-dongs: off (cpg-off) + tklay + tkoff (cpg-tk-off, luôn — không còn tách GUI/standalone), ghép guide↔text bằng kg-near-tab/kg-near (slack theo hàng), xác nhận cp-st-tk-hit, amb refuse, dedupe → rows `((dx y) ename)`. BỎ: yêu cầu radius dương + 2 lần cpg-disk lọc guide.
- `cp-st-dongs (box tlay dlay)` → thin wrapper: `(cp-st-resolve box tlay (cp-st-gs (bc-records dlay)))` — còn duy nhất cho Đăng ký (scan nguồn để copy).
- `cp-reg-dongs (box tlay)` + `cp-reg-cens (box tlay)` — scan registered (marker). box nil = cả bản vẽ.
- Xóa `cp-st-cens` (hết caller).

### 3. GIUAK98 (Đăng ký) không dùng radius

- `kg-row-band`: rad nil → band chỉ từ midpoint station liền kề (không ±rad).
- `kg-bnd-set (recs band skip)`: boundary = zone curve có box Y-giao band (thay disk radius); band đã có sẵn tại call site.
- Call site 3164/3170: `(kg-row-band (car row) nil srows)`, `(kg-bnd-set brecs band srcs)`.

### 4. Vẽ hình + Tính KL dùng registered centers

- DANHCAP 1517, BIENK98 1916, CPDG 6732: `(cp-st-cens box txtlay timlay)` → `(cp-reg-cens box txtlay)`. Giữ nguyên mọi precondition khác (radius, off, tk-off, timlay cho cpg-off).
- cpg-export (Tính KL): bỏ scan `bc-records dlay` + check XLINE/RAY; drows/dall từ registered guide (dall = mọi registered X trong bản vẽ cho cpg-own anchor), cens = centers của từng registered row `(dx y)` (mỗi row một tâm — không gộp cùng X), CSV row vẫn theo dx duy nhất (giữ merge trùng X hiện có). Bỏ tham số dlay (lt-gui-run + c:CPDGX update; off vẫn đo từ cặp mẫu Lý trình + Dóng TK).

### 5. GUI wiring

- DCL: station_gui giữ duy nhất row Bán kính (f_rad/v_rad), thêm nút `op_dangky` "Đăng ký"; kcs_gui bỏ op_giuak98; kcs_gui và lt_gui không có input Bán kính.
- LSP: `station-gui-actions` giữ f_rad và thêm op_dangky→`(gui-request "station" "giuak98" "op")`; `station-gui-fill` hiển thị v_rad. Hai tab object không đăng ký callback/fill bán kính; cùng đọc `*CPDG-RAD*` khi lọc object. gui-op giữ key "giuak98".

## Verification (offline)

- `uv run --no-sync python -X utf8 scripts/check_kl_export.py`
- `uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py`
- `uv run --no-sync python -X utf8 scripts/check_low_line.py`
- Update harness contract asserts (DCL rows, tile fills, cpg-export signature) + thêm case: Đăng ký với radius nil vẫn vẽ + đánh dấu; Vẽ hình/Tính KL detect registered guide, bỏ qua dóng nguồn; source layer off không bị scan.

## Host UAT (not executed here — user runs in AutoCAD)

- Đăng ký ở tab Lý trình → pline mới có xdata H566REG; layoff layer dóng nguồn; Vẽ hình/Tính KL vẫn chạy đúng.