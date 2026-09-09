# Phase 8: Carryover Gates and AGY Tracer - Context

**Gathered:** 2026-09-09
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 08 mở v1.1 bằng việc giữ regression K95/K98, tái kiểm tra và xử lý các lỗi calibration/hình học PDF nền còn đúng trên mã hiện hành, hoàn tất buổi UAT D-16 có kỹ sư duyệt, và chạy tracer nhỏ từ AGY thật qua KCS MCP tới checkpoint. Yêu cầu chủ trì: `BASE-01`, `PDF-01`, `UAT-01`, `AGY-01`, `MAP-07`.

Bằng chứng duyệt phải gắn nội dung/hash với hành động người thật; tên reviewer, driver hoặc token do agent tự truyền không chứng minh con người đã quyết định. Duyệt context này chỉ khóa lựa chọn triển khai, không duyệt mốc, hình học, số đối chiếu hoặc nghiệm thu. Thiếu sign-off thật thì UAT-01 và Phase 08 vẫn chưa hoàn thành (`human_needed`); có tracer hoặc ghi trạng thái chờ không thay cho tiêu chí nghiệm thu.

Không triển khai bóc khối lượng cống, trích bảng vector/XLSX cống, OCR scan rõ, bộ xuất cống hoặc E2E cống đầy đủ ở phase này. Các phần đó thuộc Phase 09–13. Không thêm web app, kernel số lượng thứ hai, nested MCP, cloud OCR, hay tự động hóa batch cả đợt. Hồ sơ v1 được giữ nguyên làm lịch sử, không sửa lại để ghi passed.

</domain>

<decisions>
## Implementation Decisions

### Thao tác duyệt thật
- **D-01:** Người dùng xem tóm tắt/overlay và trực tiếp xác nhận từng checkpoint trong AGY. Chỉ ghi nhận là human approval khi bằng chứng xác minh được hành động của người dùng gắn với đúng nội dung được hiển thị; agent tự gọi `approve` hoặc điền reviewer không đủ. Giữ hai bước calibration rồi geometry đã chốt ở Phase 07.
- **D-02:** Nếu AGY đang cài không cung cấp bằng chứng đủ để xác minh hành động người, giữ `human_needed` và nêu rõ khả năng còn thiếu. Không tự chuyển sang CLI, hộp thoại hay bước xác nhận cục bộ khác. Đây là lựa chọn giữ chờ, không phải cho phép hạ chuẩn MAP-07 hoặc đóng Phase 08. Khả năng host và cách xác minh là việc phải nghiên cứu/kiểm chứng, chưa được coi là đã có.
- **D-03:** Sau một quyết định hợp lệ, AGY tự tiếp tục những bước đọc/kiểm tra/tính đã đủ điều kiện đến checkpoint kế tiếp rồi dừng. Không yêu cầu lệnh “tiếp tục” ở mọi bước nội bộ; cũng không suy rộng duyệt calibration thành duyệt geometry, số liệu hay đầu ra. Giới hạn ca tracer ở D-09 vẫn được tôn trọng.
- **D-04:** Khi người dùng từ chối, ghi nhận quyết định, mở ngay bước hỏi phần cần sửa và tiếp nhận chỉnh sửa. Không tự suy đoán sửa gì; tạo preview mới và yêu cầu quyết định mới. Từ chối không biến thành đồng ý sau một lần tự chạy lại.

### Buổi kiểm tra D-16
- **D-05:** Kiểm tra bộ DWG/PDF/raster cũ trước. Chỉ tái dùng phần xác minh được cùng mặt cắt, cùng loại và phạm vi hình học; không kế thừa sign-off cũ. Thiếu vùng/mốc thì xuất artifact mới từ bản sao DWG, giữ nguyên nguồn và lịch sử. Không dựng ca mới không liên quan chỉ để dễ đạt.
- **D-06:** Trình DWG tham chiếu, PDF và raster cạnh nhau trong bộ preview, cùng bảng tỷ lệ ngang/đứng, tim, cao độ, loại/phạm vi và số đối chiếu. Giữ nền bản vẽ/ảnh gốc dưới overlay và đánh dấu rõ phần chưa xác nhận; không thay bằng một bản vẽ sạch mất nguồn.
- **D-07:** Ưu tiên **Km30+660** làm ca bắt đầu, có điều kiện kiểm tra đủ vùng/mốc và đối chứng DWG cùng loại/phạm vi. Calibration lịch sử ghi Km30+660 dù tên file là `plot-30620.pdf`; tên file không quyết định identity. Lựa chọn ca này không chấp thuận tọa độ, scale, tim, datum, hình học hoặc số đo cũ. Nếu điều kiện không đạt, báo thiếu và chuẩn bị bằng chứng phù hợp; không tự nhận một cọc khác là đã được chọn.
- **D-08:** Khi lệch số, dẫn người dùng kiểm hình học trước: vùng/đường/mốc, identity, loại/phạm vi và calibration; sau đó truy diện tích, công thức, làm tròn. Vẫn giữ bảng đầy đủ các sai khác. Không tự coi chênh lệch là lỗi AEA, không sửa hình học cho khớp một tổng mong muốn. Kỹ sư phải thực sự kiểm và xác nhận các nguồn; một số khớp không tự sinh sign-off.

