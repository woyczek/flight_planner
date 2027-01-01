// V3 cpco — la journée du Centre (SOG-1018, lot P4) : un jour heure par heure, et ce qui reste à y régler. Le calcul pur : ni page, ni lecture,
// ni écriture ; la Semaine (week_view.js) donne ce qu'elle a lu, day_view.js dessine.
//
//   itemsOf(doc, week) → [x] : les affectations de la semaine dans la forme que la règle des brouillons juge (drafts.js factsOf, weeksOf), une par
//     pilote affecté à une mission : { id, mission, value, lines, end, start } ; start : le décollage, ou l'heure où l'astreinte est prête.
//   daysOf({ doc, week, facts, now, weekOf, cats, open }) → sept jours [{ day, missions, todo }], lundi d'abord.
//     facts : celui de drafts.js, la SEULE règle de « pris », « libre » et « sans convoyeur » ; open : les missions sans pilote (todo.js unassignedOf),
//     ou null tant que le registre n'est pas lu.
//     missions : [{ id, title, bars }] par première heure. bars : [{ kind, p, from, to, known, route, type, registration, warn }] par heure ; kind
//     'mission', 'standby', 'ferry', 'noferry' (un convoyage sans convoyeur), 'open' (une mission retirée à son pilote, à son heure d'alors) ;
//     known : la fin est connue (une astreinte) ; warn : ce vol a quelque chose à régler.
//     todo : [{ k, m, … }] par heure, une ligne par chose à régler ; m, la mission de la ligne :
//       'twice' { who, a, b } : un pilote ou un aéronef pris par deux missions, a avant b, chacune { m, at } — dit une fois par jour ;
//       'same' { who, p, q } : un aéronef donné à deux pilotes de la même mission ;
//       'apart' { a, b } : un convoyage auquel deux affectations de la mission, ou celle du convoyeur, donnent deux heures ; la plus tôt et la plus
//         tard, chacune { p, at }. Un tel vol ne se déplace pas (move.js) : la ligne dit pourquoi (SOG-1042) ;
//       'never' { p } : rien de déclaré de la semaine ; 'notFree' { p, at } ; 'until' { p, at } ; 'ferry' { at }, null sans heure.
//     Un vol parti reste dessiné et n'a plus rien à régler. Un pilote dont le fichier ne se lit pas n'est accusé de rien : la Semaine le nomme.
//   restOf(open) → combien de missions n'ont ni pilote ni heure : elles ne sont d'aucun jour.
//   withdrawnIn(doc, week) → vrai quand une mission de la semaine a été retirée à un pilote : il faut alors le registre pour la montrer.
//   dayText(ms), dayOfText(texte) → un jour dans une adresse, « 2026-12-23 » ; NaN pour autre chose.
// Le fichier des affectations est une entrée NON FIABLE : chaque ligne passe par lineOf de Missions, les heures sont finies, rien ne lève.
import * as D from './dispos.js';
import {
  lineOf,
  occupationsOf,
  LINES_MAX,
  OCCUPY_MS
} from '../missions/assigned.js'; // le SEUL lecteur d'une ligne, et ce qui occupe un pilote
import {
  triOf
} from '../../frame/lib/mission.js';
import {
  own
} from '../../frame/lib/untrusted.js';
import {
  journalOf
} from './journal.js'; // les lignes retirées

const DAY = 864e5,
  WEEK = 7 * DAY,
  ICAO = /^[A-Z0-9]{4}$/;

/** Une heure ISO en ms, ou NaN. */
const ms = v => typeof v === 'string' ? Date.parse(v) : NaN;
const adOf = v => typeof v === 'string' && ICAO.test(v.toUpperCase()) ? v.toUpperCase() : '';

/** Les lignes non annulées de l'index : { raw, l (relue par Missions), pilot }. */
function linesIn(doc) {
  const list = own(doc, 'assignments'),
    out = [];
  for (const raw of Array.isArray(list) ? list.slice(0, LINES_MAX) : []) {
    const pilot = triOf(own(raw, 'pilot'));
    let l = null;
    try {
      l = pilot && lineOf(raw, pilot, -Infinity); // jamais écartée comme passée
    } catch {
      l = null;
    }
    if (l) out.push({
      raw,
      l,
      pilot
    });
  }
  return out;
}

