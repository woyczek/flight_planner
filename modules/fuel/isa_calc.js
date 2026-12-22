// V3 fuel — l'écart ISA proposé d'après le METAR du départ, l'altitude-densité et l'écart signé (sortis de module.js : plafond I65). Aucun état ici : isaProposal reçoit l'état de Carburant.
/** Altitude-densité (ft) d'une altitude pression h (ft) à ISA + dT : l'altitude standard de même densité
 *  (FlightPerfModel.isa, inversée par dichotomie). */
export function densityAlt(h, dT) {
  const isa = window.FlightPerfModel.isa,
    sigma = isa(h, dT).sigma;
  let lo = -5000,
    hi = 60000;
  for (let i = 0; i < 50; i++) {
    const mid = (lo + hi) / 2;
    isa(mid, 0).sigma > sigma ? lo = mid : hi = mid;
  }
  return (lo + hi) / 2;
}
/** Proposition d'écart ISA d'après le METAR du départ : température − (15 − 1,98 × altitude du terrain en milliers de
 *  ft) ; altitude du terrain d'aerodb (ft), sinon du METAR (m). Sortie : { id, dT, t, elev, qnh } ou null. */
export function isaProposal(S) {
  const id = String(S.flight.route?.dep || '').toUpperCase(),
    m = S.wx?.metar?.[id];
  if (!m || !Number.isFinite(+m.temp)) return null;
  const ad = S.wxAd?.[id],
    elev = Number.isFinite(+ad?.elev) ? +ad.elev : Number.isFinite(+m.elev) ? +m.elev * 3.28084 : null;
  if (elev == null) return null;
  return {
    id,
    dT: Math.round(+m.temp - (15 - 1.98 * elev / 1000)),
    t: +m.temp,
    elev: Math.round(elev),
    qnh: Number.isFinite(+m.altim) ? +m.altim : null
  };
}
/** Écart ISA signé (« +3 », « −2 », « 0 »). */
export const signed = d => d > 0 ? `+${d}` : d < 0 ? `−${-d}` : '0';
