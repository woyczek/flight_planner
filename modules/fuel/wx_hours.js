// V3 fuel — la météo à la bonne heure, en calcul pur (modules/fuel/SPEC.md §§ 10 et 11) : l'heure à laquelle le vol PASSE chaque lieu
// de lecture des vents en altitude et chaque terrain de la carte météo, et l'écart ISA de la croisière tronçon par tronçon. Ni page, ni
// stockage, ni réseau : module.js donne les heures du vol et lit le résultat.
//
// La règle des heures (celle de frame/lib/flight_time.js etaOf, qui date les points du vol pour la Carte) : l'heure d'un lieu est la
// date du vol (sinon maintenant), plus le roulage, plus le temps écoulé jusqu'à ce lieu. Ce temps vient des minutes cumulées du devis
// PRÉCÉDENT quand il existe (legTimes du cadre : les vents, l'attente et les paliers du vol y sont déjà), sinon d'une estimation sans
// vent (distance parcourue ÷ vitesse vraie de croisière). Jamais une boucle « devis → météo → devis » : une lecture, et le calcul suivant
// qui se fait naturellement repart des heures plus fraîches.
//
// API :
//   clockOf({ t0, times, taxiMin, tasKt, totalNm }) → { t0, basis ('quote' | 'estimate' | null), at(frac) → secondes } : l'horloge du vol ;
//     frac ∈ [0, 1] est la part de la distance de la route ; times = { cum (NM aux points), min (minutes depuis le lâcher des freins),
//     taxi (minutes) } de legTimes, ou null ; sans l'un ni l'autre (basis null), toute heure est t0 (le comportement d'avant).
//   sampleWhens(clock, samples) → [secondes] une heure par lieu de lecture (samples de winds.js : nm cumulé), la dernière = l'arrivée.
//   stationWhen(role, clock, { along, total, altnMin }) → secondes : départ (la date du vol), terrain du couloir (au travers : along ÷
//     total), arrivée (son ETA), dégagement (l'ETA de l'arrivée + le temps du trajet de dégagement quand le devis le donne).
//   utcDays(whens) → ['AAAA-MM-JJ'] les jours UTC que ces heures touchent (la couche météo lit un fichier par modèle, case et jour).
//   hhmmZ(sec) → « 14:20Z ».
//   SIGMET_HORIZON_H, sigmetWindow(depS, arrS, nowS) → 'ok' | 'early' | 'past' : le vol est-il dans l'horizon où un SIGMET en vigueur peut valoir.
//   snapIsa(d), isaAtFrac(list, frac), legIsa(legs, distanceNm, list) → les tronçons du devis avec leur écart ISA de croisière.

/** L'horizon des SIGMET, en heures avant le départ (ergonome, 24 déc. 2026). Valeur de départ, et sa raison : un SIGMET vaut 4 h, 6 h pour
 *  les cendres volcaniques et les cyclones tropicaux, et peut être émis quelques heures avant son début ; au-delà de 12 h, presque rien de ce
 *  qui est en vigueur maintenant ne vaudra encore au départ. */
export const SIGMET_HORIZON_H = 12;

/** Les SIGMET se demandent-ils pour ce vol : 'ok' (le départ est dans les SIGMET_HORIZON_H heures qui viennent, ou le vol est en cours),
 *  'early' (le départ est plus loin : aucune requête, aucun verdict), 'past' (l'arrivée est déjà passée : aucune requête non plus).
 *  Secondes UTC ; la bascule : un départ à exactement l'horizon est 'ok'. */
export function sigmetWindow(depS, arrS, nowS, horizonH = SIGMET_HORIZON_H) {
  if (Number.isFinite(arrS) && arrS < nowS) return 'past';
  return Number.isFinite(depS) && depS > nowS + horizonH * 3600 ? 'early' : 'ok';
}

/** « 14:20Z » (UTC) d'un instant en secondes ; '' sans instant. */
export const hhmmZ = sec => Number.isFinite(+sec) && sec !== null ? new Date(sec * 1000).toISOString().slice(11, 16) + 'Z' : '';

/** Minutes écoulées à la distance nm : interpolation linéaire sur les points (cum, min), bornée aux extrémités ; null sans table. */
export function elapsedMin(cum, min, nm) {
  if (!Array.isArray(cum) || !Array.isArray(min) || cum.length < 2 || cum.length !== min.length) return null;
  if (!(nm > cum[0])) return min[0];
  for (let i = 1; i < cum.length; i++) {
    if (nm <= cum[i]) {
      const span = cum[i] - cum[i - 1];
      return span > 0 ? min[i - 1] + (min[i] - min[i - 1]) * (nm - cum[i - 1]) / span : min[i];
    }
  }
  return min.at(-1);
}

