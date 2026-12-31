// V3 frame/lib (propriétaire : frame) — la pastille de progression des travaux du lanceur (lot 1, maquette BON de l'ergonome, 15 déc. 2026).
// Un travail du lanceur qui court se dit à UNE place permanente, la pastille de l'en-tête (téléphone : la bande #fLimit, qui cède à tout avertissement existant) : « Procédures · Construire — 117 sur 141 », avec un filet d'avancement ;
// jamais de fenêtre. La toucher ouvre Réglages › État, qui dessine la liste des travaux EN ENTIER (même dessin que la carte « Travaux du lanceur » : frame/lib/jobs_view.js `lineHtml`), avec « Arrêter ».
// UNE lecture : le lecteur EXISTANT de frame/lib/launcher.js (celui de « Travaux du lanceur (n) », `busy.list()`, borné à 1,5 s) ; le cadre ne lit pas en plus le travail suivi : done, total, unit, step et le rang sont sur chaque entrée de regen/list.
// Temps de réponse mesuré par BUGS (listing() dans le processus du lanceur, 15 déc. 2026) : médiane 0,04 ms, maximum 0,29 ms, 5 Kio de JSON ; l'aller-retour HTTP pendant une construction viendra avec leur mesure 2a.
// Quand : seulement la page visible, seulement sur le poste qui a le lanceur (jamais depuis un appareil appairé), 5 s au repos, 2 s pendant un travail, tout de suite après un travail lancé par un geste de la page (événement « sog-job-start »).
// Un lanceur qui tarde ne fait pas disparaître la pastille : le dernier état reste. Le compte ne recule jamais (le plus haut vu pour un travail). « reprise » : un travail repris (tries > 0) le dit jusqu'à ce que son compte avance.
// La fin d'un travail : sa vue (GET regen/job?id=, UNE lecture, sans suivi) donne l'état et le compte constaté : une notification d'une ligne, où que soit le pilote ; un échec : la pastille reste orange jusqu'à ce que le détail ait été ouvert,
// puis revient à l'état de synchronisation ; la ligne de l'échec reste dans le bloc d'état. Ce que la pastille dit n'est que ce que le lanceur dit : jamais un nombre inventé (sans total : un filet sans mesure et la durée, jamais de « temps restant »).
// Script classique (window.FrameJobsPill), chargé après frame/lib/jobs_view.js. `start(deps)` : deps = { jobs: () => ctx.launcher du cadre (ou null), request: (route, opts) → { status, body } | null, t, me: () => trigramme, notify, ask, changed: () => void }.
(function() {
  'use strict';
  const ROOT = new URL('../../', document.currentScript.src).href;
  // les travaux dont le CADRE dit l'échec (l'ergonome, 17 déc. 2026 : une fin est dite par le cadre, une fois, sur toute page) : « ensemble|verbe » → le module
  // qui donne la phrase (meta.jobFail) et ne notifie plus cette fin. Liste FERMÉE : un verbe n'y entre que quand son module s'est tu (sinon deux notes).
  const FAIL_SAID = {
    'base|charts-build': 'data'
  };
  const EVERY_IDLE = 5000,
    EVERY_RUN = 2000,
    KEY = 'sogFrame:jobFail',
    BACK = 'sogFrame:jobsReturn';
  const tx = (...r) => Object.freeze(r);
  const T = {
    back: tx('← Retour', '← Back', '← Zurück', '← Volver'),
    report: tx('Signaler', 'Feedback', 'Melden',
      'Informar') // l'action de la note « fichier des lectures refusé trop de fois » : la même que le bouton du manuel (help.js)
  };
  // les noms FERMÉS que `result.aside` d'une lecture des cartes peut porter (AeroDB, base/charts-build : les fichiers de ce poste gardés à côté) ; aucun autre nom n'est dit
  const ASIDE = ['pages', 'local-sources'];
  const asideSaid = new Set(); // les travaux dont la note « gardé à côté » a été dite : UNE fois par travail
  let deps = null,
    cache = {
      k: null,
      L: null
    },
    list = null, // la liste revalidée (FrameJobsView.accept), null : aucune
    work = null, // ce que dit la pastille : V.work(...)
    timer = 0,
    busy = false,
    redo = false, // un départ est venu pendant une lecture : elle a pu partir avant lui, une nouvelle suit
    kicked = 0,
    again = null, // { id, done } : un travail repris dont le compte n'a pas encore avancé
    fail = null, // { id, name, at, seen } : l'échec, jusqu'à ce que le détail ait été ouvert
    sig = '';
  const said =
    new Set(), // les travaux dont la page dit elle-même le résultat (le geste l'a déclaré au lancement : `announced`, l'événement sog-job-start) : leur fin de réussite ne notifie pas ; leur échec, si
    hw = new Map(), // le plus haut compte vu par travail
    running = new Map(), // id → { name, key } : ce qui courait à la lecture d'avant (pour voir ce qui vient de finir)
    asked =
    new Map(); // id → { name, key, left } : lancé par la page (sog-job-start), pas encore vu dans la liste ; les verbes de FAIL_SAID seulement
  try {
    fail = JSON.parse(sessionStorage.getItem(KEY) || 'null');
  } catch {
    fail = null;
  }
  const V = () => window.FrameJobsView,
    opts = () => ({
      t: deps.t,
      me: deps.me(),
      again: again?.id
    }),
    launcher = () => {
      const k = deps.key?.();
      if (cache.k !== k || !cache.L) cache = {
        k,
        L: deps.jobs()
      };
      return cache.L;
    };
  const jobsOf = l => l ? [l.place, l.side, ...l.reads].filter(Boolean) : [];
  const save = () => {
    try {
      if (fail) sessionStorage.setItem(KEY, JSON.stringify(fail));
      else sessionStorage.removeItem(KEY);
    } catch {
      /* stockage de session refusé : l'échec reste dans la page */
    }
  };
  /** La note rouge d'un échec : la phrase du module (meta.jobFail['set/verbe'] : quatre langues, ou { '': …, cause: … } choisi par result.cause, liste close
   *  du module), sinon « {travail} : échec. Signalez-le. » ; des phrases entières, rien n'est composé ; jamais le texte de l'exception.
   *  La CAUSE que le lanceur pose à la fin du travail (`closed`, un des six mots de frame/lib/job_cause_words.js) règle l'ORDRE (l'ergonome, 29 déc. 2026) : 1) la phrase du module POUR CETTE CAUSE, 2) la phrase commune de la cause
   *  (offline, unreachable, refused, unreadable), 3) la phrase du module sans cause, 4) la phrase générique ; pour `internal` ou une cause absente, 2) n'existe pas ; `input` : seulement le module, sans phrase de lui, rien. */
  async function sayFail(id, name, key, res, closed = '') {
    const cause = [res?.cause, res?.reason].find(c => typeof c === 'string' && c), // la cause (liste close du module), sinon la raison
      e = await import(new URL(`modules/${FAIL_SAID[key]}/meta.js`, ROOT).href).then(x => x.meta?.jobFail?.[key.replace('|', '/')], () => null),
      table = e && typeof e === 'object' && !Array.isArray(e),
      pick = c => Array.isArray(e) ? e : table ? e[typeof c === 'string' && Object.hasOwn(e, c) ? c : ''] : null,
      ok = x => Array.isArray(x) && x.length === 4 && x.every(s => typeof s === 'string' && s),
      n = Number.isSafeInteger(res?.limit) && res.limit > 0 && res.limit < 1e6 ? res.limit : 0,
      fs = V().failSay(closed),
      own = c => table && c && Object.hasOwn(e, c) && ok(e[c]) ? e[c] :
      null; // la phrase du module pour CETTE cause (une table { cause: phrase }), sinon null
    // « {n} » (« refusé {n} fois de suite ») : le nombre que le lanceur donne ; sans nombre lisible, la phrase générale (jamais « {n} » à l'écran)
    let r = own(fs.cause);
    const common = !r && fs
      .common; // la phrase commune de la cause : l'action « Signaler » du module (fichier refusé trop de fois) ne va pas avec elle
    r ||= (common ? fs.row : null) || pick(cause);
    if (ok(r) && r.some(s => s.includes('{n}')) && !n) r = pick('');
    if (!ok(r) && fs.silent) return; // `input` : le module qui a reçu le geste le dit, le cadre n'a rien à dire
    deps.notify(ok(r) ? deps.t(r, {
      n,
      name
    }) : deps.t(V().T.endFailed, {
      name
    }), 'err', {
      key: `job-fail-${id}`,
      ...(cause === 'aside-full' && !common ? {
        action: {
          label: deps.t(T.report),
          run: () => {
            location.hash = '#signaler';
          }
        }
      } : {})
    });
  }
  /** La note de SUCCÈS « le fichier des lectures de ce poste était refusé : il est gardé à côté » : `result.aside` (noms fermés ASIDE), UNE fois par travail, la phrase du module (meta.jobNote['set/verbe'].aside) ;
   *  jamais un chemin ni un nom de fichier ; sans phrase du module ou sans nom de la liste : rien n'est dit. */
  async function sayAside(id, key, res) {
    if (!FAIL_SAID[key] || asideSaid.has(id) || !Array.isArray(res?.aside) || !res.aside.some(a => ASIDE.includes(a))) return;
    asideSaid.add(id);
    const r = await import(new URL(`modules/${FAIL_SAID[key]}/meta.js`, ROOT).href).then(x => x.meta?.jobNote?.[key.replace('|', '/')]?.aside, () => null);
    if (Array.isArray(r) && r.length === 4 && r.every(s => typeof s === 'string' && s)) deps.notify(deps.t(r), 'ok', {
      key: `job-aside-${id}`
    });
  }
  /** La fin d'un travail vu courir ou lancé par la page : sa vue, une fois, dit comment il a fini. Ne lève jamais ; sans fin lue (lanceur relancé, travail oublié) : rien n'est dit, faux. */
  async function finished(id, name, key, read = false, auto = false, seen = {}) {
    const res = await deps.request(`regen/job?id=${encodeURIComponent(id)}`).catch(() => null),
      v = res && res.status < 400 && res.body && typeof res.body === 'object' ? res.body : null;
    if (!v || !['done', 'error', 'cancelled'].includes(v.state)) return false;
    const announced = said.delete(id); // la page l'a dit elle-même : la fin de réussite se tait (l'échec reste dit plus bas)
    // la FIN d'une mise à jour de données, dite à qui l'a demandée (la veille d'un vol, frame/lib/need_kit.js : un besoin dont le travail a ÉCHOUÉ chez l'éditeur n'est pas redemandé au démarrage) : l'issue que la vue du travail
    // donne déjà (état, résultat, arguments), aucune route de plus ; les zones sont celles de la demande, revalidées
    if (key === 'base|update' && v.state !== 'cancelled') window.dispatchEvent?.(new CustomEvent('sog-job-end', {
      detail: {
        set: 'base',
        verb: 'update',
        why: typeof(v.why ?? seen.why) === 'string' ? v.why ?? seen.why :
        '', // la vue du travail, sinon ce que la liste en disait quand il courait
        zones: (Array.isArray(v.args?.zones) ? v.args.zones : Array.isArray(seen.zones) ? seen.zones : []).filter(z =>
          typeof z === 'string' && /^[A-Za-z0-9_-]{1,12}$/
          .test(z)).slice(0, 12).map(z => z.toLowerCase()),
        ok: v.state === 'done' && v.result?.ok !== false,
        cause: v.state === 'done' && v.result?.ok !== false ? '' : V().failCause(v
          .cause), // la CAUSE de l'échec (liste fermée de six, lanceur), '' sans échec ou sans cause lisible
        name
      }
    }));
    if (FAIL_SAID[key] && (v.state === 'error' || (v.state === 'done' && v.result?.ok === false))) await sayFail(id, name, key, v
      .result, V().failCause(v.cause));
    else if (v.state === 'done') await sayAside(id, key, v.result);
    if (v.state === 'error') {
      fail = {
        id,
        name,
        at: Date.now(),
        seen: false
      };
      save();
    } else if (!(v.state === 'done' && v.result?.ok === false)) {
      // (un travail « done » dont le résultat dit ok: false n'a pas abouti : ni « terminé » ni un compte, la page du verbe dit l'échec — une seule note)
      if (fail && fail.name === name) fail = null; // le même travail a fini sans échec : la ligne de l'échec n'a plus d'objet
      save();
      // cédé à un geste du pilote (cancelled + yielded) : il sera repris seul, ce n'est pas une fin
      // une QUESTION du lanceur (read) qui finit bien se tait : elle ne compte rien ; si elle ÉCHOUE, rien n'est changé ici (la branche d'échec plus haut, et l'écran qui l'a posée la dit par sa cause)
      // une relecture AUTOMATIQUE se tait aussi : elle ne notifie jamais sa fin. Le drapeau vient de la liste, lu pendant que le travail courait
      // (la vue du travail ne le porte pas) ; son échec, lui, reste dit plus haut
      if (!(v.state === 'cancelled' && v.yielded === true) && !read && !auto && !announced) {
        const say = V().endSay(v, name, opts());
        if (say) deps.notify(say, 'info');
      }
    }
    deps.changed();
    return true;
  }
  /** Une lecture appliquée : la pastille, les travaux finis. */
  function apply(next) {
    const jobs = jobsOf(next);
    // le compte ne recule jamais : le plus haut vu pour ce travail
    for (const j of jobs) {
      j.done = Math.max(j.done, hw.get(j.id) || 0);
      hw.set(j.id, j.done);
    }
    const keyOf = j => `${j.set}|${j.verb}`,
      now = new Map(jobs.map(j => [j.id, {
        name: V().nameOf(j, opts()),
        key: keyOf(j),
        read: j.read,
        auto: j.auto,
        why: j.why,
        zones: j.args.zones
      }])),
      queued = new Set((next?.queue || []).map(
        keyOf)); // une demande de même sorte remise en file : le travail a été cédé à un geste, il repart seul, ce n'est pas une fin
    for (const [id, r] of running)
      if (!now.has(id)) {
        hw.delete(id);
        if (!queued.has(r.key)) void finished(id, r.name, r.key, r.read, r.auto, r);
      }
    // un travail lancé par la page et fini avant toute lecture (un échec immédiat) : sa fin est lue quand même
    for (const [id, r] of asked)
      if (now.has(id)) asked.delete(id);
      else if (!queued.has(r.key)) {
      asked.delete(id);
      void finished(id, r.name, r.key).then(said => said || --r.left < 1 || asked.set(id, r));
    }
    running.clear();
    for (const [id, r] of now) running.set(id, r);
    // un travail du MÊME NOM repart (« Réessayer ») : l'échec d'avant n'a plus d'objet, la bande dit celui qui tourne ; s'il échoue à son tour, `finished` pose le nouvel échec, et il se montre
    if (fail && [...now.values()].some(r => r.name === fail.name)) {
      fail = null;
      save();
    }
    const first = jobs[0];
    if (first && first.tries > 0) {
      if (!again || again.id !== first.id) again = {
        id: first.id,
        done: first.done
      };
      else if (first.done > again.done) again = null; // le compte a avancé : « reprise » s'efface
    } else again = null;
    list = next;
    work = next ? V().work(next, opts()) : null;
    const s = JSON.stringify([work, fail && !fail.seen, V().view(next, opts()).lines.length]);
    if (s !== sig) {
      sig = s;
      deps.changed();
    }
  }
  async function read(hard) {
    clearTimeout(timer);
    timer = 0;
    if (busy) redo ||= hard === true;
    if (!deps || busy) return;
    const L = launcher();
    if (!L?.busy?.list) {
      if (list || work) {
        list = work = null;
        deps.changed();
      }
      return; // sans lanceur : aucune lecture, aucune minuterie (un lanceur détecté plus tard relance la lecture)
    }
    if (deps.state?.() === 'down') {
      // le lanceur ne répond plus : la veille du cadre (toutes les 8 s) le cherche, UNE pour la pastille et l'annonce ; son retour (frame-launcher) relance la lecture
      if (list || work) {
        list = work = null;
        deps.changed();
      }
      return;
    }
    if (document.hidden) return; // rien n'est lu page cachée ; le retour au premier plan relit tout de suite
    busy = true;
    let r = null;
    // un travail démarré par un geste (hard) : la lecture est NEUVE, celle de la seconde d'avant ne le voit pas
    const min = hard === true ? 0 : 1000;
    try {
      r = await L.busy.list({
        min,
        quiet: true
      });
    } catch {
      r = null;
    }
    busy = false;
    if (r?.ok) apply(r.body && V().accept(r.body));
    // un lanceur qui tarde : le dernier état reste
    if (redo) {
      redo = false;
      timer = setTimeout(() => read(true), 0);
    } else timer = setTimeout(read, work ? EVERY_RUN : EVERY_IDLE);
  }
  const kick = hard => {
    if (!deps) return;
    clearTimeout(kicked);
    kicked = setTimeout(() => read(hard === true), 150);
  };
  /** Pose le lecteur (une fois) : il prend ce que le cadre donne (`window.SogFrame` : t, notify, ask, launcherParts, repaint). */
  function start() {
    const A = window.SogFrame;
    if (deps || !A?.launcherParts) return;
    const [jobs, key, request, me, state] = A.launcherParts();
    deps = {
      jobs,
      key,
      request,
      me,
      state,
      t: A.t,
      notify: A.notify,
      ask: A.ask,
      changed: A.repaint
    };
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden) kick();
    });
    window.addEventListener('sog-job-start', e => {
      const d = e.detail || {},
        key = `${d.set}|${d.verb}`;
      if (d.announced === true && /^[A-Za-z0-9]{1,40}$/.test(d.id)) {
        if (said.size >= 64) said.delete(said.values().next().value);
        said.add(d.id);
      }
      if (FAIL_SAID[key] && /^[A-Za-z0-9]{1,40}$/.test(d.id) && V()) asked.set(d.id, {
        key,
        name: V().nameOf({
          set: d.set,
          verb: d.verb,
          charts: d.verb === 'charts-build', // le même nom que vu courir (« Cartes · Lire »)
          args: {
            zones: [],
            icao: '',
            level: 0,
            levels: []
          }
        }, opts()),
        left: 5
      });
      kick(true);
    });
    window.addEventListener('frame-launcher', kick); // un lanceur détecté après le démarrage
    window.addEventListener('hashchange', () => {
      if (!/^#settings(\?|$)/.test(location.hash)) try {
        sessionStorage.removeItem(BACK); // le pilote a quitté les Réglages autrement que par « ← Retour » : plus de point de retour
      } catch {
        /* rien */
      }
    });
    read();
  }
  /** Ce que la pastille dit : { state: 'work' | 'workfail', label, fil } ou null (la pastille garde l'état de synchronisation). */
  function pill() {
    if (fail && !fail.seen) return {
      state: 'workfail',
      label: deps.t(V().T.pillFail, {
        name: fail.name
      }),
      fil: null
    };
    if (work) return {
      state: 'work',
      label: work.label,
      fil: work.fil
    };
    return null;
  }
  /** Le filet d'avancement au pied de la pastille `b` (#fSync) : posé, mis à jour ou retiré, sans écrire ce qui ne change pas. */
  function mark(b, W) {
    let f = b.querySelector('.f-fil');
    if (!W || W.state !== 'work') return void f?.remove();
    if (!f) {
      f = document.createElement('span');
      f.className = 'f-fil';
      b.append(f);
    }
    if (f.toggleAttribute('data-none', W.fil === null) !== (W.fil === null)) f.toggleAttribute('data-none', W.fil === null);
    const v = W.fil === null ? '' : `${W.fil}%`;
    if (f.style.getPropertyValue('--fil') !== v) v ? f.style.setProperty('--fil', v) : f.style.removeProperty('--fil');
  }
  /** La bande #fLimit à 760 px et moins (la pastille y est cachée) : le point, le texte (posé par l'appelant) et le filet ; `W` null : la bande n'est pas à nous (un avertissement existant gagne : jamais deux bandes). */
  function band(bar, W) {
    if (!W) {
      if (bar.hasAttribute('data-work')) {
        bar.removeAttribute('data-work');
        bar.removeAttribute('data-fail');
        bar.querySelector('.f-dot')?.remove();
        bar.querySelector('.f-fil')?.remove();
      }
      return;
    }
    if (!bar.hasAttribute('data-work')) {
      bar.setAttribute('data-work', '');
      bar.prepend(Object.assign(document.createElement('i'), {
        className: 'f-dot'
      }));
      bar.append(Object.assign(document.createElement('span'), {
        className: 'f-fil'
      }));
      bar.onclick = () => go();
    }
    if (bar.hasAttribute('data-fail') !== (W.state === 'workfail')) bar.toggleAttribute('data-fail', W.state === 'workfail');
    const f = bar.querySelector('.f-fil'),
      v = W.fil === null ? '' : `${W.fil}%`;
    if (f.hasAttribute('data-none') !== (W.fil === null)) f.toggleAttribute('data-none', W.fil === null);
    if (f.dataset.v !== v) {
      f.dataset.v = v;
      f.innerHTML = '<i></i>';
      if (v) f.style.setProperty('--fil', v);
      else f.style.removeProperty('--fil');
    }
  }
  /** La pastille (ou la bande) touchée, tant qu'elle parle d'un travail : ouvre Réglages › État ; vrai si c'était à nous. */
  function go() {
    if (!deps || !pill()) return false;
    opened();
    location.hash = '#settings?card=status';
    return true;
  }
  /** La ligne du bloc d'état de Réglages : { k: 'jobs', html } ou null (la ligne « Travaux du lanceur (n) » reste alors). */
  function row(esc) {
    const html = deps ? blockHtml(esc) : '';
    return html ? {
      k: 'jobs',
      html
    } : null;
  }
  /** Un toucher dans le bloc d'état : « Arrêter » (`data-jobs-act`) ou « ← Retour » (`data-jobs-back`) ; vrai si c'était à nous. */
  function click(e) {
    const a = e.target.closest?.('[data-jobs-act]'),
      b = e.target.closest?.('[data-jobs-back]');
    if (a && !a.disabled) void stop(a.dataset.job);
    else if (b) goBack();
    return !!(a || b);
  }
  /** La liste des travaux, dessinée pour le bloc d'état de Réglages (HTML) : titre « 1 en cours · 1 en attente », une ligne par travail avec « Arrêter » ; la ligne de l'échec reste ; '' sans rien à dire. */
  function blockHtml(esc) {
    const v = V(),
      view = list ? v.view(list, opts()) : null,
      lines = view && jobsOf(list).length ? view.lines :
    [], // un bloc seulement si un travail court (des verrous ou des demandes mises de côté seuls : la ligne « Travaux du lanceur (n) » reste)
      failLine = fail ? `<li class="f-job"><div class="f-job-txt"><span class="f-job-warn">${esc(deps.t(v.T.failLine, {
        name: fail.name,
        why: ''
      }))}</span></div></li>` : '';
    if (!lines.length && !failLine) return '';
    const back = readBack() ? `<button type="button" class="f-job-back" data-jobs-back>${esc(deps.t(T.back))}</button>` : '';
    return `${back}<h3>${esc(deps.t(v.T.title))}${view?.sum && lines.length ? ` · ${esc(view.sum)}` : ''}</h3><ul class="f-jobs">${lines.map(l => v.lineHtml(l, deps.t, esc, {
      stop: true
    })).join('')}${failLine}</ul>`;
  }
  /** La pastille touchée : le détail est ouvert, l'échec (orange) n'a plus à rester ; le point de retour est gardé (l'écran d'où l'on vient et l'endroit de la page). */
  function opened() {
    if (fail && !fail.seen) {
      fail.seen = true;
      save();
      deps.changed();
    }
    if (/^#settings(\?|$)/.test(location.hash)) return; // déjà dans les Réglages : le retour garde l'écran d'origine déjà noté
    try {
      sessionStorage.setItem(BACK, JSON.stringify({
        hash: location.hash,
        y: Math.round(window.scrollY || document.scrollingElement?.scrollTop || 0)
      }));
    } catch {
      /* rien */
    }
  }

  function readBack() {
    try {
      const b = JSON.parse(sessionStorage.getItem(BACK) || 'null');
      return b && typeof b.hash === 'string' && /^#[a-z0-9_?=&.\-/]{0,200}$/i.test(b.hash) ? b : null;
    } catch {
      return null;
    }
  }
  /** « ← Retour » : l'écran d'où l'on vient, au même endroit de la page. */
  function goBack() {
    const b = readBack();
    if (!b) return;
    try {
      sessionStorage.removeItem(BACK);
    } catch {
      /* rien */
    }
    location.hash = b.hash;
    let n = 0;
    const put = () => {
      window.scrollTo(0, b.y);
      if (Math.abs((window.scrollY || 0) - b.y) > 2 && ++n < 20) setTimeout(put, 100); // l'écran se redessine d'abord
    };
    setTimeout(put, 120);
  }
  /** « Arrêter » : la même question que la carte « Travaux du lanceur » pour un arrêt propre (la conséquence dite), puis l'annulation ; la liste est relue ensuite. */
  async function stop(id) {
    const v = V(),
      view = list ? v.view(list, opts()) : null,
      l = view?.lines.find(x => x.id === id);
    if (!l || l.cancel === 'none') return;
    if (l.cancel === 'clean' && !await deps.ask([deps.t(v.T.askOne), l.name, l.effect].filter(Boolean), {
        ok: deps.t(v.T.okOne),
        cancel: deps.t(v.T.keep),
        danger: true
      })) return;
    const r = await deps.request('regen/job/cancel', {
      json: {
        id,
        via: 'list',
        author: deps.me()
      }
    }).catch(() => null);
    const b = r?.body;
    if (!r) deps.notify(deps.t(v.T.failed), 'warn');
    else if (b?.reason === 'forbidden') deps.notify(v.refusal(b.cause, opts()) || deps.t(v.T.failed), 'warn');
    else if (b?.ok !== true) deps.notify(deps.t(v.T.gone), 'info');
    kick();
  }
  window.FrameJobsPill = Object.freeze({
    start,
    kick,
    pill,
    mark,
    band,
    go,
    row,
    click,
    hasBack: () => !!readBack(),
    blockHtml,
    opened,
    goBack,
    stop
  });
})();
