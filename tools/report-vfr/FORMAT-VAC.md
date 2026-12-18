# Format VAC — extension 1.0 du JSON cible schema 2

## Automatic source calibration extension

Epoch 37 reads adjacent printed LAT/LONG pairs whose labels may contain spaces,
with strict DMS bounds and sha256/page/text-span proof. Their role remains an
unqualified published reference pair. When an existing calibration fails, native
upright graticule captions may supply missing readable controls; competing
minutes, unread digits or missing reference hemispheres remain unknown. Positive
old calibrations are unchanged. Existing tick, residual, aspect and source-frame
checks still apply. New helpers vac_reference_pair.py and vac_graticule_labels.py
must accompany the reader and its source fingerprint. No consumer is wired here.


## Primary drawn geometry and metadata-only entry signs

The [VAC/VACH contract](../../docs/technique/VAC_VACH_READER_CONTRACT.md) and
AeroDB SPEC define the current wire shape. Curved MG/MD entry indications are
metadata only, never primary drawn geometry. Full/partial published tracks use
at most 15 characteristic positions TOTAL, with measured approximation error.
Unique source text/pictogram masks can support explicit reconstructed sections;
old statements below about retaining native gaps describe raw evidence only.
Every reconstruction is separate proof, not a change to native source commands.
Aircraft defaults to all; exact published categories, green helicopter source
ink, purple departures, altitudes and additional source captions remain
metadata. VACH is kept separate. Source-only diagnostics cannot be drawn as
flight tracks. Epoch 36 and all source helper fingerprints require owner review;
no consumer or active data is changed by this source-reader delivery.


`data/sia/vac/index.json` (version 1.1) contient l’inventaire VAC/VACH, les SHA-256, les noms, l’ordre des tests, `processingScope`, `complete` et le bilan `summary`. Les états sont `inventoried`, `extracted` (sélection relue), `automatic` (candidats), `needs_georeferencing`, `text_only`, `stale_review`, `error`. `sourceAirac: null` signifie inconnu. Un traitement terminé peut contenir des erreurs : consulter également `errors`.

`data/sia/vac/<OACI>.json` conserve l’enveloppe des précédents `sia/vfr` (`schema`, `ad`, `source`, `analysis`, `points`, `routes`, `notes`) et ajoute `vac`. Les anciennes données ne sont reprises que si leur empreinte correspond. Le statut obsolète d’une interprétation antérieure n’est pas effacé par l’extraction vectorielle.

| Chemin | Contenu |
|---|---|
| `vac.sources.VAC/VACH` | Fichier, SHA-256 et taille |
| `vac.terrainElevationFt` | ALT AD lue dans la première page |
| `vac.fatoElevationFt` | ALT FATO distincte, si publiée |
| `vac.charts.<type>.pages[]` | Page PDF à partir de 1, dimensions, calage et aperçu |
| `pages[].features[]` | Tracés relus : circuit, report_route, helicopter_route |
| `features[].segments[]` | Sous-chemins distincts du PDF, sans raccord automatique |
| `segments[].vertices[]` | Identifiant stable, WGS84 courant/source, PDF XY et objet vectoriel |
| `vac.circuits[]` | Piste, MG/MD/null, ALT, HGT, référence verticale, variantes, conditions et page |
| `vac.procedureSequences[]` | Ordre des points par piste et conditions, distinct de la géométrie |
| `vac.corrections` | Nombre appliqué, identifiants obsolètes, date |
| `vac.correctionPatch` | Corrections appliquées à cette écriture cible |
| `vac.extractionMode` | `reviewed_selection` ou `automatic_candidates` |
| `vac.circuitCandidates[]` | Couples ALT/HGT sans attribution à une piste, à interpréter |
| `vac.quality.unresolvedMapPages[]` | Pages dont le graticule n’a pas pu être résolu |
| `vac.reviewSha256` | Empreinte des sélections relues utilisées, sinon `null` |

