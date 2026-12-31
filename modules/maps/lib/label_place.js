// Where the label of a circuit sits on its own track: the sign astride the track (turned along it), the text beside, sliding along the visible part (circuits.js askTraceLabels).
import {
  LABEL_FONT
} from './trace_paint.js';

/** Geometry of the labels with a sign: the margin around the sign in its box, the gap before the text (labelAstride, paintSigned). */
export const SIGN_PAD = 3,
  SIGN_GAP = 4;
export const segsOf = (toC, tr) => (tr.segments || []).flatMap(sg => {
    const q = (Array.isArray(sg) ? sg : []).map(p => toC(p.lat, p.lon)).filter(p => p && Number.isFinite(p.x) && Number.isFinite(p.y));
    return q.slice(1).map((b, i) => ({
      a: q[i],
      b
    }));
  }),
  ringsOf = (toC, tr) => (tr.segments || []).map(sg => (Array.isArray(sg) ? sg : []).map(p => toC(p.lat, p.lon))).filter(q => q.length >
    3 && q.every(p => p && Number
      .isFinite(p.x)) && Math.hypot(q[0].x - q[q.length - 1].x, q[0].y - q[q.length - 1].y) < 1);
/** Does the segment s touch the rectangle b (the parametric clip of Liang and Barsky)? */
export function segHitsBox(s, b) {
  let t0 = 0,
    t1 = 1;
  const dx = s.b.x - s.a.x,
    dy = s.b.y - s.a.y;
  for (const [p, q] of [
      [-dx, s.a.x - b.x0],
      [dx, b.x1 - s.a.x],
      [-dy, s.a.y - b.y0],
      [dy, b.y1 - s.a.y]
    ]) {
    if (p === 0) {
      if (q < 0) return false;
    } else {
      const r = q / p;
      if (p < 0) t0 = Math.max(t0, r);
      else t1 = Math.min(t1, r);
      if (t0 > t1) return false;
    }
  }
  return true;
}
const inRing = (ring, x, y) => {
  let on = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++)
    if ((ring[i].y > y) !== (ring[j].y > y) && x < (ring[j].x - ring[i].x) * (y - ring[i].y) / (ring[j].y - ring[i].y) + ring[i].x) on = !
      on;
  return on;
};

/** THE one rule of the labels of the circuits (the ergonomist, 23 Dec 2026): the label is ANCHORED ON ITS OWN TRACK, astride a point of the track. With a sign, it is the SIGN
 *  whose centre sits on the track and the text follows on one side (the sign alone says the type: the distance from its centre to its own track is nil); without one
 *  (« départ », « arrivée »), the box itself is astride. What is tried, in this order, the pass keeping the first place that is free and on the screen (the kit drops the
 *  places off the screen: a label SLIDES along the VISIBLE part of its track): 1. the places labelPlaces prefers, moved onto the track; 2. then along the longest branches, from
 *  the middle outwards; the text on the right of the sign, then on the left; 3. no place for the whole: the SIGN ALONE on the track, without the text, the same places;
 *  4. nothing — never an altitude detached from its track. The places that cover a stroke of another track, or fall inside the closed outline of another, come after all the free
 *  ones. Each place says `bare` (the sign alone) and `left` (the text on the left). `others`: the other tracks of the aerodrome, { segs, rings } in px. */
const SLIDE = [.5, .25, .75, .1, .9, 0, 1],
  SLIDE_SEGS = 16;

/** Which way a track is travelled, for the sign to point its nose that way (the user, 23 Dec 2026: « le symbole tourne, pour indiquer le sens du tdp… l'avant, vers l'avant »): +1 when the
 *  points of its segments are in the order of the travel — a circuit whose hand the reader gave (arrows 'end': handOrder put its points in the sense of the hand) —, -1 when they are
 *  in the reverse, 0 when the sense is not known: the sign then stays upright, it never lies. An OPEN track of a departure goes from the aerodrome (nose to its far end), an open track
 *  of an arrival to it (nose to the aerodrome) — only when one end is at least TWICE nearer to the reference point of the aerodrome `ad` (px) than the other. */
const SENSE_RATIO = 2,
  // a DEPARTURE leaves the aerodrome by definition: its far end is read at 1.5:1 (the ergonomist, 31 Dec 2026, a departure of the dense bench at 1.97:1 had no head)
  DEPART_RATIO = 1.5;
export {
  DEPART_RATIO
};

/** Which end of an open track is the far one from the aerodrome `ad` (points { x, y } of one plane): 1 the last point `b`, -1 the first point `a`, 0 when not known —
 *  a closed or degenerate track, or neither end at least SENSE_RATIO times nearer than the other. */
