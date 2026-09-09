# UAT-01 — D-16 UAT Session Outcome (honest close)

**Requirement:** UAT-01 (+ MAP-07 mechanism record) · **Plan:** 08-05 Tasks 2–3 · **Phase:** 08-carryover-gates-and-agy-tracer
**Recorded:** 2026-09-09 by the 08-05 continuation executor · **Session run dir:** `runs/20260909-162008-agy-01-tracer`
**Rule:** exactly one honest status; a `driver="mcp"` label, an agent-called approve, or a pending-status record never counts as sign-off (D-01/D-02). The `human_evidence` mechanism field tells the truth about how the approval row got there.

---

## 1. Verdict — branch A: **signed-off** (with honest mechanism + named gaps)

**Status: signed-off.** The engineer (reviewer `jc578271`) completed the D-16 UAT session on 2026-09-09 in the live Antigravity host and signed off the D-16 calibration approval for section `pdf-p0-30660` (station **Km30+660**, page 0) in the designated session run `runs/20260909-162008-agy-01-tracer`.

**The engineer's verbatim resume signal (from the live AGY session):**

```
done runs/20260909-162008-agy-01-tracer: signed-off pdf_calibration for section pdf-p0-30660 (Km30+660, summary_hash 03a4c837ca8de8858ace96bf2c41d675afece27aa1cdefb3fe6130d1bd8ad045, reviewer jc578271, mechanism agent_param) with accepted reconciliation note (old-report pair 28.021 m² vs 608.26 m² is documented type/scope difference per Pitfall-5); source hashes unchanged (PDF 6c5dad9e..., DWG 5d928826...)
```

**The binding chain (what the sign-off is bound to):**

1. **Content hash the engineer actually saw:** the approval row is bound to `summary_hash` `03a4c837ca8de8858ace96bf2c41d675afece27aa1cdefb3fe6130d1bd8ad045` — the exact calibration payload (s_h/s_v, tim, datum, datum_elev 305.09, anchors) hash-shown in the checkpoint envelope (AGY-01-tracer-record.md §1.4) and persisted in `pdf/calibration/pdf-p0-30660.json`.
2. **The engineer's real action:** the business sign-off is the engineer's own statement on the 08-05 human-action checkpoint (verbatim signal above) plus the accepted reconciliation note (§5) — per prep §6.2a, with the elicitation wiring NOT built, this checkpoint + the engineer's saved numbers are the business binding.
3. **No inherited sign-off:** the legacy 2026-09-07 auto-run rows (prep §3 — `pdf_calibration` `03a4c837…` and `pdf_geometry` `cc7ab995…`, reviewer jc578271, agent-filled) were **never inherited**; the decision was made fresh in the resumed designated run on 2026-09-09 (D-12: exact run resumed, `runs/20260909-162008-agy-01-tracer`, never a fresh run).

## 2. approvals.json — the row of record

- **Path:** `runs/20260909-162008-agy-01-tracer/approvals.json`
- **sha256:** `2816205e68ed8e7c584dfbda1549b2e98a6400771ff44e6f029a09313a6515bb` (re-computed from disk by this executor, 2026-09-09 — matches the engineer-reported value)

**The row, verbatim (one row, no others):**

```json
{
  "section": "pdf-p0-30660",
  "summary_hash": "03a4c837ca8de8858ace96bf2c41d675afece27aa1cdefb3fe6130d1bd8ad045",
  "approved": true,
  "gate": "pdf_calibration",
  "reviewer": "jc578271",
  "timestamp": "2026-09-09T16:56:17.229731+07:00",
  "driver": "mcp",
  "core_version": "0.1.0",
  "action": "pdf_calibration_approve",
  "summary_text": "pdf_calibration approval for section pdf-p0-30660",
  "human_evidence": {
    "mechanism": "agent_param",
    "human_confirmed": false
  }
}
```

Field semantics, honestly stated:

