---
phase: 05-kcs-dossier-export
verified: 2026-09-04T03:45:00Z
status: gaps_found
score: "26/26 plan must-have truths verified (the 2 previously live-broken and the 2 previously live-unverified are now live-proven); phase goal NOT met — 1 goal-level gap (CR-01: fill is not range-clipped)"
success_criteria:
  doc01_clone_fill_xlsm: machinery_live_proven_end_to_end_on_range_matched_shape_but_goal_clause_failed
  doc02_print_set_pdf: met_end_to_end_live_with_caveats
  doc03_checking_xlsx: met
requirement_ids:
  - DOC-01
  - DOC-02
  - DOC-03
re_verification:
  previous_status: gaps_found
  previous_score: 22/26
  gaps_closed:
    - "Gap 1 (fingerprint `ref not in ws` always-False): FIXED — `_in_bounds` row/column bounds test; no-monkeypatch regression tests; live arms ran against both golden samples"
    - "Gap 2 (K95 capacity 82 matched no sample): FIXED — fixtures re-extracted (K95 62 writable / capacity 29; K98 216 writable / capacity 106); live-validated clean on both golden samples"
    - "Gap 3 (C1/C2 value semantics): FIXED for mapped cells — numeric metres into metres cells, grounded 4-cell identity, no DATA/PYC writes; confirmed live on the promoted artifact"
    - "Gap 4 (C3 station-band under-coverage): PARTIALLY FIXED — full 29-row band written + shortfall guards; residual escalated into CR-01 (no range clipping) and derived-band asymmetry"
    - "Gap 5 (W5 capacity_lifts / count disagreement): DECIDED — lift gate demanded only of lift-bearing maps (committed maps declare none → gate vacuous, lifts never enter the dossier = WR-03); CLI --select/--fill counts agree"
    - "Gap 6 (missing cell_diff.json read as clean): FIXED — refusal, `or {}` default gone"
    - "Gap 7 (W2 com_error escapes): FIXED — named RuntimeError at all three COM entry points"
    - "Gap 8 (W4 promote_pair weakest gate): MOSTLY FIXED — staged-sha re-verify, destination-bound write gate, empty-PDF refusal, promoted shas in ledger; residual WR-04"
    - "Gap 9 (W1 checking vocabulary): FIXED — only `approved` resolves; `unavailable` and `excluded` both block"
    - "Gap 10 (W3 page-count fragility): PARTIALLY FIXED — both spellings counted, live agreement pinned (8==8) by a committed test; H-only deviation documented and empirically justified"
    - "Gap 11 (W6 Decimal strings through COM): FIXED — `_num` at every numeric write boundary"
    - "Gap 12 (from_m/to_m text cells): FIXED — `_num` on both"
    - "Gap 13 (I1-I9): FIXED except I2 (fixtures outside the wheel, IN-02) — honest docstrings, single load, lazy probe, root guard, no series fallback, atomic writes all landed"
  gaps_remaining:
    - "Goal-level CR-01 (new, found by 05-REVIEW after the wave, confirmed and reproduced this pass): fill never clips remaining.json to --start/--end"
  regressions: []
