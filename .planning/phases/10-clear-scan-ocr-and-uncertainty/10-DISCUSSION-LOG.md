# Phase 10: Clear-Scan OCR and Uncertainty - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-09-13
**Phase:** 10-Clear-Scan OCR and Uncertainty
**Areas discussed:** Làm rõ ảnh trước OCR; Cách đọc không chắc; Chuẩn bị OCR trên máy.

## Chọn chủ đề

**Câu hỏi:** Bạn muốn thảo luận những phần nào cho Phase 10?

| Option | Description | Selected |
|--------|-------------|----------|
| Làm rõ ảnh trước OCR | Khi scan hơi nghiêng/mờ: cho tự thử làm rõ có giới hạn trên bản sao, hay cần duyệt trước mỗi lần xử lý/thử lại? Hiện chưa có luồng này. | ✓ |
| Cách đọc không chắc | Với số/ký hiệu có nhiều cách đọc: hiện các ứng viên cạnh nguồn hay chỉ đánh dấu chưa rõ? Tái dùng preview/lưới và sửa từng trường của Phase 09. | ✓ |
| Chuẩn bị OCR trên máy | Khi thiếu engine/gói ngôn ngữ: muốn hướng dẫn tự cài hay hỗ trợ cài sau khi xin phép riêng? Không tự cài đặt trong lúc đọc scan. | ✓ |

**User's choice:** Cả ba chủ đề.
**Notes:** Không có mô tả tự do bổ sung. Người dùng được thông báo giữ các quyết định Phase 09 về nguồn, sửa lưới/ô và duyệt theo nội dung; không đoán số, không lấy nhập tay làm thành công OCR và không gửi hồ sơ ra ngoài.

---

## Làm rõ ảnh trước OCR

### D-01 — Quyền tự thử trên bản sao

**Câu hỏi:** Với vùng scan đã chọn, khi ảnh hơi nghiêng hoặc chữ nhạt, bạn muốn công cụ thử cải thiện ảnh như thế nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Tự thử (Recommended) | Cho phép một lượt xử lý nhẹ và OCR lại trên bản sao, ghi rõ thao tác và hiện kết quả để kiểm. Không tự sửa chữ/số hoặc tự duyệt. | ✓ |
| Hỏi trước mỗi lượt | Công cụ nêu cách xử lý dự kiến; bạn đồng ý rồi mới tạo bản xử lý và thử OCR lại. Kiểm soát sát hơn nhưng thêm lượt xác nhận. | |

**User's choice:** Tự thử (Recommended).
**Notes:** Không có ghi chú bổ sung; ảnh nguồn và vị trí truy nguồn phải được giữ nguyên.

### D-02 — Sau lượt thử vẫn chưa rõ

**Câu hỏi:** Sau một lượt tự xử lý và OCR lại mà vẫn còn chỗ chưa rõ, bạn muốn bước tiếp theo ưu tiên là gì?

| Option | Description | Selected |
|--------|-------------|----------|
| Kiểm vùng vướng (Recommended) | Mở đúng vùng nguồn và chỉ rõ chỗ chưa đọc chắc để bạn kiểm/sửa nếu có căn cứ; không đọc được thì yêu cầu nguồn tốt hơn. Không tự thử lặp tiếp. | ✓ |
| Yêu cầu nguồn rõ hơn | Ưu tiên đề nghị bản scan rõ hơn cho vùng còn vướng, thay vì dẫn bạn qua bước sửa trước. Các đề xuất và bằng chứng đã có vẫn được giữ. | |

**User's choice:** Kiểm vùng vướng (Recommended).
**Notes:** Không có ghi chú bổ sung.

### D-03 — Xem nguồn và ảnh xử lý

**Câu hỏi:** Khi kiểm kết quả OCR từ ảnh đã xử lý, bạn muốn xem ảnh như thế nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Gốc cạnh bản xử lý (Recommended) | Hiện cùng vùng ở ảnh gốc và bản đã xử lý, kèm đề xuất OCR và thao tác đã áp dụng; dễ phát hiện dấu chấm hoặc nét nhỏ bị thay đổi. | ✓ |
| Ảnh gốc là chính | Mặc định chỉ hiện ảnh gốc cạnh đề xuất OCR; mở bản xử lý và chi tiết thao tác khi cần, để lượt kiểm gọn hơn. | |

**User's choice:** Gốc cạnh bản xử lý (Recommended).
**Notes:** Không có ghi chú bổ sung.

### D-04 — Chữ vector lỗi mã

**Câu hỏi:** Trong vùng đã xác nhận, nếu PDF có chữ vector nhưng trích ra lỗi mã dù nhìn trên trang vẫn rõ, bạn muốn chuyển sang OCR thế nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Đề xuất rồi hỏi (Recommended) | Chỉ ra phần chữ trích lỗi và vùng sẽ OCR, chờ bạn chọn chuyển. Giữ cả bằng chứng vector lỗi và kết quả OCR, không đổi nhãn OCR thành vector. | ✓ |
| Tự OCR vùng lỗi | Cho phép tự thử OCR đúng vùng đã xác nhận khi phát hiện chữ trích lỗi. Báo rõ việc chuyển cách đọc và giữ hai nguồn kết quả; vẫn phải kiểm/duyệt. | |

