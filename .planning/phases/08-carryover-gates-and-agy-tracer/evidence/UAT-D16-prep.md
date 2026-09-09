# UAT D-16 Preparation — D-05 Identity/Coverage Report + Session Plan

**Requirement:** UAT-01 (+ BASE-01 prep, MAP-07) · **Plan:** 08-05 Task 1 · **Phase:** 08-carryover-gates-and-agy-tracer
**Recorded:** 2026-09-09 by the 08-05 executor · **Method:** read-only inspection (hashlib, `kcs pending` re-derivation); no run state mutated, no source touched.
**Rule (D-05):** historical artifacts are reused ONLY after identity/coverage checks. Old sign-off is never inherited. Missing leads produce fresh artifacts from a work copy via AutoCAD MCP — never fabrication.

---

## 1. Identity and hash record (all re-computed from disk 2026-09-09)

| Lead | Exists | Size (B) | mtime (UTC) | sha256 |
|------|--------|----------|-------------|--------|
| `runs/run-d16-uat/work/BVHC_work.dwg` | yes | 16,834,720 | 2026-09-06T10:44:11Z | `5d92882653a169abf2f648f8eb568384258079a8f45ce51bf56fb3ddc29e3859` |
| `runs/run-d16-uat/work/plot-30620.pdf` | yes | 693,072 | 2026-09-06T15:01:38Z | `6c5dad9e47f073198eae389392f15bdc0877ba7f5c6250a3872f164fcba5ada7` |
| `runs/20260907-142247-d16-uat-20260907-post0709/work/plot-30620.png` | yes | 347,340 | 2026-09-07T07:22:53Z | `470e16939d2b995ed6d1de2d52ccb79dc63de2b62ad82f6d26192c1397946137` |
| `runs/20260907-142247-d16-uat-20260907-post0709/pdf/calibration/pdf-p0-30660.json` | yes | 1,027 | 2026-09-07T07:23:13Z | `21bbb7a3804c45b9ba4fa339304f32cdf7257cf0db63595642445352f94f585e` |

