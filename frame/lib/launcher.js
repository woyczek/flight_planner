// V3 frame/lib (propriétaire : frame) — le lanceur du poste vu par le cadre et par les modules (frame/INTEGRATION.md § 15).
// Un seul client des routes /__setup/ du lanceur (tools/launch.py) : le cadre lui-même (Réglages, fiches Little Navmap
// d'aerodb) s'en sert avec toutes ses routes ; un module reçoit ctx.launcher, réduit à ce que son meta.launcher déclare.
//   · request(route, { method, json, text, signal }) → { status, body } (corps JSON lu, {} s'il ne l'est pas) ou null
//     (pas de réponse : réseau, lanceur arrêté, appel abandonné) ; jamais d'exception ;
//   · forModule(decl, { life }) → { info(), call, job, resume, current, read } : routes et préfixes de lecture déclarés seulement,
//     tout le reste refusé sans appel ({ ok: false, status: 403, refused: true, route }) ; life (AbortSignal) : le
//     démontage du module arrête les suivis de travaux en cours (le travail, lui, continue sur le lanceur : resume) ;
//   · upload(route, fichier, { name, source, onProgress, signal }) : envoi d'un fichier (octets en corps) avec avancement et annulation (SOG-0199) ; refus d'un envoi : reason, message, expected, code, takes, running (rien d'autre du corps) ;
//   · job(route, corps, { onProgress, signal }) : deux règles communes des gestes qui lancent un calcul (SOG-0659) — une demande identique (même route, même corps) à celle que cet écran fait tourner la
//     rejoint (un seul POST) ; un refus 409 dont `running.id` est un travail que cet écran suit n'est jamais rendu : la demande attend la fin de ce travail puis part seule (un travail d'une autre main reste refusé) ;
//   · protocole des travaux longs, fixe : POST <route> corps → { job: id } ; GET <route>?id=… → { id, state ('running' |
//     'done' | 'error' | 'cancelled'), step, done, total, unit, log, result } ; POST <route>/cancel { id } ; GET <route>
//     sans id → le travail en cours ou le dernier ({ job: null } sans travail). Déclarer la route d'un travail (« regen/job »)
//     déclare aussi son annulation (« regen/job/cancel ») : elle fait partie du protocole (29 oct. 2026).
//   · un travail CÉDÉ à un geste du pilote (SOG-0841 lot 2 : `cancelled` + `yielded`) se dit à l'écran qui le suit, UNE fois, par `onProgress({ state: 'waiting', yielded: true, job })` : ce relevé-là ne porte QUE ces trois
//     champs (jamais step, done, total, unit ni log : un nombre qu'on n'a pas, on ne le lit pas) ; quand le lanceur reprend le travail seul, les relevés suivants sont ceux du travail repris (sa progression
//     depuis le début). SENS (24 déc. 2026, l'ergonome) : un relevé SANS `state: 'waiting'` est un relevé de progression, « en cours » ; `'waiting'` est la seule valeur que le cadre ajoute (il n'y a pas de `state: 'running'` posé par le cadre : la vue du lanceur, passée telle quelle, porte le sien et ne s'en distingue pas). RÈGLE : tout appelant ignore un `state` qu'il ne connaît pas — pas de NaN, pas de barre remise à zéro, pas d'« autre opération » ; un 'waiting' de VUE (celui-ci) veut dire « cédé à un geste du pilote et remis en file » (`yielded: true`), jamais « attend une serrure » ; la vue d'un travail (GET regen/job?id=) ne porte jamais 'waiting' (c'est le client qui le dit ; la liste des travaux, elle, l'emploie pour ce qui attend une serrure : une autre lecture, celle de la pastille).
//   · busy { text(refus), later(libellé, relance) } (SOG-0658, frame/lib/busy.js) : `text` dit « Le poste est occupé : {opération}, depuis {heure}. Votre demande partira dès qu'il aura fini. » d'après le `running` d'un
//     refus 409 ; `later` met LA demande de l'écran en attente (« En attente : … », « Annuler ») et la relance seule quand le poste est libre (une seule par écran ; le démontage l'abandonne).
//   · state(res) → { kind, tone, text, named } : l'ÉTAT du lanceur d'après la réponse d'UNE demande — injoignable (orange, la SEULE phrase « ne répond pas »), occupé (gris, « Reporté : le lanceur travaille (Cartes · Lire). »), réponse illisible, refus, « répond sans dépôt » (un état, pas de phrase) ; frame/lib/busy.js stateOf/stateText (15 déc. 2026, K1751) ;
// Ni page ni stockage ; fetch et racine donnés (le banc frame/lib/test/launcher.html les simule).

import {
  FAULT_CODES
} from './fault_text.js';
import {
  busyText,
  stateName,
  stateOf,
  stateText,
  waiter,
  WORDS
} from './busy.js';
// les mots du lanceur, lus par le cadre pour sa raison « lan » (T.need, frame/app.js) : une seule source
export const BUSY_WORDS = WORDS;
const ROUTE_RX = /^[a-z0-9][a-z0-9/_-]*$/i;
// SOG-0841 (lot 2) : un travail que le lanceur a CÉDÉ à un geste du pilote (état `cancelled` + `yielded`, jamais un échec) est repris seul ; le suivi attend sa reprise au plus ce temps (ms), puis rend « occupé »
export const YIELD_FOLLOW_MAX_MS = 10 * 60 * 1000;
const JOB_ID_RX = /^[A-Za-z0-9]{1,40}$/;

