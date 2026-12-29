// Textes de la vue « Fiches » de Maintenance : [fr, en, de, es]. Les lignes de l'éditeur sont celles de Fuel (modules/fuel/module.js,
// V3 § 10.34 lot A2, étape 3), copiées avec le code ; Fuel garde les siennes jusqu'au retrait de son éditeur.

export const TX = {
  import: ['Importer un fichier', 'Import a file', 'Datei importieren', 'Importar un archivo'],
  paste: ['Coller un texte', 'Paste a text', 'Text einfügen', 'Pegar un texto'],
  newSheet: ['Nouvelle fiche', 'New sheet', 'Neues Datenblatt', 'Nueva ficha'],
  sheetCats: {
    helico: ['Hélicoptères', 'Helicopters', 'Hubschrauber', 'Helicópteros'],
    turboprop: ['Turbopropulseurs', 'Turboprops', 'Turboprops', 'Turbohélices'],
    jet: ['Réacteurs', 'Jets', 'Strahlflugzeuge', 'Reactores'],
    piston: ['Pistons', 'Piston engines', 'Kolbenmotoren', 'Pistón'],
    other: ['Autres', 'Others', 'Andere', 'Otros']
  },
  coType: ['Type de la compagnie ({n} aéronef(s)) : performances à renseigner',
    'Company type ({n} aircraft): performance to fill in', 'Typ der Fluggesellschaft ({n} Luftfahrzeug(e)): Leistungen einzutragen',
    'Tipo de la compañía ({n} aeronave(s)): rendimientos por completar'
  ],
  createSheet: ['Créer la fiche', 'Create the sheet', 'Datenblatt anlegen', 'Crear la ficha'],
  sheetsIntro: ['Fiches de la base partagée ; chaque changement est montré avant d’être écrit.',
    'Sheets of the shared database; every change is shown before it is written.',
    'Datenblätter der gemeinsamen Datenbank; jede Änderung wird vor dem Schreiben gezeigt.',
    'Fichas de la base compartida; cada cambio se muestra antes de escribirse.'
  ],
  missing: ['À compléter : {list}', 'To complete: {list}', 'Zu ergänzen: {list}', 'Por completar: {list}'],
  missingFamily: {
    rpm: ['régimes', 'rpm', 'Drehzahlen', 'regímenes'],
    speeds: ['vitesses', 'speeds', 'Geschwindigkeiten', 'velocidades'],
    cruise: ['croisière', 'cruise', 'Reiseflug', 'crucero'],
    rates: ['varios', 'rates', 'Steigraten', 'velocidades verticales'],
    flows: ['débits', 'fuel flows', 'Verbräuche', 'consumos'],
    taxi: ['roulage', 'taxi', 'Rollen', 'rodaje'],
    runway: ['piste', 'runway', 'Piste', 'pista'],
    fuel: ['carburant', 'fuel', 'Kraftstoff', 'combustible'],
    aircraft: ['aéronef', 'aircraft', 'Luftfahrzeug', 'aeronave'],
    other: ['divers', 'other', 'Sonstiges', 'otros']
  },
  complete: ['complète', 'complete', 'vollständig', 'completa'],
  auto: ['auto', 'auto', 'auto', 'auto'],
  updated: ['mise à jour {d}', 'updated {d}', 'aktualisiert {d}', 'actualizada {d}'],
  edit: ['Modifier', 'Edit', 'Bearbeiten', 'Editar'],
  // une fiche d'exemple livrée avec la suite : son badge, sa ligne, la copie que fait « Modifier »
  exampleBadge: ['exemple', 'example', 'Beispiel', 'ejemplo'],
  exampleHint: ['Fiche d’exemple livrée : « Modifier » en fait votre fiche.',
    'Example sheet shipped with the suite: « Edit » makes it your sheet.',
    'Mitgeliefertes Beispieldatenblatt: « Bearbeiten » macht es zu Ihrem Datenblatt.',
    'Ficha de ejemplo incluida: « Editar » la convierte en su ficha.'
  ],
  exampleCopied: ['Copie de l’exemple : c’est maintenant votre fiche {id}.', 'Copy of the example: it is now your sheet {id}.',
    'Kopie des Beispiels: jetzt Ihr Datenblatt {id}.', 'Copia del ejemplo: ahora es su ficha {id}.'
  ],
  exampleCopyFail: ['L’exemple n’a pas pu être copié ({e}).', 'The example could not be copied ({e}).',
    'Das Beispiel konnte nicht kopiert werden ({e}).',
    'No se pudo copiar el ejemplo ({e}).'
  ],
  back: ['← Fiches', '← Sheets', '← Datenblätter', '← Fichas'],
  save: ['Enregistrer', 'Save', 'Speichern', 'Guardar'],
  saved: ['Fiche enregistrée : elle partira à la prochaine synchronisation.', 'Sheet saved: it will leave at the next synchronisation.',
    'Datenblatt gespeichert: es geht bei der nächsten Synchronisation hinaus.', 'Ficha guardada: saldrá en la próxima sincronización.'
  ],
  eurocontrol: ['Compléter (EUROCONTROL)', 'Complete (EUROCONTROL)', 'Ergänzen (EUROCONTROL)', 'Completar (EUROCONTROL)'],
  noApd: ['Pas de fiche EUROCONTROL pour ce type.', 'No EUROCONTROL record for this type.', 'Kein EUROCONTROL-Datensatz für diesen Typ.',
    'Ninguna ficha EUROCONTROL para este tipo.'
  ],
  fillFrom: ['Compléter depuis une autre fiche', 'Complete from another sheet', 'Aus anderem Datenblatt ergänzen',
    'Completar desde otra ficha'
  ],
  // SOG-0073 : la recherche de la fiche qui complète (celle des appareils), rien de choisi d'avance
  fillSearch: ['Fiche, immatriculation, indicatif ou type', 'Sheet, registration, callsign or type',
    'Datenblatt, Kennzeichen, Rufzeichen oder Typ',
    'Ficha, matrícula, indicativo o tipo'
  ],
  fillNone: ['Aucune autre fiche ne correspond.', 'No other sheet matches.', 'Kein anderes Datenblatt passt.',
    'Ninguna otra ficha coincide.'
  ],
  pasted: ['texte collé', 'pasted text', 'eingefügter Text', 'texto pegado'],
  typeCode: ['Type d’aéronef', 'Aircraft type', 'Luftfahrzeugtyp', 'Tipo de aeronave'],
  // le texte d'exemple, comme le champ de terrain (frame/lib/home_field.js)
  typeExample: ['Code OACI ou nom', 'ICAO code or name', 'ICAO-Code oder Name', 'Código OACI o nombre'],
  // « Nouvelle fiche » (l'ergonome, 21 déc. 2026) : un code absent de la liste est pris, dit avant de créer ; un texte sans forme de code est refusé
  typeAbsent: ['Type absent de la liste : la fiche sera créée sous le code {code}.',
    'Type not in the list: the sheet will be created under the code {code}.',
    'Typ nicht in der Liste: das Datenblatt wird unter dem Code {code} angelegt.',
    'Tipo ausente de la lista: la ficha se creará con el código {code}.'
  ],
  notTypeCode: ['Pas un code de type : deux à quatre lettres ou chiffres, une lettre d’abord.',
    'Not a type code: two to four letters or digits, a letter first.',
    'Kein Typcode: zwei bis vier Buchstaben oder Ziffern, zuerst ein Buchstabe.',
    'No es un código de tipo: de dos a cuatro letras o cifras, primero una letra.'
  ],
  gpt: ['ChatGPT', 'ChatGPT', 'ChatGPT', 'ChatGPT'],
  // un geste comme en V2 (SOG-0014) : la demande copiée ET ChatGPT ouvert dans un nouvel onglet ; retour par collage de la réponse
  gptPrompt: ['Compléter avec ChatGPT', 'Complete with ChatGPT', 'Mit ChatGPT vervollständigen', 'Completar con ChatGPT'],
  gptMissing: ['ChatGPT : les champs vides seulement', 'ChatGPT: the empty fields only', 'ChatGPT: nur die leeren Felder',
    'ChatGPT: solo los campos vacíos'
  ],
  copyManual: ['Copie impossible ici : le texte est sélectionné, copiez-le (Ctrl+C ou appui long).',
    'Copying is not possible here: the text is selected, copy it (Ctrl+C or long press).',
    'Kopieren ist hier nicht möglich: Der Text ist markiert, kopieren Sie ihn (Strg+C oder lange drücken).',
    'Aquí no se puede copiar: el texto está seleccionado, cópielo (Ctrl+C o pulsación larga).'
  ],
  copied: ['Demande copiée et ChatGPT ouvert : collez-la si elle n’y est pas, puis collez sa réponse ci-dessous.',
    'Request copied and ChatGPT opened: paste it there if it is not, then paste its answer below.',
    'Anfrage kopiert und ChatGPT geöffnet: dort einfügen, falls sie fehlt, dann die Antwort unten einfügen.',
    'Petición copiada y ChatGPT abierto: péguela si no está, luego pegue su respuesta abajo.'
  ],
  gptReply: ['Réponse de ChatGPT (telle quelle)', 'ChatGPT’s answer (as is)', 'Antwort von ChatGPT (unverändert)',
    'Respuesta de ChatGPT (tal cual)'
  ],
  read: ['Lire', 'Read', 'Lesen', 'Leer'],
  exportLnm: ['Exporter .lnmperf', 'Export .lnmperf', '.lnmperf exportieren', 'Exportar .lnmperf'],
  exportJson: ['Exporter JSON', 'Export JSON', 'JSON exportieren', 'Exportar JSON'],
  remove: ['Supprimer', 'Delete', 'Löschen', 'Eliminar'],
  removeAsk: ['Supprimer la fiche « {n} » de la base partagée ?', 'Delete the sheet “{n}” from the shared database?',
    'Datenblatt „{n}“ aus der gemeinsamen Datenbank löschen?', '¿Eliminar la ficha «{n}» de la base compartida?'
  ],
  rpmAdd: ['+ Ligne', '+ Row', '+ Zeile', '+ Fila'],
  // « + Ligne » pose la ligne dans son groupe d'altitude ; « + Altitude », en bas de la carte, une ligne sans altitude (l'ergonome, 23 déc. 2026)
  rpmAddAlt: ['+ Altitude', '+ Altitude', '+ Höhe', '+ Altitud'],
  // la boîte d'une ligne de la table au téléphone (l'ergonome, 23 déc. 2026) : ses champs étiquetés, le débit dans l'unité de la fiche
  rpmAlt: ['Altitude (ft)', 'Altitude (ft)', 'Höhe (ft)', 'Altitud (ft)'],
  // la plage d'un débit lu, quand une seule borne est donnée : « 49 (max 52) », « 49 (min 45) »
  rpmMinWord: ['min', 'min', 'min', 'mín.'],
  rpmMaxWord: ['max', 'max', 'max', 'máx.'],
  rpmFlow: ['Débit ({u})', 'Fuel flow ({u})', 'Verbrauch ({u})', 'Consumo ({u})'],
  // les trois débits sans « (facultatif) » : au moins un des trois est demandé, la ligne d'aide permanente le dit sous eux (K2856)
  rpmFlowMin: ['Débit min', 'Min fuel flow', 'Min. Verbrauch', 'Consumo mín.'],
  rpmFlowMax: ['Débit max', 'Max fuel flow', 'Max. Verbrauch', 'Consumo máx.'],
  rpmFlowHelp: ['Au moins une des trois valeurs.', 'At least one of the three values.', 'Mindestens einer der drei Werte.',
    'Al menos uno de los tres valores.'
  ],
  // sous une borne de débit incohérente avec le nominal, dans la boîte d'une ligne (K2795) : la ligne n'entre pas dans la fiche
  rpmBelowNom: ['au-dessous du débit nominal', 'below the nominal fuel flow', 'unter dem Nennverbrauch',
    'por debajo del consumo nominal'
  ],
  // l'aperçu d'un enregistrement de la table de l'ordinateur : une ligne à la plage incohérente reste hors de la fiche (K2819)
  rpmHeldOut: ['RPM {r} : plage de débit incohérente avec le nominal, ligne non enregistrée',
    'RPM {r}: fuel flow range inconsistent with the nominal, row not saved',
    'RPM {r}: Verbrauchsbereich passt nicht zum Nennverbrauch, Zeile nicht gespeichert',
    'RPM {r}: rango de consumo incoherente con el nominal, fila no guardada'
  ],
  // une ligne dont la saisie est restée hors de la fiche (sa plage incohérente, ou sans débit) : la table la marque, « Enregistrer » le
  // demande, une seule phrase pour les deux cas (K2852, K2853)
  rpmToFix: ['à corriger', 'to fix', 'zu korrigieren', 'por corregir'],
  rpmPendingAsk: ['Une ligne de la table n’est pas enregistrée : sa saisie est à corriger.',
    'A row of the table is not saved: its entry needs fixing.',
    'Eine Zeile der Tabelle ist nicht gespeichert: ihre Eingabe ist zu korrigieren.',
    'Una fila de la tabla no está guardada: su entrada debe corregirse.'
  ],
  rpmFixRow: ['Corriger la ligne', 'Fix the row', 'Zeile korrigieren', 'Corregir la fila'],
  rpmSaveWithout: ['Enregistrer sans elle', 'Save without it', 'Ohne sie speichern', 'Guardar sin ella'],
  // l'aperçu d'une ligne sans aucun débit (ni min, ni nominal, ni max), restée hors de la fiche (K2856, K2890) : {f}, les mots de la
  // table (rpmToFix, « à corriger »)
  rpmHeldEmpty: ['RPM {r} : {f}, ligne non enregistrée', 'RPM {r}: {f}, row not saved', 'RPM {r}: {f}, Zeile nicht gespeichert',
    'RPM {r}: {f}, fila no guardada'
  ],
  rpmAboveNom: ['au-dessus du débit nominal', 'above the nominal fuel flow', 'über dem Nennverbrauch', 'por encima del consumo nominal'],
  rpmDelRow: ['Supprimer cette ligne', 'Delete this row', 'Diese Zeile löschen', 'Eliminar esta fila'],
  close: ['Fermer', 'Close', 'Schließen', 'Cerrar'],
  // la ligne « Sources » d'une carte de l'éditeur (SOG-0057) : les sources distinctes de ses champs ; « ? » : l'aide d'un champ
  sourcesLine: ['Sources : {l}', 'Sources: {l}', 'Quellen: {l}', 'Fuentes: {l}'],
  hintHelp: ['Aide', 'Help', 'Hilfe', 'Ayuda'],
  // un groupe de la table par altitude (SOG-0028 (3)) : « 8000 ft · 4 régimes », « sans altitude · 2 régimes »
  rpmNoAlt: ['sans altitude', 'no altitude', 'ohne Höhe', 'sin altitud'],
  // la carte des courbes (SOG-0055) : débit selon le régime, une couleur par altitude, les points mesurés en carrés
  curves: ['Courbes', 'Curves', 'Kurven', 'Curvas'],
  curvesMeasured: ['mesuré', 'measured', 'gemessen', 'medido'],
  rpmN: ['{n} régimes', '{n} settings', '{n} Drehzahlen', '{n} regímenes'],
  rpmN1: ['1 régime', '1 setting', '1 Drehzahl', '1 régimen'],
  // « Proposer depuis les mesures » (SOG-0052) : les journaux Fuel Phase Monitor choisis, les points de palier à cocher
  measure: ['Proposer depuis les mesures', 'Propose from the measurements', 'Aus den Messungen vorschlagen',
    'Proponer desde las mediciones'
  ],
  measNone: ['Aucune fenêtre de palier exploitable de {icao} dans ces fichiers.', 'No usable level window of {icao} in these files.',
    'Kein verwertbares Reiseflugfenster von {icao} in diesen Dateien.',
    'Ninguna ventana de crucero utilizable de {icao} en estos archivos.'
  ],
  // la vraie cause quand rien n'est proposé (la condition de l'ergonome : jamais une perte muette) : aucune fenêtre lue, ou aucune du type de la fiche et
  // ce qui a été laissé de côté ({aside}) ; measNone ne reste que pour des fenêtres du type, toutes inexploitables
  measNoWindow: ['Aucune fenêtre lue dans ces fichiers.', 'No window read in these files.', 'Kein Fenster in diesen Dateien gelesen.',
    'Ninguna ventana leída en estos archivos.'
  ],
  measNoneOf: ['Aucune fenêtre de {icao} dans ces fichiers. Hors de cette fiche\u202f: {aside}.',
    'No window of {icao} in these files. Outside this sheet: {aside}.',
    'Kein Fenster von {icao} in diesen Dateien. Außerhalb dieses Datenblatts: {aside}.',
    'Ninguna ventana de {icao} en estos archivos. Fuera de esta ficha: {aside}.'
  ],
  // des points trouvés, et des fenêtres laissées de côté : une ligne le dit, la même phrase que measNoneOf
  measAside: ['Hors de cette fiche\u202f: {aside}.', 'Outside this sheet: {aside}.', 'Außerhalb dieses Datenblatts: {aside}.',
    'Fuera de esta ficha: {aside}.'
  ],
  // les morceaux de {aside}, joints par « , » (l'ergonome : deux formes par compte, jamais de pluriel entre parenthèses ; « aéronef », jamais « appareil »,
  // qui est un téléphone ou un poste) : sans type d'aéronef (vide ou UNKNOWN, l'écriture de FuelPhaseMonitor), d'un autre type (un code), d'autres
  // types (plusieurs codes, trois nommés au plus)
  measAsideUnknown1: ['1 fenêtre sans type d’aéronef', '1 window without an aircraft type', '1 Fenster ohne Luftfahrzeugtyp',
    '1 ventana sin tipo de aeronave'
  ],
  measAsideUnknown: ['{n} fenêtres sans type d’aéronef', '{n} windows without an aircraft type', '{n} Fenster ohne Luftfahrzeugtyp',
    '{n} ventanas sin tipo de aeronave'
  ],
  measAsideOther1: ['1 fenêtre d’un autre type ({types})', '1 window of another type ({types})', '1 Fenster eines anderen Typs ({types})',
    '1 ventana de otro tipo ({types})'
  ],
  measAsideOther: ['{n} fenêtres d’un autre type ({types})', '{n} windows of another type ({types})',
    '{n} Fenster eines anderen Typs ({types})',
    '{n} ventanas de otro tipo ({types})'
  ],
  measAsideOthers: ['{n} fenêtres d’autres types ({types})', '{n} windows of other types ({types})',
    '{n} Fenster anderer Typen ({types})',
    '{n} ventanas de otros tipos ({types})'
  ],
  measBad: ['{f} : {e}', '{f}: {e}', '{f}: {e}', '{f}: {e}'],
  measNew: ['ligne nouvelle', 'new row', 'neue Zeile', 'fila nueva'],
  // SOG-0075 : un niveau de l'échelle sans mesure, interpolé en pression entre deux niveaux mesurés au même régime
  measExtrap: ['extrapolé', 'extrapolated', 'extrapoliert', 'extrapolado'],
  // la montée et la descente mesurées (SOG-0052 suite, SOG-0061)
  measClimb: ['Montée', 'Climb', 'Steigflug', 'Ascenso'],
  measDescent: ['Descente', 'Descent', 'Sinkflug', 'Descenso'],
  measThrottle: ['manette {p} %', 'throttle {p} %', 'Leistungshebel {p} %', 'mando de gases {p} %'],
  measSheetWas: ['(fiche : {v})', '(sheet: {v})', '(Datenblatt: {v})', '(ficha: {v})'],
  // le dossier Output de X-Plane sur le poste (SOG-0052 étape 2, travail stats/output du lanceur)
  measOutput: ['Depuis le dossier Output', 'From the Output folder', 'Aus dem Output-Ordner', 'Desde la carpeta Output'],
  measOutputRead: ['Lire les journaux cochés', 'Read the ticked journals', 'Angekreuzte Protokolle lesen', 'Leer los registros marcados'],
  // SOG-0521 (1) : UN seul réglage, le dossier d'X-Plane (Données) ; le bouton y mène, sur le champ
  measOutputSet: ['Régler le dossier d’X-Plane', 'Set the X-Plane folder', 'X-Plane-Ordner festlegen', 'Ajustar la carpeta de X-Plane'],
  measOutputEmpty: ['Aucun journal FuelPhaseMonitor dans {l}.', 'No FuelPhaseMonitor journal in {l}.',
    'Kein FuelPhaseMonitor-Protokoll in {l}.',
    'Ningún registro FuelPhaseMonitor en {l}.'
  ],
  measDelta: ['fiche {v}, écart {d} %', 'sheet {v}, deviation {d} %', 'Datenblatt {v}, Abweichung {d} %', 'ficha {v}, desviación {d} %'],
  measSupport: ['{s} s, {n} vol(s)', '{s} s, {n} flight(s)', '{s} s, {n} Flug/Flüge', '{s} s, {n} vuelo(s)'],
  measAdd: ['Ajouter les lignes cochées au brouillon', 'Add the ticked rows to the draft', 'Angekreuzte Zeilen in den Entwurf übernehmen',
    'Añadir las filas marcadas al borrador'
  ],
  rpmGone: ['retirée', 'removed', 'entfernt', 'retirada'],
  // SOG-0385 : ce que la réponse de ChatGPT porte pour la table régime / débit, dit dans l'aperçu (jamais en silence)
  gptNoTable: ['Aucune ligne de table régime / débit lue dans la réponse : la table de la fiche reste telle quelle.',
    "No row of RPM / fuel flow table read in the reply: the sheet's table stays as it is.",
    'Keine Zeile der Drehzahl-/Verbrauchstabelle in der Antwort gelesen: die Tabelle des Eintrags bleibt, wie sie ist.',
    'Ninguna fila de tabla régimen / consumo leída en la respuesta: la tabla de la ficha queda como está.'
  ],
  gptRowRefused: ['Ligne {i} de la table refusée : régime ou débit illisible ({v}).',
    'Row {i} of the table refused: RPM or fuel flow unreadable ({v}).',
    'Zeile {i} der Tabelle abgelehnt: Drehzahl oder Verbrauch unlesbar ({v}).',
    'Fila {i} de la tabla rechazada: régimen o consumo ilegible ({v}).'
  ],
  rpmTable: ['Table régime / débit', 'RPM / fuel flow table', 'Drehzahl-/Verbrauchstabelle', 'Tabla régimen / consumo'],
  review: ['Changements proposés', 'Proposed changes', 'Vorgeschlagene Änderungen', 'Cambios propuestos'],
  // l'unité de lecture et de saisie du carburant de l'éditeur (SOG-0032) ; la fiche garde son unité d'enregistrement
  viewUnit: ['Carburant lu et saisi en', 'Fuel read and typed in', 'Kraftstoff gelesen und eingegeben in',
    'Combustible leído y escrito en'
  ],
  viewUnitNote: ['Fiche enregistrée en {s} : les valeurs sont converties à la lecture et à l’enregistrement (densité {d} kg/l).',
    'Sheet stored in {s}: the values are converted when read and when saved (density {d} kg/l).',
    'Datenblatt gespeichert in {s}: die Werte werden beim Lesen und beim Speichern umgerechnet (Dichte {d} kg/l).',
    'Ficha guardada en {s}: los valores se convierten al leer y al guardar (densidad {d} kg/l).'
  ],
  // une courbe régime / débit qui redescend (SOG-0015 : la S210 portait 11 500 lb/h à 6 700 rpm, plus qu'en croisière à 7 250 rpm)
  // la courbe d'une altitude de la table (les lignes de même altitude, SOG-0028) qui redescend
  rpmNotMonotoneAt: ['Débit à {a} rpm supérieur à celui de {b} rpm à {h} ft : fourchette mal lue ?',
    'Fuel flow at {a} rpm above the one at {b} rpm at {h} ft: a range misread?',
    'Verbrauch bei {a} U/min höher als bei {b} U/min in {h} ft: Spanne falsch gelesen?',
    'Consumo a {a} rpm superior al de {b} rpm a {h} ft: ¿horquilla mal leída?'
  ],
  rpmNotMonotone: ['Débit à {a} rpm supérieur à celui de {b} rpm : fourchette mal lue ?',
    'Fuel flow at {a} rpm above the one at {b} rpm: a range misread?',
    'Verbrauch bei {a} U/min höher als bei {b} U/min: Spanne falsch gelesen?',
    'Consumo a {a} rpm superior al de {b} rpm: ¿horquilla mal leída?'
  ],
  outOfRange: ['« {f} » : {v} hors de la plage {min} à {max} ; rien n’est enregistré.',
    '“{f}”: {v} outside {min} to {max}; nothing is saved.',
    '„{f}“: {v} außerhalb von {min} bis {max}; nichts wird gespeichert.', '«{f}»: {v} fuera de {min} a {max}; no se guarda nada.'
  ],
  // import de plusieurs fiches : la fiche de l'aperçu et son rang (« EC45 · 8 / 13 »), puis le bilan de la file
  reviewOf: ['Changements proposés : {n}', 'Proposed changes: {n}', 'Vorgeschlagene Änderungen: {n}', 'Cambios propuestos: {n}'],
  batchDone: ['Import terminé : {a} fiche(s) écrite(s), {s} sans changement, {k} passée(s).',
    'Import finished: {a} sheet(s) written, {s} unchanged, {k} skipped.',
    'Import abgeschlossen: {a} Datenblatt/-blätter geschrieben, {s} unverändert, {k} übersprungen.',
    'Importación terminada: {a} ficha(s) escrita(s), {s} sin cambios, {k} omitida(s).'
  ],
  skipSheet: ['Passer cette fiche', 'Skip this sheet', 'Dieses Datenblatt überspringen', 'Omitir esta ficha'],
  reviewNew: ['Nouvelle fiche « {n} »', 'New sheet “{n}”', 'Neues Datenblatt „{n}“', 'Nueva ficha «{n}»'],
  reviewNone: ['Rien ne change.', 'Nothing changes.', 'Nichts ändert sich.', 'Nada cambia.'],
  field: ['Champ', 'Field', 'Feld', 'Campo'],
  before: ['Avant', 'Before', 'Vorher', 'Antes'],
  after: ['Après', 'After', 'Nachher', 'Después'],
  apply: ['Appliquer la sélection', 'Apply the selection', 'Auswahl übernehmen', 'Aplicar la selección'],
  cancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar'],
  added: ['ajoutée', 'added', 'hinzugefügt', 'añadida'],
  replaced: ['remplacée', 'replaced', 'ersetzt', 'sustituida'],
  imported: ['{n} fiche(s) lue(s) dans {f}.', '{n} sheet(s) read from {f}.', '{n} Datenblatt/-blätter aus {f} gelesen.',
    '{n} ficha(s) leída(s) de {f}.'
  ],
  unreadable: ['{f} : format non reconnu ({e}).', '{f}: format not recognised ({e}).', '{f}: Format nicht erkannt ({e}).',
    '{f}: formato no reconocido ({e}).'
  ],
  pasteAsk: ['Collez une fiche (JSON, CSV de performances, .lnmperf) ou une réponse de ChatGPT :',
    'Paste a sheet (JSON, performance CSV, .lnmperf) or a ChatGPT answer:',
    'Datenblatt (JSON, Leistungs-CSV, .lnmperf) oder ChatGPT-Antwort einfügen:',
    'Pegue una ficha (JSON, CSV de rendimiento, .lnmperf) o una respuesta de ChatGPT:'
  ],
  taxi: ['Roulage', 'Taxi', 'Rollen', 'Rodaje'],
  climb: ['Montée', 'Climb', 'Steigflug', 'Ascenso'],
  cruise: ['Croisière', 'Cruise', 'Reiseflug', 'Crucero'],
  descent: ['Descente', 'Descent', 'Sinkflug', 'Descenso'],
  reserve: ['Réserve', 'Reserve', 'Reserve', 'Reserva'],
  contPct: ['Contingence (%)', 'Contingency (%)', 'Zuschlag (%)', 'Contingencia (%)'],
  altn: ['Dégagement', 'Alternate', 'Ausweichflugplatz', 'Alternativo'],
  // ajouts de Maintenance
  noSheet: ['Aucune fiche pour l’instant : importez-en une ou créez-en une.', 'No sheet yet: import one or create one.',
    'Noch kein Datenblatt: eines importieren oder anlegen.', 'Ninguna ficha todavía: importe una o cree una.'
  ],
  loading: ['Chargement des fiches…', 'Loading sheets…', 'Datenblätter werden geladen…', 'Cargando fichas…'],
  noAero: ['La base des aéronefs n’est pas disponible.', 'The aircraft database is not available.',
    'Die Luftfahrzeugdatenbank ist nicht verfügbar.', 'La base de aeronaves no está disponible.'
  ],
  search: ['Rechercher (nom, type, immatriculation)', 'Search (name, type, registration)', 'Suchen (Name, Typ, Kennzeichen)',
    'Buscar (nombre, tipo, matrícula)'
  ],
  noHit: ['Aucune fiche ne correspond.', 'No sheet matches.', 'Kein Datenblatt passt.', 'Ninguna ficha coincide.'],
  originKept: ['Valeurs écartées : {l}', 'Discarded values: {l}', 'Verworfene Werte: {l}', 'Valores descartados: {l}']
};

