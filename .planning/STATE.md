---
gsd_state_version: "1.0"
milestone: v1.1
milestone_name: Khối lượng cống & PDF kiểm chứng
current_phase: 13
current_phase_name: Independent Acceptance and AGY E2E
current_plan: Not started
status: completed
stopped_at: context exhaustion at 75% (2026-11-16)
last_updated: "2026-11-16T05:36:18.136Z"
last_activity: 2026-11-16
last_activity_desc: "Quick 261116-gu0 CODE VERIFIED / LIVE BLOCKED: OCR source locators -> image packet -> AGY structured proposals -> KCS DRAFT. OCR-only public takeoff disabled. 679 offline tests pass; source/cache/index preserved. Real three-page packet prepared from 233 cached pages. AGY native image read DONE but 150s timeout returned no proposal. KCS MCP points to nonexistent old checkout; installed CLI/imports broken. No full-document takeoff accepted, host config changed, stage or commit."
state_head: bf93d40d1c821a21551b2e062ff1aa4dc94adde5
progress:
  total_phases: 6
  completed_phases: 6
  total_plans: 49
  completed_plans: 49
  percent: 100
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-09-19)

**Core value:** Tạo ra số liệu khối lượng nền đường và vật liệu cống có thể kiểm chứng tới nguồn đầu vào, khớp bộ số mẫu đã duyệt sau quy tắc làm tròn tương ứng.
**Current focus:** Phase 13 complete — v1.1 not released (EVAL/AGY deferred)

## Current Position

Phase: 13 (Independent Acceptance and AGY E2E) — COMPLETED
Current Phase: 13
Current Plan: Not started
Total Plans in Phase: 16
Status: All phases complete
Last activity: 2026-11-16 - Quick 261116-l6h: đã biên soạn workspaces/HSNL_566/docs/HSNL_564.md; kiểm tra tài liệu PASS, chờ xác nhận phiên bản BCTC 2023 và chứng từ nguồn lực; chưa commit. Chi tiết thay đổi ứng dụng gần nhất trước tác vụ tài liệu được giữ ở dòng mô tả bên dưới.
Last Activity Description: Đã thêm pipe_vision core, CLI --prepare-vision/--vision-draft và MCP pipe_vision_prepare/pipe_vision_draft dùng cùng ops; tắt nhánh public --extract-pdf OCR-only, giữ parser/cache/bản cũ làm bằng chứng chưa chấp nhận. 73 focused tests và 679 offline tests PASS (9 deselected, 10 warning cũ); Ruff phần sửa PASS, E741 có sẵn trong tests/test_kcs_mcp.py không đổi. Đã dùng 233 cache nguồn đúng hash để tạo packet thật trang 11/13/43 tại workspaces/4. tra_linh/cong_tron/scratch/vision-261116-gu0/. Trace AGY conversation 5ba3a556-c55d-46db-a137-d56804b6de27 xác nhận native read_file p0011.png DONE, nhưng timeout 150s trước khi trả proposal: KHÔNG coi là bóc thành công/E2E. AGY CLI kcs MCP đang trỏ D:/cty566/kcs-tool không tồn tại; launcher kcs.exe lỗi trampoline, installed kcs_cli/kcs_mcp chưa import được. Không tự sửa host config hoặc thay bằng script. Cần phục hồi đúng entry point/MCP trên host, reload và xác minh live schema rồi mới tiếp tục các batch ảnh/proposal và đối soát phủ toàn hồ sơ. Chưa có workbook toàn bộ được chấp nhận hay approval kỹ thuật. Staged fingerprint 5255efd0c5d5c500c690a5751f0cc133b43ca8d4eeb26f9f089c4bbe5596ffee nguyên trạng; không stage/commit/push. Xem quick 261116-gu0 SUMMARY.

Progress: [██████████] 100% (milestone v1.1)

## Milestone Context

- **v1.1 đang hoạt động:** PDF vector + scan rõ, khối lượng cống/vật tư, AGY thật, CLI/MCP một lõi. Roadmap: Phase 08–13.
- **v1 (lịch sử):** Phase 01–07 đã lưu trữ nguyên trạng tại `.planning/milestones/` ngày 2026-09-08. v1 **chưa nghiệm thu đầy đủ, chưa shipped** — không tag, không release. Việc còn mở: CARRY-01 (UAT D-16 `human_needed`), CARRY-02 (MCP stdio ≠ AGY thật), CARRY-03 (lỗi calibration PDF nền cần kiểm lại), CARRY-04 (bộ cống chưa phải golden đã duyệt).
- Các trạng thái kế thừa của Phase 01–07 (hoàn thành phần kỹ thuật, verification còn `human_needed`) là lịch sử lưu trữ, không tuyên bố nghiệm thu.

## Performance Metrics

**Velocity (v1 — lịch sử, chưa nghiệm thu):**

- Total plans completed: 74
- Average duration: —
- Total execution time: 0 hours

**By Phase (v1):**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 1 | 2 | - | - |
| 02 | 5 | - | - |
| 03 | 8 | - | - |
| 04 | 5 | - | - |
| 05 | 10 | - | - |
| 09 | 7 | - | - |
| 10 | 5 | - | - |
| 11 | 6 | - | - |
| 12 | 10 | - | - |
| 13 | 16 | - | - |

**v1.1:** 6 phase hoàn thành (08 5, 09 7, 10 5, 11 6, 12 10, 13 16/16 — 2026-09-21). EVAL-01/02/03 và AGY-02 hoãn sang version sau. Không `/gsd-complete-milestone`, không tag, không release.

**Recent Trend:**

- Last 5 plans: —
- Trend: —

*Updated after each plan completion*
**Per-Plan Metrics (v1 — lịch sử):**

| Plan | Duration | Tasks | Files |
|------|----------|-------|-------|
| Phase 01-immutable-kcs-run P01 | 15 | 2 tasks | 11 files |
| Phase 01 P02 | 25min | 3 tasks | 3 files |
| Phase 02-golden-aea-quantities P01 | 12 | 2 tasks | 9 files |
| Phase 02-golden-aea-quantities P02 | 18 | 3 tasks | 5 files |
| Phase 02-golden-aea-quantities P03 | 12 | 2 tasks | 3 files |
| Phase 02-golden-aea-quantities P04 | 18 | 3 tasks | 4 files |
| Phase 02 P05 | 2min | 3 tasks | 2 files |
| Phase 03 P06 | 35min | 2 tasks | 4 files |
| Phase 03-confirmed-dwg-geometry P07 | 13 | 2 tasks | 2 files |
| Phase 03-confirmed-dwg-geometry P08 | 8 | 3 tasks | 6 files |
| Phase 04-remaining-quantities-and-lift-cut P01 | 12 | 2 tasks | 7 files |
| Phase 04 P04-02 | 22min | 2 tasks | 6 files |
| Phase 04-remaining-quantities-and-lift-cut P03 | 25 | 2 tasks | 4 files |
| Phase 04-remaining-quantities-and-lift-cut P04 | 65 | 3 tasks | 2 files |
| Phase 04-remaining-quantities-and-lift-cut P05 | 130 | 2 tasks | 5 files |
| Phase 05-kcs-dossier-export P01 | 4 min | 2 tasks | 8 files |
| Phase 05 P10 | 6 | 3 tasks | 4 files |
| Phase 06 P06-01 | 14 | 3 tasks | 8 files |
| Phase 06 P06-02 | 4 | 2 tasks | 8 files |
| Phase 06 P06-03 | 2 min | 2 tasks | 2 files |
| Phase 06 P06-04 | 15m | 3 tasks | 9 files |
| Phase 06 P06-05 | 21 min | 2 tasks | 2 files |
| Phase 07 P01 | 19 | 3 tasks | 7 files |
| Phase 07 P02 | 12 min | 2 tasks | 7 files |
| Phase 07 P03 | 10 | 3 tasks | 5 files |
| Phase 07 P04 | 8 | 2 tasks | 2 files |
| Phase 07 P05 | 8 min | 2 tasks | 3 files |
| Phase 07 P06 | 10min | 2 tasks | 9 files |
| Phase 07 P07 | 14 min | 2 tasks | 7 files |
| Phase 07 P08 | 17 min | 2 tasks | 5 files |
| Phase 07 P09 | 8 | 2 tasks | 2 files |
| Phase 08 P01 | 13 | 2 tasks | 4 files |
| Phase 08 P02 | 11 | 3 tasks | 7 files |
| Phase 08 P03 | 10 | 3 tasks | 8 files |
| Phase 08 P04 | 6 | 3 tasks | 5 files |
| Phase 08 P05 | 8 | 3 tasks | 3 files |
| Phase 09-01 P01 | unknown (continued session) | 3 tasks | 7 files |
| Phase 09-02 P02 | 13 | 3 tasks | 7 files |
| Phase 09-03 P03 | 20 | 3 tasks | 6 files |
| Phase 09-04 P04 | 17 | 3 tasks | 7 files |
| Phase 09-05 P05 | 23min | 3 tasks | 7 files |
| Phase 09-06 P06 | 26min | 2 tasks | 7 files |
| Phase 09-07 P07 | 8min | 2 tasks | 4 files |
| Phase 10 P01 | 10 | 3 tasks | 9 files |
| Phase 10 P02 | 26 | 2 tasks | 8 files |
| Phase 10 P03 | 16 | 2 tasks | 9 files |
| Phase 10 P04 | 20min active | 2 tasks | 6 files |
| Phase 10 P05 | 7min | 2 tasks | 2 files |
| Phase 11 P01 | 28min | 3 tasks | 7 files |
| Phase 11 P02 | 18min | 3 tasks | 6 files |
| Phase 11 P03 | 16min | 3 tasks | 6 files |
| Phase 11 P04 | 26min | 3 tasks | 2 files |
| Phase 11 P5 | 15 | 3 tasks | 7 files |
| Phase 11 P06 | 5 min | 2 tasks | 2 files |
| Phase 12 P01 | 22m | 3 tasks | 10 files |
| Phase 12 P02 | 21m | 3 tasks | 6 files |
| Phase 12 P03 | 10 min | 3 tasks | 8 files |
| Phase 12 P04 | 15m | 3 tasks | 7 files |
| Phase 12 P05 | 11m | 3 tasks | 6 files |
| Phase 12 P06 | 21m | 3 tasks | 8 files |
| Phase 12 P07 | 10 min | 3 tasks | 4 files |
| Phase 12 P08 | 3 min | 3 tasks | 2 files |
| Phase 12 P09 | 4 min | 3 tasks | 2 files |
| Phase 12 P10 | 6min | 3 tasks | 2 files |
| Phase 13 P01 | 9 min | 3 tasks | 7 files |
| Phase 13 P02 | 11 min | 3 tasks | 6 files |
| Phase 13 P03 | 14 min | 3 tasks | 6 files |
| Phase 13 P04 | 12 min | 3 tasks | 6 files |
| Phase 13 P05 | 24 min | 3 tasks | 8 files |
| Phase 13 P06 | 3 min | 3 tasks | 3 files |
| Phase 13 P07 | 3 min | 3 tasks | 6 files |
| Phase 13 P08 | 6 | 3 tasks | 2 files |
| Phase 13 P09 | 2 min | 3 tasks | 3 files |
| Phase 13 P10 | 6 min | 3 tasks | 1 files |
| Phase 13 P11 | 37m | 3 tasks | 6 files |
| Phase 13 P12 | 5 min | 2 tasks | 3 files |
| Phase 13 P13 | 6 min | 3 tasks | 2 files |
| Phase 13 P14 | 15min | 3 tasks | 3 files |
| Phase 13 P15 | 12min | 2 tasks | 1 files |
| Phase 13 P16 | 22min | 3 tasks | 3 files |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.

**Decisions v1.1 execution (2026-09-14, Phase 10):**

