# missions — integration

What the module will read and write, and how the other modules meet it. The rules are in [SPEC.md](SPEC.md).
**Status: lot 2 reduced built (31 Oct 2026): the module reads `missions/mission_registry.yaml`, the mission files and
`cr/reports/`; it writes nothing. The two `cache/missions/` files below are not written yet (§ 5–6).** The module's
`meta.reads`: `missions/`, `cr/`. « Préparer ce vol » is the address `#fuel?mission=<id>` (frame INTEGRATION, the table of
addresses).

## Files

| Path | Who writes | Rule | Read by |
|---|---|---|---|
| `missions/mission_registry.yaml` | the CPCO (V2 today) | the list of the airline's missions, read once per mount | missions |
| `missions/<LETTER>_<FAMILY>/<ID>/mission<ID>.yaml` (+ `summary<ID>.md`, `cartes/`) | the CPCO (V2 today) | one mission, read when opened; **never written by this module** | missions, maps (drawing), fuel (through `missionFlight`) |
| `missions/affectations.json`, `missions/<…>/<ID>/affectations.yaml` | the CPCO (V2 today) | the assignments; the crew's rendezvous of SPEC § 6 is added here, by the CPCO | missions, flightlog |
| `pilot/<TRI>/missions/<ID>.json` | missions (`drawers_view.js`), each pilot his own only | the pilot's record of a mission (SOG-0441): the play, the real departure, one key per drawer opened by gesture or finding; `record` merge; another pilot's record is read as an untrusted input (`drawers.js`, `docs/technique/AFFECTATION_MISSIONS.md` § 11) | missions |
| `cache/missions/seen_<ID>.json` | missions (`drawers_view.js`) | the openings of other pilots this device has seen (an open drawer stays open); policy cache | missions |
| `cache/missions/read.json` | missions | `{ <id>: read_at }`, the device's own "lu" (policy cache) | missions |
| `device/missions/assign_drafts.json` | missions (`assign_drafts.js`, its only writer; Coordination calls it) | the assignments kept as drafts: `{ drafts: [{ id, at, mission, form }] }`; policy cache, never leaves the device | missions, cpco (`readDrafts`) |
| `cache/missions/status.json` | missions | one status line (assigned missions with a rendezvous in the next seven days), `go: '#missions'` | frame (status block) |

- Pure rules in `frame/lib/mission.js` (reader of the three V2 shapes — since 10 Nov 2026 also the sheet's fields, bounded:
  `risks`, `teams`, `zones`, `rendezvous`, `turns`, `maps` (file names by a strict pattern, never a path), `objectives`, `payload`,
  `details`, `hasCoords`; `routeNm(mission)`; § 10.45 —, `missionFlight(mission, assignment?)`, `pagesOf`),
  benched without a browser.

## Addresses

- `#missions` opens the list; `#missions?id=<ID>` opens one mission; `#missions?id=<ID>&p=<n>` the reader at page n (the
  page is part of the address, SPEC § 5). `?id=` is not consumed: it is the module's own state, kept on reload.
- "Préparer ce vol" hands the flight to Fuel through Fuel's own door "Nouveau vol : depuis une mission" (`#fuel?mission=<ID>`,
  consumed by Fuel with `ctx.consume('mission')`, frame/INTEGRATION.md § 6.1); the module writes no flight.

## Contracts with the other modules

- fuel: consumes `missionFlight(mission, assignment)` (SPEC § 4) and writes the flight with `flight.mission = <ID>`.
- maps: draws a mission's points, zones and rendezvous from the same reader (SPEC § 8, lot 4); no event between modules.
- flightlog / report: a report carrying `mission: <ID>` makes the mission "volée" for this pilot (SPEC § 3).
- frame/design: `envelope()` and `book()` primitives (SPEC § 5), used by this module and later by the CPCO's registry.

## Pending documents: `meta.titleOf` (1 Nov 2026)

For the Synchronisation card of Settings (Simplification): `meta.titleOf(path, value)` gives the readable title of one of this module's
documents waiting to be synchronised — `[fr, en, de, es]`, or `null` when the value is absent or unreadable, or the path is not one of
the module's (Settings then shows the path). Pure, no reading. Case F85.

Here: `missions/…/mission<ID>.yaml` → « <ID> <title> » (the `title:` line of the text, same in the four languages).
