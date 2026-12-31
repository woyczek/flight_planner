// V3 fuel — the route helper of the route field (V3_SPECIFICATION § 10.31 part 4, SOG-1005): under the word at the cursor, seven
// lines at most — SID and STAR names, airways around the previous point, places (nearest first), the words of the rules, speeds and
// levels, bearing and distance from a beacon —; a line taken writes at the cursor. The same list as the aerodrome fields
// (suggest.js): laid over the page, ↑ ↓ Enter Esc, tap, closed on blur. Above the field, a small map that folds (route_strip.js).
// What the lines ARE comes from route_rows.js (pure); this file only ties them to the field, the list and the map.
// Nothing is read or written of the flight while typing: the field is read when it is left (module.js).
//
// Narrow interface (createRouteComplete(host) → api):
//   host = {
//     ctx,             the mount's context (t, aerodb)
//     body(),          the body of the screen (null once unmounted)
//     names(),         { sid: [names], star: [names] } of the two aerodromes (the procedures card), or nothing
//     route(),         the flight's route { text, dep, arr, points }
//     plan(),          { tasKt, levelFt } of the flight planned
//     folded(), setFolded(bool)   the map's fold, kept on the device
//     gone()           has the mount been unmounted or replaced
//   }
//   api = { onInput, onKey, onFocusOut, onPointerDown, onClick, draw, readable(text), stop, texts }
import {
  createSuggestList
} from './suggest.js';
import {
  blankRoute,
  createRouteHelp,
  endOfRoute,
  glueSlash,
  holesOf,
  rowLabel,
  skeleton,
  withoutHoles,
  toNextBlank
} from './route_rows.js';
import {
  createNear
} from './route_near.js';
import {
  createRouteStrip
} from './route_strip.js';
import {
  TEXTS
} from './route_help_texts.js';

const TX = {
  listLabel: ['Éléments de route proposés', 'Suggested route items', 'Vorgeschlagene Routenelemente', 'Elementos de ruta propuestos']
};

