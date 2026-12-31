// Prototype (route helper): the page. The text of the route is the only truth; this file shows the list at the cursor, the map
// beside it and the reading under it. Nothing runs on a timer. While a word is being typed only the list and the map follow;
// the reading changes when the word is finished (a space, a chosen line, leaving the field).

import {
  tokenize,
  icaoCoord
} from '../../../frame/lib/route_text.js';
import {
  placeWord
} from '../fpl.js';
import {
  routeModel,
  flightRules
} from '../../../frame/lib/route_model.js';
import {
  readingLines
} from '../route_lines.js';
import {
  loadBase,
  poolAround,
  placeOfFound,
  townsNamed,
  withNamed
} from './aide_route_base.js';
import {
  contextAt,
  envOf,
  rowsFor,
  applyRow,
  holesOf,
  withoutHoles,
  halfRead,
  radialPoint,
  pointNames,
  sayNamed,
  plain,
  unquote,
  closedNames,
  glueSlash
} from './aide_route_complete.js';
import {
  drawMap
} from './aide_route_map.js';

const $ = id => document.getElementById(id),
  ta = $('route'),
  list = $('list'),
  svg = $('map');
/** French typography: a narrow no-break space before : ; ! ? » and after «. */
const fr = s => String(s).replace(/ ([:;!?»])/g, '\u202f$1').replace(/« /g, '«\u202f');
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({
  '&': '&amp;',
  '<': '&lt;',
  '>': '&gt;',
  '"': '&quot;'
} [c]));

let db, real, ctx, env, pool, view = {
    title: '',
    rows: [],
    typed: false
  },
  hi = -1,
  open = false,
  mode = null,
  typing = null, // start of the word being typed: the reading leaves it out until it is finished
  writing = false,
  spaced = false, // the last thing typed is a space at the end of the text
  known = {
    dep: '',
    arr: ''
  }, // the departure and the arrival of the finished words
  seq = 0,
  readSeq = 0,
  readText = null,
  named = new Map(), // coordinates of the field -> the name of the reporting point there
  before = null, // the text a template replaced
  taken = null, // the field as the last point taken left it: a « / » typed next goes against it
  spots = [], // where the places stand on the map
  frame = {
    z: 1,
    dx: 0,
    dy: 0,
    box: null,
    seen: new Set()
  }; // the frame of the map and the zoom and shift the pilot gave it (aide_route_map.js keeps it)
let names = new Set(); // the closed quoted names of the field already asked for
const pools = new Map(),
  aerodromes = new Map(), // identifier -> is it an aerodrome of the base
  picked = new Map(), // coordinates written for a reporting point or a town -> the name of the line taken
  arrivals = new Set(); // coordinates written as the destination: it has no code

/** The departure and the arrival: the first and the last word when the base knows them as aerodromes. */
async function ends(text) {
  const all = withoutHoles(text).toUpperCase().split(/[\s,]+/).filter(Boolean),
    words = all.filter(w => ['name', 'coord'].includes(tokenize(w)[0]?.kind)),
    isAd = async w => {
        const id = w?.split('/')[0] || '';
        if (!/^[A-Z]{4}$/.test(id)) return '';
        if (!aerodromes.has(id)) aerodromes.set(id, db.coordsAll(id).then(all => all.some(x => x.kind === 'aerodrome')));
        return await aerodromes.get(id) ? id : '';
      },
      dep = await isAd(words[0]),
      arr = words.length > 1 ? await isAd(words.at(-1)) : '';
  return {
    dep,
    arr
  };
}

async function poolFor(center) {
  const key = center ? `${Math.round(center.lat * 2)},${Math.round(center.lon * 2)}` : 'home';
  if (!pools.has(key)) pools.set(key, poolAround(db, center));
  return pools.get(key);
}

/** The text without the word still being typed: the reading and the drawn route follow finished words only. */
function finished() {
  let text = ta.value;
  if (typing !== null && document.activeElement === ta) {
    const c = contextAt(text, ta.selectionStart, ta.selectionEnd);
    if (c.start === typing && c.prefix) text = text.slice(0, c.start) + text.slice(c.end);
  }
  return text.replace(/\s+/g, ' ').trim();
}

