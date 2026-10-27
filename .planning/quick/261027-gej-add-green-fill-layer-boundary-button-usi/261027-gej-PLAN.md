---
phase: quick-261027-gej
plan: "01"
type: execute
wave: 1
depends_on: []
files_modified:
  - autolisp/hoang_566.lsp
  - autolisp/hoang_566.dcl
  - scripts/check_kl_export.py
autonomous: true
requirements:
  - QUICK-261027-GEJ
estimate:
  tokens: 28000
  raw_tokens: 28000
  tasks: 2
  confidence: low
must_haves:
  truths:
    - "Tab Vẽ hình có input Taluy và nút bo lớp đắp, chạy đúng một thao tác trong vùng người dùng quét và bán kính lý trình đã đăng ký."
    - "Điểm BO lấy giữa theo X của chuỗi đáy thực liên tục trên đối tượng Taluy, nội suy Y trên chuỗi rồi dịch xuống d; d dương, mặc định 0.01 đơn vị bản vẽ và nhập được mỗi lần chạy."
    - "Chỉ đường bo mới được đưa lên 566_LOPDAP với ACI 3, kể cả khi kế thừa TrueColor; nguồn, kết quả cũ và màu CPDG/K98/BOCAT không đổi."
    - "Hủy nhập, thiếu layer, hình học không xác định hoặc lỗi BO không được mở rộng phạm vi, đoán điểm khác hay ghi đè DWG."
    - "Kiểm tra hồi quy dùng Lisp thật và host giả hiện có; không coi kiểm tra headless là nghiệm thu BOUNDARY, màu hoặc UNDO trong AutoCAD."
  artifacts:
    - path: autolisp/hoang_566.dcl
      provides: "Input f_taluy và nút op_bolopdap trên kcs_gui"
    - path: autolisp/hoang_566.lsp
      provides: "Định tuyến BOLOPDAP, nhánh DAP trong cp-bo-run, seed dịch xuống và ACI 3"
    - path: scripts/check_kl_export.py
      provides: "Hồi quy nút → worker → yêu cầu BO giả lập → layer/màu và bất biến nguồn"
  key_links:
    - from: autolisp/hoang_566.dcl
      to: autolisp/hoang_566.lsp
      via: "op_bolopdap → gui-request → c:H566 → gui-op → c:BOLOPDAP → cp-bo-run DAP"
    - from: autolisp/hoang_566.lsp
      to: autolisp/hoang_566.lsp
      via: "Taluy → tập nguồn đã quét → cp-k98-buckets → midpoint thực → cp-bo-one/cp-bo-try → h566-retag"
    - from: scripts/check_kl_export.py
      to: autolisp/hoang_566.lsp
      via: "load_source, drawing_host, bo_host, run_body và evaluator đang có"
---

<objective>
Thêm nút “bo lớp đắp” lấy layer Taluy, lấy trung điểm hình học thực rồi dịch seed xuống một khoảng nhỏ có thể nhập, tạo đường bao xanh lá cây ACI 3. Tái dùng luồng Bo K98, DCL và bộ kiểm tra hiện tại; không thêm dependency hoặc bộ điều phối hình học khác.

Mục đích: người dùng bo vùng đắp ngay trong H566, không đổi nguồn và không ảnh hưởng hai nút CPDG/Bo K98.
Đầu ra: thay đổi gọn trong đúng ba tệp ở files_modified cùng kiểm tra hồi quy headless.
</objective>

<execution_context>
GSD quick đã được khởi chạy. Đây là kế hoạch thực thi offline trong checkout đang được điều phối; không gọi thêm GSD entry point. Không stage, commit, push, đổi nhánh, sửa sentinel hoặc cấu hình. Không cập nhật ROADMAP. Không mở AutoCAD, đọc DWG, APPLOAD hay điều khiển GUI trong lượt thực thi này.
</execution_context>

<context>
@.claude/CLAUDE.md
@.planning/config.json
@.planning/STATE.md

Chỉ mã đang có trong worktree cho phép mở rộng phạm vi sửa. STATE và hồ sơ quick cũ là bối cảnh, không phải giấy phép sửa thêm tệp.

