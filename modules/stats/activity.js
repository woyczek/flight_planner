// V3 stats — l'activité d'un pilote (SOG-1023, « Activité » de Mes vols) : heures, vols, exercices et touchers par période, par aéronef,
// par type et par mois, en calcul pur : ni DOM, ni stockage, ni réseau, rien n'est écrit. UN seul calcul : l'écran (Mes vols) le lit,
// il n'en refait aucun à côté.
// Entrées : les vols de Mes vols (modules/flightlog/model.js, `merge`) et, facultatifs, les touchers lus (landings.js `parseLandings`).
// Règle : ce qu'un vol ne dit pas est compté comme NON DIT, jamais comme zéro — un vol sans bloc (`unknownMinutes`), un vol sans
// toucher retrouvé (`unmeasured` : on ne sait pas, ce n'est pas « 0 toucher »), un vol sans fenêtre de temps (`noWhen`), un vol sans
// immatriculation (`noAircraft`, jamais rangé sous un « ? »), sans type (`noType`), sans jour lisible (`undated`).
// Vocabulaire de l'utilisateur (10/12/2026) : chaque atterrissage est un « toucher » ; le dernier d'un vol est le « complet » ; l'ensemble
// est un « exercice » ; les « touch-and-go » d'un exercice sont ses touchers MOINS le complet.
//
// API :
//   periodOf(key, todayIso) → { from, to } | null : 'month' (le mois en cours, jusqu'à aujourd'hui), 'lastMonth' (le mois civil
//     précédent), '3m' et '12m' (les 3 ou 12 derniers mois civils, le mois en cours compris, jusqu'à aujourd'hui), 'year' (du 1er janvier
//     à aujourd'hui), 'all' (ouvert des deux côtés) ; null pour une clé inconnue ou un jour illisible. Des jours « AAAA-MM-JJ », bornes comprises.
//   activityOf(flights, { period, fleet, rows, windowOf, keyOf, now }) → l'activité :
//     flights : la liste de Mes vols, telle quelle (déjà filtrée par l'écran ou non) ;
//     period : { from, to } (jours « AAAA-MM-JJ », inclus, null de part et d'autre = ouvert) ; fleet : liste d'immatriculations (null = tous,
//       un vol sans immatriculation n'est alors dans AUCUNE flotte) ; rows : les touchers (null = aucun fichier lu) ;
//       windowOf : f → { start, end } (ms) | null, injecté (debrief.windowOf : stats ne dépend pas de flightlog) ; keyOf : f → clé du vol
//       (F.keyOf), pour les lignes de `exerciseList` ; now : un jour « AAAA-MM-JJ », le dernier mois de la série quand la période n'a pas de fin.
//     → { period, fleet, total, byAircraft, byType, byMonth, exerciseList, noAircraft, noType, undated }
//       total : { flights, minutes, unknownMinutes, exercises, touches, touchGo, measured, unmeasured, noWhen } ;
//         minutes : la somme des blocs LUS (entiers) ; unknownMinutes : le NOMBRE de vols sans bloc lisible ; exercises : les vols à
//         plusieurs touchers ; touches : tous les touchers retrouvés (le complet compris) ; touchGo : pour un exercice, ses touchers moins
//         un, sinon 0 (« 3 exercices : 12 touchers » ne compte jamais le complet) ; measured : les vols dont un fichier donne au moins
//         un toucher ; unmeasured : les autres (sans fichier lu : tous) ; noWhen : les vols sans fenêtre de temps, dont les touchers ne
//         peuvent pas être cherchés.
//       byAircraft : [{ reg, type (le plus fréquent), flights, minutes, unknownMinutes, exercises, touches, touchGo, measured }] — par
//         vols, puis minutes, puis immatriculation ; byType : [{ type, aircraft (le nombre d'immatriculations), … mêmes champs }], tous les
//         types, sans plafond ; byMonth : [{ month: 'AAAA-MM', flights, minutes, unknownMinutes, exercises, touches, touchGo }], continue du
//         plus ancien au plus récent, un mois sans vol est un zéro vrai ; exerciseList : [{ key, date, reg, type, touches, touchGo }], le
//         plus récent d'abord ; noAircraft, noType, undated : { flights, minutes, unknownMinutes }, jamais dans un groupe.
//       Un toucher ne compte qu'une fois : pour le plus ancien des vols (par jour et heure) dont la fenêtre le revendique.
//       Les vols sans jour lisible (undated) ne sont dans aucune ligne de byMonth ; ils ne sont dans `total` que période ouverte.
import * as LD from './landings.js';

/** Le texte d'une valeur qui en est un : un texte, ou un nombre fini ; tout le reste (objet, liste, booléen, vide) est '' — jamais `String(objet)`,
 *  qui lève une erreur quand l'objet porte un `toString` qui n'en est pas un (un compte rendu est une entrée non fiable). */