// ---------------------------------------------------------------- the list and the map
/** The places the word at the cursor is looked for in. */
async function poolWith(c, e) {
  let p = await poolFor(e.here);
  // letters that match little nearby: the whole base is asked. By identifier only, except where an aerodrome is wanted (a far
  // destination may be typed by its name)
  const q = c.quoted ? unquote(c.prefix) : c.prefix,
    byName = c.quoted ? q.length >= 2 : q.length >= 3 && !/\d/.test(q);
  if (c.quoted && byName) { // a name between quotes
    p = await withNamed(db, p, q);
  } else if (byName && p.places.filter(x => x.id.startsWith(c.prefix)).length < 4) {
    const anyName = !e.here || c.hole?.label === 'arrivée' || mode?.kind === 'arrival',
      more = (await db.find(c.prefix, 12)).map(placeOfFound).filter(x => x && (anyName || x.id.startsWith(c.prefix)) && !p.places
        .some(y => y.id === x.id));
    p = {
      ...p,
      places: [...p.places, ...more]
    };
  }
  return byName ? {
    ...p,
    towns: await townsNamed(db, q, e.here)
  } : p;
}

async function refresh() {
  const turn = ++seq,
    text = ta.value,
    c = contextAt(text, ta.selectionStart, ta.selectionEnd),
    found = await ends(finished()),
    e = await envOf(c, db, {
      dep: found.dep
    });
  const p = await poolWith(c, e);
  const variation = e.here ? await db.magVar(e.here.lat, e.here.lon) || 0 : 0,
    said = await pointNames(db, text, picked);
  if (turn !== seq) return;
  // an aerodrome typed after the departure ends the route: nothing is proposed until another letter (Ctrl+Space asks)
  if (spaced && found.arr && !holesOf(text).length) open = false;
  spaced = false;
  known = found;
  named = said;
  ctx = c;
  env = e;
  pool = p;
  if (mode && mode.start !== c.start) mode = null;
  view = rowsFor(c, e, p, mode, variation);
  hi = view.first;
  paintList();
  await paintMap(turn);
  read();
}

function rowHtml(r, i) {
  const sel = i === hi ? ' aria-selected="true"' : '';
  if (r.type === 'say') return `<div class="say">${esc(fr(r.main))}</div>`;
  if (r.chip) return `<button type="button" role="option" class="chip" data-i="${i}"${sel} title="${esc(fr(sayNamed(r.what || '', named)))}">` +
    `<b>${esc(r.main)}</b>${r.note ? `<small class="warn">${esc(fr(r.note))}</small>` : ''}</button>`;
  return `<button type="button" role="option" class="row" data-i="${i}"${sel}>` +
    `<b>${esc(r.main)}</b><span class="what">${esc(fr(sayNamed(r.what || '', named)))}${r.name ? ` · ${esc(r.name)}` : ''}</span>` +
    `<span class="where">${esc(r.where || '')}</span>${r.note ? `<small>${esc(fr(r.note))}</small>` : ''}</button>`;
}

function paintList() {
  list.hidden = !open || !view.rows.length;
  ta.setAttribute('aria-expanded', String(!list.hidden));
  if (list.hidden) return;
  const chips = [],
    rows = [];
  view.rows.forEach((r, i) => (r.chip ? chips : rows).push(rowHtml(r, i)));
  list.innerHTML = `<div class="title">${esc(fr(sayNamed(view.title, named)))}</div>` +
    (chips.length ? `<div class="chips">${chips.join('')}</div>` : '') + rows.join('');
  placeList();
  list.querySelector('[aria-selected]')?.scrollIntoView({
    block: 'nearest'
  });
}

/** The list opens under the line of the cursor (measured on a hidden copy of the field). */
function placeList() {
  const m = $('mirror'),
    cs = getComputedStyle(ta);
  for (const k of ['font', 'letterSpacing', 'padding', 'borderWidth', 'boxSizing', 'textTransform']) m.style[k] = cs[k];
  m.textContent = ta.value.slice(0, ta.selectionStart);
  const at = document.createElement('span');
  at.textContent = '\u200b';
  m.appendChild(at);
  const narrow = window.matchMedia('(max-width: 699px)').matches,
    line = parseFloat(cs.lineHeight) || 24,
    left = narrow ? 0 : Math.max(0, Math.min(at.offsetLeft - 20, ta.offsetWidth - list.offsetWidth));
  list.style.left = `${left}px`;
  list.style.top = `${ta.offsetTop + Math.min(at.offsetTop - ta.scrollTop + line + 4, ta.offsetHeight + 4)}px`;
}

