(() => {
  'use strict';
  // V3 — Réglages, diagnostic (frame/settings/SPEC.md § 3.10) : la carte À propos (aide, feuille de route, diagnostic
  // replié), les lignes lisibles du diagnostic du cadre et le JSON complet à copier pour signaler un problème (jamais de
  // jeton ni de clé).
  const {
    ROOT,
    esc,
    now,
    T,
    setup,
    copy,
    sameRepo,
    confirmOpen,
    AIRLINE,
    airlineDoc,
    howtoHtml
  } = window.SogSettingsKit;
  // textes de ce fichier, ajoutés aux textes communs des Réglages (window.SogSettingsT)
  Object.assign(T, {
    // diagnostic
    about: ['À propos', 'About', 'Über', 'Acerca de'],
    aboutVersion: ['Version {v} du {d}', 'Version {v} of {d}', 'Version {v} vom {d}', 'Versión {v} del {d}'],
    aboutVersionNoDate: ['Version {v}', 'Version {v}', 'Version {v}', 'Versión {v}'],
    // SOG-0876 : la ligne « Version » de À propos — l'état de la version, l'heure de la dernière vérification, « Vérifier maintenant »
    updCurrent: ['à jour', 'up to date', 'aktuell', 'al día'],
    updReady: ['nouvelle version prête', 'new version ready', 'neue Version bereit', 'nueva versión lista'],
    updOffline: ['vérification impossible hors ligne', 'cannot check offline', 'Prüfung offline nicht möglich',
      'no se puede comprobar sin conexión'
    ],
    updChecking: ['vérification…', 'checking…', 'Prüfung läuft…', 'comprobando…'],
    updAt: ['vérifié à {h}', 'checked at {h}', 'geprüft um {h}', 'comprobado a las {h}'],
    updCheck: ['Vérifier maintenant', 'Check now', 'Jetzt prüfen', 'Comprobar ahora'],
    // les mots du geste de la note « Nouvelle version » (frame/app.js : U.update, U.reload), à la même place
    updReload: ['Recharger', 'Reload', 'Neu laden', 'Recargar'],
    updReadyNote: ['Nouvelle version de l’appli prête. Le vol en cours et les écritures en attente sont gardés au rechargement.',
      'A new version of the app is ready. The flight in progress and the pending writes are kept when reloading.',
      'Eine neue Version der App ist bereit. Der laufende Flug und die ausstehenden Schreibvorgänge bleiben beim Neuladen erhalten.',
      'Nueva versión de la aplicación lista. El vuelo en curso y las escrituras pendientes se conservan al recargar.'
    ],
    // niveau 3 seulement : relire tous les fichiers sans que les données bougent
    updReloadApp: ['Recharger l’application', 'Reload the application', 'Anwendung neu laden', 'Recargar la aplicación'],
    updReloadAppLine: ['Relit tous les fichiers de l’application. Vos données ne sont pas touchées.',
      'Reads all the application’s files again. Your data are not touched.',
      'Liest alle Dateien der Anwendung neu. Ihre Daten bleiben unberührt.',
      'Vuelve a leer todos los archivos de la aplicación. Sus datos no se tocan.'
    ],
    aboutLicence: ['Licence : LICENSE.md', 'Licence: LICENSE.md', 'Lizenz: LICENSE.md', 'Licencia: LICENSE.md'],
    aboutCode: ['Le code de la suite', 'The suite’s code', 'Der Code der Suite', 'El código de la suite'],
    aboutReport: ['Signaler un problème', 'Report a problem', 'Ein Problem melden', 'Informar de un problema'],
    aboutRoadmap: ['Feuille de route : ce qui est livré, en cours, prévu', 'Roadmap: what is delivered, in progress, planned',
      'Fahrplan: was geliefert, in Arbeit, geplant ist', 'Hoja de ruta: lo entregado, en curso, previsto'
    ],
    diag: ['Diagnostic', 'Diagnostics', 'Diagnose', 'Diagnóstico'],
    diagHint: ['« Copier » met tout dans le presse-papiers : collez-le dans votre message pour signaler un problème.',
      '“Copy” puts everything on the clipboard: paste it in your message to report a problem.',
      '„Kopieren“ legt alles in die Zwischenablage: Fügen Sie es in Ihre Nachricht ein, um ein Problem zu melden.',
      '«Copiar» lo pone todo en el portapapeles: péguelo en su mensaje para señalar un problema.'
    ],
    // SOG-0430 (A2) : l'interrupteur du profil de la page pendant un gel (exception accordée par la session ergonomie sur ce fichier)
    profLabel: ['Enregistrer ce que fait la page pendant un gel', 'Record what the page does during a freeze',
      'Aufzeichnen, was die Seite bei einem Einfrieren tut',
      'Registrar lo que hace la página durante un bloqueo'
    ],
    profHint: [
      'Quand la page reste figée plus d’une seconde, les quinze fonctions les plus sollicitées (leurs noms seulement) sont gardées dans ce diagnostic, sur cet appareil ; aucune valeur, rien n’est envoyé. « Copier » les inclut avec le reste : à vous de voir où vous collez le diagnostic.',
      'When the page stays frozen for more than a second, the fifteen busiest functions (their names only) are kept in this diagnostic, on this device; no values, nothing is sent. “Copy” takes them along with the rest: mind where you paste the diagnostic.',
      'Bleibt die Seite länger als eine Sekunde eingefroren, werden die fünfzehn am stärksten beanspruchten Funktionen (nur ihre Namen) in dieser Diagnose auf diesem Gerät gespeichert; keine Werte, nichts wird gesendet. „Kopieren“ nimmt sie mit dem Rest mit: Achten Sie darauf, wo Sie die Diagnose einfügen.',
      'Cuando la página se queda bloqueada más de un segundo, las quince funciones más solicitadas (solo sus nombres) se guardan en este diagnóstico, en este dispositivo; ningún valor, no se envía nada. «Copiar» se las lleva con el resto: tenga cuidado de dónde pega el diagnóstico.'
    ],
    profUnavailable: ['Indisponible ici : cette page est servie sans l’autorisation du lanceur du poste.',
      'Not available here: this page is served without the permission of this computer’s launcher.',
      'Hier nicht verfügbar: Diese Seite wird ohne die Erlaubnis des Starters dieses Rechners geliefert.',
      'No disponible aquí: esta página se sirve sin el permiso del lanzador de este equipo.'
    ],
    // lignes du diagnostic (valeurs brutes)
    dg: {
      transport: ['Transport', 'Transport', 'Transport', 'Transporte'],
      online: ['En ligne', 'Online', 'Online', 'En línea'],
      lastSync: ['Dernière synchro réussie', 'Last successful sync', 'Letzte erfolgreiche Synchronisation',
        'Última sincronización correcta'
      ],
      pending: ['Écritures en attente', 'Pending writes', 'Ausstehende Änderungen', 'Escrituras pendientes'],
      pageSecure: ['Page : contexte sûr', 'Page: secure context', 'Seite: sicherer Kontext', 'Página: contexto seguro'],
      pageOffline: ['Hors ligne', 'Offline use', 'Offline-Betrieb', 'Uso sin conexión'],
      lanHost: ['Lanceur', 'Launcher', 'Starter', 'Lanzador'],
      lastError: ['Dernière erreur', 'Last error', 'Letzter Fehler', 'Último error'],
      treeHead: ['Arbre du dépôt : tête', 'Repository tree: head', 'Repository-Baum: Kopf', 'Árbol del repositorio: cabeza'],
      treeAt: ['Arbre du dépôt : lu le', 'Repository tree: read at', 'Repository-Baum: gelesen am',
        'Árbol del repositorio: leído el'
      ],
      treeFiles: ['Arbre du dépôt : fichiers', 'Repository tree: files', 'Repository-Baum: Dateien',
        'Árbol del repositorio: ficheros'
      ],
      treeChecked: ['Arbre du dépôt : vérifié', 'Repository tree: checked', 'Repository-Baum: geprüft',
        'Árbol del repositorio: comprobado'
      ],
      refKnown: ['Références connues', 'Known references', 'Bekannte Referenzen', 'Referencias conocidas'],
      refSia: ['Références SIA', 'SIA references', 'SIA-Referenzen', 'Referencias SIA'],
      refAircraft: ['Références aéronefs', 'Aircraft references', 'Flugzeugreferenzen', 'Referencias de aeronaves'],
      refCached: ['Références en cache', 'Cached references', 'Referenzen im Cache', 'Referencias en caché'],
      lastReadError: ['Dernière erreur de lecture', 'Last read error', 'Letzter Lesefehler', 'Último error de lectura'],
      aeroSource: ['Base aéro : source', 'Aero base: source', 'Luftfahrtbasis: Quelle', 'Base aeronáutica: fuente'],
      aeroZones: ['Base aéro : zones publiées', 'Aero base: published zones', 'Luftfahrtbasis: veröffentlichte Zonen',
        'Base aeronáutica: zonas publicadas'
      ],
      aeroLoaded: ['Base aéro : zones ouvertes', 'Aero base: open zones', 'Luftfahrtbasis: geöffnete Zonen',
        'Base aeronáutica: zonas abiertas'
      ],
      aeroMissing: ['Base aéro : zones manquantes', 'Aero base: missing zones', 'Luftfahrtbasis: fehlende Zonen',
        'Base aeronáutica: zonas ausentes'
      ],
      aeroError: ['Base aéro : erreur', 'Aero base: error', 'Luftfahrtbasis: Fehler', 'Base aeronáutica: error'],
      // SOG-0606 : les écritures que le navigateur a refusées (en mémoire chez le cadre, vidées au rechargement)
      writeFailures: ['Écritures refusées', 'Refused writes', 'Abgelehnte Schreibvorgänge', 'Escrituras rechazadas'],
      // SOG-0828 : les lectures en échec — peintes ici et prises par « Copier » ; hors de diagnostic()
      readFailures: ['Lectures en échec', 'Failed reads', 'Fehlgeschlagene Lesevorgänge', 'Lecturas fallidas'],
      // le moteur de route servi (le lanceur : GET /__setup/workstation, champ routeEngine, ce poste seulement ; cause : absent, sources, error, timeout, chosen) ; la ligne n'existe pas sans réponse
      routeEngine: ['Moteur de route', 'Route engine', 'Routenmotor', 'Motor de rutas']
    },
    // le moteur de route : la phrase de celui qui sert, puis, si un repli est enregistré, la date (UTC, l'unité dite) et la cause — un fragment par code FERMÉ du lanceur ; un code inconnu : aucune cause
    // la dernière lecture en échec : « {date et heure} UTC, {chemin} : {message} » ; sans chemin de dépôt (absent, ou un chemin du poste : refusé) : « {date et heure} UTC, {message} »
    readErr: ['{at} UTC, {path} : {msg}', '{at} UTC, {path}: {msg}', '{at} UTC, {path}: {msg}', '{at} UTC, {path}: {msg}'],
    readErrNoPath: ['{at} UTC, {msg}', '{at} UTC, {msg}', '{at} UTC, {msg}', '{at} UTC, {msg}'],
    engRust: ['module compilé (Rust).', 'compiled module (Rust).', 'kompiliertes Modul (Rust).', 'módulo compilado (Rust).'],
    engPython: ['Python.', 'Python.', 'Python.', 'Python.'],
    // l'état normal sans compilation (cause « absent ») : une seule phrase, pas de « dernier repli »
    engNone: ['Python (pas de module compilé sur ce poste).', 'Python (no compiled module on this computer).',
      'Python (kein kompiliertes Modul auf diesem Rechner).',
      'Python (sin módulo compilado en este equipo).'
    ],
    // Python choisi sur ce poste (tools/route_core/choisir_moteur) avec un module compilé (cause « chosen ») : une seule phrase, ce n'est pas un repli (l'ergonome, 19/12)
    engChosen: ['Python, choisi sur ce poste (le module compilé n’est pas utilisé).',
      'Python, chosen on this workstation (the compiled module is not used).',
      'Python, auf diesem Arbeitsplatz gewählt (das kompilierte Modul wird nicht verwendet).',
      'Python, elegido en este puesto (el módulo compilado no se usa).'
    ],
    engFall: ['Dernier repli sur Python : {at} UTC, {cause}.', 'Last fallback to Python: {at} UTC, {cause}.',
      'Letzter Rückfall auf Python: {at} UTC, {cause}.',
      'Último retorno a Python: {at} UTC, {cause}.'
    ],
    engFallNone: ['Dernier repli sur Python : {at} UTC.', 'Last fallback to Python: {at} UTC.',
      'Letzter Rückfall auf Python: {at} UTC.', 'Último retorno a Python: {at} UTC.'
    ],
    engCause: {
      sources: ['module compilé sur d’autres sources : recompilez-le', 'module built from other sources: rebuild it',
        'Modul aus anderen Quellen kompiliert: neu kompilieren',
        'módulo compilado con otras fuentes: vuelva a compilarlo'
      ],
      error: ['erreur du module', 'module error', 'Modulfehler', 'error del módulo'],
      timeout: ['délai dépassé', 'timed out', 'Zeitüberschreitung', 'tiempo agotado']
    },
    yes: ['oui', 'yes', 'ja', 'sí'],
    no: ['non', 'no', 'nein', 'no'],
    offActive: ['actif', 'active', 'aktiv', 'activo'],
    offWaiting: ['pas encore actif', 'not yet active', 'noch nicht aktiv', 'aún no activo'],
    offNone: ['impossible : page en http hors de ce poste (il faut https ou le poste lui-même)',
      'impossible: page over http outside this computer (https or the computer itself is needed)',
      'nicht möglich: Seite über http außerhalb dieses Rechners (https oder der Rechner selbst nötig)',
      'imposible: página en http fuera de este equipo (se necesita https o el propio equipo)'
    ],
    viaLan: ['{h}, par le réseau local', '{h}, through the local network', '{h}, über das lokale Netz', '{h}, por la red local'],
    viaHere: ['{h}, ce poste', '{h}, this computer', '{h}, dieser Rechner', '{h}, este equipo'],
    copied: ['Diagnostic copié.', 'Diagnostics copied.', 'Diagnose kopiert.', 'Diagnóstico copiado.'],
  });

  /** Un instant (millisecondes, ISO ou Date) à la minute, en UTC, « 2026-12-18 09:05 » ; '' s'il n'en est pas un (l'appelant ajoute « UTC »). */
  const utcStamp = v => {
    const w = v == null || v === '' ? NaN : new Date(v).getTime();
    return Number.isNaN(w) ? '' : new Date(w).toISOString().slice(0, 16).replace('T', ' ');
  };
  /** Un chemin du dépôt de données : relatif, sans « .. », sans barre inverse ni lettre de lecteur ni adresse (un chemin du poste n'est jamais dit). */
  const repoPath = p => typeof p === 'string' && p !== '' && p.length <= 200 && !/^([a-z][a-z0-9+.-]*:|[\\/~])/i.test(p) && !p.includes(
    '\\') && !/(^|\/)\.\.(\/|$)/.test(p);
  /** Le filtre UNIQUE de la sortie de « Copier » (SOG-0235 : l'utilisateur colle ce texte dans une conversation). Il rend une COPIE de `v` : le nom de l'ordinateur (la clé `host` sous un `launcher`, où qu'il soit : « launcher » et
   *  « page.launcher ») est retiré, et tout chemin du poste d'un texte (« X:\… », « \\serveur\… » (espaces permis), « /Users/… », « /home/… », « /root/ », « /Volumes/ », « /mnt/ », « /media/ », « /run/media/ », « /private/ », « /var/folders/ », « file:///… ») devient « … » ; un chemin du dépôt (relatif) et une adresse du web restent. Les nombres et
   *  les booléens passent ; au-delà de 12 niveaux, ou pour une valeur qui n'est ni objet, ni liste, ni texte, ni nombre, ni booléen : null. */
  // un chemin du poste va jusqu'à une BORNE (guillemet double, « : », « , », « ; », « ) », « < », « > », « | », fin de ligne) ou jusqu'à une adresse web qui suit : les espaces sont permis (« Jean Dupont », dernier segment
  // compris, avec ou sans séparateur ni extension après lui). Nettoyer trop est sans danger, laisser fuir ne l'est pas (Sécurisation, 23 déc. 2026)
  const TAIL = String.raw`(?:(?!\s+https?:\/\/)[^"<>|:;,)\r\n])*`;
  const UNIX_ROOTS = 'Users|home|root|Volumes|mnt|media|run/media|private|var/folders';
  const PC_PATHS = [
    /file:\/\/\/[^\s"'`<>|]*/gi,
    new RegExp(String.raw`(?<![A-Za-z0-9])[A-Za-z]:[\\/]${TAIL}`, 'g'), // X:\… et X:/…
    new RegExp(String.raw`\\\\[^\s\\/:*?"'<>|]+(?:\\${TAIL})?`, 'g'), // \\serveur\partage nom\…
    new RegExp(String.raw`(?<![\w.:/-])/(?:${UNIX_ROOTS})/${TAIL}`, 'g') // /Users/…, /home/…, /mnt/c/…, /Volumes/…
  ];
  const scrubText = (x, hostRe) => PC_PATHS.reduce((a, re) => a.replace(re, '…'), String(x)).replace(hostRe, '…');
  const scrubWalk = (v, hostRe, inLauncher, depth) => {
    if (typeof v === 'string') return scrubText(v, hostRe);
    if (v === null || typeof v === 'number' || typeof v === 'boolean') return v;
    if (depth > 12 || typeof v !== 'object') return null;
    if (Array.isArray(v)) return v.map(x => scrubWalk(x, hostRe, inLauncher, depth + 1));
    const out = {};

    for (const [k, x] of Object.entries(v)) {
      if (inLauncher && k === 'host') continue;
      out[scrubText(k, hostRe)] = scrubWalk(x, hostRe, inLauncher || k === 'launcher', depth +
        1); // le NOM d'une clé est un texte aussi
    }
    return out;
  };
  /** `host` : le nom de l'ordinateur (launcher.host) ; toute occurrence dans un texte, sans égard à la casse, devient aussi « … » (une erreur peut le citer : « \\\\NOM\\partage »). */
  const scrub = (v, host = '') => scrubWalk(v, host && String(host).length >= 2 ? new RegExp(String(host).replace(/[.*+?^${}()|[\]\\]/g,
    '\\$&'), 'gi') : /(?!)/g, false, 0);
  /** La ligne « Dernière erreur de lecture » (d.lastReadError = { path, message, at } du cadre) : « {date et heure} UTC, {chemin} : {message} » ; '' sans erreur (la ligne dit « — »). Le message est celui d'un tiers : à poser par textContent,
   *  jamais comme du HTML ; « Copier » met cette phrase telle quelle. */
  function readErrorText(e, t) {
    if (!e || typeof e !== 'object') return '';
    const at = utcStamp(e.at) || '—',
      msg = String(e.message ?? '').slice(0, 300),
      path = repoPath(e.path) ? e.path : '';
    return t(path ? T.readErr : T.readErrNoPath, {
      at,
      path,
      msg
    });
  }

  /** La ligne « Moteur de route » (le lanceur, GET /__setup/workstation, champ routeEngine : { engine, ready, cause, when, built }) : la phrase de celui qui sert, puis, si un repli est enregistré, sa date (UTC) et sa cause
   *  — la cause n'est jamais le texte du lanceur : un fragment par code connu, rien pour un autre ; le chemin du module n'est jamais dit ; sans réponse ou d'un autre moteur que rust/python : '' (pas de ligne). */
  function engineText(e, t) {
    if (!e || typeof e !== 'object' || (e.engine !== 'rust' && e.engine !== 'python')) return '';
    const code = typeof e.cause === 'string' ? e.cause : '',
      cause = Object.hasOwn(T.engCause, code) ? t(T.engCause[code]) : '',
      at = utcStamp(e.when) || '—',
      fell = e.cause != null && e.cause !== '' || e.when != null && e.when !== '';
    // celui qui sert MAINTENANT : le dernier calcul en Rust, ou, avant tout calcul (le lanceur dit 'python'), le module prêt pour le prochain et aucun repli enregistré
    const rust = e.engine === 'rust' || e.ready === true && !fell;
    if (!rust && e.cause === 'absent') return t(T.engNone);
    if (!rust && e.cause === 'chosen') return t(T.engChosen);
    return [t(rust ? T.engRust : T.engPython), fell ? t(cause ? T.engFall : T.engFallNone, {
      at,
      cause
    }) : ''].filter(Boolean).join(' ');
  }

  /** Lignes lisibles du diagnostic du cadre (libellés traduits, valeurs brutes) ; absent : « — » ; eng : la réponse du lanceur sur le moteur de route (null : pas de ligne). */
  function paintDiag(dl, d, t, reads = [], eng = null) {
    if (!dl) return;
    /** Valeur brute lisible : tiret si vide, liste jointe, objet en JSON. */
    const raw = v => v == null || v === '' ? '—' : Array.isArray(v) ? (v.length ? v.join(', ') : '—') : typeof v === 'object' ? JSON
      .stringify(v) : String(v);
    const tr = d.tree || {},
      pg = d.page || {},
      rf = d.references || {},
      ae = d.aerodb || {};
    // la dernière lecture en échec : une phrase (le message d'un tiers n'y passe que par textContent, posé plus bas) ; sans erreur, « — »
    const readErr = readErrorText(d.lastReadError, t);
    const rows = [
      ['transport', d.transport],
      ['online', d.online],
      ['lastSync', d.lastSync],
      ['pending', d.pending],
      ['pageSecure', pg.secure == null ? null : t(pg.secure ? T.yes : T.no)],
      ['pageOffline', !pg.offline ? null : t(pg.offline === 'active' ? T.offActive : /^unavailable/.test(pg.offline) ? T.offNone : T
        .offWaiting)],
      ['lanHost', pg.launcher ? t(pg.launcher.lan ? T.viaLan : T.viaHere, {
        h: pg.launcher.host || '?'
      }) : null],
      ['lastError', d.lastError || d.error],
      ['treeHead', tr.head],
      ['treeAt', tr.at],
      ['treeFiles', tr.files],
      ['treeChecked', tr.checked],
      ['refKnown', rf.known],
      ['refSia', rf.sia],
      ['refAircraft', rf.aircraft],
      ['refCached', rf.cached],
      ['lastReadError', readErr ? '' : null, !!readErr],
      ['aeroSource', ae.source],
      ['aeroZones', ae.zones],
      ['aeroLoaded', ae.loaded],
      ['aeroMissing', ae.missing],
      ['aeroError', ae.error]
    ];
    // sa phrase est bâtie ici de textes connus seulement (jamais le texte du lanceur) ; sans réponse, pas de ligne
    const engine = engineText(eng, t);
    if (engine) rows.push(['routeEngine', esc(engine), true]);
    // SOG-0606 : une entrée par écriture refusée (dix au plus) — l'heure, la tête du module, le texte brut du navigateur, le nom du fichier refusé (jamais son contenu) ;
    // le texte du navigateur n'est pas fiable : chaque morceau passe par esc(), la ligne est bâtie ici (h = déjà du HTML) ; la ligne n'existe pas quand il n'y a rien à dire
    const hhmmss = at => {
      const x = new Date(at);
      return isNaN(x) ? '' : [x.getHours(), x.getMinutes(), x.getSeconds()].map(n => String(n).padStart(2, '0')).join(':');
    };
    const fails = (Array.isArray(pg.writeFailures) ? pg.writeFailures : []).slice(-10);
    const unread = (Array.isArray(reads) ? reads : []).slice(-10);
    // ses lignes sont posées plus bas, par textContent (le texte d'une erreur peut citer ce qui a été lu)
    if (unread.length) rows.push(['readFailures', '', true]);
    if (fails.length) rows.push(['writeFailures', fails.map(f => `<span class="f-entry" data-wf>${[hhmmss(f?.at), String(f?.head ?? '').slice(0, 80), String(f?.raw ?? '').slice(0, 200), String(f?.file ?? '').slice(0, 120)].filter(Boolean).map(x => esc(x)).join(' · ')}</span>`).join(''), true]);
    dl.innerHTML = rows.map(([k, v, html]) => `<dt data-dg="${k}">${esc(t(T.dg[k]))}</dt><dd data-dg="${k}">${html ? v : esc(raw(v))}</dd>`).join('');
    if (readErr) dl.querySelector('dd[data-dg="lastReadError"]').textContent = readErr;
    const box = dl.querySelector('dd[data-dg="readFailures"]');
    unread.forEach(f => {
      const line = document.createElement('span');
      line.className = 'f-entry';
      line.dataset.rf = '';
      const cut = (v, n) => String(v ?? '').slice(0, n);
      line.textContent = [hhmmss(f?.at), cut(f?.head, 80), cut(f?.raw, 200), cut(f?.file, 120)].filter(Boolean).join(' · ');
      box?.append(line);
    });
  }

  /** L'heure d'une vérification, à la minute, à l'écriture de la langue : « 14 h 32 » (« 05 h 57 », deux chiffres) en français, « 14:32 » ailleurs ; jamais de secondes. */
  const hourOf = (at, t) => FrameDayText.time(at, t);
  /** La ligne « Version … » de À propos (SOG-0876) : UNE ligne — la version, la pastille d'état, l'heure de la dernière vérification, « Vérifier maintenant » (éteint pendant la
   *  vérification : un geste lancé ne se relance pas) ; quand une version est prête, le geste de la note « Nouvelle version » prend la même place, avec ses mots ; au niveau 3 seulement,
   *  « Recharger l'application » et sa ligne. */
  function updateHtml(env, ver) {
    const {
      t,
      c
    } = env;
    const s = c.updateState?.() || {
        state: 'current',
        checking: false,
        at: 0
      },
      lvl = c.level?.() || 2,
      word = s.checking ? T.updChecking : s.state === 'ready' ? T.updReady : s.state === 'offline' ? T.updOffline : T.updCurrent,
      at = s.at ? `<span class="f-muted" data-update-at>${esc(t(T.updAt, { h: hourOf(s.at, t) }))}</span>` : '',
      btn = s.state === 'ready' && !s.checking ? `<button type="button" class="primary" data-act="updReload">${esc(t(T.updReload))}</button>` :
      `<button type="button" data-act="updCheck"${s.checking ? ' disabled aria-busy="true"' : ''}>${esc(t(T.updCheck))}</button>`,
      note = s.state === 'ready' ? `<p class="f-muted" data-update-note>${esc(t(T.updReadyNote))}</p>` : '',
      app = lvl >= 3 && s.state !== 'ready' ? `<div data-update-app><p class="f-row"><button type="button" data-act="updReloadApp">${esc(t(T.updReloadApp))}</button></p><p class="f-muted">${esc(t(T.updReloadAppLine))}</p></div>` : '';
    return `<div data-update-row data-state="${s.checking ? 'checking' : s.state}"><p class="f-row f-upd" data-update>${ver}<span class="f-upd-state" data-update-state>${esc(t(word))}</span>${at}${btn}</p>${note}${app}</div>`;
  }
  /** Carte À propos : liens vers l'aide et la feuille de route, puis le diagnostic replié et « Copier ». */
  function aboutHtml(env) {
    const {
      t,
      c
    } = env;
    // la version et sa date en tête (ctx.version(), le cadre : statut du lanceur ou version.json du site ; null : rien), puis la licence,
    // la feuille de route, et le dépôt du code et le signalement quand le cadre donne son adresse (web) ; l'aide n'a qu'une porte, le « ? »
    const v = c.version?.() || null,
      web = /^https:\/\/[\w.-]+\/[\w./-]+$/.test(v?.web || '') ? v.web : '',
      issues = web ? `${web}/${window.SogConfig?.providerOf?.(`${web}.git`).provider === 'github' ? 'issues/new' : '-/issues/new'}` : '',
      vs = versionShown(v?.version),
      ver = vs ? `<b data-version>${esc(v.date ? t(T.aboutVersion, { v: vs, d: FrameDayText(v.date, t) }) : t(T.aboutVersionNoDate, { v: vs }))}</b>` : '',
      code = web ? `<p><a href="${esc(web)}" target="_blank" rel="noopener" data-code>${esc(t(T.aboutCode))}</a> · <a href="${esc(issues)}" target="_blank" rel="noopener" data-report>${esc(t(T.aboutReport))}</a></p>` : '';
    // « Présentation de Pilote » : le lien du site publié (frame/lib/presentation_link.js : la fonction et la constante sont celles du cadre, la même ligne que le menu « ? »), dans le MÊME onglet ; là où la
    // présentation n'est pas joignable (sous un lanceur, hors du site publié) l'entrée n'existe pas : ni lien, ni ligne éteinte. Pas de logo dans l'appli (« les logos, pour le footer », l'auteur) : suspendu jusqu'à la décision de l'ergonome.
    const FP = window.FramePresentation,
      where = {
        root: c.root,
        launcher: !!c.launcherInfo?.(),
        protocol: location.protocol
      },
      pres = FP?.reachable?.(where) ? FP.href(where) : '',
      presentation = pres ? `<p class="f-row" data-presentation-row><a href="${esc(pres)}" data-presentation>${esc(t(FP.LABEL))}</a></p>` : '';
    const prof = c.profiler?.(),
      profile = !prof ? '' : `<p class="f-row" data-profiler><label><input type="checkbox" data-act="profiler"${prof.state === 'unavailable' ? ' disabled' : ''}${prof.state === 'off' ? '' : prof.state === 'unavailable' ? '' : ' checked'}> ${esc(t(T.profLabel))}</label></p><p class="f-muted" data-profiler-hint>${esc(t(prof.state === 'unavailable' ? T.profUnavailable : T.profHint))}</p>`;
    return `<div class="f-card" data-card="about"><h2>${esc(t(T.about))}</h2>${updateHtml(env, ver)}${presentation}<p><a href="#help?d=licence" data-licence>${esc(t(T.aboutLicence))}</a></p>${code}${document.querySelector('meta[name="sog-absent"][content~="roadmap"]') ? '' : `<p><a href="#roadmap">${esc(t(T.aboutRoadmap))}</a></p>`}
      <details data-diagbox><summary>${esc(t(T.diag))}</summary><dl class="f-dl" data-diag></dl><p class="f-muted">${esc(t(T.diagHint))}</p>${profile}<div class="f-row"><button type="button" data-act="copy">${esc(t(T.copy))}</button></div></details></div>`;
  }
  /** La version montrée : « 6.0.0-alpha.6 », « 6.0.0-alpha.6+8e5d2fd » ou « 6.0.0-alpha.2-25-g1a2b3c4 » (une version, avec la distance et le SHA d'un `git describe`) passent telles quelles ; un SHA nu
   *  est montré court ; TOUTE autre chaîne (un `git describe` qui a pris une étiquette de sauvegarde ou une branche : « backup/v3-…-g8e5d2fd ») est réduite à son SHA court, ou à rien : jamais le nom d'une
   *  branche ni d'une étiquette interne (le lanceur le dit à la source ; ce filet tient si une autre route redonne une étiquette). */
  const VERSION = /^v?\d+\.\d+\.\d+(?:-[0-9A-Za-z.]+)?(?:\+[0-9a-f]{7,12})?(?:-\d+-g[0-9a-f]{7,40})?$/;
  const versionShown = raw => {
    const s = String(raw ?? '').trim();
    if (VERSION.test(s)) return s;
    const sha = s.match(/^([0-9a-f]{7,40})$/) || s.match(/-g([0-9a-f]{7,40})$/);

    return sha ? sha[1].slice(0, 7) : '';
  };
  /** Diagnostic du cadre : lignes lisibles et JSON complet (env.diagJson) ; est : estimation du stockage, déjà lue. */
  async function live(env, est) {
    const {
      view,
      c,
      t,
      gh
    } = env;
    // l'état de la version change (vérification lancée ou finie, nouvelle version prête, hors ligne) : la ligne est redessinée, seulement si elle change ; l'écouteur part avec l'écran
    const onUpd = () => {
      const row = view.querySelector('[data-update-row]');
      if (!row?.isConnected) return window.removeEventListener('frame-update-state', onUpd);
      const v = row.querySelector('[data-version]')?.outerHTML || '',
        html = updateHtml(env, v),
        tmp = document.createElement('div');
      tmp.innerHTML = html;
      const next = tmp.firstElementChild;
      if (next.outerHTML !== row.outerHTML) row.replaceWith(next);
    };
    window.addEventListener('frame-update-state', onUpd);
    // le moteur de route : une lecture du poste au lanceur (le champ routeEngine), lancée avec celle du cadre (sans lanceur, ou un plus ancien : null, pas de ligne)
    const engRead = setup('workstation').then(w => w?.routeEngine ?? null, () => null);
    const dg = c.diagnostic ? await c.diagnostic().catch(e => ({
      error: e?.message || String(e)
    })) : {};
    env.diagJson = JSON.stringify(scrub({
      at: now(),
      app: 'pilot',
      ...dg,
      lastReadError: readErrorText(dg.lastReadError, t) || null, // « Copier » met ce que la ligne montre
      readFailures: c.readFailures?.() || [], // SOG-0828 : « Copier » les emporte ; diagnostic() ne les porte pas
      usages: c.usages(),
      launcher: c.launcher(),
      github: gh ? {
        repo: gh.repo,
        branch: gh.branch
      } : null,
      storage: est ? {
        usage: est.usage,
        quota: est.quota,
        persisted: await navigator.storage?.persisted?.().catch(() => null) ??
          null // le navigateur a-t-il promis de ne pas effacer
      } : null,
      online: navigator.onLine,
      agent: navigator.userAgent
    }, c.launcher()?.host || dg.page?.launcher?.host), null, 1);
    paintDiag(view.querySelector('[data-diag]'), dg, t, c.readFailures?.() || [], await engRead);
  }
  /** Actions : copier le diagnostic ; l'ouvrir depuis la carte Administration. */
  async function run(env, act, b, e) {
    const {
      view,
      c,
      t
    } = env;
    if (act === 'updCheck') return void c.checkUpdate?.();
    if (act === 'updReload' || act === 'updReloadApp') {
      b.disabled = true; // un rechargement lancé ne se relance pas
      return void c.reloadNewVersion?.();
    }
    if (act === 'copy') {
      const how = await copy(env.diagJson, {
        near: b.closest('.f-row')
      });
      c.notify(t(how === 'shown' ? T.copyShown : T.copied), how === 'shown' ? 'warn' : 'ok');
    }
    if (act === 'profiler') c.setProfiler?.(!!b
      .checked); // l'interrupteur : localStorage de CE navigateur, rien d'écrit dans les données
    if (act === 'diagOpen') {
      e.preventDefault(); // bouton de la carte Administration : le diagnostic replié de la carte À propos, ouvert
      const d = view.querySelector('[data-diagbox]');
      if (d) d.open = true;
      d?.closest('details.f-group')?.setAttribute('open', ''); // son groupe (Aide) ouvert aussi
      return d?.scrollIntoView({
        block: 'start'
      });
    }
  }

  (window.SogSettingsParts ||= {}).diagnostic = {
    acts: ['copy', 'diagOpen', 'profiler', 'updCheck', 'updReload', 'updReloadApp'],
    aboutHtml,
    live,
    run,
    scrub // le filtre de « Copier » (le cas K2531 l'appelle sur des formes que la page n'atteint pas)
  };
})();
