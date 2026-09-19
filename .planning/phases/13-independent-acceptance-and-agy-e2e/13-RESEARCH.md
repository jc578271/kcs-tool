# Phase 13: Independent Acceptance and AGY E2E - Research

**Researched:** 2026-09-19
**Domain:** Independent hold-out acceptance measurement (extractor exactness/coverage), OFFICIAL-output verification against an approved reference set, real-AGY E2E evidence, CLI/MCP parity on one core
**Confidence:** HIGH for code/host/environment facts (all read or probed live this session); MEDIUM for the AGY evidence-capture mechanism (observed on this machine, one unprobed branch); LOW for anything about samples that do not exist

## Summary

Phase 13 is an **acceptance/measurement phase, not a build phase**. Its five requirements
(`EVAL-01/02/03`, `AGY-02`, `RUN-02`) are answered by three separate pieces of evidence, and
two of the three currently have **no machinery at all**:

1. **Nothing in `src/` scores extraction against gold.** A repo-wide search for `exactness`,
   `coverage`, `cannot_score` and `accuracy_not_demonstrated` returns zero hits in code; the
   scoring definitions exist only as prose in `REQUIREMENTS.md` and the Phase 09 eval docs
   (`.planning/phases/09-vector-pdf-and-xlsx-evidence/eval/`). There is also no artifact that
   *locks* a scoring catalog (sources+hash, scored regions/fields, matching rules version,
   extractor/config version, reviewer). Both are new work. The raw material for scoring does
   exist and is well-suited: every vector proposal and OCR proposal carries an
   `extractor_original` snapshot taken before any edit.
2. **No independent hold-out exists on this machine or in this repo.** Verified by enumerating
   every PDF and raster file under `templates/`: four PDFs and exactly one raster image
   (`templates/coc_tre_km119/đơn đặt hàng.jpg`, 1282.5×1920 pt, zero text words — a genuine
   raster). None is an independent box-culvert hold-out; the KM122 sources are the recorded
   development set. `EVAL-01` therefore starts `accuracy_not_demonstrated` and can only move off
   that label through the D-01 user checkpoint.
3. **No culvert run exists at all.** `runs/` holds ten earthwork/tracer runs and zero culvert
   runs, so there is no closed reference set and no OFFICIAL output set for `EVAL-03` to verify
   against. EVAL-03 is blocked behind the same engineer decisions as CARRY-04.

The good news is that the *verification* half is largely built: `culvert_reconcile.verify_reference`
already re-reads both sides of a closed set and raises on the first divergent row with its locator;
`culvert_output.official_blockers` already enumerates the D-14 conditions; `promote_set` binds one
`culvert_release` token to the four staged file hashes; `audit.audit_payload` already produces the
per-decision classification. What is missing there is not a mechanism but a **run that has passed
through them**.

The AGY side produced the single most useful new finding of this research: the Antigravity CLI
host **does** persist a machine-readable record of every MCP tool call — the tool server name, tool
name, arguments and the returned envelope — in
`~/.gemini/antigravity-cli/conversations/<uuid>.db` (`steps` table, `step_type=132`, payload
`call_<id> | call_mcp_tool | {"Arguments":{…},"ServerName":"kcs","ToolName":"host_probe",…}` plus the
result JSON). That is real host log evidence for D-07 and it needs no new capability to read. What it
does **not** appear to record is the human's permission decision for an MCP tool call, and no
screenshot capability was observed anywhere in the host — so D-07's "ảnh thật" half still requires a
human at the machine, exactly as Phase 08 recorded when `evidence/screenshots/` came back empty.

**Primary recommendation:** Build one small `kcs_core` module (a locked-catalog + scorer + report
writer), reuse the existing XLSX path for the new gold/report workbooks, and spend the rest of the
phase on the D-01 sample checkpoint and the D-05/D-06 AGY sessions. Do not add an eval framework,
a scheduler, a second renderer or a new dependency — the scorer is a matching loop over JSON that is
already on disk.

## User Constraints (from CONTEXT.md)

### Locked Decisions

**Bộ mẫu và đáp án**
- **D-01:** **Chọn mẫu khi triển khai**: có checkpoint để người dùng chỉ định hồ sơ vector độc lập và scan rõ thật; công cụ kiểm nguồn, lập danh mục rồi trình khóa trước đánh giá. Chưa có mẫu thì giữ bước nghiệm thu chờ. Mốc 2 tài liệu vector + 2 scan thật vẫn là khuyến nghị chuẩn bị, không trở thành lời cam kết giao mẫu hoặc xác nhận cỡ mẫu đủ chỉ nhờ quyết định này.
- **D-02:** Công cụ tạo **phiếu nguồn với ô đáp án trống** để người dùng đọc hồ sơ và điền/kiểm. Không hiện kết quả extractor làm đáp án gợi ý trước khi khóa, không sao proposal rồi đổi nhãn thành ground truth. Danh mục trường/vùng và các thuộc tính critical phải kiểm được từ nguồn; không lấy riêng danh sách trường extractor đọc được làm mẫu số để bỏ sót phần khó.
- **D-03:** Phiếu đáp án là **workbook Excel mới**, thuận tiện kiểm nhiều trường: mã trường, nguồn/trang/vùng, giá trị, đơn vị, cấu kiện và ghi chú. Chỉ ghi file mới, không sửa hồ sơ nguồn. Ô đáp án trống; mọi giá trị/ngữ nghĩa được dùng làm chuẩn phải do người dùng điền/kiểm từ nguồn, không tự thành đáp án chỉ vì xuất hiện trong bảng gợi ý hoặc tên file.
- **D-04:** Sau khi điền Excel, **chính người dùng kiểm lại trong một lượt riêng trước khi khóa**. Trình đáp án cạnh nguồn theo nhóm trang/cấu kiện để đối chiếu và xác nhận nội dung cụ thể. Không bắt buộc thêm người thứ hai; tính độc lập bắt buộc là đối với extractor. Ghi đúng hành động/người kiểm đã xảy ra, không tự gán reviewer hoặc biến việc đã điền phiếu thành xác nhận khóa bộ.

**Phiên chạy AGY thật**
- **D-05:** **AGY dẫn từng chặng**: người dùng giao mục tiêu, AGY gọi đúng tool, trình nguồn/kết quả và dừng ở mỗi checkpoint cần người quyết. AGY chỉ điều phối qua KCS MCP/CLI theo `GEMINI.md`, không tự duyệt, tính ngoài `kcs_core`, gọi MCP lồng nhau hoặc dùng script tự tính thay tool dự án. Luồng phải thể hiện từ chối/sửa rồi duyệt và tiếp tục, không chỉ đường thuận lợi.
- **D-06:** Tổ chức **hai ca riêng**, một vector và một scan rõ thật, với run/bằng chứng riêng. Mỗi ca đi trọn phạm vi đã xác nhận từ nguồn → đề xuất → từ chối/sửa → duyệt → khối lượng/vật tư → Excel/PDF + audit. Không lấy vector đạt để che scan chưa chạy; không thay scan thật bằng raster twin. Hai ca E2E không tự thay toàn bộ corpus chấm hoặc biến nguồn phát triển thành hold-out; quan hệ giữa từng run và bộ nguồn được khóa phải rõ.
- **D-07:** Bằng chứng AGY là **log host + ảnh thật tại các mốc**: khám phá tool, dừng chờ, từ chối/sửa, người duyệt và nhận đầu ra; liên kết đúng run/nội dung/hash. Ảnh preview do tool sinh không phải ảnh host; file ảnh tồn tại không đủ chứng minh nó ghi lại thao tác cần kiểm. Không yêu cầu quay video. Research phải kiểm khả năng thu log/chụp và cơ chế xác nhận của host thật; thiếu bằng chứng thì ghi thiếu, không dựng lại ảnh/log hoặc giả accept.
- **D-08:** **Trình đối chiếu CLI cuối mỗi ca** vector/scan thay vì ngắt sau từng chặng. Bảng đối chiếu vẫn theo từng bước: cùng dữ liệu và quyết định nghiệp vụ → cùng chuỗi Decimal, lỗi và checkpoint; chỉ rõ bước lệch, giữ log, không chỉ so tổng cuối. Đây là lựa chọn thời điểm trình kết quả, không cho bỏ checkpoint, tái tạo phê duyệt người bằng agent hay chấp nhận kết quả lệch.

