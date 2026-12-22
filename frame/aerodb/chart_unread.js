// AeroDB — les cartes du poste qu'aucun lecteur d'aujourd'hui n'a lues, et le geste qui les relance (l'ergonome, 19 déc. 2026 : UNE liste pour la fiche de la Carte, la page « Planches » et la ligne « Cartes du poste » de Données).
// chart_pages.js `acceptLocal` y prend le champ `unread` de la réponse de `base/charts { action: 'local' }` ; aerodb.js le charge avec chart_pages.js. Définit window.AeroDBChartUnread.
//
// `unread` : [{ icao, kind, cycle, why }], `why` une liste fermée : `reading` (une lecture des cartes ouvertes tourne), `no-library` (la lecture n'a trouvé aucune bibliothèque PDF), `failed` (le même PDF a échoué deux fois),
// `unread` (un fichier arrivé autrement que par un clic, ou dont l'échec a été oublié au redémarrage). Une ligne `failed` porte en plus `reason` quand le lanceur la connaît : un mot de la liste fermée de frame/lib/pdf_cause.js, jamais un texte. Une carte lue par d'anciens lecteurs n'y est PAS : elle est lue et servie (compte `stale`), relue quand on la rouvre.
// Aucun chemin, aucun nom de fichier. Une ligne mal formée est écartée, jamais devinée.
(() => {
  if (window.AeroDBChartUnread)
    return;
  const WHY = ['reading', 'no-library', 'failed', 'unread'],
    REASONS = ['unreadable', 'timeout', 'output', 'path', 'unknown'], // frame/lib/pdf_cause.js REASONS
    WAIT_MS =
    2500, // un geste attend son tour derrière un travail du lanceur tant que la page est ouverte : le lanceur est interrogé de nouveau toutes les 2,5 s, la même demande, sans limite de durée
    MAX = 2000,
    PAGE_MAX =
    4, // les gestes de relecture en cours ou en attente pour TOUTE la page (Sécurisation, 19 déc. 2026) ; au-delà, `busy` sans attendre
    AUTO_MAX =
    2, // les lectures AUTOMATIQUES en vol pour la page (l'ouverture d'une fiche : la VAC, puis ses procédures) : leur propre borne, jamais prise sur les PAGE_MAX places des gestes
    flying = new Map(), // une demande en vol, et une attente, par carte (sha256) ; `all` : le geste sans carte
    autoFlying = new Map(), // une demande automatique en vol par carte (sha256)
    AUTO_QUEUE_MAX =
    6, // les demandes automatiques qui ATTENDENT une place : la file de la page est bornée et évince (l'ergonome, 22 déc. 2026)
    AUTO_TRIES =
    24, // les reprises d'une demande automatique que le lanceur refuse `busy` sans qu'aucune lecture de la page n'en soit la cause : au-delà (une minute) elle est rendue `busy`, la fiche redemandera à sa prochaine ouverture
    queue = [], // { sha, o, job, sleep, p, resolve, tries } : les demandes automatiques en attente, dans l'ordre d'arrivée
    watchers = new Set(),
    plain = v => !!v && typeof v === 'object' && !Array.isArray(v),
    line = x => plain(x) && Object.keys(x).length === (x.reason === undefined ? 4 : 5) && /^[A-Z0-9]{4,5}$/.test(x.icao) && /^[A-Z]{2,6}$/
    .test(x.kind) && /^\d{4}-\d{2}-\d{2}$/.test(x.cycle) &&
    WHY.includes(x.why) && (x.reason === undefined || x.why === 'failed' && REASONS.includes(x.reason));

  /** `{ unread, unreadCut }` de la réponse du lanceur, reconstruits champ par champ ; `{ unread: [], unreadCut: 0 }` quand le lanceur ne les dit pas (un lanceur plus ancien). */
  const of = res => ({
    unread: (Array.isArray(res?.unread) ? res.unread : []).slice(0, MAX).filter(line).map(x => ({
      icao: x.icao,
      kind: x.kind,
      cycle: x.cycle,
      why: x.why,
      ...(x.reason === undefined ? {} : {
        reason: x.reason
      })
    })),
    unreadCut: Number.isInteger(res?.unreadCut) && res.unreadCut >= 0 && res.unreadCut <= 1e6 ? res.unreadCut : 0
  });

  /** Ce que la page lit et ce qui attend : { reading: [sha256], waiting: [sha256] } (les hachages seulement : jamais un chemin ni un nom) ; `on(fn)` dit chaque changement et rend de quoi s'arrêter. La fiche d'un terrain y lit l'état de CHAQUE carte (« lecture en cours… »). */
  function state() {
    return {
      reading: [...new Set([...flying.keys(), ...autoFlying.keys()].filter(k => k !== 'all'))],
      waiting: queue.map(e => e.sha)
    };
  }

  function on(fn) {
    if (typeof fn !== 'function') return () => {};
    watchers.add(fn);
    return () => watchers.delete(fn);
  }

  function changed() {
    const s = state();
    for (const fn of [...watchers])
      try {
        fn(s);
      } catch {
        /* un observateur qui échoue ne gêne ni la lecture ni les autres */
      }
  }

  /** Le geste « relire » : le travail `base/charts-build { kept: true, again }` (le même que celui d'un clic, sans l'adresse). `job` : le travail du lanceur de CE poste, ou ce qui l'empêche.
   *  `o.sha256` : relire CETTE carte (une page de « Planches » ouverte, sa boîte manquante) ; sans lui : les cartes ouvertes non lues, leurs échecs oubliés. Le geste ATTEND son tour derrière un travail du lanceur, sans limite de durée (jamais refusé :
   *  la règle du 16 déc.), jusqu'à ce que `o.signal` (AbortSignal) soit levé : la demande tombe alors sans rien dire (`aborted`) ; une seule demande en vol par carte (la même promesse est rendue), PAGE_MAX au plus pour la page, et on ne répète que sur le refus fermé `busy`, 2,5 s au moins entre deux demandes. `sleep` (les essais) remplace l'attente.
   *  → { state: 'ok', added, failed, reason? } (la lecture est finie : `reason`, un mot de pdf_cause.js, quand une carte a échoué) | { state: 'aborted' } | { state: 'busy' } (déjà PAGE_MAX gestes de relecture sur la page : pas d'attente de plus) | { state: 'refused', reason } | { state: 'no-launcher' | 'paired' | 'unavailable' }. */
  function retry(job, o, sleep = ms => new Promise(ok => setTimeout(ok, ms))) {
    if (typeof job === 'string') return Promise.resolve({
      state: job
    });
    if (o?.auto !== undefined) return retryAuto(job, o, sleep);
    const key = o?.sha256 === undefined ? 'all' : o.sha256;
    if (flying.has(key)) return flying.get(key); // la même carte : la même demande, jamais une seconde
    if (flying.size >= PAGE_MAX) return Promise.resolve({
      state: 'busy'
    });
    const p = run(job, o, sleep).finally(() => {
      flying.delete(key);
      pump();
      changed();
    });
    flying.set(key, p);
    changed();
    return p;
  }

  /** La lecture AUTOMATIQUE d'UNE carte (`o.auto === true` avec `o.sha256`, l'ouverture d'une fiche : l'utilisateur, 20 déc. 2026) : la même demande `base/charts-build { kept: true, again: <sha256>, auto: true }`, d'un rang plus BAS que le geste, jamais plus haut.
   *  Le champ est fermé (`true` et une carte : `false`, `1`, `'true'`, `null`, sans carte → `refused` `bad-auto`, aucune demande : une forme mauvaise ne gagne aucun rang) ; un geste n'envoie jamais la clé.
   *  Elle ne prend aucune des PAGE_MAX places des gestes (AUTO_MAX à elle), une demande en vol par carte, et la carte qu'un geste lit déjà est LA SIENNE (pas de demande de rang plus bas à côté) ; un geste pour la même carte part, lui, avec sa propre demande :
   *  le lanceur lui donne la place. L'ergonome, 22 déc. 2026 : une demande qui n'a pas de place ou que le lanceur refuse `busy` n'est NI perdue NI dite : elle ATTEND dans la file de la page (AUTO_QUEUE_MAX, bornée), et repart sur l'ÉVÉNEMENT de fin d'une lecture de la page,
   *  jamais sur une minuterie ; la seule attente de sûreté est celle des gestes (WAIT_MS), quand AUCUNE lecture de la page n'est en vol pour y mettre fin, au plus AUTO_TRIES fois (`busy`, la fiche redemandera à sa prochaine ouverture). `o.open` (une fonction : la fiche du
   *  terrain est ouverte ?) : à chaque place libre la première demande dont la fiche est OUVERTE passe, puis la plus ancienne ; file pleine, la plus ancienne dont la fiche est FERMÉE est lâchée sans bruit (`aborted`), sinon la plus ancienne. `o.signal` levé pendant l'attente : `aborted`. */
  function retryAuto(job, o, sleep) {
    const sha = o.sha256;
    if (o.auto !== true || !(typeof sha === 'string' && /^[0-9a-f]{64}$/.test(sha))) return Promise.resolve({
      state: 'refused',
      reason: 'bad-auto'
    });
    if (o.signal?.aborted) return Promise.resolve({
      state: 'aborted'
    });
    if (flying.has(sha)) return flying.get(sha);
    if (autoFlying.has(sha)) return autoFlying.get(sha);
    const waiting = queue.find(e => e.sha === sha);
    if (waiting) {
      if (typeof o.open === 'function') waiting.o = {
        ...waiting.o,
        open: o.open
      };
      return waiting.p;
    }
    let resolve;
    const e = {
      sha,
      o,
      job,
      sleep,
      tries: 0,
      p: new Promise(r => resolve = r)
    };
    e.resolve = resolve;
    if (queue.length >= AUTO_QUEUE_MAX) {
      const gone = queue.splice(Math.max(0, queue.findIndex(x => !isOpen(x))), 1)[0];
      gone.resolve({
        state: 'aborted'
      });
    }
    queue.push(e);
    o.signal?.addEventListener?.('abort', () => {
      const i = queue.indexOf(e);
      if (i >= 0) {
        queue.splice(i, 1);
        e.resolve({
          state: 'aborted'
        });
        changed();
      }
    }, {
      once: true
    });
    pump();
    changed();
    return e.p;
  }

  const isOpen = e => {
    try {
      return typeof e.o.open === 'function' ? !!e.o.open() : true;
    } catch {
      return true;
    }
  };

  /** Une place automatique est libre : la première demande dont la fiche est ouverte part, puis la plus ancienne. Appelée à la fin de TOUTE lecture de la page et à l'arrivée d'une demande, jamais par une minuterie
   *  (sauf la sûreté de `later`). */
  function pump() {
    while (autoFlying.size < AUTO_MAX && queue.length) {
      const i = queue.findIndex(isOpen),
        [e] = queue.splice(i < 0 ? 0 : i, 1);
      if (e.o.signal?.aborted) {
        e.resolve({
          state: 'aborted'
        });
        continue;
      }
      if (flying.has(e.sha)) {
        e.resolve(flying.get(e.sha));
        continue;
      }
      autoFlying.set(e.sha, e.p);
      run(e.job, e.o, e.sleep).then(res => {
        autoFlying.delete(e.sha);
        if (res.state === 'busy' && !e.o.signal?.aborted && ++e.tries <
          AUTO_TRIES) { // le lanceur refuse : la demande reste, en tête, et repart à la fin d'une lecture de la page
          queue.unshift(e);
          later(e);
        } else {
          e.resolve(res);
          pump();
        }
        changed();
      });
    }
  }

  /** Rien de la page n'est en vol pour mettre fin à l'attente d'une demande refusée `busy` (le lanceur est pris par autre chose) : UNE attente de sûreté, la même que celle des gestes, puis elle repart. */
  function later(e) {
    if (autoFlying.size || flying.size) return;
    e.sleep(WAIT_MS).then(pump);
  }

  async function run(job, o, sleep) {
    const sha = o?.sha256,
      auto = o?.auto === true;
    if (sha !== undefined && !(typeof sha === 'string' && /^[0-9a-f]{64}$/.test(sha))) return {
      state: 'refused',
      reason: 'bad-sha'
    };
    const body = {
      set: 'base',
      verb: 'charts-build',
      args: {
        kept: true,
        again: sha === undefined ? true : sha,
        ...(auto ? {
          auto: true
        } : {})
      }
    };
    for (;;) {
      if (o?.signal?.aborted) return {
        state: 'aborted'
      };
      let r;
      try {
        r = await job(body);
      } catch {
        return {
          state: 'unavailable'
        };
      }
      if (!plain(r)) return {
        state: 'unavailable'
      };
      if (r.ok === true) return {
        state: 'ok',
        added: Number.isInteger(r.added) ? r.added : 0,
        failed: Number.isInteger(r.failed) ? r.failed : 0,
        ...(REASONS.includes(r.reason) ? {
          reason: r.reason
        } : {})
      };
      if (r.reason !== 'busy') return {
        state: 'refused',
        reason: typeof r.reason === 'string' ? r.reason.slice(0, 40) : 'unknown'
      };
      if (auto) return {
        state: 'busy'
      };
      await sleep(WAIT_MS);
    }
  }
  /** Le champ `tried` de la carte `c` de la file (non calée, d'une des causes `causes`) : les points nommés ont été essayés, en trop petit nombre : { n: les symboles reconnus sur la carte, need: ce qu'exige le calcul
   *  (une similitude a quatre inconnues : deux points la portent, le troisième la contrôle ; tools/iac_graticule.py POINTS_MIN = 3), close: vrai quand ils sont assez nombreux mais trop rapprochés pour fixer l'échelle
   *  et la rotation (POINTS_SPAN_PT = 80 pt : un amas ne les fixe pas) }. */
  function triedOk(c, causes) {
    const t = c.tried;
    return c.georef === null && causes.includes(c.cause) && plain(t) && Object.keys(t).sort().join() === 'close,n,need' && Number
      .isInteger(t.n) && t.n >= 0 && t.n <= 500 && t.need === 3 &&
      typeof t.close === 'boolean' && t.close === (t.n >= t.need);
  }
  /** Les champs FACULTATIFS d'une page de l'index que le lanceur écrit (tools/aero_charts.py check_entry, la même liste et les mêmes bornes : `EXTRAS`) : `scale` (l'échelle imprimée), `tried` (les points nommés essayés, trop peu : sur une page sans calage
   *  dont la cause laisse leur chance aux points), `dropped` + `droppedWhy` (les symboles écartés de l'ajustement : sur une page sans calage de cause `scale-break` ou `points-disagree`), `facts` (ce que le calage par points a mesuré : à côté de ce
   *  calage seulement). `e` : l'entrée du lanceur ; `cal` : son calage déjà revalidé (null sans calage). → { les champs présents, copiés } ou null (une valeur refusée : la page l'est, comme le fait check_entry). Un champ que le lanceur ajoute et que
   *  cette liste ne connaît pas refuse la page : le cas K2122 compare les deux listes. */
  const EXTRAS = ['scale', 'tried', 'dropped', 'droppedWhy', 'facts'],
    DROP_WHY = ['scale-break', 'contradicts'],
    num = (v, lo, hi) => typeof v === 'number' && v >= lo && v <= hi,
    dropOk = f => !Object.hasOwn(f, 'dropped') ? !Object.hasOwn(f, 'droppedWhy') : Array.isArray(f.dropped) && f.dropped.length >= 1 && f
    .dropped.length <= 8 && new Set(f.dropped).size === f.dropped.length && f.dropped.every(n => typeof n === 'string' &&
      /^[A-Z0-9]{2,8}$/.test(n)) && plain(f.droppedWhy) && Object.keys(f.droppedWhy).sort().join() === [...f.dropped].sort().join() &&
    Object.values(f.droppedWhy).every(w => DROP_WHY.includes(w));

  function extrasOk(e, cal) {
    const out = {},
      has = k => Object.hasOwn(e, k);
    if (has('scale') && !(Number.isInteger(e.scale) && e.scale >= 500 && e.scale <= 2000000)) return null;
    if (has('tried') && !(cal === null && ['few-graduations', 'not-aligned', 'no-frame', 'no-position'].includes(e.why) && plain(e
          .tried) && Object.keys(e.tried).sort().join() === 'close,n,need' && Number.isInteger(e.tried.n) &&
        e.tried.n >= 0 && e.tried.n <= 500 && e.tried.need === 3 && typeof e.tried.close === 'boolean' && e.tried.close === (e.tried.n >=
          3))) return null;
    if ((has('dropped') || has('droppedWhy')) && !(cal === null && ['scale-break', 'points-disagree'].includes(e.why) && has('dropped') &&
        dropOk(e))) return null;
    if (has('facts')) {
      const f = e.facts;
      if (!(plain(cal) && cal.method === 'automatic_points_fit' && plain(f) && Object.keys(f).filter(k => !['dropped', 'droppedWhy']
            .includes(k)).sort().join() === 'bias,metres,miss,turn' && dropOk(f) && num(f.metres, 3, 2000) && num(f.turn, -180, 180) &&
          num(f.miss, 0, 1000) && Array.isArray(f.bias) && f.bias.length === 2 && f.bias.every(v => num(v, -1e6, 1e6)))) return null;
    }
    for (const k of EXTRAS)
      if (has(k)) out[k] = JSON.parse(JSON.stringify(e[k]));
    return out;
  }
  /** La liste `pages` du lanceur lue FEUILLE par feuille (Sécurisation, 19 déc. 2026 ; l'ergonome, le même soir : « la règle se lit par feuille, avec la clé complète (sha256, page, dessin) ») : `entry(e)` revalide une entrée
   *  (null : refusée). Une entrée au CONTENU refusé (champ inconnu, valeur hors bornes, forme) est écartée ELLE SEULE : un plan refusé n'écarte jamais la page qu'il accompagne, ni l'inverse. Une clé (sha256, page, feuille) en
   *  double refuse TOUT le terrain : la STRUCTURE de la liste n'est pas devinée. → { pages, skipped, setAside } ou null (doublon) : `skipped` les entrées écartées, `setAside` UNE ligne par entrée écartée
   *  `{ sha256, page, drawing?: 'plan', title?, cause: 'refused-data' }` (`drawing` : la feuille écartée est un plan ; `title` : le nom du fichier publié quand `titleFrom` vaut 'file', revalidé seul par `nameOf`). Une entrée ne
   *  porte pas l'époque du lecteur : « lecteur plus récent » ne se distingue pas ici d'un contenu faux (seul `refused-data`). */
  function readList(list, entry, nameOf) {
    const seen = new Set(),
      lost = new Map(),
      pages = [];
    let skipped = 0;
    for (const e of list) {
      const p = entry(e);
      if (!p) {
        skipped++;
        if (plain(e) && /^[0-9a-f]{64}$/.test(e.sha256) && Number.isInteger(e.page) && e.page >= 1 && e.page <= 100000) {
          const plan = e.drawing === 'plan',
            title = nameOf(
              e
            ); // le nom du fichier publié, revalidé SEUL (les bornes de entry()), le seul rattachement d'une ligne de la fiche à l'index
          lost.set(`${e.sha256}:${e.page}:${plan ? 'plan' : ''}`, {
            sha256: e.sha256,
            page: e.page,
            ...(plan ? {
              drawing: 'plan'
            } : {}),
            ...(title ? {
              title
            } : {}),
            cause: 'refused-data'
          });
        }
        continue;
      }
      const key = `${p.sha256}:${p.page}:${p.drawing || ''}`;
      if (seen.has(key)) return null;
      seen.add(key);
      pages.push(p);
    }
    return {
      pages,
      skipped,
      setAside: [...lost.values()]
    };
  }
  /** Le contrôle d'un calage de PLAN (`georef.control`, écrit par le lanceur avec `automatic_runway_thresholds`) : la liste fermée du lanceur (tools/aero_charts_plan.py CONTROLS), sur un plan seulement, avec la méthode des
   *  seuils et le résidu qu'il a donné. Un calage sans `control` est accepté tel quel. */
  const controlOk = (g, plan) => !plain(g) || !Object.prototype.hasOwnProperty.call(g, 'control') || plan && ['runway', 'scale'].includes(
    g.control) && g.method === 'automatic_runway_thresholds' && typeof g.residual === 'number';
  /** La cause d'une carte non lue : d'après l'état des cartes que l'appelant a déjà (`local`, la réponse de chartsLocal : `state: 'ok'`), sans reposer la question au lanceur (1,4 s de plus sur la fiche de la Carte) ;
   *  sans état, ou un état qui n'est pas « ok », `fetchLocal()` le demande une fois. `readCause` est une fonction pure de cet état et le revalide. */
  const causeOf = async (local, icao, fetchLocal) => window.AeroDBChartPages.readCause(plain(local) && local.state === 'ok' ? local :
    await fetchLocal(), String(icao || '').trim().toUpperCase());
  window.AeroDBChartUnread = {
    of,
    retry,
    state,
    on,
    triedOk,
    extrasOk,
    controlOk,
    readList,
    EXTRAS,
    causeOf
  };
})();
