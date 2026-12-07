// V3 data — les hachures de la carte des pays : UN pas fixe sur l'écran, en pixels CSS (SOG-0842), celui des pastilles de la légende.
// Les motifs sont en unités du chemin (la carte se zoome en changeant le viewBox) : leur pas en unités = le pas en pixels × les unités du chemin par pixel CSS, qui change avec le zoom, le cadre de départ
// (carte limitée en largeur ou en hauteur) et la taille de la carte. Il est écrit AVEC sa valeur au dessin (d'après la dernière mesure), puis recalculé là où la taille de la carte change : un geste de zoom
// (setView de mapview.js), un dessin du panneau, un changement de taille de la carte (ResizeObserver : un événement). Une écriture n'a lieu que si la valeur change.
import {
  S
} from './state.js';
import {
  HATCH_PX,
  hatchUnits,
  okBox
} from './model_mapview.js';

/** Le texte des deux motifs (« à relire » et « vert et orange »), pour `u` unités du chemin par pixel CSS. */
export function hatchDefsHtml(u) {
  const w = k => hatchUnits(HATCH_PX[k], u),
    h = k => hatchUnits(HATCH_PX[k] / 2, u);
  return `<pattern id="d-redo" data-hatch="redo" width="${w('redo')}" height="${w('redo')}" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="${h('redo')}" height="${w('redo')}" fill="var(--sog-ok)"></rect></pattern><pattern id="d-mix" data-hatch="mix" width="${w('mix')}" height="${w('mix')}" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)"><rect width="${h('mix')}" height="${w('mix')}" fill="var(--sog-ok)"></rect><rect x="${h('mix')}" width="${h('mix')}" height="${w('mix')}" fill="var(--sog-warn)"></rect></pattern>`;
}
const put = (el, k, v) => {
  if (el.getAttribute(k) !== v) el.setAttribute(k, v);
};
/** Remet les motifs d'une carte à leur pas en pixels, d'après sa taille à l'écran ; garde la mesure (S.cw.hatch) pour le prochain dessin. Rien d'une carte qu'on ne mesure pas (cachée). */
export function fitHatch(svg) {
  const a = svg?.getScreenCTM?.()?.a;
  if (!(a > 0) || !S?.cw) return;
  const u = 1 / a,
    vb = String(svg.getAttribute('viewBox') || '').trim().split(/\s+/).map(Number);
  S.cw.hatch = {
    u,
    vw: okBox(vb) ? vb[2] : 0
  };
  for (const p of svg.querySelectorAll('pattern[data-hatch]')) {
    const k = p.dataset.hatch,
      w = hatchUnits(HATCH_PX[k], u),
      h = hatchUnits(HATCH_PX[k] / 2, u);
    put(p, 'width', w);
    put(p, 'height', w);
    p.querySelectorAll('rect').forEach((r, i) => {
      put(r, 'width', h);
      put(r, 'height', w);
      if (i) put(r, 'x', h);
    });
  }
}

function fitAll() {
  for (const svg of S?.body?.querySelectorAll('[data-wmap]') || []) fitHatch(svg);
}
/** Après un dessin : les cartes neuves sont mesurées et suivies (leur taille change : la fiche s'ouvre, la fenêtre bouge, le panneau se replie). */
export function watchHatch() {
  if (!S?.body) return;
  S.hatchRO ||= typeof ResizeObserver === 'function' ? new ResizeObserver(fitAll) : null;
  S.hatchRO?.disconnect();
  for (const svg of S.body.querySelectorAll('[data-wmap]')) {
    fitHatch(svg);
    S.hatchRO?.observe(svg);
  }
}
/** Au démontage : plus d'observation. */
export function unwatchHatch() {
  S?.hatchRO?.disconnect();
}
