# cpco — integration

How the other modules and the frame meet the Coordination module. The rules are in [SPEC.md](SPEC.md); the decisions in
[DECISIONS.md](DECISIONS.md).

## 1. Files

| File | Role |
| --- | --- |
| `meta.js` | id `cpco`, application `company`, level 2, title, files, reads, writes, `titleOf` |
| `module.js` | mount / unmount; the two tabs « Mes disponibilités » and « Semaine »; the views (`?view=`), `dispos` by default |
| `dispos.js` | the pure part: path, bounded reading, categories, operations, ISO weeks (no page, no storage, no network) |
| `dispos_view.js` | the view « Mes disponibilités » |
| `week.js` | the pure part of the « Semaine »: files of a week, assignments of the week, day, rank, free, pieces of a day, hours, chips |
| `week_view.js` | the view « Semaine » (read only) |
| `test/dispos.html` | the bench of `dispos.js` (case N316) |
| `test/week.html` | the bench of `week.js` (case N318); the screen is case N319 |

## 2. Data

- Reads `disponibilites/` (this pilot's weeks; every pilot's file of the week shown for the « Semaine », listed by `data.list`) and
  `config/disponibilites.json` (the airline's categories, never written).
- Reads `missions/affectations.json` (the index of the assignments, written by Missions; merge `keyed:assignments:mission+pilot+role`)
  for the « Semaine », never written. Each line goes through `lineOf` of `modules/missions/assigned.js`, imported as it is (the
  precedent: `modules/maps/pilot.js` imports `../missions/drawers.js`); `meta.files` lists it for I26. A change of the form of a line
  is Missions' business: the « Semaine » follows `lineOf`.
- Writes `disponibilites/<TRI>/<week>.json` of the device's trigram only, merge `record` (one file per pilot and per week, one writer).
- `titleOf`: « Disponibilités ABC, semaine 2026-W52 » for a write waiting for the synchronisation.

## 3. The entry in Company

The frame mounts only the modules of its table (`frame/app.js`, `APPS.company.modules` and `tabs`): until the frame adds the line
`{ id: 'cpco', label: ['Coordination', 'Coordination', 'Koordination', 'Coordinación'], icon: 'calendar' }` and its tab, the address
`?app=company#cpco` opens the first module of Company. Case N317 adds the line by the route of `frame/app.js` while the table lacks it.

## 4. For the next lots

`dispos.js` and `week.js` are pure and exported: the assignment (L3) starts from `weekRows` (who is free which day) and the open themes
(`open`) of each category. The link to a mission is `#missions?open=<id>` (`week.js` chipOf).
