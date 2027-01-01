// V3 missions — affecter une mission depuis la V3 (SOG-0443) : le calcul pur. Ni page, ni stockage, ni réseau : l'écran est
// assign_view.js, qui lit et écrit missions/affectations.json par le cadre (ctx.data).
//
// L'index des affectations (docs/technique/AFFECTATION_MISSIONS.md § 12) : { updatedAt, assignments: [ligne…] }. Une ligne écrite ici :
//   { mission, title, pilot, callsign, takeoff, departure, aircraft: { type, registration }, status: 'affectée' | 'annulée',
//     role: 'mission', updated_at, by } plus, facultative (SOG-0620 lot 3), `team` : la lettre (A à Y) de l'équipe du pilote dans la mission — absente
//     pour « aucune » ou une mission à une seule équipe
// — la forme que lisent déjà mine() (assigned.js, « Mes missions affectées ») et seanceOf() (drawers.js, la séance des tiroirs), et
// rien de plus. Sa CLÉ est mission + pilot + role (la règle de fusion `keyed:assignments:mission+pilot+role` déclarée par module.js,
// la même que tools/data_sync.py) : elle ne change jamais sur une ligne ; changer de pilote = retirer l'une, affecter l'autre.
//
// Le fichier est écrit par n'importe quel pilote (une entrée NON FIABLE) : lu par own(), borné (au plus MAX_LINES lignes et MAX_SIZE
// signes de texte JSON, lu comme à écrire, sinon RIEN
// n'est écrit — jamais les lignes des autres tronquées), un fichier illisible ou d'une autre forme n'est jamais réécrit. Les lignes
// des autres sont gardées TELLES QUELLES (ni relues, ni réécrites, ni réordonnées) ; seule la ligne de la clé visée est remplacée.
//
// API :
//   readIndex(doc) → { ok: true, lines } (les lignes telles quelles ; [] sans fichier) ou { ok: false, why: 'shape' | 'size' }.
//   check(input, { types, teams, departure }) → { ok, why, value } : la saisie validée (des textes : pilot, callsign, date, time, type,
//     registration, team ; SOG-0826 L4 : standby ('on' : la case cochée), notice, end ; ferry ('on'), ferryFrom, ferryTime, ferryPilot) ;
//     why : le premier champ refusé, dans l'ordre de l'écran ('pilot', 'callsign', 'takeoff', 'notice', 'end', 'type', 'registration',
//     'ferryFrom', 'ferryTime', 'ferryPilot', 'ferryTo' : la mission n'a pas de terrain de départ où mener l'aéronef) ; value : { pilot,
//     callsign, takeoff (ISO UTC), type, registration, team, standby?: { endAt, noticeMin, nextDay }, ferry?: { from, takeoff, pilot,
//     prevDay } } ; `team` : une lettre A à Y que la mission a (`teams` : le nombre d'équipes de sa partie visible), '' sinon. Jamais
//     d'interprétation muette (l'ergonome, 23/12) : une fin d'astreinte plus tôt que « prêt » (ou égale) se lit le lendemain (nextDay),
//     un convoyage plus tard que la mission (ou à la même heure) la veille (prevDay) — l'écran le dit au champ (shiftOf).
//   shiftOf(takeoffIso, time, dir) → { at (ISO), shifted } | null : l'heure `time` (« HH:MM ») le jour du décollage, reportée d'un jour
//     (dir +1 : après lui ; -1 : avant lui) quand elle tombe du mauvais côté ; null sans décollage ou sans heure lisible.
//   lineOf(mission, value, { by, now }) → la ligne à écrire, ou null (mission : { id, title, departure } — sa partie VISIBLE) ; L4 :
//     `alert` { ready_at_utc (le décollage), aerodrome, notice_min, window_end_utc } pour une astreinte, `ferry` { from, to (le départ de
//     la mission), takeoff, pilot } pour un convoyage — ce que lisent standbyOf et ferryLegOf (assigned.js).
//   convoyLineOf(mission, value, { by, now }) → la ligne `role: 'convoyage'` du convoyeur quand ce n'est pas le pilote de la mission
//     (pilot = convoyeur, for_pilot, departure, destination, takeoff), null sinon.
//   nextCallsign(cs) → l'indicatif de l'ailier (« SOG901 » → « SOG902 », « SOG09 » → « SOG10 »), '' quand cs ne finit pas par un nombre.
//   edited(doc, was, rules, form, { by, now, alone }) → { line, convoy, mates, hold, full } ou { why } : une affectation rouverte puis enregistrée (SOG-1038). On part
//     de SA ligne (was) ; seuls les champs de `form` qui ne sont plus ceux d'editOf y sont posés, et eux seuls se jugent (rules : ce que check
//     demande ; why : ses raisons, et 'team'). Le décollage déplacé, « prêt », la fin et le convoyage suivent, chacun à sa distance en jours.
//     mates : un convoyage commun est UN vol ; son heure ou son départ changé, les affectations des autres pilotes qu'il amène le disent aussi. Le
//     décollage seul changé, il reste à son heure. `alone` : celui qui appelle écrit lui-même les autres (« déplacer un vol »).
//     hold : le convoyeur reste le même, aucune ligne de convoyage n'est à annuler. full : la ligne est entière, rien de l'ancienne n'y revient.
//   hourOf(e, form, 'end' | 'ferryTime') → { at, shifted, odd? } | null : l'instant de cette heure ; e : l'affectation rouverte ({ was, form }), ou
//     null (shiftOf). odd : un jour que l'heure seule ne dirait pas (un convoyage deux jours avant) ; c'est celui du fichier qui vaut.
//   fixedMeet(line) → l'instant du rendez-vous à heure fixe, celui qui tombe quand le décollage change ; null sinon (« H-30 », illisible).
//   affected(doc, { line, convoy, mates, hold, full }, { by, now }) → { doc, updated, steps } : « Affecter » — la ligne, la ligne du convoyeur, et les
//     anciennes lignes de convoyage du pilote dans cette mission qui ne valent plus (annulées) ; une affectation modifiée garde `by` et
//     `assigned_at`, et gagne `changed_by` et `changed_at` (le Journal de Coordination) ; steps : [{ wrote, before }] pour
//     « Annuler » ; ou { error }.
//   withdrawnAll(doc, ref, { by, now }) → { doc, line, steps, ferryOpen? } : « Retirer » une ligne de mission retire aussi les lignes de
//     convoyage écrites pour son pilote ; « Retirer » un convoyeur l'ôte aussi des lignes de mission qui le nomment (SOG-1020 : le trajet et
//     l'heure gardés, ferryOpen vrai) ; ou { error } (ceux de withdrawn).
//   restoredAll(doc, steps, { now }) → { doc } : « Annuler » d'un geste de plusieurs lignes, à rebours, TOUT ou rien ; ou { error }.
//     Un même geste peut écrire deux fois la même ligne (deux affectations qui partagent leur convoyeur) : sa première forme revient.
//   visibleOf(id, mission) → { id, title, departure, types, teams } : ce que celui qui affecte voit de la mission ; null si elle ne se lit pas.
//   editOf(doc, ref) → { was, form, mates } (mates : ceux que le même convoyage amène, [{ p, at, line }]) : une affectation enregistrée, rendue en saisie pour la rouvrir (was : sa ligne) ; null pour un convoyage
//     seul, une ligne annulée ou partie. isStill(doc, was) → vrai tant que le fichier tient cette ligne telle quelle.
//   keyOf(line) → « mission|pilot|role » : la clé de la règle de fusion.
//   withLine(doc, line, now) → { doc, updated, before } (updated : la clé existait déjà, non annulée ; before : la ligne de la clé
//     telle qu'avant, null si elle est ajoutée — pour « Annuler ») ou { error: 'shape' | 'size' | 'line' } ; rôle 'mission' ou
//     'convoyage' (L4), aucun autre.
//   withdrawn(doc, ref, { by, now }) → { doc, line, before } (before : la ligne telle qu'avant, pour « Annuler » ; line : la ligne
//     passée « annulée », `by` = celui qui retire, l'ancien `by` gardé dans
//     `assigned_by` s'il se valide) ou { error: 'shape' | 'size' | 'gone' | 'by' } (by : pas de trigramme valide) ; ref : { mission,
//     pilot, role } tels que listOf les a rendus.
//   restored(doc, wrote, before, { now }) → { doc, line } : l'« Annuler » de « Retirer » et d'« Affecter » — la ligne `before` (telle
//     qu'avant le geste) remise à sa place, SEULEMENT si la ligne de sa clé est encore `wrote` (celle que le geste a écrite) ;
//     `updated_at` neuf (sinon la fusion d'un autre appareil qui a déjà le geste le garderait), et l'heure de l'affectation gardée dans
//     `assigned_at` : le Journal de Coordination la lit, sans prendre « Annuler » pour une affectation. before null (« Affecter » avait ajouté la
//     ligne) : la ligne écrite est ôtée, line null. Ou { error: 'shape' | 'size' | 'gone' } (gone : la ligne a changé, ou n'est plus là).
//   listOf(doc, missionId) → [{ mission, pilot, role, callsign, takeoff, type, registration, team, forPilot, ferryOpen? }] : les lignes NON
//     annulées de CETTE mission (ferryOpen : vrai quand son convoyage n'a pas de convoyeur), bornées pour l'affichage (pilot, mission, role : les valeurs du fichier, la clé de « Retirer »).
//   trigramsOf(paths) → ['ABC', …] : les trigrammes qui ont un dossier de pilote (pilot/<TRI>/…), triés, bornés.
//   defaultTakeoff(now) → { date: 'AAAA-MM-JJ', time: 'HH:MM' } : aujourd'hui, l'heure ronde suivante, en UTC.
//   askedOf(query, id) → { pilot, date, time } : le pré-remplissage d'« Affecter » que l'adresse demande (#missions?open=<id>&assign=<TRI>
//     &at=<ISO>, la Semaine de Coordination), pour la mission id seulement ; null si l'adresse ne nomme pas cette mission ou ne demande rien.
//     Tout est non fiable : un champ refusé reste vide (''). « assign= » vide, sans at (« À affecter » de Coordination) : {}, le formulaire
//     s'ouvre avec ses champs frais, comme un toucher sur « Affecter… ».
//   meOf(trigram) → le trigramme de l'auteur validé comme drawers_view.js le fait (bookPath : rogné, trois lettres), '' sinon.
//   aircraftTakenOn(doc, registration, atMs, { mission, pilot, ferryAt }) → [{ mission, pilot, takeoff }] : les AUTRES affectations non annulées
//     qui ont la même immatriculation (tirets à part) à moins d'OCCUPY_MS (deux heures) — celles de la même mission comprises (SOG-1016). Un
//     aéronef sert au décollage de la mission et à celui du convoyage d'avant : les deux comptent, des deux côtés (ferryAt : le convoyage de
//     celle qu'on juge). L'affectation jugée est celle de ce pilote dans cette mission, son convoyeur compris ; une affectation ne se dit
//     qu'une fois, à l'heure la plus proche (takeoff), pilot : son pilote. Un état dit sous le champ, jamais bloquant.

