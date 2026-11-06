# Nền đường K95/K98 — nguồn, hình học, khối lượng, lớp đắp và hồ sơ

Dùng workflow `kcs_core` qua `kcs` CLI hoặc KCS MCP để giữ một lõi tính toán và một run có thể truy vết. Ví dụ dưới đây là cú pháp tham khảo có giá trị ký hiệu; chúng không phải lệnh đã chạy hay sự chấp thuận mở host. Thay giá trị ký hiệu bằng evidence của đúng job, và chỉ thực hiện một thao tác ghi/host sau khi có quyền và checkpoint người thật tương ứng.

## Công thức/điều kiện kỹ thuật và các lỗi nền đường đã gặp

### Diện tích mặt cắt và khối lượng AEA

Với mặt cắt đã xác nhận, diện tích là phần vật liệu trong các polygon đóng trừ các lỗ (holes) đã xác định; `A = ΣA_shell − ΣA_hole`. Mọi vertex phải ở đơn vị engineering đã xác nhận, polygon hợp lệ và role/linework thuộc đúng lớp; vùng hở, self-intersection, đường ranh thiếu, lỗ/overlap không rõ hoặc entity lặp không tự sửa thành quantity. Ghi source hash, layer/entity/page locator, section/station, đơn vị, selected/excluded geometry, hole/repair decision và cấu hình tolerance.

Với hai mặt cắt liên tiếp có diện tích `A_i`, `A_{i+1}` (m²) tại lý trình `s_i`, `s_{i+1}` (m), AEA cho đúng interval là:

```text
Δs_i = s_{i+1} − s_i
V_i = (A_i + A_{i+1}) / 2 × Δs_i
V_range = Σ V_i
```

Dùng khoảng cách station thực, không thay bằng bước lưới giả định. Mỗi interval cộng đúng một lần; station đầu/cuối, station chen và ranh range phải được đưa vào theo rule dự án. Giữ Decimal operand/intermediate và làm tròn chỉ tại bước báo cáo được quy định; không quantize từng area/interval trước rồi cộng.

Nếu station `s*` nằm **trong** khoảng đã bracket `[s_i,s_{i+1}]` và rule job cho phép nội suy tuyến tính diện tích, có thể dùng:

```text
A(s*) = A_i + (A_{i+1} − A_i) × (s* − s_i) / (s_{i+1} − s_i)
```

Ghi rõ hai station nguồn, tỷ phần, formula và lý do chèn; dùng Decimal. `s*` phải nằm trong hai bound, `s_{i+1} > s_i`; đảo/equal bounds hoặc yêu cầu ngoài khoảng thì dừng, không extrapolate. Nội suy diện tích không tạo ra geometry/approval cho một mặt cắt mới; nếu yêu cầu quantity cần geometry mới thì phải có evidence và gate tương ứng.

### Remaining quantity và K95/K98

Chỉ tính phần còn lại khi design và từng quantity đã nghiệm thu trước có cùng structure/station/layer/material scope, đơn vị, baseline và chiều dài/phạm vi:

```text
Remaining = Design_quantity − Σ(Approved_prior_quantity_for_same_scope)
```

Đối chiếu từng source/lot và formula. Không lấy lề/shoulder làm base operand nền, không trừ lớp hoặc khối lượng của scope khác, không thay dữ liệu prior thiếu thành zero. Sai khác âm hoặc không cân là dấu hiệu scope/baseline/unit cần người thật giải quyết.

K95/K98 cut dựa trên boundary hình học, datum/upper reference, centerline/extent, lớp và độ dày đã xác nhận trong profile của đúng job. `per_side_area` (m²) không phải layer thickness (m); area không được dùng làm chiều dày hay ngược lại. Quy tắc số lớp, partial bottom lift, giới hạn hai bên và cách xử lý phần dư lấy từ tài liệu/profile được duyệt; preview chưa phải approval. Offset direction, gap tolerance, xử lý overlap/holes và repair threshold cần rule/config/source của job; không tự chọn chiều offset, tự khép gap hoặc buffer một ranh để tạo vật liệu.

### Các trường hợp sai hay gặp và cách kiểm tra