### Luồng AGY đầu tiên
- **D-09:** Ca tracer nhỏ dùng lại đường PDF nền của D-16: khám phá tool thật → tạo run → kiểm hash/đọc trang → đề xuất calibration → dừng ở checkpoint chờ người quyết định. Không yêu cầu tracer riêng đi qua geometry hoặc xuất cống; phần kiểm hình học đầy đủ tiếp tục trong D-16. Giới hạn ca thử không miễn chứng minh hành động người thật cho MAP-07/UAT-01.
- **D-10:** Điểm vào mong muốn là **một yêu cầu nghiệp vụ bằng tiếng Việt**, kèm đường dẫn nguồn/run. AGY chọn và gọi các tool riêng hiện có; chỉ hỏi thông tin thực sự thiếu, vẫn để người dùng chọn/xác nhận trang, vùng, station và mốc theo hợp đồng Phase 07. Không thêm một tool “làm tất cả”, không tính lại trong AGY và không âm thầm duyệt thay người.
- **D-11:** Bộ bằng chứng tracer gồm log/kết quả có nguồn gốc từ AGY thật và vài ảnh chụp các mốc khám phá tool, nhận checkpoint, hành động người. Chỉ lưu phần liên quan cục bộ. Ảnh chụp, bản tóm tắt do agent viết hay nhãn `driver=mcp` không thay bằng chứng duyệt gắn nội dung hoặc chứng minh host. Không nhúng toàn bộ chat vào `audit.json`; giữ tham chiếu bằng chứng và các snapshot quyết định cần thiết theo Phase 06.
- **D-12:** Khi phiên gián đoạn, tiếp **đúng run người dùng chỉ định**: kiểm lại hash nguồn và hiệu lực quyết định, rồi hiển thị checkpoint đang chờ. Tái dùng phần còn hợp lệ, không tự tạo run mới hoặc hiểu việc mở lại là chấp thuận. Nguồn đổi/mất vẫn khóa theo hash gốc, không re-baseline để tiếp tục.

### Gỡ vướng PDF nền
- **D-13:** Trình hướng dẫn từng lỗi: nêu lỗi cần xử lý trước, đúng mặt cắt/mốc/đường và hành động tiếp theo; đồng thời hiển thị số lượng và danh sách các vấn đề còn lại. Không che các lỗi sau bằng thông báo duy nhất hoặc buộc người dùng dò traceback. Định dạng nội bộ vẫn dùng envelope chung.
- **D-14:** Cách sửa chính là người dùng chỉ/mô tả mốc hoặc điểm trên preview. AGY đề xuất tọa độ sửa, công cụ kiểm tra và hiện lại overlay để người dùng kiểm/duyệt. Chưa xác định chắc vị trí thì giữ chờ; không đoán, tự làm trơn/nối đường hoặc tự xác nhận. Không mặc định AGY có sẵn canvas chọn điểm; dùng khả năng đã kiểm chứng của host, không dựng web editor mới.
- **D-15:** Cho kiểm tiếp các mặt cắt khác **đã chọn trong cùng run** khi một mặt cắt còn vướng, nếu chúng không phụ thuộc lỗi đó. Cọc lỗi giữ danh sách vấn đề và trạng thái chưa tính; không loại âm thầm khỏi phạm vi để tạo tổng hay đầu ra chính thức giả đầy đủ. Lỗi hash của một nguồn vẫn chặn mọi bước phụ thuộc nguồn đó. Đây là tiếp tục kiểm có chọn lọc, không mở rộng thành batch processing.
- **D-16:** Sau sửa, hiển thị preview mới đầy đủ, làm nổi điểm/mốc/đường thay đổi và danh sách ngắn trước–sau; chỉ rõ quyết định nào hết hiệu lực và cổng nào cần duyệt lại. Giữ phần không đổi để dễ kiểm. Sửa line chỉ làm lại geometry của phần bị ảnh hưởng khi calibration vẫn nguyên; đổi calibration phải duyệt lại calibration, geometry và vô hiệu kết quả/duyệt đầu ra phụ thuộc theo hash.

