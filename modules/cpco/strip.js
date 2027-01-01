// V3 cpco — la frise de « Mes disponibilités », le calcul pur (SOG-1017, lot P3) : d'une souris tirée à des plages. Ni page, ni stockage ; rien ne lève.
// Ce que ces plages DEVIENNENT dans la semaine (réunies, remplacées) n'est pas ici : dispos.js layRanges, la règle de la feuille aussi.
//
//   STEP                       → le pas, en minutes (30, celui de la feuille).
//   partsOf(start, end, mon)   → les morceaux d'une plage (ms), un par jour touché : [{ day (0 à 6), from, to (heures, 0 à 24) }].
//   draggedRanges(g, to, mon)  → les plages que le geste g donne quand la souris vise to, [] s'il ne change rien.
//       g  : { kind: 'new', from: { day, min }, cat } (tirer dans le vide), { kind: 'move' | 'start' | 'end', from, held: { start, end, cat } }
//            (déplacer une plage, tirer son début, tirer sa fin) ;
//       to : { day, min } — min de 0 à 1440, au pas. 'new' : la même plage sur chaque jour traversé. Un bord peut viser un autre jour : la plage
//            passe minuit. Toujours dans la semaine, au moins un pas, au plus une journée (la feuille ne sait pas dire davantage ; une plage plus
//            longue, lue d'un ancien fichier, se déplace entière et ne s'allonge pas).
import {
  minuteOf,
  textOf
} from './dispos.js';

const MIN = 6e4,
  HOUR = 36e5,
  DAY = 864e5,
  WEEK = 7 * DAY;
export const STEP = 30;

export const partsOf = (start, end, mon) => Array.from({
  length: 7
}, (_, day) => ({
  day,
  from: Math.max(0, (start - mon - day * DAY) / HOUR),
  to: Math.min(24, (end - mon - day * DAY) / HOUR)
})).filter(p => p.from < p.to);

const between = (x, a, b) => Math.min(b, Math.max(a, x));
const range = (a, b, cat) => ({
  start: textOf(a),
  end: textOf(b),
  cat
});

export function draggedRanges(g, to, mon) {
  const at = p => mon + p.day * DAY + p.min * MIN;
  if (g.kind === 'new') {
    const a = Math.min(g.from.min, to.min),
      b = Math.max(g.from.min + STEP, to.min),
      first = Math.min(g.from.day, to.day);
    return Array.from({
      length: Math.abs(to.day - g.from.day) + 1
    }, (_, i) => range(mon + (first + i) * DAY + a * MIN, mon + (first + i) * DAY + b * MIN, g.cat));
  }
  const a = minuteOf(g.held.start),
    b = minuteOf(g.held.end),
    most = Math.max(DAY, b - a);
  let s = a,
    e = b;
  if (g.kind === 'move') {
    const by = between(at(to) - at(g.from), mon - a, mon + WEEK - b);
    s += by;
    e += by;
  } else if (g.kind === 'start') s = between(at(to), Math.max(mon, b - most), b - STEP * MIN);
  else e = between(at(to), a + STEP * MIN, Math.min(mon + WEEK, a + most));
  return s === a && e === b ? [] : [range(s, e, g.held.cat)];
}