export function farEnd(a, b, ad, ratio = SENSE_RATIO) {
  const da = Math.hypot(a.x - ad.x, a.y - ad.y),
    db = Math.hypot(b.x - ad.x, b.y - ad.y);
  if (Math.hypot(a.x - b.x, a.y - b.y) < 1 || Math.max(da, db) < ratio * Math.min(da, db)) return 0;
  return da < db ? 1 : -1;
}

/** The sense of each sub-path of a track read on the ARROWS the chart prints (the reader's `arrows: [{ lat, lon, az }]`, LFRN, the ergonomist, 31 Dec 2026): an arrow
 *  lying on a segment (ARROW_ON px) and along it (|cos| ≥ ARROW_COS) votes +1 when it points in the order of the points, -1 against; a sub-path takes the sense of its
 *  votes when they all agree, 0 otherwise or without a vote — the sign then stays upright, it never lies. `own`: the segments { a, b, k } (k: the sub-path). */
const ARROW_ON = 8,
  ARROW_COS = .7;

export function arrowSenses(own, tr, toC) {
  const votes = new Map();
  for (const a of Array.isArray(tr.arrows) ? tr.arrows.slice(0, 64) : []) {
    const p = toC(a.lat, a.lon),
      r = a.az * Math.PI / 180,
      // the same direction as the painter gives the head (trace_paint.js)
      k = toC(a.lat + .0005 * Math.cos(r), a.lon + .0005 * Math.sin(r) / Math.max(.2, Math.cos(a.lat * Math.PI / 180))),
      L = Math.hypot(k.x - p.x, k.y - p.y);
    if (!(L > 0) || !Number.isFinite(p.x) || !Number.isFinite(p.y)) continue;
    const ax = (k.x - p.x) / L,
      ay = (k.y - p.y) / L;
    let best = null;
    for (const s of own) {
      const vx = s.b.x - s.a.x,
        vy = s.b.y - s.a.y,
        l2 = vx * vx + vy * vy;
      if (!l2) continue;
      const t = Math.max(0, Math.min(1, ((p.x - s.a.x) * vx + (p.y - s.a.y) * vy) / l2)),
        d = Math.hypot(s.a.x + vx * t - p.x, s.a.y + vy * t - p.y);
      if (d <= ARROW_ON && (!best || d < best.d)) best = {
        d,
        s,
        cos: (ax * vx + ay * vy) / Math.sqrt(l2)
      };
    }
    if (!best || Math.abs(best.cos) < ARROW_COS) continue;
    const v = votes.get(best.s.k) || new Set();
    v.add(Math.sign(best.cos));
    votes.set(best.s.k, v);
  }
  return k => {
    const v = votes.get(k);
    return v && v.size === 1 ? [...v][0] : 0;
  };
}

function senseOf(own, tr, ad) {
  if (tr.arrows === 'end') return 1;
  if (!ad || !own.length || !['departure', 'arrival'].includes(tr.phase)) return 0;
  const far = farEnd(own[0].a, own[own.length - 1].b, ad, tr.phase === 'departure' ? DEPART_RATIO : SENSE_RATIO);
  return tr.phase === 'departure' ? far : -far || 0;
}