Coordonnées géographiques `[longitude, latitude]`, WGS84. PDF XY : points PDF, origine en haut à gauche. Les identifiants de sommets sont `<OACI>:<VAC/VACH>:p<page>:<C/L><objet>:s<sous-chemin>:v<sommet>`. Ils ne sont stables que pour cette source et cette version de sélection/échantillonnage. `sourceSha256` empêche leur réapplication à un autre PDF.

Chaque sous-chemin devient une route `LineString` séparée dans `routes[]`, avec `featureRef` commun, `partial: true` et `aircraft: fixed/rotary`. Les interruptions graphiques sous les annotations sont raccordées lorsque leurs extrémités se font face, sont collinéaires et appartiennent à la même sélection relue. Ces segments portent `origin: cartographic_continuation`, les références des fragments sources, la longueur du masque en points PDF et le motif. Leurs extrémités réutilisent les identifiants des sommets existants.

`features[].directionArrows[]` représente les inclusions et les flèches publiées. Chaque marqueur conserve son symbole source, sa position, son azimut, ses références de sommets et ses décalages. Sa position suit les points corrigés. Les marqueurs sont aussi exportés dans `routes[].directionMarkers` pour le segment qui les porte. Un pictogramme d’avion ou d’hélicoptère n’est pas numérisé comme un contour de trajectoire.

Le départ LFRN 32 porte `kind: mandatory_departure`, `mandatory: true`, `phase: departure`, `runways: ["32"]`, `direction: forward` et `joinsFeatureRef`. Son tracé violet et sa flèche sont distincts des inclusions.

Les sommets graphiques détaillés restent dans `vac` ; les points publiés sont dans `points`. Les coordonnées `lat/lon` y sont aussi conservées pour les consommateurs du précédent format. Les repères publiés sans code ont des codes internes et `isOfficialReportingPoint: false`.

## Parcours automatique

`vac_auto.py` ne contient pas de listes d’objets propres à un AD. Il récupère les libellés de coordonnées des fontes anciennes `/MT`, les rapproche des graduations bleues et ajuste les axes. Deux repères distincts par axe sont nécessaires ; un ajustement incohérent est refusé. Les hémisphères proviennent de l’en-tête du terrain, avec référence VAC réutilisable pour la VACH du même AD. Ce calage interne n’est pas une validation indépendante de précision.

Les traits candidats ont `kind: automatic_track_candidate`, `status: candidate`, `direction: unknown`, `runways: null` et `mandatory: null`. Le violet est conservé comme signal de départ potentiel, sans inférer automatiquement son caractère obligatoire. Les restrictions restent dans les consignes sources. Les valeurs manquantes ne sont pas assimilées à une absence de restriction.

`batch-report.json` résume le passage. `automatic-readiness.json` conserve le passage sans sélections manuelles sur les quatre AD, pour vérifier le repérage des traits et du graticule. Les résultats relus continuent à être utilisés pour ces quatre cartes.

Les clés de site comprennent les codes OACI à quatre caractères et les identifiants locaux `LFxxx`. Les noms `AD-3.<code>.pdf` et `FR-AD-3.<code>-fr-FR.pdf` sont reconnus. S'ils coexistent, la carte graphique reste la source principale ; la fiche descriptive est conservée dans `vac.sources.VACH.supplements` et ses textes dans `notes` avec `sourceSupplement: true`. Ses numéros de page ne sont jamais interprétés comme ceux de la carte principale. `source-coverage.json` recense les documents représentés, les compléments et les documents hors fiches par site.

## Corrections pour refaire le parseur

`data/sia/vac/corrections/<OACI>.json` est indépendant du JSON cible :

