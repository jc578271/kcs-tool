# Phase 6: Audit Pack and One Core - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-09-05
**Phase:** 6-Audit Pack and One Core
**Areas discussed:** Cấu trúc audit, Golden gate, Bề mặt MCP, Dấu vết duyệt

---

## Cấu trúc audit

### Audit chính thức nên được đóng gói theo cách nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Một JSON tự chứa | Một `audit.json` chứa đầy đủ snapshot cần để dựng lại từng m³; dễ sao chép và kiểm tra độc lập, nhưng lặp lại polygon và ledger hiện có. | ✓ |
| Manifest trỏ file | `audit.json` liệt kê đường dẫn tương đối và SHA-256 của các JSON trong run; ít trùng dữ liệu nhưng phải giữ cả thư mục run. | |
| Thư mục audit riêng | `audit.json` làm manifest và sao chép evidence JSON vào `audit/`; tự đủ nhưng thêm bước đóng gói và nhiều file. | |

**User's choice:** Một JSON tự chứa.
**Notes:** Source binaries remain external and are represented by identity/hash; the selected audit container itself is portable.

### Trong `audit.json`, mức chi tiết hình học nào phải được lưu?

| Option | Description | Selected |
|--------|-------------|----------|
| Chuỗi hình học hiệu lực | Entity đã chọn với tọa độ, repair/closure đã duyệt, polygon thành phần và area cuối; không kéo theo entity không dùng. | ✓ |
| Chỉ polygon cuối | Handles và polygon dùng để tính cuối cùng; nhỏ hơn nhưng không dựng lại được chuỗi repair/closure. | |
| Toàn bộ vùng CAD | Mọi entity đã discover trong vùng mặt cắt; đầy đủ nhưng rất lớn và nhiều dữ liệu không góp vào kết quả. | |

**User's choice:** Chuỗi hình học hiệu lực.
**Notes:** Preserve enough before/after geometry to replay the accepted result without embedding the entire CAD region.

### Khi nào nên tạo `audit.json`?

| Option | Description | Selected |
|--------|-------------|----------|
| Draft và bản chốt | Cho phép `audit-DRAFT.json` khi còn checkpoint; chỉ tạo `audit.json` bất biến sau khi mọi gate và golden check đạt. | ✓ |
| Chỉ khi hoàn tất | Chỉ tạo một `audit.json` sau mọi gate; fewer states, but a blocked run lacks a combined diagnostic snapshot. | |
| Luôn cập nhật một file | Ghi lại cùng `audit.json` sau mỗi bước; dễ tìm nhưng mất lịch sử và khó xác định bản đi cùng output chính thức. | |

**User's choice:** Draft và bản chốt.
**Notes:** Draft remains non-final; the accepted audit is immutable and tied to accepted outputs.

### Một dòng khối lượng trong audit nên mang bao nhiêu dấu vết tính toán?

| Option | Description | Selected |
|--------|-------------|----------|
| Trace từng bước | Mỗi interval/series ghi L, A1, A2, V full precision, công thức, policy làm tròn, displayed value và locator liên quan. | ✓ |
| Input cộng công thức chung | Lưu bảng area/length và một công thức toàn cục để người đọc tự tính lại. | |
| Chỉ tổng và provenance | Chỉ lưu tổng cuối cùng cùng nguồn và approval. | |

**User's choice:** Trace từng bước.
**Notes:** Totals alone are explicitly insufficient for the reconstruct-every-m³ goal.

---

## Golden gate

### Golden self-test nên chạy ở đâu trong luồng chính thức?

| Option | Description | Selected |
|--------|-------------|----------|
| Trước mọi commit | Chạy cả K95 và K98 trước DWG commit hoặc promote XLSM/PDF; đồng thời có lệnh verify riêng. | ✓ |
| Theo đúng K class | Output K95 chỉ chạy fixture K95, output K98 chỉ chạy fixture K98. | |
| Chỉ lệnh verify | Người dùng hoặc CI chủ động chạy; output commands không tự gate. | |

**User's choice:** Trước mọi commit.
**Notes:** “Golden” is a self-test of the current calculation path against approved fixtures, not a direct comparison of an arbitrary project range to those sample totals.

### Khi golden lệch, người dùng nên nhận báo cáo như thế nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Tóm tắt + đủ JSON | CLI nêu sai khác đầu tiên và tổng số; MCP trả structured status/list; `golden_report.json` giữ toàn bộ mismatch. | ✓ |
| Dừng ở lỗi đầu | Giữ hành vi exception-first hiện tại và chạy lặp để thấy lỗi kế tiếp. | |
| In toàn bộ ra CLI | CLI và MCP đều trả mọi mismatch trực tiếp. | |

**User's choice:** Tóm tắt + đủ JSON.
**Notes:** The complete report is persisted once so one repair cycle can address all visible drift.

### Mỗi mismatch phải được định vị theo kiểu nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Locator theo miền | AEA uses series/from/to; lift uses station/lift/component; workbook uses sheet/cell; retain all applicable locators. | ✓ |
| Ưu tiên ô Excel | Cố quy mọi mismatch về sheet/cell của template. | |
| Chỉ station và bước | Ghi station/interval và tên bước; cell/component nằm trong message tự do. | |

**User's choice:** Locator theo miền.
**Notes:** Geometry and fixture failures must not receive invented Excel coordinates.

