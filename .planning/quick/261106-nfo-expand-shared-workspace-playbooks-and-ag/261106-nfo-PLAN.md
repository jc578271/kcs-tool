---
phase: quick-261106-nfo
plan: "01"
type: execute
wave: 1
depends_on: []
autonomous: true
requirements: [quick-261106-nfo]
files_modified:
  - GEMINI.md
  - docs/cham-chuyen.md
  - docs/cong-tron.md
  - docs/cong-hop-hcds.md
  - docs/nen-duong.md
  - tests/test_workspaces.py
estimate:
  tokens: 18000
  raw_tokens: 18000
  tasks: 2
  confidence: low
must_haves:
  truths:
    - "Từ GEMINI.md, agent tìm được playbook đúng domain và biết cần hỏi gì, gọi công cụ nào, kiểm tra gì, ghi kết quả ở đâu và khi nào phải dừng."
    - "Cả bốn guide có đầu vào bắt buộc, trình tự thao tác, đầu ra, điều kiện dừng/duyệt người thật và checklist hoàn tất; không biến dữ liệu của một công việc thành mặc định dùng chung."
    - "Ví dụ CLI/MCP khớp định nghĩa hiện tại; kiểm tra tài liệu không chạy lệnh tạo run, OCR, tính toán, ghi workbook hay host."
    - "Giữ nguyên source read-only, workspace isolation, Decimal/golden, Excel COM cho XLSM và mọi cổng duyệt thủ công; không tuyên bố đã kiểm chứng AGY E2E."
  artifacts:
    - path: GEMINI.md
      provides: "Routing và quy tắc vận hành AGY dùng chung"
    - path: docs/cham-chuyen.md
      provides: "Playbook TimeMark từ sidecar đến đối soát và báo cáo"
    - path: docs/cong-tron.md
      provides: "Catalog, hàng dữ liệu người xác nhận, vành khăn và cấu kiện khác"
    - path: docs/cong-hop-hcds.md
      provides: "Hai quy trình riêng cống hộp/HCDS và kiểm soát giá trị"
    - path: docs/nen-duong.md
      provides: "Nguồn, hình học, diện tích/AEA, lifts và dossier có cổng duyệt"
    - path: tests/test_workspaces.py
      provides: "Tái sử dụng một contract test cho link, tính dùng chung và cú pháp ví dụ"
  key_links:
    - from: GEMINI.md
      to: docs/cham-chuyen.md
      via: "Routing dẫn tới quy trình đầy đủ, không nhân bản quy tắc domain"
    - from: GEMINI.md
      to: docs/cong-tron.md
      via: "pipe_catalog một lần; catalog không phải khối lượng"
    - from: tests/test_workspaces.py
      to: src/kcs_cli/main.py
      via: "build_parser().parse_args; tuyệt đối không dispatch ví dụ"
    - from: tests/test_workspaces.py
      to: src/kcs_mcp/server.py
      via: "AST chữ ký public tool, không import/chạy server"
---

<objective>
Bổ sung chi tiết vận hành có thể làm theo cho bốn playbook dùng chung và hướng dẫn AGY, không phục hồi nguyên xi dữ liệu công việc cũ.

Purpose: Agent biết đầu vào còn thiếu, bước tiếp theo, bằng chứng cần giữ và giới hạn quyền trước khi thao tác hồ sơ thật.
Output: Năm tài liệu được mở rộng và một contract test sẵn có được bổ sung kiểm tra cú pháp không gây tác dụng phụ. Đây là plan-only; không thực hiện task hoặc chạy test trong lượt lập kế hoạch.
</objective>

<execution_context>
GSD quick, hai task tuần tự trong cùng plan. Không discuss/research/validate/full, không spawn agent, không render lại hoặc chạy step hooks.
</execution_context>

<context>
@.planning/STATE.md
@CLAUDE.md
@.claude/CLAUDE.md
@GEMINI.md
@README.md
@docs/cham-chuyen.md
@docs/cong-tron.md
@docs/cong-hop-hcds.md
@docs/nen-duong.md
@workspaces/4. tra_linh/xe_may/docs/cham-chuyen-history-261106-eju.md
@workspaces/4. tra_linh/cong_tron/docs/cong-tron-history-261106-eju.md
@workspaces/1. chi_lang/cong_HNCL/docs/cong-hop-hcds-history-261106-eju.md
@workspaces/_legacy/docs/shared-guides-before-261106-eju/GEMINI.md
@tests/test_workspaces.py

