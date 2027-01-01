// V3 cpco — « Libres ensemble » (SOG-1015, lot P1) : quand, dans la semaine, plusieurs pilotes sont-ils libres EN MÊME TEMPS, et qui ? Le calcul
// pur : ni page, ni stockage, ni réseau. Rien n'est jamais écrit.
//
// « Libre » n'est pas redéfini ici : ce sont les morceaux découverts de free.js (gapsOf : les plages qui ouvrent un thème, moins les
// occupations), deux heures au moins (OCCUPY_MS), bornes [début, fin[. Ce fichier croise ceux des pilotes, sur la semaine entière.
//
//   slotsOfWeek({ models, occupied, cats }) → [{ a, b, day, whole, pilots, controllers, theme }], par heure de début
//     · models : Map trigramme → semaine relue (dispos.js readWeek) ou null ; occupied : week.js occupationsOfWeek ; cats : les catégories.
//     · une plage commune : un équipage d'au moins MIN_PILOTS pilotes, chacun libre du début à la fin, deux heures au moins, aussi longue
//       que possible. L'équipage le plus nombreux d'abord (à égalité : la plus longue, puis la plus tôt) ; une suivante ne garde que ses
//       heures pas encore montrées, quand elles font deux heures (mercredi : ABC et PQR 18–22Z, GHI 18–20Z → 18–20Z à 3, 20–22Z à 2) ;
//       sinon elle est montrée ENTIÈRE et deux lignes se recoupent (jeudi : ABC 18–21Z, JKL 18–22Z, STU 20–22Z → 18–21Z à ABC et JKL,
//       20–22Z à JKL et STU) : aucune plage de deux heures n'est perdue.
//     · un seuil plus haut ne fait que retirer des lignes, il n'en change aucune : la vue filtre sur pilots.length.
//     · day : le jour où elle commence (minuit UTC, ms) ; une plage qui passe minuit est de ce jour ; une de plus de 24 heures est coupée
//       par jour, comme free.js coupe une plage ; whole : la journée entière.
//     · pilots, controllers : [{ p, a, b, day, whole, cat }], par trigramme — SES heures libres (qui commence avant, qui finit après) et
//       la catégorie qui les ouvre. Un contrôleur : libre dans une catégorie de type « atc » qui ouvre un thème (« Contrôle en
//       exercice »), deux heures au moins sur la plage ; il ne compte pas comme pilote. « Contrôle hors compagnie » n'ouvre rien : ni l'un ni l'autre.
//     · theme : la catégorie que TOUS ouvrent en entier (la plus étroite de l'équipage), null s'il n'y en a pas.
//   crewOf({ models, occupied, cats }, a, b) → les trigrammes des pilotes (pas des contrôleurs) libres de a à b.
//   slotText({ a, b }) / slotOf(text) → « 2026-12-23T18:00/2026-12-23T20:00 », la plage dans une adresse, et sa relecture : { a, b, day, whole }
//     ou null (non fiable : la minute, deux heures au moins, 24 au plus).
//   slotAt(slot) → la valeur `at` du formulaire de Missions (assign.js askedOf) : son début, ou le jour seul pour une journée entière.
//   minOf(v) → le seuil relu, MIN_PILOTS à MAX_PILOTS, MIN_PILOTS d'office.
import * as D from './dispos.js'; // les catégories, les semaines, la minute UTC
import {
  OCCUPY_MS,
  DOMAINS,
  piecesOfWeek,
  spansOf,
  gapsOf,
  sharesTheme
} from './free.js'; // « libre » : la règle, une seule fois

const DAY = 864e5;

/** Les seuils qu'on peut choisir : « Au moins 2 pilotes » … « Au moins 8 pilotes ». */
export const MIN_PILOTS = 2,
  MAX_PILOTS = 8;

/** Le seuil relu (voir l'en-tête). */
export const minOf = v => Number.isInteger(v) && v >= MIN_PILOTS && v <= MAX_PILOTS ? v : MIN_PILOTS;

/** Le jour et la journée entière d'un intervalle. */
const dayed = x => {
  const day = Math.floor(x.a / DAY) * DAY;
  return {
    ...x,
    day,
    whole: x.a === day && x.b === day + DAY
  };
};