// libellés des champs de fiche (PROFILE_FIELDS de la V2, en français) : groupes, puis libellés, puis préfixes « X · »
export const FIELD_TX = {
  'Identité et format': ['Identité et format', 'Identity and format', 'Identität und Format', 'Identidad y formato'],
  'Carburant et opération': ['Carburant et opération', 'Fuel and operation', 'Kraftstoff und Betrieb', 'Combustible y operación'],
  'Piste et alternat': ['Piste et dégagement', 'Runway and alternate', 'Piste und Ausweichflughafen', 'Pista y alternativo'],
  'Montée': TX.climb,
  'Croisière': TX.cruise,
  'Descente': TX.descent,
  'Régime et consommation': ['Régime et consommation', 'RPM and fuel flow', 'Drehzahl und Verbrauch', 'Régimen y consumo'],
  'Maintenance et coût': ['Maintenance et coût', 'Maintenance and cost', 'Wartung und Kosten', 'Mantenimiento y coste'],
  'Révision rapide tous les (h)': ['Révision rapide tous les (h)', 'Check every (h)', 'Kleine Inspektion alle (h)',
    'Revisión menor cada (h)'
  ],
  'Grande révision tous les (h)': ['Grande révision tous les (h)', 'Overhaul every (h)', 'Grundüberholung alle (h)',
    'Revisión general cada (h)'
  ],
  'Coût horaire (par heure bloc)': ['Coût horaire (par heure bloc)', 'Hourly cost (per block hour)', 'Stundenkosten (pro Blockstunde)',
    'Coste horario (por hora calzo)'
  ],
  'Densité du carburant (kg/L)': ['Densité du carburant (kg/L)', 'Fuel density (kg/L)', 'Kraftstoffdichte (kg/L)',
    'Densidad del combustible (kg/L)'
  ],
  'Nom': ['Nom', 'Name', 'Name', 'Nombre'],
  'Type / ICAO': ['Type / OACI', 'Type / ICAO', 'Typ / ICAO', 'Tipo / OACI'],
  'Description': ['Description', 'Description', 'Beschreibung', 'Descripción'],
  'Immatriculation': ['Immatriculation', 'Registration', 'Kennzeichen', 'Matrícula'],
  'Indicatif': ['Indicatif', 'Callsign', 'Rufzeichen', 'Indicativo'],
  'Carburant en volume': ['Carburant en volume', 'Fuel as volume', 'Kraftstoff als Volumen', 'Combustible en volumen'],
  'Carburant Jet': ['Carburant Jet', 'Jet fuel', 'Jet-Kraftstoff', 'Combustible jet'],
  'Carburant utilisable': ['Carburant utilisable', 'Usable fuel', 'Nutzbarer Kraftstoff', 'Combustible utilizable'],
  'Taxi': TX.taxi,
  'Réserve': TX.reserve,
  'Contingence (%)': TX.contPct,
  'Carburant extra': ['Carburant extra', 'Extra fuel', 'Zusatzkraftstoff', 'Combustible extra'],
  'Longueur piste mini (ft)': ['Longueur de piste mini (ft)', 'Minimum runway length (ft)', 'Mindestpistenlänge (ft)',
    'Longitud mínima de pista (ft)'
  ],
  'Type de piste': ['Type de piste', 'Runway type', 'Pistenart', 'Tipo de pista'],
  'Vent de travers max (kt)': ['Vent de travers max (kt)', 'Max crosswind (kt)', 'Max. Seitenwind (kt)', 'Viento cruzado máx. (kt)'],
  'Alternat': TX.altn,
  // SOG-0399 : les forfaits du dégagement (« Dégagement · remise des gaz (min) », « Dégagement · approche (min) »)
  'Dégagement': TX.altn,
  'remise des gaz (min)': ['remise des gaz (min)', 'go-around (min)', 'Durchstarten (min)', 'motor y al aire (min)'],
  'approche (min)': ['approche (min)', 'approach (min)', 'Anflug (min)', 'aproximación (min)'],
  'Badin / IAS (kt)': ['Badin (kt)', 'IAS (kt)', 'IAS (kt)', 'IAS (kt)'],
  'Régime nominal (RPM / N1)': ['Régime nominal (RPM / N1)', 'Nominal RPM / N1', 'Nenndrehzahl (RPM / N1)', 'Régimen nominal (RPM / N1)'],
  'fuel flow': ['débit', 'fuel flow', 'Verbrauch', 'consumo'],
  'Fuel flow': ['Débit', 'Fuel flow', 'Verbrauch', 'Consumo'],
  'TAS (kt)': ['TAS (kt)', 'TAS (kt)', 'TAS (kt)', 'TAS (kt)'],
  'Vario (ft/min)': ['Vario (ft/min)', 'Rate (ft/min)', 'Steigrate (ft/min)', 'Régimen vertical (ft/min)'],
  'Plafond max (ft)': ['Plafond (ft)', 'Ceiling (ft)', 'Gipfelhöhe (ft)', 'Techo (ft)'],
  'Altitude de référence (ft)': ['Altitude de référence (ft)', 'Reference altitude (ft)', 'Referenzhöhe (ft)',
    'Altitud de referencia (ft)'
  ],
  'Cellule (auto : base OACI)': ['Cellule (auto : base OACI)', 'Airframe (auto: ICAO base)', 'Zelle (auto: ICAO-Basis)',
    'Célula (auto: base OACI)'
  ],
  'Propulsion (auto : base OACI)': ['Propulsion (auto : base OACI)', 'Propulsion (auto: ICAO base)', 'Antrieb (auto: ICAO-Basis)',
    'Propulsión (auto: base OACI)'
  ],
  'Altitude de rétablissement (ft)': ['Altitude de rétablissement (ft)', 'Critical altitude (ft)', 'Volldruckhöhe (ft)',
    'Altitud crítica (ft)'
  ],
  'Cabine pressurisée': ['Cabine pressurisée', 'Pressurised cabin', 'Druckkabine', 'Cabina presurizada'],
  'Référence RPM / puissance': ['Référence régime / puissance', 'RPM / power reference', 'Drehzahl-/Leistungsreferenz',
    'Referencia RPM / potencia'
  ],
  'Données RPM / fuel flow': ['Données régime / débit', 'RPM / fuel flow data', 'Drehzahl-/Verbrauchsdaten', 'Datos RPM / consumo'],
  'Base / provenance': ['Base / provenance', 'Basis / origin', 'Grundlage / Herkunft', 'Base / procedencia']
};

