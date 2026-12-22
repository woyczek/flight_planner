# cpco — integration

How the other modules and the frame meet the Coordination module. The rules are in [SPEC.md](SPEC.md); the decisions in
[DECISIONS.md](DECISIONS.md).

## 1. Files

| File | Role |
| --- | --- |
| `meta.js` | id `cpco`, application `company`, level 2, title, files, reads, writes, `titleOf` |
| `module.js` | mount / unmount; the views (`?view=`), `dispos` by default |
| `dispos.js` | the pure part: path, bounded reading, categories, operations, ISO weeks (no page, no storage, no network) |
| `dispos_view.js` | the view « Mes disponibilités » |
| `test/dispos.html` | the bench of `dispos.js` (case N316) |

## 2. Data

- Reads `disponibilites/` (this pilot's weeks) and `config/disponibilites.json` (the airline's categories, never written).
- Writes `disponibilites/<TRI>/<week>.json` of the device's trigram only, merge `record` (one file per pilot and per week, one writer).
- `titleOf`: « Disponibilités ABC, semaine 2026-W52 » for a write waiting for the synchronisation.

## 3. The entry in Company

The frame mounts only the modules of its table (`frame/app.js`, `APPS.company.modules` and `tabs`): until the frame adds the line
`{ id: 'cpco', label: ['Coordination', 'Coordination', 'Koordination', 'Coordinación'], icon: 'calendar' }` and its tab, the address
`?app=company#cpco` opens the first module of Company. Case N317 adds the line by the route of `frame/app.js` while the table lacks it.

## 4. For the next lots

`dispos.js` is pure and exported: the planning of the centre (L2) reads every pilot's week with `readWeek` (an untrusted file per pilot)
and the categories with `categoriesOf`; the open themes (`open`) of each category are kept for the assignment (L3).
