// V3 cpco — la « Semaine » du centre (SOG-0826, lot L2) : le calcul pur. Pour une semaine ISO : qui est disponible quand (les fichiers
// disponibilites/<TRI>/<semaine>.json de TOUS les pilotes, relus par dispos.js readWeek) et ce qui est déjà affecté (l'index de la V2
// missions/affectations.json, relu ligne à ligne par modules/missions/assigned.js lineOf, sans rien y changer). Ni page, ni stockage,
// ni réseau : la vue (week_view.js) lit les fichiers et donne ici ce qu'elle a lu. Rien n'est jamais écrit.
//
// Toute entrée est NON FIABLE (un fichier de disponibilités, une ligne d'affectation sont écrits par n'importe quel pilote) : clés par
// own(), trigrammes par triOf (un chemin n'est jamais pris tel quel : il est refait de son trigramme et de la semaine), nombres bornés ;
// un fichier illisible ne compte pas, la semaine reste lisible.
//
// « Libre » un jour donné, la coupe d'une plage aux bornes du jour et les heures courtes sont dans free.js (L3 : la même règle pour
// « Affecter cette mission » de Missions) ; ce fichier les ré-exporte sous leurs noms de L2.
//
// L4 (décision de l'ergonome du 23/12) : un pilote est OCCUPÉ par des intervalles — une mission du décollage à deux heures après, une
// astreinte de l'heure où elle est prête à sa fin, un convoyage de son décollage au décollage de la mission — calculés UNE fois par
// occupationsOf de Missions (modules/missions/assigned.js, Création 874e70f802), importé et appelé à la lettre :
// occupationsOf(index | lignes, { from, to }), la fenêtre étant la semaine affichée.
//
//   MAX_FILES                     → free.js MAX_PILOTS : les fichiers de disponibilités lus au plus pour une semaine (un par pilote), 200.
//   weekFiles(paths, week)        → free.js weekFilesFor : [{ tri, path }], les fichiers de cette semaine parmi des chemins listés.
//   missionsOfWeek(doc, week)     → [{ pilot, mission, title, type, role, at, takeoff }] : les affectations dont l'heure (le décollage,
//                                   sinon l'heure où l'astreinte est prête) tombe dans la semaine, par heure ; [] sans index lisible.
//   piecesOfDay(model, day)       → free.js : [{ a, b, cat, day, whole }], les plages du jour (une plage qui passe minuit : UNE plage
//                                   du jour où elle commence, entière).
//   occupationsOfWeek(doc, week)  → { TRI: [{ from, to, kind, mission, takeoff, ferryAt?, readyAt?, endAt?, route?, label }] } : les
//                                   entrées qui touchent la semaine (occupationsOf de Missions : une mission dont le pilote convoie
//                                   lui-même l'appareil en a deux, sauf si elles se touchent) ; {} sans index lisible.
//   dayOf(p, model, missions, day, cats, occupied) → { p, pieces, missions, occ, free, at, slots, rank } : un pilote un jour (weekRows y ajoute
//                                   weekNone : rien déclaré de la semaine — « rien de déclaré » sous son nom, une fois). occ : UNE par
//                                   mission dont une entrée touche le jour (ses entrées regroupées : from le plus tôt, to le plus tard,
//                                   les champs absents à null), par heure ; free.js lit, lui, chaque entrée telle quelle ; free : la règle de free.js (isFreeDay : un morceau
//                                   découvert d'au moins deux heures des plages qui ouvrent un thème) ; rank : 0 libre, 1 occupé (une
//                                   occupation ce jour-là), 2 a déclaré autre chose, 3 rien de déclaré ; at : l'heure
//                                   qu'« Affecter à une mission… » pré-remplit (free.js firstFreeAt), null : le jour seul (L4b) ;
//                                   slots : ses morceaux libres du jour [{ a, b, at, hours }] (free.js freePiecesOn, hours : « 8–12Z »),
//                                   le choix de l'heure quand il y en a plusieurs ; at est celui du premier ; [] s'il n'est pas libre.
//   weekRows({ week, models, missions, occupied, cats, unread }) → [{ p, days, none, free, unread }] : les pilotes de la semaine (ceux qui ont déclaré
//                                   une plage, plus ceux qui ont une mission ou une occupation), chacun ses sept jours ; none : rien
//                                   déclaré de la semaine ; free : libre au moins un jour ; unread (chaque jour aussi) : son fichier ne se lit pas (week_read.js),
//                                   l'écran ne dit alors jamais « rien de déclaré ». Ceux qui ont déclaré d'abord, puis par
//                                   trigramme.
//   dayList(rows, k, freeOnly)    → les pilotes du jour k (0 lundi … 6 dimanche) dans l'ordre des rangs, puis par trigramme ; freeOnly :
//                                   les libres seulement.
//   weekList(rows, freeOnly)      → les lignes de la semaine ; freeOnly : celles des pilotes libres au moins un jour.
//   hoursOf(piece, day)           → free.js : « 18–22Z », « 18:30–22Z » ; '' pour une journée entière (l'écran dit « journée »).
//   chipOf(m)                     → { id, time, href } : la pastille d'une mission, l'adresse de sa fiche (#missions?open=<id>).
//   occChipOf(o)                  → { kind, id, href, takeoff, ferry, span } : la pastille d'une occupation — takeoff : l'heure du
//                                   décollage de la mission (« 19:00Z ») ; ferry : celle du convoyage (« 15:00Z », '' sans) ; span :
//                                   les heures d'une astreinte (« 19–23Z », '' sans) ; l'adresse de la fiche de SA mission. Les mots
//                                   (« astreinte », « convoyage », « décollage ») sont ceux de l'écran (week_view.js).
//
// L4b (« Affecter depuis la Semaine », le geste du planning de la V2, apps/cpco/odv_assign.js) : un pilote libre un jour s'affecte à une
// mission du registre ; Missions ouvre « Affecter cette mission » avec le pilote et le jour (ou l'heure) pré-remplis.
//   registerRows(doc)             → les lignes de readRegistry (frame/lib/mission.js) qu'on peut affecter : sans les missions
//                                   d'organisation, un identifiant de la forme MISSION_ID, chacun une fois ; lève sur un registre cassé.
//   missionChoices(rows, query, max) → { list, more, total } : ce que la liste montre des missions déjà rangées (todo.js orderedMissions),
//                                   dans leur ordre ; query : un bout d'identifiant ou de titre (casse ignorée, 40 signes au plus) ;
//                                   max (CHOICES_MAX, 8) au plus ; more : celles qui ne sont pas dites (jamais une coupe muette) ;
//                                   total : toutes celles qu'on peut choisir.
//   assignHref(id, tri, day, at)  → « #missions?open=<id>&assign=<TRI>&at=<AAAA-MM-JJ> », ou « …&at=<AAAA-MM-JJTHH:MM:SSZ> » (l'ISO UTC complet) quand at est
//                                   un instant du jour day ; chaque valeur par encodeURIComponent ; '' pour un identifiant hors
//                                   MISSION_ID, un trigramme qui n'en est pas un, un jour illisible.
import * as D from './dispos.js'; // les semaines ISO
import {
  MAX_PILOTS,
  weekFilesFor,
  piecesOfDay,
  spansOf,
  freePiecesOn,
  hoursOf
} from './free.js'; // « libre » un jour donné : la règle, une fois, pour la Semaine et pour « Affecter » de Missions
import {
  lineOf,
  LINES_MAX,
  occupationsOf
} from '../missions/assigned.js'; // le SEUL lecteur d'une ligne d'affectation (SOG-0442), sa borne, et les occupations (L4, Création)
import {
  triOf,
  readRegistry,
  MISSION_ID
} from '../../frame/lib/mission.js'; // le trigramme, le lecteur du registre et la forme d'un identifiant de mission : les règles de la V3
import {
  own
} from '../../frame/lib/untrusted.js'; // la valeur d'une clé PROPRE d'un objet
import {
  fmtZ
} from '../../frame/lib/time.js'; // les heures de la suite : « 18:30Z »

