// Prototype (route helper): the small map beside the editor. A local SVG drawing, no background map, no network.
// API: drawMap(svg, scene) with scene = {
//   dots: [place]                             places around, unlabelled, each one tappable; with nothing else, they are framed
//   view: { z, dx, dy, fit }                  the zoom and the shift the pilot gave the frame; fit: what is framed, kept once
//                                             he has zoomed or moved
//   route: [{ lat, lon, id, label, kind: 'ad'|'point'|'radial', rule: 'VFR'|'IFR'|null }]   rule: of the leg that ARRIVES there
//   airway: [[a, b]]                          the airway highlighted in the list
//   cands: [{ lat, lon, label, i, hi }]       the places of the list; i: the row a tap takes
//   from: { lat, lon } | null, ray: [a, b] | null }
// -> [{ x, y, place }]: where each drawn place stands, in the pixels of the map (to name it and take it)

const NS = 'http://www.w3.org/2000/svg';

export function drawMap(svg, scene) {
  const W = Math.max(200, svg.clientWidth || 360),
    H = Math.max(150, svg.clientHeight || 240),
    drawn = [...scene.route, ...scene.cands, ...(scene.ray || []), ...(scene.from ? [scene.from] : [])],
    {
      z,
      dx,
      dy
    } = scene.view,
    // nothing written yet: the aerodromes around, to take the departure from
    fit = (z !== 1 || dx || dy) && scene.view.fit || (drawn.length ? drawn : scene.dots),
    close = fit.length === 1 ? 1.5 : .14, // a lone place is shown with its surroundings
    spots = [];
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.textContent = '';
  const add = (tag, at, text) => {
    const el = document.createElementNS(NS, tag);
    for (const k in at) el.setAttribute(k, at[k]);
    if (text !== undefined) el.textContent = text;
    svg.appendChild(el);
    return el;
  };
  if (!fit.length) {
    add('text', {
      x: W / 2,
      y: H / 2,
      class: 'm-empty',
      'text-anchor': 'middle'
    }, 'La route se dessine ici.');
    return spots;
  }
  scene.view.fit = fit;
  // frame the route and the candidates; never closer than about 8 NM
  const lats = fit.map(p => p.lat),
    lons = fit.map(p => p.lon),
    mid = (Math.min(...lats) + Math.max(...lats)) / 2,
    k = Math.cos(mid * Math.PI / 180),
    cx = (Math.min(...lons) + Math.max(...lons)) / 2 * k,
    pad = 26,
    scale = Math.min((W - 2 * pad - 30) / Math.max(close * k, (Math.max(...lons) - Math.min(...lons)) * k),
      (H - 2 * pad) / Math.max(close, Math.max(...lats) - Math.min(...lats))),
    X = p => W / 2 - 15 + (p.lon * k - cx) * scale * z + dx,
    Y = p => H / 2 - (p.lat - mid) * scale * z + dy,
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
    label = (p, text, cls, force) => {
      const w = text.length * 6.6 + 4,
        x = X(p) + 7 + w > W ? X(p) - 7 - w : X(p) + 7,
        y = Y(p) - 4,
        box = [x, y - 11, x + w, y + 2];
      if (!force && boxes.some(b => box[0] < b[2] && b[0] < box[2] && box[1] < b[3] && b[1] < box[3])) return;
      boxes.push(box);
      add('text', {
        x,
        y,
        class: cls
      }, text);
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
  for (const p of scene.route) label(p, p.label || p.id, 'm-label m-label-route', p.kind === 'ad' || p.named);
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
