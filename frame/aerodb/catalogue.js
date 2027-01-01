(() => {
  'use strict';
  // V3 aerodb — le catalogue des sources de données aéronautiques (SPEC § 5 sexies ; contrat du module Données, 28 octobre 2026) :
  // données seules, aucun appel réseau, servi aux modules par aerodb.sources() (un module ne charge pas les fichiers d'aerodb) et
  // lu par l'écran « Sources » (sources.js) tant qu'il existe. Une ligne par source utilisée, envisagée ou écartée :
  //   { id, no (ligne du tableau 1.2 de docs/technique/V3_DONNEES_REGENERATION.md, ou null), status ('used' | 'candidate' |
  //     'abandoned'), group ('base' | 'proc' | 'aircraft' | 'weather' : le groupe du module Données), zones (zones nourries, '*' :
  //     toutes celles de la couverture), fetch { how: 'launcher' | 'pick' | 'none', provider?, glob?, name? } (comment la source
  //     arrive sur le poste : téléchargée par le lanceur, prise dans Téléchargements ou un sélecteur, ou rien), build { runtime:
  //     'worker' | 'python' | 'none', id } (le constructeur, SPEC § 5 septies), publish (vers le dépôt des données ; jamais pour
  //     X-Plane / Navigraph), cycled (adresse du cycle AIRAC), n [fr, en, de, es], url (chaîne, ou fonction du cycle), gives [4],
  //     lic [4] (d'après LICENSE.md), how [4]? (le geste pour l'obtenir) 
  //     account (le compte À OUVRIR pour la prendre, et rien d'autre : la licence d'usage est un autre sujet ; 'none' seulement là où le dépôt documente une source sans connexion, 'sia' | 'eurocontrol' | 'nats' | 'other',
  //     'unknown' ce que ni le catalogue ni les documents ne disent : jamais 'none' par défaut ; SOG data.10) }.
  // Les cycles sont ceux d'airac.js (AeroAirac) : une adresse se construit pour une date d'effet « AAAA-MM-JJ » ou un « AANN ».
  // API : AeroCatalogue.{ SOURCES, ORDER, GROUPS, EAD_STATES (outcome, layout, names), COVERAGE, PARSER_VERSION, READ_REASONS (codes de lecture → [fr, en, de, es]), byId, urlOf, eaipBase, cifpName, cifpUrl, siaPage, siaFileInfo,
  //   cifpFileInfo } ; AeroSources : le même objet avec cycleOf / cycleDate (écran « Sources », jusqu'à son retrait).
  const A = (typeof window !== 'undefined' ? window : self).AeroAirac;
  if (!A) throw new Error('catalogue.js: airac.js must be loaded first');
  const MON = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
  /** Date d'effet d'un cycle donné en « AANN », en date, ou rien (le cycle en vigueur). */
  const dateOf = c => (/^\d{4}$/.test(String(c || '')) ? A.cycleDate(c) : c ? A.cycleOf(c).date : A.cycleOf().date);
  /** Dossier AIRAC de l'eAIP du SIA : …/media/dvd/eAIP_01_OCT_2026/FRANCE/AIRAC-2026-10-01 (cycle « 2610 » ou date). Les
   *  dossiers des cycles passés sont retirés (404 le 26 octobre pour 2607 à 2609) ; celui du suivant paraît quelques jours avant. */
  function eaipBase(cycle) {
    const d = dateOf(cycle),
      [y, m, j] = d.split('-');
    return `https://www.sia.aviation-civile.gouv.fr/media/dvd/eAIP_${j}_${MON[+m - 1]}_${y}/FRANCE/AIRAC-${d}`;
  }
  /** Les régions de l'eAIP du SIA (SOG-0054) : le disque (…/eAIP_29_OCT_2026/) en publie cinq, de même disposition et de mêmes tables de codage ; chaque région a son dossier AIRAC, à SA date (écrite dans sa page d'accueil, non
   *  calculable : le lanceur la lit, proc/regions). Miroir de SIA_REGIONS de tools/proc_sia.py (vérifié par le cas K88) : les codes exacts avant les préfixes (LFVM et LFVP sont de CAR-SAM-NAM, non de FRANCE ; FM : la Réunion et Mayotte
   *  seulement, les autres terrains FM sont de Madagascar et des Comores). */
  const SIA_REGIONS = {
    FRANCE: {
      prefixes: ['LF'],
      codes: []
    },
    'PAC-P': {
      prefixes: ['NT'],
      codes: []
    },
    'PAC-N': {
      prefixes: ['NW', 'NL'],
      codes: []
    },
    RUN: {
      prefixes: [],
      codes: ['FMCZ', 'FMEE', 'FMEP']
    },
    'CAR-SAM-NAM': {
      prefixes: ['TF', 'SO'],
      codes: ['LFVM', 'LFVP']
    }
  };
  /** La région de l'eAIP du SIA qui publie ce terrain (« FRANCE », « PAC-P »…), ou null (un autre État, un code mal formé). */
  function siaRegionOf(icao) {
    const k = String(icao ?? '').trim().toUpperCase();
    if (!/^[A-Z0-9]{4}$/.test(k)) return null;
    for (const [region, r] of Object.entries(SIA_REGIONS))
      if (r.codes.includes(k)) return region;
    for (const [region, r] of Object.entries(SIA_REGIONS))
      if (r.prefixes.some(p => k.startsWith(p))) return region;
    return null;
  }
  /** Nom du paquet CIFP de la FAA : CIFP_<aammjj> (date d'effet du cycle : 2610 → CIFP_261001). */
  function cifpName(cycle) {
    const [y, m, j] = dateOf(cycle).split('-');
    return `CIFP_${y.slice(2)}${m}${j}.zip`;
  }
  const cifpUrl = cycle => `https://aeronav.faa.gov/Upload_313-d/cifp/${cifpName(cycle)}`;
  /** Page du SIA du produit « Données aéronautiques XML » du cycle (rang dans l'année, deux chiffres, et année). */
  function siaPage(cycle) {
    const c = /^\d{4}$/.test(String(cycle || '')) ? cycle : A.idOf(dateOf(cycle));
    return `https://www.sia.aviation-civile.gouv.fr/produits-numeriques-en-libre-disposition/donnees-aeronautiques-xml-airac-${c.slice(2)}-${c.slice(0, 2)}.html`;
  }

  /** Nom d'un ZIP du SIA export_xml_bd_SIA_<AAAA-MM-JJ>-v<nn>.zip (casse libre, copie « (1) » admise) : { ok, date, version, cycle
   *  (date d'effet du cycle en vigueur à cette date), id } ; ok faux si le nom ne suit pas le modèle. */
  function siaFileInfo(name) {
    const m = /^export_xml_bd_sia_(\d{4})-(\d{2})-(\d{2})(?:-v(\d+))?(?:\s*\(\d+\))?\.zip$/i.exec(String(name || '').trim());
    if (!m) return {
      ok: false
    };
    const date = `${m[1]}-${m[2]}-${m[3]}`,
      c = A.cycleOf(date);
    return {
      ok: true,
      date,
      version: m[4] ? +m[4] : 1,
      cycle: c.date,
      id: c.id
    };
  }
  /** Nom d'un CIFP fourni : CIFP_<aammjj>.zip → { ok, date, cycle (date d'effet), id }. */
  function cifpFileInfo(name) {
    const m = /^CIFP_(\d{2})(\d{2})(\d{2})(?:\s*\(\d+\))?\.zip$/i.exec(String(name || '').trim());
    if (!m) return {
      ok: false
    };
    const date = `20${m[1]}-${m[2]}-${m[3]}`,
      c = A.cycleOf(date);
    return {
      ok: true,
      date,
      cycle: c.date,
      id: c.id
    };
  }

  // ---------------------------------------------------------------------------------------------------- les sources
  // Une ligne par source : { id, no (ligne du tableau 1.2 de docs/technique/V3_DONNEES_REGENERATION.md, ou null), status
  // ('used' : la suite s'en sert aujourd'hui ; 'candidate' : envisagée ; 'abandoned' : écartée, avec sa raison), cycled (adresse
  // du cycle AIRAC en vigueur), n [fr, en, de, es], url (chaîne, ou fonction du cycle), hosts (facultatif : l'autre hôte officiel de l'éditeur, SOG-0835, gardé par le cas K1432), gives [4] (ce qu'elle donne et où cela
  // va), lic [4] (licence ou conditions, d'après LICENSE.md), how [4] (facultatif : le geste pour l'obtenir), unavailable { since, note [4] } (SOG-0273 : l'éditeur ne publie plus le fichier : la source est rangée à part, ni « en retard » ni « à faire »), steps { why [4]? (SOG-0273 : la raison SUE de la prise à la main — rien d'inventé ; absente quand elle n'est pas connue), page: { url, home }, files: [{ name, url?, gives [4] }] } (SOG-0189, facultatif : le pas-à-pas d'une source déposée à la main, lu par stepsOf), et, facultatifs, pour la page « Sources et licences » : pub (l'éditeur, texte ou [4] ; à défaut le début du nom),
  // credit [4] (le crédit obligatoire), date (la date ou l'édition : texte), localOnly (vrai : lu sur ce poste seulement) }. Données seules :
  // l'écran (sources.js) ne fait qu'afficher des liens, aucune récupération.
  // rhythm (SOG-0369) : le rythme de publication de la source — « airac » (un fichier par cycle), « editions », « daily », « none » (aucun : jamais « périmé », elle dit son âge) ; le même que celui de shared/aero_zones.js (K280).
  const SOURCES = [{
    id: 'sia',
    account: 'sia',
    rhythm: 'airac',
    group: 'base',
    steps: {
      why: ['le SIA ne propose ce fichier que par son panier : « Ajouter au panier », puis valider le panier',
        'the SIA offers this file only through its basket: "Ajouter au panier" (add to basket), then check out',
        'das SIA bietet diese Datei nur über seinen Warenkorb an: „Ajouter au panier“ (in den Warenkorb), dann abschließen',
        'el SIA ofrece este archivo solo por su cesta: « Ajouter au panier » (añadir a la cesta) y validar'
      ],
      page: {
        url: c => siaPage(c),
        home: 'https://www.sia.aviation-civile.gouv.fr/'
      },
      files: [{
        name: 'export_xml_bd_SIA_<AAAA-MM-JJ>-v<nn>.zip',
        what: ['La base XML du SIA (AIXM 4.5) du cycle',
          'The SIA XML base (AIXM 4.5) of the cycle',
          'Die XML-Basis des SIA (AIXM 4.5) des Zyklus',
          'La base XML del SIA (AIXM 4.5) del ciclo'
        ],
        where: [
          'SIA › Produits numériques en libre disposition › Données AIM › Données aéronautiques XML AIRAC <mm>/<aa> › « Ajouter au panier », puis valider le panier',
          'SIA › Produits numériques en libre disposition › Données AIM › Données aéronautiques XML AIRAC <mm>/<yy> › "Ajouter au panier" (add to basket), then check out the basket',
          'SIA › Produits numériques en libre disposition › Données AIM › Données aéronautiques XML AIRAC <MM>/<JJ> › „Ajouter au panier“ (in den Warenkorb), dann den Warenkorb abschließen',
          'SIA › Produits numériques en libre disposition › Données AIM › Données aéronautiques XML AIRAC <mm>/<aa> › « Ajouter au panier » (añadir a la cesta) y validar la cesta'
        ],
        verified: true,
        // ce que le fichier APPORTE, jamais son format (l'ergonome, 22 déc. 2026)
        gives: ['Toute la base de la France : espaces, terrains, balises, points, voies, obstacles.',
          'The whole base of France: airspaces, aerodromes, navaids, points, airways, obstacles.',
          'Die ganze Basis Frankreichs: Lufträume, Flugplätze, Funkfeuer, Punkte, Luftstraßen, Hindernisse.',
          'Toda la base de Francia: espacios, aeródromos, radioayudas, puntos, aerovías, obstáculos.'
        ]
      }]
    },
    zones: ['fr'],
    fetch: {
      how: 'pick',
      glob: 'export_xml_bd_sia_*.zip',
      name: 'export_xml_bd_SIA_<AAAA-MM-JJ>-v<nn>.zip'
    },
    build: {
      runtime: 'worker',
      id: 'sia'
    },
    publish: true,
    no: 1,
    status: 'used',
    cycled: true,
    n: ['SIA France (XML SIA + AIXM 4.5)', 'SIA France (XML SIA + AIXM 4.5)', 'SIA Frankreich (XML SIA + AIXM 4.5)',
      'SIA Francia (XML SIA + AIXM 4.5)'
    ],
    url: c => siaPage(c),
    gives: ['La base de la France : espaces, terrains, balises, points, points de report VFR, voies, obstacles (zone fr).',
      'The base of France: airspaces, aerodromes, navaids, points, VFR reporting points, airways, obstacles (zone fr).',
      'Die Basis Frankreichs: Lufträume, Flugplätze, Funkfeuer, Punkte, VFR-Meldepunkte, Luftstraßen, Hindernisse (Zone fr).',
      'La base de Francia: espacios, aeródromos, radioayudas, puntos, puntos de notificación VFR, aerovías, obstáculos (zona fr).'
    ],
    pub: 'SIA France (DGAC)',
    credit: ['Source : SIA, date de l’extraction', 'Source: SIA, date of the extract', 'Quelle: SIA, Datum des Auszugs',
      'Fuente: SIA, fecha de la extracción'
    ],
    localOnly: false,
    lic: ['Licence ouverte du SIA (source et date citées)', 'SIA open licence (source and date named)',
      'Offene Lizenz des SIA (Quelle und Datum genannt)', 'Licencia abierta del SIA (fuente y fecha citadas)'
    ],
    how: ['Sur la page du produit : la commande (0 €), puis le ZIP export_xml_bd_SIA_<date>-v<nn>.zip.',
      'On the product page: the order (0 €), then the ZIP export_xml_bd_SIA_<date>-v<nn>.zip.',
      'Auf der Produktseite: die Bestellung (0 €), dann die ZIP-Datei export_xml_bd_SIA_<Datum>-v<nn>.zip.',
      'En la página del producto: el pedido (0 €), luego el ZIP export_xml_bd_SIA_<fecha>-v<nn>.zip.'
    ]
  }, {
    id: 'geonames',
    account: 'none',
    group: 'base',
    zones: '*',
    fetch: {
      how: 'launcher',
      provider: 'geonames'
    },
    build: {
      runtime: 'worker',
      id: 'cities'
    },
    publish: true,
    no: 2,
    status: 'used',
    n: ['Villes (GeoNames)', 'Towns (GeoNames)', 'Städte (GeoNames)', 'Ciudades (GeoNames)'],
    url: 'https://download.geonames.org/export/dump/',
    gives: ['Les villes de chaque zone et les grandes villes du monde (carte, recherche de lieux).',
      'The towns of each zone and the world’s major towns (map, place search).',
      'Die Städte jeder Zone und die Großstädte der Welt (Karte, Ortssuche).',
      'Las ciudades de cada zona y las grandes ciudades del mundo (mapa, búsqueda de lugares).'
    ],
    pub: 'GeoNames',
    credit: ['GeoNames, CC BY 4.0 (geonames.org)', 'GeoNames, CC BY 4.0 (geonames.org)', 'GeoNames, CC BY 4.0 (geonames.org)',
      'GeoNames, CC BY 4.0 (geonames.org)'
    ],
    localOnly: false,
    lic: ['CC BY 4.0', 'CC BY 4.0', 'CC BY 4.0', 'CC BY 4.0']
  }, {
    id: 'mora',
    account: 'none',
    rhythm: 'none',
    group: 'base',
    zones: '*',
    fetch: {
      how: 'launcher',
      provider: 'terrain'
    },
    build: {
      runtime: 'worker',
      id: 'mora'
    },
    publish: true,
    no: 3,
    status: 'used',
    n: ['Relief (Terrain Tiles, Terrarium)', 'Elevation (Terrain Tiles, Terrarium)', 'Relief (Terrain Tiles, Terrarium)',
      'Relieve (Terrain Tiles, Terrarium)'
    ],
    url: 'https://registry.opendata.aws/terrain-tiles/',
    gives: ['Le relief : coupe verticale, grille MORA.', 'The terrain: vertical cut, MORA grid.',
      'Das Gelände: Vertikalschnitt, MORA-Gitter.',
      'El relieve: corte vertical, rejilla MORA.'
    ],
    pub: 'Sources ouvertes multiples (relief, OpenStreetMap)',
    credit: ['Chaque source est citée ; OpenStreetMap : © contributeurs OpenStreetMap, ODbL',
      'Each source is cited; OpenStreetMap: © OpenStreetMap contributors, ODbL',
      'Jede Quelle wird genannt; OpenStreetMap: © OpenStreetMap-Mitwirkende, ODbL',
      'Se cita cada fuente; OpenStreetMap: © colaboradores de OpenStreetMap, ODbL'
    ],
    localOnly: false,
    lic: ['Sources ouvertes multiples, chacune citée', 'Several open sources, each named', 'Mehrere offene Quellen, jede genannt',
      'Varias fuentes abiertas, cada una citada'
    ]
  }, {
    id: 'dircam',
    account: 'none',
    rhythm: 'none',
    group: 'base',
    steps: {
      why: [
        'le site de la DIRCAM ne répond plus (depuis environ un an, dit l\'utilisateur) : le fichier se prend dans le CD DIRCAM du SIA',
        'the DIRCAM site has not answered for about a year (user\'s word): the file is taken from the DIRCAM CD on the SIA site',
        'die DIRCAM-Seite antwortet seit etwa einem Jahr nicht mehr (Aussage des Nutzers): die Datei kommt von der DIRCAM-CD auf der SIA-Seite',
        'el sitio de la DIRCAM no responde desde hace casi un año (dicho por el usuario): el archivo se toma del CD DIRCAM del SIA'
      ],
      page: {
        url: 'https://www.dircam.dsae.defense.gouv.fr/fr/milaip',
        home: 'https://www.dircam.dsae.defense.gouv.fr/'
      },
      files: [{
        name: 'MIAM_OACI_ENR 5.7.pdf',
        file: 'info_aero_dircam.zip',
        link: 'https://www.sia.aviation-civile.gouv.fr/info_dircam',
        what: ['L’ENR 5.7 du MIAM, dans le CD DIRCAM du SIA',
          'ENR 5.7 of the MIAM, in the DIRCAM CD of the SIA site',
          'Die ENR 5.7 des MIAM, auf der DIRCAM-CD der SIA-Seite',
          'La ENR 5.7 del MIAM, en el CD DIRCAM del SIA'
        ],
        where: [
          'SIA › info_dircam › info_aero_dircam.zip (le CD DIRCAM, 1,3 Go) : l\'ENR 5.7 y est lue en place (PDF/MIAM/MIAM_OACI_ENR 5.7.pdf), rien à extraire',
          'SIA › info_dircam › info_aero_dircam.zip (the DIRCAM CD, 1.3 GB): the ENR 5.7 is read in place (PDF/MIAM/MIAM_OACI_ENR 5.7.pdf), nothing to extract',
          'SIA › info_dircam › info_aero_dircam.zip (die DIRCAM-CD, 1,3 GB): die ENR 5.7 wird dort an Ort und Stelle gelesen (PDF/MIAM/MIAM_OACI_ENR 5.7.pdf), nichts zu entpacken',
          'SIA › info_dircam › info_aero_dircam.zip (el CD DIRCAM, 1,3 GB): la ENR 5.7 se lee en el sitio (PDF/MIAM/MIAM_OACI_ENR 5.7.pdf), nada que extraer'
        ],
        verified: true,
        url: 'https://www.dircam.dsae.defense.gouv.fr/images/Stories/Doc/MIAM_OACI/MIAM_OACI_ENR%205.7.pdf',
        gives: ['ENR 5.7 · axes de ravitaillement en vol de la France', 'ENR 5.7 · air-to-air refuelling tracks of France',
          'ENR 5.7 · Luftbetankungsstrecken Frankreichs', 'ENR 5.7 · ejes de reabastecimiento en vuelo de Francia'
        ]
      }]
    },
    zones: ['fr'],
    fetch: {
      how: 'pick',
      glob: '*ENR*5.7*.pdf'
    },
    build: {
      runtime: 'worker',
      id: 'aar'
    },
    publish: true,
    no: 4,
    status: 'used',
    n: ['DIRCAM MIAM ENR 5.7 (axes de ravitaillement)', 'DIRCAM MIAM ENR 5.7 (refuelling tracks)',
      'DIRCAM MIAM ENR 5.7 (Luftbetankung)', 'DIRCAM MIAM ENR 5.7 (reabastecimiento)'
    ],
    url: 'https://www.dircam.dsae.defense.gouv.fr/images/Stories/Doc/MIAM_OACI/MIAM_OACI_ENR%205.7.pdf',
    gives: ['Les axes de ravitaillement en vol de la France.', 'The air-to-air refuelling tracks of France.',
      'Die Luftbetankungsstrecken Frankreichs.', 'Los ejes de reabastecimiento en vuelo de Francia.'
    ],
    pub: 'DIRCAM (Armée de l’Air et de l’Espace)',
    credit: ['Source : DIRCAM, MILAIP (origine citée)', 'Source: DIRCAM, MILAIP (origin cited)',
      'Quelle: DIRCAM, MILAIP (Herkunft genannt)', 'Fuente: DIRCAM, MILAIP (origen citado)'
    ],
    localOnly: false,
    lic: ['MILAIP : réutilisation non commerciale, origine citée', 'MILAIP: non-commercial reuse, origin named',
      'MILAIP: nichtkommerzielle Nutzung, Herkunft genannt', 'MILAIP: reutilización no comercial, origen citado'
    ]
  }, {
    id: 'sia_helistations',
    account: 'none',
    rhythm: 'editions',
    group: 'base',
    steps: {
      why: [
        'des hélistations n\'ont pas de code dans le fichier de la base du SIA, seulement leur nom : la liste du SIA donne leur code',
        'some heliports have no code in the SIA base file, only their name: the SIA list gives their code',
        'einige Hubschrauberlandeplätze haben in der SIA-Basisdatei keinen Code, nur ihren Namen: die SIA-Liste gibt ihren Code',
        'algunos helipuertos no tienen código en el archivo de la base del SIA, solo su nombre: la lista del SIA da su código'
      ],
      page: {
        url: 'https://www.sia.aviation-civile.gouv.fr/media/news/file//c/o/code_helistations_m_tropole_12_juin_2025.pdf',
        home: 'https://www.sia.aviation-civile.gouv.fr/'
      },
      files: [{
        name: 'code_helistations_m_tropole_12_juin_2025.pdf',
        link: 'https://www.sia.aviation-civile.gouv.fr/media/news/file//c/o/code_helistations_m_tropole_12_juin_2025.pdf',
        what: ['La liste des codes des hélistations de la métropole, éditée par le SIA',
          'The list of the codes of the heliports of mainland France, published by the SIA',
          'Die Liste der Codes der Hubschrauberlandeplätze des französischen Festlands, vom SIA herausgegeben',
          'La lista de los códigos de los helipuertos de la Francia metropolitana, publicada por el SIA'
        ],
        where: [
          'SIA › la liste des codes des hélistations (le lien ci-dessus ; si la page n\'existe plus, le dire par un signalement)',
          'SIA › the list of the heliport codes (the link above; if the page no longer exists, report it)',
          'SIA › die Liste der Hubschrauberlandeplatz-Codes (der Link oben; existiert die Seite nicht mehr, bitte melden)',
          'SIA › la lista de los códigos de helipuertos (el enlace de arriba; si la página ya no existe, avisarlo con un informe)'
        ],
        verified: true,
        gives: ['Les codes des hélistations : fiche et carte.',
          'The codes of the heliports: sheet and chart.',
          'Die Codes der Hubschrauberlandeplätze: Blatt und Karte.',
          'Los códigos de los helipuertos: ficha y carta.'
        ]
      }]
    },
    zones: ['fr'],
    fetch: {
      how: 'pick',
      glob: 'code_helistations_*.pdf'
    },
    build: {
      runtime: 'python',
      id: 'helistations'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['La liste des hélistations du SIA', 'The SIA list of heliports', 'Die SIA-Liste der Hubschrauberlandeplätze',
      'La lista de helipuertos del SIA'
    ],
    url: 'https://www.sia.aviation-civile.gouv.fr/media/news/file//c/o/code_helistations_m_tropole_12_juin_2025.pdf',
    gives: [
      'Le code des hélistations de la France métropolitaine : sans lui, leur symbole sur la Carte n\'ouvre ni fiche ni carte.',
      'The code of the heliports of mainland France: without it, their symbol on the Map opens neither sheet nor chart.',
      'Der Code der Hubschrauberlandeplätze des französischen Festlands: ohne ihn öffnet ihr Symbol auf der Karte weder Blatt noch Karte.',
      'El código de los helipuertos de la Francia metropolitana: sin él, su símbolo en el Mapa no abre ni ficha ni carta.'
    ],
    pub: 'SIA (Service de l’information aéronautique)',
    credit: ['Source : SIA, liste des codes des hélistations', 'Source: SIA, list of the heliport codes',
      'Quelle: SIA, Liste der Hubschrauberlandeplatz-Codes', 'Fuente: SIA, lista de códigos de helipuertos'
    ],
    localOnly: false,
    lic: ['Licence ouverte du SIA (origine citée)', 'SIA open licence (origin named)', 'Offene Lizenz des SIA (Herkunft genannt)',
      'Licencia abierta del SIA (origen citado)'
    ]
  }, {
    id: 'ukmil',
    account: 'none',
    rhythm: 'editions',
    group: 'base',
    // SOG-0262 : l'inventaire exact : le fichier que le lanceur lit seul, et que l'utilisateur prend à la main quand le serveur coupe sa connexion (SOG-0234)
    unavailable: {
      since: '2025-11',
      note: [
        'le site de l\'AIP militaire britannique est cassé depuis environ un an (dit l\'utilisateur) : rien à faire tant que l\'éditeur ne publie pas. Ce qui manque : les zones de l\'AIP militaire (vol à basse altitude, zones tactiques, entraînement naval) ; les zones d\'exercice et d\'entraînement de l\'AIP civil sont déjà couvertes par le jeu NATS',
        'the UK military AIP site has been broken for about a year (user\'s word): nothing to do until the publisher publishes again. What is missing: the zones of the military AIP (low flying, tactical areas, naval training); the exercise and training areas of the civil AIP are already covered by the NATS set',
        'die Seite der britischen Militär-AIP ist seit etwa einem Jahr gestört (Aussage des Nutzers): nichts zu tun, bis der Herausgeber wieder veröffentlicht. Es fehlen: die Gebiete der Militär-AIP (Tiefflug, taktische Gebiete, Marineausbildung); die Übungs- und Ausbildungsgebiete der zivilen AIP sind durch den NATS-Datensatz bereits abgedeckt',
        'el sitio de la AIP militar británica está roto desde hace casi un año (dicho por el usuario): nada que hacer hasta que el editor vuelva a publicar. Falta: las zonas de la AIP militar (vuelo a baja altura, zonas tácticas, entrenamiento naval); las zonas de ejercicio y entrenamiento de la AIP civil ya están cubiertas por el conjunto NATS'
      ]
    },
    steps: {
      why: [
        'le serveur de l\'AIP militaire britannique coupe la connexion du lanceur (SSLEOF) et ne publie plus depuis environ un an (dit l\'utilisateur)',
        'the UK military AIP server cuts the launcher\'s connection (SSLEOF) and has not published for about a year (user\'s word)',
        'der Server der britischen Militär-AIP trennt die Verbindung des Launchers (SSLEOF) und veröffentlicht seit etwa einem Jahr nichts (Aussage des Nutzers)',
        'el servidor de la AIP militar británica corta la conexión del lanzador (SSLEOF) y no publica desde hace casi un año (dicho por el usuario)'
      ],
      page: {
        url: 'https://www.aidu.mod.uk/aip/aipVolumes.html',
        home: 'https://www.aidu.mod.uk/'
      },
      files: [{
        name: 'ENR-5-2.pdf',
        what: ['L’ENR 5.2 de l’AIP militaire britannique (zones d’exercice et d’entraînement)',
          'ENR 5.2 of the UK military AIP (exercise and training areas)',
          'ENR 5.2 der britischen Militär-AIP (Übungs- und Ausbildungsgebiete)',
          'ENR 5.2 de la AIP militar británica (zonas de ejercicio y entrenamiento)'
        ],
        where: ['UK Mil AIP (AIDU) › AIP › Volumes › ENR › ENR 5.2',
          'UK Mil AIP (AIDU) › AIP › Volumes › ENR › ENR 5.2',
          'UK Mil AIP (AIDU) › AIP › Volumes › ENR › ENR 5.2',
          'UK Mil AIP (AIDU) › AIP › Volumes › ENR › ENR 5.2'
        ],
        verified: false,
        url: 'https://www.aidu.mod.uk/aip/pdf/enr/ENR-5-2.pdf',
        gives: [
          'ENR 5.2 · zones de ravitaillement en vol et zones militaires du Royaume-Uni (le lanceur le lit seul ; si le serveur coupe sa connexion, ce fichier se prend à la main)',
          'ENR 5.2 · air refuelling and military areas of the United Kingdom (the launcher reads it by itself; if the server cuts its connection, this file is taken by hand)',
          'ENR 5.2 · Luftbetankungs- und Militärgebiete des Vereinigten Königreichs (der Launcher liest sie selbst; trennt der Server die Verbindung, wird die Datei von Hand genommen)',
          'ENR 5.2 · zonas de reabastecimiento en vuelo y zonas militares del Reino Unido (el lanzador lo lee solo; si el servidor corta su conexión, este archivo se toma a mano)'
        ]
      }]
    },
    zones: ['gb'],
    fetch: {
      how: 'launcher',
      provider: 'ukmil'
    },
    build: {
      runtime: 'python',
      id: 'ukmil_aip'
    },
    publish: true,
    no: 5,
    status: 'used',
    n: ['UK Mil AIP ENR 5.2', 'UK Mil AIP ENR 5.2', 'UK Mil AIP ENR 5.2', 'UK Mil AIP ENR 5.2'],
    url: 'https://www.aidu.mod.uk/aip/pdf/enr/ENR-5-2.pdf',
    gives: ['Les zones de vol à basse altitude et les axes de ravitaillement du Royaume-Uni (zone gb).',
      'The low-flying areas and refuelling tracks of the United Kingdom (zone gb).',
      'Die Tiefflugzonen und Betankungsstrecken des Vereinigten Königreichs (Zone gb).',
      'Las zonas de vuelo a baja altitud y los ejes de reabastecimiento del Reino Unido (zona gb).'
    ],
    pub: 'UK Military AIP (Ministry of Defence)',
    credit: ['Contains public sector information licensed under the Open Government Licence v3.0',
      'Contains public sector information licensed under the Open Government Licence v3.0',
      'Contains public sector information licensed under the Open Government Licence v3.0',
      'Contains public sector information licensed under the Open Government Licence v3.0'
    ],
    localOnly: false,
    lic: ['Open Government Licence v3.0', 'Open Government Licence v3.0', 'Open Government Licence v3.0',
      'Open Government Licence v3.0'
    ]
  }, {
    id: 'navcan',
    account: 'none',
    rhythm: 'editions',
    group: 'base',
    // SOG-0262 : le DAH que le lanceur lit seul, et les fichiers de l'AIP Canada que l'utilisateur dépose et que la suite ne lit pas encore (Q-0023)
    steps: {
      page: {
        url: 'https://www.navcanada.ca/en/aeronautical-information/operational-guides.aspx',
        home: 'https://www.navcanada.ca/'
      },
      files: [{
        name: 'dah<AAAAMMJJ>.pdf',
        what: ['Le Designated Airspace Handbook (DAH) en vigueur',
          'The Designated Airspace Handbook (DAH) in force',
          'Das gültige Designated Airspace Handbook (DAH)',
          'El Designated Airspace Handbook (DAH) en vigor'
        ],
        where: [
          'NAV CANADA › Aeronautical Information › Operational Guides › Canadian Airport Charts and Designated Airspace Handbook › Designated Airspace Handbook › « Download current issue »',
          'NAV CANADA › Aeronautical Information › Operational Guides › Canadian Airport Charts and Designated Airspace Handbook › Designated Airspace Handbook › "Download current issue"',
          'NAV CANADA › Aeronautical Information › Operational Guides › Canadian Airport Charts and Designated Airspace Handbook › Designated Airspace Handbook › „Download current issue“',
          'NAV CANADA › Aeronautical Information › Operational Guides › Canadian Airport Charts and Designated Airspace Handbook › Designated Airspace Handbook › « Download current issue »'
        ],
        verified: true,
        gives: ['DAH · le Designated Airspace Handbook du Canada (le lanceur le lit seul : espaces désignés)',
          'DAH · the Designated Airspace Handbook of Canada (the launcher reads it by itself: designated airspace)',
          'DAH · das Designated Airspace Handbook Kanadas (der Launcher liest es selbst: ausgewiesene Lufträume)',
          'DAH · el Designated Airspace Handbook de Canadá (el lanzador lo lee solo: espacios designados)'
        ]
      }, {
        name: 'enreng<JJ>-<mois>-<AAAA>.pdf',
        link: 'https://www.navcanada.ca/en/aeronautical-information/aip-canada.aspx',
        what: ['L’AIP Canada, partie 2 (En route), en anglais',
          'AIP Canada, Part 2 (Enroute), in English',
          'AIP Canada, Teil 2 (Enroute), auf Englisch',
          'AIP Canadá, parte 2 (En ruta), en inglés'
        ],
        where: ['NAV CANADA › Aeronautical Information › AIP Canada › Part 2 Enroute',
          'NAV CANADA › Aeronautical Information › AIP Canada › Part 2 Enroute',
          'NAV CANADA › Aeronautical Information › AIP Canada › Part 2 Enroute',
          'NAV CANADA › Aeronautical Information › AIP Canada › Part 2 Enroute'
        ],
        verified: true,
        gives: [
          'AIP Canada, partie 2 (ENR) : routes (ENR 3.1, 3.2) et points (ENR 4.4) ; déposé à la main ; la suite SOG ne le lit pas.',
          'AIP Canada, part 2 (ENR): routes (ENR 3.1, 3.2) and points (ENR 4.4); taken by hand; the SOG suite does not read it.',
          'AIP Kanada, Teil 2 (ENR): Strecken (ENR 3.1, 3.2) und Punkte (ENR 4.4); von Hand abgelegt; die SOG-Suite liest es nicht.',
          'AIP Canadá, parte 2 (ENR): rutas (ENR 3.1, 3.2) y puntos (ENR 4.4); depositado a mano; la suite SOG no lo lee.'
        ]
      }, {
        name: 'adeng<JJ>-<mois>-<AAAA>.pdf',
        link: 'https://www.navcanada.ca/en/aeronautical-information/aip-canada.aspx',
        what: ['L’AIP Canada, partie 3 (Aérodromes), en anglais',
          'AIP Canada, Part 3 (Aerodrome), in English',
          'AIP Canada, Teil 3 (Aerodrome), auf Englisch',
          'AIP Canadá, parte 3 (Aeródromos), en inglés'
        ],
        where: ['NAV CANADA › Aeronautical Information › AIP Canada › Part 3 Aerodrome',
          'NAV CANADA › Aeronautical Information › AIP Canada › Part 3 Aerodrome',
          'NAV CANADA › Aeronautical Information › AIP Canada › Part 3 Aerodrome',
          'NAV CANADA › Aeronautical Information › AIP Canada › Part 3 Aerodrome'
        ],
        verified: true,
        gives: ['AIP Canada, partie 3 (AD) : aérodromes ; déposé à la main, pas encore lu',
          'AIP Canada, part 3 (AD): aerodromes; taken by hand, not read yet',
          'AIP Kanada, Teil 3 (AD): Flugplätze; von Hand abgelegt, noch nicht gelesen',
          'AIP Canadá, parte 3 (AD): aeródromos; depositado a mano, aún no leído'
        ]
      }]
    },
    zones: ['ca'],
    fetch: {
      how: 'launcher',
      provider: 'navcan'
    },
    build: {
      runtime: 'python',
      id: 'navcan_dah'
    },
    publish: true,
    no: 6,
    status: 'used',
    n: ['NAV CANADA DAH', 'NAV CANADA DAH', 'NAV CANADA DAH', 'NAV CANADA DAH'],
    url: 'https://www.navcanada.ca/en/aeronautical-information/operational-guides.aspx',
    gives: ['Les espaces du Canada (zone ca), d’après le guide DAH daté.',
      'The airspaces of Canada (zone ca), from the dated DAH guide.',
      'Die Lufträume Kanadas (Zone ca), aus dem datierten DAH-Leitfaden.',
      'Los espacios de Canadá (zona ca), según la guía DAH fechada.'
    ],
    pub: 'NAV CANADA',
    credit: ['Source : NAV CANADA, Designated Airspace Handbook', 'Source: NAV CANADA, Designated Airspace Handbook',
      'Quelle: NAV CANADA, Designated Airspace Handbook', 'Fuente: NAV CANADA, Designated Airspace Handbook'
    ],
    localOnly: false,
    lic: ['NAV CANADA, usage de la suite', 'NAV CANADA, the suite’s use', 'NAV CANADA, Nutzung der Suite',
      'NAV CANADA, uso de la suite'
    ]
  }, {
    id: 'openaip',
    account: 'none',
    rhythm: 'none',
    group: 'base',
    zones: '*',
    fetch: {
      how: 'launcher',
      provider: 'openaip'
    },
    build: {
      runtime: 'worker',
      id: 'openaip'
    },
    publish: true,
    no: 7,
    status: 'used',
    n: ['openAIP (exports par pays)', 'openAIP (exports per country)', 'openAIP (Exporte pro Land)',
      'openAIP (exportaciones por país)'
    ],
    url: 'https://www.openaip.net/data/exports',
    gives: ['Espaces, terrains, balises et points de report des zones sans source officielle ouverte.',
      'Airspaces, aerodromes, navaids and reporting points of the zones without an open official source.',
      'Lufträume, Flugplätze, Funkfeuer und Meldepunkte der Zonen ohne offene amtliche Quelle.',
      'Espacios, aeródromos, radioayudas y puntos de notificación de las zonas sin fuente oficial abierta.'
    ],
    pub: 'openAIP',
    credit: ['© contributeurs openAIP, CC BY-NC 4.0 (non commercial)', '© openAIP contributors, CC BY-NC 4.0 (non-commercial)',
      '© openAIP-Mitwirkende, CC BY-NC 4.0 (nicht kommerziell)', '© colaboradores de openAIP, CC BY-NC 4.0 (no comercial)'
    ],
    localOnly: false,
    lic: ['CC BY-NC 4.0 (non commercial)', 'CC BY-NC 4.0 (non-commercial)', 'CC BY-NC 4.0 (nicht kommerziell)',
      'CC BY-NC 4.0 (no comercial)'
    ]
  }, {
    id: 'enaire',
    account: 'none',
    rhythm: 'airac',
    group: 'base',
    zones: ['es'],
    fetch: {
      how: 'launcher',
      provider: 'enaire'
    },
    build: {
      runtime: 'worker',
      id: 'aixm5'
    },
    publish: true,
    no: 8,
    status: 'used',
    n: ['ENAIRE (Espagne, AIXM 5.1)', 'ENAIRE (Spain, AIXM 5.1)', 'ENAIRE (Spanien, AIXM 5.1)', 'ENAIRE (España, AIXM 5.1)'],
    url: 'https://aip.enaire.es/AIP/',
    gives: ['La base de l’Espagne (zone es) ; pas de procédures dans les jeux publiés.',
      'The base of Spain (zone es); no procedures in the published sets.',
      'Die Basis Spaniens (Zone es); keine Verfahren in den veröffentlichten Datensätzen.',
      'La base de España (zona es); sin procedimientos en los conjuntos publicados.'
    ],
    pub: 'ENAIRE (Espagne)',
    credit: ['Source : ENAIRE', 'Source: ENAIRE', 'Quelle: ENAIRE', 'Fuente: ENAIRE'],
    localOnly: false,
    lic: ['Conditions d’ENAIRE : usage personnel', 'ENAIRE’s terms: personal use', 'Bedingungen von ENAIRE: persönliche Nutzung',
      'Condiciones de ENAIRE: uso personal'
    ]
  }, {
    id: 'dfs',
    account: 'none',
    rhythm: 'airac',
    group: 'base',
    zones: ['de'],
    fetch: {
      how: 'launcher',
      provider: 'dfs'
    },
    build: {
      runtime: 'worker',
      id: 'aixm5'
    },
    publish: true,
    no: 19,
    status: 'used',
    n: ['DFS (Allemagne, routes, points, balises, espaces, terrains et pistes, AIXM 5.1)',
      'DFS (Germany, routes, points, navaids, airspaces, aerodromes and runways, AIXM 5.1)',
      'DFS (Deutschland, Strecken, Punkte, Funkfeuer, Lufträume, Flugplätze und Pisten, AIXM 5.1)',
      'DFS (Alemania, rutas, puntos, ayudas, espacios, aeródromos y pistas, AIXM 5.1)'
    ],
    url: 'https://aip.dfs.de/datasets/',
    gives: [
      'Les routes ATS (airways) de l’Allemagne (zone de), avec leurs niveaux et leur sens, les points de report ICAO, les balises (VOR, NDB, DME) et les espaces aériens (CTR, TMA, R, D, RMZ, TMZ, ATZ), les terrains à indicatif OACI (aérodromes, hélistations) avec leur plus longue piste en dur.',
      'The ATS routes (airways) of Germany (zone de), with their levels and direction, the ICAO reporting points, the navaids (VOR, NDB, DME) and the airspaces (CTR, TMA, R, D, RMZ, TMZ, ATZ), the aerodromes and heliports with an ICAO indicator and their longest hard runway.',
      'Die ATS-Strecken (Airways) Deutschlands (Zone de) mit Flugflächen und Richtung, die ICAO-Meldepunkte, die Funkfeuer (VOR, NDB, DME) und die Lufträume (CTR, TMA, R, D, RMZ, TMZ, ATZ), die Flugplätze und Hubschrauberlandeplätze mit ICAO-Kennung und ihre längste befestigte Piste.',
      'Las rutas ATS (aerovías) de Alemania (zona de), con sus niveles y sentido, los puntos de notificación OACI, las ayudas (VOR, NDB, DME) y los espacios aéreos (CTR, TMA, R, D, RMZ, TMZ, ATZ), los aeródromos y helipuertos con indicativo OACI y su pista dura más larga.'
    ],
    pub: 'DFS Deutsche Flugsicherung',
    credit: ['Source : DFS, CC BY 4.0', 'Source: DFS, CC BY 4.0', 'Quelle: DFS, CC BY 4.0', 'Fuente: DFS, CC BY 4.0'],
    date: '2026-10-28',
    localOnly: false,
    lic: ['CC BY 4.0, crédit DFS', 'CC BY 4.0, credit DFS', 'CC BY 4.0, Quellenangabe DFS', 'CC BY 4.0, crédito DFS']
  }, {
    id: 'enr51',
    account: 'none',
    rhythm: 'airac',
    group: 'base',
    zones: ['fr'],
    fetch: {
      how: 'launcher',
      provider: 'enr51'
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: 23,
    status: 'used',
    n: ['SIA (France, AIP : ENR 5.1, ENR 1.7, routes et points)', 'SIA (France, AIP: ENR 5.1, ENR 1.7, routes and points)',
      'SIA (Frankreich, AIP: ENR 5.1, ENR 1.7, Strecken und Punkte)', 'SIA (Francia, AIP: ENR 5.1, ENR 1.7, rutas y puntos)'
    ],
    url: 'https://www.sia.aviation-civile.gouv.fr/',
    gives: [
      'La page ENR 5.1 de l’eAIP du SIA, lue une fois par cycle : pour chaque zone P / R / D de France, la nature du danger, l’organisme et les conditions de pénétration, tels que l’AIP les écrit (jamais traduits) ; et les routes et les points de l’eAIP (ENR 3.2 et ENR 4.4), qui complètent le fichier XML du SIA : ceux que seul l’eAIP donne sont marqués « en cours – à vérifier ».',
      'The ENR 5.1 page of the SIA eAIP, read once per cycle: for each P / R / D area of France, the nature of the danger, the authority and the penetration conditions, as the AIP words them (never translated); and the routes and points of the eAIP (ENR 3.2 and ENR 4.4), which complete the SIA XML file: those that only the eAIP gives are marked “in progress – to check”.',
      'Die ENR-5.1-Seite des eAIP des SIA, einmal pro Zyklus gelesen: für jedes P-/R-/D-Gebiet Frankreichs die Art der Gefahr, die Stelle und die Einflugbedingungen, wie das AIP sie schreibt (nie übersetzt); und die Strecken und Punkte des eAIP (ENR 3.2 und ENR 4.4), die die XML-Datei des SIA ergänzen: Was nur das eAIP liefert, ist mit „in Arbeit – zu prüfen“ markiert.',
      'La página ENR 5.1 del eAIP del SIA, leída una vez por ciclo: para cada zona P / R / D de Francia, la naturaleza del peligro, el organismo y las condiciones de penetración, tal como las escribe el AIP (nunca traducidos); y las rutas y los puntos del eAIP (ENR 3.2 y ENR 4.4), que completan el archivo XML del SIA: los que solo da el eAIP se marcan «en curso – por verificar».'
    ],
    pub: 'SIA (France)',
    credit: ['Source : SIA, AIP de France, ENR 5.1', 'Source: SIA, AIP France, ENR 5.1', 'Quelle: SIA, AIP Frankreich, ENR 5.1',
      'Fuente: SIA, AIP de Francia, ENR 5.1'
    ],
    date: '2026-11-18',
    localOnly: false,
    lic: ['Source citée : SIA', 'Source cited: SIA', 'Quellenangabe: SIA', 'Fuente citada: SIA']
  }, {
    id: 'airnav',
    account: 'none',
    rhythm: 'airac',
    group: 'base',
    zones: ['ie'],
    fetch: {
      how: 'launcher',
      provider: 'airnav'
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: 18,
    status: 'used',
    n: ['AirNav Ireland (eAIP d’Irlande)', 'AirNav Ireland (Irish eAIP)', 'AirNav Ireland (eAIP Irland)',
      'AirNav Ireland (eAIP de Irlanda)'
    ],
    url: 'https://www.airnav.ie/air-traffic-management/aeronautical-information-management',
    gives: [
      'Les points désignés et les routes RNAV de l’Irlande (zone ie) ; pas de procédures : l’eAIP irlandais n’en donne que sur cartes.',
      'The designated points and RNAV routes of Ireland (zone ie); no procedures: the Irish eAIP gives them on charts only.',
      'Die benannten Punkte und RNAV-Strecken Irlands (Zone ie); keine Verfahren: der irische eAIP gibt sie nur auf Karten.',
      'Los puntos designados y las rutas RNAV de Irlanda (zona ie); sin procedimientos: el eAIP irlandés los da solo en cartas.'
    ],
    pub: 'AirNav Ireland',
    credit: ['Source : AirNav Ireland (eAIP)', 'Source: AirNav Ireland (eAIP)', 'Quelle: AirNav Ireland (eAIP)',
      'Fuente: AirNav Ireland (eAIP)'
    ],
    localOnly: false,
    lic: ['Aucune licence de réutilisation trouvée : usage personnel', 'No reuse licence found: personal use',
      'Keine Weiterverwendungslizenz gefunden: persönliche Nutzung',
      'Sin licencia de reutilización: uso personal'
    ]
  }, {
    id: 'avians',
    account: 'none',
    rhythm: 'airac',
    group: 'base',
    zones: ['is'],
    // SOG-0368 : le lanceur lit le site d'Avians (eAIP d'Islande) : l'édition en vigueur est LUE sur la page des éditions (la date AAAA_MM_JJ dans le lien), la liste des pages de routes de l'ENR 3.2 dans le sommaire, UNE requête à la fois avec une pause, arrêt au premier
    // refus de l'hôte, « n pages lues sur m » ; quand la prise échoue, les pages ENREGISTRÉES À LA MAIN (l'ENR 4.4 et les pages de routes) sont reconnues par leur contenu, sur ce poste seulement, jamais publiées : `pick` offre « Choisir le fichier… » sur la ligne de l'Islande
    fetch: {
      how: 'launcher',
      provider: 'avians',
      pick: {
        glob: '*.html',
        name: 'BI-ENR 4.4-en-GB.html'
      }
    },
    steps: {
      why: [
        'Le site d\'Avians ne répond pas, ou refuse le lanceur : les pages de l\'eAIP s\'enregistrent à la main depuis le navigateur (Enregistrer la page sous…)',
        'The Avians site does not answer, or refuses the launcher: the pages of the eAIP are saved by hand from the browser (Save page as…)',
        'Die Avians-Seite antwortet nicht oder lehnt den Starter ab: die Seiten des eAIP werden von Hand im Browser gespeichert (Seite speichern unter…)',
        'El sitio de Avians no responde o rechaza al lanzador: las páginas del eAIP se guardan a mano desde el navegador (Guardar página como…)'
      ],
      page: {
        url: 'https://eaip.avians.is/',
        home: 'https://eaip.avians.is/'
      },
      files: [{
        name: 'ENR 4.4 et les pages de routes de l\'ENR 3.2 (« BI-ENR 4.4-en-GB.html », « BI-ENR 3.2 <route>-en-GB.html », une page par route)',
        url: 'https://eaip.avians.is/',
        file: 'BI-ENR 4.4-en-GB.html',
        what: ['Les pages de l’eAIP d’Islande : l’ENR 4.4 (points) et une page par route de l’ENR 3.2',
          'The pages of the Icelandic eAIP: ENR 4.4 (points) and one page per route of ENR 3.2',
          'Die Seiten des isländischen eAIP: ENR 4.4 (Punkte) und eine Seite je Strecke der ENR 3.2',
          'Las páginas del eAIP de Islandia: ENR 4.4 (puntos) y una página por ruta de la ENR 3.2'
        ],
        where: [
          'eaip.avians.is › l\'édition en vigueur (le lien daté) › AIP › ENR 4.4 puis ENR 3.2 › chaque route (UT587 …) : Enregistrer la page sous… (le nom importe peu : la page est reconnue par son contenu)',
          'eaip.avians.is › the edition in force (the dated link) › AIP › ENR 4.4 then ENR 3.2 › each route (UT587 …): Save page as… (the name does not matter: the page is recognised by its content)',
          'eaip.avians.is › die gültige Ausgabe (der datierte Link) › AIP › ENR 4.4 dann ENR 3.2 › jede Strecke (UT587 …): Seite speichern unter… (der Name ist egal: die Seite wird am Inhalt erkannt)',
          'eaip.avians.is › la edición en vigor (el enlace con fecha) › AIP › ENR 4.4 y luego ENR 3.2 › cada ruta (UT587 …): Guardar página como… (el nombre da igual: la página se reconoce por su contenido)'
        ],
        verified: true,
        gives: [
          'Les pages enregistrées de l\'eAIP d\'Islande : points désignés (ENR 4.4) et routes (ENR 3.2) ; le lanceur lit le site quand il peut, ces pages quand le site ne suffit pas ; elles restent sur ce poste, jamais publiées.',
          'The saved pages of the Icelandic eAIP: designated points (ENR 4.4) and routes (ENR 3.2); the launcher reads the site when it can, these pages when the site is not enough; they stay on this workstation, never published.',
          'Die gespeicherten Seiten des isländischen eAIP: benannte Punkte (ENR 4.4) und Strecken (ENR 3.2); der Starter liest die Webseite, wenn er kann, diese Seiten, wenn sie nicht reicht; sie bleiben auf diesem Rechner, nie veröffentlicht.',
          'Las páginas guardadas del eAIP de Islandia: puntos designados (ENR 4.4) y rutas (ENR 3.2); el lanzador lee el sitio cuando puede, estas páginas cuando no basta; se quedan en este equipo, nunca se publican.'
        ]
      }]
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: 22,
    status: 'used',
    n: ['Avians (eAIP d’Islande)', 'Avians (Icelandic eAIP)', 'Avians (eAIP Island)', 'Avians (eAIP de Islandia)'],
    url: 'https://eaip.avians.is/',
    gives: [
      'Les points désignés et les routes de l’Islande (zone is) ; pas de procédures : l’eAIP islandais n’en donne que sur cartes.',
      'The designated points and routes of Iceland (zone is); no procedures: the Icelandic eAIP gives them on charts only.',
      'Die benannten Punkte und Strecken Islands (Zone is); keine Verfahren: der isländische eAIP gibt sie nur auf Karten.',
      'Los puntos designados y las rutas de Islandia (zona is); sin procedimientos: el eAIP islandés los da solo en cartas.'
    ],
    pub: 'Avians',
    credit: ['Source : Avians (eAIP)', 'Source: Avians (eAIP)', 'Quelle: Avians (eAIP)', 'Fuente: Avians (eAIP)'],
    localOnly: false,
    lic: ['Aucune condition de réutilisation lue : usage personnel', 'No reuse terms read: personal use',
      'Keine Weiterverwendungsbedingungen gelesen: persönliche Nutzung',
      'Sin condiciones de reutilización leídas: uso personal'
    ]
  }, {
    id: 'naviair',
    account: 'none',
    steps: {
      page: {
        url: 'https://aim.naviair.dk/en/',
        home: 'https://aim.naviair.dk/'
      },
      files: [{
        name: 'EK_ENR_3_1_en.pdf',
        what: ['Le Danemark — les routes conventionnelles (ENR 3.1)',
          'Denmark — the conventional routes (ENR 3.1)',
          'Dänemark — die konventionellen Strecken (ENR 3.1)',
          'Dinamarca — las rutas convencionales (ENR 3.1)'
        ],
        where: [
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.1 Conventional Navigation Routes',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.1 Conventional Navigation Routes',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.1 Conventional Navigation Routes',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.1 Conventional Navigation Routes'
        ],
        verified: true,
        gives: [
          'Danemark · ENR 3.1 routes conventionnelles (AIP Denmark). Le préfixe EK_ sert le Danemark ET les îles Féroé : la page a deux AIP, les noms sont les mêmes, le navigateur ajoute « (1) » au second',
          'Denmark · ENR 3.1 conventional routes (AIP Denmark). The prefix EK_ serves Denmark AND the Faroe Islands: the page has two AIPs, the names are the same, the browser adds « (1) » to the second',
          'Dänemark · ENR 3.1 konventionelle Strecken (AIP Denmark). Das Präfix EK_ gilt für Dänemark UND die Färöer: die Seite hat zwei AIP, die Namen sind gleich, der Browser hängt dem zweiten « (1) » an',
          'Dinamarca · ENR 3.1 rutas convencionales (AIP Denmark). El prefijo EK_ sirve a Dinamarca Y a las Feroe: la página tiene dos AIP, los nombres son iguales, el navegador añade « (1) » al segundo'
        ]
      }, {
        name: 'EK_ENR_3_2_en.pdf',
        what: ['Le Danemark — les routes RNAV (ENR 3.2)',
          'Denmark — the RNAV routes (ENR 3.2)',
          'Dänemark — die RNAV-Strecken (ENR 3.2)',
          'Dinamarca — las rutas RNAV (ENR 3.2)'
        ],
        where: [
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.2 Area Navigation Routes',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.2 Area Navigation Routes',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.2 Area Navigation Routes',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.2 Area Navigation Routes'
        ],
        verified: true,
        url: 'https://aim.naviair.dk/media/files/mmsbfi0p2t1/EK_ENR_3_2_en.pdf',
        gives: [
          'Danemark · ENR 3.2 routes RNAV (36 pages) — le lien direct est celui d’une édition passée : la page liste le fichier du cycle',
          'Denmark · ENR 3.2 RNAV routes (36 pages) — the direct link is that of a past edition: the page lists the file of the cycle',
          'Dänemark · ENR 3.2 RNAV-Strecken (36 Seiten) — der Direktlink ist der einer früheren Ausgabe: die Seite listet die Datei des Zyklus',
          'Dinamarca · ENR 3.2 rutas RNAV (36 páginas) — el enlace directo es el de una edición pasada: la página lista el archivo del ciclo'
        ]
      }, {
        name: 'EK_ENR_3_3_en.pdf',
        what: ['Le Danemark — les autres routes (ENR 3.3)',
          'Denmark — the other routes (ENR 3.3)',
          'Dänemark — die sonstigen Strecken (ENR 3.3)',
          'Dinamarca — las otras rutas (ENR 3.3)'
        ],
        where: [
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.3 Other Routes',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.3 Other Routes',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.3 Other Routes',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.3 Other Routes'
        ],
        verified: true,
        gives: ['Danemark · ENR 3.3 autres routes',
          'Denmark · ENR 3.3 other routes',
          'Dänemark · ENR 3.3 andere Strecken',
          'Dinamarca · ENR 3.3 otras rutas'
        ]
      }, {
        name: 'EK_ENR_3_4_en.pdf',
        what: ['Le Danemark — les circuits d’attente en route (ENR 3.4)',
          'Denmark — the en-route holdings (ENR 3.4)',
          'Dänemark — die Streckenwarteschleifen (ENR 3.4)',
          'Dinamarca — las esperas en ruta (ENR 3.4)'
        ],
        where: [
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.4 En-Route Holding',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.4 En-Route Holding',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.4 En-Route Holding',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.4 En-Route Holding'
        ],
        verified: true,
        gives: ['Danemark · ENR 3.4 attentes en route',
          'Denmark · ENR 3.4 en-route holding',
          'Dänemark · ENR 3.4 Warteverfahren auf der Strecke',
          'Dinamarca · ENR 3.4 esperas en ruta'
        ]
      }, {
        name: 'EK_ENR_4_1_en.pdf',
        what: ['Le Danemark — les aides radio en route (ENR 4.1)',
          'Denmark — the en-route radio navigation aids (ENR 4.1)',
          'Dänemark — die Funknavigationsanlagen auf der Strecke (ENR 4.1)',
          'Dinamarca — las radioayudas en ruta (ENR 4.1)'
        ],
        where: [
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 4 RADIO NAVIGATION AIDS SYSTEMS › ENR 4.1 Radio Navigation Aids - En Route',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 4 RADIO NAVIGATION AIDS SYSTEMS › ENR 4.1 Radio Navigation Aids - En Route',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 4 RADIO NAVIGATION AIDS SYSTEMS › ENR 4.1 Radio Navigation Aids - En Route',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 4 RADIO NAVIGATION AIDS SYSTEMS › ENR 4.1 Radio Navigation Aids - En Route'
        ],
        verified: true,
        gives: [
          'Danemark · ENR 4.1 aides radio — ATTENTION : un fichier de ce nom peut être celui des îles Féroé (le contenu le dit : « AIP FAEROE ISLANDS ») ; celui du Danemark est à reprendre sur la page « AIP Denmark »',
          'Denmark · ENR 4.1 radio navigation aids — CAUTION: a file of this name can be the Faroe Islands’ (the content says so: « AIP FAEROE ISLANDS »); the Danish one is to be taken again on the « AIP Denmark » page',
          'Dänemark · ENR 4.1 Funknavigationshilfen — ACHTUNG: eine Datei dieses Namens kann die der Färöer sein (der Inhalt sagt es: « AIP FAEROE ISLANDS »); die dänische ist auf der Seite « AIP Denmark » neu zu nehmen',
          'Dinamarca · ENR 4.1 radioayudas — ATENCIÓN: un archivo con este nombre puede ser el de las Feroe (el contenido lo dice: « AIP FAEROE ISLANDS »); el danés se vuelve a tomar en la página « AIP Denmark »'
        ]
      }, {
        name: 'EK_ENR_4_4_en.pdf',
        what: ['Le Danemark — les désignateurs de points significatifs (ENR 4.4)',
          'Denmark — the designators for significant points (ENR 4.4)',
          'Dänemark — die Bezeichner signifikanter Punkte (ENR 4.4)',
          'Dinamarca — los designadores de puntos significativos (ENR 4.4)'
        ],
        where: [
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 4 RADIO NAVIGATION AIDS SYSTEMS › ENR 4.4 Designators for Significant Points',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 4 RADIO NAVIGATION AIDS SYSTEMS › ENR 4.4 Designators for Significant Points',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 4 RADIO NAVIGATION AIDS SYSTEMS › ENR 4.4 Designators for Significant Points',
          'Naviair AIM (aim.naviair.dk) › 01. AIP Danmark › AIP PART 2 - EN ROUTE (ENR) › ENR 4 RADIO NAVIGATION AIDS SYSTEMS › ENR 4.4 Designators for Significant Points'
        ],
        verified: true,
        gives: ['Danemark · ENR 4.4 points désignés (10 pages)',
          'Denmark · ENR 4.4 designated points (10 pages)',
          'Dänemark · ENR 4.4 benannte Punkte (10 Seiten)',
          'Dinamarca · ENR 4.4 puntos designados (10 páginas)'
        ]
      }, {
        name: 'BG_ENR_3_1_en.pdf',
        what: ['Le Groenland — les routes conventionnelles (ENR 3.1)',
          'Greenland — the conventional routes (ENR 3.1)',
          'Grönland — die konventionellen Strecken (ENR 3.1)',
          'Groenlandia — las rutas convencionales (ENR 3.1)'
        ],
        where: [
          'Naviair AIM (aim.naviair.dk) › 04. AIP Grønland › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.1 Conventional Navigation Routes',
          'Naviair AIM (aim.naviair.dk) › 04. AIP Grønland › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.1 Conventional Navigation Routes',
          'Naviair AIM (aim.naviair.dk) › 04. AIP Grønland › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.1 Conventional Navigation Routes',
          'Naviair AIM (aim.naviair.dk) › 04. AIP Grønland › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.1 Conventional Navigation Routes'
        ],
        verified: true,
        gives: ['Groenland (AIP Greenland) · ENR 3.1 routes conventionnelles',
          'Greenland (AIP Greenland) · ENR 3.1 conventional routes',
          'Grönland (AIP Greenland) · ENR 3.1 konventionelle Strecken',
          'Groenlandia (AIP Greenland) · ENR 3.1 rutas convencionales'
        ]
      }, {
        name: 'BG_ENR_3_2_en.pdf',
        what: ['Le Groenland — les routes RNAV (ENR 3.2)',
          'Greenland — the RNAV routes (ENR 3.2)',
          'Grönland — die RNAV-Strecken (ENR 3.2)',
          'Groenlandia — las rutas RNAV (ENR 3.2)'
        ],
        where: [
          'Naviair AIM (aim.naviair.dk) › 04. AIP Grønland › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.2 Area Navigation Routes',
          'Naviair AIM (aim.naviair.dk) › 04. AIP Grønland › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.2 Area Navigation Routes',
          'Naviair AIM (aim.naviair.dk) › 04. AIP Grønland › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.2 Area Navigation Routes',
          'Naviair AIM (aim.naviair.dk) › 04. AIP Grønland › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.2 Area Navigation Routes'
        ],
        verified: true,
        gives: ['Groenland · ENR 3.2 routes RNAV',
          'Greenland · ENR 3.2 RNAV routes',
          'Grönland · ENR 3.2 RNAV-Strecken',
          'Groenlandia · ENR 3.2 rutas RNAV'
        ]
      }, {
        name: 'BG_ENR_4_1_en.pdf',
        what: ['Le Groenland — les aides radio en route (ENR 4.1)',
          'Greenland — the en-route radio navigation aids (ENR 4.1)',
          'Grönland — die Funknavigationsanlagen auf der Strecke (ENR 4.1)',
          'Groenlandia — las radioayudas en ruta (ENR 4.1)'
        ],
        where: [
          'Naviair AIM (aim.naviair.dk) › 04. AIP Grønland › AIP PART 2 - EN ROUTE (ENR) › ENR 4 RADIO NAVIGATION AIDS SYSTEMS › ENR 4.1 Radio Navigation Aids - En Route',
          'Naviair AIM (aim.naviair.dk) › 04. AIP Grønland › AIP PART 2 - EN ROUTE (ENR) › ENR 4 RADIO NAVIGATION AIDS SYSTEMS › ENR 4.1 Radio Navigation Aids - En Route',
          'Naviair AIM (aim.naviair.dk) › 04. AIP Grønland › AIP PART 2 - EN ROUTE (ENR) › ENR 4 RADIO NAVIGATION AIDS SYSTEMS › ENR 4.1 Radio Navigation Aids - En Route',
          'Naviair AIM (aim.naviair.dk) › 04. AIP Grønland › AIP PART 2 - EN ROUTE (ENR) › ENR 4 RADIO NAVIGATION AIDS SYSTEMS › ENR 4.1 Radio Navigation Aids - En Route'
        ],
        verified: true,
        gives: ['Groenland · ENR 4.1 aides radio',
          'Greenland · ENR 4.1 radio navigation aids',
          'Grönland · ENR 4.1 Funknavigationshilfen',
          'Groenlandia · ENR 4.1 radioayudas'
        ]
      }, {
        name: 'BG_ENR_4_4_en.pdf',
        what: ['Le Groenland — les désignateurs de points significatifs (ENR 4.4)',
          'Greenland — the designators for significant points (ENR 4.4)',
          'Grönland — die Bezeichner signifikanter Punkte (ENR 4.4)',
          'Groenlandia — los designadores de puntos significativos (ENR 4.4)'
        ],
        where: [
          'Naviair AIM (aim.naviair.dk) › 04. AIP Grønland › AIP PART 2 - EN ROUTE (ENR) › ENR 4 RADIO NAVIGATION AIDS SYSTEMS › ENR 4.4 Designators for Significant Points',
          'Naviair AIM (aim.naviair.dk) › 04. AIP Grønland › AIP PART 2 - EN ROUTE (ENR) › ENR 4 RADIO NAVIGATION AIDS SYSTEMS › ENR 4.4 Designators for Significant Points',
          'Naviair AIM (aim.naviair.dk) › 04. AIP Grønland › AIP PART 2 - EN ROUTE (ENR) › ENR 4 RADIO NAVIGATION AIDS SYSTEMS › ENR 4.4 Designators for Significant Points',
          'Naviair AIM (aim.naviair.dk) › 04. AIP Grønland › AIP PART 2 - EN ROUTE (ENR) › ENR 4 RADIO NAVIGATION AIDS SYSTEMS › ENR 4.4 Designators for Significant Points'
        ],
        verified: true,
        gives: ['Groenland · ENR 4.4 points désignés',
          'Greenland · ENR 4.4 designated points',
          'Grönland · ENR 4.4 benannte Punkte',
          'Groenlandia · ENR 4.4 puntos designados'
        ]
      }, {
        name: 'EK_ENR_3_1_en.pdf',
        what: ['Les îles Féroé — les routes conventionnelles (ENR 3.1)',
          'The Faroe Islands — the conventional routes (ENR 3.1)',
          'Die Färöer — die konventionellen Strecken (ENR 3.1)',
          'Las islas Feroe — las rutas convencionales (ENR 3.1)'
        ],
        where: [
          'Naviair AIM (aim.naviair.dk) › 03. AIP Færøerne › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.1 Conventional Navigation Routes',
          'Naviair AIM (aim.naviair.dk) › 03. AIP Færøerne › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.1 Conventional Navigation Routes',
          'Naviair AIM (aim.naviair.dk) › 03. AIP Færøerne › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.1 Conventional Navigation Routes',
          'Naviair AIM (aim.naviair.dk) › 03. AIP Færøerne › AIP PART 2 - EN ROUTE (ENR) › ENR 3 ATS ROUTES › ENR 3.1 Conventional Navigation Routes'
        ],
        verified: true,
        gives: [
          'Îles Féroé (AIP Faroe Islands) · ENR 3.1, 4.1 et 4.4 : mêmes noms EK_ENR_3_1_en.pdf, EK_ENR_4_1_en.pdf, EK_ENR_4_4_en.pdf, pages « NIL » pour les routes et les points ; 4.1 : les stations',
          'Faroe Islands (AIP Faroe Islands) · ENR 3.1, 4.1 and 4.4: the same names EK_ENR_3_1_en.pdf, EK_ENR_4_1_en.pdf, EK_ENR_4_4_en.pdf, « NIL » pages for routes and points; 4.1: the stations',
          'Färöer (AIP Faroe Islands) · ENR 3.1, 4.1 und 4.4: dieselben Namen EK_ENR_3_1_en.pdf, EK_ENR_4_1_en.pdf, EK_ENR_4_4_en.pdf, « NIL »-Seiten für Strecken und Punkte; 4.1: die Stationen',
          'Islas Feroe (AIP Faroe Islands) · ENR 3.1, 4.1 y 4.4: los mismos nombres EK_ENR_3_1_en.pdf, EK_ENR_4_1_en.pdf, EK_ENR_4_4_en.pdf, páginas « NIL » para rutas y puntos; 4.1: las estaciones'
        ]
      }]
    },
    rhythm: 'airac',
    group: 'base',
    zones: ['dk'],
    fetch: {
      how: 'pick',
      glob: '*.pdf',
      name: 'AIP Denmark ENR 3.2',
      pick: {
        glob: '*.pdf',
        name: 'AIP Denmark ENR 3.2'
      }
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['Naviair (AIP Danemark)', 'Naviair (Denmark AIP)', 'Naviair (AIP Dänemark)', 'Naviair (AIP de Dinamarca)'],
    url: 'https://aim.naviair.dk/en',
    gives: ['Points et tronçons RNAV de l’ENR 3.2, avec leur sens ; limites partielles, disponibilité non lue.',
      'ENR 3.2 RNAV points and segments, with their direction; partial limits, availability unread.',
      'RNAV-Punkte und -Segmente aus ENR 3.2 mit Richtung; Grenzen teilweise, Verfügbarkeit ungelesen.',
      'Puntos y tramos RNAV de ENR 3.2, con su sentido; límites parciales, disponibilidad sin leer.'
    ],
    pub: 'Naviair',
    credit: ['Source : Naviair AIP Denmark', 'Source: Naviair AIP Denmark',
      'Quelle: Naviair AIP Denmark', 'Fuente: Naviair AIP Denmark'
    ],
    localOnly: false,
    lic: ['Sur accord écrit de la CAA danoise (GEN 0.1 § 6) ; lu ici sous la coche d\'usage personnel.',
      'On written permission of the Danish CAA (GEN 0.1 § 6); read here under the personal-use box.',
      'Nur mit schriftlicher Genehmigung der dänischen CAA (GEN 0.1 § 6); hier unter dem Kästchen für persönliche Nutzung gelesen.',
      'Con permiso escrito de la CAA danesa (GEN 0.1 § 6); leído aquí bajo la casilla de uso personal.'
    ]
  }, {
    id: 'aimbe',
    account: 'eurocontrol',
    rhythm: 'airac',
    group: 'base',
    zones: [], // the country sheet of Belgium takes this source from the LIST of the cycle (regime `hand`, the sentences of the deposit): named by a zone here, the sheet would draw it BEFORE the list is read, as « Prise seule par le lanceur » (L179)
    fetch: {
      how: 'none'
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['AIM Belgique (AIP Belgique et Luxembourg)', 'AIM Belgium (Belgium and Luxembourg AIP)',
      'AIM Belgien (AIP Belgien und Luxemburg)', 'AIM Bélgica (AIP Bélgica y Luxemburgo)'
    ],
    url: 'https://www.ead.eurocontrol.int/cms-eadbasic/opencms/en/login/ead-basic/',
    gives: ['Points et tronçons RNAV de l’ENR 3.2 ; sens et disponibilité non lus.',
      'ENR 3.2 RNAV points and segments; direction and availability unread.',
      'RNAV-Punkte und -Segmente aus ENR 3.2; Richtung und Verfügbarkeit ungelesen.',
      'Puntos y tramos RNAV de ENR 3.2; sentido y disponibilidad sin leer.'
    ],
    pub: 'AIM Belgium',
    credit: ['Source : AIM Belgium AIP', 'Source: AIM Belgium AIP', 'Quelle: AIM Belgium AIP', 'Fuente: AIM Belgium AIP'],
    localOnly: false,
    lic: ['Usage personnel ; conditions d’AIM Belgium applicables.', 'Personal use; AIM Belgium terms apply.',
      'Persönliche Nutzung; Bedingungen von AIM Belgium gelten.', 'Uso personal; condiciones de AIM Belgium.'
    ]
  }, {
    id: 'lvnl',
    account: 'none',
    rhythm: 'airac',
    group: 'base',
    zones: [], // like the card of aimbe: the country sheet takes this source from the LIST of the cycle (regime `hand`), never from the catalogue (L179)
    fetch: {
      how: 'none'
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['LVNL (AIP Pays-Bas)', 'LVNL (Netherlands AIP)', 'LVNL (AIP Niederlande)', 'LVNL (AIP Países Bajos)'],
    url: 'https://www.lvnl.nl/diensten/aip/downloads',
    gives: ['Points et tronçons RNAV de l’ENR 3.2, avec leur sens ; disponibilité non lue. Déposez le paquet complet de l’eAIP.',
      'ENR 3.2 RNAV points and segments, with their direction; availability unread. Drop the complete eAIP package.',
      'RNAV-Punkte und -Segmente aus ENR 3.2 mit Richtung; Verfügbarkeit ungelesen. Das vollständige eAIP-Paket ablegen.',
      'Puntos y tramos RNAV de ENR 3.2, con su sentido; disponibilidad sin leer. Deposite el paquete completo del eAIP.'
    ],
    pub: 'LVNL',
    credit: ['Source : LVNL eAIP', 'Source: LVNL eAIP', 'Quelle: LVNL eAIP', 'Fuente: LVNL eAIP'],
    localOnly: false,
    lic: ['Usage personnel ; conditions de LVNL applicables.', 'Personal use; LVNL terms apply.',
      'Persönliche Nutzung; Bedingungen von LVNL gelten.', 'Uso personal; condiciones de LVNL.'
    ]
  }, {
    id: 'eans',
    account: 'none',
    rhythm: 'airac',
    group: 'base',
    zones: [
      'ee'
    ], // like the card of aimbe: the country sheet takes this source from the LIST of the cycle (regime `hand`), never from the catalogue (L179)
    fetch: {
      how: 'launcher',
      provider: 'eans'
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['EANS (AIP Estonie)', 'EANS (Estonia AIP)', 'EANS (AIP Estland)', 'EANS (AIP Estonia)'],
    url: 'https://eaip.eans.ee/',
    gives: [
      'Points et tronçons RNAV de l’ENR 3.3, avec leur sens ; disponibilité non lue. Prise sur l’eAIP public ; paquet complet en repli.',
      'ENR 3.3 RNAV points and segments, with their direction; availability unread. Read from the public eAIP; complete package as fallback.',
      'RNAV-Punkte und -Segmente aus ENR 3.3 mit Richtung; Verfügbarkeit ungelesen. Öffentliches eAIP; vollständiges Paket als Ersatz.',
      'Puntos y tramos RNAV de ENR 3.3, con su sentido; disponibilidad sin leer. eAIP público; paquete completo como alternativa.'
    ],
    pub: 'EANS',
    credit: ['Source : EANS eAIP', 'Source: EANS eAIP', 'Quelle: EANS eAIP', 'Fuente: EANS eAIP'],
    localOnly: false,
    lic: ['Usage personnel ; conditions d’EANS applicables.', 'Personal use; EANS terms apply.',
      'Persönliche Nutzung; Bedingungen von EANS gelten.', 'Uso personal; condiciones de EANS.'
    ]
  }, {
    id: 'sloveniacontrol',
    account: 'none',
    rhythm: 'editions',
    group: 'base',
    zones: [], // like the card of aimbe: the country sheet takes this source from the LIST of the cycle (regime `hand`), never from the catalogue (L179)
    fetch: {
      how: 'none'
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['Slovenia Control (AIP Slovénie)', 'Slovenia Control (Slovenia AIP)', 'Slovenia Control (AIP Slowenien)',
      'Slovenia Control (AIP Eslovenia)'
    ],
    url: 'https://aim.sloveniacontrol.si/aim/products/eAIP-CD-Content/',
    gives: [
      'Points désignés (ENR 4.4) et tronçons RNAV de l’ENR 3.2, lus dans le paquet complet de l’eAIP ; les sens non lus sont dits, le dépôt est refusé tant qu’ils le sont. Déposez le paquet complet de l’eAIP.',
      'Designated points (ENR 4.4) and RNAV segments of ENR 3.2, read in the complete eAIP package; unread directions are said, and the deposit is refused while any is. Drop the complete eAIP package.',
      'Benannte Punkte (ENR 4.4) und RNAV-Segmente aus ENR 3.2, aus dem vollständigen eAIP-Paket gelesen; ungelesene Richtungen werden genannt, die Ablage wird abgelehnt, solange es welche gibt. Das vollständige eAIP-Paket ablegen.',
      'Puntos designados (ENR 4.4) y tramos RNAV de ENR 3.2, leídos en el paquete completo del eAIP; los sentidos sin leer se dicen y el depósito se rechaza mientras los haya. Deposite el paquete completo del eAIP.'
    ],
    pub: 'Slovenia Control',
    credit: ['Source : Slovenia Control eAIP', 'Source: Slovenia Control eAIP', 'Quelle: Slovenia Control eAIP',
      'Fuente: Slovenia Control eAIP'
    ],
    localOnly: false,
    lic: ['Usage personnel ; conditions de Slovenia Control applicables.', 'Personal use; Slovenia Control terms apply.',
      'Persönliche Nutzung; Bedingungen von Slovenia Control gelten.', 'Uso personal; condiciones de Slovenia Control.'
    ]
  }, {
    id: 'albcontrol',
    account: 'none',
    rhythm: 'airac',
    group: 'base',
    zones: [], // like the card of aimbe: the country sheet takes this source from the LIST of the cycle (regime `hand`), never from the catalogue (L179)
    fetch: {
      how: 'none'
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['ALBCONTROL (AIP Albanie)', 'ALBCONTROL (Albania AIP)', 'ALBCONTROL (AIP Albanien)',
      'ALBCONTROL (AIP Albania)'
    ],
    url: 'https://www.albcontrol.al/aip/',
    gives: [
      'Points désignés (ENR 4.4) et tronçons RNAV de l’ENR 3.2, lus dans le paquet complet de l’eAIP ; ce qui n’est pas lu est dit. Déposez le paquet complet de l’eAIP.',
      'Designated points (ENR 4.4) and RNAV segments of ENR 3.2, read in the complete eAIP package; what is not read is said. Drop the complete eAIP package.',
      'Benannte Punkte (ENR 4.4) und RNAV-Segmente aus ENR 3.2, aus dem vollständigen eAIP-Paket gelesen; was nicht gelesen wird, wird genannt. Das vollständige eAIP-Paket ablegen.',
      'Puntos designados (ENR 4.4) y tramos RNAV de ENR 3.2, leídos en el paquete completo del eAIP; lo que no se lee se dice. Deposite el paquete completo del eAIP.'
    ],
    pub: 'ALBCONTROL',
    credit: ['Source : ALBCONTROL eAIP', 'Source: ALBCONTROL eAIP', 'Quelle: ALBCONTROL eAIP',
      'Fuente: ALBCONTROL eAIP'
    ],
    localOnly: false,
    lic: ['Usage personnel ; conditions d’ALBCONTROL applicables.', 'Personal use; ALBCONTROL terms apply.',
      'Persönliche Nutzung; Bedingungen von ALBCONTROL gelten.', 'Uso personal; condiciones de ALBCONTROL.'
    ]
  }, {
    id: 'kazaeronavigatsia',
    account: 'unknown',
    rhythm: 'airac',
    group: 'base',
    zones: [], // like the card of aimbe: the country sheet takes this source from the LIST of the cycle (regime `hand`), never from the catalogue (L179)
    fetch: {
      how: 'none'
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['Kazaeronavigatsia (AIP Kazakhstan)', 'Kazaeronavigatsia (Kazakhstan AIP)', 'Kazaeronavigatsia (AIP Kasachstan)',
      'Kazaeronavigatsia (AIP Kazajistán)'
    ],
    url: 'https://www.ans.kz/en/ais/eaip',
    gives: [
      'Points désignés (ENR 4.4) et tronçons de voies (ENR 3), lus dans le paquet complet de l’eAIP ; ce qui n’est pas lu est dit. Déposez le paquet complet de l’eAIP.',
      'Designated points (ENR 4.4) and airway segments (ENR 3), read in the complete eAIP package; what is not read is said. Drop the complete eAIP package.',
      'Benannte Punkte (ENR 4.4) und Streckenabschnitte (ENR 3), aus dem vollständigen eAIP-Paket gelesen; was nicht gelesen wird, wird genannt. Das vollständige eAIP-Paket ablegen.',
      'Puntos designados (ENR 4.4) y tramos de aerovías (ENR 3), leídos en el paquete completo del eAIP; lo que no se lee se dice. Deposite el paquete completo del eAIP.'
    ],
    pub: 'Kazaeronavigatsia',
    credit: ['Source : Kazaeronavigatsia eAIP', 'Source: Kazaeronavigatsia eAIP', 'Quelle: Kazaeronavigatsia eAIP',
      'Fuente: Kazaeronavigatsia eAIP'
    ],
    localOnly: false,
    lic: ['Usage personnel ; conditions de Kazaeronavigatsia applicables.', 'Personal use; Kazaeronavigatsia terms apply.',
      'Persönliche Nutzung; Bedingungen von Kazaeronavigatsia gelten.', 'Uso personal; condiciones de Kazaeronavigatsia.'
    ]
  }, {
    id: 'sia_eaip_html',
    account: 'none',
    rhythm: 'airac',
    group: 'base',
    zones: [], // like the card of aimbe: the country sheet takes this source from the LIST of the cycle (regime `hand`), never from the catalogue (L179)
    fetch: {
      how: 'none'
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['SIA (France, eAIP : routes et points)', 'SIA (France, eAIP: routes and points)',
      'SIA (Frankreich, eAIP: Strecken und Punkte)',
      'SIA (Francia, eAIP: rutas y puntos)'
    ],
    url: 'https://www.sia.aviation-civile.gouv.fr/',
    gives: [
      'Points désignés (ENR 4.4) et tronçons de voies (ENR 3.2), lus dans les pages publiques de l’eAIP du SIA, avec leur sens ; ceux que seul l’eAIP donne sont marqués « en cours – à vérifier ». Pris par « Mettre à jour » avec le reste de la France.',
      'Designated points (ENR 4.4) and airway segments (ENR 3.2), read in the public pages of the SIA eAIP, with their direction; those that only the eAIP gives are marked “in progress – to check”. Taken by “Update” with the rest of France.',
      'Benannte Punkte (ENR 4.4) und Streckenabschnitte (ENR 3.2), aus den öffentlichen Seiten des eAIP des SIA gelesen, mit ihrer Richtung; was nur das eAIP liefert, ist mit „in Arbeit – zu prüfen“ markiert. Von „Aktualisieren“ zusammen mit dem Rest Frankreichs geholt.',
      'Puntos designados (ENR 4.4) y tramos de aerovías (ENR 3.2), leídos en las páginas públicas del eAIP del SIA, con su sentido; los que solo da el eAIP se marcan «en curso – por verificar». Tomados por «Actualizar» con el resto de Francia.'
    ],
    pub: 'SIA (France)',
    credit: ['Source : SIA, eAIP de France', 'Source: SIA, eAIP France', 'Quelle: SIA, eAIP Frankreich',
      'Fuente: SIA, eAIP de Francia'
    ],
    localOnly: false,
    lic: ['Source citée : SIA', 'Source cited: SIA', 'Quellenangabe: SIA', 'Fuente citada: SIA']
  }, {
    id: 'lgs',
    account: 'none',
    rhythm: 'airac',
    group: 'base',
    zones: ['lv'],
    fetch: {
      how: 'launcher',
      provider: 'lgs'
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['Latvijas Gaisa Satiksme (eAIP de Lettonie)', 'Latvijas Gaisa Satiksme (Latvian eAIP)',
      'Latvijas Gaisa Satiksme (eAIP Lettland)', 'Latvijas Gaisa Satiksme (eAIP de Letonia)'
    ],
    url: 'https://ais.lgs.lv/aiseaip',
    gives: ['Les points désignés et les routes RNAV de la Lettonie (zone lv), lus sur le site de l’éditeur.',
      'The designated points and RNAV routes of Latvia (zone lv), read on the publisher’s site.',
      'Die benannten Punkte und RNAV-Strecken Lettlands (Zone lv), vom Server des Herausgebers gelesen.',
      'Los puntos designados y las rutas RNAV de Letonia (zona lv), leídos en el sitio del editor.'
    ],
    pub: 'Latvijas Gaisa Satiksme',
    credit: ['Source : Latvijas Gaisa Satiksme (eAIP)', 'Source: Latvijas Gaisa Satiksme (eAIP)',
      'Quelle: Latvijas Gaisa Satiksme (eAIP)', 'Fuente: Latvijas Gaisa Satiksme (eAIP)'
    ],
    localOnly: false,
    lic: ['Aucune licence de réutilisation lue : usage personnel', 'No reuse licence read: personal use',
      'Keine Weiterverwendungslizenz gelesen: persönliche Nutzung', 'Sin licencia de reutilización leída: uso personal'
    ],
    steps: {
      page: {
        url: 'https://ais.lgs.lv/aiseaip',
        home: 'https://ais.lgs.lv/'
      },
      files: [{
        name: 'ENR 4.4 et ENR 3.2 (pages HTML de l’eAIP)',
        verified: true,
        what: ['Les pages de l’eAIP de Lettonie : l’ENR 4.4 (points) et l’ENR 3.2 (routes RNAV) ; le lanceur les lit',
          'The pages of the Latvian eAIP: ENR 4.4 (points) and ENR 3.2 (RNAV routes); the launcher reads them',
          'Die Seiten des lettischen eAIP: ENR 4.4 (Punkte) und ENR 3.2 (RNAV-Strecken); der Starter liest sie',
          'Las páginas del eAIP de Letonia: ENR 4.4 (puntos) y ENR 3.2 (rutas RNAV); el lanzador las lee'
        ],
        where: ['ais.lgs.lv › l’eAIP en vigueur (« CURRENT ISSUE ») › ENR 4.4 et ENR 3.2 (pages HTML ; PDF EV_ENR_3_2_en.pdf)',
          'ais.lgs.lv › the eAIP in force (“CURRENT ISSUE”) › ENR 4.4 and ENR 3.2 (HTML pages; PDF EV_ENR_3_2_en.pdf)',
          'ais.lgs.lv › das gültige eAIP („CURRENT ISSUE“) › ENR 4.4 und ENR 3.2 (HTML-Seiten; PDF EV_ENR_3_2_en.pdf)',
          'ais.lgs.lv › el eAIP en vigor («CURRENT ISSUE») › ENR 4.4 y ENR 3.2 (páginas HTML; PDF EV_ENR_3_2_en.pdf)'
        ],
        gives: ['Points et tronçons RNAV, avec leur sens ; vérifier l’édition auprès du fournisseur.',
          'RNAV points and segments, with their direction; verify the edition with the publisher.',
          'RNAV-Punkte und -Segmente mit Richtung; Ausgabe beim Herausgeber prüfen.',
          'Puntos y tramos RNAV, con su sentido; comprobar la edición con el editor.'
        ]
      }]
    }
  }, {
    id: 'avinor',
    account: 'none',
    rhythm: 'airac',
    group: 'base',
    zones: ['no'],
    fetch: {
      how: 'launcher',
      provider: 'avinor'
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['Avinor (eAIP de Norvège)', 'Avinor (Norwegian eAIP)', 'Avinor (eAIP Norwegen)', 'Avinor (eAIP de Noruega)'],
    url: 'https://aim-prod.avinor.no/no/AIP/',
    gives: ['Les points désignés et les routes RNAV de la Norvège (zone no), lus sur le site de l’éditeur.',
      'The designated points and RNAV routes of Norway (zone no), read on the publisher’s site.',
      'Die benannten Punkte und RNAV-Strecken Norwegens (Zone no), vom Server des Herausgebers gelesen.',
      'Los puntos designados y las rutas RNAV de Noruega (zona no), leídos en el sitio del editor.'
    ],
    pub: 'Avinor',
    credit: ['Source : Avinor (eAIP)', 'Source: Avinor (eAIP)', 'Quelle: Avinor (eAIP)', 'Fuente: Avinor (eAIP)'],
    localOnly: false,
    lic: ['Aucune licence de réutilisation lue : usage personnel', 'No reuse licence read: personal use',
      'Keine Weiterverwendungslizenz gelesen: persönliche Nutzung', 'Sin licencia de reutilización leída: uso personal'
    ],
    steps: {
      page: {
        url: 'https://aim-prod.avinor.no/no/AIP/',
        home: 'https://aim-prod.avinor.no/'
      },
      files: [{
        name: 'ENR 4.4 et ENR 3.2 (pages HTML de l’eAIP)',
        verified: true,
        what: ['Les pages de l’eAIP de Norvège : l’ENR 4.4 (points) et l’ENR 3.2 (routes RNAV) ; le lanceur les lit',
          'The pages of the Norwegian eAIP: ENR 4.4 (points) and ENR 3.2 (RNAV routes); the launcher reads them',
          'Die Seiten des norwegischen eAIP: ENR 4.4 (Punkte) und ENR 3.2 (RNAV-Strecken); der Starter liest sie',
          'Las páginas del eAIP de Noruega: ENR 4.4 (puntos) y ENR 3.2 (rutas RNAV); el lanzador las lee'
        ],
        where: [
          'aim-prod.avinor.no › AIP Norge › l’édition en vigueur (« Gjeldende utgave », …-AIRAC) › ENR 4.4 et ENR 3.2 (pages HTML ; PDF EN-ENR-3.2-en.pdf)',
          'aim-prod.avinor.no › AIP Norway › the edition in force (“Gjeldende utgave”, …-AIRAC) › ENR 4.4 and ENR 3.2 (HTML pages; PDF EN-ENR-3.2-en.pdf)',
          'aim-prod.avinor.no › AIP Norwegen › die gültige Ausgabe („Gjeldende utgave“, …-AIRAC) › ENR 4.4 und ENR 3.2 (HTML-Seiten; PDF EN-ENR-3.2-en.pdf)',
          'aim-prod.avinor.no › AIP Noruega › la edición en vigor («Gjeldende utgave», …-AIRAC) › ENR 4.4 y ENR 3.2 (páginas HTML; PDF EN-ENR-3.2-en.pdf)'
        ],
        gives: ['Points et tronçons RNAV, avec leur sens ; vérifier l’édition auprès du fournisseur.',
          'RNAV points and segments, with their direction; verify the edition with the publisher.',
          'RNAV-Punkte und -Segmente mit Richtung; Ausgabe beim Herausgeber prüfen.',
          'Puntos y tramos RNAV, con su sentido; comprobar la edición con el editor.'
        ]
      }]
    }
  }, {
    id: 'anslt',
    account: 'eurocontrol',
    rhythm: 'airac',
    group: 'base',
    zones: [], // like the cards of lvnl and eans: the country sheet takes this source from the LIST of the cycle (regime `hand`), never from the catalogue (L179)
    fetch: {
      how: 'none'
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: false,
    no: null,
    status: 'used',
    n: ['Oro navigacija (AIP Lituanie)', 'Oro navigacija (Lithuania AIP)', 'Oro navigacija (AIP Litauen)',
      'Oro navigacija (AIP Lituania)'
    ],
    url: 'https://www.ead.eurocontrol.int/cms-eadbasic/opencms/en/login/ead-basic/',
    gives: [
      'Les points désignés de l’ENR 4.4 de la Lituanie ; ses routes (ENR 3.1, 3.2, 3.3) sont publiées NIL. Lus avec votre accès EAD, à votre geste.',
      'The designated points of ENR 4.4 of Lithuania; its routes (ENR 3.1, 3.2, 3.3) are published NIL. Read with your EAD access, by your gesture.',
      'Die benannten Punkte der ENR 4.4 Litauens; seine Strecken (ENR 3.1, 3.2, 3.3) sind als NIL veröffentlicht. Mit Ihrem EAD-Zugang auf Ihre Geste hin gelesen.',
      'Los puntos designados de la ENR 4.4 de Lituania; sus rutas (ENR 3.1, 3.2, 3.3) están publicadas NIL. Leídos con su acceso EAD, por su gesto.'
    ],
    pub: 'Oro navigacija',
    credit: ['Source : Oro navigacija (AIP Lituanie, EAD)', 'Source: Oro navigacija (AIP Lithuania, EAD)',
      'Quelle: Oro navigacija (AIP Litauen, EAD)', 'Fuente: Oro navigacija (AIP Lituania, EAD)'
    ],
    localOnly: true,
    lic: ['Usage personnel : le jeu reste sur ce poste, jamais publié.',
      'Personal use: the set stays on this workstation, never published.',
      'Persönliche Nutzung: der Datensatz bleibt auf diesem Rechner, nie veröffentlicht.',
      'Uso personal: el conjunto se queda en este equipo, nunca se publica.'
    ]
  }, {
    id: 'hungarocontrol',
    account: 'eurocontrol',
    rhythm: 'airac',
    group: 'base',
    zones: [], // like the card of anslt: the country sheet takes this source from the LIST of the cycle (regime `hand`), never from the catalogue (L179)
    fetch: {
      how: 'none'
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: false,
    no: null,
    status: 'used',
    n: ['HungaroControl (AIP Hongrie)', 'HungaroControl (Hungary AIP)', 'HungaroControl (AIP Ungarn)',
      'HungaroControl (AIP Hungría)'
    ],
    url: 'https://www.ead.eurocontrol.int/cms-eadbasic/opencms/en/login/ead-basic/',
    gives: [
      'Les points FRA de l’ENR 4.4.1 de la Hongrie ; ses routes (ENR 3.1, 3.2, 3.3) et les points désignés de son ENR 4.4 sont publiés NIL. Lus avec votre accès EAD, à votre geste.',
      'The FRA points of ENR 4.4.1 of Hungary; its routes (ENR 3.1, 3.2, 3.3) and the designated points of its ENR 4.4 are published NIL. Read with your EAD access, by your gesture.',
      'Die FRA-Punkte der ENR 4.4.1 Ungarns; seine Strecken (ENR 3.1, 3.2, 3.3) und die benannten Punkte seiner ENR 4.4 sind als NIL veröffentlicht. Mit Ihrem EAD-Zugang auf Ihre Geste hin gelesen.',
      'Los puntos FRA de la ENR 4.4.1 de Hungría; sus rutas (ENR 3.1, 3.2, 3.3) y los puntos designados de su ENR 4.4 están publicados NIL. Leídos con su acceso EAD, por su gesto.'
    ],
    pub: 'HungaroControl',
    credit: ['Source : HungaroControl (AIP Hongrie, EAD)', 'Source: HungaroControl (AIP Hungary, EAD)',
      'Quelle: HungaroControl (AIP Ungarn, EAD)', 'Fuente: HungaroControl (AIP Hungría, EAD)'
    ],
    localOnly: true,
    lic: ['Usage personnel : le jeu reste sur ce poste, jamais publié.',
      'Personal use: the set stays on this workstation, never published.',
      'Persönliche Nutzung: der Datensatz bleibt auf diesem Rechner, nie veröffentlicht.',
      'Uso personal: el conjunto se queda en este equipo, nunca se publica.'
    ]
  }, {
    id: 'anscr',
    account: 'eurocontrol',
    rhythm: 'editions',
    group: 'base',
    zones: ['cz'],
    fetch: {
      how: 'pick',
      glob: '*.pdf',
      name: 'LK_ENR_3_2_en.pdf',
      pick: {
        glob: '*.pdf',
        name: 'LK_ENR_3_2_en.pdf'
      }
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['ANS CR (AIP Tchéquie)',
      'ANS CR (Czech Republic AIP)',
      'ANS CR (AIP Tschechien)',
      'ANS CR (AIP República Checa)'
    ],
    url: 'https://www.ead.eurocontrol.int/cms-eadbasic/opencms/en/login/ead-basic/',
    gives: ['Points et tronçons RNAV de l’ENR 3.2, avec leur sens ; disponibilité non lue.',
      'ENR 3.2 RNAV points and segments, with their direction; availability unread.',
      'RNAV-Punkte und -Segmente aus ENR 3.2 mit Richtung; Verfügbarkeit ungelesen.',
      'Puntos y tramos RNAV de ENR 3.2, con su sentido; disponibilidad sin leer.'
    ],
    pub: 'ANS CR',
    credit: ['Source : ANS CR AIP',
      'Source: ANS CR AIP',
      'Quelle: ANS CR AIP',
      'Fuente: ANS CR AIP'
    ],
    localOnly: false,
    lic: ['Usage personnel ; conditions de ANS CR applicables.',
      'Personal use; ANS CR terms apply.',
      'Persönliche Nutzung; Bedingungen von ANS CR gelten.',
      'Uso personal; condiciones de ANS CR.'
    ],
    steps: {
      page: {
        url: 'https://www.ead.eurocontrol.int/cms-eadbasic/opencms/en/login/ead-basic/',
        home: 'https://www.ead.eurocontrol.int/'
      },
      files: [{
        name: 'LK_ENR_3_2_en.pdf',
        verified: false, // the page of the file is not known (the page of the sources of the user gives no address for this State): nothing guessed
        what: ['ENR 3.2 Tchéquie complet',
          'Complete Czech Republic ENR 3.2',
          'Vollständiges ENR 3.2 Tschechien',
          'ENR 3.2 República Checa completo'
        ],
        where: ['EAD Basic › AIP Library — chemin à vérifier',
          'EAD Basic › AIP Library — path to be checked',
          'EAD Basic › AIP Library — Pfad zu prüfen',
          'EAD Basic › AIP Library — ruta por comprobar'
        ],
        gives: ['Routes RNAV ; vérifier l’édition auprès du fournisseur.',
          'RNAV routes; verify the edition with the publisher.',
          'RNAV-Strecken; Ausgabe beim Herausgeber prüfen.',
          'Rutas RNAV; comprobar la edición con el editor.'
        ]
      }]
    }
  }, {
    id: 'lps',
    account: 'eurocontrol',
    rhythm: 'editions',
    group: 'base',
    zones: ['sk'],
    fetch: {
      how: 'pick',
      glob: '*.pdf',
      name: 'LZ_ENR_3_2_en.pdf',
      pick: {
        glob: '*.pdf',
        name: 'LZ_ENR_3_2_en.pdf'
      }
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['LPS SR (AIP Slovaquie)',
      'LPS SR (Slovakia AIP)',
      'LPS SR (AIP Slowakei)',
      'LPS SR (AIP Eslovaquia)'
    ],
    url: 'https://www.ead.eurocontrol.int/cms-eadbasic/opencms/en/login/ead-basic/',
    gives: ['Points et tronçons RNAV de l’ENR 3.2, avec leur sens ; disponibilité non lue.',
      'ENR 3.2 RNAV points and segments, with their direction; availability unread.',
      'RNAV-Punkte und -Segmente aus ENR 3.2 mit Richtung; Verfügbarkeit ungelesen.',
      'Puntos y tramos RNAV de ENR 3.2, con su sentido; disponibilidad sin leer.'
    ],
    pub: 'LPS SR',
    credit: ['Source : LPS SR AIP',
      'Source: LPS SR AIP',
      'Quelle: LPS SR AIP',
      'Fuente: LPS SR AIP'
    ],
    localOnly: false,
    lic: ['Usage personnel ; conditions de LPS SR applicables.',
      'Personal use; LPS SR terms apply.',
      'Persönliche Nutzung; Bedingungen von LPS SR gelten.',
      'Uso personal; condiciones de LPS SR.'
    ],
    steps: {
      page: {
        url: 'https://www.ead.eurocontrol.int/cms-eadbasic/opencms/en/login/ead-basic/',
        home: 'https://www.ead.eurocontrol.int/'
      },
      files: [{
        name: 'LZ_ENR_3_2_en.pdf',
        verified: false, // the page of the file is not known (the page of the sources of the user gives no address for this State): nothing guessed
        what: ['ENR 3.2 Slovaquie complet',
          'Complete Slovakia ENR 3.2',
          'Vollständiges ENR 3.2 Slowakei',
          'ENR 3.2 Eslovaquia completo'
        ],
        where: ['EAD Basic › AIP Library — chemin à vérifier',
          'EAD Basic › AIP Library — path to be checked',
          'EAD Basic › AIP Library — Pfad zu prüfen',
          'EAD Basic › AIP Library — ruta por comprobar'
        ],
        gives: ['Routes RNAV ; vérifier l’édition auprès du fournisseur.',
          'RNAV routes; verify the edition with the publisher.',
          'RNAV-Strecken; Ausgabe beim Herausgeber prüfen.',
          'Rutas RNAV; comprobar la edición con el editor.'
        ]
      }]
    }
  }, {
    id: 'austrocontrol',
    account: 'unknown',
    rhythm: 'editions',
    group: 'base',
    zones: ['at'],
    fetch: {
      how: 'pick',
      glob: '*.pdf',
      name: 'ENR 3.2 (PDF)',
      pick: {
        glob: '*.pdf',
        name: 'ENR 3.2 (PDF)'
      }
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['Austro Control (AIP Autriche)', 'Austro Control (Austria AIP)', 'Austro Control (AIP Österreich)',
      'Austro Control (AIP de Austria)'
    ],
    url: 'https://www.austrocontrol.at/',
    gives: ['Points et tronçons RNAV de l’ENR 3.2, avec leur sens ; disponibilité non lue.',
      'ENR 3.2 RNAV points and segments, with their direction; availability unread.',
      'RNAV-Punkte und -Segmente aus ENR 3.2 mit Richtung; Verfügbarkeit ungelesen.',
      'Puntos y tramos RNAV de ENR 3.2, con su sentido; disponibilidad sin leer.'
    ],
    pub: 'Austro Control',
    credit: ['Source : Austro Control AIP', 'Source: Austro Control AIP', 'Quelle: Austro Control AIP', 'Fuente: Austro Control AIP'],
    localOnly: false,
    lic: ['Usage personnel ; conditions d’Austro Control applicables.', 'Personal use; Austro Control terms apply.',
      'Persönliche Nutzung; Bedingungen von Austro Control gelten.', 'Uso personal; condiciones de Austro Control.'
    ],
    steps: {
      page: {
        url: 'https://www.austrocontrol.at/',
        home: 'https://www.austrocontrol.at/'
      },
      files: [{
        name: 'ENR 3.2 (PDF)',
        verified: false, // the page of the file and its path are not known yet (the user's answer, Q-0161): the home page of the publisher, nothing guessed
        what: ['ENR 3.2 Autriche (PDF)', 'Austria ENR 3.2 (PDF)', 'ENR 3.2 Österreich (PDF)', 'ENR 3.2 Austria (PDF)'],
        where: ['site de l’éditeur › à vérifier', 'publisher’s site › to be checked', 'Website des Herausgebers › zu prüfen',
          'sitio del editor › por comprobar'
        ],
        gives: ['Points et tronçons RNAV, avec leur sens ; vérifier l’édition auprès du fournisseur.',
          'RNAV points and segments, with their direction; verify the edition with the publisher.',
          'RNAV-Punkte und -Segmente mit Richtung; Ausgabe beim Herausgeber prüfen.',
          'Puntos y tramos RNAV, con su sentido; comprobar la edición con el editor.'
        ]
      }]
    }
  }, {
    id: 'fintraffic',
    account: 'none',
    rhythm: 'editions',
    group: 'base',
    zones: ['fi'],
    fetch: {
      how: 'launcher',
      provider: 'fintraffic',
      pick: {
        glob: '*.pdf',
        name: 'ENR 3.2 (PDF)'
      }
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['Fintraffic (AIP Finlande)', 'Fintraffic (Finland AIP)', 'Fintraffic (AIP Finnland)', 'Fintraffic (AIP de Finlandia)'],
    url: 'https://www.fintraffic.fi/',
    gives: [
      'Points et tronçons RNAV de l’ENR 3.2 (un document par voie, assemblés en un jeu), avec leur sens ; disponibilité non lue.',
      'ENR 3.2 RNAV points and segments (one document per route, assembled into one set), with their direction; availability unread.',
      'RNAV-Punkte und -Segmente aus ENR 3.2 (ein Dokument je Strecke, zu einem Satz zusammengefügt) mit Richtung; Verfügbarkeit ungelesen.',
      'Puntos y tramos RNAV de ENR 3.2 (un documento por ruta, reunidos en un conjunto), con su sentido; disponibilidad sin leer.'
    ],
    pub: 'Fintraffic ANS',
    credit: ['Source : Fintraffic ANS AIP', 'Source: Fintraffic ANS AIP', 'Quelle: Fintraffic ANS AIP', 'Fuente: Fintraffic ANS AIP'],
    localOnly: false,
    lic: ['Usage personnel ; conditions de Fintraffic applicables.', 'Personal use; Fintraffic terms apply.',
      'Persönliche Nutzung; Bedingungen von Fintraffic gelten.', 'Uso personal; condiciones de Fintraffic.'
    ],
    steps: {
      page: {
        url: 'https://www.ais.fi/eaip/default.html',
        home: 'https://www.ais.fi/'
      },
      files: [{
        name: 'ENR 3.2 (PDF)',
        verified: true, // the address of the publisher as the user's own page of the sources shows it (1 Dec 2026, Q-0161): the page of the editions, the menu of the issue in force and one PDF per route
        what: ['ENR 3.2 Finlande (un PDF par voie)', 'Finland ENR 3.2 (one PDF per route)',
          'ENR 3.2 Finnland (ein PDF je Strecke)', 'ENR 3.2 Finlandia (un PDF por ruta)'
        ],
        where: [
          'www.ais.fi › l’eAIP en vigueur (« Currently Effective Issue ») › menu › ENR 3.2 › une page par voie › le PDF (EF-ENR 3.2 <voie>.pdf)',
          'www.ais.fi › the eAIP in force (“Currently Effective Issue”) › menu › ENR 3.2 › one page per route › the PDF (EF-ENR 3.2 <route>.pdf)',
          'www.ais.fi › das gültige eAIP („Currently Effective Issue“) › Menü › ENR 3.2 › eine Seite je Strecke › das PDF (EF-ENR 3.2 <Strecke>.pdf)',
          'www.ais.fi › el eAIP en vigor («Currently Effective Issue») › menú › ENR 3.2 › una página por ruta › el PDF (EF-ENR 3.2 <ruta>.pdf)'
        ],
        gives: ['Points et tronçons RNAV, avec leur sens ; vérifier l’édition auprès du fournisseur.',
          'RNAV points and segments, with their direction; verify the edition with the publisher.',
          'RNAV-Punkte und -Segmente mit Richtung; Ausgabe beim Herausgeber prüfen.',
          'Puntos y tramos RNAV, con su sentido; comprobar la edición con el editor.'
        ]
      }]
    }
  }, {
    id: 'skyguide',
    account: 'eurocontrol',
    rhythm: 'airac',
    group: 'base',
    zones: ['ch'],
    fetch: {
      how: 'pick',
      glob: '*.pdf',
      name: 'LS_ENR_3_2_en.pdf',
      pick: {
        glob: '*.pdf',
        name: 'LS_ENR_3_2_en.pdf'
      }
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['Skyguide (AIP Suisse)', 'Skyguide (Switzerland AIP)', 'Skyguide (AIP Schweiz)', 'Skyguide (AIP Suiza)'],
    url: 'https://www.skybriefing.com/publications',
    gives: ['Points et tronçons RNAV ENR 3.2, avec leur sens ; disponibilité non lue. ENR 3.3 hélicoptère exclu.',
      'ENR 3.2 RNAV points and segments, with their direction; availability unread. ENR 3.3 helicopter network excluded.',
      'RNAV-Punkte und -Segmente aus ENR 3.2 mit Richtung; Verfügbarkeit ungelesen. ENR-3.3-Hubschraubernetz ausgeschlossen.',
      'Puntos y tramos RNAV ENR 3.2, con su sentido; disponibilidad sin leer. Red de helicópteros ENR 3.3 excluida.'
    ],
    pub: 'Skyguide',
    credit: ['Source : Skyguide AIP Switzerland', 'Source: Skyguide AIP Switzerland',
      'Quelle: Skyguide AIP Switzerland', 'Fuente: Skyguide AIP Switzerland'
    ],
    localOnly: false,
    lic: ['Usage personnel ; conditions Skyguide applicables.', 'Personal use; Skyguide terms apply.',
      'Persönliche Nutzung; Skyguide-Bedingungen gelten.', 'Uso personal; condiciones de Skyguide.'
    ],
    steps: {
      page: {
        url: 'https://www.ead.eurocontrol.int/cms-eadbasic/opencms/en/login/ead-basic/',
        home: 'https://www.ead.eurocontrol.int/'
      },
      files: [{
        name: 'LS_ENR_3_2_en.pdf',
        verified: true,
        what: ['ENR 3.2 Suisse complet', 'Complete Switzerland ENR 3.2', 'Vollständiges ENR 3.2 Schweiz',
          'ENR 3.2 Suiza completo'
        ],
        where: ['EAD Basic › AIP Library › LS › Civil › EN › AIP › ENR › ENR_3',
          'EAD Basic › AIP Library › LS › Civil › EN › AIP › ENR › ENR_3',
          'EAD Basic › AIP Library › LS › Civil › EN › AIP › ENR › ENR_3',
          'EAD Basic › AIP Library › LS › Civil › EN › AIP › ENR › ENR_3'
        ],
        gives: ['Routes RNAV ; vérifier l’édition auprès du fournisseur.', 'RNAV routes; verify the edition with the publisher.',
          'RNAV-Strecken; Ausgabe beim Herausgeber prüfen.', 'Rutas RNAV; comprobar la edición con el editor.'
        ]
      }]
    }
  }, {
    id: 'enav',
    account: 'unknown',
    rhythm: 'airac',
    group: 'base',
    zones: ['it'],
    fetch: {
      how: 'pick',
      glob: '*.pdf',
      name: 'LI_ENR_3_2_en.pdf',
      pick: {
        glob: '*.pdf',
        name: 'LI_ENR_3_2_en.pdf'
      }
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['ENAV (AIP Italie)', 'ENAV (Italy AIP)', 'ENAV (AIP Italien)', 'ENAV (AIP Italia)'],
    url: 'https://www.enav.it/en/online-services',
    gives: ['Points et tronçons RNAV ENR 3.2, avec leur sens ; disponibilité non lue.',
      'ENR 3.2 RNAV points and segments, with their direction; availability unread.',
      'RNAV-Punkte und -Segmente aus ENR 3.2 mit Richtung; Verfügbarkeit ungelesen.',
      'Puntos y tramos RNAV ENR 3.2, con su sentido; disponibilidad sin leer.'
    ],
    pub: 'ENAV',
    credit: ['Source : ENAV AIP Italia', 'Source: ENAV AIP Italia',
      'Quelle: ENAV AIP Italia', 'Fuente: ENAV AIP Italia'
    ],
    localOnly: false,
    lic: ['Usage personnel ; conditions ENAV applicables.', 'Personal use; ENAV terms apply.',
      'Persönliche Nutzung; ENAV-Bedingungen gelten.', 'Uso personal; condiciones de ENAV.'
    ],
    steps: {
      page: {
        url: 'https://www.enav.it/en/online-services',
        home: 'https://www.enav.it/'
      },
      files: [{
        name: 'LI_ENR_3_2_en.pdf',
        verified: true, // the path of the EAD library as the user’s own screenshot of the official page shows it (1 Dec 2026, Q-0165): AIP Library, Authority (Code) Italy (LI), AIP Type AIP, AIP Part ENR, Search, then the list (34 results); there is no « ENR_3 » folder
        what: ['ENR 3.2 Italie complet', 'Complete Italy ENR 3.2', 'Vollständiges ENR 3.2 Italien', 'ENR 3.2 Italia completo'],
        where: [
          'EAD Basic › AIP Library › Authority (Code) : Italy (LI) · AIP Type : AIP · AIP Part : ENR › Search › LI_ENR_3_2_en.pdf (« ENR 3.2 AREA NAVIGATION ROUTES »)',
          'EAD Basic › AIP Library › Authority (Code) : Italy (LI) · AIP Type : AIP · AIP Part : ENR › Search › LI_ENR_3_2_en.pdf (« ENR 3.2 AREA NAVIGATION ROUTES »)',
          'EAD Basic › AIP Library › Authority (Code) : Italy (LI) · AIP Type : AIP · AIP Part : ENR › Search › LI_ENR_3_2_en.pdf (« ENR 3.2 AREA NAVIGATION ROUTES »)',
          'EAD Basic › AIP Library › Authority (Code) : Italy (LI) · AIP Type : AIP · AIP Part : ENR › Search › LI_ENR_3_2_en.pdf (« ENR 3.2 AREA NAVIGATION ROUTES »)'
        ],
        gives: ['Routes RNAV ; vérifier l’édition auprès du fournisseur.', 'RNAV routes; verify the edition with the publisher.',
          'RNAV-Strecken; Ausgabe beim Herausgeber prüfen.', 'Rutas RNAV; comprobar la edición con el editor.'
        ]
      }]
    }
  }, {
    id: 'navpt',
    account: 'none',
    rhythm: 'editions',
    group: 'base',
    zones: ['pt'],
    // le lanceur lit le site de NAV Portugal ; il prend AUSSI le fichier que l'utilisateur a téléchargé (le zip qui porte l'ISO de l'eAIP, l'ISO, le dossier extrait : reconnus par leur contenu, SOG-0244) :
    // `pick` dit à l'écran d'offrir « Choisir le fichier… » d'emblée sur la ligne du Portugal, avec le pas-à-pas ci-dessous (stepsOf)
    fetch: {
      how: 'launcher',
      provider: 'navpt',
      pick: {
        glob: '*.zip|*.iso',
        name: 'EAIP ISO.zip'
      }
    },
    steps: {
      why: [
        'NAV Portugal publie son eAIP hors ligne par éditions (01 oct., 26 nov. 2026), pas par cycle AIRAC : le lanceur en lit trois pages sur son site ; le disque ISO complet n’est qu’un repli, pris à la main',
        'NAV Portugal publishes its offline eAIP by editions (01 Oct, 26 Nov 2026), not by AIRAC cycle: the launcher reads three pages of its site; the complete ISO disk is only a fallback, taken by hand',
        'NAV Portugal veröffentlicht seine Offline-eAIP in Ausgaben (01. Okt., 26. Nov. 2026), nicht nach AIRAC-Zyklus: der Starter liest drei Seiten der Website; die komplette ISO-Disk ist nur ein Ersatz und wird von Hand genommen',
        'NAV Portugal publica su eAIP sin conexión por ediciones (01 oct., 26 nov. 2026), no por ciclo AIRAC: el lanzador lee tres páginas del sitio; el disco ISO completo es solo un recurso, tomado a mano'
      ],
      page: {
        url: 'https://ais.nav.pt/eaip-downloads-en/',
        home: 'https://ais.nav.pt/'
      },
      files: [{
        name: 'AIP Portugal (eAIP hors ligne : un zip qui contient une ISO, l’ISO ou son dossier extrait)',
        url: 'https://ais.nav.pt/wp-content/uploads/AIS_Files/eAIP_Current/EAIP%20ISO.zip',
        file: 'EAIP ISO.zip',
        what: ['L’eAIP du Portugal hors ligne : le disque ISO complet',
          'The offline eAIP of Portugal: the complete ISO disk',
          'Die Offline-eAIP Portugals: die komplette ISO-Disk',
          'La eAIP de Portugal sin conexión: el disco ISO completo'
        ],
        where: [
          'NAV Portugal AIS (ais.nav.pt) › AIS PRODUCTS › eAIP › eAIP downloads › Publications In Force › « eAIP - ISO Disk (complete eAIP) » (le cycle suivant : Future Publications)',
          'NAV Portugal AIS (ais.nav.pt) › AIS PRODUCTS › eAIP › eAIP downloads › Publications In Force › "eAIP - ISO Disk (complete eAIP)" (the next cycle: Future Publications)',
          'NAV Portugal AIS (ais.nav.pt) › AIS PRODUCTS › eAIP › eAIP downloads › Publications In Force › „eAIP - ISO Disk (complete eAIP)“ (der nächste Zyklus: Future Publications)',
          'NAV Portugal AIS (ais.nav.pt) › AIS PRODUCTS › eAIP › eAIP downloads › Publications In Force › « eAIP - ISO Disk (complete eAIP) » (el ciclo siguiente: Future Publications)'
        ],
        verified: true,
        gives: [
          'L’AIP du Portugal hors ligne : points désignés (ENR 4.4) et routes (ENR 3.1, 3.3) ; le lanceur lit le site quand il peut, ce fichier quand le site ne suffit pas ; le nom importe peu : il est reconnu par son contenu.',
          'The Portuguese AIP offline: designated points (ENR 4.4) and routes (ENR 3.1, 3.3); the launcher reads the site when it can, this file when the site is not enough; the name does not matter: it is recognised by its content.',
          'Der portugiesische AIP offline: benannte Punkte (ENR 4.4) und Strecken (ENR 3.1, 3.3); der Starter liest die Webseite, wenn er kann, diese Datei, wenn sie nicht reicht; der Name ist egal: sie wird am Inhalt erkannt.',
          'El AIP de Portugal sin conexión: puntos designados (ENR 4.4) y rutas (ENR 3.1, 3.3); el lanzador lee el sitio cuando puede, este archivo cuando no basta; el nombre da igual: se reconoce por su contenido.'
        ]
      }]
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: 21,
    status: 'used',
    n: ['NAV Portugal (eAIP du Portugal)', 'NAV Portugal (Portuguese eAIP)', 'NAV Portugal (eAIP Portugal)',
      'NAV Portugal (eAIP de Portugal)'
    ],
    url: 'https://www.nav.pt/ais',
    hosts: ['ais.nav.pt'],
    gives: [
      'Les points désignés et les routes (ENR 4.4, 3.1, 3.3) du Portugal (zone pt) ; pas de procédures.',
      'The designated points and routes (ENR 4.4, 3.1, 3.3) of Portugal (zone pt); no procedures.',
      'Die benannten Punkte und Strecken (ENR 4.4, 3.1, 3.3) Portugals (Zone pt); keine Verfahren.',
      'Los puntos designados y las rutas (ENR 4.4, 3.1, 3.3) de Portugal (zona pt); sin procedimientos.'
    ],
    pub: 'NAV Portugal, E.P.E.',
    credit: ['Source : NAV Portugal (eAIP)', 'Source: NAV Portugal (eAIP)', 'Quelle: NAV Portugal (eAIP)',
      'Fuente: NAV Portugal (eAIP)'
    ],
    localOnly: false,
    lic: ['Reproduction et redistribution par accord préalable de NAV Portugal (GEN 0.1) : usage personnel',
      'Reproduction and redistribution by prior agreement with NAV Portugal (GEN 0.1): personal use',
      'Vervielfältigung und Weitergabe nur nach vorheriger Vereinbarung mit NAV Portugal (GEN 0.1): persönliche Nutzung',
      'Reproducción y redistribución con acuerdo previo de NAV Portugal (GEN 0.1): uso personal'
    ]
  }, {
    id: 'adds',
    account: 'none',
    group: 'base',
    // SOG-0262 : l'inventaire exact du NASR pris à la main (SOG-0219 : la FAA refuse parfois le lanceur) : trois jeux CSV du cycle, le nom est celui de la FAA
    steps: {
      why: [
        'le serveur de la FAA refuse parfois le téléchargement automatique (HTTP 403) : l\'abonnement NASR se prend alors à la main',
        'the FAA server sometimes refuses the automatic download (HTTP 403): the NASR subscription is then taken by hand',
        'der FAA-Server verweigert manchmal den automatischen Download (HTTP 403): das NASR-Abonnement wird dann von Hand genommen',
        'el servidor de la FAA rechaza a veces la descarga automática (HTTP 403): la suscripción NASR se toma entonces a mano'
      ],
      page: {
        url: c => `https://www.faa.gov/air_traffic/flight_info/aeronav/aero_data/NASR_Subscription/${dateOf(c)}/`,
        home: 'https://www.faa.gov/'
      },
      files: [{
        name: '28DaySubscription_Effective_<AAAA-MM-JJ>.zip',
        url: c => `https://nfdc.faa.gov/webContent/28DaySub/28DaySubscription_Effective_${dateOf(c)}.zip`,
        what: ['L’abonnement NASR complet du cycle (un seul fichier)',
          'The complete NASR subscription of the cycle (one file)',
          'Das vollständige NASR-Abonnement des Zyklus (eine Datei)',
          'La suscripción NASR completa del ciclo (un solo archivo)'
        ],
        where: [
          'FAA › NASR Subscription › la page du cycle (…/NASR_Subscription/<AAAA-MM-JJ>/) › « Subscription effective <date> » (28DaySubscription_Effective_<date>.zip, serveur nfdc.faa.gov)',
          'FAA › NASR Subscription › the page of the cycle (…/NASR_Subscription/<YYYY-MM-DD>/) › "Subscription effective <date>" (28DaySubscription_Effective_<date>.zip, server nfdc.faa.gov)',
          'FAA › NASR Subscription › die Seite des Zyklus (…/NASR_Subscription/<JJJJ-MM-TT>/) › „Subscription effective <Datum>“ (28DaySubscription_Effective_<Datum>.zip, Server nfdc.faa.gov)',
          'FAA › NASR Subscription › la página del ciclo (…/NASR_Subscription/<AAAA-MM-DD>/) › « Subscription effective <fecha> » (28DaySubscription_Effective_<fecha>.zip, servidor nfdc.faa.gov)'
        ],
        verified: true,
        gives: [
          'NASR · l\'abonnement complet du cycle : le lanceur y lit seul les points (FIX), les voies (AWY) et les balises (NAV) des États-Unis, dans CSV_Data ; un seul fichier à prendre (la FAA refuse parfois le lanceur : ce fichier se prend à la main)',
          'NASR · the complete subscription of the cycle: the launcher reads by itself the fixes (FIX), airways (AWY) and navaids (NAV) of the United States in CSV_Data; one file to take (the FAA sometimes refuses the launcher: take this file by hand)',
          'NASR · das vollständige Abonnement des Zyklus: der Launcher liest darin selbst die Meldepunkte (FIX), Luftstraßen (AWY) und Funkfeuer (NAV) der USA in CSV_Data; eine Datei genügt (die FAA verweigert den Launcher manchmal: diese Datei von Hand nehmen)',
          'NASR · la suscripción completa del ciclo: el lanzador lee solo los puntos (FIX), aerovías (AWY) y radioayudas (NAV) de Estados Unidos en CSV_Data; un solo archivo (la FAA a veces rechaza el lanzador: este archivo se toma a mano)'
        ]
      }]
    },
    zones: ['us'],
    fetch: {
      how: 'launcher',
      provider: 'adds'
    },
    build: {
      runtime: 'worker',
      id: 'adds'
    },
    publish: true,
    no: 9,
    status: 'used',
    n: ['FAA ADDS (espaces à usage spécial, classes)', 'FAA ADDS (special use airspace, classes)',
      'FAA ADDS (Sonderlufträume, Klassen)',
      'FAA ADDS (espacios de uso especial, clases)'
    ],
    url: 'https://adds-faa.opendata.arcgis.com/',
    hosts: ['www.faa.gov'],
    gives: ['Les espaces des États-Unis (zone us).', 'The airspaces of the United States (zone us).',
      'Die Lufträume der Vereinigten Staaten (Zone us).',
      'Los espacios de Estados Unidos (zona us).'
    ],
    pub: 'FAA (États-Unis)',
    credit: ['Source : FAA (domaine public)', 'Source: FAA (public domain)', 'Quelle: FAA (gemeinfrei)',
      'Fuente: FAA (dominio público)'
    ],
    localOnly: false,
    lic: ['Domaine public (FAA)', 'Public domain (FAA)', 'Gemeinfrei (FAA)', 'Dominio público (FAA)']
  }, {
    id: 'nats',
    account: 'nats',
    rhythm: 'airac',
    group: 'base',
    steps: {
      page: {
        url: 'https://nats-uk.ead-it.com/cms-nats/opencms/en/Publications/digital-datasets/',
        home: 'https://nats-uk.ead-it.com/'
      },
      files: [{
        name: 'EG_AIP_DS_<AAAAMMJJ>_XML.zip',
        what: ['Le jeu de données de l’AIP du Royaume-Uni (XML)',
          'The UK AIP dataset (XML)',
          'Der AIP-Datensatz des Vereinigten Königreichs (XML)',
          'El conjunto de datos de la AIP del Reino Unido (XML)'
        ],
        where: [
          'NATS (EAD) › Publications › Digital datasets › Regular Datasets › UK ICAO AIP Dataset › l\'icône « XML » de la ligne du cycle (pas KML)',
          'NATS (EAD) › Publications › Digital datasets › Regular Datasets › UK ICAO AIP Dataset › the "XML" icon on the cycle row (not KML)',
          'NATS (EAD) › Publications › Digital datasets › Regular Datasets › UK ICAO AIP Dataset › das „XML“-Symbol der Zeile des Zyklus (nicht KML)',
          'NATS (EAD) › Publications › Digital datasets › Regular Datasets › UK ICAO AIP Dataset › el icono « XML » de la fila del ciclo (no KML)'
        ],
        verified: true,
        gives: ['AIP · points, routes, balises, espaces et terrains du Royaume-Uni (zone gb)',
          'AIP · points, routes, navaids, airspaces and aerodromes of the United Kingdom (zone gb)',
          'AIP · Punkte, Strecken, Funkfeuer, Lufträume und Flugplätze des Vereinigten Königreichs (Zone gb)',
          'AIP · puntos, rutas, radioayudas, espacios y aeródromos del Reino Unido (zona gb)'
        ]
      }, {
        name: 'EG_OBS_DS_AREA1_FULL_<AAAAMMJJ>_XML.zip',
        what: ['Le jeu des obstacles du Royaume-Uni, zone 1 (XML)',
          'The UK obstacle dataset, Area 1 (XML)',
          'Der Hindernisdatensatz des Vereinigten Königreichs, Gebiet 1 (XML)',
          'El conjunto de obstáculos del Reino Unido, zona 1 (XML)'
        ],
        where: [
          'NATS (EAD) › Publications › Digital datasets › Regular Datasets › UK ICAO Obstacle Dataset Area 1 › l\'icône « XML » (pas XLS)',
          'NATS (EAD) › Publications › Digital datasets › Regular Datasets › UK ICAO Obstacle Dataset Area 1 › the "XML" icon (not XLS)',
          'NATS (EAD) › Publications › Digital datasets › Regular Datasets › UK ICAO Obstacle Dataset Area 1 › das „XML“-Symbol (nicht XLS)',
          'NATS (EAD) › Publications › Digital datasets › Regular Datasets › UK ICAO Obstacle Dataset Area 1 › el icono « XML » (no XLS)'
        ],
        verified: true,
        gives: ['Obstacles du Royaume-Uni', 'Obstacles of the United Kingdom', 'Hindernisse des Vereinigten Königreichs',
          'Obstáculos del Reino Unido'
        ]
      }, {
        name: 'EG_UAS_…_XML.zip',
        file: 'EG_UAS_FR_DS_AREA1_FULL_<AAAAMMJJ>_XML.zip',
        what: ['Les restrictions de vol des drones, zone 1 (XML)',
          'The UAS flight restrictions, Area 1 (XML)',
          'Die UAS-Flugbeschränkungen, Gebiet 1 (XML)',
          'Las restricciones de vuelo de drones, zona 1 (XML)'
        ],
        where: [
          'NATS (EAD) › Publications › Digital datasets › Regular Datasets › UAS Flight Restrictions › l\'icône « XML » de la ligne du cycle (pas KML)',
          'NATS (EAD) › Publications › Digital datasets › Regular Datasets › UAS Flight Restrictions › the "XML" icon on the cycle row (not KML)',
          'NATS (EAD) › Publications › Digital datasets › Regular Datasets › UAS Flight Restrictions › das „XML“-Symbol der Zeile des Zyklus (nicht KML)',
          'NATS (EAD) › Publications › Digital datasets › Regular Datasets › UAS Flight Restrictions › el icono « XML » de la fila del ciclo (no KML)'
        ],
        verified: true,
        gives: ['Zones UAS (drones) du Royaume-Uni', 'UAS (drone) zones of the United Kingdom',
          'UAS-Zonen (Drohnen) des Vereinigten Königreichs', 'Zonas UAS (drones) del Reino Unido'
        ]
      }]
    },
    zones: ['gb'],
    fetch: {
      how: 'pick',
      glob: 'EG_*_DS_*_XML.zip',
      name: 'EG_…_DS_…_XML.zip'
    },
    build: {
      runtime: 'worker',
      id: 'aixm5'
    },
    publish: true,
    no: 10,
    status: 'used',
    n: ['NATS UK (AIXM 5.1)', 'NATS UK (AIXM 5.1)', 'NATS UK (AIXM 5.1)', 'NATS UK (AIXM 5.1)'],
    url: 'https://nats-uk.ead-it.com/cms-nats/opencms/en/Publications/digital-datasets/',
    gives: ['La base du Royaume-Uni (zone gb).', 'The base of the United Kingdom (zone gb).',
      'Die Basis des Vereinigten Königreichs (Zone gb).',
      'La base del Reino Unido (zona gb).'
    ],
    pub: 'NATS (Royaume-Uni)',
    credit: ['Source : NATS, UK ICAO AIP Dataset', 'Source: NATS, UK ICAO AIP Dataset', 'Quelle: NATS, UK ICAO AIP Dataset',
      'Fuente: NATS, UK ICAO AIP Dataset'
    ],
    localOnly: false,
    lic: ['Conditions de NATS (inscription) : usage personnel', 'NATS terms (registration): personal use',
      'Bedingungen von NATS (Registrierung): persönliche Nutzung', 'Condiciones de NATS (registro): uso personal'
    ],
    how: ['Après inscription : le ZIP EG_…_DS_…_XML.zip.', 'After registering: the ZIP EG_…_DS_…_XML.zip.',
      'Nach der Registrierung: die ZIP-Datei EG_…_DS_…_XML.zip.', 'Tras registrarse: el ZIP EG_…_DS_…_XML.zip.'
    ]
  }, {
    id: 'lfv',
    account: 'none',
    rhythm: 'airac',
    group: 'base',
    steps: {
      page: {
        url: 'https://www.aro.lfv.se/content/eaip/default_offline.html',
        home: 'https://www.aro.lfv.se/'
      },
      files: [{
        name: 'AIP_OFFLINE.zip',
        link: 'https://aro.lfv.se/Editorial/View/ZIP',
        what: ['L’AIP de Suède hors ligne (« IAIP.zip » sur la page)',
          'The offline AIP of Sweden ("IAIP.zip" on the page)',
          'Die Offline-AIP Schwedens („IAIP.zip“ auf der Seite)',
          'La AIP de Suecia sin conexión (« IAIP.zip » en la página)'
        ],
        where: ['LFV AROWeb › AIS › AIP › AIP Offline › le lien « IAIP.zip » (le fichier se nomme AIP_OFFLINE.zip)',
          'LFV AROWeb › AIS › AIP › AIP Offline › the "IAIP.zip" link (the file is named AIP_OFFLINE.zip)',
          'LFV AROWeb › AIS › AIP › AIP Offline › der Link „IAIP.zip“ (die Datei heißt AIP_OFFLINE.zip)',
          'LFV AROWeb › AIS › AIP › AIP Offline › el enlace « IAIP.zip » (el archivo se llama AIP_OFFLINE.zip)'
        ],
        verified: true,
        url: 'https://aro.lfv.se/Content/eaip/AIP_OFFLINE.zip',
        gives: ['eAIP de la Suède hors ligne (environ 1 Go) · ENR 4.4 points désignés et ENR 3.2 routes RNAV (zone se)',
          'Sweden eAIP offline (about 1 GB) · ENR 4.4 designated points and ENR 3.2 RNAV routes (zone se)',
          'Schwedens eAIP offline (rund 1 GB) · ENR 4.4 benannte Punkte und ENR 3.2 RNAV-Strecken (Zone se)',
          'eAIP de Suecia sin conexión (unos 1 GB) · ENR 4.4 puntos designados y ENR 3.2 rutas RNAV (zona se)'
        ]
      }]
    },
    zones: ['se'],
    fetch: {
      how: 'pick',
      glob: 'AIP_OFFLINE*.zip',
      name: 'AIP_OFFLINE.zip'
    },
    build: {
      runtime: 'worker',
      id: 'geojson'
    },
    publish: true,
    no: 20,
    status: 'used',
    n: ['LFV (eAIP de Suède)', 'LFV (Sweden eAIP)', 'LFV (eAIP Schweden)', 'LFV (eAIP de Suecia)'],
    url: 'https://aro.lfv.se/Editorial/View/IAIP?folderId=4',
    gives: [
      'Les points désignés (ENR 4.4) et les routes RNAV (ENR 3.2) de la Suède (zone se) ; pas de procédures : les SID et STAR ne sont que sur cartes PDF.',
      'The designated points (ENR 4.4) and RNAV routes (ENR 3.2) of Sweden (zone se); no procedures: the SIDs and STARs are on PDF charts only.',
      'Die benannten Punkte (ENR 4.4) und RNAV-Strecken (ENR 3.2) Schwedens (Zone se); keine Verfahren: SID und STAR stehen nur auf PDF-Karten.',
      'Los puntos designados (ENR 4.4) y las rutas RNAV (ENR 3.2) de Suecia (zona se); sin procedimientos: las SID y STAR solo están en cartas PDF.'
    ],
    pub: 'LFV (Suède), sous l’autorité de l’Agence suédoise des transports',
    credit: ['Source : LFV, AIP Suède (aucune condition de réutilisation publiée)',
      'Source: LFV, AIP Sweden (no reuse condition published)',
      'Quelle: LFV, AIP Schweden (keine Weiterverwendungsbedingung veröffentlicht)',
      'Fuente: LFV, AIP Suecia (sin condición de reutilización publicada)'
    ],
    date: '2026-11-10',
    localOnly: false,
    lic: [
      'AIP publié sous l’autorité de l’Agence suédoise des transports, produit par LFV ; aucune condition de réutilisation donnée (ES-GEN 0.1) : usage personnel, lu sur ce poste',
      'AIP published by authority of the Swedish Transport Agency, produced by LFV; no reuse condition given (ES-GEN 0.1): personal use, read on this workstation',
      'AIP im Auftrag der schwedischen Verkehrsbehörde veröffentlicht, von LFV erstellt; keine Weiterverwendungsbedingung angegeben (ES-GEN 0.1): persönliche Nutzung, auf diesem Rechner gelesen',
      'AIP publicado por la Agencia sueca de transporte, producido por LFV; sin condición de reutilización (ES-GEN 0.1): uso personal, leído en este equipo'
    ],
    how: [
      'Le fichier AIP_OFFLINE.zip (eAIP hors ligne, environ 1 Go), laissé dans Téléchargements : seules quelques pages en sont lues.',
      'The file AIP_OFFLINE.zip (offline eAIP, about 1 GB), left in Downloads: only a few pages of it are read.',
      'Die Datei AIP_OFFLINE.zip (Offline-eAIP, rund 1 GB) im Download-Ordner: nur einige Seiten werden gelesen.',
      'El archivo AIP_OFFLINE.zip (eAIP sin conexión, unos 1 GB), dejado en Descargas: solo se leen algunas páginas.'
    ]
  }, {
    id: 'nat',
    account: 'none',
    rhythm: 'daily',
    group: 'weather',
    zones: ['nat'],
    fetch: {
      how: 'none'
    },
    build: {
      runtime: 'none',
      id: null
    },
    publish: false,
    no: 12,
    status: 'used',
    n: ['Routes NAT du jour (FAA)', 'NAT tracks of the day (FAA)', 'NAT-Routen des Tages (FAA)', 'Rutas NAT del día (FAA)'],
    url: 'https://nms.aim.faa.gov/datanat/nat.json',
    gives: ['Les routes de l’Atlantique Nord, deux fois par jour (zone nat).', 'The North Atlantic tracks, twice a day (zone nat).',
      'Die Nordatlantik-Routen, zweimal täglich (Zone nat).', 'Las rutas del Atlántico Norte, dos veces al día (zona nat).'
    ],
    pub: 'FAA (États-Unis)',
    credit: ['Source : FAA, tracks NAT (domaine public)', 'Source: FAA, NAT tracks (public domain)',
      'Quelle: FAA, NAT-Tracks (gemeinfrei)', 'Fuente: FAA, tracks NAT (dominio público)'
    ],
    localOnly: false,
    lic: ['Domaine public (FAA)', 'Public domain (FAA)', 'Gemeinfrei (FAA)', 'Dominio público (FAA)']
  }, {
    id: 'awc_sigwx',
    account: 'none', // the pilot opens a public page himself, in his browser: no login, and the suite takes nothing (as `albcontrol`)
    rhythm: 'none',
    group: 'base',
    zones: [], // a LINK only (SOG-1028): no zone is fed, nothing is fetched, built or published; group `base` with no zone is never counted by the screen of the data (`matters`), as the card of albcontrol
    fetch: {
      how: 'none'
    },
    build: {
      runtime: 'none',
      id: null
    },
    publish: false,
    no: null,
    status: 'used',
    n: ['Temps significatif prévu : carte de la NOAA', 'Significant weather forecast: NOAA chart',
      'Vorhergesagtes signifikantes Wetter: NOAA-Karte',
      'Tiempo significativo previsto: carta de la NOAA'
    ],
    url: 'https://aviationweather.gov/sigwx/',
    gives: [
      'Un lien, rien d’autre : la carte du monde du temps significatif prévu (échéances de +6 à +48 h) ; le pilote l’ouvre lui-même dans un nouvel onglet, la suite ne télécharge rien.',
      'A link, nothing else: the world chart of the significant weather forecast (+6 to +48 h); the pilot opens it himself in a new tab, the suite downloads nothing.',
      'Nur ein Link: die Weltkarte des vorhergesagten signifikanten Wetters (+6 bis +48 h); der Pilot öffnet sie selbst in einem neuen Tab, die Suite lädt nichts herunter.',
      'Solo un enlace: la carta mundial del tiempo significativo previsto (+6 a +48 h); el piloto la abre él mismo en una pestaña nueva, la suite no descarga nada.'
    ],
    pub: 'NOAA (États-Unis)',
    credit: ['Source : NOAA, Aviation Weather Center (lien)', 'Source: NOAA, Aviation Weather Center (link)',
      'Quelle: NOAA, Aviation Weather Center (Link)',
      'Fuente: NOAA, Aviation Weather Center (enlace)'
    ],
    localOnly: false,
    lic: ['Lien sortant seul : aucune donnée reprise.', 'Outgoing link only: no data taken.',
      'Nur ausgehender Link: keine Daten übernommen.',
      'Solo enlace saliente: no se toman datos.'
    ]
  }, {
    id: 'vatsim',
    account: 'none',
    rhythm: 'none',
    group: 'base',
    zones: [], // 'vatsim' is not a zone of the suite: these boundaries feed the FIR of a centre, not a country sheet (K21: the zones a source feeds are zones the suite knows)
    fetch: {
      how: 'none'
    },
    build: {
      runtime: 'python',
      id: 'vatspy'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['Limites FIR/UIR de VATSIM (VATSpy Data Project)', 'VATSIM FIR/UIR boundaries (VATSpy Data Project)',
      'VATSIM-FIR/UIR-Grenzen (VATSpy Data Project)',
      'Límites FIR/UIR de VATSIM (VATSpy Data Project)'
    ],
    url: 'https://github.com/vatsimnetwork/vatspy-data-project',
    licUrl: 'https://creativecommons.org/licenses/by-sa/4.0/',
    gives: [
      'Les limites des FIR et UIR de VATSIM, avec leurs codes OACI et leurs préfixes d’indicatif : la FIR d’un centre VATSIM hors des zones officielles de la base (lues par « Construire », jamais en arrière-plan ; le commit lu est dit à l’écran Données).',
      'The VATSIM FIR and UIR boundaries, with their ICAO codes and callsign prefixes: the FIR of a VATSIM centre outside the official zones of the base (read by “Build”, never in the background; the commit read is told on the Data screen).',
      'Die FIR- und UIR-Grenzen von VATSIM mit ihren ICAO-Codes und Rufzeichen-Präfixen: die FIR eines VATSIM-Centers außerhalb der amtlichen Zonen der Basis (von „Aufbauen“ gelesen, nie im Hintergrund; der gelesene Commit steht im Bildschirm Daten).',
      'Los límites de las FIR y UIR de VATSIM, con sus códigos OACI y prefijos de indicativo: la FIR de un centro VATSIM fuera de las zonas oficiales de la base (leídos por «Construir», nunca en segundo plano; el commit leído se dice en la pantalla Datos).'
    ],
    pub: 'VATSIM (VATSpy Data Project)',
    credit: ['Source : VATSpy Data Project (VATSIM), CC BY-SA 4.0', 'Source: VATSpy Data Project (VATSIM), CC BY-SA 4.0',
      'Quelle: VATSpy Data Project (VATSIM), CC BY-SA 4.0', 'Fuente: VATSpy Data Project (VATSIM), CC BY-SA 4.0'
    ],
    localOnly: false,
    lic: ['CC BY-SA 4.0 (partage dans les mêmes conditions)', 'CC BY-SA 4.0 (share alike)',
      'CC BY-SA 4.0 (Weitergabe unter gleichen Bedingungen)',
      'CC BY-SA 4.0 (compartir igual)'
    ]
  }, {
    id: 'vac',
    account: 'none',
    group: 'base',
    steps: {
      page: {
        url: c => `${eaipBase(c).replace(/\/FRANCE\/.*$/, '')}/Atlas-VAC/PDF_AIPparSSection/VAC/AD/AD-2.LFBD.pdf`,
        home: 'https://www.sia.aviation-civile.gouv.fr/'
      },
      files: [{
        name: 'AD-2.<OACI>.pdf',
        what: ['La carte VAC de l’aérodrome (AD 2)',
          'The VAC chart of the aerodrome (AD 2)',
          'Die VAC-Karte des Flugplatzes (AD 2)',
          'La carta VAC del aeródromo (AD 2)'
        ],
        where: ['SIA › Produits numériques en libre disposition › eAIP › Atlas VAC › <OACI>',
          'SIA › Produits numériques en libre disposition › eAIP › Atlas VAC › <ICAO>',
          'SIA › Produits numériques en libre disposition › eAIP › Atlas VAC › <ICAO>',
          'SIA › Produits numériques en libre disposition › eAIP › Atlas VAC › <OACI>'
        ],
        verified: false,
        gives: ['Une carte VAC par terrain (exemple : AD-2.LFBD.pdf) · points de report VFR et leurs séquences',
          'One VAC chart per aerodrome (example: AD-2.LFBD.pdf) · VFR reporting points and their sequences',
          'Eine VAC-Karte je Flugplatz (Beispiel: AD-2.LFBD.pdf) · VFR-Meldepunkte und ihre Abfolgen',
          'Una carta VAC por aeródromo (ejemplo: AD-2.LFBD.pdf) · puntos de notificación VFR y sus secuencias'
        ]
      }]
    },
    zones: ['fr'],
    fetch: {
      how: 'pick',
      glob: 'AD-2.*.pdf'
    },
    build: {
      runtime: 'python',
      id: 'report_vfr'
    },
    publish: true,
    no: 13,
    status: 'used',
    cycled: true,
    n: ['Cartes VAC du SIA', 'SIA VAC charts', 'SIA VAC-Karten', 'Cartas VAC del SIA'],
    url: c => `${eaipBase(c).replace(/\/FRANCE\/.*$/, '')}/Atlas-VAC/PDF_AIPparSSection/VAC/AD/AD-2.LFBD.pdf`,
    gives: ['Les points de report VFR et leurs séquences, carte par carte (exemple : LFBD).',
      'The VFR reporting points and their sequences, chart by chart (example: LFBD).',
      'Die VFR-Meldepunkte und ihre Abfolgen, Karte für Karte (Beispiel: LFBD).',
      'Los puntos de notificación VFR y sus secuencias, carta por carta (ejemplo: LFBD).'
    ],
    pub: 'SIA (DGAC, France)',
    credit: ['Source : SIA, cartes VAC', 'Source: SIA, VAC charts', 'Quelle: SIA, VAC-Karten', 'Fuente: SIA, cartas VAC'],
    localOnly: false,
    lic: ['Licence ouverte du SIA (source et date citées)', 'SIA open licence (source and date named)',
      'Offene Lizenz des SIA (Quelle und Datum genannt)', 'Licencia abierta del SIA (fuente y fecha citadas)'
    ]
  }, {
    id: 'eaip',
    account: 'none',
    group: 'proc',
    zones: ['fr'],
    fetch: {
      how: 'launcher',
      provider: 'eaip'
    },
    build: {
      runtime: 'python',
      id: 'proc_sia'
    },
    publish: true,
    no: 14,
    status: 'used',
    cycled: true,
    n: ['eAIP France', 'eAIP France', 'eAIP Frankreich', 'eAIP Francia'],
    url: c => `${eaipBase(c)}/html/eAIP/FR-menu-fr-FR.html`,
    gives: ['Les procédures RNAV et RNP (tables de codage des pages AD 2).',
      'The RNAV and RNP procedures (coding tables of the AD 2 pages).',
      'Die RNAV- und RNP-Verfahren (Codiertabellen der AD-2-Seiten).',
      'Los procedimientos RNAV y RNP (tablas de codificación de las páginas AD 2).'
    ],
    pub: 'SIA (DGAC, France)',
    credit: ['Source : SIA, eAIP France', 'Source: SIA, eAIP France', 'Quelle: SIA, eAIP Frankreich', 'Fuente: SIA, eAIP Francia'],
    localOnly: false,
    lic: ['Licence ouverte du SIA (source et date citées)', 'SIA open licence (source and date named)',
      'Offene Lizenz des SIA (Quelle und Datum genannt)', 'Licencia abierta del SIA (fuente y fecha citadas)'
    ]
  }, {
    id: 'cifp',
    account: 'none',
    group: 'proc',
    zones: ['us'],
    fetch: {
      how: 'launcher',
      provider: 'cifp',
      glob: 'CIFP_*.zip',
      name: 'CIFP_<aammjj>.zip'
    },
    build: {
      runtime: 'python',
      id: 'proc_cifp'
    },
    publish: true,
    no: 15,
    status: 'used',
    cycled: true,
    n: ['FAA CIFP (ARINC 424-18)', 'FAA CIFP (ARINC 424-18)', 'FAA CIFP (ARINC 424-18)', 'FAA CIFP (ARINC 424-18)'],
    url: c => cifpUrl(c),
    gives: ['Les procédures codées des États-Unis (SID, STAR, approches).',
      'The coded procedures of the United States (SID, STAR, approaches).',
      'Die codierten Verfahren der Vereinigten Staaten (SID, STAR, Anflüge).',
      'Los procedimientos codificados de Estados Unidos (SID, STAR, aproximaciones).'
    ],
    pub: 'FAA (États-Unis)',
    credit: ['Source : FAA, CIFP (domaine public, avis conservé)', 'Source: FAA, CIFP (public domain, notice kept)',
      'Quelle: FAA, CIFP (gemeinfrei, Hinweis beibehalten)', 'Fuente: FAA, CIFP (dominio público, aviso conservado)'
    ],
    localOnly: false,
    lic: ['Domaine public (FAA), avis conservé', 'Public domain (FAA), notice kept', 'Gemeinfrei (FAA), Hinweis beibehalten',
      'Dominio público (FAA), aviso conservado'
    ]
  }, {
    id: 'weather',
    account: 'none',
    group: 'weather',
    zones: [],
    fetch: {
      how: 'none'
    },
    build: {
      runtime: 'none',
      id: null
    },
    publish: false,
    no: 17,
    status: 'used',
    n: ['Météo mondiale (NOAA GFS, NOMADS)', 'World weather (NOAA GFS, NOMADS)', 'Weltwetter (NOAA GFS, NOMADS)',
      'Meteo mundial (NOAA GFS, NOMADS)'
    ],
    url: 'https://nomads.ncep.noaa.gov/',
    gives: ['Les vents et températures du monde, publiés avec le site toutes les 6 heures.',
      'The world’s winds and temperatures, published with the site every 6 hours.',
      'Winde und Temperaturen der Welt, alle 6 Stunden mit der Website veröffentlicht.',
      'Los vientos y temperaturas del mundo, publicados con el sitio cada 6 horas.'
    ],
    pub: 'NOAA (États-Unis)',
    credit: ['Source : NOAA, NOMADS (domaine public)', 'Source: NOAA, NOMADS (public domain)', 'Quelle: NOAA, NOMADS (gemeinfrei)',
      'Fuente: NOAA, NOMADS (dominio público)'
    ],
    localOnly: false,
    lic: ['Domaine public (NOAA)', 'Public domain (NOAA)', 'Gemeinfrei (NOAA)', 'Dominio público (NOAA)']
  }, {
    id: 'aircraft',
    account: 'none',
    group: 'aircraft',
    zones: [],
    fetch: {
      how: 'launcher',
      provider: 'aircraft'
    },
    build: {
      runtime: 'python',
      id: 'update_aircraft_db'
    },
    publish: true,
    no: 16,
    status: 'used',
    n: ['Types et performances d’aéronefs', 'Aircraft types and performance', 'Luftfahrzeugmuster und Leistungen',
      'Tipos y prestaciones de aeronaves'
    ],
    url: 'https://www.icao.int/publications/DOC8643/',
    gives: [
      'La base des types (OACI Doc 8643, recoupée EUROCONTROL, Wikidata) et des performances (EUROCONTROL APD, SimBrief) : AircraftDB/.',
      'The base of types (ICAO Doc 8643, cross-checked with EUROCONTROL, Wikidata) and of performance (EUROCONTROL APD, SimBrief): AircraftDB/.',
      'Die Musterbasis (ICAO Doc 8643, mit EUROCONTROL und Wikidata abgeglichen) und die Leistungen (EUROCONTROL APD, SimBrief): AircraftDB/.',
      'La base de tipos (OACI Doc 8643, cotejada con EUROCONTROL, Wikidata) y de prestaciones (EUROCONTROL APD, SimBrief): AircraftDB/.'
    ],
    pub: 'OACI, EUROCONTROL',
    credit: ['© OACI, © EUROCONTROL : dépôt privé seulement, jamais le site public',
      '© ICAO, © EUROCONTROL: private repository only, never the public site',
      '© ICAO, © EUROCONTROL: nur privates Repository, nie die öffentliche Seite',
      '© OACI, © EUROCONTROL: solo repositorio privado, nunca el sitio público'
    ],
    localOnly: false,
    lic: ['© OACI, © EUROCONTROL : dépôt privé seulement, jamais le site public',
      '© ICAO, © EUROCONTROL: private repository only, never the public site',
      '© ICAO, © EUROCONTROL: nur privates Repository, nie die öffentliche Website',
      '© OACI, © EUROCONTROL: solo repositorio privado, nunca el sitio público'
    ]
  }, {
    id: 'ead',
    account: 'eurocontrol',
    localOnly: true, // lu sur CE poste seulement : propriétaire (X-Plane, EUROCONTROL), jamais dans la base publiée ni dans un export, coche « usage personnel » ou non (SOG-0162)
    group: 'proc',
    zones: '*',
    fetch: {
      how: 'launcher',
      provider: 'ead'
    },
    build: {
      runtime: 'python',
      id: 'proc_ead'
    },
    publish: true,
    no: null,
    status: 'candidate',
    n: ['EAD Basic (EUROCONTROL)', 'EAD Basic (EUROCONTROL)', 'EAD Basic (EUROCONTROL)', 'EAD Basic (EUROCONTROL)'],
    url: 'https://www.ead.eurocontrol.int/cms-eadbasic/opencms/en/login/ead-basic/',
    gives: ['Une bibliothèque des AIP en PDF (pages AD 2 des autres États), non opérationnelle ; à la main pour l’instant.',
      'A library of AIPs in PDF (AD 2 pages of other States), not operational; by hand for now.',
      'Eine Bibliothek der AIP als PDF (AD-2-Seiten anderer Staaten), nicht operationell; vorerst von Hand.',
      'Una biblioteca de AIP en PDF (páginas AD 2 de otros Estados), no operativa; a mano por ahora.'
    ],
    lic: ['Compte personnel EUROCONTROL ; droits de chaque État', 'EUROCONTROL personal account; each State’s rights',
      'Persönliches EUROCONTROL-Konto; Rechte jedes Staates', 'Cuenta personal de EUROCONTROL; derechos de cada Estado'
    ]
  }, {
    id: 'xpcifp',
    account: 'none',
    localOnly: true, // lu sur CE poste seulement : propriétaire (X-Plane, EUROCONTROL), jamais dans la base publiée ni dans un export, coche « usage personnel » ou non (SOG-0162)
    group: 'proc',
    zones: '*',
    fetch: {
      how: 'pick'
    },
    build: {
      runtime: 'python',
      id: 'xplane'
    },
    publish: false,
    no: null,
    status: 'candidate',
    n: ['CIFP d’X-Plane, Navigraph', 'X-Plane CIFP, Navigraph', 'X-Plane-CIFP, Navigraph', 'CIFP de X-Plane, Navigraph'],
    url: 'https://navigraph.com/',
    gives: ['Les procédures codées complètes, lues sur le poste seulement (secours).',
      'The full coded procedures, read on the workstation only (fallback).',
      'Die vollständigen codierten Verfahren, nur am Arbeitsplatz gelesen (Rückfall).',
      'Los procedimientos codificados completos, leídos solo en el puesto (recurso).'
    ],
    lic: ['Licence personnelle : jamais copiées ni publiées', 'Personal licence: never copied nor published',
      'Persönliche Lizenz: nie kopiert noch veröffentlicht', 'Licencia personal: nunca copiados ni publicados'
    ]
  }, {
    id: 'dfs',
    account: 'none',
    group: 'proc',
    zones: ['de'],
    fetch: {
      how: 'none'
    },
    build: {
      runtime: 'none',
      id: null
    },
    publish: false,
    no: null,
    status: 'used',
    n: ['DFS (Allemagne, AIXM 5.1)', 'DFS (Germany, AIXM 5.1)', 'DFS (Deutschland, AIXM 5.1)', 'DFS (Alemania, AIXM 5.1)'],
    url: 'https://aip.dfs.de/datasets/',
    gives: [
      'Les procédures de l’Allemagne (SID, STAR, approches, jeu « ED Procedure » : 1 939 procédures de 35 terrains) ; les attentes (HM, HA, HF) ne sont pas lues ; travail du lanceur, pas de la construction de la base.',
      'The procedures of Germany (SID, STAR, approaches, dataset “ED Procedure”: 1,939 procedures of 35 aerodromes); the holds (HM, HA, HF) are not read; a job of the launcher, not of the build of the base.',
      'Die Verfahren Deutschlands (SID, STAR, Anflüge, Datensatz „ED Procedure“: 1 939 Verfahren von 35 Plätzen); die Warteverfahren (HM, HA, HF) werden nicht gelesen; eine Aufgabe des Starters, nicht des Aufbaus der Basis.',
      'Los procedimientos de Alemania (SID, STAR, aproximaciones, conjunto «ED Procedure»: 1 939 procedimientos de 35 aeródromos); las esperas (HM, HA, HF) no se leen; una tarea del lanzador, no de la construcción de la base.'
    ],
    pub: 'DFS Deutsche Flugsicherung',
    credit: ['Source : DFS Deutsche Flugsicherung, CC BY 4.0', 'Source: DFS Deutsche Flugsicherung, CC BY 4.0',
      'Quelle: DFS Deutsche Flugsicherung, CC BY 4.0', 'Fuente: DFS Deutsche Flugsicherung, CC BY 4.0'
    ],
    date: '2026-11-19',
    localOnly: false,
    lic: ['CC BY 4.0, crédit DFS (page des jeux de la DFS ; dépôt privé)',
      'CC BY 4.0, credit DFS (DFS datasets page; private repository)',
      'CC BY 4.0, Quellenangabe DFS (Seite der DFS-Datensätze; privates Repository)',
      'CC BY 4.0, crédito DFS (página de conjuntos de la DFS; repositorio privado)'
    ]
  }, {
    id: 'eurocontrol_rad',
    account: 'none',
    localOnly: true, // lu sur CE poste seulement : propriétaire (X-Plane, EUROCONTROL), jamais dans la base publiée ni dans un export, coche « usage personnel » ou non (SOG-0162)
    group: 'proc',
    zones: [],
    steps: {
      page: {
        url: 'https://www.nm.eurocontrol.int/RAD/',
        home: 'https://www.nm.eurocontrol.int/'
      },
      files: [{
        name: 'RAD_<cycle>_v….xlsx',
        what: ['Le classeur RAD du cycle (restrictions de la navigation en route)',
          'The RAD workbook of the cycle (en-route restrictions)',
          'Die RAD-Arbeitsmappe des Zyklus (Streckenbeschränkungen)',
          'El libro RAD del ciclo (restricciones en ruta)'
        ],
        where: [
          'EUROCONTROL Network Manager › RAD › RAD updates › AIRAC <cycle> › « Latest Version » (le cycle suivant : AIRAC+1)',
          'EUROCONTROL Network Manager › RAD › RAD updates › AIRAC <cycle> › "Latest Version" (the next cycle: AIRAC+1)',
          'EUROCONTROL Network Manager › RAD › RAD updates › AIRAC <cycle> › „Latest Version“ (der nächste Zyklus: AIRAC+1)',
          'EUROCONTROL Network Manager › RAD › RAD updates › AIRAC <cycle> › « Latest Version » (el ciclo siguiente: AIRAC+1)'
        ],
        verified: true,
        gives: ['Le RAD (Rolling RAD Document) : interdictions et conditions de route, un classeur par cycle',
          'The RAD (Rolling RAD Document): route restrictions and conditions, one workbook per cycle',
          'Das RAD (Rolling RAD Document): Streckeneinschränkungen und -bedingungen, eine Arbeitsmappe je Zyklus',
          'El RAD (Rolling RAD Document): restricciones y condiciones de ruta, un libro por ciclo'
        ]
      }, {
        name: 'eurocontrol-airac-<cycle>-fra-points-….xlsx',
        what: ['La liste des points FRA (espace à route libre) du cycle',
          'The FRA (Free Route Airspace) points list of the cycle',
          'Die FRA-Punktliste (Free Route Airspace) des Zyklus',
          'La lista de puntos FRA (espacio de ruta libre) del ciclo'
        ],
        link: 'https://www.eurocontrol.int/concept/free-route-airspace',
        where: [
          'EUROCONTROL › Free Route Airspace (le fichier courant ; l\'historique des cycles : eurocontrol.int/publication/free-route-airspace-fra-points-list-ecac-area) › « FRA Points List for the ECAC and neighbouring States »',
          'EUROCONTROL › Free Route Airspace (the current file; the history of the cycles: eurocontrol.int/publication/free-route-airspace-fra-points-list-ecac-area) › "FRA Points List for the ECAC and neighbouring States"',
          'EUROCONTROL › Free Route Airspace (die aktuelle Datei; die Zyklen-Historie: eurocontrol.int/publication/free-route-airspace-fra-points-list-ecac-area) › „FRA Points List for the ECAC and neighbouring States“',
          'EUROCONTROL › Free Route Airspace (el archivo actual; el historial de ciclos: eurocontrol.int/publication/free-route-airspace-fra-points-list-ecac-area) › « FRA Points List for the ECAC and neighbouring States »'
        ],
        verified: true,
        gives: ['Les points significatifs FRA : rôles entrée / sortie / intermédiaire, niveaux, horaires',
          'The FRA significant points: entry / exit / intermediate roles, levels, times',
          'Die signifikanten FRA-Punkte: Rollen Eintritt / Austritt / Zwischenpunkt, Ebenen, Zeiten',
          'Los puntos significativos FRA: funciones entrada / salida / intermedio, niveles, horarios'
        ]
      }]
    },
    fetch: {
      how: 'pick',
      glob: 'RAD_*.xlsx'
    },
    build: {
      runtime: 'python',
      id: 'route_engine/import_books'
    },
    publish: true,
    no: 17,
    status: 'used',
    cycled: true,
    n: ['EUROCONTROL : RAD et points FRA (classeurs)', 'EUROCONTROL: RAD and FRA points (workbooks)',
      'EUROCONTROL: RAD und FRA-Punkte (Arbeitsmappen)', 'EUROCONTROL: RAD y puntos FRA (libros)'
    ],
    url: 'https://www.nm.eurocontrol.int/RAD/',
    gives: [
      'Le calcul de route : interdictions et conditions du RAD (Rolling RAD Document, un classeur par cycle) et points significatifs FRA (rôles entrée / sortie / intermédiaire, niveaux, horaires), compilés dans data/route/ (job route/import-rad ; fichiers pris dans Téléchargements).',
      'Route calculation: the RAD restrictions and conditions (Rolling RAD Document, one workbook per cycle) and the FRA significant points (entry / exit / intermediate roles, levels, times), compiled into data/route/ (job route/import-rad; files taken from Downloads).',
      'Streckenberechnung: Einschränkungen und Bedingungen des RAD (Rolling RAD Document, eine Arbeitsmappe je Zyklus) und signifikante FRA-Punkte (Rollen Eintritt / Austritt / Zwischenpunkt, Ebenen, Zeiten), in data/route/ kompiliert (Job route/import-rad; Dateien aus Downloads).',
      'Cálculo de ruta: restricciones y condiciones del RAD (Rolling RAD Document, un libro por ciclo) y puntos significativos FRA (funciones entrada / salida / intermedio, niveles, horarios), compilados en data/route/ (trabajo route/import-rad; archivos tomados de Descargas).'
    ],
    lic: [
      'Documents EUROCONTROL Network Manager : usage de la compagnie, publiés dans son dépôt privé seulement (conditions de réutilisation à confirmer)',
      'EUROCONTROL Network Manager documents: use by the company, published in its private repository only (terms of reuse to be confirmed)',
      'EUROCONTROL-Network-Manager-Dokumente: Nutzung durch die Gesellschaft, nur in ihrem privaten Repository veröffentlicht (Weiterverwendungsbedingungen zu bestätigen)',
      'Documentos de EUROCONTROL Network Manager: uso de la compañía, publicados solo en su repositorio privado (condiciones de reutilización por confirmar)'
    ]
  }, {
    id: 'eurocontrol',
    account: 'unknown',
    localOnly: true, // lu sur CE poste seulement : propriétaire (X-Plane, EUROCONTROL), jamais dans la base publiée ni dans un export, coche « usage personnel » ou non (SOG-0162)
    group: 'proc',
    zones: [],
    fetch: {
      how: 'none'
    },
    build: {
      runtime: 'none',
      id: null
    },
    publish: false,
    no: null,
    status: 'abandoned',
    n: ['EUROCONTROL : jeux AIXM nationaux et échantillons', 'EUROCONTROL: national AIXM sets and samples',
      'EUROCONTROL: nationale AIXM-Datensätze und Beispiele', 'EUROCONTROL: conjuntos AIXM nacionales y muestras'
    ],
    url: 'https://ext.eurocontrol.int/aixm_confluence/',
    gives: [
      'Jeux AIXM 5.1 des États (Pologne 2018 sans segments, Suisse 2013) ; écartée : conditions inconnues, échantillons anciens.',
      'AIXM 5.1 sets of the States (Poland 2018 without legs, Switzerland 2013); set aside: unknown terms, old samples.',
      'AIXM-5.1-Datensätze der Staaten (Polen 2018 ohne Segmente, Schweiz 2013); zurückgestellt: Bedingungen unbekannt, alte Beispiele.',
      'Conjuntos AIXM 5.1 de los Estados (Polonia 2018 sin tramos, Suiza 2013); descartada: condiciones desconocidas, muestras antiguas.'
    ],
    lic: ['Conditions inconnues', 'Unknown terms', 'Bedingungen unbekannt', 'Condiciones desconocidas']
  }, {
    id: 'basulm',
    account: 'unknown',
    rhythm: 'none',
    group: 'base',
    zones: [],
    fetch: {
      how: 'none'
    },
    build: {
      runtime: 'python',
      id: 'basulm'
    },
    publish: true,
    no: null,
    status: 'used',
    n: ['Les plans d\'eau hydravions de BASULM', 'Seaplane water areas of BASULM',
      'Wasserflächen für Wasserflugzeuge von BASULM',
      'Superficies de agua para hidroaviones de BASULM'
    ],
    url: 'https://basulm.ffplum.fr/fichiers-kml-gpx.html',
    gives: ['Les plans d\'eau pour hydravions : leur symbole sur la Carte, avec leur statut. À vérifier avant le vol.',
      'The water areas for seaplanes: their symbol on the Map, with their status. Check before the flight.',
      'Die Wasserflächen für Wasserflugzeuge: ihr Symbol auf der Karte, mit ihrem Status. Vor dem Flug prüfen.',
      'Las zonas de agua para hidroaviones: su símbolo en el Mapa, con su estado. Verifíquelos antes del vuelo.'
    ],
    pub: 'BASULM (FFPLUM)',
    credit: ['© BASULM, Fédération française d’ULM (basulm.ffplum.fr)', '© BASULM, French microlight federation (basulm.ffplum.fr)',
      '© BASULM, Französischer UL-Verband (basulm.ffplum.fr)', '© BASULM, Federación francesa de ULM (basulm.ffplum.fr)'
    ],
    localOnly: false,
    lic: ['© BASULM (FFPLUM) : utilisation libre, copyright mentionné.', '© BASULM (FFPLUM): free use, copyright stated.',
      '© BASULM (FFPLUM): freie Nutzung, Urheberrecht genannt.', '© BASULM (FFPLUM): uso libre, con mención del copyright.'
    ]
  }];
  /** Issue d'EAD Basic par État (EAD_BASIC.md § 8.1, relevé des 47 autorités du 28 octobre 2026) : 'read' (une disposition connue,
   *  `layout` ; `ocr` : des pages dessinées, lues par OCR), 'images' (cartes en image), 'labels' (étiquettes éparses), 'vfr' (VFR
   *  seulement), 'points' (listes de points seulement), 'prose' (descriptions en texte), 'sia' (la France vient du SIA, jamais d'EAD),
   *  'none' (rien obtenu). Seul 'read' rend la ligne « Lire un terrain » possible ; les autres la grisent avec leur raison.
   *  `names` : le nom de l'État [fr, en, de, es] (le module Données et aerodb.coverageByState() s'en servent ; un nom est une donnée, comme
   *  `n` des sources). */
  const EAD_STATES = {
    UD: {
      names: ['Arménie', 'Armenia', 'Armenien', 'Armenia'],
      outcome: 'read',
      layout: 'am-coding'
    },
    ED: {
      names: ['Allemagne', 'Germany', 'Deutschland', 'Alemania'],
      outcome: 'read',
      layout: 'de-route'
    },
    EG: {
      names: ['Royaume-Uni', 'United Kingdom', 'Vereinigtes Königreich', 'Reino Unido'],
      outcome: 'read',
      layout: 'uk-app',
      ocr: true
    },
    BI: {
      names: ['Islande', 'Iceland', 'Island', 'Islandia'],
      outcome: 'read',
      layout: 'icao-tab'
    },
    EY: {
      names: ['Lituanie', 'Lithuania', 'Litauen', 'Lituania'],
      outcome: 'read',
      layout: 'icao-tab'
    },
    LI: {
      names: ['Italie', 'Italy', 'Italien', 'Italia'],
      outcome: 'read',
      layout: 'icao-tab'
    },
    LD: {
      names: ['Croatie', 'Croatia', 'Kroatien', 'Croacia'],
      outcome: 'read',
      layout: 'serial-inline'
    },
    LA: {
      names: ['Albanie', 'Albania', 'Albanien', 'Albania'],
      outcome: 'read',
      layout: 'icao-tab'
    },
    RP: {
      names: ['Philippines', 'Philippines', 'Philippinen', 'Filipinas'],
      outcome: 'read',
      layout: 'icao-tab'
    },
    EI: {
      names: ['Irlande', 'Ireland', 'Irland', 'Irlanda'],
      outcome: 'read',
      layout: 'ei-coding'
    },
    LO: {
      names: ['Autriche', 'Austria', 'Österreich', 'Austria'],
      outcome: 'read',
      layout: 'at-coding'
    },
    LZ: {
      names: ['Slovaquie', 'Slovakia', 'Slowakei', 'Eslovaquia'],
      outcome: 'read',
      layout: 'at-coding'
    },
    LU: {
      names: ['Moldavie', 'Moldova', 'Moldau', 'Moldavia'],
      outcome: 'read',
      layout: 'de-route'
    },
    LP: {
      names: ['Portugal', 'Portugal', 'Portugal', 'Portugal'],
      outcome: 'read',
      layout: 'de-route'
    },
    EP: {
      names: ['Pologne', 'Poland', 'Polen', 'Polonia'],
      outcome: 'read',
      layout: 'de-route'
    },
    EB: {
      names: ['Belgique', 'Belgium', 'Belgien', 'Bélgica'],
      outcome: 'read',
      layout: 'be-coding',
      ocr: true
    },
    UG: {
      names: ['Géorgie', 'Georgia', 'Georgien', 'Georgia'],
      outcome: 'read',
      layout: 'ge-coding',
      ocr: true
    },
    LQ: {
      names: ['Bosnie-Herzégovine', 'Bosnia and Herzegovina', 'Bosnien und Herzegowina', 'Bosnia y Herzegovina'],
      outcome: 'images'
    },
    LG: {
      names: ['Grèce', 'Greece', 'Griechenland', 'Grecia'],
      outcome: 'images'
    },
    UB: {
      names: ['Azerbaïdjan', 'Azerbaijan', 'Aserbaidschan', 'Azerbaiyán'],
      outcome: 'labels'
    },
    EK: {
      names: ['Danemark', 'Denmark', 'Dänemark', 'Dinamarca'],
      outcome: 'labels'
    },
    EE: {
      names: ['Estonie', 'Estonia', 'Estland', 'Estonia'],
      outcome: 'labels'
    },
    XX: {
      names: ['Autorité XX d’EAD (fichiers EK_)', 'EAD authority XX (EK_ files)', 'EAD-Behörde XX (EK_-Dateien)',
        'Autoridad XX de EAD (archivos EK_)'
      ],
      outcome: 'labels'
    },
    LH: {
      names: ['Hongrie', 'Hungary', 'Ungarn', 'Hungría'],
      outcome: 'labels'
    },
    LJ: {
      names: ['Slovénie', 'Slovenia', 'Slowenien', 'Eslovenia'],
      outcome: 'labels'
    },
    EH: {
      names: ['Pays-Bas', 'Netherlands', 'Niederlande', 'Países Bajos'],
      outcome: 'labels'
    },
    ES: {
      names: ['Suède', 'Sweden', 'Schweden', 'Suecia'],
      outcome: 'labels'
    },
    EV: {
      names: ['Lettonie', 'Latvia', 'Lettland', 'Letonia'],
      outcome: 'labels'
    },
    LY: {
      names: ['Serbie et Monténégro', 'Serbia and Montenegro', 'Serbien und Montenegro', 'Serbia y Montenegro'],
      outcome: 'labels'
    },
    UK: {
      names: ['Ukraine', 'Ukraine', 'Ukraine', 'Ucrania'],
      outcome: 'labels'
    },
    LK: {
      names: ['Tchéquie', 'Czechia', 'Tschechien', 'Chequia'],
      outcome: 'vfr'
    },
    LM: {
      names: ['Malte', 'Malta', 'Malta', 'Malta'],
      outcome: 'vfr'
    },
    LR: {
      names: ['Roumanie', 'Romania', 'Rumänien', 'Rumanía'],
      outcome: 'points'
    },
    EF: {
      names: ['Finlande', 'Finland', 'Finnland', 'Finlandia'],
      outcome: 'points'
    },
    EN: {
      names: ['Norvège', 'Norway', 'Norwegen', 'Noruega'],
      outcome: 'prose'
    },
    OJ: {
      names: ['Jordanie', 'Jordan', 'Jordanien', 'Jordania'],
      outcome: 'prose'
    },
    LE: {
      names: ['Espagne', 'Spain', 'Spanien', 'España'],
      outcome: 'prose'
    },
    LC: {
      names: ['Chypre', 'Cyprus', 'Zypern', 'Chipre'],
      outcome: 'prose'
    },
    LW: {
      names: ['Macédoine du Nord', 'North Macedonia', 'Nordmazedonien', 'Macedonia del Norte'],
      outcome: 'prose'
    },
    LS: {
      names: ['Suisse', 'Switzerland', 'Schweiz', 'Suiza'],
      outcome: 'prose'
    },
    BG: {
      names: ['Groenland', 'Greenland', 'Grönland', 'Groenlandia'],
      outcome: 'prose'
    },
    LF: {
      names: ['France', 'France', 'Frankreich', 'Francia'],
      outcome: 'sia'
    },
    BK: {
      names: ['Kosovo', 'Kosovo', 'Kosovo', 'Kosovo'],
      outcome: 'none'
    },
    LB: {
      names: ['Bulgarie', 'Bulgaria', 'Bulgarien', 'Bulgaria'],
      outcome: 'none'
    },
    LT: {
      names: ['Turquie', 'Türkiye', 'Türkei', 'Turquía'],
      outcome: 'none'
    },
    UA: {
      names: ['Kazakhstan', 'Kazakhstan', 'Kasachstan', 'Kazajistán'],
      outcome: 'none'
    },
    UC: {
      names: ['Kirghizistan', 'Kyrgyzstan', 'Kirgisistan', 'Kirguistán'],
      outcome: 'none'
    }
  };
  /** Libellés courts de la carte de couverture des procédures (SPEC § 5 et § 6, V3 § 10.22), pour une légende ou une
   *  infobulle de la Carte et du module Données : une entrée par raison de aerodb.coverage(icao) / coverageByState(), chacune
   *  [fr, en, de, es]. `partial` : un terrain détenu dont des pages ne sont pas lues ou des procédures sont à vérifier (V3 § 10.26). `lnm` est gardée pour plus tard mais aerodb ne la produit plus (pas de lecteur de Little Navmap, V3 § 10.29).
   *  C'est la même exception que `n`, `gives` et `lic` à l'invariant 4 de la SPEC (aerodb sans texte d'interface) :
   *  des textes du catalogue, dans les quatre langues, servis avec lui. Français : espace fine insécable (U+202F) avant : ; ! ? et
   *  dans « ». */
  const COVERAGE = {
    held: ['Procédures détenues', 'Procedures held', 'Verfahren vorhanden', 'Procedimientos disponibles'],
    sia: ['Lisible à la demande (eAIP du SIA)', 'Readable on demand (SIA eAIP)', 'Auf Anfrage lesbar (eAIP des SIA)',
      'Legible bajo demanda (eAIP del SIA)'
    ],
    ead: ['Lisible à la demande (EAD Basic)', 'Readable on demand (EAD Basic)', 'Auf Anfrage lesbar (EAD Basic)',
      'Legible bajo demanda (EAD Basic)'
    ],
    partial: ['Lu en partie : pages non lues ou procédures à vérifier', 'Partly read: pages not read or procedures to check',
      'Teilweise gelesen: Seiten nicht gelesen oder Verfahren zu prüfen',
      'Leído en parte: páginas sin leer o procedimientos por revisar'
    ],
    lnm: ['Lisible par Little Navmap (base du poste)', 'Readable by Little Navmap (workstation database)',
      'Von Little Navmap lesbar (Datenbank des Rechners)', 'Legible por Little Navmap (base del equipo)'
    ],
    images: ['Tables publiées en images', 'Tables published as images', 'Tabellen als Bilder veröffentlicht',
      'Tablas publicadas como imágenes'
    ],
    labels: ['Étiquettes seules, sans table', 'Labels only, no table', 'Nur Beschriftungen, keine Tabelle',
      'Solo etiquetas, sin tabla'
    ],
    points: ['Points publiés, sans table', 'Points published, no table', 'Punkte veröffentlicht, keine Tabelle',
      'Puntos publicados, sin tabla'
    ],
    prose: ['Procédures décrites en texte', 'Procedures described in text', 'Verfahren als Text beschrieben',
      'Procedimientos descritos en texto'
    ],
    vfr: ['Terrains VFR seulement', 'VFR aerodromes only', 'Nur VFR-Flugplätze', 'Solo aeródromos VFR'],
    none: ['Aucune procédure publiée', 'No procedure published', 'Keine Verfahren veröffentlicht', 'Ningún procedimiento publicado'],
    unknown: ['État non relevé', 'State not surveyed', 'Staat nicht erfasst', 'Estado no relevado']
  };
  /** Raisons de lecture des procédures (SPEC § 5 quinquies, V3 § 10.29 (c)) : UN code pour une page non lue (`formats[].reason`) ou une
   *  procédure douteuse (`doubt`), et le libellé court [fr, en, de, es] que Carburant (« N non lues ») et la Carte en montrent. aerodb ne produit
   *  jamais de phrase : `stats.reasons` ([code, nombre]) et ces codes se traduisent ici. Pages : layout (mise en page inconnue), low-read (moins
   *  de 85 % des lignes lues), title (titre non reconnu), no-legs (aucun tronçon), counts (comptes du bloc incohérents), vector (page dessinée,
   *  sans texte ; ancien nom de no-table : carte sans table de codage), timeout (lecture abandonnée), refused (lecture non fiable : page refusée par son
   *  lecteur, ou route reconnue et non rendue). Procédures : geometry, unresolved, name, repeat, zigzag, unread. Même exception que COVERAGE à
   *  l'invariant 4 de la SPEC ; français : espace fine insécable (U+202F) avant : ; ! ? % et dans « ». */
  const READ_REASONS = {
    layout: ['mise en page non reconnue', 'layout not recognised', 'Seitenaufbau nicht erkannt', 'formato de página no reconocido'],
    'low-read': ['moins de 85 % des lignes lues', 'under 85 % of the rows read', 'unter 85 % der Zeilen gelesen',
      'menos del 85 % de las líneas leídas'
    ],
    title: ['titre de la page non reconnu', 'page title not recognised', 'Seitentitel nicht erkannt', 'título de página no reconocido'],
    'no-legs': ['aucun tronçon lisible', 'no readable leg', 'kein lesbarer Abschnitt', 'ningún tramo legible'],
    counts: ['comptes du bloc incohérents', 'block counts do not agree', 'Zählung des Blocks widersprüchlich',
      'recuentos del bloque incoherentes'
    ],
    'no-table': ['carte sans table de codage', 'chart without a coding table', 'Karte ohne Kodierungstabelle',
      'carta sin tabla de codificación'
    ],
    vector: ['page dessinée, sans texte', 'drawn page, no text layer', 'gezeichnete Seite ohne Textebene',
      'página dibujada, sin capa de texto'
    ],
    timeout: ['lecture abandonnée (délai)', 'reading given up (time limit)', 'Lesen abgebrochen (Zeitlimit)',
      'lectura abandonada (tiempo límite)'
    ],
    refused: ['lecture non fiable, refusée', 'unreliable reading, refused', 'Lesung nicht verlässlich, abgelehnt',
      'lectura no fiable, rechazada'
    ],
    geometry: ['géométrie incohérente', 'inconsistent geometry', 'inkonsistente Geometrie', 'geometría incoherente'],
    unresolved: ['positions non résolues', 'unresolved positions', 'Positionen nicht aufgelöst', 'posiciones sin resolver'],
    name: ['sans nom', 'no name', 'ohne Namen', 'sin nombre'],
    repeat: ['point répété hors attente', 'point repeated outside a holding', 'Punkt außerhalb einer Warteschleife wiederholt',
      'punto repetido fuera de una espera'
    ],
    zigzag: ['trajet en zigzag', 'zigzag path', 'Zickzack-Verlauf', 'trayecto en zigzag'],
    unread: ['lignes ou valeurs de la table non lues', 'table rows or values not read', 'Tabellenzeilen oder -werte nicht gelesen',
      'filas o valores de la tabla sin leer'
    ],
    'rf-arc': ['branche en arc RF : tracé en cours', 'RF arc leg: drawing in progress', 'RF-Bogen: Darstellung in Arbeit',
      'tramo en arco RF: trazado en curso'
    ],
    other: ['autre motif', 'other reason', 'anderer Grund',
      'otro motivo'
    ], // SOG-0433 : le repli d'une procédure douteuse sans code (proc_geometry)
    uncheckable: ['géométrie non contrôlable', 'geometry not checkable', 'Geometrie nicht prüfbar',
      'geometría no comprobable'
    ] // un AVERTISSEMENT (jamais un doute), servi pour qu'un résultat qui le porte ne sorte pas brut
  };
  /** Version du format de la base publiée que les constructeurs écrivent (`parserVersion` des meta.json) : la valeur de `VERSION` de
   *  shared/sia_base.js, DOIT la suivre (le cas K21 lit les deux fichiers et compare). Le module Données la montre à côté de celle d'une zone
   *  publiée pour dire « à reconstruire ». */
  const PARSER_VERSION = 38;
  const GROUPS = ['base', 'proc', 'aircraft', 'weather'];
  const ORDER = ['used', 'candidate', 'abandoned'];
  const byId = id => SOURCES.find(s => s.id === id) || null;
  /** Adresse d'une source pour un cycle (« 2610 », date ou rien : le cycle en vigueur). */
  /** Les PARTIES d'une zone dont le territoire n'est pas d'un seul tenant (SOG-0273 / Réglages : « PT · 3 zones : continent, Madère, Açores »), ou null : [[fr, en, de, es], …] dans l'ordre d'affichage. Seules les zones dont les parties sont SUES (contours de shared/carto/aero_zones_geo.js regroupés par proximité, nommés
   *  d'après leurs coordonnées) sont dans la table ; une zone d'un seul tenant, ou dont les parties ne sont pas nommées, rend null : jamais de nom deviné. */
  const PART_NAMES = {
    pt: [
      ['continent', 'mainland', 'Festland', 'continente'],
      ['Madère', 'Madeira', 'Madeira', 'Madeira'],
      ['Açores', 'Azores', 'Azoren', 'Azores']
    ],
    es: [
      ['péninsule et Baléares', 'peninsula and Balearic Islands', 'Festland und Balearen', 'península y Baleares'],
      ['Canaries', 'Canary Islands', 'Kanarische Inseln', 'Canarias']
    ],
    nl: [
      ['Pays-Bas européens', 'European Netherlands', 'Europäische Niederlande', 'Países Bajos europeos'],
      ['Bonaire', 'Bonaire', 'Bonaire', 'Bonaire']
    ],
    dk: [
      ['Danemark (continent et îles)', 'Denmark (mainland and islands)', 'Dänemark (Festland und Inseln)',
        'Dinamarca (continente e islas)'
      ],
      ['Bornholm', 'Bornholm', 'Bornholm', 'Bornholm']
    ],
    no: [
      ['Norvège continentale', 'mainland Norway', 'Festlandnorwegen', 'Noruega continental'],
      ['Jan Mayen', 'Jan Mayen', 'Jan Mayen', 'Jan Mayen'],
      ['Bjørnøya (île aux Ours)', 'Bjørnøya (Bear Island)', 'Bjørnøya (Bäreninsel)', 'Bjørnøya (isla de los Osos)'],
      ['Svalbard', 'Svalbard', 'Svalbard', 'Svalbard']
    ],
    us: [
      ['États-Unis continentaux', 'contiguous United States', 'zusammenhängende USA', 'Estados Unidos continentales'],
      ['Alaska (et Aléoutiennes)', 'Alaska (and Aleutian Islands)', 'Alaska (und Aleuten)', 'Alaska (y Aleutianas)'],
      ['Hawaï', 'Hawaii', 'Hawaii', 'Hawái']
    ]
  };
  const partNamesOf = zone => (PART_NAMES[String(zone || '').toLowerCase()] || null) && PART_NAMES[String(zone).toLowerCase()].map(n => n
    .slice());
  /** Le mot que l'écran pose à côté d'un chemin dont `verified` est faux (le site n'a pas pu être lu : ni contourné ni deviné). */
  const PATH_TO_CHECK = ['chemin à vérifier', 'path to check', 'Pfad zu prüfen', 'ruta por verificar'];
  const urlOf = (s, cycle) => typeof s.url === 'function' ? s.url(cycle || A.cycleOf().id) : s.url;
  /** SOG-0189 : le pas-à-pas d'une source que l'utilisateur dépose lui-même, ou null (une source que le lanceur télécharge n'en a pas) :
   *  { id, page: { url (le lien DIRECT de la page où est le fichier, résolu pour le cycle), home (la page d'accueil du site : le repli si le lien direct ne répond plus) },
   *  files: [{ name (le nom exact du fichier à prendre ; <…> : la partie qui change), file (le nom attendu : `name`, sauf quand celui-ci décrit plus qu'il ne nomme), url? (le lien direct du fichier lui-même, s'il y en a un), link? (le lien de LA page de ce fichier quand elle n'est pas celle de la source), gives [4] (ce qu'il apporte),
   *  what [4] (comment le pilote le nomme : « L’ISO de l’eAIP »), where [4] (le chemin sur le site, rubrique par rubrique), verified (vrai : le chemin a été suivi sur le site ; faux : « à vérifier » — le site a refusé ou n'a pas répondu, jamais contourné) }] }.
   *  Le troisième pas (« Prendre le fichier téléchargé ») est le bouton de la page : il n'est pas ici. Données seules : aucun contrôle de lien (la page dit un lien mort et propose `home`). */
  function stepsOf(id, cycle) {
    const s = byId(id),
      st = s && s.steps;
    if (!st) return null;
    return {
      id: s.id,
      ...(s.unavailable ? {
        unavailable: {
          since: s.unavailable.since,
          note: s.unavailable.note.slice()
        }
      } : {}),
      ...(st.why ? {
        why: st.why.slice()
      } : {}),
      page: {
        url: typeof st.page.url === 'function' ? st.page.url(cycle || A.cycleOf().id) : st.page.url,
        home: st.page.home
      },
      files: st.files.map(f => ({
        name: f.name,
        file: f.file || f.name,
        ...(f.url ? {
          url: typeof f.url === 'function' ? f.url(cycle || A.cycleOf().id) : f.url
        } : {}),
        ...(f.link ? {
          link: f.link
        } : {}),
        gives: f.gives.slice(),
        ...(f.what ? {
          what: f.what.slice(),
          where: f.where.slice(),
          verified: f.verified === true
        } : {})
      }))
    };
  }
  /** Les comptes à ouvrir, dérivés du champ `account` de chaque ligne (aucune liste tenue à la main) : { none, sia, eurocontrol, nats, other, unknown } → les id des lignes. */
  const ACCOUNTS = Object.freeze(['none', 'sia', 'eurocontrol', 'nats', 'other', 'unknown']);
  const accounts = () => Object.fromEntries(ACCOUNTS.map(a => [a, SOURCES.filter(s => s.account === a).map(s => s.id)]));
  const G = typeof window !== 'undefined' ? window : self;
  G.AeroCatalogue = {
    SOURCES,
    ACCOUNTS,
    accounts,
    ORDER,
    GROUPS,
    EAD_STATES,
    COVERAGE,
    READ_REASONS,
    PARSER_VERSION,
    byId,
    urlOf,
    stepsOf,
    PATH_TO_CHECK,
    partNamesOf,
    eaipBase,
    SIA_REGIONS,
    siaRegionOf,
    cifpName,
    cifpUrl,
    siaPage,
    siaFileInfo,
    cifpFileInfo
  };
  // l'écran « Sources » (sources.js) lit AeroSources, avec les fonctions de cycle : jusqu'à son retrait (lot D1 du module Données)
  G.AeroSources = {
    ...G.AeroCatalogue,
    cycleOf: A.cycleOf,
    cycleDate: A.cycleDate
  };
})();
