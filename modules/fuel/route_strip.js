// V3 fuel — SOG-1005, the band above the route field: the small local drawing of the route (no background map, no network), the
// two skeletons of a Y or Z flight, and the button that folds it. The completion does not depend on it.
// Interface:
//   createRouteStrip(element, host) -> { draw(scene, o), templates(on), fit(field, list), release(), destroy() }
//     host = { t, toggle (the fold button, on the line of the block's title), folded() -> bool, setFolded(bool), bare() -> bool, reveal(), onPick(place), onTemplate('Y' | 'Z'), moved() }
//       folded: the pilot's choice, kept; bare: nothing to draw, folded without being kept, until reveal() (the pilot asks)
//     fit(measure): measure() -> { edge, field, third } | null, the rectangles of the frame's header, of the route field and of the
//       third line of its list, taken by the page; -> true when the band folded or the page scrolled (the list is then placed again)
//     scene = { dots: [place], route: [{ lat, lon, id, label, kind: 'ad'|'point'|'radial', rule: 'VFR'|'IFR'|null, named }],
//               cands: [{ lat, lon, label, hi }], airway: [[a, b]], from: point | null, ray: [a, b] | null }
//     o.still: the frame stays where it is (while the pilot types); o.reset: a new route, the frame starts afresh
import '../../frame/lib/esc.js';
import {
  TEXTS as TX
} from './route_help_texts.js';

const NS = 'http://www.w3.org/2000/svg';
const esc = globalThis.FrameEsc;
/** Places drawn as dots, at most. */
const MAX_DOTS = 700;

const STYLE = `[data-rstrip] .fu-rsbar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:6px}
[data-rstrip] .fu-rsbar button{min-height:var(--sog-touch,44px)}
[data-rstrip] [data-tpl][data-off]{visibility:hidden}
[data-block="route"] .fu-rstitle{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:-6px 0 6px}
[data-block="route"] .fu-rstitle h2{margin:0}
[data-block="route"] .fu-rstitle button{min-height:var(--sog-touch,44px)}
[data-rstrip] .fu-rsbody{border:1px solid var(--sog-border);border-radius:var(--sog-radius);background:var(--sog-surface);margin-bottom:8px;overflow:hidden}
[data-rstrip] .fu-rsbody[hidden]{display:none}
[data-rstrip] .fu-rschart{position:relative}
[data-rstrip] svg{display:block;width:100%;height:180px;touch-action:none;cursor:crosshair;user-select:none}
[data-rstrip] .fu-rszoom{position:absolute;top:6px;right:6px;display:flex;flex-direction:column;gap:6px}
[data-rstrip] .fu-rszoom button{width:var(--sog-touch,44px);height:var(--sog-touch,44px)}
[data-rstrip] .fu-rstip{position:absolute;pointer-events:none;background:var(--sog-surface);border:1px solid var(--sog-border);border-radius:var(--sog-radius);padding:2px 8px;font-size:var(--sog-size-xs);white-space:nowrap}
[data-rstrip] .fu-rstip[hidden]{display:none}
[data-rstrip] .fu-rskey{display:flex;gap:12px;flex-wrap:wrap;padding:4px 8px;font-size:var(--sog-size-xs);color:var(--sog-muted)}
[data-rstrip] .fu-rskey i{display:inline-block;width:16px;margin-right:4px;vertical-align:middle;border-top:3px solid var(--sog-accent)}
[data-rstrip] .fu-rskey i.v{border-top:3px dashed var(--sog-warn)}
[data-rstrip] .fu-rskey i.r{width:9px;height:9px;border:2px dashed var(--sog-fg);border-radius:50%}
[data-rstrip] .dot{fill:var(--sog-muted);opacity:.45}
[data-rstrip] .leg{stroke:var(--sog-muted);stroke-width:3;fill:none}
[data-rstrip] .leg.ifr{stroke:var(--sog-accent)}
[data-rstrip] .leg.vfr{stroke:var(--sog-warn);stroke-dasharray:7 5}
[data-rstrip] .awy{stroke:var(--sog-accent);stroke-width:7;opacity:.25}
[data-rstrip] .ray{stroke:var(--sog-fg);stroke-width:1.5;stroke-dasharray:3 4}
[data-rstrip] .next{stroke:var(--sog-accent);stroke-width:1.5;stroke-dasharray:2 4}
[data-rstrip] .ad{fill:var(--sog-fg)}
[data-rstrip] .pt{fill:var(--sog-surface);stroke:var(--sog-fg);stroke-width:2}
[data-rstrip] .radial{fill:var(--sog-surface);stroke:var(--sog-fg);stroke-width:2;stroke-dasharray:3 2}
[data-rstrip] .cand{fill:var(--sog-accent)}
[data-rstrip] .hi{fill:none;stroke:var(--sog-accent);stroke-width:3}
[data-rstrip] text{font:11px var(--sog-font,system-ui,sans-serif);fill:var(--sog-muted);paint-order:stroke;stroke:var(--sog-surface);stroke-width:3px}
[data-rstrip] text.on{fill:var(--sog-fg);font-weight:600}
[data-rstrip] text.hil{fill:var(--sog-accent);font-weight:700;font-size:13px}`;

