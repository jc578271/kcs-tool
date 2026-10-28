---
status: awaiting_human_verify
trigger: "lý trình có tâm taluy thấp hơn tim tuyến, và có đáy đắp, nhưng nó vẫn báo lỗi"
created: 2026-10-27
updated: 2026-10-27
---

## Current Focus

hypothesis: CONFIRMED OFFLINE — `cp-bo-run` lấy pool Đáy đắp bằng `cp-wall-drop`, helper của tường BOUNDARY có luật loại layer LOCKED; vì vậy một layer Đáy đắp đang hiện nhưng LOCKED bị bỏ khỏi pool, `cp-dap-bottom-hit` nhận pool rỗng và trả nil, sinh cảnh báo thiếu đáy rồi kết thúc không có job. Chưa xác nhận layer native đang LOCKED; lỗi này chưa giải thích riêng cảnh báo giao Taluy không thấp hơn tim.
test: hồi quy offline trên chính các defun, có/không LOCKED, tách riêng từng cổng; đối chiếu RED trước sửa và GREEN sau sửa.
expecting: Trước sửa: 0 job + "không có Đáy đắp thẳng dưới giao điểm" + "CPDG dừng". Sau sửa: 1 job, seed hạ 0.1; Taluy LOCKED vẫn đọc được; các cổng còn lại giữ nguyên.
next_action: Native UAT trên bản sao bản vẽ — chạy H566 bo lớp đắp tại đúng lý trình đang lỗi, xác nhận job được tạo và seed/đường bo đúng; nếu vẫn lỗi, gửi dòng chẩn đoán mới (handle, layer, tâm bbox, tim đăng ký, seed, số đáy cùng vùng, lý do loại).

## Symptoms

expected: Taluy có giao đứng thấp hơn tim upper TK đã đăng ký và có Đáy đắp thật thẳng dưới trong cùng mặt cắt phải được nhận; seed hạ đúng 0.1; lỗi cục bộ bỏ qua và tiếp tục.
actual: H566 đọc được một cặp đăng ký nhưng không sinh job bo. Người dùng xác nhận tâm Taluy thấp hơn tim và có đáy đắp.
errors: "Bỏ qua Taluy có giao điểm không thấp hơn tim tuyến đã đăng ký." rồi "Bỏ qua Taluy không có Đáy đắp thẳng dưới giao điểm (thieu-day-dap), tiếp tục mặt cắt khác." rồi "Không có Taluy đủ điều kiện bo trong cửa sổ. CPDG dừng."
timeline: Báo cáo sau quick task 261027-qk9 thêm input Đáy đắp; thời điểm phát sinh chính xác chưa được xác nhận.
reproduction: Chạy H566, chọn hai góc vùng quét. Native log đọc 771 marker, ghép cặp/vùng được 1; tiếp theo đọc U và hiện hai cảnh báo trên. Chưa có tọa độ giao/marker/đáy, entity type hay danh sách layer thực từ bản vẽ.

## Constraints

- Tiếp tục GSD, sửa tối thiểu sau khi có bằng chứng và hồi quy offline.
- Không đọc/mở/sửa DWG; không AutoCAD, GUI, COM hay MCP host; không tự duyệt checkpoint.
- Giữ giao đứng tại X tâm bbox, lấy giao Taluy gần nhất duy nhất; so giao chưa dịch với upper TK đăng ký; seed -0.1; không bỏ cổng đáy thật/cùng mặt cắt/vùng/OwnerID.
- Không git add, commit, push, reset, stash hay đổi branch/index. Có nhiều thay đổi đã staged bởi bên ngoài lượt sửa này; phải giữ nguyên staging và nội dung có sẵn.
- HEAD bắt đầu: d6244f15f3a4799edff6822a390b1f3ce75536fc; branch v1.4.
- Worktree base check: shouldDegrade=true, fork-ref-unknown; xử lý tuần tự trong working tree, isolation=none.
- UTF-8 BOM và CRLF cho LSP/DCL. Chạy Python Windows qua uv, PYTHONUTF8=1.

## Eliminated

