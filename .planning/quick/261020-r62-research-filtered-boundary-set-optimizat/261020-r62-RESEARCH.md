# 261020-r62 — Giới hạn tập biên của `-BOUNDARY` trong CPDG

**Ngày:** 2026-10-20. **Phạm vi:** chỉ nghiên cứu; không sửa Lisp/test, không chạy AutoCAD/Civil 3D/COM, không mở hoặc ghi DWG. Chưa đo tốc độ hoặc kiểm chứng chuỗi prompt trên host.

## Kết luận / khuyến nghị

**Có cơ sở tối ưu bằng tính năng native `Boundary Set → New`, không cần thư viện hay thuật toán bo mới.** `cp-bo-try` nhận `bset` nhưng không truyền nó vào `-BOUNDARY`. Tuy nhiên, **chưa nên khôi phục ngay chuỗi Advanced cũ**: repo từng có chuỗi đó rồi bỏ vì vấn đề prompt; và tập 24 tia hiện tại không bảo đảm chứa đủ đường đóng/đảo.

Hướng nhỏ nhất: xác nhận prompt trên bản sao bằng một probe thủ công; sau đó thử truyền chính `bset` vào `cp-bo-try`, giữ các quy tắc hình học, điểm bo, zoom, HPGAPTOL, undo và cleanup hiện tại. Chỉ chấp nhận khi so sánh từng U không phát sinh khác biệt hình học chưa được duyệt và số đo A/B cho thấy có lợi.

## 1. Luồng mã hiện tại — HIGH, đọc source

| Bước | Mã nguồn | Ý nghĩa |
|---|---|---|
| Gom ứng viên | `autolisp/hoang_566.lsp:5508-5524` | Lấy các tim lý trình, hợp vùng tròn thành `cwin`, gọi `bc-gather`, lọc `recs` bằng `cp-wall-drop`, tạo `cells` và `jobs`. |
| Chọn vùng | `:5586-5602` | `bc-cover` lấy `cell`; nếu chưa có thì thử `cp-u-near`; `cbox = bc-union cell`. |
| Tìm nhóm biên | `:5612-5616`, `:5127-5149` | `cp-pocket cell pick` bắn 24 tia cách nhau 15°, giữ entity trúng gần nhất mỗi tia; `grp` có tối đa 24 entity khác nhau, **không phải toàn bộ curve hợp lệ trong cell**. |
| Tạo selection set | `:4421-4427`, `:5627` | `(cp-bo-set grp)` thêm các entity còn tồn tại vào `bset`. |
| Gọi bo | `:5631-5647` | Zoom theo nhóm biên, lưu/đặt `HPGAPTOL = 0`, gọi `cp-bo-one`, phục hồi dung sai. |
| Kiểm tra seed | `:4407-4419`, `:4477-4486` | `cp-bo-one` chặn điểm/tập rỗng/lệnh đang active; `cp-free-pt` dùng `bset` để tránh seed nằm trên nét. Đây là chỗ `bset` **đang được dùng**. |
| Native command | `:4442-4475` | `cp-bo-try` chỉ gọi `(command "_.-BOUNDARY" (trans pt 0 1) "")`; **không truyền `bset`**, không chủ động đặt lại boundary set. Sau đó đếm/retag các entity mới. |

`cp-bo-try` chỉ có một caller trực tiếp: `cp-bo-one` (`:4481`). Hai nhánh `HPGAPTOL` của CPDG cùng gọi `cp-bo-one` (`:5640`, `:5643`), nên sửa tại helper chung là đủ.

Bộ lọc `cp-wall-drop` (`:5205-5224`) loại layer off/frozen/locked, entity invisible, các layer kết quả `566_CPDG*` được liệt kê; chỉ giữ LINE/ARC/SPLINE/LWPOLYLINE/POLYLINE. Native command hiện không nhận bộ lọc này, nên cũng không thể dựa vào nó để loại các nét gây nhiễu khỏi phép bo.

## 2. Tài liệu Autodesk xác nhận gì?

**Đã fetch được cloudhelp 2025 trực tiếp bằng GUID**; các trang `view/ACD/...` JS shell không phải nguồn duy nhất.

