// V3 maps — le calcul PUR des relevés vivants du simulateur (SOG-0753, voie B) : quand un relevé justifie de redessiner le repère. Aucun import, aucune page.
// Règle de l'ergonome : à l'arrêt rien ne se redessine ; le repère ne bouge que s'il a avancé d'au moins MIN_M mètres OU tourné d'au moins MIN_DEG degrés.
//
// API :
//   MIN_M (2), MIN_DEG (3), TRAIL_MAX (120 : points gardés pour la trace vivante) ;
//   metres(a, b) → la distance en mètres entre deux { lat, lon } (haversine) ;
//   headingOf(fix) → le cap du relevé en degrés [0, 360[ : la route (trackDeg), à défaut le cap (headingDeg), sinon null ;
//   turn(a, b) → l'écart de cap en degrés [0, 180] (0 si l'un des deux est inconnu) ;
//   moved(prev, fix) → vrai s'il n'y a pas de repère déjà dessiné (prev null) ou si le relevé a avancé de MIN_M ou tourné de MIN_DEG ; prev : { lat, lon, hdg }.

export const MIN_M = 2,
  MIN_DEG = 3,
  TRAIL_MAX = 120;

export function metres(a, b) {
  const r = Math.PI / 180,
    s = Math.sin((b.lat - a.lat) * r / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin((b.lon - a.lon) * r / 2) ** 2;
  return 2 * 6371e3 * Math.asin(Math.min(1, Math.sqrt(s)));
}

export function headingOf(fix) {
  const h = Number.isFinite(+fix?.trackDeg) && fix?.trackDeg !== null ? +fix.trackDeg : Number.isFinite(+fix?.headingDeg) && fix
    ?.headingDeg !== null ? +fix.headingDeg : null;
  return h === null ? null : (h % 360 + 360) % 360;
}

export function turn(a, b) {
  if (!Number.isFinite(a) || !Number.isFinite(b)) return 0;
  const d = Math.abs(a - b) % 360;
  return d > 180 ? 360 - d : d;
}

export function moved(prev, fix) {
  if (!prev) return true;
  return metres(prev, fix) >= MIN_M || turn(prev.hdg, headingOf(fix)) >= MIN_DEG;
}