/** Le convoyage que porte une ligne de mission, ou sa ligne à part ; null sans convoyage. */
function ferryOf(line, convoys) {
  const f = own(line.raw, 'ferry'),
    pilot = triOf(own(f, 'pilot')) || convoys[0]?.pilot || '',
    at = own(f, 'takeoff');
  return pilot || line.l.ferryOpen ? {
    pilot,
    takeoff: typeof at === 'string' ? at : convoys[0]?.l.takeoff ?? null,
    from: adOf(own(f, 'from')),
    to: adOf(own(f, 'to')) || line.l.departure
  } : null;
}

/** Voir l'en-tête ; until : jusqu'où un départ compte (la fin de la semaine). */
export function itemsOf(doc, week, until = D.weekStart(week) + WEEK) {
  const mon = D.weekStart(week),
    lines = linesIn(doc),
    convoys = new Map(), // « mission|pilote servi » → ses lignes de convoyage
    out = [];
  if (!Number.isFinite(mon)) return out;
  for (const y of lines) {
    const key = `${y.l.mission}|${y.l.forPilot || y.pilot}`;
    if (y.l.role === 'convoyage' && !(convoys.get(key)?.length >= 5)) convoys.set(key, [...convoys.get(key) || [], y]);
  }
  for (const x of lines) {
    if (x.l.role !== 'mission') continue;
    const ready = ms(x.l.standby?.readyAt),
      start = Number.isFinite(ready) ? ready : ms(x.l.takeoff);
    if (!(start >= mon && start < until)) continue;
    const id = `${x.l.mission}|${x.pilot}`,
      served = convoys.get(id) || [];
    out.push({
      id,
      mission: {
        id: x.l.mission,
        departure: x.l.departure
      },
      value: {
        pilot: x.pilot,
        takeoff: new Date(start).toISOString(),
        registration: x.l.registration,
        type: x.l.type,
        ferry: ferryOf(x, served)
      },
      lines: [x.raw, ...served.map(y => y.raw)],
      end: Number.isFinite(ready) ? ms(x.l.standby.endAt) : NaN,
      start
    });
  }
  return out;
}

/** Les convoyages d'une mission qui n'ont pas la même heure partout : une ligne à régler chacun (SOG-1042). Un convoyage est celui d'un convoyeur pour
 *  une mission ; son heure est dite par l'affectation de chaque pilote qu'il sert et par sa propre ligne. De chaque pilote, la première ligne. */
function apartIn(doc, items, now) {
  const flights = new Map(), // « mission|convoyeur » → { m, pilot, says: pilote → l'heure qu'il lit }
    told = (f, p, at) => f.says.has(p) || f.says.set(p, at),
    seen = new Set();
  for (const x of items) {
    if (![undefined, '', 'mission'].includes(own(x.lines[0], 'role')) || seen.has(x.id))
      continue; // un rôle inventé n'est l'affectation de personne
    seen.add(x.id);
    const pilot = x.value.ferry?.pilot,
      m = x.mission.id,
      key = `${m}|${pilot}`;
    if (!pilot || x.start < now) continue;
    const f = flights.get(key) || {
      m,
      pilot,
      says: new Map()
    };
    told(f, x.value.pilot, ms(x.value.ferry.takeoff));
    flights.set(key, f);
  }
  for (const y of flights.size ? linesIn(doc) : []) {
    const f = y.l.role === 'convoyage' && flights.get(`${y.l.mission}|${y.pilot}`);
    if (f) told(f, y.pilot, ms(y.l.takeoff));
  }
  return [...flights.values()].flatMap(f => {
    const says = [...f.says].map(([p, at]) => ({
        p,
        at
      })).filter(s => Number.isFinite(s.at)),
      hours = says.map(s => s.at),
      [first, last] = [Math.min(...hours), Math.max(...hours)];
    if (!says.length || first === last || last < now) return [];
    return [{
      k: 'apart',
      m: f.m,
      pilot: f.pilot,
      a: says.find(s => s.at === first),
      b: says.find(s => s.at === last),
      at0: first >= now ? first : last,
      key: `apart|${f.m}|${f.pilot}`
    }];
  });
}