import {
  own
} from '../../frame/lib/untrusted.js'; // la valeur d'une clé PROPRE d'un objet, jamais une clé héritée (K479, SOG-0468 c : écrite une fois)
import {
  mine,
  occupationsOf,
  ferryOpenIn,
  sameReg,
  cut,
  word,
  TRI,
  CALLSIGN,
  TYPE,
  ICAO,
  REG,
  OCCUPY_MS
} from './assigned.js'; // le lecteur de « Mes missions affectées » : la ligne construite doit y passer telle quelle ; ses règles de lecture
import {
  bookPath,
  seanceOf,
  msOf
} from './drawers.js'; // la validation du trigramme et de l'identifiant (bookPath, comme drawers_view.js), la séance des tiroirs, l'instant ISO borné
import {
  two
} from '../../frame/lib/time.js'; // deux chiffres
import {
  triOf,
  midOf,
  pilotView
} from '../../frame/lib/mission.js'; // le trigramme et l'identifiant de mission (les règles du lecteur, les mêmes que bookPath), la partie visible (SOG-0448)

/** Au plus tant de lignes lues dans le fichier : au-delà, rien n'est écrit (jamais les lignes des autres tronquées). */
export const MAX_LINES = 2000;
/** Au plus tant de signes dans le texte JSON du fichier (JSON.stringify(doc).length, environ un mégaoctet), lu ET à écrire : MAX_LINES
 *  borne le nombre de lignes, pas leur taille — une ligne géante d'un autre pilote serait recopiée à chaque affectation (Sécurisation,
 *  18/11). Au-delà : la raison 'size', rien n'est écrit. */
export const MAX_SIZE = 1000000;
const TRIGRAMS_MAX = 400, // trigrammes proposés dans la liste du champ « Pilote »
  PATHS_MAX = 20000; // chemins de pilot/ parcourus au plus

// Les règles de lecture de assigned.js (mine : cut, TRI, CALLSIGN, TYPE, ICAO) sont IMPORTÉES, plus recopiées ; chaque ligne construite
// est tout de même REPASSÉE par mine() et seanceOf() (lineOf) : une divergence se voit au banc, jamais dans le fichier.
// l'immatriculation (SOG-0443 : facultative) : la règle du lecteur, REG, de 2 à 10 signes depuis SOG-0442 (décision de l'ergonome du 04/12)

/** Ce que celui qui affecte voit de la mission : sa partie VISIBLE (pilotView, mine: false) — l'identifiant de la fiche, le titre, le
 *  terrain de départ (son OACI) et les types d'aéronef, rien d'un tiroir. null pour une mission illisible. */
export function visibleOf(id, mission) {
  const v = pilotView(mission, [], {
    mine: false
  });
  if (!v || typeof id !== 'string') return null;
  const types = [];
  for (const a of (Array.isArray(v.aircraft) ? v.aircraft : []).slice(0, 20)) {
    const t = typeof a?.type === 'string' ? a.type.trim().toUpperCase() : '';
    if (TYPE.test(t) && !types.includes(t)) types.push(t);
  }
  return {
    id,
    title: typeof v.title === 'string' ? v.title : '',
    departure: typeof v.origin?.icao === 'string' ? v.origin.icao : '',
    types,
    // les équipes de la mission par leur nom, dans l'ordre du fichier (la lettre est leur rang : A, B…) ; vingt-cinq au plus
    teams: (Array.isArray(v.teams) ? v.teams : []).slice(0, 25).map((t, i) => typeof t?.name === 'string' && t.name.trim() ? t.name.trim()
      .slice(0, 40) : String.fromCharCode(65 + i))
  };
}

/** Le trigramme de l'auteur d'une écriture (voir l'en-tête). */
export const meOf = v => triOf(v);

/** Le fichier relu (voir l'en-tête) : ses lignes telles quelles, ou pourquoi il ne se réécrit pas. Ne lève jamais. */
export function readIndex(doc) {
  try {
    if (doc === null || doc === undefined) return {
      ok: true,
      lines: []
    };
    if (typeof doc !== 'object' || Array.isArray(doc)) return {
      ok: false,
      why: 'shape'
    };
    const list = own(doc, 'assignments');
    if (list === undefined) return {
      ok: true,
      lines: []
    };
    if (!Array.isArray(list)) return {
      ok: false,
      why: 'shape'
    };
    if (list.length > MAX_LINES) return {
      ok: false,
      why: 'size'
    };
    // le fichier doit se réécrire tel qu'il est lu : un accesseur qui lève, un cycle, un nombre géant illisible → rien n'est écrit ;
    // un texte de plus de MAX_SIZE signes (une ligne géante) → 'size'
    if (JSON.stringify(doc).length > MAX_SIZE) return {
      ok: false,
      why: 'size'
    };
    return {
      ok: true,
      lines: list.slice()
    };
  } catch {
    return {
      ok: false,
      why: 'shape'
    };
  }
}

