// V3 data — la ligne « Cartes du poste » du panneau Procédures (SOG-0843, les mots de l'ergonome du 9 déc. 2026) : l'état des cartes de CE poste, lu par
// AeroDB.chartsLocal() (base/charts { action: 'local' } : les noms, tailles et dates des cartes sur le disque comparés à ce que le lanceur a lu, sans lire de
// PDF), sous les États, avant les trois boutons ; et le geste « Lire les cartes » / « Reprendre la lecture » (base/charts-build), suivi comme les autres travaux
// de l'écran (la marche du panneau, « Arrêter » et la phrase sous lui). Rien n'est gardé : l'état est relu à l'ouverture du panneau et à la fin d'une lecture ou
// d'une construction des procédures (qui finit par la lecture des cartes).
//
// API : chartsLineHtml() (la ligne, ou rien), readCharts(force) (relit l'état puis redessine la ligne), startCharts() (le geste).
import * as M from './model.js';
import {
  TX
} from './texts.js';
import {
  busyNow,
  esc,
  frozen,
  S,
  tt
} from './state.js';
import {
  launch,
  settle
} from './follow.js';

/** L'état lu de l'écran monté : `state` (la réponse de chartsLocal, ou null), `asked` (la lecture est demandée ou faite). */
const C = () => S.charts ||= {
  state: null,
  asked: false
};
/** Le lanceur connaît-il ce verbe ? (regen/verbs, lu au montage) */
const knows = v => Array.isArray(S.known) && S.known.includes(v);

/** Relit l'état des cartes de CE poste (une fois par ouverture ; `force` : après une lecture ou une construction), puis redessine la ligne. Ne lève jamais. */
export async function readCharts(force = false) {
  const me = S,
    c = C();
  if ((c.asked && !force) || !knows('base/charts') || typeof S.ctx.aerodb?.chartsLocal !== 'function') return;
  c.asked = true;
  let r = null;
  try {
    r = await S.ctx.aerodb.chartsLocal();
  } catch {
    r = null;
  }
  if (S !== me) return;
  c.state = r?.state === 'ok' ? r : null;
  if (r?.state === 'busy') c.asked = false; // « pas maintenant » : redemandé au prochain dessin, jamais dit « aucune carte »
  renderCharts();
}

/** Redessine la ligne en place, seulement si son texte change. */
function renderCharts() {
  const el = S.body?.querySelector('[data-charts-line]'),
    html = chartsLineHtml(false);
  if (!el) return;
  const t = document.createElement('template');
  t.innerHTML = html;
  const fresh = t.content.firstElementChild;
  if (!fresh) return el.remove();
  if (fresh.outerHTML !== el.outerHTML) el.replaceWith(fresh);
}

/** Le texte de la ligne et son bouton ('go', 'resume' ou '') d'après l'état lu ; null : pas de ligne. Le cycle est dit par son numéro AIRAC (« 2612 »). */
function lineOf(st) {
  if (!st) return null;
  if (st.onDisk === 0) return [tt(TX.chartsLine.none), ''];
  // SOG-0863 : les cartes sont celles d'AUTRES lecteurs (`stale`, l'empreinte des lecteurs a changé) : lues, encore servies, à relire ; jamais « pas encore lues » (après un arrêt `stale` retombe à 0 : l'état mixte garde ses mots)
  if (st.read === 0 && !st.stopped && Number.isInteger(st.stale) && st.stale > 0) return [tt(TX.chartsLine.stale, {
    n: st.stale
  }), 'go'];
  if (st.read === 0 && !st.stopped) return [tt(TX.chartsLine.unread), 'go'];
  if (st.read < st.onDisk) return st.stopped ? [tt(TX.chartsLine.stopped, {
    r: st.read,
    n: st.onDisk
  }), 'resume'] : [tt(TX.chartsLine.partial, {
    r: st.read,
    n: st.onDisk,
    m: st.onDisk - st.read
  }), 'go'];
  return [tt(TX.chartsLine.read, {
    n: st.read,
    k: st.calibrated ? tt(TX.chartsLine.cal, {
      k: st.calibrated
    }) : tt(TX.chartsLine.cal0),
    c: st.cycle && S.airac ? M.cycleName(S.airac, st.cycle) : st.cycle || '',
    e: tt(st.outdated ? st.read === 1 ? TX.chartsLine.old1 : TX.chartsLine.old : TX.chartsLine.end)
  }), ''];
}

/** La ligne « Cartes du poste », sous les États du panneau Procédures : le texte, puis le bouton aligné à gauche comme les trois boutons du panneau ; gris pendant
 *  une opération. `ask` : la première fois, la lecture de l'état est demandée (la ligne vient quand l'état est lu). */
export function chartsLineHtml(ask = true) {
  if (!knows('base/charts')) return ''; // un lanceur qui ne dit pas l'état des cartes : pas de ligne
  if (ask && !C().asked) queueMicrotask(() => readCharts());
  const l = lineOf(C().state);
  if (!l) return '<div data-charts-line hidden></div>'; // la place de la ligne, remplie quand l'état est lu
  const [text, verb] = l,
  btn = verb && knows(`${M.CHARTS.set}/${M.CHARTS.verb}`) ? `<p class="d-verbs"><button type="button" data-verb="charts-read" data-charts-act="${verb}"${frozen() || busyNow() ? ' disabled' : ''}>${esc(tt(verb === 'resume' ? TX.chartsLine.resume : TX.chartsLine.go))}</button></p>` : '';
  return `<div class="d-charts" data-charts-line><p data-charts-text>${esc(text)}</p>${btn}</div>`;
}

/** La ligne d'un point de la carte des États (zonemap.js showInfo) : « … · cartes pas encore lues » quand les cartes de ce terrain sont sur le disque et pas
 *  encore lues (l'état par terrain de chartsLocal, le même état du lanceur, aucune lecture de plus) ; le texte tel quel sinon. */
export const chartsPoint = (text, icao) => {
  const k = C().state?.aerodromes?.[icao];
  return k === 'unread' || k === 'stale' ? tt(k === 'stale' ? TX.chartsLine.pointStale : TX.chartsLine
    .point, { // 'stale' : lues par d'autres lecteurs, à relire (SOG-0863)
      s: text
    }) : text;
};

/** « Lire les cartes » / « Reprendre la lecture » : la lecture des cartes du poste (base/charts-build, sans argument), suivie dans le panneau des procédures ;
 *  la fin relit la ligne (follow.js : endCharts). Rien si une opération tourne. */
export async function startCharts() {
  const me = S;
  if (frozen() || busyNow() || !knows(`${M.CHARTS.set}/${M.CHARTS.verb}`)) return;
  await settle(me, await launch(M.CHARTS.set, M.CHARTS.verb, {}, []), true);
}
