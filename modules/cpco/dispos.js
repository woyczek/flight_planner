// V3 cpco — « Mes disponibilités », le calcul pur (SOG-0826, lot L1 de la Coordination) : le fichier d'une semaine, sa relecture
// bornée, les catégories, les opérations qui rendent le document à écrire, les semaines ISO. Ni page, ni stockage, ni réseau ;
// rien ne lève.
//
// Le fichier : un par pilote et par semaine ISO, `disponibilites/<TRI>/<AAAA>-W<nn>.json`, la forme « schema 3 » de la V2 (shared/dispos.js
// saveWeek, shared/dispos_timeline.js toData) réduite à ce dont la V3 se sert :
//   { schema: 3, va?, pilot, week, tz: 'UTC', ranges: [{ start: 'AAAA-MM-JJTHH:MM', end, cat }], background, updated_at, by,
//     appareils?, simulateurs? }
//   · ranges : LA déclaration, à la minute, en UTC, fin exclue, une seule valeur par minute ;
//   · background : en V2 le fond posé (le groupe « indisponible »), une commodité d'édition que la V2 relit AVANT ranges ; la V3 le
//     récrit d'après ranges (les plages du groupe « indisponible ») : gardé tel quel, un fond périmé ferait revenir dans la V2 une
//     indisponibilité supprimée ici ;
//   · va, appareils, simulateurs : écrits par la V2 (« Mes appareils »), jamais montrés ici, gardés tels qu'ils sont lus quand ils sont
//     lisibles et bornés ; rien d'autre n'est gardé.
// Le fichier est écrit par TOUT pilote : la relecture (readWeek) le traite comme une entrée non fiable.
//
// API :
//   weekPath(tri, week)          → 'disponibilites/<TRI>/<AAAA>-W<nn>.json', ou null (trigramme ou semaine invalide ; jamais un chemin pris tel quel).
//   isoWeek(date)                → « 2026-W52 » d'un instant (ms, Date ou texte ISO), '' s'il est illisible.
//   weekStart(week)              → le lundi 00:00 UTC (ms) d'une semaine ISO, NaN si elle n'existe pas (2027-W53).
//   shiftWeek(week, n)           → la semaine décalée de n semaines, '' si week est invalide.
//   minuteOf(text) / textOf(ms)  → « AAAA-MM-JJTHH:MM » ↔ ms (à la minute ; illisible : NaN / '').
//   GROUPS, DEFAULT_CATEGORIES   → les quatre groupes et les quinze catégories de la V2 (libellés [fr, en, de, es], thèmes ouverts, codes ODV).
//   categoriesOf(config)         → la liste des catégories : celle de config/disponibilites.json, assainie et bornée, sinon les quinze.
//   shortLabel(cat, lang)        → le mot court d'une catégorie (« Pour tout », « Vol hors cie »), sinon son libellé entier.
//   opensMission(cat)            → une plage de cette catégorie ouvre-t-elle un thème de mission (la règle de « libre ») ?
//   readWeek(doc, { tri, week, cats, mine }) → { pilot, week, ranges, keep, dropped } ou null (document absent, d'un autre pilote, d'une autre semaine).
//                                  Le MOTIF d'une indisponibilité (« Congés »…) n'est rendu qu'avec mine: true, « Mes disponibilités » de son
//                                  auteur ; tout autre lecteur reçoit la catégorie sans motif (NO_REASON), même devant un ancien fichier.
//   splitReasons(doc, ctx)       → { shared, reasons } : le document que tous lisent (aucun motif) et celui de l'appareil (les motifs), ou null.
//   joinReasons(doc, reasons, ctx) → la semaine de l'auteur, ses motifs remis (doc et reasons lus, non fiables).
//   reasonsPath(tri, week)       → 'device/availability/<TRI>/<semaine>.json', ou null.
//   unreadablePath(tri, week)    → 'device/availability/<TRI>/<semaine>.unreadable.json', ou null.
//   layRanges(doc, ctx, ranges)  → LA règle d'une plage posée (feuille et frise) : { doc, placed, joined, over, made, was }, ou null.
//   spillOf(range, week)         → la part d'une plage après la fin de la semaine (dimanche minuit passé), ou null.
//   addRange(doc, ctx, range), removeRange(doc, ctx, range), copyPrevious(prevDoc, ctx, doc), putBack(doc, ctx, ranges),
//   takeBack(doc, ctx, ranges), giveBack(doc, ctx, { made, was }) → le document à écrire, ou null (rien de valable à écrire) ; ctx = { tri, week, now, cats? }. Une plage y est
//                                  reconnue par ses heures et sa catégorie, jamais par son rang ; l'écriture : gesture.js.
//   previousRanges(prevDoc, ctx) → les plages que copyPrevious pose ({ start, end, cat }), [] s'il n'y en a pas.
//   daysOf(model)                → les sept jours de la semaine et ce que chacun montre ({ index, kind, start, end, cat }).
//   mostUsed(models, cats, n)    → les identifiants des n catégories les plus employées dans ces semaines (par nombre de plages).
import {
  own,
  has,
  plain,
  clean
} from '../../frame/lib/untrusted.js';
import {
  triOf
} from '../../frame/lib/mission.js'; // le trigramme d'un pilote : LA règle de la V3 (trois capitales), celle de modules/missions/drawers.js

const MIN = 6e4,
  DAY = 864e5,
  WEEK = 7 * DAY;