**User's choice:** Đề xuất rồi hỏi (Recommended).
**Notes:** Không có ghi chú bổ sung.

**Kết thúc chủ đề:** Đã trình tóm tắt bốn lựa chọn. Với câu hỏi bàn thêm hay chuyển sang dữ liệu không chắc (còn phần chuẩn bị OCR), người dùng chọn **Sang phần tiếp**, không chọn **Bàn thêm**. Đã lưu checkpoint.

---

## Cách đọc không chắc

### D-05 — Các kết quả OCR cạnh tranh

**Câu hỏi:** Nếu OCR thực sự trả về hai cách đọc khác nhau cho cùng một chỗ, bạn muốn thấy gì để quyết định?

| Option | Description | Selected |
|--------|-------------|----------|
| Hiện các cách đọc (Recommended) | Đặt các kết quả OCR đã quan sát cạnh vùng nguồn, nêu lý do chưa chắc; không chọn sẵn hoặc bịa thêm phương án. Bạn kiểm rồi chọn/sửa. | ✓ |
| Chỉ đánh dấu chưa rõ | Phiếu kiểm chỉ đánh dấu vị trí chưa đọc chắc, không gợi ý giá trị để tránh dẫn dắt. Kết quả OCR gốc vẫn lưu để truy vết. | |

**User's choice:** Hiện các cách đọc (Recommended).
**Notes:** Không có ghi chú bổ sung. Sửa lưới/trường và duyệt phần đủ căn cứ đã được chốt trong Phase 09, không hỏi lại.

### D-06 — Thứ tự dẫn kiểm

**Câu hỏi:** Khi một bảng/cụm có nhiều chỗ cần kiểm, bạn muốn công cụ dẫn tới đâu trước?

| Option | Description | Selected |
|--------|-------------|----------|
| Chỗ chặn tính (Recommended) | Ưu tiên số, đơn vị, đường kính, số lượng hoặc liên kết hàng/cột chưa rõ có thể làm sai toán hạng. Vẫn giữ nhóm nguyên nhân và toàn bộ danh sách vấn đề. | ✓ |
| Theo thứ tự nguồn | Đi từ trên xuống dưới, trái sang phải theo bảng/vùng gốc để dễ rà liên tục. Những chỗ chặn tính vẫn được đánh dấu rõ. | |

**User's choice:** Chỗ chặn tính (Recommended).
**Notes:** Không có ghi chú bổ sung.

### D-07 — Lý do và điểm nội bộ

**Câu hỏi:** Trong phiếu kiểm, bạn muốn mức độ không chắc được trình bày thế nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Lý do rõ ràng (Recommended) | Hiện các lý do như dấu thập phân mờ, hai lượt đọc khác nhau, thiếu đơn vị hoặc lệch cột. Điểm nội bộ của OCR, nếu có, chỉ nằm ở phần chi tiết. | ✓ |
| Điểm kèm lý do | Hiện thêm điểm do engine OCR trả về ngay trên phiếu, nếu có. Ghi rõ đây không phải xác suất đúng đã kiểm chứng và không cấp quyền tự duyệt. | |

**User's choice:** Lý do rõ ràng (Recommended).
**Notes:** Không có ghi chú bổ sung.

### D-08 — Ghi chú khi chọn cách đọc

**Câu hỏi:** Khi bạn đối chiếu ảnh và chọn một trong các cách đọc OCR đã hiện, có cần nhập ghi chú cho mỗi lần chọn không?

| Option | Description | Selected |
|--------|-------------|----------|
| Chỉ khi cần (Recommended) | Bình thường chọn trường/giá trị rồi xem preview sửa trước khi duyệt; tự lưu nguồn và thay đổi. Cần nêu căn cứ riêng nếu dùng tài liệu bổ sung hoặc giải thích vượt quá chữ nhìn được. | ✓ |
| Mỗi lần đều ghi | Mọi lần chọn giữa các kết quả OCR đều yêu cầu một ghi chú ngắn về căn cứ, bên cạnh nguồn, preview và bước duyệt. | |

**User's choice:** Chỉ khi cần (Recommended).
**Notes:** Không có ghi chú bổ sung. Hợp đồng không đoán và phải có nguồn vẫn áp dụng; không coi ghi chú là giấy phép tự bịa hoặc giải mâu thuẫn thay kỹ sư.

**Kết thúc chủ đề:** Đã trình tóm tắt bốn lựa chọn. Với câu hỏi bàn thêm hay chuyển sang chuẩn bị OCR, người dùng chọn **Sang phần cuối**, không chọn **Bàn thêm**. Đã cập nhật checkpoint.

---

## Chuẩn bị OCR trên máy

### D-09 — Mức hỗ trợ cài đặt

