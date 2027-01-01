// V3 fuel — the route helper of the route field (V3_SPECIFICATION § 10.31 part 4, SOG-1005): under the word at the cursor, seven
// lines at most — SID and STAR names, airways around the previous point, places (nearest first), the words of the rules, speeds and
// levels, bearing and distance from a beacon —; a line taken writes at the cursor. The same list as the aerodrome fields
// (suggest.js): laid over the page, ↑ ↓ Enter Esc, tap, closed on blur. Above the field, the Y / Z skeletons (route_strip.js).
// What the lines ARE comes from route_rows.js (pure); this file only ties them to the field, the list and the Map beside.
// Nothing is read or written of the flight while typing: the field is read when it is left (module.js).
// SOG-1029 (the user, 1 Jan 2027: « c'était sur la carte en sidecar. avec le vrai fond, sans bouger le zoom »): while the field has the cursor,
// the route as typed, the lines of the open list (the one reached with the arrows put forward) and the ray of a radial are sent to the
// Map beside by ONE window event, « route-draft » (modules/maps/INTEGRATION.md): completion, the exception of the typing rule — nothing is
// written, nothing asked of the network, the Map neither frames nor zooms. Leaving the field clears it (detail null). No Map beside: the list alone.
//
// Narrow interface (createRouteComplete(host) → api):
//   host = {
//     ctx,             the mount's context (t, aerodb)
//     body(),          the body of the screen (null once unmounted)
//     names(),         { sid: [names], star: [names] } of the two aerodromes (the procedures card), or nothing
//     route(),         the flight's route { text, dep, arr, points }
//     plan(),          { tasKt, levelFt } of the flight planned
//     gone()           has the mount been unmounted or replaced
//   }
//   api = { onInput, onKey, onFocusOut, onPointerDown, onClick, draw, readable(text), stop, texts }
import {
  createSuggestList
} from './suggest.js';
import {
  blankRoute,
  createRouteHelp,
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
    strip = null, // the row of the Y / Z skeletons
    stripAt = null, // the element it was built in: the body is drawn again, the row with it
    sent = false; // a draft is on the Map beside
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
      fitBelow: true // under the field, never over the skeletons above it
    });

  // ------------------------------------------------------------- the skeletons, the Map beside
  function band() {
    const el = body()?.querySelector('[data-rstrip]') || null;
    if (el !== stripAt) {
      strip?.destroy();
      stripAt = el;
      strip = el ? createRouteStrip(el, {
        t,
        onTemplate: template
      }) : null;
    }
    return strip;
  }

  /** The skeletons are offered while no route is written: the pilot's text is never replaced. */
  const offer = ta => band()?.templates(blankRoute(ta.value, host.route().dep, host.route().arr));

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

  /** The row above the field and the line under it, drawn again with the body (module.js) and after a line taken. */
  function draw() {
    const ta = field();
    if (!ta) return;
    offer(ta);
    sayBlanks(ta);
  }

  /** What the Map beside writes while the pilot types (SOG-1029): the window event « route-draft », its detail null once the field is left.
   *  Only positions and short names: { route: [{ lat, lon, id }], cands: [{ lat, lon, label, hi }], from, ray: [a, b] | null, airway: [[a, b]] }. */
  function send(detail) {
    if (!detail && !sent) return;
    sent = !!detail;
    window.dispatchEvent(new CustomEvent('route-draft', {
      detail
    }));
  }

  /** The route as typed, the lines of the list (`hi`: the value reached with the arrows) and the ray of a radial, sent to the Map beside; only
   *  while the field has the cursor. `route`: the route placed by the reader for the text of the open list. */
  function preview(rows, env, route, hi = null) {
    if (document.activeElement !== field()) return;
    const ray = rows.find(r => r.ray);
    send({
      route: (route || []).map(p => ({
        lat: p.lat,
        lon: p.lon,
        id: p.id
      })),
      cands: rows.filter(r => r.place).map(r => ({
        lat: r.place.lat,
        lon: r.place.lon,
        label: r.main,
        hi: hi != null && String(r.value) === String(hi)
      })),
      from: env?.here && Number.isFinite(+env.here.lat) && Number.isFinite(+env.here.lon) ? {
        lat: +env.here.lat,
        lon: +env.here.lon
      } : null,
      airway: env?.airway && open?.pool?.segs ? open.pool.segs.filter(s => s.route === env.airway).map(s => [s.a, s.b]) : [],
      ray: ray ? [ray.from, ray.ray] : null
    });
  }

  /** On a phone, or with the keyboard up: the line typed and three lines of the list stay on screen — the page is scrolled to the field when
   *  they would not (measured on what the screen shows, no timer); the open list then follows its field (suggest_list.js reposition). */
  function keepInSight() {
    const vv = window.visualViewport,
      height = vv?.height || window.innerHeight;
    if (window.innerWidth > 700 && height > window.innerHeight * .75) return;
    const ta = field(),
      el = box(),
      lines = el && !el.hidden ? el.querySelectorAll('[role="option"]') : [],
      third = lines[Math.min(2, lines.length - 1)];
    if (!ta || !third) return;
    const bar = document.querySelector('.f-tabbar')?.getBoundingClientRect(),
      top = Math.max(vv?.offsetTop || 0, document.querySelector('.f-head')?.getBoundingClientRect().bottom || 0),
      // the list stops 8 px above the phone's bottom bar (fitBelow); the side rail of a wide screen takes no height
      bottom = Math.min((vv?.offsetTop || 0) + height, bar && bar.width > bar.height && bar.top > 0 ? bar.top - 8 : Infinity),
      f = ta.getBoundingClientRect(),
      l = third.getBoundingClientRect();
    if (l.bottom <= bottom + 1 && l.top >= top - 1 && f.top >= top - 1) return;
    window.scrollBy(0, f.top - top - 4);
    list.reposition();
  }

  /** The value of the line reached with the arrows, or null. */
  const reached = () => box()?.querySelector('[role="option"][aria-selected="true"]')?.dataset.token ?? null;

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
    if (!rows.length) list.close();
    else {
      box()?.setAttribute('aria-label', found.view.title || t(TX.listLabel));
      list.show(ta, hitsOf(rows));
      keepInSight();
    }
    // the route as typed, for the Map beside: read after the list, never before it (the list is what the pilot waits for)
    const r2 = await help.scene({
      text: value,
      dep: r.dep,
      arr: r.arr
    }).catch(() => null);
    if (!list.live(seq) || field() !== ta || ta.value !== value) return;
    open.route = r2?.route || [];
    preview(rows, found.env, open.route);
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
    // the line reached with the arrows is put forward on the Map beside (SOG-1029)
    else if (used && open && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) preview(open.view.rows, open.env, open.route, reached());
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
    send(null); // the field left: the Map beside draws the flight again, read with the field (module.js)
    read(e.target);
    draw();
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
      send(null);
      strip?.destroy();
    },
    texts: TX
  };
}