Nguồn định nghĩa chỉ đọc theo vùng cần thiết: src/kcs_cli/main.py::build_parser (start/ingest/volume, geometry, lift/dossier/pdf, pipe, cham); chữ ký public tương ứng trong src/kcs_mcp/server.py; header/output trong src/kcs_cli/cham.py. Không dump toàn bộ source. Chỉ đọc lịch sử dạng TEXT, không mở PDF/XLSX/DWG/ảnh.
</context>

<scope>
- Chỉ sửa năm tài liệu và một hàm test nêu trong files_modified. README.md đã có link đúng, không cần sửa. Không tạo layout/registry/framework, dependency, engine, global skill hoặc thay đổi production source/path policy.
- Dùng tiếng Việt, giữ nguyên code identifiers. Mỗi guide có cấu trúc ngắn, đồng nhất: phạm vi; đầu vào/tham số công việc; các bước theo thứ tự; đầu ra và gốc đường dẫn; kiểm tra/điều kiện dừng; checkpoint người thật; checklist bàn giao. Không áp chỉ tiêu độ dài.
- Tên file nghiệp vụ, số lượng, giờ ca/nghỉ, sửa số cũ, sheet/cell, nhà thầu, hợp đồng, giá và hệ số thuộc docs của workspace tương ứng. Chỉ dùng ví dụ ký hiệu; không sao chép giá trị lịch sử thành mặc định. Không sửa các bản lịch sử hay dữ liệu nguồn.
- Giữ nguồn/sidecar ban đầu chỉ đọc sau khi tạo; đầu ra mới không ghi đè bản duyệt. Không tự duyệt, tự điền reviewer hay lách Verification Required. Quy tắc cũ xung đột với source safety/workspace hiện tại không được mang trở lại.
- Tiếp tục tuần tự trên v1.4; HEAD được bàn giao là 2a428898450beb125d71b855dd95bc7fc2b75d1c. Không revert/amend commit migration bên ngoài, không đụng baseline OCR đã commit hoặc .gsd/dispatch-isolation-sentinel.json. Không worktree/config edits, không cập nhật STATE/ROADMAP và không commit.
- Trước sửa từng tài liệu/test hiện có, chạy GitNexus upstream impact bằng launcher sẵn có, ví dụ node .gitnexus/run.cjs impact "docs/cong-tron.md" --direction upstream --repo .; báo callers/processes/risk. Bằng chứng bàn giao: GEMINI.md LOW, caller README; cham-chuyen.md LOW, callers GEMINI/README; không có process được trả về. HIGH/CRITICAL phải cảnh báo; UNKNOWN cần xác nhận literal references. Không sửa/audit graph internals; giữ caveat process-index coverage, không coi danh sách rỗng là all-clear.
- Snapshot planner contributions đã được áp dụng: ASVS1, block_on=high cho chỉ dẫn nguồn/path/approval. Không tích hợp API, không đổi ORM/schema hoặc mô hình định danh; không thêm coverage/schema-push project.
</scope>

<user_revision priority="locked" date="2026-11-06">
The user rejected the workflow-focused draft as insufficient. Read 261106-nfo-CONTEXT.md in this quick directory before continuing. PRIMARY deliverable is the detailed technical corpus: construction/components, formulas for material quantities, conditional reference coefficient/count tables previously compiled, and concrete known-error explanations. Operational steps remain secondary. Preserve every applicable technical rule from the original guides with predicates/units/provenance; do not discard a reference table just because it is not a universal default. Label such tables opt-in reference profiles requiring workspace applicability confirmation. Add symbolic geometry/rebar/material formulas only with explicit shape/unit/scope assumptions; never invent approved job data or implement a new calculation path. Restore old diagnostic cases as historical examples (symptom -> wrong assumption -> correction/check), not automatic value mappings. No source/history/host changes; pending human-check has NOT been approved. This revision overrides earlier wording that would omit all concrete coefficient/error examples from shared guides. Revise the existing docs contract test minimally to preserve these technical sections without pretending syntax tests establish engineering or AGY acceptance.
</user_revision>

<tasks>