export function labelAstride(ctx, toC, tr, at, sg, others, ad = null) {
  // the segments with their sub-path (k), for the sense read on the chart's arrows
  const own = (tr.segments || []).flatMap((seg, k) => segsOf(toC, {
      segments: [seg]
    }).map(s => ({
      ...s,
      k
    }))),
    sense = sg ? senseOf(own, tr, ad) : 0,
    byArrow = sg && !sense ? arrowSenses(own, tr, toC) : () => 0;
  ctx.save();
  ctx.font = LABEL_FONT;
  const tw = tr.label ? Math.ceil(ctx.measureText(tr.label).width) : 0;
  ctx.restore();
  const
    // the nearest point of the track to a point
    snap = (x, y) => {
      let best = null;
      for (const s of own) {
        const vx = s.b.x - s.a.x,
          vy = s.b.y - s.a.y,
          l2 = vx * vx + vy * vy,
          t = l2 ? Math.max(0, Math.min(1, ((x - s.a.x) * vx + (y - s.a.y) * vy) / l2)) : 0,
          p = {
            x: s.a.x + vx * t,
            y: s.a.y + vy * t
          },
          d = Math.hypot(p.x - x, p.y - y);
        if (!best || d < best.d) best = {
          ...p,
          d,
          k: s.k,
          ux: vx / (Math.sqrt(l2) || 1),
          uy: vy / (Math.sqrt(l2) || 1)
        };
      }
      return best;
    },
    // the place of a point of the track: the sign centred on it, the text on the right or on the left
    place = (p, bare, left) => {
      // the sign turned along its track (nose to the sense of the travel): the box holds the turned sign; the text stays horizontal
      const sn = sense || byArrow(p.k),
        rot = sg && sn && p.ux !== undefined ? Math.atan2(sn * p.uy, sn * p.ux) + Math.PI / 2 : 0,
        sgw = sg ? Math.abs(sg.w * Math.cos(rot)) + Math.abs(sg.h * Math.sin(rot)) : 0,
        sgh = sg ? Math.abs(sg.w * Math.sin(rot)) + Math.abs(sg.h * Math.cos(rot)) : 0,
        h = sg ? Math.max(15, sgh + 2 * SIGN_PAD) : 15,
        w = bare ? 2 * SIGN_PAD + sgw : sg ? 2 * SIGN_PAD + sgw + (tw ? SIGN_GAP + tw : 0) : tw + 6;
      let x0 = p.x - w / 2;
      if (sg) x0 = left ? p.x + sgw / 2 + SIGN_PAD - w : p.x - sgw / 2 - SIGN_PAD;
      return {
        rot,
        sgw,
        x0,
        x1: x0 + w,
        y0: p.y - h / 2,
        y1: p.y + h / 2,
        cx: (2 * x0 + w) / 2,
        cy: p.y,
        px: p.x,
        py: p.y,
        bare,
        left
      };
    },
    pts = [];
  for (const b of at.boxes) {
    const q = snap(b.cx, b.cy);
    if (q) pts.push(q);
  }
  // the VISIBLE part of each branch (clipped to the screen less a margin), the longest first: the label slides along it
  const cw = ctx.canvas?.clientWidth || 0,
    ch = ctx.canvas?.clientHeight || 0,
    M = 16,
    vis = own.map(s => {
      if (!cw || !ch) return s;
      const dx = s.b.x - s.a.x,
        dy = s.b.y - s.a.y;
      let t0 = 0,
        t1 = 1;
      for (const [pp, q] of [
          [-dx, s.a.x - M],
          [dx, cw - M - s.a.x],
          [-dy, s.a.y - M],
          [dy, ch - M - s.a.y]
        ]) {
        if (pp === 0) {
          if (q < 0) return null;
        } else {
          const r = q / pp;
          if (pp < 0) t0 = Math.max(t0, r);
          else t1 = Math.min(t1, r);
        }
      }
      return t0 > t1 ? null : {
        k: s.k,
        a: {
          x: s.a.x + dx * t0,
          y: s.a.y + dy * t0
        },
        b: {
          x: s.a.x + dx * t1,
          y: s.a.y + dy * t1
        }
      };
    }).filter(Boolean);
  for (const s of vis.sort((u, v) => Math.hypot(v.b.x - v.a.x, v.b.y - v.a.y) - Math.hypot(u.b.x - u.a.x, u.b.y - u.a.y)).slice(0,
      SLIDE_SEGS))
    for (const t of SLIDE) pts.push({
      x: s.a.x + (s.b.x - s.a.x) * t,
      y: s.a.y + (s.b.y - s.a.y) * t,
      k: s.k,
      ux: (s.b.x - s.a.x) / (Math.hypot(s.b.x - s.a.x, s.b.y - s.a.y) || 1),
      uy: (s.b.y - s.a.y) / (Math.hypot(s.b.x - s.a.x, s.b.y - s.a.y) || 1)
    });
  const free = b => !others.some(o => o.segs.some(s => segHitsBox(s, b)) || o.rings.some(r => inRing(r, b.px, b.py))),
    lefts = sg && tw ? [false, true] : [false],
    // wholly on the screen: the visible part of the track only (the pass lets a place that touches the view through: a text cut at the edge)
    shown = b => !cw || !ch || b.x0 >= 2 && b.x1 <= cw - 2 && b.y0 >= 2 && b.y1 <= ch - 2,
    wholes = pts.flatMap(p => lefts.map(l => place(p, false, l))).filter(shown),
    bares = sg && tw ? pts.map(p => place(p, true, false)).filter(shown) : [],
    // the free places first, whole then sign alone; the pass keeps the first it accepts, so a place that covers another track comes only when no free one is accepted
    fine = wholes.filter(free).concat(bares.filter(free)),
    rest = wholes.filter(b => !free(b)).concat(bares.filter(b => !free(b)));
  at.boxes = fine.concat(rest);
}
