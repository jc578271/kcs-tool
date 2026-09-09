# D-16 identity CHỐT — 2026-09-09T13:37:28Z

Agent lock after user `tự chốt cho tôi` plus forensic notes, **checked against DXF/plot scripts**.
Not a human geometry sign-off. MAP-07 Branch A unchanged. UAT-01 still `human_needed`.

## Chốt

| # | Quyết định |
|---|---|
| 1 | Stamp **S1** on `plot-30620.pdf` = **Cọc 31-4 / Km31+080**. Not Km30+660. |
| 2 | **Bỏ** calibration `pdf-p0-30660` (sai station, sai trục, mốc H từng suy `s_h:=s_v`). |
| 3 | Role dictionary khi lấy từ DWG: `existing` ← `DP-TN-DuongTuNhien`; `design` ← `DP-TN-DuongThietKe`; K98 ← `08 Dap K98` / `8 Dap K98`. Không gán RGB trên XPS. |
| 4 | **UAT-01 / D-16 (Km30+660, golden 608.26) = Hướng 2:** plot lại cửa sổ chứa mặt cắt 30+660. File hiện tại không phải sheet đó. Hướng 1 (tính S1 như 31+080) là mặt cắt khác — không đóng UAT-01. |

## Đã kiểm trên đĩa

- Crop `runs/run-d16-uat/work/lbl_r1c1.png`: đọc `Cọc:31-4` / `Km:31+080.00`.
- `plot.scr` / `plot_section.py` ghi `plot-30620.pdf` từ window **(452850, 2404980)–(453460, 2405650)**.
- TEXT `Km: 31+080.00` handle `1704A1` at **(451350.91, 2405029.77)** — **ngoài** window (X thiếu ~1.5 km). Cùng kiểu: `Km: 30+660.00` `14997A` (448910.62, 2405373.53), `16FF84` (451350.91, 2405251.34). Đây là nhãn dọc tuyến, **không** phải chữ trong khung stamp đã plot.
- Forensic note gắn `1704A0` = “đúng ô S1” là **sai** (handle ngoài plot window). Identity S1 dựa trên **chữ in trên crop**, không dựa handle đó.
- `MSS: +280.00` đứng cạnh `1704A0` trong DXF — mốc hệ cao độ của cọc 31-4 trên tuyến, **chưa** gán làm `datum_elev` của stamp S1.

## Không làm

Không propose/approve geometry. Không tính diện tích. Không sửa `approvals.json` / nguồn DWG/PDF.
Nguồn vẫn PDF `6c5dad9e…` / DWG `5d928826…`.
