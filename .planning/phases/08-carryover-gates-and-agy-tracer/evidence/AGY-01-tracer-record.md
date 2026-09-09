# AGY-01 — Live Antigravity Tracer Session Evidence Record

**Requirement:** AGY-01 (+ MAP-07, A1/A2 observation) · **Plan:** 08-04 Task 3 · **Phase:** 08-carryover-gates-and-agy-tracer
**Recorded:** 2026-09-09 · **Session run dir:** `runs/20260909-162008-agy-01-tracer`
**Rule:** This record indexes ONLY real artifacts (D-11). Agent-written summaries and `driver="mcp"` labels are not proof. `runs/` is gitignored, so every entry is a path + sha256 reference, never an embedded chat or audit payload.

---

## 1. Host evidence (AGY-originated artifacts)

Everything in this section comes from the live Antigravity host session driven by the human engineer on 2026-09-09, per `evidence/AGY-session-checklist.md`.

### 1.1 Host identification

| Field | Value |
|-------|-------|
| Host | Antigravity (installed on this machine; configured via `C:/Users/ngleh/.gemini/config/mcp_config.json`) |
| Session date | 2026-09-09 |
| Session run dir | `runs/20260909-162008-agy-01-tracer` (label `agy-01-tracer`, created 2026-09-09T16:20:08.676329+07:00) |
| AGY build/version | **Not captured** — the engineer's session report did not state the host build string. Honest gap; the tool-side artifacts below are the evidence of record. |
| Host connection | `kcs` server shown connected via `/mcp`; kcs tools kept in **Ask mode** for the whole session — no `mcp(kcs/*)` allow rule was added (T-08-04) |

### 1.2 Live tool count shown by the host

**38** — the host's `/mcp` tool list showed 38 tools, and all three new tools (`host_probe`, `pdf_reject`, `pending`) were discovered. Recorded from the session report, not asserted from stale 24/35 notes.

### 1.3 D-09 tool sequence as executed in the host (engineer's verbatim report)

`pending` (pending_count 0) → `start` → `check` (source SHA256 matched) → `pdf_pages` (page 0: 612.0×792.0, 1078 words) → `pdf_regions` (rect `"32,42.1,198.2,271.3"` → p0-r1 + preview PNG) → `pdf_calibration_propose` (section `"30660"` / station `"Km30+660"`, anchors proposed) → `host_probe` → `pending` (status `"paused"`, pending_count 1). The tracer **stopped at the calibration checkpoint** as scripted; no geometry step, no quantity computation, no approval by the agent (D-09/D-03).

### 1.4 Checkpoint-stop envelope snapshot (engineer's verbatim transcription of the screen)

```json
{
  "status": "paused",
  "pending": [
    {
      "gate": "pdf_calibration",
      "section_id": "pdf-p0-30660",
      "artifact": "D:\\cty566\\kcs-tool\\runs\\20260909-162008-agy-01-tracer\\pdf\\calibration\\pdf-p0-30660.json",
      "action": "approve or reject"
    }
  ],
  "checkpoints": [
    {
      "gate": "pdf_calibration",
      "action": "approve",
      "section_id": "pdf-p0-30660",
      "summary": "calibration proposal for section pdf-p0-30660 (s_h=0.09304535637149028077753779698, s_v=0.09296148738379814077025232404); --section 30660 normalized to the derived section id pdf-p0-30660 (G-07-4)",
      "payload_hash": "03a4c837ca8de8858ace96bf2c41d675afece27aa1cdefb3fe6130d1bd8ad045"
    }
  ]
}
```

Cross-check on disk: the same s_h/s_v values and section id are in the persisted calibration artifact `runs/20260909-162008-agy-01-tracer/pdf/calibration/pdf-p0-30660.json` (sha256 below), and re-running `uv run kcs pending --run runs/20260909-162008-agy-01-tracer` on 2026-09-09 re-derived the same awaiting state (status `paused`, pending_count 1, same gate/section/artifact/action; exit 2 per the check contract). The re-derivation is a persisted-artifact read, not a host screenshot — it proves the gate is still open, nothing more.