<task type="tracer">
  <name>Task 1: Hoàn chỉnh đường đọc GEMINI → chấm chuyến → đối soát/bàn giao, kèm check nhỏ dùng lại</name>
  <files>GEMINI.md, docs/cham-chuyen.md, tests/test_workspaces.py</files>
  <action>
1. Giữ GEMINI.md là nơi routing duy nhất. Thêm trình tự: chọn workspace → đọc guide và quy tắc công việc trong workspace → kiểm tra tool có được expose → liệt kê đầu vào thiếu/cổng duyệt → thực hiện bằng công cụ có sẵn → bàn giao đầu ra và mục chưa giải. Nếu MCP kỳ vọng không có, nêu rõ server/tool thiếu và đề nghị người dùng kiểm tra /mcp cùng config của AGY CLI; phân biệt config CLI với IDE, không sửa config và không âm thầm chuyển sang Python.
2. Khôi phục chỉ dẫn catalog bằng pipe_catalog hoặc CLI đúng một lần, không lật từng trang hay viết script catalog. Khôi phục cấm python -c / uv run python -c trong hướng dẫn AGY; mô tả Verification Required là vấn đề đã quan sát, không khẳng định mọi phiên bản AGY đều như vậy. Script ngoại lệ chỉ sau khi được chấp thuận, ở scratch/ của workspace, tách khỏi input tải xuống; dùng trusted cwd và isolated mode khi đọc untrusted input. Không xóa sạch scratch chứa bằng chứng hoặc dùng mẹo bypass xác minh; không nested MCP.
3. Viết rõ gốc đường dẫn: --workspace đứng trước subcommand; relative input theo workspace; bare run ID dưới runs/ của workspace; custom output của run theo run, không theo workspace. MCP start(root=...) trả explicit run path để truyền mọi lần sau; pipe_catalog là non-run nên truyền root riêng. Host tools nhận absolute path suy ra từ workspace đã chọn. Help/parse-station không cần dữ liệu; _legacy không phải workspace hoạt động. Không thay các policy hiện hữu.
4. Mở rộng chấm chuyến thành quy trình hoàn chỉnh: hỏi thư mục ngày, quy tắc biển, nguồn workbook và quy tắc ca/nghỉ của chính job; chạy kcs --workspace "workspaces/<job>" cham "<day-folder>" một lần trước khi mở ảnh. Nêu đúng cham.csv, cham-tong.csv, cham-fallback.txt ở thư mục ngày; nếu có bất kỳ sidecar và lệnh báo da_co thì đọc kết quả có sẵn rồi dừng nhánh chạy lại, không xóa/ghi đè/chạy OCR lại để sửa.
5. Giải thích đúng header hiện tại từ _lines/_TONG_HEADER: bien_so,thoi_gian,anh,ghi_chu và bien,anh,chuyen,anh_trung,khong_doc_duoc,gap_min_phut,gap_max_phut,gap_mean_phut. chuyen/tong_chuyen mới là số chuyến, không phải so_chuyen; anh_trung theo đúng cách đếm hiện có; gap statistics không tự trở thành thời gian chạy đã duyệt. Hướng dẫn soi fallback và giờ bất thường theo quy tắc job, không mặc định một khung giờ cấm chung. Không bịa hỗ trợ OCR chữ viết tay. Chỉ người thật xác nhận biển/giờ mới thêm vào tập chuyến; chưa đọc được giữ unresolved. Khử trùng theo biển đã xác nhận + HH:MM, giữ nguyên đề xuất gốc và locator ảnh cho từng sửa đổi.
6. Hướng dẫn bảng dữ liệu đối soát → bảng chi tiết/tổng hợp/KPI liên kết công thức, giờ là Excel time; khoảng qua nghỉ, thiếu chuyến hoặc chuyến cuối để trống theo quy tắc job đã duyệt. Sheet/cột, layout, tên Excel/PDF và quy tắc phân trang lấy từ workspace, không mang layout cũ thành chuẩn toàn cục. Không sửa sổ tháng hay XLSM ngoài phạm vi được duyệt. Checklist gồm nguồn bất biến, fallback đã xử lý hoặc liệt kê, không đếm đôi, công thức còn liên kết, đường dẫn đầu ra mới và bằng chứng duyệt.
7. Chỉ mở rộng test_shared_guides_are_workspace_agnostic trong tests/test_workspaces.py: giữ checks hiện tại; thêm một vòng kiểm tra nhỏ cho các dòng ví dụ kcs bằng shlex.split + build_parser().parse_args, không gọi main/args.func. Viết ví dụ CLI một dòng và shell-quote rõ ràng. Với các ví dụ KCS MCP, dùng fenced mcp-example chứa direct calls ký hiệu; AST-parse chúng và đối chiếu tên/keyword/tham số bắt buộc với public @mcp.tool signatures của server.py, không import server. Không tạo bộ framework theo guide hoặc test nghiệp vụ/host. Các ví dụ là ký hiệu để đọc/parse, không phải script AGY cần chạy.
  </action>
  <verify>
    <automated>uv run --no-sync pytest -q tests/test_workspaces.py::test_shared_guides_are_workspace_agnostic</automated>
    <human-check>Chỉ đọc từ routing GEMINI tới checklist chấm chuyến để xác nhận đường tài liệu đầy đủ; không chạy chấm chuyến, mở ảnh hay AGY. Test chỉ chứng minh link/contract/cú pháp, không chứng minh AGY đã đọc hay làm đúng.</human-check>
  </verify>
  <done>GEMINI dẫn tới một playbook chấm chuyến đủ đầu vào → thao tác → đối soát → đầu ra → dừng/duyệt; header, sidecar và paths đúng source hiện tại. Một test sẵn có kiểm tra link và cú pháp mà không dispatch ví dụ, không tạo dữ liệu công việc.</done>
