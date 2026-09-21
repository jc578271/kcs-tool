# EVAL-02 — `not_measured`: `this_resume_d01` was none, so nothing was locked and nothing was scored

**Plan:** 13-14 (phase 13-independent-acceptance-and-agy-e2e)
**Task:** 3 — D-04 fill, recheck, lock, and score — or stop at not_measured
**Recorded:** 2026-09-21
**Run:** `runs/20260921-102727-eval-13-14-no-holdout` (gitignored; artifact bytes stay out of git)

## The D-04 branch taken: `skipped-none`

`this_resume_d01` in `D-01-sources.md` is `none` — the engineer's own answer to this
resume's checkpoint, not an inherited prior-answer. Task 3's `none` branch therefore
runs, and its instructions are explicit: **do not open Excel and do not lock.** There
was no live gold fill and no live recheck to perform, because there is nothing to fill.

- No blank answer sheet was written (`catalog.gold_sheet` is `null`).
- No answer cell was filled by anyone, from any source.
- No D-04 recheck happened, because there is nothing to recheck (`catalog.recheck` is
  `null`).
- **No reviewer was recorded and none was invented** — `catalog.reviewer` is `null`. No
  example name appears anywhere in this run.
- **`kcs eval --lock` was NOT run**, and neither was `--score`: an empty catalogue was
  never locked, and no `run/eval/scores.json` exists. `run/eval/gold.json` is absent
  too, which is the mechanical proof that the lock never ran.

## Why EVAL-02 is `not_measured`

EVAL-02 measures extractor exactness and coverage **on a locked independent hold-out**.
This run has no hold-out: `catalog.sources` is `[]` and the catalogue status is
`accuracy_not_demonstrated`. With nothing locked there is no eligible critical field
set, so the two honest labels are `not_measured` (nothing scored yet) or `cannot_score`
(a zero denominator) — never a number, and never a pass. The report prints `not_measured`
because no score artefact exists at all.

The catalogue **version** for this run is `accuracy_not_demonstrated-1bab25f2ba37`,
derived from content that carries no designated sample. This is EVAL-02's correct value
for this plan. No synthetic or development data was substituted to manufacture a number,
and no KM122 value was used as gold.

## The D-10 per-requirement table, quoted from `kcs eval --report`

Command: `kcs eval --run runs/20260921-102727-eval-13-14-no-holdout --report`
Result: **`paused`**, exit code **2**; the report pair was still written, because
writing a report measures nothing (D-09, D-10).

Verbatim from `run/eval/report.md` (run `20260921-102727-eval-13-14-no-holdout`,
generated 2026-09-21T10:27:57+07:00):

| ID | Status | Evidence | Blockers |
| --- | --- | --- | --- |
| EVAL-01 | accuracy_not_demonstrated | run/eval/catalog.json status accuracy_not_demonstrated, version accuracy_not_demonstrated-1bab25f2ba37 | no independent hold-out sources designated: EVAL-01 stays accuracy_not_demonstrated and is never a measured pass; the engineer designates vector and real-scan documents before scoring (D-01, D-10) |
| EVAL-02 | not_measured | no run/eval/scores.json: this run has not scored its hold-out | - |
| EVAL-03 | not_measured | no culvert_release decision names an export id | no released export set: EVAL-03 has no staged set to verify, so it is not measured (D-15, D-10) |
| AGY-02 | not_measured | no run/eval/host_log.json: this run recorded no host-log extract | - |
| RUN-02 | not_measured | no run/eval/parity.json: this run compared no cli/mcp step lists | - |

The report's own closing note, also verbatim:

> - Kết luận chỉ nằm ở bảng trên; không có chữ PASS chung và không lấy test kỹ thuật xanh thay nghiệm thu (D-10).
> - Điểm chi tiết và bảng lỗi theo file/trang/vùng nằm trong workbook cạnh báo cáo này (D-11, D-12).
> - Không xuất PDF cho chính báo cáo đánh giá (D-09).

A single "PASS" word is not this report, and no status above is a pass: three
requirements are `not_measured` and EVAL-01 is `accuracy_not_demonstrated`.

## Hashes of the artefacts this evidence rests on

| Artefact | sha256 | Size |
|----------|--------|------|
| `run/eval/catalog.json` | `f9268c12ef747f97705394d10318414e755c3e671bd799a295ad3c012313f834` | 575 B |
| `run/eval/report.md` | `1dddcf07568dc1645609c29a0aed9ff8fb978e03457c86b58a86d001686d07a4` | 1 434 B |
| `run/eval/report.xlsx` | `9ed41e38c2157253de6cb9c5537f49c967a15377203c6f64bb3499b2d58aecc7` | 6 593 B |

The workbook beside this report carries the Điểm sheet and the file/page/region Lỗi
layout (D-11, D-12); both are empty of scored rows here because nothing was scored.
Nothing is uploaded and no source byte is copied into git (`runs/` is gitignored).

## D-10 label discipline

The five contract labels were kept distinct rather than collapsed:

| Label | Meaning | Where it appears here |
|-------|---------|-----------------------|
| `accuracy_not_demonstrated` | no independent sample exists to measure on | EVAL-01 |
| `not_measured` | a measurement has not been taken yet | EVAL-02, EVAL-03, AGY-02, RUN-02 |
| `cannot_score` | a measurement was attempted on a zero denominator | not reached (nothing was scored) |
| `below_threshold` | measured and missed the 98/95 % and 80/70 % gates | not reached |
| `measured_pass` | measured and met the gates on the locked set | **not claimed anywhere** |

## Consequence

EVAL-01 and EVAL-02 stay open and stay **Pending** in REQUIREMENTS.md; no
`requirements mark-complete` was run (D-10). Missing samples still block requirement
closure and milestone acceptance; a waiting label is the honest result of plan 13-14,
not a pass (D-01, D-10). ROADMAP SC1 is explicitly not met: missing samples mean EVAL-01
and Phase 13 are not complete. Gold disputes stay tickets (D-16) — there are none,
because there is no locked gold to dispute.