/** Plages relues au plus dans un fichier (au-delà : ignorées). */
export const MAX_RANGES = 200;
/** Catégories lues au plus dans config/disponibilites.json. */
const MAX_CATS = 40;
const WEEK_RX = /^(\d{4})-W(\d{2})$/,
  MINUTE_RX = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})$/;
const two = n => String(n).padStart(2, '0');

// ---------------------------------------------------------------- semaines ISO (aucune dans le cadre : frame/lib, stats et flightlog n'en ont pas)

/** Le lundi 00:00 UTC (ms) de la semaine d'un instant (ms). */
function mondayOf(ms) {
  const d = new Date(ms);
  return Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()) - (d.getUTCDay() + 6) % 7 * DAY;
}

/** Un instant lu (ms, Date ou texte ISO), NaN sinon. */
function msOf(date) {
  if (date instanceof Date) return date.getTime();
  if (typeof date === 'number') return Number.isFinite(date) ? date : NaN;
  if (typeof date === 'string' && date) return Date.parse(date);
  return NaN;
}

/** La semaine ISO d'un instant, « AAAA-Wnn » : la semaine de son jeudi, dans l'année de ce jeudi ; '' pour un instant illisible. */
export function isoWeek(date) {
  const ms = msOf(date);
  if (!Number.isFinite(ms)) return '';
  const thu = mondayOf(ms) + 3 * DAY,
    y = new Date(thu).getUTCFullYear();
  if (y < 1000 || y > 9999) return '';
  const n = 1 + Math.floor((thu - mondayOf(Date.UTC(y, 0, 4))) / WEEK);
  return `${y}-W${two(n)}`;
}

/** Le lundi 00:00 UTC (ms) d'une semaine « AAAA-Wnn » qui existe ; NaN sinon (forme fausse, semaine 00, 2027-W53). */
export function weekStart(week) {
  const m = typeof week === 'string' ? WEEK_RX.exec(week) : null;
  if (!m || +m[2] < 1) return NaN;
  const ms = mondayOf(Date.UTC(+m[1], 0, 4)) + (+m[2] - 1) * WEEK;
  return isoWeek(ms) === week ? ms : NaN;
}

/** La semaine décalée de n semaines (n entier), '' si week n'existe pas. */
export function shiftWeek(week, n) {
  const s = weekStart(week);
  return Number.isFinite(s) && Number.isInteger(n) ? isoWeek(s + n * WEEK) : '';
}

/** « AAAA-MM-JJTHH:MM » (UTC, à la minute) → ms ; NaN pour toute autre forme ou une date qui n'existe pas (31 février, 24:00). */
export function minuteOf(text) {
  const m = typeof text === 'string' ? MINUTE_RX.exec(text) : null;
  if (!m) return NaN;
  const ms = Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]);
  return textOf(ms) === text ? ms : NaN;
}

/** ms → « AAAA-MM-JJTHH:MM » (UTC) ; '' pour un instant illisible. */
export function textOf(ms) {
  if (!Number.isFinite(ms)) return '';
  const d = new Date(ms);
  return Number.isFinite(d.getTime()) ? d.toISOString().slice(0, 16) : '';
}

/** Le chemin du fichier de ce pilote pour cette semaine, ou null (voir l'en-tête). */
export function weekPath(tri, week) {
  const t = triOf(tri);
  return t && Number.isFinite(weekStart(week)) ? `disponibilites/${t}/${week}.json` : null;
}

/** Le document de CET appareil qui garde les motifs de cette semaine, ou null : jamais synchronisé (politique « cache » de meta.js), hors
 *  de la sauvegarde de l'appareil (frame/store/frame_data.js). */
