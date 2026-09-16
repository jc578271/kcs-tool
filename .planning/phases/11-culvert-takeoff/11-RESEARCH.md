# Phase 11: Culvert Takeoff - Research

**Researched:** 2026-09-16
**Domain:** Culvert element/material quantity takeoff on an existing evidence-and-approval core (Python 3.12, Decimal, pytest)
**Confidence:** HIGH on existing-code integration and source-document structure; MEDIUM on the recommended artifact/gate shape (a planning choice, not a verified fact)

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Lập dòng bê tông
- **D-01:** Công cụ **đề xuất dòng tính** từ các kích thước/toán hạng đủ điều kiện: nêu cấu kiện, công thức và liên kết từng toán hạng tới trường/ô nguồn. Người dùng kiểm, sửa rồi xác nhận cách dùng các số trong công thức. Duyệt giá trị nguồn không tự duyệt vai trò của nó là chiều dài, chiều dày hay số lượng. Thiếu căn cứ để đề xuất thì để chờ; không tự chọn số hoặc duyệt thay.
- **D-02:** **Gộp các đốt thân cống giống nhau** về kích thước, cách tính và phạm vi đã xác nhận: một dòng khối lượng mỗi đốt × số đốt, kèm danh sách mã đốt được tính. Khác kích thước, phần vát hoặc phạm vi thì tách riêng; cùng tên không đủ để gộp. Giữ identity từng đốt để kiểm việc đếm, không nhân số đốt lần nữa khi tổng hợp.
- **D-03:** Mỗi nhóm có **một dòng kết quả kèm diễn giải các phần cộng/trừ** và toán hạng có nguồn, thay vì bắt bảng chính có một dòng cho mọi phần. Diễn giải phải truy được từng bước và không được cộng lần nữa vào tổng. Bản đáy/vách/nắp/phần vát là ví dụ cách kiểm, không phải cấu tạo hoặc công thức mặc định đã được duyệt cho mọi đốt; phân chia phải tránh tính trùng phần giao nhau.
- **D-04:** Với **C25 đầu cống và C16 gia cố, tách thượng lưu/hạ lưu thành hai mục riêng**, mỗi mục nêu cấu kiện, vật liệu và phạm vi của mình. Có thể xác nhận cùng một lượt khi cả hai đầy đủ và đã trình rõ, nhưng không thay bằng một dòng một đầu ×2. Ghi chú “cả 2 đầu” không tự tạo hệ số nhân, không tự thêm móng giật cấp.

#### Thép và bảng kg/m
- **D-05:** Phiếu kiểm mở đầu bằng **từng ký hiệu thép trong từng cấu kiện/nhóm đốt**: đường kính, chiều dài cắt, số thanh và số cấu kiện → tổng chiều dài; sau đó mới tổng hợp theo đường kính. Giữ liên kết về từng dòng bảng thép nguồn, không gộp mất ký hiệu hoặc cấu kiện.
- **D-06:** Nếu một ký hiệu có nhiều chiều dài cắt **được ghi rõ và đã duyệt**, **tách từng biến thể thành dòng con**, mỗi dòng có chiều dài và số thanh tương ứng. Không dùng chiều dài trung bình, tự suy chuỗi biến thiên hoặc điền số thanh/chiều dài còn thiếu.
- **D-07:** Công cụ **tìm và đề xuất bảng đường kính–kg/m trong tập tài liệu người dùng đã chọn**, trình nguồn và phiên bản để kiểm/duyệt. Không tìm thấy thì báo thiếu; không tự lấy bảng tiêu chuẩn trên mạng, công thức trọng lượng lý thuyết hoặc chọn giữa các bảng mâu thuẫn. Sự tồn tại của một bảng trong hồ sơ không phải chấp thuận sử dụng. Thiếu bảng hợp lệ chỉ có kết quả chiều dài với giới hạn rõ ràng, không có kg/tấn giả hoặc mặc định 0.
- **D-08:** Khi đủ điều kiện tính khối lượng, **dòng chi tiết hiện chiều dài và kg; tổng hợp hiện cả kg và tấn**. Không bắt mỗi biến thể lặp cả hai cột kg/tấn. Phép đổi và làm tròn vẫn kiểm được; một đơn vị hiển thị không thay hoặc tạo thêm một khoản khối lượng để cộng.

#### Mối nối và đơn vị
- **D-09:** **Nhóm theo loại mối có cùng cấu tạo và định mức đã xác nhận**: danh mục vật liệu một mối × số mối, kèm mã/vị trí các mối thuộc nhóm. Khác cấu tạo thì tách; không suy số mối bằng số đốt trừ một, không lấy số lượng chỉ từ tên loại mối.
- **D-10:** Tổng hợp vật liệu mối nối **tách theo quy cách**, nối được về các loại mối sử dụng. Ví dụ ống cùng đường kính nhưng khác chiều dài cắt phải có dòng riêng; không gom các quy cách thành một dòng khó kiểm, không cộng chung đơn vị khác nhau. Các ví dụ chưa xác nhận bất kỳ kích thước/quy cách cụ thể nào trong hồ sơ.
- **D-11:** Nếu đủ dữ liệu và quy tắc chuyển đơn vị đã duyệt, **hiện phép đổi cạnh lượng gốc trên cùng dòng**: lượng/đơn vị gốc → công thức hoặc hệ số có nguồn → lượng/đơn vị sau đổi. Hai biểu diễn không phải hai khoản để cộng. Thiếu dữ liệu chuyển đổi giữ thiếu, không thay lượng gốc bằng số suy đoán. Ví dụ tấm → m² chỉ minh họa cách trình, không cấp hệ số mặc định hoặc quyền tự tính số mua.
- **D-12:** Dùng **bảng quy đổi chung trong một run**, mỗi quy tắc có nguồn và danh sách quy cách/dòng được áp dụng để người dùng kiểm/duyệt. Tái dùng đúng phạm vi đã trình, không tự bao trùm vật liệu, quy cách hoặc dòng mới. Quy tắc/quy cách đổi phải xét lại quyết định phụ thuộc; không tạo thư viện định mức toàn dự án hay framework quy đổi tổng quát chỉ vì có bảng này.

#### Làm tròn và chốt số
- **D-13:** Công cụ **khảo sát công thức/quy định hồ sơ và đề xuất bảng quy tắc theo đơn vị, bước tính**, kèm căn cứ và ví dụ để người dùng duyệt. Chưa đủ căn cứ thì hỏi tại checkpoint thực, không tự chọn số lẻ hoặc mode. Định dạng ô chỉ cho biết cách hiển thị, không tự chứng minh nơi làm tròn, mode hay cách cộng tổng. Không lấy quy tắc nền 2 số lẻ làm mặc định; giữ độ chính xác trung gian bằng Decimal và JSON strings. Buổi này không chốt cộng số gốc hay cộng số đã hiển thị là phương pháp tổng dùng chính thức.
- **D-14:** Nếu **toán hạng đã duyệt và công thức đã xác nhận** nhưng quy tắc làm tròn còn chờ, cho **xem số Decimal chưa làm tròn trên phiếu kiểm**, ghi rõ chưa chốt và quy tắc còn thiếu. Quyền xem này không cho tính từ toán hạng chưa duyệt/mâu thuẫn, tự duyệt công thức hoặc chốt kết quả cuối. Đây là preview tính toán trong Phase 11, không phải chức năng xuất DRAFT/OFFICIAL của Phase 12.
- **D-15:** Nếu tổng theo quy tắc đã duyệt khác tổng cộng các dòng hiển thị do làm tròn, **hiện ngay hai tổng và chênh lệch**, ghi rõ tổng nào là kết quả dùng và quy tắc tương ứng. Không giấu chênh, tạo dòng bù hoặc sửa số cho khớp. Đây là giải thích làm tròn của cùng phép tính, không thay cơ chế đối chiếu BVTC–bóc tách Phase 12.
- **D-16:** **Duyệt kết quả theo từng cấu kiện/phạm vi**, trên nhóm dòng cụ thể đã trình với công thức, toán hạng và quy tắc hiện hành. Phần thiếu vẫn hiện chờ; duyệt một phần không làm toàn cống hoàn tất hoặc đủ điều kiện OFFICIAL. Giữ danh sách phạm vi bắt buộc còn thiếu, phần đã kiểm và các quyết định cần duyệt lại khi nội dung đổi.

#### Hợp đồng kế thừa — không mở lại để lựa chọn
- Một `kcs_core` và shared operations/envelope cho CLI/MCP; AGY chỉ điều phối. Tái sử dụng luồng bằng chứng/sửa/duyệt Phase 09/10, không thêm kernel trong AGY/Civil 3D, nested MCP, web editor hoặc tool làm-tất-cả. Routing của AGY theo `GEMINI.md`; không tự tính trong script ngoài lõi.
- Tiêu thụ **toán hạng đủ điều kiện và còn hiệu lực**, không chỉ proposal hoặc xác nhận trích đúng nguồn. Từng tham số tính phải có nghĩa/đơn vị/cấu kiện/phạm vi rõ. Không suy một `field_id` hoặc một nhãn scope là đã xác nhận vai trò trong công thức. Gắn nguồn PDF/XLSX/OCR tới số dùng tính, không làm mất cách đọc nguyên gốc và các sửa của người.
- File nguồn bất biến, hash gốc không re-baseline; nguồn đổi/mất chặn theo hợp đồng hiện có. Artifact mới trong run hoặc bản sao mới, không ghi đè nguồn/đầu ra đã được chấp thuận. Bảo toàn đường XLSM qua Excel COM và regression K95/K98.
- Nguồn, tập trang/vùng, cấu kiện, trường/ô, quy ước, bảng kg/m, hệ số, công thức, số lượng, quy tắc làm tròn hoặc kết quả đổi thì xét lại mọi quyết định phụ thuộc theo nội dung/hash. Tái dùng phần không đổi còn hợp lệ, giữ lịch sử append-only và preview trước–sau; chạy lại không là đồng ý.
- Reviewer string, nhãn driver hoặc metadata agent tự truyền không chứng minh người thật xác nhận. Không nâng `agent_param`/`human_confirmed: false` thành sign-off; phần AGY E2E còn lại ở Phase 13 không miễn checkpoint cho số cống mới.
- Tính **C8 lót và đá dăm đệm riêng từng vật liệu**, từ phạm vi/chiều dày/số lượng đã xác nhận, có công thức m³. Cùng nhóm scope “lining” không có nghĩa C16 gia cố, C8 lót và đá dăm là một cấu kiện/vật liệu hoặc có cùng chiều dày.
- Thiếu, mơ hồ, mâu thuẫn hoặc chưa duyệt không thành 0. Cho kiểm phần độc lập đã đủ điều kiện, nhưng không bỏ dòng/phạm vi bị chặn để tạo tổng giả đầy đủ. Không tự giải bất đồng PDF/Excel, chọn bên thắng theo filename/tổng gần khớp; quyết định xử lý đối chiếu thuộc Phase 12.
- Cốt thép không tự cộng nối chồng, hao hụt, neo hoặc số thanh thiếu. Mối nối giữ đơn vị nguồn của waterstop/bitum/thép/ống/nắp/cao su; mọi chuyển đổi phải có dữ liệu/quy tắc được duyệt. Số thiết kế, bóc tách và mua hàng có vai trò riêng; không lấy `ROUNDUP` thanh thương phẩm hoặc đơn đặt hàng làm khối lượng hình học.
- Vữa M100, móng giật cấp C25 và hạng mục nhận ra ngoài phạm vi nằm trên **danh sách loại trừ có locator nguồn**, trạng thái `observed_out_of_scope`, không phải một dòng 0 đã tính. Ghi chú/dòng điều chỉnh trong workbook không tự trở thành phần hình học; giữ vấn đề/căn cứ cho Phase 12, không bù để khớp tổng.
- Bộ KM122 là dữ liệu phát triển/tham chiếu, chưa là golden hoặc hold-out. Ngưỡng nghiệm thu đã khóa vẫn chưa phải kết quả đo; thiếu hold-out độc lập/đáp án được kiểm vẫn `accuracy_not_demonstrated`. Đóng context không duyệt dữ liệu, nguồn hoặc khả năng OCR/AGY thực tế.

