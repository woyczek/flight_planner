# Mock-up: measured fuel flights (SOG-0869, batch 1) — mock-up only, no code

`mesures.html` is self-contained (invented flights and invented phase data; nothing is read or written). The address picks the state: `#liste`, `#sources`, `#vol`, `#vol-montee`, `#vol-croisiere`. Captures at 390 and 1280: `mesures_liste_*`, `mesures_sources_*`, `mesures_vol_*`, `mesures_vol_montee_*`, `mesures_vol_croisiere_*`.

- **List**: seven measured flights, one verdict chip each (« dans la fiche » within ±5 %, « au-dessus », « en dessous », « pas de fiche »), filters as chips (all / outside the sheet / one aircraft), « Sources » folded below.
- **Flight**: altitude and flow profile, the phase band under it (one button per phase, at least 44 px wide), then the phase table; tapping a phase zooms the profile on it, « Tout le vol » comes back. « Phases : celles du fichier de mesures. » is said once. A gap of more than 60 s (here 48′–51′) is left empty and said, never filled.
- **Phone**: no pinch zoom and no Ctrl + wheel hint (the hint shows only with a hover pointer); every phase is reachable by the band or the table.
- **Sources**: « {n} fichier(s) d'un ancien format écarté(s). » when some files are skipped.

## Second pass (the ergonomist's four touches and answers) — captures `mesuresb_*` (390 and 1280); the `mesures_*` captures of the first pass are superseded
- **List**: a flight never takes three lines — line 1 « 07/12 · F-ZBMG » in bold with the chip on the right, line 2 « PC12 · FL140 · 228 NM · 296 kg » over the whole width; the whole row is the link to the flight.
- **« Tout le vol »**: not drawn while the whole flight is shown; a link on the line under the band, only when the profile is set on a phase.
- **The gap**: « Pas de mesure de 48′ à 51′ (3 min). »
- **The sheet rule of `compare` wins**: where the sheet has no line at that level the cell is « — », never « ≈ … extrapolé »; under the table « Écart calculé sur les phases que la fiche couvre : {a} kg sur {b} kg. » ; in the list, a sheet that covers less than half of the fuel of the flight gives the neutral chip « fiche partielle » instead of a percentage (flight 07/12: 120 kg of 296 kg).
- **Tolerance**: one only, the one `compare` already uses (5 in the mock-up is a placeholder, no threshold of its own). **Band**: 44 px at least, the proportion is read on the profile.