```json
{
  "schemaVersion": "1.0",
  "icao": "LFAJ",
  "coordinateOrder": "longitude,latitude",
  "points": [{
    "id": "LFAJ:VAC:p1:C231:s0:v0",
    "sourceSha256": "empreinte du PDF",
    "coordinates": [0.0, 48.7],
    "sourceCoordinates": [0.0001, 48.7001],
    "deltaLonLat": [-0.0001, -0.0001],
    "sourcePdfXY": [164.3, 375.6],
    "deltaPdfXY": [-0.8, 1.2],
    "chartKind": "VAC",
    "pdfPage": 1,
    "reason": "Repositionnement dans le lecteur"
  }],
  "fields": [{
    "id": "LFAJ:04:normal",
    "chartKind": "VAC",
    "sourceSha256": "empreinte du PDF",
    "values": {"hand": "MG", "altitudeFt": 1600, "heightFt": 1000}
  }]
}
```

Exemple de structure uniquement : les coordonnées et les décalages ci-dessus ne sont pas des données à appliquer. Le serveur recalcule lui-même les décalages à partir de la base, valide les coordonnées et l’empreinte et conserve l’historique.

Un point de report publié peut être corrigé même si le calage de la page n'a pas été résolu : `deltaLonLat` reste calculé, tandis que `sourcePdfXY` et `deltaPdfXY` valent `null` en l'absence de coordonnées graphiques utilisables.

`base/<OACI>.json` est la sortie avant corrections, régénérée par le parseur. Le rafraîchissement relit `corrections` et produit le JSON cible. `history/<OACI>/` conserve les versions antérieures aux écritures du lecteur. Les corrections obsolètes sont listées et non appliquées.

Le serveur écoute uniquement `127.0.0.1`, refuse les origines étrangères, exige un jeton de session pour écrire et un SHA-256 de version pour prévenir les écrasements concurrents. Les deux actions de sauvegarde ont chacune leur propre contrôle de version. Aucun endpoint d’exécution de commande ni de chemin d’écriture arbitraire.

## The frame of the page coordinates (added by the suite, 8 December 2026, SOG-0843)

*Amended on our side, on the user's words of 8 December 2026 (« faites les modifs et amendez la spec de fabrication des lecteurs le cas échéant »); no change of the tool is asked.*

The coordinates of a page (`widthPt`, `heightPt`, `calibration.longitude` / `latitude` `[p0, v0, p1, v1]`, `mapBoundsPdf`, `boundsPdf`, the `pdfXY` of the workbench references) are in points from the **top-left** of the page. Measured on PDFs made for the cases of the suite (K1505, K1506: /Rotate 90, a CropBox inside the MediaBox):

- `vac_auto.py` and `vac_parser.py` read **pdfplumber**: the frame is the **MediaBox after /Rotate**; the CropBox is ignored. `widthPt` x `heightPt` is the MediaBox after /Rotate.
- The workbench (`chart-review-ui.js`, `chart-workbench.js`) takes the clicks on the picture of the page rendered by **pdfium**, which is the **CropBox after /Rotate**, stretched to `widthPt` x `heightPt`.

The two are the same frame only when the CropBox equals the MediaBox. A viewer (pdf.js, the Map) draws the CropBox after /Rotate. The suite does not change these files: at the build of its per-page chart file (`tools/aero_charts.py`, `author_frame`) it puts both calages in PDF user space with the geometry of the page (MediaBox, CropBox, /Rotate) read by its own child (`tools/pdf_geo_child.py`, first three pages). A reader that writes page coordinates in the future should write them in PDF user space, or name its frame.

## The verdict of a published circuit (added by the suite, 9 December 2026, SOG-0855, line Q-0353)

*Amended on our side, on the user's words of 9 December 2026 at noon (see the rules below); the tool is asked for the hardening, not changed by us.*