- [`-BOUNDARY`][boundary]: Advanced Options có **Boundary Set / Island Detection / Object Type**. Boundary Set định nghĩa các object được phân tích khi tạo biên từ điểm; Autodesk dẫn sang prompt của `-HATCH` để giải thích thiết lập này.
- [`-HATCH`][hatch]: **New** tạo tập từ các object được chọn. **Everything** được mô tả là “everything visible in the current viewport”; chọn Everything loại bỏ tập hiện có. Trang còn có câu rộng hơn “drawing or ... current viewport”, nên cần tránh suy diễn thành một phép quét toàn database vô điều kiện.
- [Boundary Creation dialog][dialog]: **Current Viewport** dùng mọi object trong extents của viewport; **New** cho chọn object của tập biên. Đây là bằng chứng bổ sung rằng zoom từng U đang giới hạn tập hiển thị mặc định một phần.

**Hệ quả:** không được quảng cáo việc chuyển từ “toàn DWG” xuống ≤24 nét như một speedup đã biết. Lợi ích có thể đến từ bỏ các object **khác vẫn đang trong viewport** và giới hạn phân tích native vào các entity được chọn. Một entity có thể rất nhiều đoạn; ≤24 entity không đồng nghĩa chi phí hằng số. Tốc độ thực phải đo.

**Không tài liệu nào ở trên chỉ rõ toàn bộ Enter/thoát menu sau `New`.** Tên option đã có cơ sở; thứ tự kết thúc selection và quay lại điểm vẫn cần transcript đúng bản AutoCAD cài trên máy.

## 3. Chuỗi candidate và tiền lệ rollback

Repo từng dùng chuỗi dưới đây ở `b094a53:autolisp/hoang_566.lsp:4481-4483` (kèm `_non` trước điểm, thử `command-s`/`command`). Sau đó `44e24d3` thay bằng lời gọi chỉ có điểm; comment hiện tại `:4445` ghi: “The Advanced menu never returns while CMDECHO is off.” Rollback này đồng thời bỏ wrapper `vl-catch-all-apply` quanh `command-s`/`command`; checker thêm ghi chú “applied command raises bad order function”. Đây là **tiền lệ lỗi**, không chứng minh riêng `CMDECHO` hoặc thứ tự token là nguyên nhân.

**Chỉ minh họa trong báo cáo, CHƯA KIỂM CHỨNG HOST:**

```lisp
(command "_.-BOUNDARY" "_A" "_B" "_N" bset "" ""
         (trans pt 0 1) "")
```

| Token | Trạng thái mong đợi / điều phải kiểm tra |
|---|---|
| `_.-BOUNDARY` | Gọi lệnh native, dạng command-line. |
| `_A` | Advanced options. |
| `_B` | Boundary set. |
| `_N` | New — chọn tập biên mới. |
| `bset`, `""` | Cấp selection set và kết thúc chọn object. |
| `""` thứ hai | **Giả thuyết:** thoát Advanced về prompt điểm. Nếu host đã về prompt điểm thì Enter này kết thúc lệnh quá sớm. |
| `(trans pt 0 1)`, `""` | Seed WCS → UCS và kết thúc vòng nhập điểm. Phải đến đúng prompt điểm. |

Bắt F2 transcript theo từng bước trên bản sao trước; không chạy mù hai biến thể liên tiếp trong batch, vì token dư có thể bị nhận ở prompt khác. Agent nghiên cứu cũng đọc được các chuỗi menu trong resource `AutoCAD 2025/en-US/acadres.dll`, nhưng chuỗi resource không chứng minh được đường chuyển trạng thái thực tế.

Giữ `command` như hiện tại; chưa có căn cứ đổi sang `command-s`, `vl-cmdf` hay dựng wrapper. Không thêm Object Type/Island Detection token hoặc sysvar chưa được chứng minh cần thiết. Không thêm `HPBOUNDARYSET` dựa trên tên phỏng đoán.

**Đính chính về cleanup:** không có bằng chứng `(command nil)` là PAUSE hoặc là nguyên nhân treo. Autodesk tài liệu hóa [`command`][command] không đối số là Esc, `""` là Enter và `nil` là giá trị trả về; [`PAUSE`][pause] mới là cơ chế chờ người dùng. Tài liệu đó không định nghĩa rõ đối số `nil`. Vì vậy **không đưa việc xóa/thay `(command nil)` vào bản tối ưu chỉ dựa trên giả thuyết**. Việc comment quy vấn đề cho `CMDECHO` cũng chưa chứng minh nguyên nhân; theo docs `CMDECHO` điều khiển echo. Nếu phát hiện lỗi cleanup, tách kết luận và bằng chứng riêng.