| Triệu chứng | Sai giả định / nguyên nhân | Kiểm tra/fix và audit evidence |
|---|---|---|
| Page/PDF pixel hoặc DXF unit bị đọc như mét | Tọa độ màn hình, scale in hoặc `$INSUNITS` được coi là engineering scale đã duyệt. | Ghi đơn vị nguồn; PDF cần calibration bằng anchor/khoảng cách/tim/cao độ do người xác nhận; DWG/DXF unit phải được xác nhận. Giữ source/page/entity locator và approval token. |
| Station dạng số gọn (ví dụ `30.087`) có thể bị hiểu theo nhiều quy ước | Parser/agent tự suy decimal km, mét hoặc chuỗi lý trình từ ký hiệu thiếu dấu. | Giữ nguyên original station text; đối chiếu quy ước bản vẽ và nguồn khác, dùng resolve-station mapping hoặc quyết định người thật. Không gắn geometry vào canonical station đoán. |
| Hai section/proposal cùng khu vực bị cộng đôi | Dùng số lượng polygon/artifact thay identity, hoặc không so source/station/primary/excluded state. | So section identity, station, source/locator, selected/primary status và overlap assignment; ghi rõ phần tham chiếu bị loại, không gộp chỉ vì station gần nhau. |
| Tổng AEA lệch dù từng interval “gần đúng” | Làm tròn area/interval sớm, dùng lưới cố định thay `Δs`, quên station chen hoặc cộng interval hai lần. | So operand/formula theo từng interval bằng Decimal, dùng station bounds thực, cộng mỗi interval duy nhất; chỉ quantize tại bước report/golden đã duyệt. |
| Geometry/lift đổi nhưng lần approval cũ vẫn được dùng | Token/checkpoint cũ gắn content hash khác sau edit, override, repair hoặc repick. | So current summary/preview hash với token; content đổi thì proposal/approve lại đúng cổng, không suy approval từ commit record cũ. |
| Boundary empty, hở, hidden/excluded hoặc lỗ không rõ bị đưa thành area/volume 0 | Dùng `0` để lấp thiếu input hoặc bỏ qua invalid geometry. | Giữ trạng thái error/unknown/excluded với locator và lý do; xác minh closure, hole, unit, role và cấu hình trước compute. Unknown không phải zero. |
| Golden/cached workbook có chuỗi IEEE như `438.18999999999994` | Cached float được coi là expected authority hoặc làm tròn raw data trước khi so. | Dùng giá trị nguồn/công thức và fixture đã phê duyệt; so sau cùng rule quantization, giữ raw/cached/provenance khác nhau. |
| Source DWG hoặc KCS XLSM bị thay đổi khi thử output | QSAVE nguồn hoặc save `.xlsm` bằng openpyxl/Excel MCP. | Chỉ làm việc trên source read-only/copy mới; DXF qua host-approved `SaveAs`; XLSM byte-copy rồi Excel COM, so cell diff/fingerprint và giữ VBA/ActiveX/formulas/print areas. |
| Offset/repair biến ranh thành diện tích không có trong bản vẽ | Chiều offset, gap threshold, fill hole hoặc tolerance được agent tự đặt. | Dừng, xin profile/rule và geometry evidence; lưu proposal/override + reviewer; không tính quantity đến khi boundary hợp lệ và được xác nhận. |

## 1. Inputs và tạo run

Trước khi bắt đầu, chốt workspace/job, khoảng lý trình, các station thực tế (kể cả station chen), K95/K98, nguồn hiện hành cho hiện trạng/thiết kế/hoàn công và quy tắc/template được duyệt. Mỗi nguồn cần file/phiên bản, hash hoặc nguồn gốc, sheet/cell/page/entity locator, đơn vị và trạng thái read-only. Xác định trước các quantity/tabular inputs cần ingest; `start` tạo run bất biến và nguồn không được bổ sung bằng cách sửa manifest sau đó.

### Nguồn DWG/DXF

DWG chỉ mở trong AutoCAD host; core không đọc DWG. Khi người dùng phê duyệt riêng thao tác CAD, mở DWG read-only và `SaveAs`/export DXF thành bản copy mới dưới workspace. Không QSAVE hay ghi đè DWG nguồn. Khi mọi file cần khóa đã sẵn sàng, đăng ký các source được hỗ trợ (trong đó có DXF work copy dùng cho `discover`) và station với `kcs start`; lưu rõ liên hệ giữa DXF copy và DWG nguồn trong job evidence.

### Nguồn PDF/ảnh

Đăng ký đúng PDF/ảnh source và station khi `start`. Trang/ảnh chỉ là tọa độ trang/pixel; chưa phải mét, cao độ, tim hay geometry đã xác nhận. Nếu nguồn không có text station usable, người thật phải cung cấp station gốc; không tự nhận diện từ nhãn vùng lân cận.