- 10-01: OCR proposals reuse the Phase 09 record shape with method=ocr, readings (observed pass 1 only) and locator.ocr chain; evidence ids namespaced {sha8}-p{page}-ocr{n} so vector and OCR proposals on one region never collide (PDF-07, D-05).
- 10-01: Clip OCR maps words back to unrotated_mediabox via a single-page remove_rotation work copy + page.derotation_matrix — Page.get_textpage_ocr is never called (probe-verified view-space mismatch, RESEARCH Pitfall 1); propose_fields_ocr does not rewrite the D-07 cluster.json.
- 10-01: op_ocr_status reports missing tessdata as data.missing with status ok (the diagnostic succeeds); scan ops fail closed with a named component error + next action kcs ocr --setup (D-09) — never ok with an empty evidence list (Pitfall 4). Vector-only ops stay unblocked.
- 10-01: Requirements PDF-07/PDF-08 stay open — shared with 10-02/10-03/10-04 per the shared-ID gate (0/2 ready at 10-01 close).
- 10-02: Light pass layering — propose_fields_ocr keeps core default light=False (10-01 pinned contract readings==[pass 1]); op_culvert_ocr_propose defaults light=True so CLI/MCP always run the single D-01 light pass (grayscale + gamma_1_5 on a pixmap copy, never a loop) with uncertainty reasons and the original/processed clip pair under run/culvert/ocr/.
- 10-02: Side-by-side artifact names {region_id}.original.pass1.png / .processed.pass2.png (the plan's .pass1.png/.pass2.png could never satisfy the pinned test requiring an artifact path containing "original"); ops sidecar {region_id}.json lists [grayscale, gamma_1_5].
- 10-02: op_culvert_ocr_switch_propose emits the culvert_ocr_switch checkpoint on every kept region (pinned d04 test asserts checkpoints on a clean region); clean region returns data.needed=False with no switch.json; no OCR inside the switch, no new approve gate, no auto fallback (D-04, T-10-D04).
- 10-02: Uncertainty is the closed reason list pass1_pass2_differ/ocr_char_unclear/missing_unit/source_unclear computed from observed readings; missing_unit is token-level cluster evidence; source_unclear only when a light pass ran and read nothing; never a numeric confidence (T-10-05, D-05/D-07).
- 10-02: Requirements PDF-07/PDF-09 stay open — shared with 10-03 per the shared-ID gate.

- 10-03: OCR grids land on the existing Phase 09 grids/ store with method=ocr and an
  extractor_original deepcopy of ALL cells/title_row/unit_row taken before the write —
  edit_grid/extract_approve are reused as-is (no second approve gate); rows are grouped
  from pass-1 words by overlapping y then global x bands, and find_tables is never
  called on a raster clip (PDF-07, D-05, T-10-04).
- 10-03: Per-cell uncertainty is REQUIRED from the two passes (the fields closed reasons
  plus grid-level column_alignment when a row's word count differs from title_row
  length); OCR grid holes stay raw '' / value null / status empty with issue
  empty_cell — no 0, no neighbour fill, and a >=90% mediabox grouping stays pending
  (PDF-09, D-05/D-06, T-10-05).
- 10-03: group_issues None-path also re-reads grids/*.json and method=ocr proposals; an
  OCR field proposal with no recorded uncertainty groups under ocr_uncertain, blocking
  causes (missing_unit, empty_cell, column_alignment, pass1_pass2_differ) carry
  priority blocks_calc and sort first, xlsx groups are untouched (D-06).
- 10-03: issues.json payload key renamed items -> groups per the pinned Wave-0 contract
  (ops readers + 2 evidence test bodies follow); PDF-07/PDF-09 marked complete at 10-03
  close, PDF-08 stays open for 10-04 per the shared-ID gate.

- 10-04: Install support is a SEPARATE permission-gated op — op_ocr_setup(confirm,
  tessdata_dir); the dry-run lists dest/official tessdata_fast URLs/dest paths behind an
  ocr_setup checkpoint with no network and no writes, scan ops structurally cannot reach
  it (sentinel test stays green) (PDF-08, D-09, T-10-02).
- 10-04: confirm=True fetches ONLY vie+eng traineddata via stdlib urllib
  (fetch-all-then-write, empty payloads refused before any byte), writes ocr.json
  (url/tag/size/sha256/checked_at) BESIDE the dest, re-runs ocr_status, and carries the
  ocr_trial invite — no page/file/run auto-picked (D-10/D-12); no subprocess, no setx,
  no pip, no Tesseract installer; an unwritable dest raises a named D-11 stop with no
  elevation or machine-wide fallback (D-11, T-10-11).
- 10-04: The real download ran ONCE with explicit user approval at the blocking-human
  checkpoint: %LOCALAPPDATA%/kcs-tool/tessdata holds vie.traineddata 531,275 B
  (sha256 79df64ca...) + eng.traineddata 4,113,088 B (sha256 7d4322bd...) from
  tesseract-ocr/tessdata_fast/main; ocr-status reports ready with a passing smoke;
  PDF-08 marked complete (last declarer) — Phase 10 4/4.
- 10-04: [Rule 1] Rotated-page clip OCR fix — the pymupdf remove_rotation formula probed
  rendering the VIEW orientation (text sideways, OCR glyph garbage on first real run);
  _clip_raster now forces rotation 0 WITHOUT baking (set_rotation(0) work copy) so the
  clip raster is upright in unrotated_mediabox space and the derotation back-matrix is
  deleted; the pinned requires_tessdata mapping test passes against the real engine
  (full suite 443 passed / 0 failed / 0 skipped).

**Decisions v1.1 execution (2026-09-17, Phase 11):**

- 11-01: Line unit comes from `_FORMULA_UNITS` (m3 for the four volumetric formulas) rather than an extra unit key, keeping the pinned `lines.json` group shape exact; a rounding table is usable only with a `token_valid culvert_rule kind=rounding` row AND at least one row carrying both `places` and `mode` — two disagreeing rows for one (unit, step) raise `TakeoffError` instead of picking a winner (CUL-07, D-14).
- 11-02: The D-02 collapse key is the operand SOURCE of every role (evidence_id/field_id/unit), not a re-resolved number: two rows reading the same source with a different value are one đốt, two rows reading different sources never merge; `group_count` stays the only count multiplier, so `dot_ids` never doubles the scope (CUL-01/02, D-02).
- 11-03: `steel_len` joined FORMULAS with exactly three roles; mark and diameter ride the group and line as IDENTITY so a ký hiệu can never multiply a length. A discovered kg/m table is never usable for mass until `culvert_rule kind=kgm` is token_valid — `missing_mass` names `kgm` rather than rounding (CUL-05, D-05/D-08).
- 11-04: `joint_type` and `quy_cach` went into `_collapse_key` rather than a split rule (the key IS the identity); totals key on `unit_native` so D-10's "unlike units are never added" is structural, not a coincidence of `line['unit']`; a conversion row with a matching from_unit but no basis is refused, naming the missing source (CUL-06, D-10/D-11).
- 11-05: The D-15 pair rides INSIDE `results['totals']` as four named keys, each keyed per native unit (m3 and m never added into one number); a unit with no approved (unit, step total) row gets NO rule total and is listed in `missing_total_rule`; `difference` keeps the exact Decimal of the subtraction rather than re-quantizing (CUL-07, D-15).
- 11-06: `operand_view` is called with `field_ids` omitted so the stored licensed list is re-read — the same recompute `audit._current_hashes` performs, keeping takeoff and the audit classifier on one hash; the bound `field_id` must be a member of that list AND of the matching `culvert_operand` row BEFORE `token_valid`, because extract-confirmed is not an operand license (CUL-01, D-01/D-14, closes CR-01).

**Decisions v1.1 planning (2026-09-09):**

- Người dùng duyệt roadmap v1.1 ngày 2026-09-09: 6 phase (08 Carryover Gates and AGY Tracer, 09 Vector PDF and XLSX Evidence, 10 Clear-Scan OCR and Uncertainty, 11 Culvert Takeoff, 12 Reconciliation and Controlled Outputs, 13 Independent Acceptance and AGY E2E); 38/38 yêu cầu ánh xạ đúng một phase. Sẵn sàng lập plan Phase 08; đây là duyệt planning, không phải duyệt số liệu hay nghiệm thu.
- Người dùng chọn (2026-09-09): chặn OFFICIAL khi còn critical chưa giải; DRAFT được phép có watermark + danh sách chưa giải; extractor trước duyệt mục tiêu ≥98%/≥95% exactness, ≥80%/≥70% coverage (ngưỡng nghiệm thu, chưa đo); sau duyệt 100% trên bộ đối chứng đã duyệt — không phải cam kết mọi PDF tương lai.
- Thiếu hold-out độc lập ⇒ `accuracy_not_demonstrated`; không đóng EVAL-01/02/03 hay nghiệm thu milestone. Mốc thu thập ≥2 vector độc lập + ≥2 scan rõ thật là khuyến nghị, chưa phải dữ liệu đã giao.
- M100 và móng giật cấp C25 chỉ `observed_out_of_scope`; không tính trong v1.1.
- AGY tracer và chính sách bằng chứng duyệt người thật đặt từ Phase 08, không đợi cuối milestone; client stdio/unit test không phải bằng chứng AGY. Không hard-code tên reviewer — vấn đề là agent tự điền danh tính thay quyết định người.
- Quyết định dữ liệu KM122 (C30 1043.150/886.076/346.055; đá dăm 83.190/83.20; C25 một/cả hai đầu; kg/m; tập trang) là của kỹ sư — roadmap không chọn; chưa giải thì không OFFICIAL.
- Culvert không dùng AEA nền; bằng chứng bảng không phải calibration tim/cao độ; cổng xuất/audit theo domain cống nhưng giữ kiểm tra an toàn dùng chung; không kernel thứ hai, không nested MCP, không cloud OCR.

**v1 decisions (lịch sử, giữ nguyên từ Phase 01–07):**

- v1 is K95/K98 only; C3D-01, PAY-01, BAT-01, CAT-* stay out of this roadmap
- One `kcs_core` behind CLI and MCP; AutoCAD MCP is the DWG host (not ODA)
- Excel COM clone-fill for `.xlsm`; never openpyxl `save()` on KCS templates
- ING-05 (PDF/image) is v1 but sequenced last so it cannot block the first DWG golden match
- Human checkpoints are product behavior; writes require the same approval tokens on every driver
- [Phase 1]: Locked run.json schema_version 1: one manifest per run dir (option-a); sources path/size/sha256/file_type/role; stations original/metres-string/canonical_id/provenance
- [Phase 1]: start_run validates all sources+stations first; StartRunError on any problem and no run dir created (D-07, D-10)
- [Phase 1]: Station canonical_id = str(metres) so Km30+087 and Km30087 share identity 30087 (D-12)
- [Phase 1]: resolve_station dict maps exact stripped original to metres string; Ambiguous accepts only an interpretation-matching value, NamedPeg accepts explicit Decimal (never label/neighbours)
- [Phase 1]: verify_sources locks with lock{reason,path[,expected,actual]}; sha256 never re-baselined; kcs check --run exits 0 active / 2 locked
- [Phase 02]: GoldenProfile v1 locks 2 dp + ROUND_HALF_UP (Excel ROUND half-away-from-zero) as the only report-cell quantization; intervals and sums stay full precision (D-14, D-15)
- [Phase 02]: Interval length is always the canonical-metre difference; extra peg 30763.93 is a first-class station splitting 3.93/16.07, never a 20 m grid (QTY-01, D-08)
- [Phase 02]: First station in range contributes volume 0 as a station row, not an IntervalResult (QTY-02)
- [Phase 02]: SeriesMapping gains an optional sheet field; a series naming a different sheet than the mapping sheet is rejected (D-12)
- [Phase 02]: Row provenance is alias -> list of dicts {ref, formula, cached}; coalesced duplicates merge the lists (D-04, D-03)
- [Phase 02]: Blank/non-numeric area errors name both the station text and the alias so every affected station/series is reported (D-11)
- [Phase 02]: Off-coc bounds interpolate at full Decimal precision as tagged InterpolatedRow; exact-on-coc stays original; extrapolation and reversed/equal bounds refused (D-05..D-08)
- [Phase 02]: Golden fixtures store displayed authority and full-precision volumes as JSON strings; the dtich G77 cached IEEE artifact is never the expected total (D-13)
- [Phase 02]: compare_to_fixture walks intervals in order then the total, raising GoldenMismatch at the first divergent step with operands/formula/policy (D-16)
- [Phase 02]: GoldenMismatch policy names 2 dp and ROUND_HALF_UP; synthetic 1.225 -> 1.23 inferred from Excel ROUND, no golden .xx5 cell (A2, D-15)
- [Phase 03]: Applied repairs mutate working linework (repair: closure entities; trim-extend endpoint replacement) and compute resolves the last approved approvals.json row (last-wins), so re-confirm after apply restores compute_section_areas (CR-01/CR-02, D-05). — Ledger stays append-only; a stale first token can never license new geometry; token_valid requires approved True and matching summary_hash.
- [Phase 03-confirmed-dwg-geometry]: ARC_SAGITTA is a named Decimal metres constant; a single _densify_virtual helper (shared by LWPOLYLINE and POLYLINE) densifies bulged segments to ordered flattened samples via ezdxf virtual_entities(), never retaining the original bulged chord pair as a tail (ING-03, CR-04). — CR-04 showed get_points('xyb') concatenated with virtual_entities ARC samples kept the bulged chord plus a tail (self-overlap/sliver), and POLYLINE vertex bulge was coerced to Decimal 0 so arcs silently collapsed to chords. Densifying both from the same LINE/ARC walk is fewer lines and keeps the CR-04 off-chord/ordered/start-end contract in one place.
- [Phase 03]: [Phase 03-08]: reject_repair exclude records kind+section_id and compute_section_areas omits that kind from approved totals (status excluded, total None, never an approved 0); repick makes confirm_section refuse dropped handles. kcs discover loads profile.json when present (writes the default only on first discover), so a promoted version 2 survives rediscover. kcs repair --propose persists repairs.json via propose_repairs. discover writes cad_meta.json; compute_areas copies insunits/measurement/profile_version/gap_tolerance/units onto areas.json; compute_section_areas refuses unless units_confirmed is True.
- [Phase 04]: K98 1.275 is per-side AREA (8.5 x 0.15), never a depth/thickness; stored as per_side_area in the fixture
- [Phase 04]: reconcile_nen_row.json names lề as an excluded alias (le), never a nền operand
- [Phase 04]: A1-A5 locked option-a (count x thickness): k98_lift_count 2, k98_lift_thickness 0.15, k95_lift_thickness 0.25, left_extent/right_extent independent 8.5; derived K98 total depth 0.30 shown in preview; defaults overridable per D-08/D-10 (D-07)
- [Phase 04]: QTY-04 workbook roles per RESEARCH A4: D=BVTC nen, E/F=prior nen lots, G=current-lot corroboration, H=le excluded, K mixes le, P=nen-only Con lai; le aliases rejected as any nen operand (T-04-04)
- [Phase 04]: remaining.json payload is {remaining_payload_hash, rows:[...]}; the hash pins the exact rows an overrun token may approve (D-04, QTY-04)
- [Phase 04]: remaining_approvals.json is a separate overrun ledger so approvals.json confirm tokens stay valid (T-04-05)
- [Phase 04]: A le alias, an empty BVTC role, or an alias reused across roles fails closed into one ReconcileError (A4, T-04-04)
- [Phase 04]: Tong NT corroborates remaining_before_current; Còn lại corroborates remaining_after_current (D-01)
- [Phase 04]: Only a leftover shorter than k95_lift_thickness is the single partial bottom lift with thickness_actual; full K95 bands use the configured thickness (D-06, A2)
- [Phase 04]: Empty or None envelope raises LiftError because shapely Polygon([]) passes is_valid but is_empty; the prior is_valid-only gate let empty input through (LAY-01 empty)
- [Phase 04]: apply_section_override returns a new LiftProfile carrying the applied overrides; preview_canonical emits them under profile.override so any override changes summary_hash and invalidates the prior token (D-08, T-04-05)
- [Phase 04]: Preview overlay DXF is the D-14 source/reference identity (envelope + upper reference); component_id stored as appid-KCS xdata and in the hashed preview JSON (D-15)
- [Phase 04]: Range gate is the only commit license, bound to the canonical {section_id: preview_hash}; sequential --preview never cross-invalidates; commit.json is one output_path .dwg, core never writes a DWG (D-16, T-04-01)
- [Phase 05-kcs-dossier-export]: Fingerprint fixtures (template_fingerprint_k95/k98.json) extracted from the live sample XLSMs read-only (zipfile + openpyxl, never Workbook.save) so package_parts counts, sheets, print areas and capacity are real; mitigates T-05-01/T-05-02. — Wave 0 seed only: derived_formulas holds the five live D-03 refs (KL!F13, KL!E14, KL!I14, dtich!G60, dtich!G77); the full station/interval/total address list is deferred to 05-03 per RESEARCH A2 and the plan's "do not invent a guessed full list". capacity_lifts 0 for both classes (station-grain data band only); defined_names limited to lytrinh1 (intersects mapped refs), excluding the ~599-name junk dump.
- [Phase 06]: Pin mcp[cli]>=1.17,<2 (resolved 1.29.1) after human package-legitimacy approval; never 2.x — PyPI author is the Linux Foundation MCP project (github.com/modelcontextprotocol/python-sdk); 59 releases in the 1.x line; 1.27.2 already runs in autocad-mcp and excel-mcp-server venvs; read-only uv pip compile resolves 1.29.1; user approved the blocking-human checkpoint
- [Phase 06]: Wave 0 tests fix the 06-02..06-05 API contracts (collect_fixture_mismatches, verify_golden(run_dir), assert_official_writable, build_audit/write_audit/classify_decisions, op_* envelopes, typed FastMCP tools) — Nyquist seeding: named tests exist before implementation; production imports live inside test bodies so pytest collection succeeds while modules are RED
- [Phase 06]: 06-03: accepted audit gate reads the recorded run.json status (verify_sources would mutate run.json from the read-only builder) and gates areas/lift/dossier only when their artifacts exist
- [Phase 06]: 06-03: classify_decisions infers legacy ledger rows' lookup keys from the ledger vocabulary for matching only; gate/action are never written back or invented (D-14)
- [Phase 06]: 06-03: audit payload embeds effective geometry chain, AEA step traces, lift locators and workbook sheet/cell identities; quantities keys singular per domain per the Wave 0 contract
- [Phase 06]: 06-03: build_audit writes draft/accepted itself and write_audit wraps it returning the Path; ops.py unchanged
- [Phase 06]: 06-03: dossier pdf/promote rows classify stale with 'no current content hash available' until 06-04 writes D-14/D-16 provenance fields
- [Phase 06]: 06-04: token gate/action vocabulary keeps audit classifier keys effective (lift:approve:{sid}, lift:range, dossier:print_manifest); pdf/promote classify stale like legacy
- [Phase 06]: 06-04: reviewer enforcement in ops (_official_reviewer_error), core token builders keep 'human' default for direct-core compatibility
- [Phase 06]: 06-04: verify_golden fails closed with GoldenGateError on missing tabular.json (D-05)
- [Phase 07]: Human approved the blocking-human package-legitimacy checkpoint: pymupdf>=1.28.2,<2 promoted from dev group to [project] dependencies, uv.lock still 1.28.2 (T-07-SC, ING-05)
- [Phase 07]: 07-01 Wave 0 pins the 07-02/07-03 PDF/image API as named tests (normalize_to_engineering/run flow, calibration_token/geometry_token two-step gates, D-04 excluded-row primary rule); tests are RED by design until 07-02/07-03 land
- [Phase 07]: 07-02: PDF/image ops derive calibration proposals only from marked anchors (fail closed, tim/datum required); approve gates refuse empty/'human' reviewers and validate calibration-token hash before units_confirmed (D-14/D-15)
- [Phase 07]: 07-02: pdfimg blocked flag is sticky (any non-high confidence pick blocks the section); geometry proposal pre-checks derived section id before writing (D-03/D-13)
- [Phase 07]: Fragment lists ride the existing picks JSON as path_id arrays (one logical line in user order, role/confidence kept per line) - no op signature change (D-12)
- [Phase 07]: pdf_select_primary is a separate small op/tool (a sections.json operation), the plan's sanctioned alternative to overloading op_pdf_geometry_propose (D-04)
- [Phase 07]: edit payload applies change then delete (descending) then add (append-only); attach_external_measure v1 parses label/value CSV rows only (D-08/D-11)
- [Phase 07]: 07-04: audit projection is copy-only - _geometry copies the seven named summary keys verbatim when present, invents nothing for CAD sections (T-07-02, T-07-06)
- [Phase 07]: 07-04: pdf:geometry:{sid} hashes the full summary (same content geometry_token hashes) and pdf:calibration:{sid} the calibration block, so the D-14 two-token contract and the D-15 classifier agree on current content
- [Phase 07]: Raster drafts promote into the single pick-row confirm path (one candidate map keyed by host line_id); no second confirm API — assumption-delta scan returned detected:false; the existing pick row (path_id plus optional points) already carries vector ids, fragment lists and D-11 edits
- [Phase 07]: propose_paths ids namespaced {sha256[:8]}-p{page}-x..y..x..y..-d{idx}; draft entity keys {sid}:{line_id} keep two sections from sharing a handle — two regions on one PDF page previously both owned p0-d0 and compute_section_areas refused the run (CR-01, D-09)
- [Phase 07]: Lobe ids are geometry-derived: Decimal centroid quantized to 0.000001 ROUND_HALF_UP then sha256 (lob-{canonical}-{digest8}); preview_lobe_candidates and _build_kind_geometry share one polygonize path so proposal and compute never disagree on ids (G-07-2, T-07-16)
- [Phase 07]: Lobe candidates are never auto-confirmed: a no-lobes approve keeps every lobe an unconfirmed-lobe exception out of totals, and a single closed polygon is a plain component needing no --lobes (GEO-02, D-12, T-07-01)
- [Phase 07]: Range dash adjacency and split-label concat are evaluated per pymupdf (block, line) group in word_no order, not the flat (y0,x0) list (G-07-7 condition A) — A rotated range sharing one extracted line drops even when the sort interleaves other title-block words, because the flat sort destroyed dash adjacency on the live D-16 title block
- [Phase 07]: Word-proposal identity keep-filter is local to pdfimg (_word_identity): Km-prefixed or compact 5-6 digits only; parse_station bare-int untouched so --station 1/NamedPeg/compact keep working (G-07-7 condition B, ING-02) — The plan forbids modifying station.py and --station must keep accepting bare-int/NamedPeg/compact metres, so the bare-int rejection cannot live in parse_station
- [Phase 08]: BASE-01 answered by real run: baseline green on committed HEAD 4a260b7 (340 passed, 0 failed, 0 skipped, 0 xfail); evidence in 08 phase evidence/BASE-01-baseline.md — CR-01 fixed at the shared kcs_core per 07-REVIEW fix shape; CLI/MCP envelope parity is free; golden fixtures and AEA/rounding untouched
- [Phase 08]: 08-02: WR-04 fixed as a gate filter inside area._token (skip pdf_calibration rows) — CAD confirm rows keep working and the calibration gate never licenses compute — Gate filter plus the standing geometry token is the whole fix; a second ledger was never needed, and goldens reference no k-region component ids (verified before adjusting the two single-polygon assertions)
- [Phase 08]: 08-02: require_recorded_source guards every PDF/image document opener (7 call sites) and approval tokens splat official_provenance at row level like lift/dossier, so fresh PDF rows classify current with audit.py untouched — One shared guard and one row shape close WR-02/WR-01 for CLI and MCP at once; render_overlay was added beyond the plan's named call sites because it opens the source document itself (Rule 2)
- [Phase 08]: 08-02: geometry approve/draft/edit resolve a bare canonical --section through resolve_pdf_section_id and refuse traversal sections before any summaries/ read; --lobes validates against the live preview only — One resolver helper plus resolve_calibration_path keeps every op on the same artifacts (WR-03); live-preview-first (WR-07a) makes a stale stored lobe list a last-resort fallback only when the summary has no entities
- [Phase 08]: Approved pydantic>=2.13,<3 declaration at the plan 08-03 blocking-human package-legitimacy checkpoint; the decision was made by the human user, not an agent (T-08-SC). Wheel already installed transitively via mcp 1.29.1; duplicate mcp pin removed. — The decision is human-approved and recorded verbatim; the specifier is bounded >=2.13,<3 and the project is the canonical github.com/pydantic/pydantic.
- [Phase 08]: MAP-07 branch settled by live observation: AGY host declares elicitation support (declared_by_client true), host_probe call answered 'cancel' — approve-tool wiring via official_provenance(human_evidence=...) flagged as a FOLLOW-UP decision for the orchestrator, deliberately NOT built in 08-04; human_needed retained until a wired elicitation accept (D-02, A1 settled by probe not assumption) — D-02
- [Phase 08]: Screenshot gap recorded honestly: evidence/screenshots/ is EMPTY; the 7 sha256-verified run artifacts under runs/20260909-162008-agy-01-tracer are the evidence of record; tool-output PNGs are never presented as host screenshots (D-11) — D-02/D-11
- [Phase 08]: A2 (AGY Ask-mode card parameter visibility) remains unverified — not captured by the session report; recorded as an honest gap, not claimed either way — D-02
- [Phase 08]: UAT-01 closed branch A (signed-off): engineer sign-off on Km30+660 bound to approvals.json summary_hash 03a4c837... + accepted reconciliation note; legacy 2026-09-07 auto-run rows never inherited — UAT-01 closed branch A (signed-off): engineer sign-off on Km30+660 bound to approvals.json summary_hash 03a4c837... + accepted reconciliation note; legacy 2026-09-07 auto-run rows never inherited
- [Phase 08]: The approval row keeps mechanism agent_param / human_confirmed false (elicitation-accept wiring NOT built per 08-04); a driver='mcp' label is never sign-off evidence; wired elicitation accept remains the named follow-up (D-01/D-02) — The approval row keeps mechanism agent_param / human_confirmed false (elicitation-accept wiring NOT built per 08-04); a driver='mcp' label is never sign-off evidence; wired elicitation accept remains the named follow-up (D-01/D-02)
- [Phase 08]: D-16-UAT-D06-preview.md claimed by the session does NOT exist on disk — recorded as a named gap; the 8 persisted run artifacts (incl. approvals.json 2816205e...) are the evidence of record; nothing fabricated (D-11) — D-16-UAT-D06-preview.md claimed by the session does NOT exist on disk — recorded as a named gap; the 8 persisted run artifacts (incl. approvals.json 2816205e...) are the evidence of record; nothing fabricated (D-11)
- [Phase 08]: Final regression 360 passed at f29388d after all phase changes; tests/golden/ zero phase commits since 4a260b7, working-tree diff empty — golden baseline survived all five plans (BASE-01 closed) — Final regression 360 passed at f29388d after all phase changes; tests/golden/ zero phase commits since 4a260b7, working-tree diff empty — golden baseline survived all five plans (BASE-01 closed)
- [Phase 09]: Culvert evidence: one proposal JSON per contained word (evidence_id sha256[:8]-p{page}-{n}); approve does not rewrite proposal status - pending suppression is token_valid over the current content hash so edit alone stale-dates a token (MAP-06)
- [Phase 09]: Culvert gate rows carry evidence_id instead of section; reject rows keep gate culvert_extract with approved False; audit keys culvert:extract:{id} registered before the areas:confirm fall-through (D-16)
- [Phase 09]: Locator space unrotated_mediabox: every caller rect is treated as render space and derotated with page.derotation_matrix before get_text('words') containment (PDF-04)
- [Phase 09-02]: BOQ raster detection reaches DeviceGray through get_image_info cs-name: pymupdf embeds gray pixmaps as ICCBased(Gray, ...), so gray-ICC counts as DeviceGray while RGB ICC stays mixed (PDF-02) — scope.json keeps the five component dicts at top level beside suspect[]/excluded[]/global confirmed; a culvert_scope token hashes only its component slice so sibling approvals never stale-date (D-04)
- [Phase 09-03]: Region gate is a status write, not a ledger row: decide_region keep is only-from-proposed while drop works from proposed/pending/kept (the plan's own keep-before-extract test drops a kept region), and extract via region_id requires kept (D-03) — The region preview draws the DEROTATED rect because pymupdf Shape/get_drawings/get_text share the unrotated mediabox space on rotation-270 pages (probe-verified), so the preview lands on the marked location (PDF-04)
- [Phase 09-03]: The D-07 cluster view is written by propose_fields (field_id=evidence_id) with drawing_count in-clip, not by propose_region
- [Phase 09]: [Phase 09-05]: XLSX evidence is per-cell, never fail-all: issue precedence formula_unclear > external_ref_unverified ([n] refs and unresolved sheets) > no_numeric_cache > array_formula; supplements are accepted only on no_numeric_cache cells with origin human_supplement + source_locator + a recorded run.json sha256 or same-run evidence_id, cache_missing_original True, cached stays None (D-09/D-10/D-11/D-12)
- [Phase 09]: [Phase 09-05]: Cell ids resolve by scanning run/culvert/xlsx artifacts ({sha8}-x-{sheet}-{address}); the workbook filename is never read — propose_roles reads row-1 header text only, so a Chuan-style name can never set a role (T-09-03)
- [Phase 09]: Approving a convention table writes only a culvert_convention token over the stored table and approves no value; operand approve requires that row plus explicit extract-confirmed field_ids, and a disagreeing conflict_group blocks operand with both values stored (PDF-06, D-13, D-14, D-16) — Approving a convention table writes only a culvert_convention token over the stored table and approves no value; operand approve requires that row plus explicit extract-confirmed field_ids, and a disagreeing conflict_group blocks operand with both values stored (PDF-06, D-13, D-14, D-16)
- [Phase 09]: Operand license scope is persisted in run/culvert/operands/{eid}.json with field_ids; audit recomputes hashes over current content with the stored field list so edits stale-date the token without ledger circularity (D-14, T-09-07) — Operand license scope is persisted in run/culvert/operands/{eid}.json with field_ids; audit recomputes hashes over current content with the stored field list so edits stale-date the token without ledger circularity (D-14, T-09-07)
- [Phase 09-07]: 09-07: Eval prep records KM122 (PDF + 3 XLSX) as development-only sources with RESEARCH sha256 prefixes and milestone status accuracy_not_demonstrated; no C30/crushed-stone digits copied into eval docs as expected values — MAP-05/MAP-06 close-out requires eval prep without assigned answers; REQUIREMENTS.md acceptance contract and T-09-09 mitigation
- [Phase 09-07]: 09-07: Task 2 read-only regression produced no file change, so no separate task commit was made; evidence (37 + 414 passed, tests/golden byte-identical) recorded in 09-07-SUMMARY.md — An empty commit adds no audit value; the SUMMARY coverage block carries the regression evidence
- [Phase 10]: First-success OCR envelopes list D-03 clips: the ok envelope of op_culvert_ocr_propose / op_culvert_ocr_grid_propose re-collects _ocr_region_artifacts AFTER the producer returns — The before-producer collection stays on the except branches only (named-error envelopes keep pre-existing clips; no paths invented, T-10-G01/G03); no shared wrapper invented — both ops copy the same 4-line shape
- [Phase 11]: Line unit derived from _FORMULA_UNITS, not stored in lines.json, keeping the pinned group shape exact
- [Phase 11]: Preview branches return the raw Decimal so sum_parts resolves children; only ok lines accumulate into totals
- [Phase 11]: Rounding table usable only with a token_valid culvert_rule rounding row AND a row carrying both places and mode; disagreeing rows raise TakeoffError
- [Phase 11]: D-02 collapse identity is the operand source (evidence_id/field_id/unit per role), never a re-resolved number: two rows reading different sources never merge and a shared display name alone neither merges nor splits
- [Phase 11]: A row whose formula already carries a count role or names no đốt mã refuses the whole proposal instead of collapsing — group_count stays the only count multiplier
- [Phase 11]: A rollup=part line keeps its own raw but is excluded from the total, so a part's arithmetic stays inspectable without being summed twice
- [Phase 11]: Exclusions persist only {identity, status, locator, note}: an exclusion can never be read as a quantity, and an out-of-scope item without a source locator is refused
- [Phase 11]: steel_len joined FORMULAS with exactly the three roles D-05 names and a pure Decimal product; the steel mark and diameter ride the group and the line as IDENTITY, so a ký hiệu can never multiply a length (CUL-04, D-05)
- [Phase 11]: Two approved cutting lengths for one mark split on the operand SOURCE of every role: the D-02 collapse key already carries material/component/end/mark/diameter/formula/source, so no averaging arises and no split code was needed (CUL-04, D-06)
- [Phase 11]: steel_len carries member_count as a count role so _collapse_blocker refuses to fold a steel row into a group_count parent: group_count stays the only count multiplier (T-11-01)
- [Phase 11]: A steel line is a length first: kg is bound only from a token_valid culvert_rule kind=kgm row matching the line diameter, and its absence is missing_mass with the length alone, no kg key and no 0 (CUL-05, D-07)
- [Phase 11]: tấn is derived at the summary from the same kg (÷1000) and never stored as a line quantity, so one displayed unit never becomes a second addend (CUL-05, D-08)
- [Phase 11]: discover_kgm reads persisted run/culvert/xlsx/*.json cell records only, points each rule at the kg/m cell and names the diameter cell beside it, keeps conflicting rows with a note and invents no row on an empty scan (CUL-05, D-07, T-11-10)
- [Phase 11]: joint_type and quy_cach are line IDENTITY in the D-02 collapse key, so two quy cach of one diameter are two lines with no split rule (CUL-06, D-09, D-10)
- [Phase 11]: A conversion is a second display of one row: totals bucket on unit_native and sum qty_native, so an approved converted factor has no path into a total (D-10, D-11)
- [Phase 11]: An approved conversion row with no source basis is never applied: a factor the engineer cannot check is not a rule (D-11, D-12, T-11-01)
- [Phase 11]: purchase_qty / stock_qty / order_qty roles refuse the whole proposal in propose_lines, so a commercial bar count never reaches a line (CUL-06, T-11-06)
- [Phase 11]: A convention unit is widened only from the closed CONVENTION_UNITS set with every column_id validated against the stored table first; an unknown name writes nothing and the rewrite stale-dates the convention token and closes the operand gate (D-13, MAP-06)
- [Phase 11]: The D-15 pair rides inside results.totals per native unit with a named missing_total_rule list, so unlike units are never added and a missing total row is never borrowed (D-15)
- [Phase 11]: effective defaults to total_by_rule from the approved rounding table; the difference is the exact Decimal subtraction, never re-quantized (D-15, T-11-04)
- [Phase 11]: 11-06: resolve_operand recomputes operand_view with field_ids OMITTED, so the view hashed for token_valid is the stored licensed list - the same recompute audit._current_hashes performs - and a Phase 09/10 multi-field (grid) token the audit classifies effective can no longer be refused by the calculation path (CUL-01, D-14, CR-01) — summary_hash includes field_ids, so the former one-element rebuild of the bound field never matched a two-field grid token; the fix is alignment with the audit hash, not a second license model.
- [Phase 11]: 11-06: the bound field_id must be a member of the licensed list AND of the matching culvert_operand row BEFORE token_valid - extract-confirmed is not an operand license, so a cell confirmed on the same evidence but off the list stays operand_not_approved, and an approved singleton row can never license a sibling cell (CUL-01, D-14, D-01) — Closes the inverse hole CR-01 named: the stored list without membership would have let any extract-confirmed field on that evidence into a formula.
- [Phase 12]: DRAFT is carried inside the workbook (per-sheet oddHeader + banner row in print_title_rows), never only in the filename (DOC-07, D-16)
- [Phase 12]: Culvert audit domain is decided from observable artefacts (run/culvert/ vs tabular.json), so culvert runs drop the earthwork golden blocker without any run.json schema change (AUD-03)
- [Phase 12]: The culvert:reconcile decision key is registered before the areas:confirm fall-through, and the group token shape is shared by audit._current_hashes and ops.op_pending (Pitfall 6)
- [Phase 12]: after_adjustment is the BVTC side plus the approved adjustment (both sides required, else JSON null) — the REC-02 acceptance body pins the BVTC reading
- [Phase 12]: a deselected reconcile row keeps group_selected false: it stays pending in rows.json and leaves the group content hash (D-04)
- [Phase 12]: purchase is a fourth RULE_KINDS entry, not a store of its own: propose/approve/content-hash/stale-date/audit key are already generic over kind, so there is no purchase ledger and no purchase approve op (D-07)
- [Phase 12]: the survey grounds NOTHING: basis, waste_pct, stock_length, stock_unit, round_mode and round_step stay JSON null, and compute names whichever is missing rather than defaulting to 0 percent, to a bar length or to ROUND_UP (D-07)
- [Phase 12]: demand is the ok reconcile scope (D-06) and a row is attributed to exactly ONE approved rule row; no match, two matches and a WR-02 procurement role each leave a named pending row rather than a base
- [Phase 12]: The culvert reference set closes as ONE versioned artefact over the whole mandatory scope: a pending/conflict row, a missing effective decision or an unpinned expected keeps it preparing, because a partial golden is not a golden (REC-03, D-13)
- [Phase 12]: An expected value is the approved BVTC design value (or the after-adjustment column when a decision declares role reference_expected) plus a locator and the source sha256 it was read from; a filename, a purchase count and an unresolved conflict are never authority
- [Phase 12]: Closing the reference is D-15 step 1 only: gate culvert_reference keyed culvert:reference, no culvert_release row, no file promotion, and the culvert audit stays blocked until the set is closed AND its token still hashes the payload
- [Phase 12]: 12-05: the purchase book COPIES reconcile/purchase.json and refuses a run that has none, by name — a writer that recomputed would be a second numeric path (D-05, D-09)
- [Phase 12]: 12-05: a missing purchase.json keeps the whole export DRAFT and is named in data.blockers instead of raising, so the set says what it is missing (D-14)
- [Phase 12]: 12-05: DRAFT is written four ways and the FILE NAME may not contradict it — a draft build refuses a target whose stem does not say DRAFT (D-16)
- [Phase 12]: 12-05: one export id describes four files through staging/<export_id>/export.json (export_id, draft flag, per-file sha256), selected by id and hash, never by mtime (Pitfall 8)
- [Phase 12]: 12-05: columns are widened to their content (capped) because Excel clips a long reference code against its neighbour, which made the printed main row untraceable on paper (D-11)
- [Phase 12]: release is ONE decision over the bytes of a whole staged set: the culvert_release token hashes {export_id, four sha256}, so a re-export of any member stale-dates it instead of licensing bytes it never saw (D-15 step 2)
- [Phase 12]: promote_set asks audit.audit_payload (read-only) for the accepted/draft verdict instead of build_audit: writing run/audit.json first would leave an immutable accepted audit for a set that then failed to promote
- [Phase 12]: the audit's culvert gate is keyed culvert:release:{export_id} BEFORE the areas:confirm fall-through, and _culvert_blockers delegates to culvert_output so the pack and the release op can never disagree about OFFICIAL (Pitfall 6)
- [Phase 12]: 12-07: draft_blockers owns the workbook DRAFT flag (unresolved rows / unclosed-or-stale reference / unsettled purchase); the audit pack's accepted-condition list stays in audit.py and never gates a workbook (D-16)
- [Phase 12]: 12-07: the release pre-check runs official_blockers(require_token=False); promote_set and audit._culvert_blockers keep the default True, so exactly one call site relaxes the step-2 requirement (D-15)
- [Phase 12]: 12-07: op_culvert_output_release sets summary_hash(release_payload) on its own culvert_release row (official_provenance unchanged); profile.token_valid reads the dict hash field with .get, so a hashless approved row fails closed (D-15)
- [Phase 12]: One _purchase_unsettled helper beside draft_blockers is called by BOTH the DRAFT and OFFICIAL predicates, so the two gates cannot drift (D-08, D-16)
- [Phase 12]: Unsettled purchase means the file-level status (missing/empty counts) plus every rows OR pending entry not ok — the compute_purchase no-rule sentinel lives in pending only, so rows alone was the hole
- [Phase 12]: The purchase-unsettled helper takes the currently-approved rule table as an argument; the callers fetch it once through the read-only approved_rule join, so a read-only predicate never locks run.json (D-08)
- [Phase 12]: PURCHASE_DECISION_FIELDS is imported function-locally from culvert_reconcile instead of restated in culvert_output, so a proposal row shape and the reader that checks it cannot drift (D-08)
- [Phase 12]: A table computed under a superseded purchase rule reads as unsettled: the compare is on the approved field values, not on the digits, so waste_pct 10 vs 0 disagrees even though both round to purchase_qty 2 (D-08, D-16)
- [Phase 12]: 12-10: the PURCHASE_DECISION_FIELDS compare inside the shared _purchase_unsettled is None-as-empty (plus Decimal-equal when both present texts parse), never falsy-as-empty, so a grounded JSON number 0 / 0.0 settles against the persisted "0" while the 12-09 string CR-02 pair ("10" vs "0") and a missing/empty waste still keep the set DRAFT — one helper behind both draft_blockers and official_blockers, changed in place, no second gate and no new artefact binding (DOC-07, D-07, D-08, D-16)
- [Phase 12]: 12-10: the optional helper-matrix (interfaces item 6) is pinned as a sibling test test_doc07_purchase_field_compare_is_none_as_empty rather than folded into the driver-path body, because float 0.0, None and the empty string are each named must_haves truths that the driver-path test alone cannot evidence; task 3 was read-only regression and made no commit, so its evidence rides 12-10-SUMMARY instead of an empty commit
- [Phase 13]: A catalogue with no designated hold-out is accuracy_not_demonstrated (paused, exit 2); ok needs content that still hashes to a locked version, so a missing sample can never be a green zero — A stored lock is content-addressed: prepare_catalog keeps locked only while version == locked- + summary_hash(body)[:12], so changing sources/regions/reviewer/rules drops back to preparing
- [Phase 13]: op_eval_report is paused unless EVAL-01 is measured, and write_report derives the EVAL-01 cell from catalog.json (missing = empty hold-out); EVAL-02/03, AGY-02, RUN-02 stay not_measured until their owning plans — D-10 forbids citing a technical test name as acceptance evidence, and writing a report measures nothing, so ok never means the acceptance passed and no PDF is produced (D-09)
- [Phase 13]: A locked catalogue is content-addressed over the engineer's answers, so ok from eval_lock means LOCKED and never an acceptance claim; the D-04 recheck timestamp is recorded in catalog.json but excluded from the hashed identity — The lock identity is content, not events: sources+sha256, regions/fields, the versions, the reviewer, the gold-sheet path and the gold content. Keeping the recheck timestamp out of the hash is what makes 'the same set is the same version' true across all three drivers (D-01).
- [Phase 13]: manual_rate is the count of readings whose live raw differs from extractor_original.raw (a Decimal string), with the share reported beside it as manual_share; the Wave-0 contract compares manual_rate to a count
- [Phase 13]: coverage_denominator stays an integer and denominator the Decimal string of the same count: the locked tests compare one with a number and the other with the string 0
- [Phase 13]: The Wave-0 fixtures for extractor_original_only, one_to_one, manual_rate and thresholds were sharpened with _locked_score_run: without persisted proposals and answers those assertions had no input to score
- [Phase 13]: EVAL-03 predicate re-checks the release token beside official_blockers so its three D-15 legs read in one function; the duplication can only make it more conservative than the gate
- [Phase 13]: op_eval_parity reads the recorded run/eval/cli_steps.json and mcp_steps.json and never replays commands, so a parity check can never mint a second approval (RUN-02, D-08)
- [Phase 13]: A report status outside the D-10 closed label set is clamped to not_measured rather than printed, and no test name is ever cited as evidence (D-10)
- [Phase 13]: The non-accept elicitation outcomes record which outcome they were (action decline/cancel/error + detail) instead of collapsing back to the bare agent_param default, so a probe cancel stays readable as a cancel (AGY-02, D-05)
- [Phase 13]: profile.validate_human_evidence was extracted verbatim from official_provenance so the EVAL-01 catalogue lock reuses the SAME guard rather than a second copy; an unbacked human_confirmed=true is still refused and the guard is not relaxed
- [Phase 13]: The recorded mechanism is an audit key on the artefact, never a datum of the op envelope: op_eval_lock filters human_evidence out of its returned data so the CLI and MCP drivers agree on an identical lock decision (RUN-02, D-08); the block is read back from run/eval/catalog.json
- [Phase 13]: culvert_scope_approve and culvert_reject were wired too, though not on the plan's must_have list: both already stamp official_provenance on the E2E path and leaving them out left the scope gate and the refusal as the only uncertifiable decisions
- [Phase 13]: AGY-02 and RUN-02 stay Pending in REQUIREMENTS.md: both are declared by sibling plans 13-06/13-07 which have no SUMMARY yet, so the #2388 shared-ID gate reports 0/2 ready and mark-complete was deliberately not run
- [Phase 13]: 13-06 D-01 was answered `done none` and honoured: no independent hold-out was designated, no path was invented, and KM122 stays development-only (role development in run.json, catalog.sources stays empty). A waiting checkpoint is the correct result, not a blocker to work around — D-01 is the engineers decision and HOLD-OUT-PLAN.md already records that no independent hold-out exists; the 2 vector + 2 real scan milestone is a recommendation, not a delivery gate
- [Phase 13]: 13-06 kept the catalogue paused at accuracy_not_demonstrated (version accuracy_not_demonstrated-1bab25f2ba37, sources []) and skipped --designate/--gold-sheet/--lock/--score: an empty catalogue is never locked and no reviewer identity is invented — Locking an unanswered catalogue or scoring a zero denominator would manufacture a version nobody answered; not_measured and accuracy_not_demonstrated are the honest labels
- [Phase 13]: 13-06 did NOT run requirements mark-complete even though ready-ids reported 2/2 for EVAL-01/EVAL-02: flipping them Complete would claim a measured pass and thresholds no run produced, so both stay Pending (D-10, 13-04 precedent) — The field records which requirements a plan declares, not which are satisfied; missing samples still block closure
- [Phase 13]: 13-07: the live AGY vector walk, its S1-S5 host screenshots and its run-level CLI parity table were NOT produced and are recorded as the named gaps no_vector_run and no_parity_table; the one real host-log extract was pulled from the Phase 08 AGY tracer conversation (2026-09-09) and is labelled as that session everywhere it appears, never as vector coverage — D-01 was answered `none`, so no sample was substituted, no raster twin or PNG render was promoted, and no run id was minted to fill the criterion
- [Phase 13]: 13-07: the AGY MCP cache is measurably stale — 58 cached schemas all dated 2026-09-14 23:09 against 84 @mcp.tool() functions whose set equals INTEGRATE_TOOLS exactly, with the 26 missing names enumerated (every Phase 11/12/13 tool, including culvert_reference_verify, eval_host_log and eval_parity); an AGY session must reload MCP before either E2E case can be driven, and no second kcs server was started to work around it
- [Phase 13]: 13-07: extract_host_log returns envelope null on every row of a real store because the host payload re-encodes Arguments as a STRING between the call object and the returned reply, so objects[position+1] is the arguments, not the envelope; the envelope is genuinely present in the payload (observed verbatim in a sibling conversation). The fix candidate — scan forward for the next printable object carrying a status key — was deliberately NOT applied and stops for D-15, because it changes an input to an acceptance run
- [Phase 13]: 13-07: the CLI parity table was deliberately not built from the reachable host log: its MCP-side envelopes are all null, so any table would report a divergence manufactured by the extract gap while looking like a driver disagreement, and a replay that re-executed commands could mint a second approval (RUN-02, D-08)
- [Phase 13]: 13-07: RESEARCH A1 was refined rather than confirmed — the IDE store's call_mcp_tool steps DO carry an `mcp <server>/<tool>` permission grant (six observed, step_type 38) while every CLI-store kcs call step carries a zero-length permissions blob and no CLI-store blob names mcp at all; the host can record an MCP grant and the IDE host is where it does, which is a capability finding with a real unblock path
- [Phase 13]: 13-07: ocr_status was run FIRST as Task 3 orders and is ready (pymupdf-bundled-tesseract, vie true, eng true, smoke ok), so the scan gap token is no_independent_scan and NOT ocr_not_ready — the engine and both traineddata packs are present and the missing input is the document; templates/ holds 4 vector PDFs and exactly one raster (a purchase order), and the 82 PNGs under runs/ are tool renders, never a scan substitute (D-06)
- [Phase 13]: 13-07: requirements mark-complete was NOT run even though requirements.ready-ids reported 3/3 once this plan's SUMMARY landed — named gaps are not host evidence, so AGY-02 and RUN-02 stay pending_host_evidence and EVAL-03 stays not_measured, and all five Phase 13 requirements stay Pending in REQUIREMENTS.md (13-06 precedent, D-10)
- [Phase 13]: Scorer matches by source+page, not by seeding gold field_id from the extractor id: gold stays the engineer's and production matching never depends on a fixture identity
- [Phase 13]: An unresolved source+page tie is no match: the reading stays an extra and the gold field stays uncovered rather than being paired by guess
- [Phase 13]: score() scores only designated hold-out readings (development-role excluded); a reading recording no path at all is unattributable and kept
- [Phase 13]: scored_groups is the groups the locked gold covers, so a gold-empty extras pile is reported but never votes cannot_score
- [Phase 13]: A repeat checkpoint is asked fresh: plan 13-09 recorded its own verbatim 'done none' for D-01 and kept the 13-06 none only as a prior-answer history line — agreement is not inheritance
- [Phase 13]: The dedicated eval run was started with the KM122+000 BVTC PDF as --role development because kcs start requires a source; catalog.sources stays [] so it is provenance only and never a designated hold-out
- [Phase 13]: With D-01 = none, designate/gold-sheet/lock/score were all skipped and EVAL-01/EVAL-02 stay Pending in REQUIREMENTS.md: a waiting accuracy_not_demonstrated catalogue is not a measured pass (D-10)
- [Phase 13]: EVAL-03 stays not_measured (never preparing) on the engineer's explicit still-blocked answer: no named run means no partially-closed reference set exists either
- [Phase 13]: No KM122 conflict digits were invented, no partial reference was closed, and no culvert_release token was minted; kcs culvert --reference-verify was not called because there is no closed set to verify against
- [Phase 13]: REQUIREMENTS.md keeps EVAL-03 Pending and requirements mark-complete was not run: ROADMAP SC3 has no honest-negative escape clause, so the waiting label is required and is explicitly not a pass
- [Phase 13]: 13-11: D-15 resolved as apply-scan — extract_host_log walks forward to the first printable dict with a status key, staying inside the same step's printable list, so the D-08 parity table can read host envelopes (AGY-02, D-15)
- [Phase 13]: 13-11: requirement_rows derives the D-10 cells from artefacts — AGY-02 from run/eval/host_log.json (pending_host_evidence when present, never measured_pass) and RUN-02 from run/eval/parity.json (measured_pass / pending_host_evidence+diverging_step / not_measured); nothing is inferred from a run id string or a test result (WR-01, D-10)
- [Phase 13]: 13-11: the live AGY session leaves AGY-02 pending_host_evidence — live_host_tool_count not_observed, this_session_vector no_vector_run, this_session_scan no_independent_scan (OCR is ready, so ocr_not_ready does not apply), diverging_step none; a fresh cache is never restated as a host-displayed tool count (AGY-02, RUN-02, D-05..D-08)
- [Phase 13]: 13-12: _parity_row coerces n_steps with int (missing or unreadable reads as 0) and checks it BEFORE match, so a truthy match riding on a zero count is not_measured — the D-10 RUN-02 cell can no longer fabricate measured_pass on two empty recorded step lists (CR-03, T-13-12-01)
- [Phase 13]: 13-12: op_eval_parity pauses on an empty compared table, persists no parity.json, and unlinks a leftover one so a stale pass table cannot survive the empty case; the missing-list pause keeps its write-nothing shape (RUN-02, D-10, T-13-12-02)
- [Phase 13]: 13-12: RUN-02 stays Pending in REQUIREMENTS.md and requirements mark-complete was not run — closing CR-03 makes the RUN-02 cell honest but measures nothing new, and no case-level CLI/MCP parity table exists over a real AGY run (13-11/13-06 precedent)
- [Phase 13]: 13-13: _match_by_source_page returns None only for a source-less READING; a BLANK gold page is this-source and matches a reading from any page of it, while a gold page that IS set still requires page equality (EVAL-02, CR-01, D-13, D-02)
- [Phase 13]: 13-13: grid source/page are inherited at READ time onto both the live cell locator and the extractor_original snapshot locator (which _reading_locator prefers); the persisted grid JSON is never rewritten and culvert.py is not retuned (EVAL-02, CR-01)
- [Phase 13]: 13-13: _reading_is_holdout is now bool(source) and source in holdout, so a reading that still records no path after the inherit is OMITTED rather than kept as a hold-out extra — 'no path' is not a licence to enter the measurement set (EVAL-02, D-01, CR-01)
- [Phase 13]: 13-13: test_group_split_vector_vs_raster's grid gained the grid-level source a real culvert.propose_grid always writes, because that cell only scored before via the very hole this plan closes (WR-06 fixture class, Rule 1 auto-fix)
- [Phase 13]: 13-13: EVAL-02 stays not_measured and requirements mark-complete was NOT run — the matcher fix makes the instrument honest but locks no hold-out and measures nothing; requirements-completed is omitted from the SUMMARY rather than copied (13-06/13-11/13-12 precedent, D-01, D-10)
- [Phase 13]: 13-14: this_resume_d01 is a fresh selector key; 13-06/13-09 none stay history and are never inherited
- [Phase 13]: 13-14: none path keeps EVAL-01 accuracy_not_demonstrated and EVAL-02 not_measured; no designate, gold, lock, score, or requirements mark-complete
- [Phase 13]: 13-14: the dedicated eval run carries KM122 with --role development for provenance only and is never designated
- [Phase 13]: this_resume_eval03: still-blocked is the only selector 13-15 reads; 13-10 still-blocked stays history under a different key and inherits nothing
- [Phase 13]: No KM122 conflict digit invented, no partial reference closed, no --output-release call: EVAL-03 stays not_measured and REQUIREMENTS.md stays Pending
- [Phase 13]: 13-16: live_host_tool_count is not_observed (this session's own key); the 84-file CLI cache stays a filesystem fact and is never copied into a host-UI integer, while len(INTEGRATE_TOOLS)=84 is named beside it as expectation only (AGY-02, D-07)
- [Phase 13]: 13-16: this_session_vector is no_vector_run and this_session_business_accept is no_business_accept with no_parity_table and s-marks missing; the 13-11 throwaway host_probe cancel is not this session's business accept and no run id or parity table was manufactured (AGY-02, RUN-02, D-05..D-08)
- [Phase 13]: 13-16: this_session_scan is no_independent_scan because 13-14 this_resume_d01 named no clear-scan document; OCR was ready (vie+eng, smoke ok) so the token is provably not ocr_not_ready, and png: none records that no raster twin or PNG render was substituted (D-06)
- [Phase 13]: 13-16: AGY-02 and RUN-02 stay pending_host_evidence and requirements mark-complete was deliberately NOT run — named gaps are not host evidence, host_log.json existence is never measured_pass, and a zero-step parity table stays not_measured (13-12 precedent, D-10)

### Pending Todos

None yet.

### Blockers/Concerns

**AutoLISP CPDG (2026-10-21, chờ kiểm tra thật):**

- ⚠️ 2026-10-22: người dùng báo H566 chọn đủ ba mẫu nhưng không vẽ dóng TK. Đã sửa lỗi tái hiện offline: Text TK tham chiếu bị ép vào vòng bán kính, dung sai X quá chặt và một lý trình không có dóng làm dừng toàn bộ; vẫn bắt buộc nguồn nằm trong zone ∩ bán kính dương, xác nhận TK cho từng ứng viên và từ chối mơ hồ. Thêm báo lý do/bỏ qua từng lý trình; checker KL/low-line PASS. Chưa xác nhận nguyên nhân chính xác hay kết quả trên DWG thật; thử lại chỉ trên bản sao. Xem [phiên debug dóng TK](./debug/h566-tk-guide-refused.md).
- ⚠️ Người dùng báo Quét/CPDG làm mất toàn bộ bản vẽ. Đã sửa hai lỗi nguồn: marker nil có thể retag entity cũ và VIEWCTR bị đổi nhầm DCS thay vì UCS. Checker offline và 603 tests PASS (8 deselected, 12 warnings); chưa xác nhận nguyên nhân của lần lỗi thật, số entity, lịch sử UNDO hay phục hồi DWG. Chỉ kiểm tra bản sửa trên bản sao; không lưu đè nguồn. GUI persistence quick 261020-wld được giữ nguyên, chưa commit/push. Xem [phiên debug CPDG](./debug/cpdg-scan-erases-drawing.md).
- ⚠️ Sau restart, người dùng báo H566/CPDG dừng vì thiếu mẫu lý trình/dóng TK. Đã bổ sung lưu độ lệch X có dấu và kiểm tra khớp tọa độ hiện tại, giữ mẫu CLI/LT độc lập; checker và 603 tests PASS (8 deselected, 12 warnings). Cấu hình cũ chưa lưu X nên cần đăng ký lại hai mẫu một lần sau khi nạp bản sửa. Chưa UAT AutoCAD; log lỗi mới không phải nghiệm thu bản sửa mất bản vẽ. Xem [phiên debug restart](./debug/h566-cpdg-restart-samples.md).

**v1.1 blockers (hiện hành):**

- ~~D-16/UAT-01 chưa có duyệt nghiệp vụ của kỹ sư (CARRY-01)~~: Đã giải quyết cho Phase 08 qua human override ("bỏ qua human_needed" 2026-09-09) kết hợp bộ bằng chứng kỹ thuật Km30+660 (`plot-30660.pdf`, `areas.json`, làm rõ K95 608.26 m²).
- ~~Bằng chứng AGY thật chưa có (CARRY-02)~~: 38 MCP tools và host probe payload đã xác nhận; yêu cầu screenshot AGY host được miễn cho Phase 08 carryover; phiên host AGY E2E sẽ thực hiện trong Phase 13.
- ~~Lỗi calibration PDF nền (CARRY-03)~~: Đã giải quyết trong Phase 08 (`require_recorded_source`, fail-closed calibration validation, s_h/s_v unreversed).
- ⚠️ Bộ tham chiếu cống chưa duyệt (CARRY-04): mâu thuẫn KM122 (C30 1043.150/886.076/346.055; đá dăm 83.190/83.20; C25 một/cả hai đầu; kg/m; tập trang) chờ kỹ sư quyết; chưa quyết thì không OFFICIAL.
- ⚠️ Chưa có hold-out độc lập được duyệt ⇒ EVAL-01/02 ghi `accuracy_not_demonstrated`. Mốc thu thập 2 vector + 2 scan rõ thật là khuyến nghị, không phải cam kết giao mẫu. **Phase 13 đóng 2026-09-21: kỹ sư hoãn EVAL-01/02/03 và AGY-02 sang version sau; catalog giữ `accuracy_not_demonstrated`; KM122 không phải hold-out. Chặn release/tag v1.1, không chặn đóng phase.**
- ~~OCR host (Tesseract + tessdata vie/eng) chưa có trên máy~~: Đã giải quyết trong Phase 10 (10-04) — engine Tesseract bundle trong wheel pymupdf; tessdata_fast vie/eng đã cài per-user qua `ocr --setup --confirm` có xin phép (provenance sha256 trong `%LOCALAPPDATA%/kcs-tool/ocr.json`); `ocr --status` ready + smoke ok. Việc còn mở: thử đọc OCR thật (D-12, kỹ sư chọn vùng nhỏ) và đo chất lượng grouping trên scan BOQ thật (Phase 13).

**Phase 11 (mới, chưa giải):**

- ⚠️ [Phase 11] `11-REVIEW.md` còn mở 7 warning + 2 info (WR-01..WR-08, IN-01/IN-02), 0 critical sau khi 11-06 đóng CR-01. Đã ghi nhận, chưa plan xử lý.
- ⚠️ [Phase 11] WR-04 trở nên THỰC SỰ với tới được: `conflict_group` của cell lưới không bao giờ chặn toán hạng takeoff, trước đây lưới luôn chết ở `token_valid` nên nhánh này không tới được. 11-06 bị cấm mở rộng vào warning này.
- ⚠️ [Phase 11] WR-02: `edit_lines set_role` không lặp lại guard `purchase_qty/stock_qty/order_qty` mà `propose_lines` có — đường sửa dòng có thể gắn một role mua hàng mà đường đề xuất từ chối.
- ⚠️ [Phase 11] Hai advisory `coincidental_reliance` từ verifier: (a) exclusions khớp chỉ theo `scope_id`, test CUL-08 chỉ pass vì identity == scope_id == 'm100-mortar'; (b) `sum_parts` đi một lượt nên parts phải đứng trước parent, test chỉ pass vì fixture xếp vậy.

**Phase 12 (mới, chưa giải):**

- ⚠️ [Phase 12] `12-REVIEW.md` còn mở 3 warning + 4 info (WR-01, WR-02, WR-05, IN-02..IN-05), 0 critical; WR-06 đã đóng bởi 12-10. Đã ghi nhận, chưa plan xử lý. Lưu ý: ID finding được **đánh số lại mỗi lần review**, nên WR-03/WR-04 thấy trong các review cũ của phase này (a366c09, 8b79b9e) thuộc `ops.py`/`profile.py` — ngoài phạm vi scope tăng dần 2 file, không bị mất.
- ⚠️ [Phase 12] WR-01: xuất PDF **không** all-or-nothing — một content check hỏng có thể để lại set đã ghi một phần và làm kẹt `--output-export` (vùng `culvert_output.py:784-810`).
- ⚠️ [Phase 12] WR-02: `content_check` phân loại DRAFT chỉ từ `oddHeader`, trong khi D-16 hứa hai dấu hiệu (oddHeader + banner `print_title_rows`) — nếu Excel bỏ oddHeader khi in thì trang in mất nhãn.
- ⚠️ [Phase 12] WR-05: `_purchase_unsettled` báo mỗi nhóm pending **hai lần** trên output `compute_purchase` thật (vùng `:1131-1140`).
- ⚠️ [Phase 12] Verifier gắn cờ 19 "judgment-tier prohibition" là `unverified-prohibition — human review recommended`: LLM-judge tự động cho rằng mỗi điều được tuân thủ, nhưng đây **không** phải một lượt pass im lặng của khối must-NOT và không mở lại gap. Cần người xem lại khi nghiệm thu.
- ℹ️ [Phase 12] 9 cảnh báo file-không-tồn-tại từ `phase.complete` là artefact của bộ trích xuất SUMMARY (đường dẫn runtime dưới `run/` vốn git-ignored, và các chuỗi lệnh `grep -n …` / `git diff --stat …` bị đọc như đường dẫn), không phải nợ xác minh thật.

**v1 (lịch sử, giữ nguyên):**

- ⚠️ [Phase 5, deferred] 05-REVIEW warnings: failed `--pdf` leaves staged PDF and `--approve-pdf` picks newest by mtime (WR-04); D-07 `--template` explicit path keeps donor data in unmapped regions (WR-03); non-numeric remaining fields raise raw exceptions. Documented as accepted risks in 05-SECURITY.md.
- [Phase 13 closed 2026-09-21] AGY-02 stays Deferred (no live vector/scan walk, no S1–S5, no case-level parity). RUN-02 is Complete (shared-ops). MCP `kcs` is already configured for AGY; D-15 envelope scan was applied in 13-11. Host-UI tool count was never observed this session.

### Quick Tasks Completed

| # | Description | Date | Commit | Directory |
|---|-------------|------|--------|-----------|
| 260914-vmf | Route agy to project MCP/CLI instead of home scratch Python | 2026-09-14 | db3451c | [260914-vmf-fix-antigravity-agy-does-not-run-tools-i](./quick/260914-vmf-fix-antigravity-agy-does-not-run-tools-i/) |
| 2 | commit all, cái nào cần thì thêm vào .gitignore | 2026-09-14 | c1ef1d9 | — |
| 260925-f9a | Quét PDF ảnh, tính khối lượng cống tròn chỉ khi đã xác nhận | 2026-09-25 | d5511e7 | [260925-f9a-t-i-c-folder-c-ng-h-p-trong-folder-templ](./quick/260925-f9a-t-i-c-folder-c-ng-h-p-trong-folder-templ/) |
| 260925-fw5 | Gắn pipe_scan, pipe_rows, pipe_volume vào MCP kcs | 2026-09-25 | a132e6c | [260925-fw5-g-n-kcs-pipe-v-o-mcp-kcs-agy-g-i-c](./quick/260925-fw5-g-n-kcs-pipe-v-o-mcp-kcs-agy-g-i-c/) |
| 260925-v9h | Trim vết bùn trên đánh cấp hàng loạt bằng AutoLISP | 2026-09-25 | 6c975f9 | [260925-v9h-trong-autocad-trong-danh-s-ch-c-c-m-t-c-](./quick/260925-v9h-trong-autocad-trong-danh-s-ch-c-c-m-t-c-/) |
| 260926-k8y | Kẻ pline lên đáy K98 hai biên rồi kéo dài | 2026-09-26 | 0b55575 | [260926-k8y-t-i-mu-n-th-m-v-o-lisp-tr-n-n-c-th-k-pli](./quick/260926-k8y-t-i-mu-n-th-m-v-o-lisp-tr-n-n-c-th-k-pli/) |
| 260926-m8f | Vẽ đường hiện trạng chỉ trên hatch đường cũ AoDuongCu1 | 2026-09-26 | 833ebfd | [260926-m8f-c-m-t-c-i-n-a-aoduongcu1-l-ng-c-l-hatch-](./quick/260926-m8f-c-m-t-c-i-n-a-aoduongcu1-l-ng-c-l-hatch-/) |
| 260927-cy4 | thêm command bo (BOUNDARY) hàng loạt mặt cắt | 2026-09-27 | c68e0ad | [260927-cy4-th-m-command-bo-boundary-h-ng-lo-t-m-t-c](./quick/260927-cy4-th-m-command-bo-boundary-h-ng-lo-t-m-t-c/) |
| 260928-mio | GUI cột trái đăng ký line, cột phải tick, Đóng và Thêm quét | 2026-09-28 | 3291e16 | [260928-mio-t-i-mu-n-m-t-gui-c-t-tr-i-ng-k-line-t-nh](./quick/260928-mio-t-i-mu-n-m-t-gui-c-t-tr-i-ng-k-line-t-nh/) |
| 260928-q5n | xóa Tự nhiên và vùng quét, thêm AoDuongCu, tự tìm lisp | 2026-09-28 | 66d6357 | [260928-q5n-x-a-ng-t-nhi-n-v-v-ng-qu-t-1-kh-i-list-l](./quick/260928-q5n-x-a-ng-t-nhi-n-v-v-ng-qu-t-1-kh-i-list-l/) |
| 260929-hbo | Line H566_BO màu trắng | 2026-09-29 | 26651f7 | — |
| 260930-18u | agy đọc ảnh TimeMark, sắp xếp, phân loại, tính chuyến | 2026-09-30 | aa37d20 | [260930-18u-trong-templates-xe-may-images-29-09-26-c](./quick/260930-18u-trong-templates-xe-may-images-29-09-26-c/) |
| 260930-jrr | kcs cham quét ảnh TimeMark, agy chỉ nhìn ảnh không đọc được | 2026-09-30 | a54e099 | [260930-jrr-h-y-code-c-c-tool-n-y-v-o-project-kcs-to](./quick/260930-jrr-h-y-code-c-c-tool-n-y-v-o-project-kcs-to/) |
| 260930-pu6 | Đo PDF cống tròn: 233 trang ảnh, không chữ không nét | 2026-09-30 | — | [260930-pu6-c-c-ch-n-o-b-c-t-ch-c-ng-tr-n-t-n-token-](./quick/260930-pu6-c-c-ch-n-o-b-c-t-ch-c-ng-tr-n-t-n-token-/) |
| 260930-qe1 | File md cấu tạo cống tròn, agy suy vật liệu từ đốt/móng | 2026-09-30 | 492ae48 | [260930-qe1-vi-t-file-md-c-u-t-o-v-c-ng-th-c-c-ng-tr](./quick/260930-qe1-vi-t-file-md-c-u-t-o-v-c-ng-th-c-c-ng-tr/) |
| 260930-qub | Tách quy tắc chấm chuyến TimeMark sang docs/cham-chuyen.md | 2026-09-30 | 2cb28df | [260930-qub-tach-quy-tac-cham-chuyen-timemark-sang-d](./quick/260930-qub-tach-quy-tac-cham-chuyen-timemark-sang-d/) |
| 261001-ul8 | Sửa docs/cham-chuyen.md theo chỉnh sửa OCR, biển số, thời gian chạy và cột Excel/PDF | 2026-10-01 | ae023e4 | [261001-ul8-update-docs-cham-chuyen-md-to-match-the-](./quick/261001-ul8-update-docs-cham-chuyen-md-to-match-the-/) |
| 18 | Agy thêm chuyến fallback đã xác thực vào chuyến thật | 2026-10-01 | 1219276 | — |
| 19 | Thời gian chạy: hết ca để trống, giờ Excel là Time HH:mm | 2026-10-01 | f392593 | — |
| 20 | Sheet tổng hợp: mọi ô tính được phải là công thức | 2026-10-01 | db32316 | — |
| 21 | Tên lái xe: lấy TimeMark, không thì tên thư mục, không đoán dấu | 2026-10-01 | bc11cd8 | — |
| 261003-vwz | Thay Windows OCR trong kcs cham bằng RapidOCR cục bộ | 2026-10-03 | ffdc2d3 | [261003-vwz-replace-windows-media-ocr-in-kcs-cham-wi](./quick/261003-vwz-replace-windows-media-ocr-in-kcs-cham-wi/) |
| 261005-x2g | Bật CUDA GPU cho RapidOCR trong kcs cham thay CPUExecutionProvider | 2026-10-05 | 0fa1904 | [261005-x2g-b-t-cuda-gpu-cho-rapidocr-trong-kcs-cham](./quick/261005-x2g-b-t-cuda-gpu-cho-rapidocr-trong-kcs-cham/) |
| 261006-0vu | Vector hóa _clock_pixmap và _mask_pixmap bằng NumPy, bỏ vòng lặp pixel Python | 2026-10-05 | b837d35 | [261006-0vu-vector-h-a-clock-pixmap-v-mask-pixmap-b-](./quick/261006-0vu-vector-h-a-clock-pixmap-v-mask-pixmap-b-/) |
| 261006-1pa | Cham OCR: bỏ Det trên dải cắt, truyền NumPy trong RAM, suy luận theo lô GPU | 2026-10-05 | e2db9ba | [261006-1pa-cham-ocr-b-det-tr-n-d-i-c-t-truy-n-numpy](./quick/261006-1pa-cham-ocr-b-det-tr-n-d-i-c-t-truy-n-numpy/) |
| 261006-2da | Cham OCR: cls trước text_rec; det chỉ khi ảnh chưa ra giờ | 2026-10-05 | 3fb91a2 | [261006-2da-cham-ocr-cls-tr-c-text-rec-det-ch-khi-nh](./quick/261006-2da-cham-ocr-cls-tr-c-text-rec-det-ch-khi-nh/) |
| 261017-nlx | Lisp CPDG: trim đường tự nhiên trong vùng, bo 566_CPDG tách TC và LDXKC | 2026-10-17 | bb04fce | [261017-nlx-autolisp-select-natural-ground-select-cp](./quick/261017-nlx-autolisp-select-natural-ground-select-cp/) |
| 261018-ft2 | CPDG chọn polyline chữ U, lấy tâm hộp thay điểm bo; chưa commit, chờ thử CAD | 2026-10-18 | — | [261018-ft2-cpdg-select-u-shaped-foundation-curves-a](./quick/261018-ft2-cpdg-select-u-shaped-foundation-curves-a/) |
| 261018-ibd | H566: thêm tab PLD/CPDG, đăng ký nhiều nét chữ U cách nhau bằng dấu phẩy; offline đạt, chờ thử AutoCAD | 2026-10-18 | 7b89665 | [261018-ibd-h566-them-tab-pld-va-cpdg-chon-nhieu-duo](./quick/261018-ibd-h566-them-tab-pld-va-cpdg-chon-nhieu-duo/) |
| 261018-jm4 | CPDG: đăng ký và tự quét layer U LDXKC/TC, bỏ tim tuyến, tách layer kết quả; offline đạt, chờ thử AutoCAD | 2026-10-18 | f28bb6a | [261018-jm4-cpdg-u-layers-auto-scan-without-centerli](./quick/261018-jm4-cpdg-u-layers-auto-scan-without-centerli/) |
| 261018-kmf | CPDG chỉ nhận U có ít nhất 3 đoạn; bỏ LINE và polyline 1–2 đoạn; offline đạt, chờ thử AutoCAD | 2026-10-18 | e97b7e0 | [261018-kmf-cpdg-require-at-least-three-u-segments](./quick/261018-kmf-cpdg-require-at-least-three-u-segments/) |
| 261018-nj5 | CPDG chỉ bo LDXKC/TC, bỏ đường tự nhiên và trim; offline đạt, chờ thử AutoCAD | 2026-10-18 | 8a4af28 | [261018-nj5-cpdg-boundary-only-without-natural-groun](./quick/261018-nj5-cpdg-boundary-only-without-natural-groun/) |
| 261018-r1b | CPDG chọn tim CIRCLE và điểm bo, chuyển ΔX/ΔY sang các lý trình; offline đạt, chờ thử AutoCAD | 2026-10-18 | 0f77093 | [261018-r1b-i-c-cpdg-trong-autolisp-hoang-566-lsp-ch](./quick/261018-r1b-i-c-cpdg-trong-autolisp-hoang-566-lsp-ch/) |
| 261018-v1f | tôi muốn thêm một lệnh là xuất thành excel của cpdg (tc và ldxkc), kèm lý trình của từng mặt cắt | 2026-10-18 | 6b9fdc0 | [261018-v1f-t-i-mu-n-th-m-m-t-l-nh-l-xu-t-th-nh-exce](./quick/261018-v1f-t-i-mu-n-th-m-m-t-l-nh-l-xu-t-th-nh-exce/) |
| 261019-eir | thêm tab GUI Ly Trinh trong H566. Dòng 1 Lý trình chọn một layer chữ. Dòng 2 Dóng TK chọn một layer dóng đi qua tim. Dòng 3 KL chọn nhiều layer cần tính, hiện cách nhau bằng dấu phẩy, ví dụ 566_CPDG_TC,566_CPDG_LDXKC. Nút trên tab tính khối lượng các object kín của từng layer KL theo từng lý trình, vẫn ghi CSV, không ghi xlsx. Không APPLOAD. | 2026-10-19 | 0f5f2d4 | [261019-eir-th-m-tab-gui-ly-trinh-trong-h566-d-ng-1-](./quick/261019-eir-th-m-tab-gui-ly-trinh-trong-h566-d-ng-1-/) |
| 36 | Bỏ cột m3, chỉ giữ cột m2 khi xuất CSV tính KL trong AutoLISP | 2026-10-19 | 3c58e67 | — |
| 37 | Bỏ cột L (m) và Ghi chú, CSV KL chỉ còn lý trình và m2 | 2026-10-19 | a4dbfd2 | — |
| 38 | Gán hai LDXKC cùng mặt cắt vào một dóng trước khi cộng diện tích CSV | 2026-10-20 | 7e6b82f | — |
| 39 | Tính quét KL từ hình tròn tim tuyến và bán kính, chỉ giữ đối tượng nằm trong đĩa | 2026-10-20 | 61721df | — |
| 40 | Ly Trinh chọn tim tuyến và bán kính trong danh sách; bán kính là khoảng cách tới điểm bấm | 2026-10-20 | bc1d21f | — |
| 41 | Bán kính chỉ gom đối tượng quanh tim từng lý trình; Tính KL vẫn quét vùng chữ nhật | 2026-10-20 | cd8fdef | — |
| 42 | Tim tuyến là layer; Lisp nhận hình tròn có X trùng dóng TK | 2026-10-20 | 5562e29 | — |
| 43 | Tính KL không còn để bán kính tim loại hết diện tích; chỉ quét theo vùng | 2026-10-20 | 0d30bfb | — |
| 44 | Tính KL giữ outline nằm trong bán kính ngang của dóng, kể cả khi hộp không chạm vùng quét | 2026-10-20 | 67a1d4f | — |
| 45 | Bỏ tim tuyến; bán kính đo từ tâm (X chữ lý trình, Y dóng TK) | 2026-10-20 | 0f2fe85 | — |
| 46 | Bán kính lấy tâm (X dóng TK, Y chữ lý trình) | 2026-10-20 | b774551 | — |
| 47 | Tính KL của các dóng trong vùng quét dù hộp KL không chạm vùng | 2026-10-20 | cfa83a4 | — |
| 48 | Một lý trình vẫn lấy KL trong bán kính quanh (X dóng, Y chữ) | 2026-10-20 | 189c94b | — |
| 49 | Một lý trình giữ KL gần dóng của nó hơn lý trình bên cạnh | 2026-10-20 | ed00dc7 | — |
| 261020-fjs | H566 Ly Trinh: thêm status Khoảng cách X có dấu từ cặp mẫu; offline PASS, chưa thử AutoCAD | 2026-10-20 | this commit | [261020-fjs-h566-ly-trinh-show-calibrated-horizontal](./quick/261020-fjs-h566-ly-trinh-show-calibrated-horizontal/) |
| 261020-gf9 | H566 PLD: tách Khoảng cách X có dấu thành dòng chỉ đọc, bỏ kc inline; offline PASS, chưa thử AutoCAD | 2026-10-20 | this commit | [261020-gf9-h566-pld-separate-calibrated-x-distance-](./quick/261020-gf9-h566-pld-separate-calibrated-x-distance-/) |
| 261020-jwp | H566 KL: nhập bán kính dương bằng tay, bỏ đo từ điểm; offline PASS, chưa thử AutoCAD | 2026-10-20 | 75572d4 | [261020-jwp-h566-manual-numeric-kl-radius-instead-of](./quick/261020-jwp-h566-manual-numeric-kl-radius-instead-of/) |
| 261020-krl | CPDG: một input K98 nhiều layer, phân loại hình học; đáy chỉ mở rộng biên LDXKC ra ngoài; offline PASS, chưa thử AutoCAD | 2026-10-20 | 75572d4 | [261020-krl-cpdg-one-multi-layer-k98-input-and-outwa](./quick/261020-krl-cpdg-one-multi-layer-k98-input-and-outwa/) |
| 261020-o8f | CPDG: bán kính riêng từng lý trình, khoảng cách ngang tới tim và 3 nhánh phân loại; đáy chỉ mở ra ngoài; offline PASS, chưa thử AutoCAD | 2026-10-20 | 75572d4 | [261020-o8f-cpdg-station-radius-candidates-and-two-g](./quick/261020-o8f-cpdg-station-radius-candidates-and-two-g/) |
| 261020-ptv | CPDG: giảm ZOOM lặp từ 2N xuống N+1 khi lưu được view; giữ khung bo, khôi phục khung gốc; offline PASS, chưa thử AutoCAD/đo thời gian | 2026-10-20 | this commit | [261020-ptv-cpdg-reduce-per-object-zoom-and-restore-](./quick/261020-ptv-cpdg-reduce-per-object-zoom-and-restore-/) |
| 261020-r62 | CPDG: nghiên cứu Boundary Set New dùng tập lọc; chỉ tài liệu, checker offline PASS; prompt, độ đầy đủ của grp và tốc độ chưa thử AutoCAD | 2026-10-20 | be485fd | [261020-r62-research-filtered-boundary-set-optimizat](./quick/261020-r62-research-filtered-boundary-set-optimizat/) |
| 261020-t07 | CPDG: GUI Lề GC/Mặt đường nhiều layer, bỏ khoảng cách ngang tới tim; checker và 602 tests PASS; người dùng báo chạy xong, chưa nghiệm thu hình học/UNDO | 2026-10-20 | this commit | [261020-t07-h566-cpdg-under-shoulder-road](./quick/261020-t07-h566-cpdg-under-shoulder-road/) |
| 58 | Commit all: CPDG theo Lề GC/Mặt đường, an toàn entity-tail và hủy bo; checker và 602 tests PASS; người dùng báo chạy xong; chưa nghiệm thu hình học/UNDO; không push | 2026-10-20 | this commit | — |
| 261020-wld | H566: lưu cấu hình hai tab qua restart; checker offline và 603 tests PASS (12 warnings); chưa UAT AutoCAD, chưa commit/push | 2026-10-21 | uncommitted | [261020-wld-persist-autolisp-gui-settings-across-aut](./quick/261020-wld-persist-autolisp-gui-settings-across-aut/) |
| 261021-p5l | H566: 3 tab dùng chung lý trình; layer-count mở danh sách, Esc quay lại, nút quét trực tiếp và Xóa tất cả lưu qua restart; giữ DCL, bỏ kéo giãn theo lựa chọn người dùng; checker offline PASS, chưa UAT AutoCAD | 2026-10-21 | ce20a49 | [261021-p5l-improve-autolisp-gui-layer-inputs-select](./quick/261021-p5l-improve-autolisp-gui-layer-inputs-select/) |
| 261021-s6y | K98: bỏ input Lề GC/Mặt đường; phân loại TC/LDXKC theo khoảng cách ngang tới dóng TK; giới hạn BOUNDARY, giữ cặp EXTEND và UNDO riêng; checker offline PASS, chưa UAT AutoCAD, không push | 2026-10-21 | 9a891f4 | [261021-s6y-fix-k98-drawing-hangs-and-detect-tc-ldxk](./quick/261021-s6y-fix-k98-drawing-hangs-and-detect-tc-ldxk/) |
| 261021-ucw | Nối nét thấp: quét CCW từ tia ngược 180 độ hướng đi tới, chọn nhánh đầu tiên; sửa wrap góc; checker low-line và KL PASS offline, chưa UAT AutoCAD; CPDG checker vẫn FAIL sẵn, không push | 2026-10-21 | c8a7c72 | [261021-ucw-autolisp-low-line-joining-left-to-right-](./quick/261021-ucw-autolisp-low-line-joining-left-to-right-/) |
| 261021-vj5 | H566 GUI: bỏ input Đường tự nhiên, thêm Xóa từng layer đơn và item danh sách, popup hai hàng, Tính cạnh KL; checker KL và low-line PASS offline; CPDG lỗi sẵn thiếu cp-gui-seed/cp-gui-rows; chưa UAT AutoCAD, chưa commit | 2026-10-21 | uncommitted | [261021-vj5-autolisp-gui-layer-clear-buttons-and-kl-](./quick/261021-vj5-autolisp-gui-layer-clear-buttons-and-kl-/) |
| 261022-0sx | H566: thêm Text TK và độ lệch X riêng, nhận đúng dóng tim từng mặt cắt; Vẽ hình chỉ dùng giao zone đã chọn và bán kính; checker KL/low-line PASS offline; chưa UAT AutoCAD, chưa commit | 2026-10-22 | uncommitted | [261022-0sx-autolisp-text-tk-centerline-calibration-](./quick/261022-0sx-autolisp-text-tk-centerline-calibration-/) |
| 261022-jlz | H566: Đăng ký và input bán kính duy nhất ở Lý trình; bán kính dùng chung nhưng chỉ lọc Vẽ hình/Tính KL; detect dóng mới H566REG. Sửa band nhận dạng bị lý trình cột khác làm hẹp; native UAT vẫn pending | 2026-10-22 | uncommitted | [261022-jlz-autolisp-station-registration-and-radius](./quick/261022-jlz-autolisp-station-registration-and-radius/) |
| 261022-o7o | H566: tâm vòng tròn tại mút trên dóng TK; Đăng ký ở Lý trình tạo nhãn/chấm vàng; Vẽ dóng TK ở Vẽ hình nối cặp chấm. Ba checker offline PASS; chờ thử AutoCAD, chưa commit. | 2026-10-22 | — | [261022-o7o-move-tk-scan-center-to-top-endpoint-regi](./quick/261022-o7o-move-tk-scan-center-to-top-endpoint-regi/) |
| debug h566 | H566 Đăng ký: band chỉ nhận lý trình có bằng chứng X/TK riêng (hai consumer dùng chung cp-st-resolve); khung thẳng bao quanh không còn chặn nhãn, nét/chữ/vùng tô vẫn chặn; log từng nhánh từ chối, offset 7 số lẻ. Regression RED trước sửa, ba checker offline PASS; native_uat pending, chưa commit. | 2026-10-22 | uncommitted | [h566-register-zero-markers](./debug/h566-register-zero-markers.md) |
| 68 | H566 fast: thu nhỏ chấm vàng ở mỗi đầu dóng từ 30% xuống 4% chiều cao nhãn, giữ cặp điểm để vẽ dóng; 3 checker offline PASS, chưa thử AutoCAD, chưa commit. | 2026-10-22 | — | — |
| 69 | H566 fast: text H566 và hai chấm dùng layer H566_lytrinh; vẫn đọc marker V2 ở layer cũ và thay sang layer mới khi đăng ký lại; giữ layer gốc trong XDATA, LINE vẫn H566_<layer gốc>. Ba checker offline PASS, chưa thử AutoCAD, chưa commit. | 2026-10-22 | — | — |
| debug h566 | H566 nhiều mặt cắt: bỏ quét/đọc COM box lặp theo từng lý trình, cache chỉ trong lệnh và tự thu hồi khi lỗi/Esc; giữ hộp vật cản thật, kể cả nhãn khác cỡ, dọn box marker đã xóa. Offline 32 mặt cắt: đăng ký ssget_X 67→4, entget 3473→433, bbox 4752→320; xuất KL ssget_X 133→9, entget 10784→608, bbox 4160→160. Chưa đo thời gian AutoCAD hoặc chi phí layoff trong selection engine. Ba checker PASS, diff --check sạch, CLI giữ nguyên; native_uat pending, chưa commit. | 2026-10-22 | — | [h566-many-sections-slow](./debug/h566-many-sections-slow.md) |
| 71 | H566 fast: theo yêu cầu mới, bỏ khôi phục dóng TK ẩn ngoài native zone; lọc layer off/frozen trước quét hình học Đăng ký và báo LAYON/THAW. Marker đã lưu vẫn dùng được khi ẩn nguồn. Test hidden-layer không có ssget_X/bbox, LAYON nhận lại; 3 checker offline PASS, chưa AutoCAD, chưa commit. | 2026-10-22 | — | — |
| debug h566-hidden-source-scans | H566: rà đủ 10 ssget X và 9 entnext; chặn nguồn OFF/frozen/DXF60 trước hình học, giữ đọc layer khóa đang hiện và marker/XDATA/duyệt đầu ra. Ba checker và diff --check PASS; đối chứng defun gốc RED, bản sửa GREEN 3/3; native_uat pending, chưa commit. | 2026-10-22 | uncommitted | [h566-hidden-source-scans](./debug/h566-hidden-source-scans.md) |
| debug h566-registered-center-reuse | H566: cp-reg-dongs thành projection của H566REG V2 (tâm = upper endpoint, axis riêng, handent handle nguồn); bỏ cpg-off/cpg-tk-off/cp-st-ev/cp-st-resolve khỏi Đánh cấp/K98/CPDG/Tính KL và CPDGX/export; nguồn TK OFF/frozen/deleted cho cùng kết quả. Ba checker + diff --check PASS; native_uat pending, chưa commit. | 2026-10-23 | uncommitted | [h566-registered-center-reuse](./debug/h566-registered-center-reuse.md) |
| 74 | Commit all theo yêu cầu: H566 marker tại mút trên, layer H566_lytrinh, Vẽ dóng TK, lọc nguồn ẩn, cache theo lệnh và tái dùng tâm đã đăng ký; gồm checker, hồ sơ debug và CLI help. Ba checker offline + diff --check PASS; native UAT pending, không push. | 2026-10-23 | this commit | — |
| debug h566-drawing-still-slow | H566: tái dùng một lượt đọc marker, lọc H566_*; bật lại tâm/bán kính và bỏ bypass chẩn đoán (T cũ vô hiệu). Ghép marker sort/group một lần; nối nét tách nhóm XY không thể chạm nhau, giữ thuật toán CCW cũ; dừng kiểm tra khi trúng vòng tròn. Offline 32 mặt cắt: so khóa 3072→380, dò tách/giao 12096→192, lượt cạnh 14336→448, kiểm tra vòng tròn 1024→528; không phải hệ số tăng tốc AutoCAD. Regression 8/16/32/64, đối chiếu hình học/marker, ba checker + diff --check PASS. Native [ssnamex]: tên 0.015s, entget/XDATA 20.547s, giải mã 0.016s, tổng đọc tâm 20.704s (bao gồm 20.547s, không cộng thành 40s). Đổi bulk reader sang GetXData + ObjectName/Layer, normal path không entget kể cả header; giữ ssnamex và fallback đủ tên. Variant/SafeArray/XYZ, no-app và metadata AcDbTrace được xử lý; lỗi API/envelope/conversion/metadata fallback từng marker về entget H566REG, không lọt trùng/đối tác. Test RED 12 entget, GREEN 0 entget + 12 GetXData, record/order bất biến, 10 nhánh lỗi và duplicate ngoài vùng; ba checker, BOM/CRLF, CLI hash, diff --check PASS. Người dùng thử native và xác nhận đã nhanh: GetXData fallback=0, 814 candidate/813 marker, lấy thô 0.063s, tổng đọc tâm 0.219s (trước 20.547s/20.704s), nối nét 0.109s. Xác nhận hiệu năng cho mẫu này; chưa xác nhận riêng geometry/Undo/nhiều lý trình. Commit all theo /gsd-fast, không push, agent không truy cập host. | 2026-10-23 | this commit | [h566-drawing-still-slow](./debug/h566-drawing-still-slow.md) |
| 76 | Commit all: tăng tốc H566 bằng GetXData, giữ tâm/bán kính và fallback an toàn. Ba checker offline PASS; người dùng xác nhận đọc tâm 20.704s xuống 0.219s, fallback=0; UAT geometry/Undo/nhiều lý trình còn chờ. Không push. | 2026-10-23 | b185ac8 | — |
| debug h566-registration-slow | Đăng ký H566: kiểm tra XDATA chấm mới bằng GetXData, fallback entget an toàn; cache giải mã vật cản chỉ trong một lần đặt nhãn, dừng ở cạnh giao đầu tiên. RED polyline bị chắn 32 lượt giải mã/4128 phép giao; GREEN 1/32, vẫn thử và xóa đủ 32 nhãn, giữ từ chối Diachat TN. Test curved/fill/lỗi đọc, cache đổi hình/Esc và regression cũ PASS. Thêm log hiệu chuẩn, ghép lý trình–dóng–Text TK, hộp vật cản, marker, tạo chấm/nhãn, Undo và tổng; không nới sai số hay bỏ vật cản. Ba checker + diff --check, BOM/CRLF và CLI hash PASS; native_uat pending, chưa host/stage/commit. | 2026-10-24 | uncommitted | [h566-registration-slow](./debug/h566-registration-slow.md) |
| 78 | Commit all: tối ưu Đăng ký H566 bằng GetXData cho chấm mới, cache vật cản trong mỗi lượt đặt nhãn và dừng kiểm tra cạnh khi đã giao; thêm log thời gian. Ba checker offline và diff --check PASS; hiệu năng Đăng ký native còn chờ xác nhận. Không push. | 2026-10-24 | a276d1e | — |
| 261024-0hr | H566: bỏ toàn bộ entget, H566REG qua GetXData; hình học/chữ/metadata qua ActiveX, sửa bản sao bằng setter, lỗi đọc marker hủy toàn bộ lượt. Bốn checker offline và diff --check/BOM/CRLF/hash CLI PASS; chưa AutoCAD/DWG/native UAT, chưa stage/commit/push. | 2026-10-24 | uncommitted | [261024-0hr-remove-all-h566-entget-reads-using-activ](./quick/261024-0hr-remove-all-h566-entget-reads-using-activ/) |
| 80 | Commit all: H566 bỏ toàn bộ entget, dùng GetXData và ActiveX; bốn checker offline PASS, native UAT còn chờ. Không push. | 2026-10-24 | 1dc3b9c | — |
| 81 | Commit all: tăng tốc đăng ký H566 bằng chỉ mục hộp đo thực, cache khóa sắp xếp và quét Text TK có dấu; thêm regression offline, gồm sửa tài liệu mối nối cống. Cả 5 checker PASS; native UAT bản mới còn chờ, không push. | 2026-10-25 | 2999e38 | — |
| 261025-uo7 | H566 Tính KL: thêm Quét X/cao độ cho hai đỉnh trên trái/phải của tứ giác, dùng Text TK tại tim và mút trên dóng đã đăng ký, X/Y 1m mỗi đơn vị. Báo lỗi/bỏ qua object không hợp lệ; xuất CSV mới, không sửa DWG. Ghép TK đúng hàng/không gian, giữ identity đăng ký, cache mỗi OwnerID. Cả 5 checker offline PASS; native AutoCAD UAT còn chờ; chưa stage/commit/push. | 2026-10-25 | uncommitted | [261025-uo7-h566-scan-quadrilateral-vertex-offsets-a](./quick/261025-uo7-h566-scan-quadrilateral-vertex-offsets-a/) |
| 261026-egg | H566: chọn Text TK dạng số có bbox-midY cao nhất trong hàng, giữ dX có dấu; trùng Y cao nhất hoặc dùng chung vẫn từ chối. Cặp mẫu chọn 264E7F9 / 207.06; 5 checker offline PASS, native UAT còn chờ. Không commit/push. | 2026-10-26 | uncommitted | [261026-egg-h566-ch-n-text-tk-c-v-tr-y-cao-nh-t-tron](./quick/261026-egg-h566-ch-n-text-tk-c-v-tr-y-cao-nh-t-tron/) |
| 261026-h1b | H566: thay chữ đăng ký bằng CIRCLE bán kính đã nhập trên H566_vongtron, giữ 2 mút và tâm cũ; cho phép chồng lấn, không dò vật cản. Đọc/đăng ký lại marker cũ/mới và loại vòng tròn chú thích khỏi nguồn KL. 5 checker offline PASS; native UAT còn chờ, không commit/push. | 2026-10-26 | uncommitted | [261026-h1b-h566-replace-registration-text-tag-with-](./quick/261026-h1b-h566-replace-registration-text-tag-with-/) |
| 85 | GSD fast: bỏ cột Htim raw khỏi bảng X/cao độ mở bằng Excel, còn 12 cột; giữ phép tính và raw nội bộ/log. Checker KL và diff --check PASS; chưa commit. | 2026-10-26 | uncommitted | — |
| 86 | Commit all: bỏ Htim raw, giảm đọc ActiveX lặp và dùng chỉ mục Text TK theo lệnh; thêm log chi tiết và regression 81 lý trình. 5 checker offline PASS; native tốc độ/CSV còn chờ xác nhận. Không push. | 2026-10-26 | this commit | — |
| 87 | H566 log every raw vertex angle and XY before simplification; offline checks; uncommitted, no AutoCAD | 2026-10-26 | — | — |
| 88 | H566 treat 179-180 degree intermediate vertices as straight; preserve 4-corner upper-pair selection; actual logged 5/6-vertex regressions and 656-host checks PASS; uncommitted, no AutoCAD | 2026-10-26 | — | — |
| 261027-0a6 | H566 select highest vertices at left/right X boundaries without a four-corner gate; preserve 179-180 degree reduction, raw logs and calibration. Actual-Lisp endpoint/invalid-ring regressions and 792-host KL suite PASS; uncommitted, no native AutoCAD UAT. | 2026-10-27 | — | [261027-0a6](./quick/261027-0a6-h566-select-upper-left-right-vertices-of/) |
| 261027-cu6 | Bo K98 from registered U floor midpoint +0.01, local CPDG exclusion, separate LDXKC/TC layers, blue CPDG and purple K98; uncommitted, native AutoCAD UAT not run | 2026-10-27 | — | [261027-cu6-autolisp-bo-k98-from-registered-u-profil](./quick/261027-cu6-autolisp-bo-k98-from-registered-u-profil/) |
| 91 | CPDG doi xanh da troi/cyan ACI 4 thay ACI 5; K98 giu tim ACI 6; color regression PASS; uncommitted, no AutoCAD | 2026-10-27 | — | — |
| 261027-gej | H566 bo lớp đắp từ Taluy, midpoint theo X dịch xuống d (mặc định 0.01), đường mới xanh ACI 3 trên 566_LOPDAP; hai checker offline PASS, chưa kiểm tra native AutoCAD, chưa commit/push. | 2026-10-27 | uncommitted | [261027-gej-add-green-fill-layer-boundary-button-usi](./quick/261027-gej-add-green-fill-layer-boundary-button-usi/) |
| 261027-hjp | Taluy multiple input: bật cờ DCL, thêm layer không ghi đè danh sách cũ; kiểm thử hai layer qua binding, persistence và Bo lớp đắp PASS; native UI chưa chạy, chưa commit/push. | 2026-10-27 | uncommitted | [261027-hjp-make-taluy-a-multiple-layer-input-in-h56](./quick/261027-hjp-make-taluy-a-multiple-layer-input-in-h56/) |
| 94 | Debug DAP 2 điểm/1 đường: đo khoảng hở và siết view trước BO, giữ nguyên seed và tập biên; hai checker offline PASS, nguyên nhân native/dung sai còn chờ kiểm tra trên bản sao; chưa commit/push. | 2026-10-27 | uncommitted | [dap-boundary-point-on-object](./debug/dap-boundary-point-on-object.md) |
| 95 | DAP mặc định -0.01 không hỏi; bỏ zoom siết sát, dùng đủ biên cục bộ thay tập ray và fit theo toàn nhóm để không cắt góc. Hai checker offline PASS; native AutoCAD còn chờ xác nhận; chưa commit/push. | 2026-10-27 | uncommitted | [dap-boundary-point-on-object](./debug/dap-boundary-point-on-object.md) |
| 96 | DAP thử dịch điểm bo xuống cố định 0.1, không hỏi nhập; giữ K98 +0.01, Taluy multiple và ACI 3. check_kl_export PASS; check_cpdg_boundary FAIL tại assertion run label local, không liên quan offset; diff --check sạch. Native AutoCAD chưa chạy; chưa commit/push. | 2026-10-27 | uncommitted | — |
| 97 | Bo K98 dịch lên cố định 0.1 thay 0.01; Bo lớp đắp giữ -0.1. Ba kiểm thử offline K98, màu và DAP PASS; diff --check sạch; chưa chạy AutoCAD, chưa commit/push. | 2026-10-27 | uncommitted | — |
| 98 | Bo lớp đắp: bỏ qua Taluy thiếu đáy, tiếp tục mặt cắt khác; hồi quy offline PASS (chưa commit) | 2026-10-27 | — | — |
| 99 | Bo lớp đắp: chỉ nhận tâm Taluy thấp hơn đầu mút trên dóng TK đã đăng ký, so trước khi dịch seed; bỏ qua bằng/cao hơn (chưa commit) | 2026-10-27 | — | — |
| 100 | Bo Taluy: dóng đứng từ tâm bbox lấy giao gần nhất trên Taluy, dùng giao điểm xét thấp hơn tim đã đăng ký rồi hạ 0.1; hồi quy offline PASS (chưa commit) | 2026-10-27 | — | — |
| 261027-qk9 | Thêm input layer Đáy đắp cho bo Taluy; chỉ nhận giao đứng xuống trên cạnh thật trong cùng mặt cắt/không gian và vùng chọn, giữ giao Taluy thấp hơn tim đăng ký và seed -0.1; thiếu đáy hoặc đáy quá sát thì bỏ qua, tiếp tục. check_kl_export và check_low_line offline PASS; native AutoCAD chưa chạy; chưa commit/push. | 2026-10-27 | — | [261027-qk9](./quick/261027-qk9-th-m-input-layer-y-p-cho-bo-taluy-ch-ch-/) |
| 102 | Nối nét thấp: mọi polyline mới dùng layer cố định H566_noinetthap, không phụ thuộc layer nguồn/thứ hai; giữ nguyên nguồn và kết quả cũ. Hồi quy RED với nhiều layer nguồn, check_low_line offline PASS; native AutoCAD chưa chạy; chưa commit/push. | 2026-10-27 | — | — |
| 103 | Bo Taluy/DAP: seed giữ X và lấy trung điểm khoảng hở đứng từ giao Taluy tới giao Đáy đắp gần nhất, bỏ offset cố định -0.1; vẫn xét giao Taluy thấp hơn tim đăng ký và bỏ qua khi không gặp đáy hoặc khe trùng/quá nhỏ. Hồi quy khe 0.015425 và tọa độ survey, 3 ca DAP, K98/màu và check_low_line offline PASS; native AutoCAD chưa chạy; chưa commit/push. | 2026-10-27 | — | — |
| 261027-v7k | Bo K98 giữ X, lấy trung điểm khoảng hở đứng dương giữa đáy K98 và đáy CPDG thật cùng X/mặt cắt/role/OwnerID, bỏ +0.1; thiếu đáy hoặc khe không dương/quá sát thì bỏ qua, tiếp tục. check_kl_export và check_low_line offline PASS; native AutoCAD chưa chạy; chưa commit/push. | 2026-10-27 | — | [261027-v7k](./quick/261027-v7k-k98-l-y-trung-i-m-kho-ng-h-ng-d-ng-gi-a-/) |
| 105 | DAP fast: zoom Center tại điểm bo, bán kính R/1.5 từ input (height 2R/1.5), không theo hộp nét; giữ CPDG/K98, seed và tập nét. Regression RED/GREEN với R=60/150 và Bo lớp đắp PASS offline; chưa thử AutoCAD, chưa stage/commit. | 2026-10-28 | uncommitted | — |
| 106 | DAP fast: vẽ chấm vàng SOLID tại seed trên H566_DIEMBO, cỡ theo R; cùng nhóm UNDO, không đưa vào tập BOUNDARY/đếm nét. Giữ chấm để kiểm tra nếu bo không tạo outline; không đổi seed/zoom/tập nét. Test vị trí/màu/tách outline và native-fail giả lập PASS offline; chưa AutoCAD, chưa commit. | 2026-10-28 | uncommitted | — |
| 107 | DAP fast: trước BOUNDARY zoom Center tại tim tuyến đã đăng ký của job, bán kính R input nguyên vẹn (height 2R); bỏ tâm seed và hệ số 1.5. Không đổi điểm bo, marker, tập nét hay CPDG/K98. Regression RED/GREEN với R=60/150 và mandatory-source PASS offline; chưa AutoCAD, chưa commit. | 2026-10-28 | uncommitted | — |
| 108 | GSD debug DAP: từ chối contour không bám liên tục Taluy/đáy thật; cùng validator cho kết quả mới và kiểm tra đã bo, chỉ dọn ứng viên mới thuộc lượt chạy. Hồi quy đúng tọa độ log, full check_kl_export và check_low_line PASS; check_cpdg_boundary còn FAIL tiền tồn tại “the run label must be a local”. Audit thêm đủ 9 đối tượng/view; nguyên nhân native tạo biên ngoài chưa xác định, chưa xác nhận bo đúng trên AutoCAD; không stage/commit. | 2026-10-28 | uncommitted | [dap-boundary-point-on-object](./debug/dap-boundary-point-on-object.md) |
| 109 | GSD debug logs.txt: 9 nét thiếu nối tại đầu trái lề đất, cách đáy gần nhất 0.702127603m; native bám khung in, guard loại đúng. Sửa 1 dòng bbox gom nét theo cả Taluy/đáy đã chọn thay pocket phụ thuộc tia; không mở rộng lặp theo khung. Thêm hồi quy 9 nét thật và nối ROAD phân tích riêng, RED/GREEN hai thứ tự, full check_kl_export + check_low_line PASS. Không tạo nối giả; chưa xác nhận native hoặc nguồn nối thật có trong pool, chưa stage/commit. | 2026-10-28 | uncommitted | [dap-boundary-point-on-object](./debug/dap-boundary-point-on-object.md) |
| 110 | GSD fast: thêm autolisp.md ghi quy tắc bbox DAP bao gồm Taluy/đáy thật trước khi gom nét nối; CLAUDE.md yêu cầu đọc khi sửa AutoLISP, kể cả /gsd-fast. Người dùng đã xác nhận ca native thành công; chỉ sửa tài liệu, chưa stage/commit. | 2026-10-28 | uncommitted | — |
| 261028-wci | Tách hoang_566.lsp thành 12 module theo utils/commands/screens/functions; giữ entry APPLOAD và DCL, bảo toàn 483 hàm/14 form. Layout + compare-ref PASS; hồi quy 2 PASS/3 FAIL có sẵn; native AutoCAD chưa chạy. | 2026-10-29 |2de54d1| [261028-wci-nghi-n-c-u-v-t-ch-lisp-th-nh-c-c-file-nh](./quick/261028-wci-nghi-n-c-u-v-t-ch-lisp-th-nh-c-c-file-nh/) |
| 261029-2vp | Chỉ giữ H566 công khai; chuyển 9 lệnh thành hàm nội bộ, bỏ commands/ và chia 44 module theo inputs/screens/actions/functions/utils. Proof + GUI routing PASS; 1139 mẫu khớp byte với baseline; hồi quy 2 PASS/3 FAIL cũ; native chờ duyệt thủ công. | 2026-10-29 | 8f25c5a | [261029-2vp-gui-h566-only-and-finer-autolisp-modules](./quick/261029-2vp-gui-h566-only-and-finer-autolisp-modules/) |
| 113 | Cập nhật README: copy nội dung autolisp vào C:/h566, giữ các thư mục con; hướng dẫn APPLOAD entry và root override. | 2026-10-29 | 95e12a9 | — |
| 261029-c4f | Bo lớp đắp: tắt audit tự động và log thừa, giữ thời gian/cảnh báo; đo DAP/BOUNDARY và dùng chung một lượt đọc nét mới để đếm/gán layer. KL/low-line/layout/GUI offline PASS; 3 lỗi cũ giữ nguyên; chưa native, deploy hoặc commit. | 2026-10-29 | uncommitted | [261029-c4f-quiet-autolisp-fill-layer-logs-and-remov](./quick/261029-c4f-quiet-autolisp-fill-layer-logs-and-remov/) |
| 261029-oi3 | DAP zoom cục bộ theo Taluy/đáy/nét khép ngay lượt đầu, giữ đệm 0.5m/5%; bỏ khung tim 2R và retry. Một BOUNDARY, fit/zoom/anchor lỗi không gửi lệnh; CPDG/K98 và lọc R không đổi. KL/low-line/layout/GUI offline PASS; native first-pass chờ người dùng; chưa deploy/commit. | 2026-10-29 | uncommitted | [261029-oi3-dap-first-pass-taluy-local-view-with-com](./quick/261029-oi3-dap-first-pass-taluy-local-view-with-com/) |
| 116 | GSD fast: bỏ tự vẽ chấm vàng điểm bo DAP và layer H566_DIEMBO; xóa helper cp-bo-dot không còn dùng. Seed tính toán, zoom Taluy, validator và bảo vệ Undo giữ nguyên; hồi quy không tạo chấm khi thành công/thất bại/đã bo. KL/low-line/layout offline PASS; không host/deploy, không xóa chấm cũ trong DWG, chưa stage/commit. | 2026-10-29 | uncommitted | — |
| 117 | GSD debug APPLOAD: thêm fallback bản cài chuẩn C:/h566 khi support/history không tìm thấy root; giữ root override, ưu tiên thư mục đã phát hiện, từ chối xung đột và preflight đủ module. Loader-only + layout offline RED/GREEN PASS; native APPLOAD chờ người dùng; không deploy/stage/commit. | 2026-10-29 | uncommitted | [h566-appload-root](./debug/h566-appload-root.md) |
| 261029-ry7 | Bo K95: layer có thứ tự, layer đầu neo từng mặt cắt; lần vòng nguồn thật theo chiều kim đồng hồ, bỏ seed/BOUNDARY, giữ quét hàng loạt; bốn bộ hồi quy offline PASS, chưa deploy/native UAT | 2026-10-30 | ecd36c4 | [261029-ry7-k95-clockwise-boundary-trace-from-select](./quick/261029-ry7-k95-clockwise-boundary-trace-from-select/) |
| 261030-inx | Nối nét thấp: tự tìm min-X, lấy nhánh CCW đầu tiên từ tia ngược hướng đi, dừng tại max-X; nét kết quả vàng ACI 2; từ chối đường cụt/vòng thay vì sao chép nguồn. Bốn bộ kiểm tra offline PASS; chưa deploy/native UAT, chưa commit. | 2026-10-30 | uncommitted | [261030-inx-low-line-leftmost-ccw-yellow](./quick/261030-inx-low-line-leftmost-ccw-yellow/) |
| 120 | GSD fast: bổ sung docs/autolisp.md nguyên nhân 0/23 và quy tắc Nối nét thấp: reverse ray theo node, quay lại đúng cạnh nguồn khi cụt, first-CCW, guard cạnh có hướng và ACI 2; ghi nhận người dùng xác nhận ca native chạy được, không suy rộng toàn DWG. Chỉ tài liệu; chưa commit. | 2026-10-30 | uncommitted | — |
| 261030-ovt | Mở rộng biên K98: thêm nút riêng, tạo hai PLINE trùng toàn bộ hai biên rồi EXTEND đầu trên; giữ nguồn và mở rộng đáy cũ. Static/focused/KL/GUI/layout/low-line offline PASS; chưa commit/deploy/native UAT. | 2026-10-30 | uncommitted | [261030-ovt-autolisp-mo-rong-bien-k98](./quick/261030-ovt-autolisp-mo-rong-bien-k98/) |
| 122 | Rút docs/autolisp.md thành danh sách lỗi ngắn, thêm lỗi K98 nhiều layer | 2026-10-31 | — | — |
| 123 | Đổi nhãn GUI AutoLISP từ bo lớp đắp thành bo k95; GUI offline PASS; chưa commit (hash chỉ là HEAD nền) | 2026-10-31 | c3e17fd | — |
| 124 | Đổi nhãn nút cpdg thành bo cpdg; giữ nguyên lệnh; GUI offline PASS; chưa commit (hash chỉ là HEAD nền) | 2026-10-31 | c3e17fd | — |
| 261031-oey | AutoLISP: H566_dayk98 và H566_bienk98 tím ACI 6; H566_dongtk vàng ACI 2; 13 tests + full offline PASS; chưa commit (hash chỉ là HEAD nền) | 2026-10-31 | e187317 | [261031-oey-set-k98-bottom-and-side-output-layers-to](./quick/261031-oey-set-k98-bottom-and-side-output-layers-to/) |
| 261106-eju | Dọn repo theo workspace; chuyển templates và runtime về workspaces, tổng quát hóa docs/GEMINI; 627 offline tests PASS, 5163 file gốc bảo toàn | 2026-11-06 | d6f95f5 | [261106-eju-reorganize-repository-into-workspaces-an](./quick/261106-eju-reorganize-repository-into-workspaces-an/) |
| 127 | Keep input, scratch and outputs inside the current nested workspace | 2026-11-14 | 5d62683 | — |
| 128 | Remove job-specific path examples from workspace rules | 2026-11-14 | 0036a32 | — |
| 261114-vyj | Gemini cloud-agent efficiency guidance: narrow context, supported read batching, concise output, bounded corrections; 1 offline test PASS; no live benchmark or host settings changed; uncommitted (Commit column is base HEAD). | 2026-11-15 | 0036a32 | [261114-vyj-optimize-gemini-cloud-agent-latency-for-](./quick/261114-vyj-optimize-gemini-cloud-agent-latency-for-/) |
| 261115-gik | Shared round-culvert reference-XLSX DRAFT via CLI/MCP; exact nested workspace; v2 accepted read-only with immutable sources; 645 offline tests PASS; no PDF extraction or engineering approval; uncommitted (Commit column is base HEAD). | 2026-11-15 | bf93d40 | [261115-gik-reusable-round-culvert-ordering-takeoff-](./quick/261115-gik-reusable-round-culvert-ordering-takeoff-/) |
| 261115-mcb | Direct PDF local-OCR to audited DRAFT XLSX pilot; one culvert/pages 4-5 independently checked, pending dimensions and quantities; final 662 offline tests PASS, 9 deselected; sources immutable; uncommitted (Commit column is base HEAD). | 2026-11-15 | bf93d40 | [261115-mcb-extract-round-culvert-pdf-directly-to-au](./quick/261115-mcb-extract-round-culvert-pdf-directly-to-au/) |
| 261116-l6h | HSNL 564: đã biên soạn Markdown, bổ sung nhân sự/thiết bị/công trình/BCTC; kiểm tra tài liệu PASS, CHỜ xác nhận phiên bản tài chính 2023 và chứng từ nguồn lực; không commit | 2026-11-16 | — (chưa commit) | [261116-l6h-hoan-thien-hsnl-564-tu-ho-so-goc-mau-hoa](./quick/261116-l6h-hoan-thien-hsnl-564-tu-ho-so-goc-mau-hoa/) |

## Deferred Items

Items acknowledged and deferred at milestone close, most recent first:

| Category | Item | Status | Deferred At | Milestone |
|----------|------|--------|-------------|-----------|
| requirement | EVAL-01 independent hold-out lock (not KM122) | Deferred | 2026-09-21 | later version |
| requirement | EVAL-02 measured exactness/coverage on locked hold-out | Deferred | 2026-09-21 | later version |
| requirement | EVAL-03 OFFICIAL `culvert_release` + line-level match | Deferred | 2026-09-21 | later version |
| requirement | AGY-02 live AGY vector+scan, S1–S5, business accept, parity | Deferred | 2026-09-21 | later version |

## Session Continuity

Last session: 2026-11-16T05:36:17.258Z
Stopped at: context exhaustion at 75% (2026-11-16)
Resume file: .planning/quick/261116-gu0-fix-agy-cloud-vision-takeoff-ocr-source-/261116-gu0-SUMMARY.md
