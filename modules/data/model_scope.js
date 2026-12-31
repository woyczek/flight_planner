// V3 data — l'état de CE poste, type par type (SOG-0754, lot 2, la règle (A) de l'ergonome du 2 décembre 2026) : ce que le lanceur dit de chaque sorte, par État (`base/scope` : `kinds`), traduit
// en mots de l'écran, en nombres et en force de teinte. Fonctions PURES : rien n'est lu ni écrit ici (scope.js lit et garde), aucun texte traduit (texts.js : TX.sc).
//
// Les sortes mesurées sont CELLES QUE LE LANCEUR DIT (`scopeSorts` de base/status, le même tableau que `scope.sorts` de base/scope), jamais une liste écrite ici : `TYPE_OF` n'est que la table des sortes que
// l'écran sait nommer (le type de l'écran de chacune) ; une sorte inconnue de cette table est écartée. Leur NOMBRE fait tout le reste : le dénominateur du titre et de la fiche, les quarts de la force du vert, le
// compte et la phrase du « ? ». Les types sans sorte (VACH aujourd'hui) disent « non mesuré ». Une sorte a UN mot par État :
//   current  — lue, d'un cycle en vigueur (ou sans cycle à comparer)  → « à jour »
//   old      — lue d'un cycle plus ancien que celui en vigueur, ou lue en partie PAR LE POSTE (`partialBy: 'station'`) → « à refaire »
//   partial  — lue en partie (`partialBy` absent ou 'reader') → « partiel »
//   idle     — un lecteur existe, rien n'est lu sur ce poste → « à faire »
//   fallback — aucun lecteur, mais le poste tient un repli (X-Plane, openAIP…) → « repli » (+ la source si le lanceur la dit)
//   none     — ni lecteur ni repli : cellule vide, la sorte n'est pas « connue » de cet État
// « Présente » : current, old, partial, fallback (toutes sources confondues). « Connue » : tout sauf none.
// Le lanceur dit des NOMBRES, des codes et des identifiants de listes closes : tout le reste est écarté ici (jamais un chemin ni un nom de fichier).