new_critical_beyond_review: []
headless_suite: "229 passed, 9 warnings in 13.51s (rtk proxy uv run python -m pytest -q --ignore=tests/test_office.py; no skips — templates tree present so both live fingerprint arms ran)"
live_excel_suite: "5 passed in 170.66s (rtk proxy uv run python -m pytest -q tests/test_office.py — incl. test_fill_dossier_golden on both real K95/K98 samples and test_page_count_agreement 8==8)"
integrated_cli_chain: "live end-to-end this pass: seed golden K95 run -> kcs dossier --checking/--fill/--manifest/--approve-manifest/--pdf/--approve-pdf all rc=0; promoted pair written with correct golden values (see Integrated CLI Chain section)"
human_verification_required: true
gaps:
  - truth: "The cloned + filled official XLSM is for the requested chainage range — its station band, interval band, and cover identity describe one station set"
    status: failed
    reason: "fill_dossier/mapped_projection project EVERY remaining.json row positionally into the mapped band with no clipping or validation against --start/--end; the only real producer (reconcile_run, reconcile.py:302 `for row in table.rows`) writes the whole ingested table, so on the mainline flow the station band can span beyond the requested range while In HS/Muc luc identity cells and the dtich interval band claim the range. Both shortfall guards (station_count vs 29, interval_count vs 10) check independently, so a table wider than the range but within capacity passes both. cell_diff is structurally blind to this: _derived_expected builds its expectations from the same unfiltered rem_rows in the same order, so core and Excel agree by construction. Reproduced this pass at the projection level (13-station table, subrange request -> 6 out-of-range stations written into the band, identity cells claim the subrange, both guards pass). Real-flow outcomes: table > mapped band -> fill refuses entirely (user cannot receive the K95 deliverable for any subrange of dot 13); table <= mapped band but wider than range -> misaligned dossier stages and is promotable (the K98 prefix-range case: a lot-wide table within 106 rows silently ships stations outside Km30+087-Km30+220). The committed live test escapes only because _seed_golden_run hand-writes a range-clipped remaining.json — a shape no real command produces."
    artifacts:
      - path: "src/kcs_core/dossier.py"
        issue: "_fill_station_inputs/_fill_station_areas map rem_rows[i] positionally onto the band (lines 402-429); mapped_projection loads all rows with no range filter (493-519); the two shortfall guards in fill_dossier check station and interval counts independently (584-605); _derived_expected builds per-station expectations from the same unfiltered rows so the diff cannot see range misalignment (460-490)"
      - path: "src/kcs_core/reconcile.py"
        issue: "reconcile_run writes every ingested table row to remaining.json (line 302); start/end only drive compute_aea into remaining_volume.json (313-322) — no range scoping exists anywhere in the producer chain"
      - path: "tests/test_office.py"
        issue: "_seed_golden_run hand-writes a remaining.json clipped to exactly the range (lines 274-288), so test_fill_dossier_golden never exercises the real producer shape"
      - path: "tests/fixtures/template_fingerprint_k95.json"
        issue: "derived per_station_area band is 11 cells (dtich D26..D36) while the writable station band is 29 rows — stations 12+ are written and read-back-verified but never derived-checked"
    missing:
      - "In fill_dossier (or mapped_projection), parse start/end to metres and filter rem_rows to stations within [start, end]; refuse (DossierError) when the filtered set is empty, when the first/last filtered rows do not match the range endpoints (the same metres written into the identity cells), or when the unfiltered table extends beyond the range"
      - "Apply the existing shortfall guards to the FILTERED rows"
      - "Make the derived per-station band cover (or refuse beyond) the mapped writable station band, or document the asymmetry as a gate"
      - "Make test_fill_dossier_golden seed remaining.json via the real writer shape (a table wider than the range) to pin the clipping contract"
deferred: []
behavior_unverified: 0
---

# Phase 5: KCS Dossier Export — Re-Verification Report (after gap-closure wave 05-06..05-09)

**Phase Goal (ROADMAP.md):** User can receive a cloned K95/K98 XLSM, print-set PDF, and per-station quantity workbook for a chainage range
**Mode:** mvp | **Requirements:** DOC-01, DOC-02, DOC-03 | **Verified:** 2026-09-04
**Re-verification:** Yes — after gap closure (plans 05-06..05-09, all `gap_closure: true`, merged at `6666d1e`/HEAD)

## Verification Method

