# AGY vector E2E — run record or named gap

**Plan:** 13-07 Task 2 (phase 13-independent-acceptance-and-agy-e2e)
**Recorded:** 2026-09-20
**Gate:** blocking-human
**Requirements:** AGY-02, RUN-02, EVAL-03
**Decisions executed:** D-05, D-06, D-07, D-08, D-14, D-15

## Verdict up front

**The live AGY vector walk did not happen.** No Phase 13 vector run was driven in AGY,
so this file contains **no vector run id**, **no host screenshots** and **no CLI parity
table for a vector case**. Those are recorded as named gaps in sections 3, 4 and 5,
with the exact missing input and the unblock path for each.

What **was** produced, and is real: a **host-log extract run against a real AGY
conversation store** (section 2), the live `ocr_status` probe (Task 3), and a complete
EVAL-03 check (section 6). The real extract is not a Phase 13 vector run and is not
presented as one.

Two hard rules held throughout: a raster twin / PNG render is not the scan case
(D-06), and a unit test or an in-process MCP client is **not** AGY-02 evidence. No
test, no stdio smoke and no tool-preview PNG is cited anywhere below as host evidence.

---

## 1. Vector source — D-01 named none

`evidence/D-01-sources.md` records the engineer's D-01 answer verbatim as `none`: no
independent vector hold-out and no real clear scan was designated, and no KM122 file
was offered as hold-out. The KM122 set therefore stays **role development** per
`DEV-SET.md` and is never a scoring sample.

Task 2's precondition allows a development-labelled KM122 work copy when D-01 named
none. **No such run was started**, so no development-labelled vector E2E exists
either. `kcs eval --designate` was not run and no source was hashed into a vector
catalogue.

**Named gap `no_vector_run`.** Missing input: an AGY-driven vector case. Unblock: run
Task 1's MCP reload, then drive source → propose → reject/edit → approve → takeoff →
Excel/PDF + audit in AGY per `GEMINI.md`, on the D-01 sample if one exists or on a
KM122 work copy explicitly labelled `development`.

---

## 2. Real host-log extract — the part that WAS run

The one host-evidence mechanism the plan can exercise without a live session is the
read-only extract of the host's own call record. It was run against a **real**
conversation store.

**Command actually run:**

```
PYTHONUTF8=1 uv run kcs eval --run runs/20260909-162008-agy-01-tracer \
  --host-log \
  --db runs/20260909-162008-agy-01-tracer/eval/agy-conversation-5d380689-e1e5-48b9-9725-9130101c5668.db
```

| Fact | Value |
|------|-------|
| Source conversation store | `C:\Users\ngleh\.gemini\antigravity-cli\conversations\5d380689-e1e5-48b9-9725-9130101c5668.db` (1,695,744 B) |
| Copy read by the extract | `runs/20260909-162008-agy-01-tracer/eval/agy-conversation-5d380689-e1e5-48b9-9725-9130101c5668.db` |
| `db_sha256` (recorded inside the artefact) | `022fe4886184b0a58ffb11dbcfa70e0d97a754adf1823d33136b2a6b0d15833c` |
| `extraction_kind` | `printable_string_not_schema_stable` |
| Rows | **16** |
| Artefact (run-local, gitignored) | `runs/20260909-162008-agy-01-tracer/eval/host_log.json` |
| Artefact (git-visible copy) | `evidence/AGY-host-log-5d380689.json`, size 3,592 B |
| sha256 of the extract | `18c97e1632d2d4920d4937d596b65b709b6c5e76a362badfb23040ec39c3b2aa` |

The store was opened through a `sqlite3` `mode=ro` URI, so the host's bytes are
unchanged by the read.

**What the host recorded** (`idx` → tool):

| `idx` | Tool | Arguments summary |
|-------|------|-------------------|
| 64, 65 | `pending` | run `20260907-142247-d16-uat-20260907-post0709` |
| 70, 71 | `start` | label `agy-01-tracer`, sources `runs/run-d16-uat/work/plot-30620.pdf` |
| 74, 75 | `check` | run `20260909-162008-agy-01-tracer` |
| 90, 91 | `pdf_pages` | run + source `plot-30620.pdf` |
| 103 (×2) | `pdf_regions` | page 0, rect `32,42.1,198.2,271.3` |
| 117 | `pdf_calibration_propose` | section `30660`, station `Km30+660`, tim/datum and datum_elev `305.09` |
| 120, 121 | `host_probe` | run `20260909-162008-agy-01-tracer` |
| 126, 127 | `pending` | run `20260909-162008-agy-01-tracer` |

**Which session this is, stated precisely.** The `start` call in this conversation
passed `label=agy-01-tracer` and its returned envelope names the run directory
`runs\20260909-162008-agy-01-tracer`. This is the **Phase 08 AGY tracer session of
2026-09-09** — an earthwork tracer that stopped at the calibration checkpoint. It is
**not** a Phase 13 vector case and **not** a culvert run. It is cited because it is a
real AGY conversation store holding real `kcs` MCP calls, which is the input the
extract needed; it is not offered as vector coverage.

### 2a. Named finding — every `envelope` is `null`, and the cause is exact

All 16 rows carry `"envelope": null`. This is a real limitation observed on a real
store, not a test artefact.

- **Error.** `extract_host_log` builds the envelope from
  `objects[position + 1]` when that object has a `status` key
  (`src/kcs_core/eval.py`, `_json_objects` / `extract_host_log`). In this host's
  payload the protobuf blob re-encodes `Arguments` as a **string** between the call
  object and the returned envelope, so the object directly after the call object is
  the re-encoded arguments (`{"label": ..., "sources": [...]}`), which has no
  `status` — and the envelope one object further along is never examined.
