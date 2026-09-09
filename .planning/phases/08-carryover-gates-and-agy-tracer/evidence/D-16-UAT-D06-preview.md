# D-16 UAT — D-06 Side-by-Side Preview (Km30+660, section `pdf-p0-30660`)

Persisted D-06 preview for the phase 08 UAT walk. Run: `runs/20260909-162008-agy-01-tracer`
(source PDF recorded in `run.json`). Prepared by auto-test; human confirmation of
scale/tim/datum **and** geometry is pending — see the checklist at the bottom.

## Displayed content (open side by side)

| Panel | Artifact | Role |
|---|---|---|
| A | `runs/run-d16-uat/work/page_full.png` | DWG work-copy full render (BVHC, work copy byte-identical to read-only template) |
| B | `runs/20260909-162008-agy-01-tracer/pdf/thumbs/page-0.png` | PDF page 0 (`plot-30620.pdf`, recorded source) |
| C | `runs/run-d16-uat/work/plot-30620.png` | Raster twin (AutoCAD plot of the same section) |
| D | `runs/20260909-162008-agy-01-tracer/pdf/regions/p0-r1-preview.png` | Calibration region `p0-r1` (rect 32, 42.1 → 198.2, 271.3) |

## Parameter table (from `pdf/paths/../calibration/pdf-p0-30660.json`)

| Parameter | Value |
|---|---|
| Station | `Km30+660` (metres `30660`, canonical `30660`) — filename `plot-30620.pdf` is NOT identity (D-07) |
| Region rect (page space) | [32, 42.1, 198.2, 271.3] on page 0 (page 612×792) |
| H anchors | (153.5, 149.04) → (37.75, 149.04); page distance 115.75 ↔ real 10.77 m |
| s_h | 0.09304535637149028077753779698 m per page unit |
| V anchors | (153.12, 149.04) → (153.0, 179.16); page delta 30.12 ↔ real 2.80 m |
| s_v | 0.09296148738379814077025232404 m per page unit |
| tim / datum | (153.5, 149.04); datum elevation 305.09 |
| Gate state | calibration **approved** (row `03a4c837…`, `agent_param`, `human_confirmed: false`); geometry **never proposed** |

## Đối chiếu note (Pitfall-5, CONTEXT D-…:131)

`28.021 m² existing-design` vs `608.26 m² K95` is a **type/scope difference** between old
reports — NOT an expected match and NOT a formula-bug verdict. It is not compared in this
walk; any layer area computed after geometry approval is reconciled against the approved
sample, not against this pair.

## Artifact hashes (sha256)

| sha256 (first 16) | Bytes | Artifact |
|---|---|---|
| `95059f3fa42cf3ec` | 47500 | PDF page 0 thumb |
| `24db54b2e033fbcc` | 327055 | Raster twin plot-30620.png |
| `cf93529505e8d108` | 296608 | DWG work-copy full render |
| `c5556a9f3ef55094` | 134081 | Region p0-r1 preview |
| `ab4fa2e26efc0ce5` | 1024 | Calibration proposal JSON |
| `0a349b418959d208` | 2803358 | Path candidates page-0.json |
| `6c5dad9e47f07319` | 693072 | Source PDF (recorded) — **unchanged** |
| `5d92882653a169ab` | 16834720 | Source DWG (read-only) — **unchanged** |

Full hashes match `run.json` (`6c5dad9e47f0…`) and the template DWG (`5d92882653a169ab…`);
both work copies hash identically to the template.

## Geometry-pick candidates (page-0 strokes in region, for the confirm step)

Longest stroke polylines per color — proposed roles are GUESSES for the engineer to
confirm or correct on displayed content (D-13: reviewer sees picks on the original
before approving):

| Color (RGB) | n strokes | Longest | Candidate role (unconfirmed) |
|---|---|---|---|
| cyan (0,1,1) | 53 | 443.8 | layer boundary candidate |
| yellow (1,1,0) | 13 | 530.3 | layer boundary candidate |
| dark green (0,1,0.247) | 27 | 221.7 | layer boundary candidate |
| black (0,0,0) | 52 | 233.0 | hiện trạng candidate |
| gray (0.502,0.502,0.502) | 63 | 177.2 | frame/dim candidate |
| green (0,1,0) | 109 | 76.8 | mostly short ticks |

## Human confirm checklist (what closes D-16, per ROADMAP SC3 / D-02)

- [ ] Scale/tim/datum confirmed on displayed content (panels A–D agree)
- [ ] Color → role mapping confirmed (which line is hiện trạng / K95 / K98 / ranh lớp K)
- [ ] Geometry picks → proposal → overlay reviewed → `--approve-geometry` (recorded `agent_param`, supporting evidence only under MAP-07 Branch A)
- [ ] Đối chiếu numbers computed after geometry approval and saved as path+sha256
- [ ] Source hashes still `6c5dad9e…` / `5d928826…` after the walk

Under MAP-07 **Branch A** (decided 2026-09-09): the approve row stays `agent_param` /
`human_confirmed: false` — supporting evidence only; UAT-01/MAP-07 remain open until a
host-mediated elicitation accept is wired and used.