/** The route as written, for the map: the reader's own order, plus the bearings and distances the page places itself. */
async function routeOnMap() {
  const text = withoutHoles(finished()),
    {
      dep,
      arr
    } = known;
  if (!text) return [];
  const m = await routeModel(text, {
      dep,
      arr,
      base: db
    }),
    rules = flightRules(m.reading.rules, {
      dep,
      arr
    }),
    out = [];
  let rule = rules?.start || null,
    next = 0;
  for (const t of m.tokens) {
    let p = null;
    if (t.pt) p = {
      ...t.pt,
      kind: t.pt.id === dep || t.pt.id === arr ? 'ad' : 'point',
      label: sayNamed(t.pt.id, named),
      named: named.has(t.pt.id)
    };
    else {
      const k = tokenize(t.keep)[0],
        at = k?.form === 'brgdist' && await radialPoint(db, k.point, k.brg, k.nm, out.at(-1));
      if (at) p = {
        ...at,
        id: k.id,
        label: k.id,
        kind: 'radial'
      };
    }
    if (!p) continue;
    p.rule = rule;
    const change = rules?.changes[next];
    if (change && change.at === p.id) {
      rule = change.rule;
      next++;
    }
    out.push(p);
  }
  return out;
}

async function paintMap(turn) {
  if (!db) return;
  const route = await routeOnMap();
  if (turn !== undefined && turn !== seq) return;
  const rows = view.rows,
    mark = rows[hi],
    withPlace = rows.map((r, i) => ({
      r,
      i
    })).filter(x => open && x.r.place && !x.r.chip),
    shown = withPlace.slice(0, 8);
  if (mark?.place && !shown.some(x => x.i === hi)) shown.push({
    r: mark,
    i: hi
  });
  const way = mark?.route || (open && env?.airway) || '',
    ray = open ? (mark?.ray ? mark : rows.find(r => r.ray)) : null,
    beacon = ray && pool.places.find(p => p.kind === 'navaid' && ray.main.startsWith(p.id));
  $('tip').hidden = true;
  spots = drawMap(svg, {
    dots: (pool?.places || []).filter(p => p.sub !== 'ADHP'), // procedure points are listed when asked by name only
    view: frame,
    route,
    airway: way ? pool.segs.filter(s => s.route === way).map(s => [s.a, s.b]) : [],
    cands: ray ? (mark?.place ? [{
      ...mark.place,
      label: mark.main,
      i: hi,
      hi: true
    }] : []) : shown.map(x => ({
      lat: x.r.place.lat,
      lon: x.r.place.lon,
      label: x.r.place.name && x.r.place.kind === 'vrp' ? x.r.place.name : x.r.main,
      i: x.i,
      hi: x.i === hi
    })),
    from: open && !ray ? env?.here || null : null,
    ray: beacon ? [beacon, ray.ray] : null
  });
}

// ---------------------------------------------------------------- the reading under the editor
const badLines = (m, half, dep) => {
  const out = [];
  if (m.unresolved.length) out.push(`Points inconnus : ${m.unresolved.join(', ')}`);
  const name = m.unresolved.find(w => /^\p{L}{3,}$/u.test(w));
  if (name) out.push(`Pour chercher un nom, mettez-le entre apostrophes : '${name}`);
  for (const w of new Set(m.badAirways.map(x => x.w))) out.push(`Voie ${w} : non reliée dans la base, tronçon tracé en direct`);
  for (const x of m.far) out.push(`${x.id} : le seul lieu connu est à ${x.nm} NM de la route : non placé`);
  for (const j of m.jumps) out.push(`${j.a} → ${j.b} : ${j.nm} NM d’un point au suivant, à vérifier`);
  for (const h of half) out.push(h.why === 'vfr' ?
    `« ${h.word} » : la lecture ne voit pas le passage à vue écrit dans ce groupe. Écrivez « VFR » après le point, avec une espace.` :
    h.why === 'speed' ? `« ${h.word} » : seule la vitesse est lue, pas le reste.` :
    `« ${h.word} » : ce qui suit « / » n’est pas lu.`);
  // the reader attaches a change written after a bearing and distance to the named point before it: said
  const words = m.tokens.map(t => t.pt ? t.pt.id : t.keep);
  words.forEach((w, i) => {
    if ((w === 'VFR' || w === 'IFR') && tokenize(words[i - 1] || '')[0]?.form === 'brgdist') {
      const r = m.reading.rules.find(x => x.rule === w);
      out.push(`« ${words[i - 1]} ${w} » : la lecture place ce changement à ${r?.after || dep}, pas à la radiale.`);
    }
  });
  return out;
};

