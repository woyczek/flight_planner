// V3 maps — the chart laid on the Map between the data of the base and those of the pilot (the user, through the relay, 21 Dec 2026: « La transparence des
// cartes posées actuellement les rend illisibles … La carte est plus importante que les données topographiques et cartographiques d'aerodb, mais moins que
// les données du pilote »). The ergonomist's rule (21 Dec 2026): UNDER the chart what a chart draws itself or replaces (the fixed data of the base); OVER it
// what a chart cannot say (the flight, the mission, the weather, who controls now). Outside the frame of the chart nothing changes, the order included.
//
// The mechanism, only while a chart is laid (without one: the one canvas of the Map, as before): the canvas of the base (S.under) under the canvas of the
// chart (S.chartCv, its opacity a CSS style: the slider repaints nothing) under the canvas of the Map (S.canvas, the pilot's). ONE context paints them all
// (`switcher`): the layers of the base on the first, those of the pilot on the last, and the signs and texts of the base that the order paints after the route
// on both at once (`tee`), clipped one to the inside of the chart, the other to its outside — so that outside the frame they stay over the route as before,
// and inside it they go under the chart. One pass of collision, one painting: nothing is drawn twice by the code of the layers.

import {
  S,
  layHooks
} from './state.js';

/** The canvas element of the class `cls`, made once next to the Map's canvas (just under it, in the order of the page). */
function own(key, cls) {
  let c = S[key];
  if (!c || !c.isConnected) {
    c = S[key] = document.createElement('canvas');
    c.className = `mp-over ${cls}`;
    c.setAttribute('aria-hidden', 'true');
    S.canvas.before(c);
  }
  return c;
}

/** The two canvases of the split sized and placed as the Map's canvas (its size, its overflow), shown; their contexts cleared. */
function sized(cv) {
  for (const c of [S.under, S.chartCv]) {
    if (c.width !== cv.width || c.height !== cv.height) {
      c.width = cv.width;
      c.height = cv.height;
    }
    for (const k of ['width', 'height', 'left', 'top'])
      if (c.style[k] !== cv.style[k]) c.style[k] = cv.style[k];
    c.hidden = false;
  }
}

/** The split ends (the chart removed): its canvases emptied and hidden, their memory given back at once (chart_overlay.js calls it as layHooks.off). */
export function splitOff() {
  for (const c of [S?.under, S?.chartCv])
    if (c) {
      c.width = c.height = 0;
      c.hidden = true;
    }
  if (S?.frame) S.frame.bmpU = null;
}
layHooks.off = splitOff;

/** Is a chart laid and drawn (its picture read and placed)? Then the Map paints in two canvases. */
export const laidOn = () => !!(S?.laid?.pic?.canvas && S.map);

/** One context over the canvas of the base (`base`) and that of the pilot (`over`): every call and every property goes to the canvas of the mode — 'base',
 *  'over', or both ('tee': the two clipped one to the inside of the chart, the other to its outside; 'all': both, unclipped, for the veil of the choice). A
 *  method is one function per name (the themed context binds it once, render.js themed): it reads the mode at each call. `canvas` is a stable stand-in whose
 *  getContext gives this context back, so that the painters that take the raw context of their canvas (ground, runway numbers) follow the mode too. */
export function switcher(base, over) {
  let mode = 'over';
  const fns = new Map(),
    cur = () => mode === 'base' ? base : over,
    two = () => mode === 'tee' || mode === 'all',
    canvas = {
      get width() {
        return over.canvas.width;
      },
      get height() {
        return over.canvas.height;
      },
      getContext: () => sw
    },
    // the transform follows the context from one canvas to the other: a layer painted inside screen() (translated) keeps its frame across a switch
    to = m => {
      if (m === mode) return;
      const t = cur().getTransform();
      mode = m;
      for (const c of [base, over]) c.setTransform(t);
    };
  const sw = new Proxy(over, {
    get(o, p) {
      if (p === 'canvas') return canvas;
      const v = cur()[p];
      if (typeof v !== 'function') return v;
      let f = fns.get(p);
      if (!f) fns.set(p, f = (...a) => {
        if (two()) base[p](...a);
        return cur()[p](...a);
      });
      return f;
    },
    set(o, p, v) {
      if (two()) base[p] = v;
      cur()[p] = v;
      return true;
    }
  });
  return {
    sw,
    to,
    /** fn() painted on both canvases, the base's clipped to the inside of the chart (`quad`, px of the canvas), the pilot's to its outside. */
    tee(fn, quad) {
      const was = mode;
      to('over');
      clip(base, quad, true);
      clip(over, quad, false);
      mode = 'tee';
      try {
        fn();
      } finally {
        mode = 'over';
        base.restore();
        over.restore();
        to(was);
      }
    },
    /** fn() painted on both canvases, unclipped (the veil of « Choisir sur la carte » dims the base as the pilot's layers). */
    all(fn) {
      const was = mode;
      to('over');
      mode = 'all';
      try {
        fn();
      } finally {
        mode = 'over';
        to(was);
      }
    }
  };
}