### Claude's Discretion
- Không có lựa chọn sản phẩm bổ sung được giao “tùy ý”. Research/planning chọn cách nhỏ nhất phù hợp các quyết định trên: module/schema/ID, tên operation/artifact, biểu diễn các công thức có tên, kiểm đơn vị/đếm và cách theo dõi phụ thuộc.
- Tái sử dụng source guards, content hash, ledger, evidence resolver và shared envelope. Chỉ mượn **mẫu** trace/Decimal/fail-closed của nền; không dùng nguyên `ReconcileRow`, `GoldenProfile`, các gate golden nền hoặc AEA cho cống vì chúng mang semantics nền đường.
- Không cần Excel formula engine, evaluator biểu thức tùy ý, thư viện cống mọi loại, workflow framework, registry vật liệu liên dự án hay dependency mới vì suy đoán. Công thức hỗ trợ và phép chuyển đơn vị phải có căn cứ nguồn và kiểm tra đầu vào, không tự đặt hằng số nghiệp vụ để hoàn tất ca mẫu.
- Phiếu nhóm/diễn giải/bảng quy đổi có thể là artifact cục bộ và nội dung CLI/MCP mà AGY trình được; không giả định host có canvas hoặc xây web app. Bố cục cụ thể là việc planning, khả năng kiểm từng dòng là yêu cầu.

### Deferred Ideas (OUT OF SCOPE)

Không có ý tưởng mới ngoài phạm vi được yêu cầu. Đối chiếu/giải mâu thuẫn/đóng golden, bảng vật tư–đặt hàng, xuất Excel/PDF DRAFT/OFFICIAL và audit pack vẫn Phase 12; hold-out và AGY E2E đầy đủ vẫn Phase 13. Quy tắc số mua phải được kiểm/duyệt theo CUL-07 và DOC-05 khi có nghiệp vụ đặt hàng, không dùng chúng để sửa khối lượng Phase 11.

Các phương án trình bày không được chọn không phải cam kết xây thêm sau. Không mở rộng cống mọi loại hoặc thêm tính M100/móng giật cấp C25; chỉ ghi loại trừ có nguồn như yêu cầu đã chốt.
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| CUL-01 | Kỹ sư tính bê tông C30 thân cống theo cấu kiện/đốt từ kích thước, tiết diện, phần vát và số lượng đã xác nhận, xem công thức có tên cùng toán hạng mỗi dòng; không lấy tổng Excel hay AEA nền làm công thức cống. | Observed member-formula vocabulary in the real workbook (rect `L*W*H`, wall `L*W*H*3`, haunch `L*W/2*4`, area-per-length `L*A`, `per-unit * count`) — see **Named formula set**. Operand eligibility path is `culvert.operand_view`/`op_culvert_operand_approve` (culvert.py:2661-2737, ops.py:2152-2257). The cached totals trap is proven by a real workbook defect (C8 `F13=32.04` vs `H13=76.41`). |
| CUL-02 | Kỹ sư tính C25 đầu cống và C16 gia cố đúng cấu kiện, chiều dày và phạm vi đầu thượng/hạ lưu đã xác nhận; ghi chú “cả 2 đầu” không được tự nhân đôi phạm vi một đầu hoặc tự thêm móng giật cấp. | Live instance: `KL.BT C25 Đầu cống!A4` computes **hạ lưu only** (`H13=50.176286`) while `TH.KL Bê tông!J17` records `(16.30m³ cả 2 đầu)` against a one-end `F17=8.15`, and `J18` records `(84.09m³ cả 2 đầu)` against `F18=42.04`. The “cả 2 đầu” text is a **note**, not a multiplier (D-04). Scope/end identity must come from approved scope (`SCOPE_COMPONENTS`, culvert.py:27), not from a label keyword. |
| CUL-03 | Kỹ sư tính C8 lót và đá dăm đệm từ phạm vi, chiều dày và số lượng đã xác nhận, tách thành từng vật liệu và giữ công thức/đơn vị m³ có thể kiểm tra. | C8 lót and đá dăm đệm live in **one sheet** (`KL.BT C8 Lót móng`, sheet sections A/B/C) — material identity must be per section/material, never per sheet. Observed đá dăm row: `C16=11.8, D16=0.15, E16=9.4, F16=C*D*E, G16=5, H16=83.19` with note `(83.20 m³)`. |
| CUL-04 | Kỹ sư tính chiều dài cốt thép theo ký hiệu, đường kính, số thanh, chiều dài cắt và số cấu kiện/đốt từ bảng đã duyệt; không tự suy diễn nối chồng, hao hụt, chiều dài neo hoặc số thanh thiếu. | Observed schedule shape: `STT \| Kết cấu \| Ký hiệu \| ĐK \| Cột 1 \| Cột 2 \| ĐƯỜNG KÍNH \| Số CK \| TỔNG CHIỀU DÀI` with `I4=E4*F4/1000*H4` (count × cutting length mm / 1000 × n_ck). Multiple cutting lengths per mark exist in the same sheet (e.g. `D25` at 11500, 3000, 22500) → D-06 sub-lines. |
| CUL-05 | Kỹ sư nhận khối lượng thép kg/tấn từ chiều dài cùng bảng kg/m có nguồn và phiên bản được duyệt; thiếu bảng thì báo thiếu khối lượng, chỉ được cung cấp kết quả chiều dài với giới hạn rõ ràng, không mặc nhiên dùng một bảng TCVN suy đoán. | A diameter→kg/m table really exists in the source set at `KL thép theo FS!W4:X17` (D6 0.222 … D40 9.86) and is consumed via `XLOOKUP` into column `S3=KL/m`. It is **workbook data, not an approved standard** — the plan must propose it with source+version and require approval, and must not hard-code those numbers. |
| CUL-06 | Kỹ sư tính vật liệu mối nối theo loại và số mối đã xác nhận, giữ đơn vị gốc của waterstop, bitum, thép/ống/nắp/cao su; mọi chuyển đổi tấm–m², lít, mét, cái hoặc đơn vị mua phải có dữ liệu và quy tắc được duyệt. | Observed joint sheet: per-joint qty × joint count (`G5=E5*F5`) with unit in column D verbatim: `Kg`, `Thanh (6m)`, `Cái`, `m`, `lít`, `Tấm (1,2x2,4)m`. The summary sheet unit for cao su is `Tấm (1,2x2,4)m` while the source summary row `KL mối nối!L18` was labelled `m2` — the conversion (tấm→m²) needs an approved rule (D-11/D-12). The convention table today cannot even express these units (culvert.py:2581-2584). |
| CUL-07 | Kỹ sư xem và duyệt quy tắc làm tròn riêng cho m³, mét, kg/tấn và đơn vị mua trước khi chốt kết quả; tính toán dùng Decimal, giữ độ chính xác trung gian và lưu JSON dạng chuỗi, không áp mặc định quy tắc AEA 2 số lẻ cho cống. | Observed cell formats differ per column and sheet (`#,##0.000` on the C30 detail F/H, `#,##0.00` on the steel tấn column N and joint G/L, `#,##0` on steel m and thanh columns, `General` on the TH.KL sheet) — display format cannot prove the rounding place (D-13). Decimal quantize traps verified by probe (see **Pitfalls**). `GoldenProfile` (golden.py:13-24) is earthwork policy and must not be reused. |
| CUL-08 | Kỹ sư thấy vữa M100, móng giật cấp C25 và hạng mục nhận ra ngoài phạm vi trên danh sách loại trừ có nguồn; chúng mang `observed_out_of_scope`, không bị biến thành 0 đã tính hoặc âm thầm cộng vào tổng v1.1. | The evidence core already has the right shape: `propose_scope` copies foreign/leftover identity into `suspect[]` with locators instead of dropping it (culvert.py:1623-1630), and `_FOREIGN_MARKERS = ("dg122", "2x2x2")` (culvert.py:40). Adjustment rows that must never become geometry exist in the live workbook (`C16 gờ khóa F6=0.01`, `C8 F11=-3.315`). |
</phase_requirements>

---

## Summary

Phase 11 is an **additive takeoff layer on top of an already-built evidence/approval core**. Nothing in the phase requires new theory: the geometry is rectangular prism arithmetic and the quantities are Decimal sums. The real risk is *semantic*: the phase must show, per line, **which approved operand** played which **role** in a **named formula**, with a **per-unit, engineer-approved rounding rule**, and it must never manufacture a number where the source is missing, contradictory, or out of scope.

Three findings dominate planning:

1. **The existing core already provides every primitive the phase needs.** `culvert.operand_view` / `_operand_token` persist an operand-eligible view hashed on `{evidence, convention, field_ids}` and `op_culvert_operand_approve`'s own docstring states *"Phase 11 consumes the persisted operand view under run/culvert/operands/"* [VERIFIED: src/kcs_core/ops.py:2164-2165]. `summary_hash`, `token_valid`, `official_provenance`, `write_approvals`, `verify_sources`, `require_run_artifact`, `envelope`/`exit_code`, `op_pending` all exist and are content-hash based. Phase 11 should call these, not rebuild them.

