// V3 frame/lib — « le poste est occupé » (SOG-0658, décision de l'ergonome) : le lanceur ne fait qu'une opération longue à la fois ; un refus 409 « busy » porte `running` (l'opération en cours, que
// launcher.js `runningOf` ramène à des champs bornés), et Carburant et la Météo le jetaient. Ici, UNE phrase et UNE demande en attente, pour toute la suite. Calcul pur (aucune page) : les
// minuteries, la lecture du lanceur et la notification sont donnés par l'appelant ; launcher.js (ctx.launcher.busy) les branche.
//
// API :
//   opName(running, t) → « Base · Télécharger (fr, gb) » : le jeu et le verbe de l'opération en mots (la table OPS : les mots que la suite a déjà, ceux de Données pour la base), ses zones ; '' sans opération lisible.
//   busyText(running, t, fmtZ) → « Le poste est occupé : {opération}, depuis {heure}. Votre demande partira dès qu'il aura fini. » ; sans heure : sans « depuis » ; sans opération lisible : « Le poste
//     est occupé par une autre opération. … ». `t` : la traduction du cadre ([fr, …], {jetons}) ; `fmtZ(iso)` : l'heure UTC (frame/lib/time.js).
//   waiter({ free, show, hide, every, timer, life }) → { later(label, run, { key }), cancel(), pending() } : LA demande en attente de ce propriétaire (un seul par écran : une nouvelle
//     remplace l'ancienne) ; `later(label, run)` la dit (`show(label, cancel)` : « En attente : {label} » avec « Annuler »), puis interroge `free()` (vrai quand le poste est libre) toutes les
//     `every` ms ; libre : `hide()`, puis `run()` — la demande repart seule ; si `run` rend encore un refus « busy » (status 409 ou reason 'busy'), elle reste en attente. `cancel()` ou la fin
//     de `life` (AbortSignal : le démontage de l'écran) l'abandonne sans rien lancer.
//     SOG-0659 : une demande IDENTIQUE (même `key`, à défaut le même libellé) à celle qui attend ou qui repart n'entre pas dans la file (ni seconde note, la dernière relance est gardée) ; deux demandes différentes : la seconde remplace la première.
// Les textes (français seul, dette notée SOG-0680) : TX.

