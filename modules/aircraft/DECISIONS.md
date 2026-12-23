# aircraft — decisions

- **31 Oct 2026 — the SPEC on § 10.35** (the user: « pas d'imat dans la fiche de base, c'est un type / variante ; l'ajout d'appareil,
  on doit pouvoir choisir ; créer un appareil lazy depuis les vols passés ; flotte perso et flotte partagée, les deux sur le git ; pas de
  paramètres moteur sur les appareils »; Simplification's counter-proposals and Features SOG's objections settled in § 10.35). Written
  before L1 as the state to reach, each rule still to build tagged with its lot (L0 AeroDB, L1–L5 here), today's rules with their case.
  Settled with Simplification for schema 2 of `fleet.json`: « Retirer » sets `state: 'retired'` and keeps the aircraft (hours, history,
  registration kept, so never re-proposed as seen in the flights), folded under « Retirés (n) »; « Supprimer de la flotte » is a second
  gesture for a typing error, refused for an aircraft with logged flights; schema 1 `operational: false` reads as `maintenance`, `true` or
  missing as `service`, `retired` only from a gesture; the site's `type` / `variant` kept as given; `sheetId` the type's sheet when one
  exists, else empty. M4 changes with L1. Objections answered (§ 10.35): the aerodb half is L0 (AeroDB's); registration-keyed sheets read as
  variants, converted only by a gesture; ids `C30J` / `C30J-<VARIANT>`; hours counted once per (registration, date, off-block), from `cr/`
  for the shared fleet and the pilot's own log for the personal one, never another pilot's log; the flight-plan identity of an airframe
  later on the aircraft, never in a sheet; a sheet-alone flight is `flight.aircraft = { sheetId, type }`, no new key; the shared fleet wins
  over a personal duplicate; both writers of `fleet.json` move to schema 2 together.
- **31 Oct 2026 — history, two kinds of maintenance, costs (the user's second and third requests; § 10.35 L6, L7)**: `events[]` holds
  what a person types in Maintenance (acquisition — the counter's hours when the aircraft joined, not a fake flight, which would count in a
  pilot's hours, the reports and the statistics —, check, overhaul, state change) with their cost; the « hours before the log » field of
  the first text became the acquisition event. Features SOG's objection, accepted: **no pilot terminal writes `airline/fleet.json`**
  (its merge rule is `record`, the newest file wins: events appended by several terminals would erase each other and Maintenance's
  edits); the hard landing is declared in the report (`cr/`) and read into the history, the derogation is computed at reading (at the
  flight's off-block, hours since the last check or overhaul at or above the sheet's threshold, or a hard landing before with no
  overhaul since), shown, never written. Thresholds, `hourlyCost` and `fuelDensityKgPerL` on the sheet (aerodb L0 bis); company defaults,
  the fuel price and the currency in `airline/settings.json`, written by Réglages (a card « Coûts et maintenance »), read here. Only an
  overhaul clears a hard landing; a calendar due date is shown when set, no calendar threshold computed. The fuel of a flight is the
  report's (`fuelUsed`, no new report field), Fuel's trip fuel only for the flight under way or planned (« estimation (plan) »); without
  a density when the units differ, no fuel cost, said. Nothing summed: the balance is a later roadmap item.
- **30 Oct 2026 — the SPEC as a state** (Simplification, the discipline of Fuel's 3a / 3b: each rule cites its case or « no case »,
  what became false removed). Removed as false: the **Registre** view (never built: the Flotte and Fiches tabs only; a registry search
  stays a debt), the type field's **completion** from the registry (it is free text with a line under it, « type absent de la base »),
  `aircraft/` in `meta.reads` (it reads `airline/` and `cache/aircraft/`), the **count** of the fleet's aircraft in the removal question
  (it names the sheet only), the status line linking to the Fiches view (it links to `#aircraft`); the history moved here or dropped:
  « As built », the editor « moved from Fuel, not rewritten », § 5 « Fuel's Fiches view » (done: Fuel's list is read-only, F79), the
  case plan and the order of the steps. New cases for the writes that had none: M12 (new sheet, a company type's sheet), M13 (a file
  imported), M14 (completion from another sheet), M15 (a ChatGPT reply). **No case** (debts): the EUROCONTROL completion (no invented
  APD record in the fixtures yet), the two exports, the RPM table read-only on a phone, a site paste after an edit (website's rule), a
  registry search view.
- **30 Oct 2026 — the module, the fleet first** (§ 10.34 lot A2, Features SOG; SPEC agreed by Simplification). Order: the
  schema field `maxCrosswindKt` (586a25b0f, in frame/aerodb/sheets.js since the AeroDB session is closed), then this shell and
  the Flotte view, then the sheets, the imports, and the removal of Fuel's editor. The editor opens in place of the list,
  not in the frame's sheet primitive (the map's draggable panel). Every write of the fleet reads the file just before and
  changes one aircraft (the website module writes the same file from a pasted page; `record` on both sides). A type the
  base does not know is kept and said (« Type absent de la base »), never refused; the registration is the key and must
  be unique. Seven rows then « N autres » (seven elements per screen). Cases M1–M5 (area M, reserved by V3 Frame).
- **30 Oct 2026 — the sheets editor, moved from Fuel** (§ 10.34 lot A2, step 3). The « Fiches » view is Fuel's code moved to
  `modules/aircraft/sheets.js` (`createSheetsView(host)`) and `sheets_texts.js`, **not rewritten**: the logic stays aerodb's
  (`AeroDBSheets`, `sheets.put` / `remove`), Fuel's globals became the closure state, the `fu-` CSS classes became `ac-`. Fuel is
  untouched (its editor is removed in a later commit, SPEC § 5), so the two editors coexist for now. Added: the origin and
  date under each filled field (`sheets.origins`; a field without a value shows none; an unstamped field shows aerodb's
  fallback « base V2 »), a search on the list, the tabs Flotte / Fiches kept in `cache/aircraft/ui.json`,
  `#aircraft?sheet=<id>` (consumed once), and the status line `cache/aircraft/status.json`. The cards of the two views carry
  `data-pane`, the tabs `data-view` (the M1–M5 selectors follow). Left out: « Utiliser » and « Depuis le dernier OFP »
  (a flight and an OFP are Fuel's, not Maintenance's). Cases M6–M11.
- **30 Oct 2026 — Fuel's editor removed** (step 5). Fuel keeps its « Fiches » list read-only, with « Utiliser » and links to
  `?app=maintenance#aircraft?sheet=<id>`; `perf_prompt.js` moved here (`git mv`). Details in modules/fuel/DECISIONS.md.
- **1 Nov 2026 — an import of several sheets, one review at a time but said** (the user pasted thirteen ChatGPT sheets: « bug », a
  review titled « Changements proposés » with no sheet, the English note proposed for replacement by a reply that describes itself).
  Each review of an existing sheet says « Changements proposés : <name> » and its rank i / n; an existing sheet without any change is
  passed without a click; « Passer cette fiche » writes nothing and goes to the next; the end notifies written / unchanged / skipped;
  « Annuler » drops the queue (before, the queue stayed and came back at the next « Appliquer » of anything); an existing `notes` is
  proposed unticked; the field « notes » is named ×4. Case M19.
- **1 Nov 2026 — the type field completes** (Simplification relaying the user: « aucune complétion sur le type », adding an H145): the
  list of Fuel's aerodrome fields (`modules/fuel/suggest.js`, the same component) under the Type field of the fleet editor; sources:
  the types of the base (`searchTypes`, prefix of the code or of a word of the model, case-folded) with « fiche <id> » when a sheet has
  that type, then the sheets whose id, name or type contains the text; seven at most. A choice writes the type code only: the fleet is
  schema 1 (no sheet field, `sheetId` waits for L1). Case M20.

- **2 Nov 2026 — the data read as written by any pilot** (security audit line 157): since § 10.36 (one project token per pilot, push on main) every file of data/ — `airline/fleet.json`, `aircraft/sheets/`, `missions/`, `airline/settings.json` — is read as written by any pilot: numbers bounded, keys by own(), texts through esc, never a path or an address taken as it is, an unreadable file said and ignored. Checked at every new reader. Here: the fleet and the sheets
  are shown through esc, written through `fleet.js` / aerodb (`sheets.put`, ids made safe by `fileOf`); the site's page addresses
  (`modules/website/model.js` `pageUrl`, read from `airline/settings.json`) are now links or readings only when they read as an http(s)
  URL without credentials (case M21; counter-test: without the check, `javascript:alert(1)/log` and `https://u:p@…` came through).
- **5 Nov 2026 — lot D** (Simplification's brief, fiches SOG-0011, 0014, 0023 a): the ChatGPT gesture lost with Fuel's editor
  (4044dc8ba) comes back as in V2: one button copies the request and opens chatgpt.com (copy first: a tab opened before takes the
  focus away and the clipboard refuses), M22. The two fuel fields explained under the field, the density refused out of 0.5–1.0
  (the bound of `PROFILE_FIELDS`, the same that `fuel_units.js density()` applies), M23. The JSON sheet is the only source; the
  module reads no `.lnmperf` but through its import; aerodb's automatic `.lnmperf` follow (`lnmAuto`) is reported to D4 — it may be
  why the user « remet sans cesse ses fiches à jour ».
- **5 Nov 2026 — an RPM curve that goes down is said** (SOG-0015, the ergonomics session): the first pair of RPMs where the flow goes
  down while the RPM goes up (the table's rows without altitude, and the cruise) is said above the table and its row is orange; the
  sheet is never corrected (the S210's 6 700 rpm row stays the user's). M24.
- **6 Nov 2026 — fuel read and typed in kg, lb, l or US gal** (SOG-0032, the ergonomics session's criteria): the editor showed the
  sheet's stored unit only. A choice of four units (mass / volume and their flows) converts at display and at reading through
  `frame/lib/fuel_units.js`; the stored unit never changes, an untouched field is compared with the text it was shown with and keeps
  its stored value (otherwise an lb sheet read in kg and saved would drift by rounding). The review still shows the stored values.
  M25; counter-test on 94849e74b: no unit choice (the case errors on the missing control).
- **6 Nov 2026 — curves per altitude are the rows sharing `altFt`** (SOG-0028, V3 spec § 10.37 C, challenged): the design asked for
  `cruise.curves = [{ altitudeFt, points }]`; the sheet already carries per-altitude rows (`rpmFuelCurve[].altFt`, the « ft » column,
  the ChatGPT template asks for it) and Fuel already interpolates on the rpm within an altitude, then between the two altitudes around
  the level (`FlightPerfModel.mapAt`). A second field would be two sources of one datum, so the curve of an altitude is its rows. Done
  today: the monotony hint of SOG-0015 per altitude (before, only the rows without altitude were checked), kept a hint, not a refusal
  (a sheet read from a file stays readable; SOG-0015's decision). Proposed for later, not done: the editor grouped by altitude, a
  `tasKt` per row, the lnmperf import / export of per-altitude rows (frame/aerodb/sheets.js, AeroDB's). M26; counter-test on b6c95e829
  (sheets.js of the base, texts kept): the 8000 ft curve going down is not said.
- **6 Nov 2026 — « Proposer depuis les mesures », step 1 without the launcher** (SOG-0052, the user: « intégrer l'appli
  fuelperformance en v3 … calculer les paliers, produire les courbes rpm / niveau / consommation, comparer avec la BDD, mettre à
  jour la fiche »). The phases come from the simulator module's CSV (never guessed); the FuelDashboard's reading, eligibility and
  weighted median are ported to `modules/stats/phases.js`, pure; the screen is a button and a ticked list inside the RPM table's card
  (no new card, rule 13), and the ticked points go to the draft only, so the ordinary review stays the one gate (JSON one source,
  SOG-0023). Not ported today: the dashboard's merging of neighbouring rpm groups, climb and descent proposals, the launcher reading
  the Output folder (step 2, AeroDB). M27; counter-test on ae008ef42 (sheets.js of the base): no picker (the case errors on it).
- **9 Nov 2026 — folding groups per altitude and a TAS per row** (SOG-0028 (3) and (4), the ergonomics session's decisions): the
  groups are a view of the same rows (no second field, the inputs keep their row index, so reading the editor is unchanged); one
  curve keeps the flat table, so a sheet without altitudes looks as before. `tasKt` is an optional key of a row, kept by
  `normalize`; Fuel reads it by the flow's rule (F102). The ChatGPT template does not ask for it (its schema unchanged). The lnmperf
  part (5) is a proposal to AeroDB: an .lnmperf has neither rpm nor altitude, so its import creates no row (it fills the cruise
  values, as today); its export takes the curve nearest `cruise.refAltFt` at the cruise rpm when two rows frame it. M28.
- **9 Nov 2026 — the Output folder through the launcher** (SOG-0052 step 2, AeroDB's job `stats/output`, 5f03149b8): called like
  `fetchProcedures` (`ctx.launcher.job('regen/job', { set: 'stats', verb: 'output', args })`), the module declaring the route; the
  status is asked once per editor opened on a computer screen; the texts read go through `measureTexts`, the computation the file
  picker uses too (no second path). File names from the launcher are bounded and checked before they are shown. M29.
- **9 Nov 2026 — « Courbes » in the RPM table's card** (SOG-0055, the ergonomics session's decision: the drawing lives in Appareils,
  the flight tool adjusts the flight, not the data). A fold of the existing card rather than a new card (the editor is already over
  seven elements; rule 13); inline SVG, colours from the frame's chart tokens so the design and the night follow; the measured points
  are the ones on screen (never kept). M30.
- **9 Nov 2026 — the fleet of the current airline** (V3 spec § 10.38 step 1): the path is the airline's `root` + `fleet.json`,
  checked by shape (never a path taken as is from data, audit 157); « Personnel » writes under `pilot/<trigram>/airline/perso/`, so
  the module declares `pilot/` like Fuel. The Fleet view of Maintenance is the « Compagnie › Flotte » of the lot (no company module).
  M32.
- **9 Nov 2026 — provenance as a mark, sources per card, explanations in the help** (SOG-0057, V3 spec § 10.43, the ergonomics
  session's decision after looking at the TBM 900 at 1280): twenty « base V2 · 11/01 » lines under the fields were the noise. The
  mark keeps the information one tap away; the card's « Sources » line says what the card is made of; the five-line explanations
  of SOG-0011 moved to the help with an anchor each. The warnings (monotony, measured deviation, « À compléter ») stay where they
  are. M33; counter-test on a18ffd53f: six provenance lines under the fields.
- **9 Nov 2026 — « Compléter depuis une autre fiche… » chooses nothing in advance** (SOG-0073, the user: « on choisit de modifier la
  caravelle, et c'est « douglas dc-3 » qui apparaît »): the select showed its first option as if it were the open sheet. A button and,
  on demand, the aircraft search (the Flight step's), the open sheet excluded. M34.
- **9 Nov 2026 — the unit in the module's sticky head, not in the frame's header** (SOG-0074, challenged and half accepted): the unit
  belongs to a sheet or a quote, not to the application; the editor's head stays at the top with the unit. M35.
- **10 Nov 2026 — whose fleet, and the name as the button** (SOG-0190, user: « dans la page de flotte, on ne sait pas de quelle compagnie on
  parle. … le bouton est à droite, la souris est à gauche… un simple titre cliquable suffirait »): the Fleet head says the airline and its
  kind (the source of SOG-0181); in Fiches the sheet's name opens it (the whole line too), the lone « Modifier » / « Créer la fiche » at
  the end of the line removed; « Ajouter » no longer pushed alone to the right (the 390 capture showed it on a line of its own). M37;
  counter-test on origin/v3: « Flotte » alone.
- **10 Nov 2026 — a converted value is shown with two significant digits** (SOG-0220, user: « la conversion des unités ne garde que 2
  chiffres significatifs (à l'affichage). si l'utilisateur change les données, on prend ce qu'il a saisi. 12407.61611576491 lb/h n'est
  pas une donnée utile… »; the ergonomist proposed three, the user kept « DEUX » at 18 h 06). Converted: a value brought to the reading
  unit, or a value the sheet keeps with more than three decimals (what an import's conversion left: the S210 and the TBM9 of the user's
  repository hold them); typed: shown as typed. The sheet keeps its value until the field is edited (`fuelRead` compares with the text
  shown). M38; counter-test on origin/v3: « 429.9014112605113 ».
- **11 Nov 2026 — the Fleet in Compagnie, the Sheets in Maintenance** (SOG-0231, the user: « 2 entrées » of Compagnie, not a fourth
  application; V3 Frame's survey). The module reads `view` from the address (consumed once) and shows one view; V3 Frame adds the
  entries (`frame/app.js` APPS). « Registre des missions » has no V3 screen (the list of Missions is its derived view): nothing coded,
  the ergonomist writes its design. M39; counter-test on origin/v3: the two-view bar shown.
- **11 Nov 2026 — « aéronef », not « appareil »** (SOG-0242, the user: « aéronefs »): in French an aeroplane or a helicopter is an
  « aéronef » (the module's title « Aéronefs », « Maintenance › Aéronefs », « Aucun aéronef : cherchez-le. », the counts); « appareil »
  stays the phone, tablet or workstation (« sur cet appareil »); replaced one by one, never globally; en / de / es unchanged. M41.
- **12 Nov 2026 — « Propriétaire ou exploitant », « En vol »** (SOG-0268, the user: « « exploitant » et « exploitation ». qu'est-ce à
  dire ? »): the field says « Propriétaire ou exploitant » with one line (« une compagnie, un aéroclub, un particulier »), the group title
  « Exploitation » becomes « En vol », the callsigns say what they are for with an example. M42 (red before: « Exploitation »).
- **12 Nov 2026 — « Créer F-BHHH » and « Rechercher sur rzjets.net » when the search finds nothing** (SOG-0269, SOG-0271): what was
  typed, as a registration when it has the shape (fbhhh → F-BHHH; an N-number or a typed dash kept), opens a new aircraft with it; the
  third-party site opens in a new tab at the registration (a link, the pilot's gesture: no launcher call, no reading of its pages, no
  host added). The button carries `data-newreg` (a `data-reg` was taken for a row of the fleet by the click handler). M43.
- **12 Nov 2026 — the French register on the Fleet** (SOG-0270, the user's three uses; AeroDB 7c6ec44ae, verb `aircraft/registry`,
  read only, through `regen/job` already declared: no launcher access widened). (1) Under « Aucun aéronef ne correspond », a registration
  the register knows: « F-BHHH : CESSNA 172 S (registre français, données du …) » and « Créer à l'identique » (then the primary gesture,
  the empty « Créer F-BHHH » second). (2) In a new aircraft, the registrations of a type (seven, then « n autres », « plus de n » when the
  answer is truncated), the source and its date cited; one chosen fills the sheet. (3) The home aerodrome only when the register carries
  it; it fills the base field only when it has the shape of an ICAO indicator. The type: the register model is a LABEL; the proposed
  code is the one of the local type base whose model has a word EXACTLY equal to a word of the label (« PA-28-181 » gives PA, PA28,
  PA28181) and whose name carries the register's maker, one candidate only, else « non reconnu » (« SR22 » never becomes SR2T); said
  « suggestion, à vérifier ». `absent` → « registre non déposé sur ce poste » and the link to Data. No person's name shown nor asked;
  the rows are bounded and escaped (a deposited file is untrusted); nothing is written but the sheet the pilot saves. M45 (red before,
  fake launcher in the contract's shape). The maker: the reader gives it only when ten aircraft or more carry it (a homebuilder is a
  person; AeroDB bcb60f834, Sécurisation); empty, the line says « <model> · constructeur non précisé »; no label, key or type is ever built
  from the maker alone (it only narrows the type candidates); a row without model is dropped.
- **13 Nov 2026 — « Le déposer dans Données » leads to Data › French register, in Maintenance** (SOG-0315, point 4; found by Réglages,
  written by Features SOG): the two links of the line « Registre français non déposé sur ce poste » were `#data` — inside the Company
  application, which has no Data module, the frame fell back on its first screen (« Ma compagnie »), what the user saw. Now
  `?app=maintenance#data?registry=1` (relative to the frame's page, same tab): the Data screen of Maintenance opens its fold « Registre
  français des aéronefs » and keeps it in view (Réglages, L126 / L127). M45 checks the address (red before: `#data`).
- **13 Nov 2026 — SOG-0313: a created aircraft in the list at once; no shadow left on the type field** (user: « à la création d'un aéronef,
  pas de refresh au retour à la liste … il n'apparaît qu'avec un aller retour sur une autre page » ; « rémanence d'un ombrage sur la saisie
  du type oaci »; written by Features SOG): (1) an aircraft created from the search (« fbhhh » → « Créer F-BHHH ») came back to a list
  still filtered on « fbhhh », which `FL.matches` compared with « F-BHHH » letter for letter — « Aucun aéronef ne correspond » until the
  search was gone. Now the search ignores separators on both sides (« fbhhh » finds F-BHHH), and a saved aircraft the search would not
  find clears it. (2) `.ac-sug { display: grid }` beat its `hidden` attribute: the closed list of type suggestions stayed drawn, two
  pixels of border and its shadow under the field. `.ac-sug[hidden] { display: none }`. M46 (red before: the closed list drawn).
- **13 Nov 2026 — SOG-0220 refused: four significant digits at most, the user's rule** (« Ah. pardon. j'avais dit « deux chiffres
  significatifs » … après la virgule… oui, trois ou 4 chiffres avant la virgule, max 2 après si moins de 3 chiffres avant. au total, max
  4 chiffres significatifs »; written by Features SOG). `convShown` (exported, pure, sheets.js) replaces the two significant digits of
  10 Nov: four significant digits at most, no decimal once the integer part has three digits, two decimals at most otherwise —
  12 407,616 → 12410, 847,36 → 847, 84,736 → 84.74, 8,4736 → 8.47, 0,84736 → 0.85. A typed value stays as typed; the sheet keeps its
  value until the field is edited (unchanged). M47 (the five examples, red before: no rule), M38 and M25 read the new rule.
- **13 Nov 2026 — SOG-0270 (refused on 13 Nov, 17 h 00): the fleet's search is the sheets' search plus the fleet** (« recherche
  « caravelle », qui fonctionne partout ailleurs, ne donne rien »). `fleet.js` `typesFor(q, {search, sheets, n})` (pure) gives the types
  that answer — the local type base (`searchTypes`: designator, usage name, model word) then the register's sheets by name, code or
  type, a type once; `matches(ac, q, types)` also keeps an aircraft whose type is one of them. Order on screen (the ergonomist's): the
  fleet's aircraft, then the types (« Caravelle — S210 : ajouter un aéronef de ce type », a new aircraft with the type filled), then
  « Créer <immatriculation> » only when nothing answers. The types are asked once per entry and the list redrawn in place, the field
  keeping focus and caret. M48 (red before).
- **16 Nov 2026 — SOG-0341: without the launcher, the French register PUBLISHED in the data repository answers** (the user: « comment le
  téléphone appairé peut-il avoir les infos ? »; Q-0060; AeroDB publishes `registry/fr_immat.json`, c790bf7d6, frame/aerodb/INTEGRATION.md:
  « read it as an UNTRUSTED input »; written by Features SOG). `registry_read.js` (pure): `rebuildRegistry` is the launcher's
  `registry_fr.rebuild` — own `columns` exactly the five names, `rows` a list of 300 000 at most, each kept row exactly five strings,
  cleaned (control characters AND format marks, 80 signs), a registration of the expected form, a model; the maker of fewer than ten
  aircraft recounted and emptied (a homebuilder is a person: « constructeur non précisé »); the date AAAA-MM-JJ or ''; any other key ignored;
  another form → null (nothing read, nothing said). `lookupRegistry` is its `lookup` (registration without dash, or every word of the type in
  maker + model; `truncated`). The module declares `registry/` read under the policy `reference` (on demand) and reads it only WITHOUT a
  launcher (`regAsk`: with one, the verb `aircraft/registry`, which itself falls back on the published file); rebuilt once per session;
  the cited source is the page's text (REG_CREDIT), never the file's. In a new aircraft, the search by type is offered without a launcher
  once the published register is read (inserted at the head of the editor, nothing else redrawn). Rows go through `regRow` and every text
  is escaped as before. Without a published register: nothing said, as before. M49 (red before).
- **16 Nov 2026 — SOG-0385: a ChatGPT reply — every value it GIVES is stamped « chatgpt »; the preview says what it carries for the
  table** (the user, 16 h 37: « après une requête chatgpt, il manque le tableau rpms / fuel flow / altitude. les champs trouvés par chatgpt
  après requête manuelle sont identifiés comme issus de la v2 »; written by Features SOG). Reading of the user's sheets (structure only,
  nothing copied): the turboprop of the capture HAS its table in the sheet (ten rows, stamped « chatgpt ») — its fold « Table régime /
  débit » simply had no « Sources » line (sourcesOf was computed for the PROFILE_FIELDS groups only); the helicopter imported next has no
  row, ChatGPT having said in its description that it found no usable correspondence (said nowhere by the import); the aerodb reader
  drops a row without readable RPM or fuel flow with a floating note only (« rpmFuelCurve[0] »). The stamps: `registry.stamp` stamps
  CHANGED fields only, so a value ChatGPT gave equal to the V2's kept « base V2 ». Now (1) `gptGiven(reply)` lists the fields the reply
  gives (a value, not null nor empty; the table when it has a row; neither identity nor the reply's own texts), carried by the preview;
  `applyReview` passes those still ticked to `storeSheet`, which sets them in the `_fields` of the next sheet (`{ at, source }`), which
  `stamp` keeps (it merges old and next `_fields` before stamping the changed ones) — registry.js unchanged; (2) the table's fold says its
  sources (`[data-rpmsources]`); (3) the preview says « Aucune ligne de table régime / débit lue dans la réponse… » and each row of the
  reply the reader refused (« Ligne 1 de la table refusée : régime ou débit illisible (—) »), from a bounded reading of the reply's raw rows
  (`gptRawRows`: the JSON of the code block, a key « rpmFuelCurve » four levels deep, 200 rows; never used to fill the sheet). M50 (red
  before: three values equal to the V2's not stamped; no note).
- **17 Nov 2026 — SOG-0399, the two flat allowances of the alternate are fields of the sheet** (the ergonomist, 17/11 at 10 h 00: two
  lines of the schema granted to Features SOG in frame/aerodb/sheets.js, these two only, in a commit of their own). « Dégagement ·
  remise des gaz (min) » (`alternate.goAroundMin`) and « Dégagement · approche (min) » (`alternate.approachMin`), group « Piste et
  alternat » unchanged, optional numbers bounded 0 to 60 (the 6th element of PROFILE_FIELDS: out of range, said, nothing written);
  the word of the screen is « dégagement »; labels in four languages (sheets_texts.js FIELD_TX). Fuel reads them (F246); empty, its
  defaults. M51 (red on the parent: no field).
- **18 Nov 2026 — SOG-0490: the « Base » field of an aircraft is the shared aerodrome field** (the ergonomist's defect: a plain input).
  `createAdField` (frame/lib/ad_field.js, SOG-0465) is created at mount with `keys: ['base']`; the input carries `data-k="base"` beside
  `data-f="base"`, a `[data-adline="base"]` line under it and one `[data-adsug]` list; keyboard, focus-out, pointer and click are delegated
  like Fuel's; `stop()` at unmount. Seven proposals at most; a helipad list code (« LF418 ») is a full code. What is saved does not change:
  the code of a pick, or the free text as typed (an unknown base is never refused). Nothing else changes in the sheet. M52 (red on the
  parent: no list, no name line).
- **18 Nov 2026 — a shared callsign field over the known fleet** (SOG-0488; the user: « quand on saisit un callsign, on est censé avoir une complétion pour trouver le callsign et le type… en fonction de la flotte connue »; the ergonomist: a common field like the aerodrome field, reused in the workshop and the assignment form; V3 Frame's agreement for the new file of frame/lib).
  `frame/lib/callsign_field.js` reads the aircraft registry through `ctx.aerodb.aircraft().search` — the same rows as the fleet search, so it knows what the fleet knows — and the list of `suggest_list.js`.
  A callsign is one line even when several aircraft carry it. Their types and two registrations are shown in the line, and the type is filled only when ONE type is known for it: we never guess between two.
  Third-party text is checked against the registry's forms (callsign `[A-Z0-9 -]`, twelve signs; type two to eight; registration ten) and escaped; anything else is not shown. Mes appareils is unchanged (its own field). Bench F274.
- **25 Nov 2026 — a tap opens the aircraft's sheet; its title is its readable name; one registration, one aircraft** (SOG-0635 lot 1, the user: « un clic modifie. on voudrait avoir les détails d'un appareil », « S210 n'est pas un titre humain », « F-… et F…, c'est le même »). Decision (2) of SOG-0190 (« the name of the aircraft is the button that opens its editing ») is WITHDRAWN by the ergonomist: an aircraft is read a hundred times for once it is changed. A tap opens the sheet, read only, with what the form already knows; « Modifier » is a button in it. The title is the model of AeroDB's types catalogue (`label(code)` = « model (CODE) »; the fleet record has no name field, and the variant is not a name), else the type code; a name the catalogue lacks or gets wrong is a data fact for AeroDB, never patched here. The identity of a registration is `normReg` (capitals, no dash nor space) — no table of national marks; shown: the stored form in capitals, the one with the dash when two forms exist; the input loses its spaces. Two records already doubled (SOG-0314): one row, the sheet says « 2 fiches pour la même immatriculation : … » and offers « Garder …, retirer … », removed after the question only — and the question SHOWS what leaves (the relay, same day: « rien de supprimé sans que le pilote le VOIE »): under its sentence, the fields where the removed record differs from the kept one, « {form label} : {its value} » (existing labels only, no new sentence; nothing listed without a difference; no merge of the data — an addition if the ergonomist wants it). Case M53, red before; M3, M4, M52 reach the editor through the sheet. The manual (four languages) follows before the release.

## 9 December 2026 — the address leads to a field, and to the creation of a type (SOG-0872; case M54)

- **What**: the user: « compléter la fiche » led anywhere but to the sheet when the sheet did not exist. The ergonomist: Fuel's link ALWAYS leads
  to the sheet of the type, on the field « longueur de piste minimale »; never a list to search in.
- **Done**: the address takes `new=<type>` (the creation of `newFor(type)`, the gesture of « Créer la fiche » of the list, moved into a function)
  and `field=<path>` (`revealField`: the field's group opened, the field centred and focused, once); a sheet created from the address opens in its
  editor after « Appliquer » (`applyReview`). Both keys bounded: a type of 8 letters or digits, a path of letters, digits and dots.
- **23 Dec 2026 — the RPM table on a phone: read in a table, typed row by row in the frame's box** (the ergonomist, mockups 1 and 2 at
  390; Frame named the block: `.f-modal`, as Missions' bricks, not `frame/lib/sheet.js`, which is the sheet of a fixed view under a map).
  Closes the debt « the RPM table read-only on a phone » of 30 Oct (no case then): K2713. A first mockup (six unlabelled inputs per
  row) was refused: a wall of fields, the reading lost. The box is `rpm_dialog.js` (no word of its own); its fields are read by the
  editor's reader (`readRpm`, `data-rpm` / `data-rk`), so the computer table and the box write the same way. **The typing of a row on a
  phone waits for `.f-modal.f-form` (Frame, after the tag)**: measured at 390 × 420 (a keyboard on a phone of 844 px), the dialog is
  centred and inside the window (63 → 357 px) but capped at 70vh (294 px) for a content of 347 px, so « Fermer » (350 → 394) is under
  its own edge; not worked around (moving « Fermer » to the top would be a second block of the frame). The ergonomist then lowered the
  condition on that measure (a table without its typing is not delivered: the reading and the box go together): the box is delivered
  before f-form when, at 390 × 420, the field with the cursor is in view, the rest (« Fermer » included) is reached by scrolling inside
  the box, and the veil or Escape closes without loss. The veil did not close (the frame's `modal()` has that gesture only with
  `danger`): it closes in `rpm_dialog.js`, like « Fermer ». K2713 checks the three.
