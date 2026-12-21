// V3 data — les tracés sur la planche : la façade de Maintenance › Cartes devant le peintre commun de Features
// (modules/maps/lib/trace_paint.js). Rien n'est dessiné ici : sans peintre, aucun tracé n'est montré et l'écran le dit.
// Tracés trouvés par le lecteur, non relus (toute VAC ou VACH) : ctx.aerodb.chartTraces(sha256, page), en points de page, pour suivre un recalage à la main ;
// tracés relus : ctx.aerodb.vacTraces(icao), en longitude et latitude.

const RAD = Math.PI / 180,
  R = 6378137;
let painter = null,
  swatch = null, // traceSwatch du peintre commun : la pastille de légende d'un style
  vertex = null; // vertexStyle du peintre commun : la teinte, l'anneau et le rayon d'un sommet

/** Le style du peintre de chaque calque : un NOM de ses TRACE_LOOKS, jamais une couleur d'ici. `traces` : les tracés relus ; `unreviewed` : ceux que le lecteur a trouvés, À JUGER ;
 *  `good` : ceux-là jugés bons (le trait des relus : le même trait de confiance) ; `wrong` : jugés faux (le rouge, avec son motif). */
export const LOOK = {
  traces: 'check',
  unreviewed: 'candidate',
  good: 'check',
  wrong: 'wrong'
};

/** Le rouge du cadre d'une planche dont le CALAGE est jugé faux : le rouge d'erreur du design (--sog-err, jour : la planche reste un papier clair), le même que le trait des tracés faux. */
export const FRAME_INK = '#b3261e';

/** Le cadre d'une planche au calage faux : le contour des quatre coins (`pts`, en px, dans l'ordre du pourtour), en tirets rouges cernés du fond — jamais la couleur seule. `small` : le même cadre, plus fin, pour la pastille de la légende. */
export function paintFrame(ctx, pts, {
  bg = '#ffffff',
  small = false
} = {}) {
  if (!ctx || !Array.isArray(pts) || pts.length < 3 || !pts.every(p => Number.isFinite(p?.x) && Number.isFinite(p?.y))) return false;
  ctx.save();
  ctx.lineJoin = 'round';
  [
    [bg, small ? 3.6 : 7, []],
    [FRAME_INK, small ? 1.8 : 3.5, small ? [5, 3] : [12, 7]]
  ].forEach(([ink, w, dash]) => {
    ctx.strokeStyle = ink;
    ctx.lineWidth = w;
    ctx.setLineDash(dash);
    ctx.beginPath();
    pts.forEach((p, i) => i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y));
    ctx.closePath();
    ctx.stroke();
  });
  ctx.restore();
  return true;
}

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
    const m = await import(new URL('../maps/lib/trace_paint.js?v=0', import.meta.url).href);
    swatch = m.traceSwatch;
    vertex = m.vertexStyle;
    usePainter(m.paint);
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