/** The frame of a set of points in a drawing of W by H: never closer than about 8 NM, a lone place with its surroundings. */
function frameOf(points, W, H) {
  if (!points.length) return null;
  const lats = points.map(p => p.lat),
    lons = points.map(p => p.lon),
    mid = (Math.min(...lats) + Math.max(...lats)) / 2,
    k = Math.cos(mid * Math.PI / 180),
    // places within a few miles of one another (a local flight) are one place
    lone = Math.max(...lats) - Math.min(...lats) < .05 && Math.max(...lons) - Math.min(...lons) < .05,
    close = lone ? 1.5 : .14,
    pad = 26;
  return {
    W,
    H,
    mid,
    k,
    cx: (Math.min(...lons) + Math.max(...lons)) / 2 * k,
    scale: Math.min((W - 2 * pad - 30) / Math.max(close * k, (Math.max(...lons) - Math.min(...lons)) * k),
      (H - 2 * pad) / Math.max(close, Math.max(...lats) - Math.min(...lats)))
  };
}

const xy = (box, view, p) => [box.W / 2 - 15 + (p.lon * box.k - box.cx) * box.scale * view.z + view.dx,
  box.H / 2 - (p.lat - box.mid) * box.scale * view.z + view.dy
];

/** The frame to draw in: the one that stands, unless a point to show has just come to be out of it. */
function frameFor(scene, view, W, H, still) {
  const written = scene.route.length > 0,
    must = [...scene.route, ...scene.cands.filter(c => c.hi), ...(scene.ray ? [scene.ray[1]] : [])],
    all = [...scene.route, ...scene.cands, ...(scene.ray || [])],
    key = p => `${p.lat.toFixed(4)},${p.lon.toFixed(4)}`,
    afresh = (points, holds) => {
      Object.assign(view, {
        z: 1,
        dx: 0,
        dy: 0
      });
      const box = frameOf(points, W, H);
      return box && {
        ...box,
        written: holds
      };
    };
  let box = view.box;
  if (still && box && box.W === W && box.H === H) return box;
  // nothing written: the places around; the first point written: the frame goes to it
  if (!box || box.W !== W || box.H !== H || box.written !== written)
    box = written ? afresh(all, true) : afresh(scene.dots.length ? scene.dots : all, false);
  const out = p => {
    const [x, y] = xy(box, view, p);
    return x < 8 || x > W - 8 || y < 8 || y > H - 8;
  };
  // only a point newly to be shown moves the drawing: what the pilot has pushed out of view himself stays out
  if (box && must.some(p => !view.seen.has(key(p)) && out(p))) box = afresh(all.length ? all : must, written);
  view.seen = new Set(must.map(key));
  view.box = box;
  return box;
}