### Hợp đồng kế thừa — không mở lại để lựa chọn
- Giữ một `kcs_core` cho CLI/MCP; AGY chỉ điều phối. Business payload dùng Decimal strings và các quy tắc AEA/rounding đã duyệt; không sửa công thức để vượt UAT.
- Hai golden K95 `Km30+620–Km30+800` và K98 `Km30+087–Km30+220` cùng bảo vệ nguồn/approval/XLSM là hợp đồng regression. Phải chạy lại khi thực thi và trước nghiệm thu; không bỏ/tắt/xóa test nền. Capturing context không có nghĩa các test hiện đã chạy hay đạt.
- Đầu vào bất biến, hash gốc không được cập nhật để hợp thức hóa nguồn đổi. DWG qua AutoCAD trên bản sao; XLSM giữ đường Excel COM, không openpyxl save nguồn/template.
- Proposal và approval là thao tác riêng. Giữ summary, canonical payload/hash, reviewer do người nhập, thời gian, driver/version và lịch sử append-only; phân biệt effective/superseded/rejected/stale. Reviewer có thể nhập một lần mỗi run để hiển thị lại, không phải quyền tự duyệt các bước sau.
- Chưa có scale/tim/datum hoặc geometry hợp lệ, còn low confidence hay thiếu duyệt thì không tạo số được chấp thuận hoặc dùng 0 thay dữ liệu thiếu. Golden pass cũng không thay human approval.
- Bằng chứng stdio/test và bằng chứng AGY thật phải phân biệt. Raster twin phục vụ D-16/regression có kiểm soát, không chứng minh độ chính xác OCR trên scan thật hay thay hold-out độc lập của Phase 13.

### Claude's Discretion
- Không có lựa chọn sản phẩm bổ sung được giao tùy ý. Research/planning chọn chi tiết nhỏ nhất phù hợp các quyết định trên: helper/module, tên artifact, schema, cách hiển thị các hàng lỗi và sắp xếp preview.
- Tái sử dụng hash-bound ledgers, shared operations, PDF overlay/point-edit và run-local evidence. Không xây hệ thống đăng nhập/chữ ký, framework workflow hay kernel mới vì suy đoán nhu cầu.
- Xác minh khả năng AGY cung cấp bằng chứng user action và nguồn host trước khi chọn cơ chế. Không coi một chuỗi tên, cờ `human_confirmed`, token/challenge do agent tự tạo hoặc log do agent tự viết là đủ; không có cơ chế phù hợp thì D-02 giữ chờ.
- Tái hiện lỗi calibration được báo trên mã hiện hành và xác định kiểm tra còn thiếu tại lõi dùng chung; report cũ là đầu mối, không phải kết luận bug đã được xác minh. Quy tắc validation/độ chính xác hình học phải có căn cứ, không tự đặt dung sai để hợp thức hóa D-16.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.** Đường dẫn các phase v1 dùng thư mục lưu trữ hiện hành; không theo các đường dẫn `.planning/phases/01–07` cũ bên trong snapshot rồi sửa lịch sử.

### Phạm vi và trạng thái nghiệm thu
- `.planning/ROADMAP.md` § Phase 08, Milestone release và acceptance blockers, Ràng buộc kỹ thuật xuyên phase — phạm vi, năm tiêu chí đạt và điều kiện không đóng phase khi thiếu duyệt thật.
- `.planning/REQUIREMENTS.md` § BASE-01, PDF-01, UAT-01, AGY-01, MAP-07; Acceptance contract — hợp đồng nền, AGY thật và phân biệt extraction/test/approval.
- `.planning/PROJECT.md` § Constraints, Key Decisions, Baseline status — một lõi, dữ liệu cục bộ/bất biến, chưa nghiệm thu v1 đầy đủ.
- `.planning/milestones/v1.0-CARRYOVER.md` § CARRY-01..04 — đầu mối UAT, stdio không phải AGY, calibration cần tái kiểm, bộ cống chưa là golden.
- `.planning/milestones/v1.0-ROADMAP.md` — roadmap v1 nguyên trạng, không phải tuyên bố phát hành.
- `.planning/milestones/v1.0-REQUIREMENTS.md` — hợp đồng yêu cầu nền v1 tiếp tục bảo vệ.
- `.claude/CLAUDE.md` — ranh giới host/core, stack Windows/Python, Excel COM và bảo vệ nguồn.

