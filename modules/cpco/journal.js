// V3 cpco — le « Journal » des affectations (#cpco?view=journal ; SOG-0826, lot L5) : le calcul pur. Qui a affecté ou retiré quel pilote,
// sur quelle mission, quand, et par quel poste, la plus récente d'abord. Ni page, ni stockage, ni réseau ; rien n'est jamais écrit.
//
// La source est l'index des affectations de Missions, missions/affectations.json ({ updatedAt, assignments: [ligne…] },
// docs/technique/AFFECTATION_MISSIONS.md § 12). Ce fichier ne garde que l'ÉTAT COURANT de chaque ligne (la clé mission + pilote + rôle ;
// « Retirer » passe la ligne à « annulée », une nouvelle affectation la repasse à « affectée ») : il n'a pas d'historique. Le journal
// dit donc la DERNIÈRE action de chaque ligne — affectée par `by` à `updated_at`, ou retirée par `by` à `updated_at` (et `assigned_by`,
// celui qui l'avait affectée, quand il est lisible) ; l'écran le dit en une ligne d'état. Une ligne affectée que Missions réécrit sans
// affecter de nouveau (son convoyeur retiré, un retrait annulé) porte `assigned_at`, l'heure de l'affectation : c'est elle qui est dite,
// et une valeur illisible donne une ligne sans date, jamais l'heure de la réécriture (SOG-1020, modules/missions/assign.js). Une affectation rouverte et MODIFIÉE garde `by`, qui l'a faite, et porte
// `changed_by` et `changed_at` : la dernière action est cette modification, jamais « QRS a affecté GHI » (SOG-1016).
//
// Le fichier est écrit par n'importe quel pilote : une entrée NON FIABLE. Chaque ligne passe par lineOf de Missions (le SEUL lecteur d'une
// ligne, ses bornes) ; les champs que lineOf ne lit pas (status, by, assigned_by) sont lus ici par own() et la règle du trigramme ;
// LINES_MAX lignes lues au plus ; rien ne lève.
//
//   journalOf(doc) → [{ key, pilot, mission, title, role, action, changed, at, by, assignedBy, forPilot, callsign, type, registration,
//                       departure, destination, takeoff, readyAt }] :
//     action 'assigned' | 'withdrawn' : l'état de la ligne ; changed : vrai pour une affectation modifiée depuis ;
//     at : l'instant de la dernière action en millisecondes (updated_at, assigned_at ou changed_at : voir plus haut), null s'il est
//     illisible ;
//     by : le trigramme du poste qui l'a faite, '' s'il n'est pas un trigramme ; assignedBy : celui qui avait affecté, sur une ligne
//     retirée ou modifiée seulement ('' sinon) ; takeoff, readyAt : des millisecondes ou null ; les textes tels que lineOf les borne. La plus récente
//     d'abord ; au même instant, par mission, la ligne de mission avant celle du convoyage, puis par trigramme ; une date illisible en
//     dernier (dans le même ordre). [] pour un index illisible.
//   PAGE : les lignes montrées d'un coup à l'écran (« Voir les {n} suivants » montre les suivantes).
import {
  lineOf,
  LINES_MAX
} from '../missions/assigned.js'; // le SEUL lecteur d'une ligne d'affectation (SOG-0442), et sa borne
import {
  triOf
} from '../../frame/lib/mission.js'; // le trigramme : la règle de la V3
import {
  own
} from '../../frame/lib/untrusted.js'; // la valeur d'une clé PROPRE d'un objet

/** Les lignes montrées d'un coup. */
export const PAGE = 50;

export {
  LINES_MAX
};

/** Un instant ISO lu par lineOf, en millisecondes ; null sinon. */
const msOf = iso => {
  const t = Date.parse(iso || '');
  return Number.isFinite(t) ? t : null;
};

/** Une ligne de l'index lue pour le journal, ou null (voir l'en-tête). lineOf écarte une ligne « annulée » et une ligne passée de plus
 *  de 12 h : il lit ici une COPIE dont le statut est neutre, « maintenant » au plus loin dans le passé — ses bornes s'appliquent à
 *  tous les autres champs, et le statut réel est lu à part. La copie ne prend que les clés propres de la ligne (la décomposition d'un
 *  objet lu du JSON garde « __proto__ » comme une donnée). */
function entryOf(a) {
  if (!a || typeof a !== 'object' || Array.isArray(a)) return null;
  const pilot = triOf(own(a, 'pilot'));
  if (!pilot) return null;
  const withdrawn = own(a, 'status') === 'annulée',
    editor = withdrawn ? undefined : own(a, 'changed_by'), // celui qui a modifié l'affectation
    changed = editor !== undefined,
    // l'heure de la modification ; sinon celle de l'affectation, quand la ligne a été réécrite depuis
    kept = withdrawn ? undefined : changed ? own(a, 'changed_at') ?? '' : own(a, 'assigned_at');
  let l = null;
  try {
    l = lineOf({
      ...a,
      status: 'affectée',
      updated_at: kept === undefined ? own(a, 'updated_at') : kept // lineOf ne rend qu'une date, ou null
    }, pilot, -Infinity);
  } catch {
    l = null;
  }
  if (!l) return null;
  return {
    key: `${l.mission}|${pilot}|${l.role}`,
    pilot,
    mission: l.mission,
    title: l.title,
    role: l.role,
    action: withdrawn ? 'withdrawn' : 'assigned',
    changed,
    at: msOf(l.updatedAt),
    by: triOf(changed ? editor : own(a, 'by')),
    assignedBy: withdrawn ? triOf(own(a, 'assigned_by')) : changed ? triOf(own(a, 'by')) : '',
    forPilot: l.forPilot,
    callsign: l.callsign,
    type: l.type,
    registration: l.registration,
    departure: l.departure,
    destination: l.destination,
    takeoff: msOf(l.takeoff),
    readyAt: msOf(l.standby?.readyAt)
  };
}

/** L'ordre du journal : la plus récente d'abord, une date illisible en dernier ; puis la mission, la ligne de mission avant celle du
 *  convoyage, le trigramme. */
function order(x, y) {
  if (x.at !== y.at) {
    if (x.at === null) return 1;
    if (y.at === null) return -1;
    return y.at - x.at;
  }
  if (x.mission !== y.mission) return x.mission < y.mission ? -1 : 1;
  if (x.role !== y.role) return x.role === 'mission' ? -1 : 1;
  return x.pilot < y.pilot ? -1 : x.pilot > y.pilot ? 1 : 0;
}

/** Le journal de l'index (voir l'en-tête). */
export function journalOf(doc) {
  const list = own(doc, 'assignments');
  if (!Array.isArray(list)) return [];
  const out = [];
  for (const a of list.slice(0, LINES_MAX)) {
    const e = entryOf(a);
    if (e) out.push(e);
  }
  return out.sort(order);
}