**The rules of the user** (his words: « une carte est lue. si un tracé MG ou MD est dessiné, elle le récupère. Si on a un doute, on affiche « consulter la carte, et ouvrez un défaut ». s'il n'y a pas de vac mais des cartes IFR, c'est probablement un terrain non prévu vfr. on n'affiche rien. mais c'est MG par défaut. si on n'a pas de carte (exemple, une altisurface, ou un LF12345), ou que la carte affiche clairement qu'il n'y a pas de tdp préférentiel, c'est MG règlementaire. on l'affiche. MG, parce que le pilote est à gauche, il a donc une meilleur visi. définit ce qu'il faut pour durcir le lecteur vfr et permettre de conclure à l'absence de signe. »). Consequence for the reader: the ABSENCE of a published circuit sign is a positive verdict that must be proved, and any failure to prove it is a doubt. The suite shows the regulatory left hand only on an absence concluded by the reader or on an aerodrome with no chart at all; it never invents a circuit, a rectangle or a default hand from a doubt.

**Verdict.** One per runway, in a closed list: `main-gauche`, `main-droite`, `deux-mains`, `absence`, `doute`. Two hands drawn are `deux-mains`, never a choice between them: the suite shows both drawn circuits (the user, 9 December 2026, afternoon), and the verdict is `deux-mains` with both hands, in the same shape as any other verdict.

**Closed reasons of the doubt:** `page-image`, `piste-non-trouvee`, `texte-et-dessin-en-conflit`, `plusieurs-candidats`, `detecteur-en-echec`, `page-illisible`.

**Evidence** carried with the verdict: the pages read, the detectors played, what each found.

**`absence` requires ALL of the following:**

- **a.** every page is read, and the sheet is a vector sheet (an image sheet gives `doute`);
- **b.** the runway is found and cross-checked with the thresholds of the base;
- **c.** one detector per family of sign (loop, fork of the final, arrows, written mention), played in a zone around the runway, and every one returns « nothing »;
- **d.** closed terms searched in the text, with no result; a text that speaks of the circuit without a drawing read gives `doute`;
- **e.** a pair of invented cases per detector, and a reference list of real aerodromes kept by the author (at least one per family, absence included); a disagreement gives `doute` for that family. The reference list is given by the author (the user, 9 December 2026, afternoon): LFRN, LFRS, LFST, LFTW, LFPN, LFBD, LFLJ, LFLC, LFMI, LFMD, LFLE, LFMX. They are public aerodromes, so the list is written here; their PDF stay with the author, the cases of the repository stay invented, and the expected verdict of each aerodrome comes from the author. The author added, the same afternoon, LFSB to the list of the difficult circuits (thirteen aerodromes with LFRN, LFRS, LFST, LFTW, LFPN, LFBD, LFLJ, LFLC, LFMI, LFMD, LFLE and LFMX) and LFPB with the expected verdict `absence` (no circuit published on its chart), the reference of the family « absence »;
- **f.** a verdict dated with the cycle of the VAC and the version of the reader.

**Two additions to the specification (the user, 9 December 2026, afternoon).**

1. **A VFR departure or arrival route is not a circuit.** The reader recognises it by its label (`DEP` / `ARR`) or by a path that does not come back to the runway; otherwise it is `doute`, never a hand.
2. **Helicopter circuits on a FATO form a family of their own**, rendered with the kind of aircraft (the same verdict list, the aircraft kind next to the verdict).

**A preferred hand (the user, 9 December 2026, afternoon).** `deux-mains` may carry a PREFERRED hand (`MG` or `MD`) when the chart marks it, including a cardinal side (« south-east ») that the reader turns into a hand by the QFU of the runway. If the translation is not sure, there is no preference (`null`), never a guess. The preference does not change the verdict: both circuits are still drawn.

**Expected verdicts of the reference list** (given by the author, the user, 9 December 2026, afternoon; MG = left hand, MD = right hand). Their PDF stay with the author (the extract of the LFRN VAC stays out of the repository) and the cases of the repository stay invented:

