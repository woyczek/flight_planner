// V3 data — le tableau de couverture par pays (SOG-0174, V3_SPECIFICATION § 10.44) : la lecture de base/coverage (aerodb, contrat écrit dans frame/aerodb/INTEGRATION.md) mise en lignes bornées et les valeurs des colonnes (le tri est le bloc commun frame/lib/sortlist.js, SOG-0498). Pur : ni page, ni lanceur, ni stockage ;
// tout ce que le lanceur répond est une entrée non fiable (identifiants de zone et de source en liste, nombres entiers bornés, booléens stricts).

import {
  profileIds
} from './sources_index.js';

/** Les colonnes du tableau après le pays (sept colonnes au plus à l'écran : le pays et ces six). */
export const COV_COLS = ['points', 'airways', 'airspaces', 'fir', 'procedures', 'ground'];
/** Les sources SANS profil que le contrat connaît (celles qui restent écrites dans les tables de base_sources.py) ; les sources à profil viennent de l'index généré (sources_index.js, SOG-0743) : un identifiant hors des deux est ignoré. */
export const COV_SOURCES = ['dfs', 'dircam', 'enaire', 'faa', 'faaclass', 'mora', 'nat', 'nats', 'navcan', 'openaip', 'sia', 'ukmil',
  'xplane'
];
/** Une source que le tableau de couverture connaît : une source écrite, ou une source à profil de l'index. */
export const isCovSource = id => COV_SOURCES.includes(id) || profileIds().includes(id);
const ZONE = /^[a-z0-9_-]{2,12}$/;
const CYCLE = /^\d{4}-\d{2}-\d{2}$/;
const KINDS = ['aerodromes', 'navaids', 'points', 'airways', 'airspaces', 'vrp', 'fir'];
const HAS = ['points', 'navaids', 'airways', 'airspaces', 'fir', 'procedures', 'ground'];
/** Pourquoi un pays a, ou n'a pas, de procédures (SOG-0615, valeurs fermées du lanceur) : lisible (il en détient), aucun lecteur, jamais vérifié ; '' pour un lanceur qui ne le dit pas. */
export const PROC_READERS = ['readable', 'none', 'unchecked'];
/** Un entier ≥ 0 borné à un milliard, 0 sinon (« 0 » veut dire « non » : le contrat n'a pas d'inconnu dans un compte). */
const int = v => Number.isInteger(v) && v >= 0 ? Math.min(v, 1e9) : 0;
/** Les identifiants de source d'un tableau du contrat : de la liste fermée, sans doublon, dix au plus. */
const sources = a => [...new Set(Array.isArray(a) ? a.filter(isCovSource) : [])].slice(0, 10);
/** La fin d'un travail base/coverage en lignes [{ zone, cycle, parser, counts, procedures, ground, declared, present, has }], dans l'ordre reçu, quatre-vingt-dix au plus ; null si ce n'est pas une réponse lisible (échec, refus, forme inattendue). */
export function coverageOf(final) {
  const r = final?.state === 'done' && final.result !== null && typeof final.result === 'object' ? final.result : null;
  if (!r || r.ok === false || r.zones === null || typeof r.zones !== 'object' || Array.isArray(r.zones)) return null;
  const rows = [];
  for (const [zone, z] of Object.entries(r.zones).slice(0, 90)) {
    if (!ZONE.test(zone) || z === null || typeof z !== 'object') continue;
    const counts = Object.fromEntries(KINDS.map(k => [k, int(z.counts?.[k])]));
    rows.push({
      zone,
      cycle: typeof z.cycle === 'string' && CYCLE.test(z.cycle) ? z.cycle : null,
      parser: Number.isInteger(z.parserVersion) && z.parserVersion >= 0 ? Math.min(z.parserVersion, 1e6) : null,
      counts,
      procedures: int(z.procedures),
      ground: int(z.ground),
      procReader: PROC_READERS.includes(z.procReader) ? z.procReader : '',
      procSources: (Array.isArray(z.procSources) ? z.procSources : []).filter(x => typeof x === 'string' && /^[a-z0-9-]{2,20}$/.test(x))
        .slice(0, 6), // d'où viennent ses procédures : [] sans (SOG-0264)
      declared: sources(z.sources?.declared),
      present: sources(z.sources?.present),
      has: Object.fromEntries(HAS.map(k => [k, z.has?.[k] === true]))
    });
  }
  return rows;
}
/** La valeur d'une colonne pour une ligne : le nombre d'enregistrements (0 : « non »). */
export function covValue(row, col) {
  return col === 'procedures' ? row.procedures : col === 'ground' ? row.ground : row.counts[col] ?? 0;
}
