// V3 cpco — « À affecter » (#cpco?view=todo ; SOG-0826, E4) : le calcul pur. Les missions du registre auxquelles aucun pilote n'est
// affecté. Ni page, ni stockage, ni réseau ; rien n'est jamais écrit.
//
//   unassignedOf(register, index, now) → [{ id, title, types, from, to, withdrawn }], ou null quand l'index ne se lit pas (on ne sait
//     pas qui est affecté : jamais « personne ») ; lève quand le registre lui-même est cassé.
//     · la règle (celle de la V2, verdict de l'ergonome du 23/12) : une mission du registre y est quand AUCUNE ligne de rôle « mission »
//       non retirée ne la cite. Une affectation passée compte (c'est du suivi, un autre besoin) ; un convoyage seul ne compte pas.
//     · types : quatre au plus ; from, to : les terrains du registre (OACI), to '' pour un aller-retour.
//     · withdrawn : la dernière ligne RETIRÉE de la mission (une entrée de journal.js journalOf), null si elle n'a jamais été affectée.
//     · l'ordre : les retirées d'abord — à venir, la plus proche en tête ; passées, la plus récente ; sans heure —, puis les autres par
//       identifiant.
//   orderedMissions(register, index, now) → [{ id, title, pilots }] : TOUTES les missions du registre qu'on peut affecter, pour la liste
//     de la Semaine (E3, l'ergonome, 23/12 : un tri, jamais une coupe — une mission peut recevoir un second pilote). D'abord celles
//     d'unassignedOf, dans son ordre (pilots []), puis les autres par identifiant, pilots : les trigrammes affectés, le dernier d'abord.
//     Un index illisible : toutes par identifiant, pilots [] ; un registre cassé : [].
//   assignFormHref(m, now, slotAt) → l'adresse du formulaire de Missions pour une ligne de cette liste, sans pilote : « #missions?open=<id>&assign= »
//     (ses champs habituels), et « &at=<AAAA-MM-JJTHH:MM:SSZ> », le décollage d'alors, pour une mission retirée qui devait encore décoller ;
//     slotAt (together.js slotAt) : l'heure d'une plage de « Libres ensemble », qui passe avant.
//
// Les deux documents sont écrits par n'importe quel pilote : des entrées NON FIABLES. Le registre passe par week.js registerRows (le
// lecteur de Missions), chaque ligne de l'index par journalOf (lineOf de Missions, ses bornes).
import {
  journalOf,
  LINES_MAX
} from './journal.js'; // la dernière action de chaque affectation, la plus récente d'abord
import {
  registerRows
} from './week.js'; // les missions du registre qu'on peut affecter
import {
  own
} from '../../frame/lib/untrusted.js'; // la valeur d'une clé PROPRE d'un objet

const TYPES_MAX = 4;

/** Vrai quand l'index dit qui est affecté : absent ou sans ligne (personne ne l'a encore été), ou une liste lue EN ENTIER. */
function readable(index) {
  if (index === null || index === undefined) return true;
  if (typeof index !== 'object' || Array.isArray(index)) return false;
  const list = own(index, 'assignments');
  return list === undefined || Array.isArray(list) && list.length <= LINES_MAX;
}

/** Le rang d'une ligne retirée : [0, écart] à venir, [1, écart] passée, [2, 0] sans heure ; [3, 0] pour une mission jamais affectée. */
function rankOf(row, now) {
  const at = row.withdrawn ? row.withdrawn.takeoff ?? row.withdrawn.readyAt : null;
  return !row.withdrawn ? [3, 0] : at === null ? [2, 0] : at >= now ? [0, at - now] : [1, now - at];
}

/** Ce que l'index dit des missions : taken, mission → les trigrammes affectés ; withdrawn, mission → sa dernière ligne retirée. */
function stateOf(index) {
  const taken = new Map(),
    withdrawn = new Map();
  for (const e of journalOf(index)) {
    if (e.role !== 'mission') continue;
    if (e.action !== 'assigned') {
      if (!withdrawn.has(e.mission)) withdrawn.set(e.mission, e);
    } else if (!taken.has(e.mission)) taken.set(e.mission, [e.pilot]);
    else if (!taken.get(e.mission).includes(e.pilot)) taken.get(e.mission).push(e.pilot);
  }
  return {
    taken,
    withdrawn
  };
}

/** Les missions à affecter (voir l'en-tête). */
export function unassignedOf(register, index, now = Date.now()) {
  if (!readable(index)) return null;
  const {
    taken,
    withdrawn
  } = stateOf(index);
  return registerRows(register).filter(r => !taken.has(r.id)).map(r => {
    const from = r.originIcao || '',
      to = r.destinationIcao || '';
    return {
      id: r.id,
      title: r.title,
      types: r.types.slice(0, TYPES_MAX).map(x => x.slice(0, 12)),
      from: from || to,
      to: from && to !== from ? to : '',
      withdrawn: withdrawn.get(r.id) || null
    };
  }).sort((a, b) => {
    const x = rankOf(a, now),
      y = rankOf(b, now);
    return x[0] - y[0] || x[1] - y[1] || a.id.localeCompare(b.id);
  });
}

/** Toutes les missions du registre, celles à affecter d'abord (voir l'en-tête). */
export function orderedMissions(register, index, now = Date.now()) {
  try {
    const free = unassignedOf(register, index, now) || [],
      first = new Set(free.map(r => r.id)),
      taken = readable(index) ? stateOf(index).taken : new Map(),
      rest = registerRows(register).filter(r => !first.has(r.id)).sort((a, b) => a.id.localeCompare(b.id));
    return [...free, ...rest].map(r => ({
      id: r.id,
      title: r.title,
      pilots: taken.get(r.id) || []
    }));
  } catch {
    return [];
  }
}

/** L'adresse du formulaire pour une mission de la liste (voir l'en-tête) : le contrat de Missions (assign.js askedOf). */
export function assignFormHref(m, now = Date.now(), slotAt = '') {
  const at = m.withdrawn?.takeoff ?? null,
    base = `#missions?open=${encodeURIComponent(m.id)}&assign=`;
  if (slotAt) return `${base}&at=${encodeURIComponent(slotAt)}`;
  return at !== null && at >= now ? `${base}&at=${encodeURIComponent(`${new Date(at).toISOString().slice(0, 19)}Z`)}` : base;
}