export function reasonsPath(tri, week) {
  return weekPath(tri, week)?.replace(/^disponibilites\//, 'device/availability/') ?? null;
}

/** Le document de CET appareil qui garde le dernier texte illisible de cette semaine, avant « Recommencer cette semaine à vide » (gesture.js), ou
 *  null : à côté des motifs, donc jamais synchronisé ni dans la sauvegarde. */
export function unreadablePath(tri, week) {
  return reasonsPath(tri, week)?.replace(/\.json$/, '.unreadable.json') ?? null;
}

// ---------------------------------------------------------------- catégories (shared/dispos.js DEFAULT de la V2, ses valeurs par défaut)

/** Les quatre groupes, dans l'ordre de la suite ; la couleur est un jeton du design par groupe, jamais une couleur d'un fichier. */
export const GROUPS = Object.freeze([{
  id: 'dispo',
  label: ['Disponible', 'Available', 'Verfügbar', 'Disponible'],
  color: 'var(--sog-ok)'
}, {
  id: 'exercice',
  label: ['Exercice', 'Exercise', 'Übung', 'Ejercicio'],
  color: 'var(--sog-accent)'
}, {
  id: 'occupe',
  label: ['Occupé', 'Busy', 'Beschäftigt', 'Ocupado'],
  color: 'var(--sog-warn)'
}, {
  id: 'indispo',
  label: ['Indisponible', 'Unavailable', 'Nicht verfügbar', 'No disponible'],
  color: 'var(--sog-muted)'
}].map(g => Object.freeze(g)));
const GROUP_IDS = GROUPS.map(g => g.id);

/** Les quinze catégories de la V2 : groupe, type, libellé [fr, en, de, es] (« {SOG} » de la V2 retiré : la V3 sert plusieurs compagnies),
 *  libellé court [fr, en, de, es] (une liste fermée, écrite mot à mot dans chaque langue : jamais une coupe mécanique ; 14 signes au
 *  plus, SHORT_MAX — c'est la liste qui garantit qu'il tient sur une ligne de la semaine à 1280, pas le style ; une case étroite
 *  le montre, le libellé entier reste dans le volet et en `title`), thèmes ouverts (le lot 3 les
 *  lira : « all », « none », « domain:<d> », « prefs:<d> » ou une liste de thèmes), codes du classeur ODV. */
/** La longueur d'un mot court de la liste, au plus (signes) : il tient sur UNE ligne d'une case de la semaine à 1280. */
export const SHORT_MAX = 14;

export const DEFAULT_CATEGORIES = Object.freeze([
  ['tout', 'dispo', 'dispo', ['Disponible pour tout', 'Available for everything', 'Für alles verfügbar', 'Disponible para todo'],
    ['Pour tout', 'Everything', 'Für alles', 'Para todo'], 'all',
    ['O']
  ],
  ['secu', 'dispo', 'dispo', ['Disponible sécurité civile', 'Available civil security', 'Verfügbar Zivilschutz',
      'Disponible seguridad civil'
    ],
    ['Sécu. civile', 'Civil sec.', 'Zivilschutz', 'Seg. civil'],
    'domain:secu', ['SC']
  ],
  ['defense', 'dispo', 'dispo', ['Disponible défense', 'Available defence', 'Verfügbar Verteidigung', 'Disponible defensa'],
    ['Défense', 'Defence', 'Verteidigung', 'Defensa'],
    'domain:defense', []
  ],
  ['secu_perso', 'dispo', 'dispo', ['Sécurité civile personnalisée', 'Custom civil security', 'Zivilschutz nach Wahl',
      'Seguridad civil personalizada'
    ],
    ['Sécu. perso.', 'Civil (custom)', 'Zivil (Wahl)', 'Civil (pers.)'], 'prefs:secu', []
  ],
  ['defense_perso', 'dispo', 'dispo', ['Défense personnalisée', 'Custom defence', 'Verteidigung nach Wahl', 'Defensa personalizada'],
    ['Défense perso.', 'Defence custom', 'Militär (Wahl)', 'Defensa pers.'],
    'prefs:defense', ['C', 'T', 'N']
  ],
  ['exercice_vol', 'exercice', 'dispo', ['Vol en exercice', 'Exercise flight', 'Übungsflug', 'Vuelo en ejercicio'],
    ['Vol exercice', 'Ex. flight', 'Übungsflug', 'Vuelo ejerc.'],
    ['EXERCICE'],
    ['S']
  ],
  ['exercice_ctrl', 'exercice', 'atc', ['Contrôle en exercice', 'Exercise control', 'Lotsendienst in der Übung',
      'Control en ejercicio'
    ],
    ['Ctrl exercice', 'Ex. control', 'Übungslotse', 'Control ejerc.'],
    ['CONTROLE'],
    ['AM']
  ],
  ['vol_hors', 'occupe', 'occupe', ['Vol hors compagnie (IVAO / VATSIM)', 'Flight outside the airline (IVAO / VATSIM)',
      'Flug außerhalb der Gesellschaft (IVAO / VATSIM)',
      'Vuelo fuera de la compañía (IVAO / VATSIM)'
    ],
    ['Vol hors cie', 'Ext. flight', 'Flug extern', 'Vuelo externo'], 'none', ['G']
  ],
  ['dcs', 'occupe', 'occupe', ['DCS', 'DCS', 'DCS', 'DCS'],
    ['DCS', 'DCS', 'DCS', 'DCS'], 'none', ['DC']
  ],
  ['sol', 'occupe', 'occupe', ['Disponible au sol seulement', 'Available on the ground only', 'Nur am Boden verfügbar',
      'Disponible solo en tierra'
    ],
    ['Sol seulement', 'Ground only', 'Nur Boden', 'Solo tierra'], 'none', []
  ],
  ['ctrl_hors', 'occupe', 'atc', ['Contrôle hors compagnie (IVAO / VATSIM)', 'Control outside the airline (IVAO / VATSIM)',
      'Lotsendienst außerhalb der Gesellschaft (IVAO / VATSIM)',
      'Control fuera de la compañía (IVAO / VATSIM)'
    ],
    ['Ctrl hors cie', 'Ext. control', 'Lotse extern', 'Control ext.'], 'none', ['AT']
  ],
  ['indispo', 'indispo', 'indispo', ['Indisponible', 'Unavailable', 'Nicht verfügbar', 'No disponible'],
    ['Indisponible', 'Unavailable', 'Verhindert', 'No disponible'], 'none', ['IN']
  ],
  ['conges', 'indispo', 'indispo', ['Congés', 'Holidays', 'Urlaub', 'Vacaciones'],
    ['Congés', 'Holidays', 'Urlaub', 'Vacaciones'], 'none', ['V']
  ],
  ['recup', 'indispo', 'indispo', ['Récupération', 'Time off', 'Ausgleich', 'Descanso'],
    ['Récupération', 'Time off', 'Ausgleich', 'Descanso'], 'none', ['Q']
  ],
  ['irl', 'indispo', 'indispo', ['Activité réelle', 'Real-life activity', 'Termin im echten Leben', 'Actividad real'],
    ['Activ. réelle', 'Real life', 'Privat', 'Vida real'], 'none', ['IR']
  ]
].map(([id, group, type, label, short, open, odv]) => Object.freeze({
  id,
  group,
  type,
  label: Object.freeze(label),
  short: Object.freeze(short),
  open: Array.isArray(open) ? Object.freeze(open) : open,
  odv: Object.freeze(odv),
  retired: false
})));

/** La catégorie « Indisponible » sans motif : la seule du groupe « indispo » que porte le fichier lu par tous. */
export const NO_REASON = 'indispo';

const CAT_ID = /^[a-z][a-z0-9_]{0,31}$/,
  THEME = /^[A-Z][A-Z0-9_]{1,15}$/,
  ODV = /^[A-Z]{1,3}$/,
  TYPES = ['dispo', 'atc', 'occupe', 'indispo'];

/** Un libellé [fr, en, de, es] relu d'un fichier : quatre textes nettoyés, coupés à 80 signes, « {SOG} » retiré ; une langue absente
 *  prend le français ; null sans français lisible. */
function labelOf(v) {
  const row = Array.isArray(v) ? v.slice(0, 4) : typeof v === 'string' ? [v] : [];
  const txt = x => typeof x === 'string' ? clean(x).replace(/\s*\{SOG\}\s*/g, ' ').trim().slice(0, 80) : '';
  const fr = txt(row[0]);
  return fr ? [fr, txt(row[1]) || fr, txt(row[2]) || fr, txt(row[3]) || fr] : null;
}

/** Les thèmes ouverts relus : un des mots connus, une liste de thèmes (20 au plus), sinon « none ». */
function openOf(v) {
  if (v === 'all' || v === 'none') return v;
  if (typeof v === 'string' && /^(domain|prefs):[a-z][a-z0-9_]{0,31}$/.test(v)) return v;
  if (Array.isArray(v)) return Object.freeze(v.slice(0, 20).filter(x => typeof x === 'string' && THEME.test(x)));
  return 'none';
}

/** Une catégorie de config/disponibilites.json, assainie (clés par own, valeurs bornées ; jamais de couleur), ou null. */
function categoryOf(c) {
  const id = own(c, 'id'),
    group = own(c, 'groupe') ?? own(c, 'group'),
    label = labelOf(own(c, 'label'));
  if (typeof id !== 'string' || !CAT_ID.test(id) || !GROUP_IDS.includes(group) || !label) return null;
  const type = own(c, 'type'),
    odv = own(c, 'odv');
  return Object.freeze({
    id,
    group,
    type: TYPES.includes(type) ? type : group === 'indispo' ? 'indispo' : group === 'occupe' ? 'occupe' : 'dispo',
    label: Object.freeze(label),
    short: Object.freeze(labelOf(own(c, 'short')) || label), // relu comme le libellé ; absent : le libellé entier
    open: openOf(own(c, 'ouverts') ?? own(c, 'open')),
    odv: Object.freeze(Array.isArray(odv) ? odv.slice(0, 10).filter(x => typeof x === 'string' && ODV.test(x)) : []),
    retired: own(c, 'retiree') === true || own(c, 'retired') === true
  });
}

/** Les catégories de la compagnie : celles de config/disponibilites.json quand il en donne au moins une lisible (40 au plus, une par
 *  identifiant, la première gardée), sinon les quinze par défaut. */
export function categoriesOf(config) {
  const list = own(config, 'categories');
  if (!Array.isArray(list)) return DEFAULT_CATEGORIES;
  const out = [],
    seen = new Set();
  for (const c of list.slice(0, MAX_CATS)) {
    const k = categoryOf(c);
    if (k && !seen.has(k.id)) {
      seen.add(k.id);
      out.push(k);
    }
  }
  return out.length ? Object.freeze(withNoReason(out)) : DEFAULT_CATEGORIES;
}

/** La liste avec sa catégorie sans motif, toujours proposée et du groupe Indisponible : celle de la compagnie, sinon celle d'ici. */
function withNoReason(list) {
  const c = list.find(x => x.id === NO_REASON);
  if (c?.group === 'indispo') return list.map(x => x === c && c.retired ? Object.freeze({
    ...c,
    retired: false
  }) : x);
  return [...list.filter(x => x !== c), DEFAULT_CATEGORIES.find(x => x.id === NO_REASON)];
}

/** La catégorie d'un identifiant dans une liste, ou null. */
export const catById = (cats, id) => (cats || DEFAULT_CATEGORIES).find(c => c.id === id) || null;

/** Cette catégorie dit-elle le MOTIF d'une indisponibilité ? La règle est le groupe, jamais une liste de mots : un motif ajouté par la
 *  compagnie (« Maladie ») en est un. */
const isReason = (cats, id) => id !== NO_REASON && catById(cats, id)?.group === 'indispo';

/** Le groupe d'un identifiant, ou null. */
export const groupById = id => GROUPS.find(g => g.id === id) || null;

/** Le mot court d'une catégorie dans la langue lang ('fr', 'en', 'de', 'es' ou son indice) : son champ `short` (la liste fermée de
 *  DEFAULT_CATEGORIES, ou celui de config/disponibilites.json), sinon son libellé entier — jamais une coupe ; '' sans catégorie. */
export function shortLabel(cat, lang = 0) {
  const i = typeof lang === 'number' ? lang : Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(lang)),
    pick = row => Array.isArray(row) ? row[i] || row[0] || '' : '';
  return String(pick(cat?.short) || pick(cat?.label));
}