/** Ce qui se dessine : { mission, title, bar }, toute heure confondue. */
function barsOf(doc, items, mon) {
  const out = [],
    titles = new Map(),
    flights = new Map(items.map(x => [x.id, x.value])),
    add = (mission, bar) => out.push({
      mission,
      bar: {
        known: false,
        route: '',
        type: '',
        registration: '',
        ...bar
      }
    });
  for (const x of linesIn(doc)) titles.set(x.l.mission, titles.get(x.l.mission) || x.l.title);
  for (const [p, list] of Object.entries(occupationsOf(doc, {
      from: mon,
      to: mon + 2 * WEEK // un convoyage de la semaine pour une mission de la suivante
    }))) {
    const seen = new Set();
    for (const o of list) {
      if (o.kind === 'ferry') {
        add(o.mission, {
          kind: 'ferry',
          p,
          from: o.ferryAt ?? o.from,
          to: o.to,
          route: o.route || ''
        });
        continue;
      }
      if (seen.has(o.mission)) continue; // ses deux intervalles portent les mêmes heures
      seen.add(o.mission);
      const standby = o.kind === 'standby',
        start = standby ? o.readyAt : o.takeoff,
        v = flights.get(`${o.mission}|${p}`);
      add(o.mission, {
        kind: o.kind,
        p,
        from: start,
        to: standby ? o.endAt : start + OCCUPY_MS,
        known: standby,
        type: v?.type || '',
        registration: v?.registration || ''
      });
      if (Number.isFinite(o.ferryAt)) add(o.mission, {
        kind: 'ferry',
        p,
        from: o.ferryAt,
        to: Math.min(o.ferryAt + OCCUPY_MS, start),
        route: o.route || ''
      });
    }
  }
  for (const x of items) {
    const f = x.value.ferry,
      at = ms(f?.takeoff);
    if (f && !f.pilot && Number.isFinite(at)) add(x.mission.id, {
      kind: 'noferry',
      p: '',
      served: x.value.pilot, // le pilote qu'il sert
      from: at,
      to: at < x.start ? Math.min(at + OCCUPY_MS, x.start) : at + OCCUPY_MS,
      route: f.from && f.to ? `${f.from} → ${f.to}` : ''
    });
  }
  return {
    bars: out,
    titles
  };
}

/** L'heure qu'avait une mission retirée à son pilote, ou null. */
const heldAt = m => m.withdrawn ? m.withdrawn.takeoff ?? m.withdrawn.readyAt : null;

/** Voir l'en-tête. */
export const restOf = open => (open || []).filter(m => heldAt(m) === null).length;

/** Voir l'en-tête. */
export function withdrawnIn(doc, week) {
  const mon = D.weekStart(week);
  return journalOf(doc).some(e => e.role === 'mission' && e.action === 'withdrawn' && (e.takeoff ?? e.readyAt) >= mon && (e.takeoff ?? e
    .readyAt) < mon + WEEK);
}

/** Un constat de la règle, avec l'heure du vol qu'il concerne (at0) : la ligne à régler, ou null. */
function rowOf(f, x, blank) {
  const m = x.mission.id;
  if (f.k === 'pilot' || f.k === 'aircraft') {
    const mine = {
        m,
        at: f.own
      },
      other = {
        m: f.m,
        at: f.k === 'pilot' ? f.hit : f.at
      },
      who = f.k === 'pilot' ? f.p : f.r,
      one = who.replace(/[^A-Z0-9]/gi, ''); // « F-ZXCA » et « FZXCA » : le même aéronef
    if (f.m === m) {
      const [p, q] = [x.value.pilot, f.p].sort();
      return {
        k: 'same',
        m,
        who,
        p,
        q,
        at0: f.own,
        key: `${one}|${m}|${p}|${q}`
      };
    }
    const [a, b] = [mine, other].sort((y, z) => y.at - z.at || y.m.localeCompare(z.m));
    return {
      k: 'twice',
      m,
      who,
      a,
      b,
      at0: f.own,
      key: `${one}|${a.m}|${b.m}`
    };
  }
  if (f.k === 'ferry') {
    const at = Number.isFinite(f.at) ? f.at : null;
    return {
      k: 'ferry',
      m,
      at,
      at0: at ?? x.start,
      key: `ferry|${x.id}`
    };
  }
  return f.k === 'notFree' || f.k === 'until' ? {
    k: f.k === 'notFree' && blank(x) ? 'never' : f.k,
    m,
    p: f.p,
    at: f.at,
    at0: x.start,
    key: `${f.k}|${x.id}`
  } : null;
}