/** La saisie validée (voir l'en-tête). `types` : les types de la mission (sa partie visible) — vide : l'affectation part sans type. */
export function check(input, {
  types = [],
  teams = 0,
  departure = ''
} = {}) {
  const i = input && typeof input === 'object' ? input : {},
    txt = (k, n) => cut(own(i, k), n),
    pilot = txt('pilot', 8).toUpperCase(),
    callsign = txt('callsign', 20).toUpperCase(),
    date = txt('date', 10),
    time = txt('time', 8).slice(0, 5),
    type = txt('type', 8).toUpperCase(),
    registration = txt('registration', 12).toUpperCase(),
    team = /^[A-Y]$/.test(txt('team', 2).toUpperCase()) && txt('team', 2).toUpperCase().charCodeAt(0) - 65 < Math.min(25, Math.max(0, +
      teams || 0)) ? txt('team', 2).toUpperCase() : '',
    allowed = (Array.isArray(types) ? types : []).slice(0, 20).filter(t => typeof t === 'string' && TYPE.test(t));
  // la date et l'heure lues en UTC : le procédé de modules/atmosphere/screen_flight.js (Date.parse(`${v}:00Z`)), en deux champs comme
  // le compte rendu (modules/report/module.js) ; une date qui n'existe pas (31 février) est refusée, pas reportée au mois suivant
  const stamp = /^20\d{2}-\d{2}-\d{2}$/.test(date) && /^\d{2}:\d{2}$/.test(time) ? Date.parse(`${date}T${time}:00Z`) : NaN,
    takeoff = Number.isFinite(stamp) && new Date(stamp).toISOString().slice(0, 16) === `${date}T${time}` ? new Date(stamp).toISOString() :
    '';
  // le premier champ refusé, dans l'ordre de l'écran ; un type hors de ceux de la mission (ou un type quand elle n'en a pas) est refusé
  const typeOk = allowed.length ? allowed.includes(type) : !type,
    sb = txt('standby', 4) === 'on' ? standbyIn(i, takeoff) : null,
    fy = txt('ferry', 4) === 'on' ? ferryIn(i, takeoff, departure) : null,
    why = !TRI.test(pilot) ? 'pilot' : !CALLSIGN.test(callsign) ? 'callsign' : !takeoff ? 'takeoff' : sb?.why ? sb.why : !typeOk ?
    'type' : registration && !REG.test(registration) ? 'registration' : fy?.why ? fy.why : '';
  return {
    ok: !why,
    why,
    value: why ? null : {
      pilot,
      callsign,
      takeoff,
      type: allowed.length ? type : '',
      registration,
      ...(team ? {
        team
      } : {}),
      ...(sb ? {
        standby: sb.value
      } : {}),
      ...(fy ? {
        ferry: fy.value
      } : {})
    }
  };
}

/** L'heure « HH:MM » le jour du décollage, reportée d'un jour quand elle tombe du mauvais côté (voir l'en-tête). */
export function shiftOf(takeoffIso, time, dir) {
  const t = msOf(takeoffIso),
    hm = typeof time === 'string' ? time.slice(0, 5) : '';
  if (t === null || !/^([01]\d|2[0-3]):[0-5]\d$/.test(hm) || (dir !== 1 && dir !== -1)) return null;

  let at = Date.parse(`${new Date(t).toISOString().slice(0, 10)}T${hm}:00Z`);
  const shifted = dir === 1 ? at <= t : at >= t; // la même heure : le lendemain (une astreinte de 24 h), la veille (un convoyage)
  if (shifted) at += dir * 864e5;
  return {
    at: new Date(at).toISOString(),
    shifted
  };
}

/** L'astreinte de la saisie : le préavis (0 à 240 minutes, la borne du lecteur) et la fin, OBLIGATOIRES ; { value } ou { why }. */
function standbyIn(i, takeoff) {
  const notice = cut(own(i, 'notice'), 4),
    end = takeoff ? shiftOf(takeoff, cut(own(i, 'end'), 5), 1) : null;
  if (!/^\d{1,3}$/.test(notice) || +notice > 240) return {
    why: 'notice'
  };
  if (!takeoff) return {
    value: null
  }; // le décollage refusé est dit d'abord (son champ précède)
  if (!end) return {
    why: 'end'
  };
  return {
    value: {
      endAt: end.at,
      noticeMin: +notice,
      nextDay: end.shifted
    }
  };
}

/** Le convoyage de la saisie : son départ (un OACI de quatre signes, le champ commun des terrains), son heure (avant la mission, sinon
 *  la veille), son convoyeur (tout trigramme, le pilote de la mission compris ; vide : personne encore, SOG-1016) ; la mission doit avoir un
 *  départ ; { value } ou { why }. */
function ferryIn(i, takeoff, departure) {
  const from = cut(own(i, 'ferryFrom'), 8).toUpperCase(),
    at = takeoff ? shiftOf(takeoff, cut(own(i, 'ferryTime'), 5), -1) : null,
    pilot = cut(own(i, 'ferryPilot'), 8).toUpperCase(),
    to = cut(departure, 12).toUpperCase();
  if (!ICAO.test(from)) return {
    why: 'ferryFrom'
  };
  if (!at) return {
    why: 'ferryTime'
  };
  if (pilot && !TRI.test(pilot)) return {
    why: 'ferryPilot'
  };
  if (!ICAO.test(to)) return {
    why: 'ferryTo'
  };
  return {
    value: {
      from,
      takeoff: at.at,
      pilot,
      prevDay: at.shifted
    }
  };
}

/** La ligne à écrire (voir l'en-tête), REPASSÉE par les deux lecteurs : mine() doit la rendre champ pour champ, seanceOf() doit y
 *  trouver le pilote ; null sinon (identifiant, trigramme de l'auteur ou saisie refusés). */
export function lineOf(mission, value, {
  by,
  now = Date.now()
} = {}) {
  const id = midOf(own(mission, 'id')),
    me = triOf(by),
    v = value && typeof value === 'object' ? value : null;
  if (!id || !me || !v || !TRI.test(v.pilot) || !CALLSIGN.test(v.callsign) || msOf(v.takeoff) === null) return null;
  // le terrain : le texte ENTIER doit être un OACI (jamais les quatre premières lettres d'un nom)
  const dep = cut(own(mission, 'departure'), 12).toUpperCase(),
    line = {
      mission: id,
      title: cut(own(mission, 'title'), 120),
      pilot: v.pilot,
      callsign: v.callsign,
      takeoff: new Date(msOf(v.takeoff)).toISOString(),
      departure: ICAO.test(dep) ? dep : '',
      aircraft: {
        type: TYPE.test(v.type || '') ? v.type : '',
        registration: REG.test(v.registration || '') ? v.registration : ''
      },
      ...(/^[A-Y]$/.test(v.team || '') ? {
        team: v.team
      } : {}),
      ...alertOf(v, dep),
      ...ferryOf(v, dep),
      status: 'affectée',
      role: 'mission',
      updated_at: new Date(Number.isFinite(now) ? now : Date.now()).toISOString(),
      by: me
    };
  // la contre-lecture : ce que le pilote lira, et la séance de ses tiroirs (au décollage même : mine écarte ce qui a plus de 12 h)
  const read = mine({
      assignments: [line]
    }, line.pilot, msOf(line.takeoff))[0],
    seance = seanceOf({
      mission: id,
      me: line.pilot,
      lines: [line]
    });
  const same = read && read.mission === id && read.title === line.title && read.callsign === line.callsign && read.takeoff === line
    .takeoff && read.departure === line.departure && read.type === line.aircraft.type && read.registration === line.aircraft
    .registration && !read.ferry,
    // L4 : l'astreinte et le convoyage écrits, lus tels quels par standbyOf et ferryLegOf (un champ que le lecteur jette : rien d'écrit)
    standbyOk = !line.alert || (read?.standby?.readyAt === line.alert.ready_at_utc && read.standby.endAt === line.alert.window_end_utc &&
      read.standby.noticeMin === line.alert.notice_min),
    ferryOk = !line.ferry || (line.ferry.open ? read?.ferryOpen === true : line.ferry.pilot !== line.pilot) || (read?.ferryLeg?.from ===
      line.ferry.from && read.ferryLeg.to === line
      .ferry.to && read.ferryLeg.takeoff === line.ferry.takeoff);
  return same && standbyOk && ferryOk && seance.assigned ? line : null;
}

/** L'astreinte de la ligne (`alert`, la forme de standbyOf) : prête au décollage, au terrain de départ de la mission. */
function alertOf(v, dep) {
  const sb = v.standby;
  if (!sb || msOf(sb.endAt) === null || !Number.isInteger(sb.noticeMin)) return {};
  return {
    alert: {
      ready_at_utc: new Date(msOf(v.takeoff)).toISOString(),
      aerodrome: ICAO.test(dep) ? dep : '',
      notice_min: sb.noticeMin,
      window_end_utc: new Date(msOf(sb.endAt)).toISOString()
    }
  };
}

/** Le convoyage d'avant la mission (`ferry`, la forme de ferryLegOf) : du terrain choisi au départ de la mission ; sans convoyeur, la forme
 *  que lit ferryOpenIn (`pilot` '' et `open`). */