/** The route helper of one mount of the Fuel screen. */
export function createRouteComplete(host) {
  const ctx = host.ctx,
    t = (row, v) => ctx.t(row, v),
    help = createRouteHelp({
      base: ctx.aerodb,
      near: createNear(ctx.aerodb)
    });
  let open = null, // what the open list was made of: { value, v, ctx, env, view }
    mode = null, // the list a line asked for (speeds, radials, SIDs), for the word it starts at
    taken = null, // the field as a line taken left it, for a « / » typed right after
    wrote = false, // the field was written here since it was last read: leaving it reads it
    inserting = false, // the field is being written by this file
    strip = null,
    stripAt = null, // the element the map was built in: the body is drawn again, the map with it
    scene = null, // the route drawn last
    drawn = 0;
  const body = () => host.gone() ? null : host.body(),
    field = () => body()?.querySelector('[data-k="rtext"]') || null,
    box = () => body()?.querySelector('[data-rtsug]') || null,
    list = createSuggestList({
      body,
      box: '[data-rtsug]',
      attr: 'token',
      idPrefix: 'fu-rtsug',
      fields: () => [field()],
      owns: el => el?.dataset?.k === 'rtext',
      write,
      fitBelow: true // under the field, never over the map above it
    });

  // ------------------------------------------------------------- the map
  function band() {
    const el = body()?.querySelector('[data-rstrip]') || null;
    if (el !== stripAt) {
      strip?.destroy();
      stripAt = el;
      scene = null;
      strip = el ? createRouteStrip(el, {
        t,
        toggle: body().querySelector('[data-block=route] [data-do=rstrip]'), // on the line of the title
        folded: host.folded,
        setFolded: host.setFolded,
        bare: () => bare && !asked,
        reveal: () => asked = true,
        onPick: pickPlace,
        onTemplate: template,
        moved: again
      }) : null;
    }
    return strip;
  }

  // nothing to draw (no place of the base around, no point but the two aerodromes): the map stays folded, unless the pilot
  // asks for it; known from the last drawing, so that a screen drawn again does not fold and unfold. Never written anywhere
  let bare = true,
    asked = false;

  // a gesture under way (a finger or the mouse down): what opens above the field then would move the button being touched
  let pressing = false;
  const lifted = [];
  const press = () => pressing = true,
    lift = () => {
      pressing = false;
      for (const done of lifted.splice(0)) done();
    };
  const PRESSES = [
    ['pointerdown', press],
    ['pointerup', lift],
    ['pointercancel', lift]
  ];
  for (const [type, on] of PRESSES) document.addEventListener(type, on, true);
  /** Once the gesture under way is over and its click served. */
  const handsOff = () => new Promise(done => pressing ? lifted.push(done) : done()).then(painted);

  /** The skeletons are offered while no route is written: the pilot's text is never replaced. */
  const offer = ta => strip?.templates(blankRoute(ta.value, host.route().dep, host.route().arr));

  /** « À remplir : … » under the field while it holds a blank of a skeleton. */
  function sayBlanks(ta) {
    const line = body()?.querySelector('[data-rholes]'),
      left = [...new Set(holesOf(ta.value).map(h => h.label.toLowerCase()))],
      text = left.length ? t(TEXTS.toFill, {
        l: left.join(', ')
      }) : '';
    if (!line || line.textContent === text) return;
    line.textContent = text;
    line.hidden = !text;
  }

  /** The route of the field and the places around its end, drawn: on a gesture, never on a keystroke. */
  async function draw() {
    const map = band(),
      ta = field();
    if (!map || !ta) return;
    offer(ta);
    sayBlanks(ta);
    const n = ++drawn,
      r = host.route(),
      next = await help.scene({
        text: ta.value,
        dep: r.dep,
        arr: r.arr,
        known: r.points
      }).catch(() => null);
    if (!next || n !== drawn || map !== strip) return;
    const nothing = !next.dots.length && !next.route.some(p => p.kind !== 'ad');
    if (nothing !== bare) {
      await handsOff();
      if (n !== drawn || map !== strip) return;
      // never while the field has the cursor: it would jump under the pilot's words; the drawing on leaving it does it
      if (document.activeElement !== field()) bare = nothing;
    }
    map.draw(scene = next);
  }

  /** The lines of the list shown on the map, without moving it. */
  function preview(rows, env) {
    if (!strip || !scene) return;
    const ray = rows.find(r => r.ray);
    strip.draw({
      ...scene,
      cands: rows.filter(r => r.place).map(r => ({
        ...r.place,
        label: r.main
      })),
      from: env.here,
      airway: env.airway ? open.pool.segs.filter(s => s.route === env.airway).map(s => [s.a, s.b]) : [],
      ray: ray ? [ray.from, ray.ray] : null
    }, {
      still: true
    });
  }

  /** What the screen shows of the field and of the list: the map folds by itself when three lines would not fit (route_strip.js). */
  function measure() {
    const ta = field(),
      el = box();
    if (!ta || !el || el.hidden) return null;
    const lines = el.querySelectorAll('[role="option"]'),
      third = lines[Math.min(2, lines.length - 1)],
      bar = document.querySelector('.f-tabbar')?.getBoundingClientRect();
    return third ? {
      edge: document.querySelector('.f-head')?.getBoundingClientRect().bottom || 0,
      // the list stops 8 px above the phone's bottom bar (fitBelow); the side rail of a wide screen takes no height
      floor: bar && bar.width > bar.height && bar.top > 0 ? bar.top - 8 : Infinity,
      field: ta.getBoundingClientRect(),
      third: third.getBoundingClientRect()
    } : null;
  }

  // ------------------------------------------------------------- the list
  const hitsOf = rows => rows.map(r => ({
    value: r.value,
    text: r.main,
    label: rowLabel(r)
  }));

  /** Once the screen has painted what the keystroke wrote: the base is read after that, never before. No timer: the next
   *  frame, then one message, which the browser hands over after painting it. */
  const painted = () => new Promise(done => document.hidden ? done() : requestAnimationFrame(() => {
    const channel = new MessageChannel();
    channel.port1.onmessage = () => {
      channel.port1.close();
      done();
    };
    channel.port2.postMessage(null);
  }));

  /** The list at the cursor. `inputType`: what the keystroke did (a quoted name closed by it is written at once). */
  async function suggest(ta, inputType = '') {
    const seq = list.ticket();
    await painted();
    // a word already typed over is not looked for
    if (!list.live(seq) || field() !== ta) return;
    const value = ta.value,
      r = host.route(),
      found = await help.suggest({
        text: value,
        caret: ta.selectionStart ?? value.length,
        selEnd: ta.selectionEnd ?? value.length,
        dep: r.dep,
        known: r.points,
        names: host.names?.(),
        plan: host.plan?.(),
        mode,
        live: () => list.live(seq)
      }, t);
    if (field() !== ta) return;
    // an undo (historyUndo) gives the name back and must not write it again
    if (found.convert && inputType.startsWith('insert') && convert(ta, found)) return suggest(ta);
    if (!list.live(seq) || ta.value !== value) return;
    open = {
      ...found,
      value
    };
    const rows = found.view.rows;
    if (!rows.length) {
      list.close();
      return preview([], found.env);
    }
    box()?.setAttribute('aria-label', found.view.title || t(TX.listLabel));
    list.show(ta, hitsOf(rows));
    preview(rows, found.env);
    if (strip?.fit(measure)) again();
  }

  /** The open list placed again, after the map folded or the page scrolled: the line reached with the arrows stays reached
   *  (it is written anew only if its lines differ). */
  function again() {
    const ta = list.input();
    if (!ta || !open) return;
    const hits = hitsOf(open.view.rows),
      shown = list.hits();
    if (hits.length === shown.length && hits.every((h, i) => h.value === shown[i].value)) list.reposition();
    else list.show(ta, hits);
  }

  /** A quoted name, closed, written as the word the reader takes. The browser's own insertion, so that Ctrl+Z gives the name
   *  back. */
  function convert(ta, found) {
    const {
      at,
      raw,
      insert
    } = found.convert;
    if (ta.value.slice(at, at + raw.length) !== raw) return false;
    const after = ta.selectionStart > at + raw.length,
      caret = ta.selectionStart + insert.length - raw.length,
      word = /^\s/.test(ta.value.slice(at + raw.length)) ? insert : `${insert} `,
      end = at + insert.length + 1;
    ta.setSelectionRange(at, at + raw.length);
    inserting = true;
    try {
      if (document.activeElement !== ta || !document.execCommand('insertText', false, word)) ta.setRangeText(word);
    } finally {
      inserting = false;
    }
    const to = after ? caret + word.length - insert.length : end;
    ta.setSelectionRange(to, to);
    wrote = true;
    taken = {
      text: ta.value,
      caret: end,
      end,
      after: at + insert.length
    };
    return true;
  }

  /** The line taken, written at the cursor (the list then gives the field the `input` of a keystroke). */
  function write(ta, value) {
    const row = open?.view.rows.find(r => String(r.value) === String(value));
    if (!row || row.type === 'say' || ta.value !== open.value) return false;
    const out = help.take(open, row);
    if (!out) return false;
    mode = out.mode;
    if (out.caret === null) return false; // a line that only opens another list
    ta.value = out.text;
    ta.setSelectionRange(out.caret, out.end);
    wrote = true;
    taken = out;
    return true;
  }

  /** After a line taken, the list of what may follow. */
  function next() {
    const ta = field();
    if (!ta) return;
    draw();
    suggest(ta);
  }

  /** A place touched on the map. With the cursor in the field it is written there; else added to the route, and read at once. */
  function pickPlace(place) {
    const ta = field();
    if (!ta) return;
    const typing = document.activeElement === ta,
      blank = typing ? null : holesOf(ta.value)[0],
      start = typing ? ta.selectionStart : blank ? blank.start : endOfRoute(ta.value, host.route().arr),
      out = help.place({
        text: ta.value,
        caret: start,
        selEnd: typing ? ta.selectionEnd : blank ? blank.end : start,
        dep: host.route().dep
      }, place);
    if (!out) return;
    ta.value = out.text;
    wrote = true;
    mode = null;
    if (typing) {
      ta.setSelectionRange(out.caret, out.end);
      taken = out;
      next();
    } else {
      read(ta);
      draw();
    }
  }

  /** The skeleton of a Y or Z flight where no route is written yet, its first blank selected. */
  function template(kind) {
    const ta = field();
    const {
      dep,
      arr
    } = host.route();
    if (!ta || !blankRoute(ta.value, dep, arr)) return;
    // the two aerodromes the field holds stay around the skeleton
    ta.value = `${dep ? `${dep} ` : ''}${skeleton(kind, t)}${arr || ''}`;
    const first = holesOf(ta.value)[0];
    ta.focus();
    ta.setSelectionRange(first.start, first.end);
    wrote = true;
    mode = null;
    taken = null;
    offer(ta);
    suggest(ta);
  }

  /** The field written here is read as a field left: the browser says no `change` for what a script wrote. */
  function read(ta) {
    // never for a screen being taken down: the field leaves the page with the focus still on it
    if (wrote && !host.gone() && ta.isConnected && ta.value !== (host.route().text || '')) ta.dispatchEvent(new Event('change', {
      bubbles: true
    }));
    wrote = false;
  }

  // ------------------------------------------------------------- the events of the field
  /** A keystroke in the route field: the list follows the word at the cursor. */
  function onInput(e) {
    const ta = e.target;
    if (ta?.dataset?.k !== 'rtext' || list.picking() || inserting) return;
    if (e.isTrusted === false) return list.close(); // a text set by the screen (an itinerary taken) proposes nothing
    // decided at the keystroke, before anything is read: what is typed next, however fast, lands in the blank
    const hop = e.inputType === 'insertText' && (e.data === ' ' || e.data === '/') && ta.selectionStart === ta.selectionEnd &&
      toNextBlank(ta.value, ta.selectionStart);
    if (hop) {
      ta.value = hop.text;
      ta.setSelectionRange(hop.start, hop.end);
      wrote = true;
    }
    const glued = !hop && taken && glueSlash(taken, ta.value);
    taken = null;
    if (glued) {
      ta.value = glued.text;
      ta.setSelectionRange(glued.caret, glued.caret);
      wrote = true;
    }
    offer(ta);
    suggest(ta, e.inputType || '');
  }

  function onKey(e) {
    const used = list.onKey(e);
    if (used && e.key === 'Enter') next();
    return used;
  }

  function onClick(e) {
    const hit = list.onClick(e);
    if (hit) next();
    else if (e.target?.dataset?.k === 'rtext') takeBlank(e.target);
    return hit;
  }

  /** A blank touched is selected whole: typed over, never typed into. */
  function takeBlank(ta) {
    const at = ta.selectionStart,
      hole = at === ta.selectionEnd && holesOf(ta.value).find(h => at > h.start && at < h.end);
    if (!hole) return;
    ta.setSelectionRange(hole.start, hole.end);
    suggest(ta);
  }

  function onFocusOut(e) {
    list.onFocusOut(e);
    if (e.target?.dataset?.k !== 'rtext' || box()?.contains(e.relatedTarget)) return;
    taken = null;
    mode = null;
    // a map folded by itself comes back once the gesture that left the field is over
    const map = strip;
    handsOff().then(() => map && map === strip && document.activeElement !== field() && map.release());
    read(e.target);
    if (strip) draw();
  }

  return {
    onInput,
    onKey,
    onFocusOut,
    onPointerDown: list.onPointerDown,
    onClick,
    draw,
    /** The text as the reader takes it: the blanks of a skeleton are not words of the route. */
    readable: text => holesOf(text).length ? withoutHoles(text) : text,
    stop: () => {
      for (const [type, on] of PRESSES) document.removeEventListener(type, on, true);
      strip?.destroy();
    },
    texts: TX
  };
}
