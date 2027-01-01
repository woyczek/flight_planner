// V3 maps — SOG-1029, the route being typed in Fuel, written on the Map beside (the user, 1 Jan 2027: « c'était sur la carte en sidecar.
// avec le vrai fond, sans bouger le zoom (l'utilisateur gère lui même) »). Fuel sends, while its route field has the cursor, the window event
// « route-draft » (modules/fuel/routecomplete.js; INTEGRATION.md): the route as typed, the lines of its open list, the one reached with the
// arrows, the ray of a radial. The Map draws it over its layers, in the style of its route, and NEVER frames nor zooms for it; a line
// outside the view is not shown (the list says its bearing and distance). Detail null: nothing. Nothing is read, asked or written here.
// Interface:
//   draftOf(detail) -> null | { route: [{ lat, lon, id }], cands: [{ lat, lon, label, hi }], from: point | null, ray: [a, b] | null,
//     airway: [[a, b]] }   from: the point the list starts from (the last one typed before the cursor)
//     the event's detail, bounded and checked (an event is an input like any other: a bad entry is left, never repaired)
//   drawDraft(ctx, toC, draft, theme, W, H, named) -> the number of lines of the list drawn (the view W × H, in the canvas's pixels;
//     named: the identifiers the Map already writes, those of the flight, not written twice); meanwhile the flight's route is faded by
//     DRAFT_FADE, without TOC nor TOD (draw.js, the ergonomist)
//   DRAFT_FADE: the part by which the flight's route fades while a route is typed

export const DRAFT_FADE = .65;
const MAX_ROUTE = 200,
  MAX_CANDS = 12,
  MAX_SEGS = 400;
const num = (v, lo, hi) => typeof v === 'number' && Number.isFinite(v) && v >= lo && v <= hi;
const at = p => p && num(p.lat, -90, 90) && num(p.lon, -180, 180) ? {
  lat: p.lat,
  lon: p.lon
} : null;
const word = v => typeof v === 'string' ? v.replace(/[\u0000-\u001f<>]/g, ' ').trim().slice(0, 40) : '';

/** The detail of « route-draft », bounded (see the header). */
export function draftOf(d) {
  if (!d || typeof d !== 'object') return null;
  const route = (Array.isArray(d.route) ? d.route.slice(0, MAX_ROUTE) : []).map(p => at(p) && {
      ...at(p),
      id: word(p.id)
    }).filter(Boolean),
    cands = (Array.isArray(d.cands) ? d.cands.slice(0, MAX_CANDS) : []).map(p => at(p) && {
      ...at(p),
      label: word(p.label),
      hi: p.hi === true
    }).filter(Boolean),
    from = at(d.from),
    ray = Array.isArray(d.ray) && d.ray.length === 2 && at(d.ray[0]) && at(d.ray[1]) ? [at(d.ray[0]), at(d.ray[1])] : null,
    airway = (Array.isArray(d.airway) ? d.airway.slice(0, MAX_SEGS) : []).filter(s => Array.isArray(s) && s.length === 2 && at(s[0]) && at(
      s[1])).map(s => [at(s[0]), at(s[1])]);
  return route.length || cands.length || ray || airway.length ? {
    route,
    cands,
    from,
    ray,
    airway
  } : null;
}

/** The draft drawn over the Map's layers (see the header): the airway of the list pale and wide, the route as typed in the style of the
 *  route (render_route.js drawRoute: a leg not yet read as an airway is a direct, dashed), its points named unless the flight names them
 *  already; the ray of a radial, thin and dashed; the lines of the list as dots with their names (one that would cover another is left
 *  out), the one reached with the arrows ringed and named first, a thin line to it from the point the list starts from. */
export function drawDraft(ctx, toC, d, theme, W, H, named = new Set()) {
  if (!d) return 0;
  const MR = window.MapsRender,
    pal = MR.palette(!!theme?.dark),
    ref = d.route[0]?.lon ?? d.cands[0]?.lon ?? 0,
    q = p => toC(p.lat, MR.nearLon(p.lon, ref)),
    inView = c => c && c.x >= 0 && c.y >= 0 && c.x <= W && c.y <= H,
    seg = (a, b) => {
      const s = q(a),
        e = q(b);
      ctx.beginPath();
      ctx.moveTo(s.x, s.y);
      ctx.lineTo(e.x, e.y);
      ctx.stroke();
    },
    taken = [], // the boxes of the names written: a name that would cover another is left out (the list names it)
    name = (c, text, bold, color) => {
      const size = bold ? 13 : 11;
      ctx.font = `700 ${size}px Arial,sans-serif`;
      const box = [c.x + 6, c.y - 8 - size, c.x + 10 + ctx.measureText(text).width, c.y - 6];
      if (taken.some(b => box[0] < b[2] && b[0] < box[2] && box[1] < b[3] && b[1] < box[3])) return;
      taken.push(box);
      MR.kit.halo(ctx, text, c.x + 8, c.y - 8, size, color, 'left');
    };
  ctx.save();
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  if (d.airway.length) {
    ctx.strokeStyle = theme.accent;
    ctx.globalAlpha = .3;
    ctx.lineWidth = 8;
    for (const [a, b] of d.airway) seg(a, b);
    ctx.globalAlpha = 1;
  }
  if (d.route.length >= 2) MR.parts.route.drawRoute(ctx, d.route, toC, 1, [], {}, {
    pal,
    theme
  });
  for (const p of d.route) {
    const c = q(p);
    if (!inView(c)) continue;
    ctx.fillStyle = theme.bg;
    ctx.strokeStyle = pal.route;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(c.x, c.y, 4, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    if (p.id && !named.has(p.id.toUpperCase())) name(c, p.id, false, pal.route);
  }
  if (d.ray) {
    ctx.strokeStyle = theme.fg;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([3, 4]);
    seg(d.ray[0], d.ray[1]);
    ctx.setLineDash([]);
  }
  const hi = d.cands.find(c => c.hi);
  if (hi && d.from && inView(q(hi))) {
    ctx.strokeStyle = theme.accent;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([2, 4]);
    seg(d.from, hi);
    ctx.setLineDash([]);
  }
  if (hi && inView(q(hi))) name(q(hi), hi.label, true, theme.accent); // the line reached first: its name is never the one left out
  let n = 0;
  for (const p of d.cands) {
    const c = q(p);
    if (!inView(c)) continue; // out of the view: not shown, the Map does not move for it
    n++;
    ctx.fillStyle = theme.accent;
    ctx.beginPath();
    ctx.arc(c.x, c.y, p.hi ? 5 : 3.5, 0, Math.PI * 2);
    ctx.fill();
    if (p.hi) {
      ctx.strokeStyle = theme.accent;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.arc(c.x, c.y, 10, 0, Math.PI * 2);
      ctx.stroke();
    }
    if (!p.hi && p.label) name(c, p.label, false, theme.fg);
  }
  ctx.restore();
  return n;
}