Luồng đã quan sát:
- Trong autolisp/hoang_566.dcl, kcs_gui là tab Vẽ hình; các ô đếm layer mở layers_gui.
- Trong autolisp/hoang_566.lsp, gui-actions → gui-request → vòng c:H566 đóng dialog trước khi gui-op lấy hai góc và gui-capture lấy tập Crossing. gui-op có cả whitelist và nhánh dispatch riêng.
- c:BOK98 chỉ gọi cp-bo-run với kind K98. Worker dùng marker đã đăng ký, vùng quét, bán kính, tập tường cục bộ, cp-bo-one/cp-bo-try, nhóm UNDO sở hữu riêng và khôi phục view/biến hệ thống.
- cp-k98-bot dùng kb-floors rồi lấy xm=(x_min+x_max)/2 trên chuỗi đáy liên tục, nội suy Y và cộng 0.01. Đây không phải tâm bbox, trung bình các đỉnh hoặc nửa chiều dài toàn polyline.
- cp-mat-aci đang trả CPDG=4, K98=6, mặc định/BOCAT=7; h566-retag đặt ACI trực tiếp để loại màu TrueColor kế thừa. cp-lay không đổi layer đã tồn tại.
- scripts/check_kl_export.py có case_bo_k98, case_bo_k98_colors, bo_site/bo_host/bo_requests/bo_frozen, giả lập DCL, out.reals và kiểm tra persistence. Nó nạp defun thật qua evaluator trong scripts/check_cpdg_boundary.py.

Diễn giải cần công khai: “trung điểm” ở đây theo chính cách Bo K98 đang tính trên chuỗi đáy thực của đối tượng Taluy, nhưng dịch xuống thay vì lên. Chưa xem hình Taluy thực nên chưa xác nhận người dùng có muốn nửa chiều dài toàn đường hay không. Không thêm bộ chọn nhiều cách tính. Không nhận diện được một chuỗi hợp lệ thì báo lý do và không BO đối tượng đó; không thay bằng tâm hộp bao.

Lựa chọn cục bộ: một layer kết quả 566_LOPDAP, không chia LDXKC/TC vì yêu cầu không có phân loại đó. Taluy dùng lại input danh sách layer đang có; khoảng dịch nhập bằng getreal khi chạy, không thêm trường cấu hình lưu qua restart.

Discovery mức 0: thay đổi nội bộ theo các mẫu đã đọc, không thư viện mới. Không có project skill trong các thư mục skill đã kiểm tra. Graphify đang tắt. Calibration có factor=1, sample_count=0, confidence=low.
</context>

<tasks>

