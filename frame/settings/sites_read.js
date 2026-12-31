// V3 — Réglages › Administration › « Sites que la suite peut contacter » : le groupe « Lu par le lanceur » (SOG-0121 ; l'ergonome, 23 déc. 2026). Ce que le LANCEUR lit lui-même (GET /__setup/sites, groupe `launcher` :
// { host, what, when, bound, page, steps }, des CODES) dit en mots, dans les quatre langues : à quoi sert chaque site et quand il est lu. Les mots viennent de tools/help_sites.py (la même liste que les manuels) ; un code
// que l'écran ne connaît pas ne se dessine jamais. Script classique, chargé avant launcher.js ; l'API : window.SogSettingsKit.sites = { row, line }.
(() => {
  'use strict';
  const {
    T,
    esc
  } = window.SogSettingsKit;
  Object.assign(T, {
    // ce que le LANCEUR lit lui-même (GET /__setup/sites, groupe `launcher` : { host, what, when, bound }, des CODES d'une liste fermée) : à quoi sert le site, et quand il est lu ; des mots de pilote
    // (l'ergonome, 23 déc. 2026). Les mots de `what` et de `bound` sont ceux de tools/help_sites.py WORDS (le cas K2877 les compare) ; `when` se dit en trois façons : sans geste (avec sa borne),
    // à l'ouverture d'une page, à votre demande ; un code inconnu ne se dessine jamais (la ligne n'a que son site)
    siteWhat: {
      base: ['base aéronautique d’un pays', 'aeronautical base of a country', 'Luftfahrtdatenbank eines Landes',
        'base aeronáutica de un país'
      ],
      nat: ['routes NAT du jour (Atlantique Nord, FAA)', 'NAT tracks of the day (North Atlantic, FAA)',
        'NAT-Routen des Tages (Nordatlantik, FAA)', 'rutas NAT del día (Atlántico Norte, FAA)'
      ],
      eaip: ['site d’un éditeur d’eAIP', 'site of an eAIP publisher', 'Website eines eAIP-Herausgebers',
        'sitio de un editor de eAIP'
      ],
      procedures: ['procédures d’un terrain (SIA)', 'procedures of a field (SIA)', 'Verfahren eines Platzes (SIA)',
        'procedimientos de un aeródromo (SIA)'
      ],
      charts: ['cartes ouvertes par la carte', 'charts that the map opens', 'Karten, die die Karte öffnet',
        'cartas que abre el mapa'
      ],
      aircraft: ['types d’aéronefs', 'aircraft types', 'Luftfahrzeugtypen', 'tipos de aeronaves'],
      weather: ['météo du monde (prévision mondiale)', 'world weather (global forecast)', 'Weltwetter (globale Vorhersage)',
        'meteorología mundial (previsión global)'
      ],
      bookings: ['réservations ATC de VATSIM', 'ATC bookings of VATSIM', 'ATC-Reservierungen von VATSIM', 'reservas ATC de VATSIM'],
      ead: ['base aéronautique EAD, avec votre compte', 'EAD aeronautical base, with your account',
        'EAD-Luftfahrtdatenbank, mit Ihrem Konto', 'base aeronáutica EAD, con su cuenta'
      ],
      pypi: ['bibliothèques Python facultatives', 'optional Python libraries', 'optionale Python-Bibliotheken',
        'bibliotecas Python opcionales'
      ],
      rad: ['RAD d’EUROCONTROL (restrictions de route)', 'EUROCONTROL RAD (route restrictions)',
        'RAD von EUROCONTROL (Streckenbeschränkungen)', 'RAD de EUROCONTROL (restricciones de ruta)'
      ],
      fra: ['points FRA d’EUROCONTROL (espace à route libre)', 'EUROCONTROL FRA points (free route airspace)',
        'FRA-Punkte von EUROCONTROL (Free Route Airspace)', 'puntos FRA de EUROCONTROL (espacio de ruta libre)'
      ],
      sectors: ['secteurs des contrôleurs (VATSpy)', 'controller sectors (VATSpy)', 'Lotsensektoren (VATSpy)',
        'sectores de los controladores (VATSpy)'
      ],
      ground: ['sol d’un terrain : pistes de circulation, postes, points d’attente (OpenStreetMap)',
        'ground layer of a field: taxiways, stands, holding points (OpenStreetMap)',
        'Bodenebene eines Platzes: Rollwege, Positionen, Haltepunkte (OpenStreetMap)',
        'plano del suelo de un aeródromo: calles de rodaje, puestos, puntos de espera (OpenStreetMap)'
      ]
    },
    siteBound: {
      'every-6h': ['au plus une fois toutes les 6 h', 'at most once every 6 h', 'höchstens alle 6 h einmal',
        'como máximo una vez cada 6 h'
      ],
      'per-cycle': ['au plus une fois par cycle AIRAC pour chaque terrain ou archive lu',
        'at most once per AIRAC cycle for each field or archive read',
        'höchstens einmal pro AIRAC-Zyklus für jeden gelesenen Platz oder jedes gelesene Archiv',
        'como máximo una vez por ciclo AIRAC para cada aeródromo o archivo leído'
      ],
      'per-terrain-retry': ['au plus une fois par cycle AIRAC pour chaque terrain ; après un échec, {steps}',
        'at most once per AIRAC cycle for each field; after a failure, {steps}',
        'höchstens einmal pro AIRAC-Zyklus für jeden Platz; nach einem Fehlschlag {steps}',
        'como máximo una vez por ciclo AIRAC para cada aeródromo; tras un fallo, {steps}'
      ]
    },
    // les quatre « quand » du lanceur (`when`), les mots de tools/help_sites.py WORDS (UNE liste : l'écran et le manuel disent la même chose) ; `page-open` nomme les écrans de la ligne (`page`) ;
    // la borne `per-terrain-retry` se dit avec ses paliers (`steps`, [[échecs, secondes]…] donnés par le lanceur : aucun chiffre n'est écrit ici)
    siteAuto: ['sans geste', 'automatically', 'automatisch', 'automáticamente'],
    siteNeed: ['quand un vol en a besoin', 'when a flight needs it', 'wenn ein Flug es braucht', 'cuando un vuelo lo necesita'],
    siteAsk: ['à votre demande', 'at your request', 'auf Ihre Anfrage', 'a petición suya'],
    siteOpen: ['à l’ouverture de {pages}', 'when {pages} opens', 'beim Öffnen von {pages}', 'al abrir {pages}'],
    // les noms des écrans d'une ligne `page-open`, avec leur article (tools/help_sites.py PAGES), et la façon de les joindre (JOIN : la 1re valeur entre tous sauf les deux derniers, la 2e avant le dernier)
    sitePages: {
      maps: ['la Carte', 'the Map', 'Karte', 'el Mapa'],
      fuel: ['Carburant', 'Fuel', 'Kraftstoff', 'Combustible']
    },
    siteJoin: [
      [', de ', ' ou de '],
      [', ', ' or '],
      [', ', ' oder '],
      [', ', ' o ']
    ],
    // les paliers d'attente après un échec (tools/help_sites.py STEP) : le premier « pas de nouvel essai avant {d} », les suivants « avant {d} après {n} échecs », joints par la jointure (3e valeur)
    siteStep: [
      ['pas de nouvel essai avant {d}', 'avant {d} après {n} échecs', ' ; '],
      ['no new attempt before {d}', 'before {d} after {n} failures', '; '],
      ['kein neuer Versuch vor {d}', 'vor {d} nach {n} Fehlschlägen', '; '],
      ['ningún nuevo intento antes de {d}', 'antes de {d} tras {n} fallos', '; ']
    ]
  });
  /** Une attente en mots, « 10 min » ou « 1 h » (les mêmes dans les quatre langues) : des heures pleines ou des minutes pleines seulement ; sinon '' (elle ne se dit pas, la borne n'est pas dessinée). */
  const siteWait = sec => Number.isInteger(sec) && sec > 0 ? sec % 3600 === 0 ? `${sec / 3600} h` : sec % 60 === 0 ? `${sec / 60} min` : '' : '';
  /** Les paliers `[[échecs, secondes], …]` du lanceur en mots : « pas avant 10 min, puis 1 h après 3 échecs » ; le premier est pour un échec, les nombres ne font que croître ; illisible : ''. */
  function siteSteps(steps, t) {
    if (!Array.isArray(steps) || !steps.length || steps.length > 8 || steps.some(s => !Array.isArray(s) || !Number.isInteger(s[0]) || !
        siteWait(s[1])) || steps[0][0] !== 1 ||
      steps.some((s, i) => i && (s[0] <= steps[i - 1][0] || s[1] <= steps[i - 1][1]))) return '';
    const kind = k => T.siteStep.map(l => l[
      k]); // la ligne [fr, en, de, es] du palier k (0 : le premier, 1 : les suivants, 2 : la jointure)
    return [t(kind(0), {
      d: siteWait(steps[0][1])
    }), ...steps.slice(1).map(([n, sec]) => t(kind(1), {
      d: siteWait(sec),
      n
    }))].join(t(kind(2)));
  }
  /** Les écrans d'une lecture `page-open` en mots, avec leur article : « la Carte ou de Carburant » (JOIN : la 1re valeur entre tous sauf les deux derniers, la 2e avant le dernier) ; aucun écran : ''. */
  function sitePages(codes, t) {
    const names = codes.map(c => t(T.sitePages[c]));
    if (!names.length) return '';
    const joint = k => t(T.siteJoin.map(j => j[
        k])), // la ligne [fr, en, de, es] de la jointure k (0 : entre tous sauf les deux derniers, 1 : avant le dernier)
      comma = joint(0),
      last = joint(1);
    return names.length === 1 ? names[0] : names.slice(0, -1).join(comma) + last + names.at(-1);
  }
  /** Quand le lanceur lit un site, en mots, d'après les quatre `when` du code : `auto` « sans geste, au plus une fois toutes les 6 h » ; `need` « quand un vol en a besoin, au plus une fois par cycle AIRAC… » ;
   *  `page-open` « à l’ouverture de la Carte ou de Carburant » (les écrans que la ligne nomme) ; `gesture` « à votre demande ». La borne suit son `when` quand il y en a une (celle qui a des paliers les dit
   *  d'après `steps`). Un code inconnu, un écran non nommé, des paliers illisibles : rien (jamais un mot inventé). */
  function siteWhen(r, t) {
    const steps = r.bound === 'per-terrain-retry' ? siteSteps(r.steps, t) : '',
      bound = r.bound && (r.bound !== 'per-terrain-retry' || steps) ? `, ${t(T.siteBound[r.bound], {
        steps
      })}` : '';
    if (r.when === 'auto') return t(T.siteAuto) + bound;
    if (r.when === 'need') return t(T.siteNeed) + bound;
    if (r.when === 'page-open') return r.page.length ? t(T.siteOpen, {
      pages: sitePages(r.page, t)
    }) + bound : '';
    return r.when === 'gesture' ? t(T.siteAsk) : '';
  }
  /** Une ligne du groupe « Lu par le lanceur » : le site, à quoi il sert, quand il est lu (l'attribut data-site, pas data-host : ce n'est pas un hôte de la politique des pages). */
  function siteLine(r, t) {
    const what = r.what ? t(T.siteWhat[r.what]) : '',
      when = siteWhen(r, t);
    return `<li data-site="${esc(r.host)}" data-what="${esc(r.what)}" data-when="${esc(r.when)}" style="padding:2px 0;border-bottom:1px solid var(--sog-border)"><code style="min-width:0;overflow-wrap:anywhere">${esc(r.host)}</code>${what || when ? `<br><span class="f-muted" style="font-size:.85em">${esc([what, when].filter(Boolean).join(' · '))}</span>` : ''}</li>`;
  }
  /** Une ligne de la réponse du lanceur, réduite à ses codes connus ; null si elle n'a pas d'hôte. */
  const row = r => r && typeof r === 'object' && typeof r.host === 'string' && r.host && r.host.length <= 120 ? {
    host: r.host,
    what: typeof r.what === 'string' && Object.hasOwn(T.siteWhat, r.what) ? r.what : '',
    when: ['auto', 'need', 'page-open', 'gesture'].includes(r.when) ? r.when : '',
    bound: typeof r.bound === 'string' && Object.hasOwn(T.siteBound, r.bound) ? r.bound : '',
    // les écrans qui ouvrent la lecture (codes connus de T.sitePages, deux au plus) et les paliers d'attente après un échec (`steps`) : lus du lanceur, jamais recopiés ; ce qui est illisible est écarté
    page: Array.isArray(r.page) ? r.page.filter(p => typeof p === 'string' && Object.hasOwn(T.sitePages, p)).slice(0, 4) : [],
    steps: Array.isArray(r.steps) ? r.steps : null
  } : null;
  window.SogSettingsKit.sites = {
    row,
    line: siteLine
  };
})();
