// V3 fuel — l'autonomie du vol (SPEC § 9.12) : combien de temps le carburant emporté tient en l'air, et jusqu'à quelle heure. Calcul pur (ni
// page, ni stockage, ni réseau). Rien de neuf n'est mesuré : tout vient du devis — son étape, son temps de vol, son roulage, et le débit
// d'attente de sa réserve finale (reserve / reserveMin : le débit auquel le devis compte déjà trente ou quarante-cinq minutes).
//
// La règle, celle d'un pilote qui compte ce qui lui reste : l'autonomie est le TEMPS DU VOL, plus le temps que le carburant restant à
// l'atterrissage tient au débit d'attente. Tout ce qui n'est pas l'étape — réserve de route, dégagement, réserve finale, supplément — est
// donc compté comme du temps d'attente à l'arrivée ; c'est la lecture prudente d'un carburant qui n'a pas encore de destination. Un emport
// qui ne couvre pas l'étape donne moins que le temps du vol : le carburant au décollage, au débit moyen de l'étape.
//
// Vent inconnu (le devis est une fourchette) : l'étape prise est la plus LOURDE (tripHigh), l'autonomie est la plus courte des deux bornes
// et `range` le dit — jamais un chiffre optimiste donné pour sûr.
//
// API :
//   endurance({ q, carried }) → { min, landing, flowH, basis ('carried' | 'quote'), range, short } | null
//     q : le devis (FuelModel.quote) ; carried : l'emport au bloc dans l'unité du devis (null : le bloc du devis).
//     min : minutes depuis le décollage ; landing : le carburant restant à l'atterrissage (négatif quand l'étape n'est pas couverte) ;
//     flowH : le débit d'attente par heure ; short : l'emport ne couvre pas l'étape. null sans devis chiffré, sans temps de vol ou sans
//     réserve finale d'où lire le débit (jamais un débit supposé).

const num = v => v !== null && v !== undefined && v !== '' && Number.isFinite(+v);

/** L'autonomie du vol (voir l'en-tête). */
export function endurance({
  q,
  carried = null
} = {}) {
  if (!q?.hasFuel || !num(q.block) || !(+q.minutes > 0) || !(+q.trip > 0) || !(+q.reserve > 0) || !(+q.reserveMin > 0)) return null;
  const range = !q.windKnown && num(q.blockLow) && num(q.blockHigh) && Math.round(+q.blockLow) !== Math.round(+q.blockHigh),
    own = num(carried) && +carried > 0,
    block = own ? +carried : +q.block,
    taxi = num(q.taxi?.fuel) ? +q.taxi.fuel : +q.taxi || 0,
    trip = range && num(q.tripHigh) ? Math.max(+q.tripHigh, +q.trip) : +q.trip,
    flowMin = +q.reserve / +q.reserveMin,
    atTakeoff = block - taxi,
    landing = atTakeoff - trip,
    short = landing < 0,
    min = short ? Math.max(0, atTakeoff) / (trip / +q.minutes) : +q.minutes + landing / flowMin;
  return {
    min: Math.floor(min), // arrondi vers le bas : une autonomie ne s'arrondit jamais à son avantage
    landing,
    flowH: flowMin * 60,
    basis: own ? 'carried' : 'quote',
    range,
    short
  };
}