- **Evidence the envelope is genuinely present in the payload.** In the sibling
  conversation `1d0e09f3-6ccc-4ca5-927f-6a61aedbfd34.db`, step 76 (a
  `pdf_calibration_approve` call on the same run) carries, verbatim:
  `{"status": "ok", "data": null, "artifacts": ["runs\\20260909-162008-agy-01-tracer\\approvals.json"], "checkpoints": [], "errors": []}`.
  So the host does log the returned envelope; the extractor is not finding it.
- **Impact.** The host-log half of the D-08 parity input is incomplete: `parity_table`
  compares `status/data/errors/checkpoints` per step, and a `null` envelope has none
  of them. Any parity table built from this extract would compare a CLI envelope
  against nothing and would report a divergence that is an artefact of the extract,
  not a driver disagreement.
- **Fix candidate.** Scan forward for the next printable object carrying a `status`
  key instead of inspecting only `position + 1`.
- **Retest.** Not run. **No `src/` change was made in this plan**, deliberately: the
  plan requires EVAL-03/AGY-02 work to stop for D-15 before any source change, and
  this is a source change with an acceptance consequence. It is presented here as
  error / impact / fix / retest for the engineer to decide, exactly as D-14/D-15
  require.

---

## 3. Screenshots — five named gaps, no reconstruction

`evidence/screenshots/vector/` exists and holds only `.gitkeep`. **No image file was
created, copied, relabelled or reconstructed.** A tool-preview PNG is not a host
screenshot, and none was promoted to one.

| S-mark | Milestone | Status |
|--------|-----------|--------|
| S1 | `/mcp` reload showing `kcs` connected + the live tool list | **NAMED GAP** — no session was opened |
| S2 | Ask-mode permission card for one `kcs` call (RESEARCH A2) | **NAMED GAP** |
| S3 | The stop/wait checkpoint envelope with `next actions`, Vietnamese text rendered | **NAMED GAP** |
| S4 | The elicitation form (or the verbatim error / its absence) | **NAMED GAP** |
| S5 | The human's approve/reject action | **NAMED GAP** |

**Missing input for all five:** a human at the AGY host driving the case and capturing
the screen. **Unblock:** the Phase 08 checklist's S1–S5 procedure
(`08-carryover-gates-and-agy-tracer/evidence/AGY-session-checklist.md` §4), applied to
the vector case, with the images stored here as `S1..S5`.

---

## 4. CLI parity table — named gap

**No parity table is quoted, and none was fabricated.**

**Named gap `no_parity_table`.** D-08 compares **the same run's** two recorded step
lists, `run/eval/cli_steps.json` and `run/eval/mcp_steps.json`, step by step, and names
the first diverging step. Neither list exists for a Phase 13 vector case, because the
MCP side is the AGY session that did not happen.

Building the lists from what is on hand would not produce a D-08 table, and was
deliberately **not** done: the only real host log reachable (section 2) is a 2026-09-09
earthwork session whose MCP-side envelopes are all `null` (section 2a), so the table
would report a divergence created by the extract gap while appearing to be a driver
disagreement. That is precisely the "make two results look alike / accept a divergent
result" failure D-08 forbids in the other direction, and it would be worse than an
honest gap.

No replay was run either. A replay that re-ran commands could mint a second approval,
which RUN-02 forbids, so `kcs eval --parity-table` was left unrun rather than pointed
at an empty or mismatched pair.

**Unblock:** drive the vector case in AGY, record each command on both drivers as it
happens, then run `kcs eval --run <vector run> --parity-table` at the end of the case
(D-08).

---

## 5. Run ids

| Case | Run id |
|------|--------|
| Vector | **not minted** — named gap `no_vector_run` |
| Scan | see `AGY-scan.md` — named gap `no_independent_scan` |

The two ids cannot collide because neither exists. The vector case is **not** covered
by the extract in section 2, and the scan case is **not** covered by anything here
(D-06: a passing vector case must never cover a missing scan case).

---

## 6. EVAL-03 cell

**Status: `not_measured`.**

EVAL-03 is the conjunction of three existing legs and nothing else
(`kcs_core.eval.unresolved_critical`, 13-04): the reference set must be **closed** via
the existing `culvert_reconcile.verify_reference`, `culvert_output.official_blockers`
must be **empty**, and a **current** `culvert_release` token must hash the staged set.

Direct check on this machine:

| Check | Result |
|-------|--------|
| Any culvert run under `runs/` | **none** — no `run/culvert/` directory exists |
| Any `reference.json` under `runs/` | **none** — no closed reference set |
| Any `staging/*/export.json` under `runs/` | **none** — no staged export set |
| `verify_reference` called | **no** — there is no closed set to verify |

`verify_reference` was **not** called, and no number was recomputed. A matching total
is never enough, and no total is claimed here. The blocking decision is **CARRY-04**:
the KM122 culvert set is not an approved reference and its conflicts are unresolved,
so no OFFICIAL set exists to verify. EVAL-03 therefore stays `not_measured`, never a
totals-only pass.

`verify_reference` was not reimplemented and no second verification path was created.

---

## 7. Requirement labels after this file

| Requirement | Label | Why |
|-------------|-------|-----|
| AGY-02 | `pending_host_evidence` | the live vector walk, its screenshots and its parity table are named gaps; only the real host-log extract exists |
| RUN-02 | `pending_host_evidence` | run-level step-by-step parity was not produced; the per-op parity machinery is 13-04/13-05's and is not a substitute |
| EVAL-03 | `not_measured` | no closed reference, no staged set, CARRY-04 unresolved |

**AGY-02 is not closed by this file.** No unit test, no in-process MCP client and no
stdio smoke is cited as AGY-02 evidence, and the host-log extract is labelled as a
Phase 08 session, not as vector coverage.
