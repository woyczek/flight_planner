# Mock-up: measured fuel flights (SOG-0869, batch 1) — mock-up only, no code

`mesures.html` is self-contained (invented flights and invented phase data; nothing is read or written). The address picks the state: `#liste`, `#sources`, `#vol`, `#vol-montee`, `#vol-croisiere`. Captures at 390 and 1280: `mesures_liste_*`, `mesures_sources_*`, `mesures_vol_*`, `mesures_vol_montee_*`, `mesures_vol_croisiere_*`.

- **List**: seven measured flights, one verdict chip each (« dans la fiche » within ±5 %, « au-dessus », « en dessous », « pas de fiche »), filters as chips (all / outside the sheet / one aircraft), « Sources » folded below.
- **Flight**: altitude and flow profile, the phase band under it (one button per phase, at least 44 px wide), then the phase table; tapping a phase zooms the profile on it, « Tout le vol » comes back. « Phases : celles du fichier de mesures. » is said once. A gap of more than 60 s (here 48′–51′) is left empty and said, never filled.
- **Phone**: no pinch zoom and no Ctrl + wheel hint (the hint shows only with a hover pointer); every phase is reachable by the band or the table.
- **Sources**: « {n} fichier(s) d'un ancien format écarté(s). » when some files are skipped.

## Questions for the ergonomist
1. The « Croisière » row shows « ≈ 164 kg · extrapolé » (greyed, never ticked) where the sheet has no line at that altitude: does that agree with the « no sheet at that altitude » rule of `compare`, which would leave the cell empty instead?
2. The band widths are proportional to the duration but with a 44 px minimum, so a 1-minute phase is wider than its time: acceptable, or one fixed-width band with the duration only in text?
3. List verdict tolerance: ±5 % as drawn (« dans la fiche »); keep, or a different threshold per aircraft?
