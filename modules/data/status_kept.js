// V3 data — le dernier état par zone GARDÉ sur l'appareil (cache/data/status-last.json), lu à un seul endroit pour les deux écrans qui parlent de l'état d'une zone de la base : Données (status.js, au montage) et Carburant (zone_gap.js, « fichier du cycle absent — à reconstruire »)
// (SOG-0739 : deux règles pour un même mot — Carburant en gardait une provisoire, « cycles publiés < AIRAC en vigueur », et disait « à reconstruire » une zone que Données disait à jour). Un SEUL petit fichier : il n'importe que model_status.js (le calcul pur, sans import) ;
// aucun écran, aucun lanceur, aucun état de page — un écran qui n'est pas Données l'importe sans charger modules/data.
//
// API :
//   STATUS_LAST : le chemin du fichier (cache/data/status-last.json) ; STATUS_LAST_FRESH_MS : sous ce délai, l'état gardé n'est pas montré (le lanceur est chaud, sa réponse est à portée).
//   keptStatus(file, now, cycle) → null (fichier illisible, vide ou sans date : comme s'il n'existait pas) ou { status, at, key, shown } :
//     le même lecteur que la réponse du lanceur (M.lastStatusOf : entrée NON FIABLE, listes fermées, cent zones au plus), `key` : le texte des zones (la même lecture ne se réécrit pas), `shown` : Données MONTRE-t-il cet état ?
//     Non s'il est gardé depuis moins de STATUS_LAST_FRESH_MS (`now` − `at`), ou si le cycle AIRAC en vigueur (`cycle`, « AAAA-MM-JJ ») n'est plus celui de l'écriture : « à jour » d'hier ne l'est plus, le dire serait faux.
//   keptZoneState(kept, id) → l'état du lanceur d'une zone ('up-to-date' | 'stale' | 'never-built' | 'failed') d'un état MONTRÉ ; null sans état connu (pas de fichier, pas montré, zone absente du fichier) : alors on ne dit RIEN du cycle de la zone.

import {
  lastStatusOf,
  persistable
} from './model_status.js';

export const STATUS_LAST =
  'cache/data/status-last.json'; // { at, current, parserVersion, zones } : le dernier état par zone lu en entier (base/status), montré à l'ouverture tant que la lecture du lanceur n'a pas abouti (SOG-0511)
export const STATUS_LAST_FRESH_MS =
  12e4; // un état gardé depuis moins de deux minutes n'est pas montré : le lanceur est chaud, sa réponse est à portée (la lenteur est celle du premier rafraîchissement)

/** Le dernier état gardé, lu et jugé (voir l'en-tête) ; null pour un fichier illisible, vide ou sans date. */
export function keptStatus(file, now, cycle) {
  const last = lastStatusOf(file);
  if (!last) return null;
  const fresh = now - last.at < STATUS_LAST_FRESH_MS,
    moved = typeof cycle === 'string' && !!last.status.current && last.status.current !== cycle;
  return {
    status: last.status,
    at: last.at,
    key: persistable(last.status).key,
    shown: !fresh && !moved
  };
}
/** L'état d'une zone d'après un état gardé jugé par keptStatus ; null sans état montré ou sans cette zone. */
export function keptZoneState(kept, id) {
  const zones = kept?.shown ? kept.status?.zones : null;
  return zones && Object.hasOwn(zones, id) ? zones[id].state : null;
}
