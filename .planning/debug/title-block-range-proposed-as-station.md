---
status: diagnosed
trigger: "G-07-7: On the live D-16 plotted PDF, propose_station still returns the title-block chainage range start (kM30+087) as the section station instead of requiring --station."
created: 2026-09-07T00:00:00Z
updated: 2026-09-07T00:00:00Z
---

## Current Focus

hypothesis: CONFIRMED (two code conditions). (A) _range_endpoints' three-word rule tests dash adjacency by POSITION in the flat (y0,x0)-sorted word list; on the 90-degree-rotated title block pymupdf extracts the sheet range as one line (block 125, line 0, word_no 0/1/2 = 'kM30+087','-','km32+000') but propose_station discards that grouping, and the sort interleaves four other title-block lines' words between them, so the dash sits 4/3 positions away — never at +/-1 — and endpoint 'kM30+087' survives as the first kept word parse_station accepts (case-insensitive _KM_PLUS). (B) parse_station's _BARE_INT grammar accepts ANY bare integer, so leftover title-block numerals '1'/'13'/'2025' are station candidates; even fixing (A) alone would propose '1', not None.
test: live dump of get_text("words") inside rect + counterfactuals (see Evidence).
expecting: confirmed on all three probes.
next_action: return ROOT CAUSE FOUND to orchestrator (goal: find_root_cause_only); no fix applied.

reasoning_checkpoint:
  hypothesis: "(A) positional dash-adjacency in _range_endpoints fails on rotated title-block text because pymupdf line grouping (block/line/word_no) is discarded and the (y0,x0) sort interleaves other lines' words between the range's own words; 'kM30+087' then survives and is the first parse_station-acceptable kept word. (B) _BARE_INT makes any bare integer a station candidate, so '1'/'13'/'2025' remain proposals even after the range is dropped."
  confirming_evidence:
    - "Live probe: propose_station returns original='kM30+087', metres='30087', provenance='words' (reproduced 2026-09-07)"
    - "120 words strictly inside rect [32,42.1,198.2,271.3]; _range_endpoints returns {9} only — the horizontal single-span token 'KM30+087-KM45+130' (rule A)"
    - "Indices 104 'kM30+087', 108 '-', 111 'km32+000' share pymupdf (block=125, line=0, word_no=0/1/2) — ONE extracted line — but blocks 117/124/126 words ('TR¾C NGANG TUYÕN cao tèc', 'B¶N VÏ HOµN C¤NG §îT', 'S¥N, NGµY......TH¸NG......N¡M') interleave at sort positions 105-110"
    - "Counterfactual: additionally dropping 104/108/111 → proposal becomes ('1','1'), NOT None — numerals 114 '1', 118 '13', 119 '2025' parse as Stations via _BARE_INT"
    - "Counterfactual 2: dropping every Station-parse word → (None, None)"
  falsification_test: "If rule B adjacency actually held for 104/108/111, _range_endpoints would return {9,104,111} and the probe would not return kM30+087; it returns {9}. If bare-int words were not candidates, the first counterfactual would yield None; it yields '1'."
  fix_rationale: "Fix must (A) evaluate dash adjacency within pymupdf's own line grouping (the words tuple's block/line/word_no fields, currently discarded at pdfimg.py:276) or a rotation-aware ordering, and (B) stop bare-int numerals from being accepted as section-identity proposals from words (require the Km-prefixed/compact grammar for word-proposals) — otherwise the UAT expectation 'user must supply --station' still fails with original='1'."
  blind_spots: "Only 0-degree (test fixture) and 90-degree (live plot) rotations were examined, not 180/arbitrary angles; did not audit downstream guards (normalize_pdf_section_id would happily parse '1' as metres 1); whether G-07-1 acceptance on a numeral-filled region means original=None vs a Km-only proposal is a product decision for plan-phase."
  candidate_causes:
    - "code: _range_endpoints rule B positional adjacency (pdfimg.py:309-327) + propose_station discarding block/line grouping (pdfimg.py:276)"
    - "code, second layer: parse_station _BARE_INT accepts any integer (station.py:22, 87-90), making title-block numerals proposals"
    - "environment/data (trigger, not defect): the D-16 title block renders the sheet range rotated 90 deg at x=37.16 and staggers adjacent title lines diagonally, causing the interleave"
  and_gate: "yes — condition (A) alone explains the observed kM30+087 proposal; condition (B) is additionally required for the gap truth ('user must supply --station', i.e. original None) to be achievable on this region, since fixing only (A) proposes '1'."

## Symptoms

expected: A title-block chainage range inside the marked region is not proposed as the section station; the user must supply --station (G-07-1 / D-03). A region holding only a range leaves original None.
actual: After 07-06 (which claimed to close G-07-1), propose_station on runs/run-d16-uat/work/plot-30620.pdf page 0 region rect [32, 42.1, 198.2, 271.3] returns original='kM30+087', metres='30087', provenance='words'. Calibrating without --station would write pdf-p0-30087.json (wrong station). Worked around in UAT with --station "Km30+660".
errors: None reported (proposal succeeds with the wrong identity)
reproduction: Test 1 in .planning/phases/07-confirmed-pdf-image-ingest/07-UAT.md. Live probe: PYTHONUTF8=1 .venv/Scripts/python.exe -c "from pathlib import Path; from kcs_core.pdfimg import propose_station; print(propose_station(Path('runs/20260907-095206-d16-uat-20260907'), Path('runs/run-d16-uat/work/plot-30620.pdf'), 0, {'rect':['32','42.1','198.2','271.3']}))"
started: Discovered during Phase 07 UAT re-run 2026-09-07 after 07-06/07-07/07-08. Same plot as 2026-09-06 Gap 1.

