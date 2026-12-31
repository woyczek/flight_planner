// modules/aircraft/registry_read.js — SOG-0341 : le registre français PUBLIÉ dans le dépôt des données (registry/fr_immat.json, écrit
// par le lanceur d'un poste à la reprise de l'export, AeroDB), lu par la page quand le lanceur du poste n'est pas là (le téléphone, le
// site publié). Le fichier vient d'un dépôt où tout pilote écrit : une ENTRÉE NON SÛRE (frame/aerodb/INTEGRATION.md) — la même
// reconstruction que le lanceur (tools/registry_fr.py rebuild) et la même recherche (lookup). Pur : ni page, ni stockage, ni réseau.
//
// API :
//   REG_PATH, REG_COLUMNS, REG_CREDIT, MODELS_PATH
//   rebuildRegistry(doc) → { rows: [[reg, maker, model, serial, base]], date } | null (un fichier d'une autre forme)
//   rebuildModels(doc, reb) → Map « constructeur\0modèle » → [codes OACI] | null : la table « modèle du registre → codes candidats » (lot 5a)
//   lookupRegistry(reb, { reg, type, prefix }, limit, models?) → { rows: [{ reg, maker, model, serial, base, codes? }], truncated }
//   normReg(s) : l'immatriculation sans tiret ni espace, en majuscules

/** Le fichier publié, sous le dépôt des données. */
export const REG_PATH = 'registry/fr_immat.json';
/** La table des modèles (tools/registry_models.py), à côté du registre. */
export const MODELS_PATH = 'registry/fr_models.json';
const MODELS_COLUMNS = ['CONSTRUCTEUR', 'MODELE', 'CODES'],
  MODELS_RULE = 1,
  MAX_MODELS = 60000,
  MAX_CODES = 7,
  CODE = /^[A-Z0-9]{2,4}$/;
/** Les cinq colonnes, dans cet ordre (la liste blanche de SOG-0270 : aucun nom de personne). */
export const REG_COLUMNS = ['IMMATRICULATION', 'CONSTRUCTEUR', 'MODELE', 'NUMERO_SERIE', 'AERODROME_ATTACHE'];
/** La source citée : un texte de la page, jamais celui du fichier. */
export const REG_CREDIT = 'Registre français des immatriculations, DGAC';
const MAX_ROWS = 300000,
  MAX_FIELD = 80,
  // k-anonymat (Sécurisation, 12/11) : un constructeur porté par moins de dix aéronefs est laissé vide (un constructeur amateur est une
  // personne) — recompté ici, on ne se fie pas à l'écrivain du fichier
  MIN_MAKER = 10,
  REG = /^(?:[A-Z0-9]{1,2}-[A-Z0-9]{2,6}|[A-Z0-9]{4,8})$/;

/** Une cellule nettoyée : sans caractère de commande ni marque de format (U+202E…), bornée à 80 signes. */
const clean = v => String(v).replace(/[\u0000-\u001f\u007f]|\p{Cf}/gu, '').trim().slice(0, MAX_FIELD);
/** L'immatriculation sans tiret ni espace, en majuscules. */
// Sécurisation, 30 déc. 2026 : une immatriculation lue de fleet.json (entrée non fiable) n'est jamais convertie si c'est un objet (un `toString`
// posé par un pilote du dépôt levait) : un texte ou un nombre, sinon ''.
export const normReg = s => (typeof s === 'string' || typeof s === 'number' ? String(s) : '').toUpperCase().replace(/[^A-Z0-9]/g, '');
/** Les champs d'un aéronef qui sont un texte ou un nombre (un texte, au plus un nombre écrit comme tel par un autre outil). */
const SCALARS = ['registration', 'type', 'variant', 'operator', 'base', 'tacticalNumber', 'location', 'locationAt', 'sheetId', 'state',
  'number',
  'name', 'airline'
];
/** Sécurisation, 30 déc. 2026 : la flotte telle que l'écran la LIT — un champ attendu texte ou nombre qui n'est ni l'un ni l'autre est écarté
 *  (jamais converti), les indicatifs ne gardent que des textes, un aéronef qui n'est pas un objet est passé. Une vue : les écritures
 *  relisent le fichier et gardent ce qu'elles ne savent pas lire (fleet.js upsert, retire). Le fichier tel quel s'il n'a pas de liste. */
export function fleetRead(file) {
  if (!file || typeof file !== 'object' || !Array.isArray(file.aircraft)) return file;
  return {
    ...file,
    aircraft: file.aircraft.filter(a => a && typeof a === 'object' && !Array.isArray(a)).map(a => {
      const o = {
        ...a
      };
      for (const k of SCALARS)
        if (o[k] !== undefined && o[k] !== null && typeof o[k] !== 'string' && typeof o[k] !== 'number') delete o[k];
      if ('callsigns' in o) o.callsigns = Array.isArray(o.callsigns) ? o.callsigns.filter(c => typeof c === 'string') : [];
      return o;
    })
  };
}

/** Le document publié reconstruit comme une entrée non sûre : ses propres champs `columns` (exactement les cinq noms) et `rows` (une
 *  liste de 300 000 lignes au plus) ; chaque ligne gardée a exactement cinq textes, nettoyés, une immatriculation de la forme attendue
 *  et un modèle ; le constructeur de moins de dix aéronefs vidé ; la date AAAA-MM-JJ ou ''. Toute autre clé est ignorée. null sinon. */