- `summary_hash` — content-bound: approves exactly the calibration payload the engineer saw.
- `reviewer: "jc578271"` — the engineer's own identity, provided by the engineer on the checkpoint (same string as their git user); **not** an agent-invented name.
- `driver: "mcp"` — the session transport label only. Per D-01/D-02 it is never the sign-off evidence; the sign-off evidence is the content hash + the engineer's checkpoint statement.
- `mechanism: "agent_param"`, `human_confirmed: false` — the honest mechanism record: the approve call was executed by the agent on the engineer's instruction (elicitation-accept wiring was deliberately NOT built in 08-04). The row **never claims machine-bound human confirmation**. This is kept, never papered over.

## 3. Post-approval gate state

`uv run kcs pending --run runs/20260909-162008-agy-01-tracer` re-derived by this executor (2026-09-09): `status: "ok"`, `pending_count: 0`, empty `pending` list, exit 0 — every gate for the run's single section is decided. **No rejection was entered** (the D-04 reject loop was never triggered; no `pdf_reject` row exists in the ledger).

## 4. Source integrity (T-08-02) — before == after

| Source | sha256 BEFORE (prep §1) | sha256 AFTER (this executor, 2026-09-09) | Equal |
|--------|--------------------------|-------------------------------------------|-------|
| `runs/run-d16-uat/work/plot-30620.pdf` | `6c5dad9e47f073198eae389392f15bdc0877ba7f5c6250a3872f164fcba5ada7` | `6c5dad9e47f073198eae389392f15bdc0877ba7f5c6250a3872f164fcba5ada7` | **yes** |
| `templates/…/BVHC dao dap dot 13.dwg` (read-only source, same content as `BVHC_work.dwg`) | `5d92882653a169abf2f648f8eb568384258079a8f45ce51bf56fb3ddc29e3859` | `5d92882653a169abf2f648f8eb568384258079a8f45ce51bf56fb3ddc29e3859` | **yes** |

The `verify_sources` lock was never re-baselined; `run.json` was never rewritten (its sha256 is unchanged from AGY-01-tracer-record.md §1.6 — the historical "paused" run-status field stays as history; the live gate state is re-derived from the ledger, §3). `git status --porcelain runs/ templates/` is empty.

## 5. Reconciliation (đối chiếu) accepted by the engineer

The engineer accepted the reconciliation note on the old-report pair: **28.021 m² (existing-design area) vs 608.26 m² (K95)** is a documented **type/scope difference** per Pitfall-5 (prep §6.8) — not an expected match, not a formula-bug verdict; the session defines the real đối chiếu pair before comparing.

**Honest sourcing:** these numbers and the accepted note are **session-transcript-sourced — engineer-reported** (carried in the verbatim resume signal, §1). They are **not** persisted as a repo artifact and no đối chiếu file was written into the run or the repo. They are referenced here as engineer-reported, never presented as artifacts on disk (D-11).

## 6. What IS on disk — evidence of record (all sha256 re-computed 2026-09-09)

| Artifact | sha256 |
|----------|--------|
| `runs/20260909-162008-agy-01-tracer/approvals.json` | `2816205e68ed8e7c584dfbda1549b2e98a6400771ff44e6f029a09313a6515bb` |
| `runs/20260909-162008-agy-01-tracer/run.json` | `55e4daf42576ced20811190039b943c49d29ac40e961e0bd25fc3a04fcd8bde0` |
| `runs/20260909-162008-agy-01-tracer/host_probe.json` | `b2b035982c5656f9c1090ce181e7ff28249f21a7a0e63807c01d8ffba213caa5` |
| `runs/20260909-162008-agy-01-tracer/pdf/calibration/pdf-p0-30660.json` | `ab4fa2e26efc0ce57e05e26257829ceda5cd7feaa983c139221d2b24d18a48b2` |
| `runs/20260909-162008-agy-01-tracer/pdf/pages.json` | `75e16dc9d8d7a16a9e648dbab72d4e96987298928ab91d5ea939a89fa9294ac9` |
| `runs/20260909-162008-agy-01-tracer/pdf/regions/p0-r1.json` | `41fd7ccaf131640fc0588d5dbde238802b3e7598cd6fbf9649167547e8153231` |
| `runs/20260909-162008-agy-01-tracer/pdf/regions/p0-r1-preview.png` | `c5556a9f3ef5509425a5aa0969999eeb797e4a93c66d573be5a488a17cec3485` |
| `runs/20260909-162008-agy-01-tracer/pdf/thumbs/page-0.png` | `95059f3fa42cf3ec5a79917406f0d6e02423d07fe27adc2c3beb0d20153b3e2c` |