// Les mots de chaque opération : { jeu: [mot], verbe: [mot] } ; une table fermée, un jeu ou un verbe inconnu se dit tel que le lanceur le nomme.
export const SETS = {
  aircraft: 'Aéronefs',
  airline: 'Compagnie',
  base: 'Base',
  dfsproc: 'Procédures DFS',
  ground: 'Plan de sol',
  pdf: 'PDF',
  pelican: 'Pelican',
  proc: 'Procédures',
  recette: 'Recette',
  roadmap: 'Feuille de route',
  route: 'Route (RAD, FRA)',
  signalement: 'Signalements',
  state: 'État du poste',
  stats: 'Statistiques',
  vfr: 'Cartes VFR',
  weather: 'Météo',
  xplane: 'X-Plane'
};
export const VERBS = {
  build: 'Construire',
  'charts-build': 'Lire',
  compute: 'Calculer la route',
  coverage: 'Relever la couverture',
  cycle: 'Relever le cycle',
  'ead-fetch': 'Télécharger (EAD)',
  'eaip-fetch': 'Télécharger (eAIP)',
  fetch: 'Télécharger',
  'fra-points': 'Lire les points FRA',
  'import-rad': 'Importer',
  import: 'Importer',
  levels: 'Lire les niveaux',
  lnm: 'Lire Little Navmap',
  migrate: 'Migrer',
  'move-sources': 'Déplacer les sources',
  pickup: 'Prendre le fichier',
  priorities: 'Écrire les priorités',
  publish: 'Publier',
  purge: 'Purger',
  'rad-take': 'Télécharger le RAD',
  regions: 'Lire les régions',
  registry: 'Lire le registre',
  scan: 'Parcourir',
  state: 'Relever l’état',
  status: 'Relever l’état',
  'ukpkg-fetch': 'Télécharger (Royaume-Uni)',
  update: 'Mettre à jour',
  world: 'Prévision mondiale'
};
// SOG-0916 b (l'ergonome, 11 déc. 2026) : « Le lanceur est pris : Base · Construire (fr, gb), depuis 2 min. » — le nom du travail est celui du panneau des travaux (un travail porte un seul nom
// partout), « depuis » dit une DURÉE mise en forme par le cadre (jamais une heure), et « Votre demande partira dès qu'il aura fini. » ne se dit que si l'appelant relance vraiment sa demande
// (`waits`) : il n'y a pas de vraie file, un refus « busy » reste un refus. Quatre langues, à la source (les lignes passent par `t`).
const TX = {
  busy: ['Le lanceur est pris : {op}{since}.', 'The launcher is busy: {op}{since}.', 'Der Starter ist belegt: {op}{since}.',
    'El lanzador está ocupado: {op}{since}.'
  ],
  busyAny: ['Le lanceur est pris par une autre opération{since}.', 'The launcher is busy with another operation{since}.',
    'Der Starter ist mit einem anderen Vorgang beschäftigt{since}.',
    'El lanzador está ocupado con otra operación{since}.'
  ],
  since: [', depuis {d}', ', for {d}', ', seit {d}', ', desde hace {d}'],
  since2: [' depuis {d}', ' for {d}', ' seit {d}', ' desde hace {d}'],
  later: ['Votre demande partira dès qu’il aura fini.', 'Your request will start as soon as it has finished.',
    'Ihre Anfrage startet, sobald er fertig ist.',
    'Su solicitud saldrá en cuanto termine.'
  ],
  waiting: ['En attente : {label}', 'Waiting: {label}', 'Wartet: {label}', 'En espera: {label}'],
  cancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar'],
  jobs: ['Travaux du lanceur ({n})', 'Launcher jobs ({n})', 'Starter-Aufgaben ({n})', 'Trabajos del lanzador ({n})'],
  jobsNone: ['Travaux du lanceur', 'Launcher jobs', 'Starter-Aufgaben', 'Trabajos del lanzador'],
  // 15 déc. 2026 (BUGS l'a mesuré, l'ergonome a écrit les mots) : « le lanceur ne répond pas » ne se dit QUE de l'injoignable — un lanceur qui répond « pas de dépôt », qui travaille ou dont la réponse est illisible
  // ne répond pas moins. Une clé par état, quatre langues ; les phrases déjà écrites par la suite sont reprises telles quelles (unreachable : texts.js de Données ; refused : idem ; lan : stLan, que le cadre lit ici pour sa raison « lan », LC.BUSY_WORDS).
  stDown: ['Le lanceur ne répond pas : vérifiez qu’il est lancé.', 'The launcher does not answer: check that it is running.',
    'Der Starter antwortet nicht: prüfen Sie, ob er läuft.', 'El lanzador no responde: compruebe que está en marcha.'
  ],
  // 16 déc. 2026 (l'ergonome) : UN mot général, pour tout ce qui est reporté (une lecture, un envoi, un départ refusé), une seule clé ; {op} = « (Cartes · Lire) » avec son espace, ou rien quand le lanceur ne dit pas l'opération
  stBusy: ['Reporté : le lanceur travaille{op}.', 'Postponed: the launcher is working{op}.',
    'Verschoben: Der Starter arbeitet{op}.', 'Aplazado: el lanzador está trabajando{op}.'
  ],
  stUnread: ['Le lanceur a répondu, mais sa réponse n’a pas pu être lue.', 'The launcher answered, but its answer could not be read.',
    'Der Starter hat geantwortet, aber seine Antwort konnte nicht gelesen werden.',
    'El lanzador respondió, pero no se pudo leer su respuesta.'
  ],
  stRefused: ['Le lanceur n’accepte pas cette opération.', 'The launcher does not accept this operation.',
    'Der Starter akzeptiert diesen Vorgang nicht.', 'El lanzador no acepta esta operación.'
  ],
  stLan: ['Cette fonction n’est offerte que sur l’ordinateur où tourne le lanceur, pas sur un appareil appairé.',
    'This function is offered only on the computer that runs the launcher, not on a paired device.',
    'Diese Funktion gibt es nur auf dem Rechner, auf dem der Starter läuft, nicht auf einem gekoppelten Gerät.',
    'Esta función solo se ofrece en el ordenador que ejecuta el lanzador, no en un dispositivo emparejado.'
  ]
};
export const WORDS = Object.freeze({
  stDown: TX.stDown,
  stBusy: TX.stBusy,
  stUnread: TX.stUnread,
  stRefused: TX.stRefused,
  stLan: TX.stLan,
  waiting: TX.waiting,
  cancel: TX.cancel,
  jobs: TX.jobs,
  jobsNone: TX.jobsNone
});