### 1.5 host_probe.json — by reference (MAP-07, T-08-01)

- **Path:** `runs/20260909-162008-agy-01-tracer/host_probe.json`
- **sha256:** `b2b035982c5656f9c1090ce181e7ff28249f21a7a0e63807c01d8ffba213caa5`
- **Verbatim content:**

```json
{
  "at": "2026-09-09T16:21:16.179278+07:00",
  "elicitation": "cancel",
  "client": {
    "declared_by_client": true
  }
}
```

Observation, verbatim semantics: the AGY host **declares** elicitation support (`declared_by_client: true`), the elicitation call was **received by the host**, and it was **answered "cancel"**. No error, no absence, no traceback.

### 1.6 Session run artifact index (all hashes re-computed from disk by this executor on 2026-09-09)

| Artifact | sha256 |
|----------|--------|
| `runs/20260909-162008-agy-01-tracer/run.json` | `55e4daf42576ced20811190039b943c49d29ac40e961e0bd25fc3a04fcd8bde0` |
| `runs/20260909-162008-agy-01-tracer/host_probe.json` | `b2b035982c5656f9c1090ce181e7ff28249f21a7a0e63807c01d8ffba213caa5` |
| `runs/20260909-162008-agy-01-tracer/pdf/calibration/pdf-p0-30660.json` | `ab4fa2e26efc0ce57e05e26257829ceda5cd7feaa983c139221d2b24d18a48b2` |
| `runs/20260909-162008-agy-01-tracer/pdf/pages.json` | `75e16dc9d8d7a16a9e648dbab72d4e96987298928ab91d5ea939a89fa9294ac9` |
| `runs/20260909-162008-agy-01-tracer/pdf/regions/p0-r1.json` | `41fd7ccaf131640fc0588d5dbde238802b3e7598cd6fbf9649167547e8153231` |
| `runs/20260909-162008-agy-01-tracer/pdf/regions/p0-r1-preview.png` | `c5556a9f3ef5509425a5aa0969999eeb797e4a93c66d573be5a488a17cec3485` |
| `runs/20260909-162008-agy-01-tracer/pdf/thumbs/page-0.png` | `95059f3fa42cf3ec5a79917406f0d6e02423d07fe27adc2c3beb0d20153b3e2c` |

All seven re-computed values match the hashes reported by the engineer in the checkpoint resume signal.

### 1.7 Session input (recorded, gitignored)

`runs/run-d16-uat/work/plot-30620.pdf` — sha256 `6c5dad9e47f073198eae389392f15bdc0877ba7f5c6250a3872f164fcba5ada7` (matches the checklist §1 record and `run.json` sources). The session's `check` step re-verified this hash and the run was **not** locked — source unchanged (D-12).

### 1.8 Vietnamese integrity check

- The calibration artifact records station `original: "Km30+660"` (canonical `30660`) — intact, no mojibake in the persisted JSON.
- Engineer's report: the checkpoint envelope rendered `Km30+660` and Vietnamese paths **intact on screen, no mojibake**.

---

## 2. Local transport smoke (NOT host evidence)

`scripts/mcp_stdio_smoke.py` is a standalone stdio client — it proves the transport wiring only and is **never** a substitute for host evidence (D-11/CARRY-02).

| Field | Value |
|-------|-------|
| Command | `uv run python scripts/mcp_stdio_smoke.py` |
| Last run by | This executor (agent), 2026-09-09 16:33:04 local |
| server_info | `{"name": "kcs", "version": "1.29.1"}` |
| tool_count | **38** |
| New tools in the live stdio list | `host_probe`, `pdf_reject`, `pending` — all three present |

The stdio smoke count (38) matches the host's count (38) — that is a consistency check, not evidence that a host ran the tracer. The host evidence is section 1.

---

## 3. Screenshot index — DOCUMENTED GAP (empty directory)

