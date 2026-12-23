// V3 missions — l'état d'un pilote un jour donné (SOG-0826 L4b point 3, accord Création / Coordination du 23/12) : UNE règle dit pourquoi
// un pilote n'est « pas libre », et la fiche (« Affecter… », assign_view.js) comme la Semaine de Coordination (modules/cpco/week_view.js)
// l'appellent. Pur : ni page, ni ctx, ni lecture de fichier, ni réseau ; l'appelant donne ce qu'il a lu (l'index des affectations, les
// semaines de disponibilités). Les mots d'état sont ICI, une seule fois : l'écran les échappe et les dessine, il n'en écrit aucun.
//
// ------------------------------------------------------------------------------------------------------------------------------ CONTRAT
// Un contrat avec Coordination : une signature ou une forme changée fait rejouer les cas d'« Affecter » et ceux de la Semaine (N320).
//
//   pilotStateOn({ idx, weeks, prev, config }, tri, dayMs, { lang, at, t }) → [{ kind, mission?, cat?, text }]
//     idx : l'index des affectations (missions/affectations.json lu, non fiable) ; weeks, prev, config : ce que free.js declaredOn lit
//     (la semaine du jour, celle d'avant, la configuration des catégories ; absents : aucune plage déclarée). tri : le trigramme (rogné,
//     mis en capitales, règle TRI du lecteur ; illisible : []). dayMs : un instant du jour UTC jugé. at : l'heure jugée (ms) ; une plage
//     déclarée ne se dit que si elle la RECOUVRE (sans at : toutes celles du jour — la règle de declaredOn).
//     kind : 'taken' | 'ferry' | 'standby' (une ligne par mission qui l'occupe ce jour-là, par heure ; occupationsOf d'assigned.js), puis
//     'declared' (une ligne par plage déclarée, par heure ; cat : sa catégorie). text : la phrase, dans la langue.
//     t : la traduction de l'appelant (ctx.t du cadre : ses espaces fines) ; absente, la même règle est appliquée ici.
//   WORDS : les lignes [fr, en, de, es] (la ligne d'aéronef d'assign_view.js reprend onDay).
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
  // une heure d'un autre jour que celui jugé : son jour la suit ({t} : « 09:00Z »)
  onDay: ['{t} le {dd}/{mm}', '{t} on {dd}/{mm}', '{t} am {dd}.{mm}.', '{t} el {dd}/{mm}']
};

/** La traduction de repli (sans ctx.t) : la règle du cadre (frame/app.js t), espace fine avant : ; ! ? » en français. */
const localT = lang => (row, v = {}) => {
  const i = Math.max(0, LANGS.indexOf(lang)),
    s = String(row[i] || row[0]).replace(/\{(\w+)\}/g, (m, k) => v[k] ?? m);
  return i === 0 ? s.replace(/ ([:;!?»])/g, '\u202f$1').replace(/« /g, '«\u202f') : s;
};

/** Voir le contrat en tête. */
export function pilotStateOn(src, tri, dayMs, opts) {
  try {
    const s = src !== null && typeof src === 'object' && !Array.isArray(src) ? src : {},
      o = opts !== null && typeof opts === 'object' && !Array.isArray(opts) ? opts : {},
      me = typeof tri === 'string' ? tri.trim().toUpperCase() : '';
    if (!TRI.test(me) || !Number.isFinite(dayMs)) return [];

    const day = Math.floor(dayMs / DAY) * DAY,
      lang = LANGS.includes(o.lang) ? o.lang : 'fr',
      t = typeof o.t === 'function' ? o.t : localT(lang),
      at = Number.isFinite(o.at) ? o.at : undefined,
      // l'heure, et son jour quand ce n'est pas celui jugé
      z = ms => {
        const iso = new Date(ms).toISOString(),
          hm = fmtZ(iso);
        return Math.floor(ms / DAY) * DAY === day ? hm : t(WORDS.onDay, {
          t: hm,
          dd: iso.slice(8, 10),
          mm: iso.slice(5, 7)
        });
      },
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