Tạo run và kiểm tra nguyên trạng source bằng các lệnh sau. `--workspace` phải đứng trước subcommand; relative source path tính từ workspace. Ghi lại đường dẫn run thật được trả về, không tự đoán run ID:

```text
kcs --workspace "workspaces/<job>" start --source "input/<registered-source.dxf>" --source "input/<quantity-table.csv>" --source "input/<registered-pdf-or-image>" --station "<confirmed-station>"
kcs --workspace "workspaces/<job>" check --run "<run-id>"
```

Nếu `check` cho trạng thái locked, source hash đổi, station ambiguous, hoặc file đầu vào thiếu thì dừng; không đổi hash baseline, sửa manifest hay tiếp tục tính.

## 2. DWG work copy → section proposal → confirm → areas

Sau khi DXF work copy đã được đăng ký làm source của run, tiếp tục truyền input path tương đối với workspace; `discover` tự copy DXF vào `run/work/`:

```text
kcs --workspace "workspaces/<job>" discover --run "<run-id>" --dxf "input/<registered-source.dxf>" --region "<xmin,ymin,xmax,ymax>"
kcs --workspace "workspaces/<job>" confirm --run "<run-id>" --section "<section-id>" --summary "input/<complete-summary.json>"
kcs --workspace "workspaces/<job>" areas --run "<run-id>"
```

`discover` nhận đường dẫn source tương đối với workspace và lưu proposal/sections trong run (cùng bản DXF work copy dưới `run/work/`); nó không chọn đường nào thành engineering truth. `sections.json` là proposal; `discover` không tự chuyển nó thành complete summary JSON cho `confirm`. Thao tác `confirm` yêu cầu một summary hoàn chỉnh từ một handoff được hỗ trợ và kiểm tra độc lập; nếu không có nguồn summary hợp lệ thì dừng, không dựng JSON/script để nối hai bước. `--summary` là input path tương đối workspace, còn output confirmed summary ghi vào `run/summaries/`. Người thật kiểm tra entity/line locator, lý trình, units, tim, cao độ, trạng thái thiết kế/hoàn công/hiện trạng, ranh lớp K, closure/self-intersection và phạm vi lobe. Chỉ sau khi người dùng đã trực tiếp xác nhận nội dung mới được chạy `confirm`; thao tác ghi token với trường reviewer tổng quát `human`, nhưng không ghi danh tính người thật hay bằng chứng riêng. Giữ sign-off thực tế ngoài token; không coi token đó là bằng chứng một người cụ thể đã duyệt. `areas` chỉ tính per-section/per-kind area từ section đã confirmed; xem `areas.json` và từng status/exception trước khi dùng.

Nếu line bị thiếu, giao cắt, hở, sai station hoặc profile/role không rõ, dừng ở proposal; dùng quy trình repair/repick được phê duyệt nếu phù hợp hoặc xin nguồn tốt hơn. Không tự nhận candidate, tự sửa ranh hoặc lấy polygon không hợp lệ/geometry rỗng làm area 0.

## 3. PDF/ảnh → calibration → geometry → AEA

Làm theo đúng hai cổng tách biệt: calibration trước, geometry sau. Mọi input `--source` chỉ định source đã ghi trong run bằng đường dẫn tương đối workspace; `rect`/anchors là tọa độ trang, không phải engineering unit.

```text
kcs --workspace "workspaces/<job>" pdf --run "<run-id>" --pages --source "input/<registered-pdf-or-image>"
kcs --workspace "workspaces/<job>" pdf --run "<run-id>" --region --source "input/<registered-pdf-or-image>" --page "0" --rect "<xmin,ymin,xmax,ymax>"
kcs --workspace "workspaces/<job>" pdf --run "<run-id>" --calibrate --source "input/<registered-pdf-or-image>" --page "0" --section "<section-id>" --rect "<xmin,ymin,xmax,ymax>" --anchors "<confirmed-anchor-json>" --station "<source-station>"
kcs --workspace "workspaces/<job>" pdf --run "<run-id>" --approve-calibration --section "<section-id>" --reviewer "<actual-authorized-reviewer>"
kcs --workspace "workspaces/<job>" pdf --run "<run-id>" --paths --source "input/<registered-pdf-or-image>" --page "0" --rect "<xmin,ymin,xmax,ymax>"
kcs --workspace "workspaces/<job>" pdf --run "<run-id>" --geometry --source "input/<registered-pdf-or-image>" --page "0" --rect "<xmin,ymin,xmax,ymax>" --section "<section-id>" --station "<confirmed-station>" --picks "<checked-picks-json>"
kcs --workspace "workspaces/<job>" pdf --run "<run-id>" --approve-geometry --section "<section-id>" --reviewer "<actual-authorized-reviewer>"
kcs --workspace "workspaces/<job>" pdf --run "<run-id>" --volume --start "<range-start>" --end "<range-end>" --series "<confirmed-area-kind>"
```

