---
phase: quick-261026-egg
plan: "01"
status: complete
native_uat: partial_user_confirmation
completed: 2026-10-26
commits: 0
---

# Highest-position Text TK

User decision: `chọn text nằm cao hơn`.

Implemented `ltq-tk-top` in `autolisp/hoang_566.lsp`, shared by `ltq-entries` and `ltq-diags`. Existing signed-X, numeric, local-row, layer/layout/OwnerID filters are unchanged. Among eligible numeric TK labels, select the unique largest geometric bbox-midpoint Y, not the largest numeric elevation. Find the true maximum first and then count candidates within 1e-6 of it, so ties and chained tolerances are order-independent. Shared ownership still refuses and does not fall back to a lower candidate.

For the supplied native values, the regression selects handle `264E7F9`, raw `207.06`, Htim `207.060`, Y `2442070.6812231`, rather than `1BCD7CE` at Y `2442067.0812231`, in both input orders with signed tkoff `-0.25`. Diagnostics print `highest-position-Y` and selected handle/raw/midY; CSV schema retains the selected source audit fields.

RED: real-coordinate regression failed against the old multiple-numeric refusal. GREEN: all five offline checker scripts passed (`check_kl_export.py`, `check_h566_activex.py`, `check_cpdg_boundary.py`, `check_low_line.py`, `check_h566_registration_perf.py`) and `git diff --check` passed. Parent reran KL checker and whitespace check successfully. Regressions include geometry-Y versus numeric-value/top-edge/insertion-Y, exact/fuzzy top ties, lower ties followed by a unique higher winner, all tolerance-chain permutations, scope/ownership, zero pick prompts and immutable source entities. Single BOM and CRLF are preserved.

Only LSP and KL checker received implementation edits. Existing dirty work, HEAD and staging remained unchanged. No host/DWG/MCP/GUI/Excel calls, source CSV writes, stage, commit or push. At implementation time, native AutoCAD end-to-end verification remained pending; the supplied values were used in offline fixtures, not read from a native entity.

## Subsequent user confirmation — 2026-10-26

The user reports `đã tính được, khoảng cách và cao độ`. This confirms native calculation now runs, but supplies no new coordinate CSV for an independent numeric audit and does not accept all edge cases. A separate registration refusal at Km35+700 reports all 32 label positions obstructed, first obstacle `27B8FB7 / AcDbZombieEntity` on layer `8`; it is tracked in `.planning/debug/h566-register-proxy-block.md`.
