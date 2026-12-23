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
//   MAX_FILES                     → free.js MAX_PILOTS : les fichiers de disponibilités lus au plus pour une semaine (un par pilote), 200.
//   weekFiles(paths, week)        → free.js weekFilesFor : [{ tri, path }], les fichiers de cette semaine parmi des chemins listés.
//   missionsOfWeek(doc, week)     → [{ pilot, mission, title, type, role, at, takeoff }] : les affectations dont l'heure (le décollage,
//                                   sinon l'heure où l'astreinte est prête) tombe dans la semaine, par heure ; [] sans index lisible.
//   piecesOfDay(model, day)       → free.js : [{ a, b, cat, whole }], les plages coupées aux bornes UTC de la journée.
//   dayOf(p, model, missions, day, cats) → { p, pieces, missions, free, rank } : un pilote un jour. free : la règle de free.js
//                                   (isFreeDay) ; rank : 0 libre, 1 avec une mission, 2 a déclaré autre chose, 3 rien de déclaré.
//   weekRows({ week, models, missions, cats }) → [{ p, days, none, free }] : les pilotes de la semaine (ceux qui ont déclaré une plage,
//                                   plus ceux qui ont une mission), chacun ses sept jours ; none : rien déclaré de la semaine ; free :
//                                   libre au moins un jour. Ceux qui ont déclaré d'abord, puis par trigramme.
//   dayList(rows, k, freeOnly)    → les pilotes du jour k (0 lundi … 6 dimanche) dans l'ordre des rangs, puis par trigramme ; freeOnly :
//                                   les libres seulement.
//   weekList(rows, freeOnly)      → les lignes de la semaine ; freeOnly : celles des pilotes libres au moins un jour.
//   hoursOf(piece, day)           → free.js : « 18–22Z », « 18:30–22Z » ; '' pour une journée entière (l'écran dit « journée »).
//   chipOf(m)                     → { id, time, href } : la pastille d'une mission, l'adresse de sa fiche (#missions?open=<id>).
import * as D from './dispos.js'; // les semaines ISO
import {
  MAX_PILOTS,
  weekFilesFor,
  piecesOfDay,
  isFreeDay,
  hoursOf
} from './free.js'; // « libre » un jour donné : la règle, une fois, pour la Semaine et pour « Affecter » de Missions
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

/** Un pilote un jour (voir l'en-tête). */
export function dayOf(p, model, missions, day, cats) {
  const pieces = piecesOfDay(model, day),
    mine = (missions || []).filter(m => m.pilot === p && m.at >= day && m.at < day + DAY),
    // la règle de L2 gardée tant que la Semaine ne lit pas les occupations (L4) : un jour avec une mission est occupé en entier
    free = isFreeDay(pieces, mine.length ? [{
      from: day,
      to: day + DAY
    }] : [], cats);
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

/** La pastille d'une mission : son identifiant, son heure (« 19:00Z »), l'adresse de sa fiche. */
export function chipOf(m) {
  return {
    id: m.mission,
    time: fmtZ(m.at),
    href: `#missions?open=${encodeURIComponent(m.mission)}`
  };
}