- `pages`/`region` produce page/region evidence. Trong cú pháp ví dụ, `0` là số trang zero-based để minh họa; thay bằng page index thực tế đã quan sát của job. A page preview does not authorize measurement.
- Calibration proposal needs confirmed horizontal/vertical anchors, real distance/elevation delta, tim, datum and datum elevation; a person checks both scale and reference. Approving calibration only licenses the scale step, not line selection or geometry.
- `paths` lists candidate vector paths and is evidence, not a role assignment. The selected paths and their roles must be reviewed; geometry proposal returns a proposal/overlay and a separate checkpoint. `--approve-geometry` is required before confirmed geometry/area use.
- A hand-traced raster draft, when used, stays an untrusted proposal until the same geometry path is accepted. Do not promise OCR/vision extracted engineering values automatically.
- If anchors, source, station, picks, lobe selection, unit, edit or override changes after approval, affected content-bound tokens become stale. Re-check and get the relevant human approval again; do not reuse an old token.
- Only `pdf --volume` uses the confirmed PDF-section handoff: it requires approved calibration and geometry for every section in its scope, recomputes the area payload, forms the PDF area table and then computes AEA for the requested range. If the run is paused/incomplete, no reportable volume is produced.

Never extrapolate beyond confirmed sections, fill a missing section with zero, infer scale from a plot/PDF display ratio, or use an unreviewed image as dimension truth. Use the selected AEA method, measured station intervals, full Decimal intermediate arithmetic and established final quantization; retain section-by-section operands and any golden mismatch.

## 4. Tabular AEA is a different handoff

`kcs ingest` reads an approved tidy table (CSV/XLSX) with an explicit station column, optional sheet and area-column aliases. It writes `run/tabular.json`. `kcs volume` loads that tabular artifact—not `areas.json`—and computes AEA from the rows/aliases in it:

```text
kcs --workspace "workspaces/<job>" ingest --run "<run-id>" --source "input/<area-table.csv>" --sheet "<confirmed-sheet>" --station-col "<station-column>" --area "design=<design-area-column>" --area "ground=<ground-area-column>"
kcs --workspace "workspaces/<job>" volume --run "<run-id>" --start "<range-start>" --end "<range-end>" --series "design" --series "ground"
```

`areas` writes per-section geometric quantities to `areas.json`; the regular `volume` operation does not automatically import those values. Do not claim or create a script/bridge that converts `areas.json` to `tabular.json`. If the intended AEA data exists only as computed geometry areas and no documented supported handoff is available for that route, stop and request the approved operation/input mapping rather than silently passing another file. If table areas are the approved AEA input, verify each row's station, aliases, unit, duplicates and source locator before `ingest`; then check each interval/result and the persisted `volume.json`. No extrapolation or implicit uniform station grid.

## 5. K95/K98 layer preview and approval

Use confirmed section geometry and the approved job profile/rules only. Check where the source provides the boundary and extent; any extent, upper reference, centerline, lift count/thickness, exclusions, override, and partial bottom layer must come from approved profile/source evidence. Do not infer design values from an example or borrow another job's constants.

```text
kcs --workspace "workspaces/<job>" lift --run "<run-id>" --preview --section "<section-id>"
kcs --workspace "workspaces/<job>" lift --run "<run-id>" --approve-section --section "<section-id>" --reviewer "<actual-authorized-reviewer>"
kcs --workspace "workspaces/<job>" lift --run "<run-id>" --approve-range --range-id "<range-id>" --reviewer "<actual-authorized-reviewer>"
kcs --workspace "workspaces/<job>" lift --run "<run-id>" --commit --range-id "<range-id>" --output "out/<new-drawing-copy.dwg>"
```

