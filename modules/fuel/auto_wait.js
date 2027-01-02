// V3 fuel — « Auto » (ou « Calculer A → B ») touché pendant que les données du pays MANQUENT (l'ergonome, 29 déc. 2026, Q2 du lot « base vide ») :
// « Calcul FPL auto », c'est le geste « Auto » ; rien de ce que le pilote n'a pas demandé n'est calculé. Touché sans base, le geste n'est ni refusé ni perdu :
//   · les données sont DEMANDÉES par le geste (ce dont le vol a besoin, `reference.need`, puis `take` en geste) — seulement ce qui ne court pas déjà : la demande d'office
//     du vol qui tourne suffit, aucun second téléchargement ;
//   · pendant l'attente le bouton reste éteint (no_base.js) avec sa cause écrite contre lui : la ligne de l'étape Route (TEXTS.autoWait de route_texts.js, les mots de l'ergonome) ;
//   · le calcul part DE LUI-MÊME à l'arrivée des données (la base n'est plus absente), tant que l'écran reste sur ce vol (même départ, même arrivée) ;
//   · l'attente TOMBE : départ, arrivée ou vol changés, Carburant quitté, ou les données en échec (la fin du travail lue par la pastille des travaux, 'sog-job-end') :
//     la ligne « Sans base, le vol est compté en ligne droite… » reste seule. Rien n'est écrit (ni vol ni appareil), rien n'est rejoué plus tard.
// Le même geste ATTEND AUSSI LE RAD (l'ergonome, 29 déc. 2026) : un vol IFR au FL195 ou plus touché pendant que la prise du RAD court (rad_need.js,
// mustWait : seulement une prise qui TOURNE, jamais un lanceur occupé ailleurs) est gardé de même — même ligne — dit par
// TEXTS.radWait, et part à la fin de la prise dite par AeroDB (aerodb.on('rad')), réussie, en échec ou arrêtée par le pilote (sans RAD, la ligne
// noRad le dit), ou à la borne `ms` que donne rad_need.js : la fin du suivi d'AeroDB, après quoi plus aucun signal ne vient (why: 'rad' ;
// la base : why: 'base'). Les boutons restent ALLUMÉS (l'ergonome, 29 déc. 2026 : on n'éteint que l'impossible ; sans base le calcul l'est, pendant
// la prise du RAD il ne l'est pas) : un second toucher, à une seconde au moins du premier (un double-clic n'en est pas un), calcule tout de suite
// sans le RAD et LÂCHE le geste gardé — à l'arrivée du RAD rien ne se recalcule seul (« Recalculer avec le RAD » sert ensuite) ; la prise continue.
// Ce choix tient : chaque toucher suivant calcule tout de suite (S.radChosen), jusqu'à la fin de cette prise ou un autre vol.
// Les deux attentes ne s'empilent pas : celle de la base d'abord, celle du RAD à l'arrivée des données (module.js).
// API : touch(S, geste, tt, why), drop(S, tt), arrived(S, lancer, tt, why), listen(S, tt) → arrêt, paint(S, tt). L'attente vit dans
// S.autoWait = { kind, key, zone, why, run, at } et S.radChosen = { key, at } (la page seule).
import {
  bandOfFlight,
  needFlightOf
} from '../../frame/lib/need_flight.js';
import {
  levelBand
} from '../../frame/lib/current_flight.js';
import {
  TEXTS
} from './route_texts.js';

/** Le vol de l'attente : son départ et son arrivée (un autre couple, c'est un autre vol). */
const keyOf = f => `${String(f?.route?.dep || '').toUpperCase()}|${String(f?.route?.arr || '').toUpperCase()}`;
/** Le pays des données attendues : celui du départ, sinon de l'arrivée (la liste livrée ou la base du poste, `reference.preview`) ; '' s'il n'est pas connu. */
function zoneOf(S) {
  const R = S.ctx.aerodb?.reference,
    r = S.flight?.route || {};
  for (const c of [r.dep, r.arr]) {
    const z = c && R?.preview?.(c)?.zone;
    if (typeof z === 'string' && z) return z;
  }
  return '';
}

/** La ligne de l'étape Route et la cause écrite contre les boutons, d'après l'attente (aucune : la ligne cachée, plus de cause). */
export function paint(S, tt) {
  const b = S?.body;
  if (!b) return;
  const w = S.autoWait,
    p = b.querySelector('[data-autowait]'),
    names = w?.zone ? S.ctx.aerodb?.zoneNames?.(w.zone) : null,
    text = w?.why === 'rad' ? tt(S.radNeed?.rad?.taking === 'fra' ? TEXTS.fraWait : TEXTS.radWait) : w ? tt(TEXTS.autoWait, {
      c: Array.isArray(names) ? tt(names) : String(S.flight?.route?.dep || '').toUpperCase()
    }) : '';
  if (p) {
    p.hidden = !w;
    if (p.textContent !== text) p.textContent = text;
  }
  for (const x of b.querySelectorAll('[data-do="rauto"], [data-reng] [data-do="rcompute"]')) {
    if (w && x.dataset.do === w.kind) x.setAttribute('aria-describedby', 'fu-autowait');
    else if (x.getAttribute('aria-describedby') === 'fu-autowait') x.removeAttribute('aria-describedby');
  }
}

