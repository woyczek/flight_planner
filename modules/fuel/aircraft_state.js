// V3 fuel — ce que Carburant dit de l'ÉTAT de l'aéronef du vol (l'ergonome, 30 déc. 2026, sur les mots de l'utilisateur : « la position des
// aéronefs, et la quantité de carburant à bord »). Pur : ni écran, ni lecture. L'état lui-même est UNE ligne de modules/aircraft/fleet_state.js
// (`fleetState().rows[i]` : at { ad, date, site }, fuel { value, unit, date }, due) ; ce fichier n'en recalcule rien, il en tire deux choses
// propres au vol préparé :
//   awayOf(row, dep) → { reg, ad, dep } quand l'aéronef est connu sur un AUTRE terrain que le départ du vol, sinon null. Une ligne, jamais un blocage.
//   onboardKg(fuel, densityKgPerL) → le carburant à bord en kg, ou null : la conversion est celle du cadre (frame/lib/fuel_units.js `toKg`, les
//     quatre unités du compte rendu : kg, lb, L, USG) ; L et USG demandent la densité de la FICHE (`fuelDensityKgPerL`, plausible : 0,5 à 1,0) —
//     jamais la densité type ni celle de la compagnie ici : un nombre à ajouter ne se devine pas ; unité inconnue ou valeur négative : null.
//   addOf({ row, dep, carriedKg, density }) → { addKg, onboard } | null : ce qu'il reste à AJOUTER pour l'emport choisi (celui du curseur).
//     null — donc aucune phrase — quand le carburant à bord est inconnu ou périmé (row.fuel absent : fleet_state l'a déjà écarté), quand il ne se
//     convertit pas, quand l'emport n'est pas connu, et quand l'aéronef n'est pas au départ du vol (il a bougé sans compte rendu : son carburant
//     à bord ne vaut plus pour ce vol). addKg n'est jamais négatif : plus à bord que l'emport = 0, « rien à ajouter ».
//   Le carburant à bord est celui de la FIN du dernier compte rendu : aucun avitaillement n'est enregistré, et il n'y a pas de seuil d'âge. La
//   phrase porte donc toujours la quantité à bord et son jour (addSaid), jamais un nombre nu.
//   addSaid(h, a, day) / awaySaid(h, w) : les phrases (h.tt : la traduction ; h.kgTxt : une masse en kg dans l'unité affichée ; h.qty : un nombre
//     dans l'écriture de la langue ; day : le jour déjà écrit par le rendu de l'état, une seule forme sur l'écran).
import {
  toKg
} from '../../frame/lib/fuel_units.js';

export const TX = {
  add: ['à ajouter\u202f: {n} ({q} à bord au {d})', 'to add: {n} ({q} on board on {d})', 'nachzutanken: {n} ({q} an Bord am {d})',
    'a añadir: {n} ({q} a bordo el {d})'
  ],
  none: ['rien à ajouter ({q} à bord au {d})', 'nothing to add ({q} on board on {d})', 'nichts nachzutanken ({q} an Bord am {d})',
    'nada que añadir ({q} a bordo el {d})'
  ],
  away: ['{r} est à {a}, pas à {dep}, le départ du vol.', '{r} is at {a}, not at {dep}, the departure of the flight.',
    '{r} steht in {a}, nicht in {dep}, dem Abflugort des Fluges.', '{r} está en {a}, no en {dep}, la salida del vuelo.'
  ]
};
const up = v => String(v || '').trim().toUpperCase(),
  pos = v => typeof v === 'number' && Number.isFinite(v) && v >= 0 ? v : null;

export function awayOf(row, dep) {
  const ad = up(row?.at?.ad),
    d = up(dep);
  return ad && d && ad !== d ? {
    reg: String(row.reg || ''),
    ad,
    dep: d
  } : null;
}

export const onboardKg = (fuel, densityKgPerL) => pos(toKg(fuel?.value, fuel?.unit, densityKgPerL));

export function addOf({
  row,
  dep,
  carriedKg,
  density
} = {}) {
  const kg = onboardKg(row?.fuel, density),
    carried = pos(carriedKg);
  if (kg === null || carried === null || up(row?.at?.ad) !== up(dep) || !up(dep)) return null;
  return {
    addKg: Math.max(0, carried - kg),
    onboard: {
      value: row.fuel.value,
      unit: row.fuel.unit,
      date: String(row.fuel.date || '')
    }
  };
}

export function addSaid(h, a, day) {
  if (!a) return '';
  const q = `${h.qty(a.onboard.value)}\u202f${a.onboard.unit}`; // dans l'unité du compte rendu, comme la ligne d'état
  return h.tt(a.addKg >= 0.5 ? TX.add : TX.none, {
    n: h.kgTxt(a.addKg),
    q,
    d: day
  });
}

export const awaySaid = (h, w) => w ? h.tt(TX.away, {
  r: w.reg,
  a: w.ad,
  dep: w.dep
}) : '';
