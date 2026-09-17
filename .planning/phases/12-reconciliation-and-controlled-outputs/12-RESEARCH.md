# Phase 12: Reconciliation and Controlled Outputs - Research

**Researched:** 2026-09-17
**Domain:** Culvert BVTC–takeoff reconciliation, purchase/order tables, controlled XLSX+PDF release, culvert-domain audit gate
**Confidence:** HIGH for in-repo code facts (every one read this session); MEDIUM for host/Excel behaviours (one is an empirically broken API with a documented in-repo workaround); LOW/unverified items are listed in the Assumptions Log.

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Ghép dòng đối chiếu
- **D-01:** Công cụ **đề xuất cặp/nhóm dòng BVTC–bóc tách rồi trình người dùng duyệt**, dựa trên danh tính cấu kiện, vật liệu, đơn vị và phạm vi, kèm nguồn hai phía. Cho giữ, sửa hoặc bỏ đề xuất; chưa rõ thì để chờ. Không ghép theo số gần nhau, tên file `_Chuan`, hoặc tổng mong muốn; ghép được không có nghĩa đã giải chênh lệch hay chọn bên đúng.
- **D-02:** Nếu BVTC có một dòng tổng còn bóc tách có nhiều dòng chi tiết **cùng phạm vi**, trình **tổng kèm dòng con**: tổng BVTC ↔ tổng nhóm bóc tách với danh sách thành viên cụ thể để kiểm/duyệt. Từng dòng con vẫn truy được, không phân bổ ngược tổng BVTC thành số thiết kế giả cho từng dòng, không cộng trùng cha–con. Phải nói rõ mức đối chiếu là nhóm, không tuyên bố từng dòng con đã có đối chứng BVTC riêng.
- **D-03:** Điều chỉnh có căn cứ riêng và đã được duyệt nằm ở **cột riêng**: BVTC, bóc tách hình học, điều chỉnh, số sau điều chỉnh, cùng căn cứ/quyết định. Không ghi ngược vào hình học, không tạo dòng bù chỉ để khớp tổng, không tự chấp nhận điều chỉnh quan sát trong workbook. Cột sau điều chỉnh không tự thay số BVTC, takeoff, expected value hay cơ sở mua; vai trò sử dụng phải rõ trong quyết định tương ứng. Giữ được chênh lệch hai phía ban đầu.
- **D-04:** Cho **duyệt nhóm các dòng có cùng nguyên nhân/căn cứ**, với danh sách dòng và tác động từng dòng hiện rõ; người dùng có thể bỏ chọn phần chưa rõ. Mỗi dòng vẫn giữ trạng thái, nguồn và liên kết quyết định riêng. Không áp quyết định sang dòng mới/nội dung đã đổi, không dùng một ghi chú chung để đóng mọi mâu thuẫn trong run.

#### Vật tư/đặt hàng
- **D-05:** Chọn và duyệt **cơ sở BVTC hoặc bóc tách theo nhóm vật liệu**, ví dụ bê tông, thép, mối nối. Mỗi dòng mua ghi rõ cơ sở, giá trị nguồn và phạm vi sử dụng; không pha hai cơ sở trong cùng dòng. Buổi này chưa chọn cơ sở cụ thể cho bất kỳ nhóm KM122 nào; số đặt hàng trong workbook tham chiếu không tự cấp quyết định này.
- **D-06:** **Gom nhu cầu trong toàn phạm vi đã xác nhận theo vật liệu/quy cách**, chỉ gộp các phần cùng đơn vị, cơ sở và quy tắc mua; một dòng mua kèm danh sách cấu kiện đóng góp. Khác quy cách/cơ sở thì tách; không gom BVTC với takeoff, không cộng hai biểu diễn đơn vị của cùng một lượng. Quy tắc và bước làm tròn khi gom vẫn cần căn cứ/duyệt thực tế, không được chốt ngầm bằng quyết định bố trí nhóm này.
- **D-07:** Công cụ **khảo sát tập tài liệu đã chọn và đề xuất bảng hao hụt, quy cách thương phẩm, quy đổi/làm tròn số mua**, có nguồn, phạm vi áp dụng và ví dụ tác động để người dùng sửa/duyệt. Thiếu căn cứ thì để thiếu; không mặc định hao hụt 0%, chiều dài thanh/ống hoặc một công thức `ROUNDUP` từ hồ sơ chưa duyệt. Không tự tìm nguồn bên ngoài hoặc thêm tài liệu vào run.
- **D-08:** **Kiểm/chốt kết quả mua theo từng nhóm vật liệu**, trình lượng gốc → hao hụt/quy đổi → số mua và phần dư do làm tròn có thể kiểm. Nhóm thiếu vẫn chờ; duyệt một nhóm không làm cả bảng đủ điều kiện OFFICIAL. Phần dư số học không được mô tả là phương án cắt tối ưu hoặc chứng minh cắt đủ từng chi tiết; chỉ áp phương pháp/quy tắc đã có căn cứ và được duyệt.

#### Bố cục Excel/PDF
- **D-09:** Bàn giao **hai workbook riêng**: một XLSX khối lượng + đối chiếu, một XLSX vật tư/đặt hàng. **Mỗi workbook có PDF tương ứng**; cùng mã lần xuất/phiên bản và liên kết audit để không lẫn số mua với số thiết kế/bóc tách. Đây là các file đầu ra mới, không ghi lại các workbook nguồn.
- **D-10:** Workbook khối lượng **mở bằng tổng hợp**: phạm vi, trạng thái và tổng theo vật liệu; sau đó đối chiếu, rồi chi tiết cấu kiện. Tổng chưa đầy đủ phải có nhãn rõ và dẫn tới phần còn thiếu, không được xuất một con số trông như tổng toàn cống bằng cách bỏ dòng bị chặn.
- **D-11:** Bộ XLSX/PDF có **phụ lục đủ để kiểm trên bản in**: dòng chính mang mã tham chiếu và nguồn ngắn; sheet/phần phụ lục trong cùng workbook/PDF chứa công thức, toán hạng, đơn vị, quy tắc và file/trang/vùng/ô. Audit JSON vẫn đi kèm nhưng không phải nơi duy nhất chứa diễn giải. Không cần nhúng toàn bộ tài liệu nguồn hoặc xây Excel formula engine; mọi số vẫn từ cùng lõi đã kiểm.
- **D-12:** **Bảng rộng ưu tiên A3 ngang**, giữ BVTC/bóc tách/điều chỉnh/chênh lệch cùng dòng khi bố trí; lặp tiêu đề khi sang trang. Không ép toàn bảng vào một trang hoặc thu chữ quá nhỏ. Khổ in của bảng ngắn, tên sheet, font, độ rộng cột và cách ngắt trang cụ thể là chi tiết planning; phải giữ đơn vị, identity và mã tham chiếu kiểm được.

#### Chốt chuẩn, phát hành
- **D-13:** Sau các lượt kiểm/duyệt nhóm, **đóng một bộ tham chiếu có phiên bản cho toàn phạm vi bắt buộc của run**, gồm nguồn, phạm vi, số đối chứng có locator, quy tắc và các quyết định liên quan. Còn thiếu thì giữ đang chuẩn bị, không đóng nhiều bộ một phần rồi gọi toàn cống là golden. Expected value phải có vai trò và căn cứ đã kiểm; không lấy filename, số mua hoặc mâu thuẫn chưa giải làm thẩm quyền. Bộ tham chiếu phát triển không tự thành hold-out độc lập.
- **D-14:** **Phát hành OFFICIAL nguyên bộ một lượt**: hai XLSX, hai PDF và audit cùng phiên bản. Khi một phần xuất/kiểm lỗi thì cả lượt chưa là OFFICIAL; không bàn giao một phần dưới nhãn đủ bộ. Bản đã phát hành trước nguyên vẹn; các artifact làm việc/chẩn đoán không được tự nâng thành chính thức. Không cần framework giao dịch tổng quát, nhưng kết quả bàn giao phải giữ tính trọn bộ này.
- **D-15:** **Hai bước duyệt riêng**: (1) chốt nguồn/số đối chứng/quy tắc của bộ tham chiếu; (2) kiểm đúng bộ XLSX/PDF/audit sẽ bàn giao rồi duyệt phát hành. Chốt bộ tham chiếu không tự cấp quyền phát hành file. Quyết định phát hành gắn đúng nội dung và bộ file đã trình; chạy lại/xuất lại hoặc đổi file không thừa hưởng quyền một cách ngầm định.
- **D-16:** DRAFT **được hiện giá trị nguồn/đề xuất và preview được phép để kiểm**, nhưng phải phân biệt rõ với số đã duyệt, có watermark và danh sách chưa giải **trong workbook/PDF**, cùng trạng thái audit; không chỉ thêm chữ DRAFT vào tên file. Quyền xem không cấp quyền tính từ toán hạng chưa đủ điều kiện, tự duyệt số hoặc đưa số chờ vào tổng đã chấp thuận. Dòng/phạm vi thiếu vẫn hiện, không thành 0.

#### Hợp đồng kế thừa — không mở lại để lựa chọn
- Một `kcs_core` cùng shared operations/envelope cho CLI/MCP; AGY chỉ điều phối theo `GEMINI.md`. Không kernel thứ hai, nested MCP, web app, cloud OCR hoặc gửi hồ sơ ra ngoài. Không đợi Phase 13 mới nối các thao tác Phase 12 vào hai driver.
- File nguồn bất biến, hash gốc không re-baseline; nguồn đổi/mất chặn phần phụ thuộc. Không ghi đè đầu ra đã chấp thuận. KCS XLSM giữ đường Excel COM, không openpyxl save; XLSX mới và PDF xuất từ chính workbook đầu ra phải khớp nội dung/vùng in.
- Các số phải truy được tới hash nguồn, trang/vùng/ô, cấu kiện/phạm vi, vai trò toán hạng, công thức, chuyển đơn vị, làm tròn và quyết định. Trích đúng nguồn, đủ điều kiện làm toán hạng, duyệt cách tính, giải mâu thuẫn, chốt tham chiếu và duyệt phát hành không phải cùng một hành động.
- Thay nguồn, tập trang/vùng, nội dung, đơn vị, nhóm dòng, công thức, bảng kg/m, quy tắc mua/làm tròn, điều chỉnh, kết quả hoặc file xuất thì kiểm lại hiệu lực quyết định phụ thuộc. Giữ lịch sử append-only, phần không đổi còn hợp lệ và preview trước–sau; chạy lại không phải đồng ý. Không bỏ conflict hoặc đổi nhãn vai trò để lách cổng.
- Reviewer string, driver hay metadata agent tự truyền không chứng minh người thật xác nhận. Không nâng `agent_param`/`human_confirmed: false` thành sign-off; chưa có bằng chứng cần thiết thì giữ chờ, không mượn override Phase 08.
- OFFICIAL chỉ khi **toàn bộ phạm vi bắt buộc** có dữ liệu, quyết định hiện hành và kiểm tra đạt; critical chưa giải thì chặn. Không bỏ các dòng/phạm vi bắt buộc để vượt cổng, không có đường bypass qua CLI/MCP. DRAFT được cho phép không có nghĩa có thể bỏ source/integrity guards.
- Giữ các quyết định Phase 11: gộp đốt có identity; phần cộng/trừ không cộng trùng cha–con; C25/C16 tách thượng/hạ lưu; C8 tách đá dăm; thép giữ ký hiệu/biến thể và kg/m được duyệt; mối nối giữ quy cách/đơn vị gốc. Số thiếu, mơ hồ, mâu thuẫn không thành 0; không suy hao hụt/neo/nối chồng hay số lượng để đủ bảng.
- Decimal trung gian và JSON strings; quy tắc cống riêng theo đơn vị/bước tính đã duyệt, không mặc định `GoldenProfile` nền 2dp. Giữ cặp tổng theo quy tắc/tổng các dòng hiển thị và chênh làm tròn của Phase 11; không dùng dung sai hay dòng điều chỉnh để che khác biệt hoặc lỗi chữ số.
- Vữa M100, móng giật cấp C25 và phần ngoài phạm vi giữ `observed_out_of_scope` cùng locator, không là dòng 0 hoặc khoản được cộng. C30 `1043.150 / 886.076 / 346.055`, đá dăm `83.190 / 83.20`, phạm vi hai đầu, sheet 2×2 và dòng điều chỉnh là các **ca cần kiểm/giải quyết**, chưa có đáp án được chọn ở đây.
- Thiếu hold-out độc lập/đáp án đã kiểm vẫn `accuracy_not_demonstrated`. Các ngưỡng nghiệm thu đã khóa không phải kết quả đo; code/golden tổng hợp hoặc đóng context không thay phê duyệt nghiệp vụ, kiểm chứng AGY thật hay nghiệm thu milestone.