2. **A read-only survey of the real source set shows the exact shapes the tool must model — and several traps.** The concrete books use a small, closed vocabulary of named formulas (`L*W*H`, `L*W*H*3`, `L*W/2*4`, `L*A`, per-unit × count). The steel book embeds a real diameter→kg/m lookup at `W4:X17` **inside the workbook** (so D-07 can be satisfied without any web table). The joint book mixes units per material (`Kg`, `Thanh (6m)`, `Cái`, `m`, `lít`, `Tấm (1,2x2,4)m`). And a live workbook defect proves cached totals are unusable as formulas: `KL.BT C8 Lót móng!F13=32.038` (a per-1CK column summed with a total column) versus `H13=76.406` for the same material.

3. **Two concrete code gaps must be closed inside this phase.** (a) The convention table can only express `mm`, `m`, or `unknown` — `unit = "unknown"  # only the engineer widens this (D-13)` [VERIFIED: src/kcs_core/culvert.py:2584] — and `approve_conventions` deliberately does not rewrite content [VERIFIED: src/kcs_core/culvert.py:2632-2636], so today **no op exists** for an engineer to record `m³`, `kg`, `tấn`, `lít`, `Tấm`, `Cái` on a source column. (b) `audit._decision_key` falls through to `areas:confirm` for any unrecognised `gate` [VERIFIED: src/kcs_core/audit.py:379], so new Phase-11 gates must be registered or they will be mislabelled as earthwork confirmations.

**Primary recommendation:** Add **one** new core module `src/kcs_core/takeoff.py` plus a `op_culvert_takeoff_*` / `op_culvert_rule_*` op group, writing under `run/culvert/takeoff/` and `run/culvert/rules/`, reusing `approvals.json` with two ledger gate names — `culvert_rule` (field `kind` in {kgm, conversion, rounding}) and `culvert_takeoff` (field `scope_id`) — and add exactly one small extension to `kcs_core.culvert` (a convention `unit` edit) plus two registrations in `kcs_core.audit`. kg/m is `culvert:rule:kgm`, not a fifth gate. No new dependencies.

---

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Operand eligibility resolution (which approved field/cell may feed a formula) | Core (`kcs_core.culvert`) | — | Already lives there (`operand_view`, `extract_confirmed_fields`, `conflict_state`); a second resolver would fork the meaning of "approved". |
| Named-formula evaluation (Decimal arithmetic) | Core (`kcs_core.takeoff`) | — | Must be identical for CLI, MCP and tests; CONTEXT forbids an expression evaluator, so a closed registry of named formulas + role-checked operands. |
| Rounding-rule table (per unit / per step) | Core (`kcs_core.takeoff`) | — | Content-hashed artifact + `culvert_rule` gate; `GoldenProfile` is earthwork policy and must not be reused. |
| kg/m table discovery and binding | Core (`kcs_core.takeoff`) | Evidence store (`run/culvert/xlsx`) | The table is read from already-recorded XLSX evidence via `read_xlsx_evidence`/`cell_record`; the proposal is takeoff-domain but the locator is evidence-domain. |
| Unit-conversion rules (tấm→m², per-joint→total, purchase units) | Core (`kcs_core.takeoff`) | — | One run-scoped rule table (D-12); explicitly *not* a project-wide library. |
| Exclusion list (`observed_out_of_scope`) | Core (`kcs_core.takeoff`) | Scope store (`culvert/scope.json`) | Exclusions cite a source locator and inherit scope identity; they are never summed. |
| Takeoff line-group approval per component/scope | Core ledger (`approvals.json`) + `kcs_core.ops` | — | Reuses append-only ledger, `token_valid`, `official_provenance`, `_official_reviewer_error`. |
| Presentation of line/formula/operand/two totals | CLI (`kcs culvert --takeoff-*`) and MCP (`culvert_takeoff_*`) | — | Thin adapters over the same `op_*`; envelope is the presentation contract (CONTEXT: no canvas, no web app). |
| Pending-decision surfacing | Core (`op_pending`) | CLI/MCP | New gates must appear as pending items or an agent-driven flow dead-ends. |
| Decision classification for audit | Core (`kcs_core.audit`) | — | Register the new gate keys; the **full culvert audit pack stays Phase 12**. |
| Reconciliation vs BVTC, order/procurement output, DRAFT/OFFICIAL export | Out of phase | Phase 12 | Locked boundary in CONTEXT domain section. |

---

## Standard Stack

### Core

**No new runtime dependencies.** Phase 11 adds zero packages; it is arithmetic plus the existing evidence core on the already-pinned stack.

| Library | Version (installed, verified by probe) | Purpose in Phase 11 | Why Standard |
|---------|----------------------------------------|---------------------|--------------|
| Python | 3.12.10 (`requires-python = ">=3.10,<3.14"`) | Core module, CLI, MCP | `[VERIFIED: pyproject.toml:5]`; local probe: `python 3.12.10`. |
| `decimal.Decimal` (stdlib) | 3.12.10 stdlib | Every quantity, operand, rule place and total | CONTEXT mandates Decimal + JSON strings; `[VERIFIED: pyproject.toml]` has no float-math dependency. |
| `json` / `pathlib` / `argparse` (stdlib) | 3.12.10 stdlib | Artifacts, run paths, CLI verbs | Matches every existing `op_*` and the CLI's single `culvert` subcommand. |
| `openpyxl` | 3.1.5 | Read XLSX evidence (already done by `read_xlsx_evidence`) | Already the only reader; `[VERIFIED: probe] openpyxl 3.1.5`. Never `save()` a source. |
| `kcs_core.culvert` / `ops` / `profile` / `result` / `run` / `audit` | in-repo | Operand views, ledger, hashing, provenance, envelope, pending, decision keys | The phase's whole integration surface; see **Code Examples**. |
| `pytest` | 9.1.1 | Wave 0 and phase tests | `[VERIFIED: pyproject.toml:29-36]`, probe collected **444 tests**. |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `shapely` | 2.1.2 | **Not used by Phase 11** | Culvert takeoff is prism arithmetic; touching shapely here would invite an AEA path. Leave it for earthwork. |
| `pymupdf` | 1.28.2 | Only via the existing Phase 09 evidence ops (page/region/grid) | If a takeoff operand comes from a PDF table, read it through `load_evidence`, never by re-opening the PDF in takeoff. |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Closed registry of named formulas | A small expression evaluator / `asteval` / `simpleeval` | Explicitly refused by CONTEXT ("Không cần Excel formula engine, evaluator biểu thức tùy ý"). An evaluator makes it impossible to prove *which role* each operand played, which is the phase's core requirement (D-01). |
| A new `takeoff.py` module | Extending `culvert.py` (2832 lines) further | `culvert.py` already carries six evidence domains. A new module keeps the takeoff's Decimal/rounding policy separable and keeps the earthwork-free boundary visible. |
| Reusing `GoldenProfile` for rounding | Per-unit rule table artifact | CONTEXT forbids it: `GoldenProfile` is "chính sách nền; không dùng làm chính sách cống", and CUL-07 demands per-unit rules. |
| `ReconcileRow` for line results | A phase-local dataclass/dict | CONTEXT: `ReconcileRow` carries nền semantics (station/bvtc_nen/prior_nen_total); borrowing it would carry earthwork meaning into culvert lines. |

**Installation:**

```bash
# none — Phase 11 introduces no new dependency
uv sync          # only if the lockfile drifts; no pyproject.toml change is expected
```

**Version verification:** `uv run python -c "import openpyxl, pymupdf, shapely, ezdxf, pydantic, pytest"` on this machine returns openpyxl 3.1.5, pymupdf 1.28.2, shapely 2.1.2, ezdxf 1.4.4, pydantic 2.13.5, pytest 9.1.1 `[VERIFIED: local probe]`. No package was added, so no registry lookup was required.

## Package Legitimacy Audit

**Not applicable — this phase installs no external packages.** No `pyproject.toml` change is planned; the takeoff is implemented with the standard library plus the already-installed, already-audited stack (`openpyxl`, `pymupdf`, `pydantic`, `mcp`, `pywin32` were each human-approved at their own phase checkpoints and are recorded in `.planning/STATE.md`). Any plan task that proposes adding a dependency contradicts `CLAUDE.md` ("Không cần … dependency mới vì suy đoán") and must stop at a checkpoint.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| *(none)* | — | — | — | — | — | — |

**Packages removed due to `[SLOP]` verdict:** none
**Packages flagged as suspicious `[SUS]`:** none

---

## Architecture Patterns

### System Architecture Diagram

```
                    run.json sources (immutable, sha256-locked)
                                    |
                                    v
   Phase 09/10 evidence stores  ─────────────────────────────────────────┐
   run/culvert/proposals/*.json      (field evidence)                    │
   run/culvert/grids/*.json          (table grids, vector + OCR)         │
   run/culvert/xlsx/{sha8}-{sheet}.json (per-cell, raw/value/formula/cached)
   run/culvert/conventions/{region}.json (unit/decimal/diameter PROPOSAL) │
                                    |                                    │
                       conventions approved? ---- no ---> PENDING (approve convention)
                                    | yes                                │
                       extract approved?      ---- no ---> PENDING (culvert_extract)
                                    | yes                                │
              op_culvert_operand_approve  (culvert_operand gate)          │
                                    |                                    │
                                    v                                    │
   ┌──────────────── run/culvert/operands/{eid}.json ────────────────────┘
   │   {evidence_id, evidence_hash, convention_hash, field_ids[]}
   │            ^ recompute-over-current-content hash (staleness engine)
   └───────────────────────────────┬─────────────────────────────────────
                                   v
   ==================== PHASE 11 (NEW) ====================
                                   |
                    ┌────────------┴-----------┐
                    v                          v
   ┌── takeoff PROPOSE (no ledger row) ──┐   ┌── RULE PROPOSE (no ledger row) ──┐
   │  operand roles -> named formula      │   │  kgm: scan recorded xlsx evidence │
   │  -> line GROUP per component/scope   │   │       for a diameter->kg/m table  │
   │  -> steel lines per mark/variant     │   │  conversion: tấm<->m², per-joint  │
   │  -> joint lines per type/quy cách    │   │  rounding: per unit, per step     │
   │  -> exclusions (observed_out_of_scope)│  │  each with source locator+basis   │
   └───────────────┬──────────────────────┘   └──────────────┬─────────────────┘
                   v                                         v
        run/culvert/takeoff/lines.json              run/culvert/rules/{kind}.json
                   |                                         |
                   └──────────────┬──────────────────────────┘
                                  v
                    PENDING (op_pending lists each undecided gate)
                                  |
                    APPROVE (reviewer + driver; append-only approvals.json)
                    gates: culvert_takeoff:{scope_id} | culvert_rule:{kind}  (kind in kgm|conversion|rounding)
                                  |
                                  v
                    op_culvert_takeoff_compute  (reads ONLY token_valid operands)
                                  |
             ┌────────────────────┴─────────────────────┐
             v                                          v
   rules approved? ---- no ---> PREVIEW: unrounded        yes
             (Decimal strings, "chưa chốt")               |
             v                                          v
   results.json (D-14 preview)              results.json (D-15):
                                            per-line formula+operands+displayed,
                                            total_by_rule vs total_of_displayed,
                                            difference, effective + rule identity
                                            |
             missing kg/m -------> line status missing_mass, LENGTH ONLY, no 0
                                            |
                                  v
                    APPROVE RESULT per component/scope (culvert_takeoff gate)
                    partial approve never completes the culvert and never
                    licenses OFFICIAL (Phase 12 owns export/OFFICIAL)
```

