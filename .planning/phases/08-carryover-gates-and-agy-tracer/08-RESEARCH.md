# Phase 08: Carryover Gates and AGY Tracer - Research

**Researched:** 2026-09-09
**Domain:** Carryover regression/re-verification (K95/K98 golden, PDF calibration gates) + real AGY-host MCP evidence and human-approval provenance
**Confidence:** HIGH for code state (read this session), MEDIUM for AGY host capabilities (official docs + gemini-cli repo; probe on the real host still required by D-02)

## Summary

Phase 08 is a **verification-and-evidence phase**, not a feature phase. It has three separable workstreams with no new numeric kernel:

1. **BASE-01 (regression):** the golden infrastructure already exists and is complete — `verify_golden` evaluates both committed fixtures (`k95_km30620_km30800.json`, `k98_km30087_km30220.json`) with full mismatch reporting (`golden_gate.py:233-300` [VERIFIED: src/kcs_core/golden_gate.py:233-300]), and `tests/test_golden.py` re-derives them in-memory. The work is to actually run the regression (suite + golden gate on a canonical run) on post-change code and prove no baseline test was skipped/deleted/disabled. Note: per 08-CONTEXT the discuss survey was read-only and no test run has happened since 2026-09-07; the executing plan must include the real run.
2. **PDF-01 / CARRY-03 (bug re-verification):** 07-REVIEW.md is a *lead, not a verdict*. I re-read current code this session. **CR-01 is still present verbatim** (`derive_calibration` persists `s_v="None"` when two *distinct* V anchors share a y — pdfimg.py:497-522). **WR-01, WR-03 (residual), WR-04, WR-05, WR-06, WR-07 are still present**; WR-02 partially (no recorded-source requirement on `pdf_*` ops). Fixes belong in the shared core (`kcs_core`), then CLI and MCP return the same error envelopes for free — no AEA change, no formula change.
3. **UAT-01 + AGY-01 + MAP-07 (the real unknown):** the AGY tracer flow needs **zero new tools** — `start → check → pdf_pages → pdf_regions → pdf_calibration_propose` already returns a `pdf_calibration` checkpoint with the D-11 triple (ops.py:986-993). 35 typed MCP tools exist today (06-UAT recorded 24 — do not hard-code the old count). The hard question is **human-approval evidence (D-01/D-02)**: the only in-protocol host-mediated channel is MCP *elicitation*, and gemini-cli (the engine Antigravity builds on) **does not support it** — the implementing PR was abandoned and the tracking issue closed "not planned" as of 2026-09-06. Antigravity's documented human-interaction mechanism is **Ask-mode tool approval** (`mcp(server/tool)` pattern, Deny>Ask>Allow), which proves the human allowed *a tool call*, not that the human chose the *content*. Per D-02 the design must fail closed: record the evidence mechanism honestly on every official approval (`human_evidence`), probe the real host, and keep `human_needed` when the host provides nothing verifiable — never invent a local fallback.

**Primary recommendation:** Fix the verified review findings at the shared core with named regression tests; add one small `host_probe` op/tool (elicitation capability probe, persisted artifact) and a small `human_evidence` field on `official_provenance`; add a small PDF reject op and pending-checkpoint lister (D-04/D-12/D-13); then run golden regression and stage the D-16 UAT + AGY tracer sessions with the existing 35 tools. Expect MAP-07's human-proof to remain `human_needed` unless the live probe shows AGY renders elicitation to a human.

<user_constraints>

## User Constraints (from CONTEXT.md)

### Implementation Decisions (locked)

#### Thao tác duyệt thật
- **D-01:** Người dùng xem tóm tắt/overlay và trực tiếp xác nhận từng checkpoint trong AGY. Chỉ ghi nhận là human approval khi bằng chứng xác minh được hành động của người dùng gắn với đúng nội dung được hiển thị; agent tự gọi `approve` hoặc điền reviewer không đủ. Giữ hai bước calibration rồi geometry đã chốt ở Phase 07.
- **D-02:** Nếu AGY đang cài không cung cấp bằng chứng đủ để xác minh hành động người, giữ `human_needed` và nêu rõ khả năng còn thiếu. Không tự chuyển sang CLI, hộp thoại hay bước xác nhận cục bộ khác. Đây là lựa chọn giữ chờ, không phải cho phép hạ chuẩn MAP-07 hoặc đóng Phase 08. Khả năng host và cách xác minh là việc phải nghiên cứu/kiểm chứng, chưa được coi là đã có.
- **D-03:** Sau một quyết định hợp lệ, AGY tự tiếp tục những bước đọc/kiểm tra/tính đã đủ điều kiện đến checkpoint kế tiếp rồi dừng. Không yêu cầu lệnh "tiếp tục" ở mọi bước nội bộ; cũng không suy rộng duyệt calibration thành duyệt geometry, số liệu hay đầu ra. Giới hạn ca tracer ở D-09 vẫn được tôn trọng.
- **D-04:** Khi người dùng từ chối, ghi nhận quyết định, mở ngay bước hỏi phần cần sửa và tiếp nhận chỉnh sửa. Không tự suy đoán sửa gì; tạo preview mới và yêu cầu quyết định mới. Từ chối không biến thành đồng ý sau một lần tự chạy lại.

#### Buổi kiểm tra D-16
- **D-05:** Kiểm tra bộ DWG/PDF/raster cũ trước. Chỉ tái dùng phần xác minh được cùng mặt cắt, cùng loại và phạm vi hình học; không kế thừa sign-off cũ. Thiếu vùng/mốc thì xuất artifact mới từ bản sao DWG, giữ nguyên nguồn và lịch sử. Không dựng ca mới không liên quan chỉ để dễ đạt.
- **D-06:** Trình DWG tham chiếu, PDF và raster cạnh nhau trong bộ preview, cùng bảng tỷ lệ ngang/đứng, tim, cao độ, loại/phạm vi và số đối chiếu. Giữ nền bản vẽ/ảnh gốc dưới overlay và đánh dấu rõ phần chưa xác nhận; không thay bằng một bản vẽ sạch mất nguồn.
- **D-07:** Ưu tiên **Km30+660** làm ca bắt đầu, có điều kiện kiểm tra đủ vùng/mốc và đối chứng DWG cùng loại/phạm vi. Calibration lịch sử ghi Km30+660 dù tên file là `plot-30620.pdf`; tên file không quyết định identity. Lựa chọn ca này không chấp thuận tọa độ, scale, tim, datum, hình học hoặc số đo cũ. Nếu điều kiện không đạt, báo thiếu và chuẩn bị bằng chứng phù hợp; không tự nhận một cọc khác là đã được chọn.
- **D-08:** Khi lệch số, dẫn người dùng kiểm hình học trước: vùng/đường/mốc, identity, loại/phạm vi và calibration; sau đó truy diện tích, công thức, làm tròn. Vẫn giữ bảng đầy đủ các sai khác. Không tự coi chênh lệch là lỗi AEA, không sửa hình học cho khớp một tổng mong muốn. Kỹ sư phải thực sự kiểm và xác nhận các nguồn; một số khớp không tự sinh sign-off.