<task type="tracer" tdd="true">
  <name>1. Nối trọn nút bo lớp đắp đến đường bao xanh từ Taluy</name>
  <files>autolisp/hoang_566.lsp, autolisp/hoang_566.dcl, scripts/check_kl_export.py</files>
  <read_first>
    autolisp/hoang_566.lsp: cp-mat-aci, h566-retag, kb-floors, gui-common-keys, gui-multi-keys, gui-actions, gui-fill, gui-op, gui-lay-loop, gui-snap-save/load, c:H566, cp-wall-drop, cp-k98-bot, cp-k98-bot-jobs, cp-bo-run và hai wrapper cuối worker.
    autolisp/hoang_566.dcl: kcs_gui và layers_gui.
    scripts/check_kl_export.py: HELPERS, drawing_host, nhóm bo_site/bo_host/case_bo_k98/case_bo_k98_colors và các assertion DCL/persistence. Đọc các vùng này, không nạp toàn bộ tệp lớn không liên quan.
  </read_first>
  <behavior>
    - Một Taluy có chuỗi đáy từ (0,-20) đến (30,-20) cho seed (15,-20.01,0); đảo thứ tự đỉnh không đổi kết quả. Chuỗi dốc/chia nhiều đoạn phải nội suy tại xm thật, không lấy tâm bbox.
    - Nút thật phát yêu cầu bolopdap, gui-op gọi đúng c:BOLOPDAP; worker DAP gửi một BO cho một nguồn hợp lệ và gán đường mới vào 566_LOPDAP, ACI 3, không còn TrueColor kế thừa.
    - Taluy dùng input riêng, không dùng nhầm K98. Không áp điều kiện U ít nhất ba đoạn hoặc phân loại LDXKC/TC lên Taluy.
    - Nguồn, marker và đường bo có trước bất biến; CPDG vẫn seed giữa hộp với ACI 4, K98 vẫn midpoint đáy +0.01 với ACI 6, BOCAT vẫn ACI 7.
  </behavior>
  <action>
    Bắt đầu bằng ca hồi quy dùng host giả và Lisp thật hiện có, chứng minh ca mới đỏ trước khi sửa. Không tạo evaluator hoặc framework mới.

    Thêm dòng Taluy với list_box f_taluy cùng cấu trúc ô đếm K98 vào kcs_gui; thêm nút op_bolopdap nhãn “bo lớp đắp”. Thêm Taluy vào gui-common-keys/gui-multi-keys để dùng nguyên luồng thêm/xóa layer, lưu, nạp và Xóa tất cả hiện có. Nối f_taluy trong gui-actions/gui-fill; nối op_bolopdap qua gui-request với operation bolopdap, bổ sung cả whitelist và nhánh dispatch gui-op, rồi wrapper c:BOLOPDAP gọi cp-bo-run với kind DAP. Không sửa luồng ba tab hoặc tạo dialog mới.

    Mở rộng đúng worker cp-bo-run: nhánh DAP lấy lays từ Taluy khi đi qua GUI, hoặc tb-pick-lays với prompt Taluy khi gọi command; vẫn dùng cùng phạm vi, marker, bán kính, gather và lifecycle. Đặt outlays của DAP là danh sách một phần tử 566_LOPDAP. Chuyển phần tạo layer và thông báo đang giả định hai phần tử sang duyệt/join danh sách đang có; giữ nguyên điều kiện mở/đóng UNDO và theo dõi thay đổi. Hai mode hiện tại vẫn có đúng hai layer như trước.

    Thêm một helper nhỏ cp-dap-jobs cho nhánh này, không dựng bộ mô tả mode chung. Từ recs tường đã lọc, giữ đúng layer Taluy và LINE hoặc polyline thẳng mở mà tb-segs đọc được; dùng cp-k98-buckets để gắn đúng lý trình và từ chối sở hữu mơ hồ, nhưng không gọi classifier K98 hay cp-role-items với điều kiện chữ U. Tạo job dạng (layer seed record owner-centre). Mở rộng cp-k98-bot nhận độ lệch Y có dấu; giữ nguyên thuật toán chuỗi đáy/nội suy, K98 truyền +0.01, DAP truyền -0.01. Cập nhật toàn bộ caller/test trực tiếp của helper, không đổi kb-floors. Hình học không có chuỗi đáy xác định phải báo và không tạo job đoán.

    Chụp kết quả DAP cũ chỉ trên layer riêng. Dùng cp-out-buckets/cp-out-at để tránh lặp theo đúng owner, không gian và hình bao thực của kết quả DAP; không dùng phép loại CPDG của K98 để bỏ vùng đắp. Nhánh này không tự tạo đường khép kín để bù thiếu tường. Thêm 566_LOPDAP vào danh sách loại khỏi tường trong cp-wall-drop cho mọi mode. Không đưa layer này vào cp-output-layer-p vì bộ lọc đó dùng chung cả nguồn xuất KL và chỉ loại vòng tròn chú thích.

    Bổ sung ACI 3 trong cp-mat-aci cho layer mới; dùng nguyên h566-retag và cp-lay. Không đổi màu layer cũ hoặc đường có trước. Bảo toàn UTF-8 BOM duy nhất và CRLF của LSP/DCL. Trong checker, thêm helper vào danh sách nạp hoặc nhóm global_defun chỉ khi cần trạng thái từ chối chia sẻ; sửa assertion số khóa snapshot theo thêm Taluy, không nới assertion bảo vệ cũ. Kiểm tra đường nút qua dispatcher thật, chỉ giả native command như case_bo_k98 đang làm.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 scripts/check_kl_export.py</automated>
  </verify>
  <done>Input Taluy, callback, whitelist, wrapper và worker nối kín trong kiểm tra headless; seed mặc định thấp hơn midpoint thực 0.01; chỉ kết quả mới có layer 566_LOPDAP/ACI 3; hồi quy Bo K98/CPDG/BOCAT và snapshot cũ vẫn đạt.</done>
</task>