### Recommended Project Structure

```
src/kcs_core/
├── takeoff.py        # NEW: named formulas, operand role binding, lines, rules, Decimal eval, two totals
├── culvert.py        # +1 small function: convention unit edit (the only gap; do not refactor)
├── ops.py            # NEW op_* functions only, in a clearly marked Phase-11 block
├── audit.py          # +2 registrations in _decision_key and _current_hashes
├── profile.py        # reuse as-is (summary_hash, token_valid, official_provenance)
├── result.py         # reuse as-is (write_approvals, _to_dict Decimal-as-string)
└── run.py            # reuse as-is (verify_sources)
src/kcs_cli/main.py   # extend the existing `culvert` subcommand with --takeoff-* / --rule-* actions
src/kcs_mcp/server.py # add culvert_takeoff_* / culvert_rule_* typed tools
tests/
├── test_culvert_takeoff.py   # NEW Wave 0: named RED tests, in-test synthetic fixtures only
└── test_kcs_mcp.py           # EXTEND INTEGRATE_TOOLS + PROPOSAL_APPROVE_NAMES (pinned sets)

run/culvert/
├── takeoff/lines.json         # proposed line groups (D-01..D-04, D-05/D-06, D-09/D-10)
├── takeoff/results.json       # computed lines + rounding preview + two totals (D-14/D-15)
├── takeoff/exclusions.json    # observed_out_of_scope + locator (CUL-08)
└── rules/{kgm,conversion,rounding}.json   # three content-hashed rule tables (D-07, D-12, D-13)
```

### Pattern 1: Operand role binding — a role is approved, never inferred (D-01, D-16)

**What:** Each formula parameter carries `{role, evidence_id, field_id, unit, scope_id, locator}`. A value only becomes an operand when *all four* hold: the evidence is extract-confirmed (`extract_confirmed_fields`), a token-valid `culvert_operand` row covers it (`operand_view` recomputed over current content), the convention row for its region is token-valid, and the **role** was explicitly confirmed by the engineer. The `field_id` alone never implies a role.

**When to use:** every dimension, thickness, count, cutting length, diameter and joint count in the phase.

**Example:**

```python
# Source: src/kcs_core/culvert.py:2661-2699 (operand_view) and :2400-2416
# (extract_confirmed_fields) — reuse verbatim, do not re-implement.
def resolve_operand(run_dir: Path, ref: dict) -> dict:
    """A formula parameter, or an explicit missing/refused state. Never a guess."""
    eid = str(ref["evidence_id"])
    record, kind, _path = culvert.load_evidence(run_dir, eid)      # raises CulvertError
    confirmed = culvert.extract_confirmed_fields(run_dir, eid, record)
    if str(ref["field_id"]) not in confirmed:
        return {"state": "not_extract_confirmed", "evidence_id": eid, "field_id": ref["field_id"]}
    rows = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    view = culvert.operand_view(run_dir, eid, field_ids=[str(ref["field_id"])])
    if not any(
        r.get("gate") == "culvert_operand"
        and str(r.get("evidence_id")) == eid
        and token_valid(r, view)                    # content-hash staleness (MAP-06)
        for r in rows
    ):
        return {"state": "operand_not_approved", "evidence_id": eid}
    return {
        "state": "ok",
        "role": ref["role"],                 # engineer-confirmed, never derived
        "value": _decimal_from_field(record, ref["field_id"]),
        "unit": ref["unit"],
        "locator": _locator_of(record, ref["field_id"]),
    }
```

### Pattern 2: Named formulas as a closed registry over approved roles (CUL-01..03)

**What:** A dict of `name -> (parameter roles, pure Decimal function)`. Observed member shapes become five names, not an expression language:

| Formula name | Parameters (roles) | Observed source shape |
|---|---|---|
| `rect_lwh_n` | length, width, height, member_count | `F9=+C9*D9*E9` (bản nắp/đáy); `F6=+C6*D6*E6*3` (tường thân × 3) |
| `tri_lwh_n` | length, width, height, corner_count | `F7=+D7*E7/2*C7*4` (4 góc vát 300×300) |
| `len_area` | length, area | `F17=+C17*E17` with `E17=(0.5+0.7)*0.35/2` (chân khay) |
| `group_count` | unit_volume, count | `H5=+F5*G5` (KL 1CK × số đốt) — **this is the only legitimate use of a count multiplier** |
| `sum_parts` | parts[] | `F4=SUBTOTAL(9,F5:F7)`, `F12=SUM(F5:F6)` — the group rollup (D-03) |

Every count multiplier is an **explicit named parameter bound to an approved operand**; nothing multiplies implicitly. The “cả 2 đầu” note is stored as a `note` field on the line and never produces a factor (D-04).

**Anti-pattern:** parsing Excel formula text at compute time to derive the formula. `cell_record` already stores `operands` (Tokenizer RANGE tokens) as *provenance for the source cell* [VERIFIED: src/kcs_core/culvert.py:1912-1919]; that is a locator aid, not the takeoff formula. The takeoff formula is the engineer-confirmed named formula.

### Pattern 3: Rule tables are content-hashed artifacts with their own gate (D-07, D-12, D-13)

**What:** `run/culvert/rules/{kgm,conversion,rounding}.json`, each `{kind, version, source_locators[], rules[], basis, examples[], status}`. `status` starts `proposed`; approval appends a `culvert_rule:{kind}` row whose `summary_hash` is `summary_hash(rules_json)`. Because `token_valid` recomputes over current content, editing a rule table stale-dates its own approval and therefore every dependent line — exactly the D-12 "xét lại quyết định phụ thuộc" contract, for free.

`rounding.json` shape (per unit **and** per step; D-13 forbids one global 2-dp):

```json
{
  "kind": "rounding",
  "version": "proposed-1",
  "rules": [
    {"unit": "m3", "step": "line",   "places": 3, "mode": "ROUND_HALF_UP",
     "basis": {"sheet": "KL.BT C30 Thân cống", "address": "F5", "note": "cell number_format observed as #,##0.000 — display only, engineer decides"},
     "examples": [{"raw": "65.136", "rounded": "65.136"}]},
    {"unit": "m",  "step": "line",   "places": 2, "mode": "ROUND_HALF_UP", "basis": {"..." : "..."}},
    {"unit": "kg", "step": "line",   "places": 2, "mode": "ROUND_HALF_UP", "basis": {"..." : "..."}},
    {"unit": "tan","step": "total",  "places": 2, "mode": "ROUND_HALF_UP", "basis": {"..." : "..."}},
    {"unit": "purchase", "step": "order", "places": 0, "mode": "ROUND_UP", "basis": {"..." : "..."}}
  ]
}
```

Each rule needs a locator basis and at least one worked example that the engineer can check; where the evidence yields no basis, the rule stays absent and the checkpoint asks (D-13: "Chưa đủ căn cứ thì hỏi tại checkpoint thực").

### Pattern 4: Two totals, always shown (D-15)

**What:** `results.json` carries

```json
{
  "total_by_rule":      {"value": "<Decimal string>", "rule": "line-sum-then-round"},
  "total_of_displayed": {"value": "<Decimal string>", "rule": "sum-of-rounded-lines"},
  "difference":         "<Decimal string>",
  "effective":          "total_by_rule"
}
```

The difference is displayed, never hidden, never patched with a compensating line, and the pair is **not** a substitute for Phase 12's BVTC-vs-takeoff reconciliation.

### Pattern 5: Missing is a state, not a zero (CUL-05, CUL-08, D-07, D-14)

**What:** Line status is a closed vocabulary. Recommended set derived from the locked decisions:

| Status | Meaning | Effect |
|---|---|---|
| `ok` | all operands approved, formula confirmed, rule approved, mass table bound | compute, display, may be summed |
| `preview_unrounded` | operands + formula good, rounding rule still pending | Decimal shown, flagged "chưa chốt" (D-14); not final |
| `missing_mass` | length computable, no approved kg/m row for that diameter | length only, explicit limitation, **no kg/tấn, no 0** (CUL-05) |
| `missing_operand` | a required role has no approved operand | line stays pending, excluded from totals (never 0) |
| `conflict` | `conflict_state(group).disagrees` is true | line blocked, both values stay stored (D-16) |
| `observed_out_of_scope` | recognised but outside v1.1 | listed with locator, never summed (CUL-08) |
| `adjustment_note` | a workbook literal/note row (fudge/điều chỉnh) | surfaced as a note with locator, never geometry |

### Anti-Patterns to Avoid