**Báo cáo nghiệm thu**
- **D-09:** Ngoài dữ liệu chấm/audit JSON, bàn giao báo cáo **Markdown + workbook XLSX mới**. Markdown tóm tắt kết luận/việc thiếu; Excel chứa điểm, đối chiếu chi tiết và lỗi có nguồn để lọc/kiểm. Không thêm PDF cho chính báo cáo đánh giá. Hai PDF tương ứng hai workbook khối lượng/vật tư của bộ đầu ra Phase 12 vẫn bắt buộc, không bị bỏ bởi lựa chọn này.
- **D-10:** Mở báo cáo bằng **trạng thái từng yêu cầu** `EVAL-01/02/03`, `AGY-02`, `RUN-02`: kết luận, bằng chứng và việc chặn; sau đó mới tới điểm vector/scan và chi tiết. Không gộp thành một chữ PASS hoặc dùng test kỹ thuật xanh thay nghiệm thu. Phân biệt chưa đo/thiếu dữ liệu, không chấm được, đã đo nhưng không đạt và đã đạt trên đúng bộ đã kiểm; giữ các nhãn hợp đồng như `accuracy_not_demonstrated` và `cannot_score`.
- **D-11:** Bảng **lỗi trích xuất trong báo cáo đánh giá nhóm theo file/trang/vùng**, để kiểm hết tại một vị trí rồi chuyển trang. Mỗi dòng vẫn có loại lỗi số, đơn vị, cấu kiện, hàng/cột hoặc locator để lọc/tổng hợp. Đây là bố trí báo cáo đánh giá, không thay queue xử lý bằng chứng đang gom theo nguyên nhân của Phase 09/10 và không làm mất mẫu số/đề xuất thừa hoặc trùng.
- **D-12:** Mỗi dòng lỗi có **đáp án, kết quả extractor nguyên gốc, locator và link ảnh vùng/file nguồn cục bộ**. Giữ ngữ cảnh tiêu đề/đơn vị, không nhúng lặp ảnh vào workbook. Phải phân biệt locator đối chứng với locator extractor khi chính vị trí nguồn bị sai; ảnh cần kiểm về đúng nguồn/hash, không dùng một crop đẹp để che lỗi liên kết. Không upload nguồn/ảnh ra ngoài.

**Khi ca kiểm chưa đạt**
- **D-13:** Nếu ca đã chấm xong nhưng trượt ngưỡng, **tiếp tục chấm các ca độc lập, an toàn trong bộ đã khóa rồi tổng hợp**; ca trượt vẫn là trượt. Lỗi nguồn/hash hoặc điều kiện an toàn chặn ngay phần phụ thuộc. Không bỏ ca/vùng khó khỏi mẫu số, sửa extractor giữa lượt rồi gộp kết quả, hoặc công bố đạt từ phần còn chạy được.
- **D-14:** Nếu lỗi AGY/Excel làm ca không đi tiếp được, **lưu lượt lỗi và sửa trong lượt riêng**: giữ log/file/checkpoint, chỉ rõ bước hỏng và cách tái hiện. Sau sửa có lượt kiểm lại phân biệt với lần thất bại; không xóa lịch sử, đổi nhãn lượt lỗi thành đạt hay ghép code/cấu hình khác nhau thành một lượt nghiệm thu. Giữ artifact/quyết định chưa đổi còn hợp lệ theo luật hiện có; điều này không yêu cầu xây hệ thống retry/job tổng quát.
- **D-15:** Trong lượt sửa riêng của quá trình nghiệm thu, **trình lỗi, tác động, hướng sửa và cách kiểm lại để người dùng quyết trước khi sửa code**. Không coi việc được phép đánh giá là quyền tự sửa. Số nguồn, đáp án, quy tắc và quyết định nghiệp vụ không thuộc quyền sửa lỗi kỹ thuật; thay đổi chúng cần căn cứ và xác nhận riêng. Đây là lựa chọn điều phối sửa lỗi Phase 13, không đổi cấu hình tự động toàn dự án.
- **D-16:** Nghi vấn đáp án chuẩn ghi sai được **gom thành phiếu cuối lượt để người dùng kiểm riêng từ hồ sơ gốc**. Giữ nguyên đáp án/điểm của lượt đã khóa. Chỉ sửa đáp án nếu có căn cứ độc lập với mong muốn khớp extractor, ghi lý do/phiên bản mới và chấm lại riêng; không ghi đè lịch sử hoặc coi kết quả extractor là thẩm quyền sửa gold.

**Hợp đồng kế thừa — không mở lại để lựa chọn**
- Ngưỡng trước sửa/duyệt vẫn là exactness ≥98% vector / ≥95% scan rõ và coverage ≥80% / ≥70%, đạt đồng thời. Khóa file/hash, vùng/trường, đáp án, quy tắc đối sánh/chuẩn hóa, phiên bản extractor/cấu hình và người kiểm trước đánh giá cuối. Không thay ngưỡng, dùng dung sai che lỗi chữ số hoặc chỉ chấm phần dễ.
- Chấm bản extractor nguyên gốc trước mọi sửa/chọn/duyệt của người. Đối sánh một–một; đề xuất thừa/trùng là lỗi, không giúp coverage; vùng abstain/từ chối trong tập đủ điều kiện đã khóa vẫn ở mẫu số coverage. Mẫu số 0 là `cannot_score`, không là 100%. Báo số đếm, tỷ lệ đúng trên toàn ground truth, nhập tay, lỗi số/đơn vị/cấu kiện/hàng–cột, locator riêng và giới hạn thống kê/tài liệu; không coi các field cùng bản vẽ độc lập hoàn toàn.
- Tách vector và raster/OCR, nhãn và bảng. Chữ khung tên không chứng minh bảng ảnh đã đọc. KM122 và raster twin đã dùng phát triển không là hold-out độc lập; PNG render không thay scan thật. Nếu tinh chỉnh extractor dựa trên hold-out, tập đó chuyển thành development và cần hold-out mới cho tuyên bố cuối. Không che việc sửa sau quan sát bằng cách đổi mã bộ mẫu.
- EVAL-03 đòi 0 critical sai, 0 dữ liệu bịa, 0 critical chưa giải và 100% dòng/công thức/tổng sau làm tròn khớp bộ tham chiếu tương ứng đã duyệt; tổng khớp tình cờ không đủ. Bộ tham chiếu chốt toàn phạm vi theo Phase 12 và có nguồn/rule/quyết định hiện hành; `_Chuan.xlsx`, số mua hoặc mâu thuẫn KM122 chưa giải không là đáp án. Phiếu đáp án trích xuất không tự thay bộ tham chiếu khối lượng hoặc duyệt phát hành.
- Giữ hai bước chốt tham chiếu và duyệt bộ file phát hành, OFFICIAL nguyên bộ hai XLSX + hai PDF + audit cùng phiên bản. Các blocker hiện có không bị nới; DRAFT phải có nhãn/danh sách chưa giải bên trong tài liệu, thiếu không thành 0, không bỏ phạm vi bắt buộc để giả tổng đầy đủ. Kết quả đạt một phần không đóng toàn phase/milestone; không release/tag từ việc hoàn tất code/report.
- Một `kcs_core` và shared operations/envelope cho CLI/MCP; AGY điều phối. Bảng parity có thể phân biệt metadata driver/path/thời điểm hợp lệ, nhưng không bỏ khác biệt giá trị, lỗi, checkpoint, quyền hoặc nguồn để làm hai kết quả trông giống nhau. Replay/test tự động không được gắn nhãn như một hành động duyệt mới của con người.
- Duyệt phải gắn nội dung/hash và hành động người thật; reviewer string/nhãn driver không đủ. Giữ `agent_param`/`human_confirmed: false` trung thực nếu chưa có cơ chế/bằng chứng phù hợp. Probe elicitation `cancel` không là `accept` trên một checkpoint nghiệp vụ. Phần nối duyệt người thật còn thiếu phải được research/plan giải quyết hoặc giữ chờ, không mượn override Phase 08.
- Nguồn bất biến, hash gốc không re-baseline; mọi ghi ở artifact/bản sao mới, không ghi đè đầu ra được chấp thuận. Đổi nguồn/nội dung/đơn vị/quy tắc/kết quả/file thì xét lại quyết định phụ thuộc; lịch sử append-only. Cống không AEA/GoldenProfile nền; JSON Decimal strings, quy tắc theo đơn vị/bước đã duyệt; giữ regression và đường XLSM Excel COM.

### Claude's Discretion

- Người dùng yêu cầu trực tiếp **research với Haiku**; scout chỉ đọc đã dùng Haiku. Dùng Haiku cho phần research Phase 13; không sửa model mặc định/config và không suy yêu cầu này sang các phase khác.
- Không có lựa chọn sản phẩm bổ sung được giao "tùy ý". Research/planning chọn cơ chế nhỏ nhất đáp ứng quyết định: tên operation/artifact, schema khóa bộ chấm, đường lưu cục bộ, layout sheet, matching đã khóa, phân loại trạng thái và kịch bản kiểm parity/E2E. Không hỏi lại các ngưỡng/phạm vi đã quyết.
- Tái dùng `extractor_original`, manifest/hash, ledger/provenance, pending, reference/output/audit, test parity và dependency hiện có. Không thêm framework đánh giá, job scheduler, web editor, kho dữ liệu hoặc renderer PDF mới vì suy đoán. Workbook đáp án/báo cáo mới dùng đường XLSX hiện có; không dùng openpyxl save KCS XLSM.
- Research kiểm chứng API/khả năng host và trạng thái code thực tế, không coi scout grep, ảnh chưa xem, stdio test hoặc trạng thái technical verification là bằng chứng nghiệm thu. Những warning đang ghi trong STATE là đầu mối kiểm phụ thuộc; không tự nhận toàn bộ backlog thành phạm vi sửa, cũng không bỏ lỗi an toàn còn ảnh hưởng đường nghiệm thu.

