// V3 missions — l'état d'un pilote un jour donné (SOG-0826 L4b point 3, accord Création / Coordination du 23/12) : UNE règle dit pourquoi
// un pilote n'est « pas libre » ; la fiche (« Affecter… », assign_view.js) l'appelle (la Semaine de Coordination, qui l'appelait, a
// laissé cet appel le 23/12 : elle dit ses états elle-même). Pur : ni page, ni ctx, ni lecture de fichier, ni réseau ; l'appelant donne ce qu'il a lu (l'index des affectations, les
// semaines de disponibilités). Les mots d'état sont ICI, une seule fois : l'écran les échappe et les dessine, il n'en écrit aucun.
//
// ------------------------------------------------------------------------------------------------------------------------------ CONTRAT
// Un contrat avec Coordination (declaredOn de modules/cpco/free.js) : une forme changée fait rejouer les cas d'« Affecter » (N89, N380, N381).
//
//   pilotStateOn({ idx, weeks, prev, config }, tri, dayMs, { lang, at, t }) → [{ kind, mission?, cat?, text }]
//     idx : l'index des affectations (missions/affectations.json lu, non fiable) ; weeks, prev, config : ce que free.js declaredOn lit
//     (la semaine du jour, celle d'avant, la configuration des catégories ; absents : aucune plage déclarée). tri : le trigramme (rogné,
//     mis en capitales, règle TRI du lecteur ; illisible : []). dayMs : un instant du jour UTC jugé. at : l'heure jugée (ms) ; une plage
//     déclarée ne se dit que si elle la RECOUVRE (sans at : toutes celles du jour — la règle de declaredOn).
//     kind : 'taken' | 'ferry' | 'standby' (une ligne par mission qui l'occupe ce jour-là, par heure ; occupationsOf d'assigned.js), puis
//     'declared' (une ligne par plage déclarée, par heure ; cat : sa catégorie). text : la phrase, dans la langue.
//     t : la traduction de l'appelant (ctx.t du cadre : ses espaces fines) ; absente, la même règle est appliquée ici.
//   stateOn(src, { pilot } | { registration, pilot, ferryAt }, dayMs, { lang, at, t, mission }) : LA fonction, paramétrée par la clé (l'ergonome, 23/12 :
//     une seule règle d'état pour le pilote et pour l'aéronef). Pilote : pilotStateOn ci-dessus. Immatriculation : [{ kind: 'aircraft',
//     mission, text }], les AUTRES affectations non annulées à moins de deux heures de `at` (assign.js aircraftTakenOn), celles de la même mission
//     comprises (SOG-1016) ; l'affectation jugée est celle de `pilot` dans `mission`, ferryAt : l'heure de son convoyage (ms) ; sans `at` lisible, []. Un état, jamais un avertissement : encre ordinaire, rien ne bloque.
//   WORDS : les lignes [fr, en, de, es].
// Ne lève jamais : une entrée hostile donne [].

import {
  occupationsOf,
  TRI
} from './assigned.js'; // ce qui occupe un pilote : la règle unique (deux heures autour d'un décollage, l'astreinte, le convoyage)
import {
  declaredOn
} from '../cpco/free.js'; // ce qu'un pilote a déclaré d'occupé ou d'indisponible : la lecture de Coordination (son contrat, INTEGRATION § 5)
import {
  fmtZ
} from '../../frame/lib/time.js'; // l'heure de la suite, « 20:00Z »
import {
  aircraftTakenOn
} from './assign.js'; // le conflit d'aéronef : la même immatriculation dans une autre affectation à moins de deux heures (la lecture d'« Affecter »)

const DAY = 864e5,
  LANGS = ['fr', 'en', 'de', 'es'];