/** L'horloge du vol (voir l'en-tête). t0 : la date du vol en secondes (sinon maintenant, donnée par l'appelant). */
export function clockOf({
  t0,
  times = null,
  taxiMin = 0,
  tasKt = 0,
  totalNm = 0
}) {
  const D = times?.cum?.at?.(-1);
  // les minutes du devis précédent : tout point, y compris sans attente, a sa minute (legTimes rend null sinon) ; sa distance doit être celle de la route
  if (times && Array.isArray(times.min) && D > 0 && times.min.every(Number.isFinite)) {
    const taxi = Number.isFinite(+times.taxi) ? +times.taxi : 0;
    return {
      t0,
      basis: 'quote',
      at: frac => t0 + (taxi + elapsedMin(times.cum, times.min, Math.max(0, Math.min(1, frac)) * D)) * 60
    };
  }
  // sans devis : sans vent, la distance parcourue ÷ la vitesse vraie de croisière (une estimation, dite « estimate »)
  if (+tasKt > 0 && +totalNm > 0) {
    const taxi = Math.max(0, +taxiMin || 0);
    return {
      t0,
      basis: 'estimate',
      at: frac => t0 + (taxi + Math.max(0, Math.min(1, frac)) * totalNm / +tasKt * 60) * 60
    };
  }
  return {
    t0,
    basis: null,
    at: () => t0
  };
}

/** Une heure par lieu de lecture : la part de la route déjà volée (nm ÷ nm du dernier lieu) passée à l'horloge. */
export function sampleWhens(clock, samples) {
  const list = samples || [],
    total = +list.at(-1)?.nm || 0;
  return list.map(s => Math.round(clock.at(total > 0 ? (+s.nm || 0) / total : 0)));
}

/** L'heure pour laquelle un terrain de la carte météo se lit (secondes). role : 'dep' | 'mid' | 'arr' | 'altn' ; along, total : sa distance
 *  le long de la route et la longueur de la route (couloir) ; altnMin : le temps du trajet arrivée → dégagement quand le devis le donne (sinon
 *  l'heure d'arrivée seule : un temps jamais inventé). */
export function stationWhen(role, clock, {
  along = null,
  total = 0,
  altnMin = null
} = {}) {
  if (role === 'dep') return Math.round(clock.t0); // la date du vol elle-même (le départ se lit à l'heure du vol, pas au décollage)
  if (role === 'mid') return Math.round(clock.at(total > 0 && along != null ? Math.max(0, Math.min(1, along / total)) : 0));
  const arr = clock.at(1);
  return Math.round(role === 'altn' && Number.isFinite(+altnMin) && altnMin !== null ? arr + +altnMin * 60 : arr);
}

/** Jours UTC (AAAA-MM-JJ) touchés par des heures en secondes, dans l'ordre. */
export function utcDays(whens) {
  return [...new Set((whens || []).filter(Number.isFinite).map(t => new Date(t * 1000).toISOString().slice(0, 10)))].sort();
}

/** Écart ISA arrondi à 5 °C (le pas des modèles de performances tenus : au plus quelques-uns par vol), borné à ±60 comme perfModel. */
export const snapIsa = d => Math.max(-60, Math.min(60, Math.round(+d / 5) * 5)) || 0; // jamais -0

/** Écart ISA à la part frac de la route : interpolation linéaire de list [{ f (0 à 1), isa }] triée par f, bornée aux extrémités ; null sans liste. */
export function isaAtFrac(list, frac) {
  const L = (list || []).filter(x => Number.isFinite(+x?.f) && Number.isFinite(+x?.isa));
  if (!L.length) return null;
  if (frac <= L[0].f) return L[0].isa;
  for (let i = 1; i < L.length; i++) {
    if (frac <= L[i].f) {
      const span = L[i].f - L[i - 1].f;
      return span > 0 ? L[i - 1].isa + (L[i].isa - L[i - 1].isa) * (frac - L[i - 1].f) / span : L[i].isa;
    }
  }
  return L.at(-1).isa;
}

/** Les tronçons du devis (nm0, nm1 sur l'échelle de distanceNm) avec l'écart ISA de la croisière de chacun : la moyenne de ses deux bouts
 *  (isaMean, en degrés entiers, ce qui se dit ; isaDev : la même valeur, ce que le devis lit pour la TAS et le débit du tronçon). list : les
 *  écarts ISA au niveau de croisière aux lieux de lecture, [{ f, isa }]. Sans liste, les tronçons sont rendus tels quels. */
export function legIsa(legs, distanceNm, list) {
  if (!Array.isArray(legs) || !(distanceNm > 0) || !(list || []).length) return legs;
  return legs.map(L => {
    const a = isaAtFrac(list, L.nm0 / distanceNm),
      b = isaAtFrac(list, L.nm1 / distanceNm);
    if (a == null || b == null) return L;
    const m = Math.round((a + b) / 2);
    return {
      ...L,
      isaDev: m,
      isaMean: m
    };
  });
}