/** Une plage de cette catégorie ouvre-t-elle un thème de mission ? Vrai quand ses thèmes ouverts (`open` : « all », « domain:… »,
 *  « prefs:… », une liste de thèmes) ne sont ni « none » ni vides. C'est la règle de « libre » de la semaine du centre : au moins une
 *  plage d'une telle catégorie, et aucune mission ce jour-là (jour UTC). */
export function opensMission(cat) {
  const o = cat?.open;
  return Array.isArray(o) ? o.length > 0 : typeof o === 'string' && o !== '' && o !== 'none';
}

// ---------------------------------------------------------------- relecture bornée

/** Un texte court relu (une valeur de `va`) : nettoyé, 16 signes au plus, ou undefined. */
function shortText(v) {
  const s = typeof v === 'string' ? clean(v) : '';
  return s && s.length <= 16 ? s : undefined;
}

/** Une valeur JSON relue (appareils, simulateurs) : une copie bornée — textes de 60 signes, listes de 100, objets de 50 clés propres
 *  (jamais __proto__, constructor ni prototype), trois niveaux ; undefined dès qu'une partie dépasse ces bornes (la valeur entière
 *  n'est pas gardée plutôt que gardée en partie). */
function boundedJson(v, depth = 0) {
  if (typeof v === 'string') return v.length <= 60 ? v : undefined;
  if (typeof v === 'number') return Number.isFinite(v) ? v : undefined;
  if (typeof v === 'boolean' || v === null) return v;
  if (depth >= 3) return undefined;
  if (Array.isArray(v)) {
    if (v.length > 100) return undefined;
    const out = v.map(x => boundedJson(x, depth + 1));
    return out.includes(undefined) ? undefined : out;
  }
  if (!plain(v)) return undefined;
  const keys = Object.keys(v);
  if (keys.length > 50) return undefined;
  const out = {};
  for (const k of keys) {
    if (k === '__proto__' || k === 'constructor' || k === 'prototype' || k.length > 40) return undefined;
    const x = boundedJson(own(v, k), depth + 1);
    if (x === undefined) return undefined;
    out[k] = x;
  }
  return out;
}