</task>

<task type="auto">
  <name>Task 2: Mở rộng ba playbook cống/nền theo cùng cấu trúc, giữ đúng phạm vi tính và cổng duyệt</name>
  <files>docs/cong-tron.md, docs/cong-hop-hcds.md, docs/nen-duong.md</files>
  <action>
1. Cống tròn: tách bốn nhánh catalog, thu thập hàng dữ liệu, vành khăn đã xác nhận và cấu kiện còn lại. Dẫn đúng pipe --catalog --source ... --xlsx ... hoặc pipe_catalog(source, xlsx, root=...) một lần; catalog chỉ đọc title text phù hợp, không OCR và không ra m³. Nếu nguồn không có thông tin phù hợp, báo giới hạn/thiếu nguồn, không tự vision cả PDF hay dựng script thay thế. Catalog là output mới workspace-relative, không đặt cạnh PDF nguồn.
2. Đối chiếu parser pipe và public tool signatures trước viết ví dụ: --scan/pipe_scan chỉ phân loại và tạo preview từ nguồn đã đăng ký, không suy mét hay tự xác nhận; --rows/pipe_rows nhận JSON list STRING người cung cấp, không phải đường dẫn file và không tự trích kích thước; --volume/pipe_volume dùng hàng đã confirmed. Nêu trường row_id, confirmed, scale, inner_diameter_m, wall_thickness_m, length_m, count; thiếu/không hợp lệ dừng hàng đó, tập hợp không có hàng hợp lệ có total_m3=null, không phải 0. Nêu đầu ra run-relative culvert/pipe_scan/rows.json, volume.json và pages/ khi có scan.
3. Giải thích đơn vị trước công thức annulus, D ngoài = D + 2t và chỉ nhân count một lần; phân biệt chiều dài mỗi ống/đốt với tổng chiều dài. Phạm vi/count, trùng source/scope và scale phải được người thật chốt. Đầu/cánh/sân, móng/gối, lót, đá, bitum/mối nối và đặt mua không nằm mặc nhiên trong vành khăn: cần kích thước hoặc bảng hệ số đã duyệt của job cùng locator/công thức/đơn vị; thiếu thì liệt kê pending, không mượn hệ số lịch sử. Tổng workbook liên kết hàng nguồn, giữ riêng đơn vị và phạm vi.
4. Cống hộp và HCDS: viết hai subsection quy trình riêng từ chọn nguồn → excel-mcp metadata/đọc sheet được chọn → ghi locator file/sheet/cell hoặc page → xác định công trình/cấu kiện/vật liệu/đơn vị → khử trùng bản gốc/bản trích → đối soát → người thật duyệt → workbook mới liên kết công thức. Chỉ gọi tool thật đang expose; get_workbook_metadata/read_data_from_excel và create_workbook/write_data_to_excel là routing tham khảo từ hướng dẫn cũ, không cam kết signature của server ngoài. Thiếu tool phải theo nhánh báo thiếu của GEMINI. Không bịa CLI riêng cho cống hộp/HCDS.
5. Việc lấy visible-only, danh sách sheet/page hoặc scope khác là lựa chọn công việc cần ghi rõ và duyệt, không phải tự động lấy mọi sheet hiện hay áp visible-only cho mọi job. Sheet ẩn/thiếu nguồn là excluded hoặc unknown có lý do, không suy ra khối lượng 0. HCDS giữ danh tính/phạm vi riêng để tránh chồng cống hộp. Tách quantity khỏi valuation; đơn giá, hợp đồng, thuế/làm tròn và sheet/cell/layout phải có nguồn đã duyệt của workspace. Thành tiền và tổng liên kết chi tiết/rate bằng công thức, không gõ số tổng; thiếu giá không có nghĩa giá 0. Checklist nêu scope, trùng nguồn, đơn vị, số thiếu, duyệt và đường dẫn mới.
6. Nền đường: mô tả các stage thực có, kèm ví dụ ký hiệu vừa đủ từ parser/signatures: start/check và source registration; DWG qua AutoCAD MCP được duyệt để xuất DXF copy rồi discover/confirm; PDF/image qua calibration proposal → người duyệt calibration → chọn/đề xuất hình học → người duyệt geometry; areas; tabular ingest → volume cho AEA; lift preview → approve-section → approve-range → commit; dossier checking/select → fill staging → manifest → người duyệt manifest → PDF → người duyệt PDF/promote → audit. Làm rõ dữ liệu đầu vào/handoff từng stage; không khẳng định volume tự đọc areas.json nếu operation không hỗ trợ. Khi cần kiểm tra handoff, dùng GitNexus context cho đúng op rồi đọc riêng thân op liên quan; không tạo cầu nối/engine mới.
7. Ở từng stage nền ghi input, artifact/path hiện có và điều kiện dừng. Giữ AEA theo lý trình thực, Decimal/golden sau cùng quantization; không extrapolate hoặc lấy hình học thiếu làm 0. Calibration không cấp phép compute hình học; sửa proposal/override làm cổng liên quan stale thì phải duyệt lại. Preview không phải approval; commit.json không có nghĩa core đã vẽ DWG, host SaveAs cần duyệt riêng. Dossier fill/PDF đụng Excel COM là host gate riêng, không tự chạy từ một danh tính reviewer; dùng staging/PDF explicit thay vì dựa mtime. XLSM phải byte-copy rồi Excel COM, giữ macro/formula/ActiveX/print areas, không openpyxl/Excel MCP save; đối chiếu cell diff/fingerprint và audit trước bàn giao.
8. Chốt cả ba guide bằng checklist và thông điệp dừng có hành động tiếp theo: thiếu nguồn/đơn vị/geometry hoặc scope mâu thuẫn, run locked, token chưa có/stale, output đã tồn tại, thiếu tool/host hoặc đối chiếu golden không khớp thì không xuất số như đã nghiệm thu. Không mượn quyết định của job khác, tự chấp thuận hoặc tạo lời hứa năng lực chưa kiểm chứng. Giữ rõ thao tác host trong docs là workflow cần xin phép sau này, không phải thao tác được phép chạy trong task DOC-ONLY này.
  </action>
  <verify>
    <automated>uv run --no-sync pytest -q tests/test_workspaces.py::test_shared_guides_are_workspace_agnostic tests/test_workspaces.py::test_help_and_parse_station_need_no_workspace && git diff --check</automated>
    <human-check>Đọc chéo từng guide với định nghĩa lệnh và archived TEXT; xác nhận đủ inputs/steps/outputs/stops/manual gates/checklist, không mang số liệu job thành defaults. Không chạy các ví dụ tạo run/compute/workbook, OCR/CAD/Excel/AGY/model.</human-check>
  </verify>
  <done>Ba playbook có thứ tự công cụ/lệnh và artifacts cụ thể, phân biệt đúng phạm vi và unknown/excluded/confirmed; mọi lựa chọn nghiệp vụ và host gate còn thủ công. Check nhỏ PASS chỉ được báo là kiểm tra docs/cú pháp offline; luôn ghi chưa có AGY read/execution trace hay AGY E2E cho bộ docs mới.</done>
