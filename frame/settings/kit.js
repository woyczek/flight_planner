(() => {
  'use strict';
  // V3 — Réglages : aides partagées par les fichiers de l'écran (frame/settings/SPEC.md ; ordre de chargement :
  // INTEGRATION.md § 1, kit.js le premier) — racine de la suite, échappement, horodatage, textes communs
  // (window.SogSettingsT, que chaque fichier complète), appels au lanceur, copie, document de la compagnie, comparaison
  // d'adresses de dépôt, mode d'emploi du jeton en HTML.
  const ROOT = new URL('../../', document.currentScript.src).href; // racine de la suite (routes /__setup du lanceur)
  /** Échappement HTML d'un texte (attributs compris). */
  const esc = s => window.FrameEsc(s);
  /** Horodatage ISO de maintenant. */
  const now = () => new Date().toISOString();
  const T = window.SogSettingsT ||= {}; // textes [fr, en, de, es] de l'écran, complétés par chaque fichier

  // textes lus par plusieurs fichiers des Réglages, une ligne par sens (SPEC § 8) ; chaque fichier ajoute les siens
  Object.assign(T, {
    // le jeton GitLab dit ce qu'il est (§ 10.36) : « Rejoindre la compagnie » et la carte Accès
    tokenPersonal: ['Jeton personnel : il vaut pour tous vos projets ; préférez un jeton de projet demandé à l’administrateur.',
      'Personal token: it works for all your projects; prefer a project token asked from the administrator.',
      'Persönliches Token: Es gilt für alle Ihre Projekte; bevorzugen Sie ein Projekt-Token vom Administrator.',
      'Token personal: vale para todos sus proyectos; prefiera un token de proyecto pedido al administrador.'
    ],
    tokenContinue: ['Continuer quand même ?', 'Continue anyway?', 'Trotzdem fortfahren?', '¿Continuar de todos modos?'],
    tokenExpiry: ['Jeton sans expiration (ou à plus d’un an) : demandez-en un de 90 jours.',
      'Token without an expiry (or more than a year away): ask for one of 90 days.',
      'Token ohne Ablaufdatum (oder mit mehr als einem Jahr): Fordern Sie eines mit 90 Tagen an.',
      'Token sin caducidad (o a más de un año): pida uno de 90 días.'
    ],
    tokenScopes: ['Ce jeton a plus de droits que nécessaire ({s}) : demandez-en un limité à api.',
      'This token has more rights than needed ({s}): ask for one limited to api.',
      'Dieses Token hat mehr Rechte als nötig ({s}): Fordern Sie eines an, das auf api beschränkt ist.',
      'Este token tiene más derechos de los necesarios ({s}): pida uno limitado a api.'
    ],
    // de access.js
    access: ['Accès aux données', 'Data access', 'Datenzugang', 'Acceso a los datos'],
    // de settings.js
    save: ['Enregistrer', 'Save', 'Speichern', 'Guardar'],
    saved: ['Enregistré.', 'Saved.', 'Gespeichert.', 'Guardado.'],
    pair: ['{k} :', '{k}:', '{k}:', '{k}:'],
    ivao: ['Compte IVAO', 'IVAO account', 'IVAO-Konto', 'Cuenta IVAO'],
    ivaoVid: ['VID IVAO', 'IVAO VID', 'IVAO-VID', 'VID IVAO'], // le champ du numéro de compte (identité, Rejoindre)
    vatsim: ['CID VATSIM', 'VATSIM CID', 'VATSIM-CID', 'CID VATSIM'],
    badTrigram: ['Trigramme : 2 à 5 lettres ou chiffres.', 'Trigram: 2 to 5 letters or digits.',
      'Kürzel: 2 bis 5 Buchstaben oder Ziffern.',
      'Trigrama: de 2 a 5 letras o cifras.'
    ],
    levels: window.FrameLevelBlock.LEVELS, // les noms et les phrases des niveaux : frame/lib/level_block.js, une seule fois
    copyShown: ['Copie impossible ici : le texte est sélectionné, copiez-le vous-même.',
      'Cannot copy here: the text is selected, copy it yourself.',
      'Kopieren hier nicht möglich: Der Text ist markiert, kopieren Sie ihn selbst.',
      'No se puede copiar aquí: el texto está seleccionado, cópielo usted mismo.'
    ],
    providerUnknown: ['Fournisseur inconnu : github ou gitlab', 'Unknown provider: github or gitlab',
      'Unbekannter Anbieter: github oder gitlab', 'Proveedor desconocido: github o gitlab'
    ],
    cfgBadFile: ['Configuration illisible : rien n’est changé.', 'Unreadable configuration: nothing is changed.',
      'Unlesbare Konfiguration: Nichts wird geändert.',
      'Configuración ilegible: no se cambia nada.'
    ],
    test: ['Tester', 'Test', 'Testen', 'Probar'],
    testOffline: ['Hors ligne : impossible de tester maintenant.', 'Offline: cannot test now.', 'Offline: jetzt kein Test möglich.',
      'Sin conexión: imposible probar ahora.'
    ],
    zones: ['Bases aéronautiques', 'Aeronautical bases', 'Luftfahrtdaten', 'Bases aeronáuticas'],
    storage: ['Stockage du navigateur', 'Browser storage', 'Browser-Speicher', 'Almacenamiento del navegador'],
    erase: ['Effacer', 'Erase', 'Löschen', 'Borrar'],
    // de launcher.js
    lanConsole: ['code de console', 'console code', 'Konsolencode', 'código de consola'],
    lanDevices: ['Appareils appairés', 'Paired devices', 'Gekoppelte Geräte', 'Dispositivos vinculados'],
    providerTokens: ['Jetons des pilotes', 'Pilots’ tokens', 'Token der Piloten', 'Tokens de los pilotos'],
    // de diagnostic.js
    copy: ['Copier', 'Copy', 'Kopieren', 'Copiar'],
    // de admin.js
    cfgPilot: ['Trigramme du pilote', 'Pilot’s trigram', 'Kürzel des Piloten', 'Trigrama del piloto'],
    // de settings.js
    offlineData: ['Données hors ligne', 'Offline data', 'Offline-Daten', 'Datos sin conexión'],
    // de pilot_tokens.js
    used: ['dernier usage {d}', 'last used {d}', 'zuletzt genutzt {d}', 'último uso {d}'],
    // de devices.js
    expires: ['expire le {d}', 'expires on {d}', 'läuft ab am {d}', 'caduca el {d}'],
    revoke: ['Révoquer', 'Revoke', 'Widerrufen', 'Revocar']
  });

  // appels au lanceur : par le client du cadre (frame/lib/launcher.js, frame/INTEGRATION.md § 15), donné au premier
  // dessin de l'écran (bind) ; plus aucun fetch des Réglages vers le lanceur
  let request = null;
  /** Le client du cadre (contexte des Réglages : launcherRequest). */
  const bind = fn => void(request = typeof fn === 'function' ? fn : request);
  /** Appel d'une route du lanceur (/__setup/<route>) ; GET sans corps, POST avec ; son JSON, ou null en cas d'échec. */
  async function setup(route, body) {
    const r = request ? await request(route, body ? {
      json: body
    } : {}) : null;
    return r ? r.body : null;
  }

  /** Copie vers le presse-papiers, aussi hors contexte sûr (appareil appairé en http) : frame/lib/clipboard.js (module,
   *  chargé à la demande) — 'clipboard', 'exec' ou 'shown' (texte montré sélectionné dans box, ou après near). */
  async function copy(text, o = {}) {
    try {
      return await (await import(new URL('frame/lib/clipboard.js', ROOT).href)).copyText(text, o);
    } catch {
      return 'shown';
    }
  }

  /** Adresse de dépôt comparable (sans .git ni barre finale, hôte en minuscules). */
  const sameRepo = (a, b) => {
    /** Forme normalisée d'une adresse. */
    const n = u => String(u || '').trim().replace(/\/+$/, '').replace(/\.git$/, '').replace(/^(\w+:\/\/[^/]+)/, h => h.toLowerCase());
    return !!a && !!b && n(a) === n(b);
  };
  /** Une adresse de dépôt SANS la partie « utilisateur:jeton@ » qu'une adresse distante peut porter (https://user:token@hôte/…) : à passer avant TOUT affichage (texte, infobulle, valeur d'un champ). Limite : la partie s'arrête au premier « / », « ? » ou « # » ; un identifiant qui en contient un n'est pas retiré en entier (SOG-0926). */
  const shownRepo = u => String(u || '').replace(/^([a-z][a-z0-9+.-]*:\/\/)[^/?#]*@/i, '$1');
  /** Refus du lanceur parce qu'une fenêtre est déjà ouverte (champ confirm, sinon le texte du message) ? */
  const confirmOpen = r => !!r && !r.ok && (r.confirm === 'open' || /déjà ouverte|already open/i.test(r.message || ''));
  const AIRLINE = 'airline/settings.json';
  let airlineA = null;
  /** Document de la compagnie (airline/settings.json du dépôt des données) : lecture, et écriture par l'import. */
  const airlineDoc = FD => airlineA ||= FD.adapter({
    id: 'frame-settings-airline',
    reads: ['airline/'],
    writes: [AIRLINE]
  });
  /** Mode d'emploi reçu → HTML en texte seul : une ligne par paragraphe, adresses https en liens. */
  const howtoHtml = text => String(text).split(/\n+/).filter(Boolean).map(l => `<p>${esc(l).replace(/https:\/\/(?:[^\s<&]|&#38;)+[^\s<&.,;:)]/g, u => `<a href="${u}" target="_blank" rel="noopener">${u}</a>`)}</p>`).join('');

  /** Lien http(s) qui s'ouvre dans un nouvel onglet : l'adresse (ou son libellé) échappée, rel noopener. */
  const link = (u, label = u) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(label)}</a>`;
  /** Texte échappé dont les {nom} sont remplacés par les valeurs de v (déjà en HTML) ; un nom inconnu reste tel quel. */
  const fill = (text, v) => esc(text).replace(/\{(\w+)\}/g, (m, k) => v[k] ?? m);

  /** Ce que le jeton dit de lui (`whoami()` du transport GitLab : { bot, scopes, expiresAt }) en phrases d'avertissement, dans la langue de `t` : sans expiration ou à plus d'un an, des droits au-delà de ceux que le transport emploie
   *  (api, read_api, read_repository, write_repository). Le jeton personnel n'y est pas : chaque écran le dit à sa façon (une question à « Rejoindre », un avertissement à la carte Accès). */
  function tokenWarnings(t, who) {
    const out = [],
      day = Date.parse(who?.expiresAt || '');
    // l'échéance proche n'est PAS redite ici : la ligne du jeton de la carte la dit, une seule fois (SOG-0926)
    if (!who?.expiresAt || !(day - Date.now() <= 365 * 864e5)) out.push(t(T.tokenExpiry));
    const extra = Array.isArray(who?.scopes) ? who.scopes.filter(s => !['api', 'read_api', 'read_repository', 'write_repository']
      .includes(s)) : [];
    if (extra.length) out.push(t(T.tokenScopes, {
      s: extra.join(', ')
    }));
    return out;
  }

  // l'accord des textes (frame/lib/plural.js) : les marques « (s) (x) (en)… » d'un texte sont résolues par le nombre qui les précède (SOG : plus de « (s) » à l'écran) ;
  // `plReady` : la promesse du chargement du module (un écran asynchrone l'attend), `agreeT(t)` : le `t` du contexte qui accorde
  let PLM = null;
  const plReady = import(new URL('frame/lib/plural.js', ROOT).href).then(m => PLM = m).catch(() => null);
  // le texte brut est lu avec ses marques `{k}` laissées telles quelles (un `t` qui remplace une variable absente par du vide ne doit pas les perdre), puis accordé et rempli
  const keep = v => Object.fromEntries(Object.keys(v).map(k => [k, `{${k}}`])),
    agreeT = ct => (row, v) => PLM && v && typeof v === 'object' ? ct([PLM.agree(ct(row, keep(v)), v, ct(['fr', 'en', 'de', 'es']))], v) :
    ct(
      row, v);

  // l'expiration des jetons (frame/lib/token_expiry.js, SOG-0277) : chargée avec le kit (un écran asynchrone attend `teReady`) ; `recordOwn`
  // garde la date d'expiration du jeton qui vient d'être accepté dans le stockage de l'appareil (jamais le jeton, jamais le dépôt des données)
  let TE = null;
  const teReady = import(new URL('frame/lib/token_expiry.js', ROOT).href).then(m => TE = m).catch(() => null),
    recordOwn = who => void TE?.recordOwn(who?.expiresAt, undefined, undefined, who?.bot === true ? 'project' : who ? 'personal' : '');

  // le réglage touché garde sa place (SOG-0473) : le redessin d'un réglage change la hauteur d'un texte plus haut dans la MÊME carte ; `keepPlace` (settings.js) ne compense que les blocs entièrement au-dessus du bord haut
  // de l'écran, et un nœud remplacé n'y a pas d'historique. Au toucher, la place et l'identité du contrôle sont notées ; après chaque redessin, la page est replacée et le foyer rendu.
  const CONTROL = 'input,select,textarea,button,summary', // ce qu'un doigt ou une touche actionne
    TOUCH_KEY = /^(?: |Enter|Arrow(?:Up|Down|Left|Right))$/; // les touches qui actionnent un contrôle

  /** Attributs qui identifient un contrôle d'un dessin à l'autre : tous ses `data-*`, plus `type`, `name` et `value` pour un champ `input` (valeurs d'attribut, comparées exactement). */
  function attrsOf(el) {
    const a = {};
    for (const n of el.getAttributeNames())
      if (n.startsWith('data-') || (el.tagName === 'INPUT' && (n === 'type' || n === 'name' || n === 'value'))) a[n] = el.getAttribute(n);
    return a;
  }

  /** Signature d'un contrôle : { card, tag, attrs } ; `card` est l'identifiant de sa carte (data-card), à défaut celui de son pli (data-group), à défaut ''. */
  function sigOf(el) {
    return {
      card: el.closest('[data-card]')?.dataset.card || el.closest('details.f-group')?.dataset.group || '',
      tag: el.tagName.toLowerCase(),
      attrs: attrsOf(el)
    };
  }

  /** Les deux listes d'attributs sont-elles identiques (mêmes noms, mêmes valeurs) ? */
  function sameAttrs(a, b) {
    const ka = Object.keys(a);
    return ka.length === Object.keys(b).length && ka.every(k => Object.prototype.hasOwnProperty.call(b, k) && a[k] === b[k]);
  }

  /** Retrouve dans le dessin courant le contrôle de signature `sig` : le premier élément de ce `tag` aux attributs identiques, dans sa carte (ou son pli, ou la vue). Aucun sélecteur construit : tout est comparé ici. */
  function findBySig(view, sig) {
    let scope = view;
    if (sig.card) {
      scope = [...view.querySelectorAll('[data-card]')].find(e => e.dataset.card === sig.card) || [...view.querySelectorAll(
        'details.f-group')].find(e => e.dataset.group === sig.card) || view;
    }
    return [...scope.getElementsByTagName(sig.tag)].find(e => sameAttrs(attrsOf(e), sig.attrs)) || null;
  }

  /** Pose, une fois par vue, les écouteurs qui notent le contrôle touché AVANT que son gestionnaire ne s'exécute (capture) : pointeur ou touche (Espace, Entrée, flèches) sur un contrôle visible dans la fenêtre → `view.__touched` { sig, top, focus, at } ;
   *  toute autre cible, ou un défilement de l'utilisateur (molette, glissement du doigt), l'efface. Idempotent par vue. */
  function holdTouched(view) {
    if (view.__holdTouched) return;
    view.__holdTouched = true;
    /** Note le contrôle `el` (ou rien) comme le dernier touché. */
    const note = el => {
      if (!el || !(el instanceof Element)) return void(view.__touched = null);
      const top = el.getBoundingClientRect().top;
      view.__touched = top >= 0 && top <= innerHeight ? {
        sig: sigOf(el),
        top,
        focus: true,
        at: Date.now()
      } : null;
    };
    /** Le contrôle visé par un évènement : le contrôle sous la cible, ou celui d'une étiquette (`label.control`). */
    const controlOf = e => {
      const t = e.target instanceof Element ? e.target : null;
      return t?.closest(CONTROL) || t?.closest('label')?.control || null;
    };
    view.addEventListener('pointerdown', e => note(controlOf(e)), true);
    view.addEventListener('keydown', e => note(TOUCH_KEY.test(e.key) ? controlOf(e) : null), true);
    for (const type of ['wheel', 'touchmove']) view.addEventListener(type, () => void(view.__touched = null), {
      capture: true,
      passive: true
    });
  }

  /** À appeler APRÈS chaque redessin : si un contrôle a été touché il y a moins de 4 s, la page est replacée pour qu'il reste là où il était, et le foyer lui est rendu s'il l'avait. Deux images d'attente, pour passer
   *  après les rappels du ResizeObserver de `keepPlace` (sinon la même différence serait compensée deux fois). La note est gardée : un second redessin tardif (lecture du dépôt distant) restaure aussi. */
  function restoreTouched(view) {
    const touched = view.__touched;
    if (!touched || Date.now() - touched.at >= 4000) return;
    requestAnimationFrame(() => requestAnimationFrame(() => {
      if (view.__touched !== touched) return; // l'utilisateur a défilé ou touché ailleurs entre-temps
      const el = findBySig(view, touched.sig);
      if (!el || !el.isConnected) return;
      const d = el.getBoundingClientRect().top - touched.top;
      if (Math.abs(d) >= 1) scrollBy(0, d);
      if (touched.focus && el !== document.activeElement) el.focus({
        preventScroll: true
      });
    }));
  }

  // la langue choisie sur cet appareil : frame/lib/lang_pref.js, une seule fois pour le cadre (le tutoriel du premier démarrage la lit aussi)
  const savedLang = () => window.FrameLang.saved();
  const saveLang = v => window.FrameLang.save(v);

  /** LA fonction qui écrit une taille : celle du cadre (frame/lib/size_text.js), une seule pour tout le cadre ; `t` : la traduction du cadre, `lang` : sa langue. */
  const size = (n, t, lang) => window.FrameSizeText.size(n, t, lang);
  // la faute du lanceur, dite par l'écran (frame/lib/fault_text.js, alpha 7) : le lanceur donne le CODE, l'écran a les MOTS ; jamais la phrase constante du lanceur.
  // `ACTS` : ce que l'écran faisait (un groupe nominal à majuscule, [fr, en, de, es]) ; `faultLine(c, t, r, act)` : la phrase de la réponse `r` du lanceur si elle porte un code de la liste, sinon `null`
  // (la réponse garde alors son propre texte) ; `paired` : un appareil relié n'a pas la fenêtre du lanceur, le détail est « sur le poste du lanceur »
  let FT = null;
  const ftReady = import(new URL('frame/lib/fault_text.js', ROOT).href).then(m => FT = m).catch(() => null),
    ACTS = {
      devList: ['L’affichage des appareils connectés', 'Listing the devices', 'Das Anzeigen der Geräte',
        'La visualización de los dispositivos'
      ],
      devRevoke: ['Le retrait de l’accès', 'Removing the access', 'Das Entziehen des Zugangs', 'La retirada del acceso'],
      devName: ['L’enregistrement du nom', 'Saving the name', 'Das Speichern des Namens', 'El guardado del nombre'],
      devCode: ['La création du code d’appairage', 'Creating the pairing code', 'Das Erstellen des Kopplungscodes',
        'La creación del código de vinculación'
      ],
      upCheck: ['La recherche de mise à jour', 'Checking for an update', 'Das Suchen nach einer Aktualisierung',
        'La búsqueda de actualización'
      ],
      upGo: ['La mise à jour de la suite', 'Updating the suite', 'Die Aktualisierung der Suite', 'La actualización de la suite'],
      clone: ['La récupération des données', 'Fetching the data', 'Das Abholen der Daten', 'La obtención de los datos'],
      adopt: ['La reprise des données de ce poste', 'Taking over this computer’s data', 'Das Übernehmen der Daten dieses Rechners',
        'La toma de los datos de este equipo'
      ],
      sync: ['La synchronisation', 'Synchronisation', 'Die Synchronisierung', 'La sincronización'],
      remote: ['La lecture du dépôt distant', 'Reading the remote repository', 'Das Lesen des entfernten Repositorys',
        'La lectura del repositorio remoto'
      ],
      keySave: ['L’enregistrement de la clé', 'Saving the key', 'Das Speichern des Schlüssels', 'El guardado de la clave'],
      keyErase: ['L’effacement de la clé', 'Erasing the key', 'Das Löschen des Schlüssels', 'El borrado de la clave'],
      folderOpen: ['L’ouverture du dossier', 'Opening the folder', 'Das Öffnen des Ordners', 'La apertura de la carpeta'],
      histResume: ['La reprise de l’historique', 'Resuming the history', 'Das Wiederaufnehmen des Verlaufs',
        'La reanudación del historial'
      ],
      ivaoConnect: ['La connexion à IVAO', 'Connecting to IVAO', 'Das Verbinden mit IVAO', 'La conexión con IVAO'],
      companySite: ['L’enregistrement du site de la compagnie', 'Saving the airline’s website',
        'Das Speichern der Website der Fluggesellschaft',
        'El guardado del sitio de la aerolínea'
      ],
      repoTake: ['La prise du dépôt des données', 'Taking over the data repository', 'Das Übernehmen des Datenrepositorys',
        'La toma del repositorio de datos'
      ]
    };
  const faultLine = (c, t, r, act) => FT?.isFault(r) ? t(FT.faultWords(r, ACTS[act] || ACTS.upGo, {
    paired: !!c?.launcher?.()?.lan
  })) : null;

  // ce que le lanceur n'a pas pu faire SANS code de la liste (le texte d'une exception, la sortie de git : un chemin du poste en puissance) : JAMAIS son texte, même abrégé (l'ergonome, 23 déc. 2026, audit de
  // Sécurisation). UNE forme pour tous les sites, sur le modèle de faultWords : « {action} n’a pas abouti : {cause}. » quand la réponse porte une cause que le cadre sait dire (T.exchCause, sync_summary.js :
  // lfs-hook, auth, push-rejected, conflict, network…), sinon « {action} n’a pas abouti. Le détail est dans la fenêtre noire du lanceur. » (un appareil relié : « sur le poste du lanceur »).
  // Un code de la liste fermée passe d'abord par faultWords (faultLine). `act` : une clé de ACTS ; `cause` : le code de cause de la réponse, ou rien.
  Object.assign(T, {
    refusedCause: ['{a} n’a pas abouti\u202f: {c}.', '{a} did not complete: {c}.', '{a} ist nicht gelungen: {c}.',
      '{a} no se completó: {c}.'
    ],
    refusedDetail: ['{a} n’a pas abouti. Le détail est {w}.', '{a} did not complete. The detail is {w}.',
      '{a} ist nicht gelungen. Die Einzelheiten stehen {w}.', '{a} no se completó. El detalle está {w}.'
    ],
    refusedBlack: ['dans la fenêtre noire du lanceur', 'in the launcher’s black window', 'im schwarzen Fenster des Starters',
      'en la ventana negra del lanzador'
    ],
    refusedPaired: ['sur le poste du lanceur', 'on the launcher’s workstation', 'auf dem Rechner des Starters',
      'en el equipo del lanzador'
    ]
  });
  // OÙ se lit le détail : « dans la fenêtre noire du lanceur », ou « sur le poste du lanceur » pour un appareil relié — UNE fonction, pour toutes les phrases qui renvoient à cette fenêtre
  const blackWhere = (c, t) => t(c?.launcher?.()?.lan ? T.refusedPaired : T.refusedBlack);
  const refusalLine = (c, t, r, act, cause) => {
    const f = faultLine(c, t, r, act);

    if (f !== null) return f;
    const k = typeof cause === 'string' && cause !== 'other' && T.exchCause && Object.hasOwn(T.exchCause, cause) ? cause : '',
      a = t(ACTS[act]);

    return k ? t(T.refusedCause, {
      a,
      c: t(T.exchCause[k])
    }) : t(T.refusedDetail, {
      a,
      w: blackWhere(c, t)
    });
  };

  window.SogSettingsKit = {
    ftReady,
    faultLine,
    refusalLine,
    blackWhere,
    teReady,
    recordOwn,
    expiry: () => TE,
    plReady,
    agreeT,
    ROOT,
    esc,
    now,
    T,
    bind,
    setup,
    copy,
    sameRepo,
    shownRepo,
    confirmOpen,
    AIRLINE,
    airlineDoc,
    howtoHtml,
    link,
    fill,
    tokenWarnings,
    holdTouched,
    restoreTouched,
    savedLang,
    saveLang,
    size
  };
})();
