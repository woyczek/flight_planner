// V3 frame/lib — « le poste est occupé » (SOG-0658, décision de l'ergonome) : le lanceur ne fait qu'une opération longue à la fois ; un refus 409 « busy » porte `running` (l'opération en cours, que
// launcher.js `runningOf` ramène à des champs bornés), et Carburant et la Météo le jetaient. Ici, UNE phrase et UNE demande en attente, pour toute la suite. Calcul pur (aucune page) : les
// minuteries, la lecture du lanceur et la notification sont donnés par l'appelant ; launcher.js (ctx.launcher.busy) les branche.
//
// API :
//   opName(running) → « Base · Télécharger (fr, gb) » : le jeu et le verbe de l'opération en mots (la table OPS : les mots que la suite a déjà, ceux de Données pour la base), ses zones ; '' sans opération lisible.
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
  jobsNone: ['Travaux du lanceur', 'Launcher jobs', 'Starter-Aufgaben', 'Trabajos del lanzador']
};
export const WORDS = Object.freeze({
  waiting: TX.waiting,
  cancel: TX.cancel,
  jobs: TX.jobs,
  jobsNone: TX.jobsNone
});

const word = (table, k) => typeof k === 'string' && Object.hasOwn(table, k) ? table[k] : '';
export function opName(running) {
  const r = running && typeof running === 'object' ? running : null;
  if (!r || !r.verb) return '';
  const zones = Array.isArray(r.args?.zones) && r.args.zones.length ? ` (${r.args.zones.slice(0, 12).join(', ')})` : '',
    set = word(SETS, r.set) || (typeof r.set === 'string' ? r.set : ''),
    verb = word(VERBS, r.verb) || r.verb;
  return `${[set, verb].filter(Boolean).join(' · ')}${zones}`;
}
/** La phrase d'un refus « busy » : « Le lanceur est pris : Base · Construire (fr, gb), depuis 2 min. » ; `o.view` : FrameJobsView (le nom et la durée du panneau, une seule mise en forme ; sans lui,
 *  le nom de la table d'ici et pas de durée), `o.now` : l'heure en ms, `o.waits` : l'appelant relance sa demande (la phrase le dit, sinon elle se tait). */
export function busyText(running, t, o = {}) {
  const r = running && typeof running === 'object' ? running : null,
    started = r && Number.isFinite(r.started) && r.started > 0 ? r.started : 0,
    age = started ? Math.max(0, Math.floor((Number.isFinite(o.now) ? o.now : Date.now()) / 1000 - started)) : null,
    V = o.view,
    line = r && r.id && V?.accept && V?.view ? V.view(V.accept({
      ok: true,
      place: {
        ...r,
        ...(age === null ? {} : {
          age
        })
      }
    }), {
      t
    }).lines[0] : null,
    op = line?.name || opName(r),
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