- hypothesis: Toán giao đứng `cp-dap-hit` sai (tâm bbox chiếu lên Taluy, chọn giao gần nhất duy nhất) và/hoặc so sánh với tim đăng ký sai.
  evidence: Differential fuzz với tham chiếu Python độc lập trên hình học survey-size: 0/250 mismatch (một drawing) và 0/800 mismatch (nhiều hình), gồm thứ tự đỉnh ngược và offset lớn. `cp-reg-recs` bỏ vị trí sort (`mapcar 'cdr`), nên các accessor (nth 5 upper TK, nth 6 bottom, nth 14 tdot) đúng.
  timestamp: 2026-10-27
- hypothesis: `cp-dap-bottom-hit` chọn sai cạnh đáy thật gần nhất phía dưới.
  evidence: Differential fuzz 0/200 mismatch với tham chiếu độc lập; vẫn đúng khi seed nằm sát/qua đáy và khi cạnh đáy đảo chiều.
  timestamp: 2026-10-27
- hypothesis: Bộ lọc vòng tròn trạm/bbox của pool Đáy đắp tự nó gây false negative.
  evidence: Nếu giao điểm cuối nằm trong bán kính (điều `cp-dap-point-p` đòi), bbox của đáy buộc phải chạm vòng tròn, nên `cp-k98-buckets` không thể loại nó. Kiểm chứng end-to-end: rad 3.125 → "Taluy ngoài vùng"; rad 10 → "Đáy đắp ngoài vùng"; rad 15 → job [7.5,-5.1,0]. Đây là thiếu bán kính, không phải lỗi pool.
  timestamp: 2026-10-27
- hypothesis: Hai cảnh báo thuộc cùng một Taluy và cùng một nguyên nhân.
  evidence: Log native không có handle/tọa độ; hai dòng có thể thuộc hai Taluy khác nhau. Không được giả định; đã thêm định danh từng Taluy vào mỗi dòng từ chối.
  timestamp: 2026-10-27
- hypothesis: Hình học Đáy đắp trong fixture/`out/previews` đại diện được mặt cắt native đang lỗi.
  evidence: Chỉ có fixture DAU_CO/entdauco và preview tổng hợp; không có Taluy/Đáy đắp thật của mặt cắt người dùng. Mọi kết luận hình học native phải chờ UAT.
  timestamp: 2026-10-27

## Evidence

- timestamp: 2026-10-27
  checked: `cp-bo-run` (call site ~9515), `cp-dap-items`, `cp-dap-jobs`, `cp-dap-bottom-hit`, `cp-dap-hit`, `cp-k98-buckets`, `cp-dap-owner-p`, `cp-dap-point-p`, `cp-wall-drop`, `cp-lay-visible-p`, `cp-source-visible-p`.
  found: Pool Đáy đắp được dựng bằng `(cp-dap-items bottomlays (cp-wall-drop inrecs "H566_BO") T)`. `cp-wall-drop` là helper tường BOUNDARY và loại layer LOCKED: `(= 0 (logand 5 flags))` (bit 4 = locked). `cp-lay-visible-p` thì chấp nhận layer LOCKED (chỉ loại frozen/off); `cp-source-visible-p` dùng đúng contract đó. Khi pool rỗng, `cp-dap-bottom-hit` trả nil và `cp-dap-jobs` in thông báo "không có Đáy đắp thẳng dưới giao điểm".
  implication: Một layer Đáy đắp đang hiện nhưng LOCKED bị loại âm thầm trước khi bất kỳ cổng hình học nào chạy — trái contract "visible LOCKED is readable" của chính file.
- timestamp: 2026-10-27
  checked: Cô lập helper trên cùng một record đáy: `cp-wall-drop` vs `cp-dap-items`.
  found: Layer LOCKED → `cp-wall-drop` trả nil, `cp-dap-items` trả record; layer mở → cả hai trả record.
  implication: Khác biệt duy nhất là trạng thái LOCKED, không phải layer/type/hình học.
- timestamp: 2026-10-27
  checked: End-to-end trước sửa với Taluy hợp lệ, đáy thẳng dưới, layer đáy LOCKED (Taluy mở và Taluy LOCKED).
  found: Đáy LOCKED → 0 request, đúng chuỗi "Bỏ qua Taluy không có Đáy đắp thẳng dưới giao điểm (thieu-day-dap), tiếp tục mặt cắt khác." + "Không có Taluy đủ điều kiện bo trong cửa sổ. CPDG dừng."; đáy mở → 1 request; Taluy LOCKED (đáy mở) vẫn → 1 request.
  implication: Đây là defect tái hiện được bằng chính defun thật, khớp thông báo người dùng, và không phải do Taluy bị lock.