export const WORDS = {
  taken: ['{p} est déjà affecté à {m} à {t}.', '{p} is already assigned to {m} at {t}.', '{p} ist bereits {m} um {t} zugewiesen.',
    '{p} ya está asignado a {m} a las {t}.'
  ],
  // SOG-0826 L4 : la ligne d'état d'une astreinte ({a}, {b} : « 19:00Z ») et d'un convoyage
  takenStandby: ['{p} est en astreinte pour {m} de {a} à {b}.', '{p} is on standby for {m} from {a} to {b}.',
    '{p} ist für {m} von {a} bis {b} in Bereitschaft.', '{p} está de guardia para {m} de {a} a {b}.'
  ],
  takenFerry: ['{p} est en convoyage pour {m} à {t}.', '{p} is ferrying for {m} at {t}.', '{p} ist um {t} auf Überführung für {m}.',
    '{p} está en traslado para {m} a las {t}.'
  ],
  // L4 (l'ergonome, 23/12) : UNE ligne pour le pilote qui convoie lui-même avant sa mission ({f} : le convoyage)
  takenSelfFerry: ['{p} est déjà affecté à {m} : convoyage à {f}, décollage à {t}.',
    '{p} is already assigned to {m}: ferry flight at {f}, take-off at {t}.',
    '{p} ist bereits {m} zugewiesen: Überführung um {f}, Start um {t}.',
    '{p} ya está asignado a {m}: traslado a las {f}, despegue a las {t}.'
  ],
  takenStandbyFerry: ['{p} est en astreinte pour {m} de {a} à {b}, après un convoyage à {f}.',
    '{p} is on standby for {m} from {a} to {b}, after a ferry flight at {f}.',
    '{p} ist für {m} von {a} bis {b} in Bereitschaft, nach einer Überführung um {f}.',
    '{p} está de guardia para {m} de {a} a {b}, tras un traslado a las {f}.'
  ],
  // L4b point 3 (l'ergonome, 23/12) : ce que le pilote a déclaré, en encre ordinaire ({s} : le mot court de Coordination, {h} : « 8–12Z »
  // ou son mot « journée ») — la fiche accepte le pilote et le dit, sans note ni question
  declared: ['{p} a déclaré : {s}, {h}.', '{p} has declared: {s}, {h}.', '{p} hat gemeldet: {s}, {h}.', '{p} ha declarado: {s}, {h}.'],
  // la décision 37 tranchée (l'ergonome, 23/12) : l'aéronef déjà prévu, un état sous « Aéronef », jamais bloquant
  aircraftTaken: ['{r} est déjà prévu sur {m} à {t}.', '{r} is already planned on {m} at {t}.',
    '{r} ist bereits für {m} um {t} vorgesehen.',
    '{r} ya está previsto en {m} a las {t}.'
  ],
  // une heure d'un autre jour que celui jugé : son jour la suit ({t} : « 09:00Z »)
  onDay: ['{t} le {dd}/{mm}', '{t} on {dd}/{mm}', '{t} am {dd}.{mm}.', '{t} el {dd}/{mm}']
};

/** La traduction de repli (sans ctx.t) : la règle du cadre (frame/app.js t), espace fine avant : ; ! ? » en français. */
const localT = lang => (row, v = {}) => {
  const i = Math.max(0, LANGS.indexOf(lang)),
    s = String(row[i] || row[0]).replace(/\{(\w+)\}/g, (m, k) => v[k] ?? m);
  return i === 0 ? s.replace(/ ([:;!?»])/g, '\u202f$1').replace(/« /g, '«\u202f') : s;
};

/** Voir le contrat en tête : l'état d'un pilote. */
export function pilotStateOn(src, tri, dayMs, opts) {
  return stateOn(src, {
    pilot: tri
  }, dayMs, opts);
}

/** Voir le contrat en tête : la règle unique, par clé. */
export function stateOn(src, key, dayMs, opts) {
  try {
    const k = key !== null && typeof key === 'object' && !Array.isArray(key) ? key : {};
    if (Object.hasOwn(k, 'registration')) return aircraftLines(src, k, dayMs, opts);
    return Object.hasOwn(k, 'pilot') ? pilotLines(src, k.pilot, dayMs, opts) : [];
  } catch {
    return [];
  }
}