### Claude's Discretion
- Không có lựa chọn sản phẩm bổ sung được giao "tùy ý". Research/planning chọn cách nhỏ nhất phù hợp 16 quyết định: module/schema/ID, tên operation/artifact/sheet, khóa ghép theo ngữ nghĩa, biểu diễn trạng thái, quy ước dấu chênh lệch có nhãn, cách lưu phiên bản và cơ chế phát hành trọn bộ.
- Tái dùng results/evidence/rules, source guards, content hash, ledger, pending và adapter hiện có. Phân biệt domain ở gate/audit, không gọi nguyên `ReconcileRow`, AEA, `GoldenProfile` hoặc golden gate nền cho cống. Không chốt một framework/ledger mới chỉ vì scout nêu đường dẫn ví dụ.
- Phiếu đề xuất/kiểm/duyệt dùng khả năng AGY/CLI/artifact đã kiểm chứng, không giả định canvas mới. Ưu tiên stdlib/dependency và native Excel sẵn có; không thư viện báo cáo/rounding/framework mới nếu không cần. Bố cục cụ thể không được làm mất watermark, phụ lục, các dòng chưa giải hoặc chữ dễ đọc.
- Không tự giải số liệu KM122, chọn nguồn thắng, đặt expected values hoặc duyệt hệ số để hoàn tất ca mẫu. Không cần quản lý kho, lịch sử mua hàng, tối ưu cắt, evaluator Excel tổng quát hay registry vật liệu liên dự án cho phạm vi này.

### Deferred Ideas (OUT OF SCOPE)
Không có ý tưởng mới ngoài phạm vi được yêu cầu. Hold-out và AGY E2E đầy đủ vẫn Phase 13. Các phương án không được chọn (ghép tay là đường bắt đầu duy nhất, workbook chung, A4 là khổ ưu tiên, chốt tham chiếu từng phần hoặc phát hành từng cặp) không phải cam kết làm thêm sau.

Không mở rộng sang tối ưu cắt, tồn kho, quy trình mua hàng, mẫu nghiệm thu cống đầy đủ, M100/móng giật cấp C25 hoặc framework xuất hồ sơ tổng quát. Các kiểm tra cần để giữ source/approval/output an toàn không được coi là tính năng tùy chọn rồi bỏ qua.

</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| REC-01 | Đối chiếu BVTC với bóc tách theo cấu kiện/vật liệu/đơn vị/phạm vi; hai phía, chênh lệch, trạng thái từng dòng; không chỉ so một tổng, không tự chọn phía gần số mong muốn | New culvert reconcile model (Pattern 1 + 2) that joins a BVTC-side reading (locator-bearing evidence from `culvert/xlsx/*.json` or `culvert/proposals|grids/*.json`) to a takeoff-side line (`takeoff/results.json` `qty_native`, never recomputed). `difference` stays the exact Decimal subtraction — the Phase 11 D-15 discipline is the reusable shape. Pairing is a proposal only (D-01), identity-keyed, never value-keyed |
| REC-02 | Ghi quyết định + căn cứ cho từng mâu thuẫn (khác phạm vi, sheet lẫn, ghi chú trái giá trị, dòng điều chỉnh); điều chỉnh tách khỏi hình học đo; vấn đề chưa giải vẫn hiện; không "sửa cho khớp" | Adjustment is its own column with its own decision id, computed at full precision into `after_adjustment` and written back NOWHERE (not `results.json`, not `lines.json`, not the reference set). Group approval reuses `official_provenance`/`token_valid`/`write_approvals` + a new `culvert_reconcile` gate key registered BEFORE the `areas:confirm` fall-through (`audit.py:344-395`) |
| REC-03 | Đóng bộ tham chiếu cống có phiên bản sau khi duyệt nguồn/phạm vi/quy tắc/quyết định; expected value truy tới dòng/cell/trang; golden dùng bộ này; không lấy `_Chuan.xlsx`, số mua, mâu thuẫn chưa giải làm thẩm quyền | New versioned reference artifact `run/culvert/reference.json` (payload carries `version`, sources with sha256, per-row `expected` + `locator`, rule hashes, decision ids) closed only when every mandatory scope row has data + a current decision + approved rules; otherwise it stays `preparing`. Built and tested against a labelled synthetic set (CONTEXT sanctions this); the KM122 reference stays unclosed until the engineer decides |
| DOC-04 | Xuất workbook XLSX mới: bảng khối lượng theo cấu kiện/vật liệu + bảng đối chiếu, có đơn vị, công thức/toán hạng hoặc tham chiếu audit cùng locator nguồn; nguồn và đầu ra đã chấp thuận không bị ghi đè | New plain `.xlsx` written with openpyxl 3.1.5 (the `dossier.write_checking` shape: `Workbook()`, no `.xlsm`, refuse an existing path, refuse a locked run). Reuse `dossier._unique_stem_paths` (`dossier.py:863-872`) for never-overwrite naming; `pdfimg.require_run_artifact` for path containment |
| DOC-05 | Xuất bảng vật tư/đặt hàng riêng từ cơ sở BVTC hoặc bóc tách đã chọn và duyệt, ghi rõ hao hụt, chiều dài thanh/ống thương phẩm, làm tròn số mua và đơn vị; số mua không thay khối lượng thiết kế/bóc tách | Second `.xlsx`. Purchase rule table stored as a FOURTH rule kind in the existing `culvert/rules/` store by extending `takeoff.RULE_KINDS` (`takeoff.py:104`) — propose/approve/stale-date/audit-key machinery is already generic (`_decision_key` → `culvert:rule:{kind}`, `_current_hashes` scans `rules/*.json`) |
| DOC-06 | Xuất PDF đúng bảng của workbook đầu ra bằng Excel COM, bảo toàn vùng in, kiểm tra nội dung khớp Excel; không viết lại nguồn, không openpyxl save KCS XLSM | Reuse `office.export_pdf` (`office.py:136-183`). **`ExportAsFixedFormat` is empirically broken in this host** (05-05 Rule-3 deviation) — `SaveAs(FileFormat=57)` on the selected print group is the working route. Print area / A3 landscape / repeated title rows / page header are set AT WRITE TIME with openpyxl (verified: `print_area`, `print_title_rows`, `print_title_cols`, `page_setup.paperSize=8`, `page_setup.orientation='landscape'`, `oddHeader`) |
| DOC-07 | DRAFT có watermark + danh sách chưa giải trong workbook/PDF khi còn vấn đề; OFFICIAL chỉ khi toàn bộ phạm vi bắt buộc có dữ liệu/quyết định/kiểm tra đạt; số thiếu không thành 0; dòng chưa giải không bị bỏ; CLI/MCP không có đường bypass | Draft/unresolved state is decided by a new culvert-domain accepted-conditions function; DRAFT = openpyxl page header text on every sheet + `Chưa giải` sheet + per-column `đề xuất`/`đã duyệt` labels + filename `-DRAFT` + audit `kind: draft`. Gate lives in `ops.op_*` only — no `--force` flag anywhere |
| AUD-03 | Audit pack cống truy mỗi số ra hash nguồn, trang/vùng/ô, cấu kiện, toán hạng, công thức, chuyển đơn vị, làm tròn và quyết định; đánh giá đầy đủ theo domain cống mà không đòi fixture K95/K98 không liên quan nhưng giữ kiểm tra an toàn dùng chung | `audit.py` gains a culvert-domain branch in `_accepted_blockers` (`audit.py:312-341`) that keeps the shared rows (run status active, decision-ledger effectiveness, output-not-overwritten) and drops the K95/K98 fixture requirement; `build_audit` gains `quantities["culvert"]` and `outputs["culvert_export"]`. The earthwork path must stay byte-identical (BASE-01) |

</phase_requirements>

---

## Summary

Phase 12 is an **additive** phase: it adds a culvert reconciliation/purchase/release domain on top of artefacts Phase 09–11 already persist. No new dependency, no new kernel, no new framework. Every capability it needs either already exists in `kcs_core` or is a straight extension of an existing module's shape.

Three findings dominate the research:

**1. The single highest risk is the earthwork golden coupling in the official gate.** `golden_gate.assert_official_writable` (`golden_gate.py:303-323`) calls `verify_golden`, which calls `load_tabular` and **fails closed with a `GoldenGateError` when there is no `tabular.json`** (`golden_gate.py:243-251`), and then evaluates BOTH K95 and K98 fixtures by name (`FIXTURE_NAMES`, `golden_gate.py:30`). Independently, `audit._accepted_blockers` (`audit.py:312-341`) always appends `"golden: no passing both-fixture verify (run kcs verify)"` when `golden_state.json` has no rows. A culvert run created from a PDF + XLSX has no tabular ingest, so under today's code a culvert run can **never** reach `OFFICIAL` and **never** reach `audit.json` (accepted). AUD-03 explicitly requires the opposite ("đánh giá đầy đủ theo domain cống mà không đòi fixture K95/K98 không liên quan nhưng vẫn giữ các kiểm tra an toàn dùng chung"). The fix must be a **domain discriminator, not a check deletion** — keep `verify_sources` status, the append-only decision ledger effectiveness, the no-overwrite guards and the path guards for both domains, and make the fixture check apply only where tabular data exists. The earthwork path must remain bit-for-bit behaviourally identical (BASE-01 is the standing regression contract).

**2. The Excel PDF path is already solved — but not by the API the docs recommend.** `ExportAsFixedFormat` fails with `Document not saved` even on a fresh workbook in this host (documented Rule-3 deviation, `05-05-SUMMARY.md:142-153`). The working route is `office.export_pdf` (`office.py:136-183`): hide non-print sheets, reorder tabs to the print list, `Activate()` + `Select()` the print group, `SaveAs(pdf_path, FileFormat=57)`. For Phase 12 the layout itself (A3 landscape, print area, repeated header rows, page header) can and should be written by openpyxl at workbook-build time — verified this session that openpyxl 3.1.5 round-trips `print_area`, `print_title_rows`, `print_title_cols`, `page_setup.orientation`, `page_setup.paperSize` and `oddHeader`. COM is then needed only for the PDF conversion (and optionally the content check).