#### Luồng AGY đầu tiên
- **D-09:** Ca tracer nhỏ dùng lại đường PDF nền của D-16: khám phá tool thật → tạo run → kiểm hash/đọc trang → đề xuất calibration → dừng ở checkpoint chờ người quyết định. Không yêu cầu tracer riêng đi qua geometry hoặc xuất cống; phần kiểm hình học đầy đủ tiếp tục trong D-16. Giới hạn ca thử không miễn chứng minh hành động người thật cho MAP-07/UAT-01.
- **D-10:** Điểm vào mong muốn là **một yêu cầu nghiệp vụ bằng tiếng Việt**, kèm đường dẫn nguồn/run. AGY chọn và gọi các tool riêng hiện có; chỉ hỏi thông tin thực sự thiếu, vẫn để người dùng chọn/xác nhận trang, vùng, station và mốc theo hợp đồng Phase 07. Không thêm một tool "làm tất cả", không tính lại trong AGY và không âm thầm duyệt thay người.
- **D-11:** Bộ bằng chứng tracer gồm log/kết quả có nguồn gốc từ AGY thật và vài ảnh chụp các mốc khám phá tool, nhận checkpoint, hành động người. Chỉ lưu phần liên quan cục bộ. Ảnh chụp, bản tóm tắt do agent viết hay nhãn `driver=mcp` không thay bằng chứng duyệt gắn nội dung hoặc chứng minh host. Không nhúng toàn bộ chat vào `audit.json`; giữ tham chiếu bằng chứng và các snapshot quyết định cần thiết theo Phase 06.
- **D-12:** Khi phiên gián đoạn, tiếp **đúng run người dùng chỉ định**: kiểm lại hash nguồn và hiệu lực quyết định, rồi hiển thị checkpoint đang chờ. Tái dùng phần còn hợp lệ, không tự tạo run mới hoặc hiểu việc mở lại là chấp thuận. Nguồn đổi/mất vẫn khóa theo hash gốc, không re-baseline để tiếp tục.

#### Gỡ vướng PDF nền
- **D-13:** Trình hướng dẫn từng lỗi: nêu lỗi cần xử lý trước, đúng mặt cắt/mốc/đường và hành động tiếp theo; đồng thời hiển thị số lượng và danh sách các vấn đề còn lại. Không che các lỗi sau bằng thông báo duy nhất hoặc buộc người dùng dò traceback. Định dạng nội bộ vẫn dùng envelope chung.
- **D-14:** Cách sửa chính là người dùng chỉ/mô tả mốc hoặc điểm trên preview. AGY đề xuất tọa độ sửa, công cụ kiểm tra và hiện lại overlay để người dùng kiểm/duyệt. Chưa xác định chắc vị trí thì giữ chờ; không đoán, tự làm trơn/nối đường hoặc tự xác nhận. Không mặc định AGY có sẵn canvas chọn điểm; dùng khả năng đã kiểm chứng của host, không dựng web editor mới.
- **D-15:** Cho kiểm tiếp các mặt cắt khác **đã chọn trong cùng run** khi một mặt cắt còn vướng, nếu chúng không phụ thuộc lỗi đó. Cọc lỗi giữ danh sách vấn đề và trạng thái chưa tính; không loại âm thầm khỏi phạm vi để tạo tổng hay đầu ra chính thức giả đầy đủ. Lỗi hash của một nguồn vẫn chặn mọi bước phụ thuộc nguồn đó. Đây là tiếp tục kiểm có chọn lọc, không mở rộng thành batch processing.
- **D-16:** Sau sửa, hiển thị preview mới đầy đủ, làm nổi điểm/mốc/đường thay đổi và danh sách ngắn trước–sau; chỉ rõ quyết định nào hết hiệu lực và cổng nào cần duyệt lại. Giữ phần không đổi để dễ kiểm. Sửa line chỉ làm lại geometry của phần bị ảnh hưởng khi calibration vẫn nguyên; đổi calibration phải duyệt lại calibration, geometry và vô hiệu kết quả/duyệt đầu ra phụ thuộc theo hash.

#### Hợp đồng kế thừa — không mở lại để lựa chọn
- Giữ một `kcs_core` cho CLI/MCP; AGY chỉ điều phối. Business payload dùng Decimal strings và các quy tắc AEA/rounding đã duyệt; không sửa công thức để vượt UAT.
- Hai golden K95 `Km30+620–Km30+800` và K98 `Km30+087–Km30+220` cùng bảo vệ nguồn/approval/XLSM là hợp đồng regression. Phải chạy lại khi thực thi và trước nghiệm thu; không bỏ/tắt/xóa test nền. Capturing context không có nghĩa các test hiện đã chạy hay đạt.
- Đầu vào bất biến, hash gốc không được cập nhật để hợp thức hóa nguồn đổi. DWG qua AutoCAD trên bản sao; XLSM giữ đường Excel COM, không openpyxl save nguồn/template.
- Proposal và approval là thao tác riêng. Giữ summary, canonical payload/hash, reviewer do người nhập, thời gian, driver/version và lịch sử append-only; phân biệt effective/superseded/rejected/stale. Reviewer có thể nhập một lần mỗi run để hiển thị lại, không phải quyền tự duyệt các bước sau.
- Chưa có scale/tim/datum hoặc geometry hợp lệ, còn low confidence hay thiếu duyệt thì không tạo số được chấp thuận hoặc dùng 0 thay dữ liệu thiếu. Golden pass cũng không thay human approval.
- Bằng chứng stdio/test và bằng chứng AGY thật phải phân biệt. Raster twin phục vụ D-16/regression có kiểm soát, không chứng minh độ chính xác OCR trên scan thật hay thay hold-out độc lập của Phase 13.

#### Claude's Discretion (from CONTEXT.md)
- Không có lựa chọn sản phẩm bổ sung được giao tùy ý. Research/planning chọn chi tiết nhỏ nhất phù hợp các quyết định trên: helper/module, tên artifact, schema, cách hiển thị các hàng lỗi và sắp xếp preview.
- Tái sử dụng hash-bound ledgers, shared operations, PDF overlay/point-edit và run-local evidence. Không xây hệ thống đăng nhập/chữ ký, framework workflow hay kernel mới vì suy đoán nhu cầu.
- Xác minh khả năng AGY cung cấp bằng chứng user action và nguồn host trước khi chọn cơ chế. Không coi một chuỗi tên, cờ `human_confirmed`, token/challenge do agent tự tạo hoặc log do agent tự viết là đủ; không có cơ chế phù hợp thì D-02 giữ chờ.
- Tái hiện lỗi calibration được báo trên mã hiện hành và xác định kiểm tra còn thiếu tại lõi dùng chung; report cũ là đầu mối, không phải kết luận bug đã được xác minh. Quy tắc validation/độ chính xác hình học phải có căn cứ, không tự đặt dung sai để hợp thức hóa D-16.

