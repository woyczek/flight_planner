(() => {
  'use strict';
  // Transport « launcher » de la couche de données (frame/store/frame_data.js) : poste de travail avec lanceur
  // (tools/launch.py) ; le dossier data/ du poste est le dépôt, servi par le lanceur.
  //   · head() / tree() : GET /__setup/changes?since=<tête> — tête (empreinte de l'arbre de data/) et, si elle a changé,
  //     l'arbre { chemin: empreinte git du fichier } ;
  //   · read(chemin) : le fichier servi (data/<chemin>) ;
  //   · commit(lot, message, parent) : POST /__setup/batch — toute la file en une fois (écrite dans data/, un commit
  //     local si data/ est un dépôt git) ; tête changée entre-temps : err.conflict ;
  //   · exchange() (si demandé : usages « plusieurs appareils » ou « plusieurs utilisateurs ») : POST /__setup/sync, le
  //     passage git du poste (commit du pool, fusion fiche par fiche, envoi) ;
  //   · SOG-0347 (Q-0058) : le lanceur DEMANDE avant d'envoyer une suppression ou plus de vingt fichiers changés à la main ;
  //     askState() : GET /__setup/sync-status → { ask } ; answer(décision) : POST /__setup/sync { gesture, decision } ; discardPlan()
  //     / discard(confirm) : GET / POST /__setup/sync-discard (« Tout jeter et reprendre le dépôt », ce poste seulement).
  // En-tête X-SOG-Setup sur chaque route du lanceur ; réseau coupé → err.offline. API : FrameData.launcher({ exchange,
  //   author }) → transport ; FrameData.launcher.detect() → { data, dataGit, host, lan, lnm } | null (page servie par un
  //   lanceur ? host : nom du poste ; lan : page ouverte depuis un autre appareil du réseau local ; lnm : genres de bases de
  //   Little Navmap présents sur le poste, noms seulement : indice pour aerodb).
  const FD = window.FrameData;
  if (!FD || FD.launcher) return;
  const ROOT = new URL('../../', document.currentScript?.src || location.href).href;
  /** Appel d'une route du lanceur ; erreur réseau → err.offline ; refus → message, err.conflict sur 409. */
  async function call(path, body) {
    let r;
    try {
      r = await fetch(new URL(path, ROOT), {
        method: body ? 'POST' : 'GET',
        cache: 'no-store',
        headers: {
          'X-SOG-Setup': '1',
          ...(body ? {
            'Content-Type': 'application/json'
          } : {})
        },
        body: body ? JSON.stringify(body) : undefined
      });
    } catch {
      throw Object.assign(new Error('offline'), {
        offline: true
      });
    }
    const j = await r.json().catch(() => ({}));
    // 400 qui nomme un chemin : cette écriture est refusée pour de bon (la couche la sort de la file)
    if (r.status === 400 && j.path) throw Object.assign(new Error(j.message || 'refused'), {
      refused: String(j.path)
    });
    if (!r.ok) throw Object.assign(new Error(j.message || j.error || `launcher ${r.status}`), {
      status: r.status,
      conflict: r.status === 409
    });
    return j;
  }

  // Une seule lecture de l'arbre de data/ à la fois, pour tous les transports de cette page (SOG-0063, 9 nov. 2026 : deux lectures de
  // 946 Ko, en parallèle, à chaque chargement) : la dernière réponse { head, tree } et la requête en vol sont partagées.
  // seen : la dernière tête répondue par le lanceur (même « same »), valable HEAD_FRESH : les lectures d'un même chargement la réutilisent au lieu
  // de redemander (SOG-0164 : deux appels à la suite à l'ouverture de Maintenance, 593 ms puis 703 ms sur 10 339 fichiers) ; un passage
  // de fond, plus tard, la redemande
  const shared = {
      last: null,
      seen: null,
      flying: new Map()
    },
    HEAD_FRESH = 3000;
  const changes = path => {
    if (!shared.flying.has(path)) shared.flying.set(path, ready(path).finally(() => shared.flying.delete(path)));
    return shared.flying.get(path);
  };
  // SOG-0400 : le lanceur dresse l'arbre de data/ dans un fil (sa mémoire est gardée sur le poste) ; tant qu'il n'est pas prêt il répond { building, done, todo, total }
  // au lieu de faire attendre sans rien dire : la page attend de même (rien n'est lu avant l'arbre) mais SAIT où en est la mise en ordre (building() → la bande du cadre)
  const num = v => Number.isFinite(+v) ? Math.max(0, Math.min(1e7, Math.round(+v))) : 0,
    transports = new Set();
  const setBuild = b => {
    const was = shared.build;
    if (JSON.stringify(was || null) === JSON.stringify(b)) return;
    shared.build = b;
    for (const t of transports) try {
      t.onBuilding?.();
    } catch {
      /* l'observateur du cadre en échec : l'attente continue */
    }
  };
  async function ready(path) {
    for (let i = 0; i <
      1800; i++) { // 15 min au plus à 0,5 s près : un lanceur qui ne finit jamais sa mise en ordre n'attend pas pour toujours
      const j = await call(path);
      if (!j.building) {
        setBuild(null);
        return j;
      }
      setBuild({
        done: num(j.done),
        todo: num(j.todo),
        total: num(j.total)
      });
      await new Promise(r => setTimeout(r, 300)); // le lanceur a déjà attendu 1,5 s avant de répondre « building »
    }
    setBuild(null);
    throw new Error('launcher: data/ is still being prepared');
  }

  function launcher(o = {}) {
    const t = {
      id: 'launcher',
      kind: 'remote',
      /** SOG-0400 : { done, todo, total } tant que le lanceur met data/ en ordre (arbre pas prêt), null sinon. */
      building: () => shared.build || null,
      onBuilding: null, // posé par la couche de données : l'état change
      quick: true, // data/ du poste : un passage est local et rapide, la couche envoie une écriture aussitôt (2 s)
      noRepo: o.repo ===
        false, // data/ n'est pas un dépôt git (dit par le lanceur à la détection) : rien ne part jamais d'ici, comme le transport local
      /** hint : la tête que l'appelant connaît déjà avec son arbre (la couche : meta « remote ») ; le lanceur répond « same » sans
       *  l'arbre, qui n'est alors pas relu. */
      async head(hint = '') {
        if (shared.seen && Date.now() - shared.seen.at < HEAD_FRESH) return shared.seen.head;
        const j = await changes(`__setup/changes?since=${encodeURIComponent(shared.last?.head || hint || '')}`);
        if (!j.same) shared.last = {
          head: j.head,
          tree: j.tree
        };
        shared.seen = {
          head: j.head,
          at: Date.now()
        };
        return j.head;
      },
      /** La tête que le lanceur vient de donner (un verbe qui a commité dans data/ : company-site) : la prochaine lecture de la tête la prend, pas celle d'avant (HEAD_FRESH). */
      noteHead(head) {
        shared.seen = {
          head,
          at: Date.now()
        };
      },
      async tree(head) {
        if (shared.last?.head === head) return shared.last.tree;
        const j = await changes('__setup/changes');
        shared.last = {
          head: j.head,
          tree: j.tree
        };
        // le lanceur a pu avancer entre la tête demandée et la lecture : la tête RÉELLE de cet arbre est celle qu'il dit (la prochaine lecture de la tête la prend aussi)
        if (j.head && j.head !== head) shared.seen = {
          head: j.head,
          at: Date.now()
        };
        return j.tree;
      },
      /** La tête à laquelle `tree` (rendu par tree()) a été lu ; '' si ce n'est plus le dernier arbre lu. */
      treeHead(tree) {
        return shared.last?.tree === tree && typeof shared.last.head === 'string' ? shared.last.head : '';
      },
      async read(path, sha, o = {}) {
        return new TextDecoder().decode(await FD.git.bounded(await fileOf(path), o
          .max)); // plafonné comme les autres transports (SOG-0358)
      },
      /** Octets d'un fichier de data/ (une image : le logo de la compagnie), sans décodage. */
      async readBytes(path, sha, o = {}) {
        return FD.git.bounded(await fileOf(path), o.max);
      },
      async commit(changes, message, parent) {
        try {
          const j = await call('__setup/batch', {
            parent,
            message,
            author: o.author?.() || '',
            changes
          });
          return j.head;
        } finally {
          // l'arbre lu n'est plus celui de data/ : la prochaine lecture le relit (SOG-0063 l'a rangé dans `shared`) — AUSSI sur un refus 409 (« data/ a changé » : un autre écrivain, le verbe
          // company-site) : sans cela la boucle de la couche redemandait la même tête gardée (HEAD_FRESH) et repoussait avec le même parent, trois fois, jusqu'à « repository kept moving »
          shared.seen = null;
          shared.last = null;
        }
      },
      /** La demande en attente d'une réponse (tools/data_sync.status) : { ask } ; ask nul quand rien ne retient le passage. */
      askState: () => call('__setup/sync-status?fresh=1'),
      /** La réponse de l'utilisateur à la demande : { choice: 'send' | 'restore', ask: l'empreinte de la liste vue } ; un passage de geste. */
      answer: decision => call('__setup/sync', {
        author: o.author?.() || '',
        gesture: true,
        decision
      }).finally(() => {
        shared.seen = null;
        shared.last = null;
      }),
      discardPlan: () => call('__setup/sync-discard'),
      discard: confirm => call('__setup/sync-discard', {
        confirm
      }).finally(() => {
        shared.seen = null;
        shared.last = null;
      }),
      ...(o.exchange ? {
        exchange: (opts = {}) => call('__setup/sync', {
          author: o.author?.() || '',
          ...(opts.gesture ? {
            gesture: true
          } : {})
        })
      } : {})
    };
    transports.add(t);
    return t;
  }
  /** Réponse du lanceur pour un fichier de data/ ; erreur réseau → err.offline, refus → erreur. */
  async function fileOf(path) {
    let r;
    try {
      r = await fetch(new URL(`data/${path.split('/').map(encodeURIComponent).join('/')}`, ROOT), {
        cache: 'no-store'
      });
    } catch {
      throw Object.assign(new Error('offline'), {
        offline: true
      });
    }
    if (!r.ok) throw new Error(`launcher: ${path} ${r.status}`);
    return r;
  }
  launcher.relaunch = ''; // le dernier code « quoi relancer » lu par detect (SOG-0984)
  /** Page servie par un lanceur ? { data, dataGit } ; null sinon (site, appli, fichier). `lost()` est appelé quand la requête échoue par le RÉSEAU
   *  (SOG-0692 : le lanceur d'une page ouverte est parti) ; une réponse, même mauvaise, ne l'appelle pas. Aucune requête de plus. */
  launcher.detect = async lost => {
    // un lanceur ne sert qu'en http (ce poste, ou une adresse privée du réseau local) : en https (GitHub Pages), aucun
    // aller-retour au démarrage
    if (location.protocol !== 'http:') return null;
    try {
      const j = await call('__setup/status');
      // SOG-0984 : ce qu'on relance quand il ne répond plus — UN code de liste fermée tiré de `form` (windows, deb, rpm, macos : une suite installée) ou, pour un ZIP, de `script`
      // (lancer.cmd, lancer.command, lancer.sh) ; une autre valeur, ou rien : '' ; lu à CHAQUE réponse du lanceur, hors de l'objet rendu (celui que le cadre garde et compare,
      // sog.launcher.seen) ; un lanceur qui ne répond pas laisse la dernière valeur
      const scripts = {
        'lancer.cmd': 'cmd',
        'lancer.command': 'command',
        'lancer.sh': 'sh'
      }; // un nom propre à la table seulement : « constructor » ou « __proto__ » ne rendent pas ce que l'objet hérite
      if (j?.server) launcher.relaunch = ['windows', 'deb', 'rpm', 'macos'].includes(j.form) ? j.form : typeof j.script ===
        'string' && Object.hasOwn(scripts, j.script) ? scripts[j.script] : '';
      return j?.server ? {
        data: !!j.data,
        dataGit: !!j.dataGit,
        host: String(j.host || ''),
        lan: !!j.lan,
        lnm: Array.isArray(j.lnm) ? j.lnm.filter(k => typeof k === 'string').map(k => k.slice(0, 40)).slice(0, 20) : [],
        // la version de la suite (git describe, date du commit) que le lanceur sert
        version: j.version && typeof j.version.version === 'string' ? {
          version: j.version.version.slice(0, 80),
          date: String(j.version.date || '').slice(0, 10),
          time: /^\d{2}:\d{2}$/.test(j.version.time || '') ? j.version.time : '',
          web: typeof j.version.web === 'string' ? j.version.web.slice(0, 200) : null
        } : null,
        // l'empreinte que le lanceur pose aujourd'hui sur frame/app.js : la page la compare à la sienne (SOG-0168)
        app: typeof j.app === 'string' && /^[0-9a-f]{4,16}$/.test(j.app) ? j.app : '',
        // SOG-0407 : l'empreinte de tout ce que le lanceur sert au cadre (frame/, modules/) : la page compare celle qu'elle a reçue avec sa page
        suite: typeof j.suite === 'string' && /^[0-9a-f]{8,64}$/.test(j.suite) ? j.suite : ''
      } : null;
    } catch (e) {
      if (e?.offline) lost?.();
      return null;
    }
  };
  FD.launcher = launcher;
})();