**3. The purchase rule table gets its whole lifecycle for free by becoming a fourth rule kind.** `takeoff.RULE_KINDS = ("kgm", "conversion", "rounding")` (`takeoff.py:104`) is the closed vocabulary that `rule_path`, `propose_rule`, `approve_rule`, `audit._decision_key` (`culvert:rule:{kind}`) and `audit._current_hashes` (which globs `rules/*.json`) are all already generic over. Each kind loads only its own file (`_rounding_rows`/`_kgm_rows`/`_conversion_rows`, `takeoff.py:979-1009`), so a fourth kind cannot leak into takeoff compute. A new kind therefore needs: one tuple entry, one propose/discover op, one builder. The only repo test touching the tuple asserts `"conversion" in takeoff.RULE_KINDS` (`tests/test_culvert_takeoff.py:1100`) and stays green.

**Primary recommendation:** build the phase as **two new core modules plus targeted extensions** — a reconciliation/purchase model module and an output/gate module — reusing `takeoff.py` (rules, exclusions, results), `office.py` (PDF), `dossier.py` (`_write_json_atomic`, `_unique_stem_paths`, staging + promote shape), `profile.py` (`official_provenance`/`summary_hash`/`token_valid`) and `audit.py` (extended, not replaced). Keep the KM122 numbers uncomputed and unapproved; prove the whole flow with a labelled synthetic reference set.

---

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Row pairing proposal (BVTC ↔ takeoff) | Core (`kcs_core`) | — | Identity is a domain decision over persisted artefacts; no host input needed. Proposal only, human keeps/edits/drops (D-01) |
| Adjustment + conflict decisions | Core (`kcs_core`) | — | Must stay a separate column with its own decision id; writing it back into geometry would falsify the measured side (D-03) |
| Purchase basis selection + waste/stock/rounding rules | Core (`kcs_core`) | — | Rule tables, sources and decisions are core artefacts; same shape as the approved kgm/rounding tables |
| Purchase quantity arithmetic | Core (`kcs_core`) | — | One numeric path shared by CLI, MCP and the writer — never recomputed inside the writer (CLAUDE.md "Host vs core") |
| New XLSX build (quantity/reconcile, purchase) | Core (`kcs_core`), openpyxl | — | New plain `.xlsx` — openpyxl is explicitly safe for NEW workbooks (`dossier.py:19-20`) |
| Print layout (A3 landscape, print area, title rows, header) | Core at write time | — | openpyxl writes it; avoids a COM `PageSetup` loop and keeps the layout an inspectable artefact of the build |
| PDF export from the output workbook | **Host** (`office.py`, Excel COM) | Core orchestrates | Only Excel can emit the PDF that matches Excel's own pagination (DOC-06) |
| PDF↔workbook content check | Core (`pymupdf`) | — | Text extraction is a read; no host needed, and PyMuPDF is already a pinned dependency |
| DRAFT/OFFICIAL gate | Core (`kcs_core.ops`) | Audit (`audit.py`) | One gate in the shared op layer is what makes "no bypass from CLI or MCP" structural rather than a promise |
| Reference set versioning + close | Core (`kcs_core`) | — | A content-hashed artefact with its own approval token (REC-03, D-13) |
| Whole-set release (6 artefacts, one id) | Core orchestrates | Host for the 2 PDFs | Staging + hash-verified promote mirrors `dossier.promote_pair`; no general transaction framework needed (D-14) |
| Audit pack + accept conditions | Core (`audit.py`) | — | Extended in place; the earthwork branch must not change (AUD-03, BASE-01) |
| CLI / MCP adapters | `kcs_cli.main`, `kcs_mcp.server` | — | Both call the same `op_*`; Phase 12 wires them in this phase, not Phase 13 |

---

## Standard Stack

### Core

No new packages. Every capability is covered by an already-pinned dependency and an existing in-repo module.

| Library | Version (installed this session) | Purpose in Phase 12 | Why standard here |
|---------|----------------------------------|---------------------|-------------------|
| `openpyxl` | 3.1.5 | Build BOTH new `.xlsx` workbooks + write print layout (print area, A3 landscape, repeated title rows, page header) | Already the repo's new-workbook writer (`dossier.write_checking`). `.xlsx` outputs have no VBA/ActiveX to lose, so openpyxl is the correct and safe tool — the "never openpyxl save" rule is about KCS `.xlsm`, not about new `.xlsx` |
| `pywin32` | 312 | Excel COM: convert the output `.xlsx` to PDF | Only path that reproduces Excel's own pagination and print areas (DOC-06) |
| `pymupdf` | 1.28.2 | Read the produced PDF back for the "content matches workbook" check | Already a pinned dep and already the repo's PDF text/path reader (`pdfimg.py`) |
| `decimal` (stdlib) | — | All quantity, waste, conversion, rounding and difference arithmetic | Mandated: intermediate precision preserved, JSON as strings, no builtin `round()` |
| `json` / `pathlib` / `shutil` / `re` / `hashlib` (stdlib) | — | Artefacts, path guards, byte-copy staging, sha256 | Same as every prior phase |
| `argparse` | — | CLI flags for the new ops | Existing CLI idiom |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `pydantic` | 2.13.5 | Only if a new request/response model genuinely needs validation | The existing culvert ops take plain dict/list arguments; prefer that — do not introduce a model for a payload that already has hand-written validation |
| `ezdxf` / `shapely` | 1.4.4 / 2.1.2 | **Not used by Phase 12** | Phase 12 does no geometry; reconcile reads persisted results |
| `kcs_core.office` | in-repo | `export_pdf`, `inspect_print_layout` | The single COM boundary; do not open Excel anywhere else |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| openpyxl for the new `.xlsx` | Excel COM to build the workbook | Strictly worse: adds a host dependency to the build, makes output non-diffable, and buys nothing because these are new files. Rejected |
| `office.export_pdf` (`SaveAs FileFormat=57`) | `ExportAsFixedFormat` | **Empirically broken in this host** (05-05-SUMMARY Rule 3). Do not plan it |
| PyMuPDF text check | Visual/raster diff, page-count only | Page count alone does not satisfy "kiểm tra nội dung khớp Excel". Text extraction is cheap and uses an existing dep |
| A fourth `takeoff.RULE_KINDS` entry | A separate purchase-rule store + its own approve op | The separate store is ~4× the code for identical semantics (propose/approve/stale-date/audit key). The tuple is only asserted by membership in one test. Prefer the tuple extension — but see Pitfall 5 for the one thing that must be re-checked |
| New `culvert_reconcile.py` module | Bending `reconcile.py` | `reconcile.py`'s `ReconcileRow` is the earthwork nền balance (`reconcile.py:42-55`, `bvtc_nen`/`prior_nen_total`/`k_region`). CONTEXT forbids importing those semantics into culvert. New module, reuse only its *shape* |
| Reusing `culvert_takeoff` token as the release gate | New `culvert_release` gate | `approve_group` hashes the **`lines.json` group**, not `results.json` (`takeoff.py:1628-1667`). It licenses the line definition, never the computed numbers or the released files. A new content-bound gate over the actual artefact hashes is required |

**Installation:**

```bash
# none — no new dependency is introduced by Phase 12
```

**Version verification (this session):**

```bash
PYTHONUTF8=1 uv run python -c "import importlib.metadata as m; print(m.version('openpyxl'), m.version('pymupdf'), m.version('pywin32'), m.version('pydantic'))"
# -> 3.1.5 1.28.2 312 2.13.5
uv --version    # -> uv 0.11.28
PYTHONUTF8=1 uv run python -c "import sys; print(sys.version.split()[0])"  # -> 3.12.10
```

## Package Legitimacy Audit

> **No external package is installed by Phase 12.** The phase adds zero dependencies; all capabilities use packages already pinned in `pyproject.toml` and already gated in earlier phases (see `STATE.md` Decisions: `mcp[cli]` human-approved in Phase 06, `pydantic>=2.13,<3` human-approved in Phase 08, `pymupdf>=1.28.2,<2` human-approved in Phase 07).

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| — | — | — | — | — | — | No new package |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

*If the planner finds itself wanting a new package (a rounding helper, a report/PDF library, a watermark library), stop: D-12/`Claude's Discretion` explicitly forbid new report/rounding libraries, and `ROUND_UP`/`ROUND_HALF_UP` in stdlib `decimal` plus openpyxl page headers cover every stated need.*

---

## Architecture Patterns

### System Architecture Diagram

```
 persisted Phase 09–11 artefacts                 persisted Phase 11 artefacts
 ┌───────────────────────────────┐              ┌──────────────────────────────┐
 │ run/culvert/scope.json        │              │ run/culvert/takeoff/         │
 │ run/culvert/proposals/*.json  │              │   lines.json  (group defs)   │
 │ run/culvert/grids/*.json      │              │   results.json(qty_native,   │
 │ run/culvert/xlsx/*.json       │              │       totals, exclusions)    │
 │ run/culvert/conventions/*.json│              └───────────────┬──────────────┘
 │ run/culvert/operands/*.json   │                              │
 └──────────────┬────────────────┘                              │
                │  BVTC side: reading + locator                  │  takeoff side: qty_native
                │  (source sha256, page/rect or sheet/cell)      │  (never recomputed)
                ▼                                                ▼
        ┌──────────────────────────────────────────────────────────────────┐
        │  RECONCILE  (new: kcs_core.culvert_reconcile)                    │
        │  propose rows by IDENTITY (cấu kiện / vật liệu / đơn vị / phạm vi)│
        │  group form: BVTC total ↔ N takeoff members (match_level=group)   │
        │  each row: bvtc | takeoff | adjustment | after_adjustment | diff  │
        │  status: ok | pending | mismatch | conflict   (missing ≠ 0)       │
        └──────────────┬────────────────────────────────────┬──────────────┘
                       │ propose                            │ adjust + basis
                       ▼                                    ▼
              ┌──────────────────┐          ┌──────────────────────────────────┐
              │ culvert_reconcile│          │ decision ledger (approvals.json) │
              │ group approve    │◄─────────┤ official_provenance + token_valid│
              │ (content-hashed) │          └──────────────────────────────────┘
              └────────┬─────────┘
                       │
     ┌─────────────────┴───────────────────┐
     ▼                                     ▼
┌──────────────────────────┐   ┌──────────────────────────────────────┐
│ PURCHASE (new)           │   │ REFERENCE SET (new, REC-03, D-13)    │
│ rule table = 4th kind in │   │ run/culvert/reference.json + version │
│ culvert/rules/purchase   │   │ rows: expected + locator + decision  │
│ basis: bvct | takeoff    │   │ sources: path + sha256               │
│ waste / stock / round    │   │ close only when scope complete, else │
│ base→waste→conv→purchase │   │ stays "preparing" (never partial)    │
│ + remainder (visible)    │   └──────────────┬───────────────────────┘
└────────────┬─────────────┘                  │ culvert_reference token (step 1, D-15)
             │                                ▼
             │                  ┌──────────────────────────────────────────┐
             └─────────────────►│ OUTPUT BUILD (new: culvert_output)       │
                                │  A. quantity+reconcile.xlsx  (openpyxl)  │
                                │     Tổng hợp → Đối chiếu → Chi tiết →     │
                                │     Phụ lục                              │
                                │  B. purchase.xlsx            (openpyxl)  │
                                │  set print layout at write time          │
                                │  (A3 landscape, print area, title rows,  │
                                │   DRAFT page header)                     │
                                └────────────────┬─────────────────────────┘
                                                 │ write to staging/<export_id>/
                                                 ▼
                                ┌──────────────────────────────────────────┐
                                │ HOST: office.export_pdf ×2  (Excel COM)  │
                                │ SaveAs(FileFormat=57), print group only  │
                                └────────────────┬─────────────────────────┘
                                                 │
                                                 ▼
                                ┌──────────────────────────────────────────┐
                                │ VERIFY: pymupdf text check ×2            │
                                │ + audit build for the same export_id     │
                                │ GATE: culvert-domain accepted conditions │
                                └────────────────┬─────────────────────────┘
                          gate closed ───────────┴──────────► gate open
                                │                                  │
                                ▼                                  ▼
                    DRAFT: header + Chưa giải sheet    culvert_release token (step 2, D-15)
                    status paused, exit 2              promote 6 files, one export_id,
                                                       never overwrite an accepted set
```