<task type="auto" tdd="true">
  <name>2. Cho nhập độ dịch xuống và khóa các nhánh hủy/lỗi bằng hồi quy sẵn có</name>
  <files>autolisp/hoang_566.lsp, scripts/check_kl_export.py</files>
  <behavior>
    - Mỗi lần DAP chạy hỏi đúng một độ dịch xuống: Enter dùng 0.01, nhập 0.025 thì seed ở Y_mid-0.025; CPDG/K98 không có prompt mới.
    - Giá trị không dương, không hữu hạn hoặc hủy bằng Esc không tạo layer, không bắt đầu BO và không đụng nguồn. Hủy vùng quét cũng không chạy command mới.
    - Thiếu Taluy, nguồn ngoài vùng/bán kính, chuỗi đáy rời/mơ hồ hoặc layer kết quả bị khóa/đóng băng không được biến thành BO toàn bản vẽ hay điểm thay thế.
    - Kết quả DAP cũ bị loại khỏi mọi tập tường; lỗi BO, host bận, tail entity và nhóm UNDO tiếp tục theo guard chung đang có.
  </behavior>
  <action>
    Mở rộng ca mới trong scripts/check_kl_export.py trước khi thêm hành vi. Trong nhánh DAP của cp-bo-run, hỏi getreal bằng initget 6, prompt nêu rõ “độ dịch xuống” và mặc định 0.01 đơn vị bản vẽ. Đặt prompt trong phạm vi cleanup đang có, trước xây job, mở UNDO hoặc tạo layer; dùng biến cục bộ, không tạo globals hoặc thêm khóa snapshot. Phân biệt Enter với hủy/lỗi; chỉ Enter mới nhận mặc định. Dùng h566-radius-p để kiểm tra d hữu hạn và dương, rồi truyền -d đến phép tính seed. Không hỏi lại d bên trong vòng lặp từng nguồn.

    Dùng bo_host/drawing_host, out.reals và các snapshot nguồn sẵn có để kiểm tra Enter, giá trị tùy chỉnh, dữ liệu không hợp lệ và Esc. Giữ phép biến đổi WCS→UCS tại cp-bo-try, không dịch theo chiều của polyline hay pháp tuyến taluy. Thêm các biến thể nhỏ ngay trong ca mới cho đường đảo chiều, đáy dốc nhiều đoạn, không có đáy rõ, nguồn ngoài phạm vi, kết quả DAP cũ và TrueColor. Dùng guard hiện có cho giới hạn lượt BO, host bận, nhóm UNDO và đếm tail; không nhân bản lifecycle hoặc sửa các lệnh nối nét/EXTEND/xuất CSV. Không biến checker thành mô phỏng hình học AutoCAD.

    Chạy lệnh hồi quy hiện có và kiểm tra diff chỉ gồm ba tệp đã khai báo; giữ nguyên mọi thay đổi có trước, đặc biệt sentinel. Không chạy host để làm xanh kiểm tra; báo rõ phần native chưa kiểm tra. Không stage hoặc tạo commit.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 scripts/check_kl_export.py && uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py && git diff --check</automated>
    <human-check>Chưa chạy và không chặn hoàn tất phần offline. Khi người dùng chủ động cho phép một lượt riêng trên bản sao DWG: kiểm tra điểm BO nằm ngay dưới Taluy với d=0.01 và một d khác, đường mới xanh lá, phạm vi nhiều lý trình đúng, nguồn không đổi, Esc an toàn và một U hoàn tác đúng nhóm. Không lưu đè nguồn.</human-check>
  </verify>
  <done>Độ dịch xuống điều chỉnh được mỗi lần chạy; Enter và Esc được phân biệt; hồi quy headless đạt và không có diff ngoài phạm vi. Báo cáo ghi native BOUNDARY/màu/UNDO chưa được nghiệm thu; không có thao tác AutoCAD, đọc DWG, stage/commit/push.</done>
</task>

</tasks>

<threat_model>
## Ranh giới tin cậy

| Ranh giới | Cách xử lý |
|---|---|
| Input layer/độ dịch và yêu cầu DCL → worker | Whitelist operation, tên layer chính xác, số hữu hạn dương; hủy không sinh kết quả. |
| Tập nguồn/marker → BO native và entity mới | Giữ zone ∩ bán kính, owner lý trình, boundary set cục bộ và mốc tail; không cấp quyền sửa nguồn. |
| Kết quả headless → tuyên bố nghiệm thu | Host giả chỉ chứng minh định tuyến và guard; nghiệm thu native được ghi riêng là chưa chạy. |