/** Draws the scene; -> [{ x, y, place }]: where each tappable place stands, in the pixels of the drawing. */
function paint(svg, scene, view, still) {
  const W = Math.max(200, svg.clientWidth || 360),
    H = Math.max(120, svg.clientHeight || 180),
    spots = [],
    box = frameFor(scene, view, W, H, still);
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.textContent = '';
  const add = (tag, at, text) => {
    const el = document.createElementNS(NS, tag);
    for (const k in at) el.setAttribute(k, at[k]);
    if (text !== undefined) el.textContent = text;
    svg.appendChild(el);
    return el;
  };
  if (!box) return spots; // nothing to show: the frame alone
  const X = p => xy(box, view, p)[0],
    Y = p => xy(box, view, p)[1],
    inside = p => X(p) > 0 && X(p) < W && Y(p) > 0 && Y(p) < H,
    line = (a, b, cls) => add('line', {
      x1: X(a),
      y1: Y(a),
      x2: X(b),
      y2: Y(b),
      class: cls
    });
  let n = 0;
  for (const p of scene.dots) {
    if (n >= MAX_DOTS || !inside(p)) continue;
    add(p.kind === 'ad' ? 'rect' : 'circle', {
      ...(p.kind === 'ad' ? {
        x: X(p) - 2,
        y: Y(p) - 2,
        width: 4,
        height: 4
      } : {
        cx: X(p),
        cy: Y(p),
        r: 2
      }),
      class: 'dot',
      'data-pt': p.id
    });
    spots.push({
      x: X(p),
      y: Y(p),
      place: p
    });
    n++;
  }
  for (const [a, b] of scene.airway) line(a, b, 'awy');
  for (let i = 1; i < scene.route.length; i++) {
    const p = scene.route[i];
    line(scene.route[i - 1], p, `leg ${p.rule === 'VFR' ? 'vfr' : p.rule === 'IFR' ? 'ifr' : ''}`);
  }
  if (scene.ray) line(scene.ray[0], scene.ray[1], 'ray');
  const hi = scene.cands.find(c => c.hi);
  if (hi && scene.from) line(scene.from, hi, 'next');
  const boxes = [
      [W - 56, 0, W, 104] // under the zoom buttons: no name there
    ],
    // beside the point, on whichever side is free; a name that would cover another everywhere is not written
    label = (p, text, cls, force) => {
      const el = add('text', {
          class: cls
        }, text),
        w = (el.getComputedTextLength?.() || text.length * 6.6) + 2,
        x = X(p),
        y = Y(p),
        sides = [
          [x + 7, y - 4],
          [x - 7 - w, y - 4],
          [x + 7, y + 14],
          [x - 7 - w, y + 14]
        ].filter(([a]) => a >= 0 && a + w <= W),
        free = sides.find(([a, b]) => !boxes.some(o => a < o[2] && o[0] < a + w && b - 11 < o[3] && o[1] < b + 2)),
        at = free || (force ? sides[0] || [x + 7, y - 4] : null);
      if (!at) return el.remove();
      el.setAttribute('x', at[0]);
      el.setAttribute('y', at[1]);
      boxes.push([at[0], at[1] - 11, at[0] + w, at[1] + 2]);
    };
  for (const p of scene.route) {
    add(p.kind === 'ad' ? 'rect' : 'circle', p.kind === 'ad' ? {
      x: X(p) - 5,
      y: Y(p) - 5,
      width: 10,
      height: 10,
      class: 'ad'
    } : {
      cx: X(p),
      cy: Y(p),
      r: 4,
      class: p.kind === 'radial' ? 'radial' : 'pt'
    });
  }
  if (hi) {
    add('circle', {
      cx: X(hi),
      cy: Y(hi),
      r: 9,
      class: 'hi'
    });
    label(hi, hi.label, 'hil', true);
  }
  // the route before the candidates; among its points, the named ones then the aerodromes
  const first = p => p.named ? 0 : p.kind === 'ad' ? 1 : 2;
  for (const p of [...scene.route].sort((a, b) => first(a) - first(b))) label(p, p.label || p.id, 'on');
  for (const c of scene.cands) {
    if (c.hi) continue;
    add('circle', {
      cx: X(c),
      cy: Y(c),
      r: 3.5,
      class: 'cand'
    });
    label(c, c.label, '');
    spots.push({
      x: X(c),
      y: Y(c),
      place: c
    });
  }
  return spots;
}