## 4. Giới hạn tính đúng — bắt buộc so hình học

Dùng `bset` không chỉ là tối ưu chi phí; nó có thể thay đổi kết quả:

- **Nét đóng ngắn:** có thể nằm giữa hai hướng tia nên không thuộc `grp`. Native `Everything` còn thấy nó, tập mới thì không.
- **Đảo nhỏ / biên lồng:** không trúng tia vẫn có thể ảnh hưởng số outline và diện tích. Không được bỏ qua chỉ vì đường bao ngoài vẫn tạo được.
- **Vùng lõm / đường bị che / seed ngoài vùng kín:** nearest-hit hữu hạn không chứng minh tập biên đủ. Không được coi một miss mới là “không hồi quy” nếu baseline tạo đúng vùng.
- **Entity hợp lệ và đúng space:** selection set phải chứa entity còn sống trong không gian làm việc tương ứng. Test model space và UCS khác WCS; không nhận mặc định rằng layout cũng hoạt động.
- **Đếm entity ≠ xác nhận đường bo đúng:** `bc-count`/`entlast` chỉ chứng minh có entity mới, không chứng minh đó là polyline/region mong muốn, kín và đúng diện tích. Token đi sai prompt càng cần kiểm tra loại object, layer, số lượng, area và lệnh đã kết thúc.

Luồng hiện tại không tạo line đóng tạm cho bước bo này. Không thêm geometry để chữa thiếu tập trong một bản tối ưu. Trước hết kiểm tra các **nét đóng có sẵn** có thực sự nằm trong `bset` hay không.

**Chọn tập nào:** thử đúng `grp` trước để đánh giá đề xuất hiện tại. Nếu thiếu cap/island, một phương án tái sử dụng là `(cp-bo-set cell)` tại chỗ dựng tập: rộng hơn nhưng vẫn chỉ gồm curve đã lọc của vùng. Đây là **phương án cần đo/so hình học riêng**, không tự động fallback và không bảo đảm ngang Everything. Không tăng số tia hoặc nới HPGAPTOL để che miss. Tuyệt đối không fallback ngầm về Everything; mọi nới phạm vi phải là quyết định rõ ràng.

## 5. Kế hoạch kiểm chứng nhỏ nhất

### Offline — chỉ kiểm tra wiring, không giả lập prompt native

Harness hiện dùng: `scripts/check_kl_export.py`. Agent nghiên cứu đã chạy và báo PASS. `scripts/check_cpdg_boundary.py` được báo RED tại HEAD vì `missing defuns: cp-gui-seed, cp-gui-rows`; đoạn `:716-722` còn khóa lời gọi cũ và cấm `_A`. Đây là nợ checker có trước, không phải lỗi do bản nghiên cứu (bản này không sửa mã).

Khi triển khai, thêm một regression nhỏ vào harness đang sống: kiểm tra các argument `Advanced/Boundary/New/bset`, số Enter **theo transcript đã xác nhận**, giữ seed và không fallback Everything. Có thể dùng evaluator/stub sẵn có; không cần framework mới. Không khóa chuỗi candidate chưa được host xác nhận thành hợp đồng test.

```bash
uv run --no-sync python -X utf8 scripts/check_kl_export.py
uv run --no-sync ruff check scripts/check_kl_export.py
uv run --no-sync ruff format --check scripts/check_kl_export.py
git diff --check
```

Nếu sửa luồng prompt, phải cập nhật assertion mâu thuẫn trong checker cũ hoặc ghi rõ nó vẫn là baseline RED; không âm thầm coi nó PASS, cũng không mở rộng thành đợt dọn dẹp không liên quan.

### Host — checkpoint thủ công/AGY, chưa thực hiện