/** Les champs gardés sans être montrés (va, appareils, simulateurs), lus et bornés ; un champ illisible n'est pas gardé. */
function keepOf(doc) {
  const keep = {},
    va = shortText(own(doc, 'va')),
    // « appareils » est le NOM D'UN CHAMP écrit par la V2 (« Mes appareils »), pas un mot d'écran : il ne se renomme pas. has() vérifie
    // la clé PROPRE d'un objet simple, puis l'accès par point la lit — la forme de clé de données que I88 admet (SOG-0912).
    app = has(doc, 'appareils') ? doc.appareils : undefined,
    sims = own(doc, 'simulateurs');
  if (va) keep.va = va;
  if (plain(app)) {
    const x = boundedJson(app);
    if (x !== undefined) keep.appareils = x;
  }
  if (Array.isArray(sims)) {
    const x = boundedJson(sims);
    if (x !== undefined) keep.simulateurs = x;
  }
  return keep;
}

/** Pose une plage { s, e, cat } (ms) sur une liste sans chevauchement : la nouvelle l'emporte sur ce qu'elle recouvre (une valeur par
 *  minute, la règle de la V2) ; une plage recouverte en partie est coupée, en deux si besoin. */
function paint(list, r) {
  const out = [];
  for (const x of list) {
    if (x.e <= r.s || x.s >= r.e) out.push(x);
    else {
      if (x.s < r.s) out.push({
        ...x,
        e: r.s
      });
      if (x.e > r.e) out.push({
        ...x,
        s: r.e
      });
    }
  }
  out.push(r);
  return out.sort((a, b) => a.s - b.s || a.e - b.e);
}

/** Les morceaux de `list` que [s, e[ recouvre, chacun borné à [s, e[. */
function covered(list, s, e) {
  return list.filter(x => x.e > s && x.s < e).map(x => ({
    ...x,
    s: Math.max(x.s, s),
    e: Math.min(x.e, e)
  }));
}

/** Une plage du modèle dite en texte ({ start, end, cat }). */
const rangeText = r => ({
  start: textOf(r.s),
  end: textOf(r.e),
  cat: r.cat
});

/** La relecture BORNÉE et non fiable d'un fichier de semaine (voir l'en-tête) : { pilot, week, ranges (triées, sans chevauchement),
 *  keep (les champs gardés), dropped (les plages écartées) }, ou null — document absent ou illisible, d'un autre pilote ou d'une autre
 *  semaine, trigramme ou semaine demandés invalides. Une plage valable : un objet, start < end, les deux à la minute et dans la semaine
 *  (lundi 00:00 UTC → lundi suivant 00:00), une catégorie de la liste. mine : la lecture de l'auteur, motifs compris ; sinon une
 *  indisponibilité est rendue sans motif (NO_REASON). Ne lève jamais. */
export function readWeek(doc, {
  tri,
  week,
  cats,
  mine
} = {}) {
  try {
    const me = triOf(tri),
      mon = weekStart(week);
    if (!me || !Number.isFinite(mon) || !plain(doc)) return null;
    const pilot = own(doc, 'pilot');
    if (typeof pilot !== 'string' || triOf(pilot) !== me || own(doc, 'week') !== week) return null;
    const list = own(doc, 'ranges'),
      known = new Set((cats || DEFAULT_CATEGORIES).map(c => c.id)),
      rows = Array.isArray(list) ? list.slice(0, MAX_RANGES) : [];
    let out = [],
      dropped = Array.isArray(list) ? Math.max(0, list.length - MAX_RANGES) : 0;
    for (const r of rows) {
      const s = minuteOf(own(r, 'start')),
        e = minuteOf(own(r, 'end')),
        cat = own(r, 'cat');
      if (!(s < e) || s < mon || e > mon + WEEK || typeof cat !== 'string' || !known.has(cat)) {
        dropped++;
        continue;
      }
      out = paint(out, {
        s,
        e,
        cat: mine !== true && isReason(cats, cat) ? NO_REASON : cat
      }); // dans l'ordre du fichier : la plus récente l'emporte sur la minute disputée
    }
    return {
      pilot: me,
      week,
      ranges: out.map(rangeText),
      keep: keepOf(doc),
      dropped
    };
  } catch {
    return null;
  }
}

