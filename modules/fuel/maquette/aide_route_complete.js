// Prototype (route helper): the completion, without any DOM. It decides what can be written at the cursor and how a chosen line
// changes the text. It reads NOTHING of the route itself: words are classified by tokenize and the points, rules and airways
// come from routeModel (frame/lib), the one reader of item 15.
// API:
//   holesOf(text) -> [{ label, start, end }]; withoutHoles(text); closedNames(text) -> [{ start, word }]
//   contextAt(text, caret, selectionEnd) -> { start, end, prefix, word, before, hole, group: { point, suffix, at } | null }
//   envOf(context, base, { dep }) -> { first, head, here, prev, rule, airway, model }
//   rowsFor(context, env, pool, mode) -> { title, rows, first } (first: the row Enter or Tab takes, -1 for none)
//   applyRow(text, context, row) -> { text, caret, end, mode }
//   glueSlash(taken, value) -> the field once a « / » typed after a line taken is put against its point
//   halfRead(text, { dep, arr }) -> [{ word, why: 'vfr' | 'ignored' | 'speed' }]
//   sayGroup(group) -> what a speed and level group means, in French
//   pointNames(base, text, picked) -> Map(coordinates written -> the name of the reporting point there)
//   sayNamed(line, names) -> the line with that name after each such word

import {
  tokenize,
  runwayOfWord,
  icaoCoord
} from '../../../frame/lib/route_text.js';
import {
  routeModel,
  flightRules,
  AIRWAY_WORD
} from '../../../frame/lib/route_model.js';
import {
  rhumbNm,
  rhumbCourse
} from '../../../frame/lib/geo.js';

const HOLE = /‹([^‹›]*)›/g,
  // a name between quotes, single or double, is one word, spaces included: it is searched, then replaced by what writes it.
  // A single quote closes before a space only: « 'L'AIGLE' » is one name
  WORD = /["“«][^"”»]*["”»]?|['‘’](?:[^'‘’]|['‘’](?![\s,]|$))*['‘’]?|[^\s,"“«]+/g,
  SPEEDS = ['N0090', 'N0100', 'N0120', 'N0140', 'N0160', 'N0180', 'N0220', 'N0250', 'N0300', 'N0350', 'N0420', 'N0450', 'K0180',
    'K0220', 'M074', 'M078', 'M082'
  ],
  LEVELS = ['F045', 'F055', 'F065', 'F070', 'F075', 'F080', 'F085', 'F090', 'F095', 'F100', 'F110', 'F120', 'F140', 'F160', 'F180',
    'F200', 'F240', 'F280', 'F320', 'F350', 'F370', 'F390', 'A015', 'A020', 'A025', 'A030', 'A035', 'A045'
  ],
  SPEED_DONE = /^(?:[NK]\d{4}|M\d{3})$/,
  SPEED_PART = /^(?:[NK]\d{0,4}|M\d{0,3})$/;

export const holesOf = text => [...String(text || '').matchAll(HOLE)].map(m => ({
  label: m[1],
  start: m.index,
  end: m.index + m[0].length
}));
/** The text the reader sees: the holes of a template are not words of the route. */
export const withoutHoles = text => String(text || '').replace(/\/?‹[^‹›]*›/g, ' ').replace(/ {2,}/g, ' ').trim();

const wordsAt = text => [...String(text || '').matchAll(WORD)].map(m => ({
  w: m[0],
  start: m.index,
  end: m.index + m[0].length
}));

/** The quoted names of the text that are closed. */
export const closedNames = text => wordsAt(text).filter(x => /^["“«'‘’].{2,}["”»'‘’]$/.test(x.w)).map(x => ({
  start: x.start,
  word: x.w
}));

/** What is at the cursor. A word is "at the cursor" from its second sign to just after its last one: the cursor put before a
 *  word (or before a hole) writes a NEW word there. */
export function contextAt(text, caret, selEnd = caret) {
  const words = wordsAt(text),
    holes = holesOf(text),
    hole = holes.find(h => caret === h.start && selEnd === h.end || caret > h.start && caret <= h.end),
    word = words.find(x => hole ? hole.start >= x.start && hole.end <= x.end : caret > x.start && caret <= x.end),
    start = word ? word.start : caret,
    end = word ? word.end : caret,
    raw = text.slice(start, end),
    slash = raw.indexOf('/'),
    before = text.slice(0, start),
    ctx = {
      start,
      end,
      before,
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
    ctx.kept = true; // a group follows the point being written
  }
  return ctx;
}