const DAY = 864e5,
  WEEK = 7 * DAY;

// les noms de L2, gardés : la vue et le banc N318 les lisent ici
export {
  MAX_PILOTS as MAX_FILES,
  weekFilesFor as weekFiles,
  piecesOfDay,
  hoursOf
};

/** Les affectations de la semaine (voir l'en-tête). Chaque ligne passe par lineOf de Missions, pour SON pilote, avec pour « maintenant »
 *  le lundi de la semaine : une ligne de la semaine n'est jamais écartée comme passée. */
export function missionsOfWeek(doc, week) {
  const mon = D.weekStart(week),
    list = own(doc, 'assignments');
  if (!Number.isFinite(mon) || !Array.isArray(list)) return [];
  const out = [];
  for (const a of list.slice(0, LINES_MAX)) {
    const pilot = triOf(own(a, 'pilot'));
    if (!pilot) continue;
    let l = null;
    try {
      l = lineOf(a, pilot, mon);
    } catch {
      l = null;
    }
    if (!l) continue;
    const at = Date.parse(l.takeoff || l.standby?.readyAt || '');
    if (!(at >= mon && at < mon + WEEK)) continue;
    out.push({
      pilot,
      mission: l.mission,
      title: l.title,
      type: l.type,
      role: l.role,
      at,
      takeoff: !!l.takeoff
    });
  }
  return out.sort((x, y) => x.at - y.at || x.mission.localeCompare(y.mission));
}