### Deferred Ideas (OUT OF SCOPE)

Không có ý tưởng mới ngoài phạm vi được yêu cầu. Các phương án không chọn (video, nhập đáp án qua hội thoại, báo cáo nghiệm thu PDF, ảnh nhúng Excel, tự sửa code trong lượt nghiệm thu) không phải cam kết bổ sung sau.

Thiếu hold-out, duyệt kỹ sư, reference thực hoặc bằng chứng AGY không bị chuyển sang future để đóng Phase 13: đó vẫn là điều kiện nghiệm thu hiện hành. Không mở rộng thành web editor, benchmark service, job/retry framework, cloud OCR hoặc thêm nghiệp vụ cống ngoài roadmap.

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| EVAL-01 | Locked comparison set + scoring protocol before final evaluation; dev/ hold-out split; missing sample or answer ⇒ `accuracy_not_demonstrated` | No hold-out exists (verified). No catalog/lock artifact exists. Reusable: `run.start_run` source hashing, `run.verify_sources` lock, `culvert.extractor_original`, Phase 09 `MATCHING-RULES.md` prose. D-01/D-02/D-03/D-04 checkpoint design below |
| EVAL-02 | Pre-edit extraction report on the hold-out meeting exactness ≥98%/95% and coverage ≥80%/70%, with counts, error classes, manual-entry rate, sample limits; 0 denominator ⇒ `cannot_score` | No scorer exists in `src/`. Raw material verified: `extractor_original` on both vector (`culvert.py:242`) and OCR (`culvert.py:415`) proposals; manual entry derivable by diffing `raw`/`value` against `extractor_original`; locator present on every record; `culvert.SCOPE_COMPONENTS` gives the component vocabulary |
| EVAL-03 | Verify OFFICIAL outputs on the approved set: 0 critical wrong, 0 fabricated, 0 unresolved critical, 100% row/formula/rounded-total match to the corresponding reference | Mechanisms exist: `culvert_reconcile.verify_reference` (raises on first divergent row, names expected/displayed/locator), `culvert_output.official_blockers`, `promote_set` (one `culvert_release` token over four sha256), `audit.audit_payload`. Blocker: no culvert run, no closed reference, no OFFICIAL set exists yet |
| AGY-02 | Full flow in real AGY (vector AND real scan) with host evidence + CLI comparison; unit/stdio tests do not close it | Host evidence mechanism found and verified: AGY conversation DB records `call_mcp_tool` with `ServerName`/`ToolName`/`Arguments` + returned envelope. Elicitation wiring gap confirmed (`official_provenance(human_evidence=…)` never passed by any caller). Screenshots not automatable — human required |
| RUN-02 | Same data/decisions via CLI or MCP ⇒ same Decimal strings, errors and checkpoints from shared `kcs_core` ops; AGY orchestrates only | Parity harness exists: `tests/test_kcs_mcp.py::normalize_payload` + three-driver tests; 76 MCP tools vs 76 CLI-reachable ops through `src/kcs_core/ops.py`. What is missing is a *run-level* step-by-step parity table (D-08), not parity itself |

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Hold-out source verification + catalog lock (D-01) | `kcs_core` (new small module) | CLI/MCP op wrappers | Hashing and locking already live in `run.py`; the catalog is a run-shaped artifact and must be reproducible headlessly, not hand-edited |
| Gold answer sheet authoring (D-02/D-03/D-04) | Engineer (host Excel) | `kcs_core` XLSX writer | D-02/D-04 forbid pre-filling extractor results; the tool writes the **empty** sheet and the engineer fills + re-checks it |
| Scoring (exactness / coverage / locator / manual rate) | `kcs_core` | — | One numeric path; must be callable from CLI, MCP and tests so the score cannot differ between drivers (RUN-02) |
| Acceptance report (D-09..D-12) | `kcs_core` (Markdown + XLSX writer) | — | Same reason; the report is derived data, never hand-authored |
| OFFICIAL verification (EVAL-03) | `kcs_core` (existing `culvert_reconcile` + `culvert_output` + `audit`) | CLI/MCP wrappers | Already owned by these modules; Phase 13 must not add a second verification path |
| AGY orchestration + host evidence (D-05..D-07) | AGY host | `kcs_mcp` tools | AGY drives; the core never orchestrates and never calls another MCP server |
| CLI parity table (D-08) | `kcs_core` (report writer) + test harness | CLI/MCP | Comparison of two driver outputs must be a shared-core function, not an ad-hoc script |
| Human approval binding (D-07, MAP-07) | `kcs_mcp` (elicitation round-trip) | `kcs_core.profile.official_provenance` | The core already refuses unbacked `human_confirmed`; only the MCP layer can perform the round-trip |

## Standard Stack

**Phase 13 introduces no new dependency.** Every capability below already exists in the pinned set.

### Core (existing — no change)

| Library | Version | Purpose in Phase 13 | Why This |
|---------|---------|---------------------|----------|
| Python | 3.12.10 (venv verified) | Scorer, catalog lock, report writers, parity driver | Already the shared-core runtime; `PYTHONUTF8=1` required for Vietnamese text/paths |
| openpyxl | 3.1.5 | Write the **new** gold-answer workbook and the **new** report workbook | Same XLSX path Phase 12 used for new workbooks; NEVER `save()` a KCS `.xlsm` |
| pymupdf | 1.28.2 | Read source pages for the local region-image link (D-12), vector word extraction for scoring input | Already the only PDF reader in the project |
| pydantic | 2.13 | Catalog/score/report models; `Decimal` fields serialize as strings | Consistent with the rest of the project; JSON-mode Decimal-as-string is the golden format |
| `decimal.Decimal` (stdlib) | — | All thresholds, ratios and score arithmetic | Never `float`, never builtin `round()` |
| pywin32 | 312 | Excel COM only if a **staged XLSM** must be touched | Phase 13 writes new `.xlsx`; COM is not needed for the gold/report workbooks |
| pytest | 9.1.1 | Wave-0 tests for catalog/scorer/report contracts | Existing suite (`PYTHONUTF8=1 uv run python -m pytest -q --tb=short`) |

### Supporting (existing, read-only reuse)

| Library | Purpose | When to Use |
|---------|---------|-------------|
| `kcs_core.run` | `sha256_file`, `start_run`, `verify_sources` | Source hashing + lock for the hold-out catalog |
| `kcs_core.profile` | `summary_hash`, `official_provenance`, `token_valid` | Catalog/score artifact hashing; approval provenance |
| `kcs_core.culvert` | `load_proposal`, `load_grid`, `extractor_original`, `SCOPE_COMPONENTS`, `LOCATOR_SPACE` | Scoring input, without touching edited views |
| `kcs_core.culvert_reconcile` | `verify_reference`, `_mandatory_scope`, `rows_path` | EVAL-03 row-level comparison |
| `kcs_core.culvert_output` | `official_blockers`, `staged_entries`, `export_manifest` | EVAL-03 whole-set conditions |
| `kcs_core.audit` | `audit_payload`, `classify_decisions` | "0 critical unresolved" evidence, read-only |
| `kcs_core.ops.envelope` | The five-key envelope + exit codes | Every new op returns the same contract |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| A small `kcs_core` scorer over persisted JSON | pandas / a benchmark framework | Ragged Vietnamese evidence records, not dataframes; forbidden by CONTEXT (no eval framework) |
| Markdown + XLSX report | PDF report | Explicitly deferred (D-09) |
| Reading the AGY conversation DB for host logs | Re-implementing a client-side logger | The DB is the host's own record; a side logger would prove nothing about the host |
| Existing `official_provenance(human_evidence=…)` | A second approval model | Core already refuses unbacked `human_confirmed`; a second model would be a second truth |

**Installation:** none. No `uv add`, no lockfile change.

**Version verification:** no version changes to verify (no new packages). Existing versions were
confirmed live this session: venv reports Python 3.12.10, `pymupdf` 1.28.2 (from
`op_ocr_status`), and the venv's pywin32 imports cleanly.

## Package Legitimacy Audit

**This phase installs no external packages.** No new dependency, no version bump, no lockfile
change; therefore no `checkpoint:human-verify` install gate is required.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| openpyxl | PyPI | published 2024-06-28 | not reported | foss.heptapod.net/openpyxl/openpyxl | [SUS] | Already-pinned dependency; verdict is a seam artifact (see note) |
| pymupdf | PyPI | published 2026-08-06 | not reported | github.com/pymupdf/pymupdf | [SUS] | Already-pinned dependency; seam artifact |
| pydantic | PyPI | published 2026-08-28 | not reported | github.com/pydantic/pydantic | [SUS] | Already-pinned + human-approved in Phase 08; seam artifact |
| pywin32 | PyPI | published 2026-06-04 | not reported | github.com/mhammond/pywin32 | [SUS] | Already-pinned dependency; seam artifact |
| mcp | PyPI | — | not reported | github.com/modelcontextprotocol/python-sdk | [SUS] | Already-pinned + human-approved (06-05); seam artifact |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none *new*