// ---------------------------------------------------------------- les opérations (le document à écrire)

/** Le modèle d'une semaine pour une opération : le fichier relu, sinon une semaine vide de ce pilote ; null si ctx est invalide. */
function modelOf(doc, ctx) {
  const tri = triOf(ctx?.tri),
    week = ctx?.week;
  if (!tri || !Number.isFinite(weekStart(week))) return null;
  return readWeek(doc, {
    tri,
    week,
    cats: ctx.cats,
    mine: true
  }) || {
    pilot: tri,
    week,
    ranges: [],
    keep: {},
    dropped: 0
  };
}

/** Les plages d'un modèle en ms ({ s, e, cat }). */
const msRanges = m => m.ranges.map(r => ({
  s: minuteOf(r.start),
  e: minuteOf(r.end),
  cat: r.cat
}));

/** L'instant de l'écriture, en texte ISO : ctx.now (ms, Date ou texte), sinon maintenant. */
function stampOf(now) {
  const ms = msOf(now);
  return new Date(Number.isFinite(ms) ? ms : Date.now()).toISOString();
}

/** Le document de l'auteur, motifs compris (splitReasons les ôte avant d'écrire) : la forme schema 3 (l'ordre des clés de la V2), `background` refait d'après ranges, les champs gardés. */
function build(model, ranges, ctx) {
  const cats = ctx.cats || DEFAULT_CATEGORIES,
    bg = ranges.filter(r => catById(cats, r.cat)?.group === 'indispo'),
    k = model.keep || {};
  return {
    schema: 3,
    ...(k.va ? {
      va: k.va
    } : {}),
    pilot: model.pilot,
    week: model.week,
    tz: 'UTC',
    ranges: ranges.map(rangeText),
    background: bg.map(rangeText),
    updated_at: stampOf(ctx.now),
    by: model.pilot,
    ...(k.appareils !== undefined ? {
      appareils: k.appareils
    } : {}),
    ...(k.simulateurs !== undefined ? {
      simulateurs: k.simulateurs
    } : {})
  };
}

/** Une plage demandée ({ start, end, cat } en texte « AAAA-MM-JJTHH:MM ») bornée à la semaine de ctx : { s, e, cat } (ms) ou null
 *  (forme fausse, catégorie inconnue, rien dans la semaine). */
function clipped(range, ctx) {
  const mon = weekStart(ctx?.week),
    s = minuteOf(own(range, 'start')),
    e = minuteOf(own(range, 'end')),
    cat = own(range, 'cat');
  if (!Number.isFinite(mon) || !(s < e) || typeof cat !== 'string' || !catById(ctx.cats, cat)) return null;
  const a = Math.max(s, mon),
    b = Math.min(e, mon + WEEK);
  return a < b ? {
    s: a,
    e: b,
    cat
  } : null;
}

/** La part d'une plage après la fin de la semaine `week` ({ start, end, cat } en texte), ou null : une plage qui finit après dimanche
 *  minuit est coupée à lundi 00:00Z et sa suite s'écrit dans la semaine suivante, comme la V2 (une semaine = un fichier). */
export function spillOf(range, week) {
  const mon = weekStart(week),
    s = minuteOf(own(range, 'start')),
    e = minuteOf(own(range, 'end'));
  if (!Number.isFinite(mon) || !(s < e) || e <= mon + WEEK) return null;
  return {
    start: textOf(Math.max(s, mon + WEEK)),
    end: textOf(e),
    cat: own(range, 'cat')
  };
}

/** Deux plages (ms) sont-elles la même ? */
const same = (x, y) => x.s === y.s && x.e === y.e && x.cat === y.cat;

/** r agrandie de toutes les plages de MÊME catégorie qu'elle recouvre ou touche (l'ergonome, 01/01/2027). Deux motifs d'indisponibilité sont deux
 *  catégories : ils ne se réunissent pas. Une plage réunie ne dépasse pas une journée : la feuille, qui dit un jour, de et à, ne saurait plus la
 *  montrer ; deux « journée » qui se suivent restent donc deux plages. */
function grown(list, r) {
  let out = r;
  for (;;) {
    const s0 = out,
      y = list.find(x => x.cat === s0.cat && x.e >= s0.s && x.s <= s0.e && (x.s < s0.s || x.e > s0.e) && Math.max(x.e, s0.e) - Math.min(x.s,
        s0.s) <= DAY);
    if (!y) return out;
    out = {
      ...s0,
      s: Math.min(s0.s, y.s),
      e: Math.max(s0.e, y.e)
    };
  }
}

/** LA règle d'une plage posée, la même pour la feuille et pour la frise. Posées l'une après l'autre sur la semaine, bornées à elle : une plage de
 *  même catégorie qui recouvre ou touche est réunie (grown) ; le reste de ce qu'elle recouvre est remplacé (paint). Rend { doc, placed, joined,
 *  over, made, was }, ou null (ctx invalide) :
 *    doc    : le document à écrire (la semaine telle quelle si rien n'est valable) ;
 *    placed : les plages posées, telles qu'elles sont finalement (réunies) ;
 *    joined : [{ with: [les plages d'avant], into: la plage réunie }] ;  over : les morceaux d'avant qui disparaissent ;
 *    made, was : ce que le geste a fait et défait dans la semaine, pour giveBack (« Annuler »). */