### Phase Boundary (from CONTEXT.md)
- Không triển khai bóc khối lượng cống, trích bảng vector/XLSX cống, OCR scan rõ, bộ xuất cống hoặc E2E cống đầy đủ ở phase này (Phase 09–13). Không thêm web app, kernel số lượng thứ hai, nested MCP, cloud OCR, hay tự động hóa batch cả đợt. Hồ sơ v1 giữ nguyên làm lịch sử.

### Deferred Ideas (OUT OF SCOPE)
- Không có ý tưởng mới ngoài phạm vi được yêu cầu. Trích cống/OCR/tính/xuất/E2E và hold-out vẫn theo Phase 09–13 đã duyệt; phương án duyệt ngoài AGY không được chọn, không tự thêm làm fallback.

</user_constraints>

<phase_requirements>

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| BASE-01 | Golden K95/K98 sau làm tròn + bảo vệ nguồn/duyệt/XLSM còn nguyên khi thêm chức năng cống; regression chạy lại trước nghiệm thu v1.1 | `verify_golden` (golden_gate.py:233-300) + `tests/test_golden.py` + `test_kcs_mcp.py` parity đã sẵn sàng; chỉ cần chạy lại trên code hiện hành và chứng minh không test nền bị tắt (0 skip, 0 xóa) |
| PDF-01 | Calibration suy biến/thiếu mốc/hình học không hợp lệ bị chặn bằng lỗi có hành động tiếp theo, không traceback, không AEA đổi | CR-01 (`s_v="None"`) xác minh còn đúng tại pdfimg.py:497-522; WR-01..WR-07 tái xác minh tại các dòng nêu dưới; sửa tại `kcs_core`, CLI/MCP trả cùng envelope |
| UAT-01 | Hoàn tất UAT D-16 cùng mặt cắt/cùng loại-phạm vi DWG–PDF–raster, xác nhận tỷ lệ/tim/cao độ/hình học, lưu đối chiếu + hash nguồn; thiếu duyệt người thật giữ `human_needed` | Đầu mối artifact cục bộ còn tồn tại (`runs/run-d16-uat/work/*`, `runs/20260907-142247-*/`); quy trình D-05..D-08, D-15, D-16 đã có op/tool; thiếu cơ chế bằng chứng người → `human_needed` theo D-02 |
| AGY-01 | AGY thật kết nối KCS MCP, khám phá tool thật, chạy luồng nhỏ tạo run → đọc nguồn → checkpoint có hành động tiếp theo, xử lý đúng đường tiếng Việt | kcs đã đăng ký trong `~/.gemini/config/mcp_config.json` (đã đọc máy này); 35 tool hiện hành (không dùng số 24 cũ); luồng start→check→pdf_pages→pdf_regions→pdf_calibration_propose đã trả checkpoint; thiếu thư mục cache `antigravity/mcp/kcs` trên host → phải kiểm kết nối thật |
| MAP-07 | Bằng chứng duyệt ghi nội dung/hash và hành động người thật; agent tự gọi approve/tự điền reviewer không được chấp nhận | Cơ chế trong-protocol duy nhất khả thi là MCP elicitation; gemini-cli **không** hỗ trợ (issue #28074 not-planned 2026-09-06, PR #28089 bỏ dở); thiết kế fail-closed: `human_evidence` trên token + `host_probe` trên host thật; thiếu → giữ `human_needed`, không dựng fallback cục bộ (D-02) |

</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Golden regression (BASE-01) | Database/Storage tier = `kcs_core` (golden_gate + calc) | CLI/MCP invoke | Numeric truth lives in the one core; both drivers call it; fixtures are committed test assets |
| Calibration/geometry fail-closed errors (PDF-01) | `kcs_core` (pdfimg/ops) | kcs_cli + kcs_mcp (envelope passthrough) | One fix at the core makes both drivers emit the same next-action error; hosts never compute |
| AGY host connection + tool discovery (AGY-01) | Host (Antigravity MCP client) | KCS MCP server (stdio) | Discovery is the host's MCP subsystem; the server only answers initialize/tools-list honestly |
| Human decision capture (MAP-07) | Host (AGY UI) | `kcs_core` token/evidence schema | The human acts in the host; the core records *mechanism + content binding* and refuses to certify what it did not see |
| D-16 side-by-side presentation (D-06) | Host (AGY presentation of artifacts) | `kcs_core` artifacts (overlays, comparison JSON) | "Cạnh nhau" is a display requirement over run artifacts; core never renders UI |
| Resume after interruption (D-12) | `kcs_core` (run.py verify_sources, approvals.json) | Host re-entry | Hash lock and pending-decision state are persisted core artifacts |
| Rejection flow (D-04) | `kcs_core` (append-only ledger) | Host asks what to fix | Rejections must be recorded rows, not conversation context |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python | 3.12.10 (venv, `.venv/Scripts/python.exe`) [VERIFIED: .venv python --version] | Core, CLI, MCP | Existing venv; all pins verified below |
| mcp | 1.29.1 in venv/lock, pin `mcp[cli]>=1.17,<2` [VERIFIED: importlib.metadata 1.29.1; uv.lock:409] | FastMCP stdio server + **Context.elicit** for the host-probe/elicitation path | Already the Antigravity-compatible 1.x line; 2.x forbidden (v1 decision) |
| pydantic | 2.13.5 installed (transitive via mcp) [VERIFIED: importlib.metadata 2.13.5] | Elicitation schema models (required by `ctx.elicit`) | mcp's elicitation API requires a pydantic BaseModel with primitive fields (mcp/server/elicitation.py) |
| pymupdf / shapely / ezdxf / openpyxl / pywin32 | unchanged pins [VERIFIED: importlib.metadata 1.28.2 / 2.1.2 / 1.4.4 / 3.1.5 / 312] | PDF/geometry/CAD/Excel paths | No version moves in this phase |
| pytest | 9.1.1 [VERIFIED: importlib.metadata] | Regression + new named tests | Existing suite |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| (none new) | — | — | This phase should add **no new third-party dependency**. The only declaration change is promoting `pydantic` from transitive to explicit `[project] dependency` **if and only if** kcs_core/kcs_mcp imports pydantic directly (elicitation schemas). |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| MCP elicitation for reviewer capture | AGY Ask-mode approval only | Ask-mode proves "human let this tool run" but the reviewer string stays agent-typed → cannot satisfy D-01. Use Ask-mode as *supplementary* evidence (screenshot per D-11), elicitation as the only in-protocol human-input channel |
| Local CLI/confirmation fallback | (forbidden) | D-02 explicitly forbids switching to CLI/dialog/local confirmation |
| `elicit_url` (URL-mode elicitation) | form elicitation | URL mode points to an out-of-band web surface — a web endpoint is out of scope; also not in gemini-cli's advertised capability set |

**Installation:**
```bash
# no new installs required; only possible declaration edit:
# pyproject.toml [project] dependencies += "pydantic>=2.13,<3"   (already in venv 2.13.5, transitive of mcp)
uv sync
```

## Package Legitimacy Audit

> No new packages are required this phase. One possible declaration promotion audited below.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| pydantic | PyPI | active (latest 2026-08-28) [VERIFIED: seam registry signals] | high (seam returned unknown-downloads; heuristic flagged) | github.com/pydantic/pydantic | [SUS] per seam heuristic ("too-new", "unknown-downloads") | Flagged — planner must add `checkpoint:human-verify` before declaring it as a direct dependency. Mitigating facts: already installed in this venv as a transitive dependency of mcp 1.29.1 (verified: `.venv/Lib/site-packages/pydantic/__init__.py`), repo is the canonical pydantic/pydantic. Alternative that avoids the declaration entirely: do not import pydantic in kcs code (pass a dict via the lower-level session API) — but the supported FastMCP path requires a BaseModel. |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** pydantic (declaration-only; heuristic false signal — 2.13.5 is already installed and in use by mcp; still gate the edit)

*No other package names were introduced this phase. All other libraries are already pinned, installed, and previously human-approved (Phase 06/07 checkpoints).*

## Architecture Patterns

### System Architecture Diagram

```
                     ┌─────────────────────────────────────────────────┐
                     │  Antigravity host (real session)                 │
                     │  - discovers kcs MCP server (mcp_config.json)    │
                     │  - Ask-mode approval card per tool call          │
                     │  - (probe) renders elicitation form, or errors   │
                     └──────────────┬──────────────────────────────────┘
                                    │ stdio JSON-RPC (mcp 1.29)
                                    ▼
        ┌─────────────────────── kcs_mcp/server.py (35 @mcp.tool) ───────────────────────┐
        │  start  check  pdf_pages  pdf_regions  pdf_calibration_propose  ...  host_probe │
        │  every tool wraps ONE kcs_core.ops.op_* and returns a 5-key envelope            │
        └───────────────┬──────────────────────────────────┬──────────────────────────────┘
                        ▼                                  ▼
        ┌────────── kcs_core.ops (envelope: status/data/artifacts/checkpoints/errors) ──────┐
        │  proposal ops ──▶ checkpoint {gate, action, summary, canonical_payload,           │
        │                              payload_hash}   (ops.py:986-993)                     │
        │  approval ops  ──▶ append-only approvals.json token (content-hash bound)          │
        │                     + official_provenance + NEW human_evidence                    │
        │  host_probe    ──▶ host_probe.json (elicitation capability, honestly recorded)    │
        └───────────────┬───────────────────────────────────────────────────────────────────┘
                        ▼
        ┌── persisted run dir (runs/<run>/) ────────────────────────────────────────────────┐
        │ run.json (sources+sha256)  approvals.json  summaries/  pdf/calibration/*.json     │
        │ pdf/overlays/*.png  golden_state.json  host_probe.json  d16/*.json                │
        └───────────────────────────────────────────────────────────────────────────────────┘
                        ▲                                   ▲
        CLI driver ─────┘                     (evidence references out to AGY session logs,
                                               screenshots; never the chat embedded in audit.json)
```

Primary trace (AGY-01): Vietnamese request → AGY picks `start` → `check` (hash) → `pdf_pages` (read) → `pdf_regions` → `pdf_calibration_propose` → **checkpoint stop** (envelope carries `pdf_calibration` approve checkpoint + next action). Primary failure trace (MAP-07): agent supplies reviewer → token records `human_evidence.mechanism="agent_param"`, `human_confirmed=false` → classification stays `human_needed` (D-02 fail closed).

### Recommended Project Structure

All changes fit the existing layout — no new packages/modules beyond small helpers:

```
src/kcs_core/
├── pdfimg.py        # CR-01 fix in derive_calibration; WR-02 recorded-source check; WR-06 overlay section_id
├── ops.py           # WR-03 resolve on geometry/edit/approve/draft; WR-07 lobe preview fix; op_host_probe; op_pdf_reject; op_pending
├── area.py          # WR-04 _token gate filter; WR-05 keep lobe component_id
├── profile.py       # official_provenance gains human_evidence (default agent_param/human_confirmed=false)
└── audit.py         # (optional) surface human_evidence in classify output; PROVENANCE_FIELDS unchanged
src/kcs_mcp/
└── server.py        # host_probe tool (async, Context.elicit probe); reject tool; driver="mcp" unchanged
tests/
├── test_pdf_calibration.py   # + same-y distinct-x V anchors fail closed (CR-01 regression)
├── test_area.py / test_audit.py  # + WR-04 / WR-01 regressions
└── test_kcs_mcp.py           # + host_probe envelope; elicitation-error mapping (fail closed)
```

### Pattern 1: Fail-closed scale derivation (CR-01)
**What:** `derive_calibration` must never persist a calibration whose `s_h`/`s_v` is None or non-positive; zero page distance is an error even when the two marks are distinct.
**When to use:** always (the D-05 contract); regression must cover the exact reported shape — distinct V anchors sharing y.
**Example:**
```python
# Source: src/kcs_core/pdfimg.py:497-522 (current buggy shape) + 07-REVIEW.md CR-01 fix
s_h = s_v = None
if h and rd is not None:
    page_dist = _distance(h[0], h[1])
    if page_dist == 0:
        errors.append("horizontal page distance is zero; no scale may be invented (D-05)")
    else:
        s_h = rd / page_dist
if v and rdl is not None:
    page_dy = abs(v[1][1] - v[0][1])
    if page_dy == 0:
        errors.append("vertical page delta is zero; no scale may be invented (D-05)")
    else:
        s_v = rdl / page_dy
if s_h is None or s_v is None or s_h <= 0 or s_v <= 0:
    errors.append("s_h and s_v must be positive Decimal scales derived from marked anchors (D-05)")
if errors:
    raise PdfImgError(errors)
```

### Pattern 2: Human-evidence field on official approvals (MAP-07, fail closed)
**What:** every official token records HOW the reviewer value arrived. Default is the honest "agent supplied it" — the system never certifies a human action it did not observe.
**When to use:** all official approve ops (calibration/geometry/lift/manifest/pdf) via the shared `official_provenance`.
**Example:**
```python
# Source: profile.official_provenance (profile.py:93-115) gains one optional block.
# Existing PROVENANCE_FIELDS (audit.py:21-30) stay unchanged so classify_decisions'
# legacy/current logic is untouched; human_evidence is an EXTRA field, not a required one.
"human_evidence": {
    "mechanism": "agent_param",   # or "elicitation" when ctx.elicit returned action=accept
    "human_confirmed": False,     # True only when the reviewer value arrived through a
                                  # host-mediated elicitation the user answered
    "elicitation": {"message_hash": "<sha256 of the elicited message>",
                    "action": "accept", "at": "<iso8601>"},
}
```
When the elicitation round-trip happens in the approve tool (or a wrapper), the elicited reviewer replaces the agent-supplied parameter and `mechanism="elicitation"`. When elicitation is declined/cancelled → no token is written (the human said no, D-04). When the host errors ("Method not found") → record the error in host_probe.json and keep `mechanism="agent_param"`; UAT classification stays `human_needed`.

### Pattern 3: Host capability probe (D-02 verification, one small op)
**What:** an op + MCP tool that asks the *real* host, records the answer in the run. The server can read the client's declared capabilities from `session.client_params` (InitializeRequestParams) — verified present in the installed SDK (`mcp/server/session.py:86-109` [VERIFIED: .venv/Lib/site-packages/mcp/server/session.py]).
**Example:**
```python
# Source: mcp 1.29.1 FastMCP Context.elicit — .venv/.../mcp/server/fastmcp/server.py:1206-1238
from mcp.server.fastmcp import Context
from pydantic import BaseModel

class Probe(BaseModel):
    ack: bool

@mcp.tool()
async def host_probe(run: str, root: str | None = None) -> str:
    """Probe the connected client for MCP elicitation support and persist
    host_probe.json. Never throws a traceback into the envelope."""
    declared = None   # read ctx-free: session.client_params capabilities
    try:
        # FastMCP context injection: declare a Context parameter
        ...
        result = await ctx.elicit("Type YES to confirm you (a human) see this form.", Probe)
        probe = {"declared_by_client": True, "probe": result.action}
    except Exception as e:  # e.g. 'Method not found' from a client without elicitation
        probe = {"declared_by_client": None, "probe": "error", "error": str(e)}
    return _dumps(ops.op_host_probe(run, probe, root=root))
```
The op writes `host_probe.json` with `{at, elicitation: {...}, client: {serverInfo, elicitation capability seen}}` and returns the standard envelope. The *human observation* (did a form appear on screen?) is a plan checkpoint step the engineer records per D-11.

### Pattern 4: Gate-aware ledger lookup (WR-04) and provenance flattening (WR-01)
```python
# area.py:332-336 current — last approved row of ANY gate wins (WR-04):
for token in approvals:
    if token.get("section") == section_id and token.get("approved") is True:
        match = token
# Fix (review recommendation): skip gate == "pdf_calibration" rows so a legal
# re-approve of an unchanged calibration cannot shadow the standing geometry token.

# pdfimg.py:1562-1577 current — provenance nested under "official_provenance" (WR-01);
# lift/dossier splat it. Fix: splat **official_provenance(...) onto the row so
# classify_decisions (audit.py:460-463) sees the fields at row level and marks
# provenance "current" instead of "legacy".
```

### Anti-Patterns to Avoid
- **Agent-written proof:** never let an agent string (`human_confirmed: true`, a challenge token, an agent-written log) stand in for the human action (D-01, D-11). The evidence must name the mechanism and the content hash.
- **Local fallback approval:** building a CLI prompt/dialog/web endpoint because AGY lacks elicitation — explicitly forbidden (D-02, Out of Scope).
- **Silent gate swallowing:** an "ok" envelope WITH a checkpoint is the established success shape for proposals (ops.py:986-993) — a tracer that treats any `ok` as "cleared to continue" misreads the design; the host must read `checkpoints` and current approval state.
- **Pre-approving `mcp(kcs/*)` in AGY policy** to smooth the demo — it removes the Ask-mode human pause that is part of the evidence story; leave kcs tools in Ask.
- **Re-baselining:** any code path that updates `sources[].sha256` to make a changed source pass is forbidden (D-13/D-14; run.py:186-219 already never re-baselines).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Human-input channel from host UI | Custom challenge strings / local prompts | MCP elicitation via `Context.elicit` (spec 2025-06-18; SDK 1.29.1 installed) [VERIFIED: modelcontextprotocol.io spec + installed mcp source] | Protocol-native, host-rendered, three-action result; the SDK ships it |
| Content-bound approval | New signature/login scheme | `summary_hash` + `token_valid` + append-only `approvals.json` (profile.py:86-124) [VERIFIED: src/kcs_core/profile.py:86-124] | Already enforces "old token can't license new content" |
| Pending-decision list (D-12) | New tracker/DB | Small op reading persisted artifacts: proposals dirs + approvals.json → gates awaiting decision | Envelope-shaped, run-local, no state duplication |
| Rejection record (D-04) | Chat note / free-text file | Small `op_pdf_reject` writing an `approved=False` ledger row with reason + provenance → classify_decisions already renders `rejected` | classify_decisions already handles `approved is not True` rows (audit.py:439) |
| Overlay/preview/point-edit | New canvas | Existing `render_overlay(section_id=...)`, `edit_line_points`, `preview_lobe_candidates` | D-14/D-16 presentation rides existing artifacts |
| Tool discovery count | Hard-coded "24 tools" | Probe live; 35 tools today [VERIFIED: grep count @mcp.tool() = 35 in src/kcs_mcp/server.py] | 06-UAT count is stale history |

**Key insight:** the phase's evidence problem is 90% *recording and classification*, 10% *mechanism*. The content-hash binding already exists end to end; what is missing is a truthful `mechanism` field and one host probe — not a new approval system.

## Common Pitfalls

### Pitfall 1: Same-y V anchors persist `s_v="None"` (CR-01 — VERIFIED still present)
**What goes wrong:** two distinct V anchors with equal y pass the coincident-points check (`pts[0] == pts[1]` only), `page_dy == 0` skips assignment with **no error**, and `"s_v": str(s_v)` serializes `"None"`. The calibration proposal is hashed/persisted and `--approve-calibration` issues an official token for an invalid scale; geometry later dies on `Decimal("None")` (caught → PdfImgError at pdfimg.py:899-906, so no traceback — but the gate already accepted invalid input).
**Why it happens:** the zero-distance guard exists only for the horizontal Euclidean distance; the vertical delta check has no else-branch.
**How to avoid:** the Pattern 1 fix; require both scales positive before returning; block at propose time (fail closed) instead of at normalize time.
**Warning signs:** `test_fail_closed_coincident_anchors` passes while the same-y-distinct-x case has no test at all [VERIFIED: tests/test_pdf_calibration.py:202 is the only coincident test].

### Pitfall 2: Treating AGY's Ask-mode approval as human content approval
**What goes wrong:** the engineer clicks Allow on a tool card → the team records "human approved the calibration". The card approves the *tool target string* (`mcp(kcs/pdf_calibration_approve)`), not the reviewer string or the payload hash; parameters are agent-typed.
**Why it happens:** Ask mode is AGY's documented default for unconfigured MCP tools [CITED: antigravity.google/docs/permissions].
**How to avoid:** record `human_evidence.mechanism="agent_param"` for parameter-borne reviewers; only elicitation (host-rendered form) can raise `human_confirmed`. Keep screenshots (D-11) as supplementary references, never as the binding.
**Warning signs:** evidence that cites `driver=mcp`, `reviewer=jc578271`, or a screenshot as the *reason* a gate is human-approved.

### Pitfall 3: Assuming elicitation works in AGY
**What goes wrong:** `ctx.elicit()` against gemini-cli-derived hosts returns "Method not found" (v0.33.1 observed; capability still not advertised as of 2026-09-06) [CITED: github.com/google-gemini/gemini-cli issues #22249, #28074; PR #28089 abandoned].
**How to avoid:** probe first (Pattern 3), fail closed, keep `human_needed`, document the missing capability precisely (D-02). Even where supported, an agent client may auto-answer — the SDK docstring says exactly that [VERIFIED: installed mcp fastmcp/server.py:1216-1217 docstring].
**Warning signs:** any design that assumes the form rendered; any "auto-answered" elicitation counted as human.

### Pitfall 4: Last-wins ledger shadowing (WR-04) bites during D-16
**What goes wrong:** during UAT the engineer legitimately re-approves a calibration after geometry was approved (same content — legal). `_token` then returns the calibration row, `token_valid` compares it to the full summary, compute fails with "summary hash mismatch" and the section pauses.
**How to avoid:** gate-aware lookup fix (Pattern 4) before the UAT session.
**Warning signs:** section paused right after a *successful* calibration re-approve.

### Pitfall 5: Copying v1 evidence numbers as current truth
**What goes wrong:** 24-tool count (06-UAT), `28.021 m² vs 608.26 m²` kinds comparison, historical `pdf-p0-30660.json` calibration values — none are current truth. The mismatch pair is a documented scale/coverage limit, **not** an expected match or a formula bug (CONTEXT specifics).
**How to avoid:** re-derive everything live; treat `runs/` artifacts (gitignored [VERIFIED: .gitignore line 2]) as *leads* subject to D-05 identity checks (file exists, hash, same section/scope).
**Warning signs:** plan tasks that assert the old tool count, old areas, or old calibration numbers.

### Pitfall 6: Path traversal and unrecorded sources on approve/edit paths
**What goes wrong:** `op_pdf_geometry_approve` interpolates raw `--section` into `summaries/{section}.json` with no `_valid_section_name`/`require_run_artifact` guard (ops.py:1242) — a `..` section reads/writes outside the run. `list_pages`/`mark_region`/`propose_station`/`derive_calibration`/`propose_paths` accept any filesystem path not recorded in `run.json` (pdfimg.py:169-204) so a quantity-bearing PDF could change without locking the run (WR-02).
**How to avoid:** reuse `attach_external_measure`'s recorded-source check as `require_recorded_source(run_dir, src)` and call it from every `op_pdf_*` that opens a document; add the section-name guard before `write_summary`.
**Warning signs:** artifacts whose `source` string is not `str(resolve())` of a run.json path.

### Pitfall 7: Windows console/encoding during tracer evidence
**What goes wrong:** Vietnamese station text (`Km30+087`, `Lýtrinh`) through cp1252 stdout; AGY/CLI mixing.
**How to avoid:** MCP tools already `json.dumps(..., ensure_ascii=False)` over stdout protocol [VERIFIED: src/kcs_mcp/server.py:22-23]; CLI runs keep `PYTHONUTF8=1` (project convention); run.json stores absolute resolved paths.
**Warning signs:** mojibake in envelopes or run.json paths.

## Code Examples

### Existing checkpoint shape the tracer must honor
```python
# Source: src/kcs_core/ops.py:986-993 (verbatim)
    triple = _proposal_triple(cal, summary_text)
    return envelope(
        "ok",
        data=triple,
        artifacts=[str(target)],
        checkpoints=[
            {"gate": "pdf_calibration", "action": "approve", "section_id": sid, **triple}
        ],
    )
```
A successful proposal op returns `status="ok"` **with** a checkpoint — the host must read `checkpoints` and current approval state; "ok" never means "cleared" (CONTEXT Established Patterns).

### Existing run-lock contract the tracer resume must reuse
```python
# Source: src/kcs_core/run.py:186-190 (docstring verbatim)
def verify_sources(run_dir: Path) -> str:
    """Recompute the SHA-256 of every recorded source. On any missing path or
    digest mismatch, set status locked (writing the only allowed mutation of an
    existing run) and return 'locked'; otherwise return 'active'. Never
    re-baseline sources[].sha256 onto a changed file (D-13, D-14, D-15)."""
```

### Elicitation result types (installed SDK, mcp 1.29.1)
```python
# Source: .venv/Lib/site-packages/mcp/server/elicitation.py:12-36 (verbatim, trimmed)
class AcceptedElicitation(BaseModel, Generic[ElicitSchemaModelT]):
    """Result when user accepts the elicitation."""
    action: Literal["accept"] = "accept"
    data: ElicitSchemaModelT

class DeclinedElicitation(BaseModel):
    """Result when user declines the elicitation."""
    action: Literal["decline"] = "decline"

class CancelledElicitation(BaseModel):
    """Result when user cancels the elicitation."""
    action: Literal["cancel"] = "cancel"

ElicitationResult = AcceptedElicitation[ElicitSchemaModelT] | DeclinedElicitation | CancelledElicitation
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| MCP 1.x SDK, no in-tool user input | MCP elicitation in spec 2025-06-18; `Context.elicit`/`elicit_url` in mcp 1.29.1 | Spec Jun 2025; SDK present in 1.29.1 | Gives the only in-protocol human-input channel; availability depends on the client |
| gemini-cli without elicitation ("Method not found") | Still no elicitation capability (tracking issue closed not-planned; PR abandoned) | 2026-07/2026-09-06 [CITED: gemini-cli #28089, #28074, #22249] | MAP-07 evidence likely stays `human_needed` on this host; probe required before concluding |
| Antigravity MCP config only in `~/.gemini/config/mcp_config.json` | Split global + workspace `.agents/mcp_config.json`; native dir `~/.gemini/antigravity/` caches per-server state | Antigravity 2.0 docs | kcs registered globally but **no `antigravity/mcp/kcs` cache dir yet** — connection must be verified live [VERIFIED: filesystem read of C:/Users/ngleh/.gemini/antigravity/mcp/ on 2026-09-09] |
| Tool count 24 (06-UAT) | 35 typed tools in server.py | Phase 07 additions | Any plan asserting a count must re-discover on the host |

**Deprecated/outdated:**
- Trusting `reviewer="human"` (confirm_section's hardcoded identity) as a person — official ops already refuse it; legacy CAD rows with `human` must remain distinguishable from new real-human evidence [VERIFIED: ops.py:128-141; profile.py:230-272 legacy path].
- openpyxl saves on KCS `.xlsm`, second kernels, nested MCP — unchanged prohibitions, untouched by this phase.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Installed Antigravity 2.0 does not support MCP elicitation (inferred from gemini-cli OSS status; Antigravity is a fork and may differ) | Pitfall 3 / Open Questions | If AGY *does* render elicitation forms, MAP-07 can actually close in-phase — planner should treat probe outcome as the gate, not this assumption |
| A2 | AGY Ask-mode card does not display tool call parameters (only the permission target string) | Pitfall 2 | If parameters ARE displayed and the user must confirm them, Ask-mode could carry more evidential weight; still weaker than elicitation because params remain agent-typed |
| A3 | `runs/run-d16-uat/work/*` and the post0709 run dir are reusable identity-wise for D-16 (exist on disk [VERIFIED: filesystem listing 2026-09-09]) but scope/coverage match is unverified | UAT-01 / Specifics | If identity/scope checks fail, D-05 requires exporting fresh artifacts from the work copy — extra tasks |
| A4 | The current full test suite passes (340 passed was claimed at 07-09; not re-run in this research per the read-only survey boundary) | BASE-01 | A currently-red baseline changes Wave 0 (fix-first) instead of pure re-verification |
| A5 | pydantic direct import is acceptable (already installed transitively; seam SUS verdict is a heuristic false positive) | Package Legitimacy | If human verification rejects the declaration, fall back to no-elicitation design and keep `human_needed` (no evidence loss) |
| A6 | `session.client_params` exposes the client's declared capabilities at tool-call time | Pattern 3 | If None/unavailable on the host, the probe records `declared_by_client: null` and relies on the live elicitation attempt only |

## Open Questions

1. **Does the installed Antigravity render elicitation forms to the human?**
   - What we know: gemini-cli OSS does not (issue closed not-planned 2026-09-06); Antigravity docs never mention elicitation; SDK supports it server-side.
   - What's unclear: Antigravity 2.0 is a fork; its MCP client capabilities are only knowable from a live session.
   - Recommendation: make the `host_probe` live check an early execution task; record `host_probe.json`; branch the plan on its outcome (supported → elicitation-backed approvals possible; unsupported → D-02 fail-closed, `human_needed` documented).
   - RESOLVED: gated by 08-04 — Task 1 wires the `host_probe` MCP tool (fail-closed in-memory test), Task 2's live AGY session records the observed outcome in `runs/<run>/host_probe.json`, Task 3 writes the MAP-07 branch into `evidence/AGY-01-tracer-record.md`. Both outcomes are planned and valid (D-02).
2. **Will AGY's `/mcp` overlay show the kcs server connected on first use?**
   - What we know: kcs is in the global config; `~/.gemini/antigravity/mcp/` has no kcs cache dir (unlike autocad/excel/word/civil3d).
   - Recommendation: verify connection + tool discovery in the same live session; do not assert a count.
   - RESOLVED: gated by 08-04 Task 2 — the session checklist's first step verifies the `/mcp` connection and screenshots the discovered tool list; the LIVE count is recorded from the host, never asserted.
3. **Do the D-16 historical artifacts satisfy D-05 identity/scope?**
   - Recommendation: first UAT-prep task: hash + region/anchor coverage check on `plot-30620.pdf` / `BVHC_work.dwg` / raster twin; report gaps; export fresh artifacts from the work copy only where missing.
   - RESOLVED: gated by 08-05 Task 1 — `evidence/UAT-D16-prep.md` records existence/sha256/identity/coverage verdicts (reusable / gap / missing) per lead; gap or missing triggers a fresh work-copy export per D-05, never fabrication.
4. **Is the current suite green?** (A4)
   - Recommendation: run `uv run pytest` (or `.venv/Scripts/python.exe -m pytest`) as the first BASE-01 task; record counts and 0-skip proof.
   - RESOLVED: gated by 08-01 Task 1 — `evidence/BASE-01-baseline.md` records command, counts, skip audit, and HEAD sha; a RED baseline is recorded honestly, escalated, and stops before Task 2 with zero test edits.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.12 venv | all core work | ✓ | 3.12.10 | — |
| mcp SDK | MCP server + elicitation | ✓ | 1.29.1 (pin `<2`) | — |
| pydantic | elicitation schemas | ✓ (transitive) | 2.13.5 | skip elicitation path → `human_needed` (D-02) |
| pytest | regression | ✓ | 9.1.1 | — |
| uv | sync/run | ✓ | 0.11.28 | — |
| Antigravity host | AGY-01/MAP-07/UAT-01 | ✓ (installed; conversations + brain dirs present) | — | none — evidence must come from the real host |
| kcs MCP registration | AGY connection | ✓ in `~/.gemini/config/mcp_config.json` | — | register via `/mcp` overlay if stale |
| AutoCAD (host) | D-16 work-copy plot (only if fresh artifacts needed) | ✓ (AutoCAD MCP used in v1) | — | reuse existing plot under D-05 identity check |
| Microsoft Excel | not touched this phase (no dossier writes) | ✓ | — | — |
| Tesseract OCR | not required (Phase 10) | ✗ | — | out of scope; scan ops blocked per plan |

**Missing dependencies with no fallback:** none blocking.
**Missing dependencies with fallback:** Tesseract (not needed this phase); elicitation support on host (fallback is *no fallback by design* — `human_needed` per D-02).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.1.1 (`pyproject.toml` pythonpath=src, importlib mode) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `.venv/Scripts/python.exe -m pytest tests/test_pdf_calibration.py tests/test_area.py -x -q` |
| Full suite command | `.venv/Scripts/python.exe -m pytest` (or `uv run pytest`) |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| BASE-01 | Golden K95/K98 totals + per-interval displayed strings | unit (existing) | `.venv/Scripts/python.exe -m pytest tests/test_golden.py -q` | ✅ |
| BASE-01 | MCP/CLI parity survives changes | unit (existing) | `.venv/Scripts/python.exe -m pytest tests/test_kcs_mcp.py -q` | ✅ |
| BASE-01 | No baseline test skipped/deleted | audit | `git diff main -- tests/ | grep -E "skip|xfail"` + suite run with `0 skipped` | ❌ execution task |
| PDF-01 | Same-y distinct-x V anchors fail closed (CR-01) | unit | `.venv/Scripts/python.exe -m pytest tests/test_pdf_calibration.py::test_fail_closed_zero_vertical_delta -x` | ❌ Wave 0 |
| PDF-01 | Ledger lookup ignores calibration gate (WR-04) | unit | `.venv/Scripts/python.exe -m pytest tests/test_area.py::test_calibration_row_does_not_shadow_geometry_token -x` | ❌ Wave 0 |
| PDF-01 | PDF tokens classify provenance current (WR-01) | unit | `.venv/Scripts/python.exe -m pytest tests/test_audit.py -q -k pdf` | ✅ (extend) |
| PDF-01 | Rejected calibration records decision (D-04) | unit | new `tests/test_ops.py::test_pdf_reject_records_decision` | ❌ Wave 0 |
| AGY-01/MAP-07 | host_probe envelope + fail-closed on missing elicitation | unit (in-memory MCP) | `.venv/Scripts/python.exe -m pytest tests/test_kcs_mcp.py -q -k host_probe` | ❌ Wave 0 |
| UAT-01 | D-16 human exercise | manual-only | human UAT checklist (07-USER-SETUP pattern, updated) | manual-only — cannot be automated per D-16 |

### Sampling Rate
- **Per task commit:** quick run command (touched modules)
- **Per wave merge:** full suite command
- **Phase gate:** full suite green + `verify_golden` run on a canonical tabular run before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_pdf_calibration.py::test_fail_closed_same_y_v_anchors` — covers CR-01/PDF-01
- [ ] `tests/test_area.py::test_calibration_row_does_not_shadow_geometry_token` — covers WR-04
- [ ] `tests/test_kcs_mcp.py::test_host_probe_envelope_fail_closed` — covers AGY-01/MAP-07 probe
- [ ] `tests/test_ops.py::test_pdf_reject_records_decision` — covers D-04
- (Framework install: none — pytest already configured)

## Security Domain

### Applicable ASVS Categories (security_enforcement enabled, ASVS L1)

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | local single-user tool; no accounts |
| V3 Session Management | no | runs are local artifacts |
| V4 Access Control | yes (trust boundary) | proposal/approval split + content-hash tokens; agent cannot self-license compute |
| V5 Input Validation | yes | Decimal-only parsing; `PdfImgError` aggregate errors; fail-closed scale/anchor validation (Pattern 1) |
| V6 Cryptography | yes | sha256 content binding only (`summary_hash`, `sha256_file`); never hand-rolled crypto |
| V7 Logging/Evidence integrity | yes | append-only ledgers; no chat embedded in audit.json (D-11); evidence references only |
| V14 File handling | yes | `require_run_artifact`, never-save-source; add `_valid_section_name` guard on approve paths (Pitfall 6) |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Agent self-approval (fake reviewer / self-called approve) | Spoofing / Repudiation | content-bound tokens + `human_evidence` mechanism field; `human_confirmed=false` for agent-supplied params; elicitation-only path to `true` |
| Source tampering hidden from run | Tampering | `verify_sources` hash lock, never re-baselined (run.py:186-219); WR-02 fix extends coverage to all pdf ops |
| Path traversal via `--section` | Tampering/Elevation | `_valid_section_name` + `require_run_artifact` before write (currently missing on approve-geometry, ops.py:1242) |
| Traceback leaking internals instead of a checkpoint | Information (usability) | aggregate `PdfImgError`/envelope errors with next actions (D-13) |
| Silent approval via pre-allowed `mcp(kcs/*)` policy | Elevation | keep kcs tools in Ask mode; do not add allow patterns for approval tools |

## Sources

### Primary (HIGH confidence)
- Read this session: `src/kcs_core/pdfimg.py` (497-522, 899-906, 1520-1577, 169-203), `src/kcs_core/ops.py` (88-141, 900-993, 1055-1303), `src/kcs_core/area.py` (290-336, 420-494), `src/kcs_core/profile.py` (86-124, 230-272), `src/kcs_core/run.py` (full), `src/kcs_core/golden_gate.py` (full), `src/kcs_core/audit.py` (21-30, 340-465), `src/kcs_mcp/server.py` (full), `tests/test_golden.py`, `tests/test_pdf_calibration.py` (names), `pyproject.toml`, `uv.lock` (mcp pin)
- Installed SDK source: `.venv/Lib/site-packages/mcp/server/fastmcp/server.py:1206-1238` (`Context.elicit`), `.venv/Lib/site-packages/mcp/server/elicitation.py` (result types), `.venv/Lib/site-packages/mcp/server/session.py` (`client_params`)
- modelcontextprotocol.io spec 2025-06-18 — Elicitation page (elicitation/create, capability, accept/decline/cancel, flat primitive schemas) [VERIFIED cross-checked against installed SDK]
- Local filesystem: `C:/Users/ngleh/.gemini/config/mcp_config.json` (kcs registered), `C:/Users/ngleh/.gemini/antigravity/` (conversations/*.db, brain/*, mcp/ per-server dirs without kcs), `runs/run-d16-uat/work/*`, `runs/20260907-142247-*/`

### Secondary (MEDIUM confidence)
- antigravity.google/docs/mcp — config locations, MCP Store, disabledTools [CITED]
- antigravity.google/docs/permissions — Deny>Ask>Allow, mcp(server/tool) patterns, interactive approval card, scope editing [CITED]
- antigravity.google/docs/cli/mcp — /mcp overlay, status rings, reload, connection logs [CITED]
- github.com/google-gemini/gemini-cli issues #28074 (no elicitation capability, not planned, 2026-09-06), #28089 (PR abandoned 2026-07-07), #22249 ("Method not found", v0.33.1) [CITED]

### Tertiary (LOW confidence — validate on host)
- Assumption that Antigravity 2.0 (closed fork) behaves like gemini-cli OSS for elicitation (A1)
- Exact Ask-card parameter visibility (A2)

## Metadata

**Confidence breakdown:**
- Code state / review findings re-verification: HIGH — every claim re-read in current source this session with line citations
- Golden regression infrastructure: HIGH — `verify_golden` + fixtures + tests read in full
- AGY host capabilities: MEDIUM — official docs + gemini-cli repo; live probe mandated by D-02
- Human-approval evidence design: HIGH for the fail-closed schema; MEDIUM for whether elicitation becomes available

**Research date:** 2026-09-09
**Valid until:** 2026-10-09 (gemini-cli/Antigravity MCP feature churn is fast — re-check elicitation status before execution)