// V3 cpco — les brouillons d'affectation (SOG-1016, lot P2) : ce qui est DIT d'un brouillon avant de l'enregistrer. Aucun état n'empêche rien :
// il se lit, le planificateur décide. Pur : ni page, ni lecture, ni écriture. Une seule règle pour « À affecter » (drafts_view.js) et pour la
// feuille « Affecter cette mission » (modules/missions/assign_view.js, qui l'appelle pour la saisie en cours).
//
//   judgeOf({ index, drafts, except, weekOf, config, now, t, lang }) → said(x), et said(x) → [{ k, text }]
//     index : l'index des affectations ; drafts : les brouillons (modules/missions/assign_drafts.js readDrafts) ; except : l'identifiant du
//     brouillon rouvert dans la feuille, sans effet sur les autres ; now : ms ; t, lang : ceux du cadre (ctx.t ; 'fr' | 'en' | 'de' | 'es').
//     weekOf(tri, semaine) : le fichier de disponibilités tel qu'il est lu ; null : il n'y en a pas (rien de déclaré) ; undefined : pas lu, pas
//     lisible — alors rien n'est dit de ses heures, jamais « n'a pas déclaré » ; unreadOf dit de qui. Un fichier qui n'est pas celui de ce pilote
//     et de cette semaine compte comme illisible.
//     x : { id, mission: { id, departure }, value } — un brouillon, ou la saisie de la feuille (value : celui d'assign.js check).
//     k, dans l'ordre : 'change' (le pilote est déjà affecté à cette mission : la ligne remplacera), 'past' (décollage passé), 'pilot' (il est pris
//     par une AUTRE mission sur ces heures : lui, ou le convoyeur), 'aircraft' (la même immatriculation à moins de deux heures, la même mission
//     comprise), 'notFree' (pas déclaré libre au décollage), 'until' (libre, mais moins de deux heures après), 'ferry' (sans convoyeur).
//   factsOf({ index, drafts, except, weekOf, config, now }) → facts(x) → la même règle sans ses phrases, pour la journée du Centre (day.js, SOG-1018) :
//     [{ k, … }], k dans le même ordre ; une heure est en ms. 'pilot' : p, le pilote pris ; own, à quelle heure x le prend ; m, l'autre mission ; hit,
//     l'heure où elle le prend. 'aircraft' : r, own, m, p (son pilote), at. 'notFree' : p, at (le décollage). 'until' : p, at (la fin). 'ferry' : at ou NaN.
//     x peut être une affectation ENREGISTRÉE : lines, ses lignes de l'index (elle n'a rien à remplacer, pas de 'change') ; end, la fin d'une
//     astreinte, jusqu'où il doit être libre à la place des deux heures.
//   weeksOf(drafts) → [{ tri, week }] : les fichiers que weekOf devra rendre : la semaine du décollage, et la suivante quand deux heures après c'est elle.
//   unreadOf({ drafts, weekOf, config, now }) → ['ABC'] : les pilotes dont les heures n'ont pas pu être lues, une fois chacun, dans l'ordre des
//     brouillons ; un décollage passé n'en demande pas.
//   inOrder(drafts) → par décollage, puis mission, puis pilote.
//
// Comparer les brouillons entre eux ne demande aucune règle neuve : tous sont posés sur une COPIE de l'index par la fonction qui écrit une
// affectation (withDrafts), puis les lectures de Missions disent qui est pris (occupationsOf) et quel aéronef l'est (aircraftTakenOn), la ligne
// jugée mise à part. Celui qui vient d'un brouillon le dit (« aussi en brouillon »), les autres ont les mots de Missions.
import * as D from './dispos.js';
import {
  piecesOfWeek,
  gapsOf,
  OCCUPY_MS
} from './free.js'; // « libre » : les plages qui ouvrent une mission
import {
  linesOf,
  withDrafts
} from '../missions/assign_drafts.js';
import {
  aircraftTakenOn,
  listOf
} from '../missions/assign.js';
import {
  occupationsOf,
  LINES_MAX
} from '../missions/assigned.js'; // ce qui occupe un pilote
import {
  own
} from '../../frame/lib/untrusted.js'; // la valeur d'une clé PROPRE d'un objet
import {
  stateOn,
  WORDS
} from '../missions/pilot_state.js'; // les mots d'un pilote et d'un aéronef déjà affectés
import {
  TX as MINE
} from '../missions/assigned_view.js'; // « convoyage sans convoyeur »
import {
  fmtZ
} from '../../frame/lib/time.js';