// libellés des valeurs des champs à liste (cellule, propulsion) ; les autres listes (type de piste) gardent leur code
export const OPTION_TX = {
  aeroplane: ['avion', 'aeroplane', 'Flugzeug', 'avión'],
  helicopter: ['hélicoptère', 'helicopter', 'Hubschrauber', 'helicóptero'],
  gyroplane: ['gyroplane', 'gyroplane', 'Tragschrauber', 'autogiro'],
  glider: ['planeur', 'glider', 'Segelflugzeug', 'planeador'],
  balloon: ['ballon', 'balloon', 'Ballon', 'globo'],
  airship: ['dirigeable', 'airship', 'Luftschiff', 'dirigible'],
  piston: ['moteur à pistons', 'piston engine', 'Kolbenmotor', 'motor de pistón'],
  turboprop: ['turbopropulseur', 'turboprop', 'Turboprop', 'turbohélice'],
  turboshaft: ['turbomoteur', 'turboshaft', 'Wellenturbine', 'turboeje'],
  jet: ['réacteur', 'jet', 'Strahltriebwerk', 'reactor'],
  electric: ['électrique', 'electric', 'elektrisch', 'eléctrico'],
  none: ['aucune (sans moteur)', 'none (unpowered)', 'keine (ohne Antrieb)', 'ninguna (sin motor)'],
  other: ['autre', 'other', 'andere', 'otra']
};
// champs de fiche hors du formulaire de la V2
/** Une phrase d'aide sous un champ de la fiche (SOG-0011 : « fuel as volume » et « fuel density » n'étaient pas compris). */
// SOG-0057 (§ 10.43) : sous ces deux champs, une ligne de soixante signes au plus et un lien « ? » vers son paragraphe de l'aide
// (modules/aircraft/help, ancres aircraft-fuel-volume et aircraft-fuel-density) ; les explications entières sont dans l'aide
export const FIELD_HINT = {
  fuelAsVolume: {
    anchor: 'aircraft-fuel-volume',
    text: ['Quantités en litres ou gallons, pas en kilos', 'Quantities in litres or gallons, not in kilograms',
      'Mengen in Litern oder Gallonen, nicht in Kilogramm', 'Cantidades en litros o galones, no en kilos'
    ]
  },
  fuelDensityKgPerL: {
    anchor: 'aircraft-fuel-density',
    text: ['kg par litre ; vide : valeur de la compagnie', 'kg per litre; empty: the airline’s value',
      'kg pro Liter; leer: Wert der Gesellschaft',
      'kg por litro; vacío: valor de la compañía'
    ]
  }
};