/** Un candidat (points de page, sans flèche) devenu un tracé à peindre, au calage donné. */
export function fromPage(t, geo, aircraft) {
  return {
    id: t.id,
    aircraft,
    kind: t.kind,
    label: null,
    segments: (t.segments || []).map(s => s.filter(isPoint).map(geo)).filter(s => s.length > 1),
    arrows: []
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

/** Les tracés d'une carte : { note, reviewed, read, candidates, reader, answer }. `read` : la base a répondu pour les tracés relus de cette carte (une VAC sans
 *  tracé se dit « aucun ») ; `note` : la phrase quand ils ne sont pas lus ('noPainter' | 'unread' | ''). `reader` : la réponse sur les tracés trouvés par le
 *  lecteur ('ok' | 'none' | 'not-computed' | 'busy' | 'lost' : pas reçus ; '' quand rien n'est demandé) ; `answer` : la réponse du lanceur, quand la base la garde. */
export async function readTraces(A, card) {
  const ask = fn => Promise.resolve().then(fn).catch(() => null),
    out = {
      note: '',
      reviewed: [],
      read: false,
      candidates: [],
      reader: ''
    };
  // seule une carte à vue (VAC, VACH) porte des tracés dessinés ; sans peintre, rien n'est demandé
  // les tracés lus sont ceux de la page (de la carte), jamais ceux du plan du terrain
  if (card.kind !== 'VAC' && card.kind !== 'VACH' || card.drawing === 'plan') return out;
  const reviews = typeof A?.vacTraces === 'function',
    reads = typeof A?.chartTraces === 'function';
  if (!reviews && !reads) return out;
  if (!await ensureTracePainter()) {
    out.note = 'noPainter';
    return out;
  }
  const [r, found] = await Promise.all([reviews ? ask(() => A.vacTraces(card.icao)) : null,
    reads ? ask(() => A.chartTraces(card.sha256, card.page)) : null
  ]);
  if (reviews) {
    // « stale » : les tracés relus sont d'une autre édition de la carte, il n'y en a aucun pour celle-ci
    if (['ok', 'none', 'stale'].includes(r?.state)) out.read = true;
    else {
      // pas reçus : occupé (la page redemande) ou non ; la réponse du lanceur, quand la base la garde, donne la cause au cadre
      out.lost = r?.state === 'busy' ? 'busy' : 'lost';
      out.reviewAnswer = r?.answer;
    }
    if (r?.state === 'ok') out.reviewed = r.traces.filter(t => t.chart === card.kind && (t.page === null || t.page === card.page)).map(
      fromReviewed);
  }
  if (reads) {
    out.reader = ['ok', 'none', 'not-computed', 'busy'].includes(found?.state) ? found.state : 'lost';
    out.answer = found?.answer;
    if (found?.state === 'ok') out.candidates = (found.traces || []).filter(t => t?.state === 'unreviewed');
    if (out.reader === 'ok' && !out.candidates.length) out.reader = 'none';
  }
  return out;
}

/** Peindre les tracés lus, les candidats suivant le calage `georef` ; plusieurs candidats portent leur numéro. */
export function paintTraces(ctx, toC, data, georef, aircraft, theme) {
  if (!painter || !data) return;
  for (const t of data.reviewed) painter(ctx, toC, t, {
    state: 'reviewed',
    look: LOOK.traces,
    theme
  });
  // l'état se pose sur ce qui est jugé (SOG-0960) : à juger = le trait neutre, jugés bons = le trait de confiance des relus, jugés faux = le rouge et son motif
  const geo = pageToGeo(georef),
    look = lookOfJudged(data.judged);
  for (const t of data.candidates) painter(ctx, toC, fromPage(t, geo, aircraft), {
    state: data.judged === 'good' ? 'reviewed' : 'unreviewed',
    look,
    theme
  });
}

/** Le style des tracés trouvés selon le verdict de la page ('good' | 'bad' | rien). */
export const lookOfJudged = judged => judged === 'good' ? LOOK.good : judged === 'bad' ? LOOK.wrong : LOOK.unreviewed;

/** Le style des sommets posés à la main, ceux du calque relu : { ink, ring, r } du peintre, ou null tant qu'il n'est pas là. */
export const vertexLook = () => vertex ? vertex(LOOK.traces, {
  theme: {
    bg: '#ffffff',
    dark: false
  }
}) : null;

/** Peindre les pastilles de légende des calques de tracés (`canvas[data-swatch]`) : le MOTIF du trait, par le peintre commun lui-même. */
export function paintSwatches(root) {
  const dpr = window.devicePixelRatio || 1,
    w = 28,
    h = 12;
  for (const cv of root.querySelectorAll('canvas[data-swatch]')) {
    cv.width = w * dpr;
    cv.height = h * dpr;
    const ctx = cv.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    // la pastille du cadre rouge d'un calage jugé faux : le cadre lui-même, en petit (il ne vient pas du peintre des tracés)
    if (cv.dataset.swatch === 'frame') paintFrame(ctx, [{
      x: 2,
      y: 2
    }, {
      x: w - 2,
      y: 2
    }, {
      x: w - 2,
      y: h - 2
    }, {
      x: 2,
      y: h - 2
    }], {
      bg: '#ffffff',
      small: true
    });
    else if (swatch) swatch(ctx, 0, 0, w, h, cv.dataset.swatch, {
      state: cv.dataset.swatch === LOOK.traces ? 'reviewed' : 'unreviewed'
    });
  }
}