/** Les sortes que l'écran sait nommer : le type de l'écran (model_readers.TYPES) que chacune fait. */
export const TYPE_OF = Object.freeze({
  airways: 'route',
  sid: 'sid',
  star: 'star',
  approach: 'app',
  vfr: 'vac',
  ground: 'ground',
  airspace: 'airspace',
  prd: 'prd'
});
/** Les sortes mesurées d'après la liste du lanceur (`scopeSorts`) : celles que l'écran sait nommer, dans son ordre à lui ; [] : le lanceur n'en dit pas (rien de la table n'est montré). */
export const measuredOf = list => Array.isArray(list) ? list.filter(s => typeof s === 'string' && Object.hasOwn(TYPE_OF, s)) : [];
/** La sorte mesurée d'un type de l'écran parmi `sorts` ; null : le type n'est pas mesuré par ce lanceur. */
export const sortOf = (type, sorts) => (sorts || []).find(k => TYPE_OF[k] === type) || null;
/** L'unité du nombre de chaque sorte (TX.unit) : des tronçons pour les voies, des terrains pour le reste. */
export const UNIT_OF = Object.freeze({
  airways: 'segment',
  sid: 'aerodrome',
  star: 'aerodrome',
  approach: 'aerodrome',
  vfr: 'aerodrome',
  ground: 'aerodrome',
  airspace: 'airspace',
  prd: 'prdZone'
});
const STATES = ['read', 'partial', 'reader-idle', 'none'];
const ZONE = /^[a-z0-9_-]{2,12}$/;
const DAY = /^20\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/;
const SOURCE = /^[a-z0-9-]{1,24}$/;
const MAX_ZONES = 120;
const MAX_N = 1e7;
const int = v => Number.isInteger(v) && v >= 0 ? Math.min(v, MAX_N) : null;
/** Une sorte telle que le lanceur la dit, réduite à ses champs fermés ; null si elle n'a pas d'état connu. */
export function kindOf(k) {
  if (!k || typeof k !== 'object' || !STATES.includes(k.state)) return null;
  return {
    state: k.state,
    held: int(k.held) ?? 0,
    cycle: typeof k.cycle === 'string' && DAY.test(k.cycle) ? k.cycle : null,
    fallback: typeof k.fallback === 'string' && SOURCE.test(k.fallback) ? k.fallback : '',
    partialBy: k.partialBy === 'station' ? 'station' : k.partialBy === 'reader' ? 'reader' : '',
    other: int(k.sorts?.other) ?? int(k.other) ??
      0 // les espaces et les zones : la part « autres » (`sorts.other`, comprise dans `held`) ; `other` : la forme gardée sur l'appareil
  };
}
/** La réponse de base/scope (le résultat du travail) en table { zone : { sorte : kind } } ; null si ce n'est pas une réponse. */
export function parseScope(result, sorts) {
  if (!sorts?.length || !result || typeof result !== 'object' || result.ok === false || !result.zones || typeof result.zones !== 'object' ||
    Array.isArray(
      result.zones)) return null;
  const out = {};
  for (const [zone, z] of Object.entries(result.zones).slice(0, MAX_ZONES)) {
    if (!ZONE.test(zone) || !z || typeof z !== 'object' || !z.kinds || typeof z.kinds !== 'object') continue;
    const row = {};
    for (const s of sorts) {
      const k = kindOf(z.kinds[s]);
      if (k) row[s] = k;
    }
    out[zone] = row;
  }
  return Object.keys(out).length ? out : null;
}
/** Les codes `newer` de base/scope (couche `airways`) que la fiche sait dire (frame/aerodb : `reading` est celui de la page, jamais celui du lanceur) ; tout autre est écarté. */
const NEWER = ['unknown', 'none-found', 'ead', 'by-hand', 'not-personal', 'asked'];
/** Ce que base/scope dit des voies d'UNE zone plus anciennes que le cycle en vigueur : { code, day } (`day` : « AAAA-MM-JJ » de `asked`, sinon null) ; null sans code connu, sans zone ou sans réponse. */
export function newerOf(result, zone) {
  const z = result && typeof result === 'object' && result.ok !== false && result.zones && typeof result.zones === 'object' && Object
    .hasOwn(result.zones, zone) ? result.zones[zone] : null,
    a = z?.layers && typeof z.layers === 'object' && z.layers.airways && typeof z.layers.airways === 'object' ? z.layers.airways : null,
    code = typeof a?.newer === 'string' && NEWER.includes(a.newer) ? a.newer : null,
    day = typeof a?.askedOn === 'string' && DAY.test(a.askedOn) ? a.askedOn : null;
  return code && (code !== 'asked' || day) ? {
    code,
    day: code === 'asked' ? day : null
  } : null;
}
/** Le mot et le nombre d'une sorte pour un État : { word, n, source } ; `current` : le cycle en vigueur (AAAA-MM-JJ) ou null. null : la sorte n'est pas mesurée pour cet État. */
export function wordOf(k, current = null) {
  if (!k) return null;
  const old = k.cycle && current && DAY.test(current) && k.cycle < current;
  if (k.state === 'read') return {
    word: old ? 'old' : 'current',
    n: k.held,
    other: k.other,
    source: ''
  };
  if (k.state === 'partial') return {
    word: k.partialBy === 'station' ? 'old' : 'partial',
    n: k.held,
    other: k.other,
    source: ''
  };
  if (k.state === 'reader-idle') return {
    word: 'idle',
    n: null,
    source: ''
  };
  return k.fallback ? {
    word: 'fallback',
    n: null,
    source: k.fallback
  } : {
    word: 'none',
    n: null,
    source: ''
  };
}
const PRESENT = ['current', 'old', 'partial', 'fallback'];
/** Le bilan d'un État sur les sortes mesurées `sorts` : { known, present, old, current, step (0 : pas de ligne ; 1 à 4 : la force = le QUART des sortes mesurées présentes : plafond(présentes × 4 / nombre), un État sans aucune prend le pas 1 ; à six : 1, 2-3, 4, 5-6 ; à huit : 1-2, 3-4, 5-6, 7-8), mixed (une partie à jour, une partie à refaire) }. */
export function summaryOf(row, current = null, sorts = []) {
  let known = 0,
    present = 0,
    old = 0,
    cur = 0;
  for (const s of sorts) {
    const w = wordOf(row?.[s], current)?.word;
    if (!w || w === 'none') continue;
    known++;
    if (PRESENT.includes(w)) present++;
    if (w === 'old') old++;
    if (w === 'current') cur++;
  }
  const step = row && sorts.length ? Math.max(1, Math.ceil(present * 4 / sorts.length)) :
    0; // la force dit COMBIEN de types sont là, jamais la part des connus : un État qui ne tient que le repli de ses voies n'est pas le plus foncé
  return {
    known,
    present,
    old,
    current: cur,
    step,
    mixed: old > 0 && cur > 0
  };
}
/** « {x} % des types mesurés sont sur ce poste » : les types PRÉSENTS sur les États `ids` que la table décrit, sur le nombre de sortes mesurées fois leur nombre ; { present, total, zones, pct }. */
export function percentOf(table, ids, current = null, sorts = []) {
  let present = 0,
    zones = 0;
  for (const id of ids) {
    if (!Object.hasOwn(table || {}, id)) continue;
    zones++;
    present += summaryOf(table[id], current, sorts).present;
  }
  const total = zones * sorts.length;
  return {
    present,
    total,
    zones,
    pct: total ? Math.round(100 * present / total) : 0
  };
}
/** Les types de l'écran que ce lanceur ne mesure pas (VACH aujourd'hui), dans l'ordre des familles. */
export const undescribedTypes = (types, sorts) => types.filter(t => !sortOf(t, sorts));