export function rebuildRegistry(doc) {
  if (!doc || typeof doc !== 'object' || Array.isArray(doc) || !Object.hasOwn(doc, 'columns') || !Object.hasOwn(doc, 'rows')) return null;
  const cols = doc.columns,
    list = doc.rows;
  if (!Array.isArray(cols) || cols.length !== REG_COLUMNS.length || cols.some((x, i) => x !== REG_COLUMNS[i])) return null;
  if (!Array.isArray(list) || list.length > MAX_ROWS) return null;
  const rows = [];
  for (const r of list) {
    if (!Array.isArray(r) || r.length !== REG_COLUMNS.length || !r.every(x => typeof x === 'string')) continue;
    const cells = r.map(clean);
    if (!REG.test(cells[0]) || !cells[2]) continue;
    rows.push(cells);
  }
  if (!rows.length) return null;
  const makers = new Map();
  for (const r of rows) {
    if (!makers.has(r[1])) makers.set(r[1], new Set());
    makers.get(r[1]).add(r[0]);
  }
  for (const r of rows)
    if (r[1] && makers.get(r[1]).size < MIN_MAKER) r[1] = '';
  const date = Object.hasOwn(doc, 'date') && typeof doc.date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(doc.date) ? doc.date : '';
  return {
    rows,
    date
  };
}

/** La table des modèles reconstruite comme une entrée non sûre, avec les mêmes contrôles que le lanceur à l'écriture (registry_models.rebuild) :
 *  exactement les trois colonnes, la règle 1, 60 000 lignes au plus ; chaque ligne gardée a deux textes nettoyés (un modèle non vide, un
 *  constructeur gardé par le registre `reb`, c'est-à-dire porté par dix aéronefs au moins, ou vide et alors un modèle porté par dix aéronefs
 *  au moins : la règle ne regarde que le début du modèle) et un à sept codes de la forme d'un désignateur ; un couple déjà vu est ignoré. null pour un fichier d'une autre forme (ou sans registre), jamais une exception. */
export function rebuildModels(doc, reb) {
  if (!reb?.rows || !doc || typeof doc !== 'object' || Array.isArray(doc) || !Object.hasOwn(doc, 'columns') || !Object.hasOwn(doc,
      'rows') || !Object.hasOwn(doc, 'rule')) return null;
  const cols = doc.columns,
    list = doc.rows;
  if (doc.rule !== MODELS_RULE || !Array.isArray(cols) || cols.length !== MODELS_COLUMNS.length || cols.some((x, i) => x !== MODELS_COLUMNS[
      i])) return null;
  if (!Array.isArray(list) || list.length > MAX_MODELS) return null;
  const kept = new Set(reb.rows.map(r => r[1]).filter(Boolean)),
    carried = new Map(),
    out = new Map();
  for (const r of reb.rows) carried.set(r[2], (carried.get(r[2]) || 0) + 1);
  for (const r of list) {
    if (!Array.isArray(r) || r.length !== 3 || typeof r[0] !== 'string' || typeof r[1] !== 'string' || !Array.isArray(r[2]) || !r[2]
      .length || r[2].length > MAX_CODES || !r[2].every(x => typeof x === 'string' && CODE.test(x))) continue;
    const maker = clean(r[0]),
      model = clean(r[1]),
      key = `${maker}\u0000${model}`;
    if (!model || maker && !kept.has(maker) || !maker && (carried.get(model) || 0) < MIN_MAKER || out.has(key)) continue;
    out.set(key, [...new Set(r[2])].sort());
  }
  return out;
}

/** Les lignes d'une immatriculation (avec ou sans tiret), ou d'un type (tous les mots dans constructeur + modèle : « cessna 172 »),
 *  `limit` au plus ; truncated : il y en avait davantage. La même recherche que le verbe aircraft/registry du lanceur. `prefix` (la
 *  complétion du champ commun, l'utilisateur, 31 déc. 2026) : les immatriculations qui COMMENCENT par `reg`, tiret retiré. */
export function lookupRegistry(reb, {
  reg = '',
  type = '',
  prefix = false
} = {}, limit = 50, models = null) {
  const out = [],
    want = reg ? normReg(reg) : '',
    words = String(type || '').toLowerCase().trim().split(/\s+/).filter(Boolean),
    n = Math.max(1, Math.min(200, Math.floor(+limit) || 50));
  if (!reb?.rows || (!want && !words.length)) return {
    rows: out,
    truncated: false
  };
  for (const r of reb.rows) {
    if (want && (prefix ? !normReg(r[0]).startsWith(want) : normReg(r[0]) !== want)) continue;
    if (words.length) {
      const hay = `${r[1]} ${r[2]}`.toLowerCase();
      if (!words.every(w => hay.includes(w))) continue;
    }
    if (out.length === n) return {
      rows: out,
      truncated: true
    };
    out.push({
      reg: r[0],
      maker: r[1],
      model: r[2],
      serial: r[3],
      base: r[4],
      ...(models?.has(`${r[1]}\u0000${r[2]}`) ? {
        codes: models.get(`${r[1]}\u0000${r[2]}`)
      } : {})
    });
  }
  return {
    rows: out,
    truncated: false
  };
}