function ferryOf(v, dep) {
  const f = v.ferry;
  if (!f || !ICAO.test(f.from || '') || !ICAO.test(dep) || (f.pilot && !TRI.test(f.pilot)) || msOf(f.takeoff) === null) return {};
  return {
    ferry: {
      from: f.from,
      to: dep,
      takeoff: new Date(msOf(f.takeoff)).toISOString(),
      pilot: f.pilot || '',
      ...(f.pilot ? {} : {
        open: true
      })
    }
  };
}

/** La ligne du convoyeur quand ce n'est pas le pilote de la mission (voir l'en-tête), repassée par le lecteur : mine() du convoyeur
 *  doit y lire un convoyage pour ce pilote, de ce terrain au départ de la mission ; null sinon. */
export function convoyLineOf(mission, value, {
  by,
  now = Date.now()
} = {}) {
  const main = lineOf(mission, value, {
    by,
    now
  });
  const f = main?.ferry;
  if (!f?.pilot || f.pilot === main.pilot) return null; // sans convoyeur, ou convoyé par lui-même : pas de ligne

  const line = {
      mission: main.mission,
      title: main.title,
      pilot: f.pilot,
      takeoff: f.takeoff,
      departure: f.from,
      destination: f.to,
      for_pilot: main.pilot,
      aircraft: {
        ...main.aircraft
      },
      status: 'affectée',
      role: 'convoyage',
      updated_at: main.updated_at,
      by: main.by
    },
    read = mine({
      assignments: [line]
    }, f.pilot, msOf(f.takeoff))[0];
  return read && read.ferry && read.forPilot === main.pilot && read.departure === f.from && read.destination === f.to && read
    .takeoff === f.takeoff ? line : null;
}

/** L'indicatif de l'ailier (voir l'en-tête) : le nombre final plus un, sa largeur gardée (« 09 » → « 10 », « 99 » → « 100 »). */
export function nextCallsign(cs) {
  const m = /^(.*?)(\d+)$/.exec(typeof cs === 'string' ? cs.trim().toUpperCase() : '');
  if (!m || m[2].length > 6) return '';
  const n = String(+m[2] + 1).padStart(m[2].length, '0'),
    out = `${m[1]}${n}`;
  return CALLSIGN.test(out) ? out : '';
}

/** La clé d'une ligne pour la règle de fusion `keyed:assignments:mission+pilot+role` (frame/store/frame_data.js : les valeurs jointes
 *  par « | », '' pour une valeur absente). */
export const keyOf = l => ['mission', 'pilot', 'role'].map(k => {
  const v = own(l, k);
  return v === undefined || v === null ? '' : String(v);
}).join('|');

/** Chaque ligne du fichier, lue à part : celle qui ne se lit pas est sautée, les autres restent lues (N441). */
function eachLine(lines, fn) {
  lines.forEach((l, i) => {
    try {
      if (l && typeof l === 'object' && !Array.isArray(l)) fn(l, i);
    } catch {
      // elle reste dans le fichier telle quelle
    }
  });
}

/** Les lignes qui font foi : la première de chaque clé, celle que withLine remplace (comparaison de rankOf). Un doublon plus bas n'est jamais
 *  lu : l'écrire mettrait son contenu à la place de la bonne ligne (Sécurisation, N462). */
function eachFirst(lines, fn) {
  const seen = new Set();
  eachLine(lines, l => {
    const k = keyOf(l);
    if (seen.has(k)) return;
    seen.add(k);
    fn(l);
  });
}
/** Les affectations en vigueur d'une mission, parmi les lignes qui font foi : sans rôle ou 'mission', jamais un rôle inventé. */
const eachFlown = (lines, id, fn) => eachFirst(lines, l => {
  if ([undefined, '', 'mission'].includes(own(l, 'role')) && own(l, 'status') !== 'annulée' && midOf(own(l, 'mission')) === id) fn(l);
});

/** Le rang de la ligne de cette clé dans les lignes du fichier, -1 sinon (comparaison EXACTE, comme la règle de fusion). */
function rankOf(lines, key) {
  let at = -1;
  eachLine(lines, (l, i) => {
    if (at < 0 && keyOf(l) === key) at = i;
  });
  return at;
}

/** Le fichier à écrire : la ligne de la clé remplacée À SA PLACE, ou ajoutée en dernier ; toutes les autres lignes et toutes les autres
 *  clés du fichier gardées telles quelles ; `updatedAt` neuf. → { doc } ou { error: 'shape' | 'size' } (plus de MAX_SIZE signes une fois
 *  écrit). Ne lève jamais. */
function written(doc, lines, now) {
  try {
    const out = {
      ...(doc && typeof doc === 'object' && !Array.isArray(doc) ? doc : {}),
      updatedAt: new Date(Number.isFinite(now) ? now : Date.now()).toISOString(),
      assignments: lines
    };
    // un fichier qui ne se réécrit pas, ou qui passerait MAX_SIZE signes, n'est pas écrit
    return JSON.stringify(out).length > MAX_SIZE ? {
      error: 'size'
    } : {
      doc: out
    };
  } catch {
    return {
      error: 'shape'
    };
  }
}

/** Affecter : la ligne insérée par sa clé (voir l'en-tête). */
// les deux rôles qu'écrit « Affecter » : la ligne du pilote, la ligne du convoyeur (L4) ; jamais un autre
const ROLES = ['mission', 'convoyage'];

export function withLine(doc, line, now = Date.now()) {
  const r = readIndex(doc);
  if (!r.ok) return {
    error: r.why
  };
  if (!line || typeof line !== 'object' || ![...ROLES, '', undefined].includes(own(line, 'role')) || !midOf(own(line, 'mission')) || !triOf(
      own(line, 'pilot')))
    return {
      error: 'line'
    };
  const lines = r.lines,
    at = rankOf(lines, keyOf(line));
  if (at < 0 && !ROLES.includes(own(line, 'role'))) return {
    error: 'line' // une ligne neuve a un de ces deux rôles ; une ligne sans rôle déjà au fichier garde sa clé
  };
  if (at < 0 && lines.length >= MAX_LINES) return {
    error: 'size'
  };
  const updated = at >= 0 && own(lines[at], 'status') !== 'annulée',
    before = at >= 0 ? lines[at] : null;
  if (at >= 0) lines[at] = line;
  else lines.push(line);
  const out = written(doc, lines, now);
  return out.error ? out : {
    doc: out.doc,
    updated,
    before
  };
}

/** Retirer : la ligne de cette clé passée « annulée », `updated_at` neuf, `by` = celui qui retire (validé comme lineOf), l'ancien `by`
 *  gardé dans `assigned_by` (absent s'il ne se valide pas) — jamais supprimée (elle se ré-affecte en deux gestes). Rien d'autre de la
 *  ligne ne change (la forme lue par mine()). */
export function withdrawn(doc, ref, {
  by,
  now = Date.now()
} = {}) {
  const me = triOf(by);
  if (!me) return {
    error: 'by'
  };
  const r = readIndex(doc);
  if (!r.ok) return {
    error: r.why
  };
  let line, at, old;
  try {
    at = rankOf(r.lines, keyOf(ref));
    old = at >= 0 ? r.lines[at] : null;
    if (!old || own(old, 'status') === 'annulée' || !midOf(own(old, 'mission')) || !triOf(own(old, 'pilot'))) return {
      error: 'gone'
    };
    const before = triOf(own(old, 'by'));
    line = {
      ...old,
      status: 'annulée',
      updated_at: new Date(Number.isFinite(now) ? now : Date.now()).toISOString(),
      by: me
    };
    if (before) line.assigned_by = before;
    else delete line.assigned_by;
  } catch {
    return {
      error: 'shape'
    };
  }
  r.lines[at] = line;
  const out = written(doc, r.lines, now);
  return out.error ? out : {
    doc: out.doc,
    line,
    before: old
  };
}

/** Une ligne affectée réécrite sans être affectée de nouveau (SOG-1020) : `updated_at` neuf pour la fusion, et `assigned_at`, l'heure où elle
 *  a été affectée, gardée telle quelle pour le Journal de Coordination. Une nouvelle affectation écrit une ligne neuve, sans ce champ. */
function touched(l, now) {
  const since = own(l, 'assigned_at') ?? own(l, 'updated_at') ?? '';
  return {
    ...l,
    ...(own(l, 'status') === 'annulée' ? {} : {
      assigned_at: since
    }),
    updated_at: new Date(Number.isFinite(now) ? now : Date.now()).toISOString()
  };
}