/** Voir l'en-tête. */
export function daysOf({
  doc,
  week,
  facts,
  now = Date.now(),
  weekOf = () => undefined,
  cats,
  open = null
}) {
  const mon = D.weekStart(week);
  if (!Number.isFinite(mon)) return [];
  const items = itemsOf(doc, week, mon + 2 * WEEK),
    days = Array.from({
      length: 7
    }, (_, k) => ({
      day: mon + k * DAY,
      missions: new Map(),
      todo: new Map()
    })),
    dayAt = at => days[Math.floor((at - mon) / DAY)],
    warned = new Set(), // « mission|pilote|genre » d'un vol qui a quelque chose à régler
    /** Vrai quand ce pilote n'a rien déclaré de la semaine : pas de fichier, ou aucune plage. */
    blank = x => {
      const file = weekOf(x.value.pilot, week);
      return file === null || D.readWeek(file, {
        tri: x.value.pilot,
        week,
        cats
      })?.ranges.length === 0;
    };

  for (const x of items) {
    if (x.start < now) continue; // parti
    for (const f of facts(x)) {
      const row = rowOf(f, x, blank),
        d = row && row.at0 >= now ? dayAt(row.at0) : null;
      if (!d) continue;
      // le vol en cause : la mission de son pilote, ou le convoyage d'avant, volé ou non
      const flier = f.k === 'pilot' ? f.p : f.k === 'ferry' || row.at0 !== x.start ? x.value.ferry?.pilot : x.value.pilot;
      warned.add(!flier ? `${x.mission.id}|${x.value.pilot}|noferry` : `${x.mission.id}|${flier}|${row.at0 === x.start ? 'own' : 'ferry'}`);
      const had = d.todo.get(row.key);
      if (!had || row.at0 < had.at0) d.todo.set(row.key, row); // une paire est vue de ses deux côtés : la première mission la porte
    }
  }

  for (const row of apartIn(doc, items, now)) {
    const d = dayAt(row.at0);
    if (!d) continue;
    d.todo.set(row.key, row);
    warned.add(`${row.m}|${row.pilot}|ferry`);
  }

  const {
    bars,
    titles
  } = barsOf(doc, items, mon);
  for (const m of open || []) {
    const at = heldAt(m);
    if (at === null) continue;
    titles.set(m.id, m.title);
    bars.push({
      mission: m.id,
      bar: {
        kind: 'open',
        p: '',
        from: at,
        to: at + OCCUPY_MS,
        known: false,
        route: '',
        type: '',
        registration: ''
      }
    });
  }
  for (const {
      mission,
      bar
    }
    of bars)
    for (const d of days) {
      // un vol est du jour où il part ; une astreinte, de chaque jour qu'elle couvre
      if (!(bar.from < d.day + DAY && (bar.from >= d.day || (bar.known && bar.to > d.day)))) continue;
      const g = d.missions.get(mission) || {
        id: mission,
        title: titles.get(mission) || '',
        bars: []
      };
      const kind = bar.kind === 'noferry' ? `${bar.served}|noferry` : `${bar.p}|${bar.kind === 'ferry' ? 'ferry' : 'own'}`;
      g.bars.push({
        ...bar,
        warn: warned.has(`${mission}|${kind}`)
      });
      d.missions.set(mission, g);
    }
  return days.map(d => ({
    day: d.day,
    missions: [...d.missions.values()].map(g => ({
      ...g,
      bars: g.bars.sort((a, b) => a.from - b.from || a.p.localeCompare(b.p))
    })).sort((a, b) => a.bars[0].from - b.bars[0].from || a.id.localeCompare(b.id)),
    todo: [...d.todo.values()].sort((a, b) => a.at0 - b.at0 || a.m.localeCompare(b.m))
  }));
}

/** Voir l'en-tête. */
export const dayText = day => new Date(day).toISOString().slice(0, 10);

/** Voir l'en-tête. */
export function dayOfText(text) {
  const at = /^\d{4}-\d\d-\d\d$/.test(text || '') ? Date.parse(`${text}T00:00:00Z`) : NaN;
  return Number.isFinite(at) && dayText(at) === text && D.isoWeek(at) ? at : NaN; // jamais le 30 février
}
