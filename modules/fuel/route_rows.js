// V3 fuel — SOG-1005, the route helper of the route field: what can be written at the cursor, and how a line taken changes the
// text. No DOM, no storage, no network of its own. It reads NOTHING of the route itself: words are classified by tokenize, and the
// points, rules and airways come from routeModel (frame/lib), the one reader of item 15.
// Interface (what the page calls; the aeronautical base and the places around a point are handed to it):
//   createRouteHelp({ base, near }) -> {
//     suggest(input, t) -> { v, ctx, env, view: { title, rows }, convert }   input = { text, caret, selEnd, dep, names, plan, mode, known }
//     take(found, row)  -> { text, caret, end, mode, after } | null           the field once a line of `found` is taken
//     place(input, p)   -> the same, for a place touched on the map
//     scene(input)      -> what the map draws                                 input = { text, dep, arr, known }
//   }
//   glueSlash(taken, value), skeleton(kind, t), holesOf(text), withoutHoles(text), insertOf(place), blankRoute(text, dep, arr),
//   endOfRoute(text, arr)
//   and the steps of the above, one function each: withDeparture, contextAt, envOf, rowsFor, applyRow
// A row: { type, value (what tells the lines apart), main, what, name, where, note, insert, place }.
import {
  tokenize,
  icaoCoord
} from '../../frame/lib/route_text.js';
import {
  routeModel,
  flightRules,
  AIRWAY_WORD
} from '../../frame/lib/route_model.js';
import {
  rhumbNm,
  rhumbCourse
} from '../../frame/lib/geo.js';
import {
  TEXTS as TX
} from './route_help_texts.js';

export const MAX_ROWS = 7;
/** Places shown on an empty word; the two lines left are for the actions. */
const NEAR_ROWS = 5;

const HOLE = /‹([^‹›]*)›/g,
  // a name between quotes, single or double, is one word, spaces included. A single quote closes before a space only, so that a
  // name with an apostrophe in it stays one name
  WORD = /["“«][^"”»]*["”»]?|['‘’](?:[^'‘’]|['‘’](?![\s,]|$))*['‘’]?|[^\s,"“«]+/g,
  SPEEDS = ['N0090', 'N0100', 'N0120', 'N0140', 'N0160', 'N0180', 'N0220', 'N0250', 'N0300', 'N0350', 'N0420', 'N0450', 'K0180',
    'K0220', 'M074', 'M078', 'M082'
  ],
  LEVELS = ['F045', 'F050', 'F055', 'F060', 'F065', 'F070', 'F075', 'F080', 'F085', 'F090', 'F095', 'F100', 'F110', 'F120', 'F140', 'F160',
    'F180',
    'F200', 'F240', 'F280', 'F320', 'F350', 'F370', 'F390', 'A015', 'A020', 'A025', 'A030', 'A035', 'A045'
  ],
  SPEED_DONE = /^(?:[NK]\d{4}|M\d{3})$/,
  SPEED_PART = /^(?:[NK]\d{0,4}|M\d{0,3})$/;