const txt = v => typeof v === 'string' ? v : typeof v === 'number' && Number.isFinite(v) ? String(v) : '';
/** Un jour « AAAA-MM-JJ » bien écrit (année 1900-2999, mois et jour plausibles), sinon ''. */
const dayOf = v => {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(txt(v));
  return m && +m[1] >= 1900 && +m[1] < 3000 && +m[2] >= 1 && +m[2] <= 12 && +m[3] >= 1 && +m[3] <= 31 ? m[0] : '';
};
const pad = n => String(n).padStart(2, '0');
/** L'indice d'un mois « AAAA-MM » (année × 12 + mois − 1), et son texte. */
const idx = k => +k.slice(0, 4) * 12 + +k.slice(5, 7) - 1;
const monthText = i => `${Math.floor(i / 12)}-${pad(i % 12 + 1)}`;
/** Les bornes du nombre de mois d'une série (le plus récent gardé). */
export const LIMITS = Object.freeze({
  months: 240
});

export function periodOf(key, todayIso) {
  const today = dayOf(todayIso);
  if (key === 'all') return {
    from: null,
    to: null
  };
  if (!today) return null;
  const m = idx(today.slice(0, 7)),
    first = i => `${monthText(i)}-01`,
    last = i => {
      const y = Math.floor(i / 12),
        mo = i % 12 + 1;
      return `${monthText(i)}-${pad(new Date(Date.UTC(y, mo, 0)).getUTCDate())}`;
    };
  if (key === 'month') return {
    from: first(m),
    to: today
  };
  if (key === 'lastMonth') return {
    from: first(m - 1),
    to: last(m - 1)
  };
  if (key === '3m' || key === '12m') return {
    from: first(m - (key === '3m' ? 2 : 11)),
    to: today
  };
  if (key === 'year') return {
    from: `${today.slice(0, 4)}-01-01`,
    to: today
  };
  return null;
}

/** Un immatriculation sans séparateurs, en majuscules : « f-xq12 » et « F XQ12 » sont le même aéronef. */
const bare = v => txt(v).toUpperCase().replace(/[^A-Z0-9]/g, '');
/** Le bloc d'un vol en minutes entières, ou null quand il ne le dit pas (absent, négatif, plus d'un jour : pas une durée de vol). */
const blockOf = f => {
  const s = txt(f?.block).trim(),
    v = s === '' ? NaN : Number(s);
  return !Number.isFinite(v) || v < 0 || v >= 1440 ? null : Math.round(v);
};
/** L'appel d'une fonction de l'hôte (la fenêtre d'un vol, sa clé) sur un vol qui peut être hostile : une erreur vaut `none` (la fenêtre n'est pas
 *  dite, la clé est vide), jamais un résumé qui tombe. */
const guard = (fn, f, none) => {
  if (typeof fn !== 'function') return none;
  try {
    return fn(f) ?? none;
  } catch {
    return none;
  }
};
/** Un groupe vide. */
const blank = (x = {}) => ({
  ...x,
  flights: 0,
  minutes: 0,
  unknownMinutes: 0,
  exercises: 0,
  touches: 0,
  touchGo: 0,
  measured: 0
});
/** Ajoute un vol (ses minutes lues ou non dites, ses touchers) à un groupe. */
function add(g, v) {
  g.flights++;
  if (v.minutes === null) g.unknownMinutes++;
  else g.minutes += v.minutes;
  if (v.touches) {
    g.measured++;
    g.touches += v.touches;
  }
  if (v.exercise) {
    g.exercises++;
    g.touchGo += v.touches - 1;
  }
  return g;
}
/** Le groupe le plus fréquent d'une table de comptes (à égalité, le premier par ordre alphabétique). */
const top = seen => Object.entries(seen).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))[0]?.[0] || '';
/** Un flux de groupes : par vols, puis minutes, puis le code. */
const byCount = key => (a, b) => b.flights - a.flights || b.minutes - a.minutes || a[key].localeCompare(b[key]);