/** Where a bearing and distance from a beacon falls. The bearing written is magnetic: the variation at the beacon is added.
 *  The reader of the suite reads this word but does not place it; the page draws it. */
export async function radialPoint(base, ident, brg, nm, near) {
  const all = await base.coordsAll(ident, near ? {
      near: [near.lat, near.lon]
    } : undefined),
    hit = all.find(x => x.kind === 'navaid') || all.find(x => x.kind === 'point');
  if (!hit) return null;
  return fromBeacon(hit.item, brg, nm, await base.magVar(+hit.item.lat, +hit.item.lon) || 0);
}

export function fromBeacon(beacon, brg, nm, variation) {
  const t = (brg + variation) * Math.PI / 180,
    lat = +beacon.lat + nm * Math.cos(t) / 60,
    lon = +beacon.lon + nm * Math.sin(t) / (60 * Math.cos((+beacon.lat + lat) / 2 * Math.PI / 180));
  return {
    lat,
    lon
  };
}

/** What the route already says before the cursor. */
export async function envOf(ctx, base, {
  dep = ''
} = {}) {
  const words = withoutHoles(ctx.before).split(/[\s,]+/).filter(Boolean),
    env = {
      first: !words.length,
      head: false,
      here: null,
      prev: null,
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
  // the departure is the only word so far: its code, or coordinates for a place without one
  const alone = words.length === 1 && (words[0].toUpperCase().split('/')[0] === dep || tokenize(words[0])[0]?.kind === 'coord');
  env.head = alone;
  // the last thing placed: a point of the reader, or a bearing and distance it keeps as a word
  for (let i = model.tokens.length - 1; i >= 0 && !env.here; i--) {
    const t = model.tokens[i];
    if (t.pt) env.here = t.pt;
    else {
      const k = tokenize(t.keep)[0];
      if (k?.form === 'brgdist') {
        const at = await radialPoint(base, k.point, k.brg, k.nm, model.points.at(-1));
        if (at) env.here = {
          id: k.id,
          ...at,
          radial: true
        };
      }
    }
  }
  const last = words.at(-1).toUpperCase(),
    lastToken = tokenize(last)[0];
  if (lastToken?.kind === 'name' && AIRWAY_WORD.test(lastToken.id) && env.here && !env.here.radial) env.airway = lastToken.id;
  env.afterRule = lastToken?.form === 'rule';
  const isPoint = lastToken && (lastToken.kind === 'coord' || lastToken.kind === 'name' && model.points.some(p => p.id === lastToken
    .id));
  if (lastToken?.form === 'brgdist' || isPoint) env.prev = {
    id: lastToken.id,
    radial: lastToken.form === 'brgdist',
    group: last.includes('/'),
    dep: alone || lastToken.id === dep
  };
  return env;
}

// ---------------------------------------------------------------- the words
const speedSay = s => s[0] === 'N' ? `${+s.slice(1)} kt` : s[0] === 'K' ? `${+s.slice(1)} km/h` :
  `Mach ${(+s.slice(1) / 100).toFixed(2).replace('.', ',')}`;
const levelSay = l => l === 'VFR' ? 'à vue' : l[0] === 'F' ? `niveau de vol ${+l.slice(1)}` :
  `altitude ${String(+l.slice(1) * 100).replace(/\B(?=(\d{3})+(?!\d))/g, '\u202f')} ft`;

export function sayGroup(group) {
  const m = /^([NK]\d{4}|M\d{3})([FA]\d{3}|VFR)?$/.exec(group);
  return m ? [speedSay(m[1]), m[2] ? levelSay(m[2]) : ''].filter(Boolean).join(', ') : '';
}

const KIND_SAY = {
  ad: 'terrain',
  navaid: 'balise',
  point: 'point',
  vrp: 'point à vue',
  city: 'commune'
};
const fold = s => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toUpperCase();
/** A name as it is searched: « Pont-Brume » answers « pont brume ». */
export const plain = s => fold(s).replace(/[-’' ]+/g, ' ').trim();
export const unquote = s => String(s || '').replace(/^["“«'‘’]/, '').replace(/["”»'‘’]$/, '').trim();
/** Reporting points and towns have no word the reader takes: coordinates write them. */
const byCoords = p => p.kind === 'vrp' || p.kind === 'city';

/** A place of the list: its distance and magnetic bearing from the previous point, and the word that writes it. A reporting
 *  point's name is not a word the reader takes: it is written as coordinates. */
function placeRow(p, here, variation) {
  const far = here ? rhumbNm(here, p) : null,
    mag = here ? ((Math.round(rhumbCourse(here, p) - variation) % 360) + 360) % 360 || 360 : null,
    insert = byCoords(p) ? icaoCoord(p.lat, p.lon) : p.id;
  return {
    type: 'place',
    main: p.kind === 'city' ? p.name : p.id,
    what: p.kind === 'navaid' ? `balise ${p.sub || 'VOR'}` : p.sub === 'ADHP' ? 'point de procédure' : KIND_SAY[p.kind],
    name: p.kind === 'city' ? '' : p.name,
    where: far === null ? '' : `${String(mag).padStart(3, '0')}° · ${far < 10 ? far.toFixed(1).replace('.', ',') : Math.round(far)} NM`,
    note: byCoords(p) ? `s’écrit en coordonnées : ${insert}` : '',
    insert,
    far,
    place: p
  };
}

/** The places that answer the letters typed: the exact identifier first, then identifiers that begin with them, then names;
 *  the nearest first in each. */
export function matchPlaces(places, prefix, here, {
  only = null,
  limit = 30
} = {}) {
  const q = fold(prefix),
    out = [];
  for (const p of places) {
    if (only && p.kind !== only) continue;
    if (p.sub === 'ADHP' && q.length < 2) continue; // procedure points only when asked by name
    const id = fold(p.id),
      rank = !q ? 1 : id === q ? 0 : id.startsWith(q) ? 1 : q.length >= 2 && p.name && ` ${plain(p.name)}`.includes(` ${plain(q)}`) ?
      2 : -1;
    if (rank < 0) continue;
    out.push({
      p,
      rank,
      far: here ? rhumbNm(here, p) : 0
    });
  }
  out.sort((a, b) => a.rank - b.rank || a.far - b.far || a.p.id.localeCompare(b.p.id));
  return out.slice(0, limit).map(x => x.p);
}

/** The airways that pass by the previous point, and where each goes from there. */
export function airwaysAt(segs, here) {
  const out = new Map();
  for (const s of segs) {
    const node = [s.a, s.b].find(n => n.id === here.id && rhumbNm(n, here) < 3);
    if (!node) continue;
    const other = node === s.a ? s.b : s.a;
    (out.get(s.route) || out.set(s.route, new Set()).get(s.route)).add(other.id);
  }
  return [...out].sort((a, b) => a[0].localeCompare(b[0])).map(([route, next]) => ({
    route,
    next: [...next]
  }));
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

// ---------------------------------------------------------------- the lists
/** Speed first, then level, both glued. `levels`: what may follow ('vfr': VFR only; 'ifr': a level; 'all'). */
function groupRows(typed, levels) {
  const speed = /^([NK]\d{4}|M\d{3})/.exec(typed)?.[1];
  if (!speed) {
    if (typed && !SPEED_PART.test(typed)) return [{
      type: 'say',
      main: 'La vitesse d’abord : N0120, K0220 ou M078'
    }];
    return SPEEDS.filter(s => s.startsWith(typed)).map(s => ({
      type: levels === 'vfr' ? 'group' : 'speed',
      main: levels === 'vfr' ? `${s}VFR` : s,
      what: levels === 'vfr' ? sayGroup(`${s}VFR`) : speedSay(s),
      insert: levels === 'vfr' ? `${s}VFR` : s
    }));
  }
  const rest = typed.slice(speed.length),
    list = levels === 'vfr' ? ['VFR'] : levels === 'ifr' ? LEVELS : ['VFR', ...LEVELS],
    hits = list.filter(l => l.startsWith(rest));
  // a complete level that is not in the short list is offered all the same: it is what was typed
  if (/^[FA]\d{3}$/.test(rest) && !hits.includes(rest)) hits.unshift(rest);
  return hits.map(l => ({
    type: 'group',
    main: speed + l,
    what: sayGroup(speed + l),
    insert: speed + l
  }));
}

/** Radial and distance from a beacon, digit after digit; each line is tappable, so no digit need be typed. */
function radialRows(beacon, digits, variation) {
  const at = (brg, nm) => fromBeacon(beacon, brg, nm, variation),
    pad = n => String(n).padStart(3, '0');
  if (digits.length < 3) {
    const all = [];
    for (let b = digits ? 0 : 30; b <= 360; b += digits ? 5 : 30) all.push(pad(b));
    return all.filter(b => b.startsWith(digits)).map(b => ({
      type: 'radial',
      main: `${beacon.id}${b}`,
      what: `radiale ${b}°`,
      insert: `${beacon.id}${b}`,
      ray: at(+b, 30)
    }));
  }
  const brg = +digits.slice(0, 3),
    typed = digits.slice(3);
  if (brg > 360) return [{
    type: 'say',
    main: 'La radiale s’écrit de 000 à 360'
  }];
  let list = [5, 10, 15, 20, 25, 30, 40, 50, 60, 80, 100].map(pad);
  if (typed.length === 2) list = Array.from({
    length: 10
  }, (_, i) => typed + i);
  if (typed.length === 3) list = [typed];
  return list.filter(d => d.startsWith(typed)).map(d => ({
    type: 'dist',
    main: `${beacon.id}${pad(brg)}${d}`,
    what: `${pad(brg)}° et ${+d} NM de ${beacon.id}`,
    insert: `${beacon.id}${pad(brg)}${d}`,
    ray: at(brg, +d),
    place: {
      id: `${beacon.id}${pad(brg)}${d}`,
      ...at(brg, +d)
    }
  }));
}

const chip = (type, main, more = {}) => ({
  type,
  main,
  chip: true,
  ...more
});

/** The rule changes and other words that may come after the previous element. */
function chipsFor(env) {
  const prev = env.prev,
    out = [];
  if (prev && !prev.dep) {
    const warn = prev.radial ? 'la lecture rattache ce changement au point précédent' : '';
    if (env.rule !== 'VFR') out.push(chip('word', 'VFR', {
      what: 'la suite à vue',
      insert: 'VFR',
      note: warn
    }));
    if (env.rule !== 'IFR') {
      if (!prev.group && !prev.radial) out.push(chip('ifrGroup', 'IFR + vitesse et niveau', {
        key: 'IFR',
        what: `aux instruments à partir de ${prev.id}`
      }));
      out.push(chip('word', prev.group ? 'IFR' : 'IFR seul', {
        key: 'IFR',
        what: 'la suite aux instruments',
        insert: 'IFR',
        note: warn
      }));
    }
    if (!prev.group && !prev.radial) out.push(chip('levelHere', '/ vitesse et niveau', {
      key: '/',
      what: `changer à ${prev.id}`
    }));
    out.push(chip('word', 'DCT', {
      what: 'en direct vers le point suivant',
      insert: 'DCT'
    }));
  }
  if (env.head) out.push(chip('mode', 'Vitesse et niveau', {
    mode: 'group'
  }));
  if (!env.first) out.push(chip('mode', 'Terrain d’arrivée', {
    key: 'ARR',
    mode: 'arrival'
  }));
  return out;
}

/** The list at the cursor. `mode`: { kind: 'group' | 'arrival' | 'radial', start } chosen by a line, valid for that word. */
export function rowsFor(ctx, env, pool, mode, variation = 0) {
  const view = ctx.quoted ? named(ctx, env, pool, variation) : listFor(ctx, env, pool, mode, variation),
    q = ctx.prefix || ctx.group?.suffix || '',
    takable = r => r.type !== 'say',
    exact = view.rows.findIndex(r => r.chip && q && fold(r.key || r.main) === q),
    first = view.rows.findIndex(r => takable(r) && !r.chip);
  // Enter takes the word typed in full; else the nearest place; else the first other line. No sign typed that designates a
  // line: none is highlighted, and Enter takes nothing.
  view.first = !view.typed ? -1 : exact >= 0 ? exact : first >= 0 ? first : view.rows.findIndex(takable);
  return view;
}

/** « 'xba » : every place of that name, the code first — the beacon of that code, the town's aerodrome, the town. `pool.towns` comes
 *  with the most populous of the area first, an order kept here. */
function named(ctx, env, pool, variation) {
  const q = plain(unquote(ctx.prefix)),
    starts = p => plain(p.name).startsWith(q),
    towns = q.length < 2 ? [] : (pool.towns || []).filter(p => ` ${plain(p.name)}`.includes(` ${q}`)),
    main = towns[0] && starts(towns[0]) ? towns[0] : null, // the town the letters most likely mean, with its aerodrome
    tier = p => {
      if (p.kind === 'city') return p === main || plain(p.name) === q ? 2 : starts(p) ? 4 : 7;
      if (plain(p.id) === q) return 0;
      if (p.kind !== 'ad') return 6;
      return main && plain(p.name).startsWith(plain(main.name)) ? 1 : starts(p) ? 3 : 5;
    },
    answers = p => plain(p.id) === q || p.kind === 'ad' && plain(p.id).startsWith(q) || p.name && ` ${plain(p.name)}`.includes(` ${q}`),
    far = p => env.here && p.kind !== 'city' ? rhumbNm(env.here, p) : 0,
    hits = q.length < 2 ? [] : [...pool.places.filter(answers), ...towns];
  hits.sort((a, b) => tier(a) - tier(b) || far(a) - far(b));
  // a few towns only, so that the aerodromes of that name stay in sight
  let room = 4;
  const shown = hits.filter(p => p.kind !== 'city' || tier(p) === 2 || room-- > 0).slice(0, 30);
  return {
    title: 'Recherche par nom',
    typed: q.length >= 2,
    rows: shown.length ? shown.map(p => placeRow(p, env.here, variation)) : [{
      type: 'say',
      main: q.length < 2 ? 'Tapez au moins deux lettres du nom.' : 'Aucun lieu de ce nom dans la base.'
    }]
  };
}

function listFor(ctx, env, pool, mode, variation) {
  const label = ctx.hole?.label || '',
    prefix = ctx.prefix,
    here = env.here,
    on = mode && mode.start === ctx.start ? mode.kind : '',
    places = (list, o) => matchPlaces(list, prefix, here, o).map(p => placeRow(p, here, variation)),
    // towns of that name, under the aerodromes: for a departure or a destination that has no code
    towns = () => (pool.towns || []).filter(p => plain(p.name).startsWith(plain(prefix))).slice(0, 5)
    .map(p => placeRow(p, here, variation));
  // « LFXC/07 » after the departure is its runway, not a speed
  if (ctx.group && env.prev?.dep && /^\d/.test(ctx.group.suffix)) return {
    title: '',
    typed: false,
    rows: []
  };
  // a speed and level group
  const groupTyped = ctx.group ? ctx.group.suffix : /^[NKM]\d/.test(prefix) && (env.head || /^vitesse/.test(label)) ? prefix : null;
  if (label.startsWith('vitesse') || groupTyped !== null || on === 'group') {
    if (ctx.group && env.prev?.radial) return {
      title: 'Vitesse et niveau',
      typed: false,
      rows: [{
        type: 'say',
        main: 'Sur un point par radiale, la lecture ne comprend pas encore « / » : écrivez-le sur un point nommé.'
      }]
    };
    const levels = label === 'vitesse-à-vue' ? 'vfr' : ctx.group ? 'ifr' : 'all',
      typed = groupTyped ?? (on === 'group' ? prefix : '');
    const speed = /^([NK]\d{4}|M\d{3})/.exec(typed)?.[1] || '';
    return {
      title: SPEED_DONE.test(speed) ? 'Niveau' : 'Vitesse',
      typed: !!typed && typed !== speed, // a speed written in full says nothing of the level: none is highlighted
      rows: groupRows(typed, levels)
    };
  }
  if (label === 'départ' || env.first && !label) return {
    title: 'Terrain de départ',
    typed: !!prefix,
    rows: prefix ? [...places(pool.places, {
      only: 'ad'
    }), ...towns()] : pool.places.length <= 12 ? places(pool.places, {
      only: 'ad'
    }) : [{
      type: 'say',
      main: 'Tapez le code ou le nom du terrain de départ.'
    }]
  };
  if (label === 'arrivée' || on === 'arrival') return {
    title: 'Terrain d’arrivée',
    typed: !!prefix,
    rows: [...places(pool.places, {
      only: 'ad'
    }), ...(prefix ? towns() : [])]
  };
  // a beacon and its digits
  const m = /^([A-Z]{2,3})(\d{0,6})$/.exec(prefix),
    beacon = m && (m[2] || on === 'radial') ? matchPlaces(pool.places.filter(p => p.id === m[1] && p.kind === 'navaid'), m[1], here)[0] :
    null;
  if (beacon) return {
    title: m[2].length < 3 ? `Depuis ${beacon.id} : la radiale, puis la distance` : `Depuis ${beacon.id} : la distance`,
    typed: !!m[2] && m[2].length !== 3, // a radial written in full says nothing of the distance
    rows: [...(m[2] ? places(pool.places.filter(p => p.id.startsWith(prefix))) : []), ...radialRows(beacon, m[2], variation)]
  };
  // the exits of the airway just written
  if (env.airway) {
    const exits = exitsOf(pool.segs, env.airway, here).filter(x => x.node.id.startsWith(prefix));
    if (exits.length) return {
      title: `Sorties de ${env.airway} depuis ${here.id}`,
      typed: !!prefix,
      rows: exits.map(x => ({
        ...placeRow({
          kind: 'point',
          id: x.node.id,
          name: '',
          sub: '',
          lat: +x.node.lat,
          lon: +x.node.lon
        }, here, variation),
        what: `${x.rank === 1 ? 'point suivant' : `${x.rank}e point`} vers ${x.way}`,
        where: `${Math.round(x.along)} NM par la voie`
      }))
    };
  }
  const chips = chipsFor(env).filter(c => !prefix || fold(c.key || c.main).startsWith(prefix)),
    ways = here && !here.radial && (env.prev || env.afterRule) ? airwaysAt(pool.segs, here).filter(a => a.route.startsWith(prefix)).map(a =>
      ({
        type: 'airway',
        main: a.route,
        what: 'voie',
        where: `vers ${a.next.join(' ou ')}`,
        insert: a.route,
        route: a.route
      })) : [],
    found = places(pool.places.filter(p => !here || p.id !== here.id || rhumbNm(p, here) > 1)).filter(r => prefix || r.place.kind !==
      'ad'),
    exact = found.filter(r => fold(r.main) === prefix);
  const radial = found.filter(r => r.place.kind === 'navaid' && (exact.includes(r) || found.indexOf(r) < 3)).slice(0, 2).map(r => ({
    type: 'beacon',
    main: `${r.main} + radiale et distance`,
    what: 'un point à partir de cette balise',
    insert: r.main,
    place: r.place,
    chip: true
  }));
  if (label === 'point' && !ctx.kept && ctx.word === '‹POINT›') chips.push(chip('drop', 'Retirer ce trou'));
  return {
    title: here ? `Après ${here.id}, les plus proches d’abord` : 'La suite de la route',
    typed: !!prefix,
    rows: [...exact, ...chips, ...radial, ...ways, ...found.filter(r => !exact.includes(r))]
  };
}

// ---------------------------------------------------------------- writing the chosen line
/** After a word is written: the hole that follows it at once is selected (never the arrival: the route goes on before it, and
 *  never after an airway: its exit comes next); else the cursor goes past the word, and past a rule that already follows. */
function settle(text, at, jump) {
  const next = jump && /^\s*(?:(?:IFR|VFR)\s+)?\/?‹/.test(text.slice(at)) ? holesOf(text).find(h => h.start >= at) : null;
  if (text[at] === '/' && !next) return { // the point of a « point/group » rewritten: the cursor stays against its group
    text,
    caret: at,
    end: at,
    mode: null
  };
  if (next && next.label !== 'arrivée') return {
    text,
    caret: next.start,
    end: next.end,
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

/** The word (or hole) under the cursor replaced by `word`; { space: false } keeps the cursor glued to it. */
function write(text, ctx, word, {
  space = true,
  mode = null,
  jump = true
} = {}) {
  let from = ctx.hole ? ctx.hole.start : ctx.group ? ctx.group.at : ctx.start,
    to = ctx.hole ? ctx.hole.end : ctx.end;
  const lead = from && from === ctx.start && !/\s/.test(text[from - 1]) ? ' ' : '',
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

export function applyRow(text, ctx, row) {
  switch (row.type) {
    case 'place':
    case 'word':
    case 'group':
    case 'dist':
      return write(text, ctx, row.insert);
    case 'airway':
      return write(text, ctx, row.insert, {
        jump: false
      });
    case 'drop': {
      const head = ctx.before.replace(/[\s,]+$/, ''),
        tail = text.slice(ctx.end).replace(/^\s+/, ''),
        out = [head, tail].filter(Boolean).join(' '),
        at = tail ? head.length + (head ? 1 : 0) : head.length;
      return {
        text: out,
        caret: at,
        end: at,
        mode: null
      };
    }
    case 'speed':
      return write(text, ctx, row.insert, {
        space: false,
        mode: 'group'
      });
    case 'radial':
    case 'beacon':
      return write(text, ctx, row.insert, {
        space: false,
        mode: 'radial'
      });
    case 'ifrGroup':
    case 'levelHere': { // these two change the PREVIOUS word, as their line says
      const head = ctx.before.replace(/[\s,]+$/, ''),
        tail = text.slice(ctx.end).replace(/^\s+/, '');
      if (row.type === 'levelHere') {
        const out = `${head}/${tail ? ` ${tail}` : ''}`;
        return {
          text: out,
          caret: head.length + 1,
          end: head.length + 1,
          mode: null
        };
      }
      const out = `${head}/‹vitesse› IFR ${tail}`;
      return {
        text: out,
        caret: head.length + 1,
        end: head.length + 1 + '‹vitesse›'.length,
        mode: null
      };
    }
    case 'mode': {
      const hole = row.mode === 'arrival' && holesOf(text).find(h => h.label === 'arrivée');
      if (hole) return {
        text,
        caret: hole.start,
        end: hole.end,
        mode: null
      };
      return {
        text,
        caret: null,
        end: null,
        mode: {
          kind: row.mode,
          start: ctx.start
        }
      };
    }
    default:
      return null;
  }
}

/** The line just taken was a point and what comes next starts with « / » (typed, pasted, or given whole by a phone
 *  keyboard): the space the line added is taken back and the group stands against the point. `taken`: { text, caret, end,
 *  after } as the line left the field; `value`: the field once the sign is in. A hole that followed stays.
 *  -> { text, caret } | null when it is another gesture. */
export function glueSlash(taken, value) {
  if (!taken) return null;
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

// ---------------------------------------------------------------- the name of a point written as coordinates
const COORDS = /\b(\d{4}[NS]\d{5}[EW])(\/[A-Z0-9]+)?/g;

/** The coordinates of the text that are those of a reporting point, with its name: without it the pilot could not read his own
 *  route. Asked of the base, so a pasted or retyped route is named too. `picked`: the point chosen in the list wins over another
 *  one published at the same minute. */
export async function pointNames(base, text, picked = new Map()) {
  const out = new Map();
  for (const [, word] of String(text || '').toUpperCase().matchAll(COORDS)) {
    if (out.has(word)) continue;
    const t = tokenize(word)[0];
    if (t?.kind !== 'coord') continue;
    const near = await base.vrp({
        lat: t.lat,
        lon: t.lon,
        radiusNm: 2
      }),
      names = [...new Set(near.filter(v => icaoCoord(+v.lat, +v.lon) === word).map(v => v.name || v.id))];
    // a town is named from the line taken; written by hand or pasted, coordinates keep no town name
    if (names.length || picked.has(word)) out.set(word, picked.get(word) || names.join(' ou '));
  }
  return out;
}

export const sayNamed = (line, names) => String(line).replace(COORDS, (all, word) => names.has(word) ? `${all} (${names.get(word)})` : all);

// ---------------------------------------------------------------- what the reader reads only partly
/** A « / » after a point whose rest the reader drops without a word: said by the page, from the reader's own answer. */
export function halfRead(text, {
  dep = '',
  arr = ''
} = {}) {
  const out = [];
  for (const w of withoutHoles(text).toUpperCase().split(/[\s,]+/)) {
    if (!w.includes('/') || [dep, arr].some(a => a && runwayOfWord(w, a) !== null)) continue;
    const t = tokenize(w)[0];
    if (!t || t.kind !== 'name' && t.kind !== 'coord') continue;
    const suffix = w.slice(w.lastIndexOf('/') + 1);
    if (/VFR$/.test(suffix) && !t.alt_ft) out.push({
      word: w,
      why: 'vfr'
    });
    else if (!t.alt_ft && !t.speed) out.push({
      word: w,
      why: 'ignored'
    });
    else if (!t.alt_ft && suffix !== t.speed) out.push({
      word: w,
      why: 'speed'
    });
  }
  return out;
}
