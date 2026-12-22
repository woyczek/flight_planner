// V3 cpco — la « Semaine » du centre (SOG-0826, lot L2) : le calcul pur. Pour une semaine ISO : qui est disponible quand (les fichiers
// disponibilites/<TRI>/<semaine>.json de TOUS les pilotes, relus par dispos.js readWeek) et ce qui est déjà affecté (l'index de la V2
// missions/affectations.json, relu ligne à ligne par modules/missions/assigned.js lineOf, sans rien y changer). Ni page, ni stockage,
// ni réseau : la vue (week_view.js) lit les fichiers et donne ici ce qu'elle a lu. Rien n'est jamais écrit.
//
// Toute entrée est NON FIABLE (un fichier de disponibilités, une ligne d'affectation sont écrits par n'importe quel pilote) : clés par
// own(), trigrammes par triOf (un chemin n'est jamais pris tel quel : il est refait de son trigramme et de la semaine), nombres bornés ;
// un fichier illisible ne compte pas, la semaine reste lisible.
//
//   MAX_FILES                     → les fichiers de disponibilités lus au plus pour une semaine (un par pilote) : 200.
//   weekFiles(paths, week)        → [{ tri, path }] : les fichiers de cette semaine parmi des chemins listés, un par trigramme valide, par
//                                   trigramme, MAX_FILES au plus.
//   missionsOfWeek(doc, week)     → [{ pilot, mission, title, type, role, at, takeoff }] : les affectations dont l'heure (le décollage,
//                                   sinon l'heure où l'astreinte est prête) tombe dans la semaine, par heure ; [] sans index lisible.
//   piecesOfDay(model, day)       → [{ a, b, cat, whole }] : les plages d'une semaine relue, coupées aux bornes UTC de la journée (une
//                                   plage qui passe minuit compte dans les deux jours) ; whole : la journée entière.
//   dayOf(p, model, missions, day, cats) → { p, pieces, missions, free, rank } : un pilote un jour. free : au moins une plage d'une
//                                   catégorie qui ouvre un thème de mission (dispos.js opensMission) et aucune mission ce jour-là ; rank :
//                                   0 libre, 1 avec une mission, 2 a déclaré autre chose, 3 rien de déclaré.
//   weekRows({ week, models, missions, cats }) → [{ p, days, none, free }] : les pilotes de la semaine (ceux qui ont déclaré une plage,
//                                   plus ceux qui ont une mission), chacun ses sept jours ; none : rien déclaré de la semaine ; free :
//                                   libre au moins un jour. Ceux qui ont déclaré d'abord, puis par trigramme.
//   dayList(rows, k, freeOnly)    → les pilotes du jour k (0 lundi … 6 dimanche) dans l'ordre des rangs, puis par trigramme ; freeOnly :
//                                   les libres seulement.
//   weekList(rows, freeOnly)      → les lignes de la semaine ; freeOnly : celles des pilotes libres au moins un jour.
//   hoursOf(piece, day)           → « 18–22Z », « 18:30–22Z » (la forme courte de la V2) ; '' pour une journée entière (l'écran dit
//                                   « journée »).
//   chipOf(m)                     → { id, time, href } : la pastille d'une mission, l'adresse de sa fiche (#missions?open=<id>).
import * as D from './dispos.js'; // la relecture bornée d'une semaine, les catégories, « libre » (opensMission), les semaines ISO
import {
  lineOf,
  LINES_MAX
} from '../missions/assigned.js'; // le SEUL lecteur d'une ligne d'affectation (SOG-0442), réutilisé tel quel, et sa borne
import {
  triOf
} from '../../frame/lib/mission.js'; // le trigramme : la règle de la V3
import {
  own
} from '../../frame/lib/untrusted.js'; // la valeur d'une clé PROPRE d'un objet
import {
  fmtZ
} from '../../frame/lib/time.js'; // les heures de la suite : « 18:30Z »

const DAY = 864e5,
  WEEK = 7 * DAY;

/** Les fichiers de disponibilités lus au plus pour une semaine : un par pilote, deux cents pilotes. */
export const MAX_FILES = 200;

/** Le chemin d'un fichier de disponibilités : son trigramme, sa semaine. */
const FILE = /^disponibilites\/([^/]{1,8})\/(\d{4}-W\d{2})\.json$/;