- timestamp: 2026-10-27
  checked: RED tươi bằng cách chỉ vá bytes trong bộ nhớ cho evaluator đọc (không sửa file): trả call site về `cp-wall-drop`.
  found: `RED_CONFIRMED: (['\nCPDG: đọc nét mặt cắt', '\nCPDG: đọc U', '\nBỏ qua Taluy B [TALUY] tâm=(15.000,-19.500) (0 đáy cùng vùng) không có Đáy đắp thẳng dưới giao điểm (thieu-day-dap), tiếp tục mặt cắt khác.', '\nKhông có Taluy đủ điều kiện bo trong cửa sổ. CPDG dừng.'], [])`.
  implication: Dòng chẩn đoán mới chỉ đúng Taluy và cho thấy 0 đáy cùng vùng; hồi quy bắt đúng lỗi, không phải test hình thức.
- timestamp: 2026-10-27
  checked: Toàn bộ evaluator offline sau sửa.
  found: `scripts/check_kl_export.py` PASS, exit 0 (gồm case_dap_bottom_guard); `scripts/check_low_line.py` PASS, exit 0; `git diff --check` exit 0; LSP/DCL UTF-8 BOM, CRLF-only, 0 lone LF; `load_source()` (đã chạy trong evaluator) khẳng định cân bằng ngoặc. `scripts/check_cpdg_boundary.py` không chạy/không sửa: đã biết fail sẵn ở HEAD vì thiếu `cp-log-tag` (`'the run label must be a local'`), không liên quan.
  implication: Sửa không phá các hồi quy hiện có; đây vẫn là bằng chứng offline, không phải native.
- timestamp: 2026-10-27
  checked: `git diff --cached --check` (chỉ đọc).
  found: Một cảnh báo whitespace staged sẵn ở `.planning/debug/autolisp-net-thap-offscreen.md:83` ("new blank line at EOF"), file của phiên khác; các file thuộc lượt sửa này sạch.
  implication: Không đụng vào staged/unrelated; không phải lỗi do thay đổi này.

- timestamp: 2026-10-27
  checked: Điều phối viên kiểm tra patch và bổ sung bằng chứng số cho cảnh báo thiếu đáy.
  found: Diagnostic ban đầu chỉ có handle/layer/tâm bbox/số đáy ở nhánh thiếu đáy; không chứa giao Taluy hoặc tim/seed ở chính dòng đó. Hồi quy mới RED (exit 1, thiếu `tim=(`); đã thêm `tim=(X,Y)`, `giao=(X,Y)` chưa dịch và `seedY=` với 6 số thập phân vào tag dùng chung, không đổi cổng hình học hay quét thêm entity. Full `check_kl_export.py` sau sửa PASS exit 0 (bao gồm hồi quy diagnostic); `check_low_line.py` PASS exit 0; `git diff --check` exit 0; LSP/DCL vẫn BOM và CRLF-only.
  implication: Log native kế tiếp đủ phân biệt tâm bbox, giao Taluy, tim đăng ký và seed thay vì suy diễn từ hai câu cảnh báo chung. Kết quả native vẫn chưa có; trạng thái `awaiting_human_verify` được giữ nguyên.

## Resolution