- **Using a cached workbook total as the culvert formula.** CUL-01 forbids it, and the live workbook proves why: `KL.BT C8 Lót móng!F13=32.038360000000004 [=F6+F12]` sums a per-1CK column into a total column while `H13=76.40636 [=H6+H12]` is the real total for the same material.
- **Auto-doubling on a "cả 2 đầu" note.** The note is text in a `Ghi chú` cell (`J17`, `J18`); the detail sheet is `hạ lưu` only.
- **Treating `_Chuan.xlsx` as authority.** CONTEXT: "`_Chuan` không là thẩm quyền".
- **Reusing `GoldenProfile` / AEA / `ReconcileRow`.** They carry earthwork semantics.
- **Splitting a takeoff line into parent + detail rows and summing both.** D-03: explain parts without double counting.
- **Deriving a role from a `field_id`, a scope label, or a column header.** D-01 forbids it.
- **Letting `SCOPE_COMPONENTS`' `lining` bucket stand for a material.** C16 gia cố, C8 lót and đá dăm đệm all sit under "lining" keywords but are three different materials with different thicknesses.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Deciding whether an approval is still valid | A new validity check | `profile.token_valid(row, current_payload)` + `summary_hash` | Already implements the content-hash staleness contract (MAP-06); a second implementation is how stale tokens get licensed. |
| Which evidence fields may be operands | A new "approved fields" scan | `culvert.extract_confirmed_fields` + `culvert.operand_view` | Handles the D-14 distinction between "extract approved" and "operand approved", including post-hoc widening refusal. |
| Conflict detection | A diff helper | `culvert.conflict_state(run_dir, group_id)` | Already returns `{members, disagrees, reasons}` across PDF proposals *and* XLSX cells. |
| Finding the evidence record behind an id | Parsing the id / filename | `culvert.load_evidence(run_dir, id) -> (record, kind, path)` | The id space is shared across field/grid/cell and the resolver refuses to guess (T-09-03). |
| Reading raw/value/formula/cached from a workbook | `openpyxl` in takeoff | `culvert.read_xlsx_evidence` + `culvert.cell_record` | Distinguishes the four representations and attaches `issue` values (`no_numeric_cache`, `external_ref_unverified`, `formula_unclear`, `array_formula`). |
| Hashing a payload for approval | `json.dumps` + `hashlib` inline | `profile.summary_hash` | Canonical `sort_keys=True, ensure_ascii=False`; a second hash form silently breaks every `token_valid`. |
| Writing an approval row | Appending to a list yourself | `result.write_approvals` + `profile.official_provenance` | `_to_dict` serializes Decimal as strings; `official_provenance` refuses unobserved `human_confirmed=True`. |
| Envelope / exit codes | New result dicts | `ops.envelope` / `ops.exit_code` | The D-10 five-key contract CLI, MCP and tests all assert (`ENVELOPE_KEYS`). |
| Refusing an anonymous reviewer | A string check | `ops._official_reviewer_error` | Already refuses missing/empty/`"human"`. |
| Path safety for new artifact stores | `os.path.join` | `pdfimg.require_run_artifact` + `pdfimg._valid_section_name` | Verifies the run is active and the path resolves under the run dir. |
| Source immutability | A re-hash helper | `run.verify_sources` | The only sanctioned mutation of `run.json` (lock); never re-baselines. |
| Unit conversion / kg/m values | A hard-coded table or a derived formula | An engineer-approved rule table with source + version | CONTEXT explicitly refuses "một bảng TCVN suy đoán" and "hằng số nghiệp vụ để hoàn tất ca mẫu". |
| Rounding | `builtin round()` or a global 2-dp constant | Per-unit rule table + `Decimal.quantize(exp, rounding=MODE)` | `round(2.675, 2)` returns `2.67` (float) while `Decimal("2.675").quantize(..., ROUND_HALF_UP)` returns `2.68` `[VERIFIED: local probe]`; a single global constant is exactly what CUL-07 forbids. |

**Key insight:** the hard part of this phase is not arithmetic — it is *provenance discipline*. Every helper that decides "is this number allowed to be used?" already exists in the repo; the plan's value is in wiring them together and refusing to compute when any link is missing.

---

## Common Pitfalls

### Pitfall 1: A workbook's cached total becomes the culvert formula
**What goes wrong:** The tool reads `KL.BT C8 Lót móng!F13` (a `SUM` over a per-1CK column) and reports 32.04 m³ for C8 lót, or reads `TH.KL Bê tông!F12` (BVTC 1043.15) as the takeoff C30 number.
**Why it happens:** `cell_record` faithfully stores the cached value of a formula cell; using it as a *formula* is a different act.
**How to avoid:** Cached values are only ever **operands of a named formula** or **corroboration for Phase 12 reconciliation** — never a line result. A test must assert that a line's `formula` is one of the named formulas and its operands are all `role`-bearing, not a single cell reference.
**Warning signs:** a line whose operands list has length 1 and whose formula is `cell_value`; any line result equal to a `TH.KL` `F`-column value.
**Evidence:** `[VERIFIED: read-only workbook dump]` `KL.BT C8 Lót móng!F13=32.038360000000004 [=F6+F12]`, `H13=76.40636 [=H6+H12]`.

### Pitfall 2: File-level or sheet-level identity taken as component identity
**What goes wrong:** `templates/betong-cong-km122+000/02 Khoi luong CH KM122+000 (1).xlsx` carries a sheet `KL BT.C30 thân cống` whose own title row reads `KHỐI LƯỢNG BT C30 THÂN CỐNG HỘP 2X(2X2)M KM122+200` — a **different culvert** — beside KM122+000 steel and joint sheets. `KL mối nối!C4` also reads `Cống 2x2x2 Km122+000`.
**Why it happens:** workbooks are assembled by copying sheets between projects.
**How to avoid:** identity is per **section/material block**, resolved through approved `scope.json` components plus an explicit engineer confirmation; `_foreign_token` (`_FOREIGN_MARKERS = ("dg122", "2x2x2")`, `[VERIFIED: src/kcs_core/culvert.py:40]`) already flags the shape and `propose_scope` copies it into `suspect[]` instead of dropping it `[VERIFIED: src/kcs_core/culvert.py:1623-1630]`. A takeoff line must carry the scope/component identity it came from, and a foreign-marked block must never feed a KM122+000 total.
**Warning signs:** a line whose only scope basis is a filename or a sheet name.

### Pitfall 3: "cả 2 đầu" silently doubled (or silently halved)
**What goes wrong:** C25 tường cánh is computed hạ lưu only (8.15 m³) and the engineer's `cả 2 đầu` note (16.30 m³) is applied as ×2; or the one-end number is reported as the whole culvert.
**Why it happens:** the note lives in a `Ghi chú` cell next to a one-end number and reads like an instruction.
**How to avoid:** D-04 — thượng lưu and hạ lưu are **two separate line items**, each with its own scope and operands; the note is stored as `note` text with its locator. If only one end has approved operands, the other end is `missing_operand` and stays pending. `móng giật cấp C25` is `observed_out_of_scope`, never added.
**Warning signs:** any code path that multiplies by 2 from a text match; a C25 total equal to exactly twice a single detail row.

### Pitfall 4: The convention table cannot express the units the phase needs
**What goes wrong:** the engineer approves "conventions" and still cannot say a column is `m³`, `kg`, `tấn`, `lít`, `Tấm` or `Cái`; the takeoff then either guesses the unit or blocks forever.
**Why it happens:** `_convention_columns` proposes only `mm`, `m`, else `unknown` — `if str(unit_raw or "").strip() in ("mm", "m"): ... else: unit = "unknown"  # only the engineer widens this (D-13)` `[VERIFIED: src/kcs_core/culvert.py:2581-2584]` — and `approve_conventions` does not rewrite the stored table `[VERIFIED: src/kcs_core/culvert.py:2632-2636]`, so **no op exists to widen it**.
**How to avoid:** add exactly one small function to `kcs_core.culvert` (a validated `set_convention_units(run_dir, region_id, units)` that rewrites the stored table and returns a before/after preview, mirroring `edit_fields`/`apply_batch_edits`). The rewrite stale-dates the `culvert_convention` token, which forces re-approval — the correct MAP-06 behaviour. Also extend `_propose_column`'s unit proposal to *propose* from the observed unit row more broadly (still a proposal, still `unknown` when unsure).
**Warning signs:** a plan task that adds `m³` support by hard-coding a default unit in the takeoff module.

### Pitfall 5: `_UNIT_TOKENS` is silently shadowed
**What goes wrong:** a table whose unit row reads `m³`, `tấn`, `cai`, `bộ` is not recognised as a unit row (or vice versa, depending on the intended set).
**Why it happens:** the name is bound twice at module level. `culvert.py:54` defines a **set** `_UNIT_TOKENS = {"mm", "cm", "m", "km", "kg", "tấn", "t", "m2", "m3", "m²", "m³"}` `[VERIFIED: src/kcs_core/culvert.py:54]`; `culvert.py:785` rebinds it as a **tuple** `_UNIT_TOKENS = ("mm", "cm", "m", "m2", "m3", "kg", "t", "ton", "%", "cai", "cái", "con", "bo", "bộ")` `[VERIFIED: src/kcs_core/culvert.py:785-800]`. The later binding wins, so `_unit_like_row` never sees `m³`, `m²` or `tấn`, but does see `cai`/`bộ`/`%`.
**How to avoid:** treat this as a named, in-scope fix only if the takeoff actually consumes unit-row nomination; otherwise record it and leave it. Do **not** silently "merge" the two lists — that changes existing Phase 09 behaviour and needs its own regression check.
**Warning signs:** a unit-row test that passes on `m3` but fails on `m³`.

### Pitfall 6: Rounding inferred from cell format, or a single global place count
**What goes wrong:** the tool reads `number_format` and applies 3 dp everywhere (C30 detail says `#,##0.000`) or applies the earthwork 2 dp to culvert volumes.
**Why it happens:** `number_format` is cheap to read and *looks* authoritative. D-13 states it proves nothing about the rounding place, mode, or summation order.
**How to avoid:** per-unit, per-step rule table with basis + examples, approved by a `culvert_rule:rounding` gate. Observe formats as *basis candidates* only. Also handle the real `Decimal` trap: `quantize` raises `InvalidOperation` when the result coefficient would exceed the context precision (default 28) — `[VERIFIED: local probe]` `Decimal("123456789012345678901234567890.5").quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)` raised `decimal.InvalidOperation`. Any product of Decimal operands must be bounded, or the computation must raise the precision deliberately and record it.
**Warning signs:** a `round()` call with no `rounding=` argument; a module-level `PLACES` constant used for every unit.

### Pitfall 7: Purchase/procurement numbers leaking into takeoff quantities
**What goes wrong:** steel is reported as `ROUNDUP(total_m / 11.7)` bars, joints as `ROUNDUP(m / 6)`, or the quotation PDF's numbers (Thanh 146, Ống 86, Cái 438, Mét 100, Tấm 12, Kg 183) are treated as the takeoff.
**Why it happens:** the source workbooks mix both (`KL mối nối!L6=ROUNDUP(K6/6,0)`, `KL thép theo FS!O4=IF(L4>=10,ROUNDUP(M4/11.7,0),"")`).
**How to avoid:** Phase 11 computes geometry + mass only. Stock length, offcuts, waste and order rounding belong to DOC-05 (Phase 12) and must be labelled as a different quantity. The `L` column in the joint sheet and the `O` column in the steel sheet are **leads for Phase 12**, never takeoff lines.
**Evidence:** `[VERIFIED: read-only workbook dump + PDF text]`; the quotation PDF `templates/moi-noi/BG 566 - Thanh D25, ống D42, TCS, BCN 25.6.26.pdf` lists quantities that differ from the takeoff entirely.

### Pitfall 8: Fabricating a kg/m table (web values, `d²/162`, or a hard-coded TCVN list)
**What goes wrong:** the tool "helpfully" supplies 0.222/0.395/0.617/… so the steel line always completes.
**Why it happens:** those values match the workbook's own `W4:X17` block, so they look verified.
**How to avoid:** D-07 is explicit — the table must be **found in the engineer-selected document set** and approved with source + version; if absent, the line is `missing_mass` with length only. The `W4:X17` instance in `templates/betong-cong-km122+000/02 Khoi luong CH KM122+000 (1).xlsx` is workbook data, **not** an approved standard `[VERIFIED: read-only workbook dump]`; the plan should use it as the *discovery target* of the kgm proposal, not as a code constant.
**Warning signs:** a literal list of diameter→kg/m pairs in `takeoff.py`; a `7.85` density constant anywhere.