## Eliminated

- hypothesis: "The single-span rule A is broken and fails to drop 'KM30+087-KM45+130'"
  evidence: "Live dump shows index 9 IS dropped (drop set = {9}); that token is not the proposal source."
  timestamp: 2026-09-07
- hypothesis: "kM30+087 wins via a joined-pair candidate (kept[i]+kept[i+1])"
  evidence: "Candidates are scanned singles-first; kept[104] 'kM30+087' is the first single word that parses as Station, so the join branch is never reached. Confirmed by probe order."
  timestamp: 2026-09-07

## Evidence

- timestamp: 2026-09-07
  checked: live propose_station on runs/run-d16-uat/work/plot-30620.pdf p0, rect [32,42.1,198.2,271.3]
  found: "{'page': 0, 'original': 'kM30+087', 'provenance': 'words', 'station': {'metres': '30087', 'canonical_id': '30087'}}"
  implication: symptom reproduced exactly as reported in 07-UAT.md
- timestamp: 2026-09-07
  checked: get_text("words") strictly inside rect, sorted (y0,x0); parse kinds; _range_endpoints drop set
  found: "120 words inside; drop set = {9}; only title-block tokens: idx9 'KM30+087-KM45+130' (Unparseable whole, dropped), dashes idx32/39/108, Station words idx104 'kM30+087', idx111 'km32+000', plus bare ints idx114 '1', idx118 '13', idx119 '2025' (all parse as Station via _BARE_INT)"
  implication: "only the horizontal single-span range is suppressed; the rotated range's start endpoint survives and is the first parseable candidate"
- timestamp: 2026-09-07
  checked: pymupdf words tuple fields (block, line, word_no) for indices 104/108/111
  found: "all three are (block=125, line=0, word_no=0/1/2) — pymupdf itself groups them as ONE extracted line; the (y0,x0) sort interleaves blocks 117/124/126 words at positions 105-110 ('NGµY......TH¸NG......N¡M', 'HOµN', 'NGANG', 'C¤NG', 'TUYÕN', 'TR¾C')"
  implication: "the dash adjacency that _range_endpoints rule B requires (texts[i±1] is a dash) is destroyed by the flat sort; propose_station builds texts=[w[4] ...] and discards the block/line/word_no fields that would restore it (pdfimg.py:276)"
- timestamp: 2026-09-07
  checked: counterfactual A — also drop indices 104/108/111
  found: "first kept Station-parse candidate becomes ('1', '1') — the title-block numeral at idx114"
  implication: "fixing the range adjacency alone does NOT close G-07-1 on this region; parse_station's _BARE_INT grammar (station.py:22, 87-90) makes leftover numerals ('1','13','2025') proposals; only dropping every Station-parse word yields None"
- timestamp: 2026-09-07
  checked: committed test test_station_proposal_skips_title_block_range (tests/test_pdf_ingest.py:235) fixture shape
  found: "_range_pdf inserts the range HORIZONTALLY (single insert_text at (80,400) inside RECT=(70,380,260,420)); horizontal words extract adjacent in (y,x) order so rule B fires; the fixture contains no other words and no rotated text"
  implication: "the 07-06 test passes while live fails: no rotated-title-block fixture, no leftover-numeral contamination fixture — the test never exercises either live condition"

## Resolution

root_cause: "TWO contributing code conditions. (A) In propose_station (src/kcs_core/pdfimg.py:247-300), words are flattened to texts=[w[4] for w in sorted(inside,(y0,x0))] and pymupdf's block/line/word_no grouping is discarded; _range_endpoints rule B (pdfimg.py:309-327) then tests dash adjacency only at +/-1/+/-2 positions of that flat list. On the D-16 title block the sheet range 'kM30+087 - km32+000' is rendered rotated 90 deg (x=37.16) and pymupdf extracts it as one line (block 125 line 0 words 0/1/2), but the (y0,x0) sort interleaves four other staggered title lines between its words (dash at idx108 vs endpoints idx104/idx111), so the dash is never adjacent to a Station endpoint and neither endpoint is dropped; 'kM30+087' survives and is the first kept word parse_station accepts (case-insensitive _KM_PLUS) -> original='kM30+087', metres 30087. (B) Independently, parse_station's _BARE_INT grammar (src/kcs_core/station.py:22, 87-90) accepts ANY bare integer, so title-block numerals '1','13','2025' are station candidates; counterfactual shows fixing (A) alone would still propose '1', so the gap truth ('user must supply --station') also requires (B) to be addressed. The 07-06 test only covers a horizontal range token in an otherwise empty region, so it passes while live fails."
fix: (not applied — diagnose-only)
verification: (n/a — diagnose-only)
files_changed: []