/** La clé d'un État pour le cache : le jour de construction que base/status dit (`builtAt`) ; un État jamais construit a la clé « - » (rien ne le date : il ne change que par une construction, qui lui donne un builtAt). */
export const keyOf = z => typeof z?.builtAt === 'string' && z.builtAt && z.builtAt.length <= 40 ? z.builtAt : '-';
/** La table à garder (cache/data/scope.json) : { at, zones : { zone : { builtAt, kinds } } } ; `status` : les zones de base/status (clé : leur builtAt, le jour de construction que le lanceur dit). Un État qui n'est plus
 *  dans base/status n'est pas gardé. */
export function persistable(table, statusZones, sorts, at = Date.now()) {
  const zones = {};
  for (const [id, row] of Object.entries(table || {})) {
    if (!Object.hasOwn(statusZones || {}, id)) continue;
    zones[id] = {
      builtAt: keyOf(statusZones[id]),
      kinds: row
    };
  }
  return {
    at,
    sorts: [...(sorts || [])],
    zones
  };
}
/** Ce que le document gardé donne encore : { table (les États dont le builtAt est celui de base/status), missing (les États de base/status à relire : changés ou absents du document) }. Les États qui ont disparu de
 *  base/status ne sont pas repris. Un document illisible ne donne rien. */
export function reuseOf(doc, statusZones, sorts) {
  const ids = Object.keys(statusZones || {}),
    table = {},
    missing = [];
  const same = Array.isArray(doc?.sorts) && doc.sorts.length === sorts?.length && doc.sorts.every((s, i) => s === sorts[
    i
  ]); // la liste des sortes du document n'est plus celle du lanceur : rien n'en est repris, la table est relue ENTIÈRE même si aucun builtAt n'a bougé
  const kept = same && doc.zones && typeof doc.zones === 'object' && !Array.isArray(doc.zones) ? doc.zones : {};
  for (const id of ids) {
    const e = Object.hasOwn(kept, id) ? kept[id] : null,
      b = keyOf(statusZones[id]);
    const row = e && typeof e === 'object' && e.builtAt === b && e.kinds && typeof e.kinds === 'object' ? parseScope({
      zones: {
        [id]: {
          kinds: e.kinds
        }
      }
    }, sorts)?.[id] : null;
    if (row) table[id] = row;
    else missing.push(id);
  }
  return {
    table,
    missing
  };
}
