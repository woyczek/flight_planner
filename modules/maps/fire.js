// V3 maps — SOG-1026, the group « Feu et secours » of Couches (the ergonomist, 1 Jan 2027): the scooping areas and the hospitals, one box
// each, beside the pelican sites (pelican.js). The scooping sites come from aerodb.scoopZones() (SOG-0849: the national operations order,
// delivered, published or read on this workstation; points only, at most 400), the hospitals from aerodb.hospitalHeliports() (SOG-0844:
// the SIA list linked to the base by its codes; the position is the base's). A file of data/ stays an untrusted entry: the names are
// written (halo, textContent), never read to choose a style. Nothing is asked of the network here.
// Interface:
//   fireRead()            -> reads both lists at mount (S.scoop, S.hosp); the boxes and the Map are redone when they arrive
//   scoopAvail(), hospAvail() -> true when the workstation has the family (otherwise its box is off, « pas encore sur ce poste »)
//   hospCodes()           -> Set of the base codes of the hospital heliports (layers.js adHidden: drawn by « Hôpitaux » only)
//   drawScoop(ctx, toC, W, H, zoomOn) -> the touch targets [{ x, y, s }]; a full sign for a listed site, a hollow one for a site the
//                            order marks « (à tester) » (the sign does not lie); names from the « pelicanNames » threshold
//   scoopTap(x, y)        -> true when the card of a site is shown (name, zone and department, « à tester », the sentence of Données)
//   fireHtml(ctx)         -> the group of Couches: « Feu et secours », then « Zones d'écopage », « Hôpitaux », « Pélicandromes » (it left « Selon
//                            le vol »: the place changes, not the rule), each with the line of its signs
//   fireFill()            -> after fillLayers: a family without data keeps its box, off and greyed, with « Pas encore sur ce poste · Données »
import {
  S,
  esc,
  tt
} from './state.js';
import {
  TX
} from './texts.js';
import {
  schedule
} from './draw.js';
import {
  fillLayers
} from './layers.js';
import {
  showTip,
  hideTips
} from './tips.js';
import {
  pelAvail
} from './pelican.js';

/** The sites kept at most (AeroDB's bound), the one tint of the water (the pelican sites' own), the sites of one card at most. */
const MAX_SITES = 400,
  DATA_HOME = '?app=maintenance#data', // the page Données (flight_charts.js DATA_HOME)
  TINT = '#0277bd',
  CARD_MAX = 3;

/** Reads the two lists (at mount): S.scoop = { sites }, S.hosp = { codes }; without the function, without a list or on a refusal the family
 *  is empty and its box says so. */
export async function fireRead() {
  const me = S,
    A = me?.ctx.aerodb,
    [sc, ho] = await Promise.all([
      typeof A?.scoopZones === 'function' ? A.scoopZones().catch(() => null) : null,
      typeof A?.hospitalHeliports === 'function' ? A.hospitalHeliports().catch(() => null) : null
    ]);
  if (S !== me) return;
  S.scoop = {
    sites: sc?.ok && Array.isArray(sc.sites) ? sc.sites.slice(0, MAX_SITES) : []
  };
  S.hosp = {
    codes: new Set(ho?.ok && Array.isArray(ho.items) ? ho.items.map(i => String(i?.baseId || '').toUpperCase()).filter(Boolean) : [])
  };
  if (S.layersEl) fillLayers();
  schedule();
}

export const scoopAvail = () => !!S?.scoop?.sites?.length;
export const hospAvail = () => !!S?.hosp?.codes?.size;
export const hospCodes = () => S?.hosp?.codes || new Set();

/** One sign: a disc, full or hollow, ringed with the paper to read over the lines of the map (also the legend's, layers.js). */
export function scoopSign(ctx, x, y, hollow, paper) {
  ctx.beginPath();
  ctx.arc(x, y, 5, 0, Math.PI * 2);
  ctx.lineWidth = 4;
  ctx.strokeStyle = paper;
  ctx.stroke();
  ctx.fillStyle = hollow ? paper : TINT;
  ctx.fill();
  ctx.lineWidth = 2;
  ctx.strokeStyle = TINT;
  ctx.stroke();
}

/** Draws the sites in view from the « pelican » threshold (the same public), their names from « pelicanNames ». */
export function drawScoop(ctx, toC, W, H, zoomOn) {
  const hits = [];
  if (!zoomOn('pelican')) return hits;
  const names = zoomOn('pelicanNames'),
    paper = S.theme?.bg || '#fff';
  ctx.save();
  for (const s of S.scoop?.sites || []) {
    const q = toC(+s.lat, +s.lon);
    if (!(q.x > -10 && q.y > -10 && q.x < W + 10 && q.y < H + 10)) continue;
    scoopSign(ctx, q.x, q.y, s.toTest === true, paper);
    if (names) MapsRender.kit.halo(ctx, s.name, q.x + 9, q.y, 11, TINT);
    hits.push({
      x: q.x,
      y: q.y,
      s
    });
  }
  ctx.restore();
  return hits;
}