- LFPB: `absence` (no circuit published).
- LFRN: runway 28 MD; runway 10 MD and MG (`deux-mains`); runway 32 MG, plus a departure route (not a circuit, point 1); runway 14 MD; 32R and 14L as 32 and 14.
- LFRS: runway 21 MD; runway 03 MG.
- LFST and LFTW: both hands (`deux-mains`).
- LFMN (added): helicopters on the FATO, MD or MG on the sea side (the helicopter family, point 2); runway 22R/L MG; runway 04R/L MD.
- LFPN: runway 07L/R MD; runway 25R/L MG.
- LFBD: MG everywhere.
- LFLJ: no expected verdict, `doute` is accepted.
- LFSB: runway 33 MD; runway 15 both hands.
- LFLC: runways 26, 26R and 01 MD; runways 19, 08 and 08L MG.
- LFMI: both hands, preferred hand MD on runway 15 and MG on runway 33; helicopters: published circuit to follow.
- LFMD: runway 17 MG; runway 35 MD; runway 04 MD; runway 22 MG.
- LFLE: both hands. The user corrected the preference reference on 14 December: « GD pour la 14, MG pour sa sœur [32] ». The retained original has SOLID 14 MD / 32 MG, and DASHED 14 MG / 32 MD. Stroke meaning/preference remains unqualified until source legend/meaning is established; do not retain the earlier opposite reference as an automatic fact.
- LFMX: « compliqué »: both hands, preferred direction to the south-east.

The list of the reference aerodromes is now complete (the author, 9 December 2026, afternoon).

**Where the suite stands today** (bdd6cd9ba, `circuitReading: 1`): the reader returns, per runway and per hand, an attribute row from the fork of the final (`hand`: `MG` or `MD`, `status: check`); it returns no verdict, no evidence and no absence. The suite reads two rows of one runway as `deux-mains`, a runway without a row as unread (never as an absence), and serves nothing as `absence` until the reader returns it with the six conditions.


## Native complex-track candidates (source-only extension)

`vac.nativeTrackCandidates.VAC/VACH[]` retains per-original-page native geometry reports (schema 1), including long curved paths, separate source subpaths, exact-endpoint components and attached arrow evidence. The complete contract and bounds are in `frame/aerodb/SPEC.md`, “Native geometry of complex VAC tracks”. PDF coordinates explicitly use the rotated MediaBox, top-left points. Original commands, sha256 and physical page remain available; no datum or geographic coordinates are invented. The reader epoch is defined once in `vac_auto.CIRCUIT_READING`.

These are **unclassified native tracks**, including visual approach/departure geometry; they are not confirmed circuits and must not be counted as such. `complete` remains false and the source verdict remains doubt. No gap, crossing, rectangle, runway link or preferred hand is inferred. A visually closed component is not an operational circuit verdict; an empty page is not absence. The owning reader/assembler keeps the existing final-turn attributes and generic candidate features separately. This channel creates no new route, map layer or AeroDB registration automatically. Source/base crosschecks and geographic/semantic qualification belong after reading. Old candidate annotation continuations are not adopted by this source-exact geometry channel.

The earlier description of importing legacy results does not override the current source-reader purity guard: source interpretation never reads an old product; review corrections and exact whole-result cache reuse are assembler concerns.

## Source font, runway-table and axis evidence

The automatic source path preserves four supplemental per-page channels: `vac.fontLabelCandidates`, `vac.runwayTableCandidates`, `vac.runwayAxisCandidates` and `vac.nativeCircuitCandidates`. Each is keyed by VAC/VACH and retains original sha256/physical page. Explicit font differences decode native positioned words, including rotated glyphs; unknown glyphs stay unread. The RWY/QFU table retains its own physical cells. Those text positions never locate runway thresholds on the map.

