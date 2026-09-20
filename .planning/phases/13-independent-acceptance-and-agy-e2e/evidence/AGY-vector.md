# AGY vector E2E — run record or named gap

**Plan:** 13-11 Task 3 (phase 13-independent-acceptance-and-agy-e2e)
**Recorded:** 2026-09-20
**Gate:** blocking-human
**Requirements:** AGY-02, RUN-02, EVAL-03
**Decisions executed:** D-05, D-06, D-07, D-08, D-14, D-15

## Verdict up front

**The live AGY vector walk was not driven in this session.**
Gap token: `this_session_vector: no_vector_run`.

This session contains **no vector run id**, **no host screenshots** and **no CLI parity table for a vector case**. Those are recorded as named gaps with the exact missing input and unblock path.

What **was** produced and verified:
- The read-only host-log extract from `evidence/AGY-host-log-5d380689.json` has **15 rows**, all 15 `envelope: null` (quoting exact `n_rows` from the artefact as the authority; 13-07 prose noted 16, but the file has 15).
- Parity diverging_step: `none` (no parity table built; replay must not mint a new approve token).
- Screenshots S1–S5 are named gaps: a tool-preview PNG gets a preview label and does not satisfy S1–S5; missing screenshots are named, not reconstructed.

---

## 1. Vector source and session run id

`this_session_vector: no_vector_run`

`evidence/D-01-sources.md` recorded D-01 as `none`: no independent vector hold-out was designated. In this session, no AGY-driven vector run was executed.

**Named gap `no_vector_run`.** Missing input: an AGY-driven vector case. Unblock: drive source → propose → reject/edit → approve → takeoff → Excel/PDF + audit in AGY per `GEMINI.md`.

---

## 2. Host-log extract authority

The git-visible copy `evidence/AGY-host-log-5d380689.json` (sha256 `18c97e1632d2d4920d4937d596b65b709b6c5e76a362badfb23040ec39c3b2aa`) was extracted from the Phase 08 earthwork tracer session `5d380689-e1e5-48b9-9725-9130101c5668.db`.

- **Row count:** **15 rows** (all 15 carry `"envelope": null`). The artefact is the authority (13-07 prose mentioned 16, but `evidence/AGY-host-log-5d380689.json` has exactly 15 rows).
- Under D-15, `apply-scan` was decided in `evidence/D-15-envelope.md` and implemented in `extract_host_log` (Phase 13-11 Task 2), enabling future extracts to locate envelopes past re-encoded argument blobs.

---

## 3. Host screenshots — five named gaps

`evidence/screenshots/vector/` holds `.gitkeep` only. No real host captures exist for this session.

| S-mark | Milestone | Status |
|--------|-----------|--------|
| S1 | `/mcp` reload showing `kcs` connected + live tool list | **NAMED GAP** — not captured |
| S2 | Ask-mode permission card for `kcs` call | **NAMED GAP** — not captured |
| S3 | Stop/wait checkpoint envelope with next actions rendered | **NAMED GAP** — not captured |
| S4 | Elicitation form rendered | **NAMED GAP** — not captured |
| S5 | Human approve/reject action | **NAMED GAP** — not captured |

**Rule:** Screenshots must be real host captures. A tool-preview PNG gets a preview label and does not satisfy S1–S5. Missing screenshots are named, not reconstructed.

---

## 4. CLI parity table and replay rule

- **Parity table:** `no_parity_table`
- **Diverging step:** `none`

**Rule:** Replay must not mint a new human approve token. Since no vector run was driven, `kcs eval --parity-table` was not run on a synthetic run.

---

## 5. Run ids summary

| Case | Value |
|------|-------|
| Vector run id | `this_session_vector: no_vector_run` |
| Scan run id | `this_session_scan: no_independent_scan` (see `AGY-scan.md`) |

---

## 6. Requirement labels

| Requirement | Label | Why |
|-------------|-------|-----|
| AGY-02 | `pending_host_evidence` | Vector walk, screenshots, and parity table remain named gaps |
| RUN-02 | `pending_host_evidence` | Case-level parity table not run |
| EVAL-03 | `not_measured` | No closed reference set (CARRY-04) |