/** « Annuler » après « Retirer » ou « Affecter » (voir l'en-tête) : `before` remise à la place de sa clé (ôtée si elle est null)
 *  tant que la ligne y est encore `wrote`. Une autre écriture entre les deux (un autre appareil, une ré-affectation) n'est jamais
 *  écrasée : 'gone'. */
export function restored(doc, wrote, before, opts) {
  const r = restoredAll(doc, [{
    wrote,
    before
  }], opts);
  return r.error ? r : {
    doc: r.doc,
    line: r.lines[0]
  };
}

/** Les lignes de convoyage de cette mission écrites pour ce pilote (for_pilot), non annulées, d'un convoyeur qui se lit : leurs clés. */
function ferryKeysFor(doc, missionId, pilot, keepPilot = '') {
  const r = readIndex(doc),
    out = [];
  if (!r.ok) return out;
  eachFirst(r.lines, l => {
    const who = triOf(own(l, 'pilot'));
    if (who && who !== keepPilot && own(l, 'role') === 'convoyage' && own(l, 'status') !== 'annulée' && own(l, 'mission') ===
      missionId &&
      word(own(l, 'for_pilot')).toUpperCase() === pilot) out.push({
      mission: own(l, 'mission'),
      pilot: own(l, 'pilot'),
      role: 'convoyage'
    });
  });
  return out;
}

/** La ligne qui prend la place d'une autre, non annulée (SOG-1016) : qui a affecté le pilote, et quand, restent (`by`, `assigned_at`) ;
 *  `changed_by` et `changed_at` disent qui l'a modifiée, et quand. Une clé neuve ou annulée : la ligne telle quelle. → { line, same } (same : la
 *  ligne du fichier dit déjà tout ce qu'on écrirait ; c'est elle qui est rendue, rien n'est « modifié »). `told` : une ligne de convoyage dit
 *  déjà le changement de convoyeur ; si rien d'autre ne change, l'affectation est réécrite sans être « modifiée » (le Journal le dirait deux
 *  fois) : `changed_by` et `changed_at` restent ceux qu'elle avait. */
function replacing(doc, line, told = false, full = false) {
  const r = readIndex(doc),
    at = r.ok ? rankOf(r.lines, keyOf(line)) : -1,
    old = at >= 0 ? r.lines[at] : null;
  try {
    if (!old || own(old, 'status') === 'annulée') return {
      line,
      same: false
    };
    const first = triOf(own(old, 'by'));
    // ce que la feuille ne règle pas (le rendez-vous de l'équipage, écrit ailleurs) reste ; un rendez-vous à l'heure dite tombe avec l'heure
    const rest = full ? {} : Object.fromEntries(Object.entries(old).filter(([k, v]) => !SHEET_KEYS.includes(k) && !STAMPS.includes(k) && !(
      k ===
      'rendezvous_at' && !/^H[+-]/.test(word(v)) && old.takeoff !== line.takeoff)));
    line = {
      ...rest,
      ...line
    };
    const bare = l => JSON.stringify(Object.entries(l).filter(([k]) => !STAMPS.includes(k)).sort(([a], [b]) => a < b ? -1 : 1));
    const same = bare(old) === bare(line);
    if (!first) return {
      line: same ? old : line, // personne n'a signé l'affectation d'avant
      same
    };
    const
      noFerryman = l => bare(!l.ferry || typeof l.ferry !== 'object' ? l : {
        ...l,
        ferry: {
          ...l.ferry,
          pilot: '',
          open: ''
        }
      }),
      kept = told && noFerryman(old) === noFerryman(line);
    return {
      line: same ? old : {
        ...line,
        by: first,
        assigned_at: own(old, 'assigned_at') ?? own(old, 'updated_at') ?? '',
        ...(kept ? Object.fromEntries(['changed_by', 'changed_at'].filter(k => own(old, k)).map(k => [k, own(old, k)])) : {
          changed_by: line.by,
          changed_at: line.updated_at
        })
      },
      same
    };
  } catch {
    return {
      line,
      same: false
    };
  }
}
// ce que la feuille écrit d'une ligne (lineOf, convoyLineOf) : ce qu'elle n'écrit plus (l'astreinte décochée) part
const SHEET_KEYS = ['mission', 'title', 'pilot', 'callsign', 'takeoff', 'departure', 'destination', 'aircraft', 'team', 'alert', 'ferry',
  'for_pilot', 'status', 'role'
];
const STAMPS = ['updated_at', 'by', 'assigned_at', 'assigned_by', 'changed_by', 'changed_at'];

/** La ligne d'un convoyeur que ce pilote quitte : annulée, ou remise au nom d'un autre pilote de la mission que ce convoyeur amène encore. */
function leftBy(doc, ref, pilot, opts = {}) {
  const r = readIndex(doc),
    id = midOf(own(ref, 'mission')),
    who = triOf(own(ref, 'pilot')),
    me = triOf(pilot),
    by = triOf(opts.by),
    now = Number.isFinite(opts.now) ? opts.now : Date.now(),
    at = r.ok ? rankOf(r.lines, keyOf(ref)) : -1;
  let heir = '';
  eachFlown(r.ok ? r.lines : [], id, l => {
    const p = triOf(own(l, 'pilot'));
    if (!heir && p && p !== me && triOf(own(sub(l, 'ferry'), 'pilot')) === who) heir = p;
  });
  if (!heir || at < 0 || !by) return withdrawn(doc, ref, opts);
  const line = replacing(doc, {
      ...Object.fromEntries(Object.entries(r.lines[at]).filter(([k]) => !STAMPS.includes(k))),
      for_pilot: heir,
      updated_at: new Date(now).toISOString(),
      by
    }, false, true).line,
    out = withLine(doc, line, now);
  return out.error ? out : {
    ...out,
    line
  };
}

/** « Affecter » (voir l'en-tête) : chaque ligne écrite par withLine, chaque convoyage qui ne vaut plus annulé par withdrawn ; les pas
 *  gardés pour « Annuler ». La première erreur arrête tout : rien n'est écrit (le fichier rendu est celui d'avant). */
export function affected(doc, {
  line,
  convoy = null,
  mates = [],
  hold = false,
  full = false
} = {}, {
  by,
  now = Date.now()
} = {}) {
  const off = d => hold ? [] : ferryKeysFor(d, line.mission, line.pilot, convoy?.pilot || ''), // les convoyages qui ne valent plus
    told = (!!convoy && !replacing(doc, convoy).same) || off(doc).length > 0,
    main = replacing(doc, line, told, full).line,
    first = withLine(doc, main, now);
  if (first.error) return first;

  const steps = [{
    wrote: main,
    before: first.before
  }];
  let cur = first.doc;
  const ferry = convoy && replacing(cur, convoy);
  if (ferry && !ferry.same) { // un convoyage que rien ne change garde sa ligne : le Journal ne le dit pas modifié
    const c = withLine(cur, ferry.line, now);
    if (c.error) return c;
    steps.push({
      wrote: ferry.line,
      before: c.before
    });
    cur = c.doc;
  }
  for (const l of mates) {
    const mate = replacing(cur, l, false, true);
    if (mate.same) continue;
    const m = withLine(cur, mate.line, now);
    if (m.error) return m;
    steps.push({
      wrote: mate.line,
      before: m.before
    });
    cur = m.doc;
  }
  for (const ref of off(cur)) {
    const w = leftBy(cur, ref, line.pilot, {
      by,
      now
    });
    if (w.error) return w;
    steps.push({
      wrote: w.line,
      before: w.before
    });
    cur = w.doc;
  }
  return {
    doc: cur,
    updated: first.updated,
    steps
  };
}

/** SOG-1020 : le convoyeur retiré, ôté des lignes de mission non annulées de cette mission qui le nomment : `ferry` garde son trajet et son
 *  heure, sans pilote (`pilot` '' et `open`, la forme de la V2 pour un convoyage à affecter). Sa propre mission, qu'il convoie lui-même, n'est
 *  pas touchée quand la ligne retirée servait un autre pilote. Qui a affecté le pilote, et quand, ne change pas (`by`, touched) : seul le
 *  convoyeur est retiré. → { doc, steps } ou { error }. */