reasoning_checkpoint:
  hypothesis: "`cp-bo-run` dựng pool Đáy đắp qua `cp-wall-drop`, helper tường BOUNDARY loại layer LOCKED; layer Đáy đắp hiện nhưng LOCKED bị bỏ khỏi pool, nên `cp-dap-bottom-hit` trả nil dù hình học đáy có thật, và `cp-dap-jobs` báo thiếu Đáy đắp rồi CPDG dừng."
  confirming_evidence:
    - "`cp-wall-drop` loại cờ 4 (locked); `cp-lay-visible-p`/`cp-source-visible-p` chấp nhận layer LOCKED — hai contract mâu thuẫn cho cùng một pool chỉ đọc."
    - "Cô lập: cùng record, LOCKED → cp-wall-drop nil / cp-dap-items record; mở → cả hai record."
    - "End-to-end trước sửa: đáy LOCKED → 0 request + đúng hai cảnh báo; đáy mở → 1 request; Taluy LOCKED vẫn chạy."
  falsification_test: "Nếu đáy LOCKED vẫn tạo được job trước sửa, hoặc nếu pool rỗng không phải nguyên nhân của 'thieu-day-dap', hồi quy RED sẽ không tái hiện đúng chuỗi thông báo."
  fix_rationale: "Pool Đáy đắp là dữ liệu chỉ đọc, không phải tường BOUNDARY cần cấm sửa; dùng helper đúng contract visibility và giữ nguyên mọi cổng layer/type/region/space/cùng mặt cắt. Sửa tại nguồn dựng pool áp dụng cho mọi caller của DAP, không riêng mặt cắt báo lỗi."
  blind_spots: "Chưa chạy AutoCAD; trạng thái layer thật của người dùng chưa biết. Nếu Đáy đắp không LOCKED, lỗi còn lại có thể là layer list cấu hình, kiểu entity/đoạn thẳng, hoặc hình học ngoài vùng — chẩn đoán mới sẽ chỉ ra trong log native kế tiếp. Không có hình học thật của mặt cắt đang lỗi."
  candidate_causes:
    - "code: cp-bo-run dùng nhầm helper tường BOUNDARY (cp-wall-drop) cho pool Đáy đắp chỉ đọc"
    - "config/data: layer Đáy đắp ở trạng thái LOCKED trong bản vẽ người dùng; hoặc layer list/kiểu entity không khớp cấu hình"
    - "environment: trạng thái layer là thuộc tính bản vẽ, không quan sát được offline"
  and_gate: "no — chỉ một điều kiện (Đáy đắp trên layer hiện nhưng LOCKED) đủ tái hiện đúng hai thông báo; phần còn lại của luồng DAP không đổi."

root_cause: CONFIRMED OFFLINE. `cp-bo-run` dựng pool Đáy đắp bằng `cp-wall-drop`, helper của tường BOUNDARY có luật loại layer LOCKED (cờ 4). `cp-dap-items`/`cp-lay-visible-p` lại coi layer LOCKED đang hiện là đọc được. Vì vậy một Đáy đắp thật trên layer LOCKED bị loại khỏi pool; `cp-dap-bottom-hit` nhận pool rỗng, trả nil; `cp-dap-jobs` in "không có Đáy đắp thẳng dưới giao điểm (thieu-day-dap)" và CPDG dừng. Đây là defect tái hiện được bằng chính các defun và khớp thông báo native, nhưng chưa chứng minh được layer Đáy đắp trong bản vẽ của người dùng đang LOCKED (không có dữ liệu native).
fix: Thêm `cp-dap-bottom-recs` (chỉ loại layer kết quả/H566_BO, không áp luật lock của tường) và đổi call site `cp-bo-run` sang dùng nó; mọi cổng layer list, type, open/closed, đoạn thẳng, vùng, không gian, OwnerID và seed -0.1 giữ nguyên. Thêm `cp-dap-tag` và định danh từng Taluy trong mọi dòng từ chối (handle, layer, tâm bbox, tim đăng ký, seed, số đáy cùng vùng, lý do) — chỉ một lần đọc entity, không quét toàn bản vẽ, không sửa hình học.
verification: OFFLINE ONLY. Targeted `case_dap_bottom_guard` PASS. RED tươi (vá call site về `cp-wall-drop` chỉ trong bộ nhớ evaluator): đúng chuỗi "Bỏ qua Taluy B [TALUY] tâm=(15.000,-19.500) (0 đáy cùng vùng) không có Đáy đắp thẳng dưới giao điểm (thieu-day-dap), tiếp tục mặt cắt khác." + "Không có Taluy đủ điều kiện bo trong cửa sổ. CPDG dừng.", 0 job. Full `scripts/check_kl_export.py` PASS exit 0; `scripts/check_low_line.py` PASS exit 0; `git diff --check` exit 0; LSP/DCL BOM + CRLF-only + 0 lone LF; cân bằng ngoặc do `load_source()` khẳng định. `scripts/check_cpdg_boundary.py` KHÔNG chạy/không sửa (fail sẵn ở HEAD, không liên quan). Native AutoCAD UAT CHƯA thực hiện; trạng thái layer và hình học thật của người dùng chưa được xác minh.
files_changed: [autolisp/hoang_566.lsp, scripts/check_kl_export.py, .planning/debug/dap-bottom-false-negative.md]
