# Hold-Out Collection Plan — Phase 09

**Written:** 2026-09-10
**Plan:** 09-07 (phase 09-vector-pdf-and-xlsx-evidence)

## Milestone status: `accuracy_not_demonstrated`

Extractor accuracy is NOT measured and NOT claimed anywhere in Phase 09.
EVAL-01 and EVAL-02 remain `accuracy_not_demonstrated`; no quality criterion
and no milestone is marked met on the strength of this phase.

## Independent hold-out samples: NOT DELIVERED

- The collection milestone named in ROADMAP.md and REQUIREMENTS.md — at least
  **2 independent vector documents** and **2 genuine clear scans** — is a
  recommendation for planning, **not data delivered or committed by the user**
  (REQUIREMENTS.md § Hold-out and evidence: "Mốc này chưa phải xác nhận người
  dùng đã giao hoặc cam kết giao mẫu").
- No independent hold-out sample exists in this repository and nothing is
  locked as hold-out. A later plan/phase must collect, hash and lock such a
  set before any accuracy measurement.
- Until then: `accuracy_not_demonstrated`. Missing samples block the closure
  of EVAL-01/02/03 and milestone acceptance, while synthetic code/tests may
  still be written (REQUIREMENTS.md § Hold-out and evidence).

## Why KM122 cannot be the independent hold-out

- The KM122+000 PDF and the three XLSX workbooks were used for development
  throughout Phase 09 (scope confirmation, region/grid proposals, per-cell
  evidence, convention tables). A set touched while tuning is development
  data: REQUIREMENTS.md forbids using "các trang cùng bộ KM122 đã dùng tinh
  chỉnh làm hold-out độc lập", and the inherited contract states the KM122
  set is development sources, never golden or hold-out (09-CONTEXT).
- The same files are therefore listed as the development set in DEV-SET.md,
  never as answers.
- If any tuning later relies on a candidate hold-out, that set is re-designated
  development data and a fresh hold-out is required for the final claim.

## PNG renders are not scans

- Any PNG or raster twin rendered from a PDF — including run previews, region
  previews and D-16 raster twins — is useful for regression and edit tooling.
  It does NOT substitute for a genuine scan in EVAL-01/02 and must never be
  presented as scan evidence or as proof of generalization
  (REQUIREMENTS.md: "Không dùng PNG render từ PDF đã tinh chỉnh để thay scan
  thật hoặc chứng minh tổng quát hóa").
- The OCR path does not exist yet (Phase 10); nothing from Phase 09 measures
  scan-path quality, and no scan-path number may be claimed.

## Consequences for later phases

- Phase 10 may benchmark its OCR backend on the development set only; it must
  not tune on, or claim results from, a future final hold-out
  (ROADMAP.md § Ràng buộc kỹ thuật xuyên phase).
- Phase 13 owns the actual EVAL-01/02 measurement on a locked independent
  hold-out; until that measurement exists the honest status is
  `accuracy_not_demonstrated` — no release, no tag, OFFICIAL gated
  (ROADMAP.md § Milestone release và acceptance blockers, items 2 and 6).
- EVAL-03's "100% after approval" is a reconciliation criterion on the tested
  acceptance set only — never a promise of accuracy on future PDFs/scans.