ASVS cấp 1; ngưỡng chặn high. Mọi đe dọa high phải có biện pháp và kiểm tra cấu trúc/hành vi offline; không suy diễn chúng thành bằng chứng AutoCAD thật.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|---|---|---|---|---|---|
| T-261027-gej-01 | Tampering | cp-bo-run/cp-bo-try/h566-retag | high | mitigate | Tác vụ 1 giữ setter chỉ trên main entities mới sau tail và UNDO sở hữu riêng; snapshot nguồn/kết quả cũ trong checker phải bất biến; không mở hoặc lưu DWG. |
| T-261027-gej-02 | Tampering | gui-op/cp-dap-jobs/getreal | medium | mitigate | Tác vụ 1–2 giữ whitelist, exact layers, zone/bán kính/owner; kiểm tra d hữu hạn dương trước thay đổi; thiếu hình học không đoán seed. |
| T-261027-gej-03 | Denial of Service | cp-bo-one/cp-bo-try và lifecycle worker | high | mitigate | Tái dùng boundary set hữu hạn, một stream mỗi seed, giới hạn 2000 job và nhánh host bận/cleanup đang có; không retry với toàn bản vẽ hoặc nhân bản lifecycle. |
| T-261027-gej-04 | Repudiation | scripts/check_kl_export.py và thông báo hoàn tất | low | accept | Kết quả native chưa đo được chấp nhận như phần kiểm tra thủ công còn lại, không được báo PASS hoặc nghiệm thu thay người dùng. |
| T-261027-gej-SC | Tampering | Dependency/install | high | mitigate | Không thêm hay cài gói; dùng đúng uv run --no-sync và hạ tầng hiện có. Nếu phát sinh nhu cầu cài gói, dừng để làm package-legitimacy gate và xin phép riêng. |
</threat_model>

<verification>
Chạy từ repo root các lệnh trong từng tác vụ, không chạy trong lúc lập kế hoạch. Lệnh được lấy từ header của checker đang có, chưa được chạy lại ở lượt planning này. Xác minh input Taluy round-trip qua snapshot, callback đi đến worker thật, seed đúng dấu/đơn vị, ACI 3 thắng TrueColor và các chế độ cũ không đổi. Không thêm công cụ kiểm tra hoặc phụ thuộc mới. git diff --check chủ ý kiểm tra worktree chưa commit theo yêu cầu, không thay thế kiểm tra hành vi.

Áp dụng snapshot plan:pre đã cung cấp theo thứ tự: detector API trên chính nội dung kế hoạch đã trả detected=false/signals=[], không có checkpoint hay ma trận API; assumption-delta đã trả skipped/phase_unresolved cho quick ID, không suy ra detected=false; schema gate không áp dụng vì không có tệp schema; security áp dụng ASVS 1/block_on high như threat_model trên. Không render lại hook.
</verification>

<success_criteria>
- Hai tác vụ nối tiếp trong một wave, cùng sở hữu ba tệp, không dispatch song song gây xung đột.
- Người dùng có nút bo lớp đắp, layer Taluy riêng và d nhập được, mặc định 0.01; màu đường mới là ACI 3.
- Cách hiểu midpoint đã ghi rõ, không bí mật đổi sang nửa chiều dài/tâm bbox và không áp phân loại U/LDXKC/TC cho Taluy.
- Kiểm tra headless có thể chạy lại bằng hạ tầng hiện tại; còn kiểm tra AutoCAD được liệt kê riêng, không phải tác vụ chặn offline.
- Không sửa nguồn hình học, lưu DWG, đổi dependency, cập nhật ROADMAP, stage, commit hoặc push.

## Đối chiếu nguồn

| Nguồn | Mục | Độ bao phủ |
|---|---|---|
| GOAL | Yêu cầu quick: nút bo lớp đắp từ Taluy, midpoint dịch xuống, xanh lá | Tác vụ 1–2, COVERED |
| REQ | QUICK-261027-GEJ là ID cục bộ của yêu cầu quick, không mượn ID milestone | Tác vụ 1–2, COVERED; không có phase_req_ids được giao |
| RESEARCH | Không có RESEARCH trong thư mục quick; discovery từ mã sống: worker, midpoint thực, ACI/setter, DCL và checker | Tác vụ 1–2, COVERED |
| CONTEXT | Không có CONTEXT/D-XX trong thư mục quick; các ràng buộc trực tiếp về reuse, d điều chỉnh, nguồn bất biến, ít tệp và headless | Tác vụ 1–2 và execution_context, COVERED |

Không kéo vào các việc trì hoãn của milestone hoặc tính năng xuất hồ sơ/khối lượng mới.
</success_criteria>

<output>
Sau thực thi, trả tóm tắt tiếng Việt về thay đổi, lệnh/kết quả hồi quy và kiểm tra native còn thiếu. Giữ thay đổi chưa stage/chưa commit; điều phối viên xử lý hồ sơ GSD, không mở rộng diff mã nguồn ngoài ba tệp đã khai báo.
</output>