*Note on the [SUS] verdicts:* `gsd-tools query package-legitimacy check --ecosystem pypi` returned
`SUS` for all five, with reasons limited to `unknown-downloads` (its PyPI download-count signal
returned `null` for every package in this environment) and `too-new` for pydantic (its *latest*
publish date, not its install date). Every one of these packages is already declared in
`pyproject.toml`, already installed in `.venv`, and several carry recorded human approvals from
Phases 06/07/08 in STATE. None is introduced by Phase 13. The planner should not insert an install
checkpoint for a package the phase does not install.

## Architecture Patterns

### System Architecture Diagram

```
      ENGINEER (host machine: Windows 11 + Excel + AutoCAD)
              │                                   │
              │ D-01 designates hold-out          │ D-05 goals, decisions
              ▼                                   ▼
   ┌──────────────────────────┐        ┌────────────────────────────┐
   │ templates/<independent>  │        │  AGY (antigravity-cli)     │
   │  vector PDF / real scan  │        │  orchestrates only         │
   └──────────┬───────────────┘        └───────────┬────────────────┘
              │ read-only                            │ MCP (stdio)
              │                                      │  no nested MCP
              ▼                                      ▼
   ┌──────────────────────────────────────────────────────────────────┐
   │  kcs_core.ops  — one envelope: ok | paused | error                │
   │  (CLI  kcs …  ═══════  MCP  kcs/tool  — same functions)           │
   └───────┬──────────────────────┬───────────────────────┬───────────┘
           │                      │                       │
           ▼                      ▼                       ▼
 ┌──────────────────┐  ┌─────────────────────┐  ┌─────────────────────┐
 │ eval catalog lock│  │ extractor_original  │  │ reference / output  │
 │ + gold sheet     │  │ proposals & grids   │  │ / audit (Phases 09– │
 │ (sources+hash,   │─▶│ (vector + OCR)      │  │  12, unchanged)     │
 │ regions, rules,  │  └──────────┬──────────┘  └──────────┬──────────┘
 │ extractor ver,   │             │                        │
 │ reviewer)        │             │                        │
 └────────┬─────────┘             │                        │
          │                       ▼                        ▼
          │            ┌──────────────────────┐  ┌─────────────────────┐
          └───────────▶│  SCORER              │  │  EVAL-03 verify     │
                       │  exactness/coverage  │  │  verify_reference + │
                       │  locator / manual    │  │  official_blockers  │
                       │  0 denom ⇒          │  │  + audit_payload    │
                       │  cannot_score        │  └──────────┬──────────┘
                       └──────────┬───────────┘             │
                                  ▼                         ▼
                       ┌──────────────────────────────────────────────┐
                       │ ACCEPTANCE REPORT (Markdown + new XLSX)      │
                       │ per-requirement status head, then vector/    │
                       │ scan scores, then error table grouped by     │
                       │ file/page/region with gold ↔ raw ↔ locator   │
                       └──────────────────┬───────────────────────────┘
                                          ▼
                       ┌──────────────────────────────────────────────┐
                       │ EVIDENCE (.planning/phases/13-…/evidence/)   │
                       │ AGY host log extract + screenshots + hashes  │
                       │ (runs/ and out/ are gitignored — copy here)  │
                       └──────────────────────────────────────────────┘
```

Trace the primary use case: engineer designates a hold-out (top-left) → core hashes and locks it
into the catalog → for the EVAL path, `extractor_original` records feed the scorer, which produces
scores that only the report writer consumes; for the AGY path, the same core ops are driven from
AGY, whose own DB is the log evidence; the two paths meet again in the report and in the CLI parity
table at the end of each run.

### Evidence Locality Inventory

Phase 13 differs from earlier phases in that most of its evidence is generated **outside git**.
This is the exact analogue of a rename phase's runtime-state problem and must be planned for:

| Location | Holds | In git? | What Phase 13 must do |
|----------|-------|---------|------------------------|
| `runs/<run_id>/` | Every decision, proposal, reference, staged export, audit | **No** (`runs/` gitignored) | Copy the evidence-of-record (or a hash manifest) under `.planning/phases/13-…/evidence/` |
| `out/` | Prior earthwork outputs | **No** (`out/` gitignored) | Not Phase 13 evidence; do not treat as a source |
| `templates/` | Hold-out and development sources | **No** (`templates` gitignored) | Record absolute path **and** sha256 in the catalog; the catalog is the git-visible artifact |
| `~/.gemini/antigravity-cli/conversations/*.db` | AGY host record of MCP tool calls | No (outside repo) | Extract the kcs `call_mcp_tool` rows into a committed Markdown/JSON evidence file, hashed |
| `~/.gemini/antigravity-cli/log/cli-*.log` | AGY process log | No | Copy + hash the session's log file, or record its name/hash |
| `~/.gemini/antigravity-cli/mcp/kcs/*.json` | Cached MCP tool schemas the host listed | No | Record the file count at session time (see Pitfall 4 — the cache is currently stale) |
| `.planning/phases/13-…/evidence/screenshots/` | Human screenshots (S-marks) | Yes | Must be populated by a human; Phase 08's equivalent is empty and is a recorded broken window (#3) |

### Recommended Project Structure

```
src/kcs_core/
├── eval.py            # NEW: catalog lock + scorer + report writers (single small module)
├── ops.py             # + op_eval_* wrappers returning the standard envelope
├── culvert.py         # read-only source of extractor_original / SCOPE_COMPONENTS
├── culvert_reconcile.py  # read-only source of verify_reference (EVAL-03)
└── culvert_output.py     # read-only source of official_blockers (EVAL-03)
src/kcs_cli/main.py    # + `kcs eval …` subcommands
src/kcs_mcp/server.py  # + `eval_*` typed tools; + elicitation round-trip wiring
tests/
├── test_eval.py       # NEW: Wave-0 catalog/scorer/report contracts
└── test_kcs_mcp.py    # extend with eval parity + elicitation-accept cases
.planning/phases/13-independent-acceptance-and-agy-e2e/
├── evidence/          # NEW: host-log extract, screenshots/, hashes manifest
└── 13-RESEARCH.md, 13-*.md
```

One new core module, not a package. If a second module appears it should be a split of `eval.py`,
not a subsystem.

### Pattern 1: Score against `extractor_original`, never against the live record

**What:** `culvert.propose_fields` writes `extractor_original` as a deep snapshot beside the mutable
`raw`/`value`, and `edit_fields` rewrites only `value`/`raw`/`status`/`conflict_group`, leaving the
snapshot intact. The OCR path does the same, snapshotting pass-1 readings before any pick.
**When to use:** Always, for EVAL-02. This is what makes "before any human edit" a fact rather than a
convention.
**Example (shape verified this session):**

```python
# Source: src/kcs_core/culvert.py:236-247 (vector) — verbatim keys
record = {
    "evidence_id": evidence_id,
    "raw": raw,
    "value": value,
    "locator": locator,
    "status": "proposed",
    "extractor_original": {
        "raw": raw,
        "value": value,
        "locator": dict(locator),
    },
}
```

Manual-entry detection follows from the same snapshot without any new bookkeeping:

```python
# a record the engineer typed over: extractor still says the machine reading
manual = rec["raw"] != rec["extractor_original"]["raw"]
```

### Pattern 2: One-to-one matching with explicit error classes

**What:** The matching rules are already written down verbatim in
`.planning/phases/09-vector-pdf-and-xlsx-evidence/eval/MATCHING-RULES.md`, which quotes
`REQUIREMENTS.md` rather than inventing anything. The scorer implements them, it does not redefine
them.
**When to use:** EVAL-02 exclusively.
**Rules to implement (verbatim from MATCHING-RULES.md → REQUIREMENTS.md):**

- `exactness = số đề xuất critical đúng / tổng đề xuất critical không abstain`
- `coverage = số trường critical trong ground truth có đề xuất tương ứng / tổng trường critical có mặt trong tập nguồn đủ điều kiện đã khóa`
- each proposal matches at most one ground-truth field; extras/duplicates are errors and never raise coverage
- a wrong-but-matched field still lowers exactness; report correct-over-all-ground-truth separately
- zero denominator ⇒ `cannot_score`, never 100%
- rejected regions stay in the coverage denominator
- vector and scan scored separately; an embedded image table is scored in the raster/OCR group
- locator correctness scored separately

### Pattern 3: Envelope contract for every new op

**What:** Every op returns exactly five keys and a status from a closed set; the CLI maps status to
an exit code.
**Example (verified this session):**

```python
# Source: src/kcs_core/ops.py:117-128 — verbatim
    return {
        "status": status,
        "data": data,
        "artifacts": list(artifacts or []),
        "checkpoints": list(checkpoints or []),
        "errors": list(errors or []),
    }


def exit_code(status: str) -> int:
    """CLI exit mapping (D-10): 0 ok, 1 error, 2 paused or blocked."""
    return _EXIT_CODES.get(status, 2)
```

New eval ops must reuse `envelope()`; a `cannot_score` result is `paused` with the label in `data`,
not `ok` with a zero score.

### Pattern 4: Bind a real human decision through elicitation, not a reviewer string

**What:** `official_provenance` already refuses an unbacked human claim; the MCP layer is the only
place that can observe the human round-trip.
**Example (core guard, verbatim):**