**Read-only source before-hash (D-05, for the session's after-check):**

| Source | Exists | Size (B) | mtime (UTC) | sha256 (BEFORE) |
|--------|--------|----------|-------------|-----------------|
| `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/02 Ban ve hoan cong/BVHC dao dap dot 13.dwg` | yes | 16,834,720 | 2026-05-05T20:34:56Z | `5d92882653a169abf2f648f8eb568384258079a8f45ce51bf56fb3ddc29e3859` |

**Key identity fact:** the work copy `BVHC_work.dwg` is **byte-identical to the read-only source DWG** (same sha256 `5d928826…`) — a straight copy that AutoCAD never wrote. This matches the historical `runs/run-d16-uat/work/source_sha256.txt` record (`5d928826…`) byte for byte.

## 2. Station identity — decided from CONTENT, never from the filename (D-07)

**The filename `plot-30620.pdf` is NOT identity evidence.** The "30620" in the name is a plot-command artifact. Identity was decided from the artifact contents:

- The calibration artifact `pdf-p0-30660.json` records `section: "pdf-p0-30660"`, `station: {original: "Km30+660", metres: "30660", canonical_id: "30660"}` — **the recorded station is Km30+660, page 0**.
- The run manifest beside it (`runs/20260907-142247-d16-uat-20260907-post0709/run.json`, schema_version 1, status `active`) binds exactly one source: `D:\cty566\kcs-tool\runs\run-d16-uat\work\plot-30620.pdf`, size 693,072, sha256 `6c5dad9e…` — **equal to the current on-disk hash** → the run's source is unchanged, the verify_sources lock was never re-baselined, and `kcs pending --run` on that run re-derives `status: ok` (read-only check, 2026-09-09).
- `sections.json` in the same run lists exactly one section `pdf-p0-30660` (station Km30+660, excluded false).

**Calibration content recorded in the artifact (proposal values, NOT approved numbers):**

| Field | Value |
|-------|-------|
| h_anchors | [153.5, 149.04], [37.75, 149.04] (2 present) |
| v_anchors | [153.12, 149.04], [153.0, 179.16] (2 present) |
| real_distance / real_delta | 10.77 / 2.80 |
| tim / datum | [153.5, 149.04] / [153.5, 149.04]; datum_elev 305.09 |
| s_h / s_v | 0.09304535637149028077753779698 / 0.09296148738379814077025232404 (positive Decimals) |
| page_space | 612.0 × 792.0 |

**Pre-CR-01 note:** this artifact was written 2026-09-07, before the Phase 08 calibration fail-closed fixes landed (2026-09-09). Its schema shape (12 calibration keys) is identical to today's, its scales are positive Decimals, anchors/tim/datum are present. **Its values would still derive today — proven, not assumed:** the 08-04 live AGY tracer run (`runs/20260909-162008-agy-01-tracer`) bound to the SAME PDF source (same sha256 `6c5dad9e…`) and re-derived calibration on current code with **identical** s_h, s_v, tim and datum_elev (executor cross-check 2026-09-09: all four values byte-equal between the two artifacts).

## 3. Legacy approval contamination (why old rows are never inherited)

`runs/20260907-142247-d16-uat-20260907-post0709/approvals.json` holds 2 legacy rows: `pdf_calibration` (hash `03a4c837…`) and `pdf_geometry` (hash `cc7ab995…`), both `approved: true`, reviewer `jc578271`, driver `cli` (auto-run, 2026-09-07). Per D-01/D-02 and the v1.0 carryover blocker CARRY-01 these are **agent-filled auto-run rows, not human sign-off**. They stay in the ledger as history; the UAT session re-decides every gate from its own human decisions and inherits neither approval nor reviewer from them.

## 4. Coverage verdict per lead (D-05: reusable / gap / missing)

| Lead | Verdict | Basis |
|------|---------|-------|
| `BVHC_work.dwg` | **reusable** | Byte-identical work copy of the read-only source — same DWG content, same section set; serves as the D-06 reference drawing (AC1021; parse goes through AutoCAD host, never ezdxf). |
| `plot-30620.pdf` | **reusable** | Content identity confirmed (Km30+660, page 0) via calibration artifact + run.json source binding + identical 08-04 re-derivation; source hash unchanged → run not locked. This is the session's PDF input (D-09 path). |
| `plot-30620.png` (raster twin) | **reusable — named limit** | Controlled D-06 display twin only. **It is NOT a real scan, NOT an independent holdout; Phase 13 owns holdout semantics** (CONTEXT decision; no independent holdout exists in v1.1 scope). |
| `pdf-p0-30660.json` (calibration) | **reusable as identity/proposal reference** | Values re-derivable today (§2). Its approval rows are NOT sign-off (§3); the proposal values are preparation material only, never approved numbers (D-05). |

**Named gap (the only one that matters for UAT-01):** engineer sign-off does not exist yet — no lead carries it, and no fallback may be built (D-02). Producing it is the session's purpose. No lead is missing; no fresh AutoCAD export is required.

## 5. Designated run + D-12 resume procedure

**Designated session run: `runs/20260909-162008-agy-01-tracer`** (the 08-04 live AGY session the engineer drove; paused at the calibration checkpoint for `pdf-p0-30660` = Km30+660). It binds the same single source `plot-30620.pdf` (sha256 `6c5dad9e…`, unchanged), and its calibration values match the historical artifact byte-for-byte — resuming it continues a run the engineer already knows, with zero inherited approvals (it has none).

Resume steps (D-12), in order:
1. Re-verify source hashes against run.json — `plot-30620.pdf` must still hash `6c5dad9e47f073198eae389392f15bdc0877ba7f5c6250a3872f164fcba5ada7`. Changed/missing → run locks per the original hash; **never re-baseline to continue**.
2. `uv run kcs pending --run runs/20260909-162008-agy-01-tracer` → currently `status: paused`, `pending_count: 1`, gate `pdf_calibration`, section `pdf-p0-30660`, action `approve or reject` (re-derived 2026-09-09, exit 0 envelope).
3. Resume the EXACT run. A fresh run is created only on the engineer's explicit instruction, and is then named in the outcome record. Reopening the session is never itself an approval.

## 6. Session script (D-03/D-04/D-06/D-07/D-08/D-12/D-15/D-16)

### 6.1 Walk order (D-07)
Km30+660 FIRST — its coverage verdict allows it (§4). If any lead had been gap/missing, the substitute evidence and the gap would be named here; no station is silently swapped.

### 6.2 D-06 side-by-side preview layout
Three sources presented together, originals visible under any overlay, unconfirmed parts explicitly marked (never a clean re-drawn view):
1. **DWG reference** — `BVHC_work.dwg` (work copy; viewed/plotted via AutoCAD on the copy, source untouched).
2. **PDF page 0** — `plot-30620.pdf` with the calibration region rect [32, 42.1, 198.2, 271.3] and preview PNG from the run's `pdf/regions/`.
3. **Raster twin** — `plot-30620.png` (controlled twin only, §4 limit).

Parameter table shown beside the images, each row stated from the artifact:

| Parameter | Value (source) |
|-----------|----------------|
| Scale H (s_h) | 0.09304535637149028077753779698 m/unit (calibration content, §2) |
| Scale V (s_v) | 0.09296148738379814077025232404 m/unit (calibration content, §2) |
| Tim | [153.5, 149.04] (calibration content) |
| Datum / datum_elev | [153.5, 149.04] / 305.09 (calibration content) |
| Type / scope | Nền K95/K98 cross-section, page 0, region p0-r1 (D-16 dossier domain) |
| Reference values | Old-report pair **28.021 m² existing-design vs 608.26 m² K95 — see Pitfall-5 note (§6.8): different type/scope, NOT an expected match and NOT a formula-bug verdict** |
| Station identity | Km30+660, canonical 30660 (content-decided, §2) |

The engineer confirms scale/tim/datum/geometry against this display before any approval.

### 6.2a Approval mechanism — chosen from the 08-04 branch outcome (verbatim basis)

The 08-04 probe outcome (evidence/AGY-01-tracer-record.md §4) reads, in its operative sentence: *"This **settles RESEARCH A1 for this host**: the live probe, not the gemini-cli OSS assumption, is the gate … **approve-tool elicitation wiring via the `official_provenance(human_evidence=...)` seam becomes possible and is flagged as a FOLLOW-UP decision for the orchestrator.** It is deliberately not built in this phase (08-04 prohibition; no fallback mechanism of any kind was added to `src/`)."* — i.e. the elicitation channel EXISTS (declared, round-tripped) but the wiring was **flagged, not DONE**.

Per the plan's branch rule, that outcome selects the second branch: **rows carry `human_evidence` mechanism `agent_param`** (the honest label for a value typed by the agent on the engineer's instruction), Ask-mode clicks/screenshots are supporting evidence only, and the **business sign-off for UAT-01 is captured on the 08-05 human-action checkpoint + the engineer's saved đối chiếu numbers** — bound to the content hashes the engineer actually saw. Elicitation-backed binding becomes available only if/when the follow-up wiring is decided and built; it is not assumed here.

