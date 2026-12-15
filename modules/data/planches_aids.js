// V3 data — l'aide de calage de Maintenance › Cartes : sous la planche, en transparence, les points de la base utiles au genre de la carte
// (les aides radio et les points nommés de l'emprise, le tracé des procédures du terrain), pour que le pilote glisse la planche jusqu'à ce que
// ses points tombent sur ceux de la base. Aucun outil d'ancrage. Ce fichier lit la base (ctx.aerodb) et choisit ; le DESSIN est celui de la
// Carte (modules/maps/paint_aids.js, à Features : paintAids et procTraces), branché ici par usePainter — pas de copie. Sans lui, rien n'est
// dessiné et l'écran le dit.

let painter = null; // { paintAids(ctx, toC, opts) → { navs, points }, procTraces(rec, legs) → { parts } }

/** Brancher le peintre commun : { paintAids, procTraces } (modules/maps/paint_aids.js) ; autre chose le débranche. */
export const usePainter = p => {
  painter = p && typeof p.paintAids === 'function' && typeof p.procTraces === 'function' ? p : null;
};
export const canPaint = () => !!painter;

/** Le genre de procédure d'une carte, ou null quand la page garde ce qu'elle a (les VAC : la piste et les repères VFR). */
export const procKindOf = card => ({
  SID: 'SID',
  STAR: 'STAR',
  IAC: 'APP'
})[card.kind] ?? null;

/** L'emprise [ouest, sud, est, nord] des points donnés, élargie d'un quart de sa taille (les points de la base autour de la planche). */
export function boxAround(points) {
  const lons = points.map(p => p[0]),
    lats = points.map(p => p[1]),
    w = Math.min(...lons),
    e = Math.max(...lons),
    s = Math.min(...lats),
    n = Math.max(...lats),
    dx = (e - w) / 4,
    dy = (n - s) / 4;
  return [w - dx, s - dy, e + dx, n + dy];
}

const finite = p => Number.isFinite(p?.lat) && Number.isFinite(p?.lon);

/** Ce que la base donne pour aider à caler une carte posée sur `corners` : { navaids, points, procedures: [{ parts, n, dash }], note }.
 *  `note` ('' | 'noAirfield' | 'noPainter' | 'none' | 'unread') est la phrase vraie quand il n'y a rien à montrer. Une carte dont le genre n'a
 *  pas d'aide (VAC, plans de terrain) rend null. */
export async function readAids(A, card, corners) {
  const kind = procKindOf(card);
  if (!kind) return null;
  const out = {
    navaids: [],
    points: [],
    procedures: [],
    note: ''
  };
  if (!painter) return {
    ...out,
    note: 'noPainter'
  };
  const ask = fn => Promise.resolve().then(fn).catch(() => null),
    known = typeof A?.aerodromes === 'function' ? await ask(() => A.aerodromes({
      icao: card.icao
    })) : null;
  if (!Array.isArray(known)) return {
    ...out,
    note: 'unread'
  };
  if (!known.length) return {
    ...out,
    note: 'noAirfield'
  };
  const bbox = boxAround(corners),
    [navaids, points, procs] = await Promise.all([
      typeof A.navaids === 'function' ? ask(() => A.navaids({
        bbox
      })) : [],
      typeof A.points === 'function' ? ask(() => A.points({
        bbox
      })) : [],
      typeof A.procedures === 'function' ? ask(() => A.procedures(card.icao, card.runway ? {
        kind,
        runway: card.runway
      } : {
        kind
      })) : []
    ]);
  if (!Array.isArray(navaids) || !Array.isArray(points) || !Array.isArray(procs)) return {
    ...out,
    note: 'unread'
  };
  out.navaids = navaids.filter(finite);
  out.points = points.filter(finite);
  // le découpage en morceaux est celui de la Carte (procTraces) : aucun trait ne relie deux morceaux, le trou d'un point sans position reste visible
  out.procedures = procs.map(rec => ({
    parts: (painter.procTraces(rec, rec.points)?.parts ?? []).map(part => part.filter(finite)).filter(part => part.length),
    n: rec.name,
    dash: false
  })).filter(p => p.parts.length);
  if (!out.navaids.length && !out.points.length && !out.procedures.length) out.note = 'none';
  return out;
}

/** Peindre l'aide sous les tracés : rend ce qui a été posé { navs, points } (le peintre de la Carte les compte). */
export function paintAids(ctx, toC, data, size, dark = false) {
  if (!painter || !data || data.note) return null;
  return painter.paintAids(ctx, toC, {
    W: size.w,
    H: size.h,
    navaids: data.navaids,
    points: data.points,
    procedures: data.procedures,
    dark,
    scale: 1,
    font: 10,
    labels: true
  });
}