### Quyết định và bằng chứng v1
- `.planning/milestones/v1.0-phases/05-kcs-dossier-export/05-CONTEXT.md` — bảo vệ nguồn/template, cross-check từng ô và cổng xuất XLSM/PDF.
- `.planning/milestones/v1.0-phases/06-audit-pack-and-one-core/06-CONTEXT.md` — envelope chung, proposal/approval riêng, canonical parity, provenance và không nhúng full chat trong audit.
- `.planning/milestones/v1.0-phases/06-audit-pack-and-one-core/06-UAT.md` — launch entry và bằng chứng client stdio lịch sử, không thay AGY.
- `.planning/milestones/v1.0-phases/06-audit-pack-and-one-core/06-VERIFICATION.md` — đọc đúng giới hạn header/body của verification kế thừa.
- `.planning/milestones/v1.0-phases/07-confirmed-pdf-image-ingest/07-CONTEXT.md` — D-05..08 calibration/tim/datum riêng từng vùng; D-10..15 raster proposals, sửa điểm, overlay và hai checkpoint; D-16 bộ DWG/PDF/raster có kiểm soát.
- `.planning/milestones/v1.0-phases/07-confirmed-pdf-image-ingest/07-UAT.md` — vị trí bộ chạy cũ, giới hạn so sánh và tuyên bố auto-run không phải sign-off.
- `.planning/milestones/v1.0-phases/07-confirmed-pdf-image-ingest/07-USER-SETUP.md` — checklist kỹ sư chưa hoàn tất và chuẩn bị D-16.
- `.planning/milestones/v1.0-phases/07-confirmed-pdf-image-ingest/07-REVIEW.md` — đầu mối lỗi calibration; phải tái xác minh, không tự coi report cũ còn đúng.
- `.planning/milestones/v1.0-phases/07-confirmed-pdf-image-ingest/07-VERIFICATION.md` — giới hạn kiểm chứng kỹ thuật và phần human_needed.

### Nguồn và fixture kiểm tra
- `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/02 Ban ve hoan cong/BVHC dao dap dot 13.dwg` — DWG mẫu nguồn chỉ đọc; mọi export dùng work copy.
- `tests/golden/k95_km30620_km30800.json` — golden K95 đã chốt, không thay bằng số PDF chưa duyệt.
- `tests/golden/k98_km30087_km30220.json` — golden K98 đã chốt.
- `tests/test_golden.py` — assertion Decimal/golden hiện có để tái dùng.
- `tests/test_pdf_calibration.py` — kiểm tra calibration hiện có; kiểm tra mốc trùng không tự chứng minh ca hai điểm khác nhau cùng y đã được phủ.
- `tests/test_kcs_mcp.py` — parity/in-memory MCP, không phải bằng chứng host AGY.

Không có SPEC.md hay ADR riêng được cung cấp cho Phase 08. Các yêu cầu đã duyệt, quyết định tại đây và bằng chứng nguồn là thẩm quyền; `08-DISCUSSION-LOG.md` chỉ là nhật ký cho con người, không cần nạp vào nghiên cứu/lập plan.

</canonical_refs>

<code_context>
## Existing Code Insights

Khảo sát chỉ đọc, không chạy test, không mở AGY hay thực hiện duyệt. Các dòng bên dưới là điểm tái sử dụng/kiểm chứng, không phải chứng nhận runtime hoặc kế hoạch đã thực thi.

### Reusable Assets
- `src/kcs_core/profile.py:86–124` — canonical summary hash và metadata token đã có; tái dùng content binding, không suy ra actor authenticity từ metadata caller truyền. Đường CAD cũ tại `:230–270` còn tự ghi reviewer `human`, cần phân biệt legacy với duyệt người thật mới.
- `src/kcs_core/ops.py:88–141` — envelope `status/data/artifacts/checkpoints/errors` và kiểm reviewer hiện có. Kiểm tên rỗng/`human` chưa chứng minh người thực hiện; xử lý provenance phải dùng chung thay vì chỉ sửa lời nhắc AGY.
- `src/kcs_core/pdfimg.py:463–567` — gom lỗi thiếu/ngoài vùng/mốc trùng và dựng calibration; đây là điểm kiểm lại ca `s_v` chưa được tính khi hai điểm khác nhau cùng y. `:899–906` có chuyển lỗi normalize sang `PdfImgError`; scout chưa tái hiện hành vi lỗi qua mọi driver.
- `src/kcs_core/run.py:186–219` — nguồn đổi/mất làm khóa run, giữ hash gốc; dùng lại khi resume và trước bước phụ thuộc.
- `src/kcs_mcp/server.py:31–56,341–394,412–453` — typed tools đã nối shared operations cho start/check/PDF/calibration/geometry; không cần tracer kernel hoặc generic dispatcher mới.