export function layRanges(doc, ctx, ranges) {
  const m = modelOf(doc, ctx);
  if (!m) return null;
  const before = msRanges(m),
    asked = clippedAll(ranges, ctx);
  let list = before;
  for (const r of asked) list = paint(list, grown(list, r));
  const placed = list.filter(x => asked.some(r => r.cat === x.cat && x.s < r.e && x.e > r.s)),
    into = x => placed.find(p => p.cat === x.cat && x.s >= p.s && x.e <= p.e),
    joined = placed.map(p => ({
      into: rangeText(p),
      with: before.filter(x => into(x) === p).map(rangeText)
    })).filter(j => j.with.length),
    over = before.filter(x => !into(x)).flatMap(x => placed.flatMap(p => covered([x], p.s, p.e)));
  return {
    doc: build(m, list, ctx),
    placed: placed.map(rangeText),
    joined,
    over: over.map(rangeText),
    made: list.filter(x => !before.some(y => same(x, y))).map(rangeText),
    was: before.filter(x => !list.some(y => same(x, y))).map(rangeText)
  };
}

/** Ajoute une plage (layRanges) : le document à écrire, ou null quand elle n'est pas valable. */
export const addRange = (doc, ctx, range) => clipped(range, ctx) ? layRanges(doc, ctx, [range])?.doc ?? null : null;

/** Deux catégories sont-elles la même pour le fichier partagé ? Un motif et « Indisponible » le sont : un autre appareil n'écrit pas le motif. */
const sameCat = (cats, a, b) => a === b || (isReason(cats, a) || a === NO_REASON) && (isReason(cats, b) || b === NO_REASON);

/** Retire LA plage de ces heures et de cette catégorie : le document à écrire, ou null (elle n'est pas, ou plus, dans la semaine). */
export function removeRange(doc, ctx, range) {
  const m = modelOf(doc, ctx),
    r = m && clipped(range, ctx),
    list = m ? msRanges(m) : [],
    rest = r ? list.filter(x => !(x.s === r.s && x.e === r.e && sameCat(ctx.cats, x.cat, r.cat))) : list;
  return rest.length < list.length ? build(m, rest, ctx) : null;
}

/** Ces plages posées SOUS celles de la semaine (seulement là où rien n'est déclaré). */
const under = (m, list) => msRanges(m).reduce(paint, list);

/** La semaine d'avant du même pilote, relue ; null si elle est vide ou illisible. */
function previousOf(prevDoc, ctx) {
  const m = modelOf(null, ctx),
    prev = m && readWeek(prevDoc, {
      tri: m.pilot,
      week: shiftWeek(m.week, -1),
      cats: ctx.cats,
      mine: true
    });
  return prev?.ranges.length ? {
    keep: prev.keep,
    list: msRanges(prev).map(r => ({
      ...r,
      s: r.s + WEEK,
      e: r.e + WEEK
    }))
  } : null;
}

/** Les plages de la semaine d'avant, sept jours plus tard : ce que « Comme la semaine dernière » pose, et ce que son « Annuler » reprend. */
export const previousRanges = (prevDoc, ctx) => (previousOf(prevDoc, ctx)?.list || []).map(rangeText);

/** « Comme la semaine dernière » : TOUTES les plages de la semaine précédente (indisponibilités comprises), décalées de sept jours, et
 *  ses champs gardés (appareils, simulateurs) ; ce que la semaine (doc) a déjà reste par-dessus. null si la précédente est vide ou illisible. */
export function copyPrevious(prevDoc, ctx, doc = null) {
  const prev = previousOf(prevDoc, ctx),
    m = prev && modelOf(doc, ctx);
  return m ? build({
    ...m,
    keep: {
      ...m.keep,
      ...prev.keep
    }
  }, under(m, prev.list), ctx) : null;
}

/** Les plages d'un geste, bornées à la semaine (une entrée illisible est écartée). */
const clippedAll = (ranges, ctx) => (Array.isArray(ranges) ? ranges.slice(0, MAX_RANGES) : []).map(r => clipped(r, ctx)).filter(Boolean);

/** « Annuler » d'une suppression : remet ces plages, là où rien n'a été déclaré depuis. Le document à écrire, ou null. */
export function putBack(doc, ctx, ranges) {
  const m = modelOf(doc, ctx);
  return m ? build(m, under(m, clippedAll(ranges, ctx)), ctx) : null;
}

/** « Annuler » d'un ajout : ôte ce que ces plages ont posé (une plage entière, ou ce qu'il en reste) ; une plage plus longue ou d'une autre
 *  catégorie a été déclarée depuis, elle reste. Le document à écrire, ou null. */
export function takeBack(doc, ctx, ranges) {
  const m = modelOf(doc, ctx),
    mine = m ? clippedAll(ranges, ctx) : [];
  return m ? build(m, msRanges(m).filter(x => !mine.some(r => x.s >= r.s && x.e <= r.e && sameCat(ctx.cats, x.cat, r.cat))), ctx) : null;
}

/** « Annuler » d'une pose (layRanges) : ce qu'elle a fait repart, ce qu'elle a défait revient là où rien n'a été déclaré depuis. */
export const giveBack = (doc, ctx, {
  made,
  was
}) => putBack(takeBack(doc, ctx, made), ctx, was);

