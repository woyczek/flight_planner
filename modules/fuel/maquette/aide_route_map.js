// Prototype (route helper): the small map beside the editor. A local SVG drawing, no background map, no network.
// API: drawMap(svg, scene) with scene = {
//   dots: [place]                             places around, unlabelled, each one tappable; with nothing else, they are framed
//   view: { z, dx, dy, box, seen }            the frame as it stands (box) and the zoom and shift the pilot gave it; drawMap
//                                             keeps it: it frames again only when a point to show comes to stand out of view
//   route: [{ lat, lon, id, label, kind: 'ad'|'point'|'radial', rule: 'VFR'|'IFR'|null }]   rule: of the leg that ARRIVES there
//   airway: [[a, b]]                          the airway highlighted in the list
//   cands: [{ lat, lon, label, i, hi }]       the places of the list; i: the row a tap takes
//   from: { lat, lon } | null, ray: [a, b] | null }
// -> [{ x, y, place }]: where each drawn place stands, in the pixels of the map (to name it and take it)
// The points to show are those of the route, the line highlighted and the point of a radial.

const NS = 'http://www.w3.org/2000/svg';

/** The frame of a set of points in a map of W by H: never closer than about 8 NM, a lone place with its surroundings. */
function frameOf(points, W, H) {
  if (!points.length) return null;
  const lats = points.map(p => p.lat),
    lons = points.map(p => p.lon),
    mid = (Math.min(...lats) + Math.max(...lats)) / 2,
    k = Math.cos(mid * Math.PI / 180),
    close = points.length === 1 ? 1.5 : .14,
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
function frameFor(scene, W, H) {
  const {
    view
  } = scene,
  written = scene.route.length > 0,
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
  // nothing written: the aerodromes around, to take the departure from; the first point written: the frame goes to it
  if (!box || box.W !== W || box.H !== H || box.written !== written)
    box = written ? afresh(all, true) : afresh(scene.dots.length ? scene.dots : all, false);
  const out = p => {
    const [x, y] = xy(box, view, p);
    return x < 8 || x > W - 8 || y < 8 || y > H - 8;
  };
  // only a point newly to be shown moves the map: what the pilot has pushed out of view himself stays out
  if (box && must.some(p => !view.seen.has(key(p)) && out(p))) box = afresh(all.length ? all : must, written);
  view.seen = new Set(must.map(key));
  view.box = box;
  return box;
}

export function drawMap(svg, scene) {
  const W = Math.max(200, svg.clientWidth || 360),
    H = Math.max(150, svg.clientHeight || 240),
    spots = [],
    box = frameFor(scene, W, H),
    {
      view
    } = scene;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.textContent = '';
  const add = (tag, at, text) => {
    const el = document.createElementNS(NS, tag);
    for (const k in at) el.setAttribute(k, at[k]);
    if (text !== undefined) el.textContent = text;
    svg.appendChild(el);
    return el;
  };
  if (!box) {
    add('text', {
      x: W / 2,
      y: H / 2,
      class: 'm-empty',
      'text-anchor': 'middle'
    }, 'La route se dessine ici.');
    return spots;
  }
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
  for (const p of scene.dots)
    if (n < 700 && inside(p)) {
      add(p.kind === 'ad' ? 'rect' : 'circle', p.kind === 'ad' ? {
        x: X(p) - 2,
        y: Y(p) - 2,
        width: 4,
        height: 4,
        class: 'm-dot'
      } : {
        cx: X(p),
        cy: Y(p),
        r: 1.8,
        class: 'm-dot'
      });
      spots.push({
        x: X(p),
        y: Y(p),
        place: p
      });
      n++;
    }
  for (const [a, b] of scene.airway) line(a, b, 'm-awy');
  for (let i = 1; i < scene.route.length; i++) {
    const p = scene.route[i];
    line(scene.route[i - 1], p, `m-leg ${p.rule === 'VFR' ? 'm-vfr' : p.rule === 'IFR' ? 'm-ifr' : ''}`);
  }
  if (scene.ray) line(scene.ray[0], scene.ray[1], 'm-ray');
  const hi = scene.cands.find(c => c.hi);
  if (hi && scene.from) line(scene.from, hi, 'm-next');
  const boxes = [],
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
  for (const p of scene.route) add(p.kind === 'ad' ? 'rect' : 'circle', p.kind === 'ad' ? {
    x: X(p) - 5,
    y: Y(p) - 5,
    width: 10,
    height: 10,
    class: 'm-ad'
  } : {
    cx: X(p),
    cy: Y(p),
    r: 4,
    class: p.kind === 'radial' ? 'm-radial' : 'm-pt'
  });
  if (hi) {
    add('circle', {
      cx: X(hi),
      cy: Y(hi),
      r: 9,
      class: 'm-hi'
    });
    label(hi, hi.label, 'm-label m-label-hi', true);
  }
  // the route before the candidates; among its points, the named ones then the aerodromes
  const first = p => p.named ? 0 : p.kind === 'ad' ? 1 : 2;
  for (const p of [...scene.route].sort((a, b) => first(a) - first(b))) label(p, p.label || p.id, 'm-label m-label-route');
  for (const c of scene.cands) {
    if (!c.hi) {
      add('circle', {
        cx: X(c),
        cy: Y(c),
        r: 3.5,
        class: 'm-cand'
      });
      label(c, c.label, 'm-label');
    }
  }
  // a finger takes a candidate from the map too: a wide invisible target over each
  for (const c of scene.cands) add('circle', {
    cx: X(c),
    cy: Y(c),
    r: 18,
    class: 'm-hit',
    'data-i': c.i
  });
  return spots;
}