Source diagram axes come from bounded filled strip/wide-stroke families and unique reciprocal headings, with printed runway-name evidence. Their endpoints are drawing measurements only; no base, true/magnetic conversion or geographic threshold is supplied. L/R resolution requires the same source's explicit parallel designators. The native source report keeps short turns, return bends and long loops separate. Only a uniquely associated final-turn glyph can add a check-status hand attribute, with original commands, source arrow/strip references and name/heading positions. Both hands retain distinct paths. Return bends/loops, masked gaps and ambiguous axes remain review candidates, never full circuits or an absence conclusion.

The complete pure APIs, measured tolerances and count/work/output bounds are in SPEC under “Bounded native VAC font-label observations”, “Positioned VAC RWY/QFU table facts” and “Source diagram axes and native circuit indications”. Reader epoch is defined solely in vac_auto.CIRCUIT_READING and changes with these source-reading changes. Consumers must support that epoch and fingerprint all imported helpers. This source path is automatic_seed/extract_automatic; a direct circuit_rows caller does not acquire its new evidence automatically. The author does not alter the PDF child, launcher gate or registration. Complete source/base and absence qualification remains after reading.

## Extended source caption corridors and fill paint

Immediate reciprocal degree captions keep their established precedence. If no immediate reciprocal pair is read, the source-axis reader can use two explicit captions inside finite inward-axis corridors (-100 through +10 PDF pt, lateral 15 pt). Contradictory or duplicated local pairs remain ambiguous. A same-page, same-value positioned heading caption may extend final-arrow reach to at most 20 pt beyond itself, capped at 120 pt. No caption is guessed from a nominal runway number and no line is extended or joined. The original source axis and native circuit paths are unchanged.

A PDF dash state applies to stroked outlines; it cannot perforate a filled strip. Valid filled runway shapes remain readable with an inherited dash, whereas dashed wide strokes remain unqualified. The reader epoch changes with both source-reading behaviors. Per-runway source observations and all incomplete-family/base/absence caveats remain in force; geographic and operational qualification is still after reading. See the roadmap's 14 December per-reference table for retained-original results and pending forms.


## Typed aircraft-pictogram source directions

The automatic source reader additionally preserves vac.aircraftGlyphCandidates, vac.greenTrackCandidates and vac.pictogramCircuitObservations, keyed by VAC/VACH and physical source page. The original sha256/page identifies every report. Grey fixed-wing and green rotorcraft pictograms orient native source fragments only when the complete measured glyph and a unique named source strip agree. Two original fragments remain separate: the masked gap is recorded as geometryAdded=false, never bridged. Source observations carry aircraftKind and handMethod=published_aircraft_pictogram, status=check and requiresReview=true. They remain outside untyped vac.circuits; the caller must explicitly review/support this typed contract. See SPEC, “Aircraft-pictogram direction observations on source VAC pages”, for the closed contracts and all limits.

The retained LFRS landing page supplies 03 fixed-wing MG and 03 rotorcraft MD. It does not establish a hand for the opposite runway or an operational preference. One legacy hand observation never means that the other hand is absent. Specifically LFLE 14 remains incomplete against the human reference of both hands, MG preferred, and LFMI 15 remains incomplete against its both-hand reference. Dashed alternative branches are currently unread, not forbidden. Missing runway/hand associations stay unread; an empty record is never an absence certificate. The country ledger retains the full twelve-reference replay table, including LFRS, LFLJ and LFMX.


## Explicit PDF stroke patterns and source final turns

The automatic source path additionally retains publishedTrackCandidates and publishedTurnCandidates. The original dash array/phase accompanies every retained native path; nativeTrackCandidates remains solid-only. Separate source commands and paths are never bridged, and independent circular dot symbols are not reconstructed as a dashed path. Complete grammar, limits and failure variants are specified in SPEC, “Published native stroke patterns and positioned final-turn evidence”. Only a unique positioned source arrow/runway/heading indication supplies a new check-status hand; an ambiguous suffix on a parallel runway stays unread.