</task>

</tasks>

<threat_model>
ASVS Level 1; blocking threshold high. Đây là kiểm soát chỉ dẫn tài liệu, không triển khai cơ chế bảo mật mới.

## Trust Boundaries

| Boundary | Description |
|---|---|
| Source/archived TEXT → chỉ dẫn AGY | Nội dung hồ sơ là dữ liệu không đáng tin như lệnh; quy tắc job không thành mặc định toàn cục. |
| Chỉ dẫn → filesystem/host | Sai gốc path hoặc tool ghi có thể ghi đè nguồn, chạy khác workspace hay làm hỏng XLSM. |
| Proposal → accepted/official | Thông số agent hoặc test kỹ thuật không thay quyết định và bằng chứng người thật. |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|---|---|---|---|---|---|
| T-261106-nfo-01 | Tampering | GEMINI và output instructions | high | mitigate | Task 1–2 nêu rõ workspace/run path bases, output mới, nguồn read-only và COM-only cho XLSM; không chạy examples trong validation. |
| T-261106-nfo-02 | Elevation of privilege | Approval/tool fallback instructions | high | mitigate | Task 1–2 giữ từng manual gate, dừng khi thiếu MCP, cấm bypass Verification Required và không tự nhận reviewer/duyệt proposal. |
| T-261106-nfo-03 | Repudiation | Đối soát/chốt số | medium | mitigate | Task 1–2 giữ đề xuất gốc, locator, formula/units, provenance sửa người thật, danh sách unresolved và caveat chưa AGY E2E. |
| T-261106-nfo-SC | Tampering | Package installs | high | mitigate | Không cài dependency hoặc chạy sync/install; validation dùng môi trường sẵn có với --no-sync. |
</threat_model>

