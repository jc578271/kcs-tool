---
quick_id: 261116-l6h
status: incomplete
deliverable_status: drafted
verification_status: document_checks_passed_human_confirmation_pending
committed: false
---

# HSNL 564 — bản biên soạn đã bàn giao

## Đầu ra

- `workspaces/HSNL_566/docs/HSNL_564.md`: hồ sơ tiếng Việt đã biên soạn, không phải đề cương trống; có bìa, mục lục, pháp lý/ngành nghề, tổ chức, nhân sự, thiết bị, kinh nghiệm, tài chính và phụ lục nguồn.
- Giữ 5 nhân sự chủ chốt gốc và bổ sung đủ 5 hồ sơ: Bùi Xuân Hòa, Võ Văn Lương, Phạm Xuân An, Phan Mạnh Hà, Nguyễn Thế Tuấn. Phân biệt bằng cấp, chứng chỉ, kinh nghiệm tự khai/xác nhận và chứng cứ bố trí tại 564.
- 18 dòng thiết bị/cốp pha kê khai của 564 và đủ 7 dòng bảng thiết bị Hoàng Long. Nhóm bổ sung được ghi là nguồn lực dự kiến chờ chứng minh quyền sử dụng; không tự gán quyền sở hữu, không cộng chéo nguồn.
- 10 gói/hợp đồng nhận thầu, gồm trực tiếp, thầu phụ và liên danh; thêm một hợp đồng 564 giao Ricom ở mục riêng. Không cộng giá toàn liên danh hoặc hợp đồng phụ vào thành tích riêng của 564. Có giá, thời hạn, chứng cứ hoàn thành và trang nguồn tương ứng.
- Báo cáo tài chính 2023–2025: bảng tổng hợp, toàn bộ chỉ tiêu B01a-DNN và B02-DNN theo các tệp BCTC riêng; giữ nguyên đơn vị, số âm, số 0.
- Xác định hồ sơ cũ đã có biểu 2021–2023. Phát hiện hai bộ số năm 2023 khác đáng kể: bổ sung bảng đối chiếu 7 chỉ tiêu tại mục 8.5, không tự trộn/chọn bản chính thức. Bản cũ ghi lập 03/10/2023, bản riêng ghi 16/03/2024. Ghi riêng các sai khác số so sánh năm trước và phụ lục F01 của BCTC 2024.

## Kiểm tra thực tế

Kết quả tại `workspaces/HSNL_566/scratch/261116-l6h/validation.json`:

- PASS: 210 ô bảng tài chính chính đối chiếu với đúng cột và mã chỉ tiêu của PDF BCTC riêng.
- PASS: 14 ô trong bảng khác biệt 2023 đối chiếu với OCR nguồn cũ và số trên nguồn riêng; đã xem ảnh trang 38–40 hồ sơ gốc.
- PASS: 11 giá trị hợp đồng/tỷ lệ tiền có chuỗi số khớp trong các trang bằng chứng tương ứng; gói chưa đọc chắc tổng giá không tự điền.
- PASS: 113 liên kết/anchor, đường dẫn tương đối, tệp tồn tại và số trang PDF hợp lệ; không có hai chuỗi từ ngữ người dùng yêu cầu loại trừ.
- PASS: đủ 5 hồ sơ nhân sự bổ sung; số dòng bảng thiết bị 18 + 7; bảng kinh nghiệm chính 10 dòng, một hợp đồng giao thầu ở đoạn riêng.
- PASS: 30 tệp input giữ nguyên tập đường dẫn và SHA-256; HEAD và fingerprint Git index khớp mốc đầu.
- Không chạy pytest, CAD, kiểm thử host hoặc xuất Office: không thay đổi ứng dụng. Không stage, commit, push hoặc tạo worktree. **Chưa commit / not committed.**

## Phần chưa xác nhận và lý do `status: incomplete`

Bản Markdown đã được biên soạn và kiểm tra trong phạm vi trên, nhưng không tuyên bố đã đủ phê duyệt để phát hành/dự thầu:

1. Bộ phận kế toán cần xác nhận bản tài chính 2023 chính thức và các chênh lệch giữa nguồn; không tự xác nhận tính hợp lệ hoặc lý do điều chỉnh.
2. Cần chứng từ quyền sử dụng thiết bị bổ sung và quyết định/quan hệ bố trí nhân sự tại 564. Các điều kiện này đã ghi tại đúng phần hồ sơ, không giấu ở phụ lục.
3. Chứng chỉ năng lực doanh nghiệp được trích trong nguồn hết hạn 30/01/2024; cần giấy hiện hành nếu phát hành như năng lực được chứng nhận hiện tại. Một số nghiệm thu/thời hạn/địa danh còn cần xác nhận theo từng dòng.
4. Không hoàn thành yêu cầu thêm của plan về rà trực quan 100% tất cả trang: inventory có 749 trang PDF; ledger lưu 521 bản ghi trang native/OCR. Metadata coverage cũ chưa được hồi tố thành đã đọc. Không được dùng `validation.passed=true` như chứng nhận toàn bộ corpus đã kiểm toán.

Không tiếp tục OCR hàng loạt hay tạo công cụ kiểm toán chỉ để làm đủ checklist ngoài nhu cầu tài liệu. Script `validate_hsnl.py` do executor tạo chưa được dùng làm cổng cuối vì có hạn chế về anchor/so metadata; kiểm tra cuối chạy trực tiếp bằng Python -I và ghi báo cáo phạm vi rõ ràng, không sửa mã ứng dụng.

## Điều chỉnh so với plan

- Sau phản hồi về thời gian xử lý và yêu cầu dừng/tiếp tục, tái dùng toàn bộ evidence đã có; không lập kế hoạch mới hoặc chạy bootstrap làm mất baseline.
- Chuyển trọng tâm từ dựng công cụ sang viết tài liệu. Phần công trình ban đầu chỉ dựa trên giới thiệu đã được thay bằng dữ liệu hợp đồng có trong phụ lục.
- Đầu ra riêng của job và mọi trích xuất/ảnh/log nằm trong `workspaces/HSNL_566`; planning ở `.planning`. Không ghi vào docs dùng chung.
- GitNexus upstream impact cho Markdown và STATE trả target not found / UNKNOWN; không xem đó là LOW. Xác nhận bằng literal search: không có tham chiếu ứng dụng trong `src`; chỉ tạo/cập nhật tài liệu và planning, không sửa symbol ứng dụng. Không commit nên không chạy cổng detect-changes trước commit.