const DAY = 864e5,
  NEAR_MAX = 60; // les lignes d'un aéronef comparées dans la même heure

/** Les mots des états, [fr, en, de, es]. */
export const TX = {
  pilot: ['{p} est aussi en brouillon sur {m} à {t}.', '{p} is also in a draft on {m} at {t}.',
    '{p} steht auch im Entwurf für {m} um {t}.',
    '{p} también está en borrador en {m} a las {t}.'
  ],
  aircraft: ['{r} est aussi en brouillon sur {m} à {t}, avec {p}.', '{r} is also in a draft on {m} at {t}, with {p}.',
    '{r} steht auch im Entwurf für {m} um {t}, mit {p}.', '{r} también está en borrador en {m} a las {t}, con {p}.'
  ],
  change: ['{p} est déjà affecté à {m} : cette ligne remplacera son affectation.',
    '{p} is already assigned to {m}: this line will replace that assignment.',
    '{p} ist {m} bereits zugewiesen: diese Zeile ersetzt die Zuweisung.',
    '{p} ya está asignado a {m}: esta línea sustituirá su asignación.'
  ],
  past: ['L’heure du décollage est passée.', 'The take-off time has passed.', 'Die Startzeit ist vorbei.',
    'La hora de despegue ya ha pasado.'
  ],
  notFree: ['{p} n’a pas déclaré être libre à {t}.', '{p} has not declared being free at {t}.',
    '{p} hat sich um {t} nicht als frei gemeldet.', '{p} no ha declarado estar libre a las {t}.'
  ],
  until: ['{p} n’est libre que jusqu’à {t}.', '{p} is only free until {t}.', '{p} ist nur bis {t} frei.',
    '{p} solo está libre hasta las {t}.'
  ]
};

/** Le décollage d'un brouillon, en ms. */
export const atOf = x => Date.parse(x.value.takeoff);

/** Voir l'en-tête. */
export const inOrder = drafts => [...drafts].sort((a, b) => atOf(a) - atOf(b) || a.mission.id.localeCompare(b.mission.id) || a.value.pilot
  .localeCompare(b.value.pilot));

/** Jusqu'où le pilote doit être libre : la fin de l'astreinte, sinon deux heures après le décollage. */
const needOf = x => Number.isFinite(x.end) ? x.end : atOf(x) + OCCUPY_MS;

/** Voir l'en-tête. */
export function weeksOf(drafts) {
  const out = new Map();
  for (const x of drafts)
    for (const at of [atOf(x), needOf(x)]) {
      const week = D.isoWeek(at),
        tri = x.value.pilot;
      if (week) out.set(`${tri}|${week}`, {
        tri,
        week
      });
    }
  return [...out.values()];
}

/** Jusqu'à quand le pilote est libre à cette heure : ms ; 0, il ne l'est pas ; NaN, on ne sait pas. */
function freeUntil(x, weekOf, cats) {
  const tri = x.value.pilot,
    at = atOf(x),
    week = D.isoWeek(at),
    next = D.isoWeek(needOf(x)),
    docs = (next === week ? [week] : [week, next]).map(w => [w, weekOf(tri, w)]);
  // null : pas de fichier, rien de déclaré ; undefined : pas lu, ou un fichier qui n'est pas celui de ce pilote et de cette semaine
  const [first, second] = docs.map(([w, doc]) => doc === null ? [] : D.readWeek(doc, {
    tri,
    week: w,
    cats
  })?.ranges);
  if (!first) return NaN;
  const ranges = [...first, ...(second || [])],
    end = Math.max(0, ...gapsOf(piecesOfWeek({
      ranges
    }), [], cats).filter(g => g.a <= at && at < g.b).map(g => g.b));
  // libre jusqu'au bout de la semaine, et la suivante ne se lit pas : la suite est inconnue
  return docs[1] && !second && end === D.weekStart(next) ? NaN : end;
}