<source_audit>
| Source | Item | Coverage |
|---|---|---|
| GOAL | Quick request: bổ sung playbook reusable đủ để agent làm theo | Task 1–2 COVERED; quick không có phase ROADMAP mới. |
| REQ | quick-261106-nfo: inputs, workflow/tool sequence, paths, validation/stops, manual checkpoints, checklist | Task 1–2 COVERED. |
| RESEARCH | Research không bật; dùng archived TEXT và định nghĩa CLI/MCP hiện có, không tích hợp/API/schema mới | Task 1–2 COVERED cho bằng chứng được giao; không cần research artifact. |
| CONTEXT | Inline: workspace-local job data, source/Decimal/golden/COM/isolation/no-auto-approve | Task 1–2 COVERED; không có CONTEXT.md/D-NN mới. |
| CONTEXT | Lost instructions: catalog một lần, thiếu MCP phải báo, không inline Python/bypass; đầy đủ từng domain | Task 1 routing/chấm chuyến, Task 2 cống/nền COVERED. |
| CONTEXT | Chỉ docs + một narrow test, không host/tests ở lượt planner, không STATE/ROADMAP/commit/graph repair | Scope và verification boundaries COVERED. |
</source_audit>

<verification>
Chỉ executor được chạy hai targeted tests và git diff --check nêu trên. Không chạy toàn suite hoặc bất kỳ workflow dữ liệu nào. Kiểm tra git diff/status chỉ để xác nhận phạm vi, không sửa/stage các thay đổi ngoài task. Không hạ gate HIGH bằng kết quả check docs; nếu còn chỉ dẫn path/source/approval không an toàn thì sửa trước khi báo xong.
</verification>

<success_criteria>
- Năm docs dùng chung có đủ mức chi tiết được yêu cầu, điều hướng hiện có vẫn đúng; không cần sửa README.
- Ví dụ CLI được argparse parse và ví dụ public KCS MCP được đối chiếu AST, không thực thi nghiệp vụ.
- Không thay source/data/history/dependency/path policy, không host, không auto-approval, không STATE/ROADMAP/commit.
- Kết quả bàn giao phân biệt docs/cú pháp offline với AGY acceptance chưa thực hiện.
</success_criteria>

<output>
Lượt này chỉ ghi .planning/quick/261106-nfo-expand-shared-workspace-playbooks-and-ag/261106-nfo-PLAN.md. Khi được giao thực thi riêng, trả ngắn gọn các file đổi, kết quả targeted checks và caveat chưa có AGY E2E; không tự chạy host hoặc mở rộng phạm vi.
</output>