`.planning/phases/08-carryover-gates-and-agy-tracer/evidence/screenshots/` is **EMPTY**. The host's screenshots were not saved into the repo during the session. Recorded honestly per D-02/D-11: a documented gap is valid evidence, and fabricating screenshots is not.

| Checklist milestone | Expected shot | Status |
|---------------------|---------------|--------|
| S1 `/mcp` connection + tool list | 38-tool list | **Not captured** |
| S2 Ask-mode permission card (A2) | Card display detail | **Not captured** |
| S3 Checkpoint envelope + next actions | Envelope with next actions | **Not captured** (envelope content evidenced by §1.4 transcription + on-disk artifacts) |
| S4 host_probe elicitation form/error | Form or error text | **Not captured** (outcome evidenced by §1.5 host_probe.json) |
| S5 Human action in session | Any human click | **Not captured** |

Not screenshots: `pdf/regions/p0-r1-preview.png` and `pdf/thumbs/page-0.png` are **tool-output images** written by the kcs server during the session — they are run artifacts (hashed in §1.6), never host screenshots, and must not be presented as such (D-11).

---

## 4. MAP-07 branch outcome

**Observed branch: elicitation channel present — follow-up wiring decision flagged, NOT built here.**

- This Antigravity build **declares** elicitation support and the `host_probe` elicitation call round-tripped (received, answered `"cancel"`) — it did not error, and it was not `not_probed`. This **settles RESEARCH A1 for this host**: the live probe, not the gemini-cli OSS assumption, is the gate, and the observed outcome differs from the "no elicitation" inference.
- Per the plan's branch contract: because the channel is present, **approve-tool elicitation wiring via the `official_provenance(human_evidence=...)` seam becomes possible and is flagged as a FOLLOW-UP decision for the orchestrator.** It is deliberately not built in this phase (08-04 prohibition; no fallback mechanism of any kind was added to `src/`).
- The answer `"cancel"` is **not a confirmation**: no `human_confirmed=True` was derived anywhere, and MAP-07's human-proof classification for UAT approval **remains `human_needed`** until (a) the follow-up wiring decision is made and (b) a human actually accepts through the wired elicitation path. A "cancel" can never license an official approval (D-02, T-08-01).

## 5. A2 observation update

**A2 remains unverified.** The engineer's session report did not include what the Ask-mode permission card displayed (whether tool call parameters were visible). Recorded as an honest gap; the assumption stays unverified and is not claimed either way.

## 6. D-12 resume note (how to resume this exact run later)

- List awaiting gates: `uv run kcs pending --run runs/20260909-162008-agy-01-tracer` → currently `status: paused`, `pending_count: 1`, gate `pdf_calibration`, section `pdf-p0-30660`, action `approve or reject` (exit 2 per the check contract; verified 2026-09-09).
- Source hashes re-verify before anything else: the run's only source `runs/run-d16-uat/work/plot-30620.pdf` (sha256 `6c5dad9e47f073198eae389392f15bdc0877ba7f5c6250a3872f164fcba5ada7`) is unchanged, so the run is **not** locked and the calibration proposal remains valid.
- Resuming continues the **same run** the user specifies — reopening the session is never itself an approval, and an unchanged source is never re-baselined (D-12).

## 7. Verification performed by this executor

- All seven run-artifact sha256 values re-computed from disk (§1.6) — all match the session-reported values.
- Every file path referenced in this record was confirmed to exist on 2026-09-09 (`run.json`, `host_probe.json`, `pdf/calibration/pdf-p0-30660.json`, `pdf/pages.json`, `pdf/regions/p0-r1.json`, `pdf/regions/p0-r1-preview.png`, `pdf/thumbs/page-0.png`, `runs/run-d16-uat/work/plot-30620.pdf`).
- `uv run kcs pending --run` re-derived the awaiting gate (§6) — read-only; sources unchanged, run not locked.
- `git diff --stat src/` for this plan's Task 3 is empty — no local fallback mechanism was added anywhere in `src/` by this task.