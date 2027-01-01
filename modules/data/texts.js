// Textes du module Données, [fr, en, de, es], français d'abord (ctx.t : {nom} remplacés, espace fine avant : ; ! ? en français
// posée par le cadre). Sigles et noms propres (AIRAC, eAIP, CIFP, SIA…) non traduits ; les noms des sources, leurs licences et les
// libellés de couverture par État viennent du catalogue d'aerodb, déjà en quatre langues.
import {
  meta
} from './meta.js';
// SOG-0777 : « La lecture actuelle est remplacée. » : UNE phrase, UN verbe dans le module (la relecture la dit après « Sans téléchargement. », la mise à jour d'une ligne qui porte des pages la dit seule)
const REPLACED = ['La lecture actuelle est remplacée.', 'The current reading is replaced.', 'Die aktuelle Lesung wird ersetzt.',
  'La lectura actual se reemplaza.'
];
export const TX = {
  // ce qui est dit à la place d'une date absente ou illisible : « ? », le mot déjà écrit par le registre, les changements et la carte ; dit par UN seul écrivain, state.js `dateWords`
  noDate: ['?', '?', '?', '?'],
  // ce qui est dit d'une zone dont aucun nom n'est connu (garde-fou : une ligne sans nom ne désignerait plus rien) ; {code} est une DONNÉE (l'identifiant, jamais traduit ni décodé) ; dit par UN seul écrivain, state.js `zoneText`
  zoneUnnamed: ['zone sans nom ({code})', 'unnamed zone ({code})', 'Zone ohne Namen ({code})', 'zona sin nombre ({code})'],
  title: meta.title, // SOG-0728 : écrit dans meta.js, que le cadre lit sans ouvrir le module
  // une vue plus haute que le niveau de l'appareil, ouverte par son adresse (#data) : le module ne la dessine pas (meta.js, LEVELS.views)
  locked: ['Cette page demande le niveau {l} : changez de niveau dans Réglages.',
    'This page needs the {l} level: change the level in Settings.',
    'Diese Seite erfordert die Stufe {l}: Wechseln Sie die Stufe in den Einstellungen.',
    'Esta página requiere el nivel {l}: cambie de nivel en Ajustes.'
  ],
  levelNames: [
    ['Découverte', 'Discovery', 'Einstieg', 'Descubrimiento'],
    ['Courant', 'Everyday', 'Alltag', 'Habitual'],
    ['Complet', 'Full', 'Vollständig', 'Completo']
  ],
  // en-tête : le cycle AIRAC en vigueur, le suivant, le lanceur
  cycleNow: ['Cycle AIRAC en vigueur', 'AIRAC cycle in force', 'Gültiger AIRAC-Zyklus', 'Ciclo AIRAC vigente'],
  cycleDates: ['du {a} au {b}', 'from {a} to {b}', 'vom {a} bis {b}', 'del {a} al {b}'],
  nextOne: ['prochain cycle ({c}) dans 1 jour', 'next cycle ({c}) in 1 day', 'nächster Zyklus ({c}) in 1 Tag',
    'próximo ciclo ({c}) en 1 día'
  ],
  nextMany: ['prochain cycle ({c}) dans {n} jours', 'next cycle ({c}) in {n} days', 'nächster Zyklus ({c}) in {n} Tagen',
    'próximo ciclo ({c}) en {n} días'
  ],
  runnerLauncher: ['Lanceur de ce poste', 'Launcher of this workstation', 'Starter dieses Rechners', 'Lanzador de este equipo'],
  runnerNone: ['Sans lanceur : lecture seulement', 'No launcher: read only', 'Ohne Starter: nur Lesen',
    'Sin lanzador: solo lectura'
  ],
  // 14 déc. 2026 : la copie gardée sert pendant que la neuve se lit (status().newer)
  newer: ['Une révision plus récente attend : la copie de cet appareil sert en attendant.',
    'A newer revision is waiting: this device’s copy is used meanwhile.',
    'Eine neuere Fassung steht aus: bis dahin dient die Kopie dieses Geräts.',
    'Hay una revisión más reciente pendiente: mientras tanto se usa la copia de este dispositivo.'
  ],
  headError: ['Cycle AIRAC indisponible : le catalogue des sources n’a pas pu être lu.',
    'AIRAC cycle unavailable: the source catalogue could not be read.',
    'AIRAC-Zyklus nicht verfügbar: der Quellenkatalog konnte nicht gelesen werden.',
    'Ciclo AIRAC no disponible: no se pudo leer el catálogo de fuentes.'
  ],
  // couverture : les zones, puis les États
  coverage: ['Couverture', 'Coverage', 'Abdeckung', 'Cobertura'],
  coverageZones: ['Zones : {z}', 'Zones: {z}', 'Zonen: {z}', 'Zonas: {z}'],
  addZone: ['Ajouter un pays', 'Add a country', 'Land hinzufügen', 'Añadir un país'],
  addZonePick: ['— choisir —', '— choose —', '— wählen —', '— elegir —'],
  coverageNone: ['Aucune zone publiée pour le moment.', 'No zone published yet.', 'Noch keine Zone veröffentlicht.',
    'Ninguna zona publicada por ahora.'
  ],
  zonesError: ['La liste des zones n’a pas pu être lue.', 'The list of zones could not be read.',
    'Die Zonenliste konnte nicht gelesen werden.', 'No se pudo leer la lista de zonas.'
  ],
  states: ['Procédures par État', 'Procedures by State', 'Verfahren nach Staat', 'Procedimientos por Estado'],
  statesError: ['La couverture par État n’a pas pu être lue.', 'The coverage by State could not be read.',
    'Die Abdeckung nach Staat konnte nicht gelesen werden.', 'No se pudo leer la cobertura por Estado.'
  ],
  legend: ['Vert : des procédures sont déjà publiées ; orange : lisibles à la demande ; rouge : rien de lisible.',
    'Green: procedures are already published; orange: readable on demand; red: nothing readable.',
    'Grün: Verfahren sind bereits veröffentlicht; orange: auf Anfrage lesbar; rot: nichts lesbar.',
    'Verde: ya hay procedimientos publicados; naranja: legibles bajo demanda; rojo: nada legible.'
  ],
  levels: {
    green: ['vert', 'green', 'grün', 'verde'],
    orange: ['orange', 'orange', 'orange', 'naranja'],
    red: ['rouge', 'red', 'rot', 'rojo']
  },
  stateLine: ['{l} : {n}', '{l}: {n}', '{l}: {n}', '{l}: {n}'],
  moreStates: ['{n} autres', '{n} more', '{n} weitere', '{n} más'],
  // groupes de jeux de données
  groups: {
    base: ['Base aéronautique', 'Aeronautical base', 'Luftfahrtdatenbank', 'Base aeronáutica'],
    proc: ['Procédures', 'Procedures', 'Verfahren', 'Procedimientos'],
    aircraft: ['Aéronefs', 'Aircraft', 'Luftfahrzeuge', 'Aeronaves'],
    weather: ['Météo', 'Weather', 'Wetter', 'Meteorología']
  },
  attention: ['À regarder', 'Needs attention', 'Bitte ansehen', 'Requiere atención'],
  moreSets: ['{n} autres jeux', '{n} more data sets', '{n} weitere Datensätze', '{n} conjuntos más'],
  groupEmpty: ['Aucun jeu à suivre pour ces pays définis.', 'No data set to follow for these defined countries.',
    'Kein Datensatz für diese festgelegten Länder.', 'Ningún conjunto que seguir para estos países definidos.'
  ],
  pubError: ['L’état des publications n’a pas pu être lu : les lignes montrent seulement les sources.',
    'The state of the publications could not be read: the rows only show the sources.',
    'Der Stand der Veröffentlichungen konnte nicht gelesen werden: die Zeilen zeigen nur die Quellen.',
    'No se pudo leer el estado de las publicaciones: las filas solo muestran las fuentes.'
  ],
  catError: ['Le catalogue des sources n’a pas pu être lu.', 'The source catalogue could not be read.',
    'Der Quellenkatalog konnte nicht gelesen werden.', 'No se pudo leer el catálogo de fuentes.'
  ],
  // une ligne : cycle ou édition, âge, taille
  cycle: ['Cycle {c}', 'Cycle {c}', 'Zyklus {c}', 'Ciclo {c}'],
  edition: ['Édition du {d}', 'Edition of {d}', 'Ausgabe vom {d}', 'Edición del {d}'],
  // une base dont aucune zone nourrie n'a de source datée (AeroDB lot C, SOG-0026) : sa date de construction, jamais « dépassée »
  datedOn: ['Datée du {d}', 'Dated {d}', 'Datiert vom {d}', 'Fechada el {d}'],
  ageToday: ['publié aujourd’hui', 'published today', 'heute veröffentlicht', 'publicado hoy'],
  ageOne: ['publié il y a 1 jour', 'published 1 day ago', 'vor 1 Tag veröffentlicht', 'publicado hace 1 día'],
  ageMany: ['publié il y a {n} jours', 'published {n} days ago', 'vor {n} Tagen veröffentlicht', 'publicado hace {n} días'],
  withSite: ['publié avec le site', 'published with the site', 'mit der Website veröffentlicht', 'publicado con el sitio'],
  // singulier, pluriel
  unit: {
    zone: [
      ['zone', 'zone', 'Zone', 'zona'],
      ['zones', 'zones', 'Zonen', 'zonas']
    ],
    country: [
      ['pays', 'country', 'Land', 'país'],
      ['pays', 'countries', 'Länder', 'países']
    ],
    book: [
      ['classeur', 'workbook', 'Arbeitsmappe', 'libro'],
      ['classeurs', 'workbooks', 'Arbeitsmappen', 'libros']
    ],
    segment: [
      ['tronçon', 'leg', 'Teilstück', 'tramo'],
      ['tronçons', 'legs', 'Teilstücke', 'tramos']
    ],
    airspace: [
      ['espace', 'airspace', 'Luftraum', 'espacio'],
      ['espaces', 'airspaces', 'Lufträume', 'espacios']
    ],
    prdZone: [
      ['zone', 'area', 'Gebiet', 'zona'],
      ['zones', 'areas', 'Gebiete', 'zonas']
    ],
    aerodrome: [
      ['terrain', 'aerodrome', 'Flugplatz', 'aeródromo'],
      ['terrains', 'aerodromes', 'Flugplätze', 'aeródromos']
    ],
    aerodromeRead: [
      ['terrain relu', 'aerodrome read', 'Flugplatz gelesen', 'aeródromo leído'],
      ['terrains relus', 'aerodromes read', 'Flugplätze gelesen', 'aeródromos leídos']
    ],
    file: [
      ['fichier', 'file', 'Datei', 'archivo'],
      ['fichiers', 'files', 'Dateien', 'archivos']
    ],
    type: [
      ['type', 'type', 'Muster', 'tipo'],
      ['types', 'types', 'Muster', 'tipos']
    ],
    commit: [
      ['commit', 'commit', 'Commit', 'commit'],
      ['commits', 'commits', 'Commits', 'commits']
    ],
    state: [
      ['État', 'State', 'Staat', 'Estado'],
      ['États', 'States', 'Staaten', 'Estados']
    ],
    cycle: [
      ['cycle', 'cycle', 'Zyklus', 'ciclo'],
      ['cycles', 'cycles', 'Zyklen', 'ciclos']
    ],
    step: [
      ['étape', 'step', 'Schritt', 'paso'],
      ['étapes', 'steps', 'Schritte', 'pasos']
    ],
    set: [
      ['jeu', 'data set', 'Datensatz', 'conjunto'],
      ['jeux', 'data sets', 'Datensätze', 'conjuntos']
    ],
    chart: [
      ['carte', 'chart', 'Karte', 'carta'],
      ['cartes', 'charts', 'Karten', 'cartas']
    ],
    sheet: [
      ['fiche', 'sheet', 'Datenblatt', 'ficha'],
      ['fiches', 'sheets', 'Datenblätter', 'fichas']
    ]
  },
  // l'étiquette d'état d'une ligne (SPEC § 6.2)
  state: {
    partial: ['En partie à jour', 'Partly up to date', 'Teilweise aktuell', 'En parte al día'],
    'stale-cycle': ['Cycle dépassé', 'Cycle out of date', 'Zyklus überholt', 'Ciclo superado'],
    'stale-age': ['Plus de 28 jours', 'Over 28 days old', 'Über 28 Tage alt', 'Más de 28 días'],
    parser: ['Lecteur ancien', 'Old reader', 'Älterer Leser', 'Lector anterior'],
    unpublished: ['À publier', 'To publish', 'Zu veröffentlichen',
      'Por publicar'
    ], // reconstruit ici avec l'analyseur courant, publication restée ancienne (SOG-0510)
    outdated: ['Périmé', 'Outdated', 'Veraltet', 'Caducado'],
    absent: ['Absent du dépôt', 'Not in the repository', 'Nicht im Repository', 'Ausente del repositorio'],
    ok: ['À jour', 'Up to date', 'Aktuell', 'Al día']
  },
  // les points VFR aux cycles mélangés (SOG-0191) : « en partie à jour : 28 en 2611, 390 en 2610 »
  partial: {
    line: ['en partie à jour : {parts}', 'partly up to date: {parts}', 'teilweise aktuell: {parts}', 'en parte al día: {parts}'],
    part: ['{n} en {c}', '{n} in {c}', '{n} in {c}', '{n} en {c}'],
    unknown: ['{n} de cycle inconnu', '{n} of unknown cycle', '{n} mit unbekanntem Zyklus', '{n} de ciclo desconocido']
  },
  // L'AIP de Belgique et du Luxembourg (SOG-0541) : le PDF de l'ENR 3.2 déposé à la main ; les phrases de la ligne de Données (jugées à la date du jour), ses refus, et les deux phrases de la carte (aucun lien, aucun nom de fichier ni de source)
  be: {
    name: ['AIM Belgique', 'AIM Belgium', 'AIM Belgien', 'AIM Bélgica'],
    // SOG-0656 (décision de l'ergonome, 26 nov. ; dette SOG-0680 soldée le 24 déc. : les quatre langues) : la forme à déposer est dite (le PDF de la partie ENR 3.2 SEUL, nom lu sur le site de l'AIP belge : eAIP_Main/pdf/EB_ENR_3_2_en.pdf) et le lien de la page officielle suit ; le refus dit sa cause (notEnr, noZip)
    howto: [
      'Déposez ici le PDF de la partie ENR 3.2 de l’eAIP (« EB_ENR_3_2_en.pdf » ; il est aussi dans le zip de l’eAIP). À refaire à chaque cycle AIRAC.',
      'Download the PDF of part ENR 3.2 alone (“EB_ENR_3_2_en.pdf”), not the whole ENR, nor the amendment, nor the eAIP zip, then drop it here with “Choose the file…”. To redo at each AIRAC cycle.',
      'Laden Sie das PDF des Teils ENR 3.2 allein herunter („EB_ENR_3_2_en.pdf“), nicht das ganze ENR, nicht die Änderung und nicht das eAIP-Zip, und legen Sie es hier mit „Datei wählen…“ ab. Bei jedem AIRAC-Zyklus zu wiederholen.',
      'Descargue el PDF de la parte ENR 3.2 sola («EB_ENR_3_2_en.pdf»), no el ENR entero, ni la enmienda, ni el zip del eAIP, y deposítelo aquí con «Elegir el archivo…». A repetir en cada ciclo AIRAC.'
    ],
    page: ['Ouvrir l’eAIP de la Belgique', 'Open the Belgian eAIP', 'Das belgische eAIP öffnen', 'Abrir el eAIP de Bélgica'],
    pdf: ['Ouvrir l’ENR 3.2 de la Belgique (PDF)', 'Open the Belgian ENR 3.2 (PDF)', 'Das belgische ENR 3.2 öffnen (PDF)',
      'Abrir el ENR 3.2 de Bélgica (PDF)'
    ],
    notEnr: ['Ce PDF n’est pas la partie ENR 3.2. Déposez « EB_ENR_3_2_en.pdf ».',
      'This PDF is not part ENR 3.2. Drop “EB_ENR_3_2_en.pdf”.',
      'Dieses PDF ist nicht der Teil ENR 3.2. Legen Sie „EB_ENR_3_2_en.pdf“ ab.',
      'Este PDF no es la parte ENR 3.2. Deposite «EB_ENR_3_2_en.pdf».'
    ],
    noZip: ['Un zip n’est pas lu : sortez-en « EB_ENR_3_2_en.pdf ».',
      'A zip is not read: take “EB_ENR_3_2_en.pdf” out of it.',
      'Ein Zip wird nicht gelesen: Entnehmen Sie ihm „EB_ENR_3_2_en.pdf“.',
      'Un zip no se lee: extraiga de él «EB_ENR_3_2_en.pdf».'
    ],
    current: ['Pages déposées le {dep} (cycle {cycle}). Dernier amendement lu : {amd}.',
      'Pages dropped on {dep} (cycle {cycle}). Latest amendment read: {amd}.',
      'Seiten abgelegt am {dep} (Zyklus {cycle}). Letzte gelesene Änderung: {amd}.',
      'Páginas depositadas el {dep} (ciclo {cycle}). Última enmienda leída: {amd}.'
    ],
    future: ['Pages déposées le {dep}, en vigueur le {amd}.', 'Pages dropped on {dep}, in force on {amd}.',
      'Seiten abgelegt am {dep}, in Kraft am {amd}.',
      'Páginas depositadas el {dep}, en vigor el {amd}.'
    ],
    expired: ['Périmé depuis le {exp}. Déposez la page ENR 3.2 du cycle en cours.',
      'Expired since {exp}. Drop the ENR 3.2 page of the current cycle.',
      'Veraltet seit {exp}. Legen Sie die Seite ENR 3.2 des laufenden Zyklus ab.',
      'Caducado desde el {exp}. Deposite la página ENR 3.2 del ciclo en curso.'
    ],
    notRoutes: ['{name} : cette page ne sert pas au calcul des routes.', '{name}: this page is not used to compute routes.',
      '{name}: diese Seite dient nicht der Streckenberechnung.',
      '{name}: esta página no sirve para el cálculo de rutas.'
    ],
    noDate: ['{name} : aucune date d’amendement lisible. Rien n’a été déposé.',
      '{name}: no readable amendment date. Nothing was dropped.',
      '{name}: kein lesbares Änderungsdatum. Es wurde nichts abgelegt.',
      '{name}: ninguna fecha de enmienda legible. No se ha depositado nada.'
    ],
    notKept: ['{name} : ces pages sont plus anciennes que celles déjà déposées. Rien n’a été déposé.',
      '{name}: these pages are older than those already dropped. Nothing was dropped.',
      '{name}: diese Seiten sind älter als die bereits abgelegten. Es wurde nichts abgelegt.',
      '{name}: estas páginas son más antiguas que las ya depositadas. No se ha depositado nada.'
    ]
  },
  // SOG-0745 : la fiche d'une source prise PAR GESTE avec l'accès EAD de l'utilisateur (base/ead : la Lituanie) — aucun dépôt, le compte AVANT le geste, le bouton, ce que le geste a dit
  ead: {
    // SOG-0772 : l'EAD dans « Mettre à jour » (l'ergonome, 1er déc. 2026, Q-0173) — la phrase du régime est CALCULÉE par la page (la voie d'entrée et la présence du compte), le plan avant le lancement, le résultat par pays
    regimeNone: ['Se lit avec un accès EAD Basic : aucun n’est configuré.', 'Read with an EAD Basic access: none is configured.',
      'Wird mit einem EAD-Basic-Zugang gelesen: keiner ist eingerichtet.',
      'Se lee con un acceso EAD Basic: no hay ninguno configurado.'
    ],
    regimeDep: ['Prise par le lanceur avec votre accès EAD Basic — dépôt à la main possible.',
      'Taken by the launcher with your EAD Basic access — dropping it by hand is possible.',
      'Vom Starter mit Ihrem EAD-Basic-Zugang geholt — Ablegen von Hand möglich.',
      'La toma el lanzador con su acceso EAD Basic — el depósito a mano es posible.'
    ],
    regimeDepNone: ['À prendre à la main sur le site de la source. Avec un accès EAD Basic, le lanceur la prendrait.',
      'To take by hand on the site of the source. With an EAD Basic access, the launcher would take it.',
      'Von Hand auf der Seite der Quelle zu holen. Mit einem EAD-Basic-Zugang würde der Starter sie holen.',
      'Para tomar a mano en el sitio de la fuente. Con un acceso EAD Basic, el lanzador la tomaría.'
    ],
    noAccess: ['{s} : accès EAD non configuré, non lu.', '{s}: EAD access not configured, not read.',
      '{s}: EAD-Zugang nicht eingerichtet, nicht gelesen.', '{s}: acceso EAD no configurado, sin leer.'
    ],
    doEad: ['Ce que fait ce bouton : lire {n} documents avec votre accès EAD, reconstruire ce pays.',
      'What this button does: read {n} documents with your EAD access, rebuild this country.',
      'Was diese Schaltfläche tut: {n} Dokumente mit Ihrem EAD-Zugang lesen, dieses Land neu erstellen.',
      'Lo que hace este botón: leer {n} documentos con su acceso EAD, reconstruir este país.'
    ],
    doEadOne: ['Ce que fait ce bouton : lire 1 document avec votre accès EAD, reconstruire ce pays.',
      'What this button does: read 1 document with your EAD access, rebuild this country.',
      'Was diese Schaltfläche tut: 1 Dokument mit Ihrem EAD-Zugang lesen, dieses Land neu erstellen.',
      'Lo que hace este botón: leer 1 documento con su acceso EAD, reconstruir este país.'
    ],
    // SOG-0824 (SOG-0820 (i)) : la même lecture, en partie de la ligne « Ce que fait ce bouton : … » d'un pays qui a aussi à télécharger
    readOwn: ['lire {n} documents avec votre accès EAD', 'read {n} documents with your EAD access',
      '{n} Dokumente mit Ihrem EAD-Zugang lesen', 'leer {n} documentos con su acceso EAD'
    ],
    readOwnOne: ['lire 1 document avec votre accès EAD', 'read 1 document with your EAD access',
      '1 Dokument mit Ihrem EAD-Zugang lesen', 'leer 1 documento con su acceso EAD'
    ],
    already: ['{s} : déjà lu pour l’édition en vigueur.', '{s}: already read for the edition in force.',
      '{s}: für die gültige Ausgabe bereits gelesen.', '{s}: ya leída para la edición en vigor.'
    ],
    alreadyList: ['Déjà lu pour l’édition en vigueur : {z}.', 'Already read for the edition in force: {z}.',
      'Für die gültige Ausgabe bereits gelesen: {z}.', 'Ya leído para la edición en vigor: {z}.'
    ],
    // la phrase du bouton général : « … lire {n} documents de {z} avec votre accès EAD … » (le pays, jamais l'éditeur : l'écran général)
    doRead: ['lire {n} documents de {z} avec votre accès EAD', 'read {n} documents of {z} with your EAD access',
      '{n} Dokumente von {z} mit Ihrem EAD-Zugang lesen', 'leer {n} documentos de {z} con su acceso EAD'
    ],
    doReadOne: ['lire 1 document de {z} avec votre accès EAD', 'read 1 document of {z} with your EAD access',
      '1 Dokument von {z} mit Ihrem EAD-Zugang lesen', 'leer 1 documento de {z} con su acceso EAD'
    ],
    // le plan de la mise à jour générale, AVANT le lancement : l'état d'abord, des formes invariables, des pays
    planConn: ['Une seule connexion à l’EAD, au moins {d}.', 'A single connection to the EAD, at least {d}.',
      'Eine einzige Verbindung zum EAD, mindestens {d}.', 'Una sola conexión al EAD, al menos {d}.'
    ],
    planNone: ['Accès EAD non configuré. Non lu : {z}.', 'EAD access not configured. Not read: {z}.',
      'EAD-Zugang nicht eingerichtet. Nicht gelesen: {z}.', 'Acceso EAD no configurado. Sin leer: {z}.'
    ],
    planOver: ['{m} autres documents attendront la mise à jour suivante.', '{m} other documents will wait for the next update.',
      '{m} weitere Dokumente warten auf die nächste Aktualisierung.',
      '{m} documentos más esperarán a la próxima actualización.'
    ],
    planOverOne: ['1 autre document attendra la mise à jour suivante.', '1 other document will wait for the next update.',
      '1 weiteres Dokument wartet auf die nächste Aktualisierung.',
      '1 documento más esperará a la próxima actualización.'
    ],
    // le blocage après un refus de l'hôte (le lanceur le tient : `blockedSeconds`)
    // « Accès EAD suspendu jusqu'au … » et les motifs de la porte : frame/lib/ead_reasons.js (SOG-0825)
    suspendedSrc: ['{s} : accès EAD suspendu jusqu’au {d} à {h} après un refus, non lu.',
      '{s}: EAD access suspended until {d} at {h} after a refusal, not read.',
      '{s}: EAD-Zugang ausgesetzt bis {d} um {h} nach einer Ablehnung, nicht gelesen.',
      '{s}: acceso EAD suspendido hasta el {d} a las {h} tras un rechazo, sin leer.'
    ],
    whyLabel: ['pourquoi ?', 'why?', 'warum?', '¿por qué?'],
    whyText: ['{r} requêtes à l’EAD, en une seule connexion, une à la fois : l’ouverture de la bibliothèque, puis deux par document.',
      '{r} requests to the EAD, in a single connection, one at a time: opening the library, then two per document.',
      '{r} Anfragen an das EAD, in einer einzigen Verbindung, nacheinander: Öffnen der Bibliothek, dann zwei je Dokument.',
      '{r} solicitudes al EAD, en una sola conexión, una a la vez: la apertura de la biblioteca y luego dos por documento.'
    ],
    // le résultat par pays
    resRead: ['{s} : lu.', '{s}: read.', '{s}: gelesen.', '{s}: leída.'],
    resUnchanged: ['{s} : rien n’a changé.', '{s}: nothing changed.', '{s}: nichts hat sich geändert.', '{s}: nada ha cambiado.'],
    resFailed: ['{s} : non lu — {r}.', '{s}: not read — {r}.', '{s}: nicht gelesen — {r}.', '{s}: sin leer — {r}.'],
    resNotTried: ['{s} : non tenté.', '{s}: not tried.', '{s}: nicht versucht.', '{s}: no intentada.'],
    resLimit: ['La lecture EAD de cette mise à jour a atteint sa limite : le reste attendra la mise à jour suivante.',
      'The EAD reading of this update has reached its limit: the rest will wait for the next update.',
      'Das EAD-Lesen dieser Aktualisierung hat seine Grenze erreicht: der Rest wartet auf die nächste Aktualisierung.',
      'La lectura del EAD de esta actualización ha alcanzado su límite: el resto esperará a la próxima actualización.'
    ],
    // le résultat de l'écran général : « {cause} : la lecture EAD … est arrêtée, le reste continue. Lu : … Non lu : … Non tenté : … Aucune nouvelle connexion … » (les pays)
    resStoppedLine: ['{c} : la lecture EAD de cette mise à jour est arrêtée, le reste continue.',
      '{c}: the EAD reading of this update is stopped, the rest goes on.',
      '{c}: das EAD-Lesen dieser Aktualisierung ist beendet, der Rest läuft weiter.',
      '{c}: la lectura del EAD de esta actualización se detiene, el resto continúa.'
    ],
    resNoNew: ['Aucune nouvelle connexion à l’EAD avant {h} h.', 'No new connection to the EAD before {h} h.',
      'Keine neue Verbindung zum EAD vor {h} h.', 'Ninguna nueva conexión al EAD antes de {h} h.'
    ],
    resCause: {
      'host-refused': ['L’EAD a refusé la connexion', 'The EAD refused the connection', 'Das EAD hat die Verbindung abgelehnt',
        'El EAD rechazó la conexión'
      ],
      'connection-refused-recently': ['L’EAD a refusé la connexion récemment', 'The EAD refused the connection recently',
        'Das EAD hat die Verbindung kürzlich abgelehnt', 'El EAD rechazó la conexión hace poco'
      ],
      'library-unavailable': ['La bibliothèque de l’EAD est indisponible', 'The EAD library is unavailable',
        'Die Bibliothek des EAD ist nicht verfügbar', 'La biblioteca del EAD no está disponible'
      ],
      'outside-ead': ['Une adresse hors de l’EAD a été refusée', 'An address outside the EAD was refused',
        'Eine Adresse außerhalb des EAD wurde abgelehnt', 'Se rechazó una dirección fuera del EAD'
      ],
      'credentials-refused': ['L’EAD a refusé ces identifiants', 'The EAD refused these credentials',
        'Das EAD hat diese Zugangsdaten abgelehnt',
        'El EAD rechazó estas credenciales'
      ]
    },
    rowRead: ['Lu : {z}.', 'Read: {z}.', 'Gelesen: {z}.', 'Leído: {z}.'],
    rowUnchanged: ['Inchangé : {z}.', 'Unchanged: {z}.', 'Unverändert: {z}.', 'Sin cambios: {z}.'],
    rowFailed: ['Non lu : {z}.', 'Not read: {z}.', 'Nicht gelesen: {z}.', 'Sin leer: {z}.'],
    rowSkippedPersonal: ['Licence non déclarée : {z}.', 'Licence not declared: {z}.', 'Lizenz nicht erklärt: {z}.',
      'Licencia no declarada: {z}.'
    ], // l'état d'abord, une forme invariable (le pays ne s'accorde pas)
    rowNotTried: ['Non tenté : {z}.', 'Not tried: {z}.', 'Nicht versucht: {z}.', 'No intentado: {z}.'],
    count: ['{n} documents seront lus avec votre accès EAD.', '{n} documents will be read with your EAD access.',
      '{n} Dokumente werden mit Ihrem EAD-Zugang gelesen.',
      '{n} documentos se leerán con su acceso EAD.'
    ],
    countOne: ['1 document sera lu avec votre accès EAD.', '1 document will be read with your EAD access.',
      '1 Dokument wird mit Ihrem EAD-Zugang gelesen.',
      '1 documento se leerá con su acceso EAD.'
    ],
    // SOG-0812 : sans accès configuré, le compte ne promet rien : « à lire, une fois… »
    countNoAccess: ['{n} documents à lire, une fois votre accès EAD configuré.',
      '{n} documents to read, once your EAD access is configured.',
      '{n} Dokumente zu lesen, sobald Ihr EAD-Zugang eingerichtet ist.',
      '{n} documentos por leer, cuando su acceso EAD esté configurado.'
    ],
    countNoAccessOne: ['1 document à lire, une fois votre accès EAD configuré.',
      '1 document to read, once your EAD access is configured.',
      '1 Dokument zu lesen, sobald Ihr EAD-Zugang eingerichtet ist.', '1 documento por leer, cuando su acceso EAD esté configurado.'
    ],
    read: ['Lire avec l’EAD', 'Read with the EAD', 'Mit dem EAD lesen', 'Leer con el EAD'],
    running: ['Lecture avec l’EAD en cours…', 'Reading with the EAD…', 'Lesen mit dem EAD läuft…', 'Leyendo con el EAD…'],
    // SOG-0764 : un seul mot pour ce qui est pris — « documents » (jamais « fichier » ni « pages ») ; après une lecture le geste devient « Relire avec l'EAD »
    state: ['Documents lus avec l’EAD le {dep}. Dernier amendement lu : {amd}.',
      'Documents read with the EAD on {dep}. Last amendment read: {amd}.',
      'Dokumente am {dep} mit dem EAD gelesen. Zuletzt gelesene Änderung: {amd}.',
      'Documentos leídos con el EAD el {dep}. Última enmienda leída: {amd}.'
    ],
    reread: ['Relire avec l’EAD', 'Read again with the EAD', 'Erneut mit dem EAD lesen', 'Releer con el EAD'],
    // SOG-0820 : pendant une suspension, les documents à lire (la phrase `suspended` suit)
    toRead: ['{n} documents à lire.', '{n} documents to read.', '{n} Dokumente zu lesen.', '{n} documentos por leer.'],
    toReadOne: ['1 document à lire.', '1 document to read.', '1 Dokument zu lesen.', '1 documento por leer.'],
    again: ['Une nouvelle lecture reprendra les {n} documents.', 'A new reading will read the {n} documents again.',
      'Eine neue Lesung liest die {n} Dokumente erneut.', 'Una nueva lectura volverá a leer los {n} documentos.'
    ],
    againOne: ['Une nouvelle lecture reprendra le document.', 'A new reading will read the document again.',
      'Eine neue Lesung liest das Dokument erneut.', 'Una nueva lectura volverá a leer el documento.'
    ],
    // la ligne des voies d'un jeu pris par l'EAD (base/cycle : `set.inForce.routeSections { nil, unread }`) : les sections ENR prouvées vides (NIL) et les non lues
    routesNil: ['Aucune voie publiée par l’éditeur : les sections ENR 3.1, 3.2 et 3.3 sont déclarées vides (NIL).',
      'No airway published by the publisher: sections ENR 3.1, 3.2 and 3.3 are declared empty (NIL).',
      'Keine Strecke vom Herausgeber veröffentlicht: die Abschnitte ENR 3.1, 3.2 und 3.3 sind als leer (NIL) erklärt.',
      'Ninguna aerovía publicada por el editor: las secciones ENR 3.1, 3.2 y 3.3 están declaradas vacías (NIL).'
    ],
    // le repli quand `unread` n'est pas vide (un jeu posé par un ancien lecteur : « non dit par les documents lus », sans cause) — l'état d'abord, des formes invariables
    routesSome: ['Voies — déclaré vide (NIL) : ENR {nil}. Non dit par les documents lus : ENR {unread}. Relisez avec l’EAD.',
      'Airways — declared empty (NIL): ENR {nil}. Not said by the documents read: ENR {unread}. Read again with the EAD.',
      'Strecken — als leer (NIL) erklärt: ENR {nil}. Von den gelesenen Dokumenten nicht gesagt: ENR {unread}. Erneut mit dem EAD lesen.',
      'Aerovías — declarado vacío (NIL): ENR {nil}. No dicho por los documentos leídos: ENR {unread}. Relea con el EAD.'
    ],
    routesNone: ['Voies — non dit par les documents lus : ENR {unread}. Relisez avec l’EAD.',
      'Airways — not said by the documents read: ENR {unread}. Read again with the EAD.',
      'Strecken — von den gelesenen Dokumenten nicht gesagt: ENR {unread}. Erneut mit dem EAD lesen.',
      'Aerovías — no dicho por los documentos leídos: ENR {unread}. Relea con el EAD.'
    ],
    points: ['{n} points lus.', '{n} points read.', '{n} Punkte gelesen.', '{n} puntos leídos.'],
    // le refus : l'identifiant manquant est dit ET mène au panneau existant ; la page ne montre ni ne demande jamais un identifiant
    noCredentials: ['Identifiants EAD Basic absents :', 'EAD Basic credentials missing:', 'EAD-Basic-Zugangsdaten fehlen:',
      'Faltan las credenciales de EAD Basic:'
    ],
    keys: ['Clés d’API de la compagnie (IVAO, EAD Basic)', 'Airline API keys (IVAO, EAD Basic)',
      'API-Schlüssel der Fluggesellschaft (IVAO, EAD Basic)', 'Claves API de la aerolínea (IVAO, EAD Basic)'
    ], // le titre EXACT de la carte (frame/settings/admin_links.js)
    done: ['Lecture avec l’EAD terminée.', 'Reading with the EAD done.', 'Lesen mit dem EAD beendet.', 'Lectura con el EAD terminada.'],
    cancelled: ['Lecture avec l’EAD arrêtée.', 'Reading with the EAD stopped.', 'Lesen mit dem EAD angehalten.',
      'Lectura con el EAD detenida.'
    ],
    refused: ['Lecture avec l’EAD refusée : {r}.', 'Reading with the EAD was refused — {r}.', 'Lesen mit dem EAD abgelehnt: {r}.',
      'Lectura con el EAD rechazada: {r}.'
    ],
    why: {
      'library-unavailable': ['la bibliothèque de l’EAD ne répond pas', 'the EAD library does not answer',
        'die EAD-Bibliothek antwortet nicht', 'la biblioteca del EAD no responde'
      ],
      'country-or-section-unavailable': ['le pays ou la section n’est pas dans la bibliothèque',
        'the country or the section is not in the library',
        'das Land oder der Abschnitt ist nicht in der Bibliothek', 'el país o la sección no está en la biblioteca'
      ],
      'missing-or-ambiguous-documents': ['un document manque ou n’est pas unique', 'a document is missing or not unique',
        'ein Dokument fehlt oder ist nicht eindeutig',
        'falta un documento o no es único'
      ],
      'document-unavailable-or-invalid': ['un document est indisponible ou invalide', 'a document is unavailable or invalid',
        'ein Dokument ist nicht verfügbar oder ungültig',
        'un documento no está disponible o no es válido'
      ],
      'merge-pending': ['une fusion interrompue attend dans data/', 'an interrupted merge waits in data/',
        'eine unterbrochene Zusammenführung wartet in data/',
        'una fusión interrumpida espera en data/'
      ],
      failed: ['la lecture a échoué', 'the reading failed', 'das Lesen ist fehlgeschlagen', 'la lectura ha fallado']
    }
  },
  // SOG-0746 (lot E réseau, 1er déc. 2026) : la fiche d'une source dont le PAQUET complet se prend sur le site de l'éditeur au GESTE de l'utilisateur (base/package : les Pays-Bas, l'Estonie) — les mots de l'ergonome et ses neuf retouches ;
  // « Édition » nomme l'édition en vigueur (sa date), « {h} » l'hôte que le lanceur dit (à défaut l'éditeur) ; en anglais UN seul mot pour le geste : « take »
  pkg: {
    // SOG-0746 amendé (décision de l'ergonome, 13 déc. 2026 : pas de question) : la ligne de « Mettre à jour » pour le paquet complet, ses réserves ; le pays et le poids, jamais le nombre de requêtes
    updStep: ['Paquet complet · {z}', 'Complete package · {z}', 'Vollständiges Paket · {z}', 'Paquete completo · {z}'],
    updWeight: [' : {size}', ': {size}', ': {size}', ': {size}'],
    updCount: [' : {done} sur {total}', ': {done} of {total}', ': {done} von {total}', ': {done} de {total}'],
    updCancel: ['Annuler ce paquet', 'Cancel this package', 'Dieses Paket abbrechen', 'Cancelar este paquete'],
    updNoRoom: [' : non pris, {size} demandé, {free} libres.', ': not taken, {size} needed, {free} free.',
      ': nicht geholt, {size} benötigt, {free} frei.',
      ': no tomado, se piden {size}, hay {free} libres.'
    ],
    updSkip: [' : non pris, {why}. Déposez-le à la main.', ': not taken, {why}. Drop it by hand.',
      ': nicht geholt, {why}. Legen Sie es von Hand ab.',
      ': no tomado, {why}. Deposítelo a mano.'
    ],
    updCancelled: [' : annulé. Rien n’est installé, il manque le paquet ({size}). Il repart au prochain « Mettre à jour ».',
      ': cancelled. Nothing is installed, the package ({size}) is missing. It starts again at the next “Update”.',
      ': abgebrochen. Nichts ist installiert, das Paket ({size}) fehlt. Es startet beim nächsten „Aktualisieren“ erneut.',
      ': cancelado. No se ha instalado nada, falta el paquete ({size}). Vuelve a empezar en la próxima «Actualizar».'
    ],
    updChanged: [' : non pris, l’éditeur a publié une autre édition depuis le plan. Il repart au prochain « Mettre à jour ».',
      ': not taken, the publisher has published another edition since the plan. It starts again at the next “Update”.',
      ': nicht geholt, der Herausgeber hat seit dem Plan eine andere Ausgabe veröffentlicht. Es startet beim nächsten „Aktualisieren“ erneut.',
      ': no tomado, el editor ha publicado otra edición desde el plan. Vuelve a empezar en la próxima «Actualizar».'
    ],
    // une seule forme pour les lignes du paquet : l'étiquette, « : », puis l'état ; la phrase d'un refus (déjà entière) suit le même deux-points
    updColon: [' : ', ': ', ': ', ': '],
    updWhy: {
      'unannounced': ['l’éditeur n’annonce pas son poids', 'the publisher does not announce its weight',
        'der Herausgeber gibt das Gewicht nicht an',
        'el editor no anuncia su peso'
      ],
      'too-large': ['plus lourd que la borne du lanceur', 'heavier than the bound of the launcher',
        'schwerer als die Grenze des Starters',
        'más pesado que el límite del lanzador'
      ],
      'no-space': ['pas assez de place libre sur ce poste', 'not enough free room on this workstation',
        'nicht genug freier Platz auf diesem Rechner',
        'no hay espacio libre suficiente en este equipo'
      ],
      'unavailable': ['le site de l’éditeur ne répond pas comme attendu', 'the publisher’s site does not answer as expected',
        'die Seite des Herausgebers antwortet nicht wie erwartet', 'el sitio del editor no responde como se esperaba'
      ]
    },
    // R3 : sans code, pas de parenthèse
    refused: ['{h} a refusé la demande ({code}). Déposez le paquet à la main.',
      '{h} refused the request ({code}). Drop the package by hand.',
      '{h} hat die Anfrage abgelehnt ({code}). Legen Sie das Paket von Hand ab.',
      '{h} rechazó la solicitud ({code}). Deposite el paquete a mano.'
    ],
    refusedNoCode: ['{h} a refusé la demande. Déposez le paquet à la main.', '{h} refused the request. Drop the package by hand.',
      '{h} hat die Anfrage abgelehnt. Legen Sie das Paket von Hand ab.', '{h} rechazó la solicitud. Deposite el paquete a mano.'
    ],
    why: {
      // R8 : « changed » dit que le site ne répond plus comme attendu ; « failed » : réessayer ou déposer, « Chercher » est gardé ; « merge-pending » : la phrase du dépôt à la main (TX.up.why)
      changed: ['Le site de l’éditeur ne répond plus comme attendu : rien n’est installé. Déposez le paquet à la main.',
        'The publisher’s site no longer answers as expected: nothing is installed. Drop the package by hand.',
        'Die Seite des Herausgebers antwortet nicht mehr wie erwartet: nichts ist installiert. Legen Sie das Paket von Hand ab.',
        'El sitio del editor ya no responde como se esperaba: no se ha instalado nada. Deposite el paquete a mano.'
      ],
      network: ['{h} ne répond pas : rien n’est installé. Réessayez plus tard, ou déposez le paquet à la main.',
        '{h} does not answer: nothing is installed. Try again later, or drop the package by hand.',
        '{h} antwortet nicht: nichts ist installiert. Versuchen Sie es später erneut oder legen Sie das Paket von Hand ab.',
        '{h} no responde: no se ha instalado nada. Inténtelo más tarde, o deposite el paquete a mano.'
      ],
      deadline: ['La prise a dépassé le temps alloué (30 minutes) : rien n’est installé. Déposez le paquet à la main.',
        'The take went over the time allowed (30 minutes): nothing is installed. Drop the package by hand.',
        'Das Holen hat die erlaubte Zeit überschritten (30 Minuten): nichts ist installiert. Legen Sie das Paket von Hand ab.',
        'La toma superó el tiempo permitido (30 minutos): no se ha instalado nada. Deposite el paquete a mano.'
      ],
      space: [
        'La place libre de ce poste ne suffit pas pour prendre et lire ce paquet : rien n’est installé. Libérez de la place, puis cherchez de nouveau.',
        'The free room of this workstation is not enough to take and read this package: nothing is installed. Free some room, then look again.',
        'Der freie Platz dieses Rechners reicht nicht, um dieses Paket zu holen und zu lesen: nichts ist installiert. Schaffen Sie Platz und suchen Sie dann erneut.',
        'El espacio libre de este equipo no basta para tomar y leer este paquete: no se ha instalado nada. Libere espacio y busque de nuevo.'
      ],
      'too-large': ['Le lanceur ne prend pas plus de {max} : déposez le paquet à la main.',
        'The launcher does not take more than {max}: drop the package by hand.',
        'Der Starter holt nicht mehr als {max}: Legen Sie das Paket von Hand ab.',
        'El lanzador no toma más de {max}: deposite el paquete a mano.'
      ],
      'not-a-package': ['Ce que l’éditeur a envoyé n’est pas un paquet reconnu : rien n’est installé. Déposez le paquet à la main.',
        'What the publisher sent is not a recognised package: nothing is installed. Drop the package by hand.',
        'Was der Herausgeber gesendet hat, ist kein erkanntes Paket: nichts ist installiert. Legen Sie das Paket von Hand ab.',
        'Lo que envió el editor no es un paquete reconocido: no se ha instalado nada. Deposite el paquete a mano.'
      ],
      // la cause DEVANT « Réessayez » (contrôle de l'ergonome) : la prise a échoué, rien n'est installé ; la recherche a échoué
      failed: ['La prise du paquet a échoué : rien n’est installé. Réessayez, ou déposez le paquet à la main.',
        'Taking the package failed: nothing is installed. Try again, or drop the package by hand.',
        'Das Holen des Pakets ist fehlgeschlagen: nichts ist installiert. Versuchen Sie es erneut oder legen Sie das Paket von Hand ab.',
        'La toma del paquete ha fallado: no se ha instalado nada. Inténtelo de nuevo, o deposite el paquete a mano.'
      ]
    },
    takingNote: ['Prise du paquet en cours.', 'Taking the package.', 'Das Paket wird geholt.', 'Tomando el paquete.'],
    // la notification d'une prise réussie : l'origine est dite ICI, une fois (la case montre la ligne ordinaire du dépôt)
    done: ['Paquet pris sur {h}.', 'Package taken from {h}.', 'Paket von {h} geholt.', 'Paquete tomado de {h}.']
  },
  // « Choisir le fichier… » (SOG-0199) : l'envoi d'un fichier choisi au lanceur, qui le reconnaît par son contenu
  // SOG-0741 (1er déc. 2026) : la collection d'une source dont l'ENR 3.2 tient en plusieurs PDF (la Finlande) — les mots de l'ergonome : UN seul mot, « PDF » (ni « pièce » ni « fichier ») ; les phrases de l'assemblage (replaced, future, conflict) sont celles de aip.collection.PHRASES
  col: {
    howto: [
      'Choisissez les PDF de l’ENR 3.2, un ou plusieurs à la fois : un PDF par voie. Ils restent en réserve sur ce poste, 7 jours au plus. Rien n’est installé avant « Installer cette collection ».',
      'Choose the PDFs of ENR 3.2, one or several at a time: one PDF per route. They stay in reserve on this workstation, 7 days at most. Nothing is installed before “Install this collection”.',
      'Wählen Sie die PDF der ENR 3.2, eines oder mehrere auf einmal: ein PDF je Strecke. Sie bleiben auf diesem Rechner in Reserve, höchstens 7 Tage. Vor „Diese Sammlung installieren“ wird nichts installiert.',
      'Elija los PDF de la ENR 3.2, uno o varios a la vez: un PDF por ruta. Quedan en reserva en este puesto, 7 días como máximo. No se instala nada antes de «Instalar esta colección».'
    ],
    add: ['Ajouter des PDF…', 'Add PDFs…', 'PDF hinzufügen…', 'Añadir PDF…'],
    install: ['Installer cette collection', 'Install this collection', 'Diese Sammlung installieren', 'Instalar esta colección'],
    drop: ['Vider la réserve', 'Empty the reserve', 'Reserve leeren', 'Vaciar la reserva'],
    stop: ['Arrêter', 'Stop', 'Anhalten', 'Detener'],
    none: ['Aucun PDF en réserve.', 'No PDF in reserve.', 'Kein PDF in Reserve.', 'Ningún PDF en reserva.'],
    reserve: [
      'En réserve : {n} PDF ({b}). Voies lues : {r}.',
      'In reserve: {n} PDF ({b}). Routes read: {r}.',
      'In Reserve: {n} PDF ({b}). Gelesene Strecken: {r}.',
      'En reserva: {n} PDF ({b}). Rutas leídas: {r}.'
    ],
    declare: [
      'Installer remplace le jeu de ce pays par cette collection. Vous la déclarez complète : le poste ne le vérifie pas.',
      'Installing replaces the set of this country by this collection. You declare it complete: the workstation does not check it.',
      'Das Installieren ersetzt den Satz dieses Landes durch diese Sammlung. Sie erklären sie für vollständig: der Rechner prüft das nicht.',
      'Instalar sustituye el conjunto de este país por esta colección. Usted la declara completa: el puesto no lo comprueba.'
    ],
    state: [
      'Pages déposées le {dep}. Dernier amendement lu : {amd}. {n} voie(s) ; collection déclarée complète, non vérifiée.',
      'Pages deposited on {dep}. Last amendment read: {amd}. {n} route(s); collection declared complete, not checked.',
      'Seiten hinterlegt am {dep}. Letzte gelesene Änderung: {amd}. {n} Strecke(n); Sammlung für vollständig erklärt, nicht geprüft.',
      'Páginas depositadas el {dep}. Última enmienda leída: {amd}. {n} ruta(s); colección declarada completa, no comprobada.'
    ],
    stateVerified: [
      'Pages déposées le {dep}. Dernier amendement lu : {amd}. {n} voie(s) ; collection vérifiée contre l’index de l’éditeur.',
      'Pages deposited on {dep}. Last amendment read: {amd}. {n} route(s); collection checked against the publisher’s index.',
      'Seiten hinterlegt am {dep}. Letzte gelesene Änderung: {amd}. {n} Strecke(n); Sammlung gegen den Index des Herausgebers geprüft.',
      'Páginas depositadas el {dep}. Última enmienda leída: {amd}. {n} ruta(s); colección comprobada con el índice del editor.'
    ],
    batch: [
      '{n} PDF reçu(s) en réserve.',
      '{n} PDF received in reserve.',
      '{n} PDF in Reserve erhalten.',
      '{n} PDF recibido(s) en reserva.'
    ],
    noneReceived: [
      'Aucun PDF reçu ; {r} refusé(s) : voir sous « Ajouter des PDF… ».',
      'No PDF received; {r} refused: see under “Add PDFs…”.',
      'Kein PDF erhalten; {r} abgelehnt: siehe unter „PDF hinzufügen…“.',
      'Ningún PDF recibido; {r} rechazado(s): véase bajo «Añadir PDF…».'
    ],
    notRoute: [
      'ce PDF n’est pas une voie de cette source.',
      'this PDF is not a route of this source.',
      'dieses PDF ist keine Strecke dieser Quelle.',
      'este PDF no es una ruta de esta fuente.'
    ],
    missingDone: [
      'Voies que ce poste avait et que la collection n’a pas : {r}.',
      'Routes this workstation had and the collection does not have: {r}.',
      'Strecken, die dieser Rechner hatte und die Sammlung nicht hat: {r}.',
      'Rutas que este puesto tenía y que la colección no tiene: {r}.'
    ],
    batchRefused: [
      '{n} PDF reçu(s), {r} refusé(s) : voir sous « Ajouter des PDF… ».',
      '{n} PDF received, {r} refused: see under “Add PDFs…”.',
      '{n} PDF erhalten, {r} abgelehnt: siehe unter „PDF hinzufügen…“.',
      '{n} PDF recibido(s), {r} rechazado(s): véase bajo «Añadir PDF…».'
    ],
    installed: [
      'Collection installée : {r} voie(s). Collection déclarée complète, non vérifiée.',
      'Collection installed: {r} route(s). Collection declared complete, not checked.',
      'Sammlung installiert: {r} Strecke(n). Sammlung für vollständig erklärt, nicht geprüft.',
      'Colección instalada: {r} ruta(s). Colección declarada completa, no comprobada.'
    ],
    replaced: [
      '{voie} : PDF du {ancien} remplacé par celui du {nouveau}.',
      '{voie}: PDF of {ancien} replaced by the one of {nouveau}.',
      '{voie}: PDF vom {ancien} durch das vom {nouveau} ersetzt.',
      '{voie}: PDF del {ancien} sustituido por el del {nouveau}.'
    ],
    future: [
      '{voie} : en vigueur le {date} seulement ; non installée.',
      '{voie}: in force on {date} only; not installed.',
      '{voie}: erst am {date} gültig; nicht installiert.',
      '{voie}: en vigor solo el {date}; no instalada.'
    ],
    conflict: [
      '{voie} : deux PDF du {date} au contenu différent ; voie écartée.',
      '{voie}: two PDFs of {date} with different content; route left out.',
      '{voie}: zwei PDF vom {date} mit unterschiedlichem Inhalt; Strecke ausgelassen.',
      '{voie}: dos PDF del {date} con contenido distinto; ruta descartada.'
    ],
    missing: [
      'Voies que ce poste a aujourd’hui et que la collection n’a pas : {r}.',
      'Routes this workstation has today and the collection does not have: {r}.',
      'Strecken, die dieser Rechner heute hat und die Sammlung nicht hat: {r}.',
      'Rutas que este puesto tiene hoy y que la colección no tiene: {r}.'
    ],
    discarded: [
      '{n} PDF écarté(s) : illisible(s), modifié(s) ou disparu(s) depuis la mise en réserve.',
      '{n} PDF set aside: unreadable, changed or gone since they were put in reserve.',
      '{n} PDF beiseitegelegt: unlesbar, verändert oder seit der Reservierung verschwunden.',
      '{n} PDF apartado(s): ilegible(s), modificado(s) o desaparecido(s) desde que se pusieron en reserva.'
    ],
    dropped: [
      'Réserve vidée ({n} PDF).',
      'Reserve emptied ({n} PDF).',
      'Reserve geleert ({n} PDF).',
      'Reserva vaciada ({n} PDF).'
    ],
    tooBig: [
      'Ce PDF dépasse 32 Mo : il n’est pas envoyé.',
      'This PDF is over 32 MB: it is not sent.',
      'Dieses PDF ist größer als 32 MB: es wird nicht gesendet.',
      'Este PDF supera los 32 MB: no se envía.'
    ],
    tooMany: [
      'La réserve tient 120 PDF au plus : celui-ci n’est pas envoyé.',
      'The reserve holds 120 PDFs at most: this one is not sent.',
      'Die Reserve fasst höchstens 120 PDF: dieses wird nicht gesendet.',
      'La reserva admite 120 PDF como máximo: este no se envía.'
    ],
    full: [
      'La réserve de cette source tient 512 Mo au plus : ce PDF n’est pas envoyé.',
      'The reserve of this source holds 512 MB at most: this PDF is not sent.',
      'Die Reserve dieser Quelle fasst höchstens 512 MB: dieses PDF wird nicht gesendet.',
      'La reserva de esta fuente admite 512 MB como máximo: este PDF no se envía.'
    ],
    running: ['Assemblage de la collection…', 'Assembling the collection…', 'Sammlung wird zusammengesetzt…',
      'Ensamblando la colección…'
    ],
    empty: ['Aucun PDF en réserve : rien à installer.', 'No PDF in reserve: nothing to install.',
      'Kein PDF in Reserve: nichts zu installieren.', 'Ningún PDF en reserva: nada que instalar.'
    ],
    noRoutes: ['Aucune voie lue dans cette collection : rien n’est installé.', 'No route read in this collection: nothing is installed.',
      'Keine Strecke in dieser Sammlung gelesen: nichts wird installiert.', 'Ninguna ruta leída en esta colección: no se instala nada.'
    ],
    timeout: ['L’assemblage a dépassé 20 minutes : rien n’est installé, les PDF restent en réserve.',
      'The assembly went over 20 minutes: nothing is installed, the PDFs stay in reserve.',
      'Das Zusammensetzen dauerte über 20 Minuten: nichts wird installiert, die PDF bleiben in Reserve.',
      'El ensamblado superó los 20 minutos: no se instala nada, los PDF siguen en reserva.'
    ],
    cancelled: ['Assemblage arrêté : rien n’est installé, les PDF restent en réserve.',
      'Assembly stopped: nothing is installed, the PDFs stay in reserve.',
      'Zusammensetzen angehalten: nichts wird installiert, die PDF bleiben in Reserve.',
      'Ensamblado detenido: no se instala nada, los PDF siguen en reserva.'
    ],
    failed: ['L’assemblage a échoué : rien n’est installé, les PDF restent en réserve.',
      'The assembly failed: nothing is installed, the PDFs stay in reserve.',
      'Das Zusammensetzen ist fehlgeschlagen: nichts wird installiert, die PDF bleiben in Reserve.',
      'El ensamblado ha fallado: no se instala nada, los PDF siguen en reserva.'
    ]
  },
  up: {
    // SOG-0766 (décision de l'ergonome, 1er déc. 2026) : une cause = une phrase, la même dans la notification et sur la ligne du dernier dépôt refusé ; rien ne relit le paquet : « à redéposer après une mise à jour de la suite »
    directionUnread: [
      'Certains sens des voies restent illisibles. Rien n’est installé. Gardez ce fichier : à redéposer après une mise à jour de la suite.',
      'Some airway directions remain unreadable. Nothing is installed. Keep this file: to be deposited again after an update of the suite.',
      'Einige Streckenrichtungen bleiben unlesbar. Nichts ist installiert. Behalten Sie diese Datei: nach einer Aktualisierung der Suite erneut ablegen.',
      'Algunos sentidos de las rutas siguen sin poder leerse. No se ha instalado nada. Conserve este archivo: para depositarlo de nuevo tras una actualización de la suite.'
    ],
    // la collection de PDF (la Finlande) : les PDF restent en réserve sur ce poste (7 jours au plus), ce qui est vrai pour elle
    directionUnreadCol: [
      'Certains sens des voies restent illisibles. La source n’est pas installée ; les PDF restent en réserve.',
      'Some airway directions remain unreadable. The source is not installed; the PDFs stay in reserve.',
      'Einige Streckenrichtungen bleiben unlesbar. Die Quelle ist nicht installiert; die PDF bleiben in Reserve.',
      'Algunos sentidos de las rutas siguen sin poder leerse. La fuente no está instalada; los PDF siguen en reserva.'
    ],
    // la ligne du dernier dépôt refusé (SOG-0766), sous « Choisir le fichier… », lue de `item.lastRefusal` de base/cycle : la même pendant la séance et après un rechargement ; l'édition de l'éditeur quand le lecteur l'a lue, sinon le jour du refus (jamais l'heure, jamais les deux dates)
    lastRefusedEd: ['Dernier dépôt refusé — édition du {d} : {cause}. Rien n’est installé. {next}',
      'Last deposit refused — edition of {d}: {cause}. Nothing is installed. {next}',
      'Letzte Ablage abgelehnt — Ausgabe vom {d}: {cause}. Nichts ist installiert. {next}',
      'Último depósito rechazado — edición del {d}: {cause}. No se ha instalado nada. {next}'
    ],
    lastRefusedAt: ['Dernier dépôt refusé le {d} : {cause}. Rien n’est installé. {next}',
      'Last deposit refused on {d}: {cause}. Nothing is installed. {next}',
      'Letzte Ablage am {d} abgelehnt: {cause}. Nichts ist installiert. {next}',
      'Último depósito rechazado el {d}: {cause}. No se ha instalado nada. {next}'
    ],
    // les mots par code de la table fermée (REFUSAL_FAMILY de model_countries.js) : la cause, puis la suite de la famille — « package » : le pilote a un geste ; « reader » : aucun geste aujourd'hui
    readRefusal: {
      cause: {
        'unread-direction': ['certains sens des voies restent illisibles', 'some airway directions remain unreadable',
          'einige Streckenrichtungen bleiben unlesbar',
          'algunos sentidos de las rutas siguen sin poder leerse'
        ],
        'not-enr': ['ce fichier n’est pas la partie ENR attendue', 'this file is not the expected ENR part',
          'diese Datei ist nicht der erwartete ENR-Teil',
          'este archivo no es la parte ENR esperada'
        ],
        'not-routes': ['ce fichier ne décrit pas de voies', 'this file does not describe airways',
          'diese Datei beschreibt keine Strecken',
          'este archivo no describe rutas'
        ],
        'no-amendment': ['aucune date d’amendement n’est lisible', 'no amendment date can be read', 'kein Änderungsdatum ist lesbar',
          'no se puede leer ninguna fecha de enmienda'
        ],
        'too-many-pages': ['le fichier dépasse le nombre de pages que le lecteur accepte',
          'the file is over the number of pages that the reader accepts',
          'die Datei überschreitet die vom Leser akzeptierte Seitenzahl', 'el archivo supera el número de páginas que acepta el lector'
        ],
        'no-routes': ['aucune voie n’a pu être lue', 'no airway could be read', 'keine Strecke konnte gelesen werden',
          'no se pudo leer ninguna ruta'
        ],
        'no-points': ['aucun point n’a pu être lu', 'no point could be read', 'kein Punkt konnte gelesen werden',
          'no se pudo leer ningún punto'
        ],
        'too-many-objects': ['le fichier contient plus d’objets que le lecteur n’en accepte',
          'the file holds more objects than the reader accepts',
          'die Datei enthält mehr Objekte, als der Leser akzeptiert', 'el archivo contiene más objetos de los que acepta el lector'
        ],
        'bad-values': ['des valeurs lues sont incohérentes', 'some values read are inconsistent',
          'einige gelesene Werte sind widersprüchlich',
          'algunos valores leídos son incoherentes'
        ]
      },
      // la suite se choisit PAR CODE (model_countries.REFUSAL_NEXT) : `reader` — aucun geste aujourd'hui ; `other` — le fichier n'est pas le bon ; `publisher` — le fichier peut être le bon, le lecteur ne sait pas encore le lire
      next: {
        reader: ['Gardez ce fichier : à redéposer après une mise à jour de la suite.',
          'Keep this file: to be deposited again after an update of the suite.',
          'Behalten Sie diese Datei: nach einer Aktualisierung der Suite erneut ablegen.',
          'Conserve este archivo: para depositarlo de nuevo tras una actualización de la suite.'
        ],
        other: ['Choisissez un autre fichier.', 'Choose another file.', 'Wählen Sie eine andere Datei.', 'Elija otro archivo.'],
        publisher: ['Si c’est bien le fichier de l’éditeur, gardez-le : à redéposer après une mise à jour de la suite.',
          'If this is the publisher’s file, keep it: to be deposited again after an update of the suite.',
          'Wenn es die Datei des Herausgebers ist, behalten Sie sie: nach einer Aktualisierung der Suite erneut ablegen.',
          'Si es el archivo del editor, consérvelo: para depositarlo de nuevo tras una actualización de la suite.'
        ]
      }
    },
    choose: ['Choisir le fichier…', 'Choose the file…', 'Datei wählen…', 'Elegir el archivo…'],
    // le fichier vu dans Téléchargements est le geste principal ; ce lien-ci ouvre le sélecteur pour un autre (SOG-0244)
    chooseOther: ['Choisir un autre fichier…', 'Choose another file…', 'Andere Datei wählen…', 'Elegir otro archivo…'],
    // l'eAIP du Portugal est une source à usage personnel : reçu, mais rien ne le lit tant que la coche n'est pas cochée
    tick: [
      'Fichier reçu, mais la coche « Je certifie utiliser les données pour mon usage personnel » n’est pas cochée : cochez-la, puis « Mettre à jour ».',
      'File received, but the “I certify that I use the data for my personal use” box is not ticked: tick it, then “Update”.',
      'Datei erhalten, aber „Ich bestätige, die Daten für meinen persönlichen Gebrauch zu nutzen“ ist nicht angekreuzt: ankreuzen, dann „Aktualisieren“.',
      'Archivo recibido, pero la casilla «Certifico que uso los datos para mi uso personal» no está marcada: márquela y luego «Actualizar».'
    ],
    cancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar'],
    // la FAA refuse le téléchargement automatique (HTTP 403) : le repli par fichiers choisis à la main (SOG-0180 ; les trois jeux du NASR, que le lanceur reconnaît)
    nasr: [
      'La FAA refuse le téléchargement automatique : prenez l’abonnement du cycle ({f}) sur {l}, puis « Choisir le fichier… ».',
      'The FAA refuses the automatic download: take the subscription of the cycle ({f}) from {l}, then “Choose the file…”.',
      'Die FAA verweigert das automatische Herunterladen: holen Sie das Abonnement des Zyklus ({f}) von {l}, dann „Datei wählen…“.',
      'La FAA rechaza la descarga automática: tome la suscripción del ciclo ({f}) de {l}, luego «Elegir el archivo…».'
    ],
    nasrWait: ['NASR de la FAA : reçu {h}, il manque {m}.', 'FAA NASR: received {h}, {m} still missing.',
      'NASR der FAA: erhalten {h}, es fehlt {m}.', 'NASR de la FAA: recibido {h}, falta {m}.'
    ],
    // un classeur EUROCONTROL (RAD, points FRA) reconnu à son contenu : pas de zone, l'import de la ligne Route suit (SOG-0237)
    doneRoute: ['{name} reconnu : {s}. L’import suit.', '{name} recognised: {s}. The import follows.',
      '{name} erkannt: {s}. Der Import folgt.', '{name} reconocido: {s}. La importación sigue.'
    ],
    nasrPage: ['la page des abonnements NASR', 'the NASR subscription page', 'der NASR-Abonnementseite',
      'la página de suscripciones del NASR'
    ],
    running: ['{name} : {p} %', '{name}: {p} %', '{name}: {p} %', '{name}: {p} %'],
    done: ['{name} reconnu : {s}, {z}. La prise suit.', '{name} recognised: {s}, {z}. The pickup follows.',
      '{name} erkannt: {s}, {z}. Die Übernahme folgt.', '{name} reconocido: {s}, {z}. La toma sigue.'
    ],
    same: ['{name} est déjà là : rien n’est réécrit ({s}, {z}).', '{name} is already there: nothing is rewritten ({s}, {z}).',
      '{name} ist schon da: nichts wird neu geschrieben ({s}, {z}).', '{name} ya está: no se reescribe nada ({s}, {z}).'
    ],
    aborted: ['Envoi annulé.', 'Upload cancelled.', 'Senden abgebrochen.', 'Envío cancelado.'],
    // « ne répond pas » ne se dit que de l'injoignable, et c'est le cadre qui le dit (ctx.launcher.state, SOG-0929) : sans sa phrase, celle-ci reste neutre
    offline: ['L’envoi n’a pas abouti.', 'The upload did not complete.', 'Das Senden ist nicht gelungen.', 'El envío no se completó.'],
    unknownRoute: ['Ce lanceur ne connaît pas encore l’envoi : relancez-le avec la dernière version.',
      'This launcher does not know uploads yet: restart it with the latest version.',
      'Dieser Launcher kennt das Senden noch nicht: Starten Sie ihn mit der neuesten Version neu.',
      'Este lanzador aún no conoce el envío: reinícielo con la última versión.'
    ],
    failed: ['L’envoi a échoué.', 'The upload failed.', 'Das Senden ist fehlgeschlagen.', 'El envío falló.'],
    // SOG-0861 (décision de l'ergonome, 9 déc.) : le lanceur dit que ce pays ne prend PAS un PDF (`form-not-taken`) mais seulement le paquet de l'eAIP ; la phrase est celle de la fiche du pays, qui nomme déjà le pays (aucun article à accorder)
    packageOnly: ['Ce pays ne se prend pas par un PDF : déposez le paquet complet de l’eAIP (le zip du site de l’éditeur).',
      'This country is not taken from a PDF: drop the complete eAIP package (the zip from the publisher’s site).',
      'Dieses Land wird nicht über ein PDF übernommen: Legen Sie das vollständige eAIP-Paket ab (das Zip von der Seite des Herausgebers).',
      'Este país no se toma de un PDF: deposite el paquete completo del eAIP (el zip del sitio del editor).'
    ],
    // ALPHA 7 : un fichier que le lanceur n'a pas su lire ; la page ne dessine JAMAIS le texte du lanceur (il peut porter un chemin du poste, un texte d'exception ou un mot lu dans le fichier) : ces mots-là, fermés, et le texte est dans la fenêtre du lanceur
    unreadable: ['Fichier non reconnu : ce n’est pas un format que cette version sait lire.',
      'File not recognised: this is not a format that this version can read.',
      'Datei nicht erkannt: Dieses Format kann diese Version nicht lesen.',
      'Archivo no reconocido: no es un formato que esta versión sepa leer.'
    ],
    // le lanceur ne dit aucune source prise par l'envoi (`expected` absent) : la phrase n'en nomme aucune
    whyNone: {
      unrecognised: ['Ce fichier ne ressemble à aucune source prise ici.', 'This file looks like no source taken here.',
        'Diese Datei gleicht keiner hier übernommenen Quelle.', 'Este archivo no se parece a ninguna fuente tomada aquí.'
      ]
    },
    why: {
      'too-large': ['Fichier trop gros : 1,5 Go au plus.', 'File too large: 1.5 GB at most.', 'Datei zu groß: höchstens 1,5 GB.',
        'Archivo demasiado grande: 1,5 GB como máximo.'
      ],
      empty: ['Fichier vide.', 'Empty file.', 'Leere Datei.', 'Archivo vacío.'],
      type: ['Ni zip, ni xml, ni pdf, ni xlsx : ce n’est pas un fichier de source.',
        'Not a zip, xml, pdf or xlsx: this is not a source file.', 'Weder Zip, XML, PDF noch XLSX: das ist keine Quelldatei.',
        'Ni zip, ni xml, ni pdf, ni xlsx: no es un archivo de fuente.'
      ],
      unrecognised: ['Ce fichier ne ressemble à aucune source prise ici. Sources prises par l’envoi : {s}.',
        'This file looks like no source taken here. Sources the upload takes: {s}.',
        'Diese Datei gleicht keiner hier übernommenen Quelle. Quellen, die das Senden übernimmt: {s}.',
        'Este archivo no se parece a ninguna fuente tomada aquí. Fuentes que toma el envío: {s}.'
      ],
      busy: ['Le lanceur a un autre travail en cours : le fichier partira dès qu’il aura fini.',
        'The launcher is busy with another job: the file will be sent as soon as it is over.',
        'Der Launcher hat einen anderen Auftrag: die Datei wird gesendet, sobald er fertig ist.',
        'El lanzador está ocupado con otro trabajo: el archivo se enviará en cuanto termine.'
      ],
      'merge-pending': ['Une fusion est en attente dans data/ : terminez-la d’abord.', 'A merge is pending in data/: finish it first.',
        'In data/ steht eine Zusammenführung an: schließen Sie sie zuerst ab.', 'Hay una fusión pendiente en data/: termínela primero.'
      ],
      disk: ['Le disque du poste est plein ou illisible.', 'The workstation’s disk is full or unreadable.',
        'Die Festplatte des Rechners ist voll oder nicht lesbar.', 'El disco del equipo está lleno o ilegible.'
      ],
      refused: ['Le lanceur refuse l’envoi depuis un appareil du réseau local.',
        'The launcher refuses uploads from a local-network device.',
        'Der Launcher lehnt das Senden von einem Gerät im lokalen Netz ab.',
        'El lanzador rechaza el envío desde un dispositivo de la red local.'
      ]
    }
  },
  // le pas-à-pas d'une source qu'on dépose soi-même (SOG-0189, AeroCatalogue.stepsOf), sur la ligne de la zone qui l'attend
  steps: {
    page: ['Ouvrez {l}', 'Open {l}', 'Öffnen Sie {l}', 'Abra {l}'],
    pageName: ['la page de la source', 'the source page', 'die Seite der Quelle', 'la página de la fuente'],
    home: ['(si ce lien ne répond plus : {l})', '(if this link no longer answers: {l})', '(wenn dieser Link nicht mehr antwortet: {l})',
      '(si este enlace ya no responde: {l})'
    ],
    homeName: ['la page d’accueil du site', 'the site’s home page', 'die Startseite der Webseite', 'la página de inicio del sitio'],
    file: ['Téléchargez {f}', 'Download {f}', 'Laden Sie {f} herunter', 'Descargue {f}'],
    then: ['Puis touchez le bouton « Prendre le fichier téléchargé ».', 'Then touch the “Take the downloaded file” button.',
      'Tippen Sie dann auf „Heruntergeladene Datei übernehmen“.', 'Luego toque el botón «Tomar el archivo descargado».'
    ],
    // une source choisie à la main d'emblée (Portugal) : rien n'est vu dans Téléchargements, le geste est « Choisir le fichier… »
    thenChoose: ['Puis touchez « Choisir le fichier… » et choisissez ce fichier.', 'Then touch “Choose the file…” and pick that file.',
      'Tippen Sie dann auf „Datei wählen…“ und wählen Sie diese Datei.', 'Luego toque «Elegir el archivo…» y elija ese archivo.'
    ]
  },
  // le détail replié d'une ligne
  link: ['Lien', 'Link', 'Link', 'Enlace'],
  open: ['Ouvrir', 'Open', 'Öffnen', 'Abrir'],
  openTitle: ['Ouvrir {s} dans un nouvel onglet', 'Open {s} in a new tab', '{s} in einem neuen Tab öffnen',
    'Abrir {s} en una pestaña nueva'
  ],
  licence: ['Licence', 'Licence', 'Lizenz', 'Licencia'],
  licenceLine: ['Licence : {l}', 'Licence: {l}', 'Lizenz: {l}', 'Licencia: {l}'],
  status: ['Statut', 'Status', 'Status', 'Estado'],
  statuses: {
    used: ['Utilisée', 'Used', 'Genutzt', 'Utilizada'],
    candidate: ['Candidate', 'Candidate', 'In Erwägung', 'Candidata'],
    abandoned: ['Abandonnée', 'Set aside', 'Zurückgestellt', 'Descartada']
  },
  fed: ['Zones nourries', 'Zones fed', 'Versorgte Zonen', 'Zonas alimentadas'],
  fedAll: ['toutes celles des pays définis', 'all those of the defined countries', 'alle der festgelegten Länder',
    'todas las de los países definidos'
  ],
  fedNone: ['aucune parmi les pays définis', 'none of the defined countries', 'keines der festgelegten Länder',
    'ninguna de los países definidos'
  ],
  published: ['Publication', 'Publication', 'Veröffentlichung', 'Publicación'],
  zoneLine: ['{z} : {d}', '{z}: {d}', '{z}: {d}', '{z}: {d}'],
  zoneCycle: ['cycle {c}', 'cycle {c}', 'Zyklus {c}', 'ciclo {c}'],
  zoneAt: ['publié le {d}', 'published on {d}', 'veröffentlicht am {d}', 'publicado el {d}'],
  zoneBy: ['par {b}', 'by {b}', 'von {b}', 'por {b}'],
  zoneParser: ['parseur {p}', 'parser {p}', 'Parser {p}', 'analizador {p}'],
  zoneWhole: ['format ancien', 'old format', 'altes Format', 'formato antiguo'],
  zoneMissing: ['non publiée', 'not published', 'nicht veröffentlicht', 'no publicada'],
  procByStatus: ['Terrains par statut', 'Aerodromes by status', 'Flugplätze nach Status', 'Aeródromos por estado'],
  // construire la base (lot D5) : le panneau, la marche, la fin
  buildTitle: ['Mettre à jour la base', 'Update the base', 'Basis aktualisieren',
    'Actualizar la base'
  ], // « Mettre à jour » est l'action principale du panneau (SOG-0071 temps 3), le titre le dit (SOG-0168)
  buildZones: ['Zones concernées', 'Zones affected', 'Betroffene Zonen', 'Zonas afectadas'],
  personalTitle: ['Sources sous licence personnelle', 'Personal-licence sources', 'Quellen mit persönlicher Lizenz',
    'Fuentes con licencia personal'
  ],
  // SOG-0162 : UNE coche à la place d'une case par source ; cochée, toutes les sources à usage personnel des zones cochées sont lues
  certify: ['Je certifie utiliser les données pour mon usage personnel', 'I certify that I use the data for my personal use',
    'Ich bestätige, die Daten für meinen persönlichen Gebrauch zu nutzen',
    'Certifico que uso los datos para mi uso personal'
  ],
  // SOG-0883 (l'ergonome, 9 déc. 2026) : une source ajoutée APRÈS la certification est redemandée, seule, avec son nom ; on n'accorde pas sur un nom de source
  certifyMore: ['Je certifie aussi utiliser {noms} pour mon usage personnel', 'I also certify that I use {noms} for my personal use',
    'Ich bestätige außerdem, {noms} für meinen persönlichen Gebrauch zu nutzen', 'Certifico también que uso {noms} para mi uso personal'
  ],
  personalAddedOne: [
    'Source ajoutée depuis votre certification. Elle n’est pas lue tant que vous n’avez pas coché.',
    'Source added since your certification. It is not read until you tick the box.',
    'Seit Ihrer Bestätigung hinzugefügte Quelle. Sie wird erst gelesen, wenn Sie das Häkchen setzen.',
    'Fuente añadida desde su certificación. No se lee mientras no marque la casilla.'
  ],
  personalAddedMany: [
    'Sources ajoutées depuis votre certification. Elles ne sont pas lues tant que vous n’avez pas coché.',
    'Sources added since your certification. They are not read until you tick the box.',
    'Seit Ihrer Bestätigung hinzugefügte Quellen. Sie werden erst gelesen, wenn Sie das Häkchen setzen.',
    'Fuentes añadidas desde su certificación. No se leen mientras no marque la casilla.'
  ],
  // la ligne discrète sous la liste : ce qui est DÉJÀ certifié (jamais redemandé), seulement quand la case ne demande que les nouvelles
  personalDone: ['Déjà certifiées : {noms}.', 'Already certified: {noms}.', 'Bereits bestätigt: {noms}.', 'Ya certificadas: {noms}.'],
  // décocher retire TOUTE la certification : le geste dit ce qui s'arrête, avec les mots de la case (certifyHint)
  certifyOff: [
    'Décochée : les sources de la liste ne sont plus lues par la construction ; toutes sont à certifier de nouveau.',
    'Unticked: the sources of the list are no longer read by the build; all of them have to be certified again.',
    'Ohne Häkchen: die Quellen der Liste werden nicht mehr vom Aufbau gelesen; alle müssen erneut bestätigt werden.',
    'Sin marca: las fuentes de la lista ya no se leen en la construcción; hay que certificarlas todas de nuevo.'
  ],
  certifyHint: [
    'Cochée, les sources ci-dessous sont lues par la construction, et une zone construite avec l’une d’elles est publiée dans VOTRE dépôt de données ; ce qui est propriétaire (X-Plane, EUROCONTROL) reste lu sur ce poste seulement : jamais publié, jamais exporté, coche ou non.',
    'Ticked, the sources below are read by the build, and a zone built with one of them is published in YOUR data repository; what is proprietary (X-Plane, EUROCONTROL) is read on this workstation only: never published, never exported, ticked or not.',
    'Angekreuzt, werden die Quellen unten vom Aufbau gelesen, und eine damit aufgebaute Zone wird in IHREM Datenrepository veröffentlicht; was proprietär ist (X-Plane, EUROCONTROL), wird nur auf diesem Rechner gelesen: nie veröffentlicht, nie exportiert, mit oder ohne Häkchen.',
    'Marcada, la construcción lee las fuentes de abajo, y una zona construida con una de ellas se publica en SU repositorio de datos; lo que es propietario (X-Plane, EUROCONTROL) se lee solo en este puesto: nunca publicado ni exportado, con o sin marca.'
  ],
  // sans lanceur à jour sur ce poste (ou sur un appareil appairé) : la coche ne vaut que pour la mise à jour ; « Lire depuis Little Navmap » lit la certification du lanceur (SOG-0238)
  tickOnStation: [
    'Ici la coche ne sert qu’à la mise à jour : pour lire les procédures depuis Little Navmap, la certification se fait sur le poste qui porte le lanceur.',
    'Here the box only serves the update: for reading the procedures from Little Navmap, the certification is made on the workstation that carries the launcher.',
    'Hier dient das Häkchen nur der Aktualisierung: für das Lesen der Verfahren aus Little Navmap erfolgt die Bestätigung auf dem Rechner mit dem Starter.',
    'Aquí la casilla solo sirve para la actualización: para leer los procedimientos desde Little Navmap, la certificación se hace en el puesto que lleva el lanzador.'
  ],
  // le lanceur n'a pas pu enregistrer la coche : elle revient comme elle était (SOG-0238)
  tickRefused: ['Le lanceur n’a pas enregistré la coche : elle reste comme avant.',
    'The launcher did not record the tick: it stays as it was.',
    'Der Starter hat das Häkchen nicht gespeichert: es bleibt wie zuvor.', 'El lanzador no registró la casilla: queda como estaba.'
  ],
  // SOG-0914 : la ligne « Zones VATSIM » du panneau de la base (la lecture des limites FIR / UIR du VATSpy Data Project, faite par « Construire ») et la mention de sa source (CC BY-SA 4.0)
  vatsim: {
    read: ['Zones VATSIM : lues le {d} (version {c}).', 'VATSIM zones: read on {d} (version {c}).',
      'VATSIM-Zonen: am {d} gelesen (Version {c}).',
      'Zonas VATSIM: leídas el {d} (versión {c}).'
    ],
    none: ['Zones VATSIM : pas encore lues ; « Construire » les lit.', 'VATSIM zones: not read yet; “Build” reads them.',
      'VATSIM-Zonen: noch nicht gelesen; „Aufbauen“ liest sie.', 'Zonas VATSIM: aún sin leer; «Construir» las lee.'
    ],
    running: ['Zones VATSIM : lecture en cours…', 'VATSIM zones: reading…', 'VATSIM-Zonen: wird gelesen…', 'Zonas VATSIM: leyendo…'],
    fail: ['Zones VATSIM : pas lues ({m}). Les contrôleurs VATSIM s’affichent sans leur zone.',
      'VATSIM zones: not read ({m}). VATSIM controllers are shown without their zone.',
      'VATSIM-Zonen: nicht gelesen ({m}). VATSIM-Lotsen werden ohne ihre Zone angezeigt.',
      'Zonas VATSIM: sin leer ({m}). Los controladores de VATSIM se muestran sin su zona.'
    ],
    keptFail: ['Zones VATSIM : lues le {d} (version {c}) · relecture échouée le {f} ({m}).',
      'VATSIM zones: read on {d} (version {c}) · re-read failed on {f} ({m}).',
      'VATSIM-Zonen: am {d} gelesen (Version {c}) · erneutes Lesen am {f} fehlgeschlagen ({m}).',
      'Zonas VATSIM: leídas el {d} (versión {c}) · relectura fallida el {f} ({m}).'
    ],
    why: {
      rate: ['la source limite les lectures, réessayez plus tard', 'the source limits the reads, try again later',
        'die Quelle begrenzt die Abrufe, später erneut versuchen',
        'la fuente limita las lecturas, inténtelo más tarde'
      ],
      refused: ['la réponse de la source n’a pas la forme attendue', 'the answer of the source is not in the expected form',
        'die Antwort der Quelle hat nicht die erwartete Form', 'la respuesta de la fuente no tiene la forma esperada'
      ],
      net: ['la source ne répond pas', 'the source does not answer', 'die Quelle antwortet nicht', 'la fuente no responde'],
      busy: ['le poste est occupé, « Construire » les relira', 'the workstation is busy, “Build” will read them again',
        'der Arbeitsplatz ist belegt, „Aufbauen“ liest sie erneut', 'el puesto está ocupado, «Construir» las leerá de nuevo'
      ],
      write: ['écriture impossible sur ce poste', 'cannot write on this workstation', 'Schreiben auf diesem Arbeitsplatz nicht möglich',
        'no se puede escribir en este puesto'
      ]
    },
    source: ['Source :', 'Source:', 'Quelle:', 'Fuente:'],
    licence: ['licence', 'licence', 'Lizenz', 'licencia']
  },
  licencesLink: ['Sources et licences', 'Sources and licences', 'Quellen und Lizenzen', 'Fuentes y licencias'],
  personalName: {
    airnav: ['AirNav Ireland (AIP Irlande)', 'AirNav Ireland (Ireland AIP)', 'AirNav Ireland (AIP Irland)',
      'AirNav Ireland (AIP Irlanda)'
    ],
    avians: ['Avians (AIP Islande)', 'Avians (Iceland AIP)', 'Avians (AIP Island)', 'Avians (AIP Islandia)'],
    enaire: ['ENAIRE (AIP Espagne)', 'ENAIRE (Spain AIP)', 'ENAIRE (AIP Spanien)', 'ENAIRE (AIP España)'],
    lfv: ['LFV (AIP Suède)', 'LFV (Sweden AIP)', 'LFV (AIP Schweden)', 'LFV (AIP Suecia)'],
    navpt: ['NAV Portugal (AIP Portugal)', 'NAV Portugal (Portugal AIP)', 'NAV Portugal (AIP Portugal)', 'NAV Portugal (AIP Portugal)'],
    nats: ['NATS (AIP Royaume-Uni)', 'NATS (UK AIP)', 'NATS (AIP Vereinigtes Königreich)', 'NATS (AIP Reino Unido)'],
    xplane: ['X-Plane (données du simulateur)', 'X-Plane (simulator data)', 'X-Plane (Simulatordaten)', 'X-Plane (datos del simulador)']
  },
  // l'état par zone que dit le lanceur (base/status) et ses raisons, par code (frame/aerodb/INTEGRATION.md « The state per zone ») : les paramètres entre accolades
  zst: {
    'up-to-date': ['À jour', 'Up to date', 'Aktuell', 'Al día'],
    stale: ['À reconstruire', 'To rebuild', 'Neu zu bauen', 'Por reconstruir'],
    // SOG-0370 : la raison réelle d'un pays « périmé » est un fichier qui attend dans Téléchargements (non constructible) : l'étape qui BLOQUE se dit, pas « à reconstruire »
    waiting: ['Un fichier à prendre', 'A file to take', 'Eine Datei zu übernehmen', 'Un archivo por tomar'],
    // SOG-0823 : il ne manque que des documents à lire avec l'EAD : l'ÉTAT, la pastille et la ligne de la liste nomment ce qui manque
    eadDocs: ['Des documents à lire avec l’EAD', 'Documents to read with the EAD', 'Dokumente mit dem EAD zu lesen',
      'Documentos por leer con el EAD'
    ],
    eadDocsShort: ['des documents à lire avec l’EAD', 'documents to read with the EAD', 'Dokumente mit dem EAD zu lesen',
      'documentos por leer con el EAD'
    ],
    staleShort: ['à reconstruire', 'to rebuild', 'neu zu bauen', 'por reconstruir'],
    neverShort: ['jamais construit', 'never built', 'nie erstellt', 'nunca construido'],
    staleShort: ['à reconstruire', 'to rebuild', 'neu zu bauen', 'por reconstruir'],
    neverShort: ['jamais construit', 'never built', 'nie erstellt', 'nunca construido'],
    staleShort: ['à reconstruire', 'to rebuild', 'neu zu bauen', 'por reconstruir'],
    neverShort: ['jamais construit', 'never built', 'nie erstellt', 'nunca construido'],
    fetchFailed: ['La prise a échoué', 'The taking failed', 'Die Übernahme ist fehlgeschlagen', 'La toma falló'],
    editionUnknown: ['Édition non connue', 'Edition not known', 'Ausgabe unbekannt', 'Edición desconocida'],
    editionUnknownShort: ['édition non connue', 'edition not known', 'Ausgabe unbekannt', 'edición desconocida'],
    files: ['Des fichiers à prendre', 'Files to take', 'Dateien zu übernehmen', 'Archivos por tomar'],
    filesShort: ['fichiers à prendre', 'files to take', 'Dateien zu übernehmen', 'archivos por tomar'],
    waitingShort: ['un fichier à prendre', 'a file to take', 'Datei zu übernehmen', 'archivo por tomar'],
    'never-built': ['Jamais construite', 'Never built', 'Noch nie erstellt', 'Nunca construida'],
    failed: ['En échec', 'Failed', 'Fehlgeschlagen', 'Fallida'],
    building: ['En cours', 'Running', 'Läuft', 'En curso']
  },
  // ce que compte le nombre de « Zones de la couverture (n) » (SOG-0228) : les zones que la base couvre sur ce poste, sur celles que la suite connaît
  // SOG-0754 : le calque « Lecteurs » de la carte (l'avancement des lecteurs officiels, d'après frame/aerodb/reader_progress.json) ; le français est celui de l'ergonome (maquette v4 et règles du 2 déc. 2026), l'anglais, l'allemand et l'espagnol sont à relire
  // SOG-0754, lot 2 (la règle (A) de l'ergonome, 2 déc. 2026) : l'état de CE poste, type par type, dans le calque « Données » (base/scope : `kinds`) ; les en, de et es suivent les mots de la légende de « Données » (TX.mapLegendBase)
  sc: {
    loading: ['Données : lecture de la complétion de ce poste…', 'Data: reading how complete this workstation is…',
      'Daten: Die Vollständigkeit dieses Rechners wird gelesen…', 'Datos: leyendo lo completo que está este equipo…'
    ],
    // SOG-0929 d : la lecture ne part pas pendant une opération (règle (A) n° 1) ; la ligne le dit, avec l'opération quand l'écran sait la nommer, au lieu de « lecture… » qui ne finit pas
    deferred: ['Données : la complétion de ce poste sera lue à la fin de l’opération en cours.',
      'Data: how complete this workstation is will be read when the running operation ends.',
      'Daten: Die Vollständigkeit dieses Rechners wird gelesen, sobald der laufende Vorgang endet.',
      'Datos: lo completo que está este equipo se leerá al terminar la operación en curso.'
    ],
    deferredNamed: ['Données : la complétion de ce poste sera lue à la fin de l’opération en cours : {op}.',
      'Data: how complete this workstation is will be read when the running operation ends: {op}.',
      'Daten: Die Vollständigkeit dieses Rechners wird gelesen, sobald der laufende Vorgang endet: {op}.',
      'Datos: lo completo que está este equipo se leerá al terminar la operación en curso: {op}.'
    ],
    title: ['Données : {pc} % des types mesurés sont sur ce poste.', 'Data: {pc}% of the measured types are on this workstation.',
      'Daten: {pc} % der gemessenen Typen sind auf diesem Rechner.', 'Datos: el {pc} % de los tipos medidos está en este equipo.'
    ],
    failed: ['Données : la complétion de ce poste n’a pas pu être lue.', 'Data: how complete this workstation is could not be read.',
      'Daten: Die Vollständigkeit dieses Rechners konnte nicht gelesen werden.',
      'Datos: no se pudo leer lo completo que está este equipo.'
    ],
    count: ['Compté sur {n} type(s) mesuré(s), toutes sources confondues ; non mesurés : {s}.',
      'Counted on {n} measured type(s), all sources combined; not measured: {s}.',
      'Gemessene Typen gezählt: {n}, alle Quellen zusammen; nicht gemessen: {s}.',
      'Contado sobre {n} tipo(s) medido(s), todas las fuentes juntas; no medidos: {s}.'
    ],
    legend: {
      dn: ['à jour, du moins au plus complet', 'up to date, from least to most complete', 'aktuell, von wenig bis ganz vollständig',
        'al día, de menos a más completo'
      ],
      mix: ['en partie à refaire', 'partly to redo', 'teilweise neu zu machen', 'en parte por rehacer'],
      more: ['Plus ce poste a de types parmi les {n} mesurés, plus le vert est foncé : {s}.',
        'The darker the green, the more types are present on this workstation, out of the {n} measured: {s}.',
        'Je dunkler das Grün, desto mehr Typen sind auf diesem Rechner vorhanden, von den {n} gemessenen: {s}.',
        'Cuanto más oscuro es el verde, más tipos están presentes en este equipo, de los {n} medidos: {s}.'
      ]
    },
    col: ['Ce poste', 'This workstation', 'Dieser Rechner', 'Este equipo'],
    word: {
      current: ['à jour', 'up to date', 'aktuell', 'al día'],
      old: ['à refaire', 'to redo', 'neu zu erstellen', 'por rehacer'],
      partial: ['partiel', 'partial', 'teilweise', 'parcial'],
      idle: ['à faire', 'to do', 'zu tun', 'por hacer'],
      fallback: ['repli', 'fallback', 'Ersatz', 'reserva'],
      fallbackSrc: ['repli · {s}', 'fallback · {s}', 'Ersatz · {s}', 'reserva · {s}'],
      unmeasured: ['non mesuré', 'not measured', 'nicht gemessen', 'no medido']
    },
    source: {
      xplane: ['réseau X-Plane', 'X-Plane network', 'X-Plane-Netz', 'red de X-Plane'],
      'xplane-frozen': ['ancien jeu X-Plane', 'old X-Plane set', 'alter X-Plane-Satz', 'antiguo juego de X-Plane'],
      xplaneSpaces: ['X-Plane', 'X-Plane', 'X-Plane', 'X-Plane'],
      openaip: ['openAIP', 'openAIP', 'openAIP', 'openAIP']
    },
    head: ['Ce poste : {p} type(s) présent(s) sur {k} mesurés', 'This workstation: {p} type(s) present out of {k} measured',
      'Dieser Rechner: {p} von {k} gemessenen Typ(en) vorhanden', 'Este equipo: {p} de {k} tipo(s) medido(s) presentes'
    ],
    headOld: [', dont {r} à refaire.', ', {r} to redo.', ', davon {r} neu zu erstellen.', ', de ellos {r} por rehacer.'],
    headEnd: ['.', '.', '.', '.']
  },
  rd: {
    // SOG-0780 (l'ergonome, 2 déc.) : la lecture du relevé échoue : la cause, puis la conséquence ; le nom du bouton est pris de TX.rd.layer.data ({d}), jamais écrit en dur
    failed: ['L’avancement des lecteurs n’a pas pu être lu : la carte reste sur « {d} ».',
      'The readers’ progress could not be read: the map stays on “{d}”.',
      'Der Stand der Leser konnte nicht gelesen werden: Die Karte bleibt auf „{d}“.',
      'No se pudo leer el avance de los lectores: el mapa sigue en «{d}».'
    ],
    layerLabel: ['Calque de la carte', 'Map layer', 'Kartenebene', 'Capa del mapa'],
    layer: {
      data: ['Données', 'Data', 'Daten', 'Datos'],
      readers: ['Lecteurs', 'Readers', 'Leser', 'Lectores']
    },
    sub: ['Ce qui est à jour sur ce poste, et ce que la suite sait lire.',
      'What is up to date on this workstation, and what the suite can read.',
      'Was auf diesem Rechner aktuell ist und was die Suite lesen kann.',
      'Lo que está al día en este equipo y lo que la suite sabe leer.'
    ],
    title: ['Lecteurs : {pc} % des types connus ont un lecteur officiel fini.',
      'Readers: {pc}% of the known types have a finished official reader.',
      'Leser: {pc} % der bekannten Typen haben einen fertigen amtlichen Leser.',
      'Lectores: el {pc} % de los tipos conocidos tiene un lector oficial terminado.'
    ],
    titleNone: ['Lecteurs : aucun type compté dans cette famille.', 'Readers: no type counted in this family.',
      'Leser: kein Typ in dieser Familie gezählt.',
      'Lectores: ningún tipo contado en esta familia.'
    ],
    family: {
      all: ['Toutes', 'All', 'Alle', 'Todas'],
      proc: ['Procédures', 'Procedures', 'Verfahren', 'Procedimientos'],
      route: ['Route', 'Route', 'Strecke', 'Ruta'],
      space: ['Espaces', 'Airspaces', 'Lufträume', 'Espacios'],
      ground: ['Sol et VFR', 'Ground and VFR', 'Boden und VFR', 'Suelo y VFR']
    },
    familyLabel: ['Famille de lecteurs', 'Family of readers', 'Leserfamilie', 'Familia de lectores'],
    type: {
      sid: ['SID', 'SID', 'SID', 'SID'],
      star: ['STAR', 'STAR', 'STAR', 'STAR'],
      app: ['APP', 'APP', 'APP', 'APP'],
      route: ['Voies et points', 'Airways and points', 'Strecken und Punkte', 'Aerovías y puntos'],
      airspace: ['Espaces', 'Airspaces', 'Lufträume', 'Espacios'],
      prd: ['Zones P R D', 'P R D areas', 'P-R-D-Gebiete', 'Zonas P R D'],
      ground: ['Sol', 'Ground', 'Boden', 'Suelo'],
      vac: ['VAC', 'VAC', 'VAC', 'VAC'],
      vach: ['VACH', 'VACH', 'VACH', 'VACH']
    },
    legend: {
      1: ['à écrire', 'to write', 'zu schreiben', 'por escribir'],
      2: ['commencé', 'begun', 'begonnen', 'empezado'],
      3: ['plus de la moitié', 'more than half', 'mehr als die Hälfte', 'más de la mitad'],
      4: ['complet', 'complete', 'vollständig', 'completo'],
      0: ['pas de source', 'no source', 'keine Quelle', 'sin fuente']
    },
    count: ['Compté sur {n} type(s).', 'Counted on {n} type(s).', 'Typen gezählt: {n}.', 'Contado sobre {n} tipo(s).'],
    // SOG-0836 : les types que le relevé ne porte pas sont NOMMÉS dans la ligne « hors compte » (jamais « décrit »)
    outsideNamed: ['{s}, obstacles, MORA, villes : hors compte.', '{s}, obstacles, MORA, cities: not counted.',
      '{s}, Hindernisse, MORA, Städte: nicht gezählt.',
      '{s}, obstáculos, MORA, ciudades: fuera del cómputo.'
    ],
    outside: ['Obstacles, MORA, villes : hors compte.', 'Obstacles, MORA, cities: not counted.',
      'Hindernisse, MORA, Städte: nicht gezählt.',
      'Obstáculos, MORA, ciudades: fuera del cómputo.'
    ],
    atlas: ['Procédures : la référence ne compte que les cartes retenues dans l’atlas, pas tout ce que publie l’éditeur.',
      'Procedures: the reference counts only the charts kept in the atlas, not everything the publisher issues.',
      'Verfahren: Die Referenz zählt nur die im Atlas geführten Karten, nicht alles, was der Herausgeber veröffentlicht.',
      'Procedimientos: la referencia solo cuenta las cartas retenidas en el atlas, no todo lo que publica el editor.'
    ],
    tip: {
      head: ['{c} · lecteurs officiels : {f} type(s) fini(s) sur {n} ({pc} %)',
        '{c} · official readers: {f} of {n} type(s) finished ({pc}%)',
        '{c} · amtliche Leser, fertige Typen: {f} von {n} ({pc} %)',
        '{c} · lectores oficiales: {f} de {n} tipo(s) terminado(s) ({pc} %)'
      ],
      none: ['{c} · aucune source officielle connue', '{c} · no known official source', '{c} · keine amtliche Quelle bekannt',
        '{c} · ninguna fuente oficial conocida'
      ],
      finished: ['Finis : {s}', 'Finished: {s}', 'Fertig: {s}', 'Terminados: {s}'],
      begun: ['Commencés : {s}', 'Begun: {s}', 'Begonnen: {s}', 'Empezados: {s}'],
      toWrite: ['À écrire : {s}', 'To write: {s}', 'Zu schreiben: {s}', 'Por escribir: {s}']
    },
    sum: {
      title: ['Par type de lecteur', 'By type of reader', 'Nach Lesertyp', 'Por tipo de lector'],
      row: ['{t} : {f} État(s) fini(s) · {c} commencé(s) · {a} à écrire', '{t}: {f} State(s) finished · {c} begun · {a} to write',
        '{t}: Staaten fertig {f} · begonnen {c} · zu schreiben {a}',
        '{t}: {f} Estado(s) terminado(s) · {c} empezado(s) · {a} por escribir'
      ],
      begun: ['Commencés : {s}', 'Begun: {s}', 'Begonnen: {s}', 'Empezados: {s}'],
      toWrite: ['À écrire : {s}', 'To write: {s}', 'Zu schreiben: {s}', 'Por escribir: {s}'],
    },
    // la ligne FRA, hors carte, à la fin de la famille Route, dans la vue ET dans le résumé (l'ergonome, 2 déc. : la décision est définitive, pas de dixième type) ; jamais « classeur »
    fra: {
      line: ['Route libre (FRA), points et limites : un document unique pour l’Europe, un seul lecteur — {s}.',
        'Free route (FRA), points and limits: a single document for Europe, a single reader — {s}.',
        'Freie Streckenführung (FRA), Punkte und Grenzen: ein einziges Dokument für Europa, ein einziger Leser — {s}.',
        'Ruta libre (FRA), puntos y límites: un único documento para Europa, un único lector — {s}.'
      ],
      state: {
        done: ['fini', 'finished', 'fertig', 'terminado'],
        part: ['commencé', 'begun', 'begonnen', 'empezado']
      },
      byState: ['Par État : les points FRA sont comptés dans « {a} », les zones dans « {b} ».',
        'By State: the FRA points are counted in “{a}”, the areas in “{b}”.',
        'Je Staat: Die FRA-Punkte werden unter „{a}“ gezählt, die Gebiete unter „{b}“.',
        'Por Estado: los puntos FRA se cuentan en «{a}», las zonas en «{b}».'
      ]
    },
    sheet: {
      // la phrase de tête de la fiche (sans le nom du pays, déjà dans son titre ; le nom reste dans l'infobulle)
      head: ['Lecteurs officiels : {f} type(s) fini(s) sur {n} ({pc} %)', 'Official readers: {f} of {n} type(s) finished ({pc}%)',
        'Amtliche Leser, fertige Typen: {f} von {n} ({pc} %)', 'Lectores oficiales: {f} de {n} tipo(s) terminado(s) ({pc} %)'
      ],
      none: ['Aucune source officielle connue', 'No known official source', 'Keine amtliche Quelle bekannt',
        'Ninguna fuente oficial conocida'
      ],
      // les couches d'espaces (SOG-0782) : les sortes lues et non lues sont NOMMÉES (leurs codes : FIR, CTA, TMA, CTR… ; P, R, D…)
      read: ['Lues : {s}', 'Read: {s}', 'Gelesen: {s}', 'Leídas: {s}'],
      unread: ['Non lues : {s}', 'Not read: {s}', 'Nicht gelesen: {s}', 'No leídas: {s}'],
      col: ['Lecteur', 'Reader', 'Leser', 'Lector'],
      type: ['Type', 'Type', 'Typ', 'Tipo'],
      state: {
        done: ['● fini', '● finished', '● fertig', '● terminado'],
        part: ['◐ commencé', '◐ begun', '◐ begonnen', '◐ empezado'],
        none: ['○ à écrire', '○ to write', '○ zu schreiben', '○ por escribir']
      },
      gap: ['Écart déclaré : le dépôt de l’édition du {d} est refusé, sens non lu sur des tronçons.',
        'Declared gap: the deposit of the edition of {d} is refused, direction not read on some legs.',
        'Erklärte Lücke: Die Ablage der Ausgabe vom {d} wird abgelehnt, Richtung auf Teilstücken nicht gelesen.',
        'Brecha declarada: el depósito de la edición del {d} se rechaza, sentido no leído en algunos tramos.'
      ],
      equal: [
        'Toutes les parts sont égales : chaque type connu compte pour 1 sur {n}. Un type est fini quand toutes ses sections ou sortes connues sont lues, sans écart déclaré.',
        'All shares are equal: each known type counts for 1 out of {n}. A type is finished when all its known sections or kinds are read, with no declared gap.',
        'Alle Anteile sind gleich: Jeder bekannte Typ zählt 1 von {n}. Ein Typ ist fertig, wenn alle seine bekannten Abschnitte oder Arten gelesen sind, ohne erklärte Lücke.',
        'Todas las partes son iguales: cada tipo conocido cuenta 1 de {n}. Un tipo está terminado cuando se leen todas sus secciones o clases conocidas, sin brecha declarada.'
      ]
    }
  },
  bal: {
    upToDate: [
      ['{n} à jour', '{n} up to date', '{n} aktuell', '{n} al día'],
      ['{n} à jour', '{n} up to date', '{n} aktuell', '{n} al día']
    ],
    rebuild: [
      ['{n} à reconstruire', '{n} to rebuild', '{n} neu zu bauen', '{n} por reconstruir'],
      ['{n} à reconstruire', '{n} to rebuild', '{n} neu zu bauen', '{n} por reconstruir']
    ],
    failed: [
      ['{n} en échec', '{n} failed', '{n} fehlgeschlagen', '{n} fallida'],
      ['{n} en échec', '{n} failed', '{n} fehlgeschlagen', '{n} fallidas']
    ],
    waiting: [
      ['{n} attend un fichier', '{n} waits for a file', '{n} wartet auf eine Datei', '{n} espera un archivo'],
      ['{n} attendent un fichier', '{n} wait for a file', '{n} warten auf eine Datei', '{n} esperan un archivo']
    ],
    // SOG-0745 : les zones dont la source se lit par le geste « Lire avec l'EAD » (la Lituanie) : jamais « attend un fichier » ; le geste est sur la fiche
    ead: [
      ['{n} à lire avec l’EAD', '{n} to read with the EAD', '{n} mit dem EAD zu lesen', '{n} por leer con el EAD'],
      ['{n} à lire avec l’EAD', '{n} to read with the EAD', '{n} mit dem EAD zu lesen', '{n} por leer con el EAD']
    ],
    // SOG-0746 amendé : le genre `pkg` de ZONE_KEYS (les zones dont le paquet complet attend) garde sa phrase du bilan, sans quoi la ligne d'état n'est pas dessinée ; avant le geste, c'est le seul signe qu'un gros téléchargement part avec « Mettre à jour » ; `{n}` est « 1 zone », « 2 zones » : le verbe s'accorde
    pkg: [
      ['{n} a un paquet complet à prendre', '{n} has a complete package to take', '{n} hat ein vollständiges Paket zu holen',
        '{n} tiene un paquete completo por tomar'
      ],
      ['{n} ont un paquet complet à prendre', '{n} have a complete package to take', '{n} haben ein vollständiges Paket zu holen',
        '{n} tienen un paquete completo por tomar'
      ]
    ],
    // les zones dont la source personnelle n'est pas lue faute de la coche « usage personnel » : aucun fichier à donner
    personal: [
      ['{n} attend la coche d’usage personnel', '{n} waits for the personal-use tick',
        '{n} wartet auf das Häkchen für den persönlichen Gebrauch',
        '{n} espera la casilla de uso personal'
      ],
      ['{n} attendent la coche d’usage personnel', '{n} wait for the personal-use tick',
        '{n} warten auf das Häkchen für den persönlichen Gebrauch',
        '{n} esperan la casilla de uso personal'
      ]
    ],
    unknown: [
      ['{n} sans état', '{n} without a state', '{n} ohne Zustand', '{n} sin estado'],
      ['{n} sans état', '{n} without a state', '{n} ohne Zustand', '{n} sin estado']
    ]
  },
  // la phrase d'état en tête du panneau de la base : « Cycle 2611, en vigueur depuis le … Votre base : 3 zones à jour · … » ; chaque nombre est un bouton qui déplie ses zones sur place
  stateCycle: ['Cycle {c}, en vigueur depuis le {d}.', 'Cycle {c}, in force since {d}.', 'Zyklus {c}, gültig seit dem {d}.',
    'Ciclo {c}, vigente desde el {d}.'
  ],
  stateBase: ['Votre base :', 'Your base:', 'Ihre Basis:', 'Su base:'],
  stateEmpty: ['Aucun pays défini.', 'No defined country.', 'Kein festgelegtes Land.',
    'Ningún país definido.'
  ],
  stateUnknown: ['L’état de votre base n’est pas connu : {r}.', 'The state of your base is not known: {r}.',
    'Der Zustand Ihrer Basis ist nicht bekannt: {r}.', 'No se conoce el estado de su base: {r}.'
  ],
  // le chargement de la page : la lecture de l'état de la base tourne (aucun état montré, aucun bouton) ; sa fin dit l'état, son échec ou son silence dit la cause (stateFailed, puis la phrase du cadre : ctx.launcher.state)
  // une opération tient le poste, l'état n'est pas lu : il est DIFFÉRÉ, pas inconnu ; la phrase ne porte pas de parenthèse, le nom de l'opération est sous le bouton (greyBusyHtml)
  stateDeferred: ['L’état de votre base sera lu à la fin de l’opération en cours.',
    'The state of your base will be read when the running operation ends.',
    'Der Zustand Ihrer Basis wird gelesen, sobald der laufende Vorgang endet.',
    'El estado de su base se leerá al terminar la operación en curso.'
  ],
  stateLoading: ['Lecture de l’état de la base…', 'Reading the state of the base…', 'Der Zustand der Basis wird gelesen…',
    'Leyendo el estado de la base…'
  ],
  stateFailed: ['L’état de la base n’a pas pu être lu.', 'The state of the base could not be read.',
    'Der Zustand der Basis konnte nicht gelesen werden.', 'No se pudo leer el estado de la base.'
  ],
  // « base absente » : la phrase et « Construire une base » sont ceux d'AeroDB (baseAbsent) ; ici ce que Données dit après la première construction
  baseBuilt: ['Base construite.', 'Base built.', 'Basis erstellt.', 'Base construida.'],
  // UNE vérité en tête (l'ergonome, 18/12/2026) : une base construite sans le fichier à la main d'une source le dit, au lieu de « Base construite. » sous une ligne « sans points ni voies »
  baseBuiltNoFile: ['Base construite, sans points ni voies : le fichier {s} n’est pas pris.',
    'Base built, without points or airways: the {s} file is not taken.',
    'Basis erstellt, ohne Punkte und Strecken: die {s}-Datei ist nicht übernommen.',
    'Base construida, sin puntos ni aerovías: el archivo {s} no está tomado.'
  ],
  baseBuiltNoFiles: ['Base construite, sans points ni voies : les fichiers {s} ne sont pas pris.',
    'Base built, without points or airways: the {s} files are not taken.',
    'Basis erstellt, ohne Punkte und Strecken: die {s}-Dateien sind nicht übernommen.',
    'Base construida, sin puntos ni aerovías: los archivos {s} no están tomados.'
  ],
  basePlan: ['Préparer un vol', 'Plan a flight', 'Einen Flug vorbereiten', 'Preparar un vuelo'],
  baseBuilding: ['Construction en cours…', 'Building…', 'Aufbau läuft …', 'Construyendo…'],
  // SOG-0929 d : quand l'écran sait nommer l'opération qui tourne, la tête la nomme (un « … » seul ne dit pas ce qui se passe)
  baseBuildingNamed: ['Construction en cours : {op}.', 'Building: {op}.', 'Aufbau läuft: {op}.', 'Construyendo: {op}.'],
  // l'état montré est le dernier connu, gardé sur l'appareil, tant que le lanceur lit l'état des zones (SOG-0511) ; les mots de pubReading et de pgStatus
  stateReading: ['Lecture de l’état des zones…', 'Reading the state of the zones…', 'Der Zustand der Zonen wird gelesen…',
    'Leyendo el estado de las zonas…'
  ],
  // SOG-0776 (d, l'ergonome) : « Toutes les zones sont à jour. » dans tous les cas ; le mot « zone » est celui de la ligne « {n} zones à jour » (TX.unit.zone) ; la phrase n'est jamais tue quand le mois a des lignes à faire (trois sujets, trois lignes)
  allFresh: ['Toutes les zones sont à jour.', 'All zones are up to date.', 'Alle Zonen sind aktuell.', 'Todas las zonas están al día.'],
  // « Mettre à jour » n'a rien à faire seul mais des zones attendent l'utilisateur : dit à la place de « Tout est à jour. » (jamais les deux)
  handAlone: [
    ['Rien à mettre à jour seul : {z} attend votre main.', 'Nothing to update on its own: {z} waits for you.',
      'Nichts zu aktualisieren, was von selbst ginge: {z} wartet auf Sie.', 'Nada que actualizar por sí solo: {z} espera su mano.'
    ],
    ['Rien à mettre à jour seul : {z} attendent votre main.', 'Nothing to update on its own: {z} wait for you.',
      'Nichts zu aktualisieren, was von selbst ginge: {z} warten auf Sie.', 'Nada que actualizar por sí solo: {z} esperan su mano.'
    ]
  ],
  // le toucher de la pastille d'une zone ouvre ses raisons : un mot et un chevron le disent
  whyHint: ['pourquoi ?', 'why?', 'warum?', '¿por qué?'],
  // la ligne d'une zone qui attend la coche d'usage personnel : le lien qui y mène
  toCertify: ['Aller à la coche', 'Go to the tick', 'Zum Häkchen', 'Ir a la casilla'],
  zr: {
    'never-built': ['Jamais construite', 'Never built', 'Noch nie erstellt', 'Nunca construida'],
    failed: ['Dernière construction en échec', 'Last build failed', 'Letzter Build fehlgeschlagen', 'La última construcción falló'],
    'pickup-waiting': ['{set} {cycle} dans Téléchargements, non repris', '{set} {cycle} in Downloads, not taken yet',
      '{set} {cycle} in Downloads, noch nicht übernommen', '{set} {cycle} en Descargas, sin tomar'
    ],
    'source-newer': ['Source {source} du {cycle}, plus récente que les données construites (celles du {built})',
      '{source} source of {cycle}, newer than the built data (those of {built})',
      'Quelle {source} vom {cycle}, neuer als die erstellten Daten (die vom {built})',
      'Fuente {source} del {cycle}, más reciente que los datos construidos (los del {built})'
    ],
    'inputs-changed': ['{count} fichier(s) source modifié(s) depuis la construction', '{count} source file(s) changed since the build',
      '{count} Quelldatei(en) seit dem Build geändert', '{count} archivo(s) fuente modificado(s) desde la construcción'
    ],
    'parser-old': ['Construite avec un ancien analyseur (v{built}, actuel v{current})',
      'Built with an older parser (v{built}, current v{current})', 'Mit einem älteren Parser erstellt (v{built}, aktuell v{current})',
      'Construida con un analizador antiguo (v{built}, actual v{current})'
    ],
    'files-missing': ['{count} fichier(s) manquant(s)', '{count} file(s) missing', '{count} Datei(en) fehlen',
      'faltan {count} archivo(s)'
    ],
    'source-old': ['Source {source} du {cycle}, cycle en vigueur {current} : un fichier plus récent est à déposer',
      '{source} source of {cycle}, cycle in force {current}: a newer file is to be dropped',
      'Quelle {source} vom {cycle}, gültiger Zyklus {current}: neuere Datei ablegen',
      'Fuente {source} del {cycle}, ciclo vigente {current}: falta un archivo más reciente'
    ],
    'index-orphan': ['Fichier du cycle {cycle} déclaré mais absent ({count}) : reconstruire',
      'File of cycle {cycle} declared but absent ({count}): rebuild',
      'Datei des Zyklus {cycle} angegeben, aber nicht vorhanden ({count}): neu erstellen',
      'Archivo del ciclo {cycle} declarado pero ausente ({count}): reconstruir'
    ],
    'source-unbuilt': ['Construite sans points ni voies, le fichier {source} est là : reconstruire',
      'Built without points or airways, the {source} file is there: rebuild',
      'Ohne Punkte und Strecken erstellt, die {source}-Datei ist da: neu erstellen',
      'Construida sin puntos ni aerovías, el archivo {source} está: reconstruir'
    ],
    'source-unread': [
      'Construite sans points ni voies : le fichier {source} est là mais la coche « Je certifie utiliser les données pour mon usage personnel » n’est pas cochée : cochez-la, puis « Mettre à jour »',
      'Built without points or airways: the {source} file is there but the “I certify that I use the data for my personal use” box is not ticked: tick it, then “Update”',
      'Ohne Punkte und Strecken erstellt: die {source}-Datei ist da, aber „Ich bestätige, die Daten für meinen persönlichen Gebrauch zu nutzen“ ist nicht angekreuzt: ankreuzen, dann „Aktualisieren“',
      'Construida sin puntos ni aerovías: el archivo {source} está pero la casilla «Certifico que uso los datos para mi uso personal» no está marcada: márquela y luego «Actualizar»'
    ],
    'source-missing': ['Construite sans points ni voies : le fichier {source} manque',
      'Built without points or airways: the {source} file is missing', 'Ohne Punkte und Strecken erstellt: die {source}-Datei fehlt',
      'Construida sin puntos ni aerovías: falta el archivo {source}'
    ],
    // SOG-0745 : la source d'une zone se lit par le geste « Lire avec l'EAD » : le fichier ne « manque » pas, il reste à lire
    // SOG-0746 : le paquet d'une zone se prend au geste de la fiche : le fichier ne « manque » pas, le paquet reste à prendre
    'source-missing-pkg': ['Construite sans points ni voies : le paquet de {source} reste à prendre',
      'Built without points or airways: the package of {source} is still to be taken',
      'Ohne Punkte und Strecken erstellt: das Paket von {source} ist noch zu holen',
      'Construida sin puntos ni aerovías: el paquete de {source} queda por tomar'
    ],
    // SOG-0773, point 8 (l'ergonome, 02/12) : après la coche, la raison nomme la source qui reste à lire, au lieu de « 1 fichier source modifié » ; le fragment entre dans « pas à jour : {r} », « Pourquoi pas à jour : {r} » et « Terminé, mais … : {r} »
    'inputs-first-read': ['usage personnel coché depuis la construction, reste à lire {source}',
      'personal use ticked since the build, {source} still to be read',
      'persönliche Nutzung seit der Erstellung angekreuzt, {source} noch zu lesen',
      'uso personal marcado desde la construcción, queda por leer {source}'
    ],
    'inputs-changed-first-read': [
      '{count} fichier(s) source modifié(s) et usage personnel coché depuis la construction, reste à lire {source}',
      '{count} source file(s) changed and personal use ticked since the build, {source} still to be read',
      '{count} Quelldatei(en) geändert und persönliche Nutzung angekreuzt seit der Erstellung, {source} noch zu lesen',
      '{count} archivo(s) fuente modificado(s) y uso personal marcado desde la construcción, queda por leer {source}'
    ],
    // une source lue avec l'EAD dont le cycle est dépassé : elle se RELIT avec l'EAD, rien n'est à déposer ; {end} : « à relire avec l’EAD », ou, sans accès EAD configuré, la phrase du régime (TX.ead.regimeNone)
    'source-old-ead': ['Source {source} du {cycle}, cycle en vigueur {current} : {end}',
      '{source} source of {cycle}, cycle in force {current}: {end}',
      'Quelle {source} vom {cycle}, gültiger Zyklus {current}: {end}',
      'Fuente {source} del {cycle}, ciclo vigente {current}: {end}'
    ],
    'source-old-ead-end': ['à relire avec l’EAD', 'read again with the EAD', 'erneut mit dem EAD lesen', 'releer con el EAD'],
    'source-unbuilt-ead': ['Construite sans points ni voies, les documents de {source} sont là : reconstruire',
      'Built without points or airways, the {source} documents are there: rebuild',
      'Ohne Punkte und Strecken erstellt, die Dokumente von {source} sind da: neu erstellen',
      'Construida sin puntos ni aerovías, los documentos de {source} están: reconstruir'
    ],
    'source-missing-ead': ['Construite sans points ni voies : {source} reste à lire avec l’EAD',
      'Built without points or airways: {source} is still to be read with the EAD',
      'Ohne Punkte und Strecken erstellt: {source} ist noch mit dem EAD zu lesen',
      'Construida sin puntos ni aerovías: {source} queda por leer con el EAD'
    ],
    'no-points': ['Zone sans points ni voies : la source ne les porte pas (openAIP)',
      'Zone without points or airways: the source does not carry them (openAIP)',
      'Zone ohne Punkte und Strecken: die Quelle enthält sie nicht (openAIP)',
      'Zona sin puntos ni aerovías: la fuente no los incluye (openAIP)'
    ],
    'personal-undeclared': [
      'Cochez « Je certifie utiliser les données pour mon usage personnel » (en bas de la page) pour que la source {source} soit lue.',
      'Tick “I certify that I use the data for my personal use” (at the bottom of the page) so that the {source} source is read.',
      'Kreuzen Sie „Ich bestätige, die Daten für meinen persönlichen Gebrauch zu nutzen“ (unten auf der Seite) an, damit die Quelle {source} gelesen wird.',
      'Marque «Certifico que uso los datos para mi uso personal» (al final de la página) para que se lea la fuente {source}.'
    ],
    // un code que la page ne connaît pas : le code du lanceur, jamais « raison non reconnue »
    unknown: ['Raison du lanceur : {code}', 'Reason from the launcher – {code}', 'Grund des Starters: {code}',
      'Motivo del lanzador: {code}'
    ]
  },
  // « Mettre à jour » et les gestes de sélection de la base (update.js, SOG-0071)
  upd: {
    update: ['Mettre à jour', 'Update', 'Aktualisieren', 'Actualizar'],
    updatePack: ['Mettre à jour ce paquet ({n})', 'Update this pack ({n})', 'Dieses Paket aktualisieren ({n})',
      'Actualizar este paquete ({n})'
    ],
    // le bouton de la tête du panneau : tout ce que la base couvre, ou la sélection quand elle est partielle ; n : les zones à reconstruire, en échec ou sans état
    updateN: ['Tout mettre à jour ({n})', 'Update everything ({n})', 'Alles aktualisieren ({n})', 'Actualizar todo ({n})'],
    // sous le bouton : ce qu'il va faire, ce qu'il saute, ce qu'il laisse à l'utilisateur
    doLine: ['Ce que fait ce bouton : {l}.', 'What this button does: {l}.', 'Was diese Schaltfläche tut: {l}.',
      'Lo que hace este botón: {l}.'
    ],
    doDl: ['télécharger {z}', 'download {z}', '{z} herunterladen', 'descargar {z}'],
    doBuild: ['reconstruire {z}', 'rebuild {z}', '{z} neu bauen', 'reconstruir {z}'],
    // SOG-0746 amendé : « Mettre à jour » prend aussi le paquet complet des zones qui l'attendent
    doPkg: ['prendre le paquet complet de {z}', 'take the complete package of {z}', 'das vollständige Paket von {z} holen',
      'tomar el paquete completo de {z}'
    ],
    waitNote: ['Pas dans cette mise à jour : {z}.', 'Not in this update: {z}.', 'Nicht in dieser Aktualisierung: {z}.',
      'No entra en esta actualización: {z}.'
    ],
    more: ['Détail', 'Detail', 'Details', 'Detalle'],
    recompute: ['Tout recalculer', 'Rebuild all', 'Alles neu berechnen', 'Recalcular todo'],
    retry: ['Réessayer', 'Try again', 'Erneut versuchen', 'Reintentar'],
    // la ligne d'avant le départ (SOG-0180) : ce que « Mettre à jour » va faire, chaque part dite seulement si elle n'est pas vide
    planDl: ['{z} à télécharger', '{z} to download', '{z} herunterzuladen', '{z} por descargar'],
    planBuild: ['{z} à reconstruire', '{z} to rebuild', '{z} neu zu erstellen', '{z} por reconstruir'],
    planOk: ['{z} déjà à jour', '{z} already up to date', '{z} bereits aktuell', '{z} ya al día'],
    planWait: ['{z} en attente d’un fichier', '{z} waiting for a file', '{z} mit ausstehender Datei', '{z} a la espera de un archivo'],
    planEad: ['{z} à lire avec l’EAD', '{z} to read with the EAD', '{z} mit dem EAD zu lesen', '{z} por leer con el EAD'],
    planTick: ['{z} en attente de la coche d’usage personnel', '{z} waiting for the personal-use tick',
      '{z} mit ausstehendem Häkchen für den persönlichen Gebrauch',
      '{z} a la espera de la casilla de uso personal'
    ],
    none: ['Rien à reconstruire : ces {n} sont à jour',
      'Nothing to rebuild: these {n} are up to date',
      'Nichts neu zu bauen: diese {n} sind aktuell',
      'Nada que reconstruir: estas {n} están al día'
    ],
    // des zones dont le lanceur n'a donné aucun état : ni à jour ni périmées, dites à part (jamais comptées à jour)
    noState: ['{n} sans état donné par le lanceur.', '{n} without a state from the launcher.', '{n} ohne Zustand vom Starter.',
      '{n} sin estado dado por el lanzador.'
    ],
    ask: ['Mettre à jour : reconstruire {n} des {t} zones concernées ({s}). {l}',
      'Update: rebuild {n} of the {t} zones concerned ({s}). {l}',
      'Aktualisieren: {n} der {t} betroffenen Zonen neu bauen ({s}). {l}',
      'Actualizar: reconstruir {n} de las {t} zonas afectadas ({s}). {l}'
    ],
    noStatus: ['L’état des zones n’a pas pu être lu au lanceur : rien n’est reconstruit.',
      'The state of the zones could not be read from the launcher: nothing is rebuilt.',
      'Der Zustand der Zonen konnte nicht vom Starter gelesen werden: nichts wird neu gebaut.',
      'No se pudo leer el estado de las zonas en el lanzador: no se reconstruye nada.'
    ],
    whyMany: ['{n} : {r}', '{n}: {r}', '{n}: {r}', '{n}: {r}'],
    waiting: ['{n} ne se construisent pas encore : {z}', '{n} cannot be built yet: {z}', '{n} lassen sich noch nicht bauen: {z}',
      '{n} aún no se pueden construir: {z}'
    ],
    zoneLink: ['{z} : voici sa fiche ; « Mettre à jour » est dans la barre d’état.',
      '{z}: here is its sheet; “Update” is in the state bar.',
      '{z}: hier ist sein Blatt; „Aktualisieren“ steht in der Statusleiste.',
      '{z}: aquí está su ficha; «Actualizar» está en la barra de estado.'
    ],
    zoneLinkOut: ['{z} n’est pas dans les pays définis : ajoutez-la d’abord (« Ajouter un pays »).',
      '{z} is not in the defined countries: add it first (“Add a country”).',
      '{z} ist nicht in den festgelegten Ländern: zuerst hinzufügen („Land hinzufügen“).',
      '{z} no está en los países definidos: añádala primero («Añadir un país»).'
    ],
    long: ['Cela peut être long.', 'This may take a while.', 'Das kann dauern.', 'Esto puede tardar.'],
    sizeUnknown: ['taille inconnue', 'size unknown', 'Größe unbekannt', 'tamaño desconocido'],
    whyNever: ['jamais construite', 'never built', 'nie gebaut', 'nunca construida'],
    whyCycle: ['cycle publié {p}, source {t}', 'published cycle {p}, source {t}', 'veröffentlichter Zyklus {p}, Quelle {t}',
      'ciclo publicado {p}, fuente {t}'
    ],
  },
  // les paquets de pays (packs.js, SOG-0065)
  // la carte du monde, les paquets de pays et la fiche d'un pays (SOG-0262, lot A)
  cw: {
    mapLabel: ['Carte de vos pays définis : touchez un pays pour ouvrir sa fiche',
      'Map of your defined countries: tap a country to open its sheet',
      'Karte Ihrer festgelegten Länder: tippen Sie auf ein Land, um sein Blatt zu öffnen',
      'Mapa de sus países definidos: toque un país para abrir su ficha'
    ],
    world: ['Voir le monde entier', 'See the whole world', 'Ganze Welt anzeigen', 'Ver el mundo entero'],
    mine: ['Revenir à mes pays définis', 'Back to my defined countries', 'Zurück zu meinen festgelegten Ländern',
      'Volver a mis países definidos'
    ],
    border: ['bordure bleue : le paquet ouvert', 'blue border: the open pack', 'blauer Rand: das geöffnete Paket',
      'borde azul: el paquete abierto'
    ],
    outside: ['non défini', 'not defined', 'nicht festgelegt', 'no definido'],
    groupsTitle: ['Paquets de pays', 'Country packs', 'Länderpakete', 'Paquetes de países'],
    groupsHint: ['Un paquet réunit des pays voisins : ouvrez-en un pour voir ses pays, ouvrir leur fiche ou le mettre à jour.',
      'A pack gathers neighbouring countries: open one to see its countries, open their sheet or update it.',
      'Ein Paket fasst benachbarte Länder zusammen: öffnen Sie eines, um seine Länder zu sehen, ihr Blatt zu öffnen oder es zu aktualisieren.',
      'Un paquete reúne países vecinos: abra uno para ver sus países, abrir su ficha o actualizarlo.'
    ],
    sumOk: ['{n} sur {m} à jour', '{n} of {m} up to date', '{n} von {m} aktuell', '{n} de {m} al día'],
    sumNotOk: ['{n} pas à jour', '{n} not up to date', '{n} nicht aktuell',
      '{n} no al día'
    ], // « à faire » reste le mot du bouton ; ici, le compte des pays du paquet qui ne sont pas à jour (ni en échec, ni en cours, ni sans état)
    sumErr: ['{n} en échec', '{n} failed', '{n} fehlgeschlagen', '{n} fallida(s)'],
    sumBusy: ['{n} en cours', '{n} in progress', '{n} in Arbeit', '{n} en curso'],
    sumNone: ['{n} sans état', '{n} without a state', '{n} ohne Zustand', '{n} sin estado'],
    sumOut: ['{n} non défini(s)', '{n} not defined', '{n} nicht festgelegt', '{n} no definido(s)'],
    sumNoCov: ['aucun pays défini', 'no defined country', 'kein festgelegtes Land',
      'ningún país definido'
    ],
    // SOG-0918 : la région dit ses pays définis ET ses lecteurs officiels ; une ligne par État (le pli), le mot d'alimentation vient du profil (la voie d'entrée), jamais d'une table par État
    defOne: ['{n} pays défini', '{n} country defined', '{n} Land festgelegt', '{n} país definido'],
    defMany: ['{n} pays définis', '{n} countries defined', '{n} Länder festgelegt', '{n} países definidos'],
    readersOne: ['{n} lecteur officiel', '{n} official reader', '{n} offizieller Leser', '{n} lector oficial'],
    readersMany: ['{n} lecteurs officiels', '{n} official readers', '{n} offizielle Leser', '{n} lectores oficiales'],
    feed: {
      launcher: ['lu par le lanceur', 'read by the launcher', 'vom Launcher gelesen', 'leído por el lanzador'],
      deposit: ['paquet à déposer', 'package to drop', 'Paket zum Ablegen', 'paquete por depositar'],
      ead: ['EAD', 'EAD', 'EAD', 'EAD']
    },
    feedText: {
      launcher: ['Le lanceur prend l’AIP de l’éditeur à chaque cycle.', 'The launcher takes the AIP from the publisher at every cycle.',
        'Der Launcher holt das AIP bei jedem Zyklus vom Herausgeber.', 'El lanzador toma el AIP del editor en cada ciclo.'
      ],
      deposit: ['L’éditeur publie le document : vous le déposez, la page le reconnaît à son contenu.',
        'The publisher issues the document: you drop it, the page recognises it by its content.',
        'Der Herausgeber veröffentlicht das Dokument: Sie legen es ab, die Seite erkennt es an seinem Inhalt.',
        'El editor publica el documento: usted lo deposita, la página lo reconoce por su contenido.'
      ],
      ead: ['Les fichiers passent par l’EAD, avec votre accès.', 'The files come through the EAD, with your access.',
        'Die Dateien kommen über den EAD, mit Ihrem Zugang.', 'Los archivos pasan por el EAD, con su acceso.'
      ]
    },
    feedBack: ['À défaut, vous déposez le fichier.', 'Failing that, you drop the file.', 'Ersatzweise legen Sie die Datei ab.',
      'En su defecto, usted deposita el archivo.'
    ],
    feedAtlas: ['Le détail des documents lus : atlas des sources.', 'The documents read, in detail: the source atlas.',
      'Die gelesenen Dokumente im Einzelnen: der Quellenatlas.', 'Los documentos leídos, al detalle: el atlas de fuentes.'
    ],
    rowOutside: ['pas dans vos pays', 'not in your countries', 'nicht in Ihren Ländern', 'no está en sus países'],
    door: ['Ajouter ou retirer des pays', 'Add or remove countries', 'Länder hinzufügen oder entfernen', 'Añadir o quitar países'],
    rowSheet: ['Ouvrir la fiche de {c}', 'Open the sheet of {c}', 'Blatt von {c} öffnen', 'Abrir la ficha de {c}'],
    // le compte des pays définis d'un paquet, SANS dire l'état : tant que l'état n'est pas lu, ou qu'il ne l'a pas été (la tête dit pourquoi), un groupe ne dit jamais « état non lu »
    sumCount: ['{m} parmi vos pays définis', '{m} in your defined countries', '{m} in Ihren festgelegten Ländern',
      '{m} en sus países definidos'
    ],
    word: {
      ok: ['à jour', 'up to date', 'aktuell', 'al día'],
      warn: ['à faire', 'to do', 'zu tun', 'por hacer'],
      err: ['en échec', 'failed', 'fehlgeschlagen', 'fallida'],
      muted: ['non défini', 'not defined', 'nicht festgelegt', 'no definido'],
      none: ['état inconnu', 'state unknown', 'Zustand unbekannt', 'estado desconocido'],
      unread: ['état non lu', 'state not read', 'Zustand nicht gelesen', 'estado sin leer'],
      busy: ['en cours', 'in progress', 'in Arbeit', 'en curso']
    },
    openSheet: ['Ouvrir la fiche : {c}', 'Open the sheet: {c}', 'Blatt öffnen: {c}', 'Abrir la ficha: {c}'],
    back: ['← Retour', '← Back', '← Zurück', '← Atrás'],
    sheetLabel: ['Fiche du pays : {c}', 'Country sheet: {c}', 'Länderblatt: {c}', 'Ficha del país: {c}'],
    sheetLabelZone: ['Fiche de la zone : {c}',
      'Zone sheet: {c}',
      'Zonenblatt: {c}',
      'Ficha de la zona: {c}'
    ],
    builtCycleAt: ['Construit au cycle {c}, le {d}', 'Built at cycle {c}, on {d}', 'Erstellt im Zyklus {c}, am {d}',
      'Construido en el ciclo {c}, el {d}'
    ],
    builtCycle: ['Construit au cycle {c}', 'Built at cycle {c}', 'Erstellt im Zyklus {c}', 'Construido en el ciclo {c}'],
    builtAt: ['Construit le {d}', 'Built on {d}', 'Erstellt am {d}', 'Construido el {d}'],
    builtNever: ['Jamais construit sur ce poste', 'Never built on this workstation', 'Auf diesem Rechner nie erstellt',
      'Nunca construido en este equipo'
    ],
    notInCoverage: ['Ce pays n’est pas dans vos pays définis : rien n’y est téléchargé ni construit sur ce poste.',
      '{c} is not in your defined countries: nothing is downloaded or built for it on this workstation.',
      '{c} ist nicht in Ihren festgelegten Ländern: dafür wird auf diesem Rechner nichts heruntergeladen oder erstellt.',
      '{c} no está en sus países definidos: no se descarga ni se construye nada para él en este equipo.'
    ],
    // SOG-0819 : la même phrase pour une zone qui n'est pas un pays (offCountry) ; « vos pays définis » reste le nom de la liste
    notInCoverageZone: ['Cette zone n’est pas dans vos pays définis : rien n’y est téléchargé ni construit sur ce poste.',
      'This zone is not in your defined countries: nothing is downloaded or built for it on this workstation.',
      'Diese Zone gehört nicht zu Ihren festgelegten Ländern: dafür wird auf diesem Rechner nichts heruntergeladen oder erstellt.',
      'Esta zona no está en sus países definidos: no se descarga ni se construye nada para ella en este equipo.'
    ],
    procYes: ['Procédures : oui ({s})', 'Procedures: yes ({s})', 'Verfahren: ja ({s})', 'Procedimientos: sí ({s})'],
    procNo: ['Procédures : non', 'Procedures: no', 'Verfahren: nein', 'Procedimientos: no'],
    // SOG-0615 : « non » dit POURQUOI (la raison vient du lanceur : procReader)
    procNoReader: ['Procédures : non. La suite n’a pas de lecteur de procédures pour cet État.',
      'Procedures: no. The suite has no procedure reader for this state.',
      'Verfahren: nein. Die Suite hat keinen Verfahrensleser für diesen Staat.',
      'Procedimientos: no. La suite no tiene lector de procedimientos para este Estado.'
    ],
    procUnchecked: ['Procédures : non. Lecture jamais vérifiée pour cet État.', 'Procedures: no. Reading never checked for this state.',
      'Verfahren: nein. Lesen für diesen Staat nie geprüft.', 'Procedimientos: no. Lectura nunca verificada para este Estado.'
    ],
    noReaderSrc: ['La suite ne lit pas les fichiers de cette source : inutile de les déposer.',
      'The suite does not read the files of this source: no need to drop them.',
      'Die Suite liest die Dateien dieser Quelle nicht: Sie müssen nicht abgelegt werden.',
      'La suite no lee los archivos de esta fuente: no hace falta depositarlos.'
    ],
    noReaderFiles: ['{n} fichier(s) déposé(s), non lu(s).', '{n} file(s) dropped, not read.', '{n} Datei(en) abgelegt, nicht gelesen.',
      '{n} archivo(s) depositado(s), no leído(s).'
    ],
    noReaderKept: ['Rien n’est supprimé : les fichiers restent dans Téléchargements.', 'Nothing is deleted: the files stay in Downloads.',
      'Nichts wird gelöscht: Die Dateien bleiben in Downloads.', 'No se borra nada: los archivos siguen en Descargas.'
    ],
    procSource: {
      cifp: ['CIFP', 'CIFP', 'CIFP', 'CIFP'],
      eaip: ['eAIP', 'eAIP', 'eAIP', 'eAIP'],
      'ead-basic': ['EAD', 'EAD', 'EAD', 'EAD']
    },
    sourcesTitle: ['Sources de ce pays', 'Sources of this country', 'Quellen dieses Landes', 'Fuentes de este país'],
    sourcesZone: ['Sources de cette zone', 'Sources of this zone', 'Quellen dieser Zone', 'Fuentes de esta zona'],
    noSources: ['Aucune source de fichier n’est connue pour ce pays.', 'No file source is known for this country.',
      'Für dieses Land ist keine Dateiquelle bekannt.', 'No se conoce ninguna fuente de archivos para este país.'
    ],
    noSourcesZone: ['Aucune source de fichier n’est connue pour cette zone.',
      'No file source is known for this zone.',
      'Für diese Zone ist keine Dateiquelle bekannt.',
      'No se conoce ninguna fuente de archivos para esta zona.'
    ],
    // SOG-0811: without the launcher the screen does not know them all; « poste » and « lanceur » as in greyReason['no-launcher']
    sourcesAtPost: ['Ces sources se lisent sur le poste, avec le lanceur.',
      'These sources are read on the workstation, with the launcher.',
      'Diese Quellen werden auf dem Rechner gelesen, mit dem Starter.',
      'Estas fuentes se leen en el equipo, con el lanzador.'
    ],
    moreAtPost: ['D’autres sources se lisent sur le poste, avec le lanceur.',
      'Other sources are read on the workstation, with the launcher.',
      'Weitere Quellen werden auf dem Rechner gelesen, mit dem Starter.', 'Otras fuentes se leen en el equipo, con el lanzador.'
    ],
    regime: {
      autoFallback: ['Prise par le lanceur — dépôt à la main possible si elle échoue.',
        'Taken by the launcher — hand deposit possible if it fails.',
        'Vom Starter geholt — Hinterlegung von Hand möglich, wenn es fehlschlägt.',
        'La toma el lanzador — depósito a mano posible si falla.'
      ],
      auto: ['Prise seule par le lanceur : rien à déposer.', 'Taken by the launcher alone: nothing to drop.',
        'Vom Starter allein geholt: nichts abzulegen.', 'La toma el lanzador solo: nada que depositar.'
      ],
      hand: ['À prendre à la main sur le site de la source.', 'To take by hand on the source’s site.',
        'Von Hand auf der Seite der Quelle zu holen.', 'Para tomar a mano en el sitio de la fuente.'
      ],
      local: ['Calculée ou lue sur ce poste : rien à déposer.', 'Computed or read on this workstation: nothing to drop.',
        'Auf diesem Rechner berechnet oder gelesen: nichts abzulegen.', 'Calculada o leída en este equipo: nada que depositar.'
      ],
      // SOG-0745 : une source prise PAR GESTE avec l'accès EAD de l'utilisateur (la Lituanie : le site refuse, les documents viennent de l'EAD)
      // SOG-0746 : le paquet complet se prend au GESTE de l'utilisateur sur le site de l'éditeur ; le dépôt à la main reste la sortie de tous les refus
      package: ['Prise par le lanceur à votre demande — dépôt à la main possible.',
        'Taken by the launcher at your request — dropping it by hand is possible.',
        'Vom Starter auf Ihre Anforderung geholt — Ablegen von Hand möglich.',
        'La toma el lanzador a petición suya — el depósito a mano es posible.'
      ],
      ead: ['Prise par le lanceur avec votre accès EAD Basic : rien à déposer.',
        'Taken by the launcher with your EAD Basic access: nothing to drop.',
        'Vom Starter mit Ihrem EAD-Basic-Zugang geholt: nichts abzulegen.',
        'La toma el lanzador con su acceso EAD Basic: nada que depositar.'
      ]
    },
    tick: {
      dlTick: ['téléchargé', 'downloaded', 'heruntergeladen', 'descargado'],
      buildTick: ['construit', 'built', 'erstellt', 'construido'],
      pubTick: ['publié', 'published', 'veröffentlicht', 'publicado']
    },
    on: ['le {d}', 'on {d}', 'am {d}', 'el {d}'],
    edition: ['édition {e}', 'edition {e}', 'Ausgabe {e}', 'edición {e}'],
    cycleOf: ['cycle {c}', 'cycle {c}', 'Zyklus {c}', 'ciclo {c}'],
    dlLate: ['fichier du cycle {c}, plus ancien que le cycle en vigueur', 'file of cycle {c}, older than the cycle in force',
      'Datei des Zyklus {c}, älter als der gültige Zyklus', 'archivo del ciclo {c}, más antiguo que el ciclo vigente'
    ],
    dlMissing: ['aucun fichier', 'no file', 'keine Datei', 'ningún archivo'],
    dlTaken: ['déjà pris le {d}', 'already taken on {d}', 'schon übernommen am {d}', 'ya tomado el {d}'],
    dlWaiting: ['un fichier attend dans Téléchargements', 'a file waits in Downloads', 'eine Datei wartet in Downloads',
      'un archivo espera en Descargas'
    ],
    dlNone: ['rien à télécharger', 'nothing to download', 'nichts herunterzuladen', 'nada que descargar'],
    dlUnread: ['non lu', 'not read', 'nicht gelesen', 'sin leer'],
    dlNot: ['pas encore téléchargé', 'not downloaded yet', 'noch nicht heruntergeladen', 'aún no descargado'],
    // SOG-0823 (B1) : sous « Rien à faire », une source absente le dit sans appel (le mot : zx.twAbsent) et pourquoi : le pays est construit sans elle, ou le poste lit la base publiée
    dlBuiltWithout: ['ce pays est construit sans cette source', 'this country is built without this source',
      'dieses Land ist ohne diese Quelle gebaut', 'este país está construido sin esta fuente'
    ],
    dlPublished: ['ce poste lit la base publiée', 'this workstation reads the published base',
      'dieser Rechner liest die veröffentlichte Basis', 'este equipo lee la base publicada'
    ],
    why: {
      'older-than-cycle': ['plus ancien que le cycle en vigueur', 'older than the cycle in force', 'älter als der gültige Zyklus',
        'más antiguo que el ciclo vigente'
      ],
      'newer-in-downloads': ['un fichier du cycle en vigueur attend dans Téléchargements',
        'a file of the cycle in force waits in Downloads',
        'eine Datei des gültigen Zyklus wartet in Downloads', 'un archivo del ciclo vigente espera en Descargas'
      ],
      'no-file': ['aucun fichier pris', 'no file taken', 'keine Datei übernommen', 'ningún archivo tomado'],
      'not-downloaded': ['pas encore téléchargé', 'not downloaded yet', 'noch nicht heruntergeladen', 'aún no descargado']
    },
    buildNot: ['pas à jour : {r}', 'not up to date: {r}', 'nicht aktuell: {r}', 'no está al día: {r}'],
    buildLast: ['construction précédente : {b}', 'previous build: {b}', 'vorheriger Aufbau: {b}', 'construcción anterior: {b}'],
    // SOG-0370 : un pays construit dont un fichier plus récent attend n'est pas « à faire » : il est construit, d'une édition (ou d'un cycle) précédente
    pubBeforeBuild: ['le {d} · avant cette construction', 'on {d} · before this build', 'am {d} · vor diesem Aufbau',
      'el {d} · antes de esta construcción'
    ],
    pubBeforeBuild: ['le {d} · avant cette construction', 'on {d} · before this build', 'am {d} · vor diesem Aufbau',
      'el {d} · antes de esta construcción'
    ],
    pubBeforeBuild: ['le {d} · avant cette construction', 'on {d} · before this build', 'am {d} · vor diesem Aufbau',
      'el {d} · antes de esta construcción'
    ],
    builtOnDeposit: ['sur un dépôt du {d}, édition non connue', 'on a deposit of {d}, edition not known',
      'auf einer Hinterlegung vom {d}, Ausgabe unbekannt', 'sobre un depósito del {d}, edición desconocida'
    ],
    whatPages: ['les pages', 'the pages', 'die Seiten', 'las páginas'],
    whatFile: ['le fichier', 'the file', 'die Datei', 'el archivo'],
    builtPrevEdition: ['{d} · édition précédente', '{d} · previous edition', '{d} · vorherige Ausgabe', '{d} · edición anterior'],
    builtPrevCycle: ['{d} · cycle précédent', '{d} · previous cycle', '{d} · vorheriger Zyklus', '{d} · ciclo anterior'],
    dlTakenEdition: ['édition prise le {d} · une plus récente attend dans Téléchargements',
      'edition taken on {d} · a newer one waits in Downloads',
      'Ausgabe übernommen am {d} · eine neuere wartet in Downloads',
      'edición tomada el {d} · una más reciente espera en Descargas'
    ],
    dlTakenNewer: ['prise le {d} · un fichier plus récent attend dans Téléchargements',
      'taken on {d} · a newer file waits in Downloads',
      'übernommen am {d} · eine neuere Datei wartet in Downloads',
      'tomada el {d} · un archivo más reciente espera en Descargas'
    ],
    // SOG-0369 : l'âge d'une source sans rythme (en gris), et l'état PAR CONTENU d'un pays
    ageToday: ['lu aujourd’hui', 'read today', 'heute gelesen', 'leído hoy'],
    ageDays: ['{n} jours', '{n} days', '{n} Tage', '{n} días'],
    ageOneDay: ['1 jour', '1 day', '1 Tag', '1 día'],
    content: {
      airspace: ['espaces', 'airspaces', 'Lufträume', 'espacios aéreos'],
      aerodromes: ['aérodromes', 'aerodromes', 'Flugplätze', 'aeródromos'],
      navaids: ['aides radio', 'navaids', 'Funknavigationsanlagen', 'radioayudas'],
      points: ['points', 'points', 'Punkte', 'puntos'],
      vfr_points: ['points VFR', 'VFR points', 'VFR-Punkte', 'puntos VFR'],
      airways: ['voies aériennes', 'airways', 'Luftstraßen', 'aerovías'],
      obstacles: ['obstacles', 'obstacles', 'Hindernisse', 'obstáculos'],
      aar_tracks: ['axes de ravitaillement', 'refuelling tracks', 'Luftbetankungsstrecken', 'ejes de reabastecimiento'],
      mil_routes: ['routes militaires', 'military routes', 'Militärstrecken', 'rutas militares'],
      nat_tracks: ['routes NAT', 'NAT tracks', 'NAT-Routen', 'rutas NAT'],
      mora: ['MORA', 'MORA', 'MORA', 'MORA']
    },
    contentOnly: ['{c} : {s} seulement{d}', '{c}: {s} only{d}', '{c}: nur {s}{d}', '{c}: solo {s}{d}'],
    contentOnlyDate: [', du {d}', ', of {d}', ', vom {d}', ', del {d}'],
    contentState: {
      late: ['en retard', 'late', 'verspätet', 'con retraso'],
      waiting: ['un fichier attend dans Téléchargements', 'a file waits in Downloads', 'eine Datei wartet in Downloads',
        'un archivo espera en Descargas'
      ],
      unavailable: ['indisponible chez l’éditeur', 'unavailable at the publisher', 'beim Herausgeber nicht verfügbar',
        'no disponible en el editor'
      ],
      missing: ['pas encore pris', 'not taken yet', 'noch nicht übernommen', 'aún no tomado']
    },
    contentLine: ['{c} : {w} ({s})', '{c}: {w} ({s})', '{c}: {w} ({s})', '{c}: {w} ({s})'],
    // SOG-0812 : quand la liste ne nomme aucune source — la ligne sans parenthèse ; « source secondaire » tient la place du nom dans « … seulement »
    contentBare: ['{c} : {w}', '{c}: {w}', '{c}: {w}', '{c}: {w}'],
    contentSecondary: ['source secondaire', 'secondary source', 'Sekundärquelle', 'fuente secundaria'],
    depositedUnknown: ['le {d}, édition non connue', 'on {d}, edition not known', 'am {d}, Ausgabe unbekannt',
      'el {d}, edición desconocida'
    ],
    pagesRead: ['{n} pages lues sur {m}', '{n} pages read of {m}', '{n} Seiten von {m} gelesen', '{n} páginas leídas de {m}'],
    stoppedBy: ['le serveur a répondu : {s}', 'the server answered: {s}', 'der Server antwortete: {s}', 'el servidor respondió: {s}'],
    seenName: ['vu : « {n} »', 'seen: “{n}”', 'gesehen: „{n}“', 'visto: «{n}»'],
    // une zone hors pays (Atlantique Nord) : ce qu'elle lit, sans cases construit ni publié
    offPublished: ['copie publiée du {d}', 'copy published on {d}', 'Kopie veröffentlicht am {d}', 'copia publicada el {d}'],
    // l'état de ce que lit une zone hors pays (les routes NAT) : la date des routes et leur validité, jamais « état non lu »
    offRoutes: ['routes du {d}, valides jusqu’à {t}', 'tracks of {d}, valid until {t}', 'Routen vom {d}, gültig bis {t}',
      'rutas del {d}, válidas hasta las {t}'
    ],
    offRoutesOld: ['routes du {d} : périmées', 'tracks of {d}: expired', 'Routen vom {d}: abgelaufen', 'rutas del {d}: caducadas'],
    offRoutesNone: ['routes pas lues', 'tracks not read', 'Routen nicht gelesen', 'rutas sin leer'],
    offUnread: ['rien lu sur ce poste', 'nothing read on this workstation', 'nichts auf diesem Rechner gelesen',
      'nada leído en este equipo'
    ],
    pubNo: ['pas encore envoyé au dépôt des données', 'not sent to the data repository yet', 'noch nicht an das Datenarchiv gesendet',
      'aún no enviado al repositorio de datos'
    ],
    pubUnbuilt: ['rien à publier : jamais construit', 'nothing to publish: never built', 'nichts zu veröffentlichen: nie erstellt',
      'nada que publicar: nunca construido'
    ],
    inventory: ['Fichiers à prendre', 'Files to take', 'Zu holende Dateien', 'Archivos por tomar'],
    handDeposit: ['Dépôt à la main', 'Deposit by hand', 'Ablage von Hand', 'Depósito a mano'],
    // une ligne « Où » : le chemin rubrique par rubrique, puis UN lien dont le mot dit ce qu'il ouvre (une page, ou le fichier lui-même)
    wherePath: ['Où : {p}', 'Where: {p}', 'Wo: {p}', 'Dónde: {p}'],
    pageLink: ['ouvrir la page', 'open the page', 'Seite öffnen', 'abrir la página'],
    fileLink: ['télécharger le fichier', 'download the file', 'Datei herunterladen', 'descargar el archivo'],
    unavailableTitle: ['Indisponibles chez leur éditeur', 'Unavailable at their publisher', 'Beim Herausgeber nicht verfügbar',
      'No disponibles en su editor'
    ],
    unavailable: ['Indisponible chez son éditeur depuis {d}.', 'Unavailable at its publisher since {d}.',
      'Beim Herausgeber seit {d} nicht verfügbar.', 'No disponible en su editor desde {d}.'
    ],
    pathCheck: ['chemin à vérifier', 'path to check', 'Pfad zu prüfen', 'ruta por verificar'],
    noReader: ['Sources que la suite ne lit pas : {s}.', 'Sources that the suite does not read: {s}.',
      'Quellen, die die Suite nicht liest: {s}.',
      'Fuentes que la suite no lee: {s}.'
    ],
    name: ['Fichier : {n}', 'File: {n}', 'Datei: {n}', 'Archivo: {n}'],
    seen: ['vu dans Téléchargements', 'seen in Downloads', 'in Downloads gesehen', 'visto en Descargas'],
    missing: ['manquant', 'missing', 'fehlt', 'falta'],
    inDlUnread: ['Le contenu de Téléchargements n’a pas encore été lu : on ne sait pas si ce fichier y est.',
      'The content of Downloads has not been read yet: it is not known whether this file is there.',
      'Der Inhalt von Downloads wurde noch nicht gelesen: es ist nicht bekannt, ob diese Datei dort liegt.',
      'El contenido de Descargas aún no se ha leído: no se sabe si este archivo está allí.'
    ],
    cycleState: {
      loading: ['Lecture de Téléchargements…', 'Reading Downloads…', 'Downloads wird gelesen…', 'Leyendo Descargas…'],
      // SOG-0929 d : la lecture attend la fin de l'opération en cours (la file de l'écran) : la ligne le dit, sans prétendre lire ni contredire ce que l'état déjà lu sait de Téléchargements
      deferred: ['Téléchargements sera lu à la fin de l’opération en cours.', 'Downloads will be read when the running operation ends.',
        'Downloads wird gelesen, sobald der laufende Vorgang endet.', 'Descargas se leerá al terminar la operación en curso.'
      ],
      deferredNamed: ['Téléchargements sera lu à la fin de l’opération en cours : {op}.',
        'Downloads will be read when the running operation ends: {op}.',
        'Downloads wird gelesen, sobald der laufende Vorgang endet: {op}.',
        'Descargas se leerá al terminar la operación en curso: {op}.'
      ],
      busy: ['Téléchargements n’a pas pu être lu : une autre opération est en cours.',
        'Downloads could not be read: another operation is running.',
        'Downloads konnte nicht gelesen werden: ein anderer Vorgang läuft.', 'No se pudo leer Descargas: otra operación está en curso.'
      ],
      unread: ['Téléchargements n’a pas pu être lu.', 'Downloads could not be read.', 'Downloads konnte nicht gelesen werden.',
        'No se pudo leer Descargas.'
      ]
    }
  },
  packs: {
    title: ['Ajouter ou retirer des pays par paquet', 'Add or remove countries by pack', 'Länder paketweise hinzufügen oder entfernen',
      'Añadir o quitar países por paquete'
    ],
    regions: ['Régions', 'Regions', 'Regionen', 'Regiones'],
    themes: ['Thèmes', 'Themes', 'Themen', 'Temas'],
    themesHint: ['Cochez un pays pour l’ajouter aux pays définis ; décochez-le pour l’en retirer (rien n’est purgé).',
      'Tick a country to add it to the defined countries; untick it to remove it (nothing is purged).',
      'Kreuzen Sie ein Land an, um es zu den festgelegten Ländern hinzuzufügen; entfernen Sie das Häkchen, um es zu entfernen (nichts wird gelöscht).',
      'Marque un país para añadirlo a los países definidos; desmárquelo para quitarlo (no se purga nada).'
    ],
    countries: ['Pays ({n})', 'Countries ({n})', 'Länder ({n})', 'Países ({n})'],
    addMissing: ['Ajouter les pays non définis ({n})', 'Add the undefined countries ({n})',
      'Die nicht festgelegten Länder hinzufügen ({n})',
      'Añadir los países no definidos ({n})'
    ],
    themeAll: ['Tout le thème', 'The whole theme', 'Das ganze Thema', 'Todo el tema'],
    inCoverage: ['défini', 'defined', 'festgelegt', 'definido'],
    themeCount: ['{n}, {m} à ajouter', '{n}, {m} to add', '{n}, {m} hinzuzufügen', '{n}, {m} por añadir'],
    partial: ['Pays en partie seulement dans ce paquet : {n}', 'Countries only partly in this pack: {n}',
      'Länder nur teilweise in diesem Paket: {n}',
      'Países solo en parte en este paquete: {n}'
    ],
    unknown: ['Pays de ce paquet pas encore dans la suite : {n}', 'Countries of this pack not in the suite yet: {n}',
      'Länder dieses Pakets, die die Suite noch nicht kennt: {n}',
      'Países de este paquete que la suite aún no conoce: {n}'
    ],
    some: ['{n} déjà définis', '{n} already defined', '{n} schon festgelegt', '{n} ya definidos'],
    remove: ['Retirer', 'Remove', 'Entfernen', 'Quitar'],
    removeAsk: [
      'Retirer {n} des pays définis ({p}) : {z}. Ils seront décochés et disparaîtront de la liste de ce poste ; rien n’est purgé, leurs fichiers restent.',
      'Remove {n} from the defined countries ({p}): {z}. They will be unticked and leave this workstation’s list; nothing is purged, their files stay.',
      '{n} aus den festgelegten Ländern entfernen ({p}): {z}. Sie werden abgewählt und verschwinden aus der Liste dieses Rechners; nichts wird gelöscht, die Dateien bleiben.',
      'Quitar {n} de los países definidos ({p}): {z}. Se desmarcarán y saldrán de la lista de este puesto; no se purga nada, sus archivos se quedan.'
    ],
    // un seul pays (la case d'un pays d'un thème) : le singulier, que le cadre ne sait pas accorder dans une phrase de plusieurs verbes
    removeAskOne: [
      'Retirer {n} des pays définis ({p}) : {z}. Il sera décoché et disparaîtra de la liste de ce poste ; rien n’est purgé, ses fichiers restent.',
      'Remove {n} from the defined countries ({p}): {z}. It will be unticked and leave this workstation’s list; nothing is purged, its files stay.',
      '{n} aus den festgelegten Ländern entfernen ({p}): {z}. Es wird abgewählt und verschwindet aus der Liste dieses Rechners; nichts wird gelöscht, die Dateien bleiben.',
      'Quitar {n} de los países definidos ({p}): {z}. Se desmarcará y saldrá de la lista de este puesto; no se purga nada, sus archivos se quedan.'
    ],
    removed: ['{n} retiré{x} des pays définis ({p}) : décoché{x}, rien n’est purgé.',
      '{n} removed from the defined countries ({p}): unticked, nothing is purged.',
      '{n} aus den festgelegten Ländern entfernt ({p}): abgewählt, nichts wird gelöscht.',
      '{n} quitado{x} de los países definidos ({p}): desmarcado{x}, no se purga nada.'
    ],
    added: ['{n} ajouté{x} aux pays définis ({p}) : coché{x}, rien n’est construit.',
      '{n} added to the defined countries ({p}): ticked, nothing is built.',
      '{n} zu den festgelegten Ländern hinzugefügt ({p}): angekreuzt, nichts wird gebaut.',
      '{n} añadido{x} a los países definidos ({p}): marcado{x}, no se construye nada.'
    ],
    emptyWhy: {
      'no-zone': ['aucune zone aujourd’hui', 'no zone today', 'heute keine Zone', 'ninguna zona hoy'],
      'no-zone-no-source': ['aucune zone et aucune source aujourd’hui', 'no zone and no source today', 'heute weder Zone noch Quelle',
        'hoy ni zona ni fuente'
      ],
      'no-source': ['aucune source aujourd’hui', 'no source today', 'heute keine Quelle', 'ninguna fuente hoy'],
      unknown: ['vide', 'empty', 'leer', 'vacío']
    }
  },
  // la ligne « Synoptique monde (GFS) » (world.js, SOG-0138)
  // SOG-0846, lot 1 : la ligne « Plans d'eau hydravions (BASULM) » du groupe Procédures (hydro.js) ; mots de l'ergonome (BACKLOG, 08/12)
  hydro: {
    name: ['Plans d’eau hydravions (BASULM)', 'Seaplane water areas (BASULM)', 'Wasserflächen für Wasserflugzeuge (BASULM)',
      'Superficies de agua para hidroaviones (BASULM)'
    ],
    sub: ['Hydrosurfaces de BASULM, la base de terrains de la Fédération française d’ULM. Source non officielle.',
      'Water areas of BASULM, the field database of the French microlight federation. Unofficial source.',
      'Wasserflächen aus BASULM, der Geländedatenbank des französischen UL-Verbands. Keine amtliche Quelle.',
      'Hidrosuperficies de BASULM, la base de terrenos de la Federación francesa de ULM. Fuente no oficial.'
    ],
    licence: ['© BASULM (FFPLUM) : utilisation libre, copyright mentionné.', '© BASULM (FFPLUM): free use, copyright stated.',
      '© BASULM (FFPLUM): freie Nutzung, Urheberrecht genannt.', '© BASULM (FFPLUM): uso libre, con mención del copyright.'
    ],
    source: ['© BASULM, Fédération française d’ULM (basulm.ffplum.fr)', '© BASULM, French microlight federation (basulm.ffplum.fr)',
      '© BASULM, Französischer UL-Verband (basulm.ffplum.fr)', '© BASULM, Federación francesa de ULM (basulm.ffplum.fr)'
    ],
    how: ['Connectez-vous à votre compte BASULM, téléchargez l’export KML ou GPX, puis lisez-le ici.',
      'Sign in to your BASULM account, download the KML or GPX export, then read it here.',
      'Melden Sie sich bei Ihrem BASULM-Konto an, laden Sie den KML- oder GPX-Export herunter und lesen Sie ihn dann hier ein.',
      'Inicie sesión en su cuenta de BASULM, descargue la exportación KML o GPX y léala aquí.'
    ],
    open: ['Ouvrir BASULM', 'Open BASULM', 'BASULM öffnen', 'Abrir BASULM'],
    read: ['Lire l’export', 'Read the export', 'Export einlesen', 'Leer la exportación'],
    reading: ['Lecture de l’export…', 'Reading the export…', 'Export wird gelesen…', 'Leyendo la exportación…'],
    none: ['Pas encore lu', 'Not read yet', 'Noch nicht gelesen', 'Aún no leído'],
    readN: ['Lu le {date} : {n} hydrosurface(s)', 'Read on {date}: {n} water area(s)', 'Gelesen am {date}: {n} Wasserfläche(n)',
      'Leído el {date}: {n} hidrosuperficie(s)'
    ],
    readK: [', {k} écartée(s) pour statut inconnu', ', {k} left out for an unknown status', ', {k} wegen unbekanntem Status ausgelassen',
      ', {k} descartada(s) por estado desconocido'
    ],
    // SOG-0846 lot 2 pas livré (la Carte ne les affiche pas encore) : la ligne le dit, dans les quatre langues (dette SOG-0680 soldée le 24 déc.) ; la phrase est retirée avec le lot 2
    mapNot: ['La Carte ne les affiche pas encore.', 'The Map does not show them yet.', 'Die Karte zeigt sie noch nicht an.',
      'El Mapa aún no las muestra.'
    ],
    readZero: ['Lu le {date} : aucune hydrosurface', 'Read on {date}: no water area', 'Gelesen am {date}: keine Wasserfläche',
      'Leído el {date}: ninguna hidrosuperficie'
    ],
    remind: ['Source non officielle : à vérifier avant le vol.', 'Unofficial source: check before the flight.',
      'Keine amtliche Quelle: vor dem Flug prüfen.', 'Fuente no oficial: verificar antes del vuelo.'
    ],
    pill: {
      ok: ['Lu', 'Read', 'Gelesen', 'Leído'],
      none: ['Pas encore lu', 'Not read yet', 'Noch nicht gelesen', 'Aún no leído']
    },
    why: {
      'no-file': ['Aucun export BASULM dans Téléchargements (basulm….gpx ou basulm….kml).',
        'No BASULM export in Downloads (basulm….gpx or basulm….kml).',
        'Kein BASULM-Export im Download-Ordner (basulm….gpx oder basulm….kml).',
        'Ninguna exportación de BASULM en Descargas (basulm….gpx o basulm….kml).'
      ],
      type: ['Ce fichier n’est pas un export BASULM (KML ou GPX attendu).', 'This file is not a BASULM export (KML or GPX expected).',
        'Diese Datei ist kein BASULM-Export (KML oder GPX erwartet).',
        'Este archivo no es una exportación de BASULM (se espera KML o GPX).'
      ],
      'too-large': ['Fichier trop gros ({s} Mo pour {c} Mo au plus) : il n’a pas été lu.',
        'File too large ({s} MB for {c} MB at most): it was not read.',
        'Datei zu groß ({s} MB bei höchstens {c} MB): sie wurde nicht gelesen.',
        'Archivo demasiado grande ({s} MB para {c} MB como máximo): no se ha leído.'
      ],
      'too-many': ['Trop de terrains dans ce fichier ({n} pour {c} au plus) : il n’a pas été lu.',
        'Too many fields in this file ({n} for {c} at most): it was not read.',
        'Zu viele Gelände in dieser Datei ({n} bei höchstens {c}): sie wurde nicht gelesen.',
        'Demasiados terrenos en este archivo ({n} para {c} como máximo): no se ha leído.'
      ],
      'too-many-hydro': ['Trop d’hydrosurfaces dans ce fichier ({n} pour {c} au plus) : il n’a pas été lu.',
        'Too many water areas in this file ({n} for {c} at most): it was not read.',
        'Zu viele Wasserflächen in dieser Datei ({n} bei höchstens {c}): sie wurde nicht gelesen.',
        'Demasiadas hidrosuperficies en este archivo ({n} para {c} como máximo): no se ha leído.'
      ],
      unreadable: ['L’export n’a pas pu être lu : rien n’a changé.', 'The export could not be read: nothing changed.',
        'Der Export konnte nicht gelesen werden: nichts wurde geändert.', 'No se ha podido leer la exportación: nada ha cambiado.'
      ]
    }
  },
  // SOG-0849 lot 2 : la ligne « Zones d'écopage » (scoop.js) ; la liste lue vient d'aerodb.scoopZones(), le PDF pris à la main du travail scoop/import
  scoop: {
    name: ['Zones d’écopage', 'Scooping areas', 'Wasserentnahmestellen', 'Zonas de toma de agua'],
    sub: [
      'Plans d’eau où les avions de lutte contre les incendies s’approvisionnent, tels que l’ordre d’opérations national feux de forêt les liste. Source officielle.',
      'Water areas where firefighting aircraft scoop, as the national forest-fire operations order lists them. Official source.',
      'Gewässer, an denen Löschflugzeuge Wasser aufnehmen, wie die nationale Einsatzanordnung für Waldbrände sie aufführt. Amtliche Quelle.',
      'Superficies de agua donde los aviones de lucha contra incendios toman agua, según las lista la orden nacional de operaciones contra incendios forestales. Fuente oficial.'
    ],
    how: [
      'Le document officiel n’est pas livré avec la suite. Pour mettre la liste à jour, déposez le PDF de l’ordre d’opérations dans Téléchargements, puis prenez-le ici, ou choisissez-le.',
      'The official document is not delivered with the suite. To update the list, put the operations order PDF in Downloads, then take it here, or choose it.',
      'Das amtliche Dokument wird nicht mit der Suite geliefert. Um die Liste zu aktualisieren, legen Sie die PDF-Datei der Einsatzanordnung in den Download-Ordner und übernehmen Sie sie hier, oder wählen Sie sie aus.',
      'El documento oficial no se entrega con la suite. Para actualizar la lista, deje el PDF de la orden de operaciones en Descargas y tómelo aquí, o elíjalo.'
    ],
    remind: ['Liste à vérifier avant le vol : l’ordre d’opérations fait foi.',
      'List to check before the flight: the operations order prevails.',
      'Liste vor dem Flug prüfen: maßgeblich ist die Einsatzanordnung.',
      'Lista por verificar antes del vuelo: prevalece la orden de operaciones.'
    ],
    reading: ['Lecture du fichier…', 'Reading the file…', 'Datei wird gelesen…', 'Leyendo el archivo…'],
    contains: ['Plans d’eau de l’ordre d’opérations feux de forêt', 'Water areas of the forest-fire operations order',
      'Gewässer der Einsatzanordnung Waldbrand',
      'Superficies de agua de la orden de operaciones de incendios forestales'
    ], // ce que contient la ligne tant qu'elle n'a pas été dépliée (la liste n'est lue qu'au dépliage) : ni pastille ni « pas encore lue »
    none: ['Aucune liste lue', 'No list read', 'Keine Liste gelesen', 'Ninguna lista leída'],
    // la pastille ne dit que l'état (l'origine est dans la ligne d'état, une seule à la fois)
    pill: {
      ok: ['Disponible', 'Available', 'Verfügbar', 'Disponible'],
      none: ['Aucune', 'None', 'Keine', 'Ninguna']
    },
    origin: {
      delivered: ['Livrée avec la suite', 'Delivered with the suite', 'Mit der Suite geliefert', 'Entregada con la suite'],
      published: ['Publiée dans le dépôt des données', 'Published in the data repository', 'Im Datenspeicher veröffentlicht',
        'Publicada en el repositorio de datos'
      ],
      workstation: ['Lue sur ce poste', 'Read on this workstation', 'Auf diesem Rechner gelesen', 'Leída en este puesto']
    },
    state: ['{origin} : {n} plan(s) d’eau{ed}', '{origin}: {n} water area(s){ed}', '{origin}: {n} Gewässer{ed}',
      '{origin}: {n} superficie(s) de agua{ed}'
    ],
    edition: [', édition {e}', ', edition {e}', ', Ausgabe {e}', ', edición {e}'],
    // la fin d'une prise (l'ergonome, 1er janv. 2027) : ce qui est lu, ce qui n'a pas pu l'être (illisibles et invalides, le nombre seul : le fichier ne dit pas lequel), où reste la liste
    taken: ['Liste lue : {n} plan(s) d’eau{ed}.', 'List read: {n} water area(s){ed}.', 'Liste gelesen: {n} Gewässer{ed}.',
      'Lista leída: {n} superficie(s) de agua{ed}.'
    ],
    // SOG-1031 : les lignes non lues, DITES (page de l'annexe, rang dans la page, département de notre table ; jamais un mot du PDF), sous un pli fermé de la ligne quand la liste est celle du poste
    unavailable: ['{n} indisponible(s), non dessiné(s)', '{n} unavailable, not drawn', '{n} nicht verfügbar, nicht dargestellt',
      '{n} no disponible(s), no dibujada(s)'
    ], // les plans d'eau que le document marque INDISPONIBLE : jamais dessinés, leur compte se lit ici
    whereOne: ['{k} n’a pas pu être lu : la ligne dit à quelle page le chercher.',
      '{k} could not be read: the row says which page to look at.',
      '{k} konnte nicht gelesen werden: die Zeile nennt die Seite, auf der Sie suchen.',
      '{k} no se pudo leer: la línea dice en qué página buscarlo.'
    ],
    whereMany: ['{k} n’ont pas pu être lus : la ligne dit à quelle page les chercher.',
      '{k} could not be read: the row says which pages to look at.',
      '{k} konnten nicht gelesen werden: die Zeile nennt die Seiten, auf denen Sie suchen.',
      '{k} no se pudieron leer: la línea dice en qué páginas buscarlos.'
    ],
    unreadTitle: ['À vérifier dans l’annexe de l’ordre d’opérations ({n})', 'To check in the annex of the operations order ({n})',
      'Im Anhang der Einsatzanordnung zu prüfen ({n})', 'Por verificar en el anexo de la orden de operaciones ({n})'
    ],
    unreadAt: ['page {p} de l’annexe, ligne {l} de la page', 'page {p} of the annex, line {l} of the page',
      'Seite {p} des Anhangs, Zeile {l} der Seite',
      'página {p} del anexo, línea {l} de la página'
    ],
    unreadPage: ['page {p} de l’annexe', 'page {p} of the annex', 'Seite {p} des Anhangs', 'página {p} del anexo'],
    incoherent: ['position lue incohérente', 'position read is inconsistent', 'gelesene Position ist widersprüchlich',
      'posición leída incoherente'
    ],
    unreadMore: ['… et {n} autres', '… and {n} more', '… und {n} weitere', '… y {n} más'],
    verify: ['Liste à vérifier avant le vol : l’ordre d’opérations fait foi.',
      'List to check before the flight: the operations order is the authority.',
      'Liste vor dem Flug prüfen: maßgeblich ist die Einsatzanordnung.',
      'Lista por verificar antes del vuelo: la orden de operaciones es la que vale.'
    ],
    unreadOne: ['{k} n’a pas pu être lu : vérifiez-le dans l’ordre d’opérations.',
      '{k} could not be read: check it in the operations order.',
      '{k} konnte nicht gelesen werden: Prüfen Sie es in der Einsatzanordnung.',
      '{k} no se pudo leer: verifíquelo en la orden de operaciones.'
    ],
    unreadMany: ['{k} n’ont pas pu être lus : vérifiez-les dans l’ordre d’opérations.',
      '{k} could not be read: check them in the operations order.',
      '{k} konnten nicht gelesen werden: Prüfen Sie sie in der Einsatzanordnung.',
      '{k} no se pudieron leer: verifíquelos en la orden de operaciones.'
    ],
    stays: ['Elle reste sur ce poste jusqu’à la synchronisation.', 'It stays on this workstation until the synchronisation.',
      'Sie bleibt bis zur Synchronisierung auf diesem Rechner.',
      'Se queda en este puesto hasta la sincronización.'
    ],
    published: ['Elle est publiée dans le dépôt des données.', 'It is published in the data repository.',
      'Sie ist im Datenspeicher veröffentlicht.', 'Se ha publicado en el repositorio de datos.'
    ],
    why: {
      'no-file': ['Aucun fichier de l’ordre d’opérations dans Téléchargements (ONO….pdf).',
        'No operations order file in Downloads (ONO….pdf).',
        'Keine Datei der Einsatzanordnung im Download-Ordner (ONO….pdf).',
        'Ningún archivo de la orden de operaciones en Descargas (ONO….pdf).'
      ],
      'too-large': ['Fichier trop gros ({s} Mo pour {c} Mo au plus) : il n’a pas été lu.',
        'File too large ({s} MB for {c} MB at most): it was not read.',
        'Datei zu groß ({s} MB bei höchstens {c} MB): sie wurde nicht gelesen.',
        'Archivo demasiado grande ({s} MB para {c} MB como máximo): no se ha leído.'
      ],
      'no-annex': ['Ce fichier n’est pas l’ordre d’opérations : l’annexe des zones d’écopage n’y est pas.',
        'This file is not the operations order: the scooping areas annex is not in it.',
        'Diese Datei ist nicht die Einsatzanordnung: der Anhang mit den Wasserentnahmestellen fehlt.',
        'Este archivo no es la orden de operaciones: falta el anexo de las zonas de toma de agua.'
      ],
      'too-many': ['Trop de plans d’eau dans ce fichier ({n} pour {c} au plus) : il n’a pas été lu.',
        'Too many water areas in this file ({n} for {c} at most): it was not read.',
        'Zu viele Gewässer in dieser Datei ({n} bei höchstens {c}): sie wurde nicht gelesen.',
        'Demasiadas superficies de agua en este archivo ({n} para {c} como máximo): no se ha leído.'
      ],
      pdf: ['Le lecteur de PDF de ce poste est absent ou s’est arrêté : le fichier n’a pas été lu.',
        'The PDF reader of this workstation is missing or stopped: the file was not read.',
        'Der PDF-Leser dieses Rechners fehlt oder wurde beendet: die Datei wurde nicht gelesen.',
        'El lector de PDF de este puesto falta o se ha detenido: no se ha leído el archivo.'
      ],
      'not-shown': ['Aucun fichier choisi : la prise n’a pas eu lieu.', 'No file chosen: nothing was taken.',
        'Keine Datei gewählt: es wurde nichts übernommen.',
        'Ningún archivo elegido: no se ha tomado nada.'
      ],
      changed: ['Le fichier a changé entre-temps : reprenez-le.', 'The file changed in the meantime: take it again.',
        'Die Datei hat sich inzwischen geändert: übernehmen Sie sie erneut.',
        'El archivo ha cambiado entretanto: tómelo de nuevo.'
      ],
      failed: ['La liste n’a pas pu être lue : rien n’a changé.', 'The list could not be read: nothing changed.',
        'Die Liste konnte nicht gelesen werden: nichts wurde geändert.',
        'No se ha podido leer la lista: nada ha cambiado.'
      ]
    }
  },
  world: {
    name: ['Synoptique monde (GFS)', 'World synoptic (GFS)', 'Welt-Synoptik (GFS)', 'Sinóptico mundial (GFS)'],
    none: ['Aucun synoptique sur ce poste', 'No synoptic on this workstation', 'Keine Synoptik auf diesem Rechner',
      'Ningún sinóptico en este puesto'
    ],
    run: ['run {r}', 'run {r}', 'Lauf {r}', 'pasada {r}'],
    steps: ['{n} étapes', '{n} steps', '{n} Schritte', '{n} pasos'],
    age: ['construit il y a {n} h', 'built {n} h ago', 'vor {n} Std. erstellt', 'construido hace {n} h'],
    ageNow: ['construit à l’instant', 'built just now', 'gerade erstellt', 'construido ahora'],
    state: {
      ok: ['À jour', 'Up to date', 'Aktuell', 'Al día'],
      old: ['Plus de 12 h', 'Over 12 h old', 'Über 12 Std. alt', 'Más de 12 h'],
      absent: ['Absent du poste', 'Not on this workstation', 'Nicht auf diesem Rechner', 'Ausente del puesto']
    },
    hint: [
      'Prévision synoptique mondiale (NOAA GFS 1°, maille de 5°, jusqu’à +72 h) pour la couche mondiale de la carte Atmosphère. Source : NOAA GFS par NOMADS, sans clé (domaine public).',
      'World synoptic forecast (NOAA GFS 1°, 5° mesh, up to +72 h) for the world layer of the Atmosphere map. Source: NOAA GFS through NOMADS, no key (public domain).',
      'Synoptische Weltvorhersage (NOAA GFS 1°, 5°-Gitter, bis +72 Std.) für die Weltebene der Atmosphärenkarte. Quelle: NOAA GFS über NOMADS, ohne Schlüssel (gemeinfrei).',
      'Previsión sinóptica mundial (NOAA GFS 1°, malla de 5°, hasta +72 h) para la capa mundial del mapa de Atmósfera. Fuente: NOAA GFS por NOMADS, sin clave (dominio público).'
    ],
    local: [
      'Publiée localement, sur ce poste (data/weather/world/) : jamais synchronisée ni commitée. Première construction : environ 2 minutes ; si le run est déjà là, quelques secondes.',
      'Published locally, on this workstation (data/weather/world/): never synchronised nor committed. First build: about 2 minutes; if the run is already there, a few seconds.',
      'Lokal auf diesem Rechner veröffentlicht (data/weather/world/): nie synchronisiert oder committet. Erster Aufbau: etwa 2 Minuten; ist der Lauf schon da, wenige Sekunden.',
      'Publicado localmente, en este puesto (data/weather/world/): nunca sincronizado ni confirmado. Primera construcción: unos 2 minutos; si la pasada ya está, unos segundos.'
    ],
    build: ['Construire', 'Build', 'Aufbauen', 'Construir'],
    running: ['Construction en cours…', 'Building…', 'Aufbau läuft …', 'Construyendo…'],
    // SOG-0525 : la CAUSE de la dernière lecture ratée (le lanceur la garde), jamais un compte à rebours sans raison
    last: ['Dernière lecture ratée {when} : {why}', 'Last read failed {when}: {why}', 'Letzter Lesevorgang {when} fehlgeschlagen: {why}',
      'Última lectura fallida {when}: {why}'
    ],
    // ALPHA 7 : le code HTTP (un nombre) et l'adresse (l'hôte de la table fermée) restent à l'écran ; la phrase de l'outil va à la console du lanceur
    lastCode: ['(code {s})', '(code {s})', '(Code {s})', '(código {s})'],
    lastAddr: ['Adresse essayée : {a}', 'Address tried: {a}', 'Versuchte Adresse: {a}', 'Dirección probada: {a}'],
    agoMin: ['il y a {n} min', '{n} min ago', 'vor {n} Min.', 'hace {n} min'],
    agoH: ['il y a {n} h', '{n} h ago', 'vor {n} Std.', 'hace {n} h'],
    // 24 déc. 2026 (l'utilisateur : « au plus toutes les 6 h ») : la météo du monde est prise À LA DEMANDE, quand l'écran Météo s'ouvre ; {screen} = le nom du groupe Météo de cette page
    screenName: ['Météo', 'Weather', 'Wetter',
      'Meteo'
    ], // le nom de l'onglet Météo (APP.tabs, frame/app.js) : le cadre n'en donne pas d'accesseur aux modules ; à lire de la navigation dès qu'il en offre un
    demand: ['Téléchargée seule quand l\'écran {screen} s\'ouvre, au plus une fois par 6 h.',
      'Downloaded on its own when the {screen} screen opens, at most once every 6 h.',
      'Wird von selbst geladen, wenn der Bildschirm {screen} geöffnet wird, höchstens alle 6 Std.',
      'Se descarga sola al abrir la pantalla {screen}, como máximo cada 6 h.'
    ],
    gapLine: ['Lecture lancée à {t}. Nouvelle demande possible à {u}.', 'Read started at {t}. A new request is possible at {u}.',
      'Lesevorgang um {t} gestartet. Neue Anfrage ab {u} möglich.', 'Lectura iniciada a las {t}. Nueva solicitud posible a las {u}.'
    ],
    // le compte a rebours ne vient JAMAIS seul : il dit ce qui l'a arme (le depart de la derniere lecture, l'attente de dix minutes entre deux departs), puis ce qui reste
    tooSoon: [
      'Dernière lecture de la NOAA lancée à {t} : attente de dix minutes entre deux départs, une nouvelle demande est possible à {u}.',
      'Last NOAA read started at {t}: ten minutes are kept between two starts, a new request is possible at {u}.',
      'Letzter NOAA-Lesevorgang um {t} gestartet: zwischen zwei Starts liegen zehn Minuten, eine neue Anfrage ist ab {u} möglich.',
      'Última lectura de la NOAA iniciada a las {t}: diez minutos de espera entre dos inicios, una nueva solicitud es posible a las {u}.'
    ],
    done: ['Construit : run {r}, {n} étapes, {s} ({t} s)', 'Built: run {r}, {n} steps, {s} ({t} s)',
      'Aufgebaut: Lauf {r}, {n} Schritte, {s} ({t} s)', 'Construido: pasada {r}, {n} pasos, {s} ({t} s)'
    ],
    kept: ['Le run était déjà publié : réutilisé.', 'The run was already published: reused.',
      'Der Lauf war schon veröffentlicht: wiederverwendet.', 'La pasada ya estaba publicada: reutilizada.'
    ],
    // SOG-0429 : une construction interrompue garde ce qu'elle a lu ; la suivante, du même run, le reprend et le dit
    resumed: ['Reprise : {k} échéances sur {n} déjà là, pas relues.',
      'Resumed: {k} forecast times of {n} were already here, not read again.',
      'Fortgesetzt: {k} von {n} Zeitpunkten waren schon da, nicht erneut gelesen.',
      'Reanudado: {k} de {n} instantes ya estaban, no se leen de nuevo.'
    ],
    partial: ['interrompue : {k} échéances sur {n} gardées, la prochaine construction les reprend',
      'interrupted: {k} forecast times of {n} kept, the next build resumes them',
      'unterbrochen: {k} von {n} Zeitpunkten gespeichert, der nächste Aufbau setzt fort',
      'interrumpida: {k} de {n} instantes guardados, la próxima construcción los reanuda'
    ],
    why: {
      'no-run': ['Aucun run publié ou NOAA injoignable : l’ancienne publication reste.',
        'No run published or NOAA unreachable: the old publication stays.',
        'Kein Lauf veröffentlicht oder NOAA nicht erreichbar: die alte Veröffentlichung bleibt.',
        'Ninguna pasada publicada o NOAA inaccesible: la publicación anterior se queda.'
      ],
      invalid: ['Le dossier produit n’est pas une prévision valide : rien n’a été remplacé.',
        'The produced folder is not a valid forecast: nothing was replaced.',
        'Der erzeugte Ordner ist keine gültige Vorhersage: nichts wurde ersetzt.',
        'La carpeta producida no es una previsión válida: no se reemplazó nada.'
      ],
      timeout: ['Délai dépassé (15 minutes) : l’ancienne publication reste.', 'Time exceeded (15 minutes): the old publication stays.',
        'Zeit überschritten (15 Minuten): die alte Veröffentlichung bleibt.',
        'Tiempo agotado (15 minutos): la publicación anterior se queda.'
      ],
      cancelled: ['Construction arrêtée.', 'Build stopped.', 'Aufbau angehalten.', 'Construcción detenida.'],
      failed: ['La construction a échoué : rien n’a été remplacé.', 'The build failed: nothing was replaced.',
        'Der Aufbau ist fehlgeschlagen: nichts wurde ersetzt.', 'La construcción falló: no se reemplazó nada.'
      ]
    }
  },
  // la ligne « Route (RAD, points FRA) » (route.js, SOG-0125)
  route: {
    name: ['Route (RAD, points FRA)', 'Route (RAD, FRA points)', 'Route (RAD, FRA-Punkte)', 'Ruta (RAD, puntos FRA)'],
    // l'état du RAD de CE poste, lu de la vue route/rad-state du lanceur (les noms des fichiers de data/local/rad/)
    noRad: ['Aucun RAD sur ce poste', 'No RAD on this workstation', 'Kein RAD auf diesem Rechner', 'Ningún RAD en este puesto'],
    notRead: ['État du RAD non lu', 'RAD state not read', 'RAD-Zustand nicht gelesen', 'Estado del RAD sin leer'],
    radCycle: ['RAD du cycle du {d} sur ce poste', 'RAD of the cycle of {d} on this workstation',
      'RAD des Zyklus vom {d} auf diesem Rechner',
      'RAD del ciclo del {d} en este puesto'
    ],
    fraCycle: ['points FRA du {d}', 'FRA points of {d}', 'FRA-Punkte vom {d}', 'puntos FRA del {d}'],
    // la pastille : un classeur d'un cycle avant celui en vigueur est dit périmé, jamais purgé (la prise automatique ou « Importer de Téléchargements » le refait)
    pill: {
      absent: ['Aucun RAD', 'No RAD', 'Kein RAD', 'Ningún RAD'],
      'stale-cycle': ['Périmé', 'Outdated', 'Veraltet', 'Caducado'],
      ok: ['À jour', 'Up to date', 'Aktuell', 'Al día']
    },
    hint: [
      'Les classeurs EUROCONTROL de votre dossier Téléchargements (RAD_<cycle>_v….xlsx et eurocontrol-airac-<cycle>-fra-points-….xlsx) sont compilés sur ce poste pour le calcul de route. Un cycle remplace le même cycle ; les autres restent. Vous pouvez aussi les choisir avec « Choisir le fichier… ».',
      'The EUROCONTROL workbooks in your Downloads folder (RAD_<cycle>_v….xlsx and eurocontrol-airac-<cycle>-fra-points-….xlsx) are compiled on this workstation for route calculation. A cycle replaces the same cycle; the others stay. You can also pick them with “Choose the file…”.',
      'Die EUROCONTROL-Arbeitsmappen in Ihrem Download-Ordner (RAD_<cycle>_v….xlsx und eurocontrol-airac-<cycle>-fra-points-….xlsx) werden für die Streckenberechnung auf diesem Rechner kompiliert. Ein Zyklus ersetzt denselben Zyklus; die anderen bleiben. Sie können sie auch mit „Datei wählen…“ auswählen.',
      'Los libros de EUROCONTROL de su carpeta de Descargas (RAD_<cycle>_v….xlsx y eurocontrol-airac-<cycle>-fra-points-….xlsx) se compilan en este puesto para el cálculo de ruta. Un ciclo sustituye al mismo ciclo; los demás se conservan. También puede elegirlos con «Elegir el archivo…».'
    ],
    // où créer le compte (SOG-0237, faits d'AeroDB) : l'inscription est gratuite, sur la page EAD Basic d'EUROCONTROL ; aucun identifiant n'est demandé ni gardé ici
    account: [
      'Compte EUROCONTROL gratuit : inscription sur la page {l}, lien « Registration form (New Users) » ; les accès arrivent par courriel.',
      'Free EUROCONTROL account: register on the {l} page, link “Registration form (New Users)”; the access arrives by e-mail.',
      'Kostenloses EUROCONTROL-Konto: Anmeldung auf der Seite {l}, Link „Registration form (New Users)“; die Zugangsdaten kommen per E-Mail.',
      'Cuenta gratuita de EUROCONTROL: inscripción en la página {l}, enlace «Registration form (New Users)»; los accesos llegan por correo.'
    ],
    accountLink: ['EAD Basic d’EUROCONTROL', 'EUROCONTROL EAD Basic', 'EAD Basic von EUROCONTROL', 'EAD Basic de EUROCONTROL'],
    import: ['Importer de Téléchargements', 'Import from Downloads', 'Aus Downloads importieren', 'Importar de Descargas'],
    planning: ['Recherche des classeurs dans Téléchargements…', 'Looking for workbooks in Downloads…',
      'Arbeitsmappen im Download-Ordner werden gesucht …', 'Buscando libros en Descargas…'
    ],
    running: ['Import en cours…', 'Importing…', 'Import läuft …', 'Importando…'],
    ask: ['Importer {n} de Téléchargements sur ce poste ?', 'Import {n} from Downloads on this workstation?',
      '{n} aus Downloads auf diesen Rechner importieren?', '¿Importar {n} de Descargas en este puesto?'
    ],
    go: ['Importer', 'Import', 'Importieren', 'Importar'],
    cancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar'],
    kind: {
      rad: ['RAD', 'RAD', 'RAD', 'RAD'],
      fra: ['Points FRA', 'FRA points', 'FRA-Punkte', 'Puntos FRA']
    },
    cycleOf: ['cycle du {d}', 'cycle of {d}', 'Zyklus vom {d}', 'ciclo del {d}'],
    none: [
      'Aucun classeur RAD ni points FRA dans Téléchargements : déposez-les (RAD_<cycle>_v….xlsx, eurocontrol-airac-<cycle>-fra-points-….xlsx) puis recommencez.',
      'No RAD or FRA points workbook in Downloads: drop them there (RAD_<cycle>_v….xlsx, eurocontrol-airac-<cycle>-fra-points-….xlsx) and start again.',
      'Keine RAD- oder FRA-Punkte-Arbeitsmappe im Download-Ordner: dort ablegen (RAD_<cycle>_v….xlsx, eurocontrol-airac-<cycle>-fra-points-….xlsx) und neu starten.',
      'Ningún libro de RAD ni de puntos FRA en Descargas: déjelos allí (RAD_<cycle>_v….xlsx, eurocontrol-airac-<cycle>-fra-points-….xlsx) y vuelva a empezar.'
    ],
    failed: ['Rien n’a été importé', 'Nothing was imported', 'Es wurde nichts importiert', 'No se importó nada'],
    cancelled: ['Import arrêté', 'Import stopped', 'Import angehalten', 'Importación detenida'],
    notShown: ['Aucun classeur choisi : refaites la recherche', 'No workbook chosen: search again',
      'Keine Arbeitsmappe gewählt: erneut suchen', 'Ningún libro elegido: busque de nuevo'
    ],
    done: ['Importé : {w}', 'Imported: {w}', 'Importiert: {w}', 'Importado: {w}'],
    partial: ['Importé en partie : {w} ; {n} refusé(s)', 'Partly imported: {w}; {n} refused', 'Teilweise importiert: {w}; {n} abgelehnt',
      'Importado en parte: {w}; {n} rechazado(s)'
    ],
    takenRad: ['RAD du {d}', 'RAD of {d}', 'RAD vom {d}', 'RAD del {d}'],
    takenFra: ['points FRA du {d}', 'FRA points of {d}', 'FRA-Punkte vom {d}', 'puntos FRA del {d}'],
    present: ['Présents sur ce poste : {w}', 'Present on this workstation: {w}', 'Auf diesem Rechner vorhanden: {w}',
      'Presentes en este puesto: {w}'
    ],
    presentRad: ['RAD : {d}', 'RAD: {d}', 'RAD: {d}', 'RAD: {d}'],
    presentFra: ['points FRA : {d}', 'FRA points: {d}', 'FRA-Punkte: {d}', 'puntos FRA: {d}'],
    // les lignes FRA dont l'horaire n'est pas lu, sous « Présents sur ce poste » (SOG-0532, mots de l'ergonome du 21/12) : singulier, pluriel (plural.js) ;
    // la fin « Signalez-le par « {bouton} », en haut de l'écran. » est la fin commune (state.js unknownEnd, l'ergonome, 1er janv. 2027), jamais écrite ici
    fraUnread: [
      ['FRA : {n} ligne dont l’horaire n’est pas lu ; elle ne sert pas aux routes proposées.',
        'FRA: {n} line whose hours are not read; it is not used for the proposed routes.',
        'FRA: {n} Zeile, deren Zeiten nicht gelesen sind; sie wird für die vorgeschlagenen Routen nicht verwendet.',
        'FRA: {n} línea cuyo horario no se ha leído; no se usa en las rutas propuestas.'
      ],
      ['FRA : {n} lignes dont l’horaire n’est pas lu ; elles ne servent pas aux routes proposées.',
        'FRA: {n} lines whose hours are not read; they are not used for the proposed routes.',
        'FRA: {n} Zeilen, deren Zeiten nicht gelesen sind; sie werden für die vorgeschlagenen Routen nicht verwendet.',
        'FRA: {n} líneas cuyo horario no se ha leído; no se usan en las rutas propuestas.'
      ]
    ],
    // le motif FERMÉ de la fin d'un import (le lanceur donne le code, l'écran a les mots ; jamais son texte)
    failWhy: {
      'no-fra': ['Aucun point FRA d’EUROCONTROL n’est importé sur ce poste : importer d’abord les points FRA.',
        'No EUROCONTROL FRA points are imported on this workstation: import the FRA points first.',
        'Auf diesem Rechner sind keine FRA-Punkte von EUROCONTROL importiert: zuerst die FRA-Punkte importieren.',
        'No hay puntos FRA de EUROCONTROL importados en este equipo: importe primero los puntos FRA.'
      ]
    },
    failedBook: ['{n} : {w}', '{n}: {w}', '{n}: {w}', '{n}: {w}'],
    why: {
      changed: ['le fichier a changé depuis la recherche', 'the file changed since the search',
        'die Datei hat sich seit der Suche geändert', 'el archivo cambió desde la búsqueda'
      ],
      'not-found': ['le fichier n’est plus dans Téléchargements', 'the file is no longer in Downloads',
        'die Datei ist nicht mehr im Download-Ordner', 'el archivo ya no está en Descargas'
      ],
      'too-large': ['fichier trop gros', 'file too large', 'Datei zu groß', 'archivo demasiado grande'],
      unknown: ['classeur illisible', 'unreadable workbook', 'Arbeitsmappe nicht lesbar', 'libro ilegible']
    }
  },
  // la ligne sous chaque source ; texte de shared/maintenance_page.js (data-personal), à garder identique
  personalLine: {
    licence: ['Licence d’usage personnel.', 'Personal-use licence.', 'Lizenz zur persönlichen Nutzung.', 'Licencia de uso personal.'],
    xplane: ['Données du simulateur, usage personnel : lues sur ce poste seulement.',
      'Simulator data, personal use: read on this workstation only.',
      'Simulatordaten, persönliche Nutzung: nur auf diesem Rechner gelesen.',
      'Datos del simulador, uso personal: se leen solo en este puesto.'
    ]
  },
  // sous une source cochée : elle est retenue sur ce poste et partira à chaque Construire / Télécharger tant qu'on ne la décoche pas (SOG-0079)
  personalKept: ['Mémorisé : retrouvée cochée à chaque ouverture, envoyée à chaque construction',
    'Remembered: found ticked at each opening, sent with every build',
    'Gemerkt: bei jedem Öffnen angekreuzt, bei jedem Aufbau gesendet',
    'Recordado: se encuentra marcada en cada apertura, se envía en cada construcción'
  ],
  build: ['Construire', 'Build', 'Aufbauen', 'Construir'],
  download: ['Télécharger', 'Download', 'Herunterladen', 'Descargar'],
  purge: ['Purger', 'Purge', 'Bereinigen', 'Purgar'],
  stop: ['Arrêter', 'Stop', 'Anhalten', 'Detener'],
  stopping: ['Arrêt en cours…', 'Stopping…', 'Wird angehalten…', 'Deteniendo…'],
  // SOG-0843 (condition de l'ergonome pour le train du 9 déc.) : sous « Arrêter », pendant la phase des cartes seulement (l'index des cartes à la fin de « Construire », ou la lecture lancée
  // seule) ; la phrase nomme « Reprendre la lecture » de la ligne « Cartes du poste » (l'ergonome, 9 déc.) ; français seul, en, de et es reprennent le français (dette SOG-0680)
  chartsStop: [
    'Arrêter maintenant : les cartes déjà lues sont gardées ; « Reprendre la lecture » continuera où elle s’est arrêtée. Les procédures restent construites.',
    'Stop now: the charts already read are kept; “Resume reading” will carry on where it stopped. The procedures stay built.',
    'Jetzt anhalten: Die schon gelesenen Karten bleiben erhalten; „Lesen fortsetzen“ macht dort weiter, wo angehalten wurde. Die Verfahren bleiben aufgebaut.',
    'Detener ahora: las cartas ya leídas se conservan; «Reanudar la lectura» continuará donde se detuvo. Los procedimientos siguen construidos.'
  ],
  // SOG-0843 (les mots de l'ergonome du 9 déc. 2026, ligne « Cartes du poste » du panneau Procédures : l'état des cartes de CE poste, lu sans lire de PDF) ; quatre
  // langues depuis le 17 déc. 2026. `partial` : lues en partie sans arrêt (des cartes arrivées depuis), dire ce qui reste sans supposer pourquoi (l'ergonome, 9 déc.).
  chartsLine: {
    none: ['Cartes du poste : pas encore téléchargées.', 'Charts of this workstation: not downloaded yet.',
      'Karten dieses Rechners: noch nicht heruntergeladen.',
      'Cartas de este equipo: aún no descargadas.'
    ],
    unread: ['Cartes du poste : pas encore lues. La première lecture est longue : vous pouvez l’arrêter et la reprendre.',
      'Charts of this workstation: not read yet. The first reading is long: you can stop it and resume it.',
      'Karten dieses Rechners: noch nicht gelesen. Das erste Lesen dauert lange: Sie können es anhalten und fortsetzen.',
      'Cartas de este equipo: aún sin leer. La primera lectura es larga: puede detenerla y reanudarla.'
    ],
    // SOG-0863 (les mots de l'ergonome, 9 déc. 2026) : le lecteur des cartes a changé depuis la dernière lecture : les cartes lues restent servies (titres, calage, superposition) et sont à relire
    stale: [
      'Cartes du poste : {n} carte(s) à relire, le lecteur a changé. Elles restent affichées et sont relues quand vous les rouvrez.',
      'Charts of this workstation: {n} chart(s) to read again, the reader has changed. They stay displayed and are read again when you reopen them.',
      'Karten dieses Rechners: {n} Karte(n) neu zu lesen, der Leser hat sich geändert. Sie bleiben angezeigt und werden neu gelesen, wenn Sie sie wieder öffnen.',
      'Cartas de este equipo: {n} carta(s) por releer, el lector ha cambiado. Siguen mostrándose y se releen cuando las vuelva a abrir.'
    ],
    // l'ergonome (20 déc. 2026) : la relecture de fond lancée par le lanceur est tombée en panne ; {c} : la cause, dite par `cause` ci-dessous (des codes du lanceur, jamais un texte)
    failed: ['Cartes du poste : lecture en tâche de fond échouée, {c}. Les cartes déjà lues sont gardées.',
      'Charts of this workstation: background reading failed, {c}. The charts already read are kept.',
      'Karten dieses Rechners: Lesen im Hintergrund fehlgeschlagen, {c}. Die bereits gelesenen Karten bleiben erhalten.',
      'Cartas de este equipo: lectura en segundo plano fallida, {c}. Las cartas ya leídas se conservan.'
    ],
    // les causes connues d'une relecture en panne (les codes de base/charts-build : `cause` de read-failed, ou `reason`) ; l'imprévu dit zoneError.unknown (« cause inconnue »)
    cause: {
      disk: ['écriture impossible (disque plein ?)', 'could not write (disk full?)', 'Schreiben nicht möglich (Datenträger voll?)',
        'no se pudo escribir (¿disco lleno?)'
      ],
      'reader-not-started': ['le lecteur de cartes n’a pas démarré', 'the chart reader did not start',
        'der Kartenleser ist nicht gestartet', 'el lector de cartas no arrancó'
      ],
      internal: ['erreur interne', 'internal error', 'interner Fehler', 'error interno'],
      'unsafe-folder': ['dossier des cartes non sûr', 'chart folder not safe', 'Kartenordner nicht sicher',
        'carpeta de cartas no segura'
      ],
      'merge-pending': ['une fusion interrompue attend dans data/', 'an interrupted merge waits in data/',
        'eine unterbrochene Zusammenführung wartet in data/', 'una fusión interrumpida espera en data/'
      ]
    },
    // SOG-0929 (lot 4) : la lecture des cartes tourne en tâche de fond après « Construire » ; quatre langues
    queued: ['Cartes du poste : la lecture va démarrer seule, en tâche de fond. Vous pouvez continuer à travailler.',
      'Charts of this workstation: reading will start by itself, in the background. You can keep working.',
      'Karten dieses Rechners: Das Lesen startet von selbst im Hintergrund. Sie können weiterarbeiten.',
      'Cartas de este equipo: la lectura empezará sola, en segundo plano. Puede seguir trabajando.'
    ],
    reading: ['Cartes du poste : lecture en tâche de fond. Elle s’interrompt dès que vous lancez autre chose, et reprend seule.',
      'Charts of this workstation: reading in the background. It pauses as soon as you start something else, and resumes by itself.',
      'Karten dieses Rechners: Lesen im Hintergrund. Es pausiert, sobald Sie etwas anderes starten, und setzt sich von selbst fort.',
      'Cartas de este equipo: lectura en segundo plano. Se detiene en cuanto inicie otra cosa y continúa sola.'
    ],
    readingN: [
      'Cartes du poste : lecture en tâche de fond, étape {a} sur {b} : {r} lue(s) sur {n}. Elle s’interrompt dès que vous lancez autre chose, et reprend seule.',
      'Charts of this workstation: reading in the background, step {a} of {b}: {r} of {n} read. It pauses as soon as you start something else, and resumes by itself.',
      'Karten dieses Rechners: Lesen im Hintergrund, Schritt {a} von {b}: {r} von {n} gelesen. Es pausiert, sobald Sie etwas anderes starten, und setzt sich von selbst fort.',
      'Cartas de este equipo: lectura en segundo plano, paso {a} de {b}: {r} de {n} leídas. Se detiene en cuanto inicie otra cosa y continúa sola.'
    ],
    stopped: ['Cartes du poste : {r} lue(s) sur {n}, lecture arrêtée.', 'Charts of this workstation: {r} of {n} read, reading stopped.',
      'Karten dieses Rechners: {r} von {n} gelesen, Lesen angehalten.', 'Cartas de este equipo: {r} de {n} leídas, lectura detenida.'
    ],
    partial: ['Cartes du poste : {r} lue(s) sur {n}, {m} à lire.', 'Charts of this workstation: {r} of {n} read, {m} to read.',
      'Karten dieses Rechners: {r} von {n} gelesen, {m} noch zu lesen.', 'Cartas de este equipo: {r} de {n} leídas, {m} por leer.'
    ],
    read: ['Cartes du poste : {n} carte(s) lue(s), {k}, cycle {c}{e}', 'Charts of this workstation: {n} chart(s) read, {k}, cycle {c}{e}',
      'Karten dieses Rechners: {n} Karte(n) gelesen, {k}, Zyklus {c}{e}',
      'Cartas de este equipo: {n} carta(s) leída(s), {k}, ciclo {c}{e}'
    ],
    cal: ['dont {k} calée(s)', '{k} of them calibrated', 'davon {k} kalibriert', 'de ellas {k} calibrada(s)'],
    cal0: ['dont aucune calée', 'none of them calibrated', 'keine davon kalibriert', 'ninguna calibrada'],
    end: ['.', '.', '.', '.'],
    old: [' (périmées).', ' (out of date).', ' (veraltet).', ' (caducadas).'],
    old1: [' (périmée).', ' (out of date).', ' (veraltet).', ' (caducada).'],
    // les deux boutons de la ligne (la phrase sous « Arrêter » nomme « Reprendre la lecture » ; L62)
    go: ['Lire les cartes', 'Read the charts', 'Karten lesen', 'Leer las cartas'],
    resume: ['Reprendre la lecture', 'Resume reading', 'Lesen fortsetzen', 'Reanudar la lectura'],
    // la ligne d'un point de la carte des États (la fiche d'un terrain) : ses cartes sont sur le disque, pas encore lues (rien quand elles le sont)
    point: ['{s} · cartes pas encore lues', '{s} · charts not read yet', '{s} · Karten noch nicht gelesen', '{s} · cartas aún sin leer'],
    pointStale: ['{s} · cartes à relire', '{s} · charts to read again', '{s} · Karten neu zu lesen', '{s} · cartas por releer']
  },
  // SOG-0903 (écran A, les mots de l'ergonome, 10 déc. 2026 ; quatre langues) : la ligne « Cartes gardées par le lanceur » sous « Cartes du poste » : l'espace pris, le plafond, le nombre de cartes que la Carte a ouvertes ;
  // « Vider… » (nom accessible « Vider les cartes gardées… ») pose UNE question avec le compte et la taille ; en dépliant la ligne, le plafond (64 à 4 096 Mio)
  chartCache: {
    line: ['Copies temporaires des cartes ouvertes : {u} sur {m} · {n}', 'Temporary copies of opened charts: {u} of {m} · {n}',
      'Temporäre Kopien geöffneter Karten: {u} von {m} · {n}', 'Copias temporales de las cartas abiertas: {u} de {m} · {n}'
    ],
    none: ['Copies temporaires des cartes ouvertes : aucune · plafond {m}', 'Temporary copies of opened charts: none · ceiling {m}',
      'Temporäre Kopien geöffneter Karten: keine · Obergrenze {m}', 'Copias temporales de las cartas abiertas: ninguna · límite {m}'
    ],
    card1: ['{n} copie', '{n} copy', '{n} Kopie', '{n} copia'],
    cards: ['{n} copies', '{n} copies', '{n} Kopien', '{n} copias'],
    clear: ['Vider les copies temporaires…', 'Clear the temporary copies…', 'Temporäre Kopien leeren…', 'Vaciar las copias temporales…'],
    ask: ['Vider les {n} copies temporaires ({s}) ? Les cartes gardées sur ce poste ne sont pas touchées.',
      'Clear the {n} temporary copies ({s})? The charts kept on this computer are not touched.',
      'Die {n} temporären Kopien ({s}) leeren? Die auf diesem Rechner gespeicherten Karten bleiben unberührt.',
      '¿Vaciar las {n} copias temporales ({s})? Las cartas guardadas en este equipo no se tocan.'
    ],
    // une seule copie : la même question au singulier
    ask1: ['Vider la copie temporaire ({s}) ? Les cartes gardées sur ce poste ne sont pas touchées.',
      'Clear the temporary copy ({s})? The charts kept on this computer are not touched.',
      'Die temporäre Kopie ({s}) leeren? Die auf diesem Rechner gespeicherten Karten bleiben unberührt.',
      '¿Vaciar la copia temporal ({s})? Las cartas guardadas en este equipo no se tocan.'
    ],
    ok: ['Vider', 'Clear', 'Leeren', 'Vaciar'],
    lowerAsk: ['Abaisser le plafond à {m} retire environ {r} de copies temporaires.',
      'Lowering the ceiling to {m} removes about {r} of temporary copies.',
      'Das Senken der Obergrenze auf {m} entfernt etwa {r} temporärer Kopien.',
      'Bajar el límite a {m} retira unos {r} de copias temporales.'
    ],
    lowerOk: ['Abaisser', 'Lower', 'Senken', 'Bajar'],
    limit: ['Plafond', 'Ceiling', 'Obergrenze', 'Límite'],
    unit: ['Mio', 'MiB', 'MiB', 'MiB'],
    hint: ['De {a} à {b} Mio. Plafond atteint : la carte ouverte il y a le plus longtemps est retirée la première.',
      'From {a} to {b} MiB. Ceiling reached: the chart opened longest ago is removed first.',
      'Von {a} bis {b} MiB. Obergrenze erreicht: Die am längsten nicht geöffnete Karte wird zuerst entfernt.',
      'De {a} a {b} MiB. Al alcanzar el límite se retira primero la carta abierta hace más tiempo.'
    ]
  },
  // SOG-0889 (b) (les mots de l'ergonome, 10 déc. 2026 ; quatre langues) : la ligne « Tracés relus », sous « Cartes du poste » : trois comptes qui s'excluent, chacun écrit seulement s'il n'est pas nul ; `{k}` : le nombre de terrains
  // relus avec son nom (ou `zero`) ; `stale1` / `stale` : « à relire » au singulier et au pluriel (seul compte en teinte d'avertissement) ; `since` : les terrains relus depuis la dernière lecture des cartes, `sinceUnknown` sans
  // compte (jamais « récente » tout court) ; `link` : le nom court du menu de l'atelier de vérification des cartes (frame/legacy.js), sans chemin de menu dans la phrase
  chartsReview: {
    none: ['Tracés relus : aucun sur ce poste. Ils viennent de votre relecture.',
      'Reviewed tracks: none on this workstation. They come from your review.',
      'Geprüfte Verläufe: keine auf diesem Rechner. Sie stammen aus Ihrer Prüfung.',
      'Trazados revisados: ninguno en este equipo. Vienen de su revisión.'
    ],
    head: ['Tracés relus : {k}', 'Reviewed tracks: {k}', 'Geprüfte Verläufe: {k}', 'Trazados revisados: {k}'],
    zero: ['aucun', 'none', 'keine', 'ninguno'],
    stale1: ['{n} à relire, sa VAC a changé', '{n} to review again, its VAC has changed',
      '{n} erneut zu prüfen, seine VAC hat sich geändert',
      '{n} por revisar de nuevo, su VAC ha cambiado'
    ],
    stale: ['{n} à relire, leur VAC a changé', '{n} to review again, their VAC has changed',
      '{n} erneut zu prüfen, ihre VAC hat sich geändert',
      '{n} por revisar de nuevo, su VAC ha cambiado'
    ],
    notYet: ['{n} pas encore relu(s)', '{n} not reviewed yet', '{n} noch nicht geprüft', '{n} aún sin revisar'],
    since: ['{n} relu(s) depuis la dernière lecture des cartes', '{n} reviewed since the charts were last read',
      '{n} seit dem letzten Lesen der Karten geprüft',
      '{n} revisado(s) desde la última lectura de las cartas'
    ],
    sinceUnknown: ['relecture plus récente que la dernière lecture des cartes', 'review more recent than the last chart read',
      'Prüfung neuer als das letzte Lesen der Karten', 'revisión más reciente que la última lectura de las cartas'
    ],
    link: ['Vérification des cartes', 'Chart review', 'Kartenprüfung', 'Verificación de cartas']
  },
  // raisons du bouton gris, écrites une fois sous le panneau
  greyReason: {
    'no-launcher': ['Il faut le lanceur du poste', 'The workstation launcher is needed', 'Der Starter des Rechners wird benötigt',
      'Hace falta el lanzador del equipo'
    ],
    // le repli sans nom (une opération lancée ailleurs, que l'écran ne sait pas nommer) : « autre » n'y est plus (SOG-0746 amendé : ce peut être la mise à jour qu'on vient de lancer) ; le point final est celui de greyBusyHtml
    busy: ['Une opération est en cours', 'An operation is running', 'Ein Vorgang läuft', 'Hay una operación en curso'],
    // SOG-0666 : la lecture de la NOAA vient de partir (le lanceur tient dix minutes entre deux départs) : la ligne du synoptique dit les heures, ici la raison seule
    gap: ['Une lecture de la NOAA vient de partir : attendez dix minutes', 'A NOAA read has just started: wait ten minutes',
      'Ein NOAA-Lesevorgang ist gerade gestartet: zehn Minuten warten', 'Una lectura de la NOAA acaba de iniciarse: espere diez minutos'
    ],
    'no-zone': ['Aucun pays défini : ajoutez-en un', 'No defined country: add one',
      'Kein festgelegtes Land: fügen Sie eines hinzu', 'Ningún país definido: añada uno'
    ],
    'no-set': ['Rien à mettre à jour : définissez des pays ou cochez des États',
      'Nothing to update: define some countries or tick some States',
      'Nichts zu aktualisieren: Länder festlegen oder Staaten ankreuzen',
      'Nada que actualizar: defina países o marque Estados'
    ],
    'bad-codes': ['types OACI refusés', 'ICAO types refused', 'ICAO-Muster abgelehnt', 'tipos OACI rechazados'],
    'no-state': ['Cochez au moins un État', 'Tick at least one State', 'Mindestens einen Staat ankreuzen', 'Marque al menos un Estado'],
    // le lanceur ne connaît pas le verbe (regen/verbs) : écrit une fois par panneau
    'unknown-verb': ['Le lanceur de ce poste ne connaît pas encore cette opération',
      'This workstation’s launcher does not know this operation yet',
      'Der Starter dieses Rechners kennt diesen Vorgang noch nicht', 'El lanzador de este equipo aún no conoce esta operación'
    ],
    reading: ['Lecture de l’état des zones…', 'Reading the state of the zones…', 'Der Zustand der Zonen wird gelesen…',
      'Leyendo el estado de las zonas…'
    ], // l'état montré est le dernier connu : rien ne part avant la lecture du lanceur (SOG-0511)
    offline: ['Hors ligne', 'Offline', 'Offline', 'Sin conexión']
  },
  // la marche : « 2 zones sur 5 », l’étape, le temps écoulé, une ligne par zone
  runCount: ['{n} sur {m}', '{n} of {m}', '{n} von {m}', '{n} de {m}'],
  elapsed: ['écoulé : {t}', 'elapsed: {t}', 'vergangen: {t}', 'transcurrido: {t}'],
  otherRunning: ['Une autre opération est en cours : {s}', 'Another operation is running: {s}', 'Ein anderer Vorgang läuft: {s}',
    'Hay otra operación en curso: {s}'
  ],
  zoneState: {
    waiting: ['en attente', 'waiting', 'wartet', 'en espera'],
    building: ['construction', 'building', 'wird erstellt', 'construcción'],
    buildingN: ['construction ({n} / {m} sources)', 'building ({n} / {m} sources)', 'wird erstellt ({n} / {m} Quellen)',
      'construcción ({n} / {m} fuentes)'
    ],
    buildingP: ['construction ({n} / {m})', 'building ({n} / {m})', 'wird erstellt ({n} / {m})', 'construcción ({n} / {m})'],
    built: ['construite', 'built', 'erstellt', 'construida'],
    failed: ['échec : {r}', 'failed: {r}', 'fehlgeschlagen: {r}', 'fallo: {r}'],
    stopped: ['à reconstruire', 'to rebuild', 'neu zu bauen',
      'por reconstruir'
    ], // SOG-0837 : la construction s’est arrêtée avant ce pays ; il n’a pas échoué
    cancelled: ['annulée', 'cancelled', 'abgebrochen', 'cancelada']
  },
  // le motif d’un échec de zone (les codes du lanceur)
  zoneError: {
    'browser-failed': ['le navigateur sans fenêtre n’a pas démarré', 'the windowless browser did not start',
      'der Browser ohne Fenster ist nicht gestartet', 'el navegador sin ventana no arrancó'
    ],
    'browser-exited': ['le navigateur sans fenêtre s’est arrêté', 'the windowless browser stopped',
      'der Browser ohne Fenster wurde beendet', 'el navegador sin ventana se detuvo'
    ],
    timeout: ['délai dépassé', 'time limit exceeded', 'Zeitlimit überschritten', 'tiempo agotado'],
    'page-error': ['erreur dans la page de construction', 'error in the build page', 'Fehler in der Aufbauseite',
      'error en la página de construcción'
    ],
    'invalid-output': ['sortie invalide, rien n’a été écrit', 'invalid output, nothing was written',
      'ungültige Ausgabe, nichts wurde geschrieben', 'salida no válida, no se escribió nada'
    ],
    'write-failed': ['écriture impossible (disque plein ?)', 'could not write (disk full?)',
      'Schreiben nicht möglich (Datenträger voll?)', 'no se pudo escribir (¿disco lleno?)'
    ],
    cancelled: ['arrêtée', 'stopped', 'angehalten', 'detenida'],
    unknown: ['cause inconnue', 'unknown cause', 'unbekannte Ursache', 'causa desconocida']
  },
  // la fin : la ligne de résumé (aussi le texte de la notification) et ce qu’il y a à faire
  // SOG-0774 (l'ergonome, 2 déc.) : la fin d'une opération est un ÉVÉNEMENT, l'écran la dessine comme un état : une étiquette au-dessus de la phrase de fin (qui garde ses mots), suivie du moment en gris
  lastOp: {
    label: ['Dernière opération', 'Last operation', 'Letzter Vorgang', 'Última operación'],
    at: ['le {d} à {t}', 'on {d} at {t}', 'am {d} um {t}', 'el {d} a las {t}']
  },
  sumDone: ['Base construite : {built}', 'Base built: {built}', 'Basis erstellt: {built}', 'Base construida: {built}'],
  sumPartial: ['Base construite : {built} ; {failed} en échec ({zones})', 'Base built: {built}; {failed} failed ({zones})',
    'Basis erstellt: {built}; {failed} fehlgeschlagen ({zones})', 'Base construida: {built}; {failed} con fallo ({zones})'
  ],
  sumFailedBare: ['Base non construite.', 'Base not built.', 'Basis nicht erstellt.',
    'Base no construida.'
  ], // rien n'a échoué (ou aucune zone n'est nommée) : jamais « 0 en échec () » (ALPHA 7, l'ergonome, 23 déc. 2026)
  sumFailed: ['Base non construite : {failed} en échec ({zones})', 'Base not built: {failed} failed ({zones})',
    'Basis nicht erstellt: {failed} fehlgeschlagen ({zones})', 'Base no construida: {failed} con fallo ({zones})'
  ],
  sumCancelled: ['Construction arrêtée ; zones déjà construites : {n}', 'Build stopped; zones already built: {n}',
    'Aufbau angehalten; bereits erstellte Zonen: {n}', 'Construcción detenida; zonas ya construidas: {n}'
  ],
  // SOG-0864 (l’ergonome, 9 déc.) : une construction des procédures faite sans la base SIA de son cycle laisse des points en route à placer ; une notification à la fin de « Construire », la phrase d’AeroDB, dite dans les quatre langues (dette SOG-0680 soldée le 24 déc.)
  procNoBase: ['Base du cycle {c} absente : {n} point(s) en route non placé(s). Construisez la base, puis les procédures.',
    'Base of cycle {c} missing: {n} en-route point(s) not placed. Build the base, then the procedures.',
    'Basis des Zyklus {c} fehlt: {n} Streckenpunkt(e) nicht platziert. Bauen Sie die Basis auf, dann die Verfahren.',
    'Falta la base del ciclo {c}: {n} punto(s) en ruta sin ubicar. Construya la base y luego los procedimientos.'
  ],
  // SOG-0866 (l'ergonome, 9 déc. ; dette SOG-0680 soldée le 24 déc.) : à la fin de « Construire » pour Procédures, le résultat de proc/build dit `indexReset` (index illisible refait) et `kept` (terrains d'une autre source, non remplacés par l'eAIP)
  procIndexReset: [
    'L’index des procédures du cycle {c} était illisible : il est refait avec les États de cette construction seulement. Reconstruisez les autres États.',
    'The procedures index of cycle {c} was unreadable: it is rebuilt with the States of this build only. Rebuild the other States.',
    'Der Verfahrensindex des Zyklus {c} war nicht lesbar: Er wird nur mit den Staaten dieses Aufbaus neu erstellt. Bauen Sie die anderen Staaten neu auf.',
    'El índice de procedimientos del ciclo {c} era ilegible: se rehace solo con los Estados de esta construcción. Reconstruya los demás Estados.'
  ],
  // Q-0357 / SOG-0866 (l’ergonome, 10 déc.) : `kept` et `replaced` du résultat de proc/build, dits en quatre langues ; l’allemand écrit le compte après un libellé (aucun pluriel de nom à accorder) ; « le Journal » est celui de l’écran (journal : Journal, Journal, Protokoll, Diario)
  procKept: ['{n} terrain(s) gardé(s) d’une autre source, non remplacé(s) par l’eAIP : voir le Journal.',
    '{n} aerodrome(s) kept from another source, not replaced by the eAIP: see the Journal.',
    'Von einer anderen Quelle beibehaltene, nicht durch das eAIP ersetzte Flugplätze: {n}. Siehe Protokoll.',
    '{n} aeródromo(s) de otra fuente conservado(s), no sustituido(s) por el eAIP: véase el Diario.'
  ],
  // SOG-0895 (l’ergonome, 10 déc.) : la recherche des paquets eAIP dans les dossiers de téléchargement ne regarde que les premières entrées de chaque dossier ; au-delà, elle le dit ({n} : la borne, jamais le vrai nombre d’entrées)
  crowded: [
    'Le dossier « {f} » est trop plein : seules les {n} premières entrées sont regardées. Si un paquet attendu n’est pas vu, retirez des fichiers de ce dossier.',
    'The “{f}” folder is too full: only the first {n} entries are looked at. If an expected package is not seen, remove some files from this folder.',
    'Der Ordner „{f}“ ist zu voll: Es werden nur die ersten {n} Einträge angesehen. Wird ein erwartetes Paket nicht gefunden, entfernen Sie Dateien aus diesem Ordner.',
    'La carpeta «{f}» está demasiado llena: solo se miran las primeras {n} entradas. Si no se ve un paquete esperado, quite archivos de esa carpeta.'
  ],
  // le dossier standard de téléchargement, dit comme le poste l’affiche (le lanceur le connaît sous le nom « Downloads »)
  crowdedDownloads: ['Téléchargements', 'Downloads', 'Downloads', 'Descargas'],
  procReplaced: ['{n} terrain(s) d’une autre source remplacé(s) par l’eAIP, plus récent : voir le Journal.',
    '{n} aerodrome(s) from another source replaced by the more recent eAIP: see the Journal.',
    'Durch das neuere eAIP ersetzte Flugplätze einer anderen Quelle: {n}. Siehe Protokoll.',
    '{n} aeródromo(s) de otra fuente sustituido(s) por el eAIP, más reciente: véase el Diario.'
  ],
  // SOG-0948 (l'ergonome, 18 déc.) : « Construire » et « Télécharger » demandent au SIA l'index des cartes VAC du cycle (une fois) ; hors ligne, le travail finit et le dit
  procVacIndex: [
    'L’index des cartes VAC du SIA n’a pas pu être lu. Les terrains dont la VAC n’est pas sur ce poste n’ont pas de ligne VAC. Refaites l’opération plus tard.',
    'The index of the SIA VAC charts could not be read. Aerodromes whose VAC is not on this workstation have no VAC line. Repeat the operation later.',
    'Der Index der SIA-VAC-Karten konnte nicht gelesen werden. Flugplätze, deren VAC nicht auf diesem Arbeitsplatz liegt, haben keine VAC-Zeile. Wiederholen Sie den Vorgang später.',
    'No se pudo leer el índice de las cartas VAC del SIA. Los aeródromos cuya VAC no está en este puesto no tienen línea VAC. Repita la operación más tarde.'
  ],
  // SOG-0951 (les mots de l'ergonome, 18 déc.) : la ligne du jeu des points VFR quand le dernier téléchargement des VAC s'est arrêté en route, et la ligne grise du geste pour reprendre ({b} : le libellé du bouton de téléchargement)
  vfrPass: {
    stopped: ['téléchargement arrêté : {d} sur {n} cartes', 'download stopped: {d} of {n} charts',
      'Herunterladen angehalten: {d} von {n} Karten', 'descarga detenida: {d} de {n} cartas'
    ],
    interrupted: ['téléchargement interrompu : {d} sur {n} cartes', 'download interrupted: {d} of {n} charts',
      'Herunterladen unterbrochen: {d} von {n} Karten',
      'descarga interrumpida: {d} de {n} cartas'
    ],
    hint: ['Les cartes déjà téléchargées sont gardées ; « {b} » ne reprend que les autres.',
      'The charts already downloaded are kept; “{b}” only fetches the others.',
      'Die bereits heruntergeladenen Karten bleiben erhalten; „{b}“ holt nur die übrigen.',
      'Las cartas ya descargadas se conservan; «{b}» solo trae las demás.'
    ]
  },
  // SOG-0909 (l'ergonome, 10 déc.) : la construction reste sans réseau ; quand elle ne pose aucune VAC, le résultat le dit (quatre langues)
  procNoVac: ['Aucune VAC posée : atlas du cycle absent de ce poste.',
    'No VAC put: the atlas of the cycle is absent from this workstation.',
    'Keine VAC gesetzt: Atlas des Zyklus auf diesem Arbeitsplatz nicht vorhanden.',
    'Ninguna VAC puesta: atlas del ciclo ausente de este puesto.'
  ],
  // SOG-0837 : une erreur qui arrête TOUTE la construction se dit une fois, en tête ; les pays que la construction n’a pas atteints n’ont pas échoué (leur ligne : « à reconstruire »)
  sumStopped: [
    'Construction arrêtée : {why}. Pays déjà construits : {n} ; les autres restent à reconstruire.',
    'Build stopped: {why}. Countries already built: {n}; the others stay to rebuild.',
    'Aufbau angehalten: {why}. Bereits erstellte Länder: {n}; die übrigen bleiben neu zu bauen.',
    'Construcción detenida: {why}. Países ya construidos: {n}; los demás quedan por reconstruir.'
  ],
  sumInterrupted: ['Construction interrompue (le lanceur s’est arrêté) ; zones déjà construites : {n}',
    'Build interrupted (the launcher stopped); zones already built: {n}',
    'Aufbau unterbrochen (der Starter wurde beendet); bereits erstellte Zonen: {n}',
    'Construcción interrumpida (el lanzador se detuvo); zonas ya construidas: {n}'
  ],
  sumNoBrowser: ['Ni Edge ni Chrome n’ont été trouvés sur ce poste : installez l’un des deux.',
    'Neither Edge nor Chrome was found on this workstation: install one of them.',
    'Auf diesem Rechner wurden weder Edge noch Chrome gefunden: installieren Sie einen der beiden.',
    'No se encontró Edge ni Chrome en este equipo: instale uno de los dos.'
  ],
  // un lanceur plus ancien peut encore répondre « xplane-in-page » : la phrase ne demande rien (aucune case à décocher), elle dit ce qu'est X-Plane ici
  sumXplane: ['X-Plane est lu sur ce poste seulement : il n’entre pas dans cette construction.',
    'X-Plane is read on this workstation only: it does not enter this build.',
    'X-Plane wird nur auf diesem Rechner gelesen: Er geht nicht in diesen Aufbau ein.',
    'X-Plane se lee solo en este puesto: no entra en esta construcción.'
  ],
  advice: {
    partial: [
      'Les zones construites sont gardées ; relancez pour retenter les autres (le motif est écrit à chaque ligne).',
      'The zones built are kept; start again to retry the others (the reason is written on each line).',
      'Die erstellten Zonen bleiben erhalten; starten Sie neu, um die übrigen zu wiederholen (der Grund steht in jeder Zeile).',
      'Las zonas construidas se conservan; vuelva a empezar para reintentar las demás (el motivo está en cada línea).'
    ],
    failed: ['Aucune zone n’a été construite : lisez le motif de chaque ligne, puis relancez.',
      'No zone was built: read the reason on each line, then start again.',
      'Keine Zone wurde erstellt: Lesen Sie den Grund in jeder Zeile und starten Sie neu.',
      'No se construyó ninguna zona: lea el motivo de cada línea y vuelva a empezar.'
    ],
    cancelled: ['Les zones déjà construites sont gardées ; relancez pour construire les autres.',
      'The zones already built are kept; start again to build the others.',
      'Bereits erstellte Zonen bleiben erhalten; starten Sie neu, um die übrigen zu erstellen.',
      'Las zonas ya construidas se conservan; vuelva a empezar para construir las demás.'
    ],
    interrupted: ['Relancez la construction : les zones déjà construites sont gardées.',
      'Start the build again: the zones already built are kept.',
      'Starten Sie den Aufbau neu: bereits erstellte Zonen bleiben erhalten.',
      'Vuelva a lanzar la construcción: las zonas ya construidas se conservan.'
    ]
  },
  // un départ refusé par le lanceur
  refusedWhy: ['Le lanceur dit : {m}', 'The launcher says: {m}', 'Der Starter meldet: {m}', 'El lanzador dice: {m}'],
  // une sélection de plus de 60 zones : des constructions de 60 au plus, l'une après l'autre (SOG-0144)
  chunk: ['Tranche {i} sur {n} ({z} au plus par construction)', 'Part {i} of {n} (at most {z} per run)',
    'Teil {i} von {n} (höchstens {z} je Lauf)', 'Parte {i} de {n} (como máximo {z} por ejecución)'
  ],
  chunksAsk: ['{n} zones en {k} constructions de {z} au plus, l’une après l’autre.',
    '{n} zones in {k} runs of at most {z}, one after the other.', '{n} Zonen in {k} Läufen zu höchstens {z}, nacheinander.',
    '{n} zonas en {k} ejecuciones de {z} como máximo, una tras otra.'
  ],
  // la purge de plus de 60 zones : une tranche à la fois (le plan de chacune), une seule question qui les somme (SOG-0071 temps 3)
  chunkPurge: ['Tranche {i} sur {n} ({z} au plus par purge)', 'Part {i} of {n} (at most {z} per purge)',
    'Teil {i} von {n} (höchstens {z} je Bereinigung)',
    'Parte {i} de {n} (como máximo {z} por purga)'
  ],
  purgeChunksAsk: ['{n} zones en {k} purges de {z} au plus, l’une après l’autre.',
    '{n} zones in {k} purges of at most {z}, one after the other.',
    '{n} Zonen in {k} Bereinigungen zu höchstens {z}, nacheinander.', '{n} zonas en {k} purgas de {z} como máximo, una tras otra.'
  ],
  refused: {
    busy: ['Une autre opération est en cours', 'Another operation is running', 'Ein anderer Vorgang läuft',
      'Hay otra operación en curso'
    ],
    updating: ['Mise à jour de la suite en cours : réessayez après le redémarrage du lanceur',
      'Suite update under way: try again after the launcher restarts',
      'Aktualisierung der Suite läuft: versuchen Sie es nach dem Neustart des Starters erneut',
      'Actualización de la suite en curso: vuelva a intentarlo tras el reinicio del lanzador'
    ],
    // SOG-0833 (l’ergonome, 9 déc.) : le miroir de « Cette page est plus ancienne que le lanceur » ; une mise à jour de la suite a remplacé les fichiers pendant que le lanceur tournait
    'code-changed': ['Le lanceur de ce poste est plus ancien que ses fichiers sur le disque : relancez-le, puis recommencez.',
      'This workstation’s launcher is older than its files on the disk: restart it, then start again.',
      'Der Starter dieses Rechners ist älter als seine Dateien auf dem Datenträger: starten Sie ihn neu und beginnen Sie dann erneut.',
      'El lanzador de este equipo es más antiguo que sus archivos en el disco: reinícielo y vuelva a empezar.'
    ],
    tooSoon: ['Réessayez dans {n} s', 'Try again in {n} s', 'Versuchen Sie es in {n} s erneut', 'Vuelva a intentarlo en {n} s'],
    'unknown-route': ['Le lanceur de ce poste ne connaît pas encore cette opération : relancez-le à jour.',
      'This workstation’s launcher does not know this operation yet: restart it up to date.',
      'Der Starter dieses Rechners kennt diesen Vorgang noch nicht: starten Sie ihn aktualisiert neu.',
      'El lanzador de este equipo aún no conoce esta operación: reinícielo actualizado.'
    ],
    'bad-args': ['Le lanceur a refusé la demande (arguments invalides).', 'The launcher refused the request (invalid arguments).',
      'Der Starter hat die Anfrage abgelehnt (ungültige Argumente).', 'El lanzador rechazó la solicitud (argumentos no válidos).'
    ],
    // la phrase d'un départ sans réponse est celle du cadre (ctx.launcher.state, dite par withSaid) : sans elle, celle-ci reste neutre (SOG-0929)
    offline: ['L’opération n’a pas pu partir.', 'The operation could not start.', 'Der Vorgang konnte nicht gestartet werden.',
      'La operación no pudo iniciarse.'
    ],
    refused: ['Le lanceur n’accepte pas cette opération.', 'The launcher does not accept this operation.',
      'Der Starter akzeptiert diesen Vorgang nicht.', 'El lanzador no acepta esta operación.'
    ],
    failed: ['Le lanceur n’a pas pu démarrer l’opération.', 'The launcher could not start the operation.',
      'Der Starter konnte den Vorgang nicht starten.', 'El lanzador no pudo iniciar la operación.'
    ]
  },
  // télécharger les sources (base/fetch) : une ligne par zone, puis par source, la fin
  fetchState: {
    waiting: ['en attente', 'waiting', 'wartet', 'en espera'],
    fetching: ['téléchargement', 'downloading', 'wird heruntergeladen', 'descarga'],
    fetchingN: ['téléchargement ({n} / {m} sources)', 'downloading ({n} / {m} sources)', 'wird heruntergeladen ({n} / {m} Quellen)',
      'descarga ({n} / {m} fuentes)'
    ],
    fetchingP: ['téléchargement ({n} / {m})', 'downloading ({n} / {m})', 'wird heruntergeladen ({n} / {m})', 'descarga ({n} / {m})'],
    done: ['terminée', 'done', 'abgeschlossen', 'terminada'],
    failed: ['échec : {r}', 'failed: {r}', 'fehlgeschlagen: {r}', 'fallo: {r}'],
    cancelled: ['annulée', 'cancelled', 'abgebrochen', 'cancelada']
  },
  // la ligne d’une source dans la marche et à la fin
  sourceState: {
    downloaded: ['téléchargée : {n}', 'downloaded: {n}', 'heruntergeladen: {n}', 'descargada: {n}'],
    downloadedNo: ['téléchargée', 'downloaded', 'heruntergeladen', 'descargada'],
    unchanged: ['inchangée', 'unchanged', 'unverändert', 'sin cambios'],
    failed: ['échec : {r}', 'failed: {r}', 'fehlgeschlagen: {r}', 'fallo: {r}'],
    skipped: ['ignorée', 'skipped', 'übersprungen', 'omitida'],
    skippedPersonal: ['ignorée : licence non déclarée', 'skipped: licence not declared', 'übersprungen: Lizenz nicht erklärt',
      'omitida: licencia no declarada'
    ],
    skippedAbsent: ['ignorée : pas d’export openAIP pour ce pays', 'skipped: no openAIP export for this country',
      'übersprungen: kein openAIP-Export für dieses Land', 'omitida: no hay exportación de openAIP para este país'
    ],
    manual: ['manuelle, à déposer à la main', 'manual, to be dropped in by hand', 'manuell, von Hand abzulegen',
      'manual, para depositar a mano'
    ]
  },
  // le motif d’un échec de source (les codes du lanceur)
  fetchError: {
    // network, offline et parse (« pas de réseau », « le site ne répond pas », « fichier illisible ») : les fragments de cause du cadre, UNE copie (frame/lib/job_cause_words.js, JobCauseWords.reason), lus par fetchWhy (panels.js)
    hostDown: ['{h} ne répond pas', '{h} does not answer', '{h} antwortet nicht', '{h} no responde'],
    http: ['réponse HTTP', 'HTTP answer', 'HTTP-Antwort', 'respuesta HTTP'],
    httpN: ['HTTP {s}', 'HTTP {s}', 'HTTP {s}', 'HTTP {s}'],
    // la source qui a refusé ou échoué, nommée (SOG-0180 : « États-Unis : FAA : téléchargement refusé (403) »)
    refused: ['{src} : téléchargement refusé ({s})', '{src}: download refused ({s})', '{src}: Download abgelehnt ({s})',
      '{src}: descarga rechazada ({s})'
    ],
    srcWhy: ['{src} : {r}', '{src}: {r}', '{src}: {r}', '{src}: {r}'],
    failed: ['a échoué', 'failed', 'fehlgeschlagen', 'falló'],
    personal: ['licence non déclarée', 'licence not declared', 'Lizenz nicht erklärt', 'licencia no declarada'],
    manual: ['source manuelle', 'manual source', 'manuelle Quelle', 'fuente manual'],
    unknown: ['cause inconnue', 'unknown cause', 'unbekannte Ursache', 'causa desconocida']
  },
  // la fin d’un téléchargement : « Téléchargé : 3 zones changées, 1 inchangée ; 2 échecs » (chaque part au singulier ou au pluriel)
  fetchSum: ['Téléchargé : {c}, {u} ; {f}', 'Downloaded: {c}, {u}; {f}', 'Heruntergeladen: {c}, {u}; {f}', 'Descargado: {c}, {u}; {f}'],
  fetchSumStopped: ['Téléchargement arrêté : {c}, {u} ; {f}', 'Download stopped: {c}, {u}; {f}',
    'Herunterladen angehalten: {c}, {u}; {f}', 'Descarga detenida: {c}, {u}; {f}'
  ],
  fetchSumInterrupted: ['Téléchargement interrompu (le lanceur s’est arrêté)', 'Download interrupted (the launcher stopped)',
    'Herunterladen unterbrochen (der Starter wurde beendet)', 'Descarga interrumpida (el lanzador se detuvo)'
  ],
  fetchNothing: ['Rien à télécharger pour ces zones', 'Nothing to download for these zones',
    'Für diese Zonen gibt es nichts herunterzuladen',
    'Nada que descargar para estas zonas'
  ],
  fetchChanged: [
    ['{n} zone changée', '{n} zone changed', '{n} Zone geändert', '{n} zona cambiada'],
    ['{n} zones changées', '{n} zones changed', '{n} Zonen geändert', '{n} zonas cambiadas']
  ],
  fetchSame: [
    ['{n} inchangée', '{n} unchanged', '{n} unverändert', '{n} sin cambios'],
    ['{n} inchangées', '{n} unchanged', '{n} unverändert', '{n} sin cambios']
  ],
  fetchFails: [
    ['{n} échec', '{n} failure', '{n} Fehler', '{n} fallo'],
    ['{n} échecs', '{n} failures', '{n} Fehler', '{n} fallos']
  ],
  fetchOutside: [
    ['{n} fichier de sources modifié, hors des données synchronisées', '{n} source file changed, outside the synchronised data',
      '{n} Quelldatei geändert, außerhalb der synchronisierten Daten',
      '{n} archivo de fuentes modificado, fuera de los datos sincronizados'
    ],
    ['{n} fichiers de sources modifiés, hors des données synchronisées', '{n} source files changed, outside the synchronised data',
      '{n} Quelldateien geändert, außerhalb der synchronisierten Daten',
      '{n} archivos de fuentes modificados, fuera de los datos sincronizados'
    ]
  ],
  fetchManual: ['Sources manuelles, à déposer à la main :', 'Manual sources, to be dropped in by hand:',
    'Manuelle Quellen, von Hand abzulegen:',
    'Fuentes manuales, para depositar a mano:'
  ],
  // purger les sources (base/purge) : la ligne d’une zone, la question, la fin
  purgeState: {
    waiting: ['en attente', 'waiting', 'wartet', 'en espera'],
    purging: ['purge', 'purging', 'wird bereinigt', 'purga'],
    done: ['{n}, {s}', '{n}, {s}', '{n}, {s}', '{n}, {s}'],
    failed: ['échec : {r}', 'failed: {r}', 'fehlgeschlagen: {r}', 'fallo: {r}'],
    cancelled: ['annulée', 'cancelled', 'abgebrochen', 'cancelada']
  },
  purgeAsk: ['Purger {n} ({s}) des sources de {z} ?', 'Purge {n} ({s}) from the sources of {z}?',
    '{n} ({s}) aus den Quellen von {z} bereinigen?',
    '¿Purgar {n} ({s}) de las fuentes de {z}?'
  ],
  purgeShared: ['Les fichiers du SIA servent aussi les contours des autres zones à la construction.',
    'The SIA files also serve the outlines of the other zones at build time.',
    'Die SIA-Dateien liefern beim Aufbau auch die Umrisse der anderen Zonen.',
    'Los archivos del SIA sirven también para los contornos de las demás zonas en la construcción.'
  ],
  purgeKept: [
    ['{n} fichier suivi par git est gardé.', '{n} file tracked by git is kept.', '{n} von git verfolgte Datei bleibt erhalten.',
      '{n} archivo seguido por git se conserva.'
    ],
    ['{n} fichiers suivis par git sont gardés.', '{n} files tracked by git are kept.',
      '{n} von git verfolgte Dateien bleiben erhalten.',
      '{n} archivos seguidos por git se conservan.'
    ]
  ],
  // SOG-0941 (les mots de l'ergonome, 17 déc. 2026) : les PDF qu'une purge épargne parce qu'ils portent un verdict ou un calage à la main ; l'unité est le FICHIER, comme la tête
  purgeJudged: [
    ['{n} fichier est gardé : il contient une carte jugée ou calée à la main.',
      '{n} file is kept: it holds a chart judged or calibrated by hand.',
      '{n} Datei bleibt erhalten: Sie enthält eine beurteilte oder von Hand kalibrierte Karte.',
      '{n} archivo se conserva: contiene una carta juzgada o calibrada a mano.'
    ],
    ['{n} fichiers sont gardés : ils contiennent des cartes jugées ou calées à la main.',
      '{n} files are kept: they hold charts judged or calibrated by hand.',
      '{n} Dateien bleiben erhalten: Sie enthalten beurteilte oder von Hand kalibrierte Karten.',
      '{n} archivos se conservan: contienen cartas juzgadas o calibradas a mano.'
    ]
  ],
  // verdicts illisibles : TOUT PDF de carte est gardé, et la phrase ne peut plus dire « jugées » (l'ergonome, 17 déc. 2026) ; à la place de la ligne ordinaire, jamais les deux
  purgeUnread: [
    ['{n} fichier de cartes est gardé : la liste de vos verdicts n’a pas pu être lue. Signalez-le.',
      '{n} chart file is kept: the list of your verdicts could not be read. Report it.',
      '{n} Kartendatei bleibt erhalten: Die Liste Ihrer Urteile konnte nicht gelesen werden. Melden Sie es.',
      '{n} archivo de cartas se conserva: no se ha podido leer la lista de sus veredictos. Comuníquelo.'
    ],
    ['{n} fichiers de cartes sont gardés : la liste de vos verdicts n’a pas pu être lue. Signalez-le.',
      '{n} chart files are kept: the list of your verdicts could not be read. Report it.',
      '{n} Kartendateien bleiben erhalten: Die Liste Ihrer Urteile konnte nicht gelesen werden. Melden Sie es.',
      '{n} archivos de cartas se conservan: no se ha podido leer la lista de sus veredictos. Comuníquelo.'
    ]
  ],
  purgeNothingUnread: ['Rien à purger : les fichiers de cartes sont gardés, la liste de vos verdicts n’a pas pu être lue. Signalez-le.',
    'Nothing to purge: the chart files are kept, the list of your verdicts could not be read. Report it.',
    'Nichts zu bereinigen: Die Kartendateien bleiben erhalten, die Liste Ihrer Urteile konnte nicht gelesen werden. Melden Sie es.',
    'Nada que purgar: los archivos de cartas se conservan, no se ha podido leer la lista de sus veredictos. Comuníquelo.'
  ],
  purgeUnsafe: [
    ['{n} chemin refusé, laissé en place.', '{n} path refused, left in place.', '{n} Pfad abgelehnt, bleibt an Ort und Stelle.',
      '{n} ruta rechazada, dejada en su sitio.'
    ],
    ['{n} chemins refusés, laissés en place.', '{n} paths refused, left in place.', '{n} Pfade abgelehnt, bleiben an Ort und Stelle.',
      '{n} rutas rechazadas, dejadas en su sitio.'
    ]
  ],
  purgeNothing: ['Rien à purger', 'Nothing to purge', 'Nichts zu bereinigen', 'Nada que purgar'],
  purgeDone: ['Purgé : {n}, {s}', 'Purged: {n}, {s}', 'Bereinigt: {n}, {s}', 'Purgado: {n}, {s}'],
  purgePartial: ['Purge partielle : {n}, {s} (voir les zones en échec)', 'Partial purge: {n}, {s} (see the zones that failed)',
    'Teilweise bereinigt: {n}, {s} (siehe die fehlgeschlagenen Zonen)', 'Purga parcial: {n}, {s} (véanse las zonas con fallo)'
  ],
  purgeFailed: ['La purge a échoué : lisez le motif de chaque zone.', 'The purge failed: read the reason on each zone.',
    'Das Bereinigen ist fehlgeschlagen: Lesen Sie den Grund bei jeder Zone.', 'La purga falló: lea el motivo de cada zona.'
  ],
  purgeStopped: ['Purge arrêtée ; déjà retirés : {n}, {s}', 'Purge stopped; already removed: {n}, {s}',
    'Bereinigen angehalten; bereits entfernt: {n}, {s}', 'Purga detenida; ya retirados: {n}, {s}'
  ],
  purgeInterrupted: ['Purge interrompue (le lanceur s’est arrêté)', 'Purge interrupted (the launcher stopped)',
    'Bereinigen unterbrochen (der Starter wurde beendet)', 'Purga interrumpida (el lanzador se detuvo)'
  ],
  // publier la base : le panneau, la question, la fin
  publishTitle: ['Publier la base', 'Publish the base', 'Basis veröffentlichen', 'Publicar la base'],
  publish: ['Publier', 'Publish', 'Veröffentlichen', 'Publicar'],
  // l’état du poste : singulier, pluriel
  pubFiles: [
    ['{n} fichier modifié', '{n} file changed', '{n} Datei geändert', '{n} archivo modificado'],
    ['{n} fichiers modifiés', '{n} files changed', '{n} Dateien geändert', '{n} archivos modificados']
  ],
  pubCommits: [
    ['{n} commit à envoyer', '{n} commit to send', '{n} Commit zu senden', '{n} commit por enviar'],
    ['{n} commits à envoyer', '{n} commits to send', '{n} Commits zu senden', '{n} commits por enviar']
  ],
  pubMerge: ['Une fusion attend dans data/ : la publication la conclut d’abord',
    'A merge is waiting in data/: publishing concludes it first',
    'In data/ wartet eine Zusammenführung: die Veröffentlichung schließt sie zuerst ab',
    'Una fusión espera en data/: la publicación la concluye primero'
  ],
  pubLastSent: ['Dernière publication : {d}', 'Last publication: {d}', 'Letzte Veröffentlichung: {d}', 'Última publicación: {d}'],
  // rien à publier parce que tout est déjà parti (SOG-0230 : « 0 fichiers envoyés » après une construction) : la construction range ses commits sur le poste, le passage de fond du cadre les envoie
  pubClean: ['Tout est déjà publié : les commits de la construction sont partis à {d} (dernière publication), rien de plus à envoyer.',
    'Everything is already published: the build’s commits left at {d} (last publication), nothing more to send.',
    'Alles ist schon veröffentlicht: die Commits des Aufbaus sind um {d} gegangen (letzte Veröffentlichung), nichts weiter zu senden.',
    'Todo está ya publicado: los commits de la construcción salieron a las {d} (última publicación), nada más que enviar.'
  ],
  // une publication dont les commits étaient déjà faits (la construction les a faits) : on dit ce qui est parti, jamais « fichiers commités : 0 » seul
  pubDoneCommits: ['Envoyé : {n} commit(s) déjà fait(s) par la construction. Fichiers reçus : {r}',
    'Sent: {n} commit(s) already made by the build. Files received: {r}',
    'Gesendet: {n} Commit(s), schon vom Aufbau erstellt. Empfangene Dateien: {r}',
    'Enviado: {n} commit(s) ya hecho(s) por la construcción. Archivos recibidos: {r}'
  ],
  pubLastKept: ['Dernier passage : {d} (rien n’a été envoyé)', 'Last pass: {d} (nothing was sent)',
    'Letzter Durchlauf: {d} (nichts wurde gesendet)', 'Último paso: {d} (no se envió nada)'
  ],
  pubReading: ['Lecture de l’état des fichiers du poste…', 'Reading the state of this workstation’s files…',
    'Der Zustand der Dateien des Rechners wird gelesen …', 'Leyendo el estado de los archivos del puesto…'
  ],
  // la cause suit, dite par le cadre (ctx.launcher.state : injoignable, occupé, réponse illisible, refus) : « ne répond pas » n'est jamais écrit ici (SOG-0929)
  pubUnread: ['L’état des fichiers du poste n’a pas pu être lu.', 'The state of this workstation’s files could not be read.',
    'Der Stand der Dateien dieses Rechners konnte nicht gelesen werden.', 'No se pudo leer el estado de los archivos de este equipo.'
  ],
  // sans dépôt des données (le lanceur répond « pas de dépôt ») : pas de bouton, une ligne grise et le lien (l'ergonome, 15 déc. 2026)
  pubNoRepo: ['Aucun dépôt de données rattaché à ce poste : la base reste sur ce poste.',
    'No data repository is attached to this workstation: the base stays on this workstation.',
    'An diesen Rechner ist kein Datenrepository angebunden: die Basis bleibt auf diesem Rechner.',
    'Este equipo no tiene ningún repositorio de datos asociado: la base se queda en este equipo.'
  ],
  pubAttach: ['Rattacher un dépôt', 'Attach a repository', 'Ein Repository anbinden', 'Asociar un repositorio'],
  // les raisons du bouton gris propres à « Publier » (les autres : greyReason)
  pubReason: {
    publishing: ['Une publication est en cours', 'A publication is running', 'Eine Veröffentlichung läuft',
      'Hay una publicación en curso'
    ],
    building: ['Une construction est en cours : publiez quand elle est finie', 'A build is running: publish when it is finished',
      'Ein Aufbau läuft: veröffentlichen Sie, wenn er fertig ist', 'Hay una construcción en curso: publique cuando termine'
    ],
    'no-gesture': ['Le cadre ne sait pas encore publier la base : mettez l’appli à jour',
      'The frame cannot publish the base yet: update the app',
      'Der Rahmen kann die Basis noch nicht veröffentlichen: aktualisieren Sie die App',
      'El marco aún no sabe publicar la base: actualice la aplicación'
    ],
    nothing: ['Rien à publier', 'Nothing to publish', 'Nichts zu veröffentlichen', 'Nada que publicar']
  },
  pubAsk: ['Publier {f} et {c} vers le dépôt des données ?', 'Publish {f} and {c} to the data repository?',
    '{f} und {c} an das Datenrepository veröffentlichen?', '¿Publicar {f} y {c} en el repositorio de datos?'
  ],
  // une seule des deux parts (l'autre vaut 0) : « Publier 1 commit vers le dépôt des données ? »
  pubAskOne: ['Publier {x} vers le dépôt des données ?', 'Publish {x} to the data repository?',
    '{x} an das Datenrepository veröffentlichen?', '¿Publicar {x} en el repositorio de datos?'
  ],
  pubRunning: ['Publication en cours…', 'Publishing…', 'Veröffentlichung läuft…', 'Publicando…'],
  // la fin : une ligne par fait, la première est aussi le début de la notification
  pubDone: ['Envoyé. Fichiers commités : {c} ; fichiers reçus : {r}', 'Sent. Files committed: {c}; files received: {r}',
    'Gesendet. Eingecheckte Dateien: {c}; empfangene Dateien: {r}', 'Enviado. Archivos con commit: {c}; archivos recibidos: {r}'
  ],
  pubLocal: ['Enregistré sur le poste, rien n’a été envoyé. Fichiers commités : {c} ; fichiers reçus : {r}',
    'Saved on this workstation, nothing was sent. Files committed: {c}; files received: {r}',
    'Auf dem Rechner gespeichert, nichts wurde gesendet. Eingecheckte Dateien: {c}; empfangene Dateien: {r}',
    'Guardado en el equipo, no se envió nada. Archivos con commit: {c}; archivos recibidos: {r}'
  ],
  pubNoExchange: [
    'Rien n’est parti : cet appareil ne synchronise pas avec le dépôt des données (Réglages › Usages : plusieurs appareils ou plusieurs utilisateurs ; et le trigramme réglé).',
    'Nothing was sent: this device does not synchronise with the data repository (Settings › Usages: several devices or several users; and the trigram set).',
    'Nichts wurde gesendet: dieses Gerät synchronisiert nicht mit dem Datenrepository (Einstellungen › Nutzungen: mehrere Geräte oder mehrere Nutzer; und das Kürzel eingestellt).',
    'No se envió nada: este dispositivo no se sincroniza con el repositorio de datos (Ajustes › Usos: varios dispositivos o varios usuarios; y el trigrama configurado).'
  ],
  pubHeld: [
    ['{n} fichier de la base gardé sur le poste (construction en cours)', '{n} base file kept on this workstation (build under way)',
      '{n} Datei der Basis auf dem Rechner behalten (Aufbau läuft)',
      '{n} archivo de la base conservado en el equipo (construcción en curso)'
    ],
    ['{n} fichiers de la base gardés sur le poste (construction en cours)', '{n} base files kept on this workstation (build under way)',
      '{n} Dateien der Basis auf dem Rechner behalten (Aufbau läuft)',
      '{n} archivos de la base conservados en el equipo (construcción en curso)'
    ]
  ],
  pubConflicts: [
    ['{n} conflit : voir Réglages › Conflits', '{n} conflict: see Settings › Conflicts',
      '{n} Konflikt: siehe Einstellungen › Konflikte',
      '{n} conflicto: véase Ajustes › Conflictos'
    ],
    ['{n} conflits : voir Réglages › Conflits', '{n} conflicts: see Settings › Conflicts',
      '{n} Konflikte: siehe Einstellungen › Konflikte',
      '{n} conflictos: véase Ajustes › Conflictos'
    ]
  ],
  pubRefused: [
    ['{n} fichier refusé : il n’a pas le format d’un fichier de données', '{n} file refused: it is not in the format of a data file',
      '{n} Datei abgelehnt: sie hat nicht das Format einer Datendatei',
      '{n} archivo rechazado: no tiene el formato de un archivo de datos'
    ],
    ['{n} fichiers refusés : ils n’ont pas le format d’un fichier de données',
      '{n} files refused: they are not in the format of a data file',
      '{n} Dateien abgelehnt: sie haben nicht das Format einer Datendatei',
      '{n} archivos rechazados: no tienen el formato de un archivo de datos'
    ]
  ],
  // la fin d'un import ou d'une publication qui échoue SANS motif connu (l'ergonome, 1er janv. 2027) : le motif connu garde sa phrase, l'inconnu dit celle-ci (state.js unknownEnd)
  unknownEnd: {
    import: ['Rien n’a été importé, et la raison n’est pas connue.', 'Nothing was imported, and the reason is not known.',
      'Es wurde nichts importiert, und der Grund ist nicht bekannt.',
      'No se importó nada y no se conoce el motivo.'
    ],
    publish: ['Rien n’a été publié, et la raison n’est pas connue.', 'Nothing was published, and the reason is not known.',
      'Es wurde nichts veröffentlicht, und der Grund ist nicht bekannt.',
      'No se publicó nada y no se conoce el motivo.'
    ],
    report: ['Signalez-le par « {b} », en haut de l’écran.', 'Report it with “{b}”, at the top of the screen.',
      'Melden Sie es über „{b}“, oben auf dem Bildschirm.',
      'Infórmelo con «{b}», en la parte superior de la pantalla.'
    ]
  },
  pubKept: ['Rien n’est perdu, les fichiers restent sur le poste.', 'Nothing is lost, the files stay on this workstation.',
    'Nichts geht verloren, die Dateien bleiben auf dem Rechner.',
    'No se pierde nada, los archivos siguen en el equipo.'
  ],
  // SOG-0155 : la cause (tools/data_sync.py) dite dans les mots du pilote, et l'étape où l'échange s'est arrêté
  pubFailedCause: ['La publication a échoué : {c}{s}. Rien n’est perdu, les fichiers restent sur le poste.',
    'The publication failed: {c}{s}. Nothing is lost, the files stay on this workstation.',
    'Die Veröffentlichung ist fehlgeschlagen: {c}{s}. Nichts geht verloren, die Dateien bleiben auf dem Rechner.',
    'La publicación falló: {c}{s}. No se pierde nada, los archivos siguen en el equipo.'
  ],
  pubStepAt: [' (étape {s})', ' (step {s})', ' (Schritt {s})', ' (paso {s})'],
  pubCause: {
    'remote-refused': ['le serveur a refusé l’envoi : une règle du dépôt, ou un fichier trop gros',
      'the server refused the upload: a repository rule, or a file too big',
      'der Server hat das Senden abgelehnt: eine Regel des Repositorys oder eine zu große Datei',
      'el servidor rechazó el envío: una regla del repositorio o un archivo demasiado grande'
    ],
    'push-rejected': ['le dépôt distant a changé entre-temps : relancez, la synchro reprend',
      'the remote repository changed meanwhile: start again, the sync picks up',
      'das entfernte Repository hat sich inzwischen geändert: erneut starten, die Synchronisation setzt fort',
      'el repositorio remoto cambió entretanto: vuelva a empezar, la sincronización continúa'
    ],
    'lfs-hook': ['Git LFS bloque l’envoi', 'Git LFS blocks the upload', 'Git LFS blockiert das Senden', 'Git LFS bloquea el envío'],
    auth: ['l’identifiant ou le jeton est refusé par le serveur', 'the server refused the login or the token',
      'der Server hat die Anmeldung oder das Token abgelehnt',
      'el servidor rechazó el identificador o el token'
    ],
    network: ['le serveur n’est pas joignable : réseau ou adresse', 'the server cannot be reached: network or address',
      'der Server ist nicht erreichbar: Netz oder Adresse',
      'no se puede contactar con el servidor: red o dirección'
    ],
    conflict: ['des fichiers sont en conflit avec ceux du dépôt', 'some files conflict with those of the repository',
      'einige Dateien stehen im Konflikt mit denen des Repositorys',
      'algunos archivos están en conflicto con los del repositorio'
    ],
    busy: ['le dépôt du poste est occupé : une fusion ou un verrou en cours',
      'this workstation’s repository is busy: a merge or a lock in progress',
      'das Repository des Rechners ist belegt: eine Zusammenführung oder eine Sperre läuft',
      'el repositorio del equipo está ocupado: una fusión o un bloqueo en curso'
    ],
    timeout: ['le serveur n’a pas répondu à temps', 'the server did not answer in time', 'der Server hat nicht rechtzeitig geantwortet',
      'el servidor no respondió a tiempo'
    ],
    'launcher-error': ['le lanceur a rencontré une erreur', 'the launcher met an error', 'der Starter ist auf einen Fehler gestoßen',
      'el lanzador encontró un error'
    ],
    other: ['cause non identifiée', 'cause not identified', 'Ursache nicht erkannt', 'causa no identificada']
  },
  pubStep: {
    settle: ['mise au net', 'settle', 'Abgleich', 'ajuste'],
    commit: ['commit', 'commit', 'Commit', 'commit'],
    prepare: ['préparation', 'preparation', 'Vorbereitung', 'preparación'],
    receive: ['réception', 'receive', 'Empfang', 'recepción'],
    untrack: ['index', 'index', 'Index', 'índice'],
    push: ['envoi', 'push', 'Senden', 'envío']
  },
  // les panneaux des autres groupes (V3 § 10.34, lot A1) : procédures par État, points VFR par cycle, appareils par type, fiches publiées
  setTitle: {
    proc: ['Procédures : télécharger, construire, purger', 'Procedures: download, build, purge',
      'Verfahren: herunterladen, aufbauen, bereinigen',
      'Procedimientos: descargar, construir, purgar'
    ],
    vfr: ['Points VFR des cartes VAC : télécharger, construire, purger', 'VFR points of the VAC charts: download, build, purge',
      'VFR-Punkte der VAC-Karten: herunterladen, aufbauen, bereinigen', 'Puntos VFR de las cartas VAC: descargar, construir, purgar'
    ],
    aircraft: ['Aéronefs : télécharger, construire, purger', 'Aircraft: download, build, purge',
      'Luftfahrzeuge: herunterladen, aufbauen, bereinigen',
      'Aeronaves: descargar, construir, purgar'
    ],
    sheets: ['Fiches publiées de la compagnie', 'Published sheets of the airline', 'Veröffentlichte Datenblätter der Fluggesellschaft',
      'Fichas publicadas de la compañía'
    ]
  },
  // le nom du jeu dans les phrases de fin et dans le journal
  setLabel: {
    proc: ['Procédures', 'Procedures', 'Verfahren', 'Procedimientos'],
    vfr: ['Points VFR', 'VFR points', 'VFR-Punkte', 'Puntos VFR'],
    aircraft: ['Aéronefs', 'Aircraft', 'Luftfahrzeuge', 'Aeronaves']
  },
  setItems: {
    proc: ['États concernés', 'States affected', 'Betroffene Staaten', 'Estados afectados'],
    vfr: ['Cycle concerné', 'Cycle affected', 'Betroffener Zyklus', 'Ciclo afectado'],
    aircraft: ['Types concernés', 'Types affected', 'Betroffene Muster', 'Tipos afectados']
  },
  noStates: ['Aucun État lisible dans la couverture d’aerodb pour le moment.', 'No readable State in aerodb’s coverage for now.',
    'Derzeit kein lesbarer Staat in der Abdeckung von aerodb.', 'Por ahora ningún Estado legible en la cobertura de aerodb.'
  ],
  codesLabel: ['Types OACI, séparés par des virgules ou des espaces', 'ICAO types, separated by commas or spaces',
    'ICAO-Muster, durch Kommas oder Leerzeichen getrennt', 'Tipos OACI, separados por comas o espacios'
  ],
  codesHint: ['Vide : les types de la flotte.', 'Empty: the fleet’s types.', 'Leer: die Muster der Flotte.',
    'Vacío: los tipos de la flota.'
  ],
  codesBad: ['Codes refusés : {c}. Un code OACI fait 2 à 4 lettres ou chiffres.',
    'Codes refused: {c}. An ICAO code is 2 to 4 letters or digits.',
    'Abgelehnte Codes: {c}. Ein ICAO-Code besteht aus 2 bis 4 Buchstaben oder Ziffern.',
    'Códigos rechazados: {c}. Un código OACI tiene de 2 a 4 letras o dígitos.'
  ],
  // la fin d’une construction ou d’un téléchargement d’un autre jeu : « Procédures : construction terminée (3 États) »
  setSum: {
    buildDone: ['{s} : construction terminée ({built})', '{s}: build finished ({built})', '{s}: Aufbau abgeschlossen ({built})',
      '{s}: construcción terminada ({built})'
    ],
    buildPartial: ['{s} : construction terminée ({built}) ; {failed} en échec ({items})',
      '{s}: build finished ({built}); {failed} failed ({items})',
      '{s}: Aufbau abgeschlossen ({built}); {failed} fehlgeschlagen ({items})',
      '{s}: construcción terminada ({built}); {failed} con fallo ({items})'
    ],
    buildFailedBare: ['{s} : rien de construit', '{s}: nothing built', '{s}: nichts erstellt', '{s}: nada construido'],
    buildFailed: ['{s} : rien de construit, {failed} en échec ({items})', '{s}: nothing built, {failed} failed ({items})',
      '{s}: nichts erstellt, {failed} fehlgeschlagen ({items})', '{s}: nada construido, {failed} con fallo ({items})'
    ],
    buildStopped: ['{s} : construction arrêtée ; déjà construits : {n}', '{s}: build stopped; already built: {n}',
      '{s}: Aufbau angehalten; bereits erstellt: {n}', '{s}: construcción detenida; ya construidos: {n}'
    ],
    buildInterrupted: ['{s} : construction interrompue (le lanceur s’est arrêté)', '{s}: build interrupted (the launcher stopped)',
      '{s}: Aufbau unterbrochen (der Starter wurde beendet)', '{s}: construcción interrumpida (el lanzador se detuvo)'
    ],
    fetchDone: ['{s} : téléchargé — nouveautés : {c}, sans changement : {u} ; {f}', '{s}: downloaded — new: {c}, unchanged: {u}; {f}',
      '{s}: heruntergeladen — neu: {c}, unverändert: {u}; {f}', '{s}: descargado — novedades: {c}, sin cambios: {u}; {f}'
    ],
    fetchStopped: ['{s} : téléchargement arrêté — nouveautés : {c}, sans changement : {u} ; {f}',
      '{s}: download stopped — new: {c}, unchanged: {u}; {f}', '{s}: Herunterladen angehalten — neu: {c}, unverändert: {u}; {f}',
      '{s}: descarga detenida — novedades: {c}, sin cambios: {u}; {f}'
    ],
    fetchInterrupted: ['{s} : téléchargement interrompu (le lanceur s’est arrêté)', '{s}: download interrupted (the launcher stopped)',
      '{s}: Herunterladen unterbrochen (der Starter wurde beendet)', '{s}: descarga interrumpida (el lanzador se detuvo)'
    ],
    fetchNothing: ['{s} : rien à télécharger', '{s}: nothing to download', '{s}: nichts herunterzuladen', '{s}: nada que descargar'],
    // les motifs du lanceur pour les appareils (aircraft/fetch et aircraft/build) : aucun type, script absent
    noCodes: ['{s} : aucun type à traiter — indiquez des types OACI ou renseignez la flotte',
      '{s}: no type to process — enter ICAO types or fill in the fleet',
      '{s}: kein Muster zu verarbeiten — ICAO-Muster eingeben oder die Flotte füllen',
      '{s}: ningún tipo que procesar — indique tipos OACI o rellene la flota'
    ],
    // une construction sans un seul type (rien de téléchargé) : le geste à faire, aux libellés de l'écran
    noTypes: ['Aucun type à construire : saisissez vos types OACI, puis « Télécharger » et « Construire ».',
      'No type to build: enter your ICAO types, then “Download” and “Build”.',
      'Kein Muster aufzubauen: Ihre ICAO-Muster eingeben, dann „Herunterladen“ und „Aufbauen“.',
      'Ningún tipo que construir: indique sus tipos OACI, después «Descargar» y «Construir».'
    ],
    noScript: ['{s} : le lanceur de ce poste n’a pas le script de cette opération',
      '{s}: this workstation’s launcher does not have this operation’s script',
      '{s}: der Starter dieses Rechners hat das Skript dieses Vorgangs nicht',
      '{s}: el lanzador de este equipo no tiene el script de esta operación'
    ]
  },
  // les trois étapes des appareils (les lignes d’une construction ou d’un téléchargement)
  stepName: {
    types: ['Types (OACI Doc 8643)', 'Types (ICAO Doc 8643)', 'Muster (ICAO Doc 8643)', 'Tipos (OACI Doc 8643)'],
    apd: ['Performances (EUROCONTROL APD)', 'Performance (EUROCONTROL APD)', 'Leistungsdaten (EUROCONTROL APD)',
      'Rendimiento (EUROCONTROL APD)'
    ],
    simbrief: ['Profils SimBrief', 'SimBrief profiles', 'SimBrief-Profile', 'Perfiles SimBrief']
  },
  // sous les boutons du panneau des appareils
  aircraftHint: [
    'Construire n’enregistre rien dans le dépôt de données : AircraftDB/ de ce poste n’est pas versionné. L’envoi se fait par « Fiches publiées », plus bas.',
    'Build records nothing in the data repository: this workstation’s AircraftDB/ is not versioned. Sending is done by “Published sheets”, below.',
    'Aufbauen speichert nichts im Datenrepository: AircraftDB/ dieses Rechners ist nicht versioniert. Gesendet wird über „Veröffentlichte Datenblätter“ weiter unten.',
    'Construir no guarda nada en el repositorio de datos: AircraftDB/ de este equipo no está versionado. El envío se hace con «Fichas publicadas», más abajo.'
  ],
  // ce qu’il y a à faire après une construction qui n’a pas tout fait (un jeu sans case à décocher : le même conseil pour tous)
  setAdvice: {
    partial: ['Ce qui est construit est gardé ; relancez pour retenter le reste (le motif est écrit à chaque ligne).',
      'What is built is kept; start again to retry the rest (the reason is written on each line).',
      'Was erstellt ist, bleibt erhalten; starten Sie neu, um den Rest zu wiederholen (der Grund steht in jeder Zeile).',
      'Lo construido se conserva; vuelva a empezar para reintentar el resto (el motivo está en cada línea).'
    ],
    failed: ['Rien n’a été construit : lisez le motif de chaque ligne, puis relancez.',
      'Nothing was built: read the reason on each line, then start again.',
      'Nichts wurde erstellt: Lesen Sie den Grund in jeder Zeile und starten Sie neu.',
      'No se construyó nada: lea el motivo de cada línea y vuelva a empezar.'
    ],
    cancelled: ['Ce qui est déjà construit est gardé ; relancez pour la suite.',
      'What is already built is kept; start again for the rest.',
      'Was bereits erstellt ist, bleibt erhalten; starten Sie für den Rest neu.',
      'Lo ya construido se conserva; vuelva a empezar para el resto.'
    ],
    interrupted: ['Relancez la construction : ce qui est déjà construit est gardé.',
      'Start the build again: what is already built is kept.',
      'Starten Sie den Aufbau neu: was bereits erstellt ist, bleibt erhalten.',
      'Vuelva a lanzar la construcción: lo ya construido se conserva.'
    ]
  },
  // la question d’une purge d’un autre jeu
  purgeAskSet: ['Purger {n} ({s}) pour {z} ?', 'Purge {n} ({s}) for {z}?', '{n} ({s}) für {z} bereinigen?',
    '¿Purgar {n} ({s}) para {z}?'
  ],
  // les fiches publiées de la compagnie (aircraft/publish) : la question, la fin
  sheetsAsk: ['Publier les fiches : copie de {c}, retrait de {r} ({s}) ?', 'Publish the sheets: copy {c}, remove {r} ({s})?',
    'Datenblätter veröffentlichen: {c} kopieren, {r} entfernen ({s})?', '¿Publicar las fichas: copia de {c}, retirada de {r} ({s})?'
  ],
  sheetsNoAuthor: ['Réglez votre trigramme (Réglages › Identité), puis relancez.',
    'Set your trigram (Settings › Identity), then start again.',
    'Stellen Sie Ihr Kürzel ein (Einstellungen › Identität) und starten Sie neu.',
    'Configure su trigrama (Ajustes › Identidad) y vuelva a empezar.'
  ],
  sheetsDone: ['Fiches publiées : copie de {c}, retrait de {r}', 'Sheets published: copied {c}, removed {r}',
    'Datenblätter veröffentlicht: {c} kopiert, {r} entfernt', 'Fichas publicadas: copia de {c}, retirada de {r}'
  ],
  sheetsNothing: ['Rien à publier : les fiches sont à jour', 'Nothing to publish: the sheets are up to date',
    'Nichts zu veröffentlichen: die Datenblätter sind aktuell', 'Nada que publicar: las fichas están al día'
  ],
  sheetsFailed: ['La publication des fiches a échoué : lisez le message du lanceur, puis relancez.',
    'Publishing the sheets failed: read the launcher’s message, then start again.',
    'Das Veröffentlichen der Datenblätter ist fehlgeschlagen: Lesen Sie die Meldung des Starters und starten Sie neu.',
    'La publicación de las fichas falló: lea el mensaje del lanzador y vuelva a empezar.'
  ],
  sheetsStopped: ['Publication des fiches arrêtée ; déjà copiées : {c}, retirées : {r}',
    'Publishing the sheets stopped; already copied: {c}, removed: {r}',
    'Veröffentlichen der Datenblätter angehalten; bereits kopiert: {c}, entfernt: {r}',
    'Publicación de las fichas detenida; ya copiadas: {c}, retiradas: {r}'
  ],
  sheetsInterrupted: ['Publication des fiches interrompue (le lanceur s’est arrêté)',
    'Publishing the sheets interrupted (the launcher stopped)',
    'Veröffentlichen der Datenblätter unterbrochen (der Starter wurde beendet)',
    'Publicación de las fichas interrumpida (el lanzador se detuvo)'
  ],
  // les États lus par EAD Basic ne se lisent jamais en bloc (EAD_BASIC.md § 1) : la phrase sous le panneau des procédures quand un État coché l'est ({s} : leurs noms) ;
  // celle d'un résultat qui porte encore l'erreur ead-per-aerodrome est itemError['ead-per-aerodrome']
  eadNote: ['États lus par EAD Basic ({s}) : un terrain à la fois, par « Relire » dans Carburant ou sur la Carte',
    'States read through EAD Basic ({s}): one aerodrome at a time, with “Read again” in Fuel or on the Map',
    'Über EAD Basic gelesene Staaten ({s}): ein Flugplatz nach dem anderen, mit „Erneut lesen“ in Treibstoff oder auf der Karte',
    'Estados leídos por EAD Basic ({s}): un aeródromo a la vez, con «Volver a leer» en Combustible o en el Mapa'
  ],
  // les codes d’erreur d’un élément que le lanceur donne aux jeux autres que la base (les autres s’écrivent tels quels)
  itemError: {
    'ead-per-aerodrome': ['États lus par EAD Basic : un terrain à la fois, par « Relire » dans Carburant ou sur la Carte',
      'States read through EAD Basic: one aerodrome at a time, with “Read again” in Fuel or on the Map',
      'Über EAD Basic gelesene Staaten: ein Flugplatz nach dem anderen, mit „Erneut lesen“ in Treibstoff oder auf der Karte',
      'Estados leídos por EAD Basic: un aeródromo a la vez, con «Volver a leer» en Combustible o en el Mapa'
    ],
    'not-a-zip': ['l’archive du CIFP n’est pas un zip', 'the CIFP archive is not a zip', 'das CIFP-Archiv ist keine Zip-Datei',
      'el archivo del CIFP no es un zip'
    ],
    'no-cache': ['téléchargez d’abord', 'download first', 'zuerst herunterladen', 'descargue primero'],
    'no-source': ['aucune source en bloc pour cet État', 'no bulk source for this State', 'keine Sammelquelle für diesen Staat',
      'ninguna fuente en bloque para este Estado'
    ]
  },
  // les points VFR des cartes VAC : la fin d’un téléchargement (cartes), les motifs de la construction
  vfrSum: {
    fetchDone: ['{s} : cartes téléchargées : {c}, déjà là : {u} ; {p} ; {f}', '{s}: charts downloaded: {c}, already there: {u}; {p}; {f}',
      '{s}: Karten heruntergeladen: {c}, bereits vorhanden: {u}; {p}; {f}', '{s}: cartas descargadas: {c}, ya presentes: {u}; {p}; {f}'
    ],
    fetchStopped: ['{s} : téléchargement arrêté — cartes téléchargées : {c}, déjà là : {u} ; {p} ; {f}',
      '{s}: download stopped — charts downloaded: {c}, already there: {u}; {p}; {f}',
      '{s}: Herunterladen angehalten — Karten heruntergeladen: {c}, bereits vorhanden: {u}; {p}; {f}',
      '{s}: descarga detenida — cartas descargadas: {c}, ya presentes: {u}; {p}; {f}'
    ],
    noBase: ['{s} : construisez d’abord la base France de ce cycle', '{s}: build the France base of this cycle first',
      '{s}: erstellen Sie zuerst die Frankreich-Basis dieses Zyklus', '{s}: construya primero la base de Francia de este ciclo'
    ],
    notPublished: ['{s} : le SIA n’a pas encore publié les cartes de ce cycle',
      '{s}: the SIA has not published the charts of this cycle yet',
      '{s}: der SIA hat die Karten dieses Zyklus noch nicht veröffentlicht', '{s}: el SIA aún no ha publicado las cartas de este ciclo'
    ],
    noPypdf: [
      '{s} : pypdf manque — lancez installer_bibliotheques.cmd (Windows) ou installer_bibliotheques.sh, dans le dossier de la suite, puis réessayez',
      '{s}: pypdf is missing — run installer_bibliotheques.cmd (Windows) or installer_bibliotheques.sh, in the folder of the suite, then try again',
      '{s}: pypdf fehlt — starten Sie installer_bibliotheques.cmd (Windows) oder installer_bibliotheques.sh im Ordner der Suite und versuchen Sie es dann erneut',
      '{s}: falta pypdf — ejecute installer_bibliotheques.cmd (Windows) o installer_bibliotheques.sh, en la carpeta de la suite, y vuelva a intentarlo'
    ],
    noCache: ['{s} : téléchargez d’abord les cartes de ce cycle', '{s}: download the charts of this cycle first',
      '{s}: laden Sie zuerst die Karten dieses Zyklus herunter', '{s}: descargue primero las cartas de este ciclo'
    ],
    invalid: ['{s} : le contrôle a refusé la compilation, rien n’a été écrit ({failed} problème(s))',
      '{s}: the check refused the compilation, nothing was written ({failed} problem(s))',
      '{s}: die Prüfung hat die Kompilierung abgelehnt, nichts wurde geschrieben ({failed} Problem(e))',
      '{s}: la comprobación rechazó la compilación, no se escribió nada ({failed} problema(s))'
    ]
  },
  vfrNotPublished: [
    ['{n} carte pas encore publiée', '{n} chart not published yet', '{n} Karte noch nicht veröffentlicht',
      '{n} carta aún no publicada'
    ],
    ['{n} cartes pas encore publiées', '{n} charts not published yet', '{n} Karten noch nicht veröffentlicht',
      '{n} cartas aún no publicadas'
    ]
  ],
  vfrNoCommit: ['Construit, mais rien n’a été commité : réglez votre trigramme (Réglages › Identité), puis relancez.',
    'Built, but nothing was committed: set your trigram (Settings › Identity), then start again.',
    'Erstellt, aber nichts wurde committet: Stellen Sie Ihr Kürzel ein (Einstellungen › Identität) und starten Sie neu.',
    'Construido, pero no se hizo commit de nada: configure su trigrama (Ajustes › Identidad) y vuelva a empezar.'
  ],
  // rien n'est écrit dans data/ tant qu'une fusion y attend (base/build, vfr/build, proc/build, aircraft/publish réel)
  mergePending: ['Une fusion attend dans data/ : synchronisez d’abord (Réglages › Synchronisation)',
    'A merge is waiting in data/: synchronise first (Settings › Synchronisation)',
    'In data/ wartet eine Zusammenführung: synchronisieren Sie zuerst (Einstellungen › Synchronisierung)',
    'Una fusión espera en data/: sincronice primero (Ajustes › Sincronización)'
  ],
  // la ligne « Lecture des PDF » de l'en-tête (SOG-0376) : l'état des bibliothèques, lu par pdf/status ; jamais une commande pip, seulement le NOM du script
  pdfl: {
    label: ['Lecture des PDF', 'PDF reading', 'PDF-Lesen', 'Lectura de PDF'],
    missing: ['{n} manque', '{n} is missing', '{n} fehlt', 'falta {n}'],
    old: ['{n} {v}, il faut {m} au moins', '{n} {v}, {m} or later is needed', '{n} {v}, mindestens {m} nötig',
      '{n} {v}, se necesita {m} como mínimo'
    ],
    oldNoV: ['{n} est trop ancienne, il faut {m} au moins', '{n} is too old, {m} or later is needed',
      '{n} ist zu alt, mindestens {m} nötig', '{n} es demasiado antigua, se necesita {m} como mínimo'
    ],
    newer: ['{n} {v} est trop récente, il faut moins de {m}', '{n} {v} is too new, below {m} is needed',
      '{n} {v} ist zu neu, unter {m} nötig', '{n} {v} es demasiado reciente, se necesita menos de {m}'
    ],
    newerNoV: ['{n} est trop récente, il faut moins de {m}', '{n} is too new, below {m} is needed', '{n} ist zu neu, unter {m} nötig',
      '{n} es demasiado reciente, se necesita menos de {m}'
    ],
    several: ['{n} bibliothèques à installer ou à mettre à jour ({names})', '{n} libraries to install or to update ({names})',
      '{n} Bibliotheken zu installieren oder zu aktualisieren ({names})',
      '{n} bibliotecas por instalar o actualizar ({names})'
    ],
    unknown: ['{n} : état inconnu', '{n}: unknown state', '{n}: Zustand unbekannt', '{n}: estado desconocido'],
    notReady: ['pas prête', 'not ready', 'nicht bereit', 'no está lista'],
    fix: ['lancez {s}, dans le dossier de la suite, puis réessayez',
      'run {s}, in the folder of the suite, then try again',
      'starten Sie {s} im Ordner der Suite und versuchen Sie es dann erneut',
      'ejecute {s}, en la carpeta de la suite, y vuelva a intentarlo'
    ],
    fixAny: [
      'lancez installer_bibliotheques.cmd (Windows) ou installer_bibliotheques.sh, dans le dossier de la suite, puis réessayez',
      'run installer_bibliotheques.cmd (Windows) or installer_bibliotheques.sh, in the folder of the suite, then try again',
      'starten Sie installer_bibliotheques.cmd (Windows) oder installer_bibliotheques.sh im Ordner der Suite und versuchen Sie es dann erneut',
      'ejecute installer_bibliotheques.cmd (Windows) o installer_bibliotheques.sh, en la carpeta de la suite, y vuelva a intentarlo'
    ],
    bounds: [
      'le fichier tools/requirements-optional.txt de la suite a été modifié et n’est plus lisible — remettez celui de la suite (une mise à jour le remet), puis relancez le lanceur',
      'the file tools/requirements-optional.txt of the suite was modified and is no longer readable — put back the one of the suite (an update puts it back), then restart the launcher',
      'die Datei tools/requirements-optional.txt der Suite wurde verändert und ist nicht mehr lesbar — stellen Sie die der Suite wieder her (ein Update stellt sie wieder her) und starten Sie dann den Starter neu',
      'el archivo tools/requirements-optional.txt de la suite fue modificado y ya no se puede leer — restaure el de la suite (una actualización lo restaura) y reinicie el lanzador'
    ]
  },
  // la carte des États à cocher (procédures) : son nom, ce que dit chaque teinte, la légende
  zoneMap: {
    proc: ['Carte des États à cocher', 'Map of the States to tick', 'Karte der anzukreuzenden Staaten', 'Mapa de los Estados por marcar']
  },
  mapTone: {
    ok: ['à jour', 'up to date', 'aktuell', 'al día'],
    warn: ['cycle dépassé ou absent', 'cycle out of date or missing', 'Zyklus überholt oder fehlend', 'ciclo superado o ausente'],
    err: ['en échec', 'failed', 'fehlgeschlagen', 'fallida'],
    accent: ['en cours', 'running', 'läuft', 'en curso'],
    muted: ['non définie ou jamais construite', 'not defined or never built', 'nicht festgelegt oder nie gebaut',
      'no definida o nunca construida'
    ],
    // SOG-0428 : la même teinte « à jour », hachurée — l'État n'a que des terrains lus à la main (l'État entier n'est pas construit)
    partial: ['à jour, lu à la main seulement', 'up to date, read by hand only', 'aktuell, nur von Hand gelesen',
      'al día, solo leído a mano'
    ]
  },
  // la ligne d'un État des procédures : ses terrains détenus (LF : avec le cycle publié ; les autres États : relus), et un point de la carte
  heldCycle: ['{n}, cycle {c}', '{n}, cycle {c}', '{n}, Zyklus {c}', '{n}, ciclo {c}'],
  ptInfo: ['{i} : {w}, cycle {c}', '{i}: {w}, cycle {c}', '{i}: {w}, Zyklus {c}', '{i}: {w}, ciclo {c}'],
  ptInfoRead: ['{i} : {w}, relu le {d}', '{i}: {w}, read on {d}', '{i}: {w}, gelesen am {d}', '{i}: {w}, leído el {d}'],
  mapRecenter: ['Recentrer', 'Recenter', 'Neu zentrieren', 'Recentrar'],
  mapLegendApprox: ['pointillé : contour approximatif', 'dashed: approximate outline', 'gestrichelt: ungefährer Umriss',
    'punteado: contorno aproximado'
  ],
  mapLegend: ['Légende', 'Legend', 'Legende', 'Leyenda'],
  // la légende de la carte de la base : trois états, lisibles sans rien lire d'autre (à faire = reconstruire, fichier attendu, coche attendue, sans état)
  mapLegendBase: {
    ok: ['à jour', 'up to date', 'aktuell', 'al día'],
    warn: ['à faire', 'to do', 'zu tun', 'por hacer'],
    err: ['en échec', 'failed', 'fehlgeschlagen', 'fallida']
  },
  mapLegendNote: [
    'Trait épais et teinte pleine : zone cochée ; touchez une zone pour la cocher ou la décocher (une zone grise s’ajoute d’un toucher), déplacez et pincez la carte pour la voir de plus près.',
    'Thick outline and solid tint: zone ticked; tap a zone to tick or untick it (a grey zone is added by a tap), drag and pinch the map to see it closer.',
    'Dicker Rand und volle Tönung: Zone angekreuzt; tippen Sie auf eine Zone, um sie an- oder abzukreuzen (eine graue Zone wird durch Tippen hinzugefügt), und verschieben und zoomen Sie die Karte, um näher heranzugehen.',
    'Trazo grueso y tono lleno: zona marcada; toque una zona para marcarla o desmarcarla (una zona gris se añade con un toque), arrastre y pellizque el mapa para verlo más de cerca.'
  ],
  // les quatre voies d'une source (ways.js, ways_line.js ; l'ergonome, 26 déc. 2026). autoOn / autoOff : les deux phrases de la voie 1, rien d'autre (ni déclencheur ni date). La page de l'éditeur et le fichier manquant de Téléchargements sont les mots d'AeroDB (frame/aerodb/words.js, lus de aerodb.words()) : aucune copie ici ;
  // le bouton de la voie 2 est `download`, celui de la voie 3 `pickup`, celui de la voie 4 `up.choose`.
  ways: {
    autoOn: ['Le lanceur le télécharge seul.', 'The launcher downloads it by itself.', 'Der Starter lädt die Datei selbst herunter.',
      'El lanzador lo descarga solo.'
    ],
    autoOff: ['À télécharger vous-même.', 'To be downloaded by you.', 'Selbst herunterzuladen.', 'Debe descargarlo usted.'],
  },
  // prendre le fichier téléchargé à la main dans Téléchargements (base/pickup) : le bouton, la question, la fin
  pickup: ['Prendre le fichier téléchargé', 'Take the downloaded file', 'Heruntergeladene Datei übernehmen',
    'Tomar el archivo descargado'
  ],
  // SOG-0150 : les jeux présents que la construction ne lira pas, la case « personnel » ne déclarant pas la source
  pickupUnread: [
    '{z} : {n} jeux {s} présents dans Téléchargements, déjà pris : la coche « Je certifie utiliser les données pour mon usage personnel » n’est pas cochée',
    '{z}: {n} {s} sets in place: the “I certify that I use the data for my personal use” box is not ticked',
    '{z}: {n} {s}-Datensätze vorhanden: „Ich bestätige, die Daten für meinen persönlichen Gebrauch zu nutzen“ ist nicht angekreuzt',
    '{z}: {n} conjuntos {s} presentes: la casilla «Certifico que uso los datos para mi uso personal» no está marcada'
  ],
  // la question du plan de « Prendre le fichier téléchargé » (SOG-0197) : trois groupes titrés, une ligne par fichier (pays · fichier · taille), jamais une parenthèse dans une parenthèse
  // ce que la ligne d'une zone dit d'une prise ou d'un envoi de fichier qui n'a pas abouti : ce qui a été reçu (le fichier choisi, le zip trouvé), puis ce qui manque ou ce qui a été refusé
  zm: {
    chosen: ['Fichier choisi : {name}', 'File chosen: {name}', 'Gewählte Datei: {name}', 'Archivo elegido: {name}'],
    got: ['Trouvé dans Téléchargements : {zip} ({b})', 'Found in Downloads: {zip} ({b})', 'In Downloads gefunden: {zip} ({b})',
      'Encontrado en Descargas: {zip} ({b})'
    ],
    // ce que le statut du lanceur voit dans Téléchargements, avant toute prise (sans la taille)
    seen: ['Trouvé dans Téléchargements : {zip}', 'Found in Downloads: {zip}', 'In Downloads gefunden: {zip}',
      'Encontrado en Descargas: {zip}'
    ],
    // l'édition d'un fichier pris à la main, d'après le lanceur (SOG-0244) : la date de l'édition, puis ce qui la compare au cycle en vigueur
    edition: ['Édition du {d}', 'Edition of {d}', 'Ausgabe vom {d}', 'Edición del {d}'],
    older: ['Ce fichier est celui du cycle précédent.', 'This file is the one of the previous cycle.',
      'Diese Datei ist die des vorherigen Zyklus.',
      'Este archivo es el del ciclo anterior.'
    ],
    future: ['Ce fichier est celui d’une édition à venir : il sera pris le {d}.',
      'This file is the one of an upcoming edition: it will be taken on {d}.',
      'Diese Datei gehört zu einer kommenden Ausgabe: sie wird am {d} übernommen.',
      'Este archivo es el de una edición futura: se tomará el {d}.'
    ],
    routes: ['Routes sans nom dans l’édition, non lues : {n}', 'Routes without a name in the edition, not read: {n}',
      'Strecken ohne Namen in der Ausgabe, nicht gelesen: {n}', 'Rutas sin nombre en la edición, no leídas: {n}'
    ],
    refused: ['Non pris : {r}', 'Not taken: {r}', 'Nicht übernommen: {r}', 'No tomado: {r}']
  },
  pk: {
    title: ['Dans Téléchargements :', 'In Downloads:', 'In Downloads:', 'En Descargas:'],
    take: ['Sera pris ({n})', 'Will be taken ({n})', 'Wird übernommen ({n})', 'Se tomará ({n})'],
    ignore: ['Ignoré ({n})', 'Ignored ({n})', 'Ignoriert ({n})', 'Ignorado ({n})'],
    fix: ['À corriger ({n})', 'To fix ({n})', 'Zu korrigieren ({n})', 'Por corregir ({n})'],
    takeZip: ['{z} · {zip} · {b}', '{z} · {zip} · {b}', '{z} · {zip} · {b}', '{z} · {zip} · {b}'],
    takeFiles: ['{z} · {s} · {n} · {b}{c}', '{z} · {s} · {n} · {b}{c}', '{z} · {s} · {n} · {b}{c}', '{z} · {s} · {n} · {b}{c}'],
    skipFormat: ['{z} · {name} : format XML non lu, exportez en GeoJSON ou en JSON sur openaip.net',
      '{z} · {name}: XML format not read, export it as GeoJSON or JSON on openaip.net',
      '{z} · {name}: XML-Format wird nicht gelesen, auf openaip.net als GeoJSON oder JSON exportieren',
      '{z} · {name}: formato XML no leído, expórtelo en GeoJSON o JSON en openaip.net'
    ],
    skipLayer: ['{z} · {name} : couche « hot », non utilisée', '{z} · {name}: “hot” layer, not used',
      '{z} · {name}: „hot“-Ebene, nicht verwendet', '{z} · {name}: capa «hot», no se usa'
    ],
    fixRename: ['{z} · {s} : renommez {zip} sans accent ni signe spécial', '{z} · {s}: rename {zip} without accent or special character',
      '{z} · {s}: {zip} ohne Akzent und Sonderzeichen umbenennen',
      '{z} · {s}: renombre {zip} sin acento ni signo especial'
    ],
    fixMissing: ['{z} · {s} : déposez {e} dans Téléchargements', '{z} · {s}: drop {e} into Downloads',
      '{z} · {s}: legen Sie {e} in Downloads ab', '{z} · {s}: deje {e} en Descargas'
    ],
    fixUnread: [
      '{z} · {s} : {n} jeu(x) présent(s), cochez « Je certifie utiliser les données pour mon usage personnel », puis « Mettre à jour »',
      '{z} · {s}: {n} set(s) there, tick “I certify that I use the data for my personal use”, then “Update”',
      '{z} · {s}: {n} Datensatz/-sätze vorhanden, „Ich bestätige, die Daten für meinen persönlichen Gebrauch zu nutzen“ ankreuzen, dann „Aktualisieren“',
      '{z} · {s}: {n} conjunto(s) presente(s), marque «Certifico que uso los datos para mi uso personal» y luego «Actualizar»'
    ]
  },
  // la prise des exports openAIP (SOG-0027) : des fichiers un à un, pas un zip ; « n fichiers (x Ko) », dont {c} convertis du JSON
  pickupConverted: [', dont {n} convertis du JSON en GeoJSON', ', {n} converted from JSON to GeoJSON',
    ', davon {n} von JSON nach GeoJSON umgewandelt',
    ', {n} convertidos de JSON a GeoJSON'
  ],
  // un export openAIP que la suite ne lit pas : dit, jamais pris (why : 'format' = un XML openAIP 1.1, 'layer' = la couche « hot » non utilisée)
  pickupSkipped: {
    format: ['{z} ({s}) : {name} n’est pas lu (format XML) : exportez en GeoJSON ou en JSON sur openaip.net',
      '{z} ({s}): {name} is not read (XML format): export it as GeoJSON or JSON on openaip.net',
      '{z} ({s}): {name} wird nicht gelesen (XML-Format): exportieren Sie es auf openaip.net als GeoJSON oder JSON',
      '{z} ({s}): {name} no se lee (formato XML): expórtelo en GeoJSON o JSON en openaip.net'
    ],
    layer: ['{z} ({s}) : {name} n’est pas utilisé (couche « hot »)', '{z} ({s}): {name} is not used (“hot” layer)',
      '{z} ({s}): {name} wird nicht verwendet („hot“-Ebene)', '{z} ({s}): {name} no se usa (capa «hot»)'
    ]
  },
  pickupMissing: ['{z} ({s}) : aucun fichier {e} dans Téléchargements', '{z} ({s}): no file {e} in Downloads',
    '{z} ({s}): keine Datei {e} in Downloads',
    '{z} ({s}): ningún archivo {e} en Descargas'
  ],
  pickupFailedLine: ['{z} ({s}) : échec, {r}', '{z} ({s}): failed, {r}', '{z} ({s}): fehlgeschlagen, {r}', '{z} ({s}): fallo, {r}'],
  pickupError: {
    'nothing-to-take': ['aucun fichier utile dans le zip', 'no useful file in the zip', 'keine brauchbare Datei im Zip',
      'ningún archivo útil en el zip'
    ],
    BadZipFile: ['zip illisible', 'unreadable zip', 'Zip nicht lesbar', 'zip ilegible'],
    'unsafe-path': ['chemin refusé', 'path refused', 'Pfad abgelehnt', 'ruta rechazada'],
    // le refus fermé de base/pickup pour un nom que la page ne peut pas renvoyer (jamais de nom dans la réponse) : la cause, puis le geste ; lue après « {zone} ({source}) : échec, »
    'rename-file': ['le nom du fichier contient un accent ou un signe spécial ; renommez-le, puis recommencez',
      'the file name contains an accent or a special character; rename it, then try again',
      'der Dateiname enthält einen Akzent oder ein Sonderzeichen; benennen Sie die Datei um und versuchen Sie es erneut',
      'el nombre del archivo contiene un acento o un signo especial; cámbiele el nombre y vuelva a intentarlo'
    ]
  },
  pickupTooLarge: ['zip de plus de {n} Mo', 'zip over {n} MB', 'Zip über {n} MB', 'zip de más de {n} MB'],
  pickupSum: {
    done: ['Pris : {n} ({s})', 'Taken: {n} ({s})', 'Übernommen: {n} ({s})', 'Tomado: {n} ({s})'],
    partial: ['Pris : {n} ({s}) ; {f}', 'Taken: {n} ({s}); {f}', 'Übernommen: {n} ({s}); {f}', 'Tomado: {n} ({s}); {f}'],
    failed: ['Rien n’a été pris : {f}', 'Nothing was taken: {f}', 'Nichts wurde übernommen: {f}', 'No se tomó nada: {f}'],
    cancelled: ['Prise arrêtée ; déjà pris : {n} ({s})', 'Take stopped; already taken: {n} ({s})',
      'Übernahme angehalten; bereits übernommen: {n} ({s})',
      'Toma detenida; ya tomado: {n} ({s})'
    ],
    interrupted: ['Prise interrompue (le lanceur s’est arrêté)', 'Take interrupted (the launcher stopped)',
      'Übernahme unterbrochen (der Starter wurde beendet)',
      'Toma interrumpida (el lanzador se detuvo)'
    ],
    blocked: ['Rien à prendre : un nom de fichier est à renommer', 'Nothing to take: a file name needs renaming',
      'Nichts zu übernehmen: ein Dateiname muss umbenannt werden',
      'Nada que tomar: un nombre de archivo debe renombrarse'
    ],
    inPlace: ['{n} jeu(x) {s} déjà pris : rien de nouveau à prendre', '{n} {s} set(s) already taken: nothing new to take',
      '{n} {s}-Datensatz/-Datensätze bereits übernommen: nichts Neues zu übernehmen',
      '{n} conjunto(s) {s} ya tomado(s): nada nuevo que tomar'
    ],
    nothing: ['Rien à prendre dans Téléchargements', 'Nothing to take in Downloads', 'Nichts zum Übernehmen in Downloads',
      'Nada que tomar en Descargas'
    ]
  },
  pickupChanged: ['{z} ({s}) : le fichier a changé depuis le plan ({zip}) : rien n’a été pris pour cette source',
    '{z} ({s}): the file changed since the plan ({zip}): nothing was taken for this source',
    '{z} ({s}): die Datei hat sich seit dem Plan geändert ({zip}): für diese Quelle wurde nichts übernommen',
    '{z} ({s}): el archivo cambió desde el plan ({zip}): no se tomó nada de esta fuente'
  ],
  pickupNotShown: ['{z} ({s}) : ce fichier n’a pas été montré au plan ({zip}) : rien n’a été pris pour cette source',
    '{z} ({s}): this file was not shown in the plan ({zip}): nothing was taken for this source',
    '{z} ({s}): diese Datei wurde im Plan nicht gezeigt ({zip}): für diese Quelle wurde nichts übernommen',
    '{z} ({s}): este archivo no se mostró en el plan ({zip}): no se tomó nada de esta fuente'
  ],
  pickupRename: ['{z} ({s}) : renommez {zip} sans accent ni signe spécial', '{z} ({s}): rename {zip} without accent or special character',
    '{z} ({s}): {zip} ohne Akzent und Sonderzeichen umbenennen', '{z} ({s}): renombre {zip} sin acento ni signo especial'
  ],
  pickupReplan: ['Relancer le plan', 'Run the plan again', 'Plan erneut ausführen', 'Repetir el plan'],
  pickupHint: ['La construction de ces zones démarre d’elle-même.', 'These zones are built next, by themselves.',
    'Diese Zonen werden anschließend von selbst gebaut.', 'Estas zonas se construyen a continuación, por sí solas.'
  ],
  // « Tout mettre à jour » (SPEC § 5.3) : le bouton, la question, la chaîne, la fin
  updateAll: ['Tout mettre à jour', 'Update all', 'Alle aktualisieren', 'Actualizar todo'],
  updateAllN: ['Tout mettre à jour ({n})', 'Update all ({n})', 'Alle aktualisieren ({n})', 'Actualizar todo ({n})'],
  // le compte global des sources lues par un travail de la base, une fois en tête (jamais sur une ligne de zone)
  inputsCount: ['Sources lues : {n} / {m}', 'Sources read: {n} / {m}', 'Gelesene Quellen: {n} / {m}', 'Fuentes leídas: {n} / {m}'],
  // la fin de « Construire » de la base et le cycle manuel qui manque (aerodb 294ffc1b8 : le cycle d'une zone est celui de sa source datée) : {a} est le HTML déjà sûr des sources (leur nom, en lien), {b} le lien du site
  srcBlocking: ['Sources d’un cycle passé : {a} — téléchargez d’abord le cycle {n}',
    'Sources of a past cycle: {a} — download cycle {n} first',
    'Quellen eines vergangenen Zyklus: {a} — Laden Sie zuerst Zyklus {n} herunter',
    'Fuentes de un ciclo pasado: {a} — descargue primero el ciclo {n}'
  ],
  srcMissing: ['{s} {c} manquant : téléchargez {a} sur {b}',
    '{s} {c} missing: download {a} from {b}',
    '{s} {c} fehlt: Laden Sie {a} von {b} herunter',
    '{s} {c} falta: descargue {a} en {b}'
  ],
  srcSite: {
    sia: ['le site du SIA', 'the SIA site', 'der SIA-Website', 'el sitio del SIA']
  },
  srcSiteAny: ['la page de la source', 'the source page', 'der Seite der Quelle', 'la página de la fuente'],
  staleBy: [' — à cause de {s}', ' — because of {s}', ' — wegen {s}', ' — por {s}'],
  chainAsk: [
    'Tout mettre à jour, cycle AIRAC {c} : {sets}. Pour chaque jeu, télécharger puis construire, dans cet ordre ; la taille des téléchargements n’est pas connue d’avance ; aucune purge. Puis une seule publication, si tout a réussi.{skipped}',
    'Update all, AIRAC cycle {c}: {sets}. For each data set, download then build, in this order; the size of the downloads is not known beforehand; no purge. Then one publication, if everything succeeded.{skipped}',
    'Alle aktualisieren, AIRAC-Zyklus {c}: {sets}. Für jeden Datensatz zuerst herunterladen, dann aufbauen, in dieser Reihenfolge; die Größe der Downloads ist vorab nicht bekannt; keine Bereinigung. Danach eine einzige Veröffentlichung, wenn alles gelungen ist.{skipped}',
    'Actualizar todo, ciclo AIRAC {c}: {sets}. Para cada conjunto, descargar y luego construir, en este orden; el tamaño de las descargas no se conoce de antemano; ninguna purga. Después una sola publicación, si todo salió bien.{skipped}'
  ],
  // la même question SANS dépôt de données : rien ne se publie depuis ce poste, la question ne le promet pas
  chainAskLocal: [
    'Tout mettre à jour, cycle AIRAC {c} : {sets}. Pour chaque jeu, télécharger puis construire, dans cet ordre ; la taille des téléchargements n’est pas connue d’avance ; aucune purge.{skipped}',
    'Update all, AIRAC cycle {c}: {sets}. For each data set, download then build, in this order; the size of the downloads is not known beforehand; no purge.{skipped}',
    'Alle aktualisieren, AIRAC-Zyklus {c}: {sets}. Für jeden Datensatz zuerst herunterladen, dann aufbauen, in dieser Reihenfolge; die Größe der Downloads ist vorab nicht bekannt; keine Bereinigung.{skipped}',
    'Actualizar todo, ciclo AIRAC {c}: {sets}. Para cada conjunto, descargar y luego construir, en este orden; el tamaño de las descargas no se conoce de antemano; ninguna purga.{skipped}'
  ],
  chainSkipped: ['Ignorés : {s}.', 'Skipped: {s}.', 'Übersprungen: {s}.', 'Omitidos: {s}.'],
  chainFleet: ['types de la flotte', 'the fleet’s types', 'Muster der Flotte', 'tipos de la flota'],
  // les zones du poste sont à jour, la base publiée est en retard et il y a quelque chose à envoyer : la question de « Tout mettre à jour » ne parle que de la publication
  chainAskPublish: [
    'Tout mettre à jour, cycle AIRAC {c} : les zones sont à jour, il ne reste qu’à publier la base. Une seule publication.',
    'Update all, AIRAC cycle {c}: the zones are up to date, only the publication of the base is left. One publication.',
    'Alle aktualisieren, AIRAC-Zyklus {c}: Die Zonen sind aktuell, es bleibt nur die Veröffentlichung der Basis. Eine einzige Veröffentlichung.',
    'Actualizar todo, ciclo AIRAC {c}: las zonas están al día, solo queda publicar la base. Una sola publicación.'
  ],
  chainCount: ['{n} / {m} jeux', '{n} / {m} data sets', '{n} / {m} Datensätze', '{n} / {m} conjuntos'],
  chainWord: {
    done: ['fait', 'done', 'erledigt', 'hecho'],
    nothing: ['rien de neuf', 'nothing new', 'nichts Neues', 'nada nuevo'],
    failed: ['échec', 'failed', 'fehlgeschlagen', 'fallo'],
    cancelled: ['arrêté', 'stopped', 'angehalten', 'detenido'],
    skipped: ['ignoré', 'skipped', 'übersprungen', 'omitido'],
    notrun: ['non lancé', 'not started', 'nicht gestartet', 'no iniciado'],
    running: ['en cours', 'running', 'läuft', 'en curso'],
    waiting: ['en attente', 'waiting', 'wartet', 'en espera']
  },
  chainDone: ['Tout mettre à jour terminé : {n}. {p}', 'Update all finished: {n}. {p}', 'Alle aktualisieren abgeschlossen: {n}. {p}',
    'Actualizar todo terminado: {n}. {p}'
  ],
  // « Tout mettre à jour » continue après un échec (SOG-0239, la décision de l'utilisateur : « on continue ») : les jeux sont indépendants, le bilan liste les échecs avec leur raison et « Réessayer », rien n'est publié de ce qui a échoué
  chainPartial: ['Tout mettre à jour terminé avec des échecs : {n} fait(s), {f} en échec ({list}). {p}',
    'Update all finished with failures: {n} done, {f} failed ({list}). {p}',
    'Alle aktualisieren mit Fehlern abgeschlossen: {n} erledigt, {f} fehlgeschlagen ({list}). {p}',
    'Actualizar todo terminó con fallos: {n} hecho(s), {f} con fallo ({list}). {p}'
  ],
  chainFailedAll: ['Tout mettre à jour : aucun jeu n’a réussi ({list}). Rien n’est publié.',
    'Update all: no data set succeeded ({list}). Nothing is published.',
    'Alle aktualisieren: kein Datensatz war erfolgreich ({list}). Es wird nichts veröffentlicht.',
    'Actualizar todo: ningún conjunto tuvo éxito ({list}). No se publica nada.'
  ],
  chainStopped: ['Tout mettre à jour arrêté par vos soins ({s}). Ce qui est déjà construit est gardé sur le poste ; rien n’est publié.',
    'Update all stopped by you ({s}). What is already built is kept on this workstation; nothing is published.',
    'Alle aktualisieren von Ihnen angehalten ({s}). Was bereits erstellt ist, bleibt auf dem Rechner erhalten; nichts wird veröffentlicht.',
    'Actualizar todo detenido por usted ({s}). Lo ya construido se conserva en el equipo; no se publica nada.'
  ],
  chainNotPublished: ['Non publié : {r}.', 'Not published: {r}.', 'Nicht veröffentlicht: {r}.', 'No publicado: {r}.'],
  chainReload: ['Chaîne interrompue par le rechargement : relancez « Tout mettre à jour ».',
    'Chain interrupted by the reload: start “Update all” again.',
    'Kette durch das Neuladen unterbrochen: starten Sie „Alle aktualisieren“ erneut.',
    'Cadena interrumpida por la recarga: vuelva a lanzar «Actualizar todo».'
  ],
  // le journal des opérations
  // la carte « Inventaire des données » (SOG-0010) : ce que « data » recouvre sur ce poste, en lecture seule
  // le tableau de couverture par pays (SOG-0174) : sept colonnes au plus, le reste au détail de la ligne
  cov: {
    title: ['Couverture par pays', 'Coverage by country', 'Abdeckung nach Land', 'Cobertura por país'],
    intro: [
      'Ce que la base porte aujourd’hui pour chaque pays, lu dans ses fichiers : le nombre de points, de voies, d’espaces, de FIR, de terrains avec procédures et avec couche sol (non : aucun). Touchez un pays pour voir ses sources et leur licence.',
      'What the base holds today for each country, read from its files: the number of points, airways, airspaces, FIRs, aerodromes with procedures and with a ground layer (no: none). Touch a country to see its sources and their licence.',
      'Was die Basis heute für jedes Land enthält, aus ihren Dateien gelesen: Zahl der Punkte, Strecken, Lufträume, FIR, Flugplätze mit Verfahren und mit Bodenschicht (nein: keine). Tippen Sie auf ein Land für seine Quellen und deren Lizenz.',
      'Lo que la base contiene hoy para cada país, leído de sus archivos: número de puntos, aerovías, espacios, FIR, aeródromos con procedimientos y con capa de suelo (no: ninguno). Toque un país para ver sus fuentes y su licencia.'
    ],
    no: ['non', 'no', 'nein', 'no'],
    country: ['Pays', 'Country', 'Land', 'País'],
    col: {
      points: ['Points', 'Points', 'Punkte', 'Puntos'],
      airways: ['Voies', 'Airways', 'Strecken', 'Aerovías'],
      airspaces: ['Espaces', 'Airspaces', 'Lufträume', 'Espacios'],
      fir: ['FIR', 'FIR', 'FIR', 'FIR'],
      procedures: ['Procédures', 'Procedures', 'Verfahren', 'Procedimientos'],
      ground: ['Sol', 'Ground', 'Boden', 'Suelo']
    },
    cycle: ['Cycle', 'Cycle', 'Zyklus', 'Ciclo'],
    parser: ['analyseur v{n}', 'parser v{n}', 'Parser v{n}', 'analizador v{n}'],
    also: ['Aussi', 'Also', 'Außerdem', 'También'],
    alsoLine: ['{a} terrains · {n} balises · {v} points VFR', '{a} aerodromes · {n} navaids · {v} VFR points',
      '{a} Flugplätze · {n} Funkfeuer · {v} VFR-Punkte', '{a} aeródromos · {n} radioayudas · {v} puntos VFR'
    ],
    sources: ['Sources lues', 'Sources read', 'Gelesene Quellen', 'Fuentes leídas'],
    noSource: ['Aucune source lue.', 'No source read.', 'Keine Quelle gelesen.', 'Ninguna fuente leída.'],
    notYet: ['Pas encore lues', 'Not read yet', 'Noch nicht gelesen', 'Aún sin leer'],
    loading: ['Lecture en cours…', 'Reading…', 'Lesen läuft…', 'Leyendo…'],
    busy: ['Le lanceur a un autre travail en cours : relisez quand il aura fini.',
      'The launcher is busy with another job: read again when it is over.',
      'Der Launcher hat einen anderen Auftrag: lesen Sie erneut, wenn er fertig ist.',
      'El lanzador está ocupado con otro trabajo: vuelva a leer cuando termine.'
    ],
    unread: ['Le tableau n’a pas pu être lu.', 'The table could not be read.', 'Die Tabelle konnte nicht gelesen werden.',
      'No se pudo leer la tabla.'
    ],
    reload: ['Relire', 'Read again', 'Erneut lesen', 'Volver a leer'],
    noLauncher: ['Le tableau se lit au lanceur du poste : lancez-le pour le voir.',
      'The table is read from the workstation’s launcher: start it to see it.',
      'Die Tabelle wird vom Launcher des Rechners gelesen: Starten Sie ihn, um sie zu sehen.',
      'La tabla se lee en el lanzador del equipo: inícielo para verla.'
    ],
    unknownVerb: ['Ce lanceur ne connaît pas encore cette lecture : relancez-le avec la dernière version.',
      'This launcher does not know this reading yet: restart it with the latest version.',
      'Dieser Launcher kennt diese Abfrage noch nicht: Starten Sie ihn mit der neuesten Version neu.',
      'Este lanzador aún no conoce esta lectura: reinícielo con la última versión.'
    ]
  },
  inventory: {
    title: ['Inventaire des données', 'Data inventory', 'Dateninventar', 'Inventario de datos'],
    intro: [
      'Ce que « data » recouvre sur ce poste : sept emplacements, leur taille et s’ils sont suivis par le dépôt. Rien n’est lu dans un fichier ; rien n’est déplacé sans votre confirmation.',
      'What “data” covers on this workstation: seven places, their size and whether the repository tracks them. No file is read; nothing is moved without your confirmation.',
      'Was „data“ auf diesem Rechner umfasst: sieben Orte, ihre Größe und ob das Repository sie verfolgt. Keine Datei wird gelesen; ohne Ihre Bestätigung wird nichts verschoben.',
      'Lo que abarca «data» en este puesto: siete lugares, su tamaño y si el repositorio los sigue. No se lee ningún archivo; no se mueve nada sin su confirmación.'
    ],
    // « Ranger les sources brutes » (SOG-0030) : le verbe base/move-sources du lanceur, d'abord à blanc, puis sur confirmation
    move: {
      hint: [
        'Ranger les fichiers XML bruts du SIA de data/sia/ dans data/local/sources/sia/<cycle>/ : chaque fichier est copié, vérifié, puis l’ancien retiré (gardé s’il est suivi par git). Rien n’est supprimé.',
        'Put the raw SIA XML files of data/sia/ into data/local/sources/sia/<cycle>/: each file is copied, checked, then the old one removed (kept if git tracks it). Nothing is deleted.',
        'Die rohen SIA-XML-Dateien aus data/sia/ in data/local/sources/sia/<cycle>/ ablegen: Jede Datei wird kopiert, geprüft, dann die alte entfernt (behalten, wenn git sie verfolgt). Nichts wird gelöscht.',
        'Guardar los archivos XML brutos del SIA de data/sia/ en data/local/sources/sia/<cycle>/: cada archivo se copia, se verifica y se retira el antiguo (se conserva si git lo sigue). No se borra nada.'
      ],
      plan: ['Ranger les sources brutes', 'Put the raw sources away', 'Rohquellen ablegen', 'Guardar las fuentes brutas'],
      planUndo: ['Remettre à leur place', 'Put them back', 'Zurücklegen', 'Devolverlas a su sitio'],
      planning: ['Plan en cours…', 'Planning…', 'Plan wird erstellt…', 'Preparando el plan…'],
      running: ['Rangement en cours…', 'Working…', 'Wird abgelegt…', 'Guardando…'],
      confirm: ['Ranger', 'Put away', 'Ablegen', 'Guardar'],
      confirmUndo: ['Remettre', 'Put back', 'Zurücklegen', 'Devolver'],
      cancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar'],
      ask: ['Ranger {n} fichier(s) ({b}) ? Chacun est copié dans data/local/sources/sia/<cycle>/, vérifié, puis l’ancien retiré.',
        'Put {n} file(s) ({b}) away? Each is copied into data/local/sources/sia/<cycle>/, checked, then the old one removed.',
        '{n} Datei(en) ({b}) ablegen? Jede wird nach data/local/sources/sia/<cycle>/ kopiert, geprüft, dann die alte entfernt.',
        '¿Guardar {n} archivo(s) ({b})? Cada uno se copia en data/local/sources/sia/<cycle>/, se verifica y se retira el antiguo.'
      ],
      askUndo: ['Remettre {n} fichier(s) ({b}) à leur place d’origine ? Chacun est copié, vérifié, puis celui du rangement retiré.',
        'Put {n} file(s) ({b}) back where they came from? Each is copied, checked, then the one that was put away is removed.',
        '{n} Datei(en) ({b}) an ihren ursprünglichen Ort zurücklegen? Jede wird kopiert, geprüft, dann die abgelegte entfernt.',
        '¿Devolver {n} archivo(s) ({b}) a su sitio de origen? Cada uno se copia, se verifica y se retira el guardado.'
      ],
      nothing: ['Rien à ranger : aucun fichier XML brut du SIA à la racine de data/sia/.',
        'Nothing to put away: no raw SIA XML file at the root of data/sia/.',
        'Nichts abzulegen: keine rohe SIA-XML-Datei im Stamm von data/sia/.',
        'Nada que guardar: ningún archivo XML bruto del SIA en la raíz de data/sia/.'
      ],
      nothingUndo: ['Rien à remettre : aucun rangement noté, ou déjà remis.',
        'Nothing to put back: no move noted, or already put back.',
        'Nichts zurückzulegen: keine Ablage vermerkt oder bereits zurückgelegt.',
        'Nada que devolver: ningún guardado anotado, o ya devuelto.'
      ],
      done: ['{n} fichier(s) rangé(s) ({b}).', '{n} file(s) put away ({b}).', '{n} Datei(en) abgelegt ({b}).',
        '{n} archivo(s) guardado(s) ({b}).'
      ],
      doneUndo: ['{n} fichier(s) remis à leur place ({b}).', '{n} file(s) put back ({b}).', '{n} Datei(en) zurückgelegt ({b}).',
        '{n} archivo(s) devuelto(s) ({b}).'
      ],
      already: ['{n} déjà au bon endroit.', '{n} already in the right place.', '{n} bereits am richtigen Ort.', '{n} ya en su sitio.'],
      kept: ['{n} ancien(s) gardé(s) : suivi(s) par git.', '{n} old one(s) kept: tracked by git.', '{n} alte behalten: von git verfolgt.',
        '{n} antiguo(s) conservado(s): seguido(s) por git.'
      ],
      refused: ['{n} refusé(s) :', '{n} refused:', '{n} abgelehnt:', '{n} rechazado(s):'],
      more: ['… et {n} autre(s)', '… and {n} more', '… und {n} weitere', '… y {n} más'],
      why: {
        present: ['le chemin d’origine est pris', 'the original path is taken', 'der ursprüngliche Pfad ist belegt',
          'la ruta de origen está ocupada'
        ],
        different: ['un autre fichier de même nom est déjà là', 'another file of the same name is already there',
          'eine andere Datei gleichen Namens ist schon da', 'ya hay otro archivo con el mismo nombre'
        ],
        missing: ['le fichier n’est plus là', 'the file is no longer there', 'die Datei ist nicht mehr da', 'el archivo ya no está'],
        'unsafe-path': ['chemin refusé', 'path refused', 'Pfad abgelehnt', 'ruta rechazada'],
        'too-large': ['trop gros', 'too large', 'zu groß', 'demasiado grande'],
        'sha-mismatch': ['la copie diffère de l’original', 'the copy differs from the original', 'die Kopie weicht vom Original ab',
          'la copia difiere del original'
        ],
        'write-failed': ['écriture impossible', 'could not write', 'Schreiben nicht möglich', 'no se pudo escribir'],
        other: ['raison inconnue', 'unknown reason', 'unbekannter Grund', 'motivo desconocido']
      },
      reason: {
        cancelled: ['Arrêté avant la fin.', 'Stopped before the end.', 'Vor dem Ende abgebrochen.', 'Detenido antes del final.'],
        failed: ['Rien n’a pu être déplacé.', 'Nothing could be moved.', 'Nichts konnte verschoben werden.', 'No se pudo mover nada.'],
        partial: ['Fait en partie : voir les refusés.', 'Partly done: see the refused ones.',
          'Teilweise erledigt: siehe die abgelehnten.', 'Hecho en parte: vea los rechazados.'
        ]
      },
      refusal: {
        forbidden: ['Le lanceur refuse : ce geste se fait depuis le poste, pas depuis un appareil apparié.',
          'The launcher refuses: this is done from the workstation, not from a paired device.',
          'Der Starter lehnt ab: Das geht vom Rechner aus, nicht von einem gekoppelten Gerät.',
          'El lanzador rechaza: esto se hace desde el puesto, no desde un dispositivo emparejado.'
        ],
        busy: ['Un autre travail du lanceur tourne : réessayez à sa fin.', 'Another launcher job is running: try again when it ends.',
          'Ein anderer Starter-Auftrag läuft: Versuchen Sie es nach seinem Ende erneut.',
          'Otro trabajo del lanzador está en curso: inténtelo cuando termine.'
        ],
        unknown: ['Ce lanceur ne connaît pas ce rangement : relancez-le à jour.',
          'This launcher does not know this move: restart it up to date.',
          'Dieser Starter kennt diese Ablage nicht: Starten Sie ihn aktuell neu.',
          'Este lanzador no conoce este guardado: reinícielo actualizado.'
        ],
        failed: ['Le lanceur n’a pas pu faire ce rangement.', 'The launcher could not do this move.',
          'Der Starter konnte diese Ablage nicht ausführen.', 'El lanzador no pudo hacer este guardado.'
        ],
        sync: ['Une fusion est en attente dans data/ : rien n’est déplacé, synchronisez d’abord.',
          'A merge is pending in data/: nothing is moved, synchronise first.',
          'In data/ steht eine Zusammenführung aus: Nichts wird verschoben, zuerst synchronisieren.',
          'Hay una fusión pendiente en data/: no se mueve nada, sincronice primero.'
        ],
        noLauncher: [
          'Lanceur non appairé : le rangement se fait depuis le poste qui porte le lanceur, cette carte est en lecture seule ici.',
          'Launcher not paired: the move is done from the workstation that carries the launcher, this card is read only here.',
          'Starter nicht gekoppelt: Die Ablage erfolgt am Rechner mit dem Starter, diese Karte ist hier nur lesbar.',
          'Lanzador no emparejado: el guardado se hace desde el puesto que lleva el lanzador, esta tarjeta es de solo lectura aquí.'
        ],
        unknownVerb: ['Verbe inconnu de ce lanceur : relancez-le à jour pour ranger les sources brutes.',
          'Verb unknown to this launcher: restart it up to date to put the raw sources away.',
          'Verb diesem Starter unbekannt: Starten Sie ihn aktuell neu, um die Rohquellen abzulegen.',
          'Verbo desconocido para este lanzador: reinícielo actualizado para guardar las fuentes brutas.'
        ],
        gateBusy: ['Une opération est en cours : attendez sa fin.', 'An operation is running: wait for it to end.',
          'Ein Vorgang läuft: Warten Sie sein Ende ab.', 'Hay una operación en curso: espere a que termine.'
        ]
      }
    },
    loading: ['Lecture de l’inventaire…', 'Reading the inventory…', 'Inventar wird gelesen…', 'Leyendo el inventario…'],
    unread: ['Inventaire illisible : le lanceur de ce poste ne répond pas, ou refuse. Rien n’est deviné.',
      'Inventory unreadable: this workstation’s launcher does not answer, or refuses. Nothing is guessed.',
      'Inventar nicht lesbar: Der Starter dieses Rechners antwortet nicht oder lehnt ab. Es wird nichts geraten.',
      'Inventario ilegible: el lanzador de este puesto no responde, o rechaza. No se adivina nada.'
    ],
    total: ['Total mesuré : {n}', 'Total measured: {n}', 'Gemessen insgesamt: {n}', 'Total medido: {n}'],
    absent: ['absent', 'absent', 'nicht vorhanden', 'ausente'],
    atLeast: ['au moins {n}', 'at least {n}', 'mindestens {n}', 'al menos {n}'],
    place: {
      repo: ['Dépôt des données (data/)', 'Data repository (data/)', 'Datenrepository (data/)', 'Repositorio de datos (data/)'],
      local: ['Local au poste (data/local/)', 'Local to the workstation (data/local/)', 'Lokal am Rechner (data/local/)',
        'Local al puesto (data/local/)'
      ],
      raw: ['Sources brutes du SIA (data/sia/*.xml, *.zip)', 'Raw SIA sources (data/sia/*.xml, *.zip)',
        'SIA-Rohquellen (data/sia/*.xml, *.zip)', 'Fuentes brutas del SIA (data/sia/*.xml, *.zip)'
      ],
      cache: ['Copie de l’appareil (navigateur)', 'This device’s copy (browser)', 'Kopie dieses Geräts (Browser)',
        'Copia del dispositivo (navegador)'
      ],
      suite: ['Dossiers de travail de la suite', 'The suite’s working folders', 'Arbeitsordner der Suite',
        'Carpetas de trabajo de la suite'
      ],
      downloads: ['Téléchargements', 'Downloads', 'Downloads', 'Descargas'],
      backup: ['Sauvegardes laissées (data_avant_…)', 'Backups left behind (data_avant_…)', 'Hinterlassene Sicherungen (data_avant_…)',
        'Copias dejadas (data_avant_…)'
      ]
    },
    state: {
      tracked: ['suivi', 'tracked', 'verfolgt', 'seguido'],
      local: ['local', 'local', 'lokal', 'local'],
      outside: ['hors dépôt', 'outside the repository', 'außerhalb des Repositorys', 'fuera del repositorio'],
      unknown: ['état inconnu', 'state unknown', 'Status unbekannt', 'estado desconocido']
    },
    writer: {
      'launcher+pilots': ['écrit par le lanceur et les pilotes', 'written by the launcher and the pilots',
        'vom Starter und den Piloten geschrieben', 'escrito por el lanzador y los pilotos'
      ],
      launcher: ['écrit par le lanceur', 'written by the launcher', 'vom Starter geschrieben', 'escrito por el lanzador'],
      user: ['déposé à la main', 'dropped in by hand', 'von Hand abgelegt', 'depositado a mano'],
      app: ['écrit par l’appli', 'written by the app', 'von der App geschrieben', 'escrito por la app'],
      suite: ['écrit par la suite SOG', 'written by the suite', 'von der Suite geschrieben', 'escrito por la suite'],
      restoration: ['laissé par une restauration', 'left by a restoration', 'von einer Wiederherstellung hinterlassen',
        'dejado por una restauración'
      ],
      other: ['écrivain inconnu', 'writer unknown', 'Schreiber unbekannt', 'escritor desconocido']
    }
  },
  journal: ['Journal', 'Journal', 'Protokoll', 'Diario'],
  journalEmpty: ['Aucune opération pour le moment.', 'No operation yet.', 'Noch kein Vorgang.', 'Ninguna operación por ahora.'],
  opVerb: {
    build: ['Construire', 'Build', 'Aufbauen', 'Construir'],
    download: ['Télécharger', 'Download', 'Herunterladen', 'Descargar'],
    purge: ['Purger', 'Purge', 'Bereinigen', 'Purgar'],
    publish: ['Publier', 'Publish', 'Veröffentlichen', 'Publicar'],
    update: ['Mettre à jour', 'Update', 'Aktualisieren', 'Actualizar'],
    pickup: ['Prendre le fichier', 'Take the file', 'Datei übernehmen', 'Tomar el archivo']
  },
  opResult: {
    running: ['en cours', 'running', 'läuft', 'en curso'],
    done: ['terminée', 'done', 'abgeschlossen', 'terminada'],
    partial: ['partielle', 'partial', 'teilweise', 'parcial'],
    failed: ['échec', 'failed', 'fehlgeschlagen', 'fallo'],
    cancelled: ['arrêtée', 'stopped', 'angehalten', 'detenida'],
    stopped: ['arrêtée par une erreur', 'stopped by an error', 'durch einen Fehler angehalten', 'detenida por un error'], // SOG-0837
    interrupted: ['interrompue', 'interrupted', 'unterbrochen', 'interrumpida'],
    nothing: ['rien à faire', 'nothing to do', 'nichts zu tun', 'nada que hacer']
  },
  // la carte de l'opération en cours que le lanceur refuse de doubler (SOG-0245) : laquelle, depuis quand, où elle en est, si elle répond ; Voir, Arrêter, Libérer
  busy: {
    // SOG-0916 b : la phrase de la carte (« Le lanceur est pris : … ») et « Votre demande partira… » viennent du cadre (ctx.launcher.busy.text, frame/lib/busy.js : quatre langues, durée mise en forme par lui) ;
    // le lien « Travaux du lanceur (n) » de ctx.launcher.busy.link
    started: ['Démarrée : {t}', 'Started: {t}', 'Gestartet: {t}', 'Iniciada: {t}'],
    step: ['Étape : {s}', 'Step: {s}', 'Schritt: {s}', 'Paso: {s}'],
    alive: ['Toujours vivante', 'Still alive', 'Läuft noch', 'Sigue viva'],
    quiet: ['Silencieuse depuis {t} min', 'Silent for {t} min', 'Seit {t} min ohne Lebenszeichen', 'Sin señales desde hace {t} min'],
    stuck: ['Ne répond plus (silencieuse depuis {t} min)', 'Not responding any more (silent for {t} min)',
      'Antwortet nicht mehr (seit {t} min ohne Lebenszeichen)', 'Ya no responde (sin señales desde hace {t} min)'
    ],
    gone: ['Ne répond plus : son processus a disparu', 'Not responding any more: its process is gone',
      'Antwortet nicht mehr: der Prozess ist verschwunden',
      'Ya no responde: su proceso ha desaparecido'
    ],
    cancelling: ['Arrêt demandé : elle s’arrêtera à sa prochaine vérification.', 'Stop requested: it will stop at its next check.',
      'Anhalten angefordert: der Vorgang hält bei der nächsten Prüfung an.',
      'Parada solicitada: se detendrá en su próxima comprobación.'
    ],
    see: ['Voir', 'View', 'Ansehen', 'Ver'],
    stop: ['Arrêter', 'Stop', 'Anhalten', 'Detener'],
    release: ['Libérer', 'Release', 'Freigeben', 'Liberar'],
    hide: ['Masquer', 'Hide', 'Ausblenden', 'Ocultar'],
    aliveFirst: ['Arrêtez d’abord l’opération : elle a donné signe de vie il y a {t} min.',
      'Stop the operation first: it gave a sign of life {t} min ago.',
      'Halten Sie den Vorgang zuerst an: er hat vor {t} min ein Lebenszeichen gegeben.',
      'Detenga primero la operación: dio señales de vida hace {t} min.'
    ],
    released: ['Opération libérée : vous pouvez en lancer une autre.', 'Operation released: you can start another one.',
      'Vorgang freigegeben: Sie können einen anderen starten.', 'Operación liberada: puede iniciar otra.'
    ],
    ended: ['Cette opération est terminée.', 'That operation has ended.', 'Dieser Vorgang ist beendet.', 'Esa operación ha terminado.'],
    // la cause suit, dite par le cadre (ctx.launcher.state) : « ne répond pas » n'est jamais écrit ici (SOG-0929)
    seeFailed: ['L’opération n’a pas pu être relue.',
      'The operation could not be read.',
      'Der Vorgang konnte nicht gelesen werden.', 'No se pudo leer la operación.'
    ],
    stopFailed: ['L’arrêt n’a pas pu être demandé au lanceur.', 'The stop could not be requested from the launcher.',
      'Das Anhalten konnte beim Starter nicht angefordert werden.', 'No se pudo pedir la parada al lanzador.'
    ],
    releaseFailed: ['Le lanceur n’a pas pu libérer l’opération.', 'The launcher could not release the operation.',
      'Der Starter konnte den Vorgang nicht freigeben.', 'El lanzador no pudo liberar la operación.'
    ],
    // les jeux et les verbes que le lanceur nomme par identifiant (les jeux de la base et des procédures ont déjà leur nom : TX.groups, TX.setLabel)
    sets: {
      route: ['Route (RAD, FRA)', 'Route (RAD, FRA)', 'Route (RAD, FRA)', 'Ruta (RAD, FRA)'],
      weather: ['Météo', 'Weather', 'Wetter', 'Meteorología']
    },
    verbs: {
      fetch: ['Télécharger', 'Download', 'Herunterladen', 'Descargar'],
      build: ['Construire', 'Build', 'Aufbauen', 'Construir'],
      purge: ['Purger', 'Purge', 'Bereinigen', 'Purgar'],
      publish: ['Publier', 'Publish', 'Veröffentlichen', 'Publicar'],
      pickup: ['Prendre le fichier', 'Take the file', 'Datei übernehmen', 'Tomar el archivo'],
      status: ['Relever l’état', 'Read the state', 'Zustand erfassen', 'Leer el estado'],
      world: ['Prévision mondiale', 'World forecast', 'Weltweite Vorhersage', 'Pronóstico mundial'],
      'import-rad': ['Importer', 'Import', 'Importieren', 'Importar']
    }
  },
  // SOG-0568 : les trois états d'un pays (à jour ; à jour, relecture possible ; à faire) — ce qu'une relecture (sans téléchargement) ou une mise à jour (une page) apporte, en mots du pilote ; les phrases des gains viennent du lanceur (tools/base_gains.py)
  gn: {
    stateRedo: ['à jour · relecture possible', 'up to date · reread possible', 'aktuell · erneutes Einlesen möglich',
      'al día · relectura posible'
    ],
    stateUpd: ['à jour · complément possible', 'up to date · supplement possible', 'aktuell · Ergänzung möglich',
      'al día · complemento posible'
    ],
    redoLine: ['Une relecture apporte : {list}.', 'A reread brings: {list}.', 'Ein erneutes Einlesen bringt: {list}.',
      'Una relectura aporta: {list}.'
    ],
    redoNote: [`Sans téléchargement. ${REPLACED[0]}`, `No download. ${REPLACED[1]}`, `Ohne Download. ${REPLACED[2]}`, `Sin descarga. ${REPLACED[3]}`],
    allNote: ['Sans téléchargement · environ {t} · la lecture actuelle est remplacée',
      'No download · about {t} · the current reading is replaced', 'Ohne Download · etwa {t} · die aktuelle Lesung wird ersetzt',
      'Sin descarga · unos {t} · la lectura actual se reemplaza'
    ],
    allNoteBare: ['Sans téléchargement · la lecture actuelle est remplacée', 'No download · the current reading is replaced',
      'Ohne Download · die aktuelle Lesung wird ersetzt', 'Sin descarga · la lectura actual se reemplaza'
    ],
    // SOG-0772 : sous la phrase de la coche, ce que la mise à jour apportera une fois la coche posée (les mots de l'ergonome, la forme de updLine : le cas `stale` du lanceur est une mise à jour, pas une relecture)
    afterTick: ['Ensuite, une mise à jour apporte : {list}.', 'Then an update brings: {list}.',
      'Danach bringt eine Aktualisierung: {list}.', 'Después, una actualización aporta: {list}.'
    ],
    updLine: ['Une mise à jour apporte : {list}.', 'An update brings: {list}.', 'Eine Aktualisierung bringt: {list}.',
      'Una actualización aporta: {list}.'
    ],
    updNote: ['Avec téléchargement d’une page.', 'With the download of one page.', 'Mit dem Download einer Seite.',
      'Con la descarga de una página.'
    ],
    // SOG-0777 (l'ergonome, 2 déc.) : une ligne de gain qui porte `pages` (le nombre de documents repris, compté par le lanceur) dit « Avec téléchargement de {n} pages. » (de 2 à 20) ; et la lecture actuelle y est REMPLACÉE, les données d'avant ne sont pas « gardées »
    updNotePages: ['Avec téléchargement de {n} pages.', 'With the download of {n} pages.', 'Mit dem Download von {n} Seiten.',
      'Con la descarga de {n} páginas.'
    ],
    replaced: REPLACED,
    keep: ['Les données d’avant sont gardées.', 'The previous data are kept.', 'Die bisherigen Daten bleiben erhalten.',
      'Los datos anteriores se conservan.'
    ],
    btnRedo: ['Relire ce pays', 'Reread this country', 'Dieses Land erneut einlesen', 'Releer este país'],
    rereadAll: ['Relire tous les pays ({n})', 'Reread all countries ({n})', 'Alle Länder erneut einlesen ({n})',
      'Releer todos los países ({n})'
    ],
    run: ['Relecture', 'Reread', 'Erneutes Einlesen', 'Relectura'],
    runStep: ['Sans téléchargement', 'No download', 'Ohne Download', 'Sin descarga'],
    pgReread: ['Relecture du pays…', 'Rereading the country…', 'Das Land wird erneut eingelesen…', 'Releyendo el país…'],
    thReread: ['relu à {t}', 'reread at {t}', 'um {t} erneut eingelesen', 'releído a las {t}'],
    word: ['relecture', 'reread', 'erneutes Einlesen', 'relectura']
  },
  // le lot B de SOG-0262 : les gestes de la fiche d'un pays, « ce qui reste à faire ce mois-ci », la fermeture de la fiche, la légende repliée, la lecture d'une archive DIRCAM
  cwb: {
    close: ['Fermer', 'Close', 'Schließen', 'Cerrar'],
    legendMore: ['Autres signes de la carte', 'Other signs of the map', 'Weitere Zeichen der Karte', 'Otros signos del mapa'],
    update: ['Mettre à jour ce pays', 'Update this country', 'Dieses Land aktualisieren', 'Actualizar este país'],
    depositReason: ['Construit sur un dépôt à la main : l’édition du site n’est pas connue.',
      'Built on a hand deposit: the edition of the site is not known.',
      'Auf einer Hinterlegung von Hand erstellt: die Ausgabe der Webseite ist unbekannt.',
      'Construido sobre un depósito a mano: la edición del sitio es desconocida.'
    ],
    updateZone: ['Mettre à jour cette zone', 'Update this zone', 'Diese Zone aktualisieren', 'Actualizar esta zona'],
    // tant que le pays n'a jamais été construit (l'ergonome, 14 déc. 2026) ; « Mettre à jour » ensuite
    build: ['Construire ce pays', 'Build this country', 'Dieses Land erstellen', 'Construir este país'],
    buildZone: ['Construire cette zone', 'Build this zone', 'Diese Zone erstellen', 'Construir esta zona'],
    updateNat: ['Lire les routes NAT du jour', 'Read the NAT tracks of the day', 'Die NAT-Routen des Tages lesen',
      'Leer las rutas NAT del día'
    ],
    doLine: ['Ce que fait ce bouton : {l}.', 'What this button does: {l}.', 'Was diese Schaltfläche tut: {l}.',
      'Lo que hace este botón: {l}.'
    ],
    doDl: ['télécharger ce qui manque', 'download what is missing', 'Fehlendes herunterladen', 'descargar lo que falta'],
    doBuild: ['reconstruire ce pays', 'rebuild this country', 'dieses Land neu bauen', 'reconstruir este país'],
    // SOG-0746 amendé : le paquet complet de CE pays, pris par le même geste (la ligne de la fiche dit le poids et porte « Annuler ce paquet »)
    doPkg: ['prendre le paquet complet de ce pays', 'take the complete package of this country',
      'das vollständige Paket dieses Landes holen',
      'tomar el paquete completo de este país'
    ],
    upToDate: ['Ce pays est à jour : rien à faire.', 'This country is up to date: nothing to do.',
      'Dieses Land ist aktuell: nichts zu tun.',
      'Este país está al día: nada que hacer.'
    ],
    // un pays DÉJÀ construit sans le fichier à la main de sa source : ce n'est pas une porte fermée, la base est faite ; le fichier ajoute les points et les voies, quand l'utilisateur veut
    waitsFileBuilt: [
      'Ce bouton s’active quand le fichier est pris.',
      'This button turns on once the file is taken.',
      'Diese Schaltfläche wird aktiv, sobald die Datei übernommen ist.',
      'Este botón se activa cuando el archivo está tomado.'
    ],
    waitsFilesBuilt: [
      'Ce bouton s’active quand les fichiers sont pris.',
      'This button turns on once the files are taken.',
      'Diese Schaltfläche wird aktiv, sobald die Dateien übernommen sind.',
      'Este botón se activa cuando los archivos están tomados.'
    ],
    waitsFile: ['Ce pays attend un fichier : prenez-le d’abord.', 'This country waits for a file: take it first.',
      'Dieses Land wartet auf eine Datei: holen Sie sie zuerst.', 'Este país espera un archivo: tómelo primero.'
    ],
    // SOG-0745 : un pays dont la source se lit par le geste EAD : la mise à jour ne la lit jamais ; le geste est plus bas, sur la fiche
    waitsEad: ['La lecture avec l’EAD est un geste de la fiche, plus bas : elle n’est pas dans la mise à jour.',
      'Reading with the EAD is a gesture of the sheet, below: it is not part of the update.',
      'Das Lesen mit dem EAD ist eine Geste des Blatts, weiter unten: es gehört nicht zur Aktualisierung.',
      'La lectura con el EAD es un gesto de la ficha, más abajo: no forma parte de la actualización.'
    ],
    // SOG-0773 : « Non lu sans la coche : {s}. » (l'ergonome, 02/12) ; {s} : le nom d'éditeur du bloc de source, séparés par des virgules ; la coche est nommée comme waitsTick la nomme
    unreadNoTick: ['Non lu sans la coche : {s}.', 'Not read without the tick: {s}.', 'Ohne das Häkchen nicht gelesen: {s}.',
      'No leído sin la casilla: {s}.'
    ],
    waitsTick: ['Ce pays attend la coche d’usage personnel : cochez-la d’abord.',
      'This country waits for the personal-use tick: tick it first.',
      'Dieses Land wartet auf das Häkchen für den persönlichen Gebrauch: kreuzen Sie es zuerst an.',
      'Este país espera la casilla de uso personal: márquela primero.'
    ],
    // les gestes d'un fichier pris à la main
    seenLine: ['Un fichier de cette source attend dans Téléchargements.', 'A file of this source waits in Downloads.',
      'Eine Datei dieser Quelle wartet in Downloads.', 'Un archivo de esta fuente espera en Descargas.'
    ],
    failedBare: ['Le téléchargement de cette source a échoué', 'The download of this source failed',
      'Das Herunterladen dieser Quelle ist fehlgeschlagen', 'La descarga de esta fuente falló'
    ],
    failedLine: ['Le téléchargement de cette source a échoué : {r}', 'The download of this source failed: {r}',
      'Das Herunterladen dieser Quelle ist fehlgeschlagen: {r}', 'La descarga de esta fuente falló: {r}'
    ],
    // « ce qui reste à faire ce mois-ci » : sous la carte, avant les paquets
    todoTitle: ['Ce qui reste à faire ce mois-ci', 'What is left to do this month', 'Was diesen Monat noch zu tun ist',
      'Lo que queda por hacer este mes'
    ],
    todoHead: ['Cycle AIRAC {c} · {n} faits sur {m}', 'AIRAC cycle {c} · {n} of {m} done', 'AIRAC-Zyklus {c} · {n} von {m} erledigt',
      'Ciclo AIRAC {c} · {n} de {m} hechos'
    ],
    todoAll: ['Tout est fait pour ce cycle.', 'Everything is done for this cycle.', 'Für diesen Zyklus ist alles erledigt.',
      'Todo está hecho para este ciclo.'
    ],
    todoLoading: ['Lecture de la liste du cycle…', 'Reading the list of the cycle…', 'Die Liste des Zyklus wird gelesen…',
      'Leyendo la lista del ciclo…'
    ],
    todoBusy: ['La liste du cycle sera lue quand l’opération en cours aura fini.',
      'The list of the cycle will be read when the running operation ends.',
      'Die Liste des Zyklus wird gelesen, wenn der laufende Vorgang beendet ist.',
      'La lista del ciclo se leerá cuando termine la operación en curso.'
    ],
    // la liste du lanceur est d'un autre cycle que le cycle en vigueur de l'en-tête : ni barre verte ni compte, une ligne grise (aucun geste promis)
    todoOtherCycle: ['Le lanceur donne encore la liste du cycle {a} : celle du cycle {b} n’est pas lue.',
      'The launcher still gives the list of cycle {a}: the one of cycle {b} has not been read.',
      'Der Launcher liefert noch die Liste des Zyklus {a}: die des Zyklus {b} wurde nicht gelesen.',
      'El lanzador aún da la lista del ciclo {a}: la del ciclo {b} no se ha leído.'
    ],
    todoUnread: ['La liste du cycle n’a pas pu être lue.', 'The list of the cycle could not be read.',
      'Die Liste des Zyklus konnte nicht gelesen werden.',
      'No se pudo leer la lista del ciclo.'
    ],
    todoDone: ['Déjà faits ({n})', 'Already done ({n})', 'Schon erledigt ({n})', 'Ya hechos ({n})'],
    kind: {
      hand: ['attend votre main', 'waits for your hand', 'wartet auf Ihre Hand', 'espera su mano'],
      ead: ['à lire avec l’EAD', 'to read with the EAD', 'mit dem EAD zu lesen', 'por leer con el EAD'],
      pkg: ['paquet à prendre', 'package to take', 'Paket zu holen', 'paquete por tomar'],
      late: ['en retard', 'late', 'verspätet', 'atrasado'],
      build: ['à construire', 'to build', 'zu erstellen', 'por construir'],
      publish: ['à publier', 'to publish', 'zu veröffentlichen', 'por publicar'],
      done: ['fait', 'done', 'erledigt', 'hecho']
    },
    badge: {
      auto: ['pris par le lanceur', 'taken by the launcher', 'vom Starter geholt', 'tomado por el lanzador'],
      hand: ['à la main', 'by hand', 'von Hand', 'a mano'],
      local: ['sur ce poste', 'on this workstation', 'auf diesem Rechner', 'en este equipo'],
      ead: ['avec l’EAD', 'with the EAD', 'mit dem EAD', 'con el EAD'],
      package: ['à votre demande', 'at your request', 'auf Anforderung', 'a petición suya']
    },
    dlLateDates: ['en retard : fichier du {f}, le cycle est du {c}', 'late: file of {f}, the cycle is of {c}',
      'verspätet: Datei vom {f}, der Zyklus ist vom {c}', 'atrasado: archivo del {f}, el ciclo es del {c}'
    ],
    buildCount: ['{u} sur {n} à jour', '{u} of {n} up to date', '{u} von {n} aktuell', '{u} de {n} al día'],
    pubSent: ['{p} envoyé(s)', '{p} sent', '{p} gesendet', '{p} enviado(s)'],
    pubTodo: ['{u} pas encore envoyé(s)', '{u} not sent yet', '{u} noch nicht gesendet', '{u} aún sin enviar'],
    pubUnknown: ['pas lu', 'not read', 'nicht gelesen', 'sin leer'],
    pubNone: ['rien à publier', 'nothing to publish', 'nichts zu veröffentlichen', 'nada que publicar'],
    buildNone: ['aucun pays construit d’après cette source', 'no country built from this source', 'kein Land aus dieser Quelle erstellt',
      'ningún país construido con esta fuente'
    ],
    // la lecture d'une archive zip choisie sur la ligne DIRCAM : seul le membre de l'ENR 5.7 est lu et envoyé, jamais l'archive
    zip: {
      'not-zip': ['Ce fichier n’est ni l’ENR 5.7 en PDF, ni une archive zip : rien n’a été envoyé.',
        'This file is neither the ENR 5.7 PDF nor a zip archive: nothing was sent.',
        'Diese Datei ist weder die ENR 5.7 als PDF noch ein Zip-Archiv: nichts wurde gesendet.',
        'Este archivo no es ni la ENR 5.7 en PDF ni un archivo zip: no se envió nada.'
      ],
      truncated: ['Cette archive est tronquée (téléchargement interrompu ?) : rien n’a été envoyé.',
        'This archive is truncated (interrupted download?): nothing was sent.',
        'Dieses Archiv ist abgeschnitten (Download unterbrochen?): nichts wurde gesendet.',
        'Este archivo está truncado (¿descarga interrumpida?): no se envió nada.'
      ],
      unsupported: [
        'Cette archive est chiffrée, en plusieurs volumes ou compressée d’une façon que le navigateur ne lit pas : rien n’a été envoyé.',
        'This archive is encrypted, in several volumes or compressed in a way the browser cannot read: nothing was sent.',
        'Dieses Archiv ist verschlüsselt, mehrteilig oder auf eine Weise komprimiert, die der Browser nicht lesen kann: nichts wurde gesendet.',
        'Este archivo está cifrado, en varios volúmenes o comprimido de una forma que el navegador no lee: no se envió nada.'
      ],
      'too-large': [
        'Cette archive annonce des tailles que l’écran refuse (plus de 128 Mo pour le PDF, ou un répertoire démesuré) : rien n’a été envoyé.',
        'This archive announces sizes the screen refuses (more than 128 MB for the PDF, or an oversized directory): nothing was sent.',
        'Dieses Archiv meldet Größen, die der Bildschirm ablehnt (mehr als 128 MB für das PDF oder ein überdimensioniertes Verzeichnis): nichts wurde gesendet.',
        'Este archivo anuncia tamaños que la pantalla rechaza (más de 128 MB para el PDF o un directorio desmesurado): no se envió nada.'
      ],
      'no-member': ['Cette archive ne contient pas l’ENR 5.7 du MIAM ({m}) : ce n’est pas le CD DIRCAM du SIA. Rien n’a été envoyé.',
        'This archive does not contain the MIAM ENR 5.7 ({m}): it is not the DIRCAM CD of the SIA. Nothing was sent.',
        'Dieses Archiv enthält die ENR 5.7 des MIAM nicht ({m}): es ist nicht die DIRCAM-CD der SIA. Nichts wurde gesendet.',
        'Este archivo no contiene la ENR 5.7 del MIAM ({m}): no es el CD DIRCAM del SIA. No se envió nada.'
      ],
      corrupt: ['Cette archive est illisible ou incohérente : rien n’a été envoyé.',
        'This archive is unreadable or inconsistent: nothing was sent.',
        'Dieses Archiv ist unlesbar oder inkonsistent: nichts wurde gesendet.',
        'Este archivo es ilegible o incoherente: no se envió nada.'
      ],
      reading: ['Lecture de l’archive {name}…', 'Reading the archive {name}…', 'Archiv {name} wird gelesen…',
        'Leyendo el archivo {name}…'
      ],
      sending: ['Le PDF de l’ENR 5.7 a été extrait de {name} (l’archive elle-même n’est pas envoyée).',
        'The ENR 5.7 PDF was taken out of {name} (the archive itself is not sent).',
        'Die ENR 5.7 als PDF wurde aus {name} entnommen (das Archiv selbst wird nicht gesendet).',
        'El PDF de la ENR 5.7 se extrajo de {name} (el archivo en sí no se envía).'
      ],
      // le PDF choisi tel quel n'a pas le nom que le lanceur reconnaît (il décide par le contenu %PDF ET par le nom) : rien n'est envoyé
      'pdf-name': [
        'Ce PDF ne s’appelle pas {p} : le lanceur ne le reconnaîtrait pas comme l’ENR 5.7 du MIAM. Rien n’a été envoyé : choisissez l’archive du CD DIRCAM du SIA, ou le PDF sous ce nom.',
        'This PDF is not named {p}: the launcher would not recognise it as the MIAM ENR 5.7. Nothing was sent: choose the DIRCAM CD archive of the SIA, or the PDF under that name.',
        'Dieses PDF heißt nicht {p}: der Starter würde es nicht als ENR 5.7 des MIAM erkennen. Nichts wurde gesendet: wählen Sie das Archiv der DIRCAM-CD der SIA oder das PDF unter diesem Namen.',
        'Este PDF no se llama {p}: el lanzador no lo reconocería como la ENR 5.7 del MIAM. No se envió nada: elija el archivo del CD DIRCAM del SIA, o el PDF con ese nombre.'
      ],
      // le membre de l'archive n'est pas un PDF (le lanceur le refuserait : il lit les quatre premiers octets)
      'not-pdf': ['Le fichier {p} de cette archive n’est pas un PDF : rien n’a été envoyé.',
        'The file {p} of this archive is not a PDF: nothing was sent.',
        'Die Datei {p} dieses Archivs ist kein PDF: nichts wurde gesendet.',
        'El archivo {p} de este archivo no es un PDF: no se envió nada.'
      ],
      // la réponse du lanceur à l'envoi : ce qu'il a posé (le nom canonique, la taille) ; « La prise suit » (TX.up.done) serait faux ici
      received: ['Reçu par le lanceur : {name} ({b}), rangé tel quel.',
        'Received by the launcher: {name} ({b}), stored as it is.',
        'Vom Starter erhalten: {name} ({b}), unverändert abgelegt.',
        'Recibido por el lanzador: {name} ({b}), guardado tal cual.'
      ],
      // la ligne du fichier attendu, une fois que le lanceur l'a reçu (sous « Fichier : … — ✓ »)
      recvLine: ['reçu : {name} ({b}) le {d}', 'received: {name} ({b}) on {d}', 'erhalten: {name} ({b}) am {d}',
        'recibido: {name} ({b}) el {d}'
      ],
      receivedSame: ['{name} ({b}) était déjà là, identique : rien n’est réécrit.',
        '{name} ({b}) was already there, identical: nothing is rewritten.',
        '{name} ({b}) war schon da, identisch: nichts wird neu geschrieben.',
        '{name} ({b}) ya estaba, idéntico: no se reescribe nada.'
      ],
      // le lanceur ne reconnaît pas le PDF malgré le contrôle de la page (son motif en clair suit, borné)
      refused: ['Le lanceur ne reconnaît pas ce fichier comme l’ENR 5.7 du MIAM : il attend un PDF nommé {p}.',
        'The launcher does not recognise this file as the MIAM ENR 5.7: it expects a PDF named {p}.',
        'Der Starter erkennt diese Datei nicht als ENR 5.7 des MIAM: er erwartet ein PDF namens {p}.',
        'El lanzador no reconoce este archivo como la ENR 5.7 del MIAM: espera un PDF llamado {p}.'
      ],
      // sous « Choisir le fichier… » de la ligne DIRCAM : quel fichier choisir et ce qui part
      hint: [
        'Choisissez l’archive du CD DIRCAM du SIA{f}, ou le PDF {p} lui-même. Le fichier est lu sur cet appareil : seul le PDF de l’ENR 5.7 est envoyé au lanceur, jamais l’archive.',
        'Choose the DIRCAM CD archive of the SIA{f}, or the PDF {p} itself. The file is read on this device: only the ENR 5.7 PDF is sent to the launcher, never the archive.',
        'Wählen Sie das Archiv der DIRCAM-CD der SIA{f} oder das PDF {p} selbst. Die Datei wird auf diesem Gerät gelesen: nur das PDF der ENR 5.7 wird an den Starter gesendet, nie das Archiv.',
        'Elija el archivo del CD DIRCAM del SIA{f}, o el propio PDF {p}. El archivo se lee en este dispositivo: solo el PDF de la ENR 5.7 se envía al lanzador, nunca el archivo.'
      ]
    }
  },
  // SOG-0262, lot C : Publier (le plan d'abord), cycle suivant, quand ça change, vu par le poste pas encore lu, ma couverture, ajouter à ma couverture
  lc: {
    // Publier : ce qui part avec l'envoi, dit avant le bouton
    planReading: ['Lecture de ce qui partira avec l’envoi…', 'Reading what will leave with the upload…',
      'Es wird gelesen, was mit dem Versand geht…',
      'Leyendo lo que saldrá con el envío…'
    ],
    planAll: ['Un envoi emporte TOUS les commits non envoyés : les zones construites pas encore publiées ({z}) et vos données ({f}).',
      'One upload carries EVERY unsent commit: the built zones not published yet ({z}) and your data ({f}).',
      'Ein Versand nimmt ALLE nicht gesendeten Commits mit: die erstellten, noch nicht veröffentlichten Zonen ({z}) und Ihre Daten ({f}).',
      'Un envío lleva TODOS los commits sin enviar: las zonas construidas aún sin publicar ({z}) y sus datos ({f}).'
    ],
    planOthers: ['Un envoi emporte TOUS les commits non envoyés : les autres zones construites ({z}) et vos données ({f}).',
      'One upload carries EVERY unsent commit: the other built zones ({z}) and your data ({f}).',
      'Ein Versand nimmt ALLE nicht gesendeten Commits mit: die anderen erstellten Zonen ({z}) und Ihre Daten ({f}).',
      'Un envío lleva TODOS los commits sin enviar: las demás zonas construidas ({z}) y sus datos ({f}).'
    ],
    planCommits: ['Commits non envoyés : {c}.', 'Unsent commits: {c}.', 'Nicht gesendete Commits: {c}.', 'Commits sin enviar: {c}.'],
    planZones: ['Zones qui partent : {z}.', 'Zones that leave: {z}.', 'Zonen, die gesendet werden: {z}.', 'Zonas que salen: {z}.'],
    planNothing: ['Rien à publier : tout est déjà parti.', 'Nothing to publish: everything has already left.',
      'Nichts zu veröffentlichen: alles ist schon gesendet.', 'Nada que publicar: todo ya salió.'
    ],
    planTail: ['Publier vers le dépôt des données ?', 'Publish to the data repository?', 'An das Datenrepository veröffentlichen?',
      '¿Publicar en el repositorio de datos?'
    ],
    publishDots: ['Publier…', 'Publish…', 'Veröffentlichen…', 'Publicar…'],
    planReason: {
      'merge-pending': [
        'Une synchronisation interrompue attend dans le dépôt des données : terminez-la dans Réglages › Synchronisation, puis publiez.',
        'An interrupted synchronisation is waiting in the data repository: finish it in Settings › Synchronisation, then publish.',
        'Im Datenrepository wartet eine unterbrochene Synchronisierung: schließen Sie sie unter Einstellungen › Synchronisierung ab, danach veröffentlichen.',
        'Una sincronización interrumpida espera en el repositorio de datos: resuélvala en Ajustes › Sincronización, luego publique.'
      ],
      'bad-zone': ['Le plan de l’envoi ne peut pas être établi pour cette zone.', 'The plan of the upload cannot be made for this zone.',
        'Der Versandplan kann für diese Zone nicht erstellt werden.', 'No se puede preparar el plan del envío para esta zona.'
      ],
      'no-repo': ['Le dépôt des données n’est pas installé sur ce poste : rien ne peut partir.',
        'The data repository is not installed on this workstation: nothing can leave.',
        'Das Datenrepository ist auf diesem Rechner nicht installiert: nichts kann gesendet werden.',
        'El repositorio de datos no está instalado en este equipo: nada puede salir.'
      ],
      'no-remote': ['Le dépôt des données n’a pas de dépôt distant : rien ne peut partir.',
        'The data repository has no remote: nothing can leave.',
        'Das Datenrepository hat kein Remote-Repository: nichts kann gesendet werden.',
        'El repositorio de datos no tiene remoto: nada puede salir.'
      ],
      'not-built': ['Cette zone n’a pas été construite sur ce poste : rien à publier pour elle.',
        'This zone was not built on this workstation: nothing to publish for it.',
        'Diese Zone wurde auf diesem Rechner nicht erstellt: für sie gibt es nichts zu veröffentlichen.',
        'Esta zona no se construyó en este equipo: nada que publicar para ella.'
      ],
      'no-sync': ['Ce lanceur ne sait pas envoyer les données : mettez-le à jour.',
        'This launcher cannot upload the data: update it.',
        'Dieser Starter kann die Daten nicht senden: aktualisieren Sie ihn.',
        'Este lanzador no sabe enviar los datos: actualícelo.'
      ],
      'no-author': ['Votre trigramme manque : réglez-le (Réglages › Identité), puis relancez.',
        'Your trigram is missing: set it (Settings › Identity), then start again.',
        'Ihr Kürzel fehlt: stellen Sie es ein (Einstellungen › Identität) und starten Sie neu.',
        'Falta su trigrama: configúrelo (Ajustes › Identidad) y vuelva a empezar.'
      ],
      other: ['Le lanceur a refusé le plan de l’envoi.', 'The launcher refused the plan of the upload.',
        'Der Starter hat den Versandplan abgelehnt.', 'El lanzador rechazó el plan del envío.'
      ]
    },
    pubNoAuthor: ['Rien n’est parti : votre trigramme manque. Réglez-le (Réglages › Identité), puis relancez.',
      'Nothing was sent: your trigram is missing. Set it (Settings › Identity), then start again.',
      'Nichts wurde gesendet: Ihr Kürzel fehlt. Stellen Sie es ein (Einstellungen › Identität) und starten Sie neu.',
      'No se envió nada: falta su trigrama. Configúrelo (Ajustes › Identidad) y vuelva a empezar.'
    ],
    pubRefusedPlan: ['Rien n’est parti. {r}', 'Nothing was sent. {r}', 'Nichts wurde gesendet. {r}', 'No se envió nada. {r}'],
    sheetPublish: ['Publier cette zone…', 'Publish this zone…', 'Diese Zone veröffentlichen…', 'Publicar esta zona…'],
    // Cycle suivant
    laterTitle: ['Cycle suivant ({c})', 'Next cycle ({c})', 'Nächster Zyklus ({c})', 'Ciclo siguiente ({c})'],
    laterTitleNo: ['Cycle suivant', 'Next cycle', 'Nächster Zyklus', 'Ciclo siguiente'],
    laterState: {
      'in-downloads': ['Déjà dans Téléchargements pour ce cycle', 'Already in Downloads for this cycle',
        'Für diesen Zyklus schon in Downloads',
        'Ya en Descargas para este ciclo'
      ],
      'to-take': ['Reste à aller chercher à la main', 'Still to fetch by hand', 'Noch von Hand zu holen', 'Aún por buscar a mano'],
      'will-be-taken': ['Le poste le prendra seul quand il sera en vigueur',
        'This workstation will take it by itself once it is in force',
        'Der Rechner holt es selbst, sobald er gilt', 'El equipo lo tomará solo cuando esté en vigor'
      ]
    },
    laterNone: ['Rien n’est annoncé pour le cycle suivant.', 'Nothing is announced for the next cycle.',
      'Für den nächsten Zyklus ist nichts angekündigt.', 'No hay nada anunciado para el ciclo siguiente.'
    ],
    laterLoading: ['Lecture du cycle suivant…', 'Reading the next cycle…', 'Der nächste Zyklus wird gelesen…',
      'Leyendo el ciclo siguiente…'
    ],
    // Quand ça change
    changeTitle: ['Quand ça change', 'When it changes', 'Wenn es sich ändert', 'Cuando cambia'],
    changeHint: ['Ce qui bouge en dehors du cycle AIRAC : à rafraîchir quand vous le décidez.',
      'What moves outside the AIRAC cycle: refresh it when you decide.',
      'Was sich außerhalb des AIRAC-Zyklus ändert: aktualisieren Sie es, wenn Sie es wollen.',
      'Lo que cambia fuera del ciclo AIRAC: actualícelo cuando usted lo decida.'
    ],
    changeName: {
      xplane: ['X-Plane (points et voies lus sur ce poste)', 'X-Plane (points and airways read on this workstation)',
        'X-Plane (auf diesem Rechner gelesene Punkte und Strecken)', 'X-Plane (puntos y aerovías leídos en este equipo)'
      ],
      lnm: ['Little Navmap (procédures lues sur ce poste)', 'Little Navmap (procedures read on this workstation)',
        'Little Navmap (auf diesem Rechner gelesene Verfahren)', 'Little Navmap (procedimientos leídos en este equipo)'
      ],
      openaip: ['openAIP', 'openAIP', 'openAIP', 'openAIP'],
      geonames: ['GeoNames (villes)', 'GeoNames (towns)', 'GeoNames (Städte)', 'GeoNames (ciudades)'],
      mora: ['MORA (altitudes minimales)', 'MORA (minimum altitudes)', 'MORA (Mindesthöhen)', 'MORA (altitudes mínimas)'],
      nat: ['Routes NAT du jour', 'NAT tracks of the day', 'NAT-Routen des Tages', 'Rutas NAT del día']
    },
    changeLast: ['dernière prise : {d}', 'last taken: {d}', 'zuletzt geholt: {d}', 'última toma: {d}'],
    changeNoDate: ['date non lue', 'date not read', 'Datum nicht gelesen', 'fecha sin leer'],
    changeNote: {
      lnm: ['lu à la demande depuis la fiche d’un aérodrome, jamais écrit dans data/',
        'read on demand from an aerodrome sheet, never written to data/',
        'auf Anforderung aus dem Flugplatzblatt gelesen, nie in data/ geschrieben',
        'leído a petición desde la ficha de un aeródromo, nunca escrito en data/'
      ],
      geonames: ['pas de geste ici : les villes se mettent à jour avec la base', 'no gesture here: the towns are updated with the base',
        'keine Aktion hier: die Städte werden mit der Basis aktualisiert', 'sin gesto aquí: las ciudades se actualizan con la base'
      ],
      build: ['refait la base des pays définis avec ce que ce poste lit',
        'rebuilds the base of the defined countries with what this workstation reads',
        'erstellt die Basis der festgelegten Länder mit dem neu, was dieser Rechner liest',
        'rehace la base de los países definidos con lo que lee este equipo'
      ],
      fetch: ['relance le téléchargement des sources automatiques des pays définis',
        'restarts the download of the automatic sources of the defined countries',
        'startet das Herunterladen der automatischen Quellen der festgelegten Länder neu',
        'reinicia la descarga de las fuentes automáticas de los países definidos'
      ]
    },
    changeAct: {
      build: ['Recalculer', 'Rebuild', 'Neu erstellen', 'Recalcular'],
      fetch: ['Télécharger de nouveau', 'Download again', 'Erneut herunterladen', 'Descargar de nuevo']
    },
    nat: {
      reading: ['Lecture des routes prises…', 'Reading the tracks taken…', 'Die geholten Routen werden gelesen…',
        'Leyendo las rutas tomadas…'
      ],
      valid: ['valides jusqu’à {d}', 'valid until {d}', 'gültig bis {d}', 'válidas hasta {d}'],
      expired: ['périmées (valides jusqu’à {d})', 'expired (valid until {d})', 'abgelaufen (gültig bis {d})',
        'caducadas (válidas hasta {d})'
      ],
      none: ['aucune route prise', 'no track taken', 'keine Route geholt', 'ninguna ruta tomada'],
      unknown: ['validité inconnue', 'validity unknown', 'Gültigkeit unbekannt', 'validez desconocida'],
      count: ['{n} routes', '{n} tracks', '{n} Routen', '{n} rutas'],
      where: ['se lisent à l’étape Route d’un vol transatlantique', 'are read at the Route step of a transatlantic flight',
        'werden beim Schritt Route eines Transatlantikflugs gelesen',
        'se leen en el paso Ruta de un vuelo transatlántico'
      ]
    },
    // Vu par le poste, pas encore lu
    unreadTitle: ['Vu par le poste, non lu par la suite SOG', 'Seen by the workstation, not read by the suite',
      'Vom Rechner gesehen, von der Suite nicht gelesen', 'Visto por el equipo, no leído por la suite'
    ],
    unreadHint: ['Fichiers présents dans Téléchargements que la suite ne lit pas : rien à faire ici.',
      'Files in Downloads that the suite does not read: nothing to do here.',
      'Dateien in Downloads, die die Suite nicht liest: hier ist nichts zu tun.',
      'Archivos en Descargas que la suite no lee: nada que hacer aquí.'
    ],
    unreadNone: ['Rien de tel dans Téléchargements.', 'Nothing of the kind in Downloads.', 'Nichts dergleichen in Downloads.',
      'Nada de eso en Descargas.'
    ],
    unreadName: {
      navcan_aip: ['AIP Canada (NAV CANADA)', 'AIP Canada (NAV CANADA)', 'AIP Kanada (NAV CANADA)', 'AIP Canadá (NAV CANADA)'],
      naviair: ['Naviair (Danemark ou Féroé)', 'Naviair (Denmark or Faroe Islands)', 'Naviair (Dänemark oder Färöer)',
        'Naviair (Dinamarca o Feroe)'
      ],
      openaip_xml: ['openAIP (fichiers XML)', 'openAIP (XML files)', 'openAIP (XML-Dateien)', 'openAIP (archivos XML)'],
      aip_fr_datasets: ['AIP France (jeux de données)', 'AIP France (datasets)', 'AIP Frankreich (Datensätze)',
        'AIP Francia (conjuntos de datos)'
      ]
    },
    unreadReason: {
      'no-reader': ['pas de lecteur', 'no reader', 'kein Leser', 'sin lector'],
      format: ['format non reconnu', 'format not recognised', 'Format nicht erkannt', 'formato no reconocido']
    },
    // Ma couverture
    myCovTitle: ['Pays définis', 'Defined countries', 'Festgelegte Länder', 'Países definidos'],
    // Ajouter à ma couverture (la fiche d'un pays hors couverture) et Retirer
    addTitle: ['Ajouter ce pays demandera :', 'Adding this country will ask you to:', 'Dieses Land hinzuzufügen verlangt:',
      'Añadir este país pedirá:'
    ],
    addTitleZone: ['Ajouter cette zone demandera :',
      'Adding this zone will ask you to:',
      'Diese Zone hinzuzufügen verlangt:',
      'Añadir esta zona pedirá:'
    ],
    addAuto: ['télécharger {s} (le lanceur le fait seul)', 'download {s} (the launcher does it by itself)',
      '{s} herunterladen (der Starter macht das selbst)', 'descargar {s} (el lanzador lo hace solo)'
    ],
    addHand: ['prendre à la main {s}', 'take by hand {s}', '{s} von Hand holen', 'tomar a mano {s}'],
    addPersonal: ['cocher la case d’usage personnel pour {s}', 'tick the personal-use box for {s}',
      'das Feld für den persönlichen Gebrauch ankreuzen für {s}', 'marcar la casilla de uso personal para {s}'
    ],
    addNoReader: ['{s} : non lu par la suite SOG', '{s}: not read by the suite', '{s}: von der Suite nicht gelesen',
      '{s}: no leído por la suite'
    ],
    addNothing: ['rien de plus : aucun fichier à fournir', 'nothing more: no file to provide',
      'nichts weiter: keine Datei bereitzustellen',
      'nada más: ningún archivo que aportar'
    ],
    addReading: ['Lecture de ce que ce pays demandera…', 'Reading what this country will ask…',
      'Es wird gelesen, was dieses Land verlangt…',
      'Leyendo lo que pedirá este país…'
    ],
    addReadingZone: ['Lecture de ce que cette zone demandera…',
      'Reading what this zone will ask…',
      'Es wird gelesen, was diese Zone verlangt…',
      'Leyendo lo que pedirá esta zona…'
    ],
    addBtn: ['Ajouter ce pays', 'Add this country', 'Land hinzufügen', 'Añadir este país'],
    addBtnZone: ['Ajouter cette zone',
      'Add this zone',
      'Zone hinzufügen',
      'Añadir esta zona'
    ],
    addNote: ['Ajouter ne télécharge rien : le pays passe parmi ceux à faire.',
      'Adding downloads nothing: the country moves to the ones still to do.',
      'Hinzufügen lädt nichts herunter: das Land gehört dann zu denen, die noch zu tun sind.',
      'Añadir no descarga nada: el país pasa a los que quedan por hacer.'
    ],
    addNoteZone: ['Ajouter ne télécharge rien : la zone passe parmi celles à faire.',
      'Adding downloads nothing: the zone moves to the ones still to do.',
      'Hinzufügen lädt nichts herunter: die Zone gehört dann zu denen, die noch zu tun sind.',
      'Añadir no descarga nada: la zona pasa a las que quedan por hacer.'
    ],
    added: ['{c} est dans vos pays définis.', '{c} is in your defined countries.', '{c} ist in Ihren festgelegten Ländern.',
      '{c} está en sus países definidos.'
    ],
    removeBtn: ['Retirer ce pays', 'Remove this country', 'Land entfernen', 'Quitar este país'],
    removeZone: ['Retirer cette zone', 'Remove this zone', 'Zone entfernen', 'Quitar esta zona'],
    removeAsk: ['Retirer {c} de vos pays définis ? Ses fichiers restent où ils sont : rien n’est purgé.',
      'Remove {c} from your defined countries? Its files stay where they are: nothing is purged.',
      '{c} aus Ihren festgelegten Ländern entfernen? Die Dateien bleiben, wo sie sind: nichts wird gelöscht.',
      '¿Quitar {c} de sus países definidos? Sus archivos se quedan donde están: no se purga nada.'
    ],
    removed: ['{c} n’est plus dans vos pays définis.', '{c} is no longer in your defined countries.',
      '{c} ist nicht mehr in Ihren festgelegten Ländern.',
      '{c} ya no está en sus países definidos.'
    ]
  },
  // lot D1 (SOG-0262, l'essai réel) : le zoom de la carte, l'avancement et le fil d'un pays, la liste du mois qui agit, les quatre signes
  zx: {
    mvWorld: ['Voir le monde entier', 'See the whole world', 'Die ganze Welt ansehen', 'Ver el mundo entero'],
    mvHome: ['Recentrer sur mes pays définis', 'Recenter on my defined countries', 'Auf meine festgelegten Länder zentrieren',
      'Recentrar en mis países definidos'
    ],
    mvIn: ['Zoom avant', 'Zoom in', 'Hineinzoomen', 'Acercar'],
    mvOut: ['Zoom arrière', 'Zoom out', 'Herauszoomen', 'Alejar'],
    mvHint: ['Molette ou pincement pour zoomer, glisser pour déplacer la carte.', 'Wheel or pinch to zoom, drag to move the map.',
      'Mausrad oder Pinch zum Zoomen, Ziehen zum Verschieben der Karte.', 'Rueda o pellizco para acercar, arrastrar para mover el mapa.'
    ],
    // les quatre signes : le mot est dit avec le signe
    twYes: ['fait', 'done', 'erledigt', 'hecho'],
    twTodo: ['à faire', 'to do', 'zu tun', 'por hacer'],
    twNo: ['en échec', 'failed', 'fehlgeschlagen', 'fallido'],
    twNa: ['sans objet', 'not applicable', 'nicht zutreffend', 'no aplicable'],
    twAbsent: ['absent du poste', 'not on this workstation', 'nicht auf diesem Rechner', 'ausente de este equipo'],
    twTake: ['à prendre', 'to take', 'zu übernehmen', 'por tomar'],
    twDeposit: ['déposé', 'deposited', 'hinterlegt', 'depositado'],
    pubWaitBuild: ['pas encore possible : ce pays n’est pas construit', 'not possible yet: this country is not built',
      'noch nicht möglich: dieses Land ist nicht erstellt', 'aún no es posible: este país no está construido'
    ],
    // l'avancement en place d’« Mettre à jour ce pays »
    pgStatus: ['Lecture de l’état du pays…', 'Reading the state of the country…', 'Der Zustand des Landes wird gelesen…',
      'Leyendo el estado del país…'
    ],
    pgStatusZone: ['Lecture de l’état de la zone…',
      'Reading the state of the zone…',
      'Der Zustand der Zone wird gelesen…',
      'Leyendo el estado de la zona…'
    ],
    pgPick: ['Prise du fichier téléchargé…', 'Taking the downloaded file…', 'Die heruntergeladene Datei wird geholt…',
      'Tomando el archivo descargado…'
    ],
    pgDl: ['Téléchargement…', 'Downloading…', 'Herunterladen…', 'Descargando…'],
    pgBuild: ['Construction du pays…', 'Building the country…', 'Das Land wird erstellt…', 'Construyendo el país…'],
    pgBuildZone: ['Construction de la zone…',
      'Building the zone…',
      'Die Zone wird erstellt…',
      'Construyendo la zona…'
    ],
    pgAgain: ['Relecture de l’état du pays…', 'Reading the state of the country again…', 'Der Zustand des Landes wird erneut gelesen…',
      'Leyendo de nuevo el estado del país…'
    ],
    pgAgainZone: ['Relecture de l’état de la zone…',
      'Reading the state of the zone again…',
      'Der Zustand der Zone wird erneut gelesen…',
      'Leyendo de nuevo el estado de la zona…'
    ],
    // le fil de la dernière opération de CE pays
    thTitle: ['Dernière opération de ce pays', 'Last operation of this country', 'Letzter Vorgang dieses Landes',
      'Última operación de este país'
    ],
    thTitleZone: ['Dernière opération de cette zone',
      'Last operation of this zone',
      'Letzter Vorgang dieser Zone',
      'Última operación de esta zona'
    ],
    thPick: ['pris à {t}', 'taken at {t}', 'um {t} geholt', 'tomado a las {t}'],
    thDl: ['téléchargé à {t}', 'downloaded at {t}', 'um {t} heruntergeladen', 'descargado a las {t}'],
    thDlSame: ['téléchargé à {t} : rien de nouveau', 'downloaded at {t}: nothing new', 'um {t} heruntergeladen: nichts Neues',
      'descargado a las {t}: nada nuevo'
    ],
    thBuild: ['construit à {t}', 'built at {t}', 'um {t} erstellt', 'construido a las {t}'],
    // SOG-0824 : l'étape « lu avec l'EAD » du fil (« Mettre à jour ce pays » lit l'EAD de ce seul pays)
    thEad: ['lu avec l’EAD à {t}', 'read with the EAD at {t}', 'um {t} mit dem EAD gelesen', 'leído con el EAD a las {t}'],
    thWEad: ['lu avec l’EAD', 'read with the EAD', 'mit dem EAD gelesen', 'leído con el EAD'],
    thWPick: ['pris', 'taken', 'geholt', 'tomado'],
    thWDl: ['téléchargé', 'downloaded', 'heruntergeladen', 'descargado'],
    thWBuild: ['construit', 'built', 'erstellt', 'construido'],
    // SOG-0746 amendé : l'étape « paquet complet » du fil de « Mettre à jour ce pays » (le poids et l'avancement sont ceux de la ligne du paquet)
    thPkg: ['paquet complet pris à {t}', 'complete package taken at {t}', 'vollständiges Paket um {t} geholt',
      'paquete completo tomado a las {t}'
    ],
    thWPkg: ['paquet complet pris', 'complete package taken', 'vollständiges Paket geholt', 'paquete completo tomado'],
    thFail: ['{w} : {r}', '{w}: {r}', '{w}: {r}', '{w}: {r}'],
    thBuildSame: ['construit à {t} : rien n’a changé', 'built at {t}: nothing changed', 'um {t} erstellt: nichts hat sich geändert',
      'construido a las {t}: nada cambió'
    ],
    thPickNone: ['pris : rien trouvé dans Téléchargements', 'taken: nothing found in Downloads',
      'geholt: nichts in Downloads gefunden', 'tomado: nada encontrado en Descargas'
    ],
    thPickMissing: ['pris : rien au nom attendu dans Téléchargements ({f})', 'taken: nothing with the expected name in Downloads ({f})',
      'geholt: nichts mit dem erwarteten Namen in Downloads ({f})', 'tomado: nada con el nombre esperado en Descargas ({f})'
    ],
    doPick: ['prendre le fichier vu dans Téléchargements', 'take the file seen in Downloads', 'die in Downloads gesehene Datei holen',
      'tomar el archivo visto en Descargas'
    ],
    thNotYet: ['{w} : pas fait', '{w}: not done', '{w}: nicht erledigt', '{w}: no hecho'],
    thNoBuild: ['construit : rien à construire pour l’instant', 'built: nothing to build for now',
      'erstellt: vorerst nichts zu erstellen', 'construido: nada que construir por ahora'
    ],
    thOk: ['Ce pays est à jour.', 'This country is up to date.', 'Dieses Land ist aktuell.', 'Este país está al día.'],
    thOkZone: ['Cette zone est à jour.',
      'This zone is up to date.',
      'Diese Zone ist aktuell.',
      'Esta zona está al día.'
    ],
    thStale: ['Terminé, mais ce pays n’est toujours pas à jour : {r}', 'Finished, but this country is still not up to date: {r}',
      'Beendet, aber dieses Land ist noch immer nicht aktuell: {r}', 'Terminado, pero este país sigue sin estar al día: {r}'
    ],
    thStaleZone: ['Terminé, mais cette zone n’est toujours pas à jour : {r}',
      'Finished, but this zone is still not up to date: {r}',
      'Beendet, aber diese Zone ist noch immer nicht aktuell: {r}',
      'Terminado, pero esta zona sigue sin estar al día: {r}'
    ],
    thStaleBare: ['Terminé, mais ce pays n’est toujours pas à jour (état : {s}).',
      'Finished, but this country is still not up to date (state: {s}).',
      'Beendet, aber dieses Land ist noch immer nicht aktuell (Zustand: {s}).',
      'Terminado, pero este país sigue sin estar al día (estado: {s}).'
    ],
    thStaleBareZone: ['Terminé, mais cette zone n’est toujours pas à jour (état : {s}).',
      'Finished, but this zone is still not up to date (state: {s}).',
      'Beendet, aber diese Zone ist noch immer nicht aktuell (Zustand: {s}).',
      'Terminado, pero esta zona sigue sin estar al día (estado: {s}).'
    ],
    thFailed: ['Arrêté à l’étape {w} : {r}', 'Stopped at the step {w}: {r}', 'Bei Schritt {w} angehalten: {r}',
      'Detenido en el paso {w}: {r}'
    ],
    thStopped: ['Arrêté à votre demande.', 'Stopped at your request.', 'Auf Ihren Wunsch angehalten.', 'Detenido a petición suya.'],
    thUnread: ['Terminé ; l’état du pays n’a pas pu être relu.', 'Finished; the state of the country could not be read again.',
      'Beendet; der Zustand des Landes konnte nicht erneut gelesen werden.', 'Terminado; no se pudo volver a leer el estado del país.'
    ],
    thUnreadZone: ['Terminé ; l’état de la zone n’a pas pu être relu.',
      'Finished; the state of the zone could not be read again.',
      'Beendet; der Zustand der Zone konnte nicht erneut gelesen werden.',
      'Terminado; no se pudo volver a leer el estado de la zona.'
    ],
    thNothing: ['Rien à faire : ce pays attend un fichier ou est déjà à jour.',
      'Nothing to do: this country waits for a file or is already up to date.',
      'Nichts zu tun: dieses Land wartet auf eine Datei oder ist schon aktuell.',
      'Nada que hacer: este país espera un archivo o ya está al día.'
    ],
    thNothingZone: ['Rien à faire : cette zone attend un fichier ou est déjà à jour.',
      'Nothing to do: this zone waits for a file or is already up to date.',
      'Nichts zu tun: diese Zone wartet auf eine Datei oder ist schon aktuell.',
      'Nada que hacer: esta zona espera un archivo o ya está al día.'
    ],
    thRefused: ['refusé : une autre opération est en cours', 'refused: another operation is running',
      'abgelehnt: ein anderer Vorgang läuft', 'rechazado: hay otra operación en curso'
    ],
    thNoState: ['L’état du pays n’a pas pu être lu : rien n’est parti.', 'The state of the country could not be read: nothing started.',
      'Der Zustand des Landes konnte nicht gelesen werden: nichts wurde gestartet.',
      'No se pudo leer el estado del país: no se inició nada.'
    ],
    thNoStateZone: ['L’état de la zone n’a pas pu être lu : rien n’est parti.',
      'The state of the zone could not be read: nothing started.',
      'Der Zustand der Zone konnte nicht gelesen werden: nichts wurde gestartet.',
      'No se pudo leer el estado de la zona: no se inició nada.'
    ],
    stWhy: ['Pourquoi pas à jour : {r}', 'Why not up to date: {r}', 'Warum nicht aktuell: {r}', 'Por qué no está al día: {r}'],
    // SOG-0696 : la phrase NOMME l'opération et le lien mène à l'endroit où son avancement se lit
    greyBusy: ['Une opération est en cours : {op}.', 'An operation is running: {op}.', 'Ein Vorgang läuft: {op}.',
      'Hay una operación en curso: {op}.'
    ],
    seeBusy: ['Voir son avancement', 'See its progress', 'Fortschritt ansehen', 'Ver su avance'],
    // une source calculée sur ce poste : un fait du pays, jamais une ligne à faire
    computed: ['{s} : calculée le {d}', '{s}: computed on {d}', '{s}: berechnet am {d}', '{s}: calculada el {d}'],
    computedHere: ['{s} : calculée sur ce poste', '{s}: computed on this workstation', '{s}: auf diesem Rechner berechnet',
      '{s}: calculada en este equipo'
    ],
    // la liste du mois : un bloc encadré, replié, dont chaque ligne porte son geste
    tdMarker: ['À faire ce mois-ci · {n}', 'To do this month · {n}', 'Diesen Monat zu tun · {n}', 'Por hacer este mes · {n}'],
    // tant que la liste n'est pas lue (ou ne l'a pas été) le repère n'a pas de compte : jamais « · … » ; le corps du pli dit où en est la lecture ou pourquoi elle a échoué
    tdMarkerBare: ['À faire ce mois-ci', 'To do this month', 'Diesen Monat zu tun', 'Por hacer este mes'],
    tdAll: ['Tout mettre à jour ({n})', 'Update everything ({n})', 'Alles aktualisieren ({n})', 'Actualizar todo ({n})'],
    tdUpdate: ['Mettre à jour ({z})', 'Update ({z})', 'Aktualisieren ({z})', 'Actualizar ({z})'],
    tdBuild: ['Construire ({z})', 'Build ({z})', 'Erstellen ({z})', 'Construir ({z})'],
    tdPublish: ['Publier…', 'Publish…', 'Veröffentlichen…', 'Publicar…'],
    tdPick: ['Prendre le fichier', 'Take the file', 'Datei holen', 'Tomar el archivo'],
    tdWhyZones: ['{z} : {r}', '{z}: {r}', '{z}: {r}', '{z}: {r}'],
    tdWhyBare: ['{z} : état {s}', '{z}: state {s}', '{z}: Zustand {s}', '{z}: estado {s}'],
    tdWhyUnread: ['l’état des pays n’est pas lu', 'the state of the countries is not read', 'der Zustand der Länder ist nicht gelesen',
      'el estado de los países no está leído'
    ],
    tdNoGesture: ['rien à faire seul : voir la fiche du pays', 'nothing to do alone: see the sheet of the country',
      'allein nichts zu tun: siehe das Blatt des Landes', 'nada que hacer solo: vea la ficha del país'
    ]
  },
  // la forme de l'écran d'après la maquette validée (SOG-0262, lot D2) : titres de section avec leur aide, barre de la carte, tuiles, fiche en carte, plis et leurs pastilles
  d2: {
    mapTitle: ['La carte', 'The map', 'Die Karte', 'El mapa'],
    mapHelp: ['touchez un pays, ou ouvrez un groupe plus bas', 'tap a country, or open a group below',
      'tippen Sie ein Land an oder öffnen Sie unten eine Gruppe',
      'toque un país, o abra un grupo más abajo'
    ],
    mapOpen: ['Groupe ouvert : {g}', 'Open group: {g}', 'Geöffnete Gruppe: {g}', 'Grupo abierto: {g}'],
    mapNone: ['Aucun groupe ouvert', 'No group open', 'Keine Gruppe geöffnet', 'Ningún grupo abierto'],
    mapTouch: [
      'deux doigts pour déplacer la carte (un doigt fait défiler la page) ; Ctrl + molette pour zoomer, glisser à la souris pour déplacer',
      'two fingers to move the map (one finger scrolls the page); Ctrl + wheel to zoom, drag with the mouse to move',
      'zwei Finger verschieben die Karte (ein Finger blättert die Seite); Strg + Mausrad zoomt, mit der Maus ziehen verschiebt',
      'dos dedos para mover el mapa (un dedo desplaza la página); Ctrl + rueda para acercar, arrastrar con el ratón para mover'
    ],
    groupsHelp: ['{n} · ouvrez un groupe pour voir ses pays', '{n} · open a group to see its countries',
      '{n} · öffnen Sie eine Gruppe, um ihre Länder zu sehen',
      '{n} · abra un grupo para ver sus países'
    ],
    procShort: ['proc.', 'proc.', 'Verf.', 'proc.'],
    invSeen: ['{n} vu', '{n} seen', '{n} gesehen', '{n} visto'],
    invMiss: ['{n} manque', '{n} missing', '{n} fehlt', '{n} falta'],
    subGroup: ['groupe {g}', 'group {g}', 'Gruppe {g}', 'grupo {g}'],
    stateCell: ['État', 'State', 'Zustand', 'Estado'],
    emptyTitle: ['Fiche d’un pays', 'Sheet of a country', 'Blatt eines Landes', 'Ficha de un país'],
    emptyHint: ['Touchez un pays sur la carte ou dans un groupe : sa fiche s’ouvre ici, avec ses sources et ses gestes.',
      'Tap a country on the map or in a group: its sheet opens here, with its sources and its gestures.',
      'Tippen Sie auf der Karte oder in einer Gruppe ein Land an: sein Blatt öffnet sich hier, mit Quellen und Aktionen.',
      'Toque un país en el mapa o en un grupo: su ficha se abre aquí, con sus fuentes y sus gestos.'
    ],
    tdSeen: ['« {f} » trouvé dans Téléchargements', '“{f}” found in Downloads', '„{f}“ in Downloads gefunden',
      '«{f}» encontrado en Descargas'
    ],
    tdHelp: ['une ligne par source, touchez-la pour ouvrir la fiche du pays',
      'one line per source, tap it to open the sheet of the country',
      'eine Zeile pro Quelle, antippen öffnet das Blatt des Landes', 'una línea por fuente, tóquela para abrir la ficha del país'
    ],
    pillHere: ['déjà là', 'already here', 'schon da', 'ya está'],
    pillSources: ['{n} sources', '{n} sources', '{n} Quellen', '{n} fuentes']
  },
  // lot D3 (SOG-0262) : le journal du lanceur, les sources calculées sur ce poste, les deux « Tout mettre à jour »
  d3: {
    // « Quand ça change » : une source calculée sur ce poste (MORA, X-Plane…) dit sa date et pour combien de pays
    changeComputed: ['calculée le {d}', 'computed on {d}', 'berechnet am {d}', 'calculada el {d}'],
    changeZones: ['pour {z}', 'for {z}', 'für {z}', 'para {z}']
  },
  // lot D4 (SOG-0262) : le bas de la page en plis d'une ligne, « Tout mettre à jour » unique en tête, la sélection de pays sur la carte, la fiche d'un pays
  d4: {
    // « Tout mettre à jour (n) » : ce que la chaîne lance et ce qu'elle laisse
    setOk: ['à jour', 'up to date', 'aktuell', 'al día'],
    doSets: ['mettre à jour {s}', 'update {s}', '{s} aktualisieren', 'actualizar {s}'],
    doPublishNow: ['publier la base', 'publish the base', 'die Basis veröffentlichen', 'publicar la base'],
    // la base seule (le verbe `update` ne publie pas) : avec un dépôt, la ligne dit ce qui reste après, avec les mots de la carte « Publier la base »
    // sans lanceur (l'app de pilote qui lit la base publiée) : la tête dit ce que savent les lignes des sources, avec le MÊME compte qu'elles (l'ergonome, 16 déc. 2026) ; [singulier, pluriel]
    pubLate: [
      ['Base publiée : {n} source au cycle dépassé. Elle se met à jour sur le poste qui a le lanceur.',
        'Published base: {n} source past its cycle. It is updated on the workstation that has the launcher.',
        'Veröffentlichte Basis: {n} Quelle mit überholtem Zyklus. Sie wird auf dem Rechner mit dem Starter aktualisiert.',
        'Base publicada: {n} fuente con el ciclo superado. Se actualiza en el equipo que tiene el lanzador.'
      ],
      ['Base publiée : {n} sources au cycle dépassé. Elle se met à jour sur le poste qui a le lanceur.',
        'Published base: {n} sources past their cycle. It is updated on the workstation that has the launcher.',
        'Veröffentlichte Basis: {n} Quellen mit überholtem Zyklus. Sie wird auf dem Rechner mit dem Starter aktualisiert.',
        'Base publicada: {n} fuentes con el ciclo superado. Se actualiza en el equipo que tiene el lanzador.'
      ]
    ],
    pubFresh: ['Base publiée : à jour.', 'Published base: up to date.', 'Veröffentlichte Basis: aktuell.', 'Base publicada: al día.'],
    doLeft: ['Reste à publier la base.', 'The base is still to be published.', 'Die Basis ist noch zu veröffentlichen.',
      'Queda por publicar la base.'
    ],
    doPublish: ['publier une seule fois à la fin', 'publish once at the end', 'am Ende einmal veröffentlichen',
      'publicar una sola vez al final'
    ],
    baseOnly: ['Seulement la base ({n})', 'The base only ({n})', 'Nur die Basis ({n})', 'Solo la base ({n})'],
    // les plis des autres jeux : leur état en un mot
    stOk: ['à jour', 'up to date', 'aktuell', 'al día'],
    stRunning: ['en cours', 'running', 'läuft', 'en curso'],
    stTodo: ['{n} à faire', '{n} to do', '{n} zu tun', '{n} por hacer'],
    stUnknown: ['état inconnu', 'state unknown', 'Zustand unbekannt', 'estado desconocido'],
    foldVfr: ['Points VFR', 'VFR points', 'VFR-Punkte', 'Puntos VFR'],
    oldViewer: ['Comparer avec l’ancienne visionneuse VFR (compilation du {date})', 'Compare with the old VFR viewer (build of {date})',
      'Mit dem alten VFR-Betrachter vergleichen (Stand vom {date})', 'Comparar con el antiguo visor VFR (compilación del {date})'
    ],
    foldSources: ['Sources de données', 'Data sources', 'Datenquellen', 'Fuentes de datos'],
    // la sélection de pays sur la carte
    selHelp: ['Maj + clic ou rectangle (deux doigts posés une demi-seconde) : choisir plusieurs pays',
      'Shift + click or rectangle (two fingers held half a second): pick several countries',
      'Umschalt + Klick oder Rechteck (zwei Finger eine halbe Sekunde halten): mehrere Länder wählen',
      'Mayús + clic o rectángulo (dos dedos una medio segundo): elegir varios países'
    ],
    selLabel: ['Pays choisis sur la carte', 'Countries picked on the map', 'Auf der Karte gewählte Länder', 'Países elegidos en el mapa'],
    selAdd: ['Ajouter ces pays ({n})', 'Add these countries ({n})', 'Diese Länder hinzufügen ({n})',
      'Añadir estos países ({n})'
    ],
    selUpdate: ['Mettre à jour ({n})', 'Update ({n})', 'Aktualisieren ({n})', 'Actualizar ({n})'],
    selCancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar'],
    selAddNote: ['Ajouter ne télécharge rien : les pays passent parmi ceux à faire.',
      'Adding downloads nothing: the countries move to those to do.',
      'Hinzufügen lädt nichts herunter: die Länder kommen zu denen, die zu tun sind.',
      'Añadir no descarga nada: los países pasan a los que hay que hacer.'
    ],
    selUpdateNote: ['« Mettre à jour » fait : {l}.', '“Update” does: {l}.', '„Aktualisieren“ tut: {l}.', '«Actualizar» hace: {l}.'],
    selUpdateNone: ['« Mettre à jour » vérifie ces pays : rien à télécharger ni à reconstruire pour l’instant.',
      '“Update” checks these countries: nothing to download or rebuild for now.',
      '„Aktualisieren“ prüft diese Länder: vorerst nichts herunterzuladen oder neu zu bauen.',
      '«Actualizar» revisa estos países: nada que descargar ni reconstruir por ahora.'
    ],
    selAdded: ['{n} ajouté(s) à vos pays définis.', '{n} added to your defined countries.',
      '{n} zu Ihren festgelegten Ländern hinzugefügt.',
      '{n} añadido(s) a sus países definidos.'
    ],
    // la fiche d'un pays
    cellOk: ['à jour', 'up to date', 'aktuell', 'al día'],
    subZones: ['{n} zones : {z}', '{n} zones: {z}', '{n} Zonen: {z}', '{n} zonas: {z}'],
    whyHand: ['Pourquoi à la main', 'Why by hand', 'Warum von Hand', 'Por qué a mano']
  },
  // lot D5 (SOG-0262) : les autres jeux que le lanceur dit lui-même (`datasets` de base/cycle) — la ligne repliée de chaque jeu dit son état et la raison en mots
  d5: {
    dsTodo: ['à faire — {w}', 'to do — {w}', 'zu tun — {w}', 'por hacer — {w}'],
    dsTodoPlain: ['à faire', 'to do', 'zu tun', 'por hacer'],
    // SOG-0428 : un État qui n'a que des terrains lus à la main, du cycle en vigueur, est à jour ; la ligne le dit avec le NOM de l'État, jamais son code
    heldOnly: ['{s} : {n} lus à la main, à jour (cycle {c}) — l’État entier n’est pas construit',
      '{s}: {n} read by hand, up to date (cycle {c}) — the whole State is not built',
      '{s}: {n} von Hand gelesen, aktuell (Zyklus {c}) — der ganze Staat ist nicht aufgebaut',
      '{s}: {n} leídos a mano, al día (ciclo {c}) — el Estado entero no está construido'
    ],
    heldHand: ['{n} lus à la main, à jour (cycle {c})', '{n} read by hand, up to date (cycle {c})',
      '{n} von Hand gelesen, aktuell (Zyklus {c})', '{n} leídos a mano, al día (ciclo {c})'
    ],
    dsNa: ['sans échéance', 'no due date', 'ohne Fälligkeit', 'sin vencimiento'],
    dsWhyAbsent: ['absent', 'missing', 'fehlt', 'ausente'],
    dsWhyOlder: ['plus ancien que le cycle', 'older than the cycle', 'älter als der Zyklus', 'más antiguo que el ciclo'],
    dsWhyOld: ['périmé', 'out of date', 'veraltet', 'desactualizado'],
    dsWhyExpired: ['expiré', 'expired', 'abgelaufen', 'vencido']
  },
  // les autres jeux dans « À faire ce mois-ci » (une ligne avec son geste et sa raison) et leur date utile sur la ligne repliée (SOG-0262, d'après `datasets` de base/cycle : validUntil, run, cycle, counts)
  d6: {
    run: ['prévision du {d}', 'forecast of {d}', 'Vorhersage vom {d}', 'pronóstico del {d}'],
    procCycle: ['cycle {c}', 'cycle {c}', 'Zyklus {c}', 'ciclo {c}'],
    actProc: ['Relire les procédures', 'Read the procedures again', 'Verfahren erneut lesen', 'Volver a leer los procedimientos'],
    actWeather: ['Refaire la météo du monde', 'Rebuild the world weather', 'Weltwetter neu erstellen', 'Rehacer el tiempo mundial'],
    actVfr: ['Refaire les points VFR', 'Rebuild the VFR points', 'VFR-Punkte neu erstellen', 'Rehacer los puntos VFR'],
    actAircraft: ['Relire les aéronefs', 'Read the aircraft again', 'Luftfahrzeuge erneut lesen', 'Volver a leer las aeronaves'],
    actSheets: ['Publier les fiches', 'Publish the sheets', 'Leistungsblätter veröffentlichen', 'Publicar las fichas']
  },
  // SOG-0315 (4) : « Registre français des aéronefs » — le dépôt du fichier d'immatriculations (export.csv de la DGAC), un pli sous « Vu par le poste »
  regs: {
    title: ['Registre français des aéronefs', 'French aircraft register', 'Französisches Luftfahrzeugregister',
      'Registro francés de aeronaves'
    ],
    pillOn: ['données du {d}', 'data of {d}', 'Daten vom {d}', 'datos del {d}'],
    pillOff: ['pas déposé', 'not deposited', 'nicht hinterlegt', 'sin depositar'],
    hint: [
      'Sert à créer un aéronef : le type d’une immatriculation, ou les immatriculations connues d’un type. Ce poste ne garde que l’immatriculation, le constructeur, le modèle, le numéro de série et l’aérodrome d’attache, chez lui seulement : jamais un nom ni une adresse de propriétaire, et le fichier d’origine n’est pas conservé.',
      'Used to create an aircraft: the type of a registration, or the known registrations of a type. This workstation keeps only the registration, the maker, the model, the serial number and the home aerodrome, on itself only: never an owner’s name or address, and the original file is not kept.',
      'Dient zum Anlegen eines Luftfahrzeugs: der Typ eines Kennzeichens oder die bekannten Kennzeichen eines Typs. Dieser Rechner behält nur Kennzeichen, Hersteller, Modell, Seriennummer und Heimatflugplatz, nur bei sich: nie Name oder Adresse eines Halters, und die Originaldatei wird nicht aufbewahrt.',
      'Sirve para crear una aeronave: el tipo de una matrícula, o las matrículas conocidas de un tipo. Este equipo solo guarda la matrícula, el fabricante, el modelo, el número de serie y el aeródromo base, solo en él: nunca el nombre ni la dirección de un propietario, y el archivo original no se conserva.'
    ],
    stateOn: ['Déposé sur ce poste : données du {d}.', 'Deposited on this workstation: data of {d}.',
      'Auf diesem Rechner hinterlegt: Stand {d}.', 'Depositado en este equipo: datos del {d}.'
    ],
    stateOff: ['Pas encore déposé sur ce poste.', 'Not deposited on this workstation yet.', 'Auf diesem Rechner noch nicht hinterlegt.',
      'Aún no depositado en este equipo.'
    ],
    replaced: ['Registre remplacé par « {f} » : données du {d1}, plus anciennes que celles qu’il a remplacées ({d2}).',
      'Register replaced by “{f}”: data of {d1}, older than the data it replaced ({d2}).',
      'Register durch „{f}“ ersetzt: Daten vom {d1}, älter als die ersetzten Daten ({d2}).',
      'Registro sustituido por «{f}»: datos del {d1}, más antiguos que los que ha reemplazado ({d2}).'
    ],
    done: [
      'Immatriculations lues : {n}, données du {d}. Le fichier d’origine n’est pas conservé.',
      'Registrations read: {n}, data of {d}. The original file is not kept.',
      'Gelesene Kennzeichen: {n}, Stand {d}. Die Originaldatei wird nicht aufbewahrt.',
      'Matrículas leídas: {n}, datos del {d}. El archivo original no se conserva.'
    ],
    refused: [
      'Ce fichier n’est pas l’export du registre français : les colonnes attendues n’y sont pas. Rien n’a été gardé.',
      'This file is not the export of the French register: the expected columns are not there. Nothing was kept.',
      'Diese Datei ist nicht der Export des französischen Registers: die erwarteten Spalten fehlen. Es wurde nichts behalten.',
      'Este archivo no es la exportación del registro francés: faltan las columnas esperadas. No se guardó nada.'
    ]
  },
  // SOG-0229 (lot 4) : le « Détail de la base », un seul pli fermé pour ce qui se lit mais ne se fait pas
  bdet: {
    title: ['Détail de la base', 'Base details', 'Details der Basis', 'Detalle de la base'],
    hint: [
      'Ce qui se lit sans rien faire : la couverture par pays, l’inventaire des données du poste et le journal des opérations.',
      'What is read without doing anything: the coverage by country, the workstation’s data inventory and the journal of operations.',
      'Was man liest, ohne etwas zu tun: die Abdeckung nach Land, das Dateninventar des Rechners und das Protokoll der Vorgänge.',
      'Lo que se lee sin hacer nada: la cobertura por país, el inventario de datos del equipo y el diario de las operaciones.'
    ]
  },
  // SOG-0260 : sous la phrase d'état, les pays qui ne sont pas à jour, nommés, avec ce que chaque sorte attend (et la raison quand elle est commune) ; l'infobulle de la carte
  sn: {
    rebuild: ['À reconstruire', 'To rebuild', 'Neu aufzubauen', 'Por reconstruir'],
    failed: ['En échec', 'Failed', 'Fehlgeschlagen', 'Fallidos'],
    // l'intitulé dit OÙ prendre le fichier (le pli « {g} », nom lu dans d4.foldSources) : le lieu est dans l'intitulé, les noms suivent comme avant (une seule ligne)
    waiting: ['Fichier attendu (dans « {g} »)', 'File expected (in “{g}”)',
      'Datei erwartet (unter „{g}“)', 'Archivo esperado (en «{g}»)'
    ],
    // où se prend le fichier : la ligne dit l'endroit, sans lien (rien n'ouvre encore le pli de la source depuis cette phrase) ; {g} : le nom du pli, celui de l'écran
    ead: ['À lire avec l’EAD', 'To read with the EAD', 'Mit dem EAD zu lesen', 'Por leer con el EAD'],
    personal: ['Attendent la coche d’usage personnel', 'Waiting for the personal-use tick',
      'Warten auf das Häkchen für den persönlichen Gebrauch', 'Esperan la casilla de uso personal'
    ],
    unknown: ['Sans état lu', 'State not read', 'Zustand nicht gelesen', 'Sin estado leído'],
    more: ['et {n} autres', 'and {n} more', 'und {n} weitere', 'y {n} más'],
    'r_parser-old': ['lecteur plus ancien que celui de la suite', 'read by an older reader than the suite’s',
      'von einem älteren Leser als dem der Suite gelesen', 'leído por un lector anterior al de la suite'
    ],
    'r_source-newer': ['une source plus récente existe', 'a newer source exists', 'es gibt eine neuere Quelle',
      'existe una fuente más reciente'
    ],
    // SOG-0773 (d) : la raison commune à plusieurs pays, quand TOUS sont en première lecture seule (sans les sources) ; dès qu'un pays a un fichier modifié : « r_inputs-changed »
    'r_inputs-first-read': ['usage personnel coché depuis la construction', 'personal use ticked since the build',
      'persönliche Nutzung seit der Erstellung angekreuzt', 'uso personal marcado desde la construcción'
    ],
    'r_inputs-changed': ['sources modifiées depuis la construction', 'sources changed since the build',
      'Quellen seit dem Aufbau geändert', 'fuentes modificadas desde la construcción'
    ],
    'r_never-built': ['jamais construite', 'never built', 'nie aufgebaut', 'nunca construida']
  },
  // SOG-0119 : ce que disent les verbes d'état du lanceur des autres jeux (proc/status, vfr/status, aircraft/status), en mots, dans la ligne repliée du jeu
  ss: {
    'older-than-cycle': ['plus ancien que le cycle {cycle}', 'older than cycle {cycle}', 'älter als Zyklus {cycle}',
      'anterior al ciclo {cycle}'
    ],
    'older-count': ['{n} plus anciens que le cycle', '{n} older than the cycle', '{n} älter als der Zyklus', '{n} anteriores al ciclo'],
    'not-fetched': ['pas encore téléchargé', 'not downloaded yet', 'noch nicht heruntergeladen', 'aún sin descargar'],
    'not-built': ['téléchargé, pas construit', 'downloaded, not built', 'heruntergeladen, nicht aufgebaut', 'descargado, sin construir'],
    // SOG-0428 : des terrains lus à la main d'un cycle passé (l'État n'est pas construit en entier)
    'held-older': ['{n} terrains lus à la main sont d’un cycle plus ancien', '{n} aerodromes read by hand are from an older cycle',
      '{n} von Hand gelesene Flugplätze stammen aus einem älteren Zyklus',
      '{n} aeródromos leídos a mano son de un ciclo anterior'
    ],
    'ead-per-aerodrome': ['un terrain à la fois (EAD)', 'one aerodrome at a time (EAD)', 'ein Flugplatz nach dem anderen (EAD)',
      'un aeródromo a la vez (EAD)'
    ],
    // SOG-0864 (AeroDB 463a7e153, les mots de l’ergonome) : la raison d’un État « à faire » dont les procédures sont d’un lecteur plus ancien, ou ont été construites avant l’arrivée de la base du cycle
    'reader-changed': ['le lecteur a changé', 'the reader has changed', 'der Leser hat sich geändert', 'el lector ha cambiado'],
    'base-came': ['la base du cycle est arrivée depuis', 'the base of the cycle has arrived since',
      'die Basis des Zyklus ist seitdem eingetroffen',
      'la base del ciclo ha llegado desde entonces'
    ],
    // SOG-0862 (AeroDB 029f78492, les mots de l’ergonome) : l’eAIP dont la base SIA du même cycle a été reconstruite depuis avec d’autres positions ; {c} : le cycle de l’État (built.cycle)
    'base-changed': ['la base du cycle {c} a été reconstruite depuis', 'the base of cycle {c} has been rebuilt since',
      'die Basis des Zyklus {c} wurde seitdem neu aufgebaut', 'la base del ciclo {c} ha sido reconstruida desde entonces'
    ],
    'base-changed-plain': ['la base du cycle a été reconstruite depuis', 'the base of the cycle has been rebuilt since',
      'die Basis des Zyklus wurde seitdem neu aufgebaut', 'la base del ciclo ha sido reconstruida desde entonces'
    ],
    'no-source': ['pas de source', 'no source', 'keine Quelle', 'sin fuente'],
    partial: ['{n} sur {of} terrains construits', '{n} of {of} aerodromes built', '{n} von {of} Flugplätzen aufgebaut',
      '{n} de {of} aeródromos construidos'
    ], // SOG-0952 (les mots de l'ergonome, 18 déc. 2026) : un compte neutre, gris, jamais « à faire » ni « incomplet » (sur un poste à la demande ce n'est pas un manque) ; l'unité s'écrit (les terrains dont les points VFR sont construits ; « {d} sur {n} cartes » est un autre compte)
    'unknown-cycle': ['cycle inconnu pour {n} (à refaire)', 'cycle unknown for {n} (redo)', 'Zyklus für {n} unbekannt (neu erstellen)',
      'ciclo desconocido para {n} (rehacer)'
    ],
    'no-base': ['pas de base pour vérifier', 'no base to check against', 'keine Basis zum Prüfen', 'sin base para comprobar'],
    'no-db': ['base des aéronefs absente', 'aircraft database missing', 'Luftfahrzeugdatenbank fehlt', 'base de aeronaves ausente'],
    'fleet-types-missing': ['{n} types de la flotte absents de la base', '{n} fleet types missing from the database',
      '{n} Flottentypen fehlen in der Datenbank', '{n} tipos de la flota ausentes de la base'
    ]
  },
  // SOG-0318 : la phrase de tête de la fiche d'un pays : ce qu'il faut faire MAINTENANT (une seule), que rien dessous ne contredit
  now: {
    // la phrase de tête d'un pays DÉJÀ construit sans le fichier à la main de sa source : la base est faite, le fichier ajoute les points et les voies
    fileBuilt: [
      'Pays construit sans points ni voies : le fichier {s} les ajoutera (où le prendre, juste dessous).',
      'Country built without points or airways: the {s} file will add them (where to get it, just below).',
      'Land ohne Punkte und Strecken erstellt: die {s}-Datei fügt sie hinzu (wo man sie bekommt, direkt darunter).',
      'País construido sin puntos ni aerovías: el archivo {s} los añadirá (dónde conseguirlo, justo debajo).'
    ],
    filesBuilt: [
      'Pays construit sans points ni voies : les fichiers {s} les ajouteront (où les prendre, juste dessous).',
      'Country built without points or airways: the {s} files will add them (where to get them, just below).',
      'Land ohne Punkte und Strecken erstellt: die {s}-Dateien fügen sie hinzu (wo man sie bekommt, direkt darunter).',
      'País construido sin puntos ni aerovías: los archivos {s} los añadirán (dónde conseguirlos, justo debajo).'
    ],
    // un pays jamais construit dont le bouton est actif : le fichier n'est pas requis, il ajoute les points et les voies
    handFileOptional: [
      '{s} : sans son fichier, ce pays se construit sans points ni voies ; à prendre à la main sur le site de la source, puis « Choisir le fichier… », plus bas.',
      '{s}: without its file, this country is built without points or airways; to take by hand on the site of the source, then “Choose the file…”, below.',
      '{s}: ohne die Datei wird dieses Land ohne Punkte und Strecken erstellt; auf der Seite der Quelle von Hand zu holen, dann „Datei wählen…“, weiter unten.',
      '{s}: sin su archivo, este país se construye sin puntos ni aerovías; por tomar a mano en el sitio de la fuente, luego «Elegir el archivo…», más abajo.'
    ],
    handFilesOptional: [
      '{s} : sans ses {n} fichiers, ce pays se construit sans points ni voies ; à prendre à la main sur le site de la source, puis « Choisir le fichier… », plus bas.',
      '{s}: without its {n} files, this country is built without points or airways; to take by hand on the site of the source, then “Choose the file…”, below.',
      '{s}: ohne die {n} Dateien wird dieses Land ohne Punkte und Strecken erstellt; auf der Seite der Quelle von Hand zu holen, dann „Datei wählen…“, weiter unten.',
      '{s}: sin sus {n} archivos, este país se construye sin puntos ni aerovías; por tomar a mano en el sitio de la fuente, luego «Elegir el archivo…», más abajo.'
    ],
    handFiles: [
      '{s} : {n} fichiers du cycle en vigueur à prendre à la main sur le site de la source, puis « Choisir le fichier… », plus bas.',
      '{s}: {n} files of the cycle in force to take by hand on the site of the source, then “Choose the file…”, below.',
      '{s}: {n} Dateien des gültigen Zyklus auf der Seite der Quelle von Hand zu holen, dann „Datei wählen…“, weiter unten.',
      '{s}: {n} archivos del ciclo vigente por tomar a mano en el sitio de la fuente, luego «Elegir el archivo…», más abajo.'
    ],
    handFile: [
      '{s} : le fichier du cycle en vigueur est à prendre à la main sur le site de la source, puis « Choisir le fichier… », plus bas.',
      '{s}: the file of the cycle in force is to take by hand on the site of the source, then “Choose the file…”, below.',
      '{s}: die Datei des gültigen Zyklus ist auf der Seite der Quelle von Hand zu holen, dann „Datei wählen…“, weiter unten.',
      '{s}: el archivo del ciclo vigente se toma a mano en el sitio de la fuente, luego «Elegir el archivo…», más abajo.'
    ],
    fetchFailed: ['{s} : la prise sur le site a échoué. Réessayez, ou déposez {w} à la main.',
      '{s}: the taking from the site failed. Try again, or deposit {w} by hand.',
      '{s}: die Übernahme von der Webseite ist fehlgeschlagen. Versuchen Sie es erneut oder hinterlegen Sie {w} von Hand.',
      '{s}: la toma desde el sitio falló. Reintente, o deposite {w} a mano.'
    ],
    editionUnknown: ['Ce pays est construit sur un dépôt à la main du {d} : son édition n’est pas connue.',
      'This country is built on a hand deposit of {d}: its edition is not known.',
      'Dieses Land ist auf einer Hinterlegung von Hand vom {d} erstellt: ihre Ausgabe ist unbekannt.',
      'Este país está construido sobre un depósito a mano del {d}: su edición es desconocida.'
    ],
    kept: ['Ce pays reste à jour (construit le {b}) ; la dernière prise a échoué, rien n’a changé.',
      'This country stays up to date (built on {b}); the last taking failed, nothing changed.',
      'Dieses Land bleibt aktuell (erstellt am {b}); die letzte Übernahme ist fehlgeschlagen, nichts hat sich geändert.',
      'Este país sigue al día (construido el {b}); la última toma falló, nada cambió.'
    ],
    pickEdition: ['Une édition plus récente attend dans Téléchargements : prenez-la, le pays se reconstruit ensuite.',
      'A newer edition waits in Downloads: take it, then the country rebuilds.',
      'Eine neuere Ausgabe wartet in Downloads: übernehmen Sie sie, danach wird das Land neu aufgebaut.',
      'Una edición más reciente espera en Descargas: tómela y luego el país se reconstruye.'
    ],
    rename: ['Le lanceur ne prend pas le nom « {n} » : renommez-le sans accent ni signe spécial, puis prenez-le.',
      'The launcher does not take the name “{n}”: rename it without accent or special character, then take it.',
      'Der Starter übernimmt den Namen „{n}“ nicht: benennen Sie ihn ohne Akzent und Sonderzeichen um, dann übernehmen Sie ihn.',
      'El lanzador no toma el nombre «{n}»: renómbrelo sin acento ni signo especial y luego tómelo.'
    ],
    pick: ['Un fichier est dans Téléchargements : prenez-le, ce pays se reconstruit ensuite.',
      'A file is in Downloads: take it, then this country rebuilds.',
      'Eine Datei liegt in Downloads: übernehmen Sie sie, danach wird dieses Land neu aufgebaut.',
      'Hay un archivo en Descargas: tómelo y luego este país se reconstruye.'
    ],
    file: ['Ce pays attend un fichier : déposez-le d’abord (où le prendre, juste dessous).',
      'This country waits for a file: deposit it first (where to get it, just below).',
      'Dieses Land wartet auf eine Datei: zuerst hinterlegen (wo man sie bekommt, direkt darunter).',
      'Este país espera un archivo: deposítelo primero (dónde conseguirlo, justo debajo).'
    ],
    tick: ['Cochez la case d’usage personnel (en bas de la page) pour que ce pays puisse se reconstruire.',
      'Tick the personal-use box (at the bottom of the page) so that this country can rebuild.',
      'Kreuzen Sie das Kästchen für den persönlichen Gebrauch an (unten auf der Seite), damit dieses Land neu aufgebaut werden kann.',
      'Marque la casilla de uso personal (al final de la página) para que este país pueda reconstruirse.'
    ],
    update: ['Rien à déposer : « Mettre à jour ce pays » fait le reste.', 'Nothing to deposit: “Update this country” does the rest.',
      'Nichts zu hinterlegen: „Dieses Land aktualisieren“ erledigt den Rest.',
      'Nada que depositar: «Actualizar este país» hace el resto.'
    ],
    build: ['Rien à déposer : « Construire ce pays » fait le reste.', 'Nothing to deposit: “Build this country” does the rest.',
      'Nichts zu hinterlegen: „Dieses Land erstellen“ erledigt den Rest.',
      'Nada que depositar: «Construir este país» hace el resto.'
    ],
    // SOG-0812 : à la place de « fait le reste » quand une source du pays ne se lit qu'avec l'EAD et qu'aucun accès n'est configuré ; {s} : le nom de la source, pris à la fiche
    eadAccess: ['Accès EAD à configurer : sans lui, « Mettre à jour ce pays » ne lit pas {s}.',
      'EAD access to configure: without it, “Update this country” does not read {s}.',
      'EAD-Zugang einzurichten: Ohne ihn liest „Dieses Land aktualisieren“ {s} nicht.',
      'Acceso EAD por configurar: sin él, «Actualizar este país» no lee {s}.'
    ],
    eadAccessBuild: ['Accès EAD à configurer : sans lui, « Construire ce pays » ne lit pas {s}.',
      'EAD access to configure: without it, “Build this country” does not read {s}.',
      'EAD-Zugang einzurichten: Ohne ihn liest „Dieses Land erstellen“ {s} nicht.',
      'Acceso EAD por configurar: sin él, «Construir este país» no lee {s}.'
    ],
    // SOG-0823 (B2) : à jour, mais construit à un cycle qui n'est plus celui en vigueur : jamais « cycle en cours »
    freshOlder: ['Rien à faire : aucune source plus récente n’est connue, lu par la version actuelle.',
      'Nothing to do: no newer source is known, read by the current version.',
      'Nichts zu tun: keine neuere Quelle bekannt, von der aktuellen Version gelesen.',
      'Nada que hacer: no se conoce ninguna fuente más reciente, leído por la versión actual.'
    ],
    fresh: ['Rien à faire : cycle en cours, lu par la version actuelle.', 'Nothing to do: cycle in force, read by the current version.',
      'Nichts zu tun: gültiger Zyklus, von der aktuellen Version gelesen.',
      'Nada que hacer: ciclo vigente, leído por la versión actual.'
    ]
  },
  // la ligne « X-Plane (personnel, local) » du bloc des sources personnelles (Q-0108) : le dossier d'X-Plane, tapé une fois, vérifié et gardé par le lanceur ; jamais le chemin à l'écran
  xp: {
    title: ['X-Plane (personnel, local)', 'X-Plane (personal, local)', 'X-Plane (persönlich, lokal)', 'X-Plane (personal, local)'],
    field: ['Dossier d’X-Plane', 'X-Plane folder', 'X-Plane-Ordner', 'Carpeta de X-Plane'],
    save: ['Enregistrer', 'Save', 'Speichern', 'Guardar'],
    choose: ['Choisir le dossier…', 'Choose the folder…', 'Ordner wählen…', 'Elegir la carpeta…'],
    // le bouton éteint dit POURQUOI (le code fermé `chooseWhy` du lanceur) ; le champ reste le moyen
    chooseWhy: {
      'no-tkinter': [
        'Fenêtre de choix indisponible : le Python de ce poste n’a pas son module de fenêtres. Écrivez le chemin dans le champ.',
        'Choose window unavailable: the Python on this computer lacks its window module. Type the path in the field.',
        'Auswahlfenster nicht verfügbar: Dem Python auf diesem Rechner fehlt das Fenstermodul. Schreiben Sie den Pfad ins Feld.',
        'Ventana de elección no disponible: al Python de este equipo le falta su módulo de ventanas. Escriba la ruta en el campo.'
      ],
      'no-display': ['Fenêtre de choix indisponible : ce poste n’a pas d’écran. Écrivez le chemin dans le champ.',
        'Choose window unavailable: this computer has no screen. Type the path in the field.',
        'Auswahlfenster nicht verfügbar: Dieser Rechner hat keinen Bildschirm. Schreiben Sie den Pfad ins Feld.',
        'Ventana de elección no disponible: este equipo no tiene pantalla. Escriba la ruta en el campo.'
      ]
    },
    choosing: ['La fenêtre de choix est ouverte sur ce poste ; elle peut être derrière le navigateur.',
      'The choice window is open on this workstation; it may be behind the browser.',
      'Das Auswahlfenster ist auf diesem Rechner geöffnet; es kann hinter dem Browser liegen.',
      'La ventana de elección está abierta en este equipo; puede estar detrás del navegador.'
    ],
    clear: ['Effacer', 'Clear', 'Löschen', 'Borrar'],
    ok: ['Enregistré — X-Plane', 'Saved — X-Plane', 'Gespeichert — X-Plane', 'Guardado — X-Plane'],
    okCycle: ['Enregistré — X-Plane, cycle {c}', 'Saved — X-Plane, cycle {c}', 'Gespeichert — X-Plane, Zyklus {c}',
      'Guardado — X-Plane, ciclo {c}'
    ],
    missing: ['Dossier introuvable', 'Folder not found', 'Ordner nicht gefunden', 'Carpeta no encontrada'],
    // SOG-0521 (1, l’ergonome, 10 déc.) : le dossier n’a ni Output, ni Custom Data, ni Resources ; le chemin est gardé tel que tapé, rien n’est lu
    notXplane: ['Ce dossier ne ressemble pas à un dossier d’X-Plane.', 'This folder does not look like an X-Plane folder.',
      'Dieser Ordner sieht nicht wie ein X-Plane-Ordner aus.',
      'Esta carpeta no parece una carpeta de X-Plane.'
    ],
    // SOG-0521 (1) : une ligne par dossier lu, SANS tiret, avec ce que le pilote perd (les mots de ses écrans : « mesures », Aéronefs et Compte rendu) ; Custom Data : sans la coche, ce n’est ni « trouvé » ni « absent »
    fromOutput: ['Dossier d’X-Plane déduit du dossier Output que vous avez donné.',
      'X-Plane folder deduced from the Output folder you gave.', 'X-Plane-Ordner aus dem angegebenen Output-Ordner abgeleitet.',
      'Carpeta de X-Plane deducida de la carpeta Output que usted indicó.'
    ],
    outFound: ['Output : trouvé.', 'Output: found.', 'Output: gefunden.', 'Output: encontrado.'],
    outAbsent: ['Output : absent. Les mesures d’X-Plane ne seront pas lues (Aéronefs, Compte rendu, Statistiques).',
      'Output: absent. The X-Plane measurements will not be read (Aircraft, Mission report, Statistics).',
      'Output: nicht vorhanden. Die X-Plane-Messungen werden nicht gelesen (Luftfahrzeuge, Einsatzbericht, Statistik).',
      'Output: ausente. No se leerán las mediciones de X-Plane (Aeronaves, Informe de misión, Estadísticas).'
    ],
    outOwn: ['Output : réglé à part, gardé.', 'Output: set separately, kept.', 'Output: gesondert festgelegt, beibehalten.',
      'Output: ajustada aparte, conservada.'
    ],
    outUseRoot: ['Utiliser celui du dossier d’X-Plane', 'Use the one in the X-Plane folder', 'Den aus dem X-Plane-Ordner verwenden',
      'Usar la de la carpeta de X-Plane'
    ],
    cdFound: ['Custom Data : trouvé.', 'Custom Data: found.', 'Custom Data: gefunden.', 'Custom Data: encontrado.'],
    cdAbsent: ['Custom Data : absent. Les données de navigation sont lues dans Resources/default data.',
      'Custom Data: absent. The navigation data is read from Resources/default data.',
      'Custom Data: nicht vorhanden. Die Navigationsdaten werden aus Resources/default data gelesen.',
      'Custom Data: ausente. Los datos de navegación se leen en Resources/default data.'
    ],
    cdAbsentNone: ['Aucune donnée de navigation dans ce dossier : ni Custom Data ni Resources/default data.',
      'No navigation data in this folder: neither Custom Data nor Resources/default data.',
      'Keine Navigationsdaten in diesem Ordner: weder Custom Data noch Resources/default data.',
      'Ningún dato de navegación en esta carpeta: ni Custom Data ni Resources/default data.'
    ],
    cdUnread: ['Custom Data : non lu tant que vous n’avez pas certifié votre usage personnel d’X-Plane.',
      'Custom Data: not read until you certify your personal use of X-Plane.',
      'Custom Data: wird erst gelesen, wenn Sie Ihre persönliche Nutzung von X-Plane bestätigen.',
      'Custom Data: no se lee mientras no certifique su uso personal de X-Plane.'
    ],
    cdCertify: ['Certifier', 'Certify', 'Bestätigen', 'Certificar'],
    unreadable: ['Dossier illisible', 'Folder unreadable', 'Ordner nicht lesbar', 'Carpeta ilegible'],
    notConfigured: ['Non configuré', 'Not configured', 'Nicht eingerichtet', 'No configurado'],
    // la lecture du réseau de repli (verbe xplane/build, lancée par « Enregistrer » et par « Mettre à jour ») : en cours, en attente d'une autre opération, lue (cycle et tronçons), ou non lue — UNE phrase par code du contrat, jamais un texte du lanceur
    netRun: ['Lecture du réseau X-Plane…', 'Reading the X-Plane network…', 'X-Plane-Netz wird gelesen…', 'Leyendo la red de X-Plane…'],
    netWait: ['Lecture du réseau X-Plane après l’opération en cours…', 'Reading the X-Plane network after the current operation…',
      'X-Plane-Netz wird nach dem laufenden Vorgang gelesen…', 'La red de X-Plane se leerá al terminar la operación en curso…'
    ],
    netDone: ['Réseau lu — cycle {c}, {n} tronçon(s)', 'Network read — cycle {c}, {n} leg(s)',
      'Netz gelesen — Zyklus {c}, {n} Teilstück(e)',
      'Red leída — ciclo {c}, {n} tramo(s)'
    ],
    netDoneNoCycle: ['Réseau lu — {n} tronçon(s)', 'Network read — {n} leg(s)', 'Netz gelesen — {n} Teilstück(e)',
      'Red leída — {n} tramo(s)'
    ],
    netFail: {
      'not-personal': ['Réseau non lu — cochez d’abord l’usage personnel', 'Network not read — tick personal use first',
        'Netz nicht gelesen — kreuzen Sie zuerst die persönliche Nutzung an', 'Red no leída — marque primero el uso personal'
      ],
      'not-configured': ['Réseau non lu — dossier non configuré', 'Network not read — folder not configured',
        'Netz nicht gelesen — Ordner nicht eingerichtet',
        'Red no leída — carpeta no configurada'
      ],
      missing: ['Réseau non lu — dossier introuvable', 'Network not read — folder not found',
        'Netz nicht gelesen — Ordner nicht gefunden',
        'Red no leída — carpeta no encontrada'
      ],
      'not-xplane': ['Réseau non lu — ce n’est pas un dossier X-Plane', 'Network not read — this is not an X-Plane folder',
        'Netz nicht gelesen — das ist kein X-Plane-Ordner', 'Red no leída — no es una carpeta de X-Plane'
      ],
      refused: ['Réseau non lu — demande refusée', 'Network not read — request refused', 'Netz nicht gelesen — Anfrage abgelehnt',
        'Red no leída — solicitud rechazada'
      ],
      unreadable: ['Réseau non lu — fichiers illisibles', 'Network not read — files unreadable',
        'Netz nicht gelesen — Dateien nicht lesbar',
        'Red no leída — archivos ilegibles'
      ],
      'too-big': ['Réseau non lu — fichiers trop volumineux', 'Network not read — files too big', 'Netz nicht gelesen — Dateien zu groß',
        'Red no leída — archivos demasiado grandes'
      ],
      nothing: ['Réseau non lu — rien à lire dans ce dossier', 'Network not read — nothing to read in this folder',
        'Netz nicht gelesen — in diesem Ordner gibt es nichts zu lesen', 'Red no leída — no hay nada que leer en esta carpeta'
      ],
      'no-zones': ['Réseau non lu — aucune zone sans réseau officiel', 'Network not read — no zone without an official network',
        'Netz nicht gelesen — keine Zone ohne amtliches Netz', 'Red no leída — ninguna zona sin red oficial'
      ]
    },
    reason: {
      badBody: ['Demande refusée', 'Request refused', 'Anfrage abgelehnt', 'Solicitud rechazada'],
      tooLong: ['Chemin trop long (260 signes au plus)', 'Path too long (260 characters at most)',
        'Pfad zu lang (höchstens 260 Zeichen)', 'Ruta demasiado larga (260 caracteres como máximo)'
      ],
      refused: ['Chemin refusé par le lanceur', 'Path refused by the launcher', 'Pfad vom Starter abgelehnt',
        'Ruta rechazada por el lanzador'
      ],
      notAFolder: ['Ce n’est pas un dossier', 'This is not a folder', 'Das ist kein Ordner', 'No es una carpeta'],
      notXplane: ['Pas un dossier X-Plane : les fichiers de navigation sont introuvables',
        'Not an X-Plane folder: the navigation files cannot be found',
        'Kein X-Plane-Ordner: die Navigationsdateien wurden nicht gefunden',
        'No es una carpeta de X-Plane: no se encuentran los archivos de navegación'
      ],
      notPersonal: ['Cochez d’abord l’usage personnel', 'Tick personal use first',
        'Kreuzen Sie zuerst die persönliche Nutzung an', 'Marque primero el uso personal'
      ]
    }
  }
};