The retained LFLE original now supplies 14 MG+MD and 32 MG+MD. Solid versus dashed stroke meaning and the human preferred-hand reference remain UNREAD; both extracted hands do not certify operational permission or preference. LFMI's retained original supplies 15 MD and an additional 33 MG, while the other requested hands remain unread because the independent-dot family is not yet resolved. LFLC adds 01 MD and 08 MG. Empty readings and missing additional hands never mean absence or prohibition. New source rows remain in the established source observation channel, with exact paths/patterns, original sha256/page and requiresReview=true; the caller/assembler still owns qualification and integration.


## Interior arrows, separate source paths and turn styles

vac.arrowPathCircuitCandidates retains arrow-directed native curved-path observations even when the arrow lies inside a path. A uniquely named source strip qualifies the final hand. A second upstream source path can be retained only through the tightly bounded native-line ink-overlap proof in SPEC; source commands stay separate, geometryAdded=false, with native endpoint/station/residual evidence. No masked gap or closest endpoint is bridged. Source order reversal does not change the indicated traversal. The retained LFLJ original now supplies 22 MD from two source paths, with their two arrows; its drawing overlap has a 0.0132-pt residual at a 1.9812-pt station. These are source drawing measures, never survey/geographic precision or proof of a complete operational circuit.

vac.strokeHandCandidates retains both source turn styles, including hands already read by the older grammar. For LFLE it preserves SOLID 14 MD / 32 MG, DASHED 14 MG / 32 MD. It deliberately has no preferred flag: a printed style, a preferred QFU in another paragraph and a user reference are distinct evidence. The latest human correction supersedes the older reference; source interpretation still says preference-unread without a supported publisher legend/meaning. Original sha256/page, exact patterns, turn commands and review state stay available. No caller/launcher gate, active data or AeroDB wiring is changed.


## Short-dash curves and heading-only return paths

The source reader separately keeps shortDashTrackCandidates/shortDashTurnCandidates. The new family preserves explicit thicker native short-dash paths, their exact width/array/phase and charged geometry, rather than connecting independently painted dots. A small native inflection is retained without smoothing and only under the cumulative counterturn rule in SPEC. Standard source geometry channels are unchanged. The retained LFMI original now gives both hands for 15 AND 33; LFMD adds 04 MD / 22 MG to its 17 MG / 35 MD source observations. These remain review-required source attributes, with no preferred/sole-hand or complete operational route inferred.

returnLoopCandidates additionally preserves the large OPEN path on the LFMX approach sheet with its two original arrows and opposite published references: 021° MD and 201° MG. Each traversal keeps the exact native commands/points and a reversal flag. It ALWAYS has runway=null: those heading references are not invented runway numbers 02/20 and do not silently select one of the separately named strips on the landing sheet. The original source gap remains open. Geographic placement, individual strip association, source meaning/conditions and preference remain unqualified. The full APIs, provenance, closed reasons and actual bounds are in SPEC under “Explicit thicker short-dash source turns” and “Open return paths with opposed published heading references”.


### Aircraft-specific forward-turn evidence and literal conditions

Source epoch 28 additionally retains `forwardCategoryCandidates` and
`circuitTextCandidates`. The former attributes only an existing exact runway/hand
observation to one explicit aircraft pictogram aligned with its native forward
bend. It preserves the symbol gap, retains both command orientations, refuses
ambiguity and never borrows a category for a sister runway or another hand.
The per-family summary can therefore distinguish source indications for powered
aircraft and gliders on one named runway, while the global runway remains doubt.
This does not certify operational use, complete geometry or a preferred hand.

The latter quotes circuit/aircraft/runway-use terms on every original PDF page,
including text-only sheets. Quotes retain sha256, physical page and exact supplied
text offsets, with literal family mentions separately identified. Their binding
is explicitly `unbound-source-context`, interpretation `unresolved`. A quote
mentioning helicopters, a glider activity or a preferred QFU must not be used to
assign a drawn curve, infer permission or replace a missing preferred hand.
`no-source-terms` is not a pattern-absence certificate. Empty/unread text and
budget failure stay visible. VAC and VACH remain separate original documents.