/** Les options lues (langue, traduction, heure) et l'heure dite avec son jour quand ce n'est pas celui jugé. */
function common(dayMs, opts) {
  const o = opts !== null && typeof opts === 'object' && !Array.isArray(opts) ? opts : {},
    day = Math.floor(dayMs / DAY) * DAY,
    lang = LANGS.includes(o.lang) ? o.lang : 'fr',
    t = typeof o.t === 'function' ? o.t : localT(lang),
    z = ms => {
      const iso = new Date(ms).toISOString(),
        hm = fmtZ(iso);
      return Math.floor(ms / DAY) * DAY === day ? hm : t(WORDS.onDay, {
        t: hm,
        dd: iso.slice(8, 10),
        mm: iso.slice(5, 7)
      });
    };
  return {
    o,
    day,
    lang,
    t,
    z,
    at: Number.isFinite(o.at) ? o.at : undefined
  };
}

/** L'aéronef (voir le contrat). */
function aircraftLines(src, key, dayMs, opts) {
  const s = src !== null && typeof src === 'object' && !Array.isArray(src) ? src : {};
  if (!Number.isFinite(dayMs)) return [];
  const {
    o,
    t,
    z,
    at
  } = common(dayMs, opts),
    registration = key.registration,
    reg = typeof registration === 'string' ? registration.trim().toUpperCase() : '';
  if (at === undefined) return [];
  return aircraftTakenOn(s.idx, reg, at, {
    mission: typeof o.mission === 'string' ? o.mission : '',
    pilot: key.pilot,
    ferryAt: key.ferryAt
  }).map(x => ({
    kind: 'aircraft',
    mission: x.mission,
    text: t(WORDS.aircraftTaken, {
      r: reg,
      m: x.mission,
      t: z(Date.parse(x.takeoff))
    })
  }));
}

/** Le pilote (voir le contrat). */
function pilotLines(src, tri, dayMs, opts) {
  try {
    const s = src !== null && typeof src === 'object' && !Array.isArray(src) ? src : {},
      me = typeof tri === 'string' ? tri.trim().toUpperCase() : '';
    if (!TRI.test(me) || !Number.isFinite(dayMs)) return [];

    const {
      day,
      lang,
      t,
      z,
      at
    } = common(dayMs, opts),
      list = occupationsOf(s.idx, {
        from: day,
        to: day + DAY
      })[me] || [],
      // UNE ligne par mission : ses intervalles portent les mêmes champs (occupationsOf), le premier les dit
      byMission = list.filter((x, i) => list.findIndex(y => y.mission === x.mission) === i),
      out = byMission.map(x => {
        const v = {
          p: me,
          m: x.mission
        };
        if (x.kind === 'ferry') return {
          kind: 'ferry',
          mission: x.mission,
          text: t(WORDS.takenFerry, {
            ...v,
            t: z(x.ferryAt ?? x.from)
          })
        };
        if (x.kind === 'standby') return {
          kind: 'standby',
          mission: x.mission,
          text: t(x.ferryAt !== undefined ? WORDS.takenStandbyFerry : WORDS.takenStandby, {
            ...v,
            a: z(x.readyAt ?? x.from),
            b: z(x.endAt ?? x.to),
            f: x.ferryAt !== undefined ? z(x.ferryAt) : ''
          })
        };
        return {
          kind: 'taken',
          mission: x.mission,
          text: t(x.ferryAt !== undefined ? WORDS.takenSelfFerry : WORDS.taken, {
            ...v,
            t: z(x.takeoff ?? x.from),
            f: x.ferryAt !== undefined ? z(x.ferryAt) : ''
          })
        };
      });

    // ce que le pilote a déclaré (Coordination) : seulement quand ses semaines sont lues
    if (s.weeks && typeof s.weeks === 'object')
      for (const d of declaredOn(s.weeks, day, me, {
          lang,
          config: s.config,
          prev: s.prev,
          at
        })) out.push({
        kind: 'declared',
        cat: d.cat,
        text: t(WORDS.declared, {
          p: me,
          s: d.short,
          h: d.hours
        })
      });
    return out;
  } catch {
    return [];
  }
}