/** Voir l'en-tête. */
export function unreadOf({
  drafts = [],
  weekOf = () => undefined,
  config,
  now = Date.now()
}) {
  const cats = D.categoriesOf(config);
  return [...new Set(drafts.filter(x => atOf(x) >= now && Number.isNaN(freeUntil(x, weekOf, cats))).map(x => x.value.pilot))];
}

/** La règle : l'index avec les brouillons posés dessus, et ce qui est constaté de chacun (voir l'en-tête). */
function ruleOf({
  index = null,
  drafts = [],
  except = '',
  weekOf = () => undefined,
  config,
  now = Date.now()
}) {
  const others = drafts.filter(y => y.id !== except),
    full = withDrafts(index, others),
    busy = occupationsOf(full),
    cats = D.categoriesOf(config),
    /** Vrai quand ce pilote, sur cette mission, vient d'un brouillon. */
    drafted = (mission, p) => others.some(y => y.mission.id === mission && (y.value.pilot === p || y.value.ferry?.pilot === p)),
    /** L'heure où une occupation prend le pilote, pour celle qu'elle croise : son convoyage s'il le vole avant elle, sinon l'astreinte ou le décollage. */
    hourOf = (o, other) => {
      const start = o.readyAt ?? o.takeoff ?? o.from;
      return Number.isFinite(o.ferryAt) && (o.kind === 'ferry' || other.to <= start) ? o.ferryAt : start;
    };

  /** Les lignes de cet aéronef à ces heures : aircraftTakenOn relit tout ce qu'on lui donne, 2 000 lignes pour chacune des 2 000 d'une semaine écrite
   *  exprès. Rangées par immatriculation et par heure ; NEAR_MAX suffisent, elle n'en dit que cinq. */
  let shelf = null;
  const HOUR = 36e5,
    // une immatriculation qui n'est pas un texte n'est celle de personne : l'index est écrit par n'importe quel pilote
    shelfKey = (reg, h) => `${(typeof reg === 'string' ? reg : '').toUpperCase().replace(/[^A-Z0-9]/g, '')}|${h}`,
    near = (reg, hours) => {
      if (!shelf) {
        shelf = new Map();
        const list = own(full, 'assignments');
        for (const a of Array.isArray(list) ? list.slice(0, LINES_MAX) : [])
          for (const v of [own(a, 'takeoff'), own(own(a, 'ferry'), 'takeoff')]) {
            const key = shelfKey(own(own(a, 'aircraft'), 'registration'), Math.floor(Date.parse(typeof v === 'string' ? v : '') / HOUR)),
              row = shelf.get(key) || [];
            if (row.length < NEAR_MAX && !row.includes(a)) row.push(a);
            shelf.set(key, row);
          }
      }
      const out = new Set();
      for (const at of hours.filter(Number.isFinite))
        for (let h = Math.floor((at - OCCUPY_MS) / HOUR); h <= Math.floor((at + OCCUPY_MS) / HOUR); h++)
          for (const a of shelf.get(shelfKey(reg, h)) || []) out.add(a);
      return {
        assignments: [...out]
      };
    };

  function facts(x) {
    const out = [],
      v = x.value,
      m = x.mission.id,
      at = atOf(x),
      made = x.lines ? null : linesOf(x, {
        by: 'AAA', // jamais écrit : la ligne ne sert qu'à juger
        now
      });
    if (!Number.isFinite(at) || made?.error) return out;

    if (made && listOf(index, m).some(l => l.pilot === v.pilot && l.role === 'mission')) out.push({
      k: 'change',
      p: v.pilot,
      m
    });
    if (at < now) out.push({
      k: 'past'
    });

    const mine = occupationsOf({
      assignments: made ? [made.line, made.convoy].filter(Boolean) : x.lines
    });
    for (const p of Object.keys(mine).sort((a, b) => (b === v.pilot) - (a === v.pilot))) {
      const seen = new Set();
      for (const o of busy[p] || []) {
        const a = o.mission === m ? null : mine[p].find(a => a.from < o.to && o.from < a.to);
        if (!a || seen.has(o.mission)) continue; // un convoyage et sa mission : une phrase
        seen.add(o.mission);
        out.push({
          k: 'pilot',
          p,
          m: o.mission,
          own: hourOf(a, o),
          hit: hourOf(o, a),
          drafted: drafted(o.mission, p),
          o
        });
      }
    }

    const ferryAt = Date.parse(typeof v.ferry?.takeoff === 'string' ? v.ferry.takeoff : '');
    if (v.registration)
      for (const a of aircraftTakenOn(near(v.registration, [at, ferryAt]), v.registration, at, {
          mission: m,
          pilot: v.pilot,
          ferryAt
        })) {
        const t = Date.parse(a.takeoff);
        out.push({
          k: 'aircraft',
          r: v.registration,
          m: a.mission,
          p: a.pilot,
          at: t,
          own: Math.abs(t - ferryAt) < Math.abs(t - at) ? ferryAt : at,
          drafted: drafted(a.mission, a.pilot)
        });
      }

    if (at >= now) { // passé : ce qu'il a déclaré n'apprend plus rien
      const end = freeUntil(x, weekOf, cats);
      if (end === 0) out.push({
        k: 'notFree',
        p: v.pilot,
        at
      });
      else if (end < needOf(x)) out.push({
        k: 'until',
        p: v.pilot,
        at: end
      });
    }
    if (v.ferry && !v.ferry.pilot) out.push({
      k: 'ferry',
      at: ferryAt
    });
    return out;
  }
  return {
    full,
    facts
  };
}