```python
# Source: src/kcs_core/profile.py:120-133 — verbatim
    if evidence.get("human_confirmed") is True:
        elic = evidence.get("elicitation") or {}
        if (
            evidence.get("mechanism") != "elicitation"
            or elic.get("action") != "accept"
            or not str(elic.get("message_hash") or "").strip()
            or not str(elic.get("at") or "").strip()
        ):
            raise ValueError(
                "human_confirmed=true requires mechanism 'elicitation' with an "
                "elicitation block recording action 'accept' plus the message "
                "hash and time of the host round-trip; the core refuses to "
                "certify a human action it did not observe (D-01, D-02)"
            )
```

The SDK shape that fills that block (verified by reading the installed package this session):

```python
# Source: .venv/Lib/site-packages/mcp/server/elicitation.py:17-36 — verbatim
class AcceptedElicitation(BaseModel, Generic[ElicitSchemaModelT]):
    """Result when user accepts the elicitation."""

    action: Literal["accept"] = "accept"
    data: ElicitSchemaModelT


class DeclinedElicitation(BaseModel):
    action: Literal["decline"] = "decline"


class CancelledElicitation(BaseModel):
    action: Literal["cancel"] = "cancel"


ElicitationResult = AcceptedElicitation[ElicitSchemaModelT] | DeclinedElicitation | CancelledElicitation
```

`ctx.elicit(message, schema)` is the entry point (`mcp/server/fastmcp/server.py:1206`), and
`kcs_mcp/server.py:1023` already uses it for the probe.

### Anti-Patterns to Avoid

- **Scoring the live proposal instead of `extractor_original`:** an edited record would be scored as
  extractor success, which the acceptance contract forbids outright.
- **Treating `status == "ok"` on a probe-shaped op as human confirmation:** Phase 08 recorded the
  AGY host answering the probe with `cancel`; D-02 of the acceptance contract says a probe `cancel`
  is not an `accept` on a business checkpoint.
- **Writing evidence into `runs/` only:** `runs/` is gitignored, so a report that links only into
  `runs/` links into nothing after a clone. Copy or hash-manifest into `evidence/`.
- **A second verification path for EVAL-03:** `verify_reference` + `official_blockers` are already
  the sanctioned gate; re-deriving the conditions in a report writer would let the report and the
  release gate disagree.
- **Removing a hard region from the denominator after seeing a bad score:** explicitly forbidden;
  the rejected region stays in coverage.
- **Pre-filling the gold sheet from the extractor:** D-02 forbids it and it destroys the independence
  EVAL-01 exists to prove.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Source hashing + change detection | A new hasher / mtime check | `kcs_core.run.sha256_file` + `verify_sources` | 1 MiB chunked sha256, lock semantics (`source_missing` / `source_hash_mismatch`) already tested; mtime is explicitly rejected style elsewhere (Pitfall 8, Phase 12) |
| Content-hash binding for decisions | A new hash convention | `kcs_core.profile.summary_hash` | `sort_keys=True, ensure_ascii=False` is the established canonical form; `token_valid` reads the same field |
| Approval provenance shape | A new approval record | `official_provenance(...)` | Already fails closed on unbacked `human_confirmed`; already carries gate/action/summary_text/canonical_payload/reviewer |
| New workbook authoring | A bespoke XLSX writer | `openpyxl.Workbook()` following `culvert_output._sheet/_append` | Same library, same draft/naming discipline, same "new file only" rule |
| Region image link (D-12) | A new PDF renderer | `pymupdf` page pixmap of the stored region rect | PyMuPDF is already the only renderer; a second one would drift |
| Row/formula/total comparison for EVAL-03 | A parallel comparator | `culvert_reconcile.verify_reference` | It already re-reads both sides, checks the pinned `source_sha256`, and raises on the first divergent row naming expected/displayed/locator |
| Whole-set OFFICIAL conditions | A report-local checklist | `culvert_output.official_blockers` (read-only) | `audit.py` already calls it; a second list would let the report and the release gate disagree |
| Cross-driver comparison | An ad-hoc diff script | `tests/test_kcs_mcp.py::normalize_payload` + `TRANSPORT_KEYS` | The exclusion set (driver/timestamp/created_at/generated_at/at + run-relative paths) is already the agreed contract |
| AGY host log capture | A client-side logger or a reconstructed transcript | The host's own `conversations/*.db` + `log/cli-*.log` | A side logger proves nothing about the host; D-07 rejects reconstructed evidence |

**Key insight:** almost everything Phase 13 needs already exists as a function with a test. The
genuinely new surface is small: *catalog lock*, *scorer*, *report writer*, *host-log extract*,
*elicitation wiring*. Anything beyond those five is a violation of the "no eval framework"
constraint.

## Common Pitfalls

### Pitfall 1: `runs/` and `templates/` are gitignored, so the report's links rot

**What goes wrong:** the report links `runs/…/culvert/reference.json` and `templates/…/01_BVTC….pdf`.
Neither path is in git (verified in `.gitignore`: `templates`, `runs/`, `out/`). A reader who clones
the repo finds dangling links and the acceptance evidence becomes unverifiable.
**Why it happens:** run artifacts are legitimately local-only by design (source safety), and the
report is written by an agent that can see them.
**How to avoid:** every report link is paired with a sha256 and, where the artifact is small and
non-source, a copy under `.planning/phases/13-…/evidence/`. Sources themselves are never copied —
record absolute path + sha256 only, exactly as `run.json` does.
**Warning signs:** a report whose only pointer to a score is a path under `runs/`.

### Pitfall 2: A "0 proposals matched" run silently becomes a 100% pass

**What goes wrong:** an empty hold-out slice, or a region list that came out empty, yields
`denominator = 0`. A naive `correct/total` implementation divides by zero, and a defensive
`if not total: return 1.0` produces a perfect score.
**Why it happens:** the natural defensive instinct ("no failures ⇒ pass") is exactly backwards here.
**How to avoid:** the acceptance contract fixes this: `Mẫu số bằng 0 là cannot_score, không phải
100%`. Implement it as an explicit branch that returns the `cannot_score` label and a `paused`
envelope; write the Wave-0 test for it before the scorer body.
**Warning signs:** any ratio computed without a `total > 0` guard that raises or labels.

### Pitfall 3: Scoring the edited view, or scoring a region the engineer rejected

**What goes wrong:** after a rejection/edit pass, the live proposal JSON no longer holds the raw
machine reading; scoring it inflates exactness. Separately, dropping rejected regions shrinks the
coverage denominator.
**Why it happens:** the live JSON is what a naive reader loads first.
**How to avoid:** score only `extractor_original`; keep every locked region and every rejected
region in the coverage denominator. Both rules are verbatim in the acceptance contract.
**Warning signs:** a scorer that imports `load_proposal` and reads `["raw"]` directly.

### Pitfall 4: The AGY MCP tool cache on this machine is stale (58 vs 76 tools)

