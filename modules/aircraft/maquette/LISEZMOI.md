# Mockup: manual corrections of the aircraft-type base (SOG-0882)

Files: `corrections_types.html` (standalone; the buttons at the top switch the state, or open `#liste`, `#alias`, `#type`, `#refus`, `#enregistre`, `#conflit`, `#lecture`), captures `corrections_types_<state>_390.png` (all seven states) and `corrections_types_<state>_1280.png` (liste, type, refus, lecture). **Every value is invented** (TOUCAN, MOUETTE, ZZ01, DR40 « Remorqueur » are not in the base).

## What it shows
- **Where**: Paramètres › Maintenance › Appareils, as a card of its own « Corrections des types d'aéronefs » (proposed; the ergonomist's « Maintenance › Appareils » is kept). Nothing in « Mes appareils »: the corrections are for the base, not for one aircraft.
- **A. Aliases** (`__aliases`): « name in use → OACI code of the type », one line each, « Retirer » on each; the line says who added it and when. The code typed is checked live against the base (« Dans la base : Planeur Exemple (ZZ01) »). A real OACI code can never be the name of an alias (the rule of `update_aircraft_db.py`), and the screen says so before the pilot tries.
- **B. Corrected types** (`__records`): find a type (code or name), then a sheet: at 1280 a side panel, at 390 the sheet comes FIRST on the page (never at the foot of a long page). Every field shows the base's value under it (« Base : L »); an empty field means « the value of the base »; only filled fields are written. The editable fields are the four the base keeps for every type: name (`model`), OACI class (`description`, e.g. L1P), wake turbulence (`wtc`: L, M, H, J), wing (`wing_position`: low, high, rotor…). A line of the list names the fields corrected (amber tags) and who did it.
- **C. Taking effect**: the corrections are applied by the next update of the base on a workstation with the launcher (`aircraft` job, `--overrides`); they do not change the base already published. The card says so and offers « Mettre à jour la base appareils maintenant » where the launcher is there, greyed with its reason elsewhere.
- **States**: value refused (the field in red with the rule, « Enregistrer » greyed with the reason beside it, nothing written); file changed since the read by another pilot (nothing written, « Relire et reprendre »); read-only (every gesture greyed with ONE sentence saying where to set write access); saved (floating notification, the new line appears).

## Proposed rules (to validate)
1. Written to `data/references/aircraft_overrides.json` of the data repository, WITH the sha of the file read (like the performance sheets); a changed sha is refused and the screen reads again (never a silent overwrite).
2. Bounded at write AND at read (the file is read by every pilot and by the launcher): at most 200 aliases and 200 corrected types; keys A–Z 0–9 up to 12 signs; name 80 signs; class 3 signs from a closed alphabet; wake L/M/H/J; wing from a closed list; no other field is accepted (the base keeps its own).
3. Level: « Expert », like « Publier la base appareils dans le dépôt des données » (the file is read by all).
4. No removal of a base value: a correction can only replace it; « Retirer la correction » returns to the base.

## Open questions for the ergonomist
1. Placement: a card in Maintenance › Appareils (this mockup), or a fold under « Types d'aéronefs » next to « Publier la base appareils… »?
2. Fields of a corrected type: only the four above (proposal), or also the engines (`engines`, `engine_type`) and the kind (`kind`: balloon, airship) that the base uses for lighter-than-air craft?
3. Taking effect: is « the next update of the base » enough, or should saving offer the update at once (it can take minutes) — the mockup offers it as a separate button?
4. Who is shown as the author of a line (trigram of the pilot's profile): kept in the file as a `by`/`at` pair per entry, or only in the commit of the data repository?

## Second version (the ergonomist's retouches, 9 Dec 2026): `corrections_pli.html`, captures `corrections_pli_<state>_390.png` (ferme, liste, alias, type, refus, enregistre, conflit, lecture) and `corrections_pli_<state>_1280.png` (liste, refus, conflit, lecture)
The first version (`corrections_types*`) is kept as the record of the direction that was validated.
- **A fold under « Types d'aéronefs »**, closed by default, titled with its count (« Corrections (4) »): not a card of its own. The neighbouring card is schematic here; the final capture is made on the real screen.
- **One line per item**: « TOUCAN → C172 · ABC, 3 déc. » with a « × » symbol button (accessible name « Retirer »); a corrected type is ONE line whose title « DR40 · Robin DR400 Remorqueur » is the link that opens its sheet (no « Modifier » button), the amber tags of the corrected fields follow.
- **Adding on one line**: « [Nom d'usage] → [Code OACI] [+] » (the live check « Dans la base : … » appears under the line only while typing); « [Code OACI ou nom du type] [+] » opens a type that is not yet corrected.
- **Sheet**: the value of the base is the placeholder of an empty field; « Base : … » is written only under a FILLED field; the list « Voilure » starts with « — (base : basse) », never empty.
- **A refusal is said twice, no more**: the rule under the field (« Refusé : L, M, H ou J seulement. ») and the cause under the button (« Corrigez d'abord la valeur refusée. »); the button stays disabled. No pink box.
- **Each correction says its state**: « appliquée » or « en attente de la mise à jour de la base ». At 390 a pending line wraps to a second line because of these words; alternative if the ergonomist wants strictly one line: a leading mark (✓ / ●) with the words as accessible name and the fold summary naming the pending count.
- **File changed**: what was typed STAYS in the fields after « Relire et reprendre » (the sheet is shown with the typed values and the note).
- **Saved**: a floating notification « Correction enregistrée : appliquée à la prochaine mise à jour de la base. » with the existing update gesture where the workstation has the launcher; no update is started by the save.
- **Author**: a `by`/`at` pair per entry in the file, displayed as an indication (bounded, by `textContent`); the commit stays the proof; no reading of the git history to draw a list.
- Level « Complet » (was « Expert »). Fields: the four only (engines and `kind` only if a V3 screen that reads them is named: none is, today).