/** Voir l'en-tête. */
export const factsOf = opts => ruleOf(opts).facts;

/** Voir l'en-tête. */
export function judgeOf({
  t,
  lang = 'fr',
  ...opts
}) {
  const {
    full,
    facts
  } = ruleOf(opts),
    /** Ce que Missions dit d'un pilote un jour : calculé une fois, tous les brouillons le partagent (un index de 2 000 lignes se relit à chaque appel). */
    told = new Map(),
    dayLines = (p, d) => {
      const key = `${p}|${Math.floor(d / DAY)}`;
      if (!told.has(key)) told.set(key, stateOn({
        idx: full
      }, {
        pilot: p
      }, d, {
        lang,
        t
      }));
      return told.get(key);
    };

  return x => {
    const day = Math.floor(atOf(x) / DAY) * DAY,
      // une heure d'un autre jour que celui du décollage porte sa date
      z = ms => Math.floor(ms / DAY) * DAY === day ? fmtZ(ms) : t(WORDS.onDay, {
        t: fmtZ(ms),
        dd: new Date(ms).toISOString().slice(8, 10),
        mm: new Date(ms).toISOString().slice(5, 7)
      }),
      textOf = f => {
        if (f.k === 'ferry') {
          const w = t(MINE.ferryOpen);
          return `${w[0].toUpperCase()}${w.slice(1)}.`;
        }
        if (f.k === 'aircraft') return t(f.drafted ? TX.aircraft : WORDS.aircraftTaken, {
          ...f,
          t: z(f.at)
        });
        if (f.k !== 'pilot') return t(TX[f.k], {
          ...f,
          t: Number.isFinite(f.at) ? fmtZ(f.at) : ''
        });
        const o = f.o,
          saved = d => dayLines(f.p, d).find(e => e.mission === o.mission && e.kind !== 'declared');
        return f.drafted ? t(TX.pilot, {
          p: f.p,
          m: f.m,
          t: z(o.kind === 'ferry' ? o.ferryAt ?? o.from : o.takeoff ?? o.from)
        }) : (saved(day) || saved(o.from))?.text || t(WORDS.taken, {
          p: f.p,
          m: f.m,
          t: z(o.from)
        });
      };
    return facts(x).map(f => ({
      k: f.k,
      text: textOf(f)
    }));
  };
}