/** The reading, of the text without the word still being typed. */
async function read() {
  const text = finished();
  if (!db || text === readText) return;
  readText = text;
  const turn = ++readSeq,
    holes = holesOf(text),
    clean = withoutHoles(text),
    {
      dep,
      arr
    } = await ends(clean),
    m = clean ? await routeModel(clean, {
      dep,
      arr,
      base: db
    }) : null;
  if (turn !== readSeq) return;
  const rules = m && flightRules(m.reading.rules, {
    dep,
    arr
  });
  $('letter').textContent = holes.length || !rules ? '–' : rules.letter;
  $('letterSay').textContent = fr(holes.length ? 'Lettre du vol : quand les trous seront remplis.' : rules ? {
    I: 'Tout le vol aux instruments.',
    V: 'Tout le vol à vue.',
    Y: 'D’abord aux instruments, puis à vue.',
    Z: 'D’abord à vue, puis aux instruments.'
  } [rules.letter] : 'Lettre du vol : écrivez « VFR » ou « IFR » dans la route pour la déduire.');
  const lines = [];
  if (holes.length) lines.push(['todo', `À remplir : ${holes.map(h => h.label.replace(/-/g, ' ')).join(', ')}.`]);
  if (m) {
    // the words of the reading are those the quote screen already writes under its route field
    const tt = (row, v = {}) => row[0].replace(/\{(\w+)\}/g, (_, k) => v[k] ?? ''),
      said = readingLines({
        ...m.reading,
        dep,
        arr
      }, 0, {
        tt,
        esc,
        lang: () => 'fr'
      });
    // a template not yet filled says nothing of the flight rules
    for (const k of [...holes.length ? [] : ['rrules'], 'rsteps', 'rspeeds', 'rstays', 'rnotund'])
      if (said[k]) lines.push([said[k].kind, said[k].text]);
    lines.push(...await radialLines(m));
    for (const l of badLines(m, halfRead(clean, {
        dep,
        arr
      }), dep)) lines.push(['reserve', l]);
    if (!lines.some(l => l[0] === 'reserve') && !holes.length) lines.push(['ok', 'Tous les mots sont compris.']);
    for (const l of noCode(clean)) lines.push(['todo', l, true]); // the name is already in the words to file
  }
  const said = await pointNames(db, text, picked);
  if (turn !== readSeq) return;
  $('reading').innerHTML = lines.map(([kind, t, asIs]) => `<p class="${esc(kind)}">${esc(fr(asIs ? t : sayNamed(t, said)))}</p>`).join('');
}

/** A bearing and distance: the reader of the suite reads it and places nothing; this page places it on its map, and says
 *  where. Only a beacon it does not find is a warning. */
async function radialLines(m) {
  const out = [];
  for (const w of m.reading.unplaced) {
    const k = tokenize(w)[0],
      at = k?.form === 'brgdist' && await radialPoint(db, k.point, k.brg, k.nm, m.points.at(-1));
    out.push(at ? ['', `${w} : radiale ${String(k.brg).padStart(3, '0')}° et ${k.nm} NM de ${k.point}, placé sur la carte (${icaoCoord(at.lat, at.lon)}). Le devis ne le compte pas encore.`] : ['reserve', `${w} : balise inconnue, ce point n’est pas placé.`]);
  }
  return out;
}

/** A departure or a destination written as coordinates: what the flight plan asks then. */
function noCode(text) {
  const words = text.toUpperCase().split(/[\s,]+/).filter(Boolean),
    isCoord = w => tokenize(w)?.[0]?.kind === 'coord',
    // the suite's own rule for item 18 (fpl.js): the position, then the name without accents nor hyphens
    say = w => placeWord({
      ...tokenize(w)[0],
      name: picked.get(w) || ''
    }),
    out = [];
  if (words.length > 1 && isCoord(words[0])) out.push(`Départ sans code : au plan de vol, case 13 « ZZZZ » et case 18 « DEP/${say(words[0])} ».`);
  if (words.length > 1 && arrivals.has(words.at(-1))) out.push(`Arrivée sans code : case 16 « ZZZZ » et case 18 « DEST/${say(words.at(-1))} ».`);
  return out;
}