### Pitfall 9: A new approval gate falls through to `areas:confirm`
**What goes wrong:** a `culvert_takeoff` row written with a `section_id` is keyed by `audit._decision_key` as `areas:confirm:{sid}` `[VERIFIED: src/kcs_core/audit.py:379]` (`return f"areas:confirm:{sid}" if sid else "areas:confirm"`), so it classifies `stale` with "no current content hash available" and, worse, is *looked up in the earthwork namespace*.
**How to avoid:** register each new gate in `_decision_key` (a `culvert:takeoff:{id}` / `culvert:rule:{kind}` branch) **and** add the matching entry in `_current_hashes` computed from the persisted artifact. Two small edits; no restructuring. The full culvert audit pack remains Phase 12.
**Warning signs:** a phase-11 token visible in `audit-DRAFT.json` `approvals.history` with `reason: "no current content hash available for this gate"`.

### Pitfall 10: Adding MCP tools without extending the pinned tool surface
**What goes wrong:** the suite fails on `assert names == INTEGRATE_TOOLS` `[VERIFIED: tests/test_kcs_mcp.py:355]`.
**How to avoid:** every new tool is added to `INTEGRATE_TOOLS`, and every propose/approve pair to `PROPOSAL_APPROVE_NAMES` `[VERIFIED: tests/test_kcs_mcp.py:312-337]`, in the same task as the tool. Also extend `p_culvert`'s mutually exclusive action group in `kcs_cli/main.py`.
**Warning signs:** a new `op_*` with no CLI action flag or no MCP tool; a propose op that also approves.

### Pitfall 11: Adjustment rows and fudge literals treated as geometry
**What goes wrong:** `KL.BT C16 Gia cố!F6=0.01` ("Gờ khóa … khớp đúng thiết kế BVTC") and `KL.BT C8 Lót móng!F11=-3.315 [=-3.315]` ("Điều chỉnh theo phạm vi lót thực tế hạ lưu") are summed as computed members.
**How to avoid:** a line whose source cell is a bare literal with no formula and no named-formula shape is `adjustment_note` (surfaced with locator, excluded from the geometric total), and must not become 0 either. Phase 12 owns the decision of how to treat it.
**Evidence:** `[VERIFIED: read-only workbook dump]` both rows quoted above.

### Pitfall 12: `lining` scope bucket mistaken for one material
**What goes wrong:** C16 gia cố, C8 lót and đá dăm đệm are aggregated as one line because they share the `lining` keyword bucket.
**How to avoid:** `SCOPE_COMPONENTS` is an evidence-grouping vocabulary, not a material identity `[VERIFIED: src/kcs_core/culvert.py:27]` — `SCOPE_COMPONENTS = ("body", "headwall", "lining", "joint", "unclassified")`. Takeoff line identity must be `(material, component, scope/end, geometry basis)`. Note that đá dăm đệm in the live workbook sits in the **C8 sheet** under a separate section header, and is **absent** from the `TH.KL` "TỔNG CỘNG KHỐI LƯỢNG BÊ TÔNG CÁC LOẠI" sum — further proof that sheet identity ≠ material identity.

---

## Code Examples

Verified patterns from the existing codebase (read this session; line ranges are the source of truth).

### Envelope contract every new op must return

```python
# Source: src/kcs_core/ops.py:93-116
ENVELOPE_KEYS = ("status", "data", "artifacts", "checkpoints", "errors")
_EXIT_CODES = {"ok": 0, "error": 1}  # paused/blocked -> 2

def envelope(status: str, data=None, artifacts=None, checkpoints=None, errors=None) -> dict:
    """The D-10 envelope: exactly five keys, list fields never None."""
    return {
        "status": status,
        "data": data,
        "artifacts": list(artifacts or []),
        "checkpoints": list(checkpoints or []),
        "errors": list(errors or []),
    }
```

### The existing Phase-09 gate that Phase 11 consumes

```python
# Source: src/kcs_core/ops.py:2152-2165 (docstring) — the contract Phase 11 must honour.
def op_culvert_operand_approve(
    run: str, evidence_id, reviewer=None, field_ids=None, driver: str = "cli"
) -> dict:
    """Approve named fields of one extract-confirmed evidence as operand-eligible
    ...
    The culvert_operand token hashes
    {evidence, convention, field_ids} — distinct from culvert:extract and
    areas:confirm (T-09-07) — and Phase 11 consumes the persisted operand view
    under run/culvert/operands/."""
```

### Content-hashed operand view (staleness engine — reuse, never rebuild)

```python
# Source: src/kcs_core/culvert.py:2677-2699
def operand_view(run_dir: Path, evidence_id: str, field_ids=None) -> dict:
    """... the CURRENT evidence content hash, the CURRENT convention content
    hash and the explicit field list. field_ids=None re-reads the stored view's
    list, so an audit can recompute the hash over today's content and any later
    edit or re-proposal stale-dates the token (MAP-06)."""
    record, kind, path = load_evidence(run_dir, str(evidence_id))
    conv = load_convention(run_dir, str(evidence_id))
    ...
    return {
        "evidence_id": str(evidence_id),
        "evidence_hash": summary_hash(record),
        "convention_hash": summary_hash(conv),
        "field_ids": sorted(str(f) for f in field_ids),
    }
```

### Approval row shape (append-only ledger, official provenance)

```python
# Source: src/kcs_core/culvert.py:2712-2724 (token row) + src/kcs_core/profile.py:93-144
row = {
    "evidence_id": evidence_id,
    "field_ids": list(view.get("field_ids") or []),
    "summary_hash": summary_hash(view),
    "approved": True,
    "gate": "culvert_operand",
    "reviewer": reviewer,
}
row.update(official_provenance("culvert_operand", "culvert_operand_approve", <summary_text>,
                               view, reviewer, driver=driver))
```

A Phase-11 gate row is the same shape with `gate` in
`{"culvert_rule", "culvert_takeoff"}` (`kind` or `scope_id` as the discriminator)
and `summary_hash = summary_hash(<the persisted artifact dict>)`. Reuse
`result.write_approvals` (which serializes Decimal via `_to_dict` to strings) and
`ops._official_reviewer_error` before writing anything.

### Pending surfacing (extend this, do not build a second one)

```python
# Source: src/kcs_core/ops.py:1362-1364
return envelope(
    "paused" if items else "ok", data={"pending_count": len(items), "pending": items}
)
```

Each new undecided gate appends an item of the shape already used at
`ops.py:1335-1342` (`{"gate": ..., "artifact": ..., "action": ...}`) so an
agent-driven flow keeps working unchanged.

### The two audit registrations Phase 11 needs

```python
# Source: src/kcs_core/audit.py:344-386 (_decision_key) — ADD a branch, keep the fall-through last
        if gate == "culvert_convention":
            region = row.get("region_id") or sid
            return f"culvert:convention:{region}" if region else "culvert:convention"
        return f"areas:confirm:{sid}" if sid else "areas:confirm"   # audit.py:379
```

```python
# Source: src/kcs_core/audit.py:389-494 (_current_hashes) — ADD the matching current hash
    operands_dir = run_dir / "culvert" / "operands"
    ...
            current[f"culvert:operand:{eid}"] = summary_hash(view)
```

### Guarded artifact path for the new stores

```python
# Source: src/kcs_core/pdfimg.py:58-71
def require_run_artifact(run_dir: Path, path: Path) -> Path:
    """Hash-guard the recorded sources, then confirm the artifact path resolves
    under the run directory (T-07-04; cad.require_working_dxf shape)."""
    errors: list[str] = []
    status = verify_sources(run_dir)
    if status != "active":
        errors.append(f"run is {status}; refusing to touch run artifacts")
    resolved = Path(path).resolve()
    run_root = Path(run_dir).resolve()
    if not resolved.is_relative_to(run_root):
        errors.append(f"run artifact must live under the run directory: {path}")
```

Pair with `pdfimg._valid_section_name` shape validation on every new id that becomes a
filename component (`[VERIFIED: src/kcs_core/pdfimg.py:389-396]`, as used by
`culvert._operand_view_path` at `culvert.py:2661-2674`).

### Decimal rounding (probe-verified on this machine)

```python
# Probe output (Python 3.12.10, this session):
#   ROUND_HALF_UP   Decimal('1.225') -> 1.23   Decimal('2.675') -> 2.68
#   ROUND_HALF_EVEN Decimal('1.225') -> 1.22   Decimal('2.675') -> 2.68
#   builtin round(2.675, 2) -> 2.67  (float representation trap)
#   Decimal('1' * 30 + '.5').quantize(Decimal('0.01')) -> decimal.InvalidOperation
from decimal import Decimal, ROUND_HALF_UP

def round_for(rule: dict, value: Decimal) -> Decimal:
    """One rule row -> one quantize. The mode comes from the approved table,
    never from a module constant (D-13, CUL-07)."""
    return value.quantize(Decimal(1).scaleb(-int(rule["places"])),
                          rounding=getattr(decimal_module, rule["mode"]))
```

`[CITED: docs.python.org/3/library/decimal.html]` — `quantize` is the only sanctioned
quantizer; `ROUND_HALF_UP` rounds ties away from zero; `round(Decimal, ndigits)` uses the
context mode (default `ROUND_HALF_EVEN`) while `round(x)` with no `ndigits` ignores it; and
*"if the length of the coefficient after the quantize operation would be greater than
precision, then an `InvalidOperation` is signaled."* (default precision 28).

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| One global rounding policy for a whole domain (`GoldenProfile` v1: 2 dp + `ROUND_HALF_UP`) | Per-unit, per-step rule table, content-hashed and approved | Phase 02 for earthwork; Phase 11 for culvert | `[VERIFIED: src/kcs_core/golden.py:11-24]` `version = "v1"` / `places = Decimal("0.01")` — reuse of this class for culvert is forbidden by CONTEXT. |
| Operand = an extracted number | Operand = an extracted number **with an approved role in a named formula** | Phase 09 (extract) → Phase 11 (role) | `[VERIFIED: src/kcs_core/ops.py:2155-2165]` — the operand gate already exists; role confirmation is the Phase-11 addition. |
| kg/m from a standard | kg/m from an approved in-dossier table with source + version | Phase 11 (D-07) | `[CITED: .planning/research/PITFALLS.md § Pitfall 8]` warns against `d²/162`-style derivations. |

**Deprecated/outdated:**
- Using a workbook's cached `SUM` as a quantity: proven unusable in this very source set.
- Treating a `Ghi chú` cell as an instruction: "cả 2 đầu" is a note, not a multiplier.

