// V3 cpco — « Missions possibles sur cette plage » (SOG-1025) : sous une plage de « Libres ensemble », les missions de « À affecter » que les FAITS
// laissent passer. Le calcul pur : ni page, ni lecture, ni écriture. Aucune règle neuve : chacune est appelée là où elle est.
//
//   possibleOn({ slot, models, occupied, cats, register, index, fleet, flown, now }) → { at, yes, no, training }, null quand l'index ne dit pas qui est
//     affecté ; lève sur un registre cassé (comme todo.js).
//     slot : une plage de together.js slotsOfWeek ; models, occupied, cats : ce que la Semaine a lu ; fleet : { rows: [{ reg, type, out }], sameType } (possible_read.js) ou null (la flotte n'est
//     pas sur ce poste) ; flown : Map mission → Set des trigrammes qui l'ont volée, ou null (le poste ne le sait pas).
//     at : l'heure jugée, le début de la plage, celle que reçoit « Affecter cette mission » ; null pour une journée entière, qui n'en fixe pas.
//     yes : [{ m, family, who, all, free, by }] — m, la ligne de todo.js unassignedOf ; who, les pilotes de la plage qui acceptent la famille pour deux
//       heures (free.js opensFamily, gapsOf) ; all : tous ; free : les immatriculations libres, null quand on ne juge pas l'aéronef (pas de type demandé,
//       pas de flotte) ; by : ceux de who qui l'ont déjà volée. Dans l'ordre de « À affecter », celles que l'un d'eux a volées après.
//     no : [{ m, why, … }] — 'family' (aucun ne l'accepte ; onlyAll : seul « Pour tout » l'accepterait), 'type' (aucun aéronef de son type), 'out' { reg }
//       (le ou les seuls sont hors service), 'taken' { reg, mission, at } (déjà donné : la règle de « À régler », aircraftTakenOn).
//     training : tous les pilotes de la plage ont déclaré un vol en exercice, et aucune mission ne passe.
//   Un fait que la mission ne dit pas n'est pas un filtre : sans famille, tout pilote de la plage ; sans type, aucun aéronef demandé. Aucune mission ne dit
//   combien de pilotes elle demande : rien n'en est dit. Une flotte vide ne juge rien (une compagnie peut ne pas la tenir).
//
// Le registre, l'index et la flotte sont écrits par n'importe quel pilote : des entrées NON FIABLES, lues par les lecteurs de Missions et de Flotte.
import * as D from './dispos.js';
import {
  OCCUPY_MS,
  piecesOfWeek,
  spansOf,
  gapsOf,
  opensFamily,
  themeOfFamily
} from './free.js'; // « libre » et ce qu'une catégorie accepte : la règle, une seule fois
import {
  registerRows
} from './week.js';
import {
  unassignedOf
} from './todo.js'; // « À affecter » : la liste et son ordre
import {
  aircraftTakenOn
} from '../missions/assign.js'; // un aéronef déjà donné à cette heure : la règle de « À régler »
import {
  listOf
} from '../missions/assign_fleet.js'; // les aéronefs du type d'une mission : la règle d'« Affecter cette mission »

/** Un calcul gardé par clé, le temps d'un appel. */
const memo = f => {
  const kept = new Map();
  return k => {
    if (!kept.has(k)) kept.set(k, f(k));
    return kept.get(k);
  };
};

/** Les plages d'un pilote où il vole (pas le contrôle) qui ouvrent quelque chose et touchent la plage commune. */
const flyingIn = (model, slot, cats) => piecesOfWeek(model).filter(x => {
  const c = D.catById(cats, x.cat);
  return x.a < slot.b && x.b > slot.a && c?.type !== 'atc' && D.opensMission(c);
});

/** Voir l'en-tête. */
export function possibleOn({
  slot,
  models,
  occupied,
  cats,
  register,
  index,
  fleet = null,
  flown = null,
  now = Date.now()
}) {
  const open = unassignedOf(register, index, now);
  if (!open) return null;
  const rows = new Map(registerRows(register).map(r => [r.id, r])),
    at = slot.whole ? null : slot.a,
    crew = slot.pilots.map(({
      p
    }) => ({
      p,
      pieces: flyingIn(models.get(p), slot, cats),
      spans: spansOf(occupied, p)
    })),
    /** Deux heures au début de la plage ; n'importe où dans une journée entière. */
    fits = g => at === null ? Math.min(g.b, slot.b) - Math.max(g.a, slot.a) >= OCCUPY_MS : g.a <= at && g.b >= at + OCCUPY_MS,
    whoOf = memo(family => crew.filter(x => gapsOf(x.pieces.filter(y => opensFamily(D.catById(cats, y.cat), family)), x.spans, cats).some(
        fits))
      .map(x => x.p)),
    takenOf = memo(reg => at === null ? null : aircraftTakenOn(index, reg, at)[0] || null),
    ofTypes = memo(key => {
      const r = listOf({
        ...fleet,
        known: false
      }, JSON.parse(key), '');
      return [...r.here, ...r.away];
    }),
    yes = [],
    no = [];
  for (const m of open) {
    const {
      family,
      types
    } = rows.get(m.id), who = whoOf(family);
    if (!who.length) {
      no.push({
        m,
        why: 'family',
        onlyAll: !!family && !themeOfFamily(family)
      });
      continue;
    }
    let free = null;
    if (fleet?.rows.length && types.length) {
      const mine = ofTypes(JSON.stringify(types.slice(0, 20))),
        fit = mine.filter(r => !r.out),
        left = fit.filter(r => !takenOf(r.reg));
      if (!left.length) {
        const hit = fit.length ? takenOf(fit[0].reg) : null;
        no.push({
          m,
          types: m.types,
          ...(!mine.length ? {
            why: 'type'
          } : !fit.length ? {
            why: 'out',
            reg: mine[0].reg
          } : {
            why: 'taken',
            reg: fit[0].reg,
            mission: hit.mission,
            at: Date.parse(hit.takeoff)
          })
        });
        continue;
      }
      free = left.map(r => r.reg);
    }
    yes.push({
      m,
      family,
      who,
      all: who.length === crew.length,
      free,
      by: who.filter(p => flown?.get(m.id)?.has(p))
    });
  }
  return {
    at,
    yes: [...yes.filter(x => !x.by.length), ...yes.filter(x => x.by.length)],
    no,
    training: !yes.length && crew.length > 0 && crew.every(x => x.pieces.length > 0 && x.pieces.every(y => D.catById(cats, y.cat).group ===
      'exercice'))
  };
}
