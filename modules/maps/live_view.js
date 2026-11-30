// V3 maps — le repère et la trace des relevés du simulateur, entre deux écritures du vol (SOG-0753, voie B ; frame/INTEGRATION.md § live : ctx.live.watch, ctx.live.want).
// Le vol écrit ne change pas (10 s, 30 m, 50 ft : le cadre) ; la Carte, elle, s'abonne aux relevés eux-mêmes — ce que le cadre reçoit, sans passer par le document du vol —
// et DEMANDE la cadence rapide (2 s) tant qu'elle est montée : le cadre ne la donne qu'au sol, en mouvement, la page visible (frame/lib/live_cadence.js).
// Un relevé ne redessine que le REPÈRE et la TRACE (un petit SVG posé sur la carte) : jamais un dessin complet (draw.js), et rien du tout tant que l'appareil n'a ni avancé de
// 2 m ni tourné de 3° (live_move.js : l'arrêt ne redessine pas). Tant qu'un relevé vivant est montré, le repère écrit dans le vol (celui de drawProgress) s'efface pour ne pas
// doubler ; sans relevé depuis 20 s il revient.
//
// API : liveStart() → l'arrêt (abonnement, demande de cadence, minuterie, SVG) ; S.liveMove() redessine le SVG à la projection courante (appelé par draw.js à chaque mouvement de la
// carte). État : S.live = { on, last, pts, t }.

import {
  S
} from './state.js';
import {
  projNow,
  schedule
} from './draw.js';
import {
  isStarted
} from '../../frame/lib/current_flight.js';
import {
  isArrived,
  PLANE_R,
  planePts,
  planeInk
} from './flight_time.js';
import {
  moved,
  headingOf,
  TRAIL_MAX
} from './live_move.js';

const NS = 'http://www.w3.org/2000/svg',
  LOST_MS = 20000,
  /** L'avion du repère écrit (flight_time.js : même forme, même rayon PLANE_R, même liseré blanc de 6 px, même encre), pointé vers le nord (0°) à tourner de son cap : (0,0) est sa pointe, la position. */
  PLANE = planePts(PLANE_R).map(([x, y], i) => `${i ? 'L' : 'M'}${x},${y}`).join(' ') + ' Z';
const node = (tag, attrs) => {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v);
  return e;
};

export function liveStart() {
  const me = S,
    L = S?.ctx?.live;
  if (typeof L?.watch !== 'function' || !S.box) return () => {};
  const svg = node('svg', {
      class: 'mp-live',
      'aria-hidden': 'true'
    }),
    trail = node('polyline', {
      fill: 'none',
      'stroke-width': '2',
      'stroke-dasharray': '2 4',
      'stroke-linecap': 'round'
    }),
    // le repère écrit, à l'identique (drawPlane) : le liseré blanc de 6 px dessous, puis la forme, remplie, au trait de 2,5 px de l'encre
    halo = node('path', {
      d: PLANE,
      fill: 'none',
      stroke: '#ffffff',
      'stroke-width': '6',
      'stroke-linejoin': 'round'
    }),
    body = node('path', {
      d: PLANE,
      'stroke-width': '2.5',
      'stroke-linejoin': 'round'
    }),
    plane = node('g', {
      class: 'mp-live-plane'
    });
  plane.append(halo, body);
  // un <svg> n'a pas la propriété `hidden` (HTMLElement seulement) : `svg.hidden = …` posait un simple champ et le repère restait dessiné en (0,0), noir ; c'est l'ATTRIBUT que la feuille de style (svg.mp-live[hidden]) lit
  const show = on => {
    if (svg.hasAttribute('hidden') === on) svg.toggleAttribute('hidden', !on);
  };
  show(false);
  svg.append(trail, plane);
  S.box.append(svg);
  S.live = {
    on: false,
    last: null,
    pts: [],
    t: 0
  };
  const colour = () => window.MapsRender?.palette?.(!!S.theme?.dark)?.actual || S.theme?.accent || '#d33';
  /** Redessine le SVG à la projection courante (un déplacement de la carte, un relevé) : le repère et la trace, rien d'autre. */
  const paint = () => {
    if (S !== me || !S.live.on || !S.live.last) return;
    const toC = projNow(); // sans fond de carte (hors ligne), la projection du dernier dessin
    if (!toC) return;
    const ref = S.route?.points?.[0]?.lon ?? 0,
      near = lon => lon + 360 * Math.round((ref - lon) / 360),
      at = p => toC(p.lat, near(p.lon)),
      last = S.live.last,
      base = S.trail?.length ? [S.trail[S.trail.length - 1]] : [],
      pts = [...base, ...S.live.pts].map(at),
      q = at(last),
      col = colour();
    if (trail.getAttribute('points') !== pts.map(p => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ')) trail.setAttribute('points', pts.map(p => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' '));
    if (trail.getAttribute('stroke') !== col) {
      const ink = planeInk(col); // la même encre que le repère écrit : la couleur assombrie jusqu'au contraste avec le liseré blanc
      trail.setAttribute('stroke', col);
      body.setAttribute('fill', ink);
      body.setAttribute('stroke', ink);
    }
    const tf = `translate(${q.x.toFixed(1)} ${q.y.toFixed(1)}) rotate(${(last.hdg ?? 0).toFixed(0)})`;
    if (plane.getAttribute('transform') !== tf) plane.setAttribute('transform', tf);
    show(true);
    svg.dataset.at = `${q.x.toFixed(0)},${q.y.toFixed(0)}`;
  };
  const off = () => {
    if (!S.live.on) return;
    S.live.on = false;
    S.live.last = null;
    S.live.pts = [];
    show(false);
    schedule(); // le repère écrit dans le vol revient, une fois
  };
  const onFix = fix => {
    if (S !== me) return;
    const f = S.route?.flight;
    if (!f || !isStarted(f) || isArrived(f) || S.missionId) return off();
    if (!Number.isFinite(+fix?.lat) || !Number.isFinite(+fix?.lon)) return;
    S.live.t = Date.now();
    const p = {
      lat: +fix.lat,
      lon: +fix.lon,
      hdg: headingOf(fix)
    };
    if (S.live.on && !moved(S.live.last, p)) return; // à l'arrêt : rien ne se redessine
    S.live.last = p;
    S.live.pts.push({
      lat: p.lat,
      lon: p.lon,
      at: fix.at
    });
    if (S.live.pts.length > TRAIL_MAX) S.live.pts.splice(0, S.live.pts.length - TRAIL_MAX);
    const first = !S.live.on;
    S.live.on = true;
    if (first) schedule(); // le repère écrit dans le vol s'efface, une fois
    paint();
  };
  S.liveMove = paint;
  const offWatch = L.watch(onFix),
    offWant = typeof L.want === 'function' ? L.want({
      everyMs: 2000
    }) : () => {},
    timer = setInterval(() => {
      if (S === me && S.live.on && Date.now() - S.live.t > LOST_MS) off();
    }, 5000);
  return () => {
    clearInterval(timer);
    offWatch?.();
    offWant?.();
    svg.remove();
    if (S === me) {
      S.liveMove = null;
      S.live = null;
    }
  };
}