---

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | A single `takeoff.py` module with one propose/approve pair per rule `kind` plus one line-group propose/approve pair is the smallest artefact set that satisfies D-01…D-16. | Architecture Patterns | Over-built: wasted module/gate surface. Under-built: a locked decision has no approval path. Plans confirmed two gate names (`culvert_rule`+`kind`, `culvert_takeoff`+`scope_id`); kg/m is kind `kgm`, not a fifth `culvert_kgm` gate. |
| A2 | The convention `unit` edit belongs in `kcs_core.culvert` rather than as a takeoff-local sidecar, because the operand gate already requires a token-valid `culvert_convention` row. | Pitfall 4 | A takeoff-local unit override would leave `operand_view`'s `convention_hash` blind to it, so a unit change would not stale-date operand approvals. |
| A3 | Extending `_propose_column`'s unit proposal beyond `{mm, m}` is safe because the field is a proposal and `count: False` stays engineer-controlled. | Pitfall 4 | Could change Phase 09 proposal content and stale-date existing convention tokens in development runs. Verify against `tests/test_culvert_evidence.py` before touching. |
| A4 | Registering the new gates in `audit._decision_key`/`_current_hashes` in Phase 11 (rather than Phase 12) is in scope, since it only prevents misclassification and adds no culvert audit content. | Pitfall 9 | If the planner defers it, Phase-11 tokens appear as `stale`/`areas:confirm` in `audit-DRAFT.json`, which an auditor would read as an earthwork problem. |
| A5 | The `W4:X17` diameter→kg/m block is the intended discovery target for the `kgm` proposal (D-07) but is **not** an approved table. | Pitfall 8 | If treated as approved, the phase ships an unapproved mass table — a direct D-07 violation. |
| A6 | Phase 11 needs no Excel COM, no AutoCAD and no tessdata at compute time; the takeoff reads only persisted run artifacts. | Environment Availability | If a task opens a source workbook directly (instead of the evidence store), it re-introduces read-time mutation risk and breaks the "never open sources" boundary. |

---

## Open Questions (RESOLVED)