function ferryFreed(doc, convoy, {
  now = Date.now()
} = {}) {
  const r = readIndex(doc),
    steps = [];
  if (!r.ok) return {
    error: r.why
  };
  try {
    const id = midOf(own(convoy, 'mission')),
      who = triOf(own(convoy, 'pilot')),
      self = (triOf(own(convoy, 'for_pilot')) || who) === who;
    r.lines.forEach((l, i) => {
      if (!l || typeof l !== 'object' || Array.isArray(l) || own(l, 'role') === 'convoyage' || own(l, 'status') === 'annulée' || midOf(
          own(l,
            'mission')) !== id || (!self && triOf(own(l, 'pilot')) === who)) return;
      const f = own(l, 'ferry');
      if (!f || typeof f !== 'object' || Array.isArray(f) || triOf(own(f, 'pilot')) !== who) return;
      r.lines[i] = touched({
        ...l,
        ferry: {
          ...f,
          pilot: '',
          open: true
        }
      }, now);
      steps.push({
        wrote: r.lines[i],
        before: l
      });
    });
  } catch {
    return {
      error: 'shape'
    };
  }
  if (!steps.length) return {
    doc,
    steps
  };
  const out = written(doc, r.lines, now);
  return out.error ? out : {
    doc: out.doc,
    steps
  };
}

/** « Retirer » (voir l'en-tête) : la ligne, puis, pour une ligne de mission, les convoyages écrits pour son pilote ; pour un convoyeur,
 *  son trigramme dans les lignes de mission qui le nomment. */
export function withdrawnAll(doc, ref, opts = {}) {
  const first = withdrawn(doc, ref, opts);
  if (first.error) return first;

  const steps = [{
    wrote: first.line,
    before: first.before
  }];
  let cur = first.doc;
  if ((ref?.role ?? 'mission') !== 'convoyage')
    for (const k of ferryKeysFor(cur, own(first.line, 'mission'), word(own(first.line, 'pilot')).toUpperCase())) {
      const w = leftBy(cur, k, own(first.line, 'pilot'), opts);
      if (w.error) return w;
      steps.push({
        wrote: w.line,
        before: w.before
      });
      cur = w.doc;
    }
  else {
    const f = ferryFreed(cur, first.line, opts);
    if (f.error) return f;
    return {
      doc: f.doc,
      line: first.line,
      steps: [...steps, ...f.steps],
      ferryOpen: f.steps.length > 0
    };
  }
  return {
    doc: cur,
    line: first.line,
    steps
  };
}

/** « Annuler » d'un geste de plusieurs lignes (voir l'en-tête) : une ligne changée depuis : 'gone', et le fichier n'est pas touché (jamais un
 *  geste défait à moitié). Une ligne que le geste a écrite plusieurs fois : sa dernière forme est attendue, celle d'avant la première revient. */
export function restoredAll(doc, steps, {
  now = Date.now()
} = {}) {
  const gone = {
      error: 'gone'
    },
    r = readIndex(doc),
    bad = v => !v || typeof v !== 'object' || Array.isArray(v),
    byKey = new Map(),
    put = [];
  if (!r.ok) return {
    error: r.why
  };
  if (!Array.isArray(steps) || !steps.length || steps.length > 2 * MAX_LINES) return gone;
  try {
    for (const st of steps) {
      const wrote = st?.wrote,
        before = st?.before ?? null;
      if (bad(wrote) || (before !== null && (bad(before) || keyOf(before) !== keyOf(wrote)))) return gone;
      const k = keyOf(wrote),
        first = byKey.get(k);
      byKey.set(k, {
        wrote,
        before: first ? first.before : before
      });
    }
    for (const [k, {
        wrote,
        before
      }] of byKey) {
      const at = rankOf(r.lines, k);
      if (at < 0 || JSON.stringify(r.lines[at]) !== JSON.stringify(wrote)) return gone;
      const line = before === null ? null : touched(before, now);
      if (line) r.lines[at] = line;
      else r.lines.splice(at, 1); // la ligne qu'« Affecter » venait d'ajouter : le fichier redevient tel qu'avant le geste
      put.push(line);
    }
  } catch {
    return {
      error: 'shape'
    };
  }
  const out = written(doc, r.lines, now);
  return out.error ? out : {
    doc: out.doc,
    lines: put
  };
}

/** Les lignes NON annulées de cette mission, bornées pour l'affichage (voir l'en-tête), par décollage. */
export function listOf(doc, missionId) {
  const r = readIndex(doc),
    id = midOf(missionId);
  if (!r.ok || !id) return [];
  const out = [];
  collect(r.lines, id, out);
  return out.sort((a, b) => (Date.parse(a.takeoff) || 9e15) - (Date.parse(b.takeoff) || 9e15));
}

/** Les lignes de listOf, ajoutées à `out` (soixante au plus). */
function collect(lines, id, out) {
  eachLine(lines, l => {
    if (out.length >= 60 || own(l, 'status') === 'annulée' || midOf(own(l, 'mission')) !== id) return;
    const pilot = own(l, 'pilot'),
      mid = own(l, 'mission'),
      role = own(l, 'role');
    if (!triOf(pilot) || typeof mid !== 'string' || (role !== undefined && typeof role !== 'string')) return;
    const ac = own(l, 'aircraft'),
      cs = cut(own(l, 'callsign'), 12),
      ty = cut(own(ac, 'type'), 8),
      at = msOf(own(l, 'takeoff'));
    out.push({
      mission: mid, // la valeur du fichier : la clé de « Retirer »
      pilot,
      role: role ?? '',
      tri: triOf(pilot),
      callsign: CALLSIGN.test(cs) ? cs.toUpperCase() : '',
      takeoff: at === null ? '' : new Date(at).toISOString(),
      type: TYPE.test(ty) ? ty.toUpperCase() : '',
      registration: cut(own(ac, 'registration'), 12).toUpperCase(),
      team: /^[A-Y]$/.test(word(own(l, 'team')).toUpperCase()) ? word(own(l, 'team')).toUpperCase() : '',
      forPilot: role === 'convoyage' ? triOf(own(l, 'for_pilot')) || '' : '', // L4 : « DEF · convoyage pour ABC »
      ...(ferryOpenIn(l) ? {
        ferryOpen: true // SOG-1020 : « convoyage sans convoyeur »
      } : {})
    });
  });
}

/** Une affectation enregistrée rouverte dans la feuille (voir l'en-tête) ; `ref` : sa ligne de listOf. */
export function editOf(doc, ref) {
  const r = readIndex(doc),
    at = r.ok && ref ? rankOf(r.lines, keyOf(ref)) : -1,
    l = at >= 0 ? r.lines[at] : null;
  try {
    if (!l || own(l, 'status') === 'annulée' || own(l, 'role') === 'convoyage') return null;
    const x = listOf({
        assignments: [l]
      }, ref.mission)[0],
      hm = v => msOf(v) === null ? '' : new Date(msOf(v)).toISOString().slice(11, 16),
      alert = own(l, 'alert'),
      ferry = own(l, 'ferry'),
      off = x?.takeoff || (msOf(own(alert, 'ready_at_utc')) === null ? '' : new Date(msOf(own(alert, 'ready_at_utc'))).toISOString()),
      notice = own(alert, 'notice_min'),
      convoy = ferry && typeof ferry === 'object';
    return x ? {
      was: l,
      mates: matesOf(r.lines, l),
      form: {
        pilot: x.tri,
        callsign: x.callsign,
        date: off.slice(0, 10),
        time: off.slice(11, 16),
        type: x.type,
        registration: x.registration,
        team: x.team,
        standby: alert && typeof alert === 'object' ? 'on' : '',
        notice: Number.isInteger(notice) ? String(notice) : '',
        end: hm(own(alert, 'window_end_utc')),
        ferry: convoy ? 'on' : '',
        ferryFrom: convoy ? cut(own(ferry, 'from'), 8).toUpperCase() : '',
        ferryTime: convoy ? hm(own(ferry, 'takeoff')) : '',
        ferryPilot: convoy ? triOf(own(ferry, 'pilot')) || '' : ''
      }
    } : null;
  } catch {
    return null;
  }
}

/** Les autres affectations de cette mission que le même convoyage amène : même convoyeur, même heure. → [{ p, at : son décollage, line }] */
function matesOf(lines, was) {
  const leg = l => [triOf(own(sub(l, 'ferry'), 'pilot')), msOf(own(sub(l, 'ferry'), 'takeoff'))],
    [who, at] = leg(was),
    id = midOf(own(was, 'mission')),
    me = triOf(own(was, 'pilot')),
    out = [];
  if (!who || at === null) return out;
  eachFlown(lines, id, l => {
    const p = triOf(own(l, 'pilot')),
      [w, t] = leg(l);
    if (!p || p === me || w !== who || t !== at) return;
    out.push({
      p,
      at: msOf(own(l, 'takeoff')) ?? msOf(own(sub(l, 'alert'), 'ready_at_utc')),
      line: l
    });
  });
  return out;
}