`--preview` writes `previews/<section-id>.json` and a preview DXF in the run; it is not approval. A human inspects section boundary, lift components, K95/K98 rule, output extent and any warning/override. `--approve-section` records a decision for current preview content. `--approve-range` is a separate range gate. If any approved input changes, review the new hash and approve again. `--commit` writes `commit.json` instructions in the run; **KCS core does not draw or save a DWG**. Any native drawing/AutoCAD SaveAs is a separate host action requiring separate user approval, live schema verification and a new copy path; it is not authorized by `commit.json` or by this guide.

## 6. Checking workbook, KCS `.xlsm` and PDF dossier

Keep calculation/audit review separate from template writing. First inspect run status, areas/volumes, station-by-station differences and applicable golden results. A golden pass is meaningful only for the matching approved fixture/profile; it does not prove an unrelated job correct.

The CLI lifecycle below has separate output/proposal and person-approval steps. Obtain the exact `range_id`, template, staged `.xlsm`, print manifest and PDF paths from prior tool results; pass paths explicitly rather than selecting by mtime.

```text
kcs --workspace "workspaces/<job>" dossier --run "<run-id>" --checking
kcs --workspace "workspaces/<job>" dossier --run "<run-id>" --select --start "<range-start>" --end "<range-end>" --k-class "K95"
kcs --workspace "workspaces/<job>" dossier --run "<run-id>" --fill --range-id "<range-id>" --start "<range-start>" --end "<range-end>" --k-class "K95" --template "<approved-template-path>"
kcs --workspace "workspaces/<job>" dossier --run "<run-id>" --manifest --template "<approved-template-path>" --staged "<explicit-staged-xlsm-path>"
kcs --workspace "workspaces/<job>" dossier --run "<run-id>" --approve-manifest --reviewer "<actual-authorized-reviewer>"
kcs --workspace "workspaces/<job>" dossier --run "<run-id>" --pdf --range-id "<range-id>" --staged "<explicit-staged-xlsm-path>"
kcs --workspace "workspaces/<job>" dossier --run "<run-id>" --approve-pdf --range-id "<range-id>" --start "<range-start>" --end "<range-end>" --template "<approved-template-path>" --staged "<explicit-staged-xlsm-path>" --pdf-path "<explicit-staged-pdf-path>" --reviewer "<actual-authorized-reviewer>"
kcs --workspace "workspaces/<job>" audit --run "<run-id>"
```

`checking` creates the checking workbook. `select` fingerprint-matches a K95/K98 template. `fill` creates a staged copy and is not promotion. For a KCS `.xlsm`, the permitted implementation is byte-copy plus Excel COM to write mapped values/recalculate/save/export; retain macros, formula cells, ActiveX/OLE, external links, print areas, formatting and original template structure. Never save the source template, use openpyxl/Excel MCP to save `.xlsm`, or claim a staging file is officially approved.

A person reviews the current `print_manifest.json` before `approve-manifest`; only then can the PDF staging operation run. A person reviews the exact staged PDF/XLSM pair before `approve-pdf` promotes that pair. Supply explicit paths, verify cell diff/fingerprint and output bytes, then build/read audit. A changed workbook, manifest, PDF, geometry or range makes its associated approval stale. No inferred reviewer, auto-approval, or “latest file” selection substitutes for the named decision/evidence.

## 7. MCP sequence reference

These names/signatures are the current public KCS MCP tools. The snippets are syntax references only; check live tool availability, use the exact returned run path, and stop at the same manual gates as the CLI. They are not host calls, approvals, or evidence of AGY execution.