### Established Patterns
- `src/kcs_core/ops.py:982–993`: proposal calibration có thể trả `status="ok"` **kèm checkpoint**. Thành công tạo đề xuất không đồng nghĩa đủ quyền tiếp tục; host phải đọc checkpoint và trạng thái duyệt hiện hành.
- `src/kcs_core/ops.py:1242–1288`: geometry gate có các lỗi cho thiếu proposal, low-confidence picks, thiếu calibration approval hoặc lobe không hợp lệ; tái dùng cấu trúc có hành động tiếp theo.
- Hai bước calibration/geometry và hiệu lực token theo nội dung đã có. Bổ sung bằng chứng người thật không xóa lịch sử, không gắn nhãn human cho token cũ thiếu chứng cứ, không bỏ golden/official-write gates.
- Các artifacts gắn run và nguồn; phần trình bày AGY/CLI không tính lại số. Reviewer/version/timestamp phục vụ provenance nhưng tự chúng không chứng minh human action.

### Integration Points and Verification Gaps
- CLI, MCP và host phải gặp cùng cổng trong shared operations; nơi chấp nhận quyết định không được chỉ kiểm một chuỗi tên reviewer. Khả năng AGY phát sinh bằng chứng có thể xác minh còn chưa rõ — nghiên cứu trên host thật, fail closed theo D-02 nếu không có.
- Tái sử dụng PDF page/region, overlay, point-edit và proposal APIs hiện có để tổ chức D-16, sửa điểm và preview trước–sau. “Cạnh nhau” và “chỉ trên preview” là yêu cầu trình bày, không chứng minh host có native canvas.
- Đầu mối launch có trong 06-UAT: Python của `.venv/Scripts/python.exe` chạy `-m kcs_mcp`. Phải kiểm tra cấu hình/khám phá tool trên AGY đang cài; không sao chép số tool cũ thành expected count hiện hành.
- `BASE-01` tái chạy golden cùng các bảo vệ nguồn/duyệt/XLSM. Sửa PDF-01 tại lõi chung rồi để CLI/MCP trả cùng lỗi/checkpoint; không thay AEA và không đóng lỗi chỉ nhờ report lịch sử.

</code_context>

<specifics>
## Specific Ideas

### Đầu mối D-16 cục bộ — chưa được duyệt
- `runs/run-d16-uat/work/BVHC_work.dwg` — work-copy lịch sử để kiểm tra khả năng tái dùng; không ghi đè.
- `runs/run-d16-uat/work/plot-30620.pdf` — PDF cũ, tên file không xác nhận station.
- `runs/20260907-142247-d16-uat-20260907-post0709/work/plot-30620.png` — raster twin lịch sử, không phải scan thật độc lập.
- `runs/20260907-142247-d16-uat-20260907-post0709/pdf/calibration/pdf-p0-30660.json` — mốc/tim/datum/scale proposal cũ cho Km30+660, page 0. Chỉ là tài liệu chuẩn bị, không chép giá trị thành số đã duyệt.
- Báo cáo cũ nêu `28.021 m² existing-design` so với `608.26 m² K95`: khác loại/phạm vi, **không dùng cặp này làm expected match hoặc kết luận lỗi công thức**. Xác định đối chứng thật trước khi so.

Các đường dẫn `runs/` là artifact cục bộ, có thể không được version control mang sang máy khác. Khi lập plan/thực thi phải kiểm tồn tại, identity/hash và độ bao phủ; thiếu thì báo thiếu và tạo bằng chứng mới theo D-05, không dựng dữ liệu thay thế. Không upload hồ sơ hoặc tự điền reviewer để hoàn tất UAT.

### Trải nghiệm đã chọn
- Một yêu cầu nghiệp vụ tiếng Việt → các tool riêng → checkpoint calibration rõ việc cần người làm.
- Buổi D-16: ba nguồn cạnh nhau + bảng tham số/sai khác; có bất đồng thì mở hình học trước.
- Sửa điểm: giữ nền gốc, làm nổi phần đổi, chỉ rõ các quyết định cần làm lại; người dùng quyết định, AGY chỉ đề xuất và điều phối.

</specifics>

<deferred>
## Deferred Ideas

Không có ý tưởng mới ngoài phạm vi được yêu cầu. Trích cống/OCR/tính/xuất/E2E và hold-out vẫn theo Phase 09–13 đã duyệt; phương án duyệt ngoài AGY không được chọn, không tự thêm làm fallback.

</deferred>

---

*Phase: 08-carryover-gates-and-agy-tracer*
*Context gathered: 2026-09-09*