// ---------------------------------------------------------------- writing
/** One change of the field, as typing would do it (the undo of the browser keeps working). */
function put(text, caret, end) {
  const old = ta.value;
  let a = 0,
    b = 0;
  while (a < old.length && a < text.length && old[a] === text[a]) a++;
  while (b < old.length - a && b < text.length - a && old[old.length - 1 - b] === text[text.length - 1 - b]) b++;
  writing = true;
  ta.focus();
  if (text !== old) {
    ta.setSelectionRange(a, old.length - b);
    const bit = text.slice(a, text.length - b);
    if (!document.execCommand(bit ? 'insertText' : 'delete', false, bit)) ta.setRangeText(bit, a, old.length - b, 'end');
    if (ta.value !== text) ta.value = text;
  }
  ta.setSelectionRange(caret, end);
  writing = false;
}

/** The name of a place written as coordinates, kept to be said beside them. */
function remember(row, destination) {
  if (!['vrp', 'city'].includes(row.place?.kind)) return;
  picked.set(row.insert, row.place.name || row.place.id);
  if (destination || row.place.kind === 'city') arrivals.add(row.insert); // said as the destination when it is the last word
}

/** A quoted name just closed that only one code or position answers is written in its place, even if the pilot has typed
 *  on; with several, the list stays and the pilot chooses. */
async function writeName(start, word) {
  const c = contextAt(ta.value, start + word.length);
  if (!c.quoted || c.start !== start) return;
  const e = await envOf(c, db, {
      dep: (await ends(c.before)).dep
    }),
    rows = rowsFor(c, e, await poolWith(c, e), null).rows;
  // several places that write the same thing (a town and the reporting point over it) leave nothing to choose
  if (!rows[0]?.place || new Set(rows.map(r => r.insert)).size !== 1 || ta.value.slice(start, start + word.length) !== word) return;
  if (ta.selectionStart === start + word.length) return take(rows[0], c); // nothing typed since: as a line taken
  remember(rows[0], false);
  const move = at => at >= start + word.length ? at + rows[0].insert.length - word.length : at;
  put(ta.value.slice(0, start) + rows[0].insert + ta.value.slice(start + word.length), move(ta.selectionStart), move(ta.selectionEnd));
  refresh();
}

function take(i, at = ctx) {
  const row = typeof i === 'number' ? view.rows[i] : i;
  if (!row || !at) return;
  const out = applyRow(ta.value, at, row),
    destination = at.hole?.label === 'arrivée' || mode?.kind === 'arrival';
  if (!out) return;
  remember(row, destination);
  mode = out.mode;
  typing = null;
  open = true;
  if (out.caret !== null) put(out.text, out.caret, out.end);
  else ta.focus();
  taken = ['place', 'dist'].includes(row.type) && out.caret !== null ? out : null;
  // the arrival written ends the route: the list closes
  if ((row.place?.kind === 'ad' && at.before.trim() || destination && row.place) && !holesOf(ta.value).length) open = false;
  refresh();
}

/** A point touched on the map is written at the cursor. It takes the place of the word there only when that word is the
 *  start of its code or of its name: anything else the pilot wrote stays, and the point goes after it. */
function takePlace(place) {
  const text = ta.value;
  let at = contextAt(text, ta.selectionStart, ta.selectionEnd);
  const after = pos => ({
    start: pos,
    end: pos,
    before: text.slice(0, pos),
    prefix: '',
    word: '',
    hole: null,
    group: null
  });
  if (at.group || at.hole?.label.startsWith('vitesse')) { // a speed is expected here: the point goes to its own place
    const hole = holesOf(text).find(h => h.label === 'point' && h.start > at.start);
    at = hole ? contextAt(text, hole.start, hole.end) : after(at.end);
  } else if (!at.hole && at.word) {
    const typed = plain(unquote(at.word));
    if (!(plain(place.id).startsWith(typed) || ` ${plain(place.name)}`.includes(` ${typed}`))) at = after(at.end);
  }
  mode = null;
  take({
    type: 'place',
    place,
    insert: ['vrp', 'city'].includes(place.kind) ? icaoCoord(place.lat, place.lon) : place.id
  }, at);
}

/** The drawn place nearest to the finger or the mouse, within reach. */
function spotAt(e) {
  const box = svg.getBoundingClientRect(),
    x = e.clientX - box.left,
    y = e.clientY - box.top;
  let best = null,
    near = e.pointerType === 'mouse' ? 10 : 18;
  for (const s of spots) {
    const d = Math.hypot(s.x - x, s.y - y);
    if (d < near)[best, near] = [s, d];
  }
  return best;
}

