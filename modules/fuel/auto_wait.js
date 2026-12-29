// V3 fuel — « Auto » (ou « Calculer A → B ») touché pendant que les données du pays MANQUENT (l'ergonome, 29 déc. 2026, Q2 du lot « base vide ») :
// « Calcul FPL auto », c'est le geste « Auto » ; rien de ce que le pilote n'a pas demandé n'est calculé. Touché sans base, le geste n'est ni refusé ni perdu :
//   · les données sont DEMANDÉES par le geste (ce dont le vol a besoin, `reference.need`, puis `take` en geste) — seulement ce qui ne court pas déjà : la demande d'office
//     du vol qui tourne suffit, aucun second téléchargement ;
//   · pendant l'attente le bouton reste éteint (no_base.js) avec sa cause écrite contre lui : la ligne de l'étape Route (TEXTS.autoWait de route_texts.js, les mots de l'ergonome) ;
//   · le calcul part DE LUI-MÊME à l'arrivée des données (la base n'est plus absente), tant que l'écran reste sur ce vol (même départ, même arrivée) ;
//   · l'attente TOMBE : départ, arrivée ou vol changés, Carburant quitté, ou les données en échec (la fin du travail lue par la pastille des travaux, 'sog-job-end') :
//     la ligne « Sans base, le vol est compté en ligne droite… » reste seule. Rien n'est écrit (ni vol ni appareil), rien n'est rejoué plus tard.
// API : touch(S, geste, tt), drop(S, tt), arrived(S, lancer, tt), listen(S, tt) → arrêt, paint(S, tt). L'attente vit dans S.autoWait = { kind, key, zone } (la page seule).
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
    text = w ? tt(TEXTS.autoWait, {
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

/** Le geste touché sans base (`kind` : 'rauto' ou 'rcompute') : gardé, dit, et les données demandées par lui (seulement ce qui ne court pas déjà). */
export function touch(S, kind, tt) {
  if (!S?.flight?.route?.dep || !S.flight.route.arr) return;
  S.autoWait = {
    kind,
    key: keyOf(S.flight),
    zone: zoneOf(S)
  };
  paint(S, tt);
  ask(S);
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
/** L'attente tombe (autre vol, écran quitté, données en échec) : la ligne et la cause partent. */
export function drop(S, tt) {
  if (!S?.autoWait) return;
  S.autoWait = null;
  paint(S, tt);
}
/** Les données sont là (la base n'est plus absente) : le geste qui attendait part de lui-même, s'il porte encore sur ce vol. */
export function arrived(S, run, tt) {
  const w = S?.autoWait;
  if (!w) return;
  drop(S, tt);
  if (w.key === keyOf(S.flight)) run(w.kind);
}
/** La fin d'une mise à jour de la base EN ÉCHEC (frame/lib/jobs_pill.js, 'sog-job-end') pour le pays attendu : l'attente tombe. Rend l'arrêt de l'écoute. */
export function listen(S, tt) {
  const on = e => {
    const d = e?.detail,
      w = S.autoWait;
    if (!w || d?.set !== 'base' || d.verb !== 'update' || d.ok !== false) return;
    if (!w.zone || !Array.isArray(d.zones) || d.zones.includes(w.zone)) drop(S, tt);
  };
  window.addEventListener('sog-job-end', on);
  return () => window.removeEventListener('sog-job-end', on);
}