**Câu hỏi:** Nếu kiểm tra thấy thiếu OCR hoặc gói ngôn ngữ, bạn muốn được hỗ trợ theo cách nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Hướng dẫn tự cài (Recommended) | Báo đúng phần thiếu, đưa hướng dẫn cài và cách kiểm tra lại; bạn thực hiện bước cài. Không cần xây bộ cài tự động. | |
| Hỗ trợ có xin phép | AGY trình các thành phần và thay đổi dự kiến, xin phép riêng rồi mới hỗ trợ cài/kiểm tra. Lệnh đọc scan không được tự cài. | ✓ |

**User's choice:** Hỗ trợ có xin phép.
**Notes:** Người dùng chọn khác đề xuất ban đầu của assistant. Trước câu hỏi đã nêu buổi này chưa cài phần mềm/đổi máy và khả năng OCR thực tế còn cần kiểm tra.

### D-10 — Lấy bộ cài/ngôn ngữ

**Câu hỏi:** Trong bước hỗ trợ cài OCR sau này, bạn muốn lấy bộ cài và dữ liệu ngôn ngữ bằng cách nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Tải sau xin phép (Recommended) | AGY trình nguồn tải, phiên bản và thành phần cần cài để bạn cho phép trước khi tải từ nguồn đã xác minh. Hồ sơ/bản vẽ không được gửi ra ngoài. | ✓ |
| Bạn cung cấp bộ cài | Không tự tải qua mạng; bạn cung cấp bộ cài/gói ngôn ngữ cục bộ. AGY kiểm tra nguồn gốc và trình bước cài để xin phép. | |

**User's choice:** Tải sau xin phép (Recommended).
**Notes:** Không có ghi chú bổ sung. Chưa có URL/package/version cụ thể nào được trình hoặc cho phép tải trong buổi này.

### D-11 — Phạm vi thay đổi máy

**Câu hỏi:** Bạn muốn ưu tiên phạm vi cài OCR trên máy Windows như thế nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Tài khoản hiện tại (Recommended) | Ưu tiên không cần quyền quản trị, không thay cấu hình chung của máy. Nếu không có cách cài phù hợp thì dừng và xin quyết định riêng, không tự nâng quyền. | ✓ |
| Cài dùng toàn máy | Có thể đề xuất cài chung cho mọi tài khoản, nhưng phải nêu rõ thay đổi và xin phép quyền quản trị khi cần. | |

**User's choice:** Tài khoản hiện tại (Recommended).
**Notes:** Không có ghi chú bổ sung.

### D-12 — Sau khi thiết lập

**Câu hỏi:** Nếu chưa có vùng hồ sơ nào đang chờ đọc, sau khi cài và kiểm tra OCR chạy được, bạn muốn kết thúc bước chuẩn bị thế nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Mời đọc thử (Recommended) | AGY mời bạn chọn một vùng nhỏ để đọc thử và kiểm ảnh/đề xuất. Không tự chọn trang hoặc dùng kết quả thử làm số đã duyệt hay bằng chứng đạt độ chính xác. | ✓ |
| Chỉ báo sẵn sàng | Dừng sau báo cáo môi trường và kiểm tra OCR tối thiểu; bạn chủ động yêu cầu đọc hồ sơ sau. | |

**User's choice:** Mời đọc thử (Recommended).
**Notes:** Không có file/trang/vùng thử cụ thể được người dùng cung cấp hoặc chọn.

**Kết thúc chủ đề:** Đã trình tóm tắt bốn lựa chọn. Với câu hỏi bàn thêm hay kết thúc chủ đề cuối, người dùng chọn **Tổng hợp quyết định**, không chọn **Bàn thêm**. Đã cập nhật checkpoint với cả ba chủ đề hoàn tất.

---

## Xác nhận lưu context

Đã trình tóm tắt cả ba nhóm: giới hạn một lượt xử lý ảnh, hỏi trước OCR chữ vector lỗi mã; hiện các cách đọc thực tế/lý do/chỗ chặn tính; hỗ trợ cài với phép tải/cài riêng và ưu tiên tài khoản hiện tại. Nêu rõ không có yêu cầu ngoài phạm vi, chưa cài OCR/duyệt số/đo độ chính xác.

**Câu hỏi:** Ba nhóm quyết định này đã đủ rõ để lưu CONTEXT.md cho Phase 10 chưa?

| Option | Description | Selected |
|--------|-------------|----------|
| Đủ, lưu context | Lưu các quyết định và nhật ký thảo luận để bước research/planning tiếp tục; chưa thực thi code hoặc cài OCR. | ✓ |
| Còn điểm muốn bàn | Tiếp tục làm rõ các lựa chọn còn thiếu trước khi lưu bản context chính thức. | |

**User's choice:** Đủ, lưu context.

## Claude's Discretion

Không có câu trả lời “you decide” hay yêu cầu đổi model. Các chi tiết implementation thuộc research/planning trong phạm vi các quyết định đã chọn; các nhận định scout không phải lựa chọn sản phẩm do người dùng tự nêu. Không có lựa chọn backend, ngưỡng confidence, bộ cài cụ thể hoặc đáp án OCR được duyệt ở đây.

## Deferred Ideas

Không có ý tưởng mới ngoài phạm vi. Các phần Phase 11–13 và yêu cầu hold-out/AGY E2E giữ theo roadmap; không có mẫu scan thật mới hoặc cam kết giao mẫu.