1. Người dùng chọn **bản sao DWG mới**, không Save nguồn. Phiên này không có khả năng đọc DWG/lái GUI; host probe do người dùng hoặc AGY thực hiện sau duyệt riêng.
2. Probe một vùng nhỏ với transcript hiển thị (`CMDECHO 1`) để chốt mọi prompt/Enter; sau đó kiểm lại `CMDECHO 0` đúng chế độ batch. `c:CPDG` tự đặt 0 tại `:5565`, nên chỉ đặt 1 trước khi gọi CPDG là chưa đủ — dùng helper/probe có kiểm soát trong bản test, khôi phục biến sau probe. Không sửa hoặc bật echo toàn hệ thống lâu dài.
3. So từng U giữa baseline và tập chọn: nét gây nhiễu còn trong viewport nhưng ngoài tập; cap ngắn; vùng lõm; island và hình trùng; hở biên thật; seed trên nét; UCS xoay. Ghi tập entity/handle, loại kết quả, layer, số outline và diện tích, cùng `nmade/nmiss/nleft`. Đối chiếu thêm CSV `CPDGX` nhưng không chỉ dựa vào tổng vì các sai khác có thể bù nhau.
4. Kiểm Esc ở chọn tập và nhập điểm, `CMDACTIVE` về 0, phục hồi HPGAPTOL/OSMODE/CMDECHO/view, không để object lạ và undo đúng nhóm. `bset` rỗng phải bị chặn bởi guard sẵn có của `cp-bo-one`.
5. A/B cùng dữ liệu sạch, phiên bản/view/cấu hình như nhau: thử 20–50 U đại diện, 2–3 lượt mỗi bên. Mỗi lượt dùng bản sao tương đương/khôi phục kết quả: nếu chạy lại trên output cũ, `cp-out-here` sẽ bỏ qua U và timing không còn so được. Ghi tổng và thời gian riêng stage `bo`, số entity trong tập, `nmade/nmiss`, chênh hình học từng U. Tách lượt có echo để chẩn đoán khỏi lượt echo 0 để đo. Dùng đồng hồ/DATE-delta ở probe, không thêm profiler sản xuất.

**Tiêu chí:** không treo/lệch prompt, không có chênh hình học hoặc miss mới chưa được giải thích/duyệt, có số đo lặp lại. Chưa có ngưỡng tăng tốc hay dung sai nghiệm thu được duyệt; báo số thô, không tự đặt quy tắc kỹ thuật mới.

## Trạng thái cuối nghiên cứu

- Code flow và tính năng native: **HIGH**, source + Autodesk cloudhelp.
- Thứ tự Enter của chuỗi candidate, nguyên nhân rollback cũ: **CHƯA XÁC NHẬN HOST**.
- `grp` đầy đủ và mức tăng tốc: **CHƯA CHỨNG MINH**.
- Không sửa mã chạy, không nghiệm thu số liệu, không tuyên bố AutoCAD PASS.

## Nguồn

[boundary]: https://help.autodesk.com/cloudhelp/2025/ENU/AutoCAD-Core/files/GUID-B95DD3D4-BDEA-40C0-85CD-1C1CD61BBDA7.htm
[hatch]: https://help.autodesk.com/cloudhelp/2025/ENU/AutoCAD-Core/files/GUID-410ECEBF-7CC2-4000-A45E-18F1F6BEE423.htm
[dialog]: https://help.autodesk.com/cloudhelp/2025/ENU/AutoCAD-Core/files/GUID-A43E133B-7F18-4F89-B559-EBFC8272595B.htm
[command]: https://help.autodesk.com/cloudhelp/2025/ENU/AutoCAD-AutoLISP-Reference/files/GUID-1C989B35-2C5A-47EC-A0C9-71998EDFB157.htm
[pause]: https://help.autodesk.com/cloudhelp/2025/ENU/AutoCAD-AutoLISP/files/GUID-93E25253-F42A-4E85-84AD-4DCA66DB48A6.htm

- Autodesk: [-BOUNDARY][boundary], [-HATCH / Boundary Set][hatch], [Boundary Creation][dialog], [command][command], [PAUSE][pause].
- Source: `autolisp/hoang_566.lsp:4407-4486`, `:5127-5149`, `:5205-5224`, `:5508-5524`, `:5612-5657`.
- Tiền lệ lịch sử: `b094a53`, `44e24d3`; checker `scripts/check_cpdg_boundary.py:716-722`.