function zoom(factor, x = svg.clientWidth / 2, y = svg.clientHeight / 2) {
  const z = Math.min(40, Math.max(.3, frame.z * factor)),
    k = z / frame.z,
    // the point under the cursor stays under it
    ox = x - svg.clientWidth / 2 + 15,
    oy = y - svg.clientHeight / 2;
  frame.dx = ox - (ox - frame.dx) * k;
  frame.dy = oy - (oy - frame.dy) * k;
  frame.z = z;
  paintMap();
}

function nextHole(back) {
  const holes = holesOf(ta.value),
    at = ta.selectionStart,
    h = back ? [...holes].reverse().find(x => x.start < at) || holes.at(-1) : holes.find(x => x.start > at) || holes[0];
  if (!h) return false;
  ta.setSelectionRange(h.start, h.end);
  open = true;
  refresh();
  return true;
}

/** On a phone the map comes to the top of the screen, so that the text and the list stand under it. */
const toMap = () => {
  if (window.matchMedia('(max-width: 699px)').matches) $('mapbox').scrollIntoView({
    block: 'start'
  });
};

ta.addEventListener('input', ev => {
  if (writing) return;
  const glued = glueSlash(taken, ta.value);
  taken = null;
  if (glued) put(glued.text, glued.caret, glued.caret);
  open = true;
  const c = contextAt(ta.value, ta.selectionStart, ta.selectionEnd);
  typing = c.prefix ? c.start : null;
  spaced = !c.prefix && ta.selectionStart === ta.value.length && /\s$/.test(ta.value);
  // a name closed by this input (typed, pasted, or written whole by a phone keyboard); undoing gives the name back for good
  const closed = closedNames(ta.value);
  if (!ev.inputType?.startsWith('history'))
    for (const n of closed)
      if (!names.has(n.word)) writeName(n.start, n.word);
  names = new Set(closed.map(n => n.word));
  refresh();
});
ta.addEventListener('keydown', e => {
  const shown = !list.hidden,
    takable = view.rows.map((r, i) => r.type === 'say' ? -1 : i).filter(i => i >= 0);
  if (shown && (e.key === 'ArrowDown' || e.key === 'ArrowUp') && takable.length) {
    e.preventDefault();
    const at = takable.indexOf(hi),
      step = e.key === 'ArrowDown' ? 1 : -1;
    hi = takable[at < 0 ? step > 0 ? 0 : takable.length - 1 : (at + step + takable.length) % takable.length];
    paintList();
    paintMap();
  } else if (shown && hi >= 0 && (e.key === 'Enter' || e.key === 'Tab' && !e.shiftKey)) {
    e.preventDefault();
    take(hi);
  } else if (e.key === 'Tab' && holesOf(ta.value).length) {
    if (nextHole(e.shiftKey)) e.preventDefault();
  } else if (e.key === 'Escape' && shown) {
    e.preventDefault();
    open = false;
    paintList();
    paintMap();
    read();
  } else if (e.key === ' ' && e.ctrlKey) {
    e.preventDefault();
    open = true;
    refresh();
  }
});
ta.addEventListener('keyup', e => {
  if (['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key) || !open && ['ArrowUp', 'ArrowDown'].includes(e.key)) {
    typing = null;
    refresh();
  }
});
ta.addEventListener('click', () => {
  // a tap on a hole takes the whole hole, so typing replaces it
  const h = holesOf(ta.value).find(x => ta.selectionStart > x.start && ta.selectionStart < x.end && ta.selectionEnd === ta
    .selectionStart);
  if (h) ta.setSelectionRange(h.start, h.end);
  open = true;
  typing = null;
  refresh();
});
ta.addEventListener('focus', () => {
  if (writing) return;
  toMap();
  open = true;
  refresh();
});
ta.addEventListener('blur', () => {
  open = false;
  typing = null;
  paintList();
  paintMap();
  read();
});
// a line of the list or a point of the map is taken without the field losing the cursor
for (const el of [list, svg, $('zoomIn'), $('zoomOut')]) el.addEventListener('mousedown', e => e.preventDefault());
list.addEventListener('click', e => {
  const hit = e.target.closest('[data-i]');
  if (hit) take(+hit.getAttribute('data-i'));
});

// on the map: a touch takes, a slide moves, the wheel and the two buttons zoom
let press = null;
svg.addEventListener('pointerdown', e => {
  press = {
    x: e.clientX,
    y: e.clientY,
    dx: frame.dx,
    dy: frame.dy,
    moved: false,
    row: e.target.closest('[data-i]')?.getAttribute('data-i') ?? null
  };
});
svg.addEventListener('pointermove', e => {
  if (press) {
    const x = e.clientX - press.x,
      y = e.clientY - press.y;
    if (!press.moved && Math.hypot(x, y) < 6) return;
    if (!press.moved) svg.setPointerCapture(e.pointerId);
    press.moved = true;
    frame.dx = press.dx + x;
    frame.dy = press.dy + y;
    paintMap();
    return;
  }
  // the mouse over a place names it, so that one knows what a click will write
  const s = spotAt(e),
    tip = $('tip');
  tip.hidden = !s;
  if (!s) return;
  tip.textContent = [s.place.id, s.place.name].filter((v, i, a) => v && a.indexOf(v) === i).join(' · ');
  tip.style.left = `${Math.min(s.x + 10, svg.clientWidth - tip.offsetWidth - 4)}px`;
  tip.style.top = `${Math.max(2, s.y - 28)}px`;
});
svg.addEventListener('pointerup', e => {
  const p = press;
  press = null;
  if (!p || p.moved || e.button > 0 || ta.disabled) return;
  if (p.row !== null) return take(+p.row);
  const s = spotAt(e);
  if (s) takePlace(s.place);
});
svg.addEventListener('pointercancel', () => press = null);
svg.addEventListener('pointerleave', () => $('tip').hidden = true);
svg.addEventListener('wheel', e => {
  e.preventDefault();
  const box = svg.getBoundingClientRect();
  zoom(e.deltaY < 0 ? 1.25 : .8, e.clientX - box.left, e.clientY - box.top);
}, {
  passive: false
});
$('zoomIn').addEventListener('click', () => zoom(1.6));
$('zoomOut').addEventListener('click', () => zoom(.625));

// ---------------------------------------------------------------- the templates, the help, the base
/** A skeleton with holes; the departure and the arrival already written are kept. */
async function template(kind) {
  frame.box = null;
  const old = ta.value,
    {
      dep,
      arr
    } = await ends(old),
    d = dep || '‹départ›',
    a = arr && arr !== dep ? arr : '‹arrivée›',
    text = kind === 'Y' ? `${d} ‹vitesse› ‹point› ‹point› VFR ${a}` : `${d} ‹vitesse-à-vue› ‹point›/‹vitesse› IFR ‹point› ${a}`;
  before = old.trim() ? old : null;
  $('undo').hidden = before === null;
  open = true;
  typing = null;
  mode = null;
  const h = holesOf(text)[0];
  put(text, h.start, h.end);
  toMap();
  refresh();
}
$('tplY').addEventListener('click', () => template('Y'));
$('tplZ').addEventListener('click', () => template('Z'));
$('clear').addEventListener('click', () => {
  frame.box = null;
  if (ta.value.trim()) before = ta.value;
  $('undo').hidden = before === null;
  mode = null;
  typing = null;
  open = true;
  put('', 0, 0);
  refresh();
});
$('undo').addEventListener('click', () => {
  if (before === null) return;
  const text = before;
  before = null;
  $('undo').hidden = true;
  typing = null;
  put(text, text.length, text.length);
  refresh();
});
$('info').addEventListener('click', () => {
  const box = $('help');
  box.hidden = !box.hidden;
  $('info').setAttribute('aria-expanded', String(!box.hidden));
});
window.addEventListener('resize', () => {
  if (!list.hidden) placeList(); // a turned phone or a narrowed window: the list is placed again
  paintMap();
});

// `#essai` forces the invented base
loadBase({
  invented: location.hash === '#essai'
}).then(b => {
  db = b.db;
  real = b.real;
  $('which').textContent = fr(real ? 'Base aéronautique de cet appareil.' :
    'Base d’essai inventée : terrains LFXC et LFXD.');
  $('other').textContent = real ? 'Base d’essai' : 'Base aéronautique';
  $('other').hidden = !real && location.hash !== '#essai';
  $('other').addEventListener('click', () => {
    location.hash = real ? '#essai' : '';
    location.reload();
  });
  ta.disabled = false;
  for (const id of ['tplY', 'tplZ', 'clear']) $(id).disabled = false;
  paintMap();
  read();
});