/** Les occupations de la semaine (voir l'en-tête) : celles qui touchent [lundi, lundi + 7 jours[. */
export function occupationsOfWeek(doc, week) {
  const mon = D.weekStart(week);
  if (!Number.isFinite(mon)) return {};
  try {
    const r = occupationsOf(doc, {
      from: mon,
      to: mon + WEEK
    });
    return r && typeof r === 'object' && !Array.isArray(r) ? r : {};
  } catch {
    return {}; // un index qui ne se lit pas : personne n'est occupé, la semaine reste lisible
  }
}

const KINDS = ['mission', 'standby', 'ferry'];

/** Une heure en ms lue d'une occupation, ou null. */
const msOrNull = v => typeof v === 'number' && Number.isFinite(v) ? v : null;

/** Les occupations d'un pilote qui touchent le jour day, UNE par mission, par heure : [{ from, to, kind, mission, takeoff, ferryAt,
 *  readyAt, endAt, route, label }] — les entrées d'une même mission regroupées (le convoyage qu'il vole lui-même et la mission : une
 *  pastille), from le plus tôt, to le plus tard ; lues comme free.js les lit (from < to) ; un genre hors liste n'est pas montré ; un
 *  champ absent vaut null (une heure) ou '' (un texte). */
function occOfDay(occupied, p, day) {
  const list = occupied && typeof occupied === 'object' && Object.prototype.hasOwnProperty.call(occupied, p) ? occupied[p] : null;
  if (!Array.isArray(list)) return [];
  const byMission = new Map();
  for (const o of list.slice(0, 5000)) {
    if (!(o && typeof o === 'object' && KINDS.includes(o.kind) && typeof o.mission === 'string' && Number.isFinite(o.from) && Number
        .isFinite(
          o.to) && o.from < o.to)) continue;
    const g = byMission.get(o.mission);
    if (g) {
      g.from = Math.min(g.from, o.from);
      g.to = Math.max(g.to, o.to);
      g.today ||= o.from < day + DAY && o.to > day;
      continue;
    }
    byMission.set(o.mission, {
      from: o.from,
      to: o.to,
      kind: o.kind,
      mission: o.mission,
      takeoff: msOrNull(o.takeoff),
      ferryAt: msOrNull(o.ferryAt),
      readyAt: msOrNull(o.readyAt),
      endAt: msOrNull(o.endAt),
      route: typeof o.route === 'string' ? o.route : '',
      label: typeof o.label === 'string' ? o.label : '',
      today: o.from < day + DAY && o.to > day
    });
  }
  return [...byMission.values()].filter(g => g.today).map(g => {
      delete g.today; // la marque du jour, pas un champ
      return g;
    })
    .sort((x, y) => x.from - y.from || KINDS.indexOf(x.kind) - KINDS.indexOf(y.kind));
}