// ---------------------------------------------------------------- le motif d'une indisponibilité : sur l'appareil de son auteur

/** Ce que l'auteur écrit, en deux documents : shared, le fichier que tous lisent (chaque indisponibilité y est sans motif, ranges et
 *  background) ; reasons, celui de l'appareil (les plages qui ont un motif), null quand il n'y en a pas. null : rien à écrire. */
export function splitReasons(doc, ctx) {
  const m = plain(doc) ? modelOf(doc, ctx) : null;
  if (!m) return null;
  const all = msRanges(m),
    why = all.filter(r => isReason(ctx.cats, r.cat));
  return {
    shared: build(m, all.map(r => why.includes(r) ? {
      ...r,
      cat: NO_REASON
    } : r), ctx),
    reasons: why.length ? {
      schema: 1,
      pilot: m.pilot,
      week: m.week,
      ranges: why.map(rangeText),
      updated_at: stampOf(ctx.now)
    } : null
  };
}

/** La semaine telle que son auteur l'a écrite : chaque indisponibilité sans motif reprend celui que l'appareil garde pour ces heures (le
 *  motif qui en couvre au moins la moitié : une plage raccourcie sur un autre appareil garde le sien). Sans motif gardé : doc tel quel. */
export function joinReasons(doc, reasons, ctx) {
  const m = plain(doc) && plain(reasons) ? modelOf(doc, ctx) : null,
    why = m ? msRanges(modelOf(reasons, ctx)).filter(r => isReason(ctx.cats, r.cat)) : [];
  if (!why.length) return doc;
  return {
    ...m.keep,
    pilot: m.pilot,
    week: m.week,
    ranges: msRanges(m).map(r => {
      const x = r.cat === NO_REASON && why.find(y => 2 * (Math.min(r.e, y.e) - Math.max(r.s, y.s)) >= r.e - r.s);
      return rangeText(x ? {
        ...r,
        cat: x.cat
      } : r);
    })
  };
}

// ---------------------------------------------------------------- pour l'écran

/** Les sept jours d'une semaine (lundi d'abord) et ce que chacun montre : { day (ms, 00:00Z), items: [{ index, kind, start, end, cat,
 *  endDay }] }. Une plage se dit au jour où elle commence (kind 'range' : même jour, ou fin à minuit ; 'cross' : elle passe minuit,
 *  endDay est le jour de sa fin), sauf une plage de journées entières (00:00 → 00:00) : 'whole' pour un jour, 'wholeTo' pour plusieurs
 *  (endDay : le dernier jour couvert). `index` : la place de la plage dans model.ranges (pour la retirer). */
export function daysOf(model) {
  const mon = weekStart(model?.week);
  if (!Number.isFinite(mon)) return [];
  const days = Array.from({
    length: 7
  }, (_, i) => ({
    day: mon + i * DAY,
    items: []
  }));
  (model.ranges || []).forEach((r, index) => {
    const s = minuteOf(r.start),
      e = minuteOf(r.end),
      i = Math.floor((s - mon) / DAY);
    if (!(s < e) || i < 0 || i > 6) return;
    const d0 = mon + i * DAY,
      whole = s === d0 && (e - d0) % DAY === 0,
      lastDay = mon + Math.floor((e - 1 - mon) / DAY) * DAY;
    const kind = whole ? e - d0 === DAY ? 'whole' : 'wholeTo' : e <= d0 + DAY ? 'range' : 'cross';
    days[i].items.push({
      index,
      kind,
      start: r.start,
      end: r.end,
      cat: r.cat,
      endDay: kind === 'wholeTo' ? lastDay : mon + Math.floor((e - mon) / DAY) * DAY
    });
  });
  return days;
}

/** Les identifiants des n catégories les plus employées dans ces semaines (modèles de readWeek), par nombre de plages ; à égalité,
 *  l'ordre de la liste des catégories. */
export function mostUsed(models, cats, n = 2) {
  const count = new Map();
  for (const m of models || [])
    for (const r of m?.ranges || []) count.set(r.cat, (count.get(r.cat) || 0) + 1);
  const order = (cats || DEFAULT_CATEGORIES).map(c => c.id);
  return [...count.keys()].filter(id => order.includes(id)).sort((a, b) => count.get(b) - count.get(a) || order.indexOf(a) - order.indexOf(
      b))
    .slice(0, n);
}

/** Les minutes depuis 00:00 d'une heure « HH:MM » (00:00 à 23:59), NaN sinon. */
export function hmOf(text) {
  const m = typeof text === 'string' ? /^(\d{2}):(\d{2})$/.exec(text) : null;
  return m && +m[1] < 24 && +m[2] < 60 ? +m[1] * 60 + +m[2] : NaN;
}

/** La plage d'un jour de la feuille « Ajouter une plage » : le jour (ms, 00:00Z), de et à en minutes ; un « à » qui n'est pas après « de »
 *  finit le lendemain ; toute la journée : 00:00 → lendemain 00:00. { start, end, cat } en texte, ou null. */
export function rangeOfDay(day, from, to, cat, whole = false) {
  if (!Number.isFinite(day)) return null;
  if (whole) return {
    start: textOf(day),
    end: textOf(day + DAY),
    cat
  };
  if (!Number.isInteger(from) || !Number.isInteger(to) || from < 0 || from >= 1440 || to < 0 || to >= 1440) return null;
  return {
    start: textOf(day + from * MIN),
    end: textOf(day + (to > from ? to : to + 1440) * MIN),
    cat
  };
}
