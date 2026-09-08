# Phase 1: Immutable KCS Run - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-08-27
**Phase:** 1-Immutable KCS Run
**Areas discussed:** Thư mục và mã run, Khai báo nguồn, Danh tính lý trình, Nguồn đổi sau khởi tạo

---

## Thư mục và mã run

### Vị trí mặc định

| Option | Description | Selected |
|--------|-------------|----------|
| Thư mục KCS riêng | Cấu hình một gốc riêng như `D:\KCS-Runs`; không ghi cạnh hồ sơ nguồn đã duyệt. | |
| Cạnh bộ hồ sơ | Tạo thư mục con hoặc cùng cấp với bộ hồ sơ nguồn. | |
| Chọn mỗi lần | Mỗi lần khởi tạo yêu cầu chỉ định thư mục đầu ra. | |
| Trong folder hiện tại | Phản hồi tự do của người dùng. | ✓ |

**User's choice:** “nằm ngay trong folder hiện tại”.

Follow-up clarification:

| Option | Description | Selected |
|--------|-------------|----------|
| `./runs/<run-id>/` | Gom mọi run trong thư mục con `runs/`. | ✓ |
| `./<run-id>/` | Tạo run trực tiếp tại thư mục hiện tại. | |

**Notes:** “Folder hiện tại” được hiểu là current working directory của lệnh.

### Định dạng mã run

| Option | Description | Selected |
|--------|-------------|----------|
| Thời gian + nhãn | Ví dụ `20260827-143512-dot13-km30-32`; dễ đọc và sắp theo thời gian. | ✓ |
| Nhãn + mã ngắn | Ví dụ `dot13-km30-32-a7c91e`. | |
| Mã ngẫu nhiên | UUID; ít trùng nhưng khó nhận diện trong File Explorer. | |

**User's choice:** Thời gian + nhãn.

### Nguồn của nhãn

| Option | Description | Selected |
|--------|-------------|----------|
| Tên folder hiện tại | Tự dùng tên thư mục làm việc; cho phép ghi đè bằng nhãn tường minh. | ✓ |
| Luôn nhập nhãn | Bắt buộc đặt nhãn cho mỗi run. | |
| Tên file nguồn chính | Suy nhãn từ DWG/XLSM được chọn. | |

**User's choice:** Tên folder hiện tại.

### Chạy lại

| Option | Description | Selected |
|--------|-------------|----------|
| Luôn tạo run mới | `start` không tái sử dụng hoặc ghi vào run cũ. | ✓ |
| Dùng lại nếu hash giống | Tái sử dụng run cũ khi mọi nguồn không đổi. | |
| Hỏi mới hay tiếp tục | Cho người dùng chọn ở mỗi lần chạy. | |

**User's choice:** Luôn tạo run mới.

---

## Khai báo nguồn

### Cách chọn nguồn

| Option | Description | Selected |
|--------|-------------|----------|
| Liệt kê file rõ ràng | Truyền từng DWG/XLSM/PDF/XLSX/CSV cần dùng. | ✓ |
| Quét folder hiện tại | Tự tìm mọi file có loại được hỗ trợ. | |
| Đọc file manifest | Dùng JSON/CSV riêng để liệt kê nguồn. | |

**User's choice:** Liệt kê file rõ ràng.

### Vai trò của nguồn

| Option | Description | Selected |
|--------|-------------|----------|
| Loại tự động, vai trò tùy chọn | Suy loại từ phần mở rộng; vai trò nghiệp vụ chỉ ghi khi cần. | ✓ |
| Bắt buộc vai trò | Mọi file phải có nhãn vai trò. | |
| Chỉ lưu loại file | Không có vai trò nghiệp vụ trong Phase 1. | |

**User's choice:** Loại tự động, vai trò tùy chọn.

### File nguồn lỗi

| Option | Description | Selected |
|--------|-------------|----------|
| Không tạo run | Kiểm tra toàn bộ danh sách trước; báo tất cả lỗi và không hoàn tất run. | ✓ |
| Tạo run chưa hợp lệ | Giữ run ở trạng thái lỗi để sửa sau. | |
| Bỏ qua file lỗi | Tiếp tục với các nguồn còn lại và cảnh báo. | |

**User's choice:** Không tạo run.

### Nguồn trùng

| Option | Description | Selected |
|--------|-------------|----------|
| Gộp cùng path, giữ khác path | Một resolved path chỉ ghi một lần; các path khác vẫn là nguồn riêng dù hash giống. | ✓ |
| Từ chối mọi hash trùng | Chỉ cho phép một nguồn cho mỗi nội dung. | |
| Giữ nguyên mọi mục | Giữ cả các mục trùng lặp đúng như danh sách nhập. | |