export const PATH_TX = {
  reserveFuelFlowPerHour: ['Réserve · débit', 'Reserve · fuel flow', 'Reserve · Verbrauch', 'Reserva · consumo'],
  'tod.gradientFtPerNm': ['Descente · pente (ft/NM)', 'Descent · gradient (ft/NM)', 'Sinkflug · Gradient (ft/NM)',
    'Descenso · pendiente (ft/NM)'
  ],
  'tod.bufferNm': ['Descente · marge (NM)', 'Descent · buffer (NM)', 'Sinkflug · Puffer (NM)', 'Descenso · margen (NM)'],
  typicalWindKt: ['Vent typique (kt)', 'Typical wind (kt)', 'Typischer Wind (kt)', 'Viento típico (kt)'],
  registration: ['Immatriculation', 'Registration', 'Kennzeichen', 'Matrícula'],
  type: ['Type', 'Type', 'Typ', 'Tipo'],
  notes: ['Notes', 'Notes', 'Hinweise', 'Notas']
};

/** Noms des origines d'un champ (aerodb : sheets.origins) : édité, V2, .lnmperf, ChatGPT… */
export const SRC_TX = {
  edit: ['édité', 'edited', 'bearbeitet', 'editado'],
  v2: ['base V2', 'V2 database', 'V2-Datenbank', 'base V2'],
  lnmperf: ['lnmperf', 'lnmperf', 'lnmperf', 'lnmperf'],
  chatgpt: ['ChatGPT', 'ChatGPT', 'ChatGPT', 'ChatGPT'],
  eurocontrol: ['EUROCONTROL', 'EUROCONTROL', 'EUROCONTROL', 'EUROCONTROL'],
  simbrief: ['SimBrief', 'SimBrief', 'SimBrief', 'SimBrief'],
  ofp: ['OFP', 'OFP', 'OFP', 'OFP'],
  import: ['import', 'import', 'Import', 'importación'],
  fleet: ['flotte', 'fleet', 'Flotte', 'flota'],
  reference: ['référence', 'reference', 'Referenz', 'referencia']
};