/** Un pilote un jour (voir l'en-tête). known faux : les affectations ne se lisent pas, on ne sait pas s'il est pris — jamais « libre ». */
export function dayOf(p, model, missions, day, cats, occupied, known = true) {
  const pieces = piecesOfDay(model, day),
    mine = (missions || []).filter(m => m.pilot === p && m.role !== 'convoyage' && m.at >= day && m.at < day + DAY),
    occ = occOfDay(occupied, p, day),
    spans = spansOf(occupied, p),
    // L4 : deux heures découvertes dans les plages du jour (free.js) ; L4b : chacun de ces morceaux, son heure et ses mots
    slots = !known ? [] : freePiecesOn(pieces, spans, cats).map(g => ({
      ...g,
      hours: hoursOf(g, day)
    })),
    free = slots.length > 0;
  return {
    p,
    pieces,
    missions: mine,
    occ,
    free,
    at: free ? slots[0].at : null, // L4b : l'heure pré-remplie pour affecter (free.js firstFreeAt), null : le jour seul
    slots,
    rank: free ? 0 : occ.length || mine.length ? 1 : pieces.length ? 2 : 3
  };
}

/** Les lignes de la semaine (voir l'en-tête). models : Map trigramme → semaine relue (readWeek) ou null ;
 *  known faux : les affectations ne se lisent pas, personne n'est dit libre. */
export function weekRows({
  week,
  models,
  missions,
  occupied,
  cats,
  unread = [],
  known = true
} = {}) {
  const mon = D.weekStart(week);
  if (!Number.isFinite(mon)) return [];
  const get = p => models instanceof Map ? models.get(p) || null : null,
    pilots = new Set();
  if (models instanceof Map)
    for (const [p, m] of models)
      if (triOf(p) === p && Array.isArray(m?.ranges) && m.ranges.length) pilots.add(p);
  for (const m of missions || []) pilots.add(m.pilot);
  // un pilote seulement occupé (un convoyeur sans déclaration) paraît aussi ; des clés PROPRES, des trigrammes seulement
  if (occupied && typeof occupied === 'object' && !Array.isArray(occupied))
    for (const p of Object.keys(occupied).slice(0, MAX_PILOTS))
      if (triOf(p) === p && occOfDayRange(occupied, p, mon)) pilots.add(p);
  return [...pilots].map(p => {
    const days = Array.from({
      length: 7
    }, (_, k) => dayOf(p, get(p), missions, mon + k * DAY, cats, occupied, known));
    const none = !days.some(i => i.pieces.length);
    for (const i of days) {
      i.weekNone = none; // « rien de déclaré » est un état de la SEMAINE : chaque jour le porte (une place à l'écran)
      i.unread = unread.includes(p);
    }
    return {
      p,
      days,
      none,
      unread: unread.includes(p),
      free: days.some(i => i.free)
    };
  }).sort((x, y) => x.none - y.none || x.p.localeCompare(y.p));
}

/** Le pilote a-t-il une occupation dans la semaine qui commence à mon ? */
function occOfDayRange(occupied, p, mon) {
  for (let k = 0; k < 7; k++)
    if (occOfDay(occupied, p, mon + k * DAY).length) return true;
  return false;
}

/** Les pilotes du jour k dans l'ordre des rangs (voir l'en-tête). */
export function dayList(rows, k, freeOnly = false) {
  return (rows || []).map(r => r.days[k]).filter(i => i && (!freeOnly || i.free)).sort((x, y) => x.rank - y.rank || x.p.localeCompare(y.p));
}

