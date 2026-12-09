// V3 frame/lib — la surveillance des tâches longues et le profil de la page (SOG-0430), sortis de frame/app.js sans changement de comportement (commit :recycle: du 10 décembre 2026 : app.js
// dépassait son plafond de lignes, tests/v3/cases/repo.py I65). Le cadre le charge au démarrage (window.SogFrame.longTasks / profiler / setProfiler et le diagnostic de Réglages viennent d'ici) :
//   longTasksOf(routes) → { longState, profilerState, setProfiler, watchLongTasks, watchProfiler } ; `routes()` rend la liste des dernières adresses routées ({ t, h }) du cadre, d'où vient l'écran d'une tâche.
// Tout le reste (clés de stockage, bornes, règles de confidentialité du profil) est dit dans les commentaires ci-dessous, tels qu'ils étaient dans app.js.

export function longTasksOf(routes) {
  // ---- la surveillance des tâches longues (SOG-0430, « la page se fige ») : le navigateur dit lui-même quand le fil de la page est resté occupé (PerformanceObserver « longtask », 50 ms
  // et plus) ; on garde celles de 100 ms et plus — durée, instant, écran ouvert à ce moment — dans le diagnostic LOCAL de l'appareil (localStorage de ce navigateur : jamais écrit dans
  // les données ni synchronisé), les cent dernières, copiées par le bouton « Copier le diagnostic » (page.longTasks). Un observateur d'événement (pas de minuteur, rien n'est réécrit) ;
  // le stockage est écrit après coup (une seconde), et tout de suite pour une tâche d'une seconde ou plus (un onglet qui plante ne laisserait rien).
  const LONG_KEY = 'sog-frame-longtasks',
    LONG_MAX = 100,
    LONG_MIN_MS = 100,
    LONG_NOW_MS = 1000;
  const longTasks = {
    count: 0, // celles de cette page, vues depuis son chargement (la liste, elle, garde aussi celles des pages d'avant)
    worstMs: 0,
    list: [] // [{ at (ISO), ms, screen, page }] la plus récente en tête ; page : 'now' = cette page, sinon une page d'avant
  };
  try {
    const kept = JSON.parse(localStorage.getItem(LONG_KEY) || '[]');
    if (Array.isArray(kept)) longTasks.list = kept.filter(e => e && typeof e.at === 'string' && Number.isFinite(+e.ms)).slice(0, LONG_MAX)
      .map(e => ({
        at: e.at.slice(0, 30),
        ms: Math.round(+e.ms),
        screen: String(e.screen || '').slice(0, 40),
        page: 'before'
      }));
  } catch {
    /* stockage indisponible ou illisible : la liste repart vide */
  }
  let longSave = 0;
  const longStore = () => {
    clearTimeout(longSave);
    longSave = 0;
    try {
      localStorage.setItem(LONG_KEY, JSON.stringify(longTasks.list.map(e => ({
        at: e.at,
        ms: e.ms,
        screen: e.screen
      }))));
    } catch {
      /* stockage indisponible : le diagnostic de cette page garde la liste en mémoire */
    }
  };
  /** L'écran de l'instant `when` (ms epoch) : la dernière adresse routée avant lui, sinon l'adresse en cours ; le nom de l'écran seul (jamais ce qui suit « ? »). */
  const screenAt = when => {
    const r = [...routes()].reverse().find(e => e.t <= when);
    return String(r ? r.h : location.hash).slice(1).split('?')[0].slice(0, 40) || '(home)';
  };
  /** Ce que le diagnostic en dit (et window.SogFrame.longTasks) : une copie, jamais la liste vivante. */
  const longState = () => ({
    count: longTasks.count,
    worstMs: longTasks.worstMs,
    list: longTasks.list.map(e => ({
      ...e
    }))
  });

  // ---- le profil de la page pendant une tâche très longue (SOG-0430, A2) : l'API de profilage du navigateur (JS Self-Profiling : `Profiler`, qui exige l'en-tête `Document-Policy: js-profiling` sur le document,
  // posé par le lanceur sur les seules pages HTML) échantillonne le fil de la page à 10 ms dans un tampon borné ; une tâche de LONG_PROFILE_MS et plus (l'observateur ci-dessus) arrête le profil, le RÉDUIT aux quinze
  // fonctions où le fil a passé le plus de temps (nom ≤ 80 signes, chemin de NOS scripts sans origine ni requête ni fragment, ligne, nombre d'échantillons : jamais un argument ni une valeur, le profileur n'en donne
  // pas) et le garde dans le diagnostic LOCAL (localStorage, cinq au plus, jamais envoyé : aucun appel réseau n'en dépend). Sans `Profiler` (page servie sans l'en-tête, vieux cache, autre navigateur) ou avec le
  // réglage éteint (localStorage `sog-frame-profiler` = « off ») : rien ne tourne, la page ne s'en aperçoit pas. Arrêté quand la page est cachée (ni batterie ni tampon rempli de rien).
  const PROFILE_KEY = 'sog-frame-profiles',
    PROFILE_SWITCH = 'sog-frame-profiler',
    PROFILE_MAX = 5,
    PROFILE_TOP = 15,
    PROFILE_EVERY_MS = 10,
    PROFILE_BUFFER = 6000,
    LONG_PROFILE_MS = 1000;
  const profiles = {
    state: 'unavailable', // 'running' | 'idle' (page cachée) | 'off' (réglage) | 'unavailable' (pas de Profiler, ou l'en-tête manque)
    list: [] // [{ at, ms, screen, samples, top: [{ fn, file, line, n }] }], la plus récente en tête
  };
  try {
    const kept = JSON.parse(localStorage.getItem(PROFILE_KEY) || '[]');
    if (Array.isArray(kept)) profiles.list = kept.filter(e => e && typeof e.at === 'string' && Array.isArray(e.top)).slice(0, PROFILE_MAX)
      .map(e => ({
        at: e.at.slice(0, 30),
        ms: Math.round(+e.ms) || 0,
        screen: String(e.screen || '').slice(0, 40),
        samples: Math.round(+e.samples) || 0,
        top: e.top.slice(0, PROFILE_TOP).map(f => ({
          fn: String(f?.fn ?? '').slice(0, 80),
          file: String(f?.file ?? '').slice(0, 80),
          line: Math.round(+f?.line) || 0,
          n: Math.round(+f?.n) || 0
        }))
      }));
  } catch {
    /* stockage indisponible ou illisible : aucune trace gardée */
  }
  let profiler = null,
    held =
    null; // le profil que le navigateur a arrêté parce que son tampon était plein (une tâche de plus de 60 s) : gardé pour la tâche qui finit
  const profilerOff = () => {
    try {
      return localStorage.getItem(PROFILE_SWITCH) === 'off';
    } catch {
      return false;
    }
  };
  /** Un nom de fonction ou de fichier du profil : texte sans caractère de contrôle, court. */
  const profText = (s, n) => String(s ?? '').replace(/[\u0000-\u001f\u007f\p{Cf}]/gu, ' ').trim().slice(0, n);
  /** Le chemin d'un de NOS scripts (même origine) sans origine, requête ni fragment ; « (other) » pour tout autre. */
  const profPath = url => {
    try {
      const u = new URL(String(url), location.href);
      return u.origin === location.origin ? profText(u.pathname, 80) : '(other)';
    } catch {
      return '(other)';
    }
  };
  /** Les quinze fonctions où le fil a passé le plus de temps entre `from` et `to` (ms de la page) : { samples, top }. */
  function reduceProfile(trace, from, to) {
    const stacks = Array.isArray(trace?.stacks) ? trace.stacks : [],
      frames = Array.isArray(trace?.frames) ? trace.frames : [],
      resources = Array.isArray(trace?.resources) ? trace.resources : [],
      counts = new Map();
    let samples = 0;
    for (const s of Array.isArray(trace?.samples) ? trace.samples : []) {
      if (!(s?.timestamp >= from && s.timestamp <= to)) continue;
      const frame = frames[stacks[s.stackId]?.frameId];
      samples++;
      const key = frame ? `${frame.name}\u0000${frame.resourceId}\u0000${frame.line}` : '\u0000';
      const c = counts.get(key);
      if (c) c.n++;
      else counts.set(key, {
        frame,
        n: 1
      });
    }
    const top = [...counts.values()].sort((a, b) => b.n - a.n).slice(0, PROFILE_TOP).map(({
      frame,
      n
    }) => ({
      fn: profText(frame?.name || '(anonymous)', 80),
      file: frame && Number.isInteger(frame.resourceId) && resources[frame.resourceId] != null ? profPath(resources[frame
        .resourceId]) : '(native)',
      line: Math.max(0, Math.round(+frame?.line) || 0),
      n
    }));
    return {
      samples,
      top
    };
  }

  /** Le profileur est-il permis ? Le navigateur en a un ET la page porte la balise que le lanceur pose avec l'en-tête `Document-Policy: js-profiling` (sans elle, créer le profileur écrirait une erreur dans la console) ; une copie du service worker garde l'en-tête et la balise ensemble. */
  const profilerAble = () => typeof Profiler === 'function' && !!document.querySelector('meta[name="sog-js-profiling"]');

  function profilerStart() {
    if (profiler || profilerOff() || document.hidden) return;
    if (!profilerAble()) return void(profiles.state = 'unavailable');
    try {
      const p = new Profiler({
        sampleInterval: PROFILE_EVERY_MS,
        maxBufferSize: PROFILE_BUFFER
      });
      p.addEventListener?.('samplebufferfull', () => {
        if (profiler !== p) return;
        profiler =
          null; // le tampon est plein (une tâche de plus de 60 s) : un nouveau profil repart ; celui-ci est GARDÉ pour la tâche qui finit (il porte son début, celui qui nomme la boucle) — l'événement arrive
        held = p.stop().catch(() =>
          null
        ); // quand la tâche est finie, avant que l'observateur de tâches longues la rapporte : sans cela le nouveau profil, vide, était pris pour celui de la tâche (SOG-0493 : trois tâches de 203 à 435 s sans profil)
        profilerStart();
      });
      profiler = p;
      profiles.state = 'running';
    } catch {
      profiler = null; // l'en-tête manque (NotSupportedError) : la page marche sans
      profiles.state = 'unavailable';
    }
  }

  function profilerStop() {
    const p = profiler;
    profiler = null;
    profiles.state = profilerOff() ? 'off' : profilerAble() ? 'idle' : 'unavailable';
    return p ? p.stop().catch(() => null) : Promise.resolve(null);
  }
  /** Une tâche de LONG_PROFILE_MS et plus vient de finir (début `e.startTime`, durée `e.duration`) : le profil est arrêté, réduit et gardé, un nouveau repart. */
  async function profileTake(e, at, screen) {
    if (!profiler) return;
    const trace = await profilerStop();
    profilerStart();
    const was = held; // le profil arrêté par un tampon plein pendant cette tâche, s'il y en a un
    held = null;
    let r = trace ? reduceProfile(trace, e.startTime, e.startTime + e.duration) : {
      samples: 0
    };
    if (!r.samples && was) {
      const full = await was;
      if (full) r = reduceProfile(full, e.startTime, e.startTime + e.duration);
    }
    if (!r.samples) return;
    profiles.list.unshift({
      at,
      ms: Math.round(e.duration),
      screen,
      ...r
    });
    profiles.list.length = Math.min(profiles.list.length, PROFILE_MAX);
    try {
      localStorage.setItem(PROFILE_KEY, JSON.stringify(profiles.list));
    } catch {
      /* stockage indisponible : le diagnostic de cette page garde la liste en mémoire */
    }
  }
  /** Allume ou éteint le profil (le réglage « Diagnostic » : localStorage de CE navigateur, jamais synchronisé). */
  function setProfiler(on) {
    try {
      if (on) localStorage.removeItem(PROFILE_SWITCH);
      else localStorage.setItem(PROFILE_SWITCH, 'off');
    } catch {
      /* stockage indisponible */
    }
    if (on) profilerStart();
    else void profilerStop();
    return profiles.state;
  }
  const profilerState = () => ({
    state: profiles.state,
    everyMs: PROFILE_EVERY_MS,
    list: profiles.list.map(e => ({
      ...e,
      top: e.top.map(f => ({
        ...f
      }))
    }))
  });

  function watchProfiler() {
    profilerStart();
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) void profilerStop();
      else profilerStart();
    });
  }

  function watchLongTasks() {
    if (typeof PerformanceObserver !== 'function' || !PerformanceObserver.supportedEntryTypes?.includes('longtask')) return;
    try {
      new PerformanceObserver(list => {
        let urgent = false,
          deep = null;
        for (const e of list.getEntries()) {
          const ms = Math.round(e.duration);
          if (ms < LONG_MIN_MS) continue;
          const when = Date.now() - (performance.now() - e.startTime);
          longTasks.count++;
          longTasks.worstMs = Math.max(longTasks.worstMs, ms);
          longTasks.list.unshift({
            at: new Date(when).toISOString(),
            ms,
            screen: screenAt(when),
            page: 'now'
          });
          if (ms >= LONG_NOW_MS) urgent = true;
          if (ms >= LONG_PROFILE_MS) deep = {
            e,
            at: new Date(when).toISOString(),
            screen: screenAt(when)
          };
        }
        if (deep) void profileTake(deep.e, deep.at, deep.screen); // le plus récent des profils longs de ce lot
        longTasks.list.length = Math.min(longTasks.list.length, LONG_MAX);
        if (urgent) longStore();
        else if (!longSave && longTasks.count) longSave = setTimeout(longStore, 1000);
      }).observe({
        type: 'longtask',
        buffered: true
      });
    } catch {
      /* un navigateur sans cette mesure : pas de surveillance, jamais d'erreur */
    }
  }

  return {
    longState,
    profilerState,
    setProfiler,
    watchLongTasks,
    watchProfiler
  };
}
