(() => {
  'use strict';
  // V3 — Réglages, la carte Synchronisation comme synthèse (frame/settings/SPEC.md § 3, point 7 ; l'utilisateur, 1er nov. 2026 : « je ne sais pas
  // quelles fiches appareil sont synchro et lesquelles ne le sont pas, pas plus que les missions »). Aucun écran de plus : la carte existante.
  //   · la TÊTE : une ligne, un compte par sorte (fiches d'appareils, missions, vols, flotte ; « Autres » seulement s'il n'est pas nul) ;
  //   · par sorte, une liste repliée des éléments qui attendent : titre lisible (meta.titleOf du module qui possède la sorte), date, raison
  //     de l'erreur qui retient la file, suppression dite ; avec un lanceur, « modifié ici » (pas encore commité) et « à envoyer » (commits à
  //     pousser) ; sept éléments visibles au plus en tout, « … et n de plus » pour le reste.
  // Les LECTURES (une seule fois, ici) :
  //   · sans lanceur : FrameData.pendingList() → [{ path, module, at, deletion, error }], jamais le texte ;
  //   · avec un lanceur : GET /__setup/sync-status → changed et toPush (noms seuls, 200 au plus) avec changedTotal et toPushTotal ;
  //   · le titre : la valeur de la copie de l'appareil (lecture du cache de l'appareil, jamais le réseau) passée à meta.titleOf(path, value) du module qui possède la
  //     sorte ; nul ou en échec : le chemin.
  // Le MÊME relevé sert aux modules (la marque « non synchronisé » d'une fiche ou d'une mission) : SogSyncSummary.marks(lecteurs).
  // Règle de sécurité (audit 157) : data/ est écrit par n'importe quel pilote. Tout texte lu (titre d'un module, chemin, erreur) passe par esc,
  // un chemin est un texte, jamais un lien ; les nombres sont bornés ; les clés d'une réponse du lanceur sont lues avec Object.hasOwn.
  const {
    ROOT,
    esc,
    T,
    setup,
    size
  } = window.SogSettingsKit;
  Object.assign(T, {
    // les sortes d'élément (le préfixe du chemin) : fiches d'appareils, missions, vols, flotte, le reste
    kind: {
      sheets: ['Fiches d’aéronefs', 'Aircraft sheets', 'Flugzeug-Datenblätter', 'Fichas de aeronaves'],
      missions: ['Missions', 'Missions', 'Missionen', 'Misiones'],
      flights: ['Vols', 'Flights', 'Flüge', 'Vuelos'],
      fleet: ['Flotte', 'Fleet', 'Flotte', 'Flota'],
      other: ['Autres', 'Other', 'Weitere', 'Otros']
    },
    sendAll: ['Tout envoyer', 'Send everything', 'Alles senden', 'Enviar todo'],
    // SOG-0911 : la carte dit ce que chaque étape fait. Avec un lanceur sans échange (ou sans dépôt), le bouton écrit sur le poste, il n'envoie rien ; sans lanceur (jeton) l'envoi au dépôt est le geste
    writeAll: ['Écrire sur le poste', 'Write to the workstation', 'Auf den Rechner schreiben', 'Escribir en el equipo'],
    hintLocal: [
      'Automatique au démarrage et toutes les 10 minutes ; vos modifications sont écrites ensemble sur le poste, en une fois.',
      'Automatic at start and every 10 minutes; your changes are written together to the workstation, all at once.',
      'Automatisch beim Start und alle 10 Minuten; Ihre Änderungen werden zusammen auf den Rechner geschrieben, in einem Zug.',
      'Automática al inicio y cada 10 minutos; sus cambios se escriben juntos en el equipo, de una vez.'
    ],
    deviceWriteNone: ['Cet appareil : rien à écrire sur le poste.', 'This device: nothing to write to the workstation.',
      'Dieses Gerät: nichts auf den Rechner zu schreiben.', 'Este dispositivo: nada que escribir en el equipo.'
    ],
    deviceWriteSome: ['Cet appareil, à écrire sur le poste', 'This device, to write to the workstation',
      'Dieses Gerät, auf den Rechner zu schreiben',
      'Este dispositivo, por escribir en el equipo'
    ],
    // I142 : un appareil sans lanceur ni dépôt (rien n'est envoyé nulle part) : les mots de l'écran d'état (« rien à synchroniser »), jamais « à envoyer au dépôt »
    deviceKeptNone: ['Cet appareil : rien à synchroniser.', 'This device: nothing to synchronise.',
      'Dieses Gerät: nichts zu synchronisieren.',
      'Este dispositivo: nada que sincronizar.'
    ],
    deviceKeptSome: ['Sur cet appareil seulement', 'On this device only', 'Nur auf diesem Gerät', 'Solo en este dispositivo'],
    noGesture: ['', '', '',
      ''
    ], // un appareil sans dépôt n'offre aucun geste d'envoi : ni bouton, ni phrase du bas, ni « dernier envoi »
    deviceSendNone: ['Cet appareil : rien à envoyer au dépôt.', 'This device: nothing to send to the repository.',
      'Dieses Gerät: nichts an das Repository zu senden.', 'Este dispositivo: nada que enviar al repositorio.'
    ],
    deviceSendSome: ['Cet appareil, à envoyer au dépôt', 'This device, to send to the repository',
      'Dieses Gerät, ans Repository zu senden',
      'Este dispositivo, por enviar al repositorio'
    ],
    // SOG-0911 : un échange avec le dépôt qui échoue, dit par sa CAUSE (le code que le lanceur donne, tools/data_sync.py) et l'étape où il s'est arrêté ; le message brut du lanceur n'est ni gardé ni montré
    exchFailed: ['L’envoi au dépôt a échoué : {c}{s}.', 'Sending to the repository failed: {c}{s}.',
      'Das Senden an das Repository ist fehlgeschlagen: {c}{s}.',
      'El envío al repositorio falló: {c}{s}.'
    ],
    exchStepAt: ['étape {s}', 'step {s}', 'Schritt {s}', 'paso {s}'],
    exchCause: {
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
        'das Repository dieses Rechners ist belegt: eine Zusammenführung oder eine Sperre läuft',
        'el repositorio de este equipo está ocupado: una fusión o un bloqueo en curso'
      ],
      timeout: ['le dépôt n’a pas répondu à temps', 'the repository did not answer in time',
        'das Repository hat nicht rechtzeitig geantwortet', 'el repositorio no respondió a tiempo'
      ],
      'launcher-error': ['le lanceur a rencontré une erreur', 'the launcher met an error',
        'der Starter ist auf einen Fehler gestoßen', 'el lanzador encontró un error'
      ],
      other: ['cause inconnue', 'unknown cause', 'Ursache unbekannt', 'causa desconocida']
    },
    lastWrite: ['Dernière écriture sur le poste', 'Last write to the workstation', 'Letztes Schreiben auf den Rechner',
      'Última escritura en el equipo'
    ],
    lastSend: ['Dernier envoi au dépôt', 'Last send to the repository', 'Letzter Versand an das Repository',
      'Último envío al repositorio'
    ],
    // UNE source : frame/lib/need_words.js (le cadre, les Réglages et les modules la lisent)
    syncNeedTrigram: window.FrameNeedWords.TRIGRAM,
    // avec un lanceur : ce que le dépôt de data/ attend
    // ce qui vient de partir (FrameData.lastPushed, SOG-0029) : une ligne, la liste repliée dessous
    // le temps d'une synchronisation (SOG-0149 : data_sync.run, timings de data/local/sync.json)
    tmLast: ['Dernière synchronisation', 'Last synchronisation', 'Letzte Synchronisation', 'Última sincronización'],
    tmLongest: ['La plus longue aujourd’hui', 'Longest today', 'Längste heute', 'La más larga hoy'],
    tmAt: ['à {t}', 'at {t}', 'um {t}', 'a las {t}'],
    tmSec: ['{n} s', '{n} s', '{n} s', '{n} s'],
    tmStep: {
      settle: ['mise au net', 'settle', 'Abgleich', 'ajuste'],
      commit: ['commit', 'commit', 'Commit', 'commit'],
      prepare: ['préparation', 'preparation', 'Vorbereitung', 'preparación'],
      receive: ['réception', 'receive', 'Empfang', 'recepción'],
      untrack: ['index', 'index', 'Index', 'índice'],
      push: ['envoi', 'push', 'Senden', 'envío']
    },
    tmGit: ['{n} commandes git ({s})', '{n} git commands ({s})', '{n} Git-Befehle ({s})', '{n} comandos git ({s})'],
    tmSent: ['{b} envoyés', '{b} sent', '{b} gesendet', '{b} enviados'],
    pushedAt: ['Parti à {t}', 'Sent at {t}', 'Gesendet um {t}', 'Enviado a las {t}'],
    pushedOn: ['Parti le {d}', 'Sent on {d}', 'Gesendet am {d}', 'Enviado el {d}'],
    pushedRefused: ['dont {n} refusé(s)', 'of which {n} refused', 'davon {n} abgelehnt', 'de ellos {n} rechazado(s)'],
    flagChanged: ['modifié ici', 'changed here', 'hier geändert', 'modificado aquí'],
    flagPush: ['à envoyer', 'to send', 'zu senden', 'para enviar']
  });

  /** Éléments visibles au plus, toutes sortes confondues (sept éléments au plus par écran). */
  const MAX_VISIBLE = 7;
  /** Chemins gardés par réponse du lanceur (il en rend 200 au plus), longueur d'un chemin, d'une erreur et d'un titre, nombre maximal compté. */
  const PATHS = 200,
    PATH_LEN = 300,
    ERR_LEN = 200,
    TITLE_LEN = 120,
    TOTAL_MAX = 1e6,
    PENDING_MAX = 1000;
  /** Les sortes, dans l'ordre de la tête ; « other » ferme la liste. */
  const KINDS = ['sheets', 'missions', 'flights', 'fleet', 'other'];
  /** Les modules dont meta.titleOf peut titrer un chemin : ceux de l'application montrée (ctx.modules) et ceux des autres applications, que le cadre ne donne pas aux Réglages. */
  const TITLE_MODULES = ['aircraft', 'fuel', 'missions'];
  /** Le fichier miroir des fiches : écrit par aerodb avec chaque fiche (registry.js put), jamais titré par le module Appareils. */
  const SHEETS_MIRROR = 'planner/flight_performance_database_merged.fpdb.json';
  /** Son titre dans les quatre langues : le chemin seul ne dirait pas que c'est la copie de la fiche qui vient d'être enregistrée. */
  const MIRROR_TITLE = ['Base des fiches (copie des fiches enregistrées)', 'Sheets database (copy of the saved sheets)',
    'Datenblatt-Datenbank (Kopie der gespeicherten Datenblätter)', 'Base de fichas (copia de las fichas guardadas)'
  ];

  /** La sorte d'un chemin du dépôt : fiches d'appareils (aircraft/sheets/), missions (missions/), vols (pilot/<TRI>/), flotte (airline/fleet.json), sinon « other ». */
  function kindOf(path) {
    const p = String(path ?? '');
    // le miroir des fiches (aerodb l'écrit à chaque fiche enregistrée) compte avec elles, nommé par MIRROR_TITLE
    if (p.startsWith('aircraft/sheets/') || p === SHEETS_MIRROR) return 'sheets';
    if (p.startsWith('missions/')) return 'missions';
    if (/^pilot\/[^/]+\//.test(p)) return 'flights';
    return p === 'airline/fleet.json' ? 'fleet' : 'other';
  }
  /** Fichiers de lastPushed lus au plus (la couche en garde 200 au plus). */
  const PUSHED_MAX = 200;
  /** Ce que FrameData.lastPushed() rend, borné : { at (ISO ou ''), items: [{ path, ok, result, kind }] }, les refus d'abord (leur raison doit se voir parmi les sept), un chemin une fois ;
   *  une entrée sans chemin est écartée ; une couche sans lastPushed ou en échec : rien. */
  function pushedItems(list) {
    const items = [],
      seen = new Set();
    let at = '';
    for (const p of (Array.isArray(list) ? list : []).slice(0, PUSHED_MAX)) {
      const path = str(p?.path, PATH_LEN);
      if (!path || seen.has(path)) continue;
      seen.add(path);
      const result = str(p?.result, ERR_LEN) || '?';
      if (!at && Number.isFinite(Date.parse(str(p?.at, 40)))) at = str(p.at, 40);
      items.push({
        path,
        ok: result === 'ok',
        result,
        kind: kindOf(path)
      });
    }
    return {
      at,
      items: [...items.filter(i => !i.ok), ...items.filter(i => i.ok)]
    };
  }
  /** Un texte borné, sinon ''. */
  const str = (v, n) => typeof v === 'string' ? v.slice(0, n) : '';
  /** Un nombre entier entre 0 et TOTAL_MAX, sinon 0. */
  const bounded = v => Number.isFinite(v) ? Math.min(TOTAL_MAX, Math.max(0, Math.trunc(v))) : 0;
  /** Les éléments de FrameData.pendingList() : [{ path, at, deletion, error }], un chemin une seule fois, les plus récents d'abord comme rendus ; une entrée sans chemin est écartée. */
  function pendingItems(list) {
    const out = [],
      seen = new Set();
    for (const p of (Array.isArray(list) ? list : []).slice(0, PENDING_MAX)) {
      const path = str(p?.path, PATH_LEN);
      if (!path || seen.has(path)) continue;
      seen.add(path);
      out.push({
        path,
        kind: kindOf(path),
        state: 'pending',
        at: str(p.at, 40),
        deletion: p.deletion === true,
        error: str(p.error, ERR_LEN),
        flags: []
      });
    }
    return out;
  }
  /** Réunit les écritures en attente de l'appareil et, avec un lanceur, l'état de data/ (`status` : la réponse de sync-status, ou null) : { items, unlisted } ; un chemin n'est compté qu'une fois
   *  (l'attente de l'appareil d'abord, puis « modifié ici », puis « à envoyer » ; les autres états qu'il a s'ajoutent à ses `flags`) ; unlisted : les chemins que le lanceur a comptés sans les nommer
   *  (changedTotal et toPushTotal au-delà de ses 200 noms). */
  function merge(pending, status) {
    const items = pendingItems(pending),
      by = new Map(items.map(i => [i.path, i])),
      s = status && typeof status === 'object' ? status : {};
    let unlisted = 0;
    for (const [key, state, totalKey] of [
        ['changed', 'changed', 'changedTotal'],
        ['toPush', 'toPush', 'toPushTotal']
      ]) {
      const raw = Object.hasOwn(s, key) && Array.isArray(s[key]) ? s[key] : [],
        names = raw.slice(0, PATHS).map(p => str(p, PATH_LEN)).filter(Boolean);
      unlisted += Math.max(0, (Object.hasOwn(s, totalKey) ? bounded(s[totalKey]) : names.length) - names.length);
      for (const path of names) {
        const had = by.get(path);
        if (had) {
          if (!had.flags.includes(state)) had.flags.push(state);
          continue;
        }
        const it = {
          path,
          kind: kindOf(path),
          state,
          at: '',
          deletion: false,
          error: '',
          flags: []
        };
        by.set(path, it);
        items.push(it);
      }
    }
    return {
      items,
      unlisted
    };
  }
  /** Les comptes par sorte : { sheets, missions, flights, fleet, other } ; les chemins que le lanceur n'a pas nommés vont à « other ». */
  function counts(items, unlisted = 0) {
    const out = Object.fromEntries(KINDS.map(k => [k, 0]));
    for (const i of items) out[i.kind]++;
    out.other += bounded(unlisted);
    return out;
  }
  /** Ce qui se montre : par sorte non vide, ses `shown` premiers éléments, `more` le reste ; `max` éléments au plus en tout (le même budget pour toutes les sortes, dans l'ordre de la tête). */
  function plan(items, max = MAX_VISIBLE) {
    let budget = max;
    const out = [];
    for (const kind of KINDS) {
      const list = items.filter(i => i.kind === kind);
      if (!list.length) continue;
      const shown = list.slice(0, budget);
      budget -= shown.length;
      out.push({
        kind,
        total: list.length,
        shown,
        more: list.length - shown.length
      });
    }
    return out;
  }
  /** Le relevé : { items, unlisted } d'après les deux lecteurs (`pending` : FrameData.pendingList ; `status` : la lecture de sync-status, ou rien sans lanceur) ; une lecture qui échoue compte pour vide. */
  async function read({
    pending,
    status
  }) {
    const [p, s] = await Promise.all([
      Promise.resolve().then(() => pending?.()).catch(() => []),
      Promise.resolve().then(() => status?.()).catch(() => null)
    ]);
    return merge(p, s);
  }
  /** Pour les modules (la marque « non synchronisé » d'une fiche, d'une mission) : le relevé en table chemin → { state, deletion, error, flags }, par les mêmes lecteurs. */
  async function marks(readers) {
    const {
      items
    } = await read(readers || {});
    return new Map(items.map(i => [i.path, {
      state: i.state,
      deletion: i.deletion,
      error: i.error,
      flags: [...i.flags]
    }]));
  }

  const metaCache = new Map(); // identifiant de module → promesse de son meta (ou null)
  /** Le meta d'un module (son meta.js, déjà chargé par le cadre pour son niveau : SOG-0728, jamais le module.js et son graphe d'imports), ou null s'il ne se charge pas. */
  function metaOf(id) {
    if (!metaCache.has(id)) metaCache.set(id, import(new URL(`modules/${id}/meta.js`, ROOT).href).then(m => m?.meta || null, () => null));
    return metaCache.get(id);
  }
  /** Les meta des modules qui peuvent titrer un chemin : ceux de l'application (`mods`, ctx.modules) et TITLE_MODULES, ceux qui ont un titleOf. */
  async function titlers(mods) {
    const ids = [...new Set([...(Array.isArray(mods) ? mods.map(m => m?.id) : []), ...TITLE_MODULES])].filter(id => typeof id ===
      'string' && /^[a-z0-9_-]+$/.test(id));
    return (await Promise.all(ids.map(metaOf))).filter(m => typeof m?.titleOf === 'function');
  }
  /** La valeur de la copie de l'appareil d'un élément (jamais le réseau) : l'écriture en attente ou le cache ; rien pour une suppression, ni pour un fichier que l'appareil n'a pas. */
  async function valueOf(FD, it) {
    if (it.deletion) return null;
    try {
      if (it.state !== 'pending' && !(await FD.cached(it.path)).some(x => x.path === it.path)) return null;
      return (await FD.adapter({}).read(it.path))?.value ??
        null; // un lecteur sans déclaration : ni lecture ni écriture propres au cadre
    } catch {
      return null;
    }
  }
  /** Le titre lisible d'un élément dans la langue (`t`) : le premier titleOf qui en donne un ; null (le chemin s'affiche) si aucun ne répond, répond mal ou échoue. */
  async function titleOf(metas, FD, it, t) {
    if (it.path === SHEETS_MIRROR) return str(t(MIRROR_TITLE), TITLE_LEN).trim() ||
      null; // le miroir : son titre à lui, jamais lu du réseau
    let value;
    try {
      value = await valueOf(FD, it);
    } catch {
      value = null;
    }
    for (const m of metas) {
      try {
        const row = m.titleOf(it.path, value);
        const s = Array.isArray(row) ? str(t(row), TITLE_LEN).trim() : '';
        if (s) return s;
      } catch {
        /* un module qui échoue : le chemin */
      }
    }
    return null;
  }

  const lastRead = new WeakMap(); // vue → { at, p } : la dernière lecture de sync-status (au plus une toutes les 5 s)
  const tokens = new WeakMap(); // vue → numéro du dernier dessin (un dessin lent ne recouvre pas un plus récent)
  /** L'état de data/ d'un poste avec lanceur (GET sync-status, relevé refait), lu au plus une fois toutes les 5 s, jamais pendant une synchronisation et aussitôt à sa fin ; les dessins qui se suivent partagent la lecture en cours
   *  (la même promesse) ; null sans lanceur ou sans réponse. */
  function launcherStatus(env, s) {
    if (!env.L) return Promise.resolve(null);
    const k = lastRead.get(env.view) || {
        at: 0,
        p: null,
        syncing: false
      },
      was = k.syncing; // la fin d'une synchronisation relit tout de suite : la liste ne garde pas ce qui vient de partir
    k.syncing = !!s?.syncing;
    if (!k.p || !k.syncing && (was || Date.now() - k.at > 5000)) {
      k.at = Date.now();
      k.p = setup('sync-status?fresh=1').catch(() => null);
      lastRead.set(env.view, k);
    }
    return k.p;
  }
  // ---------------------------------------------------------------- le temps d'une synchronisation (SOG-0149)
  const STEPS = ['settle', 'commit', 'prepare', 'receive', 'untrack', 'push'],
    TM_FILE = 'device/sync_timings.json'; // la plus longue du jour, gardée sur l'appareil (le lanceur ne garde que la dernière)
  const ms = v => Number.isFinite(v) && v >= 0 ? Math.min(Math.round(v), 36e5 * 24) : null;
  /** Les temps d'un passage (`last` de sync-status) lus comme une entrée non fiable : { at (ISO), totalMs, steps: { étape: ms }, gitCalls, gitMs, sentBytes } ; null sans temps lisibles. Que des nombres, jamais un chemin. */
  function timingsOf(last) {
    const tm = last && typeof last === 'object' && last.timings && typeof last.timings === 'object' ? last.timings : null,
      total = ms(tm?.totalMs);
    if (!tm || total === null) return null;
    const steps = {};
    for (const k of STEPS) {
      const v = tm.steps && typeof tm.steps === 'object' && Object.hasOwn(tm.steps, k) ? ms(tm.steps[k]) : null;
      if (v !== null) steps[k] = v;
    }
    return {
      at: typeof last.at === 'string' && /^\d{4}-\d{2}-\d{2}T/.test(last.at) ? last.at.slice(0, 24) : '',
      totalMs: total,
      steps,
      gitCalls: Number.isInteger(tm.gitCalls) && tm.gitCalls >= 0 ? Math.min(tm.gitCalls, 1e6) : null,
      gitMs: ms(tm.gitMs),
      sentBytes: Number.isFinite(tm.sentBytes) && tm.sentBytes >= 0 ? Math.min(tm.sentBytes, 1e12) : null
    };
  }
  /** Des millisecondes en secondes dites dans la langue : « 4,2 s » (une décimale sous 10 s, entières au-delà). */
  const secText = (t, v) => t(T.tmSec, {
    n: (v / 1000).toLocaleString(document.documentElement.lang || undefined, {
      maximumFractionDigits: v < 10000 ? 1 : 0
    })
  });
  /** La ligne d'un passage : « 4,2 s — commit 0,3 s · réception 1,1 s · envoi 2,6 s · 12 commandes git (0,9 s) · 38 Kio envoyés (la taille : la fonction du cadre, kit.js size) ». */
  function timingText(env, tm) {
    const {
      t,
      c
    } = env;
    const parts = STEPS.filter(k => tm.steps[k] !== undefined && tm.steps[k] >= 50).map(k => `${t(T.tmStep[k])} ${secText(t, tm.steps[k])}`);
    if (tm.gitCalls !== null) parts.push(t(T.tmGit, {
      n: tm.gitCalls,
      s: secText(t, tm.gitMs ?? 0)
    }));
    if (tm.sentBytes) parts.push(t(T.tmSent, {
      b: size(tm.sentBytes, t, c.lang)
    }));
    return `${secText(t, tm.totalMs)}${parts.length ? ` — ${parts.join(' · ')}` : ''}`;
  }
  /** La plus longue synchronisation du jour : celle gardée sur l'appareil, remplacée si le passage lu est d'aujourd'hui et plus long (ou si le jour a changé) ; la valeur à dire, ou null. Écriture silencieuse (un appareil sans stockage ne casse rien). */
  async function longestToday(env, tm) {
    const day = new Date().toISOString().slice(0, 10);
    let saved = null;
    try {
      const rec = await env.c.own.get(TM_FILE);
      saved = rec && rec.day === day ? timingsOf({
        at: rec.at,
        timings: rec
      }) : null;
    } catch {
      saved = null;
    }
    if (tm && tm.at.slice(0, 10) === day && (!saved || tm.totalMs > saved.totalMs)) {
      saved = tm;
      try {
        await env.c.own.put(TM_FILE, {
          day,
          at: tm.at,
          totalMs: tm.totalMs,
          steps: tm.steps,
          gitCalls: tm.gitCalls,
          gitMs: tm.gitMs,
          sentBytes: tm.sentBytes
        });
      } catch {
        /* rien à garder : la ligne se dit quand même */
      }
    }
    return saved;
  }
  /** Les deux lignes du temps : la dernière synchronisation et la plus longue d'aujourd'hui, en secondes ; vide sans lanceur ou sans temps. */
  async function timingsHtml(env, status) {
    const last = timingsOf(status?.last),
      longest = await longestToday(env, last);
    if (!last && !longest) return '';
    const {
      t,
      c
    } = env;
    const at = tm => tm.at ? ` (${t(T.tmAt, { t: c.time.fmtZ(tm.at) })})` : '';
    return `<dl class="f-dl" data-sync-timings>${last ? `<dt>${esc(t(T.tmLast))}</dt><dd data-tm="last">${esc(timingText(env, last))}${esc(at(last))}</dd>` : ''}${longest ? `<dt>${esc(t(T.tmLongest))}</dt><dd data-tm="longest">${esc(timingText(env, longest))}${esc(at(longest))}</dd>` : ''}</dl>`;
  }
  /** Le HTML d'un élément qui attend : suppression, titre (ou chemin en texte), date, état du dépôt, raison de l'erreur. Tout passe par esc. */
  function itemHtml(it, title, env) {
    const {
      t,
      c
    } = env;
    const day = new Date().toISOString().slice(0, 10),
      when = at => !at ? '' : String(at).slice(0, 10) === day ? c.time.fmtZ(at) : c.time.fmtDateZ(at),
      states = [it.state, ...it.flags].filter(s => s === 'changed' || s === 'toPush'),
      flags = [...new Set(states)].map(s => t(s === 'changed' ? T.flagChanged : T.flagPush));
    return `<li data-item="${esc(it.state)}" title="${esc(it.path)}">${it.deletion ? `<span aria-label="${esc(t(T.queueDel))}" title="${esc(t(T.queueDel))}">✕</span> ` : ''}${title ? `<span data-title>${esc(title)}</span>` : `<code>${esc(it.path)}</code>`}${when(it.at) ? ` <span class="f-muted" data-at>${esc(when(it.at))}</span>` : ''}${flags.map(f => ` <span class="f-muted" data-flag>${esc(f)}</span>`).join('')}${it.error ? ` <span class="f-warn" data-reason>${esc(it.error)}</span>` : ''}</li>`;
  }
  /** Le HTML de « ce qui vient de partir » : la ligne « Parti à 18:04 : Fiches d'appareils : 2 · Missions : 1 (dont 1 refusé) » et, repliée dessous, la liste (sept au plus, les refus
   *  d'abord avec leur raison, « … et n de plus »). `titles` : chemin → titre. Rien à dire : ''. Tout texte passe par esc. */
  function pushedHtml(env, pushed, titles, wasOpen) {
    const {
      t,
      c
    } = env;
    if (!pushed.items.length) return '';
    const n = Object.fromEntries(KINDS.map(k => [k, pushed.items.filter(i => i.kind === k).length])),
      refused = pushed.items.filter(i => !i.ok).length,
      day = new Date().toISOString().slice(0, 10),
      when = !pushed.at ? '' : pushed.at.slice(0, 10) === day ? t(T.pushedAt, {
        t: c.time.fmtZ(pushed.at)
      }) : t(T.pushedOn, {
        d: c.time.fmtDateZ(pushed.at)
      }),
      line = `${when ? `${when} : ` : ''}${KINDS.filter(k => n[k]).map(k => `${t(T.kind[k])} : ${n[k]}`).join(' · ')}${refused ? ` (${t(T.pushedRefused, { n: refused })})` : ''}`,
      shown = pushed.items.slice(0, MAX_VISIBLE),
      more = pushed.items.length - shown.length;
    return `<details data-pushed data-count="${pushed.items.length}" data-refused="${refused}"${wasOpen ? ' open' : ''}><summary>${esc(line)}</summary><ul class="f-queue">${shown.map(i => `<li data-pushed-item="${i.ok ? 'ok' : 'refused'}" title="${esc(i.path)}">${titles.get(i.path) ? `<span data-title>${esc(titles.get(i.path))}</span>` : `<code>${esc(i.path)}</code>`}${i.ok ? '' : ` <span class="f-warn" data-reason>${esc(i.result)}</span>`}</li>`).join('')}${more ? `<li class="f-muted" data-more>${esc(t(T.queueMore, { n: more }))}</li>` : ''}</ul></details>`;
  }
  /** Une écriture dans le DOM n'a lieu que si la valeur change (SOG-0359, règle commune) : le même HTML ne remplace rien (un champ pris ou un pli ouvert ne saute pas, rien ne clignote pendant une attente de limite). */
  function put(el, html) {
    if (el.__html === html) return;
    el.innerHTML = html;
    el.__html = html;
  }

  /** La phrase d'un échange en échec : { cause, step } → « L'envoi au dépôt a échoué : l'identifiant ou le jeton est refusé par le serveur (étape envoi). » ; une cause inconnue se dit « cause inconnue ». */
  function exchangeText(err, t) {
    const cause = T.exchCause[err?.cause] ? err.cause : 'other',
      step = T.tmStep[err?.step] ? ` (${t(T.exchStepAt).replace('{s}', t(T.tmStep[err.step]))})` : '';
    return t(T.exchFailed).replace('{c}', t(T.exchCause[cause])).replace('{s}', step);
  }
  /** Les mots de la carte selon sa forme (SOG-0911) : le bouton, la phrase du bas, le libellé de « Dernière … » du tableau, la tête « Cet appareil … », et si le bouton est éteint (sans trigramme, rien ne part). */
  function labels(env, late, status) {
    const form = window.FrameSyncLate.form(!!env.L?.data, !!env.exchange, late, window.FrameSyncLate.noDeposit(status)),
      send = form === 'direct' || form === 'exchange',
      id = env.c?.identity?.() || env.id;
    // sans dépôt (I142) : aucun geste (`gesture` faux, les textes du geste vides), les comptes disent « sur cet appareil seulement »
    if (form === 'nodeposit') return {
      form,
      gesture: false,
      btn: T.noGesture,
      hint: T.noGesture,
      last: T.noGesture,
      none: T.deviceKeptNone,
      some: T.deviceKeptSome,
      noTrigram: false
    };
    return {
      form,
      gesture: true,
      btn: send ? T.sendAll : T.writeAll,
      hint: send ? T.syncHint : T.hintLocal,
      last: form === 'direct' ? T.lastSend : T.lastWrite,
      none: form === 'direct' ? T.deviceSendNone : T.deviceWriteNone,
      some: form === 'direct' ? T.deviceSendSome : T.deviceWriteSome,
      noTrigram: !id?.trigram
    };
  }

  /** Dessine la tête (un compte par sorte) et les listes repliées de la carte Synchronisation d'après l'état du transport `s` (FD.status) ; la carte se montre si un échange est coché ou si quelque chose attend. */
  async function paint(env, s) {
    const {
      view,
      c,
      t,
      FD,
      mods,
      exchange
    } = env;
    const head = view.querySelector('[data-sync-head]'),
      box = view.querySelector('[data-queue]');
    if (!head || !box) return;
    const token = (tokens.get(view) || 0) + 1;
    tokens.set(view, token);
    const status = await launcherStatus(env, s),
      readAt = lastRead.get(view)
      ?.at, // l'heure de CETTE lecture (la même pendant 5 s) : la couche de données ne reprend pas une lecture plus ancienne que la dernière qu'elle a prise
      [{
        items,
        unlisted
      }, pushed] = await Promise.all([read({
        pending: () => FD.pendingList(),
        status: () => status
      }), Promise.resolve().then(() => typeof FD.lastPushed === 'function' ? FD.lastPushed() : []).then(pushedItems).catch(() =>
        pushedItems([]))]); // sans lastPushed (couche plus ancienne) : rien à dire
    if (tokens.get(view) !== token || !view.isConnected) return;
    const n = counts(items, unlisted),
      groups = plan(items),
      pushedShown = pushed.items.slice(0, MAX_VISIBLE),
      metas = groups.some(g => g.shown.length) || pushedShown.length ? await titlers(mods) : [],
      titled = new Map(),
      pushedTitles = new Map();
    await Promise.all([...groups.flatMap(g => g.shown).map(async it => titled.set(it, await titleOf(metas, FD, it, t))),
      ...pushedShown.map(async it => pushedTitles.set(it.path, await titleOf(metas, FD, it, t)))
    ]);
    if (tokens.get(view) !== token || !view.isConnected) return;
    const open = new Set([...box.querySelectorAll('details[open][data-kind-list]')].map(d => d.dataset.kindList));
    const card = box.closest('[data-card]');
    // la carte se montre aussi quand data/ est un dépôt avec un distant (la ligne « Dépôt » dit alors ce qui attend ou que l'envoi n'est pas activé)
    if (card) card.hidden = !exchange && !items.length && !unlisted && !pushed.items.length && !window.FrameSyncLate?.of(status, Date
      .now(), {
        exchange
      })?.remote;
    const tmBox = view.querySelector('[data-sync-timings-box]');
    if (tmBox) {
      const html = await timingsHtml(env, status);
      if (tokens.get(view) !== token || !view.isConnected) return;
      put(tmBox, html);
    }
    // SOG-0911 : « Dernier envoi réussi : … · n modifications en attente » : ce que le lanceur dit (sync-status) ; la même lecture donne le signal global (FrameData.noteSyncStatus)
    const lastEl = view.querySelector('[data-sync-last]'),
      late = window.FrameSyncLate?.of(status, Date.now(), {
        exchange
      });
    FD.noteSyncStatus?.(status, readAt);
    if (lastEl) {
      const flag = late?.stale || late?.behindStale ? 'yes' : 'no',
        link = window.FrameSyncLate.link(late, t);
      put(lastEl, late ? esc(window.FrameSyncLate.row(late, t)) + (link ? ` <a href="#settings?card=access" data-sync-enable>${esc(link)}</a>` : '') : '');
      if (lastEl.dataset.late !==
        flag) { // une écriture seulement si la valeur change : la teinte d'avertissement quand le signal est allumé, neutre sinon
        lastEl.dataset.late = flag;
        lastEl.className = flag === 'yes' ? 'f-warn' : 'f-muted';
      }
    }
    // les mots de la carte suivent sa forme (le bouton, la phrase du bas, le libellé du tableau) ; sans trigramme le bouton est éteint et sa cause est dite à côté de lui
    const lb = labels(env, late, s),
      btn = view.querySelector('[data-card="sync"] [data-act="sync"]'),
      hint = view.querySelector('[data-sync-hint]'),
      need = view.querySelector('[data-sync-need]');
    if (btn) {
      const label = t(lb.btn);
      if (btn.textContent !== label) btn.textContent = label;
      if (btn.disabled !== lb.noTrigram) btn.disabled = lb.noTrigram;
      if (btn.hidden !== !lb.gesture) btn.hidden = !lb.gesture; // sans dépôt : pas de bouton (I142)
    }
    if (hint && hint.textContent !== t(lb.hint)) hint.textContent = t(lb.hint);
    if (hint && hint.hidden !== !lb.gesture) hint.hidden = !lb.gesture;
    // A1d : l'envoi de ce poste est arrêté (des données d'usage personnel dans les modifications en attente) : la ligne d'état et le geste qui les retire, JAMAIS d'office ; ce poste seulement (le lanceur refuse un appareil relié)
    const gw = window.FrameGuardWords,
      heldBox = view.querySelector('[data-sync-stopped]'),
      shown = !!(heldBox && gw && s.guardPass?.code === 'guard-unpushed' && env.L?.data && !env.L.lan);
    if (heldBox) {
      if (shown) {
        const line = view.querySelector('[data-sync-stopped-line]'),
          act = view.querySelector('[data-act="syncUnsent"]');
        if (line.textContent !== gw.line(t)) line.textContent = gw.line(t);
        if (act.textContent !== gw.button(t)) act.textContent = gw.button(t);
        const nk = gw.noteKey(s.guardPass);
        if (gw.said.delete(nk)) window.SogFrame?.dismissNote?.(
          nk
        ); // la carte dit la phrase : la note qui la redisait (arrivée avant que la carte se dessine) s'en va, et sera redite ailleurs
      }
      if (heldBox.hidden !== !shown) heldBox.hidden = !shown;
    }
    if (need) {
      put(need, lb.noTrigram ? needLink(t) : '');
      if (need.hidden !== !lb.noTrigram) need.hidden = !lb.noTrigram;
    }
    const out = view.querySelector('[data-pushed-box]');
    if (out) {
      const wasOpen = !!out.querySelector('details[data-pushed][open]');
      put(out, pushedHtml(env, pushed, pushedTitles, wasOpen));
    }
    // « Cet appareil : rien à écrire sur le poste. » ou « Cet appareil, à écrire sur le poste : Vols : 1 » (les comptes non nuls seulement) ; « à envoyer au dépôt » sans lanceur
    const some = KINDS.filter(k => n[k]);
    put(head, some.length ? `<b>${esc(t(lb.some))}</b> : ${some.map(k => `<span data-kind="${k}" data-count="${n[k]}">${esc(t(T.kind[k]))} : ${n[k]}</span>`).join(' · ')}` : esc(t(lb.none)));
    put(box, groups.map(g => `<details data-kind-list="${g.kind}"${open.has(g.kind) ? ' open' : ''}><summary>${esc(t(T.kind[g.kind]))} (${g.total})</summary><ul class="f-queue">${g.shown.map(it => itemHtml(it, titled.get(it), env)).join('')}${g.more ? `<li class="f-muted" data-more>${esc(t(T.queueMore, { n: g.more }))}</li>` : ''}</ul></details>`).join(''));
  }

  /** La phrase « Indiquez votre trigramme : Réglages › Identité » : UNE source, lue par la carte de synchronisation et par les autres écrans des Réglages qui la disent (jamais recopiée). */
  const needTrigram = t => window.FrameNeedWords.trigramFor(t).text;
  /** La même phrase en lien vers l'écran où on règle le trigramme (le texte et l'adresse viennent du cadre, `frame/lib/need_words.js`). */
  const needLink = t => {
    const w = window.FrameNeedWords.trigramFor(t);
    return `<a href="${esc(w.href)}">${esc(w.text)}</a>`;
  };
  window.SogSyncSummary = Object.freeze({
    KINDS,
    MAX_VISIBLE,
    kindOf,
    pushedItems,
    merge,
    counts,
    plan,
    read,
    marks,
    labels,
    exchangeText,
    paint
  });
  (window.SogSettingsParts ||= {}).syncSummary = {
    paint
  };
})();
