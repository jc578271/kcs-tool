# D-16 UAT — D-06 preview (Km30+660, run `20260909-214932-d16-30660`)

Hướng 2 walk on the new plot. Agent_param only. MAP-07 Branch A: this does not close UAT-01.

## Displayed content (open side by side)

| Panel | Artifact | Role |
|---|---|---|
| A | `templates/…/BVHC dao dap dot 13.dwg` | Read-only source DWG (hash `5d928826…`) |
| B | `runs/20260909-214932-d16-30660/pdf/thumbs/page-0.png` | PDF page 0 thumb |
| C | `runs/run-d16-uat/work/plot-30660.png` | Raster twin |
| D | `runs/20260909-214932-d16-30660/pdf/regions/p0-r1-preview.png` | Region 180,530 → 700,740 |
| E | `runs/20260909-214932-d16-30660/pdf/overlays/pdf-p0-30660-overlay.png` | Picked existing (cyan) + design (red) |

On-page identity: `Cọc: 30-33` / `Km: 30+660.00` / `MSS: +284.00` / `CĐHT:305.09`.

## Hashes

| sha256 | Bytes | Artifact |
|---|---|---|
| `72ec24f2b16c1dca43a9650a4947e5e3ef235a69d17b181d788ada5ada7f4f9d` | 15210 | page-0 thumb |
| `eed4b51d9a30f7603b8a53e0686c24f04111ad117ff14f701e7658cfd5ebb402` | 139741 | raster twin |
| `66f16803792012df12645444678cfea6770505849abe57849d16250a065d88d4` | 40944 | region preview |
| `cf2d883927da7d7747a8c1a7f85abb1b66c874a740d930924a4394e47d275a3d` | 47345 | overlay |
| `43de180784041892214f2a47258213613453cbb747f989c529e93b6be7d091dc` | 1164 | calibration JSON |
| `8789e11a3ea46ba21514df58f0d42f6a2ea03ab76515ed3ee16801c9ab5ff069` | 2504 | areas.json |
| `511aa5b0703a87fbe2dce06caff7a28adffa12fae8fd0177696179e6cc97f0d0` | 187349 | source PDF |
| `5d92882653a169abf2f648f8eb568384258079a8f45ce51bf56fb3ddc29e3859` | 16834720 | source DWG |

## Human confirm checklist (still open under Branch A)

- [x] Source hashes still `511aa5b0…` / `5d928826…` after the walk
- [ ] Scale/tim/datum — measured and persisted; **not** host-elicitation confirmed
- [ ] Geometry picks persisted; **not** host-elicitation confirmed
- [x] Đối chiếu saved as `areas.json` path+sha256: existing-design `655.2313815213707` vs golden design `608.26` (not a match; Pitfall-5)