export function createRouteStrip(element, host) {
  const say = key => host.t(TX[key]);
  const EMPTY = {
    dots: [],
    route: [],
    cands: [],
    airway: [],
    from: null,
    ray: null
  };
  let scene = EMPTY,
    spots = [],
    press = null, // { id, x, y, dx, dy, moved }
    autoFolded = false, // folded by itself while typing: never kept
    calm = false, // drawn while the pilot types: the frame stays
    measure = null; // of the last fit
  const view = {
    z: 1,
    dx: 0,
    dy: 0,
    box: null,
    seen: new Set()
  };

  element.innerHTML = `<style>${STYLE}</style>
<div class="fu-rsbar"><button type="button" data-do="rtpl" data-tpl="Y">${esc(say('tplY'))}</button><button type="button" data-do="rtpl" data-tpl="Z">${esc(say('tplZ'))}</button></div>
<div class="fu-rsbody"><div class="fu-rschart"><svg role="img" aria-label="${esc(say('mLabel'))}"></svg><div class="fu-rstip" hidden></div><div class="fu-rszoom"><button type="button" data-zoom="in" aria-label="${esc(say('mIn'))}">+</button><button type="button" data-zoom="out" aria-label="${esc(say('mOut'))}">−</button></div></div>
<div class="fu-rskey"><span><i></i>${esc(say('mIfr'))}</span><span><i class="v"></i>${esc(say('mVfr'))}</span><span><i class="r"></i>${esc(say('mRadial'))}</span></div></div>`;
  const body = element.querySelector('.fu-rsbody'),
    svg = element.querySelector('svg'),
    tip = element.querySelector('.fu-rstip'),
    toggle = host.toggle;

  const shown = () => !host.folded() && !autoFolded && !host.bare();

  function redraw() {
    if (!body.hidden && svg.clientWidth) spots = paint(svg, scene, view, calm);
  }

  function apply() {
    body.hidden = !shown();
    toggle.setAttribute('aria-expanded', String(shown()));
    toggle.textContent = say(shown() ? 'mFold' : 'mUnfold');
    redraw();
  }

  function zoom(factor, x, y) {
    calm = false;
    const z = Math.min(40, Math.max(.3, view.z * factor)),
      k = z / view.z,
      W = view.box?.W || svg.clientWidth,
      H = view.box?.H || svg.clientHeight,
      ox = (x ?? W / 2) - (W / 2 - 15),
      oy = (y ?? H / 2) - H / 2;
    view.dx = ox - (ox - view.dx) * k;
    view.dy = oy - (oy - view.dy) * k;
    view.z = z;
    redraw();
  }

  const at = e => {
    const r = svg.getBoundingClientRect();
    return [e.clientX - r.left, e.clientY - r.top];
  };
  /** The place under the pointer: a finger is wider than a mouse. */
  const spotAt = e => {
    const [x, y] = at(e),
      reach = e.pointerType === 'mouse' ? 10 : 18;
    let best = null,
      d = reach;
    for (const s of spots) {
      const far = Math.hypot(s.x - x, s.y - y);
      if (far <= d) {
        best = s;
        d = far;
      }
    }
    return best;
  };

  svg.addEventListener('pointerdown', e => {
    const [x, y] = at(e);
    press = {
      id: e.pointerId,
      x,
      y,
      dx: view.dx,
      dy: view.dy,
      moved: false
    };
    svg.setPointerCapture?.(e.pointerId);
  });
  svg.addEventListener('pointermove', e => {
    const [x, y] = at(e);
    if (press && e.pointerId === press.id) {
      if (!press.moved && Math.hypot(x - press.x, y - press.y) < 6) return;
      press.moved = true;
      view.dx = press.dx + x - press.x;
      view.dy = press.dy + y - press.y;
      tip.hidden = true;
      redraw();
      return;
    }
    const s = e.pointerType === 'mouse' ? spotAt(e) : null;
    tip.hidden = !s;
    if (!s) return;
    tip.textContent = [s.place.id, s.place.name].filter((v, i, a) => v && a.indexOf(v) === i).join(' · ');
    tip.style.left = `${Math.min(s.x + 10, svg.clientWidth - tip.offsetWidth - 2)}px`;
    tip.style.top = `${Math.max(0, s.y - 24)}px`;
  });
  svg.addEventListener('pointerup', e => {
    const tapped = press && e.pointerId === press.id && !press.moved;
    press = null;
    const s = tapped && spotAt(e);
    if (s) host.onPick(s.place);
  });
  svg.addEventListener('pointercancel', () => press = null);
  svg.addEventListener('pointerleave', () => tip.hidden = true);
  // the route field keeps the cursor and its list while the band is used
  element.addEventListener('mousedown', e => e.preventDefault());
  toggle.addEventListener('mousedown', e => e.preventDefault());
  element.addEventListener('click', e => {
    const z = e.target.closest?.('[data-zoom]'),
      tpl = e.target.closest?.('[data-tpl]');
    if (z) zoom(z.dataset.zoom === 'in' ? 1.5 : 1 / 1.5);
    else if (tpl) host.onTemplate(tpl.dataset.tpl);
  });
  toggle.addEventListener('click', () => {
    const fold = shown();
    autoFolded = false;
    if (!fold) host.reveal();
    host.setFolded(fold);
    apply();
  });

  /** On a phone, or with the keyboard up: the line typed and three lines of the list stay on screen; the band folds by itself
   *  when they would not (measured on what the screen shows, no timer), and the page is scrolled to the field if that is not enough. */
  function fit(take = measure) {
    measure = take;
    const vv = window.visualViewport,
      height = vv?.height || window.innerHeight;
    if (window.innerWidth > 700 && height > window.innerHeight * .75) return false;
    const out = () => {
      const m = measure?.();
      if (!m) return null;
      const top = Math.max(vv?.offsetTop || 0, m.edge),
        bottom = Math.min((vv?.offsetTop || 0) + height, m.floor ?? Infinity);
      return m.third.bottom > bottom + 1 || m.third.top < top - 1 || m.field.top < top - 1 ? {
        by: m.field.top - top - 4
      } : null;
    };
    let miss = out();
    if (!miss) return false;
    if (shown()) {
      autoFolded = true;
      apply();
      miss = out();
    }
    if (miss) window.scrollBy(0, miss.by);
    return true;
  }

  const onResize = () => {
    redraw();
    if (fit()) host.moved?.();
  };
  // the column widens or narrows without the window moving (the map pane beside, a step shown): the drawing follows its size
  const sized = window.ResizeObserver ? new ResizeObserver(() => {
    if (svg.clientWidth && svg.clientWidth !== view.box?.W) redraw();
  }) : null;
  sized?.observe(svg);
  window.addEventListener('resize', onResize);
  window.visualViewport?.addEventListener('resize', onResize);
  apply();

  return {
    draw(next, {
      still = false,
      reset = false
    } = {}) {
      calm = still;
      scene = {
        ...EMPTY,
        ...next
      };
      if (reset) view.box = null;
      tip.hidden = true;
      if (body.hidden === shown()) apply();
      else redraw();
    },
    /** The skeletons shown or not (the page says when no route is written); their row keeps its place: the field does not move. */
    templates(on) {
      for (const b of element.querySelectorAll('[data-tpl]')) b.toggleAttribute('data-off', !on);
    },
    fit,
    /** The field is left: a band folded by itself comes back. */
    release() {
      measure = null;
      if (!autoFolded) return;
      autoFolded = false;
      apply();
    },
    destroy() {
      sized?.disconnect();
      window.removeEventListener('resize', onResize);
      window.visualViewport?.removeEventListener('resize', onResize);
    }
  };
}