The caller owner must review epoch 28 and include both new modules in its source
fingerprint; this delivery registers or installs nothing. Legacy raw circuit
indications keep sourceOnly=true/verdict=doute; no consumer may recover a global
hand by ignoring those markers. Detailed schemas and bounded refusal semantics
are defined in frame/aerodb/SPEC.md, not by an airport reference expectation.


A family summary also retains directly read pictogram hands when the independent
legacy circuit lane is unread. It reuses their original native symbol, two source
paths and named source-axis proof; it does not calculate a new runway or hand.
Such observations stay separated by exact aircraft family/runway/source page,
under the joint source budget, with global doubt and review still mandatory.
Absence of a legacy record is never a reason to erase positive typed proof.


### Native caption overprints

The source owner groups only pairwise-close identical native degree captions,
retaining every original occurrence and one actual canonical position. It reads
axes from original records first; a bounded retry can name previously unnamed
strips, without changing positive source-axis proof, geometry or calage. Ambiguous
near-caption chains remain ambiguous. headingOverprintCandidates contains the
full proof; no heading becomes a runway number by arithmetic.


### Endpoint turns, arrivals and explicitly declared styles

endpointTurnCandidates retains a local native turn ending inside its own painted
arrow and associated with one published named source axis. Its full original
path and selected native command indices stay unchanged. It can read a shallow
branch or a local final turn on a long composite path without interpreting the
whole path as a complete traffic circuit. Native counterturn is charged
cumulatively. Every raw hand now also has sourceRole=unqualified-turn, alongside
sourceOnly/doute; arrival vs circuit and operational permission remain open.

routeLegendCandidates keeps an explicitly printed ARR/DEP, point and runway
legend and matching dash-dot native paths, separately from circuit and helicopter
geometry. It does not paint a connecting segment, infer aircraft kind or use a
user annotation color. A shared geometric portion is not permission to merge
arrival/TDP roles. Every consumer must retain this distinction.

An optional source drawingConvention=circuit-strokes-v1 can select the documented
representative solid/long-dash symbol family. It is never inferred from a country,
source name, another runway or a prohibition. Without selection it reads no new
category. Even when selected, sharedUse remains unqualified and explicit category
proof has precedence. Round-dot and thin/other styles remain unsupported; they
cannot be called powered/glider or non-preferred by elimination. The declaration
is part of the cache key, never of the document's byte identity. No source profile,
Map/AeroDB caller or active file is installed by this reader delivery.

The owner must explicitly review epoch 33 and fingerprint the new caption,
endpoint, route-legend and drawing-convention modules. Source epoch 30 contains
the isolated caption fix. Complete schemas/bounds are in frame/aerodb/SPEC.md.


### Reviewed-selection characteristic positions

vac_parser VERSION=0.3.0 applies the same entry/track separation to explicit
reviewed selections. A selected entry subpath cannot erase another plotted
subpath of its object. A feature's entire section set shares fifteen positions;
if endpoints alone do not fit, drawable=false and sourceSelection/unread survive.
No blind occlusion stitching remains in this reading path. The current-AD review
parameters, source/model and feature outputs are bounded independently; invalid
calibration or absent selected source pages/vectors refuse clearly. Changes to a
shared source helper must advance every affected owner version and fingerprint.


### Metadata-only entry runway identity

Epoch 38 preserves entry signs as metadata and reuses a unique same-source
native turn's exact fragment/hand proof when its runway is otherwise missing.
Multiple runway candidates stay unassigned. Existing names, hand and aircraft
scope survive; two categories on one runway are not collapsed to one main.
A genuine drawn full/partial circuit stays drawn. The new helper dependencies
and epoch-38 launcher classification are integration-owner tasks, not performed
by this source-reader delivery. Acceptance of epoch 36 is a separate decision.