/** Les morceaux libres de chaque pilote, { fly, ctl } : [{ p, a, b, pieces }] (pieces : les plages qui les ouvrent). */
function gapsOfAll({
  models,
  occupied,
  cats
}) {
  const fly = [],
    ctl = [];
  for (const [p, model] of models instanceof Map ? models : []) {
    const all = piecesOfWeek(model),
      spans = spansOf(occupied, p),
      isAtc = x => D.catById(cats, x.cat)?.type === 'atc';
    for (const [out, pieces] of [
        [fly, all.filter(x => !isAtc(x))],
        [ctl, all.filter(isAtc)]
      ])
      for (const g of gapsOf(pieces, spans, cats))
        if (g.b - g.a >= OCCUPY_MS) out.push({
          p,
          a: g.a,
          b: g.b,
          pieces
        });
  }
  const order = (x, y) => x.a - y.a || y.b - x.b;
  return {
    fly: fly.sort(order),
    ctl: ctl.sort(order)
  };
}

/** Les morceaux qui couvrent [a, b[, un par pilote, par trigramme. */
function covering(fly, a, b) {
  const by = new Map();
  for (const g of fly) {
    if (g.a > a) break; // triés par début
    if (g.b >= b && !by.has(g.p)) by.set(g.p, g);
  }
  return [...by.values()].sort((x, y) => x.p.localeCompare(y.p));
}

/** Toutes les plages communes, aussi longues que possible : [{ a, b, n }] (n : l'effectif). Pour chaque début d'un morceau, ceux en cours
 *  par fin décroissante : chaque fin donne un effectif, gardé si l'un d'eux commence là (sinon la plage serait plus longue vers l'avant). */
function candidates(fly) {
  const out = [];
  let live = [];
  for (let i = 0; i < fly.length;) {
    const a = fly[i].a;
    while (i < fly.length && fly[i].a === a) live.push(fly[i++]);
    live = live.filter(g => g.b - a >= OCCUPY_MS);
    const by = new Map(); // un pilote compte une fois : son morceau qui finit le plus tard ; starts : l'un des siens commence là
    for (const g of live) {
      const m = by.get(g.p);
      if (!m || g.b > m.b) by.set(g.p, {
        b: g.b,
        starts: g.a === a
      });
    }
    const ends = [...by.values()].sort((x, y) => y.b - x.b);
    let starts = false;
    for (let n = 0; n < ends.length; n++) {
      starts ||= ends[n].starts;
      if (starts && n + 1 >= MIN_PILOTS && ends[n + 1]?.b !== ends[n].b) out.push({
        a,
        b: ends[n].b,
        n: n + 1
      });
    }
  }
  return out;
}

/** Ce que `seen` (des intervalles disjoints, par début) laisse découvert de [a, b[. */
function uncovered(seen, a, b) {
  const out = [];
  let cur = a;
  for (const s of seen) {
    if (s.b <= cur) continue;
    if (s.a >= b) break;
    if (s.a > cur) out.push({
      a: cur,
      b: s.a
    });
    cur = s.b;
  }
  if (cur < b) out.push({
    a: cur,
    b
  });
  return out;
}

/** `seen` avec [a, b[ en plus, toujours disjoints et par début. */
function covered(seen, a, b) {
  const out = [];
  for (const s of seen) {
    if (s.b < a || s.a > b) out.push(s);
    else {
      a = Math.min(a, s.a);
      b = Math.max(b, s.b);
    }
  }
  out.push({
    a,
    b
  });
  return out.sort((x, y) => x.a - y.a);
}

/** Une plage de plus de 24 heures, coupée par jour ; un bout de moins de deux heures n'en est pas une. */
function byDay(x) {
  if (x.b - x.a <= DAY) return [x];
  const out = [];
  for (let day = Math.floor(x.a / DAY) * DAY; day < x.b; day += DAY) out.push({
    a: Math.max(x.a, day),
    b: Math.min(x.b, day + DAY)
  });
  return out.filter(y => y.b - y.a >= OCCUPY_MS);
}