### 6.3 D-03 auto-continue rule
After one valid decision, AGY continues the already-qualified read/check/compute steps to the NEXT checkpoint and stops there — no "continue" command is demanded at every internal step. A calibration approval is never generalized: geometry, số liệu and outputs each get their own decision.

### 6.4 D-04 reject procedure
`pdf_reject` (CLI `kcs pdf --reject-calibration --reason --reviewer` / MCP `pdf_reject`) records the rejection → immediately ask what to fix → new proposal/preview → **NEW decision**. A rejected row never flips to approved in place.

### 6.5 D-08 geometry-first discrepancy walkthrough order
When numbers disagree, walk in this order and KEEP the full discrepancy table:
1. Vùng/đường/mốc (regions, lines, anchors) → 2. Identity (station/section) → 3. Type/scope → 4. Calibration (scale/tim/datum) → 5. Area → 6. Formula → 7. Rounding.
A match does not auto-generate sign-off; the engineer must have actually checked and confirmed the sources.

### 6.6 D-15 selective continuation
Sections in error keep their issue list + `uncomputed` status (never silently dropped to make a total look complete); independent sections in the same run proceed. A source-hash error still blocks everything depending on that source.

### 6.7 D-16 post-edit requirements
After any edit: new FULL preview highlighting what changed, a short before/after list, and an explicit statement of which decisions were invalidated and which gates need re-approval. Line edits redo only the affected geometry while calibration stays; a calibration change invalidates calibration + geometry + dependent results/approvals by hash.

### 6.8 Pitfall-5 note (do not chase)
`28.021 m² existing-design` vs `608.26 m² K95` in the old reports is a documented **type/scope difference** — NOT an expected match and NOT a formula-bug verdict. The session defines the real đối chiếu pair before comparing.

### 6.9 Gap protocol (if a lead had been missing)
Fresh artifacts are exported ONLY from a work copy via AutoCAD MCP as a host step (source DWG never opened for write, never QSAVE'd). No lead is missing this session (§4); the rule stands for the future.

### 6.10 Session close (what the engineer does)
- Approve/reject each gate on the D-06 display; every approval lands as a content-hash-bound token row (mechanism per §6.2a).
- Save the đối chiếu (reconciliation) numbers the engineer accepts, by path + sha256.
- Source files stay read-only throughout: **after-hashes must equal §1 before-hashes** (`5d928826…` for the DWG/source, `6c5dad9e…` for the PDF).
- If sign-off cannot happen (absent engineer, missing capability, unresolved gap): the honest outcome is `human_needed` naming the exact missing item — never a fabricated reviewer (D-02).

---

*Prepared by 08-05 Task 1 · read-only · all hashes re-computed 2026-09-09 · `git status --porcelain runs/ templates/` clean at write time.*