- Read all 9 PLANs, all 9 SUMMARYs, 05-REVIEW.md (the post-wave deep review: 1 Critical / 5 Warnings / 9 Info), 05-VALIDATION.md, REQUIREMENTS.md, ROADMAP.md, and the prior 05-VERIFICATION.md in full.
- Read every phase-05 source file in full: `dossier.py` (966 lines), `template_map.py` (588), `office.py` (183), `kcs_cli/main.py` (dossier path), both test modules; inspected both re-extracted fingerprint fixtures numerically (writable role counts, band extents, capacity values).
- Ran the headless suite: `rtk proxy uv run python -m pytest -q --ignore=tests/test_office.py` → **229 passed, 9 warnings, 0 skipped** (templates tree present in this checkout, so the live fingerprint arms of `test_fingerprint_live_regression` ran against both real golden samples).
- Ran the live Excel suite: `rtk proxy uv run python -m pytest -q tests/test_office.py` → **5 passed in 170.66s** (`test_fill_and_recalc`, `test_clone_package_parts`, `test_export_pdf`, `test_fill_dossier_golden` K95+K98 arms, `test_page_count_agreement` 8==8) against the real gitignored samples.
- **Ran the full integrated CLI chain live, end to end, this pass** (never run before — the prior verification was blocked upstream): seeded a golden K95 run exactly the way the write gate reads it, then `kcs dossier --checking` → `--fill` → `--manifest` → `--approve-manifest` → `--pdf` → `--approve-pdf`. All six commands rc=0; the promoted XLSM/PDF pair landed under `run_dir/dossier/` and the promoted workbook's content was spot-checked against the golden fixture (see Integrated CLI Chain).
- **Reproduced CR-01 hermetically** at the projection level: seeded a run whose remaining.json spans 13 stations over a requested subrange; `mapped_projection` wrote all 13 stations (6 below the range start) into the Lýtrinh band while the identity cells claimed the requested range; both shortfall guards passed.
- `git status src/ tests/` clean — all gap-closure code verified at HEAD (`d0d6918` last source commit).
- RTK note honored: all pytest/uv invocations used `rtk proxy uv run python -m pytest ...`.

## Gap-Closure Acceptance (prior gaps 1-13 vs the merged code)