/** Route nue (sans « /__setup/ » ni requête) ; '' si elle sort du lanceur (« .. », caractères hors liste). */
export function routeOf(route) {
  const r = String(route || '').replace(/^\/+/, '').replace(/^__setup\//, '').split(/[?#]/)[0];
  return ROUTE_RX.test(r) && !r.split('/').includes('..') ? r : '';
}
/** Chemin de data/ normalisé (« sia/base/x.json ») ; '' s'il est absolu, remonte (« .. »), encodé ou vide. */
export function dataPathOf(path) {
  const p = String(path || '');
  if (!p || /^[\\/]|\\|%|:/.test(p)) return '';
  const parts = p.split('/');
  return parts.some(x => x === '..' || x === '.' || x === '') ? '' : p;
}
/** Ce que le lanceur attendait, rendu avec son refus : `expected`, une liste fermée de mots courts (10 au plus, 20 signes, [a-z0-9_-] : les identifiants de
 *  sources d'AeroDB, par exemple) ; rien d'autre du corps ne passe. */
const expectedOf = b => Array.isArray(b?.expected) && b.expected.length <= 10 && b.expected.every(x => typeof x === 'string' &&
  /^[a-z0-9_-]{1,20}$/.test(x)) ? {
  expected: [...b.expected]
} : {};
/** Les formes de fichier que le lanceur prend pour CE pays, rendues avec le refus d'un envoi « forme non prise » (`takes`, SOG-0861) : une liste fermée de trois mots
 *  au plus, chacun parmi 'pdf', 'package' et 'pages' ; rien d'autre du corps ne passe. */
const TAKES = ['pdf', 'package', 'pages'];
const takesOf = b => Array.isArray(b?.takes) && b.takes.length <= 3 && b.takes.every(x => TAKES.includes(x)) ? {
  takes: [...b.takes]
} : {};
/** Le détail d'un refus que le lanceur donne en plus de `reason` (`code`, SOG-0541 : l'ENR 3.2 de Belgique reconnue et refusée : `not-routes`, `no-amendment`, `pdf-timeout`…) : un mot court [a-z0-9_-] de 30 signes au plus ; rien d'autre du corps ne passe. */
const codeOf = b => typeof b?.code === 'string' && /^[a-z0-9_-]{1,30}$/.test(b.code) ? {
  code: b.code
} : {};
/** La phrase d'un refus (status >= 400) : quand le lanceur donne un CODE de la liste fermée, jamais son texte (l'écran a ses mots : lib/fault_text.js ; le texte reste à la console du lanceur) ; sans code
 *  (un lanceur plus ancien, un refus motivé), son texte borné à 120 signes et sans caractère de commande. */
const phraseOf = (b, status) => FAULT_CODES.includes(b?.code) ? `HTTP ${status}` : String(b?.message || b?.error || `HTTP ${status}`).replace(
  /[\u0000-\u001f\u007f]/g, ' ').slice(0, 120);
/** La réponse d'une demande ramenée à { status, body } (ou null : pas de réponse) : celle de `request()` telle quelle, ou celle de `call()` — le corps tel quel, { ok: false, status, … } d'un refus, { ok: false, offline: true } sans réponse. */
const answerOf = a => !a || typeof a !== 'object' || a.offline === true || a.aborted === true ? null : typeof a.status === 'number' &&
  'body' in a ? a : a.ok === false && typeof a.status === 'number' ? {
    status: a.status,
    body: a
  } : {
    status: 200,
    body: a
  };
/** L'opération en cours que le lanceur dit dans un refus « busy » (`running`, SOG-0245) : un jeu fermé de champs aux types bornés (mots courts [a-z0-9_-], nombres finis, `alive` parmi quatre mots, `step`
 *  un texte de 120 signes sans caractère de commande) ; rien d'autre du corps ne passe. Sans identifiant lisible : rien (un lanceur ancien). */
const runningOf = b => {
  const r = b?.running,
    w = x => typeof x === 'string' && /^[a-z0-9_-]{1,40}$/.test(x) ? x : '',
    n = (x, max = 1e9) => typeof x === 'number' && Number.isFinite(x) && x >= 0 ? Math.min(x, max) : null;
  if (!r || typeof r !== 'object' || Array.isArray(r) || !w(r.id)) return {};
  const a = r.args && typeof r.args === 'object' && !Array.isArray(r.args) ? r.args : {},
    zones = Array.isArray(a.zones) ? a.zones.filter(z => w(z)).slice(0, 12) : [];
  return {
    running: {
      id: w(r.id),
      set: w(r.set),
      verb: w(r.verb),
      args: {
        ...(zones.length ? {
          zones
        } : {}),
        ...(w(a.icao) ? {
          icao: w(a.icao)
        } : {}),
        ...(w(a.action) ? {
          action: w(a.action)
        } : {})
      },
      started: n(r.started, 4e9),
      step: typeof r.step === 'string' ? r.step.replace(/[\p{Cc}\p{Zl}\p{Zp}]/gu, ' ').trim().slice(0, 120) : '',
      done: n(r.done),
      total: n(r.total),
      unit: w(r.unit),
      seen: n(r.seen, 4e9),
      silent: n(r.silent, 1e7),
      alive: ['alive', 'quiet', 'stuck', 'gone'].includes(r.alive) ? r.alive : '',
      cancelling: r.cancelling === true
    }
  };
};
/** Vrai si x relève d'un préfixe déclaré : égal, ou sous un préfixe terminé par « / ». */
const under = (x, list) => [].concat(list || []).some(p => typeof p === 'string' && p && (x === p || p.endsWith('/') && x.startsWith(p)));
/** Route permise par une déclaration : sous elle, ou l'annulation d'une route déclarée (<route>/cancel, protocole des travaux). */
const allowed = (x, list) => under(x, list) || (x.endsWith('/cancel') && under(x.slice(0, -'/cancel'.length), list));
const sleep = (ms, signal) => new Promise(r => {
  const t = setTimeout(r, ms);
  signal?.addEventListener('abort', () => (clearTimeout(t), r()), {
    once: true
  });
});

// SOG-0400 : les travaux du lanceur qui ne font que LIRE ce qu'il a construit (le « READ_ONLY » de tools/regen_jobs.py MOINS une liste d'exclusions nommée : le banc A250 compare les deux
// tables) partent tout de suite ; l'envoi de ce qui attend dans data/ (crochet `before`) ne retient qu'un travail qui peut lire ce que les pages écrivent, et au plus
// BEFORE_MAX_MS : passé ce délai le travail part avec ce que data/ porte et le cadre le dit (onWait). Mesuré : « Calculer » attendait toute la passe en cours (38,7 s
// pour un envoi de 40 s) alors que le calcul de route ne lit que la base, les procédures et les performances construites.
const LAUNCHER_READ_ONLY = ['base/status', 'base/coverage', 'base/scope', 'base/cycle', 'base/last', 'aircraft/registry', 'route/compute',
  'route/levels', 'route/fra-points', 'route/warm', 'route/rad-state', 'ground/state', 'stats/output', 'base/ead-plan', 'base/hosts',
  'proc/lnm', 'signalement/lister', 'signalement/detail',
  // SOG-0841 : les cinq lectures qui partent à côté d'un travail long (tools/regen_jobs.py PARALLEL) ne passent plus par l'envoi de ce qui attend dans data/
  'vfr/status', 'aircraft/status', 'proc/status', 'pdf/status', 'base/charts', 'base/space',
  // SOG-0849 : scoop/zones lit le fichier du poste (data/local/scoop/ono.json, écrit par le lanceur seul, jamais par une page) : il est en lecture seule et parallèle dans tools/regen_jobs.py, il ne retient pas l'envoi de data/
  'scoop/zones',
  // le plan du Moteur de route (engine/plan, tools/regen_jobs.py : en lecture seule et PARALLEL) : il lit ce que le lanceur a construit, il ne retient pas l'envoi de data/ ; `engine/take` ÉCRIT : il n'est pas dans cette liste
  'engine/plan'
];
// les travaux en lecture seule du lanceur qui PEUVENT lire ce que des pages écrivent : ils gardent l'attente bornée (liste nommée, retirée de la table « sans attente » ; A250 la compare)
export const READ_ONLY_EXCLUDED = ['stats/output'];
export const READ_ONLY_JOBS = new Set(LAUNCHER_READ_ONLY.filter(j => !READ_ONLY_EXCLUDED.includes(j)));
export const BEFORE_MAX_MS = 4000;
/** Les premiers relevés d'un travail suivi (ms), avant le pas régulier `poll` : un travail court ou servi par le cache du lanceur (un retour
 *  à un essai déjà calculé, en quelques dizaines de ms) est vu presque aussitôt, au lieu d'une seconde au moins ; dans la première seconde,
 *  une fin est vue au plus 200 ms après elle (une lecture d'une fiche qui finit vers 700 ms était vue à 1,2 s, après la borne d'attente
 *  de la fiche, 19 déc. 2026) ; un travail long ne coûte que ces quelques relevés de plus (des GET locaux de quelques ms). */
export const FIRST_POLLS_MS = [50, 100, 100, 150, 150, 200, 200, 200, 250, 300];
/** Après l'annulation d'un travail par la page : le temps le plus long qu'elle attend sa vraie fin (le moteur ne lit pas toujours l'annulation tout de suite). Au-delà, elle rend la main : le refus 409
 *  qui le cite redevient celui d'un autre travail. */
export const CANCEL_END_MAX_MS = 10 * 1000;
/** Le travail de cette route et de ce corps ne fait que lire ce que le lanceur a construit ? */
export const readOnlyJob = (route, body) => route === 'regen/job' && !!body && typeof body === 'object' && READ_ONLY_JOBS.has(`${body.set}/${body.verb}`);

/** Client du lanceur servi à root ({ host, data, dataGit, lan } pour info), par fetch (celui de la page par défaut). */
/** Les travaux du lanceur de CE poste (la route regen/job, sous l'identité `who` du pilote) : null sans client ni lanceur, et depuis un appareil appairé (`info.lan`). */
/** La déclaration d'un module avec l'écran qui demande (SOG-0916 : `screen` part dans chaque travail que le module lance ; la liste des travaux du lanceur dit « demandé depuis »). */
export const withScreen = (decl, screen) => ({
  ...decl,
  screen
});
export const jobsFor = (client, info, who) => client && info && !info.lan ? client.forModule({
  routes: ['regen/job',
    'charts-verdict'
  ] // charts-verdict : le canal des gestes atomiques (tools/atomic_gestures.py), jamais derrière un travail
}, {
  author: () => who || ''
}) : null;

export function launcherClient({
  root,
  info = null,
  fetch: get = (...a) => fetch(...a),
  xhr: newXhr = () => new XMLHttpRequest(),
  onLost = () => {}, // un envoi qui échoue par le réseau (le lanceur ne répond plus) : le cadre le marque (SOG-0208)
  before =
  null, // SOG-0279 : appelé (et attendu) avant de lancer un travail du lanceur, qui lit data/ : le cadre y envoie ce qui attend, pour que le travail ne lise pas une copie vieille de cinq minutes
  beforeMax = BEFORE_MAX_MS, // SOG-0400 : l'attente de `before` ne dépasse jamais cette borne (ms)
  ui = [], // SOG-0658 : [notify(texte, genre, options), dismissNote(clé), t(ligne, jetons)] du cadre : la phrase « poste occupé » et la demande en attente
  busyEvery = 5000, // l'attente d'un poste occupé interroge le lanceur toutes les 5 s
  onWait =
  () => {}, // SOG-0400 : { route, set, verb, ms, skipped, late } après chaque travail : le cadre garde le repère de temps (diagnostic) et dit une attente trop longue
  poll = 1000
}) {
  async function request(route, {
    method,
    json,
    text,
    signal,
    quiet,
    announced
  } = {}) {
    // quiet : la lecture permanente de la pastille ; un échec par le réseau n'y dit pas le départ du lanceur (la veille du cadre le dit)
    // announced : le geste qui lance ce travail dit lui-même son résultat à la page (SOG-1002) : l'événement de départ le porte, la pastille ne notifie pas la fin de réussite ; un drapeau fermé, jamais une liste de noms
    const r = String(route || '').replace(/^\/+/, '').replace(/^__setup\//, '');
    if (!routeOf(r)) return null;
    let res;
    try {
      res = await get(new URL(`__setup/${r}`, root), {
        method: method || (json !== undefined || text !== undefined ? 'POST' : 'GET'),
        cache: 'no-store',
        signal,
        quiet,
        headers: {
          'X-SOG-Setup': '1',
          ...(json !== undefined ? {
            'Content-Type': 'application/json'
          } : text !== undefined ? {
            'Content-Type': 'application/xml'
          } : {})
        },
        body: json !== undefined ? JSON.stringify(json) : text
      });
    } catch {
      return null;
    }
    let unreadable = false;
    const body = await res.json().catch(() => (unreadable = true, {}));
    // un travail lancé par un geste de la page : la pastille de l'en-tête le lit tout de suite (frame/lib/jobs_pill.js)
    if ((method === 'POST' || json !== undefined) && r === 'regen/job' && res.status < 400) globalThis.dispatchEvent?.(new CustomEvent(
      'sog-job-start', {
        detail: {
          id: body?.job,
          set: json?.set,
          verb: json?.verb,
          announced: announced === true
        }
      }));
    return {
      status: res.status,
      body,
      ...(unreadable ? {
        unreadable: true
      } : {}) // le corps n'a pas pu être lu (body vaut {}) : l'état « réponse illisible » (stateOf)
    };
  }

  /** ctx.launcher d'un module : decl = meta.launcher { routes: [...], read: [...] } ; life : signal du démontage. */
  function forModule(decl = {}, {
    life,
    author = () => '' // trigramme de l'appareil : ajouté au départ d'un travail (l'auteur de ses commits, côté lanceur)
  } = {}) {
    const routes = [].concat(decl.routes || []),
      reads = [].concat(decl.read || []),
      screen = typeof decl.screen === 'string' && /^[a-z]{2,12}$/.test(decl.screen) ? decl.screen : '';
    const refuse = (route, why = 'route not declared') => ({
      ok: false,
      status: 403,
      refused: true,
      route: String(route || ''),
      message: why
    });
    /** Un appel JSON ; GET sans corps, POST avec ; { ok: false, … } au lieu d'une exception. */
    async function call(route, body, {
      signal,
      announced
    } = {}) {
      const r = routeOf(route);
      if (!r || !allowed(r, routes)) return refuse(route);
      const q = String(route).includes('?') ? String(route).slice(String(route).indexOf('?')) : '',
        res = await request(r + q, {
          json: body,
          signal,
          announced
        });
      if (!res) return {
        ok: false,
        offline: !signal?.aborted,
        aborted: !!signal?.aborted,
        route: r
      };
      if (res.status >= 400) return {
        ok: false,
        status: res.status,
        route: r,
        // 404 : un lanceur plus ancien que le module (« relancez-le à jour ») ; sinon son message
        message: res.status === 404 ? 'unknown route' : phraseOf(res.body, res.status),
        // refus motivé d'un travail (429 'too-soon' : `wait` secondes) : le code et le délai, rien d'autre du corps
        ...(typeof res.body?.reason === 'string' ? {
          reason: res.body.reason.slice(0, 40)
        } : {}),
        ...(Number.isFinite(res.body?.wait) ? {
          wait: res.body.wait
        } : {}),
        ...expectedOf(res.body),
        ...codeOf(res.body),
        ...runningOf(res.body)
      };
      return res.body && typeof res.body === 'object' && !Array.isArray(res.body) ? res.body : {
        ok: true,
        value: res.body
      };
    }
    /** SOG-0916 : la phrase de celui dont le travail a été coupé par une autre main (les travaux du lanceur, une autre page, la garde du lanceur) : une note, jamais le code ; rien sans `ui` ni sans phrase. */
    const sayCut = st => {
      const said = window.FrameJobsView?.cutSay(st, {
        t: tr
      });
      if (said) say(said, 'info', {
        key: 'job-cut'
      });
    };
    // SOG-0659 : les travaux que CET écran suit (id → promesse réglée à leur fin) : un refus 409 dont `running.id` en est un est « ma propre opération », jamais « le lanceur est pris »
    const ownEnds = new Map();
    let launching = 0; // les demandes envoyées dont la réponse n'est pas encore lue : leur travail n'est pas encore dans `ownEnds`
    /** Suivi d'un travail id jusqu'à sa fin ; arrêt du suivi au démontage (detached) ; annulation sur signal. */
    function follow(r, id, opts) {
      let done;
      const end = new Promise(res => {
          done = res;
        }),
        mine = new Set(),
        also = x => {
          mine.add(x);
          ownEnds.set(x, end);
        };
      also(id);
      const tails = [], // les suites d'un travail annulé : on les attend (en silence) avant de lâcher `ownEnds`, sans retarder la réponse
        release = () => {
          for (const x of mine) ownEnds.delete(x);
          done();
        };
      return followJob(r, id, opts, also, p => tails.push(p)).finally(() => {
        if (tails.length) Promise.allSettled(tails).then(release);
        else release();
      });
    }
    /** La vue rendue par le POST d'une question (`view`, la forme de GET regen/job?id) : acceptée SEULEMENT si elle est celle de CE travail et terminale ; tout le reste (absente, en cours, mal formée) : la boucle des relevés part comme avant. */
    const firstView = (v, id) => v && typeof v === 'object' && !Array.isArray(v) && ['done', 'error', 'cancelled'].includes(v.state) && v
      .id === id ? v : null;
    async function followJob(r, id, {
      onProgress,
      signal,
      first
    }, also, hold) {
      const busy = () =>
        ({ // SOG-0841 : « pas maintenant » (409 occupé), la réponse que les écrans lisent déjà : le sol se tait, le NAT dit { busy }, jamais un échec
          ok: false,
          status: 409,
          route: r,
          reason: 'busy',
          message: 'a job is already running',
          yielded: true,
          job: id
        });
      let ceded =
        0; // SOG-0841 : l'heure à laquelle le travail suivi a été cédé (0 : pas cédé) ; le suivi passe au travail qui le reprend (`resumedAs`)
      let polls = 0; // les relevés faits : les premiers sont rapprochés (FIRST_POLLS_MS), puis le pas régulier
      let pre = firstView(first, id); // la vue du POST d'une question : le premier relevé, déjà fait (le même code ci-dessous la lit)
      for (;;) {
        if (!pre) await sleep(Math.min(poll, FIRST_POLLS_MS[polls++] ?? poll), AbortSignal.any ? AbortSignal.any([signal, life].filter(
            Boolean)) :
          signal || life);
        if (signal?.aborted && !pre) {
          const c = await call(`${r}/cancel`, {
            id
          });
          // le travail annulé tourne encore un moment (le moteur ne lit pas l'annulation sur l'instant) : tant qu'il tourne, le lanceur répond 409 à la demande suivante en le citant. L'écran qui l'a annulé
          // reprend la main AUSSITÔT (il dit « arrêt demandé » : « Arrêter » des Données), et le travail est suivi jusqu'à sa vraie fin, en silence (ni progression ni note), à part : son identifiant reste dans `ownEnds`,
          // ce 409 reste « ma propre opération » et la demande suivante part seule à cette fin (SOG-0659), au lieu de passer en « poste occupé » avec son attente de plusieurs secondes (la retouche de Carburant
          // pendant les variantes de la précédente : 7 s à l'écran au lieu de 2, mesure d'Optimisation).
          if (c.ok !== false && hold) hold((async () => {
            const until = Date.now() + CANCEL_END_MAX_MS;
            for (let n = 0; Date.now() < until && !life?.aborted; n++) {
              await sleep(Math.min(poll, FIRST_POLLS_MS[n] ?? poll), life);
              const st = await call(`${r}?id=${encodeURIComponent(id)}`);
              if (st.ok === false && !st.state) {
                if (st.offline) continue;
                break; // le lanceur ne connaît plus ce travail (410) ou refuse : il n'y a plus rien à attendre
              }
              if (st.state !== 'running') break;
            }
          })());
          return {
            ok: false,
            cancelled: true,
            job: id,
            ...(c.ok === false ? {
              cancel: c
            } : {})
          };
        }
        if (life?.aborted) return {
          ok: false,
          detached: true,
          job: id
        };
        const st = pre || await call(`${r}?id=${encodeURIComponent(id)}`);
        pre = null;
        if (st.ok === false && !st.state) {
          if (st.offline) continue; // lanceur un instant injoignable : on réessaie au tour suivant
          if (ceded && st.status === 410)
            return busy();
          return {
            ...st,
            job: id
          };
        }
        if (st.state === 'cancelled' && st.yielded === true) {
          // cédé à un geste : ni échec ni arrêt à dire. Le lanceur le remet en file et le reprend seul sous un autre identifiant : on le suit (progression depuis le début) ; abandonné ou trop long : la réponse « occupé »
          // que les écrans lisent déjà comme « pas maintenant » (le sol : silence ; le NAT : { busy })
          const entering = !ceded;
          ceded ||= Date.now();
          if (st.gaveUp === true || Date.now() - ceded > YIELD_FOLLOW_MAX_MS) return busy();
          if (typeof st.resumedAs === 'string' && JOB_ID_RX.test(st.resumedAs)) {
            id = st.resumedAs;
            also?.(id);
            ceded = 0;
          } else if (entering) {
            // l'attente se dit UNE fois par cession (le geste du pilote a la place) : état, `yielded` et le dernier travail connu, rien d'autre ; la reprise se lira dans les relevés du travail repris
            try {
              onProgress?.({
                state: 'waiting',
                yielded: true,
                job: id
              });
            } catch {
              /* écouteur du module en échec : le suivi continue */
            }
          }
          continue;
        }
        try {
          onProgress?.(st);
        } catch {
          /* écouteur du module en échec : le suivi continue */
        }
        if (st.state === 'cancelled' && st.result?.reason !== 'released') sayCut(
          st); // SOG-0916 : qui a coupé ce travail, dit à la page qui le suivait
        if (st.state && st.state !== 'running') return {
          ...st,
          ok: st.state === 'done',
          // SOG-0432 (c) : le lanceur a libéré ce travail (une lecture qui ne donnait plus signe de vie : reason `released`) — ce n'est pas une erreur à montrer, c'est « à redemander »
          ...(st.state === 'cancelled' && st.result?.reason === 'released' ? {
            released: true
          } : {}),
          job: id
        };
      }
    }
    /** Lance un travail long et le suit : { ok, state, result, … } à la fin. Deux règles communes de tous les gestes qui lancent un calcul (SOG-0659, l'ergonome, 14 déc. 2026) :
     *  1. une demande IDENTIQUE (même route, même corps) à celle que cet écran fait tourner ne repart pas : elle rejoint la même, un seul POST, un seul résultat (si celui qui l'a lancée l'abandonne par
     *     son signal et pas elle, elle repart pour son compte) ;
     *  2. « le poste est occupé » ne sort jamais pour l'opération que cet écran a lui-même lancée : le 409 porte `running`, dont l'identifiant dit qu'elle est à lui ; la demande attend alors la fin de cette
     *     opération puis part seule. Un travail d'une autre main reste refusé (409, `running`), comme avant. */
    async function job(route, body, opts = {}) {
      const r = routeOf(route);
      if (!r || !under(r, routes)) return refuse(route);
      let key = '';
      try {
        key = JSON.stringify([r, body ?? null]);
      } catch {
        key = ''; // un corps qui ne se sérialise pas n'a pas d'identité : il part seul
      }
      const stop = signal => signal ? new Promise(res => signal.addEventListener('abort', () => res(null), {
        once: true
      })) : null;
      const live = key && flights.get(key);
      if (live) {
        const res = await (opts.signal ? Promise.race([live.p, stop(opts.signal)]) : live.p);
        if (res === null) return {
          ok: false,
          cancelled: true,
          route: r
        }; // celui qui rejoint s'est arrêté : le travail des autres continue
        if (res?.cancelled && live.signal?.aborted && !opts.signal?.aborted) return job(route, body,
          opts); // l'autre l'a arrêté pour lui : celle-ci repart pour son compte
        return res;
      }
      const p = (async () => {
        for (let n = 0;; n++) {
          const res = await launch(route, body, opts);
          let mine = res?.status === 409 && res.running?.id ? ownEnds.get(res.running.id) : null;
          for (let k = 0; res?.status === 409 && res.running?.id && !mine && launching > 0 && k < 5; k++) {
            await sleep(10);
            mine = ownEnds.get(res.running.id); // la réponse de ma demande précédente n'était pas encore lue
          }
          if (!mine || n >= 8) return res; // la borne : au-delà de huit attentes de ses propres travaux, le refus habituel
          if (opts.signal?.aborted) return {
            ok: false,
            cancelled: true,
            route: r
          };
          await (opts.signal ? Promise.race([mine, stop(opts.signal)]) : mine);
          if (opts.signal?.aborted) return {
            ok: false,
            cancelled: true,
            route: r
          }; // arrêtée pendant l'attente : rien ne repart
        }
      })();
      const flight = {
        p,
        signal: opts.signal
      };
      if (key) {
        flights.set(key, flight);
        const clear = () => {
          if (flights.get(key) === flight) flights.delete(key);
        };
        p.then(clear, clear);
      }
      return p;
    }
    const flights = new Map(); // SOG-0659 : clé (route + corps) → { p, signal } : les demandes de cet écran en cours
    async function launch(route, body, opts = {}) {
      const r = routeOf(route);
      if (!r || !under(r, routes)) return refuse(route);
      if (typeof before === 'function') {
        const skipped = readOnlyJob(r, body),
          t0 = Date.now();
        let late = false;
        if (!skipped) {
          let timer;
          // un envoi qui échoue ne bloque pas le travail (il part avec ce que data/ porte) ; un envoi trop long non plus : la borne
          late = await Promise.race([Promise.resolve(before(r)).then(() => false, () => false), new Promise(res => {
            timer = setTimeout(() => res(true), beforeMax);
          })]);
          clearTimeout(timer);
        }
        try {
          onWait({
            route: r,
            set: String(body?.set || '').slice(0, 30),
            verb: String(body?.verb || '').slice(0, 30),
            ms: Date.now() - t0,
            skipped,
            late
          });
        } catch {
          /* le repère du cadre en échec : le travail part */
        }
      }
      launching++;
      const who = String(author() || ''),
        s = await call(r, body && typeof body === 'object' && !Array.isArray(body) ? {
          ...body,
          ...(who ? {
            author: who
          } : {}),
          ...(readOnlyJob(r, body) ? {
            answer: true
          } :
          {}), // une QUESTION (la liste fermée de ce fichier) : le lanceur peut rendre sa vue finale dans la réponse du POST (`view`) ; il l'ignore pour tout autre verbe
          ...(screen && !body.screen ? {
            screen
          } :
          {}) // SOG-0916 : l'écran qui demande (la liste des travaux du lanceur le dit) ; une valeur hors liste est ignorée par le lanceur
        } : body ?? {}, {
          announced: opts.announced === true
        });
      launching--;
      if (s.ok === false) return s;
      if (!s.job) return {
        ok: false,
        route: r,
        message: String(s.message || s.error || 'no job started')
      };
      const done = await follow(r, s.job, readOnlyJob(r, body) ? {
        ...opts,
        first: s.view
      } : opts);
      // SOG-0432 (c) : une lecture pure que le lanceur a libérée (elle ne donnait plus signe de vie) est redemandée UNE fois, sans rien dire : un état qu'on relit ne coûte rien
      if (done?.released && !opts.again && readOnlyJob(r, body)) return launch(route, body, {
        ...opts,
        again: true
      });
      return done;
    }
    /** Reprend le suivi du travail en cours de cette route (page rechargée) ; null sans travail en cours. */
    async function resume(route, opts = {}) {
      const r = routeOf(route);
      if (!r || !under(r, routes)) return refuse(route);
      const s = await call(r);
      if (s.ok === false && !s.state) return s;
      const cur = s.job && typeof s.job === 'object' ? s.job : s.state ? s : null;
      if (!cur?.id) return null;
      if (cur.state !== 'running') return {
        ...cur,
        ok: cur.state === 'done',
        job: cur.id
      };
      return follow(r, cur.id, opts);
    }
    /** Le travail en cours de cette route, SANS le suivre (SOG-0438 : une page rouverte retrouve ce que le lanceur fait encore) : { id, set, verb, args, step, done, total, unit, started } ou null sans travail en cours.
     *  Les arguments sont ceux que la page a donnés (valeurs simples seulement, 20 clés au plus) ; `resume` le suit ensuite jusqu'à sa fin. */
    async function current(route) {
      const r = routeOf(route);
      if (!r || !under(r, routes)) return refuse(route);
      const s = await call(r);
      if (s.ok === false && !s.state) return s;
      const cur = s.job && typeof s.job === 'object' ? s.job : s.state ? s : null;
      if (!cur?.id || cur.state !== 'running') return null;
      const args = {};
      if (cur.args && typeof cur.args === 'object' && !Array.isArray(cur.args))
        for (const [k, v] of Object.entries(cur.args).slice(0, 20))
          if (/^[A-Za-z0-9_-]{1,40}$/.test(k) && (typeof v === 'string' || typeof v === 'number' || typeof v === 'boolean')) args[k] =
            typeof v === 'string' ? v.slice(0, 120) : v;
      const n = x => Number.isFinite(+x) ? +x : 0;
      return {
        id: String(cur.id).slice(0, 40),
        set: String(cur.set || '').slice(0, 30),
        verb: String(cur.verb || '').slice(0, 30),
        args,
        step: String(cur.step || '').slice(0, 200),
        done: n(cur.done),
        total: n(cur.total),
        unit: String(cur.unit || '').slice(0, 20),
        started: n(cur.started)
      };
    }
    /** Fichier de data/ en flux, même origine : { ok, stream, size } ou { ok: false, … } ; onBytes(n) au fil de la lecture. */
    async function read(path, {
      signal,
      onBytes
    } = {}) {
      const p = dataPathOf(path);
      if (!p || !under(p, reads)) return refuse(path, 'path not declared');
      let res;
      try {
        res = await get(new URL(`data/${p.split('/').map(encodeURIComponent).join('/')}`, root), {
          cache: 'no-store',
          signal
        });
      } catch {
        return {
          ok: false,
          offline: !signal?.aborted,
          aborted: !!signal?.aborted,
          path: p
        };
      }
      if (!res.ok || !res.body) return {
        ok: false,
        status: res.status,
        path: p
      };
      let n = 0;
      const stream = onBytes ? res.body.pipeThrough(new TransformStream({
        transform(chunk, ctl) {
          n += chunk.byteLength;
          try {
            onBytes(n);
          } catch {
            /* écouteur en échec : la lecture continue */
          }
          ctl.enqueue(chunk);
        }
      })) : res.body;
      return {
        ok: true,
        stream,
        size: +res.headers.get('Content-Length') || null
      };
    }
    /** Envoie un fichier (Blob ou File, jusqu'à plusieurs Go : il part du disque, pas de la mémoire) à une route déclarée du lanceur, le corps étant ses octets
     *  (POST, application/octet-stream) ; `name` : un indice du nom (en-tête X-SOG-Name, encodé, 200 caractères) ; `source` : l'identifiant de la source dont la ligne a lancé le dépôt (en-tête X-SOG-Source, `[a-z0-9_-]{2,24}`, sinon aucun en-tête) —
     *  il ne sert au lanceur qu'à choisir le refus (« forme de fichier non prise pour CE pays », SOG-0861) ; onProgress(loaded, total) pendant l'envoi
     *  (XMLHttpRequest : fetch n'a pas d'avancement d'envoi) ; signal : annule. Mêmes refus que call (route non déclarée : 403 sans appel) ; même forme de réponse
     *  — le JSON du lanceur (`{ ok: true, status, body }`), un refus `{ ok: false, status, route, message, reason? }`, `{ ok: false, offline: true }` si le réseau est
     *  coupé, `{ ok: false, aborted: true }` si le signal l'a arrêté. Jamais d'exception. */
    function upload(route, file, {
      name = '',
      source = '',
      onProgress,
      signal
    } = {}) {
      const r = routeOf(route);
      if (!r || !allowed(r, routes)) return Promise.resolve(refuse(route));
      if (typeof Blob === 'undefined' || !(file instanceof Blob)) return Promise.resolve({
        ok: false,
        route: r,
        message: 'not a file'
      });
      if (signal?.aborted) return Promise.resolve({
        ok: false,
        aborted: true,
        route: r
      });
      return new Promise(done => {
        const x = newXhr();
        let over = false;
        const end = v => {
          if (over) return;
          over = true;
          signal?.removeEventListener('abort', stop);
          done(v);
        };
        const stop = () => {
          try {
            x.abort();
          } catch {
            /* déjà fini */
          }
          end({
            ok: false,
            aborted: true,
            route: r
          });
        };
        signal?.addEventListener('abort', stop, {
          once: true
        });
        x.open('POST', new URL(`__setup/${r}`, root).href);
        x.setRequestHeader('X-SOG-Setup', '1');
        x.setRequestHeader('Content-Type', 'application/octet-stream');
        const hint = encodeURIComponent(String(name || '').replace(/[\u0000-\u001f\u007f]/g, '').slice(0, 200));
        if (hint) x.setRequestHeader('X-SOG-Name', hint);
        if (typeof source === 'string' && /^[a-z0-9_-]{2,24}$/.test(source)) x.setRequestHeader('X-SOG-Source',
          source); // SOG-0861 : même forme que le lanceur teste
        x.responseType = 'text';
        if (x.upload) x.upload.onprogress = e => {
          try {
            onProgress?.(e.loaded, e.lengthComputable ? e.total : file.size);
          } catch {
            /* écouteur du module en échec : l'envoi continue */
          }
        };
        x.onerror = x.ontimeout = () => {
          onLost();
          end({
            ok: false,
            offline: true,
            route: r
          });
        };
        x.onabort = () => end({
          ok: false,
          aborted: true,
          route: r
        });
        x.onload = () => {
          let body = {};
          try {
            body = JSON.parse(x.responseText || '{}');
          } catch {
            /* réponse qui n'est pas du JSON */
          }
          if (x.status >= 400) return end({
            ok: false,
            status: x.status,
            route: r,
            message: x.status === 404 ? 'unknown route' : String(body?.message || body?.error || `HTTP ${x.status}`),
            ...(typeof body?.reason === 'string' ? {
              reason: body.reason.slice(0, 40)
            } : {}),
            ...(Number.isFinite(body?.wait) ? {
              wait: body.wait
            } : {}),
            ...expectedOf(body),
            ...codeOf(body),
            ...takesOf(body),
            ...runningOf(body)
          });
          end({
            ok: true,
            status: x.status,
            body: body && typeof body === 'object' ? body : {}
          });
        };
        x.send(file);
      });
    }
    // SOG-0658 : le poste est occupé — la phrase d'un refus 409 et LA demande en attente de cet écran (le même objet pour tous les modules ; sans `ui`, la phrase seule)
    const noteKey = `busy-wait:${++busySeq}`,
      [uiNotify, uiDismiss, uiT] = Array.isArray(ui) ? ui : [],
      say = (text, kind, o) => uiNotify?.(text, kind, o),
      tr = (row, v) => uiT ? uiT(row, v) : String(row?.[0] ?? '').replace(/\{(\w+)\}/g, (m, k) => v?.[k] ?? m),
      wait = waiter({
        every: busyEvery,
        life,
        free: async () => {
          const res = await request('regen/job'),
            b = res?.body,
            job = b?.job && typeof b.job === 'object' ? b.job : b?.state ? b : null;
          return !!res && res.status < 400 && (!job || job.state !== 'running');
        },
        show: (label, cancel) => say(tr(WORDS.waiting, {
          label
        }), 'info', {
          key: noteKey,
          action: {
            label: tr(WORDS.cancel),
            run: cancel
          }
        }),
        hide: () => uiDismiss?.(noteKey)
      });
    // SOG-0916 b : le compte des travaux pour le lien « Travaux du lanceur (n) », lu sur regen/list (au plus toutes les 3 s, sans bruit : un échec ne dit rien) ; null = pas lu, -1 = pas de liste
    const JOBS_WAIT_MS = 1500;
    let jobsN = null,
      jobsAt = 0,
      jobsP = null,
      jobsBody =
      null, // le corps de la dernière lecture (la pastille et le bloc d'état de l'en-tête le lisent : UNE lecture pour tous), null : pas de liste
      jobsAns =
      false; // la dernière lecture a eu une réponse (sinon le dernier état reste : un lanceur lent ne fait pas disparaître la pastille)
    async function readJobs(min = 3000, quiet = false) {
      if (info?.lan) return;
      if (Date.now() - jobsAt < min) return jobsP; // la lecture récente (ou en cours) est rendue à qui l'attend : `busy.ready()`
      jobsAt = Date.now();
      return jobsP = (async () => {
        // la lecture est BORNÉE (le lanceur pris est celui qui répond le plus mal) : au-delà, le lien reste sans nombre et le prend au dessin suivant
        const ctl = new AbortController(),
          timer = setTimeout(() => ctl.abort(), JOBS_WAIT_MS),
          res = await request('regen/list', {
            signal: ctl.signal,
            quiet
          }).catch(() => null).finally(() => clearTimeout(timer)),
          b = res?.body;
        jobsAns = !!res;
        if (!res) return;
        jobsBody = res.status < 400 && b?.ok === true ? b : null;
        if (res.status >= 400 || b?.ok !== true) return void(jobsN = -1);
        const n = x => Array.isArray(x) ? x.length : 0;
        jobsN = Math.min(9999, [b.place, b.side].filter(Boolean).length + n(b.reads) + n(b.queue) + n(b.locks));
      })();
    }
    /** Le travail que le lanceur dit tenir (regen/list, lecture BORNÉE : le lanceur pris est celui qui répond le plus mal) : ses champs bornés (`runningOf`), null sans travail ou sans liste. */
    async function jobRunning() {
      if (info?.lan) return null;
      const ctl = new AbortController(),
        timer = setTimeout(() => ctl.abort(), JOBS_WAIT_MS),
        res = await request('regen/list', {
          signal: ctl.signal
        }).catch(() => null).finally(() => clearTimeout(timer)),
        b = res?.body,
        j = res && res.status < 400 && b?.ok === true ? b.place || b.side : null;
      return j && typeof j === 'object' ? runningOf({
        running: j
      }).running || null : null;
    }
    /** L'ÉTAT du lanceur, d'après la réponse (`request()`, ou `call()` rendu tel) d'UNE demande : { kind, tone, text, running? } — kind 'ok' | 'norepo' | 'busy' | 'refused' | 'unreadable' | 'unreachable',
     *  tone '' | 'grey' (occupé) | 'warn' (orange : injoignable, illisible, refus), text la phrase du cadre (vide pour 'ok' et 'norepo', qui ne sont pas des états de phrase). Un lanceur occupé ou sans réponse est
     *  interrogé sur regen/list (au plus 1,5 s) : le travail en cours est nommé « Reporté : le lanceur travaille (Cartes · Lire). » ; « ne répond pas » ne se dit que de l'injoignable. */
    async function state(answer) {
      // la réponse de `request()` ({ status, body }) ou celle de `call()` (le corps tel quel ; { ok: false, status, … } ; { ok: false, offline: true } : aucune réponse)
      const res = answerOf(answer);
      const lan = !!info?.lan,
        pre = runningOf(res?.body).running || null;
      let st = stateOf(res, {
        lan,
        running: pre
      });
      if (st.kind === 'unreachable' || (st.kind === 'busy' && !st.running) || (st.kind === 'refused' && res?.status >= 500 && !lan)) {
        const r = await jobRunning();
        if (r) st = stateOf(res, {
          lan,
          running: r
        });
      }
      const o = {
        view: globalThis.FrameJobsView
      };

      // `named` : la phrase nomme le travail en cours ; un module qui a gardé le geste (« En attente : … ») n'ajoute la phrase du cadre que si elle le nomme
      return {
        ...st,
        named: !!stateName(st, tr, o),
        text: stateText(st, tr, o)
      };
    }
    const jobsLink = () => info?.lan || jobsN === -1 ? null : {
      label: jobsN === null ? tr(WORDS.jobsNone) : tr(WORDS.jobs, {
        n: jobsN
      }),
      href: '#settings?card=jobs'
    };
    const busy = Object.freeze({
      text: (res, o) => (readJobs(), busyText(res?.running, tr, {
        view: globalThis.FrameJobsView,
        waits: o?.waits === true
      })), // SOG-0916 b : « Le lanceur est pris : … » (la phrase ne promet « Votre demande partira… » qu'à qui relance : { waits: true })
      link: () => (readJobs(),
        jobsLink()
      ), // « Travaux du lanceur (n) » : { label, href } ; null sans liste (appareil appairé, lanceur plus ancien que la liste)
      ready: () => Promise.race([Promise.resolve(readJobs()).catch(() => {}), new Promise(done => setTimeout(done,
        JOBS_WAIT_MS))]), // le compte lu, au plus JOBS_WAIT_MS : qui dessine la ligne durable l'attend, jamais plus longtemps
      /** La liste des travaux, lue au plus toutes les `min` ms (la lecture BORNÉE de « Travaux du lanceur (n) » : une seule pour tous) : { ok (le lanceur a répondu), body (la liste de BUGS, null : pas de liste) } ; la pastille de l'en-tête la relit toutes les 5 s (2 s pendant un travail). */
      list: async (o = {}) => {
        await readJobs(o.min ?? 1500, o.quiet === true);
        return {
          ok: jobsAns,
          body: jobsBody
        };
      },
      later: wait.later,
      cancel: wait.cancel,
      pending: wait.pending
    });
    return Object.freeze({
      info: () => info ? {
        ...info
      } : null,
      busy,
      state,
      call,
      job,
      resume,
      current,
      read,
      upload
    });
  }

  return {
    info: () => info,
    request,
    forModule
  };
}
let busySeq = 0; // un numéro par ctx.launcher : la clé de la note « En attente » (une par écran)