const AGAIN_MS = 1000; // un toucher à moins d'une seconde du premier est le même (un double-clic), pas un second toucher

/** Le geste touché (`kind` : 'rauto' ou 'rcompute') : gardé et dit. `why` 'base' (sans base) : les données demandées par lui (seulement ce qui
 *  ne court pas déjà) ; 'rad' : rien de demandé, la prise court déjà, `run` le lance au plus tard dans `ms` millisecondes ; un second toucher
 *  pendant l'attente du RAD part tout de suite par `run`, sans le RAD, et lâche le geste gardé. */
export function touch(S, kind, tt, why = 'base', run = null, ms = 0) {
  if (!S?.flight?.route?.dep || !S.flight.route.arr) return;
  const was = S.autoWait,
    key = keyOf(S.flight),
    now = S.radChosen?.key === key ? S.radChosen : null;
  if (why === 'rad' &&
    now) { // le pilote a choisi de calculer sans attendre : chaque toucher suivant part tout de suite, jusqu'à la fin de cette prise
    if (Date.now() - now.at < AGAIN_MS) return; // un double-clic : le même toucher
    now.at = Date.now();
    return void run?.(kind);
  }
  if (why === 'rad' && was?.why === 'rad' && was.key === key) {
    if (Date.now() - was.at < AGAIN_MS) return; // un double-clic : le même toucher
    drop(S, tt); // le second toucher : le geste gardé est lâché, rien ne se recalculera seul à l'arrivée du RAD
    S.radChosen = {
      key,
      at: Date.now()
    }; // et le choix tient pour les touchers suivants de cette prise (Sécurisation, 29 déc. 2026)
    return void run?.(kind);
  }
  const w = S.autoWait = {
    kind,
    key,
    zone: why === 'base' ? zoneOf(S) : '',
    why,
    run,
    at: Date.now()
  };
  clearTimeout(was?.timer);
  paint(S, tt);
  if (why === 'base') return void ask(S);
  w.timer = setTimeout(() => S.autoWait === w && arrived(S, run, tt, 'rad'), ms);
}
/** Ce dont le vol a besoin, demandé par le geste : `need` décide (un pays qui se construit déjà n'y est plus), `take` en geste part pour le reste. Ne lève jamais. */
async function ask(S) {
  try {
    const R = S.ctx.aerodb?.reference,
      n = typeof R?.need === 'function' && typeof R?.take === 'function' ? needFlightOf(S.flight, {
        band: bandOfFlight(S.flight, levelBand)
      }) : null;
    if (!n) return;
    const d = await R.need(n);
    if (Array.isArray(d?.needs) && d.needs.length) await R.take(d.needs, {
      gesture: true
    });
  } catch {
    /* la demande est un confort du geste : l'attente reste, l'échec se dit par la note du cadre */
  }
}
/** L'attente du RAD redite et rebornée (`ms`) : la prise passe aux points FRA (la phrase change), ou la PREMIÈRE lecture de l'état, attendue (rad_need.js
 *  mustWait, K3326), dit que la prise court — la borne courte de la lecture devient la fin du suivi d'AeroDB. Sans attente du RAD : la ligne seule. */
export function rearm(S, tt, ms) {
  const w = S?.autoWait;
  paint(S, tt);
  if (w?.why !== 'rad') return;
  clearTimeout(w.timer);
  w.timer = setTimeout(() => S.autoWait === w && arrived(S, w.run, tt, 'rad'), ms);
}
/** L'attente tombe (autre vol, écran quitté, données en échec) : la ligne et la cause partent. */
export function drop(S, tt) {
  if (!S?.autoWait) return;
  clearTimeout(S.autoWait.timer);
  S.autoWait = null;
  paint(S, tt);
}
/** Ce qu'attendait le geste est là (`why` 'base' : la base n'est plus absente ; 'rad' : la prise est finie) : il part de lui-même, s'il porte
 *  encore sur ce vol. */
export function arrived(S, run, tt, why = 'base') {
  if (why === 'rad' && S) S.radChosen = null; // la prise est finie : le choix de « sans attendre » tombe avec elle
  const w = S?.autoWait;
  if (!w || w.why !== why) return;
  drop(S, tt);
  if (w.key === keyOf(S.flight)) run(w.kind);
}
/** La fin d'une mise à jour de la base EN ÉCHEC (frame/lib/jobs_pill.js, 'sog-job-end') pour le pays attendu : l'attente tombe. Rend l'arrêt de l'écoute. */
export function listen(S, tt) {
  const on = e => {
    const d = e?.detail,
      w = S.autoWait;
    if (!w || w.why !== 'base' || d?.set !== 'base' || d.verb !== 'update' || d.ok !== false) return;
    if (!w.zone || !Array.isArray(d.zones) || d.zones.includes(w.zone)) drop(S, tt);
  };
  window.addEventListener('sog-job-end', on);
  return () => window.removeEventListener('sog-job-end', on);
}
