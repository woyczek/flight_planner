// V3 fuel — le BESOIN DU RAD (lot n° 10 de « RAD automatique », cadrage du 23 déc. 2026, décisions D1, D2, D6) : à chaque écriture du vol, à sa reprise
// et avant la recherche du niveau « Auto », Carburant dit à AeroDB les FAITS du vol — départ, arrivée, niveau de vol (FL195 ou plus), règles
// (route.rules ; absente : pas VFR), date — par aerodb.radEnsure(faits). C'est le lanceur qui juge, avant tout réseau, et qui prend UNE archive en
// arrière-plan ; ici rien n'est décidé du réseau. Mémoire sur les faits : le même vol ne redemande rien. Sans radEnsure (AeroDB ne l'a pas
// encore) : rien ne se passe et rien n'est dit. Filet : une réponse « sans RAD » d'un vol qui ne fait que survoler la zone le demande aussi (une
// fois par vol), marquée noRad. L'état rendu — { state, reason, status }, listes fermées du cadrage § 3 n° 9 — est relu (radState, si AeroDB l'a)
// tant que la prise court ; la ligne que l'écran en tire est dans route_refused.js (UN seul endroit : celle de noRad). D1 : rien de ce qui est affiché
// (la liste, la route prise, le niveau Auto) ne change ; seule la ligne change, sur place, et le geste « Recalculer avec le RAD » refait le calcul.
// Ce fichier ne dépend de rien (route_refused.js l'importe).

/** Les états et les raisons que le lanceur peut dire (listes fermées) : un autre mot n'est pas dit. */
const STATES = ['held', 'read', 'unchanged', 'queued', 'running', 'refused', 'failed', 'not-needed', 'out-of-range'],
  UNREAD = ['format', 'archive', 'no-book', 'cycle', 'shape', 'child'], // le fichier est là, il ne se lit pas
  FL_MIN = 195, // le seuil du RAD (centaines de pieds)
  POLL_MS = 3000,
  POLL_MAX = 400; // un quart d'heure, puis on s'arrête

let painter = null, // la fonction qui récrit la ligne sur place (route_refused.js)
  cur = null; // l'écran (S de module.js) qui a demandé le dernier

/** Pose la fonction qui redessine la ligne quand l'état change (route_refused.js, à son chargement). */
export const onChange = fn => {
  painter = fn;
};

/** Les faits du vol, ou null quand le RAD n'a pas lieu d'être : pas de départ ni d'arrivée, un vol VFR, un niveau sous FL195. fl : le niveau en centaines
 *  de pieds (routeFl() de module.js, ou le plus haut des niveaux d'« Auto »). */
export function factsOf(flight, fl) {
  const r = flight?.route || {},
    dep = String(r.dep || '').trim().toUpperCase(),
    arr = String(r.arr || '').trim().toUpperCase(),
    rules = String(r.rules || '').trim().toUpperCase(),
    ms = Date.parse(flight?.planned_at || '');
  if (!dep || !arr || !(+fl >= FL_MIN) || rules === 'V') return null;
  return {
    dep,
    arr,
    fl: +fl,
    rules,
    date: new Date(Number.isFinite(ms) ? ms : Date.now()).toISOString().slice(0, 10)
  };
}

/** Ce que le lanceur a dit, réduit aux listes fermées ; null si ce n'est pas un état connu. */
const readState = r => STATES.includes(r?.state) ? {
  state: r.state,
  reason: typeof r.reason === 'string' ? r.reason : '',
  status: Number.isInteger(+r.status) && +r.status > 0 ? +r.status : 0
} : null;

const running = st => st === 'running' || st === 'queued';

/** Retient l'état dit, redessine la ligne s'il a changé, et suit la prise tant qu'elle court. */
function apply(s, r, facts) {
  const n = s.radNeed,
    got = readState(r);
  if (!n || !got) return;
  const before = n.rad?.state;
  if (running(before) || running(got.state)) n.wasRunning = true;
  n.rad = got;
  if (before !== got.state) painter?.(s);
  if (!running(got.state)) return;
  const A = s.ctx.aerodb;
  let k = 0;
  const poll = () => {
    n.timer = 0;
    if (s !== cur || n.rad !== got || ++k > POLL_MAX) return;
    Promise.resolve().then(() => typeof A.radState === 'function' ? A.radState() : A.radEnsure(facts)).then(x => {
      const g = readState(x);
      if (g && n.rad === got) apply(s, g, facts);
      else if (n.rad === got) n.timer = setTimeout(poll, POLL_MS);
    }, () => {
      n.timer = setTimeout(poll, POLL_MS);
    });
  };
  n.timer = setTimeout(poll, POLL_MS);
  s.stops?.push(() => clearTimeout(n.timer));
}

/** Demande la prise au lanceur (par AeroDB) ; une réponse qui n'en est pas une, ou un échec, ne dit rien. */
function post(s, facts) {
  const A = s.ctx?.aerodb;
  Promise.resolve().then(() => A.radEnsure(facts)).then(r => apply(s, r, facts), () => {});
}

/** Le vol a été écrit, repris ou va chercher son niveau : demande le RAD s'il y a lieu, UNE fois par jeu de faits (la mémoire est sur l'écran s). */
export function need(s, fl) {
  if (!s || typeof s.ctx?.aerodb?.radEnsure !== 'function') return; // AeroDB ne l'a pas : rien, et rien n'est dit
  cur = s;
  const f = factsOf(s.flight, fl),
    n = s.radNeed ||= {};
  if (!n.click) { // le geste « Recalculer avec le RAD » : la ligne d'arrivée s'efface (un calcul encore sans RAD reprend sa phrase)
    n.click = e => {
      if (e.target?.closest?.('[data-radredo]')) n.redone = true;
    };
    document.addEventListener('click', n.click, true);
    s.stops?.push(() => document.removeEventListener('click', n.click, true));
  }
  n.fl = fl;
  if (!f) return;
  const key = JSON.stringify(f);
  if (n.key === key) return;
  Object.assign(n, {
    key,
    net: false,
    wasRunning: false,
    redone: false,
    rad: null
  });
  post(s, f);
}

/** Le filet : une réponse du moteur SANS RAD (la ligne noRad est dessinée) d'un vol que la prise n'a pas pris — il ne fait que survoler la zone du
 *  RAD — le demande aussi, une fois, avec noRad. Appelé par la ligne noRad (route_refused.js) ; sans effet quand la prise suit son cours. */
export function safety() {
  const s = cur,
    n = s?.radNeed,
    f = n && factsOf(s.flight, n.fl);
  if (!f || n.net || n.rad && !['not-needed', 'out-of-range'].includes(n.rad.state)) return;
  n.net = true;
  post(s, {
    ...f,
    noRad: true
  });
}

/** Ce que la ligne dit : { kind: 'running' | 'landed' | 'refused' | 'unread' | 'general', status } ; null : la ligne ordinaire de noRad. */
export function view() {
  const n = cur?.radNeed,
    r = n?.rad;
  if (!r) return null;
  if (running(r.state)) return {
    kind: 'running'
  };
  if (['read', 'unchanged', 'held'].includes(r.state)) return n.wasRunning && !n.redone ? {
    kind: 'landed'
  } : null;
  if (r.state === 'refused' && r.reason === 'http' && r.status) return {
    kind: 'refused',
    status: r.status
  };
  if (r.state === 'refused' || r.state === 'failed') return {
    kind: r.state === 'failed' && UNREAD.includes(r.reason) ? 'unread' : 'general',
    status: 0
  };
  return null;
}

export const screen = () => cur;
