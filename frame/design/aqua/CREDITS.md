# Aqua — images

| File | Source | Treatment |
|---|---|---|
| `brushed.webp` | `shared/textures/brushed-light.webp` (ambientCG Metal009, CC0 1.0) | copied as is (256 px tile) |
| `day/<module>.webp` | V2 Aqua panels, light set `shared/deco/aqua/clair/panel-<theme>-w.webp` (generated for the project, ChatGPT) | copied, renamed by module |
| `night/<module>.webp` | V2 Aqua panels, dark set `shared/deco/aqua/panels/panel-<theme>-w.webp` (same) | copied, renamed by module |
| `pli-sealed.webp` | `shared/deco/aqua/pli-sealed.webp` on develop (V2 Aqua, generated for the project, ChatGPT) | copied as is (the same LFS object); the sealed envelope of the mission reader |
| `mission-page.webp` | `shared/deco/aqua/mission-page.webp` on develop (V2 Aqua, generated for the project, ChatGPT) | copied as is (the same LFS object); the paper of the reader pages, by day |
| `sheet-paper.webp` | `shared/deco/aqua/sheet-paper.webp` on develop (V2 Aqua, generated for the project, ChatGPT) | copied as is (the same LFS object); the paper of the mission registry and the workshop sheet, by day |

Module → theme: fuel = gear, maps = nav, report = ops, flightlog = aircraft, website = awards, atmosphere = time,
settings = radio, missions and cpco = ops, its `-t` variant (`panel-ops-t.webp`; 01/01/2027, the ergonomist). To change a module's scene, copy another theme's panel under the module's name (1100 × 550 WebP).