### Recommended Project Structure

```
src/kcs_core/
├── culvert_reconcile.py   # NEW: row model, pairing proposal, adjustment, decisions,
│                          #      purchase rules + arithmetic, reference set (REC-01..03,
│                          #      DOC-05 data)
├── culvert_output.py      # NEW: the two workbook builders, print layout, DRAFT/OFFICIAL
│                          #      gate, staging, whole-set promote (DOC-04..07)
├── takeoff.py             # MOD: RULE_KINDS += "purchase"; nothing else (D-13 rule reuse)
├── audit.py               # MOD: culvert accepted conditions + quantities["culvert"] +
│                          #      outputs["culvert_export"] + new decision keys
├── office.py              # MOD (maybe): a PDF text-check helper, if it lands host-side
├── ops.py                 # MOD: op_culvert_reconcile_*, op_culvert_purchase_*,
│                          #      op_culvert_reference_*, op_culvert_output_*; op_pending
├── reconcile.py           # UNTOUCHED (earthwork nền balance)
└── dossier.py             # UNTOUCHED (reuse _write_json_atomic, _unique_stem_paths)

src/kcs_cli/main.py        # MOD: `kcs culvert --reconcile-* / --purchase-* / --reference-* / --output-*`
src/kcs_mcp/server.py      # MOD: one @mcp.tool per new op, driver="mcp"

tests/
├── test_culvert_reconcile.py   # NEW (Wave 0)
├── test_culvert_output.py      # NEW (Wave 0) — requires_excel for the PDF path only
├── test_audit.py               # MOD: culvert-domain accept + earthwork unchanged
├── test_kcs_mcp.py             # MOD: INTEGRATE_TOOLS membership + CLI/MCP parity
└── test_culvert_takeoff.py     # MOD: the RULE_KINDS membership assertion only
```

### Pattern 1: Two-sided reconciliation row (REC-01, D-01/D-02/D-03)

**What:** one row per comparable line, carrying BOTH sides with their own sources, the difference, and a separate adjustment column. The takeoff side is **copied** from `takeoff/results.json` — never recomputed in the reconcile or the writer.

**When to use:** every reconciled line, including group rows.

