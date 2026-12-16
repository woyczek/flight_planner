// V3 data — les tracés sur la planche : la façade de Maintenance › Cartes devant le peintre commun de Features
// (modules/maps/lib/trace_paint.js). Rien n'est dessiné ici : sans peintre, aucun tracé n'est montré et l'écran le dit.
// Candidats du lecteur (non relus) : ctx.aerodb.chartTraces(sha256, page), en points de page, pour suivre un recalage à la main ;
// tracés relus : ctx.aerodb.vacTraces(icao), en longitude et latitude.

const RAD = Math.PI / 180,
  R = 6378137,
  ARROW_PT = 10; // le pas, en points de page, qui donne le cap d'une flèche une fois la page posée
let painter = null;

/** Brancher le peintre : paint(ctx, toC, tracé, { state: 'reviewed' | 'unreviewed' | 'schema', theme: { bg, dark } }), où
 *  toC(lat, lon) rend { x, y } et tracé est { aircraft, kind, segments: [[{ lat, lon }]], arrows: [{ lat, lon, az }], label }. */
export const usePainter = fn => {
  painter = typeof fn === 'function' ? fn : null;
};
export const canPaint = () => !!painter;

/** Brancher le peintre commun des tracés la première fois qu'il sert ; vrai quand il est là. Un échec se retente à la carte suivante. */
export async function ensureTracePainter() {
  if (painter) return true;
  try {
    usePainter((await import(new URL('../maps/lib/trace_paint.js?v=0', import.meta.url).href)).paint);
  } catch {
    painter = null;
  }
  return !!painter;
}

const merc = ([lon, lat]) => [R * lon * RAD, R * Math.log(Math.tan(Math.PI / 4 + lat * RAD / 2))],
  unmerc = ([x, y]) => [x / R / RAD, (2 * Math.atan(Math.exp(y / R)) - Math.PI / 2) / RAD],
  isPoint = p => Array.isArray(p) && p.length === 2 && p.every(Number.isFinite);

/** Un point de page ([x, y], points du PDF, origine en bas à gauche) posé par le calage : affine dans le cadre, en Mercator. */
export function pageToGeo({
  box,
  corners
}) {
  const [x0, y0, x1, y1] = box,
  [a, b, , d] = corners.map(merc); // les coins (x0, y0), (x1, y0) et (x0, y1)
  return ([x, y]) => {
    const u = (x - x0) / (x1 - x0),
      v = (y - y0) / (y1 - y0),
      [lon, lat] = unmerc([0, 1].map(i => a[i] + u * (b[i] - a[i]) + v * (d[i] - a[i])));
    return {
      lat,
      lon
    };
  };
}

/** Un candidat (points de page) devenu un tracé à peindre, au calage donné. L'angle d'une flèche est lu dans le sens horaire depuis le
 *  haut de la page (à confirmer avec AeroDB). */
export function fromPage(t, geo, aircraft, label = null) {
  return {
    id: t.id,
    aircraft,
    kind: t.kind,
    label,
    segments: (t.segments || []).map(s => s.filter(isPoint).map(geo)).filter(s => s.length > 1),
    arrows: (t.arrows || []).filter(a => isPoint(a?.at) && Number.isFinite(a.azimuth)).map(a => {
      const from = geo(a.at),
        to = geo([a.at[0] + ARROW_PT * Math.sin(a.azimuth * RAD), a.at[1] + ARROW_PT * Math.cos(a.azimuth * RAD)]),
        [dx, dy] = merc([to.lon, to.lat]).map((v, i) => v - merc([from.lon, from.lat])[i]);
      return {
        ...from,
        az: (Math.atan2(dx, dy) / RAD + 360) % 360
      };
    })
  };
}

/** Un tracé relu (longitude, latitude) sous la forme que le peintre prend. */
export function fromReviewed(t) {
  const geo = ([lon, lat]) => ({
    lat,
    lon
  });
  return {
    id: t.id,
    aircraft: t.aircraft,
    kind: t.kind,
    label: null,
    segments: t.segments.map(s => s.map(geo)),
    arrows: (t.arrows || []).map(a => ({
      ...geo(a.at),
      az: a.azimuth
    }))
  };
}

/** Les tracés d'une carte : { note, candidates, reviewed, read }. `read` : la base a répondu pour cette carte (une VAC sans tracé se dit « aucun »). `note` : la
 *  phrase à dire quand il n'y a rien à montrer ('notComputed' | 'none' | 'noPainter' | 'unread' | ''). */
export async function readTraces(A, card) {
  const ask = fn => Promise.resolve().then(fn).catch(() => null),
    out = {
      note: '',
      candidates: [],
      reviewed: [],
      read: false
    };
  if ((card.kind === 'VAC' || card.kind === 'VACH') && typeof A?.vacTraces === 'function') {
    if (!await ensureTracePainter()) out.note = 'noPainter';
    else {
      const r = await ask(() => A.vacTraces(card.icao));
      // « stale » : les tracés relus sont d'une autre édition de la carte, il n'y en a aucun pour celle-ci
      if (['ok', 'none', 'stale'].includes(r?.state)) out.read = true;
      else out.note = 'unread';
      if (r?.state === 'ok') out.reviewed = r.traces.filter(t => t.chart === card.kind && (t.page === null || t.page === card.page)).map(
        fromReviewed);
    }
  }
  if (card.traces === 'not-computed') out.note = 'notComputed';
  else if (card.traces === 'none') out.note = 'none';
  else if (card.traces === 'ok') {
    if (!await ensureTracePainter()) out.note = 'noPainter'; // on ne refuse pas un tracé qu'on ne voit pas
    else {
      const r = typeof A?.chartTraces === 'function' ? await ask(() => A.chartTraces(card.sha256, card.page)) : null;
      if (r?.state === 'ok' && Array.isArray(r.traces)) out.candidates = r.traces.filter(t => t?.state === 'unreviewed');
      else out.note = r?.state === 'none' ? 'none' : r?.state === 'not-computed' ? 'notComputed' : 'unread';
      if (r?.state === 'ok' && !out.candidates.length) out.note = 'none';
    }
  }
  return out;
}

/** Peindre les tracés lus, les candidats suivant le calage `georef` ; plusieurs candidats portent leur numéro. */
export function paintTraces(ctx, toC, data, georef, aircraft, theme) {
  if (!painter || !data) return;
  for (const t of data.reviewed) painter(ctx, toC, t, {
    state: 'reviewed',
    theme
  });
  const geo = pageToGeo(georef),
    many = data.candidates.length > 1;
  data.candidates.forEach((t, i) => painter(ctx, toC, fromPage(t, geo, aircraft, many ? String(i + 1) : null), {
    state: 'unreviewed',
    theme
  }));
}