/** La catégorie que toutes ouvrent en entier (voir l'en-tête), la plus étroite d'abord : une liste de thèmes, des préférences, un domaine, tout. */
function themeOf(ids, cats) {
  const list = [...new Set(ids)].map(id => D.catById(cats, id)).filter(Boolean),
    rank = c => Array.isArray(c.open) ? 0 : c.open.startsWith('prefs:') ? 1 : c.open === 'all' ? 3 : 2,
    themes = c => Array.isArray(c.open) ? c.open : DOMAINS[c.open.split(':')[1]] || [],
    /** c ouvre-t-elle tout ce qu'ouvre n ? */
    holds = (c, n) => c === n || c.open === 'all' || n.open !== 'all' && (c.open === n.open || themes(n).length > 0 && themes(n).every(x =>
      sharesTheme(
        c, {
          open: [x]
        })));
  return list.sort((x, y) => rank(x) - rank(y)).find(n => list.every(c => holds(c, n)))?.id ?? null;
}

/** Un pilote d'une plage : SES heures (ramenées au jour de la plage au-delà de 24 heures) et la catégorie qui les ouvre à son début. */
function member(g, line) {
  const long = g.b - g.a > DAY,
    hit = g.pieces.filter(x => x.a < line.b && x.b > line.a),
    first = hit.find(x => x.a <= line.a) || hit[0];
  return {
    p: g.p,
    ...dayed(long ? {
      a: Math.max(g.a, line.day),
      b: Math.min(g.b, Math.max(line.b, line.day + DAY))
    } : {
      a: g.a,
      b: g.b
    }),
    cat: first?.cat ?? ''
  };
}

/** Les plages communes de la semaine (voir l'en-tête). */
export function slotsOfWeek({
  models,
  occupied,
  cats
} = {}) {
  const {
    fly,
    ctl
  } = gapsOfAll({
    models,
    occupied,
    cats
  });
  let seen = [];
  const lines = [];
  for (const s of candidates(fly).sort((x, y) => y.n - x.n || (y.b - y.a) - (x.b - x.a) || x.a - y.a)) {
    const left = uncovered(seen, s.a, s.b);
    if (!left.length) continue;
    const parts = left.every(x => x.b - x.a >= OCCUPY_MS) ? left : [s];
    for (const x of parts) lines.push(...byDay(x));
    seen = covered(seen, s.a, s.b);
  }
  return lines.sort((x, y) => x.a - y.a || x.b - y.b).map(x => {
    const line = dayed({
        a: x.a,
        b: x.b
      }),
      crew = covering(fly, x.a, x.b),
      by = new Map();
    for (const g of ctl)
      if (!by.has(g.p) && Math.min(g.b, x.b) - Math.max(g.a, x.a) >= OCCUPY_MS) by.set(g.p, g);
    return {
      ...line,
      pilots: crew.map(g => member(g, line)),
      controllers: [...by.values()].sort((g, h) => g.p.localeCompare(h.p)).map(g => member(g, line)),
      theme: themeOf(crew.flatMap(g => g.pieces.filter(y => y.a < x.b && y.b > x.a && D.opensMission(D.catById(cats, y.cat))).map(y => y
        .cat)), cats)
    };
  });
}

/** Les pilotes libres de a à b (voir l'en-tête). */
export const crewOf = (week, a, b) => covering(gapsOfAll(week).fly, a, b).map(g => g.p);

/** La plage dans une adresse. */
export const slotText = s => `${D.textOf(s.a)}/${D.textOf(s.b)}`;

/** La plage relue d'une adresse (voir l'en-tête). */
export function slotOf(text) {
  const [x, y, more] = typeof text === 'string' && text.length <= 40 ? text.split('/') : [],
    a = D.minuteOf(x),
    b = D.minuteOf(y);
  return more === undefined && b - a >= OCCUPY_MS && b - a <= DAY ? dayed({
    a,
    b
  }) : null;
}

/** L'instant que reçoit le formulaire de Missions (voir l'en-tête). */
export const slotAt = s => s.whole ? D.textOf(s.a).slice(0, 10) : `${D.textOf(s.a)}:00Z`;