### Golden mismatch nên ảnh hưởng trạng thái run thế nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Chặn nhưng phục hồi được | Persist the failed verification, refuse official output, and allow a fresh passing verification to reopen the same run. | ✓ |
| Khóa run vĩnh viễn | Treat failure like a source hash mismatch and require a new run. | |
| Chỉ trả lỗi tạm thời | Exit nonzero without persisting the failure or gate state. | |

**User's choice:** Chặn nhưng phục hồi được.
**Notes:** Golden failure is code/config/fixture verification state and must not overload the permanent source-tamper lock.

---

## Bề mặt MCP

### MCP nên chia tool ở mức nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Một tool mỗi nghiệp vụ | Typed tools for start/check/ingest/volume/discover/confirm/repair/areas/remaining/lift/dossier/audit/verify, calling shared operations. | ✓ |
| Một dispatcher chung | One tool receives an operation string and generic JSON payload. | |
| Chỉ tool cấp cao | A few opaque workflow tools perform many steps at once. | |

**User's choice:** Một tool mỗi nghiệp vụ.
**Notes:** Tools remain discoverable and checkpoint steps remain explicit.

### MCP nên trả kết quả theo hợp đồng nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Envelope có cấu trúc | Every tool returns `status`, `data`, `artifacts`, `checkpoints`, and `errors`; CLI renders the same shared result. | ✓ |
| Raw domain object | Each tool returns its own model and reports failures via exceptions. | |
| Chuỗi giống CLI | MCP returns CLI-like stdout/stderr text. | |

**User's choice:** Envelope có cấu trúc.
**Notes:** Antigravity must not parse terminal text to detect checkpoints or artifacts.

### MCP nên xử lý checkpoint duyệt ra sao?

| Option | Description | Selected |
|--------|-------------|----------|
| Đề xuất rồi duyệt riêng | Proposal/preview returns summary, payload and hash; a later explicit approval tool writes the token. | ✓ |
| Một tool có confirm | The same tool accepts `confirmed=true` and creates plus approves in one call. | |
| MCP không ghi approval | MCP only proposes; users must switch to CLI to approve. | |

**User's choice:** Đề xuất rồi duyệt riêng.
**Notes:** No tool may create and silently approve its own checkpoint.

### Tiêu chí parity giữa core, CLI và MCP nên nghiêm đến mức nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Canonical payload giống nhau | Compare Decimal strings, rows/components, hashes and persisted artifact content after excluding declared transport/environment metadata. | ✓ |
| Chỉ số cuối giống nhau | Compare only final area/volume totals and displayed values. | |
| Toàn bộ byte giống nhau | Require responses including path/timestamp/driver metadata to be byte-identical. | |

**User's choice:** Canonical payload giống nhau.
**Notes:** Totals-only parity can hide different interval, geometry, provenance or approval behavior; transport byte identity is unnecessarily strict.

---

## Dấu vết duyệt

### `audit.json` nên giữ lịch sử approval ở mức nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Toàn bộ + hiệu lực | Embed every approval/rejection in order and derive the effective token/decision for each gate. | ✓ |
| Chỉ token hiệu lực | Keep only the latest currently valid decision per gate. | |
| Chỉ ledger thô | Embed raw ledgers without identifying which entries are effective. | |

**User's choice:** Toàn bộ + hiệu lực.
**Notes:** The audit should show history and current licensing state together.

### Mỗi quyết định duyệt cần ghi danh tính và provenance nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Tên nhập + provenance | Explicit reviewer, timezone-aware timestamp, driver, tool/core version, gate and action; do not auto-collect Windows username. | ✓ |
| Chỉ reviewer và giờ | Keep reviewer and timestamp; infer driver/version from global audit metadata. | |
| Tự lấy Windows user | Automatically use the operating-system account as reviewer. | |

**User's choice:** Tên nhập + provenance.
**Notes:** The person approving must be entered explicitly; the existing generic `human` default is not enough for new official approvals.

### Token cũ, bị thay thế hoặc bị vô hiệu nên xuất hiện thế nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Nêu lý do vô hiệu | Classify as effective/superseded/rejected/stale and retain the compared/replacing hashes or decision identity. | ✓ |
| Chỉ cờ hợp lệ | Add only `valid: true/false`. | |
| Giữ nguyên bản ghi | Copy the append-only ledger without derived status. | |

**User's choice:** Nêu lý do vô hiệu.
**Notes:** A reader must see what changed, not merely that a token no longer validates.

### Audit phải lưu nội dung người dùng đã nhìn thấy khi duyệt ở mức nào?

| Option | Description | Selected |
|--------|-------------|----------|
| Summary + payload | Persist the displayed compact summary, canonical payload and payload hash; omit the full conversation. | ✓ |
| Chỉ payload và hash | Do not preserve the text summary shown at approval time. | |
| Toàn bộ transcript | Store the Antigravity conversation around approval. | |

**User's choice:** Summary + payload.
**Notes:** Full chat transcripts are outside the calculation audit and may contain unrelated/private information.

---

## Claude's Discretion

The user did not delegate any discussed product decision to Claude. Exact schema keys/version, deterministic ordering, draft collision naming, MCP function names, concise display wording, and representation of legacy records remain implementation details within the constraints recorded in `06-CONTEXT.md`.

## Deferred Ideas

None — discussion stayed within Phase 6 scope.