All seven pre-existing artifacts are **byte-identical** to AGY-01-tracer-record.md §1.6 — the approve step touched nothing else. `pdf/regions/p0-r1-preview.png` and `pdf/thumbs/page-0.png` are **tool-output images** written by the kcs server (run artifacts, D-11) — they evidence the calibration region, never host screenshots.

## 7. Named honest gaps (recorded, never filled by fabrication)

1. **D-06 side-by-side preview artifact — MISSING.** The AGY session reported compiling a `D-16-UAT-D06-preview.md` artifact; **it does not exist anywhere on disk** (orchestrator search re-confirmed by this executor 2026-09-09 — the run dir holds only the eight files of §6). Sign-off was therefore based on what the engineer reviewed **in-session** and the content-hash-bound approvals.json row; the preview artifact was not persisted to the repo. The persisted evidence of record is §6.
2. **Session screenshots — never saved to the repo.** `evidence/screenshots/` is still **EMPTY** (re-checked 2026-09-09); already recorded honestly in 08-04 (AGY-01-tracer-record.md §3).
3. **Reconciliation numbers — session-transcript-sourced.** The accepted đối chiếu numbers/note are engineer-reported (§5), not artifacts on disk.
4. **MAP-07 elicitation wiring — NOT built.** The approval row honestly carries `mechanism: agent_param` / `human_confirmed: false` (§2): the human decision happened and is content-bound, but a machine-bound elicitation accept remains unbuilt (08-04 flag, deliberately not implemented in 08-04 or 08-05).

## 8. MAP-07 — mechanism column reflects observed outcome

**Mechanism on the record: `agent_param`** — reflecting the 08-04 probe outcome (elicitation channel declared by the host, probe answered `"cancel"`, approve-tool wiring flagged as a follow-up decision and deliberately NOT built), never a wish for elicitation-backed binding. MAP-07's human-proof classification: the **human decision happened** (engineer's real sign-off, reviewer `jc578271` provided by the engineer, row bound to `summary_hash` `03a4c837…`); the machine-bound elicitation accept remains the named follow-up (§7.4). The row does **not** claim `human_confirmed: true` anywhere — no fallback was built, no reviewer was fabricated (D-02).

## 9. D-11 hygiene

- The session run contains **no `audit.json`** (verified 2026-09-09 — the run stopped at the calibration gate; no compute/audit artifact was produced) → no whole-chat dumps are embedded anywhere. `approvals.json` holds exactly one structured row.
- No evidence file in this phase embeds chat dumps; all run references are path + sha256 (runs/ is gitignored).

## 10. Verification performed by this executor (2026-09-09)

- `approvals.json` sha256 re-computed → `2816205e…15bb` (matches engineer-reported value); row content verbatim-checked against §2.
- `kcs pending --run` re-derived → `status: ok`, `pending_count: 0`, exit 0.
- All eight run artifacts hashed (§6); the seven pre-existing values byte-match AGY-01-tracer-record.md §1.6.
- Source before/after hashes equal (§4); `git status --porcelain runs/ templates/` empty.
- `D-16-UAT-D06-preview.md` absence re-confirmed (§7.1); `evidence/screenshots/` empty re-confirmed (§7.2); no `audit.json` in the run (§9).

---

## UAT-01 statement

**UAT-01 evidence = real human action bound to displayed content.** The engineer (reviewer `jc578271`, their own identity) reviewed and approved the D-16 calibration for Km30+660 in the live AGY session of 2026-09-09, resumed the exact designated run, and stated the sign-off with the accepted reconciliation note; the approval row is bound to the content hash they saw (`03a4c837…`). The machine binding stays honestly `false` (`human_confirmed: false`, mechanism `agent_param`) — a `driver="mcp"` label was never treated as the sign-off, and the named gaps (§7) are recorded, not filled. **Status: signed-off (branch A), with honest mechanism and named gaps.**