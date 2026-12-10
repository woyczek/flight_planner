// V3 maps — l'ENTRÉE qui vient dans le périmètre d'un contrôleur en ligne (SOG-0381, lot 1 ; la maquette 0d333bc5e validée par l'ergonome le 10/12/2026).
// Le périmètre lui-même (la CTR de la tour, la famille de TMA de l'approche, la FIR d'un centre ; ambigu = aucun) est celui d'AeroDB
// (`(await aerodb.perimeter()).perimeterOf(icao)`, `firOfCentre(indicatif)`) : la Carte n'a aucune règle de famille à elle.
// Code pur : ni page, ni stockage, ni réseau, ni horloge ; il ne lève jamais. Les espaces sont des entrées non fiables (`rings` [[lat, lon]…],
// `lower`, `upper`), lus bornés ; les limites se lisent par SiaAero.limitRead (un seul lecteur).

const MAX_PTS = 4000, // sommets d'un anneau lus au plus
  NM_DEG = 60;

/** Les anneaux d'un espace, lus bornés : [[[lat, lon]…]…] (au moins trois sommets valides), ou []. */
export function ringsOf(a) {
  const out = [];
  for (const r of Array.isArray(a?.rings) ? a.rings.slice(0, 16) : []) {
    if (!Array.isArray(r)) continue;
    const pts = [];
    for (const p of r.slice(0, MAX_PTS)) {
      const la = +p?.[0],
        lo = +p?.[1];
      if (Number.isFinite(la) && Number.isFinite(lo) && Math.abs(la) <= 90 && Math.abs(lo) <= 540) pts.push([la, lo]);
    }
    if (pts.length >= 3) out.push(pts);
  }
  return out;
}

/** Le point (lat, lon) est-il dans l'espace (règle pair-impair sur tous ses anneaux : un trou en est exclu) ? */
export function inside(lat, lon, rings) {
  let k = false;
  for (const r of rings)
    for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
      const [ya, xa] = r[i],
        [yb, xb] = r[j];
      if ((ya > lat) !== (yb > lat) && lon < (xb - xa) * (lat - ya) / (yb - ya) + xa) k = !k;
    }
  return k;
}

/** La tranche verticale d'une partie en pieds au-dessus de la mer : { lo, up } ; une limite relative au sol (ASFC) y ajoute le sol
 *  donné (groundFt ; inconnu : 0, la surface) ; une limite illisible : plancher 0, plafond infini (on ne cache jamais un contrôle). */
export function bandOf(a, groundFt = 0, read = globalThis.SiaAero?.limitRead) {
  const g = Number.isFinite(+groundFt) ? +groundFt : 0,
    one = (t, top) => {
      const r = typeof read === 'function' ? read(t, top) : null;
      if (!r || !r.ok) return top ? Infinity : 0;
      if (r.unl) return Infinity;
      return (Number.isFinite(+r.ft) ? +r.ft : (top ? Infinity : 0)) + (r.rel ? g : 0);
    };
  return {
    lo: one(a?.lower, false),
    up: one(a?.upper, true)
  };
}

/** Plan local autour de (lat0, lon0), en NM : [x vers l'est, y vers le nord]. */
const plane = (lat0, lon0) => {
  const k = Math.cos(lat0 * Math.PI / 180);
  return (la, lo) => [(lo - lon0) * NM_DEG * k, (la - lat0) * NM_DEG];
};

/** Où le segment p→q (plan local) entre-t-il d'abord dans les anneaux ? La fraction t ∈ [0, 1] de la première arête coupée, ou null. */
function firstCut(p, q, rings, toP) {
  let best = null;
  const dx = q[0] - p[0],
    dy = q[1] - p[1];
  for (const r of rings)
    for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
      const a = toP(r[j][0], r[j][1]),
        b = toP(r[i][0], r[i][1]),
        ex = b[0] - a[0],
        ey = b[1] - a[1],
        den = dx * ey - dy * ex;
      if (Math.abs(den) < 1e-12) continue;
      const t = ((a[0] - p[0]) * ey - (a[1] - p[1]) * ex) / den,
        u = ((a[0] - p[0]) * dy - (a[1] - p[1]) * dx) / den;
      if (t >= 0 && t <= 1 && u >= 0 && u <= 1 && (best === null || t < best)) best = t;
    }
  return best;
}

/** Ce que la position dit d'un périmètre : { state: 'in', part } (dans une partie, à son altitude), { state: 'soon', part, min, nm }
 *  (l'entrée vient dans `aheadMin` minutes OU `aheadNm` NM, sur la route suivie, à l'altitude du moment), ou null (rien à dire : loin,
 *  ou l'altitude hors de toutes les parties). fix : { lat, lon, altFt, aglFt?, trackDeg, gsKt } (lu borné par l'appelant). */
export function entryOf(fix, parts, {
  aheadMin = 2,
  aheadNm = 5,
  read
} = {}) {
  const la = +fix?.lat,
    lo = +fix?.lon,
    alt = +fix?.altFt;
  if (!Number.isFinite(la) || !Number.isFinite(lo) || !Number.isFinite(alt) || !Array.isArray(parts) || !parts.length) return null;
  const ground = Number.isFinite(+fix?.aglFt) ? alt - +fix.aglFt : 0,
    atAlt = parts.filter(a => {
      const b = bandOf(a, ground, read);
      return alt >= b.lo && alt <= b.up;
    });
  if (!atAlt.length) return null; // l'altitude hors de l'espace ne donne rien
  for (const a of atAlt)
    if (inside(la, lo, ringsOf(a))) return {
      state: 'in',
      part: a
    };
  const gs = +fix?.gsKt,
    trk = +fix?.trackDeg;
  if (!Number.isFinite(trk)) return null;
  const v = Number.isFinite(gs) && gs > 30 ? gs : 0,
    reach = Math.max(aheadNm, v * aheadMin / 60), // la portée : 2 min ou 5 NM, la plus longue
    toP = plane(la, lo),
    r = trk * Math.PI / 180,
    p = [0, 0],
    q = [Math.sin(r) * reach, Math.cos(r) * reach];
  let best = null;
  for (const a of atAlt) {
    const t = firstCut(p, q, ringsOf(a), toP);
    if (t !== null && (!best || t < best.t)) best = {
      t,
      part: a
    };
  }
  if (!best) return null;
  const nm = best.t * reach;
  return {
    state: 'soon',
    part: best.part,
    nm,
    min: v ? nm / v * 60 : null
  };
}