1. **How many approval gates should rule tables have — one per kind or one combined?** — RESOLVED
   - What we know: D-07 (kg/m, source + version), D-12 (conversion table with applied-spec list) and D-13 (rounding per unit/step) each describe a separately-reviewed artefact with its own basis.
   - What's unclear: whether the engineer experiences them as one checkpoint or three.
   - Recommendation: three content-hashed artefacts under one `culvert_rule:{kind}` gate **name pattern**, each approved separately, so a kg/m change does not invalidate the rounding approval (D-12's dependency rule). If discuss-phase prefers fewer checkpoints, present all three as one pending batch while keeping three separate hashes.
   - Resolution: Two ledger gate names, three hashed artefacts. `culvert_rule` with field `kind` in {kgm, conversion, rounding} (audit key `culvert:rule:{kind}`) and `culvert_takeoff` with field `scope_id` (audit key `culvert:takeoff:{scope_id}`). No fifth `culvert_kgm` gate — kg/m is kind `kgm` under `culvert_rule` (11-01). Each kind is approved separately so a kg/m edit does not stale rounding (D-12).

2. **Does the "role" confirmation need to be its own ledger row, or does it ride the line-group approval?** — RESOLVED
   - What we know: D-01 requires the role to be explicitly confirmed; D-16 approves "công thức, toán hạng và quy tắc hiện hành" on specific line groups.
   - What's unclear: whether a role change (e.g. a thickness becomes a width) must invalidate a previously approved line group even when the numbers are identical.
   - Recommendation: put roles **inside** the line-group artifact so a role change alters the group's hash and therefore stales its `culvert_takeoff:{scope_id}` token. Fewer rows, and the invalidation is automatic.
   - Resolution: Roles live inside `lines.json` group dicts (11-01 `propose_lines` / `approve_group`). A role change alters that group's `summary_hash` and stales `culvert:takeoff:{scope_id}`. No separate role ledger row.

3. **What is the exact `scope_id` vocabulary for `culvert_takeoff:{scope_id}`?** — RESOLVED
   - What we know: D-16 approves per "cấu kiện/phạm vi"; D-04 splits thượng/hạ lưu for C25/C16.
   - What's unclear: whether the id should follow the existing scope components or a finer `material/end/đốt-group` tuple.
   - Recommendation: derive it from the approved `scope.json` component plus an end/đốt-group discriminator, and record the exact tuple in the artifact; a stable derived id keeps `_decision_key` and `_current_hashes` symmetric. Do not reuse a `pdf-p<page>-` section id.
   - Resolution: `scope_id` is a `_valid_section_name` string `{material}-{component}-{end_or_group}` (e.g. `c30-body-g1`; C25/C16 use `thuong` or `ha` as the end token). Identity is per group, not filename or sheet. Do not reuse `pdf-p` page ids (11-01).

4. **Which cells count as "basis" when proposing the rounding table?** — RESOLVED
   - What we know: formats differ per column/sheet and prove nothing (D-13).
   - What's unclear: what the engineer will accept as a legitimate basis.
   - Recommendation: propose observed `number_format` per (sheet, column, unit) as a **candidate basis** with the raw → rounded examples, mark `unknown` where the column has no numeric data, and require the approval gate. Where no basis exists, the line stays `preview_unrounded`.
   - Resolution: `discover_rounding` (11-01) surveys persisted `run/culvert/xlsx/*.json` (`number_format` plus named `formula`/`cached`) and emits candidate `{unit, step, basis, examples}` rows. Cell format is candidate-only and never selects `places` or `mode`. Caller `--rules` JSON is an override. Empty survey writes proposed `rules: []` and the checkpoint asks; compute stays `preview_unrounded`. Engineer picks `places`/`mode` before or at approve (D-13).

---

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | everything | ✓ | 3.12.10 | — |
| uv | venv/lock/run | ✓ | 0.11.28 | — |
| `decimal` (stdlib) | all quantities | ✓ | 3.12.10 | — |
| openpyxl | reading XLSX evidence (via Phase 09 ops) | ✓ | 3.1.5 | — |
| pymupdf | PDF evidence (via Phase 09 ops only) | ✓ | 1.28.2 | — |
| pydantic | existing models | ✓ | 2.13.5 | — |
| pytest | Wave 0 + phase tests | ✓ | 9.1.1 | — |
| Microsoft Excel + pywin32 | **not required in Phase 11** (export is Phase 12) | ✓ | pywin32 312 | — |
| AutoCAD | not required in Phase 11 | ✓ | — | — |
| tessdata vie/eng | not required in Phase 11 (installed in Phase 10) | ✓ | `%LOCALAPPDATA%/kcs-tool/tessdata` | — |
| shapely / ezdxf | not required in Phase 11 | ✓ | 2.1.2 / 1.4.4 | — |

**Missing dependencies with no fallback:** none.

**Missing dependencies with fallback:** none.

*Skipped:* no external service, CLI tool or database is introduced.

---

## Validation Architecture

`workflow.nyquist_validation` is `true` in `.planning/config.json`, so this section applies.

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 9.1.1 (`[VERIFIED: pyproject.toml:20]` `dev = ["pytest>=8,<10", "ruff>=0.16"]`) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` — `pythonpath = ["src"]`, `addopts = ["--import-mode=importlib"]`, `testpaths = ["tests"]` `[VERIFIED: pyproject.toml:29-36]` |
| Quick run command | `uv run pytest tests/test_culvert_takeoff.py -q` |
| Full suite command | `uv run pytest -q` (baseline this session: **444 tests collected**, 0 errors) |

Markers available: `requires_excel`, `requires_tessdata` `[VERIFIED: pyproject.toml:33-36]`. Phase 11 tests need **neither** — the takeoff is pure compute over synthetic run artifacts, which keeps the phase gate fast and host-free.

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|--------------|
| CUL-01 | A C30 line carries a named formula + role-bearing operands; a cached workbook total is refused as a formula | unit | `uv run pytest tests/test_culvert_takeoff.py::test_cul01_named_formula_roles -x` | ❌ Wave 0 |
| CUL-01 | Identical đốt groups collapse to one line × count with a mã-đốt list; different geometry splits (D-02) | unit | `...::test_cul01_dot_grouping_splits_on_geometry -x` | ❌ Wave 0 |
| CUL-01 | Explanation parts are not summed a second time into the group total (D-03) | unit | `...::test_cul01_parts_not_double_counted -x` | ❌ Wave 0 |
| CUL-02 | "cả 2 đầu" note never produces a multiplier; thượng/hạ lưu are separate items (D-04) | unit | `...::test_cul02_both_ends_note_is_not_a_factor -x` | ❌ Wave 0 |
| CUL-02 | A single-end-approved C25 leaves the other end pending, not doubled and not zero | unit | `...::test_cul02_one_end_missing_stays_pending -x` | ❌ Wave 0 |
| CUL-03 | C8 lót and đá dăm đệm are separate material lines with m³ formulas, even from one sheet | unit | `...::test_cul03_materials_separate_by_identity -x` | ❌ Wave 0 |
| CUL-04 | Steel length = count × cutting_length × n_ck, per mark per component; multi-variant splits into sub-lines (D-05/D-06) | unit | `...::test_cul04_steel_length_and_variant_split -x` | ❌ Wave 0 |
| CUL-04 | No laps/hooks/waste/stock are ever added | unit | `...::test_cul04_no_lap_or_waste_inference -x` | ❌ Wave 0 |
| CUL-05 | With an approved kg/m table: kg = length × kg/m, tấn displayed at summary | unit | `...::test_cul05_mass_with_approved_table -x` | ❌ Wave 0 |
| CUL-05 | Without one: status `missing_mass`, length only, no kg, no 0 | unit | `...::test_cul05_missing_table_reports_missing_mass -x` | ❌ Wave 0 |
| CUL-06 | Joint lines keep the source unit verbatim; conversion only with an approved rule, shown on the same row (D-10/D-11) | unit | `...::test_cul06_joint_native_units_and_conversion -x` | ❌ Wave 0 |
| CUL-06 | Purchase/stock quantities never replace the takeoff quantity | unit | `...::test_cul06_purchase_qty_is_not_takeoff -x` | ❌ Wave 0 |
| CUL-07 | Per-unit rules: two different units produce two different rounded displays; Decimal JSON strings preserved | unit | `...::test_cul07_per_unit_rounding_rules -x` | ❌ Wave 0 |
| CUL-07 | Unapproved rounding rule ⇒ `preview_unrounded` with unrounded Decimal visible (D-14) | unit | `...::test_cul07_preview_unrounded_when_rule_pending -x` | ❌ Wave 0 |
| CUL-07 | Diverge two totals + difference, `effective` named (D-15) | unit | `...::test_cul07_two_totals_and_difference -x` | ❌ Wave 0 |
| CUL-08 | M100 / móng giật cấp / foreign identity appear as `observed_out_of_scope` with a locator and are never summed | unit | `...::test_cul08_exclusions_are_not_zero_and_not_summed -x` | ❌ Wave 0 |
| CUL-08 | A workbook adjustment literal surfaces with a locator, never as geometry and never as 0 | unit | `...::test_cul08_adjustment_note_not_geometry -x` | ❌ Wave 0 |
| MAP-06 | Editing an operand / rule invalidates the dependent line-group approval | integration | `...::test_stale_token_invalidates_dependent_lines -x` | ❌ Wave 0 |
| MAP-06 | New gates classify `effective`/`stale` in `audit-classify_decisions`, not `areas:confirm` | integration | `...::test_new_gates_classify_in_audit -x` | ❌ Wave 0 |
| RUN-02 | CLI and MCP return the same envelope for each new op | parity | `uv run pytest tests/test_kcs_mcp.py::test_parity_culvert_takeoff -x` | ❌ Wave 0 |
| RUN-02 | Tool surface exactly equals `INTEGRATE_TOOLS` after extension | contract | `uv run pytest tests/test_kcs_mcp.py::test_typed_tools_not_dispatcher -x` | ✅ (extend the sets) |
| BASE-01 | Golden K95/K98 regression untouched | regression | `uv run pytest -q` (full suite; goldens byte-identical) | ✅ |

### Sampling Rate

- **Per task commit:** `uv run pytest tests/test_culvert_takeoff.py -q`
- **Per wave merge:** `uv run pytest -q` (full suite, currently 444 collected)
- **Phase gate:** full suite green **and** `tests/golden/` shows zero phase commits before `/gsd-verify-work` (BASE-01 regression contract)

### Wave 0 Gaps

- [ ] `tests/test_culvert_takeoff.py` — all CUL-01..08 + MAP-06 + audit-classification tests above; imports of `kcs_core.takeoff` and the new `op_*` live **inside test bodies** so collection succeeds while the module is RED (the Phase 09/10 Wave 0 convention, `[VERIFIED: tests/test_culvert_evidence.py:5-12]`).
- [ ] In-test synthetic fixtures only. Build run dirs with `kcs_core.run.start_run` and write evidence JSON directly; **never** use `templates/` as expected answers (`[VERIFIED: tests/test_culvert_evidence.py:12-13]` "live templates/ files are never expected answers (D-16)").
- [ ] Extend `tests/test_kcs_mcp.py`'s `INTEGRATE_TOOLS` `[VERIFIED: tests/test_kcs_mcp.py:270-310]` and `PROPOSAL_APPROVE_NAMES` `[VERIFIED: tests/test_kcs_mcp.py:312-337]`.
- [ ] Optional shared helpers in `tests/conftest.py` (currently only earthwork/geometry fixtures) for building a synthetic culvert run — one small helper, no fixture framework.
- [ ] Framework install: none — pytest 9.1.1 already installed.

---

## Security Domain

`workflow.security_enforcement` is `true`, ASVS level 1 in `.planning/config.json`. This phase is local-only compute over already-recorded artifacts; the applicable surface is narrow and mostly already mitigated.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | No user accounts; local single-machine tool. |
| V3 Session Management | no | No sessions; each op is a stateless call over a run directory. |
| V4 Access Control | no | OS filesystem permissions are the only boundary. |
| V5 Input Validation | **yes** | All ids entering filenames go through `pdfimg._valid_section_name` + `pdfimg.require_run_artifact` `[VERIFIED: src/kcs_core/pdfimg.py:58-71]` (the pattern `culvert._operand_view_path` already follows, `[VERIFIED: src/kcs_core/culvert.py:2661-2674]`). Numeric operands are parsed with `Decimal(str)` only — never `float()`. `argparse` `choices=` for closed vocabularies (formula name, rule kind, unit, status). |
| V6 Cryptography | no new | `hashlib.sha256` via `profile.summary_hash` and `run.sha256_file`; never hand-rolled. |
| V12 Files and Resources | **yes** | New artifacts live under `run/culvert/…`; `verify_sources` runs before any write; sources are read-only; no output overwrites a source or a previously accepted output. |
| V14 Data Protection | no | No PII, no network, no upload of drawings. |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|----------------------|
| Path traversal via a crafted `evidence_id` / `region_id` / rule `kind` used as a filename | Tampering | `_valid_section_name` refuses `/`, `\`, `.`, `..` before any path is built; `require_run_artifact` asserts containment under the run dir. New stores must reuse both, not invent a third guard. |
| Stale approval licensing new content (MAP-06) | Tampering / Repudiation | `token_valid(row, current_payload)` recomputes `summary_hash` over content on disk. Any rewrite of an operand or rule artifact must go through a function that returns a before/after preview so the invalidation is visible. |
| Agent-authored reviewer treated as human sign-off (MAP-07, D-01) | Spoofing | `ops._official_reviewer_error` rejects missing/empty/`"human"`; `profile.official_provenance` refuses `human_confirmed=True` unless the mechanism is `elicitation` with an `accept` action plus message hash and timestamp. Never set `human_evidence` in takeoff code. |
| Numeric parse DoS / silent precision loss | Tampering | `Decimal(str(value))` only; `quantize` raises `InvalidOperation` when the coefficient exceeds context precision — catch it and surface a named error, never swallow. Reject exponent-shaped junk in operand text (`_NUMERIC` at `[VERIFIED: src/kcs_core/culvert.py:42]`). |
| Silent unit confusion (mm vs m vs m³) inflating a quantity by 10³/10⁶/10⁹ | Tampering | The convention gate + `culvert_rule` unit rules are the control. A line whose operand unit has no approved rule must not compute. |
| A missing value silently becoming 0 and inflating a total | Tampering | Closed status vocabulary (**Pattern 5**); totals exclude non-`ok` lines and expose the pending list. |
| Reading a source workbook with `openpyxl.save()` / opening it in Excel | Tampering / DoS | Phase 11 performs **no** workbook write and no Excel COM. Reading goes through `read_xlsx_evidence` only. This is the existing project-level control (`CLAUDE.md`), restated because takeoff is the first phase that reads quantity workbooks heavily. |

---

## Sources

### Primary (HIGH confidence)
- **In-repo code read this session** — `src/kcs_core/culvert.py:27,40,44-58,782-820,1608-1662,1871-1942,2342-2476,2512-2658,2661-2737`; `src/kcs_core/ops.py:93-146,1162-1364,2070-2146,2152-2257`; `src/kcs_core/profile.py:86-144,147-153`; `src/kcs_core/result.py:1-13,211-222`; `src/kcs_core/run.py:186-219`; `src/kcs_core/audit.py:17-30,344-386,389-494,497-545`; `src/kcs_core/golden.py:11-24`; `src/kcs_core/pdfimg.py:53-71,389-396`; `src/kcs_core/reconcile.py:28-56`; `src/kcs_cli/main.py:343-426,797-994`; `src/kcs_mcp/server.py:700-742`; `tests/test_culvert_evidence.py:1-80`; `tests/test_kcs_mcp.py:270-386`; `tests/conftest.py`; `pyproject.toml`; `.planning/config.json`; `.planning/ROADMAP.md`; `.planning/REQUIREMENTS.md`; `.planning/STATE.md`; `.planning/phases/11-culvert-takeoff/11-CONTEXT.md`.
- **Read-only local probes run this session** — `uv run python` dependency probe (openpyxl 3.1.5, pymupdf 1.28.2, shapely 2.1.2, ezdxf 1.4.4, pydantic 2.13.5, pytest 9.1.1, Python 3.12.10, uv 0.11.28); `uv run pytest --collect-only` → 444 tests; `Decimal` quantize probe (`ROUND_HALF_UP`/`ROUND_HALF_EVEN`/`InvalidOperation`).
- **Read-only survey of the development source set** (openpyxl `data_only=True/False`, `pymupdf.get_text()`) — `templates/betong-cong-km122+000/02 Khoi luong Be tong CH KM122+000_Chuan.xlsx` (sheets `TH.KL Bê tông`, `KL.BT C30 Thân cống`, `KL.BT C25 Đầu cống`, `KL.BT C16 Gia cố`, `KL.BT C8 Lót móng`, `Đơn đặt hàng Bê tông`); `.../02 Khoi luong CH KM122+000 (1).xlsx` (sheets `KL thép theo FS`, `KL mối nối`, `KL BT.C30 thân cống`); `templates/moi-noi/02 Khoi luong moi noi CH KM122+000.xlsx` (+ `_Chuan`); `.../BG 566 - Thanh D25, ống D42, TCS, BCN 25.6.26.pdf`. **No file was modified; nothing was executed against Excel/AutoCAD.** All numbers quoted from these files are *observed leads*, explicitly not approved values (per CONTEXT canonical_refs).

### Secondary (MEDIUM confidence)
- `docs.python.org/3/library/decimal.html` — quantize semantics, rounding-mode table, `InvalidOperation` on excess precision, `round()` interaction. Classified MEDIUM by `gsd-tools query classify-confidence --provider context7`; the seam's `context7` provider was preferred by `query research-plan` but the Context7 MCP tools are unavailable in this session, so the official docs page was fetched directly and every claim re-confirmed by a local probe.
- `.planning/research/FEATURES.md` § `C. Culvert quantities` (TS-CUL-01..10) and `.planning/research/PITFALLS.md` § Pitfalls 5, 7, 8, 9 — formula and failure-mode leads; treated as **leads to re-check against current sources**, per the CONTEXT instruction that current requirements/decisions win over historical research. Items re-checked and confirmed this session: the `#,##0.000`-style formats, the `KL mối nối` sheet shape, the `W4:X17` kg/m block, the C16 0.01 / C8 −3.315 adjustment rows, the `cả 2 đầu` notes.

### Tertiary (LOW confidence)
- None material. No web search was used for any business value (D-07 forbids sourcing a kg/m table externally, so none was attempted).

---

## Metadata

**Confidence breakdown:**
- Standard stack: **HIGH** — zero new dependencies; every version confirmed by a local probe and by `pyproject.toml`.
- Architecture / integration points: **HIGH** for what the existing code does (every claim carries a file:line and a verbatim quote read this session); **MEDIUM** for the recommended new artifact/gate shape, which is a planning choice under Claude's Discretion (see Assumptions A1–A4).
- Domain/source structure: **HIGH** for observed shapes (read-only dumps); **explicitly NOT** authority for any number, formula value or rule — CONTEXT states observed numbers/formulas are not approved.
- Pitfalls: **HIGH** — each pitfall is anchored either in a file:line fact or in a probe/read-only observation reproduced in this document.

**Research date:** 2026-09-16
**Valid until:** stable — 30 days (no external dependency, no fast-moving API surface; the phase is bounded by frozen in-repo sources and locked decisions).