/** Les lignes de la semaine, les libres au moins un jour seulement avec freeOnly. */
export function weekList(rows, freeOnly = false) {
  return (rows || []).filter(r => !freeOnly || r.free);
}

/** Les missions proposées au plus sous « Affecter à une mission… » (L4b) : huit, les autres dites (« n autres : précisez »). */
export const CHOICES_MAX = 8;

/** Les missions du registre qu'on peut affecter (voir l'en-tête). doc : le document du registre déjà lu (non fiable). */
export function registerRows(doc) {
  const seen = new Set(),
    rows = doc && typeof doc === 'object' && !Array.isArray(doc) ? readRegistry(doc) : [];
  return rows.filter(r => !r.organisation && MISSION_ID.test(r.id) && !seen.has(r.id) && seen.add(r.id));
}

/** Les missions montrées parmi celles qu'on peut choisir (voir l'en-tête). */
export function missionChoices(rows, query = '', max = CHOICES_MAX) {
  const q = typeof query === 'string' ? query.replace(/\s+/g, ' ').trim().toLowerCase().slice(0, 40) : '',
    hit = q ? rows.filter(r => r.id.toLowerCase().includes(q) || r.title.toLowerCase().includes(q)) : rows,
    n = Number.isInteger(max) && max > 0 ? Math.min(max, 50) : CHOICES_MAX,
    list = hit.slice(0, n);
  return {
    list,
    more: hit.length - list.length,
    total: rows.length
  };
}

/** « AAAA-MM-JJ » ou « AAAA-MM-JJTHH:MM:SSZ » d'un instant UTC : les deux seules formes que Missions lit (N356). */
const isoDay = ms => new Date(ms).toISOString().slice(0, 10),
  isoFull = ms => `${new Date(ms).toISOString().slice(0, 19)}Z`;

/** L'adresse de « Affecter cette mission » de Missions, pilote et jour (ou heure) pré-remplis (voir l'en-tête). */
export function assignHref(id, tri, day, at) {
  const m = typeof id === 'string' && MISSION_ID.test(id) ? id : '',
    p = typeof tri === 'string' && triOf(tri) === tri ? tri : '';
  if (!m || !p || typeof day !== 'number' || !Number.isFinite(day) || Math.abs(day) > 8.64e15) return '';
  const d = Math.floor(day / DAY) * DAY,
    when = typeof at === 'number' && Number.isFinite(at) && at >= d && at < d + DAY ? isoFull(at) : isoDay(d);
  return `#missions?open=${encodeURIComponent(m)}&assign=${encodeURIComponent(p)}&at=${encodeURIComponent(when)}`;
}

/** La pastille d'une mission : son identifiant, son heure (« 19:00Z »), l'adresse de sa fiche. */
export function chipOf(m) {
  return {
    id: m.mission,
    time: fmtZ(m.at),
    href: `#missions?open=${encodeURIComponent(m.mission)}`
  };
}

/** Une heure courte : « 19 », « 19:30 » (l'heure de la journée UTC, même le lendemain). */
function hShort(ms) {
  const d = new Date(ms),
    m = d.getUTCMinutes();
  return m ? `${d.getUTCHours()}:${String(m).padStart(2, '0')}` : String(d.getUTCHours());
}

/** La pastille d'une occupation (voir l'en-tête). */
export function occChipOf(o) {
  const z = v => Number.isFinite(v) ? fmtZ(v) : '';
  return {
    kind: o.kind,
    id: o.mission,
    href: `#missions?open=${encodeURIComponent(o.mission)}`,
    takeoff: z(o.takeoff),
    ferry: z(o.ferryAt),
    span: o.kind === 'standby' && Number.isFinite(o.readyAt) && Number.isFinite(o.endAt) ? `${hShort(o.readyAt)}–${hShort(o.endAt)}Z` : ''
  };
}