**Row shape (recommended; names are planning's discretion):**

```python
# shape only — every value below is illustrative, no KM122 number is asserted
{
  "row_id": "rc-<material>-<component>-<sha8>",
  "match_level": "line" | "group",          # D-02: a group row must SAY it is a group
  "material": "be-tong", "component": "<cấu kiện text>", "unit": "m3",
  "scope": {"scope_ids": ["..."], "range": "..."},
  "bvtc":   {"value": "271.4", "source": {"kind": "xlsx_cell"|"pdf_grid"|"pdf_word",
             "sheet": "...", "address": "...", "page": 1, "rect": [..],
             "source_sha256": "...", "evidence_id": "...", "field_id": "..."}},
  "takeoff":{"value": "271.4", "scope_id": "...", "roles": {...},  # copied from results.json
             "formula": "...", "rule_refs": {...}},
  "adjustment": {"value": None, "decision_id": None, "note": "", "role": None},
  "after_adjustment": None,
  "difference": "0",                        # EXACT Decimal subtraction, pre-adjustment
  "status": "ok" | "pending" | "mismatch" | "conflict",
  "unresolved": ["..."]                     # named reasons, never an empty string
}
```

**Non-negotiables from the decisions:**
- `bvtc.value` / `takeoff.value` are `None` when missing — **never `"0"`** (D-16, CUL-08 inheritance).
- The takeoff value comes from `results["lines"][i]["qty_native"]` + `unit_native`. `results.json`'s own invariant is that only `status == "ok"` and `rollup != "part"` lines reach `totals` (`takeoff.py:1543-1552`) — the reconciler must mirror that and mark anything else `pending`, not sum it.
- `after_adjustment` is computed into the ROW only. It is not written into `results.json`, `lines.json`, the reference set's `expected`, or the purchase base unless the decision's `role` says so explicitly (D-03).
- `difference` keeps the exact Decimal of the subtraction (Phase 11 D-15 precedent: `"difference"` is the exact Decimal, never re-quantized).

### Pattern 2: Group form for a BVTC total against many takeoff details (D-02)

**What:** when the BVTC side carries one total row and the takeoff side carries several detail rows in the same scope, the reconciliation row is a **group row**: `bvtc.value` is the BVTC total, `takeoff.value` is the sum of the named members, and the members are listed by id.

**When to use:** only when the members are in the same confirmed scope. Do NOT back-allocate the BVTC total into per-member "design" values, and do not sum a parent and its `rollup: part` children (Phase 11's `sum_parts` discipline).

**Two traps this must avoid (both are live in the repo):**
1. `sum_parts` is single-pass and order-dependent (`takeoff.py:1377-1385`, `1508-1524`); a parent listed before its children resolves to `missing_operand`. 11-REVIEW WR-01. The reconciler must show that as `pending` with the named reason — never as 0, never as a silent skip.
2. `compute` applies exclusions by `excluded.get(group["scope_id"])` (`takeoff.py:1524`) while `propose_exclusions` keys them by `identity` (`takeoff.py:581-588`). An exclusion whose identity is not exactly a `scope_id` is persisted and never applied. 11-REVIEW WR-05. The reconciler must independently surface `exclusions.json` items that matched no group as unresolved rows, rather than trusting the totals alone.

### Pattern 3: Purchase rule table = fourth rule kind (DOC-05, D-06/D-07/D-08)

**What:** reuse the entire existing rule lifecycle by extending the closed vocabulary.

```python
# src/kcs_core/takeoff.py:104 — MODIFY
RULE_KINDS = ("kgm", "conversion", "rounding", "purchase")
```

Everything downstream is already generic and verified this session:
- `rule_path(run_dir, kind)` → `run/culvert/rules/{kind}.json` (`takeoff.py:179-180`).
- `propose_rule` / `approve_rule` validate membership in `RULE_KINDS` and hash the stored payload (`takeoff.py:791-793`, `1596-1625`).
- `audit._decision_key` maps `gate == "culvert_rule"` → `culvert:rule:{kind}` (`audit.py:382-384`) and `_current_hashes` globs `run/culvert/rules/*.json` setting one current hash per kind (`audit.py:485-490`). A purchase table is audited with no audit.py edit for this part.
- `_rounding_rows` / `_kgm_rows` / `_conversion_rows` each load only their own file (`takeoff.py:979-1009`), so the new kind cannot contaminate takeoff compute.

**Rule row shape (recommended):**

```
{ "rule_id": "...", "material": "be-tong", "spec": "<quy cách>", "unit": "m3",
  "basis": "bvct" | "takeoff",              # D-05: ONE basis per row, never mixed
  "waste_pct": "1.5" | null,                # null = not stated, NEVER defaulted to 0
  "stock_length": "6" | null, "stock_unit": "thanh" | null,
  "round_mode": "ROUND_UP" | "ROUND_HALF_UP" | null,
  "round_step": "1" | null,
  "source": {"kind": "...", "sheet": "...", "address": "...", "page": ..., "rect": [...]},
  "note": "..." }
```

**Arithmetic discipline:** `base_qty → (+waste) → (÷ stock) → (round by mode/step) = purchase_qty`, with `remainder` shown as the arithmetic residue. Any missing field (`waste_pct`, `stock_length`, `round_mode`) leaves the row `pending` and **names the missing field** — no default 0 %, no default stock length, no default `ROUNDUP` (D-07). The `remainder` must be described as arithmetic residue only, never as a cutting plan or a proof that the stock covers every detail (D-08).

`ROUND_UP` in Python `decimal` is away-from-zero, which is the correct match for Excel's `ROUNDUP` for positive quantities; `ROUND_HALF_UP` matches Excel `ROUND` (the mode `GoldenProfile` already uses). Recommend storing the mode as the literal `decimal` mode name so the audit can name it verbatim.

### Pattern 4: Content-hashed approval for a group of rows (D-04)

**What:** the repo's one approval primitive, used unchanged.

```python
# reuse exactly: profile.official_provenance + profile.summary_hash + write_approvals
row = {"group_id": group_id, "summary_hash": summary_hash(payload),
       "approved": True, "gate": "culvert_reconcile", "reviewer": reviewer}
row.update(official_provenance("culvert_reconcile", "culvert_reconcile_approve",
                               summary_text, payload, reviewer, driver=driver))
write_approvals(run_dir, row)
```

- Approval is **per group**, and the group's payload hash covers the row ids, each row's impact and the basis note — so a later edit to any row changes the hash and stale-dates the token (the Phase 09/11 model). **Deselecting** a row is therefore a re-propose/rewrite, not a new "unapprove" op — the lazy correct mechanism, already proven in Phases 09–11.
- **Must register the decision key BEFORE the `areas:confirm` fall-through** in `audit._decision_key` (`audit.py:344-395`), exactly as the Phase 09 and 11 gates do (the code comment at `audit.py:379-381` records this lesson). A new `culvert_release` / `culvert_reference` / `culvert_purchase` gate must likewise get its own branch.
- The reviewer gate is `ops._official_reviewer_error` (`ops.py:134-147`): no empty reviewer, no literal `"human"`.
- `official_provenance` refuses `human_confirmed=True` without a real elicitation block (`profile.py:120-133`) — do not attempt to promote an `agent_param` row into sign-off (CONTEXT, D-01/D-02 of Phase 08).

### Pattern 5: DRAFT vs OFFICIAL — a domain-scoped accepted-conditions split (DOC-07, AUD-03)

**What:** `audit._accepted_blockers` (`audit.py:312-341`) currently mixes two kinds of condition:
- **shared safety rows** — `run.json.status == "active"`, `areas.run_status == "complete"` when areas exist, lift-range token when a `commit.json` exists, dossier promote record when a promoted pair exists; and
- **an earthwork-only row** — "golden: no passing both-fixture verify".

**Recommendation:** extract a culvert-domain function (e.g. `_culvert_blockers`) that keeps every shared row and adds the culvert-domain requirements, and dispatch on the run's artefact set (tabular data present vs culvert artefacts present). Concretely, the culvert conditions should be:

1. every mandatory scope row has data (`None` data is a blocker, never a 0);
2. every mandatory row has a **currently effective** decision (`classify_decisions` says `effective`, not `stale`/`superseded`/`rejected`);
3. the reconciliation groups and the purchase material groups are approved and current;
4. the reference set is **closed** (`status == "closed"`, version recorded);
5. both workbooks built and both PDFs exported for the SAME `export_id`, both content checks passed;
6. sources still `active` (hash-guard) and no accepted output would be overwritten.

`verify_golden` / `assert_official_writable` must **not** be called on the culvert path — they raise on a run with no `tabular.json` (`golden_gate.py:243-251`) and by design evaluate both K95/K98 fixtures (`golden_gate.py:30`, `260-276`). The culvert path should keep `area.assert_writable`-style source/summary guards where they apply (`area.py:545-580+`) and rely on `run.verify_sources` + the path guards, but must not demand unrelated fixtures.

**Blast radius to protect:** `tests/test_golden_gate.py`, `tests/test_audit.py`, `tests/golden/` are the BASE-01 regression surface. The earthwork branch must be provably unchanged — the planner should make "earthwork branch behaviour identical" an explicit verification item, not an assumption.

### Pattern 6: Whole-set release with a single export id (D-09, D-14, D-15)

**What:** reuse the dossier staging + promote shape, extended from a pair to six artefacts.

**Steps:**
1. Build both `.xlsx` into `run/culvert/output/staging/<export_id>/` — never directly into the accepted directory.
2. Export both PDFs from those workbooks via `office.export_pdf`.
3. Content-check each PDF against its workbook.
4. Build the audit payload for the same `export_id`.
5. Gate: if any condition fails → the set stays DRAFT, `status: paused` (exit 2), artifacts listed, nothing promoted.
6. If all pass → require the step-2 release token, then promote all six with `shutil.copy2` to unique never-overwriting names, recording the six hashes in one ledger row with `official_provenance(gate="culvert_release", ...)`.

**Reuse `dossier.promote_pair`'s exact discipline** (`dossier.py:1001-1085`): re-verify the staged sha256 recorded at export before any copy; refuse an empty file; `_unique_stem_paths` (`dossier.py:863-872`) for `-2`, `-3` on collision; record both (all six) hashes in the ledger after the copy.

**Do NOT** copy `ops._latest_staging`'s mtime ordering (`ops.py:195-205`) — the 05-REVIEW WR-01/WR-04 deferral is exactly "a failed export leaves staged files and the promote picks newest by mtime". Phase 12 must pick by **recorded export id + hash**, never mtime.

### Anti-Patterns to Avoid

- **Deleting the golden check for everyone** to unblock culvert OFFICIAL. That destroys the v1 regression contract (BASE-01) and is exactly the "bỏ kiểm tra an toàn" that AUD-03 forbids. Split by domain, keep the shared rows.
- **Writing `after_adjustment` back** into `results.json`, `lines.json` or the reference `expected`. That is the "sửa cho khớp" mechanism D-03/REC-02 forbid.
- **Using the purchase quantity as the design/takeoff quantity** anywhere in the quantity workbook or the reference set (DOC-05: "số mua không thay thế khối lượng thiết kế hoặc bóc tách").
- **Reusing `culvert_takeoff` approve as the release gate.** It hashes `lines.json`, not the release set (`takeoff.py:1628-1667`).
- **`openpyxl` `save()` on a `.xlsm`.** Phase 12 writes NEW `.xlsx` only; the gate should refuse a `.xlsm` output suffix the way `write_checking` does (`dossier.py:185-188`).
- **DRAFT as filename-only.** `write_checking`'s `DRAFT_TITLE` prefix (`dossier.py:59`, `205`) is *not* sufficient for DOC-07/D-16 — CONTEXT says so explicitly.
- **A default waste of 0 %** or a default `ROUNDUP`. D-07 names both as forbidden; the row must stay pending and name the missing field.
- **A second numeric path in the writer.** Every number in both workbooks comes from persisted core artefacts; the writer only projects.
- **A `--force` / `--skip-gate` flag.** "CLI/MCP không có đường bỏ qua cổng này" — the gate lives in `ops.op_*`, the single shared layer.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Decimal arithmetic + Excel-compatible rounding | float math, builtin `round()`, a rounding library | stdlib `decimal` with a named mode (`ROUND_UP`, `ROUND_HALF_UP`) | Builtin `round()` is banker's rounding; the template quantity book already shows `438.18999999999994` (CLAUDE.md) |
| Content-hashed approvals | a new ledger or token format | `profile.official_provenance` + `summary_hash` + `token_valid` + `result.write_approvals` | Four phases of proven semantics, incl. the `human_confirmed` elicitation guard |
| Atomic JSON writes | `path.write_text` inline | `dossier._write_json_atomic` (`dossier.py:93-115`) | Temp file + `os.replace`; a crash cannot truncate an accepted artefact |
| Run-artefact path containment | manual `.resolve()` + `is_relative_to` | `pdfimg.require_run_artifact` (`pdfimg.py:58-71`) | Also runs `verify_sources` first — the check order matters |
| "Only a recorded source may feed quantities" | a bespoke path check | `pdfimg.require_recorded_source` (`pdfimg.py:74-95`) | normcased comparison against `run.json` sources; WR-02 fix |
| Never-overwrite output naming | a counter you invent | `dossier._unique_stem_paths` (`dossier.py:863-872`) | `-2`, `-3`, … and it checks BOTH members of the pair |
| PDF export from a workbook | ReportLab / WeasyPrint / a Word path | `office.export_pdf` (`office.py:136-183`) | Rebuilding the print layout by hand loses the print areas and the tab order |
| A4/A3 print layout, repeated header rows, page header | a COM `PageSetup` loop | openpyxl `print_area`, `print_title_rows`, `print_title_cols`, `page_setup.orientation`, `page_setup.paperSize=8`, `oddHeader` | Verified round-trip this session on openpyxl 3.1.5; keeps layout in the build and out of the host |
| PDF↔workbook content check | raster diff, page-count only | `pymupdf` `open(pdf)` + `page.get_text()` substring/normalized compare | Existing dep; page count alone cannot satisfy DOC-06 |
| Purchase rule lifecycle | a new store + approve op + audit key | a fourth `takeoff.RULE_KINDS` entry | propose/approve/stale-date/audit-key are already generic over `kind` |
| Whole-set release transaction | a general transaction/job framework | staged build + sha re-verify + `_unique_stem_paths` + one ledger row | D-14 says the framework is not needed; the discipline is |

**Key insight:** this phase has **no** genuinely novel subsystem. Its entire engineering risk is in *boundaries* — where the culvert domain stops and the earthwork domain begins (gate/audit), and where the adjusted/purchased number stops and the measured number begins (D-03/D-05). Every line of new machinery that is not a boundary is a line that already exists somewhere in `kcs_core` and should be imported, not rewritten.

---

## Common Pitfalls

### Pitfall 1: The earthwork golden gate makes culvert OFFICIAL impossible
**What goes wrong:** planning wires culvert export through `assert_official_writable` (the obvious "official write gate"), and every culvert run is blocked forever with `no tabular.json in <run_dir>`, or `verify_golden` raises `GoldenGateError` because the run has no K95/K98 tabular data. Meanwhile `audit.build_audit` never reaches `kind: "accepted"` because `_accepted_blockers` always demands a passing golden_state row.
**Why it happens:** the gate was written for the earthwork milestone and its fixture list is a module constant (`FIXTURE_NAMES`, `golden_gate.py:30`); nothing in the signature says "earthwork only".
**How to avoid:** introduce an explicit domain discriminator (which artefacts exist / which domain the run declares) and give the culvert domain its own accepted-conditions function that keeps every shared safety row and drops the fixture rows. Do not weaken `verify_golden` itself.
**Warning signs:** any culvert export test that has to create a fake `tabular.json` or a fake `golden_state.json` pass row to reach OFFICIAL — that is the pitfall firing.

### Pitfall 2: Planning `ExportAsFixedFormat` for DOC-06
**What goes wrong:** DOC-06 says "bằng Excel COM, bảo toàn vùng in", and the project CLAUDE.md sources list `ExportAsFixedFormat` as the Excel PDF API. Planning it produces a host that raises `Document not saved. The document may be open, or an error may have been encountered when saving.` even on a fresh single-sheet workbook.
**Why it happens:** the API is broken in this specific Windows/Excel COM environment, not in the code.
**How to avoid:** `office.export_pdf`'s `SaveAs(pdf_path, FileFormat=57)` on the selected print group. Note its two hard-won details: `xlSheetHidden` is `0`, and SaveAs-PDF emits only the active sheet unless the print sheets are **selected as a group**.
**Warning signs:** a plan task whose acceptance is "PDF has N pages" without exercising the real host — the failure only appears at runtime.

### Pitfall 3: openpyxl must never be pointed at a `.xlsm`
**What goes wrong:** a helper gets reused with a `.xlsm` output path, and the template's macros/ActiveX/OLE/printerSettings are silently destroyed.
**Why it happens:** Phase 12 is mostly new-`.xlsx` work, so the rule feels inapplicable — until a convenience default names a template.
**How to avoid:** the output gate refuses any `.xlsm` suffix at the same place `write_checking` does (`dossier.py:185-188`); the culvert path never imports Excel COM except through `office.export_pdf`.
**Warning signs:** any Phase 12 code path that resolves a path under `templates/`.

### Pitfall 4: Float-derived strings leak into the BVTC side
**What goes wrong:** a BVTC-side reading is taken from an XLSX cell record whose `cached` value was persisted via `str(float)` (11-REVIEW WR-08, `culvert.py:1907-1909`). The reconciliation then shows `886.0759999999999` as a side value and, worse, the audit propagates that IEEE artefact string into an operand.
**Why it happens:** the source workbook genuinely contains float-cached formula results.
**How to avoid:** this is a live Phase 11 warning, not a Phase 12 fix — but Phase 12 must not amplify it. Recommend: the reconciler carries the recorded `value` **and** any `issue`/`raw` beside it, names a non-clean decimal as an unresolved reason, and never lets a value with a recorded `issue` become an approved `expected` in the reference set.
**Warning signs:** a reference `expected` string containing more than ~6 significant decimals, or any `...9999` tail.

### Pitfall 5: A new rule kind has to be visible to *every* consumer, not just `propose_rule`
**What goes wrong:** `RULE_KINDS` is extended but some consumer still has a hard-coded kind list.
**Why it happens:** `RULE_KINDS` is referenced in `ops.py:2554`, `ops.py:2657`, `takeoff.py:791`, `takeoff.py:1596` — three of those are error-message joins and one is the loader. The audit side is generic by glob.
**How to avoid:** grep `RULE_KINDS` before and after the change; confirm `audit._current_hashes` produces `culvert:rule:purchase` from the glob (it will, `audit.py:485-490`) and that `_decision_key` resolves it (`audit.py:382-384`). Add a Wave-0 test asserting the purchase table's token classifies `effective` in the audit.
**Warning signs:** a purchase token that shows as `stale` with "no current content hash available".

### Pitfall 6: New gates must be registered before the `areas:confirm` fall-through
**What goes wrong:** a new `culvert_*` gate row hashes content into the `areas:confirm:{sid}` namespace, so the audit either finds no current hash (stale) or matches the wrong content.
**Why it happens:** `_decision_key` ends with `return f"areas:confirm:{sid}" if sid else "areas:confirm"` (`audit.py:388`).
**How to avoid:** follow the existing comment's instruction (`audit.py:379-381`) and add each new gate branch above the fall-through; add the matching current hash in `_current_hashes`.
**Warning signs:** a brand-new token that classifies `stale` on the same content it was created from.

### Pitfall 7: The `culvert_takeoff` token is not a release licence
**What goes wrong:** the release gate is written as "if all groups have a `culvert_takeoff` token, release". That token hashes the `lines.json` group, not the computed numbers, not the workbooks, not the PDFs.
**Why it happens:** `approve_group` is named like a completion gate. CONTEXT says explicitly it "hash group **lines.json**, không phải bộ file phát hành/results.json".
**How to avoid:** a distinct `culvert_release` token hashed over the six actual artefact hashes + the `export_id` (D-15 step 2).
**Warning signs:** the release gate is satisfiable without any file ever being built.

### Pitfall 8: mtime-ordered staging selection
**What goes wrong:** after a failed export, a stale staged file is picked up and promoted as if it were the verified one.
**Why it happens:** `ops._latest_staging` sorts by `st_mtime` (`ops.py:195-205`) and that pattern is easy to copy.
**How to avoid:** select by the `export_id` recorded in the export manifest and re-verify the recorded sha256 before copying (the `promote_pair` discipline).
**Warning signs:** any `key=lambda p: p.stat().st_mtime` in Phase 12 code.

### Pitfall 9: DRAFT that exists only in the filename
**What goes wrong:** DOC-07/D-16 are read as "name the file DRAFT" and the produced PDF carries no watermark and no unresolved list on paper.
**Why it happens:** `dossier.write_checking` does exactly that (`DRAFT_TITLE`), so it looks sanctioned.
**How to avoid:** openpyxl page header on every sheet (so it prints), a dedicated `Chưa giải` sheet listing every unresolved row, per-column `đề xuất` vs `đã duyệt` labels, filename stem, and the audit `kind`. Verify it by extracting text from the produced PDF — if the check cannot find the markers in the PDF, DRAFT is not implemented.
**Warning signs:** a DRAFT test that only asserts the output path contains `DRAFT`.

### Pitfall 10: Excel-dependent tests in the default suite
**What goes wrong:** the PDF path fails on a machine without Excel and the whole suite goes red.
**Why it happens:** `test_office.py` gates on a module-level `pytestmark = [pytest.mark.requires_excel]` (line 94).
**How to avoid:** keep the workbook-build, reconcile, purchase, reference and gate tests Excel-free; mark only the export/PDF tests `requires_excel`.
**Warning signs:** an import of `kcs_core.office` (or `pywin32`) at module scope in a non-Excel test.

### Pitfall 11: Vietnamese text through cp1252
**What goes wrong:** a sheet name, header or CLI echo with diacritics crashes or mojibakes.
**Why it happens:** Windows console default code page; the repo already hit this (`Lýtrinh`, `ĐO CHAT`).
**How to avoid:** `PYTHONUTF8=1` everywhere (the project test command already sets it), `ensure_ascii=False` on every JSON write, no `open()` without an explicit encoding.
**Warning signs:** a new `json.dumps(...)` without `ensure_ascii=False`.

---

## Code Examples

### Approval + provenance (reuse, verbatim shape)

```python
# Source: src/kcs_core/profile.py:93-153 (read this session)
def official_provenance(..., human_evidence: dict | None = None) -> dict:
    evidence = (human_evidence if human_evidence is not None
                else {"mechanism": "agent_param", "human_confirmed": False})
    if evidence.get("human_confirmed") is True:
        elic = evidence.get("elicitation") or {}
        if (evidence.get("mechanism") != "elicitation"
            or elic.get("action") != "accept"
            or not str(elic.get("message_hash") or "").strip()
            or not str(elic.get("at") or "").strip()):
            raise ValueError(...)
    return {"timestamp": ..., "driver": driver, "core_version": CORE_VERSION,
            "gate": gate, "action": action, "summary_text": summary_text,
            "canonical_payload": canonical_payload, "reviewer": reviewer,
            "human_evidence": evidence}

def token_valid(token, summary: dict) -> bool:
    if isinstance(token, ApprovalToken):
        return token.approved is True and summary_hash(summary) == token.summary_hash
    return token.get("approved") is True and summary_hash(summary) == token["summary_hash"]
```

### Decision-key registration (the order matters)

```python
# Source: src/kcs_core/audit.py:344-395 (read this session) — register new gates
# ABOVE the areas:confirm fall-through, mirroring the Phase 09/11 branches.
if gate == "culvert_rule":
    kind = row.get("kind") or sid
    return f"culvert:rule:{kind}" if kind else "culvert:rule"
if gate == "culvert_takeoff":
    scope = row.get("scope_id") or sid
    return f"culvert:takeoff:{scope}" if scope else "culvert:takeoff"
return f"areas:confirm:{sid}" if sid else "areas:confirm"        # <-- the fall-through
```

### Rule-table loader isolation (why a 4th kind is safe)

```python
# Source: src/kcs_core/takeoff.py:979-1009 (read this session)
def _rounding_rows(run_dir: Path) -> list[dict] | None:
    if not _token_valid_rule(run_dir, "rounding"):
        return None
    payload = _load(rule_path(run_dir, "rounding")) or {}
    return [row for row in payload.get("rules") or [] if isinstance(row, dict)
            and row.get("places") is not None and row.get("mode")]
# _kgm_rows / _conversion_rows have the identical per-kind shape.
# Each kind loads ONLY rules/{kind}.json -> a new "purchase" file cannot
# reach takeoff.compute.
```

### PDF export (the working route, not the documented one)

```python
# Source: src/kcs_core/office.py:136-183 (read this session)
# NOTE: ExportAsFixedFormat raises "Document not saved" in this host
# (05-05-SUMMARY.md:142-153). SaveAs(FileFormat=57) on the SELECTED print group
# is the working path. xlSheetHidden == 0 (not -1). Only the active sheet is
# emitted unless the print sheets are Select()ed as a group.
wb.Sheets(print_sheets[0]).Activate()
wb.Sheets(print_sheets).Select()
wb.SaveAs(str(pdf_path), FileFormat=57)
```

### Print layout at write time (verified this session)

```python
# Source: verified against openpyxl 3.1.5 in this session (round-trip save OK)
ws.page_setup.orientation = "landscape"
ws.page_setup.paperSize = 8              # A3 (D-12 preference)
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 0            # never squeeze the table onto one page
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.print_area = "A1:I120"
ws.print_title_rows = "1:5"              # D-12: repeat the header when paginating
ws.oddHeader.center.text = "DRAFT"       # D-16: a marker that reaches the PDF
```

### Path guard + never-overwrite naming

```python
# Source: src/kcs_core/dossier.py:863-872 and pdfimg.py:58-71 (read this session)
def _unique_stem_paths(out_dir: Path, stem: str) -> tuple[Path, Path]:
    xlsm = out_dir / f"{stem}.xlsm"; pdf = out_dir / f"{stem}.pdf"; n = 2
    while xlsm.exists() or pdf.exists():
        xlsm = out_dir / f"{stem}-{n}.xlsm"; pdf = out_dir / f"{stem}-{n}.pdf"; n += 1
    return xlsm, pdf

def require_run_artifact(run_dir: Path, path: Path) -> Path:
    errors = []
    status = verify_sources(run_dir)               # verify_sources runs FIRST
    if status != "active":
        errors.append(f"run is {status}; refusing to touch run artifacts")
    if not Path(path).resolve().is_relative_to(Path(run_dir).resolve()):
        errors.append(f"run artifact must live under the run directory: {path}")
    if errors:
        raise PdfImgError(errors)
    return Path(path).resolve()
```

### Template structural evidence for the workbook layout (read-only probe this session)

```text
# Source: read-only openpyxl probe of
#   templates/betong-cong-km122+000/02 Khoi luong Be tong CH KM122+000_Chuan.xlsx
#   sheet 'TH.KL Bê tông', row 5  (headers quoted verbatim)
#   STT | HẠNG MỤC CÔNG TRÌNH / KẾT CẤU | BỘ PHẬN / CẤU KIỆN | CẤP ĐỘ BỀN /\nMÁC BT |
#   ĐVT | KL THIẾT KẾ\nBVTC (m³) | KL BÓC TÁCH\nCHI TIẾT (m³) | CHÊNH LỆCH\n(m³) |
#   TỶ LỆ\n(%)
# -> THIS is the in-repo analog for the D-10 "summary then reconciliation" sheet:
#    two sides + difference + ratio, one row per component/material.
#
# sheet 'Đơn đặt hàng Bê tông', row 8 (headers quoted verbatim)
#   STT | Tên vật tư / Loại bê tông | Quy cách / Tiêu chuẩn kỹ thuật |
#   Hạng mục sử dụng | ĐVT | Khối lượng\nBVTC (m³) | Đơn giá\n(VNĐ) | Thành tiền\n(VNĐ)
# -> NOTE WHAT IS ABSENT: no hao hụt column, no thương phẩm length column, no
#    round-up column. D-07's "survey and PROPOSE waste / commercial stock /
#    rounding" has NO existing column to copy from in this example - the tool
#    must propose them with sources and leave them MISSING when ungrounded.
#
# templates/betong-cong-km122+000/02 Khoi luong CH KM122+000 (1).xlsx
#   sheet 'KL mối nối' column ĐVT (rows quoted verbatim): 'Kg', 'Thanh (6m)',
#   'Cái', 'm', 'lít', 'Tấm (1,2x2,4)m'
# -> THIS is the real-world evidence shape for "chiều dài thanh/ống thương phẩm"
#    (D-07): the commercial unit rides the source unit text, not a separate rule.
#   sheet 'KL thép theo FS' headers: STT | Kết cấu | Ký hiệu | ĐK | Cột 1 | Cột 2 |
#   ĐƯỜNG KÍNH | Số CK
# -> 'Ký hiệu' exists as its own column separate from 'ĐK'/'ĐƯỜNG KÍNH' - the
#    Phase 11 identity-vs-diameter distinction has a source-side column.
#
# No numeric value from any template is asserted as authority anywhere in this
# research; the probe read structure only.
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `ExportAsFixedFormat` for Excel PDF | `SaveAs(FileFormat=57)` on the selected print group | Phase 05 (2026-09-04), Rule-3 deviation | Planning must target the working API; the documented one raises in this host |
| Title-prefix "DRAFT" | Watermark + unresolved list inside workbook/PDF | Phase 12 (D-16) | The `dossier.write_checking` precedent is insufficient for DOC-07 |
| One golden gate for all domains | Domain-scoped accepted conditions | Phase 12 (AUD-03) | Shared safety checks retained; the K95/K98 fixture demand stops blocking culvert |
| mtime-ordered staging selection | Export-id + recorded-sha selection | Phase 12 (implicitly, via 05-REVIEW WR-01/WR-04) | Do not copy the mtime pattern |

**Deprecated/outdated:**
- `ExportAsFixedFormat` on this host — broken; use `SaveAs(FileFormat=57)`.
- `_latest_staging` mtime ordering for anything that gates an official write.
- Applying `GoldenProfile` (2 dp, ROUND_HALF_UP) to culvert quantities — Phase 11 already established per-unit approved rounding tables; Phase 12 inherits that.

---

## Assumptions Log

> Claims tagged `[ASSUMED]` in this research. The planner and discuss-phase use this table to identify decisions that need user confirmation or a Wave-0 probe before execution.

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | An openpyxl `oddHeader`/`oddFooter` string survives into the PDF produced by Excel `SaveAs(FileFormat=57)`, so a DRAFT page header is a sufficient in-PDF marker | Pattern 5, Code Examples, DOC-07 | D-16's "watermark trong workbook/PDF" would be unmet. **Probe in Wave 0**: write a one-sheet `.xlsx` with `ws.oddHeader.center.text = "DRAFT"`, export via `office.export_pdf`, assert `pymupdf` `page.get_text()` contains `DRAFT`. If it fails, fall back to a repeating banner row inside `print_title_rows` plus the print-area-bound region |
| A2 | `pymupdf` `get_text()` on the Excel-produced PDF returns Vietnamese diacritics faithfully enough for a content-match check | Pattern 5 / DOC-06 | The check would need a diacritic-insensitive normalization (or an ASCII-only subset of key cells). **Probe in Wave 0** with the same PDF as A1: assert one known accented header string is found; if not, compare normalized/casefolded ASCII-folded forms and record the tolerance |
| A3 | Excel COM is available and usable for the PDF step on the target machine | Environment Availability | DOC-06 cannot be met. Evidence for availability: `excel.exe` registered at `C:\Program Files\Microsoft Office\Root\Office16\EXCEL.EXE`; `test_office.py` carries a passing `requires_excel` suite from Phase 05. **Not probed live this session** (CONTEXT forbids opening the host during research) — Wave 0 owns the live probe |
| A4 | Excel's PDF pagination of a *new plain `.xlsx`* honours openpyxl-written `print_area`/`print_title_rows` the same way it honours a template `.xlsm`'s print areas | Pattern 5 / DOC-06 | Page count / repeated headers could differ from expectation. Probe alongside A1 |
| A5 | The `decimal` mode `ROUND_UP` is the correct match for the source documents' `ROUNDUP` intent for purchase quantities | Pattern 3 / DOC-05 | Purchase quantities could be off by one stock rounding step. **Not verifiable in-repo** — the example order sheet has no round-up column at all, and D-07 forbids adopting one without a decision. Stays a decision field on the rule row, not an enforced default |
| A6 | Extending `takeoff.RULE_KINDS` with `"purchase"` does not disturb any Phase 11 behaviour | Pattern 3, Pitfall 5 | A regression in the takeoff compute/approve path. Mitigation: loaders are per-kind (`takeoff.py:979-1009`) and the only test touching the tuple is a membership assert (`tests/test_culvert_takeoff.py:1100`). Still verify with the full suite after the change |
| A7 | Which persisted artefact is the authoritative "BVTC side" for a given reconciliation row is a *planning* choice, not given by the code | Pattern 1 | The reconciler could pick the wrong source. In-repo candidates: `run/culvert/xlsx/*.json` cell records (workbook BVTC columns), `run/culvert/grids/*.json` (PDF table cells), `run/culvert/proposals/*.json` (PDF words). Recommendation: bind explicitly per row with a `source.kind` discriminator and a locator — never infer from a filename |
| A8 | The KM122 reference set cannot be closed in this phase | REC-03 | If the planner writes KM122 expected values as an approved reference, D-13/REC-03/the milestone blocker are violated. Explicitly forbidden by CONTEXT: "Không tự giải số liệu KM122... đặt expected values". Build and test with a labelled synthetic set |

---

## Open Questions (RESOLVED)

1. **Where exactly does the domain discriminator live for the audit/gate split?**
   - What we know: `run.json` records sources with `file_type`/`role`; `tabular.json` exists only for earthwork ingests; culvert runs carry `run/culvert/` artefacts. `audit._accepted_blockers` currently reads `run.json`, `areas.json`, `golden_state.json`, `commit.json`, `dossier/` (`audit.py:312-341`).
   - What's unclear: whether the right discriminator is "`tabular.json` exists", "a culvert artefact exists", or an explicit recorded domain on the run.
   - Recommendation: prefer the observable-artefact discriminator with an explicit precedence (culvert artefacts present → culvert conditions) and record the chosen domain in the audit payload, so a reader can see which condition set was applied. An explicit run-recorded domain would require editing `run.json`'s schema — avoid.
   - RESOLVED: 12-01 `_run_domain(run_dir)` — culvert if `(run_dir/culvert).is_dir()`, earthwork if `tabular.json` exists, both if both. Golden both-fixture rows append only for earthwork or both. Culvert path never calls `verify_golden`. Domain is recorded on `build_audit` payload. No `run.json` schema change (add-alongside).

2. **Does the reference set replace `verify_golden` for culvert, or sit beside it?**
   - What we know: REC-03 says "golden tests dùng đúng bộ này"; Phase 12 must not demand K95/K98 fixtures.
   - What's unclear: whether Phase 12 must ship a culvert `verify` op that compares `results.json` to the reference set, or only produce and close the reference artefact (with the comparison arriving in Phase 13's EVAL-03).
   - Recommendation: ship a culvert verify that compares per-row displayed values against the closed reference set, because REC-03 says the golden tests use this set — but keep it exercisable with a synthetic labelled set only. This does not close any Phase 13 eval criterion.
   - RESOLVED: Sit beside. 12-01 leaves `verify_golden` / `FIXTURE_NAMES` untouched. 12-04 ships `verify_reference` (displayed vs expected on a labelled synthetic closed set). This does not close Phase 13 EVAL-03.

3. **How is "phạm vi bắt buộc" (mandatory scope) defined for the OFFICIAL gate?**
   - What we know: `culvert/scope.json` has five components with `confirmed` flags (`culvert.py:23`, `audit.py:474-481`); `op_pending` already lists unconfirmed ones.
   - What's unclear: whether "mandatory scope" for Phase 12 is the confirmed component set, the reconciled row set, or a new explicit list the engineer selects.
   - Recommendation: derive it from the confirmed scope components + the reconciliation rows the engineer kept, and record the derived mandatory list in the reference set so the gate's subject is inspectable. Never derive it from what happens to be complete (D-13: "không đóng nhiều bộ một phần rồi gọi toàn cống là golden").
   - RESOLVED: 12-04 `mandatory_scope` is confirmed `culvert.SCOPE_COMPONENTS` from `scope.json` plus kept reconcile `row_ids` (status not dropped), recorded on `reference.json`.

4. **Do the two workbooks share the reconciliation rows, or does each derive its own?**
   - What we know: D-09 requires two separate workbooks and one shared export id.
   - Recommendation: one persisted reconciliation artefact is the single source for both; the quantity workbook shows the rows, the purchase workbook shows the material groups derived from the selected basis. The purchase table must never present the takeoff side as the purchase quantity.
   - RESOLVED: 12-05 — quantity workbook copies `rows.json`; purchase workbook copies `purchase.json` from `compute_purchase`. Writers do not recompute. `op_culvert_output_build` requires `purchase.json` rather than calling `compute_purchase`.

---

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | everything | ✓ | 3.12.10 | — |
| uv | venv / run / lock | ✓ | 0.11.28 | — |
| openpyxl | both new workbooks + print layout | ✓ | 3.1.5 | — |
| pymupdf | PDF content check | ✓ | 1.28.2 | Page-count-only check (weaker; would not satisfy DOC-06's "kiểm tra nội dung") |
| pywin32 | Excel COM for the 2 PDFs | ✓ | 312 | `office.export_pdf` is the single COM entry point; no viable non-COM fallback (D-06: "không dùng openpyxl lưu KCS XLSM", and no report library is permitted) |
| Microsoft Excel (host) | DOC-06 PDF export | ✓ (registered) | Office16 — `C:\Program Files\Microsoft Office\Root\Office16\EXCEL.EXE` | none; the PDF requirement is unsatisfiable without it. Live COM call **not** exercised this session (CONTEXT forbids opening the host during research) |
| `decimal`, `json`, `hashlib`, `shutil`, `re`, `pathlib` (stdlib) | arithmetic, artefacts, guards | ✓ | 3.12 stdlib | — |
| pytest | tests | ✓ | 9.1.1 | — |

**Missing dependencies with no fallback:** none
**Missing dependencies with fallback:** none (Excel present; its PDF path is the only one permitted, so its live behaviour must be probe-verified in Wave 0 — see A1/A3/A4)

**Not probed and deliberately so:** AutoCAD (irrelevant to Phase 12), Tesseract/tessdata (Phase 10 territory, irrelevant here), Excel's COM runtime behaviour (research must not open the host; the probe belongs to Wave 0).

---

## Validation Architecture

> `workflow.nyquist_validation` is `true` in `.planning/config.json`, so this section is required.

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 9.1.1 (`pyproject.toml` `[tool.pytest.ini_options]`) |
| Config file | `pyproject.toml` — `pythonpath = ["src"]`, `addopts = ["--import-mode=importlib"]`, `testpaths = ["tests"]`; markers `requires_excel`, `requires_tessdata` |
| Quick run command | `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_reconcile.py tests/test_culvert_output.py -q --tb=short` |
| Full suite command | `PYTHONUTF8=1 uv run python -m pytest -q --tb=short` (the project's pinned `workflow.test_command`) |
| Earthwork regression (must stay green) | `PYTHONUTF8=1 uv run python -m pytest tests/test_golden.py tests/test_golden_gate.py tests/test_audit.py tests/test_dossier.py -q` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| REC-01 | Two sides + difference + status per row; a missing side is `None`, never `0`; the takeoff side equals `results.json` `qty_native` byte-for-byte; a single-total comparison is impossible (every row is per-identity) | unit | `pytest tests/test_culvert_reconcile.py -k "rec01" -x` | ❌ Wave 0 |
| REC-01 | Pairing is a proposal: no auto-accept; a value-proximity pair is never proposed as a match | unit | `pytest tests/test_culvert_reconcile.py -k "pair_proposal" -x` | ❌ Wave 0 |
| REC-02 | Adjustment is its own column with its own decision; `results.json`/`lines.json` unchanged after an adjustment; `after_adjustment` reaches no total, no reference `expected`, no purchase base unless the decision's `role` says so | unit | `pytest tests/test_culvert_reconcile.py -k "adjustment_isolated" -x` | ❌ Wave 0 |
| REC-02 | Group approve hashes the row set; editing any member stale-dates the token; an unapproved member keeps the group pending | unit | `pytest tests/test_culvert_reconcile.py -k "group_approve" -x` | ❌ Wave 0 |
| REC-02 | An excluded-but-unmatched `exclusions.json` item surfaces as unresolved (WR-05 shape) | unit | `pytest tests/test_culvert_reconcile.py -k "exclusion_unmatched" -x` | ❌ Wave 0 |
| REC-03 | Reference set stays `preparing` while any mandatory row lacks data/decision/rule; closes only when all present; version recorded | unit | `pytest tests/test_culvert_reconcile.py -k "reference" -x` | ❌ Wave 0 |
| REC-03 | A `_Chuan`-named source cannot become authority (no code path reads a filename for authority) | unit | `pytest tests/test_culvert_reconcile.py -k "not_filename_authority" -x` | ❌ Wave 0 |
| DOC-04 | Quantity workbook: summary → reconciliation → detail → appendix sheets; unit + formula/operand or audit ref + source locator present; refuses an existing path; refuses a `.xlsm` suffix; refuses a locked run | unit | `pytest tests/test_culvert_output.py -k "doc04" -x` | ❌ Wave 0 |
| DOC-05 | Purchase workbook from the selected+approved basis; waste/stock/round shown; missing rule field → pending naming the field, never a 0 %/default `ROUNDUP`; purchase qty never appears as a design/takeoff quantity | unit | `pytest tests/test_culvert_output.py -k "doc05" -x` | ❌ Wave 0 |
| DOC-05 | `purchase` rule table approves and classifies `effective` in the audit | unit | `pytest tests/test_culvert_output.py -k "purchase_rule_gate" -x` | ❌ Wave 0 |
| DOC-06 | PDF exported from the output workbook; print area preserved; extracted PDF text contains the workbook's key row strings | integration (`requires_excel`) | `pytest tests/test_culvert_output.py -k "doc06" -x -m requires_excel` | ❌ Wave 0 |
| DOC-06 | No Phase 12 code path calls `Workbook.save` on a `.xlsm`; source files' sha256 unchanged after a full export | unit + integration | `pytest tests/test_culvert_output.py -k "no_xlsm_save or source_unchanged" -x` | ❌ Wave 0 |
| DOC-07 | DRAFT: page header marker present in the produced PDF text, `Chưa giải` sheet present, unresolved rows listed, filename stem `-DRAFT`, audit `kind: draft` | integration (`requires_excel`) | `pytest tests/test_culvert_output.py -k "draft" -x` | ❌ Wave 0 |
| DOC-07 | OFFICIAL refused while any mandatory row lacks data/decision or either content check failed; no `--force`/skip path exists on CLI or MCP | unit + contract | `pytest tests/test_culvert_output.py -k "official_gate" -x` | ❌ Wave 0 |
| DOC-07 | Release is whole-set: one failed member → nothing promoted, status paused | unit | `pytest tests/test_culvert_output.py -k "whole_set" -x` | ❌ Wave 0 |
| DOC-07 | Two-step approval: a closed reference set alone does not license release | unit | `pytest tests/test_culvert_output.py -k "two_step" -x` | ❌ Wave 0 |
| AUD-03 | Culvert audit reaches `kind: accepted` with no `tabular.json` and no golden_state row, while still reporting shared safety rows | unit | `pytest tests/test_audit.py -k "culvert_accepted" -x` | ❌ Wave 0 |
| AUD-03 | Earthwork audit behaviour is unchanged (existing accepted/draft tests stay green) | unit (regression) | `pytest tests/test_audit.py tests/test_golden_gate.py -q` | ✅ exists |
| AUD-03 | Every reconciled row traces to source sha256, locator, component, operands, formula, conversion, rounding and decision | unit | `pytest tests/test_audit.py -k "culvert_trace" -x` | ❌ Wave 0 |
| AUD-03 | `quantities` gains a singular culvert key; `outputs` names the six export files with hashes | unit | `pytest tests/test_audit.py -k "culvert_payload" -x` | ❌ Wave 0 |
| all | CLI/MCP parity: every new op reachable from both, same envelope keys, same Decimal strings | contract | `pytest tests/test_kcs_mcp.py -q` (extend `INTEGRATE_TOOLS`, `tests/test_kcs_mcp.py:251`) | ✅ exists (extend) |
| all | No bypass: every export op passes through the gate; no force flag in the CLI parser | unit | `pytest tests/test_culvert_output.py -k "no_bypass" -x` | ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_reconcile.py tests/test_culvert_output.py tests/test_audit.py -q --tb=short`
- **Per wave merge:** `PYTHONUTF8=1 uv run python -m pytest -q --tb=short` (full suite, including the earthwork regression)
- **Phase gate:** Full suite green — plus `tests/golden/` byte-identical and `tests/test_golden_gate.py`/`tests/test_audit.py` unchanged — before `/gsd-verify-work`.

### Wave 0 Gaps

- [ ] `tests/test_culvert_reconcile.py` — row model, pairing proposal, adjustment isolation, group approval, reference set (REC-01/02/03)
- [ ] `tests/test_culvert_output.py` — workbook builders, print layout, DRAFT/OFFICIAL gate, whole-set release, no-bypass (DOC-04..07)
- [ ] `tests/test_audit.py` — extend with culvert-domain accept + trace tests; keep the earthwork tests untouched
- [ ] `tests/test_kcs_mcp.py` — extend `INTEGRATE_TOOLS` and add each new op's CLI/MCP parity case
- [ ] `tests/test_culvert_takeoff.py` — one membership assertion for the new rule kind (`assert "purchase" in takeoff.RULE_KINDS`)
- [ ] **Host probes (Wave 0, first task):** A1/A2/A3/A4 above — a single `requires_excel` test that builds a one-sheet `.xlsx` with an `oddHeader` + print area + A3 landscape, exports it via `office.export_pdf`, and asserts the PDF text contains the header and a known accented string. This probe decides the DRAFT marker mechanism before any export code is written
- [ ] A synthetic labelled reference fixture (no KM122 numbers) for the REC-03 tests
- [ ] Framework install: none — pytest 9.1.1 and both markers already exist

---

## Security Domain

> `security_enforcement` is enabled (`true`) with ASVS level 1 and `security_block_on: high`.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Single-user local tool; no accounts |
| V3 Session Management | no | — |
| V4 Access Control | yes (as approval gating, not user auth) | The content-hashed approval token + reviewer gate is this project's access-control analogue: `official_provenance`/`token_valid` + `ops._official_reviewer_error`. An unapproved or stale token never licenses a write |
| V5 Input Validation | yes | Hand-written fail-closed validation in the existing style: every new op validates its whole payload FIRST and collects all errors into one named error, then writes nothing (the `propose_exclusions` / `apply_batch_edits` shape). No partial writes |
| V6 Cryptography | yes (hashing only) | `hashlib.sha256` via `profile.summary_hash` / `run.sha256_file`. No hand-rolled crypto; no encryption needed |
| V7 Error Handling & Logging | yes | Named error classes with `.errors` lists → `ops._error_envelope`; never a traceback out of a CLI/MCP op (11-REVIEW WR-07 is a live example of this failing — do not repeat it) |
| V12 File & Resources | yes | `pdfimg.require_run_artifact` (containment + source verify), `pdfimg.require_recorded_source` (only recorded sources may feed quantities), `dossier._unique_stem_paths` (never overwrite), the `.xlsm`-suffix refusal, and the "output path must not be a recorded source" check |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Overwriting an approved output or a source file | Tampering | Never-overwrite naming (`_unique_stem_paths`), staging + promote-by-copy, "output path is a recorded source" refusal, source sha256 re-verified after the run |
| Path traversal / escaping the run directory | Tampering | `require_run_artifact` / `require_recorded_source`; ids validated as filename components before any path is built (the `takeoff._valid_id` pattern, `takeoff.py:143-154`) |
| Silent number substitution ("sửa cho khớp") | Tampering / Repudiation | Adjustment in its own column with its own decision id; the measured side never rewritten; `difference` kept exact; the reference `expected` must carry a locator + a decision id |
| Stale approval licensing new content | Elevation of Privilege | `token_valid` against a freshly recomputed content hash; a rewritten artefact re-hashes and stale-dates its own token; the decision ledger is append-only |
| Agent-supplied identity presented as human sign-off | Spoofing | `official_provenance` refuses `human_confirmed=True` without a real elicitation block; the reviewer gate refuses empty/`"human"`; `agent_param` is never promoted |
| Corrupted JSON from a crash mid-write | Denial of Service | `dossier._write_json_atomic` (temp + `os.replace`) |
| A DRAFT artefact promoted as official | Repudiation | Staging is separate from the accepted directory; promote is gated on the release token over the six actual hashes; a failed member promotes nothing |
| Host COM left running / a file left locked after a failure | DoS | `office.export_pdf` uses `DispatchEx` + `finally: excel.Quit()` and restores sheet visibility before close — reuse it, do not write a second COM path |
| cp1252 mangling of Vietnamese identifiers | Integrity | `PYTHONUTF8=1`, `ensure_ascii=False`, explicit encodings on every `open()` |

**Note for the planner:** the phase introduces no new trust boundary. Its security work is entirely "do not weaken the four guards that already exist" — `verify_sources`, `require_run_artifact`, `require_recorded_source`, and the content-hash approval chain — plus the new whole-set promote discipline.

---

## Sources

### Primary (HIGH confidence)
- In-repo source read this session, quoted with line ranges in the sections above:
  `src/kcs_core/takeoff.py` (104, 143-154, 165-188, 525-578, 979-1009, 1377-1385, 1492-1582, 1628-1667),
  `src/kcs_core/ops.py` (94-147, 195-220, 1163-1250, 2383-2520, 3228-3279),
  `src/kcs_core/audit.py` (20-30, 312-341, 344-395, 398-518, 572-641),
  `src/kcs_core/golden_gate.py` (30, 233-300, 303-323),
  `src/kcs_core/office.py` (75-119, 136-183),
  `src/kcs_core/dossier.py` (59, 93-115, 118-199, 785-814, 863-872, 1001-1085),
  `src/kcs_core/profile.py` (86-153),
  `src/kcs_core/pdfimg.py` (58-95, 389-396),
  `src/kcs_core/culvert.py` (23, 1871-1911),
  `src/kcs_core/area.py` (545-580),
  `src/kcs_core/reconcile.py` (1-55),
  `src/kcs_cli/main.py` (352-440, 940-1050),
  `src/kcs_mcp/server.py` (1-20, 512-610),
  `tests/test_kcs_mcp.py` (245-314), `tests/test_office.py` (94), `tests/test_culvert_takeoff.py` (1100), `pyproject.toml`, `tests/conftest.py`
- `.planning/phases/12-reconciliation-and-controlled-outputs/12-CONTEXT.md` — the 16 locked decisions and the inheritance contract
- `.planning/REQUIREMENTS.md` — REC/DOC/AUD text, the acceptance contract, the traceability table
- `.planning/ROADMAP.md` § Phase 12, Phase 13, milestone blockers
- `.planning/STATE.md` — Phase 11 decisions and the open WR-01..WR-08 / IN-01..IN-02 list
- `.planning/phases/11-culvert-takeoff/11-REVIEW.md` (127-215), `11-VERIFICATION.md` (58-63, 132-177), `11-PATTERNS.md` (1-120)
- `.claude/CLAUDE.md` — Decimal policy, host/core split, source/XLSM protection, "what not to use"
- Read-only structural probe of the template workbooks this session (headers quoted verbatim, no numeric value asserted as authority):
  `templates/betong-cong-km122+000/02 Khoi luong Be tong CH KM122+000_Chuan.xlsx` sheets `TH.KL Bê tông` / `Đơn đặt hàng Bê tông`,
  `templates/betong-cong-km122+000/02 Khoi luong CH KM122+000 (1).xlsx` sheets `KL thép theo FS` / `KL mối nối` / `KL BT.C30 thân cống`
- Runtime version probe this session: Python 3.12.10, uv 0.11.28, openpyxl 3.1.5, pymupdf 1.28.2, pywin32 312, pydantic 2.13.5, ezdxf 1.4.4, shapely 2.1.2, mcp 1.29.1, pytest 9.1.1; `excel.exe` registered at `C:\Program Files\Microsoft Office\Root\Office16\EXCEL.EXE`
- openpyxl 3.1.5 API round-trip verified this session: `print_area`, `print_title_rows`, `print_title_cols`, `page_setup.orientation`, `page_setup.paperSize`, `sheet_properties.pageSetUpPr.fitToPage`, `oddHeader`, `oddFooter`, `page_margins`, `freeze_panes`

### Secondary (MEDIUM confidence)
- `.planning/milestones/v1.0-phases/05-kcs-dossier-export/05-05-SUMMARY.md` (142-153) — the `ExportAsFixedFormat` failure and the `SaveAs(FileFormat=57)` replacement, with the `xlSheetHidden == 0` and selected-print-group details
- `.planning/milestones/v1.0-phases/05-kcs-dossier-export/05-SECURITY.md` (21, 34, 42, 72) — the staging/workaround history and the deferred mtime-selection acceptance (ACC-05-WR04)

### Tertiary (LOW confidence)
- None. No web search was performed for this phase; every claim is either an in-repo read, a runtime probe, or an explicitly flagged assumption.

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — zero new dependencies; every version confirmed by a runtime import probe this session; the two "which API" decisions are settled by in-repo empirical evidence (the broken `ExportAsFixedFormat`) rather than by documentation
- Architecture: HIGH for the reuse map and the two-module shape (every reused symbol read this session, with line ranges); MEDIUM for the exact audit/gate domain discriminator, which is a design choice the planner still has to pick (Open Question 1)
- Pitfalls: HIGH — seven of the eleven pitfalls are traced to a specific open Phase 11 review finding or a documented Phase 05 deviation, not to generic advice
- Host behaviour (Excel PDF, header survival, diacritics in extracted text): LOW/ASSUMED — deliberately not probed because research must not open the host; A1–A4 are the Wave-0 probes that convert them to facts

**Research date:** 2026-09-17
**Valid until:** 2026-10-17 (30 days — the stack is stable and pinned; the only fast-moving element is the open Phase 11 warning list, which this research deliberately does not treat as in-scope work)