const word = (table, k) => typeof k === 'string' && Object.hasOwn(table, k) ? table[k] : '';
export function opName(running, t) {
  const r = running && typeof running === 'object' ? running : null;
  if (!r || !r.verb) return '';
  // `t` (la traduction du cadre) : les mots sont ceux du panneau des travaux (FrameJobsView.SETS / VERBS, quatre langues) ; sans `t` ou sans le panneau, la table d'ici (français)
  const V = typeof t === 'function' ? globalThis.FrameJobsView : null,
    said = (rows, k) => Array.isArray(V?.[rows]?.[k]) ? t(V[rows][k]).replace(/\s*\([^)]*\)\s*$/, '') : '',
    names = globalThis.FrameJobsView?.zoneWords?.(Array.isArray(r.args?.zones) ? r.args.zones.slice(0, 12) : [], t) ||
    '', // les zones dites, jamais leur code (aerodb.zoneName)
    zones = names ? ` (${names})` : '',
    set = said('SETS', r.set) || word(SETS, r.set) || (typeof r.set === 'string' ? r.set : ''),
    verb = said('VERBS', r.verb) || word(VERBS, r.verb) || r.verb;
  return `${[set, verb].filter(Boolean).join(' · ')}${zones}`;
}
/** La ligne du panneau des travaux pour UN travail (`running`, ou une entrée de regen/list) : { name, dur, … } ; null sans le panneau (o.view) ou sans identifiant lisible. */
const lineOf = (r, t, o) => {
  const V = o.view,
    started = r && Number.isFinite(r.started) && r.started > 0 ? r.started : 0,
    age = started ? Math.max(0, Math.floor((Number.isFinite(o.now) ? o.now : Date.now()) / 1000 - started)) : null;
  return {
    age,
    line: r && r.id && V?.accept && V?.view ? V.view(V.accept({
      ok: true,
      place: {
        ...r,
        ...(age === null ? {} : {
          age
        })
      }
    }), {
      t
    }).lines[0] : null
  };
};
/** La phrase d'un refus « busy » : « Le lanceur est pris : Base · Construire (fr, gb), depuis 2 min. » ; `o.view` : FrameJobsView (le nom et la durée du panneau, une seule mise en forme ; sans lui,
 *  le nom de la table d'ici et pas de durée), `o.now` : l'heure en ms, `o.waits` : l'appelant relance sa demande (la phrase le dit, sinon elle se tait). */
export function busyText(running, t, o = {}) {
  const r = running && typeof running === 'object' ? running : null,
    {
      age,
      line
    } = lineOf(r, t, o),
    op = line?.name || opName(r, t),
    since = line && age !== null && line.dur ? t(op ? TX.since : TX.since2, {
      d: line.dur
    }) : '',
    said = op ? t(TX.busy, {
      op,
      since
    }) : t(TX.busyAny, {
      since
    });
  return o.waits === true ? `${said} ${t(TX.later)}` : said;
}

/** L'ÉTAT du lanceur d'après la réponse d'UNE demande (15 déc. 2026 : BUGS a mesuré qu'un poste neuf, sans dépôt de données, répond 200 en 2 ms `{ repo: false }` et que la page écrivait « le lanceur ne répond pas » ;
 *  l'ergonome : cette phrase est celle de l'injoignable SEUL). Calcul pur, sans réseau : `res` est ce que rend `request()` — null (pas de réponse), { status, body, unreadable? } —, `o.lan` : la page est servie à un
 *  appareil appairé (ses routes y sont refusées), `o.running` : le travail que le lanceur a dit en cours (409, ou regen/list lu par l'appelant). Rend { kind, tone, running? } :
 *    'ok'         — répond, rien à dire                                          (tone '')
 *    'norepo'     — répond (200) `repo: false` : data/ n'est pas un dépôt, ce n'est PAS un état de phrase : l'appelant dit sa propre ligne (tone '')
 *    'busy'       — 409 ou `running` : le lanceur travaille, la lecture est reportée (tone 'grey')
 *    'refused'    — HTTP ≥ 400 autre que 409, ou `ok: false` (ou appareil appairé)  (tone 'warn')
 *    'unreadable' — HTTP 200 dont le corps n'est pas lu                          (tone 'warn')
 *    'unreachable'— pas de réponse (exception du fetch, réseau, lanceur arrêté)   (tone 'warn') ; l'appelant peut la changer en 'busy' s'il lit un travail en cours (stateWith). */