/** Les fichiers de cette semaine parmi des chemins listés (voir l'en-tête). Le chemin rendu est REFAIT du trigramme (dispos.js
 *  weekPath) : un « ../x » ou un trigramme en minuscules n'y entre pas. */
export function weekFiles(paths, week) {
  if (!Array.isArray(paths) || !Number.isFinite(D.weekStart(week))) return [];
  const seen = new Set();
  for (const p of paths.slice(0, 20000)) {
    const m = typeof p === 'string' ? FILE.exec(p) : null;
    if (!m || m[2] !== week || triOf(m[1]) !== m[1]) continue;
    seen.add(m[1]);
  }
  return [...seen].sort().slice(0, MAX_FILES).map(tri => ({
    tri,
    path: D.weekPath(tri, week)
  }));
}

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

/** Les plages d'une semaine relue, coupées aux bornes de la journée day (minuit UTC) ; whole : de minuit à minuit. */
export function piecesOfDay(model, day) {
  const end = day + DAY;
  return (Array.isArray(model?.ranges) ? model.ranges : []).map(r => ({
    a: Math.max(D.minuteOf(r.start), day),
    b: Math.min(D.minuteOf(r.end), end),
    cat: r.cat
  })).filter(x => x.a < x.b).map(x => ({
    ...x,
    whole: x.a === day && x.b === end
  })).sort((x, y) => x.a - y.a);
}

/** Un pilote un jour (voir l'en-tête). */
export function dayOf(p, model, missions, day, cats) {
  const pieces = piecesOfDay(model, day),
    mine = (missions || []).filter(m => m.pilot === p && m.at >= day && m.at < day + DAY),
    free = !mine.length && pieces.some(x => D.opensMission(D.catById(cats, x.cat)));
  return {
    p,
    pieces,
    missions: mine,
    free,
    rank: free ? 0 : mine.length ? 1 : pieces.length ? 2 : 3
  };
}

/** Les lignes de la semaine (voir l'en-tête). models : Map trigramme → semaine relue (readWeek) ou null. */
export function weekRows({
  week,
  models,
  missions,
  cats
} = {}) {
  const mon = D.weekStart(week);
  if (!Number.isFinite(mon)) return [];
  const get = p => models instanceof Map ? models.get(p) || null : null,
    pilots = new Set();
  if (models instanceof Map)
    for (const [p, m] of models)
      if (triOf(p) === p && Array.isArray(m?.ranges) && m.ranges.length) pilots.add(p);
  for (const m of missions || []) pilots.add(m.pilot);
  return [...pilots].map(p => {
    const days = Array.from({
      length: 7
    }, (_, k) => dayOf(p, get(p), missions, mon + k * DAY, cats));
    return {
      p,
      days,
      none: !days.some(i => i.pieces.length),
      free: days.some(i => i.free)
    };
  }).sort((x, y) => x.none - y.none || x.p.localeCompare(y.p));
}

/** Les pilotes du jour k dans l'ordre des rangs (voir l'en-tête). */
export function dayList(rows, k, freeOnly = false) {
  return (rows || []).map(r => r.days[k]).filter(i => i && (!freeOnly || i.free)).sort((x, y) => x.rank - y.rank || x.p.localeCompare(y.p));
}

/** Les lignes de la semaine, les libres au moins un jour seulement avec freeOnly. */
export function weekList(rows, freeOnly = false) {
  return (rows || []).filter(r => !freeOnly || r.free);
}

/** L'heure courte de la V2 (hShort de shared/dispos_timeline.js) : « 18 », « 8:30 », « 0 » ; minuit du lendemain : « 24 ». */
const hShort = (ms, day) => ms === day + DAY ? '24' : fmtZ(ms).slice(0, 5).replace(/^0(?=\d)/, '').replace(/:00$/, '');

/** Les heures d'un morceau de plage (voir l'en-tête). */
export function hoursOf(piece, day) {
  return piece?.whole ? '' : `${hShort(piece.a, day)}–${hShort(piece.b, day)}Z`;
}

/** La pastille d'une mission : son identifiant, son heure (« 19:00Z »), l'adresse de sa fiche. */
export function chipOf(m) {
  return {
    id: m.mission,
    time: fmtZ(m.at),
    href: `#missions?open=${encodeURIComponent(m.mission)}`
  };
}