```mcp-example
start(sources=["input/<registered-source.dxf>", "input/<area-table.csv>", "input/<registered-pdf-or-image>"], stations=["<confirmed-station>"], root="workspaces/<job>")
check(run="<explicit-run-path-returned-by-start>")
discover(run="<explicit-run-path-returned-by-start>", dxf="input/<registered-source.dxf>", region="<xmin,ymin,xmax,ymax>")
confirm(run="<explicit-run-path-returned-by-start>", summary_path="runs/<run-id>/<workspace-relative-complete-summary.json>")
areas(run="<explicit-run-path-returned-by-start>")
ingest(run="<explicit-run-path-returned-by-start>", source="input/<area-table.csv>", station_col="<station-column>", area_pairs=["design=<area-column>"])
volume(run="<explicit-run-path-returned-by-start>", start="<range-start>", end="<range-end>", series=["design"])
pdf_calibration_propose(run="<explicit-run-path-returned-by-start>", source="input/<drawing.pdf>", page=0, section="<section-id>", rect="<page-rect>", anchors="<confirmed-anchor-json>", station="<confirmed-station>")
pdf_calibration_approve(run="<explicit-run-path-returned-by-start>", reviewer="<actual-authorized-reviewer>", section="<section-id>")
pdf_paths(run="<explicit-run-path-returned-by-start>", source="input/<drawing.pdf>", page=0, rect="<page-rect>")
pdf_geometry_propose(run="<explicit-run-path-returned-by-start>", source="input/<drawing.pdf>", page=0, rect="<page-rect>", picks="<checked-picks-json>", section="<section-id>", station="<confirmed-station>")
pdf_geometry_approve(run="<explicit-run-path-returned-by-start>", reviewer="<actual-authorized-reviewer>", section="<section-id>")
pdf_volume(run="<explicit-run-path-returned-by-start>", start="<range-start>", end="<range-end>", series=["<confirmed-area-kind>"])
lift_preview(run="<explicit-run-path-returned-by-start>", section_id="<section-id>")
lift_approve_section(run="<explicit-run-path-returned-by-start>", reviewer="<actual-authorized-reviewer>", section_id="<section-id>")
lift_approve_range(run="<explicit-run-path-returned-by-start>", reviewer="<actual-authorized-reviewer>", range_id="<range-id>", section_ids=["<section-id>"])
lift_commit(run="<explicit-run-path-returned-by-start>", range_id="<range-id>", section_ids=["<section-id>"], output="out/<new-drawing-copy.dwg>")
dossier_select(run="<explicit-run-path-returned-by-start>", start="<range-start>", end="<range-end>", k_class="<K95-or-K98>")
dossier_fill(run="<explicit-run-path-returned-by-start>", range_id="<range-id>", k_class="<K95-or-K98>", start="<range-start>", end="<range-end>", template="<approved-template-path>")
dossier_manifest(run="<explicit-run-path-returned-by-start>", template="<approved-template-path>", staged="<explicit-staged-xlsm-path>")
dossier_approve_manifest(run="<explicit-run-path-returned-by-start>", reviewer="<actual-authorized-reviewer>")
dossier_pdf(run="<explicit-run-path-returned-by-start>", range_id="<range-id>", staged="<explicit-staged-xlsm-path>")
dossier_approve_pdf(run="<explicit-run-path-returned-by-start>", reviewer="<actual-authorized-reviewer>", range_id="<range-id>", start="<range-start>", end="<range-end>", template="<approved-template-path>", staged="<explicit-staged-xlsm-path>", pdf_path="<explicit-staged-pdf-path>")
audit_export(run="<explicit-run-path-returned-by-start>")
```

## 8. Stop conditions and delivery checklist

Stop and ask for a named human decision when a source/hash/run is invalid or locked, stations are ambiguous, source/scale/tim/elevation/units/layer roles disagree, a candidate boundary is incomplete/invalid, an interval would extrapolate, tabular-vs-area handoff is unclear, a row is excluded/unresolved, an approval token is absent or stale, the golden mismatch remains, output already exists, Excel/AutoCAD/tool is unavailable, or required host schema is unknown. Never report a proposal, test, preview, `commit.json`, or partial run as an accepted result.

- [ ] Workspace, source list/versions, actual stations/range and K95/K98 scope recorded; all source inputs unchanged.
- [ ] Run path returned by start is used consistently; `check` is active and every source is verified.
- [ ] DWG export, if needed, is an approved new DXF copy; CAD source and copy relationship is traceable.
- [ ] Each CAD/PDF section has a locator, confirmed station/units and separate geometry approval where required; invalid/missing sections stay unresolved.
- [ ] `areas.json`, tabular `tabular.json`/`volume.json`, or PDF AEA outputs are not confused; each volume's actual input route is named.
- [ ] AEA inputs, measured intervals, formulas, Decimal result/quantization and golden comparison are inspectable by station/step.
- [ ] Lift preview was reviewed before section approval, then range approval; commit instructions were not mistaken for a DWG.
- [ ] Dossier uses a new staged copy, explicit manifest and explicit PDF; XLSM host safeguards and output diff/fingerprint were checked.
- [ ] Every approval names the real authorized person and binds the current content; stale gates were repeated, not reused.
- [ ] Audit/provenance, output paths, validation status, pending items and next human actions are delivered clearly.
