// V3 fuel — ce que Carburant écrit du vol courant : SEULEMENT ce qu'il a changé depuis sa dernière lecture de l'enregistrement. Code pur.
// La route et le niveau suivaient déjà cette règle (R-F4, frame/lib/current_flight.js changesOf) ; les autres champs de Carburant (FUEL_FIELDS) étaient
// remis d'office depuis sa copie : une écriture en attente (300 ms, un simple recalcul) partie juste après un geste d'un autre écran ramenait l'état
// d'avant — la mission quittée par la croix de la Carte revenait (SOG-0251, D184 rouge par moments ; le relais, 29 déc. 2026).
//
//   baseOf(rec) → { route, level, own } : la base de la copie de Carburant — routeBase(rec), et `own`, l'empreinte de chacun de ses autres champs tels que
//     l'enregistrement les dit (lu ou écrit). Posée à chaque lecture de l'enregistrement et après chaque écriture.
//   changedFields(base, flight) → [champs] : ceux de FUEL_FIELDS, hors route et niveau, dont la copie diffère de la base ; sans base, tous (comme avant).
//   recordOf(cur, flight, base) → l'enregistrement à écrire : `cur` (relu juste avant), les champs changés de la copie, les clés de progress de Carburant,
//     puis les changements de route et de niveau. Un champ que Carburant n'a pas changé garde la valeur de `cur`, donc ce qu'un autre écran y a écrit.
import * as CF from '../../frame/lib/current_flight.js';

const OWN = CF.FUEL_FIELDS.filter(k => k !== 'route' && k !== 'level');
/** L'empreinte d'une valeur (un champ absent et un champ null se distinguent). */
const print = v => v === undefined ? '' : JSON.stringify(v);

export const baseOf = rec => ({
  ...CF.routeBase(rec),
  own: Object.fromEntries(OWN.map(k => [k, print(rec?.[k])]))
});

export const changedFields = (base, flight) => base?.own ? OWN.filter(k => print(flight?.[k]) !== base.own[k]) : OWN;

export function recordOf(cur, flight, base) {
  // le cadre n'écrit que progress (R-F4) : un enregistrement qu'il a écrit en dernier n'a pas de route à faire valoir (une lecture d'avant une écriture
  // de Carburant la ramenait) ; la route et le niveau de Carburant y sont remis
  const ch = CF.changesOf(cur?.by === 'frame' ? CF.routeBase(cur) : base, flight);
  return CF.applyChanges(CF.merge(cur, flight, {
    fields: changedFields(base, flight),
    progressKeys: CF.FUEL_PROGRESS,
    by: 'fuel'
  }), ch);
}