/** Clip a canvas (its transform kept) to the inside of the quad (device px), or to its outside: the whole canvas but the quad, even-odd. */
function clip(c, quad, inside) {
  const t = c.getTransform();
  c.save();
  c.setTransform(1, 0, 0, 1, 0, 0);
  c.beginPath();
  if (!inside) c.rect(0, 0, c.canvas.width, c.canvas.height);
  quad.forEach((p, i) => i ? c.lineTo(p.x, p.y) : c.moveTo(p.x, p.y));
  c.closePath();
  c.clip(inside ? 'nonzero' : 'evenodd');
  c.setTransform(t);
}

/** The four corners of the chart (top left, top right, bottom right, bottom left: the order of its picture) in device px of the canvas, at the view of now. */
const cornersOf = (pic, mx, my, dpr) => pic.coordinates.map(([lon, lat]) => {
  const q = S.map.project([lon, lat]);
  return {
    x: (q.x + mx) * dpr,
    y: (q.y + my) * dpr
  };
});

/** The split of this drawing, or null without a chart laid (the Map as before, its canvas hidden): the base's canvas shown and cleared, the context that
 *  switches between both, the chart's frame in px of the canvas (the clips of tee). */
export function splitFor(mx, my, dpr) {
  if (!laidOn()) {
    if (S?.under?.width) splitOff();
    return null;
  }
  own('under', 'mp-under');
  own('chartCv', 'mp-chart'); // made in this order, each just before the Map's canvas: base, chart, pilot
  sized(S.canvas);
  const base = S.under.getContext('2d'),
    raw = S.canvas.getContext('2d');
  base.setTransform(1, 0, 0, 1, 0, 0);
  base.clearRect(0, 0, S.under.width, S.under.height);
  return {
    ...switcher(base, raw),
    base,
    quad: cornersOf(S.laid.pic, mx, my, dpr)
  };
}

/** The affine map that sends the three points s of the picture to the three points d of the canvas: [a, b, c, d, e, f] of setTransform. */
function affine(s, d) {
  const [p0, p1, p2] = s, [q0, q1, q2] = d,
  det = (p1.x - p0.x) * (p2.y - p0.y) - (p2.x - p0.x) * (p1.y - p0.y),
    a = ((q1.x - q0.x) * (p2.y - p0.y) - (q2.x - q0.x) * (p1.y - p0.y)) / det,
    c = ((q2.x - q0.x) * (p1.x - p0.x) - (q1.x - q0.x) * (p2.x - p0.x)) / det,
    b = ((q1.y - q0.y) * (p2.y - p0.y) - (q2.y - q0.y) * (p1.y - p0.y)) / det,
    dd = ((q2.y - q0.y) * (p1.x - p0.x) - (q1.y - q0.y) * (p2.x - p0.x)) / det;
  return [a, b, c, dd, q0.x - a * p0.x - c * p0.y, q0.y - b * p0.x - dd * p0.y];
}

/** The chart painted on its canvas at the view of now, as MapLibre drew it before: its picture in two triangles (top left, top right, bottom left; top right,
 *  bottom right, bottom left), each its own affine map, the cut between them widened by half a pixel (no hairline of the base through a chart at 100 %). The
 *  opacity is the canvas's style (layOpacity, the slider). Called by the full drawing and by each image of a gesture (draw.js follow). */
export function paintChart(mx, my, dpr, opacity) {
  const cv = S?.chartCv,
    pic = S?.laid?.pic;
  if (!cv || !pic?.canvas || !S.map || !cv.width) return;
  const g = cv.getContext('2d'),
    w = pic.canvas.width,
    h = pic.canvas.height,
    [tl, tr, br, bl] = cornersOf(pic, mx, my, dpr),
    src = [{
      x: 0,
      y: 0
    }, {
      x: w,
      y: 0
    }, {
      x: w,
      y: h
    }, {
      x: 0,
      y: h
    }];
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.clearRect(0, 0, cv.width, cv.height);
  g.imageSmoothingQuality = 'high';
  for (const [i, j, k] of [
      [0, 1, 3],
      [1, 2, 3]
    ]) {
    const d = [tl, tr, br, bl],
      mid = {
        x: (d[i].x + d[j].x + d[k].x) / 3,
        y: (d[i].y + d[j].y + d[k].y) / 3
      },
      out = p => {
        const l = Math.hypot(p.x - mid.x, p.y - mid.y) || 1;
        return {
          x: p.x + (p.x - mid.x) / l * .5,
          y: p.y + (p.y - mid.y) / l * .5
        };
      };
    g.save();
    g.beginPath();
    [d[i], d[j], d[k]].map(out).forEach((p, n) => n ? g.lineTo(p.x, p.y) : g.moveTo(p.x, p.y));
    g.closePath();
    g.clip();
    g.setTransform(...affine([src[i], src[j], src[k]], [d[i], d[j], d[k]]));
    g.drawImage(pic.canvas, 0, 0);
    g.restore();
  }
  const o = String(opacity);
  if (cv.style.opacity !== o) cv.style.opacity = o;
}