| # | Prior gap | Verdict this pass | Evidence |
|---|-----------|-------------------|----------|
| 1 | fingerprint `ref not in ws` always-False → every real template rejected | **FIXED, live-verified** | `template_map.py:235-246` `_in_bounds` (row/col vs `max_row`/`max_column`); `fingerprint()` uses it in both loops (324, 341); no-monkeypatch regressions `test_fingerprint_live_regression` / `test_select_template_live_map` (only `load_cell_map` is patched — the map source, not the inspection path); live arms ran in the 229 and validate both committed maps clean on the real golden samples |
| 2 | K95 fixture capacity 82 matched no real sample | **FIXED, live-verified** | Fixtures re-extracted: K95 = 4 identity + 29 `station_input` N4..N32 + 29 `station_area` O4..O32 (capacity_rows 29); K98 = 4 + 106 + 106 N4..N109/O4..O109 (capacity 106); derived bands on the dtich D/C/G design series (D26..D36, C27..C36, G27..G36, G77 / K98 D-9, C8, G8); `_station_capacity` counts distinct mapped rows from the live-filtered set; both maps validate with ZERO errors against the real samples (live test arm) |
| 3 | C1/C2 value semantics (labels into metres cells, run label into constants) | **FIXED for mapped cells, live-confirmed on the promoted artifact** | `_fill_station_inputs` writes numeric metres via `_num` (dossier.py:402-415); `_identity_values` is a grounded 4-cell lookup that raises on an unmapped identity cell (355-380); DATA B2:B5 and PYC O3/O4/M9 removed from writable sets (fixture roles: identity 4 / station_input / station_area only); promoted XLSM read-back: `In HS B2/D2 = 30620/30800`, `Muc luc D2/E2 = 30620/30800`, Lýtrinh N band numeric. Residual: WR-01 (unparseable `--start/--end` on the explicit `--template` path clears the identity cells instead of refusing — `_station_metres` returns None → `ClearContents`, read-back None==None passes) |
| 4 | C3 station-band under-coverage (1 cell mapped, stations 2..N never written) | **PARTIALLY FIXED — residual escalated to CR-01** | Full 29-row band mapped and written; refs beyond the data cleared (D-04); two shortfall guards refuse data-beyond-band before COM (`fill_dossier` 584-605, pinned by `test_data_beyond_mapped_refuses`). But: no clipping to the requested range (CR-01 below), and the derived per-station band (11 cells) is shorter than the writable band (29 rows) — stations 12+ are written and read-back-verified but never derived-checked |
| 5 | W5 capacity_lifts always 0; --select/--fill count differently | **DECIDED, not measured — gate vacuous by design; count agreement fixed** | `_fingerprint_gate` demands lift capacity only when the expected map declares `lift_input` cells (template_map.py:469-476); neither committed map declares any (capacity_lifts 0), so the gate never fires — and lift quantities never reach the official XLSM (WR-03). CLI agreement fixed: `_dossier_counts` counts via `dossier.lift_components` (main.py:297-307), pinned by `test_dossier_counts_agreement` |
| 6 | missing cell_diff.json read as clean (`or {}`) | **FIXED** | `export_dossier_pdf` refuses an absent cell_diff.json naming the file and directing to `--fill` (dossier.py:821-828); `or {}` default gone; pinned by `test_pdf_export_requires_cell_diff` |
| 7 | W2 com_error escapes as uncaught traceback | **FIXED** | `office.py` imports pywintypes and wraps all three COM entry points into named RuntimeError (71-72, 118-119, 182-183); CLI `(OSError, RuntimeError, ValueError, KeyError)` ladder handles them (main.py:452); pinned by `test_com_error_wrapped` |
| 8 | W4 promote_pair weakest gate (no write gate, staged sha never bound) | **MOSTLY FIXED, live-confirmed** | `export_dossier_pdf` records `staged_xlsm_sha256` in print_preview.json (871-876 — present in my live chain output); `promote_pair` re-verifies it (920-936), refuses a missing/empty staged PDF, binds `assert_dossier_writable` to the promoted destination before any copy (953), records both promoted shas in the ledger (957-965 — my chain's promote token carries `xlsm_sha256` + `pdf_sha256`); tamper/locked-run/happy-path sha-equality arms in `test_pdf_gates`. Residual: WR-04 (page count not re-checked at promotion) |
| 9 | W1 checking_blocked vocabulary (`not approved` dead, `unavailable` missed) | **FIXED** | `TERMINAL_SECTION_STATUSES = {"approved"}` (dossier.py:59-63); gate blocks every other status (137-141); dead token gone from source and docstrings; pinned by `test_unclassified_kind_blocks` |
| 10 | W3 page-count gate fragility | **PARTIALLY FIXED, live-pinned** | `_pdf_page_count` matches `/Type /Page` as a substring and subtracts the tree node once, tolerating both spaced/no-space spellings (741-755, `test_pdf_page_count_spellings`); live agreement committed: `test_page_count_agreement` pins manifest-sum == PDF count on the real golden sample (8==8, ran in the live 5). H-only `page_count` deviation from the 05-09 plan documented and empirically justified (V-inclusive overcounts 11 vs 8 — stale VPageBreaks on PYC/NT) |
| 11 | W6 lift/Decimal areas cross COM as strings | **FIXED** | `_fill_station_areas` and `_fill_lift_inputs` pass every area through `_num` (dossier.py:418-457) |
| 12 | from_m/to_m written as text | **FIXED** | `_fill_aea` writes both via `_num` (240-255), pinned by `test_aea_numbers_and_alias_refusal` |
| 13 | Info items I1-I9 | **FIXED except I2** | I1 (`write_checking` dead params dropped; `--checking` needs no --start/--end/--k-class), I3/I4 (honest `classify_template`/module docstrings), I5 (`fingerprint` single load via `_print_set_from_workbook`, pinned by the load-counting regression), I6 (per-test `_require_excel` probe — collection no longer spawns Excel), I7 (`--select` None-root guard with named stderr + exit 1, `test_cli_select_no_templates_root`), I8 (`_remaining_intervals`/`_fill_aea` refuse on missing `remaining_after_current` alias), I9 (`_write_json_atomic` temp+`os.replace` routes all four dossier JSON writers, `test_atomic_ledger`). I2 remains: fixtures live outside the wheel (IN-02) — documented checkout-relative, first `_fixture_path` candidate is a dead branch |

**Wave verdict: 10 fully fixed, 3 partial with documented decisions, 0 regressions.** The headless and live suites are green (229 + 5), matching 05-REVIEW.md's evidence exactly.

## Integrated CLI Chain (live, end-to-end, first time)

Seeded a golden K95 run (`start_run` + sections + confirmed summary + preview + lift range token + remaining.json of the golden 11 stations + remaining_volume.json via `compute_aea`), then drove the real CLI:

| Command | Result | Artifact |
|---------|--------|----------|
| `kcs dossier --checking` | rc=0 | `dossier/checking.xlsx` (7,093 bytes) |
| `kcs dossier --fill --range-id sec-30620 --start Km30+620 --end Km30+800 --k-class K95` | rc=0 | `dossier/staging/DIAGNOSTIC.xlsm`; `cell_diff.json` count **0** |
| `kcs dossier --manifest --template <golden K95>` | rc=0 | `print_manifest.json` order BIA1,DM,PYC,NT,KT,KL; page counts 1,1,1,2,2,1 (=8) |
| `kcs dossier --approve-manifest` | rc=0 | content-bound token in `dossier_approvals.json` |
| `kcs dossier --pdf --range-id sec-30620` | rc=0 | `staging/DIAGNOSTIC.pdf` (321,899 bytes) — the 8==8 page gate passed on real data |
| `kcs dossier --approve-pdf --range-id sec-30620 --start Km30+620 --end Km30+800 --template <golden>` | rc=0 | promoted pair `04-1 KCS K95Km30+620-Km30+800dot 13 ok.xlsm/.pdf` under `dossier/` |

**Promoted XLSM content spot-check** (read-only openpyxl, data_only): Lýtrinh N4..N14 = 30620, 30640, ..., 30763.93, 30800 (numeric metres); O band areas = 734.55, 682.5, 608.26, 494.7, 310.99, 118.4, 428.77, 568.3, 579.23, 37.39, 0 — **identical to the golden fixture**, station by station; N15 cleared to None; dtich D26..D30 recomputed by Excel to the same design areas; dtich G77 = 73484.24 (the golden printed total); `In HS`/`Muc luc` identity cells numeric (30620/30800). The source template's sha is protected by the live tests (`test_fill_dossier_golden` asserts it unchanged; the CLI chain ran the same code path).

This proves: the user CAN receive all three deliverables — cloned+filled XLSM, print-set PDF, checking workbook — **when remaining.json matches the requested range**. This was impossible at the prior verification.

## CR-01: the one remaining BLOCKER (confirmed and reproduced this pass)

**`fill_dossier` projects every remaining.json row into the template band with no clipping or validation against the requested `--start/--end` — a dossier whose station band, interval band, and cover range disagree can pass every gate and be promoted.**

Independent confirmation this pass:

1. **Code:** `mapped_projection` (dossier.py:493-519) loads `rem_rows` with no range filter; `_fill_station_inputs`/`_fill_station_areas` map `rem_rows[i]` positionally onto the sorted mapped band; `_identity_values` writes `start_m`/`end_m` from the CLI args; nothing anywhere requires `rem_rows` to be the stations of `[start, end]`.
2. **Producer:** `reconcile_run` (reconcile.py:302) writes **every** ingested table row to remaining.json — `start`/`end` only drive `compute_aea` into remaining_volume.json (in-range intervals only, with interpolation at bounds). `run.json` stations are likewise the whole source table. No command in the tool produces a range-scoped remaining.json.
3. **Reproduced hermetically:** seeded a 13-station remaining.json (Km30+500..Km30+740) and requested `--start Km30+620 --end Km30+800` with 9 in-range intervals: `mapped_projection` wrote **13 stations into the band — 6 of them below the range start** — while the identity cells wrote 30620/30800 and the interval band held the 9 in-range intervals. Both shortfall guards passed (13 ≤ 29 stations, 9 ≤ 10 intervals).
4. **Why the diff stays clean:** `_derived_expected` builds per-station areas from the same unfiltered `rem_rows` in the same order, and the read-back diff compares the workbook against that same projection — core and Excel agree by construction. The gate is internally consistent and externally wrong.
5. **Why the committed test misses it:** `_seed_golden_run` (test_office.py:274-288) hand-writes a remaining.json containing exactly the range's 11 stations (golden fixture spans 30620..30800 precisely) — a shape no real command produces.
6. **Band asymmetry compounds it:** K95 derived per_station_area band = 11 cells vs a 29-row writable band; with more than 11 rows, stations 12+ are written (read-back verified) but never derived-checked.

**Mainline reachability (not an edge case):** the dot-13 acceptance lot spans Km30+087–Km32+000 (folder name; confirmed on the THKL workbook's own scope lines), while the golden K95 template covers the subrange Km30+620–Km30+800 and the golden K98 template covers the lot prefix Km30+087–Km30+220. On the real producer shape:
- A table wider than 29 rows → the K95 fill refuses (`N stations exceed mapped station rows 29`) — the user cannot receive the K95 deliverable for ANY subrange, fail-closed.
- A table within capacity but wider than the range → a misaligned dossier stages with a clean diff and is promotable — the K98 prefix-range case is exactly this (a lot-wide table within 106 rows silently ships stations beyond Km30+220 while the cover claims the range).

**Goal assessment:** SC-1 reads "clone the matching K95 or K98 `.xlsm` template **for a chainage range**, fill mapped cells, and keep VBA, formulas, named ranges, and print areas." The clone/fill/preserve mechanics are now live-proven end-to-end, but "for a chainage range" is not enforced: the official station band is not bound to the requested range, the central cell-diff trust mechanism is blind to the misalignment, and a promoted dossier can describe three different station sets in one official acceptance document. This violates the phase's core value (fail-closed, verifiable numbers matching the approved sample) and CLAUDE.md's auditability constraint. **BLOCKER → gaps_found.** The review's fix (filter rem_rows to [start,end], refuse on empty/endpoint-mismatch/beyond-range, guard the filtered rows, align or refuse the band asymmetry, seed the golden test via the real writer shape) is the right scope.

## 05-REVIEW.md Findings — Re-check (this pass)

| ID | Review claim | This pass |
|----|--------------|-----------|
| CR-01 | no range clipping in fill; misaligned dossier passes every gate | **CONFIRMED AND REPRODUCED** (see above) — the sole blocker |
| WR-01 | unparseable --start/--end clears identity cells on the explicit --template path instead of refusing | **CONFIRMED by code read** (`_station_metres` → None → `ClearContents`; read-back None==None clean; raise covers unmapped cells, not ungrounded values). Warning: requires garbage CLI input |
| WR-02 | AttributeError from malformed run artifacts escapes the CLI ladder (`checking_blocked` null station row; null cell_diff.json) | **CONFIRMED by code read** (dossier.py:146 `r.get("station", {}).get(...)` vs the safe `or {}` form used at 210; export_dossier_pdf:829-830 `diff.get(...)` on a `null` JSON). Warning |
| WR-03 | repurpose path ships stale unmapped regions (KL lift band, PYC keys, DATA title); lift quantities never reach the official XLSM under the committed maps | **CONFIRMED** (fixture writable roles carry no lift cells; `promote_pair` never compares the template's filename range to the requested range). Warning: the mainline exact-match path is unaffected (sample data == correct data there); the D-07 repurpose path is the exposed surface |
| WR-04 | page count not re-checked at promotion; failed re-export + mtime-based --approve-pdf can promote a mismatched PDF; preview not bound to staged PDF sha | **CONFIRMED by code read** (`promote_pair` verifies staged XLSM sha + token only; `_latest_staging` picks newest by mtime; preview carries `staged_xlsm_sha256` but no `staged_pdf_sha256`). Warning — defense-in-depth gap at the promotion boundary |
| WR-05 | per-sheet merge shadows derived expectations on a writable/derived ref collision; no disjointness gate | **CONFIRMED by code read** (dossier.py:633-635; `validate_fingerprint` has no disjointness check). Latent on the committed maps (no collision exists) |
| IN-01..IN-09 | circular station_table/identity checks; wheel cannot load maps (I2); divergent Km regexes; unused `_identity_values` params; stale office.py/test docstrings; no fsync in atomic write; no template/map provenance in the audit trail; IndexError on empty print list; 9 GC warnings | **ALL CONFIRMED OPEN by code read** — none blocks the goal; IN-09's 9 warnings observed in this pass's headless run. IN-07 (template/map provenance) should be folded into Phase 6's audit pack (AUD-01 territory) rather than phase 5 |

Anti-pattern scan on the six phase files: no `TBD`/`FIXME`/`XXX`/`TODO`/placeholder debt markers; no stub returns on user-visible paths; the 62 `monkeypatch` uses in test_dossier.py are seed/fake-office patterns, and the critical regressions (`test_fingerprint_live_regression`, `test_select_template_live_map`, `test_fill_projection_metres`) run the real inspection/projection paths unpatched.

## Must-Have Truth Accounting (delta from prior report)

| Plan | Truth | Status | Evidence |
|------|-------|--------|----------|
| 05-03 | Unique exact match auto-selects; nearest never chosen (D-06) | ✓ verified **live now** (was live-broken) | gate passes on real templates; live fingerprint arms ran; CLI `--fill` auto-selected the golden K95 by exact range match in the integrated chain |
| 05-03 | Same-class repurpose after fingerprint+capacity pass (D-07/D-08) | ✓ verified **live now** (was live-broken) | real templates pass the gate; explicit path fingerprint-gated (code + tests); residual fail-open edge = WR-03 |
| 05-05 | Page-count gate agreement | ✓ verified **live now** (was live-unverified) | committed live test `test_page_count_agreement` (8==8) ran green; the chain's `--pdf` passed the same gate on real data |
| 05-05 | Manifest COM layout reads | ✓ verified **live now** (was live-unverified) | `inspect_print_layout` ran live through the chain's `--manifest` (per-sheet page counts 1,1,1,2,2,1 consumed by the PDF gate) |
| 05-04 | D-04 out-of-range mapped cells cleared / data-beyond-band refused | ✓ verified | `test_data_beyond_mapped_refuses` + `test_clear_stale_mapped_inputs`; live: N15+ cleared to None on the promoted artifact. NOTE: "out-of-range" here means beyond the DATA, not beyond the requested RANGE — the latter is CR-01 |
| all others | (22 truths verified in the prior report) | ✓ verified, no regressions | suites green; code re-read this pass |

**Score: 26/26 plan truths verified** (22 carried + 2 previously live-broken fixed + 2 previously live-unverified now live). The failure is at the goal level, not the plan level: the plans specified positional mapping of remaining.json rows, which the executors implemented faithfully — the range-clipping contract was never pinned by any plan and is now the blocking gap.

## Requirements Coverage (every phase ID accounted)

| Requirement | Source Plans | Verdict | Evidence |
|-------------|--------------|---------|----------|
| DOC-01 | 05-01, 05-03, 05-04, 05-05, 05-06, 05-07, 05-08 | **PARTIAL — not met on the real producer path** | Clone+fill+preserve machinery now live-proven end-to-end on the range-matched shape (integrated CLI chain + `test_fill_dossier_golden` on both real samples; source sha unchanged; VBA + six print areas preserved; promoted artifact carries the exact golden values). But CR-01 leaves the "for a chainage range" clause unenforced: the only real producer writes the whole table, so the user either gets a misaligned promotable dossier (within capacity) or no dossier at all (beyond capacity). Fail-open in the silent direction — the worst kind for an official acceptance document |
| DOC-02 | 05-01, 05-05, 05-08, 05-09 | **MET end-to-end, with caveats** | The full gated chain (manifest → content-bound approval → export → page-count gate → pdf approval → promotion) ran live this pass; print areas and macro order honored; unique shared stem; never overwrites; missing-diff/order/staged-sha all refuse. Caveats: WR-04 (page count not re-derived at promotion; preview not bound to staged PDF bytes), WR-02 (null cell_diff.json → AttributeError escape) |
| DOC-03 | 05-01, 05-02, 05-09 | **MET** | `--checking` produced the three-sheet workbook in the live chain; V_core stored numbers + adjacent V_check/delta formulas; DRAFT withholding; checking gate blocks every non-approved kind; from_m/to_m numeric; no series fallback. (Theo lý trình is run-scoped by design — D-17's checking contract — the AEA sheet is range-scoped; noted, consistent with the prior verdict) |

No orphaned IDs; REQUIREMENTS.md Phase 5 traceability rows (DOC-01/02/03, Pending) remain accurate — DOC-01 cannot be marked Complete until CR-01 closes.

## Goal Achievement

**Phase goal — "User can receive a cloned K95/K98 XLSM, print-set PDF, and per-station quantity workbook for a chainage range" — is NOT fully achieved. Status: gaps_found.**

What changed since the prior verification (all live-proven this pass):
- The fail-closed selection/fingerprint gate now **passes on the real templates** (gap 1 + 2 closed) — auto and explicit paths both work.
- The fill now writes **correct values into correct cells** (gap 3 + 11 closed): numeric metres, grounded identity, numeric areas — confirmed on the promoted artifact, station by station against the golden fixture.
- The **entire integrated CLI chain works end to end**: fill → manifest → approve → PDF (8==8 gate on real data) → approve-pdf → promoted pair with a content-bound token, staged-sha re-verification, and shas in the ledger (gaps 6-8 closed).
- The checking workbook is honest (gap 9), numeric (gap 12), series-safe (I8), and crash-safe (I9).

What still blocks the goal:
- **CR-01**: the fill is not bound to the requested range. On the real producer shape (whole-table remaining.json — the only shape `kcs remaining` produces), the user either receives an internally-inconsistent official dossier (within capacity, silently promotable) or no dossier at all (beyond capacity). The "for a chainage range" clause of the goal and SC-1 is not met until `fill_dossier` clips/validates `rem_rows` against `--start/--end` and the golden test pins the real writer shape. The review's proposed fix is scoped and small; no later phase covers it (Phase 6 is audit reconstruction + golden fail-closed + MCP parity — AUD-01/02, RUN-01), so it does not defer.

Recommendation: one focused gap-closure plan for CR-01 (clip + endpoint validation + guard-the-filtered-rows + band-asymmetry decision + real-writer-shape golden seed), with WR-01 (refuse unparseable labels) and WR-02 (AttributeError hardening) as cheap companions in the same plan. WR-03/WR-04/WR-05 and the Info items can be judgment calls for the maintainer (WR-03's lift-band question may deserve its own decision record; IN-07 belongs in Phase 6's audit pack).

## Human Verification Required (after CR-01 closes, the chain is runnable for these)

1. **Open the promoted XLSM in Excel** (from the integrated chain, or regenerate after CR-01): confirm macros still run with VBA enabled, named ranges intact, the six print areas unchanged, ActiveX controls render, and the cover shows the correct numeric range. Only a human can confirm host rendering and macro execution.
2. **Eyeball the promoted PDF**: page order BIA1 → DM → PYC → NT → KT → KL, no DATA/Tong hop/code-in/ĐO CHAT pages leaked, print areas honored visually, no blank pages. The suite asserts count (8) and non-emptiness, not visual quality.
3. **Confirm staging-vs-promotion discipline** (VALIDATION.md manual-only): a mapped diff leaves only a DIAGNOSTIC clone and no official pair; a clean fill + approved manifest/PDF promotes the shared-stem pair under `run_dir/dossier/`.
4. **Open `checking.xlsx` in Excel**: confirm the V_check/delta formulas compute and V_core numbers match the core (D-16 — formulas are check-only).

(Resolved this pass, previously human items: live end-to-end golden fill — now proven by the integrated chain and `test_fill_dossier_golden`; live page-count agreement — now a committed live test.)

## Gaps Summary

One blocking gap: **CR-01 — fill_dossier never clips or validates remaining.json against the requested --start/--end range** (dossier.py `_fill_station_inputs`/`_fill_station_areas`/`mapped_projection`/shortfall guards; producer reconcile.py:302; test escape hatch `_seed_golden_run`). Reproduced this pass; promotable-misalignment and total-refusal are both mainline outcomes on the real producer shape. Structured in the frontmatter `gaps:` block for `/gsd-plan-phase --gaps`.

Everything else from the prior report is closed or consciously decided: 10 of 13 gaps fully fixed, 3 partial with documented, empirically justified decisions (band coverage → CR-01; lift-capacity vacuous → WR-03; H-only page count). The review's five Warnings and nine Infos are re-confirmed open as warnings/infos — none blocks the goal, though WR-01/WR-02 belong in the CR-01 fix plan and IN-07 (audit provenance) belongs in Phase 6.

---

_Verified: 2026-09-04_
_Verifier: Claude (gsd-verifier)_