/** La ligne est-elle encore celle qu'on a lue ? (une affectation rouverte, changée ou retirée ailleurs entre-temps) */
export function isStill(doc, was) {
  const r = readIndex(doc),
    at = r.ok ? rankOf(r.lines, keyOf(was)) : -1;
  return at >= 0 && JSON.stringify(r.lines[at]) === JSON.stringify(was);
}

const DAY = 864e5,
  MIN = 6e4;
const sub = (o, k) => {
  const v = own(o, k);
  return v && typeof v === 'object' && !Array.isArray(v) ? v : {};
};
const LAST = 864e13; // le dernier instant qu'une date JavaScript tient
/** Le rendez-vous d'une ligne quand il est à heure fixe : son instant, ou null (« H-30 », absent, illisible). */
export function fixedMeet(l) {
  const v = own(l, 'rendezvous_at');
  return /^H[+-]/.test(word(v)) ? null : msOf(v);
}
const offOf = f => Date.parse(`${f?.date}T${f?.time}:00Z`);

/** Les pilotes avec qui ce convoyage reste commun (mates d'editOf) : personne quand la saisie l'ôte ou lui donne un autre convoyeur. */
export const sharedBy = (e, form) => form?.ferry === 'on' && triOf(form.ferryPilot) === triOf(e?.form?.ferryPilot) && e?.mates || [];

/** L'instant d'une heure du formulaire (voir l'en-tête). */
export function hourOf(e, form, which) {
  const dir = which === 'end' ? 1 : -1,
    off = offOf(form),
    plain = Number.isFinite(off) ? shiftOf(new Date(off).toISOString(), form[which], dir) : null,
    at = e && plain ? msOf(which === 'end' ? own(sub(e.was, 'alert'), 'window_end_utc') : own(sub(e.was, 'ferry'), 'takeoff')) : null,
    off0 = at === null ? NaN : offOf(e.form),
    plain0 = Number.isFinite(off0) ? shiftOf(new Date(off0).toISOString(), e.form[which], dir) : null;
  // un convoyage commun auquel personne n'a touché ne quitte pas les autres : il reste à son heure, tant qu'il part avant ce décollage
  if (at !== null && which === 'ferryTime' && sharedBy(e, form).length && form[which] === e.form[which] && at < off) return {
    at: new Date(at).toISOString(),
    shifted: Math.floor(at / DAY) !== Math.floor(off / DAY),
    odd: Math.floor(at / MIN) * MIN !== Date.parse(plain.at)
  };
  if (!plain0 || Date.parse(plain0.at) === Math.floor(at / MIN) * MIN) return plain;
  // le fichier tient un autre jour que celui que l'heure seule dirait : rien touché, il reste ; sinon le même écart en jours
  const day = ms => Math.floor(ms / DAY),
    now = off === off0 && form[which] === e.form[which] ? at : (day(off) + day(at) - day(off0)) * DAY + Date.parse(plain.at) % DAY;
  return now === at || dir * (now - off) > 0 ? {
    at: new Date(now).toISOString(),
    shifted: day(now) !== day(off),
    odd: now !== Date.parse(plain.at)
  } : plain;
}

/** Une affectation rouverte puis enregistrée (voir l'en-tête). */
export function edited(doc, was, rules, form, {
  by,
  now = Date.now(),
  alone = false
} = {}) {
  // la saisie d'avant vient de la ligne donnée, même quand le fichier a déjà bougé (une affectation écrite juste avant celle-ci)
  const e = editOf({
      assignments: [was]
    }, was),
    me = triOf(by);
  if (!e || !me) return {
    why: 'pilot'
  };
  if (!alone) e.mates = matesOf(readIndex(doc).lines || [], was);
  const clean = f => Object.fromEntries(Object.keys(e.form).map(k => {
      const v = cut(own(f, k), 40).trim();
      return [k, ['standby', 'ferry'].includes(k) ? v : ['time', 'end', 'ferryTime'].includes(k) ? v.slice(0, 5) : v.toUpperCase()];
    })),
    old = clean(e.form),
    f = clean(form),
    moved = (...ks) => ks.some(k => f[k] !== old[k]),
    // un bloc dont la case n'est pas cochée n'a pas de champs
    block = (on, ...ks) => moved(on) || (f[on] === 'on' && moved(...ks)),
    inStandby = block('standby', 'notice', 'end'),
    inFerry = block('ferry', 'ferryFrom', 'ferryTime', 'ferryPilot'),
    newPilot = moved('ferry') || (f.ferry === 'on' && moved('ferryPilot')),
    inAircraft = moved('type', 'registration'),
    later = moved('date', 'time'),
    departure = cut(rules?.departure, 12).toUpperCase(),
    to = cut(own(sub(was, 'ferry'), 'to'), 12).toUpperCase(),
    // ce que personne n'a touché ne se juge pas : le fichier le tient déjà
    c = check({
      ...f,
      pilot: old.pilot,
      callsign: moved('callsign') ? f.callsign : 'AAA',
      type: moved('type') ? f.type : '',
      registration: moved('registration') ? f.registration : '',
      team: moved('team') ? f.team : '',
      standby: inStandby ? f.standby : '',
      ferry: inFerry ? f.ferry : ''
    }, {
      types: moved('type') ? rules?.types : [],
      teams: rules?.teams,
      departure: ICAO.test(to) ? to : departure
    }),
    v = c.value;
  if (!c.ok) return {
    why: c.why
  };
  if (moved('team') && f.team && !v.team) return {
    why: 'team' // check lit une équipe inconnue comme « aucune »
  };
  const line = Object.fromEntries(Object.entries(was).filter(([k]) => !STAMPS.includes(k))),
    stamp = {
      updated_at: new Date(Number.isFinite(now) ? now : Date.now()).toISOString(),
      by: me
    },
    put = (o, k, iso) => {
      if (iso && msOf(own(o, k)) !== msOf(iso)) o[k] = iso;
    },
    flown = l => ({
      ...sub(l, 'aircraft'),
      ...(moved('type') ? {
        type: v.type
      } : {}),
      ...(moved('registration') ? {
        registration: v.registration
      } : {})
    });
  if (moved('callsign')) line.callsign = v.callsign;
  if (moved('team')) {
    if (v.team) line.team = v.team;
    else delete line.team;
  }
  if (inAircraft) line.aircraft = flown(was);
  if (later) {
    if (msOf(own(was, 'takeoff')) !== null) line.takeoff = v.takeoff; // une astreinte sans décollage n'en gagne pas un
    if (fixedMeet(was) !== null) delete line.rendezvous_at; // à heure fixe : il tombe avec l'heure
  }

  if (f.standby !== 'on') {
    if (moved('standby')) delete line.alert;
  } else if (moved('standby')) Object.assign(line, alertOf(v, departure));
  else if (inStandby || (later && !Array.isArray(own(was, 'alert')))) {
    const al = line.alert = {
        ...sub(was, 'alert')
      },
      ready = msOf(own(al, 'ready_at_utc'));
    if (moved('notice')) al.notice_min = v.standby.noticeMin;
    if (moved('end') || later) put(al, 'window_end_utc', hourOf(e, f, 'end')?.at);
    if (later) {
      const at = ready === null ? NaN : ready + offOf(f) - offOf(old);
      al.ready_at_utc = Math.abs(at) <= LAST ? new Date(at).toISOString() : v.takeoff; // illisible, ou hors de ce qu'une date tient
    }
  }

  if (f.ferry !== 'on') {
    if (moved('ferry')) delete line.ferry;
  } else if (moved('ferry')) Object.assign(line, ferryOf(v, departure));
  else if (inFerry || (later && !Array.isArray(own(was, 'ferry')))) {
    const leg = line.ferry = {
      ...sub(was, 'ferry')
    };
    if (inFerry && !ICAO.test(to)) leg.to = departure;
    if (moved('ferryFrom')) leg.from = v.ferry.from;
    if (moved('ferryTime') || later) put(leg, 'takeoff', hourOf(e, f, 'ferryTime')?.at);
    if (moved('ferryPilot')) {
      leg.pilot = v.ferry.pilot;
      if (leg.pilot) delete leg.open;
      else leg.open = true;
    }
  }
  const mates = sharedBy(e, f),
    leg = sub(line, 'ferry'),
    shift = msOf(own(leg, 'takeoff')) !== msOf(own(sub(was, 'ferry'), 'takeoff'));
  return {
    line: {
      ...line,
      ...stamp
    },
    mates: shift || moved('ferryFrom') ? mates.map(m => ({
      ...Object.fromEntries(Object.entries(m.line).filter(([k]) => !STAMPS.includes(k))),
      ferry: {
        ...sub(m.line, 'ferry'),
        takeoff: own(leg, 'takeoff'),
        ...(moved('ferryFrom') ? {
          from: own(leg, 'from')
        } : {})
      },
      ...stamp
    })) : [],
    convoy: convoyEdited(doc, was, line, {
      mates: mates.map(m => m.p),
      fresh: newPilot,
      from: moved('ferryFrom'),
      flown: inAircraft ? flown : null,
      stamp
    }),
    hold: !newPilot,
    full: true
  };
}

