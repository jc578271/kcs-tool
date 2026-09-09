# D-16 agent HOLD — 2026-09-09T13:16:37Z

User asked the agent to decide station identity and line roles (`hãy tự đưa ra quyết định cho tôi`).
This is an **agent HOLD**, not a human geometry sign-off, not MAP-07 confirmation, not UAT-01 complete.

## Decision

**HOLD.** Do not propose geometry. Do not `--approve-geometry`. Do not compute areas/volumes from this stamp.

Named missing pieces (ROADMAP SC3 / D-02 / D-07 / D-09 / D-13):

1. **Station identity** — `Km30+660` on `pdf-p0-30660` is agent-supplied (07-UAT: auto id was None/range, then `--station Km30+660`). Page text has no `Km30+660`. CAD has real `Km: 30+660.00` TEXT handles (`14997A`, `16FF84` in `BVHC_cc.dxf`) but **no verified stamp ↔ viewport ↔ handle binding**. Crop `runs/run-d16-uat/work/lbl_r1c1.png` reads `Cọc:31-4` / `Km:31+080.00` — conflicting lead, not an assigned alternate station.
2. **Calibration axes** — page text direction is `(0,1)` (rotated 90°). Offset runs along page Y; elevation along page X. Stored cal assigns page-horizontal 115.75 → 10.77 m offset and page-vertical 30.12 → 2.80 m elevation. Historical UAT (`f3f810f`) admits the far H anchor was built from assumed isotropy `s_h := s_v`, not measured 10.77 endpoints.
3. **Line roles** — color is not a role (D-09). Longest-by-color candidates in the earlier annotated PNGs are **invalid**: `d1812`/`d1995`/`d122`/`d203`/`d1601` concatenate unsupported bridges; `d1889` follows raw segments but doubles trace length. Historical picks `d1884` existing / `d1779` design / `d1893` closure have `layer=null`. Census layer names (`DP-TN-DuongTuNhien`, `DP-TN-DuongThietKe`, `8 Dap K98`) are leads, not this-stamp assignments.
4. **Đối chiếu numbers** — 28.021 vs 608.26 m² remains type/scope (Pitfall-5), not a match. No geometry → no area from this walk. Golden `608.26` at metres `30660` is the K95 sample for a **full** section, not this stamp.

## What was not done

- No `summaries/` written.
- No geometry token in `approvals.json` (still one calibration-only row, `agent_param` / `human_confirmed: false`).
- Source hashes unchanged: PDF `6c5dad9e47f07319…`, DWG `5d92882653a169ab…`.
- Ledger sha256 still `2816205e68ed8e7c…`.

## MAP-07 Branch A

Approve rows stay supporting evidence only. This HOLD does not close UAT-01 or MAP-07.
