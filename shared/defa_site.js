(() => {
  'use strict';
  // Flotte et journal depuis le site de la compagnie (pages publiques Flotte et Log des vols, lues sans connexion ;
  // adresses réglées au premier lancement ou dans Installation › Sources et dossiers, transmises au lanceur) : à l'ouverture
  // d'une page servie par le lanceur, une demande au lanceur (tools/launch.py, /__setup/defa-site) qui, au plus une fois
  // par jour calendaire et si le réglage « automatique » le permet, télécharge la page Flotte et le Log des vols et les
  // passe aux mêmes scripts que le collage (AircraftDB/update_fleet.py, tools/defa_reference.py) : data/references/
  // aircraft_fleet.js et defa_reference.js ; puis les types d'aéronefs inconnus de la base (flotte, journal, appareils
  // individuels) sont complétés en tâche de fond. Une demande par onglet et par session au plus ; résultat en notification
  // flottante quand une mise à jour a eu lieu (à relire : rechargement ; à envoyer : « Synchroniser »).
  // L'ouverture d'une page ne demande RIEN tant qu'aucune compagnie n'est réglée sur le poste (14 déc. 2026) : la compagnie par défaut de
  // la suite, jamais enregistrée, ne suffit pas. Un poste dont le lanceur a déjà lu le site avec succès garde sa mise à jour.
  // Réglage et mise à jour à la demande : Paramètres › Maintenance › Références et dépendances.
  // Mode GitHub (appli sans lanceur, shared/github_data.js) : rien ici — pas de lanceur pour télécharger les pages du site ;
  // la flotte et le journal se mettent à jour sur un poste avec lanceur et arrivent par le dépôt des données.
  // Chargé par repository_nav.js sur toutes les pages. API : window.DefaSite = { status(), refresh({ force }),
  //   setAuto(on), PAGES }.
  if (window.DefaSite || !/^https?:$/.test(location.protocol) || window.GitHubData?.on?.()) return;
  const K = window.RepositoryKit,
    t = row => K?.t ? K.t(row) : row[0],
    tf = (row, v) => K?.tf ? K.tf(row, v) : row[0].replace(/\{(\w+)\}/g, (_, k) => v[k] ?? '');
  const notify = (m, k) => window.AppFramework?.notify?.(m, k);
  const PAGES = {
    flotte: {
      name: ['Flotte', 'Fleet', 'Flotte', 'Flota'],
      file: 'aircraft_fleet.js',
      override: 'dataOverride:fleet:v1'
    },
    log: {
      name: ['Journal des vols', 'Flight log', 'Flugbuch', 'Diario de vuelos'],
      file: 'defa_reference.js',
      override: 'dataOverride:defaReference:v1'
    }
  };
  /** Appel au lanceur (/__setup/defa-site) : GET sans corps (état), POST avec corps JSON (passe, réglage) ; renvoie la
   *  réponse JSON, null si le lanceur est absent ou en erreur. `code` : la compagnie que l'appelant demande (le cadre V3 la connaît, les pages V2
   *  non : elles n'en envoient aucun, le lanceur lit alors `default`) ; envoyée telle quelle, le lanceur la valide (`code_fault`), la page n'invente rien. */
  const api = (body, code) => {
    const url = new URL('/__setup/defa-site', location.origin);
    if (code && !body) url.searchParams.set('code', code);
    return fetch(url, {
      method: body ? 'POST' : 'GET',
      headers: {
        'X-SOG-Setup': '1',
        'Content-Type': 'application/json'
      },
      body: body ? JSON.stringify(code ? {
        ...body,
        code
      } : body) : undefined,
      cache: 'no-store'
    }).then(r => r.ok ? r.json() : null).catch(() => null);
  };
  /** Première ligne du compte rendu d'un script (les comptes : appareils, vols, pilotes). */
  const last = r => String(r?.message || '').trim().split('\n')[0];

  /** Notifications d'une passe : pages mises à jour, échecs, version du navigateur qui masque un fichier. */
  function report(s) {
    // `refused` (code fermé du lanceur : 'kept-full') : la lecture n'a pas eu lieu, rien n'a été touché sur le poste (trop d'anciens fichiers gardés : ce cas ne devrait pas arriver) ; jamais un chemin. La queue « Signalez-le… » n'est dite que si
    // le bouton « Signaler » de l'en-tête du cadre (frame/app.js, `fSignal`, montré pendant les préversions) est dans la page ET montré à l'instant de la notification : un fait lu ici, les pages hors du cadre n'ont pas ce bouton
    if (s?.refused === 'kept-full') {
      const signal = document.getElementById('fSignal');
      notify(t([
        'Flotte et journal non relus sur le site de la compagnie : trop d’anciens fichiers sont gardés sur ce poste. Rien n’a été modifié.',
        'Fleet and flight log not read again from the company’s website: too many old files are kept on this computer. Nothing has been modified.',
        'Flotte und Flugbuch wurden nicht neu von der Website der Fluggesellschaft gelesen: Auf diesem Rechner sind zu viele alte Dateien aufbewahrt. Nichts wurde geändert.',
        'Flota y diario no releídos desde el sitio de la aerolínea: se conservan demasiados archivos antiguos en este equipo. No se ha modificado nada.'
      ]) + (signal && !signal.hidden ? ' ' + t([
        'Signalez-le par le bouton « Signaler un problème ou une demande », en haut de l’écran : cela ne devrait pas arriver.',
        'Report it with the button “Report a problem or make a request”, at the top of the screen: this should not happen.',
        'Melden Sie es mit der Schaltfläche „Ein Problem melden oder einen Wunsch äußern“ oben auf dem Bildschirm: Das sollte nicht vorkommen.',
        'Comuníquelo con el botón «Informar de un problema o hacer una petición», en la parte superior de la pantalla: no debería ocurrir.'
      ]) : ''), 'err');
    }
    if (!s?.ran) return;
    const all = Object.entries(s.pages || {}).filter(([p]) => PAGES[p]),
      ok = all.filter(([, r]) => r.ok),
      bad = all.filter(([, r]) => !r.ok);
    if (ok.length) notify(tf([
      'Mis à jour depuis le site DEFA : {l}. Recharger la page pour les lire ; « Synchroniser » pour les envoyer.',
      'Updated from the DEFA website: {l}. Reload the page to read them; “Synchronise” to send them.',
      'Von der DEFA-Website aktualisiert: {l}. Seite neu laden, um sie zu lesen; „Synchronisieren“, um sie zu senden.',
      'Actualizado desde el sitio DEFA: {l}. Recargar la página para leerlos; «Sincronizar» para enviarlos.'
    ], {
      l: ok.map(([p, r]) => `${t(PAGES[p].name)} (${last(r)})`).join(' ; ')
    }), 'ok');
    if (bad.length) notify(tf(['Mise à jour depuis le site DEFA impossible : {l}.', 'Update from the DEFA website failed: {l}.',
      'Aktualisierung von der DEFA-Website fehlgeschlagen: {l}.', 'Actualización desde el sitio DEFA imposible: {l}.'
    ], {
      l: bad.map(([p, r]) => `${t(PAGES[p].name)} — ${last(r)}`).join(' ; ')
    }), 'warn');
    // `note` (code fermé du lanceur, présent une seule fois, dans la réponse de la lecture qui a refait un fichier) : l'ancien fichier est gardé à côté, sur ce poste ; jamais son chemin
    if (s.note === 'reread') notify(t([
      'Flotte et journal relus sur le site de la compagnie. Vos lignes ajoutées à la main sont gardées sur ce poste, à part.',
      'Fleet and flight log read again from the company’s website. Your hand-added lines are kept on this computer, set apart.',
      'Flotte und Flugbuch wurden von der Website der Fluggesellschaft neu gelesen. Ihre von Hand hinzugefügten Zeilen bleiben getrennt auf diesem Rechner erhalten.',
      'Flota y diario releídos desde el sitio de la aerolínea. Sus líneas añadidas a mano se conservan en este equipo, aparte.'
    ]), 'info');
    if (s.types?.started) notify(tf(['Types d’aéronefs inconnus ({l}) : passe lancée en tâche de fond (OACI, EUROCONTROL).',
      'Unknown aircraft types ({l}): pass started in the background (ICAO, EUROCONTROL).',
      'Unbekannte Luftfahrzeugtypen ({l}): Durchlauf im Hintergrund gestartet (ICAO, EUROCONTROL).',
      'Tipos de aeronave desconocidos ({l}): pasada iniciada en segundo plano (OACI, EUROCONTROL).'
    ], {
      l: s.types.codes.slice(0, 12).join(' ') + (s.types.codes.length > 12 ? '…' : '')
    }), 'info');
    // une version appliquée dans ce navigateur (Paramétrage › Bases de données) masque le fichier mis à jour
    for (const [p] of ok) {
      let shadow = false;
      try {
        shadow = !!localStorage.getItem(PAGES[p].override);
      } catch {}
      if (shadow) notify(tf([
        '{f} : une version appliquée dans ce navigateur (Paramétrage › Bases de données) masque la mise à jour ; la retirer pour lire le fichier.',
        '{f}: a version applied in this browser (Configuration › Databases) hides the update; remove it to read the file.',
        '{f}: Eine in diesem Browser angewandte Version (Konfiguration › Datenbanken) verdeckt die Aktualisierung; entfernen, um die Datei zu lesen.',
        '{f}: una versión aplicada en este navegador (Configuración › Bases de datos) oculta la actualización; quitarla para leer el archivo.'
      ], {
        f: t(PAGES[p].name)
      }), 'warn');
    }
  }
  /** Adresses des pages Flotte et Log des vols du site de la compagnie réglé (RepositoryNav.vaUrl : réglage local, sinon
   *  défaut de la compagnie de la suite) ; '' : adresse non réglée (le lanceur n'importe rien pour cette page). */
  const pageUrls = () => ({
    flotte: window.RepositoryNav?.vaUrl?.('fleet') || '',
    log: window.RepositoryNav?.vaUrl?.('log') || ''
  });
  /** La compagnie est-elle réglée sur ce poste ? Enregistrée au premier lancement ou dans Installation (suiteVA:v1), ou l'adresse de
   *  son site changée (suiteSources:v1, « defa »). */
  function companySet() {
    try {
      return !!(localStorage.getItem('suiteVA:v1') || JSON.parse(localStorage.getItem('suiteSources:v1') || '{}')?.defa);
    } catch {
      return false;
    }
  }
  /** La lecture automatique vaut sur ce poste : compagnie réglée, ou site déjà lu avec succès (s : état du lanceur). */
  const active = s => companySet() || Object.values(s?.pages || {}).some(r => r?.ok);
  /** La phrase de l'écran sur la lecture automatique (s : état du lanceur) : où et quand, ou pourquoi elle n'a pas lieu ; '' si
   *  l'utilisateur l'a coupée ou si la compagnie réglée n'a pas d'adresse. */
  function sentence(s) {
    if (!active(s)) return t(['Aucune compagnie réglée sur ce poste : aucun site n’est lu automatiquement.',
      'No airline set on this computer: no website is read automatically.',
      'Auf diesem Rechner ist keine Fluggesellschaft eingestellt: Es wird keine Website automatisch gelesen.',
      'Ninguna aerolínea configurada en este equipo: no se lee ningún sitio automáticamente.'
    ]);
    const u = pageUrls();
    let h = '';
    try {
      h = new URL(u.flotte || u.log).host;
    } catch {}
    return s?.auto && h ? tf(['Flotte lue une fois par jour sur {h}.', 'Fleet read once a day from {h}.',
      'Flotte einmal am Tag von {h} gelesen.', 'Flota leída una vez al día en {h}.'
    ], {
      h
    }) : '';
  }
  /** Une passe (force : même déjà faite aujourd'hui ou réglage coupé) ; état du lanceur, null sans lanceur. */
  async function refresh({
    force = false,
    auto = false,
    code
  } = {}) {
    const s = await api({
      refresh: true,
      force,
      auto,
      pages: pageUrls()
    }, code);
    report(s);
    return s;
  }
  // ouverture d'une page : une demande par onglet et par session (le lanceur décide : réglage, une fois par jour), seulement là où la
  // lecture automatique vaut ; l'état se lit au lanceur seul (rien ne sort)
  try {
    if (!sessionStorage.getItem('defaSiteAuto')) setTimeout(async () => {
      if (!companySet() && !active(await api())) return;
      sessionStorage.setItem('defaSiteAuto', '1');
      refresh({
        auto: true
      });
    }, 4000);
  } catch {}
  window.DefaSite = {
    PAGES,
    status: ({
      code
    } = {}) => api(undefined, code),
    refresh,
    active,
    sentence,
    /** Active ou coupe la mise à jour automatique quotidienne côté lanceur ; renvoie son état (null sans lanceur). */
    setAuto: on => api({
      auto_enabled: !!on
    })
  };
})();
