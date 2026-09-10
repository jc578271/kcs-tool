# Matching Rules — Phase 09 Eval Prep

**Written:** 2026-09-10
**Plan:** 09-07 (phase 09-vector-pdf-and-xlsx-evidence)

**Source of truth:** `.planning/REQUIREMENTS.md` § "Acceptance contract —
Extraction is not approval". The definitions below are quoted verbatim from
that section. Phase 09 invents no scoring rule and locks no answers; the final
scoring protocol lock (sample list, hashes, answers, extractor version,
reviewer) belongs to Phase 13 / EVAL-01 on an independent hold-out.

## Exactness (verbatim from REQUIREMENTS.md)

> "`exactness = số đề xuất critical đúng / tổng đề xuất critical không
> abstain`, chấm trên bản extractor nguyên gốc trước người sửa. Chuẩn hóa chỉ
> theo quy tắc đã khóa; không dùng dung sai số để che lỗi chữ số. Đề xuất thừa,
> trùng hoặc không có trường nguồn tương ứng bị tính lỗi, không giúp tăng
> coverage."

- **One-to-one matching:** each proposal matches at most one ground-truth
  critical field; extras, duplicates and proposals without a corresponding
  source field count as errors and never raise coverage.
- Scoring runs on the raw extractor output before any human edit; manual
  entry is never extractor success.

## Coverage (verbatim from REQUIREMENTS.md)

> "`coverage = số trường critical trong ground truth có đề xuất tương ứng /
> tổng trường critical có mặt trong tập nguồn đủ điều kiện đã khóa`. Đối sánh
> một–một; trường sai vẫn làm giảm exactness. Báo thêm tỷ lệ trường đúng trên
> toàn bộ ground truth để không che lỗi bằng số lần thử."

- A wrong-but-matched field still lowers exactness; the additional
  correct-over-all-ground-truth ratio is reported so retries cannot mask
  errors.

## Locator (scored separately, verbatim from REQUIREMENTS.md)

> "Báo tính đúng locator (file/trang/bbox hoặc sheet/cell) riêng. Mọi số
> OFFICIAL phải có locator kiểm chứng được; nguồn trỏ sai không đạt audit dù
> tổng đúng."

- Locator accuracy is a separate metric; a correct total with a wrong locator
  still fails the audit requirement.

## Degenerate denominators (verbatim from REQUIREMENTS.md)

> "Mẫu số bằng 0 là `cannot_score`, không phải 100%. Vùng bị từ chối trong tập
> scan rõ đã khóa vẫn ở mẫu số coverage; không được loại khỏi tập sau khi
> thấy kết quả xấu. Vùng nhập tay không tính là extractor tự đọc được."

- A zero denominator is `cannot_score`, never 100%.
- Rejected regions stay in the coverage denominator — no removal after seeing
  the result.
- Grouped reporting stays honest: vector and scan scores are reported
  separately, and inside a mixed PDF an embedded image table is scored in the
  raster/OCR group — title-block text presence never lifts the table score
  (PDF-02). Labels and tables are reported separately, including row/column
  correctness; a unit is not scored merely as OCR characters.

## What Phase 09 does not lock

- No answers, no sample list, no extractor version, no measured accuracy.
  The thresholds (exactness ≥98% vector / ≥95% scan, coverage ≥80% / ≥70%) are
  acceptance targets that have never been measured (REQUIREMENTS.md § Scope
  and acceptance decisions; ROADMAP.md blocker 6) — not results.
- The final lock — sample list and hashes, scored regions/fields, matching
  rules' application, answers, extractor/config version, tester — happens in
  Phase 13 (EVAL-01) on an independent hold-out; see HOLD-OUT-PLAN.md. If the
  extractor is ever tuned against that set, it becomes development data and a
  NEW hold-out is required for the final claim.
- Answers are never taken from the extractor itself and relabelled as gold;
  correcting an answer requires an independent reason and version record.