**What goes wrong:** `~/.gemini/antigravity-cli/mcp/kcs/` currently holds **58** cached tool schemas,
while `src/kcs_mcp/server.py` defines **76** `@mcp.tool()` functions. A Phase 13 session that reuses
the stale cache will not see the Phase 11/12 tools (`culvert_reference_close`,
`culvert_output_release`, `culvert_purchase_compute`, `culvert_takeoff_*`, …) and the E2E flow will
look impossible when it is merely un-listed.
**Why it happens:** AGY caches the tool list per server and only refreshes on reload.
**How to avoid:** the session checklist's first step is an MCP reload in AGY, then record the LIVE
tool count as host evidence (exactly what Phase 08's S1 mark did). Compare the recorded count with
the source-derived count of 76 — a mismatch is a named finding, not a silent retry.
**Warning signs:** "the tool isn't available in AGY" when the tool exists in `server.py`.

### Pitfall 5: The elicitation probe's `cancel` is mistaken for the business accept

**What goes wrong:** `host_probe` exists, the host declares elicitation support, the probe returns
`cancel` (recorded on 2026-09-09 in `runs/20260909-162008-agy-01-tracer/host_probe.json`), and a
later reader treats "elicitation works" as "the human approved".
**Why it happens:** the probe measures a *capability*, not a *decision*.
**How to avoid:** `official_provenance` already refuses an unbacked `human_confirmed`; the missing
half is the wiring — no op currently accepts or forwards `human_evidence` (verified: `ops.py` calls
`official_provenance` at only two sites, `:1159` and `:3787`, and neither passes it). Plan the
wire-through as its own task, with the probe result kept as a separate honest observation.
**Warning signs:** an approvals row claiming `human_confirmed: true` whose elicitation block has no
`message_hash`, or a report asserting human sign-off on the strength of the probe.

### Pitfall 6: Vietnamese text and cp1252 stdout

**What goes wrong:** Phase 12 artifacts and this project's sheet names contain `Lýtrinh`, `ĐO CHAT`,
`Km30+087`. Writing a report or printing a score outside a UTF-8 console raises
`UnicodeEncodeError` mid-run and leaves a partial artifact.
**Why it happens:** Windows console default codepage.
**How to avoid:** every writer opens with `encoding="utf-8"` (the existing code does), and commands
run with `PYTHONUTF8=1` (as `workflow.test_command` already does).
**Warning signs:** a report file that is truncated at the first Vietnamese header.

### Pitfall 7: Treating the technical test suite as acceptance

**What goes wrong:** 522 tests passed at Phase 12 close. That is not EVAL-02 and not AGY-02.
**Why it happens:** green suites feel like progress.
**How to avoid:** D-10 fixes it structurally — the report opens with per-requirement status, and no
technical-green claim may stand in for a measured score or a host session.
**Warning signs:** a report whose EVAL-02 row cites a test name.

### Pitfall 8: Two E2E runs leaking into each other's evidence

**What goes wrong:** the vector run and the scan run share a run directory, a screenshot folder, or
an export id; a strong vector result then appears to cover the scan case.
**Why it happens:** the convenient path is one run with two sources.
**How to avoid:** D-06 requires two separate runs with separate evidence. Give each its own run
label, its own evidence subdirectory, and its own CLI parity table (D-08).
**Warning signs:** a single `run.json` holding both a vector PDF and a scan for the E2E path.

## Code Examples

### Recording the AGY host's own tool-call log (new, small)

The host persists MCP calls in its conversation store. Verified this session by reading a real
session's DB: `steps.step_type = 132` rows carry a `step_payload` whose printable content includes

```
call_1739852 | call_mcp_tool | {"Arguments":{"run":"20260909-162008-agy-01-tracer"},"ServerName":"kcs","ToolName":"host_probe","toolAction":"Probing host elicitation capability","toolSummary":"Call kcs host_probe tool"}
```
followed by the returned envelope:
```
{"status": "ok", "data": null, "artifacts": ["D:\\cty566\\kcs-tool\\runs\\20260909-162008-agy-01-tracer\\host_probe.json"], "checkpoints": [], "errors": []}
```

A read-only extractor over that table is the host-log half of D-07:

```python
# Pattern verified against ~/.gemini/antigravity-cli/conversations/<uuid>.db
# schema: CREATE TABLE `steps` (`idx` integer, `step_type` integer, `status` integer,
#   `has_subtrajectory` numeric, `metadata` blob, `error_details` blob,
#   `permissions` blob, `task_details` blob, `render_info` blob,
#   `step_payload` blob, `step_format` integer, ...)
import re, sqlite3

CALL = re.compile(rb"call_[0-9]+ \| ([a-z_]+) \| (\{.*?\})", re.S)

def host_tool_calls(db_path):
    """[(tool, args_json_or_None, envelope_json_or_None)] for one AGY session."""
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    rows = []
    for (payload,) in con.execute("SELECT step_payload FROM steps ORDER BY idx"):
        blob = bytes(payload or b"")
        for tool, args in CALL.findall(blob):
            rows.append((tool.decode(), args.decode("utf-8", "replace")))
    return rows
```

Notes the planner must carry: the payload is a protobuf blob, so this is a **printable-string
extraction**, not a schema-stable parse — the evidence file must state that, and must be hashed.
Keep the raw DB copy beside the extract so the extraction itself is checkable.

### A `cannot_score` branch (the shape Wave 0 should pin)

```python
# Contract: REQUIREMENTS.md § Acceptance contract — "Mẫu số bằng 0 là cannot_score"
def coverage(matched: int, ground_truth: int) -> tuple[str, str]:
    if ground_truth <= 0:
        return "cannot_score", "0"          # never 1.0 / never 100%
    return "ok", str(Decimal(matched) / Decimal(ground_truth))
```

### Existing reuse for EVAL-03 (no new code)

```python
# Source: src/kcs_core/culvert_reconcile.py:1354-1413 (verify_reference, verbatim excerpt)
        displayed = (fresh.get("sides") or {}).get(role)
        if str(displayed) != str(expected):
            problems.append(
                f"reference row {row_id}: expected {expected!r} but this run "
                f"displays {displayed!r} for the {role!r} side (locator {locator})"
            )
    if problems:
        raise ReconcileError(problems)
```

A not-yet-closed set is reported, not raised:

```python
# Source: src/kcs_core/culvert_reconcile.py:1368-1375 (verbatim excerpt)
    if not isinstance(stored, dict) or stored.get("status") != "closed":
        return {
            "status": "preparing",
            "version": (stored or {}).get("version"),
            "mandatory_scope": scope,
            "rows": rows,
            "blockers": _reference_blockers(scope, rows, _approved_rules(run_dir)[1]),
        }
```

`op_culvert_reference_verify` maps that to `ok` / `paused` accordingly
(`src/kcs_core/ops.py:3580`).

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| MCP stdio smoke script as integration evidence | Host-originated AGY session with the host's own log | Phase 08 (2026-09-09) | `scripts/mcp_stdio_smoke.py` is explicitly labelled "NOT AGY host evidence"; RUN-02/AGY-02 need the host record |
| Probe elicitation as a capability test | A bound business-checkpoint round-trip whose `accept` is recorded with message hash + time | Phase 13 (planned) | Closes MAP-07's named follow-up; the core guard already exists, the wiring does not |
| Per-op parity unit tests | Step-by-step CLI parity table per E2E run | Phase 13 (planned) | RUN-02 asks for an artefact, not a passing test |
| Hand-written answers | Blank gold sheet filled and re-checked by the engineer | D-02/D-03/D-04 (this phase) | Independence of the gold set is the whole point of EVAL-01 |

**Deprecated/outdated:**
- Any roadmap note saying "OCR chưa cài / Tesseract missing" is stale — `op_ocr_status` run live this
  session returns `engine: pymupdf-bundled-tesseract`, `vie: true`, `eng: true`, `smoke.ok: true`.
- The AGY tool cache (`~/.gemini/antigravity-cli/mcp/kcs/`, 58 files) is stale against the 76 tools
  currently defined in `src/kcs_mcp/server.py`.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | AGY does not record an Ask-mode permission grant for an MCP `call_mcp_tool` step | Code Examples / Pitfall 5 | Observed only as an absence: 4 conversation DBs contain non-empty `permissions` blobs, all naming `command`/`read_file`, none naming an MCP tool. The absence is silence about MCP entries, so it is **not** evidence they are never written. If wrong, the human-approval half of D-07 can be evidenced from the DB and fewer screenshots are needed |
| A2 | AGY exposes no screenshot capability, so checkpoint screenshots are a human action | Evidence Locality Inventory / Pitfall 4 | Tool names seen in the host record are `view_file`, `list_dir`, `find_by_name`, `grep_search`, `run_command`, `call_mcp_tool` — no capture tool. If AGY does have one, D-07's screenshot half becomes automatable |
| A3 | The `mcp` 1.x SDK is the version the AGY host will negotiate in the Phase 13 session | Pitfall 5 | Verified locally (venv pin `mcp[cli]>=1.17,<2`), and Phase 08 observed the host declaring elicitation. A host-side upgrade could change the round-trip |
| A4 | `templates/coc_tre_km119/đơn đặt hàng.jpg` is a real scan rather than a screenshot | Summary | Verified as raster (0 text words, single 1282.5×1920 pt image, DCTDecode-quality JPEG) but its *content* was not read; whether it is a "clear scan" usable for EVAL-01 is the user's D-01 call |
| A5 | No hold-out exists anywhere reachable from this repo | Summary / EVAL-01 | Verified by enumerating `templates/**` for PDFs and rasters and by confirming zero culvert runs under `runs/`. A hold-out stored outside these paths is possible but would still be user-designated at D-01 |
| A6 | The `SUS` verdicts from the seam's package-legitimacy check are artifacts of a missing downloads signal | Package Legitimacy Audit | The seam reported `weeklyDownloads: null` for every package; if the signal were live, `openpyxl`/`pymupdf`/`pywin32`/`mcp` would very likely rate `OK` |

## Open Questions (RESOLVED)

1. **Which documents will the engineer designate as the independent hold-out, and does a genuine
   clear scan of a box-culvert BOQ exist on this machine?**
   - What we know: four PDFs and one raster exist under `templates/`; none is an independent
     box-culvert hold-out (verified). The raster is a purchase order; the two KM122-adjacent PDFs are
     development data.
   - What's unclear: whether the engineer has material outside this repo to bring in.
   - Recommendation: plan the D-01 checkpoint as a first-class task that can **end in the honest
     `accuracy_not_demonstrated` state**. Do not let EVAL-02's scorer be gated on its outcome —
     build and Wave-0-test the scorer against synthetic fixtures so it is ready either way, and let
     the report say `accuracy_not_demonstrated` when the catalog has no locked samples.
   - RESOLVED: D-01 is the blocking-human checkpoint in 13-06 Task 1. The engineer names absolute
     vector/scan paths or the standalone token `none`. Missing samples keep catalog status
     `accuracy_not_demonstrated`. The 13-03 scorer is Wave-0 tested on synthetic gold and is not
     gated on D-01. 2+2 remains a collection recommendation, not a delivery.

2. **Is the box-culvert E2E flow reachable on a real scan at all before Phase 13 runs?**
   - What we know: the OCR path is fully implemented and the runtime is ready (verified live). But
     the scan E2E case (D-06) needs a real clear scan of a culvert table; the one raster on disk is
     not one.
   - What's unclear: whether the vector E2E case can run while the scan case is deferred.
   - Recommendation: plan the two E2E runs as independent tasks with independent evidence. D-06
     forbids letting the vector result cover the scan case, and it equally forbids substituting a
     raster twin. A missing scan is a named gap in the report, not a reason to stall the vector run.
   - RESOLVED: 13-07 Task 3 is an independent scan AGY run or a named gap (`no_independent_scan` /
     `ocr_not_ready` / `host_failed`). Vector E2E (13-07 Task 2) does not cover the scan case.
     Raster twin and PNG render are not substitutes (D-06).

3. **Will the engineer accept an elicitation round-trip inside AGY as the approval mechanism?**
   - What we know: the host declares elicitation support; a real round-trip returned `cancel` in the
     Phase 08 probe; the core guard for a valid `accept` exists but no op forwards `human_evidence`.
   - What's unclear: whether the AGY host actually renders a form the engineer can accept at a
     business checkpoint (the probe's `cancel` may have been a dismissal of a test form).
   - Recommendation: plan a small, early task that runs one elicitation round-trip inside AGY on a
     throwaway checkpoint and records what actually happened — observed behaviour, not assumed. If
     the host does not render, keep `agent_param`/`human_confirmed: false` and record the gap, per
     the inherited contract "giữ agent_param/human_confirmed: false trung thực".
   - RESOLVED: 13-05 maps SDK accept/decline/cancel onto `official_provenance`. 13-07 Task 1 runs
     one throwaway elicitation in real AGY and records accept, cancel, or error. That observation
     is not a business approve. If the host does not render, keep `agent_param` /
     `human_confirmed: false`.

4. **What exactly is "0 critical chưa giải" for EVAL-03, mechanically?**
   - What we know: `audit.audit_payload` classifies every decision as effective/stale/etc.;
     `culvert_output.official_blockers` enumerates the release conditions;
     `culvert_reconcile._mandatory_scope` derives the mandatory row set from what the run recorded.
   - What's unclear: whether "critical unresolved" should be read as "a non-empty
     `official_blockers` list" or as "any row `pending` in `pending.json`".
   - Recommendation: define it as the conjunction the release gate already uses
     (`official_blockers == []` **and** a `culvert_release` token hashing the staged set), so the
     report cannot disagree with the gate. Confirm the exact predicate during planning from
     `ops.op_culvert_output_release`.
   - RESOLVED: `unresolved_critical` is `official_blockers == []` AND current `culvert_release`
     `token_valid` AND existing `culvert_reconcile.verify_reference` (catch first-row
     `ReconcileError` → not pass). No closed reference ⇒ EVAL-03 stays `not_measured` or
     `preparing`, never pass. Do not reimplement `verify_reference`. The D-10 cell cannot follow
     the release gate alone. 13-07 OFFICIAL path records that `verify_reference` call.

5. **Does the locked catalog need a run directory, or a standalone artifact?**
   - What we know: D-01 wants file/hash + scored regions/fields + matching rules + answers +
     extractor/config version + reviewer locked before evaluation. `run.json` already holds
     sources-with-hash and a lock state; gold answers must not live in `run.json`.
   - What's unclear: whether the catalog is best modelled as a run plus a catalog artifact, or as a
     standalone JSON under `.planning/phases/13-…/`.
   - Recommendation: prefer a run (`start_run` over the hold-out sources, giving free hashing and
     lock) **plus** one `eval/catalog.json` under it, and mirror the catalog into the phase evidence
     folder (Pitfall 1). This reuses `start_run`/`verify_sources` rather than inventing a lock.
   - RESOLVED: catalog is a run (`start_run` over the hold-out sources) plus `run/eval/catalog.json`,
     mirrored by hash into `.planning/phases/13-…/evidence/`. Gold lives in `gold.xlsx` / `gold.json`,
     not in `run.json`.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python (venv) | Everything | ✓ | 3.12.10 at `.venv/Scripts/python.exe` | — |
| uv | Build/run/tests | ✓ | 0.11.28 | — |
| pytest | Validation | ✓ | 9.x (dev group) | — |
| PyMuPDF | Vector extraction, region images | ✓ | 1.28.2 (reported by `op_ocr_status`) | — |
| Tesseract via PyMuPDF bundle | Scan/OCR E2E (AGY-02, EVAL-02 scan half) | ✓ | `engine: pymupdf-bundled-tesseract` | — |
| tessdata vie + eng | OCR | ✓ | `vie: true`, `eng: true`; install recorded at `C:\Users\ngleh\AppData\Local\kcs-tool\ocr.json` (2026-09-14, sha256 for both files) | `kcs ocr --setup --confirm` |
| Excel COM | Phase 12 output PDFs (still required); NOT needed for the new gold/report XLSX | ✓ | `Excel.Application` ProgID registered | — |
| AutoCAD COM / AutoCAD MCP | Only if the E2E case must re-export a DXF from a DWG | ✓ | `AutoCAD.Application` ProgID registered | Reuse a committed DXF/PDF fixture |
| AGY CLI (`antigravity-cli`) | AGY-02 | ✓ | host dirs present; latest session log `cli-20260914_230931.log` | — |
| `kcs` MCP entry in AGY config | AGY-02 | ✓ | `C:\Users\ngleh\.gemini\config\mcp_config.json` → `.venv\Scripts\python.exe -m kcs_mcp` | — |

**Missing dependencies with no fallback:**
- **Independent hold-out samples.** No vector and no real clear scan of a box-culvert BOQ exist in
  this repo or under `templates/`. This blocks EVAL-01/02 closure and milestone acceptance, and
  cannot be worked around by code. It must be resolved by the user at the D-01 checkpoint.
- **A closed culvert reference set and an OFFICIAL output set.** No culvert run exists at all
  (verified: zero culvert artifacts under `runs/`). EVAL-03 has nothing to verify until a run has
  passed through Phase 12's two gates, which in turn needs the engineer's KM122 conflict decisions
  (CARRY-04).

**Missing dependencies with fallback:**
- **Checkpoint screenshots.** No host capture capability was observed. Fallback: the host
  conversation DB record of each MCP call (tool, arguments, returned envelope) plus a human-taken
  screenshot set; if screenshots cannot be produced, record the gap honestly rather than
  reconstructing them (D-07, and the Phase 08 precedent where `evidence/screenshots/` is empty).
- **Non-empty `permissions` record for an MCP call.** Not observed. Fallback: elicitation-accept
  wiring, which records the human action inside the server instead of relying on the host.

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 9.x with `anyio` (in-process MCP client) |
| Config file | `pyproject.toml` (`[tool.pytest.ini_options]`, `pythonpath = ["src"]`, `addopts = ["--import-mode=importlib"]`, markers `requires_excel`, `requires_tessdata`) |
| Quick run command | `PYTHONUTF8=1 uv run python -m pytest -q --tb=short tests/test_eval.py` |
| Full suite command | `PYTHONUTF8=1 uv run python -m pytest -q --tb=short` (the value of `workflow.test_command`) |
| Baseline at phase start | 522 tests passed, 0 critical at Phase 12 close |

### Phase Requirements → Test Map

| Req ID | Behaviour | Test Type | Automated Command | File Exists? |
|--------|-----------|-----------|-------------------|--------------|
| EVAL-01 | A catalog with no locked samples reports `accuracy_not_demonstrated`, never "passed" | unit | `… pytest -q tests/test_eval.py -k catalog_unlocked` | ❌ Wave 0 |
| EVAL-01 | Catalog hash covers sources + regions + rules version + extractor version + reviewer | unit | `… pytest -q tests/test_eval.py -k catalog_lock` | ❌ Wave 0 |
| EVAL-01 | A source whose bytes move locks the catalog, mirroring `verify_sources` | unit | `… pytest -q tests/test_eval.py -k catalog_source_moved` | ❌ Wave 0 |
| EVAL-02 | Zero denominator ⇒ `cannot_score`, never 100% | unit | `… pytest -q tests/test_eval.py -k cannot_score` | ❌ Wave 0 |
| EVAL-02 | Exactness uses `extractor_original`; an edited record still scores as the machine reading | unit | `… pytest -q tests/test_eval.py -k extractor_original_only` | ❌ Wave 0 |
| EVAL-02 | One-to-one matching: a duplicate/extra proposal is an error and never raises coverage | unit | `… pytest -q tests/test_eval.py -k one_to_one` | ❌ Wave 0 |
| EVAL-02 | Vector and scan scored in separate groups; an embedded image table scores in the raster group | unit | `… pytest -q tests/test_eval.py -k group_split` | ❌ Wave 0 |
| EVAL-02 | Manual-entry rate derived from `raw != extractor_original.raw` | unit | `… pytest -q tests/test_eval.py -k manual_rate` | ❌ Wave 0 |
| EVAL-02 | Threshold evaluation is simultaneous (`exactness AND coverage`), per group | unit | `… pytest -q tests/test_eval.py -k thresholds` | ❌ Wave 0 |
| EVAL-03 | `verify_reference` raises on the first divergent row, naming expected/displayed/locator | integration | `… pytest -q tests/test_culvert_reconcile.py -k reference` (existing body) | ✅ |
| EVAL-03 | A not-yet-closed set reports `preparing` (paused), not a pass | integration | `… pytest -q tests/test_culvert_output.py -k doc07` (existing bodies) | ✅ |
| EVAL-03 | Report's unresolved-critical predicate is official_blockers empty AND current culvert_release token_valid AND existing verify_reference (no closed set ⇒ not_measured/preparing) | unit | `… pytest -q tests/test_eval.py -k unresolved_predicate` | ❌ Wave 0 |
| AGY-02 | Host-log extractor pulls `call_mcp_tool` rows (tool + arguments + envelope) from a synthetic DB | unit | `… pytest -q tests/test_eval.py -k host_log` | ❌ Wave 0 |
| AGY-02 | Elicitation accept ⇒ valid `human_evidence`; decline/cancel ⇒ unchanged honest default | unit | `… pytest -q tests/test_kcs_mcp.py -k elicitation` | ❌ Wave 0 |
| AGY-02 | E2E evidence links resolve and every hash matches its artefact | unit | `… pytest -q tests/test_eval.py -k evidence_links` | ❌ Wave 0 |
| RUN-02 | Three drivers (op / CLI / MCP) agree per step on the eval ops | integration | `… pytest -q tests/test_kcs_mcp.py -k parity` (pattern exists) | ✅ pattern / ❌ for the new ops |
| RUN-02 | Parity table is step-by-step and names a diverging step, not totals-only | unit | `… pytest -q tests/test_eval.py -k parity_table` | ❌ Wave 0 |

**Not automatable (record honestly, never fake):** the real AGY session itself, the engineer's D-04
re-check of the gold sheet, the human screenshots, and any measured score. These are human
checkpoints; the automated surface only guarantees the mechanism around them.

### Sampling Rate

- **Per task commit:** `PYTHONUTF8=1 uv run python -m pytest -q --tb=short tests/test_eval.py`
- **Per wave merge:** `PYTHONUTF8=1 uv run python -m pytest -q --tb=short`
- **Phase gate:** full suite green, **and** the acceptance report exists with a per-requirement
  status head that names a real blocker where one exists. A green suite alone does not close the
  phase (D-10).

### Wave 0 Gaps

- [ ] `tests/test_eval.py` — catalog lock/unlock, `cannot_score`, `extractor_original`-only scoring,
      one-to-one matching, group split, manual rate, simultaneous thresholds, unresolved predicate,
      host-log extract, evidence links, parity table
- [ ] `tests/test_kcs_mcp.py` — new `eval_*` parity bodies + elicitation-accept/decline/refuse bodies
- [ ] No new fixtures required: the existing `tests/fixtures/` (tracer DXF, PDF bytes helpers
      `_culvert_bytes`, `_culvert_mixed_bytes`, `_culvert_grid_bytes`) already cover the synthetic
      evidence shapes the scorer needs
- [ ] Framework install: none — pytest 9.x and anyio already installed

## Security Domain

`security_enforcement` is `true` and `security_asvs_level` is `1` in `.planning/config.json`
(verbatim: `"security_enforcement": true, "security_asvs_level": 1, "security_block_on": "high"`).

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | No accounts, no network auth; local single-user tool |
| V3 Session Management | no | No sessions beyond the local run directory |
| V4 Access Control | yes | The approval/eligibility gates already in place: reviewer gate, `official_provenance`, `token_valid`, per-op run-status check (`run is {status}; refusing to touch run artifacts`) |
| V5 Input Validation | yes | Path traversal refused before any write (`_proposal_path` / `png`/`pdfimg._valid_section_name`); `_PATCH_KEYS` allow-list; `patches` must be a non-empty dict; probe action must be in a closed set |
| V6 Cryptography | yes (hash only) | `hashlib.sha256` via `run.sha256_file` / `profile.summary_hash`; **never** hand-rolled crypto, no signing, no encryption |
| V7 Error Handling & Logging | yes | Five-key envelope, named errors, append-only ledger, nothing swallowed |
| V8 Data Protection | yes | Sources are read-only and never copied; no upload; D-12 explicitly forbids uploading sources/images |
| V12 Files & Resources | yes | New-file-only writes; `require_run_artifact` guards every run path; KCS `.xlsm` never re-saved |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Path traversal through a crafted id | Tampering | Reject before building the path (`culvert._proposal_path`, `pdfimg._valid_section_name`); new eval ops must call the same guards |
| Evidence forgery: a hand-written gold value or a reconstructed screenshot | Spoofing / Repudiation | D-02/D-04/D-07: blanks only, human re-check pass, host-originated logs, sha256 on every evidence artefact |
| Approving without a human (agent self-approval) | Elevation of Privilege | `official_provenance` raises on unbacked `human_confirmed`; `token_valid` requires a matching content hash; reviewer strings are never sufficient |
| Silent evidence loss (source overwritten, hash re-baselined) | Tampering | `verify_sources` locks and never re-baselines; `promote_set` refuses to overwrite an accepted set |
| Scoring on mutated state to inflate a metric | Tampering | Score `extractor_original` only; rejected regions stay in the denominator; matching is one-to-one |
| Unicode/path confusion in a Vietnamese filename | Tampering | `Path` + `encoding="utf-8"` everywhere; `PYTHONUTF8=1`; no `open()` without an explicit encoding |
| External link / macro damage when touching an `.xlsm` | Tampering | Phase 13 writes **new** `.xlsx` only; `shutil.copy2` + Excel COM remains the only XLSM path and is not needed here |

## Sources

### Primary (HIGH confidence)
- Live read of this repo's source, this session: `src/kcs_core/run.py`, `result.py`, `profile.py`,
  `culvert.py`, `culvert_reconcile.py`, `culvert_output.py`, `ops.py`, `src/kcs_mcp/server.py`,
  `tests/conftest.py`, `tests/test_kcs_mcp.py`, `pyproject.toml`, `.gitignore`
- Live read of the installed MCP SDK: `.venv/Lib/site-packages/mcp/server/elicitation.py:17-36`
  (verbatim `AcceptedElicitation` / `DeclinedElicitation` / `CancelledElicitation` /
  `ElicitationResult`) and `mcp/server/fastmcp/server.py:1206` (`async def elicit`)
- Live probe: `kcs_core.ops.op_ocr_status()` → engine `pymupdf-bundled-tesseract`, pymupdf 1.28.2,
  `vie: true`, `eng: true`, `smoke.ok: true`; install provenance in
  `C:\Users\ngleh\AppData\Local\kcs-tool\ocr.json`
- Live probe: Windows registry `Excel.Application` and `AutoCAD.Application` both present; venv
  pywin32 imports on Python 3.12.10
- Live inventory: `templates/**` PDF/raster enumeration; `runs/**` culvert-artifact enumeration;
  `.gitignore` contents
- Live read of the AGY host store: `~/.gemini/antigravity-cli/conversations/*.db` (`steps` schema and
  `call_mcp_tool` payload contents), `~/.gemini/antigravity-cli/mcp/kcs/` (58 cached schemas),
  `~/.gemini/antigravity-cli/log/cli-*.log`, `C:\Users\ngleh\.gemini\config\mcp_config.json`
- Static count: 76 `@mcp.tool()` functions in `src/kcs_mcp/server.py`
- `.planning/phases/09-vector-pdf-and-xlsx-evidence/eval/{DEV-SET,MATCHING-RULES,HOLD-OUT-PLAN}.md`
- `.planning/phases/08-carryover-gates-and-agy-tracer/evidence/{MAP-07-decision,AGY-session-checklist}.md`
  and `runs/20260909-162008-agy-01-tracer/host_probe.json`

### Secondary (MEDIUM confidence)
- `gsd-tools query package-legitimacy check --ecosystem pypi` — verdicts returned but the downloads
  signal was `null` throughout (see A6)
- `gsd-tools query research-plan` / `research-store` / `classify-confidence` — seam used for the MCP
  elicitation questions; context7 was indicated but no context7 tool is exposed in this environment,
  so the answers were taken from the installed SDK instead and stored at MEDIUM

### Tertiary (LOW confidence)
- Nothing in this document rests on web search. All external-facing claims were replaced with local
  reads or live probes; items that could not be verified are listed in the Assumptions Log.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — no new packages; every version read from the live venv or a live op
- Architecture: HIGH — all reuse points read from source this session; the AGY evidence mechanism
  observed directly on this machine's host store
- Pitfalls: HIGH for 1–3, 5–8 (each traced to a file or a live probe); MEDIUM for 4 (the AGY tool
  cache count is a snapshot, and the host may refresh on its own)
- Sample-availability claims: HIGH that none exists *in this repo*; the user may hold material
  elsewhere

**Research date:** 2026-09-19
**Valid until:** 2026-10-19 for the code-side facts (stable); **7 days** for the AGY host facts
(`~/.gemini/antigravity-cli/` contents change with every session, and the AGY CLI is on version
1.2.0 per its own log)