const fold = s => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toUpperCase();
/** A name as it is searched: hyphens and apostrophes typed or not. */
export const plain = s => fold(s).replace(/[-’' ]+/g, ' ').trim();
export const unquote = s => String(s || '').replace(/^["“«'‘’]/, '').replace(/["”»'‘’]$/, '').trim();
/** A reporting point or a commune has no word the reader takes: coordinates write it. */
const byCoords = p => p.kind === 'vrp' || p.kind === 'city';
const pad3 = n => String(n).padStart(3, '0');
/** The row texts of the caller's language; `t` is ctx.t of the screen. */
const sayWith = t => (key, v) => t(TX[key], v);

// ---------------------------------------------------------------- the text
export const holesOf = text => [...String(text || '').matchAll(HOLE)].map(m => ({
  label: m[1],
  start: m.index,
  end: m.index + m[0].length
}));
/** The text the reader sees: the blanks of a skeleton are not words of the route. */
export const withoutHoles = text => String(text || '').replace(/\/?‹[^‹›]*›/g, ' ').replace(/ {2,}/g, ' ').trim();

/** The blank in any of the four languages -> 'speed' | 'speedVfr' | 'point'. */
function holeKind(label) {
  for (const [kind, key] of [
      ['speedVfr', 'holeSpeedVfr'],
      ['speed', 'holeSpeed'],
      ['point', 'holePoint']
    ])
    if (TX[key].some(word => fold(word) === fold(label))) return kind;
  return '';
}

/** The skeleton of a Y or Z flight, its blanks in the pilot's language. */
export function skeleton(kind, t) {
  const say = sayWith(t),
    speed = `‹${say('holeSpeed')}›`,
    point = `‹${say('holePoint')}›`;
  return kind === 'Y' ? `${speed} ${point} ${point} VFR ` : `‹${say('holeSpeedVfr')}› ${point}/${speed} IFR ${point} `;
}

const wordsAt = text => [...String(text || '').matchAll(WORD)].map(m => ({
  w: m[0],
  start: m.index,
  end: m.index + m[0].length
}));

/** What a closed name is written as, when every answer writes the same word. */
export const converted = rows => rows.length && rows.every(r => r.place && r.insert === rows[0].insert) ? rows[0].insert : null;

/** What is at the cursor. A word is « at the cursor » from its second sign to just after its last one: the cursor put before a
 *  word (or before a blank) writes a NEW word there. */
export function contextAt(text, caret, selEnd = caret) {
  const words = wordsAt(text),
    holes = holesOf(text),
    hole = holes.find(h => caret === h.start && selEnd === h.end || caret > h.start && caret <= h.end),
    word = words.find(x => hole ? hole.start >= x.start && hole.end <= x.end : caret > x.start && caret <= x.end),
    start = word ? word.start : caret,
    end = word ? word.end : caret,
    raw = text.slice(start, end),
    slash = raw.indexOf('/'),
    ctx = {
      start,
      end,
      before: text.slice(0, start),
      after: text.slice(end),
      word: raw.toUpperCase(),
      prefix: hole ? '' : text.slice(start, caret).toUpperCase(),
      hole: hole || null,
      group: null,
      quoted: !hole && /^["“«'‘’]/.test(raw)
    };
  if (slash >= 0 && caret > start + slash) ctx.group = {
    point: raw.slice(0, slash).toUpperCase(),
    suffix: hole ? '' : text.slice(start + slash + 1, caret).toUpperCase(),
    at: start + slash + 1
  };
  else if (slash >= 0) { // before the « / »: only the point is rewritten, its group stays
    ctx.end = start + slash;
    ctx.word = raw.slice(0, slash).toUpperCase();
    ctx.kept = true;
  }
  return ctx;
}

/** The departure is typed in its own field: when the route does not begin with its code, the completion reads it as if it did.
 *  -> { text, caret, selEnd, added }; `added` characters are taken back from what applyRow returns (withoutDeparture). A first
 *  word being typed that begins the code of the departure is the pilot writing it: nothing is added. */
export function withDeparture(text, caret, selEnd, dep = '') {
  const code = String(dep || '').toUpperCase(),
    first = (wordsAt(text)[0]?.w || '').toUpperCase().split('/')[0],
    writing = first && first.length < code.length && code.startsWith(first) && caret <= first.length;
  if (!code || first === code || writing) return {
    text,
    caret,
    selEnd,
    added: 0
  };
  const added = code.length + 1;
  return {
    text: `${code} ${text}`,
    caret: caret + added,
    selEnd: selEnd + added,
    added
  };
}

export function withoutDeparture(out, added) {
  if (!out || !added) return out;
  const back = n => typeof n === 'number' ? Math.max(0, n - added) : n;
  return {
    ...out,
    text: out.text.slice(added),
    caret: back(out.caret),
    end: back(out.end),
    after: back(out.after)
  };
}

// ---------------------------------------------------------------- what the route says before the cursor
/** Where a bearing and distance from a beacon falls. The bearing written is magnetic: the variation at the beacon is added. */
export function fromBeacon(beacon, brg, nm, variation) {
  const t = (brg + variation) * Math.PI / 180,
    lat = +beacon.lat + nm * Math.cos(t) / 60,
    lon = +beacon.lon + nm * Math.sin(t) / (60 * Math.cos((+beacon.lat + lat) / 2 * Math.PI / 180));
  return {
    lat,
    lon
  };
}

/** The points of a route read, in order: the reader's, those by bearing and distance included (SOG-1004). */
function placedOf(model) {
  return model.tokens.filter(t => t.pt).map(t => t.pt);
}

export async function envOf(ctx, base, {
  dep = ''
} = {}) {
  const words = withoutHoles(ctx.before).split(/[\s,]+/).filter(Boolean),
    env = {
      first: !words.length,
      head: false, // the departure is the only word so far
      here: null, // the point before the cursor
      prev: null, // the point just written, when the word before is one
      afterRule: false,
      rule: null,
      airway: null,
      model: null
    };
  if (ctx.group) words.push(...withoutHoles(ctx.group.point).split(' ').filter(Boolean)); // what follows « / » follows its point
  if (!words.length) return env;
  const model = await routeModel(words.join(' '), {
    dep,
    base
  });
  env.model = model;
  const rules = flightRules(model.reading.rules, {
    dep
  });
  env.rule = rules ? rules.changes.length ? rules.changes.at(-1).rule : rules.start : null;
  const alone = words.length === 1 && (words[0].toUpperCase().split('/')[0] === dep || tokenize(words[0])[0]?.kind === 'coord');
  env.head = alone;
  env.here = placedOf(model).at(-1) || null; // the last thing placed
  const last = words.at(-1).toUpperCase(),
    token = tokenize(last)[0];
  if (token?.kind === 'name' && AIRWAY_WORD.test(token.id) && env.here && !env.here.radial) env.airway = token.id;
  env.afterRule = token?.form === 'rule';
  const isPoint = token && (token.kind === 'coord' || token.kind === 'name' && model.points.some(p => p.id === token.id));
  if (token?.form === 'brgdist' || isPoint) env.prev = {
    id: token.id,
    radial: token.form === 'brgdist',
    coord: token.kind === 'coord',
    group: last.includes('/'),
    dep: alone || token.id === dep
  };
  return env;
}

// ---------------------------------------------------------------- the rows
function speedSay(group, say) {
  if (group[0] === 'N') return `${+group.slice(1)} kt`;
  if (group[0] === 'K') return `${+group.slice(1)} km/h`;
  const mach = (+group.slice(1) / 100).toFixed(2);
  return `Mach ${say('sLevelV') === TX.sLevelV[1] ? mach : mach.replace('.', ',')}`;
}
const levelSay = (l, say) => l === 'VFR' ? say('sLevelV') : l[0] === 'F' ? say('sFl', {
  n: +l.slice(1)
}) : say('sAlt', {
  n: String(+l.slice(1) * 100).replace(/\B(?=(\d{3})+(?!\d))/g, '\u202f')
});

/** What a speed and level group means, in the pilot's language; '' when it is not one. */
export function sayGroup(group, t) {
  const say = sayWith(t),
    m = /^([NK]\d{4}|M\d{3})([FA]\d{3}|VFR)?$/.exec(group);
  return m ? [speedSay(m[1], say), m[2] ? levelSay(m[2], say) : ''].filter(Boolean).join(', ') : '';
}

const row = (type, value, main, more = {}) => ({
  type,
  value,
  main,
  ...more
});
const said = main => row('say', '@say', main);

/** A place of the list: its magnetic bearing and distance from the point before, and the word that writes it. */
function placeRow(p, here, variation, say) {
  const far = here ? rhumbNm(here, p) : null,
    mag = here ? ((Math.round(rhumbCourse(here, p) - variation) % 360) + 360) % 360 || 360 : null,
    insert = byCoords(p) ? icaoCoord(p.lat, p.lon) : p.id,
    kind = p.kind === 'navaid' ? say('kNavaid', {
      t: p.sub || 'VOR'
    }) : p.kind === 'ad' ? say('kAd') : p.kind === 'vrp' ? say('kVrp') : p.kind === 'city' ? say('kTown') : p.sub === 'ADHP' ? say(
      'kProc') : say('kPoint');
  return row('place', insert, p.id, {
    what: kind,
    name: p.name || '',
    where: far === null ? '' : `${pad3(mag)}° · ${far < 10 ? far.toFixed(1).replace('.', ',') : Math.round(far)} NM`,
    note: byCoords(p) ? say('asCoords', {
      c: insert
    }) : '',
    insert,
    place: p
  });
}

/** The line of a row, after its word. A place says where it is first: a phone cuts the end of the line. */
export const rowLabel = r => (r.type === 'place' || r.type === 'dist' ? [r.where, r.what, r.name, r.note] : [r.what, r.name, r.where,
  r.note
]).filter(Boolean).join(' · ');

/** The identifier and the name of a place as they are searched, made once: a list is filtered at every keystroke. */
const searched = p => p.searched || (p.searched = {
  id: fold(p.id),
  name: p.name ? ` ${plain(p.name)}` : ''
});

/** The places that answer the letters typed: the exact identifier first, then identifiers that begin with them, then (from two
 *  letters) names; the nearest first in each. */
export function matchPlaces(places, prefix, here) {
  const q = fold(prefix),
    inName = q.length >= 2 ? ` ${plain(q)}` : '',
    out = [];
  for (const p of places) {
    if (p.sub === 'ADHP' && q.length < 2) continue; // procedure points only when asked by name
    const {
      id,
      name
    } = searched(p), rank = !q ? 1 : id === q ? 0 : id.startsWith(q) ? 1 : inName && name.includes(inName) ? 2 : -1;
    if (rank < 0) continue;
    out.push({
      p,
      rank,
      far: here ? rhumbNm(here, p) : 0
    });
  }
  out.sort((a, b) => a.rank - b.rank || a.far - b.far || (a.p.id < b.p.id ? -1 : a.p.id > b.p.id ? 1 : 0));
  return out.map(x => x.p);
}

/** The airways around `centre`: those that pass by the point `here` first, with where each goes from there, then the others. */
function airwaysNear(segs, centre, here) {
  const out = new Map();
  for (const s of segs) {
    const close = n => Math.abs(n.lon - centre.lon) <= 3 && Math.abs(n.lat - centre.lat) <= 2;
    if (!close(s.a) && !close(s.b)) continue;
    const route = String(s.route || '').toUpperCase(),
      next = out.get(route) || out.set(route, new Set()).get(route),
      node = here && [s.a, s.b].find(n => n.id === here.id && rhumbNm(n, here) < 3);
    if (node) next.add((node === s.a ? s.b : s.a).id);
  }
  return [...out].map(([route, next]) => ({
    route,
    next: [...next]
  })).sort((a, b) => !a.next.length - !b.next.length || a.route.localeCompare(b.route));
}

/** The exit points of an airway from the entry point, in the order of the airway, each branch after the other. */
export function exitsOf(segs, route, entry) {
  const adj = new Map(),
    nodes = new Map();
  for (const s of segs.filter(x => x.route === route)) {
    for (const [a, b] of [
        [s.a, s.b],
        [s.b, s.a]
      ]) {
      nodes.set(a.id, a);
      (adj.get(a.id) || adj.set(a.id, []).get(a.id)).push(b.id);
    }
  }
  if (!adj.has(entry.id)) return [];
  const out = [],
    seen = new Set([entry.id]);
  for (const first of adj.get(entry.id)) {
    const queue = [
      [first, rhumbNm(entry, nodes.get(first)), 1]
    ];
    while (queue.length) {
      const [id, along, rank] = queue.shift();
      if (seen.has(id)) continue;
      seen.add(id);
      out.push({
        node: nodes.get(id),
        along,
        rank,
        way: first
      });
      for (const n of adj.get(id))
        if (!seen.has(n)) queue.push([n, along + rhumbNm(nodes.get(id), nodes.get(n)), rank + 1]);
    }
  }
  return out;
}

/** The planned value first, then its neighbours: seven lines cannot hold every speed or level. */
const nearestFirst = (list, value, target) => target > 0 ? [...list].sort((a, b) => Math.abs(value(a) - target) - Math.abs(value(b) -
    target)) :
  list;

/** The rules of the part a group belongs to, 'IFR' | 'VFR' | null: the « IFR » / « VFR » written at once after its point; else
 *  the rule in force at the cursor; else what a later change implies. A blank point still to name is a point. */
function partAt(after, rule) {
  const words = after.toUpperCase().replace(/\/‹[^‹›]*›/g, '').split(/[\s,]+/).filter(Boolean),
    next = words.findIndex(w => w === 'IFR' || w === 'VFR');
  if (next === 0) return words[0];
  if (rule) return rule;
  return next < 0 ? null : words[next] === 'VFR' ? 'IFR' : 'VFR';
}

/** Speed first, then level, both glued. `levels`: what may follow ('vfr': VFR only; 'ifr': a level; 'all'). */
function groupRows(typed, levels, say, t, plan, part) {
  const speed = /^([NK]\d{4}|M\d{3})/.exec(typed)?.[1];
  if (!speed) {
    if (typed && !SPEED_PART.test(typed)) return [said(say('speedFirst'))];
    const knots = s => s[0] === 'N' ? +s.slice(1) : s[0] === 'K' ? +s.slice(1) / 1.852 : +s.slice(1) * 5.8;
    return nearestFirst(SPEEDS.filter(s => s.startsWith(typed)), knots, plan.tasKt).map(s => {
      const word = levels === 'vfr' ? `${s}VFR` : s;
      return row(levels === 'vfr' ? 'group' : 'speed', word, word, {
        what: sayGroup(word, t),
        insert: word
      });
    });
  }
  const rest = typed.slice(speed.length),
    // AIP France, ENR 1.10: instrument flights keep the levels in tens, visual ones those in 5
    visual = ['VFR', ...LEVELS.filter(l => l.endsWith('5'))],
    all = levels === 'vfr' || part === 'VFR' ? visual : part === 'IFR' ? LEVELS.filter(l => l.endsWith('0')) : levels === 'ifr' ?
    LEVELS : ['VFR', ...LEVELS],
    feet = l => l === 'VFR' ? +plan.levelFt || 0 : +l.slice(1) * 100,
    hits = nearestFirst(all.filter(l => l.startsWith(rest)), feet, rest ? 0 : plan.levelFt);
  // a complete level that is not in the short list is offered all the same: it is what was typed
  if (/^[FA]\d{3}$/.test(rest) && !hits.includes(rest)) hits.unshift(rest);
  return hits.map(l => row('group', speed + l, speed + l, {
    what: sayGroup(speed + l, t),
    insert: speed + l
  }));
}

/** Radial and distance from a beacon, digit after digit; each line is tappable, so no digit need be typed. */
function radialRows(beacon, digits, variation, say) {
  const at = (brg, nm) => fromBeacon(beacon, brg, nm, variation);
  if (digits.length < 3) {
    const all = [];
    for (let b = digits ? 0 : 60; b <= 360; b += digits ? 5 : 60) all.push(pad3(b));
    return all.filter(b => b.startsWith(digits)).map(b => row('radial', `${beacon.id}${b}`, `${beacon.id}${b}`, {
      what: say('radial', {
        b
      }),
      insert: `${beacon.id}${b}`,
      from: beacon,
      ray: at(+b, 30)
    }));
  }
  const brg = +digits.slice(0, 3),
    typed = digits.slice(3);
  if (brg > 360) return [said(say('radialRange'))];
  let list = [5, 10, 15, 20, 30, 40, 60].map(pad3);
  if (typed.length === 2) list = Array.from({
    length: 10
  }, (_, i) => typed + i);
  if (typed.length === 3) list = [typed];
  return list.filter(d => d.startsWith(typed)).map(d => {
    const word = `${beacon.id}${pad3(brg)}${d}`;
    return row('dist', word, word, {
      what: say('radialDist', {
        b: pad3(brg),
        d: +d,
        p: beacon.id
      }),
      insert: word,
      from: beacon,
      ray: at(brg, +d),
      place: {
        id: word,
        ...at(brg, +d)
      }
    });
  });
}

/** The changes of rules and the other words that may follow the point just written. */
function actionRows(env, say) {
  const prev = env.prev,
    out = [],
    p = prev?.id;
  if (prev && !prev.dep) {
    if (env.rule !== 'VFR') out.push(row('word', 'VFR', 'VFR', {
      what: say('aVfrRest'),
      insert: 'VFR',
      typed: 'VFR'
    }));
    if (env.rule !== 'IFR') { // with its group first: the only form the AIP gives an example of
      if (!prev.group) out.push(row('ifrGroup', '@ifr', say('aIfrGroup'), {
        what: say('aIfrFrom', {
          p
        }),
        blank: say('holeSpeed'),
        typed: 'IFR'
      }));
      out.push(row('word', 'IFR', prev.group ? 'IFR' : say('aIfrOnly'), {
        what: say('aIfrRest'),
        insert: 'IFR',
        typed: 'IFR'
      }));
    }
    if (!prev.group) out.push(row('levelHere', '@level', say('aLevelHere'), {
      what: say('aChangeAt', {
        p
      }),
      typed: '/'
    }));
    // no direct between two points given as coordinates or by bearing and distance (AIP France, ENR 1.10)
    if (!prev.coord && !prev.radial) out.push(row('word', 'DCT', 'DCT', {
      what: say('aDct'),
      insert: 'DCT',
      typed: 'DCT'
    }));
  }
  if (env.head) out.push(row('mode', '@head', say('aHead'), {
    mode: 'group',
    typed: ''
  }));
  return out;
}

const unique = rows => {
  const seen = new Set();
  return rows.filter(r => r.type === 'say' || !seen.has(r.value) && seen.add(r.value));
};
const view = (title, rows) => ({
  title,
  rows: unique(rows).slice(0, MAX_ROWS)
});

/** A quoted name: every place and commune of that name. The code first, then the aerodrome whose name begins with it, then
 *  what is named exactly so and the commune the letters most likely mean, then the other names that begin so. */
function named(ctx, env, pool, variation, say) {
  const q = plain(unquote(ctx.prefix)),
    towns = q.length < 2 ? [] : pool.towns || [], // the likeliest first (route_near.js): that order is kept
    nameOf = p => plain(p.kind === 'city' ? p.id : p.name),
    tier = p => {
      if (p.kind !== 'city' && plain(p.id) === q) return 0;
      if (p.kind === 'ad' && nameOf(p).startsWith(q)) return 1;
      if (nameOf(p) === q || p === towns[0] && nameOf(p).startsWith(q)) return 2;
      return nameOf(p).startsWith(q) ? p.kind === 'city' ? 4 : 3 : 5;
    },
    answers = p => plain(p.id) === q || p.kind === 'ad' && plain(p.id).startsWith(q) || p.name && ` ${plain(p.name)}`.includes(` ${q}`),
    far = p => env.here && p.kind !== 'city' ? rhumbNm(env.here, p) : 0,
    hits = q.length < 2 ? [] : [...pool.places.filter(answers), ...towns].sort((a, b) => tier(a) - tier(b) || far(a) - far(b));
  return view(say('hByName'), hits.length ? hits.map(p => placeRow(p, env.here, variation, say)) : [said(say(q.length < 2 ? 'twoLetters' :
    'noPlace'))]);
}

/** The list at the cursor. `names`: { sid, star } of the two aerodromes; `plan`: { tasKt, levelFt }; `mode`: { kind, start }
 *  chosen by a line and valid for that word. */
export function rowsFor(ctx, env, pool, {
  t,
  mode = null,
  variation = 0,
  names = {},
  plan = {},
  around = null
}) {
  const say = sayWith(t),
    label = ctx.hole ? holeKind(ctx.hole.label) : '',
    prefix = ctx.prefix,
    here = env.here,
    on = mode && mode.start === ctx.start ? mode.kind : '',
    // only the lines that can be shown are written (twice seven: two places of one word make one line)
    places = (list, keep = () => true) => matchPlaces(list, prefix, here).filter(keep).slice(0, 2 * MAX_ROWS).map(p => placeRow(p, here,
      variation, say)),
    procRows = (list, what) => (list || []).filter(n => n.startsWith(prefix)).map(n => row('word', n, n, {
      what,
      insert: n
    }));
  if (ctx.quoted) return named(ctx, env, pool, variation, say);
  if (on === 'sid') return view(say('hSid'), procRows(names.sid, 'SID'));
  // « LFXC/07 » after the departure is its runway, not a speed
  if (ctx.group && env.prev?.dep && /^\d/.test(ctx.group.suffix)) return view('', []);
  // a speed and level group
  const typedGroup = ctx.group ? ctx.group.suffix : /^[NKM]\d/.test(prefix) && (env.head || env.first) ? prefix : null;
  if (label === 'speed' || label === 'speedVfr' || typedGroup !== null || on === 'group') {
    const levels = label === 'speedVfr' ? 'vfr' : ctx.group ? 'ifr' : 'all',
      typed = typedGroup ?? (on === 'group' ? prefix : ''),
      speed = /^([NK]\d{4}|M\d{3})/.exec(typed)?.[1] || '';
    return view(say(SPEED_DONE.test(speed) ? 'hLevel' : 'hSpeed'), groupRows(typed, levels, say, t, plan, partAt(ctx.after, env.rule)));
  }
  // a beacon and its digits
  const m = /^([A-Z]{2,3})(\d{0,6})$/.exec(prefix),
    beacon = m && (m[2] || on === 'radial') ? pool.places.find(p => p.id === m[1] && p.kind === 'navaid') : null;
  if (beacon) return view(say(m[2].length < 3 ? 'hRadial' : 'hDist', {
    b: beacon.id
  }), [...(m[2] ? places(pool.places.filter(p => p.id.startsWith(prefix))) : []), ...radialRows(beacon, m[2], variation, say)]);
  // the exits of the airway just written
  if (env.airway) {
    const exits = exitsOf(pool.segs, env.airway, here).filter(x => x.node.id.startsWith(prefix));
    if (exits.length) return view(say('hExits', {
      w: env.airway,
      p: here.id
    }), exits.map(x => ({
      ...placeRow({
        kind: 'point',
        id: x.node.id,
        name: '',
        sub: '',
        lat: +x.node.lat,
        lon: +x.node.lon
      }, here, variation, say),
      what: say(x.rank === 1 ? 'exitNext' : 'exitRank', {
        w: x.way,
        n: x.rank
      }),
      where: say('exitAlong', {
        n: Math.round(x.along)
      })
    })));
  }
  const title = here ? say('hAfter', {
      p: here.id
    }) : say('hNext'),
    actions = actionRows(env, say),
    found = places(pool.places, p => (prefix || p.kind !== 'ad') && (!here || p.id !== here.id || rhumbNm(p, here) > 1));
  if (!prefix) { // nothing typed: the nearest places, then the change of rules of the moment and « / »
    const sids = (env.head || env.first) && names.sid?.length ? [row('mode', '@sid', say('sidRow', {
        n: names.sid.length
      }), {
        what: say('sidOpen'),
        mode: 'sid'
      })] : [],
      change = actions.find(a => a.type === 'ifrGroup' || a.value === 'VFR'),
      other = actions.find(a => a.type === 'levelHere' || a.type === 'mode') || actions.find(a => a.value === 'DCT');
    return view(title, [...sids, ...found.slice(0, NEAR_ROWS), ...[change, other].filter(Boolean)]);
  }
  const exact = found.filter(r => fold(r.main) === prefix),
    centre = here || around,
    ways = centre && !centre.radial ? airwaysNear(pool.segs, centre, here).filter(a => a.route.startsWith(prefix)).map(a => row('airway',
      a.route, a.route, {
        what: say('airway'),
        where: a.next.length ? say('airwayTo', {
          l: a.next.join(say('or'))
        }) : '',
        insert: a.route,
        route: a.route
      })) : [],
    radial = found.filter(r => r.place.kind === 'navaid' && exact.includes(r)).slice(0, 1).map(r => row('beacon', `@radial:${r.main}`,
      say('aRadial', {
        b: r.main
      }), {
        what: say('aRadialWhat'),
        insert: r.main,
        place: r.place
      }));
  if (label === 'point' && !ctx.kept) actions.push(row('drop', '@drop', say('aDrop'), {
    typed: ''
  }));
  return view(title, [
    ...procRows(names.sid, 'SID'), ...procRows(names.star, 'STAR'), ...exact, ...radial,
    ...actions.filter(a => a.typed && a.typed.startsWith(prefix)), ...ways, ...found.filter(r => !exact.includes(r))
  ]);
}

// ---------------------------------------------------------------- writing the line taken
/** After a word is written: the blank that follows it at once is selected; else the cursor goes past the word, and past a
 *  rule that already follows. */
function settle(text, at, jump) {
  const next = jump && /^\s*(?:(?:IFR|VFR)\s+)?\/?‹/.test(text.slice(at)) ? holesOf(text).find(h => h.start >= at) : null;
  if (next) return {
    text,
    caret: next.start,
    end: next.end,
    mode: null
  };
  if (text[at] === '/') return { // the point of a « point/group » rewritten: the cursor stays against its group
    text,
    caret: at,
    end: at,
    mode: null
  };
  const skip = /^\s*(?:IFR|VFR)?(?=\s|$)\s*/.exec(text.slice(at))?.[0] ?? '';
  let caret = at + skip.length;
  if (!/\s/.test(text[caret - 1] || '')) {
    text = `${text.slice(0, caret)} ${text.slice(caret)}`;
    caret++;
  }
  return {
    text,
    caret,
    end: caret,
    mode: null
  };
}

/** A space, or the « / » of a group, typed after a word that a blank follows at once goes INTO that blank: a skeleton filled by
 *  hand is gone through blank after blank, no line taken. `value` and `caret` once the sign is in -> { text, start, end }, the
 *  sign taken back and the blank to select | null. */
export function toNextBlank(value, caret) {
  const sign = value[caret - 1],
    head = value.slice(0, caret - 1),
    tail = value.slice(caret);
  if (sign !== ' ' && sign !== '/' || !/[^\s›/]$/.test(head)) return null;
  if (!(sign === '/' ? /^\/‹/ : /^\s*(?:(?:IFR|VFR)\s+)?\/?‹/).test(tail)) return null;
  const text = head + tail,
    next = holesOf(text).find(h => h.start >= head.length);
  return next ? {
    text,
    start: next.start,
    end: next.end
  } : null;
}

/** The word (or blank) under the cursor replaced by `word`; { space: false } keeps the cursor glued to it. */
function write(text, ctx, word, {
  space = true,
  mode = null,
  jump = true
} = {}) {
  const from = ctx.hole ? ctx.hole.start : ctx.group ? ctx.group.at : ctx.start,
    to = ctx.hole ? ctx.hole.end : ctx.end,
    lead = from && from === ctx.start && !/\s/.test(text[from - 1]) ? ' ' : '',
    tail = text.slice(to),
    glue = space && from === to && tail && !/^\s/.test(tail) ? ' ' : '',
    out = text.slice(0, from) + lead + word + glue + tail,
    at = from + lead.length + word.length;
  if (space) return {
    ...settle(out, at, jump),
    after: at // the end of the word written
  };
  return {
    text: out,
    caret: at,
    end: at,
    mode: mode && {
      kind: mode,
      start: ctx.start + lead.length
    }
  };
}

export function applyRow(text, ctx, r) {
  switch (r.type) {
    case 'place':
    case 'word':
    case 'group':
    case 'dist':
      return write(text, ctx, r.insert);
    case 'airway':
      return write(text, ctx, r.insert, {
        jump: false
      });
    case 'speed':
      return write(text, ctx, r.insert, {
        space: false,
        mode: 'group'
      });
    case 'radial':
    case 'beacon':
      return write(text, ctx, r.insert, {
        space: false,
        mode: 'radial'
      });
    case 'mode': // a line that only opens another list
      return {
        text,
        caret: null,
          end: null,
          mode: {
            kind: r.mode,
            start: ctx.start
          }
      };
    case 'drop':
    case 'ifrGroup':
    case 'levelHere': {
      const head = ctx.before.replace(/[\s,]+$/, ''),
        tail = text.slice(ctx.end).replace(/^\s+/, '');
      if (r.type === 'drop') {
        const out = [head, tail].filter(Boolean).join(' '),
          at = tail ? head.length + (head ? 1 : 0) : head.length;
        return {
          text: out,
          caret: at,
          end: at,
          mode: null
        };
      }
      // these two change the PREVIOUS word, as their line says
      if (r.type === 'levelHere') return {
        text: `${head}/${tail ? ` ${tail}` : ''}`,
        caret: head.length + 1,
        end: head.length + 1,
        mode: null
      };
      // the blank of the group just inserted takes the language of the other blanks
      const blank = `‹${r.blank || TX.holeSpeed[0]}›`;
      return {
        text: `${head}/${blank} IFR ${tail}`,
        caret: head.length + 1,
        end: head.length + 1 + blank.length,
        mode: null
      };
    }
    default:
      return null;
  }
}

/** The line just taken was a point and what comes next starts with « / » (typed, pasted, or given whole by a phone keyboard):
 *  the space the line added is taken back and the group stands against the point. `taken`: { text, caret, end, after } as the
 *  line left the field; `value`: the field once the sign is in. -> { text, caret } | null when it is another gesture. */
export function glueSlash(taken, value) {
  if (!taken || typeof taken.after !== 'number') return null;
  const head = taken.text.slice(0, taken.caret),
    rest = taken.text.slice(taken.end),
    typed = value.slice(head.length, value.length - rest.length);
  if (!typed.startsWith('/') || value !== head + typed + rest) return null;
  const tail = taken.text.slice(taken.after);
  return {
    text: taken.text.slice(0, taken.after) + typed + (tail === ' ' ? '' : tail),
    caret: taken.after + typed.length
  };
}

// ---------------------------------------------------------------- what the page calls
/** A route still to write: nothing, or the two aerodromes alone, as the reading of an empty field writes them. */
export const blankRoute = (text, dep = '', arr = '') => wordsAt(text).every((x, i) => x.w.toUpperCase() === (i ? arr : dep));

/** Where a place added from outside the field goes: before the arrival the text ends with, else at the end. */
export function endOfRoute(text, arr = '') {
  const words = wordsAt(text),
    last = words.at(-1);
  return words.length > 1 && last.w.toUpperCase().split('/')[0] === arr ? last.start : text.length;
}

/** The word that writes a place. */
export const insertOf = p => byCoords(p) ? icaoCoord(p.lat, p.lon) : p.id;

const CLOSED_NAME = /^["“«'‘’].{2,}["”»'‘’]$/;
const pointOf = (list, id) => (list || []).find(p => String(p.id).toUpperCase() === id && Number.isFinite(+p.lat) && Number.isFinite(+
  p.lon)) || null;

export function createRouteHelp({
  base,
  near
}) {
  const envs = new Map(); // what the route says before a word does not change while the word is typed

  async function envFor(ctx, dep, known) {
    const key = JSON.stringify([dep, ctx.before, ctx.group?.point || '']);
    let env = envs.get(key);
    if (!env) {
      env = await envOf(ctx, base, {
        dep
      });
      if (!env.here) { // a point only the flight knows (read from a procedure): its position stands for the base's
        const words = withoutHoles(ctx.before).toUpperCase().split(/\s+/).reverse();
        for (const w of words)
          if ((env.here = pointOf(known, w.split('/')[0]))) break;
      }
      if (env.here) envs.set(key, env);
      if (envs.size > 24) envs.delete(envs.keys().next().value);
    }
    return env;
  }

  const taken = (v, out) => withoutDeparture(out, v.added);

  return {
    async suggest({
      text,
      caret,
      selEnd,
      dep = '',
      names,
      plan,
      mode,
      known,
      live
    }, t) {
      const v = withDeparture(text, caret, selEnd, dep),
        ctx = contextAt(v.text, v.caret, v.selEnd),
        env = await envFor(ctx, dep, known),
        centre = env.here || pointOf(known, dep),
        variation = await near.magVar(env.here),
        q = plain(unquote(ctx.prefix));
      let pool = await near.around(centre);
      // a point further than what is read around is asked of the whole base, by its identifier; a quoted name, by name too
      if (q.length >= 2 && !ctx.group && (ctx.quoted || /^[A-Z]/.test(q) && !/^[NKM]\d/.test(q) && matchPlaces(pool.places, ctx.prefix,
          env.here).length < MAX_ROWS)) {
        const around = pool.places,
          wider = await near.withNamed(pool, q, live);
        pool = ctx.quoted ? wider : {
          ...wider,
          places: [...around, ...wider.places.slice(around.length).filter(p => plain(p.id).startsWith(q))]
        };
      }
      // a commune is offered to a quoted name only
      if (ctx.quoted && q.length >= 2) pool = await near.withTowns(pool, q, env.here || centre, live);
      const found = rowsFor(ctx, env, pool, {
          t,
          mode,
          variation,
          names: names || {},
          plan: plan || {},
          around: centre
        }),
        insert = ctx.quoted && CLOSED_NAME.test(ctx.word) ? converted(found.rows) : null;
      // the word complete and alone in its list: nothing to propose
      if (found.rows.length === 1 && found.rows[0].value === (ctx.group ? ctx.group.suffix : ctx.prefix)) found.rows = [];
      return {
        v,
        ctx,
        env,
        pool,
        view: found,
        convert: insert && {
          at: ctx.start - v.added,
          raw: v.text.slice(ctx.start, ctx.end),
          insert
        }
      };
    },

    take: ({
      v,
      ctx
    }, r) => taken(v, applyRow(v.text, ctx, r)),

    /** A place touched on the map: it fills the blank selected, completes the word being typed, or is added after it. */
    place({
      text,
      caret,
      selEnd,
      dep = ''
    }, p) {
      const v = withDeparture(text, caret, selEnd, dep),
        insert = insertOf(p);
      let ctx = contextAt(v.text, v.caret, v.selEnd);
      if (!ctx.hole && !ctx.quoted && ctx.word && !insert.startsWith(ctx.prefix || ctx.word)) ctx = {
        ...ctx,
        start: ctx.end,
        before: v.text.slice(0, ctx.end),
        word: '',
        prefix: '',
        group: null
      };
      return taken(v, applyRow(v.text, ctx, {
        type: 'place',
        insert
      }));
    },

    /** The route of the text as the reader places it, each leg with its rule, and the places around its last point. */
    async scene({
      text,
      dep = '',
      arr = '',
      known
    }) {
      const model = await routeModel(withoutHoles(text), {
          dep,
          arr,
          base
        }),
        placed = placedOf(model),
        // with a blank still to fill the rules are not known: the legs stay grey
        rules = holesOf(text).length ? null : flightRules(model.reading.rules, {
          dep,
          arr
        });
      let rule = rules?.start || null;
      const route = placed.map(p => {
          const leg = rule,
            change = rules?.changes.find(c => c.at === p.id);
          if (change) rule = change.rule;
          return {
            ...p,
            label: p.id,
            rule: leg,
            kind: p.radial ? 'radial' : p.id === dep || p.id === arr ? 'ad' : 'point'
          };
        }),
        last = [...route].reverse().find(p => p.id !== arr) || pointOf(known, dep),
        pool = await near.around(last);
      return {
        dots: pool.places,
        route,
        cands: [],
        airway: [],
        from: null,
        ray: null
      };
    }
  };
}