/** The sites under (x, y), nearest first: 22 px under a finger (a 44 px target), 12 px under the mouse. */
function scoopAt(x, y) {
  const r = window.matchMedia?.('(pointer: coarse)').matches ? 22 : 12;
  return (S.scoopHits || []).map(h => ({
    ...h,
    d: Math.hypot(h.x - x, h.y - y)
  })).filter(h => h.d <= r).sort((a, b) => a.d - b.d);
}

/** A site touched: its card — the name, the zone and the department, « à tester » when the order says so; three sites at most, « + n » beyond;
 *  then, once, the sentence of Données. True when a card is shown. */
export function scoopTap(x, y) {
  const list = scoopAt(x, y);
  if (!list.length) return false;
  hideTips();
  const card = document.createElement('div'),
    line = (text, cls) => {
      const d = document.createElement('div');
      if (cls) d.className = cls;
      d.textContent = text;
      return d;
    };
  for (const h of list.slice(0, CARD_MAX)) {
    const head = document.createElement('div'),
      b = document.createElement('b');
    b.textContent = h.s.name;
    head.append(b);
    card.append(head);
    const sub = [h.s.zone, h.s.deptName || h.s.dept, h.s.toTest === true ? tt(TX.scoopTest) : ''].filter(Boolean).join(' · ');
    if (sub) card.append(line(sub));
  }
  if (list.length > CARD_MAX) card.append(line(tt(TX.atcMore, {
    n: list.length - CARD_MAX
  })));
  card.append(line(tt(TX.scoopRemind), 'f-muted'));
  card.dataset.scoop = '';
  showTip(S.cardEl, S.box, list[0].x, list[0].y, card);
  return true;
}

/** The families of the group, in its order, and how each knows its data is on the workstation. */
const FIRE = Object.freeze({
  scoop: scoopAvail,
  hosp: hospAvail,
  pelican: pelAvail
});
/** The signs under a box: [key of the word, what the sample paints]. */
const LG = {
  scoop: [
    ['scoopLg', 'full'],
    ['scoopLgTest', 'hollow']
  ],
  hosp: [
    ['hospLg', 'heli']
  ]
};

export function fireHtml(ctx) {
  const absent = ctx.t(TX.flCauseShort.absent),
    none = `${absent.charAt(0).toUpperCase()}${absent.slice(1)} · <a href="${DATA_HOME}">${esc(ctx.t(TX.flDataWhere))}</a>`;
  return `<div class="mp-layer-fire" role="group" aria-labelledby="mp-lf-title"><span id="mp-lf-title" class="mp-lm-title">${esc(ctx.t(TX.fireGroup))}</span>
${Object.keys(FIRE).map(k => `<div class="mp-lf" data-lf="${k}"><label><input type="checkbox" data-layer="${k}"> ${esc(ctx.t(TX.layerNames[k]))}</label>\
<small class="f-muted mp-lf-none" data-lf-none hidden>${none}</small>${LG[k] ? `<ul class="mp-lf-lg" data-lf-lg>${LG[k].map(([w, s]) =>
    `<li><canvas data-sign="${s}" aria-hidden="true"></canvas><span>${esc(ctx.t(TX[w]))}</span></li>`).join('')}</ul>` : ''}</div>`).join('')}</div>`;
}

/** The sample of a sign, painted by the Map's own painters on its themed context (the sign seen on the Map). */
function paintSign(cv, kind) {
  const w = 28,
    h = 16,
    dpr = window.devicePixelRatio || 1;
  cv.width = w * dpr;
  cv.height = h * dpr;
  cv.style.width = `${w}px`;
  cv.style.height = `${h}px`;
  const raw = cv.getContext('2d');
  raw.setTransform(dpr, 0, 0, dpr, 0, 0);
  const g = window.MapsRender?.themed && S.theme ? window.MapsRender.themed(raw, S.theme) : raw;
  if (kind === 'heli') window.SiaAero?.drawAerodrome?.(g, {
    type: 'HP',
    public: true,
    bearing: 45
  }, {
    x: w / 2,
    y: h / 2
  }, 5, 0);
  else scoopSign(g, w / 2, h / 2, kind === 'hollow', S.theme?.bg || '#fff');
}

export function fireFill() {
  const el = S.layersEl?.querySelector('.mp-layer-fire');
  if (!el) return;
  for (const [k, avail] of Object.entries(FIRE)) {
    const row = el.querySelector(`[data-lf="${k}"]`),
      on = !!avail(),
      box = row?.querySelector('input'),
      say = row?.querySelector('[data-lf-none]'),
      lg = row?.querySelector('[data-lf-lg]');
    if (!row) continue;
    if (box && box.disabled === on) box.disabled = !on;
    if (box && !on && box.checked) box.checked = false; // no data: the box is off, whatever was chosen (the choice is kept)
    if (say && say.hidden !== on) say.hidden = on;
    if (lg && lg.hidden === on) lg.hidden = !on;
  }
  const key = `${S.theme?.dark ? 1 : 0}|${window.devicePixelRatio || 1}`;
  if (el.dataset.key === key || !window.SiaAero?.drawAerodrome) return;
  el.dataset.key = key;
  for (const cv of el.querySelectorAll('canvas[data-sign]')) paintSign(cv, cv.dataset.sign);
}