export function stateOf(res, o = {}) {
  const b = res?.body && typeof res.body === 'object' && !Array.isArray(res.body) ? res.body : null,
    running = o.running && typeof o.running === 'object' ? o.running : b?.running && typeof b.running === 'object' ? b.running : null;
  if (o.lan) return {
    kind: 'refused',
    tone: 'warn',
    lan: true
  };
  if (!res) return running ? {
    kind: 'busy',
    tone: 'grey',
    running
  } : {
    kind: 'unreachable',
    tone: 'warn'
  };
  // une seule règle de « occupé », celle de waiter() : 409, ou la raison `busy` du corps (un geste atomique refusé n'a pas toujours le statut 409)
  if (res.status === 409 || b?.busy === true || b?.reason === 'busy' || (running && (res.status >= 500 || b?.ok === false))) return {
    kind: 'busy',
    tone: 'grey',
    ...(running ? {
      running
    } : {})
  };
  if (res.status >= 400 || b?.ok === false) return {
    kind: 'refused',
    tone: 'warn',
    status: res.status
  };
  if (res.unreadable || !b) return {
    kind: 'unreadable',
    tone: 'warn'
  };
  if (b.repo === false) return {
    kind: 'norepo',
    tone: ''
  };
  return {
    kind: 'ok',
    tone: ''
  };
}
/** L'opération que la phrase d'un état « occupé » nomme : « Base · Télécharger (fr, gb) », ou '' quand aucun travail n'est lu (alors la phrase n'en nomme aucun). */
export function stateName(st, t, o = {}) {
  if (st?.kind !== 'busy') return '';
  const {
    line
  } = lineOf(st.running, t, o);
  return line?.name || opName(st.running, t);
}

/** La phrase d'un état (rien pour 'ok' et 'norepo') ; `t` : la traduction du cadre, `o` comme busyText (view, now). */
export function stateText(st, t, o = {}) {
  if (st?.kind === 'unreachable') return t(TX.stDown);
  if (st?.kind === 'unreadable') return t(TX.stUnread);
  if (st?.kind === 'refused') return t(st.lan ? TX.stLan : TX.stRefused);
  if (st?.kind !== 'busy') return '';
  const op = stateName(st, t, o);
  return t(TX.stBusy, {
    op: op ? ` (${op})` : ''
  });
}

const refusedBusy = r => !!r && typeof r === 'object' && (r.status === 409 || r.reason === 'busy');
export function waiter({
  free,
  show = () => {},
  hide = () => {},
  every = 5000,
  timer = {
    set: (f, ms) => setTimeout(f, ms),
    clear: id => clearTimeout(id)
  },
  life = null
} = {}) {
  let cur = null; // { label, key, run, id, token }
  let active = null; // SOG-0659 : la clé de la demande qu'on est en train de relancer (elle n'est plus « en attente », elle part)
  let seq = 0;
  const stop = () => {
    if (cur) timer.clear(cur.id);
    cur = null;
  };
  const cancel = () => {
    if (!cur) return false;
    stop();
    hide();
    return true;
  };
  life?.addEventListener?.('abort', () => {
    stop(); // le démontage : rien n'est lancé, la note est retirée
    hide();
  }, {
    once: true
  });
  const tick = async token => {
    if (!cur || cur.token !== token) return;
    let ok = false;
    try {
      ok = (await free()) === true;
    } catch {
      ok = false;
    }
    if (!cur || cur.token !== token) return; // annulée ou remplacée pendant la lecture
    if (!ok) {
      cur.id = timer.set(() => tick(token), every);
      return;
    }
    const {
      run,
      label,
      key
    } = cur;
    stop();
    hide();
    let res;
    active = key;
    try {
      res = await run();
    } catch {
      return; // la demande a échoué pour une autre raison : c'est à l'appelant de la dire, jamais une boucle
    } finally {
      active = null;
    }
    if (refusedBusy(res) && !life?.aborted) later(label, run, {
      key
    }); // un autre travail a pris la place : encore en attente
  };
  /** Met la demande en attente (la remplace). SOG-0659 : une demande IDENTIQUE (même `o.key`, à défaut le même libellé) à celle qui attend, ou qui est en train d'être relancée, n'entre pas dans la file :
   *  ni seconde note ni minuterie neuve (la dernière `run` est gardée). Deux calculs différents qui portent le même libellé doivent passer `key`. */
  function later(label, run, o) {
    const key = String(o?.key ?? label ?? '').slice(0, 120);
    if (active === key) return {
      cancel
    };
    if (cur?.key ===
      key
    ) { // la même demande attend déjà : ni seconde note ni minuterie neuve, la dernière relance l'emporte (comme quand une demande en remplaçait une autre)
      cur.run = run;
      return {
        cancel
      };
    }
    stop();
    const token = ++seq;
    cur = {
      label: String(label ?? '').slice(0, 120),
      key,
      run,
      token,
      id: 0
    };
    show(cur.label, cancel);
    cur.id = timer.set(() => tick(token), every);
    return {
      cancel
    };
  }
  return {
    later,
    cancel,
    pending: () => cur ? cur.label : null
  };
}