**User's choice:** Gộp cùng path, giữ khác path.

---

## Danh tính lý trình

### Hiển thị lý trình

| Option | Description | Selected |
|--------|-------------|----------|
| Chuỗi gốc + chuẩn hóa | Hiển thị nguyên văn đầu vào cùng giá trị chuẩn hóa theo mét. | ✓ |
| Chuỗi gốc là chính | Chỉ hiện dạng chuẩn hóa trong JSON/audit. | |
| Chuẩn hóa là chính | Hiện dạng chuẩn ở bảng, giữ chuỗi gốc ở trường phụ. | |

**User's choice:** Chuỗi gốc + chuẩn hóa.

### Chuỗi mơ hồ

| Option | Description | Selected |
|--------|-------------|----------|
| Từ chối và yêu cầu viết rõ | Không đoán; yêu cầu người dùng nhập lại một dạng không mơ hồ. | |
| Dừng để xác nhận | Đề xuất các cách hiểu và lưu lựa chọn của người dùng. | ✓ |
| Suy theo ngữ cảnh | Dựa vào lý trình lân cận hoặc tên folder. | |

**User's choice:** Dừng để xác nhận.

### Cọc có tên

| Option | Description | Selected |
|--------|-------------|----------|
| Tên + mét bắt buộc | Lưu nhãn gốc và bắt buộc có giá trị số đi kèm. | ✓ |
| Cho phép tên chưa định vị | Nhận cọc ở trạng thái chưa có mét. | |
| Suy từ cọc lân cận | Nội suy hoặc dùng quy ước tên. | |

**User's choice:** Tên + mét bắt buộc.

### Nhiều cách viết cùng một lý trình

| Option | Description | Selected |
|--------|-------------|----------|
| Cùng ID, giữ mọi dạng | Một danh tính chuẩn, lưu mọi chuỗi gốc và provenance. | ✓ |
| Hai bản ghi riêng | Không liên kết các chuỗi theo giá trị mét. | |
| Báo lỗi trùng | Buộc chỉ giữ một cách viết. | |

**User's choice:** Cùng ID, giữ mọi dạng.

---

## Nguồn đổi sau khởi tạo

### Thời điểm kiểm hash

| Option | Description | Selected |
|--------|-------------|----------|
| Trước mỗi bước dùng nguồn | Kiểm lại trước mọi thao tác đọc nguồn. | ✓ |
| Khi mở run và trước xuất | Kiểm khi mở lại run và trước đầu ra cuối. | |
| Chỉ trước xuất cuối | Chỉ kiểm một lần trước khi xuất. | |

**User's choice:** Trước mỗi bước dùng nguồn.

### Nội dung thay đổi tại cùng đường dẫn

| Option | Description | Selected |
|--------|-------------|----------|
| Khóa run, tạo run mới | Giữ run cũ nguyên vẹn và chặn mọi bước tiếp theo. | ✓ |
| Xác nhận lại trong run | Cập nhật hash và tiếp tục cùng run. | |
| Cảnh báo rồi tiếp tục | Không chặn khi hash lệch. | |

**User's choice:** Khóa run, tạo run mới.

### Nguồn đổi tên hoặc di chuyển

| Option | Description | Selected |
|--------|-------------|----------|
| Tạo run mới | Xem đường dẫn là một phần danh tính nguồn. | ✓ |
| Cho liên kết lại | Chấp nhận path mới khi hash khớp và ghi sự kiện xác nhận. | |
| Tự tìm theo hash | Quét thư mục hiện tại để tìm bản có cùng hash. | |

**User's choice:** Tạo run mới.

### Bản sao nguồn

| Option | Description | Selected |
|--------|-------------|----------|
| Không sao chép | Chỉ lưu path, kích thước và SHA-256; working copy thuộc phase sau. | ✓ |
| Sao chép tất cả | Lưu toàn bộ nguồn bên trong run. | |
| Chỉ file nhỏ | Sao file nhỏ nhưng bỏ DWG/XLSM lớn. | |

**User's choice:** Không sao chép.

---

## Claude's Discretion

- Exact CLI flag and JSON field names.
- Timestamp notation, slug sanitization, and collision suffix.
- Internal hashing mechanics and temporary-file strategy.
- Exact persisted representation of an unresolved station confirmation, subject to the fail-closed decisions in CONTEXT.md.

## Deferred Ideas

None.