/** La ligne du convoyeur d'une affectation rouverte : la sienne, où seul ce qui a changé change ; neuve quand le convoyeur vient d'être
 *  choisi et qu'il n'en a pas ; un convoyage commun (mates) a la sienne au nom d'un seul des pilotes. null : rien à écrire (personne, le pilote lui-même, ou une ligne qui sert un autre pilote). */
function convoyEdited(doc, was, line, {
  mates,
  fresh,
  from,
  flown,
  stamp
}) {
  const leg = sub(line, 'ferry'),
    who = triOf(own(leg, 'pilot')),
    me = triOf(own(was, 'pilot')),
    id = midOf(own(was, 'mission')),
    at = own(leg, 'takeoff'),
    later = msOf(at) !== msOf(own(sub(was, 'ferry'), 'takeoff')),
    r = readIndex(doc);
  if (!who || who === me || !r.ok || !(fresh || from || later || flown)) return null;
  let old = null;
  eachFirst(r.lines, l => {
    if (!old && own(l, 'role') === 'convoyage' && own(l, 'status') !== 'annulée' && midOf(own(l, 'mission')) === id && triOf(own(l,
        'pilot')) === who && [me, ...mates].includes(triOf(own(l, 'for_pilot')))) old = l;
  });
  if (!old && !fresh) return null;
  const out = old ? Object.fromEntries(Object.entries(old).filter(([k]) => !STAMPS.includes(k))) : {
    mission: own(was, 'mission'),
    title: cut(own(was, 'title'), 120),
    pilot: who,
    for_pilot: me,
    takeoff: at,
    departure: own(leg, 'from'),
    destination: own(leg, 'to'),
    aircraft: {
      ...sub(line, 'aircraft')
    },
    status: 'affectée',
    role: 'convoyage'
  };
  if (old && flown && triOf(own(old, 'for_pilot')) === me) out.aircraft = flown(old);
  if (old && later) out.takeoff = at;
  if (old && from) out.departure = own(leg, 'from');
  return {
    ...out,
    ...stamp
  };
}

/** Les trigrammes qui ont un dossier de pilote (voir l'en-tête) : la règle de frame/help/signaler.js (les chemins de
 *  ctx.data.list('pilot/') lus par motif), au trigramme de trois lettres. */
export function trigramsOf(paths) {
  const seen = new Set();
  for (const p of (Array.isArray(paths) ? paths : []).slice(0, PATHS_MAX)) {
    const m = /^pilot\/([A-Z]{3})\//.exec(typeof p === 'string' ? p : '');
    if (m) seen.add(m[1]);
    if (seen.size >= TRIGRAMS_MAX) break;
  }
  return [...seen].sort();
}

const ASK_MAX = 40; // signes d'une valeur de l'adresse, au plus (un instant ISO avec décalage en fait 25)

/** Le pré-remplissage demandé par l'adresse (voir l'en-tête). Le geste de la V2 (odv_assign.js) : un pilote libre de la Semaine ouvre la
 *  fiche de la mission avec « Affecter cette mission » ouvert ; rien n'est écrit, « Affecter » reste le geste de l'utilisateur.
 *  assign : la règle du lecteur (TRI, trois lettres) après rognage et majuscules. at : un instant UTC complet (Z ou décalage, les
 *  secondes coupées) donne la date et l'heure UTC ; un jour seul (AAAA-MM-JJ) la date sans l'heure ; une date qui n'existe pas, une
 *  heure sans fuseau (locale : ambiguë), autre chose : rien. */
export function askedOf(query, id) {
  const q = query && typeof query === 'object' ? query : {},
    str = k => typeof q[k] === 'string' && q[k].length <= ASK_MAX ? q[k].trim() : '';
  if (!id || str('open').toUpperCase() !== String(id).toUpperCase()) return null;
  if (!own(q, 'assign') && !own(q, 'at')) return own(q, 'assign') === '' && own(q, 'at') === undefined ? {} : null;
  const tri = str('assign').toUpperCase(),
    at = str('at'),
    out = {
      pilot: TRI.test(tri) ? tri : '',
      date: '',
      time: ''
    };

  // un jour seul : il doit exister (le 31 février n'est pas reporté au mois suivant)
  if (/^20\d{2}-\d{2}-\d{2}$/.test(at)) {
    const d = Date.parse(`${at}T00:00:00Z`);
    if (Number.isFinite(d) && new Date(d).toISOString().slice(0, 10) === at) out.date = at;
    return out;
  }

  // un instant : le fuseau est exigé ; la date et l'heure écrites doivent exister, puis l'instant est dit en UTC
  const m = /^(20\d{2}-\d{2}-\d{2})T(\d{2}:\d{2})(?::\d{2}(?:\.\d{1,3})?)?(Z|[+-]\d{2}:\d{2})$/.exec(at),
    t = m ? Date.parse(at) : NaN,
    plain = m ? Date.parse(`${m[1]}T${m[2]}:00Z`) : NaN;
  if (Number.isFinite(t) && Number.isFinite(plain) && new Date(plain).toISOString().slice(0, 16) === `${m[1]}T${m[2]}`) {
    const iso = new Date(t).toISOString();
    out.date = iso.slice(0, 10);
    out.time = iso.slice(11, 16);
  }
  return out;
}

/** Le conflit d'aéronef (voir l'en-tête) : la V2 le contrôlait à l'affectation ; la décision 37 de l'ergonome le met en attente, la
 *  variante codée est la plus probable — un avertissement sous le champ, comme la ligne d'état du pilote, qui n'empêche pas d'affecter. */
export function aircraftTakenOn(doc, registration, atMs, {
  mission = '',
  pilot = '',
  ferryAt = NaN
} = {}) {
  const reg = String(registration ?? '').trim().toUpperCase(),
    r = readIndex(doc),
    mine = [atMs, ferryAt].filter(Number.isFinite),
    found = new Map(); // `mission|pilote servi` → l'heure la plus proche
  if (!REG.test(reg) || !Number.isFinite(atMs) || !r.ok) return [];
  eachLine(r.lines, l => {
    if (own(l, 'status') === 'annulée' || !sameReg(own(own(l, 'aircraft'), 'registration'), reg)) return;
    const convoy = own(l, 'role') === 'convoyage',
      id = cut(own(l, 'mission'), 20),
      who = (convoy && triOf(own(l, 'for_pilot'))) || triOf(own(l, 'pilot')),
      key = `${id}|${who}`;
    if (id === mission && who === triOf(pilot)) return;
    for (const v of [own(l, 'takeoff'), convoy ? null : own(own(l, 'ferry'), 'takeoff')]) {
      const t = msOf(v),
        gap = t === null ? NaN : Math.min(...mine.map(m => Math.abs(t - m)));
      if (gap < OCCUPY_MS && !(found.get(key)?.gap <= gap)) found.set(key, {
        gap,
        t,
        id,
        who
      });
    }
  });
  return [...found.values()].slice(0, 5).map(x => ({
    mission: x.id,
    pilot: x.who,
    takeoff: new Date(x.t).toISOString()
  }));
}

/** Aujourd'hui, l'heure ronde suivante, en UTC (les valeurs des champs date et heure ; le procédé de depField, screen_flight.js). */
export function defaultTakeoff(now = Date.now()) {
  const d = new Date((Math.floor((Number.isFinite(now) ? now : Date.now()) / 3600e3) + 1) * 3600e3);
  return {
    date: `${d.getUTCFullYear()}-${two(d.getUTCMonth() + 1)}-${two(d.getUTCDate())}`,
    time: `${two(d.getUTCHours())}:00`
  };
}
