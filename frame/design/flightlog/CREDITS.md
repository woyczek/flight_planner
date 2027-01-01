# Carnet de vol (flightlog) — images

| File | Source | Treatment |
|---|---|---|
| `brushed.webp` | `shared/textures/brushed-light.webp` (ambientCG Metal009, CC0 1.0) | copied as is (256 px tile) |
| `parchment.webp`, `parchment-dark.webp` | `shared/textures/parchment.webp`, `parchment-dark.webp` (V2 textures) | copied as is |
| `day/<module>.webp` | V2 « Carnet de vol » panels, light set `shared/deco/flightlog/clair/panel-<theme>-w.webp` (generated for the project, ChatGPT) | copied, renamed by module |
| `night/<module>.webp` | V2 « Carnet de vol » panels, dark set `shared/deco/flightlog/panels/panel-<theme>-w.webp` (same) | copied, renamed by module |
| `pli-sealed.webp` | `shared/deco/flightlog/pli-sealed.webp` on develop (V2 « Carnet de vol », generated for the project, ChatGPT) | copied as is (the same LFS object); the sealed envelope of the mission reader |
| `mission-page.webp` | `shared/deco/flightlog/mission-page.webp` on develop (V2 « Carnet de vol », generated for the project, ChatGPT) | copied as is (the same LFS object); the paper of the reader pages, by day |
| `sheet-paper.webp` | `shared/deco/flightlog/sheet-paper.webp` on develop (V2 « Carnet de vol », generated for the project, ChatGPT) | copied as is (the same LFS object); the paper of the mission registry and the workshop sheet, by day |

Module → theme (the same as Aqua): fuel = gear, maps = nav, report = ops, flightlog = aircraft, website = awards,
atmosphere = time, settings = radio, missions and cpco = ops, its `-t` variant (`panel-ops-t.webp`; 01/01/2027, the ergonomist).