export function activityOf(flights, options) {
  // des options qui ne sont pas un objet (null, un texte) valent aucune option : jamais d'erreur sur une entrée fausse
  const {
    period = null,
      fleet = null,
      rows = null,
      windowOf = null,
      keyOf = null,
      now = ''
  } = options && typeof options === 'object' ? options : {};
  const from = dayOf(period?.from) || null,
    to = dayOf(period?.to) || null,
    open = !from && !to,
    regs = Array.isArray(fleet) ? new Set(fleet.map(bare).filter(Boolean)) : null,
    list = Array.isArray(flights) ? flights.filter(f => f && typeof f === 'object' && !Array.isArray(f)) : [],
    withDay = [],
    noDay = [];
  for (const f of list) {
    if (regs && !regs.has(bare(f.reg))) continue;
    const day = dayOf(f.date);
    if (!day) {
      noDay.push(f);
      continue;
    }
    if (from && day < from || to && day > to) continue;
    withDay.push({
      f,
      day
    });
  }
  // du plus ancien au plus récent (jour, puis heure de départ) : le plus ancien des vols qui revendiquent un toucher le garde
  withDay.sort((a, b) => a.day.localeCompare(b.day) || txt(a.f.time).localeCompare(txt(b.f.time)));
  const claimed = new Set(),
    haveRows = Array.isArray(rows),
    read = ({
      f,
      day
    }) => {
      const win = guard(windowOf, f, null),
        mine = haveRows && win ? LD.touchesOf(rows, {
          ...win,
          icao: txt(f.type)
        }).filter(t => !claimed.has(`${t.icao}|${t.at}`)) : [];
      for (const t of mine) claimed.add(`${t.icao}|${t.at}`);
      const ex = LD.exerciseOf(mine);
      return {
        f,
        day,
        minutes: blockOf(f),
        touches: ex ? ex.touches.length : 0,
        exercise: ex?.kind === 'exercise',
        noWhen: !win
      };
    },
    seen = withDay.map(read),
    undated = noDay.map(f => ({
      minutes: blockOf(f),
      touches: 0,
      exercise: false,
      noWhen: true
    })),
    total = blank(),
    craft = new Map(),
    kinds = new Map(),
    months = new Map(),
    noAircraft = blank(),
    noType = blank(),
    noDate = blank(),
    exerciseList = [];
  total.unmeasured = 0;
  total.noWhen = 0;
  for (const v of open ? [...seen, ...undated] : seen) {
    add(total, v);
    if (v.noWhen) total.noWhen++;
  }
  total.unmeasured = total.flights - total.measured;
  for (const v of undated) add(noDate, v);
  for (const v of seen) {
    const f = v.f,
      reg = txt(f.reg).toUpperCase().trim(),
      type = txt(f.type).toUpperCase().trim();
    if (reg) {
      // « F-XQ12 » et « FXQ12 » sont un seul aéronef : la première écriture vue est celle qu'on montre
      const g = craft.get(bare(reg)) || blank({
        reg,
        seen: {}
      });
      add(g, v);
      if (type) g.seen[type] = (g.seen[type] || 0) + 1;
      craft.set(bare(reg), g);
    } else add(noAircraft, v);
    if (type) {
      const g = kinds.get(type) || blank({
        type,
        regs: new Set()
      });
      add(g, v);
      if (reg) g.regs.add(bare(reg));
      kinds.set(type, g);
    } else add(noType, v);
    const mk = v.day.slice(0, 7),
      mg = months.get(mk) || blank({
        month: mk
      });
    months.set(mk, add(mg, v));
    if (v.exercise) exerciseList.push({
      key: txt(guard(keyOf, f, '')),
      date: v.day,
      reg,
      type,
      touches: v.touches,
      touchGo: v.touches - 1
    });
  }
  // la série des mois : de la période (ou du premier vol) à son dernier mois (ou le mois de `now`, sinon le dernier vol)
  const ks = [...months.keys()].sort(),
    a = from ? idx(from) : ks.length ? idx(ks[0]) : null,
    z = to ? idx(to) : dayOf(now) ? Math.max(idx(dayOf(now)), ks.length ? idx(ks.at(-1)) : -1) : ks.length ? idx(ks.at(-1)) : null,
    byMonth = [];
  if (a !== null && z !== null)
    for (let i = Math.max(a, z - LIMITS.months + 1); i <= z; i++) {
      const k = monthText(i),
        {
          measured,
          ...g
        } = months.get(k) || blank({
          month: k
        });
      byMonth.push(g);
    }
  return {
    period: {
      from,
      to
    },
    fleet: regs ? [...regs].sort() : null,
    total,
    byAircraft: [...craft.values()].map(({
      seen,
      ...g
    }) => ({
      ...g,
      type: top(seen)
    })).sort(byCount('reg')),
    byType: [...kinds.values()].map(({
      regs,
      ...g
    }) => ({
      ...g,
      aircraft: regs.size
    })).sort(byCount('type')),
    byMonth,
    exerciseList: exerciseList.sort((x, y) => y.date.localeCompare(x.date) || x.key.localeCompare(y.key)),
    noAircraft: lite(noAircraft),
    noType: lite(noType),
    undated: lite(noDate)
  };
}

/** { flights, minutes, unknownMinutes } d'un groupe « sans code » : pas de touchers ici, ils ne sont pas rangés. */
function lite(g) {
  return {
    flights: g.flights,
    minutes: g.minutes,
    unknownMinutes: g.unknownMinutes
  };
}
