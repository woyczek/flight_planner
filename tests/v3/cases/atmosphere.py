"""Area E - atmosphere (PLAN.md section E and the guards of section L; modules/atmosphere/SPEC.md, lots of 24 Oct).

Rules covered
  * the buttons over the map and their labels in four languages (E1);
  * nothing written over the map: no hint pill, no text element (E2, L10);
  * the sheet title carries the flight in brief (E3, L10); Details and Flight contents are compact and closable (E4, L7, L9);
  * one "i" only on the page besides the drawing's legend chip (E5, L8); the "tap the map" hint is a notification, once per page
    life (E6, L10); nothing redraws while the sheet is dragged (E7); the cut's window on the distance axis: a pinch, its marks,
    "Vol entier" (E8), kept through a sheet drag (E9); the frame's "?" opens the Weather chapter at the paragraph of the view
    shown (E10); Escape closes the legend and leaves the full screen on (E11).

Cases: E1 E2 E3 E4 E5 E6 E7 E8 E9 E10 E11.  The module is seeded with the planned flight of lib.FLIGHT; no forecast can be read without the
network, so the cases that need data use the module's offline demonstration (`#atmosphere?donnees=demo`) and say so.
"""
import json
import re

from lib import MAP_JS, ROOT, Fail, Skip, case, norm, tx

T = 'modules/atmosphere/texts.js'
ATM = '[data-module="atmosphere"]'


def row(c, key, **kw):
    return tx(T, key, c.lang, **kw)


def button_sel(c, title_key):
    """Selector of the button whose title is the module's text `title_key`: an overlay button (marked), or Layers, a chip of the
    sheet's line left of its grip since 30 Oct (E15)."""
    if title_key == 'layers':
        return f'{ATM} [data-at="layersBtn"]'
    return c.mark('.f-ov-btn', row(c, title_key))


@case('E1', 'Buttons', 'E', tags=('overlay', 'atmosphere'), screens=False, langs4=True, rule='atmosphere lots of 24 Oct')
def e1(c):
    c.open('atmosphere', flight=True)
    left = [b for b in c.js("[...document.querySelectorAll('.f-ov-left > .f-ov-btn')].map(b => ({ title: b.title, shown: window.__t.shown(b) }))") if b['shown']]
    c.eq([b['title'] for b in left], [], 'left column empty: Layers is on the sheet’s line (E15)', what='visible left buttons')
    c.eq(c.attr(f'{ATM} [data-at="layersBtn"]', 'title'), row(c, 'layers'), 'the chip of the sheet’s line is Layers', what='Layers chip title')
    right = [b for b in c.js("[...document.querySelectorAll('.f-ov-right > .f-ov-btn')].map(b => ({ title: b.title, shown: window.__t.shown(b), full: b.classList.contains('f-ov-full') }))") if b['shown']]
    want = [row(c, 'flightTitle'), row(c, 'infoTitle'), row(c, 'load'), tx('frame/app.js', 'enter', c.lang, after='full: {')]
    # Load carries its cost once known (« Charger (≈ n appels) », E17): compared without it
    loadw = norm(row(c, 'load'))
    got = [loadw if norm(b['title']).startswith(loadw + ' (') else norm(b['title']) for b in right]
    c.eq(got, [norm(w) for w in want], 'right column: Flight, Details, Load, then the frame\'s full screen', what='visible right buttons in order')
    c.ok(right[-1]['full'], 'the last right button is not the full-screen one', 'full screen last')
    c.ok(not c.shown('.at-lvl'), 'the altitude chip is displayed without any grid read', 'hidden until the map\'s grid is read')


@case('E2', 'Nothing written on the map', 'E', tags=('overlay', 'atmosphere'), screens=False, rule='relay\'s review of 24 Oct (L10: no hint pill over the map)')
def e2(c):
    for target in ('atmosphere', 'atmosphere?donnees=demo'):
        c.open(target, flight=True)
        c.wait(2500)
        box = c.js(MAP_JS, 'atmosphere')
        bad = c.js("""(b) => { const out = [], root = document.querySelector('[data-module="atmosphere"]');
          for (const e of root.querySelectorAll('*')) {
            if (e.closest('.f-sheet-panel') || e.closest('.at-map') || /^(STYLE|SCRIPT)$/.test(e.tagName)) continue;
            const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
            if (r.width <= 1 || r.height <= 1 || cs.display === 'none' || cs.visibility === 'hidden') continue;
            const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
            if (cx < b.l || cx > b.r || cy < b.t || cy > b.b) continue;
            if (e.tagName === 'CANVAS' || e.classList.contains('f-ov-btn')) continue;
            if (e.classList.contains('at-box') || e.classList.contains('at-sr')) continue;
            out.push(e.tagName + '.' + e.className + ' ' + (e.textContent || '').trim().slice(0, 40)) }
          return out.slice(0, 4) }""", box)
        c.ok(not bad, f'{target}: elements over the map: {bad}', 'only canvases, the MapLibre container and overlay buttons')
        txt = c.js("""() => { const m = document.querySelector('[data-module="atmosphere"] .at-box'); return [...m.querySelectorAll('*')].filter(e => !e.closest('.at-map') && e.children.length === 0 && (e.textContent || '').trim()
          && window.__t.shown(e)).map(e => e.textContent.trim().slice(0, 40)) }""")
        c.ok(not txt, f'{target}: text over the map: {txt}', 'no text written on the map')


@case('E3', 'Title', 'E', tags=('sheet', 'atmosphere'), screens=False, langs4=True, rule='V3_SPECIFICATION 7.1.6; relay\'s review')
def e3(c):
    c.open('atmosphere', flight=True)
    title = c.text('.f-sheet-head .f-sheet-title') or ''
    word = row(c, 'profileTitle')
    # the departure's time, with its day when it is not today (fmtWhen): the default departure is the next hour, tomorrow after
    # 23:00Z — the case does not depend on the clock
    pat = re.compile(r'^' + re.escape(word) + r' · .+ · \S+ → \S+ · FL\d+ · (?:[^·]+ )?\d\d:\d\dZ')
    c.ok(pat.search(norm(title)) is not None, f'sheet title {title!r}', f'"{word} · <aircraft> · <from> → <to> · FL<level> · [<day>] <HH:MM>Z …"')


def open_view(c, key):
    c.tap(button_sel(c, key))
    c.until("window.__t.shown(document.querySelector('.f-sheet-close'))", what='the content opens with a close button')


@case('E4', 'Details and Flight contents', 'E', tags=('sheet', 'atmosphere'), screens=False, langs4=True,
      rule='user "trop gros, pas assez synthétique"; L7, L9: compact list, rows of 44 px at most, never the whole sheet')
def e4(c):
    # -- without data: the forecast-not-loaded message is in the body, not in the title
    c.open('atmosphere', flight=True)
    notloaded = norm(row(c, 'notLoaded')).split('{')[0].strip()[:24]
    open_view(c, 'infoTitle')
    title = c.text('.f-sheet-head .f-sheet-title') or ''
    c.ok(norm(title).startswith(norm(row(c, 'infoShort'))), f'Details title {title!r}', f'starts with "{row(c, "infoShort")}"')
    c.ok(notloaded not in norm(title), f'Details title {title!r}', 'no state message in the title')
    c.ok(notloaded in norm(c.text('[data-at="dbody"]') or ''), 'the forecast-not-loaded message is missing from the Details body', 'the message is in the body')
    c.tap('.f-sheet-close')
    c.until("!window.__t.shown(document.querySelector('.f-sheet-close'))", what='✕ closes Details')
    c.ok(norm(c.text('.f-sheet-head .f-sheet-title') or '').startswith(norm(row(c, 'profileTitle'))), 'the profile title did not come back', 'back to the profile')
    open_view(c, 'flightTitle')
    title = c.text('.f-sheet-head .f-sheet-title') or ''
    c.ok(norm(title).startswith(norm(row(c, 'flightTitle'))), f'Flight title {title!r}', f'starts with "{row(c, "flightTitle")}"')
    c.ok(notloaded not in norm(title), f'Flight title {title!r}', 'no state message in the title')
    c.ok(notloaded in norm(c.text('[data-at="dbody"]') or ''), 'the forecast-not-loaded message is missing from the Flight body', 'the message is in the body')
    c.tap('.f-sheet-close')
    c.until("!window.__t.shown(document.querySelector('.f-sheet-close'))", what='✕ closes Flight')
    # -- with the offline demonstration: the summary is a compact list
    c.open('atmosphere?donnees=demo', flight=True)
    c.wait(1500)
    open_view(c, 'infoTitle')
    c.until("!!document.querySelector('[data-at=dbody] dl')", what='the Details summary list (dl) is drawn', timeout=8000)
    rows = c.js("""[...document.querySelectorAll('[data-at=dbody] dl > div')].map(r => ({ h: r.getBoundingClientRect().height, name: !!r.querySelector('dt'), value: !!r.querySelector('dd') }))""")
    c.ge(len(rows), 5, 'a summary of several rows', what='summary rows')
    c.ok(all(r['name'] and r['value'] for r in rows), f'rows without name or value: {rows}', 'each row = a name and a value')
    tall = [round(r['h']) for r in rows if r['h'] > 44.5]
    c.ok(not tall, f'rows taller than 44 px: {tall}', 'every summary row is 44 px high at most')
    c.drag('[data-module="atmosphere"] .f-sheet-grip', -420)                  # expanded
    c.settle()
    panel = c.box('.f-sheet-panel')
    dl = c.box('[data-at=dbody] dl')
    # the expanded sheet now has the height of what it shows (E16): the compactness is measured against the view, at the bound
    # it had (60 % of a sheet of 70 % of the view = 42 % of the view)
    view = c.js(f"() => {{ const r = document.querySelector('{ATM}'), cs = getComputedStyle(r); return r.clientHeight - (parseFloat(cs.paddingTop) || 0) - (parseFloat(cs.paddingBottom) || 0) }}")
    c.le(round(dl['h'] / view, 3), 0.42, 'the summary list takes at most 42 % of the view (60 % of the former 70 % sheet)',
         what=f'summary {dl["h"]:.0f} px of a {view:.0f} px view (sheet {panel["h"]:.0f} px)')


@case('E5', 'One "i" only', 'E', tags=('atmosphere',), screens=False, langs4=True,
      rule='L8: user "le double bouton i sert à quoi ?"; § 7.1 rule 14: the frame\'s "i" is gone, the drawing\'s legend behind an "i" chip named "Légende"')
def e5(c):
    for target in ('atmosphere', 'atmosphere?donnees=demo'):
        c.open(target, flight=True)
        c.wait(1200)
        found = c.js("""() => [...document.querySelectorAll('button, [role=button], a')].filter(e => {
          const t = (e.textContent || '').trim(), l = (e.getAttribute('aria-label') || e.title || '').trim();
          return window.__t.shown(e) && (/^(i|ⓘ|ℹ)$/i.test(t) || /^(i|infos?|information)$/i.test(l) || !!e.querySelector('svg[data-i="info"]')) })
          .map(e => e.id || e.className || e.tagName)""")
        # since rule 14 the frame has no "i"; over a drawing, the legend chip is the only one allowed, and it is named
        c.eq([f for f in found if f not in ('fInfo', 'at-chip-i')], [], 'no "i" besides the frame\'s #fInfo and the legend chip', what=f'{target}: "i" buttons')
        legend = c.js("""() => [...document.querySelectorAll('[data-module="atmosphere"] .at-chip-i')].filter(e => window.__t.shown(e))
          .map(e => e.getAttribute('aria-label'))""")
        c.le(len(legend), 1, 'one legend chip at most', what=f'{target}: legend chips {legend}')
        c.eq(all(x and x.lower() not in ('i', 'info', 'infos', 'information') for x in legend), True,
             'the legend chip is named for what it shows (Légende), not "info"', what=f'{target}: legend chip names {legend}')
        c.ok('fInfo' not in found and len(found) <= 1, f'{target}: "i" buttons {found}', 'at most one "i" on the page, and not the frame\'s (#fInfo went with rule 14; the legend chip is the one that may come)')


@case('E6', 'Hint once', 'E', tags=('atmosphere',), screens=False, langs4=True, rule='L10: the hint was a pill written over the map')
def e6(c):
    c.open('atmosphere?donnees=demo', flight=True)               # the hint is said once the forecast is drawn (the demonstration)
    hint = norm(row(c, 'tapNote'))
    c.until("window.__notes.length > 0", timeout=10000, what='the "tap the map" notification appears once the data is drawn')
    c.eq(sum(1 for n in c.note_log() if norm(n) == hint), 1, 'the hint is a notification, said once', what='hint notifications at mount')
    c.go('fuel')
    c.go('atmosphere?donnees=demo')
    c.wait(2500)
    c.eq(sum(1 for n in c.note_log() if norm(n) == hint), 1, 'not repeated when the module is mounted again in the same page life', what='hint notifications after coming back')
    over = c.js("""(t) => [...document.querySelectorAll('[data-module="atmosphere"] .at-box *')].filter(e => !e.closest('.at-map') && window.__t.shown(e)
        && (e.textContent || '').replace(/[\\s\\u00a0\\u202f]+/g, ' ').includes(t)).length""", hint[:20])
    c.eq(over, 0, 'the hint is never an element over the map', what='elements over the map carrying the hint')


@case('E7', 'Still during a sheet drag', 'E', tags=('sheet', 'atmosphere'), screens=False,
      rule='user "Déplacer le volet par la poignée fait clignoter et apparaître une zone grise": nothing redraws during the drag, once at settle')
def e7(c):
    c.open('atmosphere?donnees=demo', flight=True)             # a drawing in the sheet and a map: the offline demonstration
    c.until(f"!!document.querySelector('{ATM} .at-dbody svg')", timeout=10000, what='the cross-section is drawn')
    c.settle()
    # instruments: a resize of the map's canvas, a reset of the overlay canvas, a rewrite of the sheet's body
    c.js(f"""() => {{
      const r = document.querySelector('{ATM}'), ev = window.__dragEv = [], over = r.querySelector('canvas.at-over'),
        mc = r.querySelector('.at-map canvas'), body = r.querySelector('.at-dbody');
      for (const k of ['width', 'height']) {{
        const d = Object.getOwnPropertyDescriptor(HTMLCanvasElement.prototype, k);
        Object.defineProperty(over, k, {{ get() {{ return d.get.call(this) }}, set(v) {{ ev.push('overlay ' + k); d.set.call(this, v) }}, configurable: true }});
      }}
      if (mc) new ResizeObserver(() => window.__dragOn && ev.push('map canvas resized')).observe(mc);
      new MutationObserver(() => window.__dragOn && ev.push('sheet body rewritten')).observe(body, {{ childList: true }});
    }}""")
    g = c.box(f'{ATM} .f-sheet-grip')
    x, y = g['x'] + g['w'] / 2, g['y'] + 10
    c.page.mouse.move(x, y)
    c.page.mouse.down()
    c.js('() => { window.__dragOn = true; window.__dragEv.length = 0 }')
    for i in range(1, 13):                                      # a slow drag down then up, with pauses longer than onSettle
        c.page.mouse.move(x, y + (i if i <= 6 else 12 - i) * 18)
        c.wait(60 if i % 4 else 220)
    during = c.js('() => window.__dragEv.slice()')
    c.page.mouse.up()
    c.js('() => { window.__dragOn = false }')
    c.eq(during, [], 'nothing is redrawn while the finger drags the sheet (map, overlay, drawing)', what='events during the drag')


def _touch(c, kind, pts):
    """One CDP touch event (real pointer events, several fingers at once); no point: the fingers are lifted."""
    s = getattr(c, '_cdp', None)
    if s is None:
        s = c._cdp = c.context.new_cdp_session(c.page)
    s.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [{'x': x, 'y': y, 'id': i + 1} for i, (x, y) in enumerate(pts)]})


def _pinch(c, cx, cy, d0, d1, steps=8):
    """Two fingers centred on (cx, cy), their distance going from d0 to d1 px, then lifted."""
    pair = lambda d: [(cx - d / 2, cy), (cx + d / 2, cy)]
    _touch(c, 'touchStart', pair(d0))
    for k in range(1, steps + 1):
        _touch(c, 'touchMove', pair(d0 + (d1 - d0) * k / steps))
        c.wait(30)
    _touch(c, 'touchEnd', [])
    c.wait(400)


def _cut_state(c):
    """The cut's window (NM, from data-window), its distance marks and its route-point names."""
    return c.js(f"""() => {{ const b = document.querySelector('{ATM} .at-dbody'), svg = b.querySelector('svg'),
        t = svg ? [...svg.querySelectorAll('text')] : [], w = (b.dataset.window || '').split(',').map(Number);
      return {{ from: w[0], to: w[1], ticks: t.filter(x => /^\\d+$/.test(x.textContent) && x.getAttribute('dominant-baseline') === 'hanging').map(x => +x.textContent),
        whole: !document.querySelector('{ATM} [data-at="whole"]').hidden }} }}""")


# the cut's window is tight (a quarter of the flight at most) and its "whole flight" button shown: the pinch has been taken
_TIGHT = f"""(total) => {{ const b = document.querySelector('{ATM} .at-dbody'), w = (b && b.dataset.window || '').split(',').map(Number);
  return w.length === 2 && w[1] - w[0] < total / 4 && !document.querySelector('{ATM} [data-at="whole"]').hidden }}"""


def _zoom_cut(c):
    """Opens the demonstration, then pinches the cut until its window holds tight.  Measured under load (E8 intermittent, seen by
    the Settings session, 30 Oct): the cut was read 400 ms after the fingers were lifted, before the redraw of a busy page — or
    the pinch landed while the cut was drawn again (the map's grid arriving).  As Fuel's to_step: the gesture is made again, after
    the page has settled, until the state holds; the module is untouched."""
    c.open('atmosphere?donnees=demo', flight=True)
    c.until(f"!!document.querySelector('{ATM} .at-dbody svg')", timeout=10000, what='the cross-section is drawn')
    c.settle()
    whole = _cut_state(c)
    for attempt in range(4):
        c.settle()
        # the middle of the visible part of the cut (the bottom bar or a hint may cover its foot)
        x, y = c.js(f"""() => {{ const s = document.querySelector('{ATM} .at-dbody svg'), r = s.getBoundingClientRect(), x = r.left + r.width * .4;
          let y1 = r.top + 20; while (y1 < r.bottom && s.contains(document.elementFromPoint(x, y1 + 4))) y1 += 4;
          return [x, (r.top + y1) / 2] }}""")
        _pinch(c, x, y, 24, 200)
        try:
            c.until(_TIGHT, whole['to'], timeout=4000, what='the pinch tightens the cut')
            c.settle()
            if c.js(_TIGHT, whole['to']):
                break
        except Fail:
            pass
    return whole, _cut_state(c)


@case('E8', 'Cut window: pinch, marks, whole flight', 'E', tags=('sheet', 'atmosphere'), screens=False, langs4=True,
      rule='V3 spec 7.1 rule 20: the same gesture on the weather cut as on the map\'s profile')
def e8(c):
    whole, st = _zoom_cut(c)
    c.ok(whole['from'] == 0 and whole['to'] > 300 and not whole['whole'], f'window {whole}', 'the whole flight, no "whole flight" button, before any gesture')
    span = st['to'] - st['from']
    c.ok(5 <= span < whole['to'] / 4, f'window {st["from"]}..{st["to"]} ({span:.1f} NM)', 'a pinch tightens the cut to a part of the flight (5 NM at least)')
    c.ok(st['ticks'] and all(st['from'] - .01 <= t <= st['to'] + .01 for t in st['ticks']), f'marks {st["ticks"]} in {st["from"]}..{st["to"]}', 'every distance mark is inside the window')
    c.ok(st['whole'], 'the "whole flight" button is not displayed while zoomed', 'a button in the grip row while the window is tight')
    c.eq(c.text(f'{ATM} [data-at="whole"]'), row(c, 'winWhole'), 'its label is in the language of the run', what='button label')
    c.page.locator(f'{ATM} [data-at="whole"]').click()
    # the whole cut back: waited for (a busy page redraws later than 400 ms), then read
    c.until(f"""(total) => {{ const w = (document.querySelector('{ATM} .at-dbody').dataset.window || '').split(',').map(Number);
      return w[0] === 0 && Math.abs(w[1] - total) < .1 && document.querySelector('{ATM} [data-at="whole"]').hidden }}""", whole['to'],
            timeout=4000, what='"Vol entier" gives the whole cut back')
    back = _cut_state(c)
    c.ok(back['from'] == 0 and abs(back['to'] - whole['to']) < .1 and not back['whole'], f'window {back}', '"Vol entier" gives the whole cut back and hides itself')


@case('E9', 'Cut window: a sheet drag keeps it', 'E', tags=('sheet', 'atmosphere'), screens=False,
      rule='V3 spec 7.1 rules 19 and 20: the window is kept and the cut is not redrawn under the finger while the sheet is dragged')
def e9(c):
    whole, st = _zoom_cut(c)
    c.ok(st['to'] - st['from'] < whole['to'] / 4, f'window {st["from"]}..{st["to"]}', 'the cut is zoomed before the drag')
    c.js(f"""() => {{ const ev = window.__dragEv = []; new MutationObserver(() => window.__dragOn && ev.push('sheet body rewritten'))
      .observe(document.querySelector('{ATM} .at-dbody'), {{ childList: true }}) }}""")
    g = c.box(f'{ATM} .f-sheet-grip')
    x, y = g['x'] + g['w'] / 2, g['y'] + 10
    c.page.mouse.move(x, y)
    c.page.mouse.down()
    c.js('() => { window.__dragOn = true }')
    for i in range(1, 13):
        c.page.mouse.move(x, y + (i if i <= 6 else 12 - i) * 18)
        c.wait(60 if i % 4 else 220)
    during = c.js('() => window.__dragEv.slice()')
    c.page.mouse.up()
    c.js('() => { window.__dragOn = false }')
    c.eq(during, [], 'the zoomed cut is not redrawn while the finger drags the sheet', what='events during the drag')
    c.settle()
    c.wait(400)
    end = _cut_state(c)
    c.eq([round(end['from'], 1), round(end['to'], 1)], [round(st['from'], 1), round(st['to'], 1)], 'the window is the same after the drag', what='window after the drag')


@case('E10', 'A flight dated before today: its weather from its departure, not from today', 'E', tags=('atmosphere',), screens=False,
      designs=('standard',), night=False, rule='user 29 Oct: "pas de météo avant H+56" on a flight of 26 Oct (the days before today were never read)')
def e10(c):
    import copy, datetime
    import lib
    f = copy.deepcopy(lib.FLIGHT)
    f['planned_at'] = (datetime.datetime.now(datetime.UTC) - datetime.timedelta(hours=60)).strftime('%Y-%m-%dT%H:00:00Z')
    c.open('atmosphere?donnees=demo', docs=[['pilot/ABC/current_flight.json', f, 'document']])
    c.until(f"() => !!document.querySelector('{ATM} [data-at=whenOut]') && /[0-9]/.test(document.querySelector('{ATM} [data-at=whenOut]').textContent)",
            timeout=10000, what='the time line')
    c.wait(1500)
    out = c.js(f"""() => {{ const o = document.querySelector('{ATM} [data-at=whenOut]'), b = document.querySelector('{ATM} [data-at=cover]');
      return [o.className, o.textContent, b ? b.hidden : null] }}""")
    c.ok('at-out' not in out[0] and '⚠' not in out[1], f'{out}', 'the planned departure 60 h ago is inside the forecast read (no ⚠)')
    c.eq(out[2], True, 'the slider is covered from its start: no band of covered hours', what='covered band hidden')


_TRAJ_JS = """async () => { const A = await import('/modules/atmosphere/atmo.js');
  const pts = [{ id: 'A', lat: 45, lon: 0 }, { id: 'B', lat: 45, lon: 4.2 }], total = A.trajectory(pts, { levelFt: 30000 }).total;
  const path = [{ nm: 0, ft: 0 }, { nm: 40, ft: 20000 }, { nm: 60, ft: 20000 }, { nm: 80, ft: 30000 }, { nm: total - 50, ft: 30000 }, { nm: total, ft: 0 }];
  const t1 = A.trajectory(pts, { levelFt: 30000, path, cruiseKt: 300 }), t0 = A.trajectory(pts, { levelFt: 30000, cruiseKt: 300 }),
    tw = A.trajectory(pts, { levelFt: 30000, cruiseKt: 300, headAt: () => 30 });
  return { total, at50: t1.computed(50), at70: t1.computed(70), free50: t0.computed(50), toc: t1.toc,
    m0: t0.minutesAt(total), mw: tw.minutesAt(total) } }"""


@case('E11', 'The cut follows Fuel’s vertical path, and its times the ground speed', 'E', tags=('atmosphere',), screens=False,
      designs=('standard',), night=False,
      rule='user 29 Oct: "la coupe météo ignore les altitudes imposées … 30 kt de face = 30 kt de vitesse sol en moins"')
def e11(c):
    c.open('atmosphere?donnees=demo', flight=True)
    r = c.js(_TRAJ_JS)
    c.eq(round(r['at50']), 20000, 'a constraint step of profile.path (20 000 ft from 40 to 60 NM) is kept by the cut', what='altitude at 50 NM')
    c.ok(r['at70'] > 20000 and r['at70'] < 30000, f'{r["at70"]}', 'and the climb resumes after it')
    c.ok(abs(r['free50'] - r['at50']) > 1000, f'{r["free50"]} without the path', 'without the path the cut takes its own climb (the difference the path makes)')
    c.ok(r['toc'] is not None and r['toc'] > 75, f'{r["toc"]}', 'the top of climb is where the path reaches its highest level')
    c.ok(r['mw'] > r['m0'] * 1.05, f'{r["m0"]:.1f} min without wind, {r["mw"]:.1f} with 30 kt on the nose', 'a headwind lengthens the times (ground speed)')


_POP = f'{ATM} .at-layerpop'
_CUT = f"() => {{ const s = document.querySelector('{ATM} [data-at=dbody] svg'); return s ? s.outerHTML.length : 0 }}"


@case('E12', 'Layers: a panel over the map, the cut stays in view and follows each box at once', 'E', tags=('atmosphere',), screens=False,
      designs=('standard',), night=False,
      rule='user 29 Oct: "choisir les éléments météo masque le profil vertical. Certaines coches doivent être cliquées deux fois" — the Layers panel sits over the map under its button, the cut stays in the sheet and is redrawn by each box, one tap = one toggle (the panel is not rewritten between press and release)')
def e12(c):
    c.open('atmosphere?donnees=demo', flight=True)
    c.until(f"() => !!document.querySelector('{ATM} [data-at=dbody] svg')", timeout=12000, what='the cut is drawn (demonstration)')
    c.wait(800)
    c.tap(button_sel(c, 'layers'))
    c.until(f"window.__t.shown(document.querySelector('{_POP}'))", what='the Layers panel opens')
    c.ok(c.shown(f'{ATM} [data-at=dbody] svg'), 'the cut is no longer shown', 'the cut stays in the sheet while the panel is open')
    pop, box, panel = c.box(_POP), c.box(f'{ATM} .at-box'), c.box(f'{ATM} .f-sheet-panel')
    c.ok(pop['y'] >= box['y'] - 1 and pop['y'] + pop['h'] <= box['y'] + box['h'] + 1, f'panel {pop}, map {box}', 'the panel lies within the map')
    c.ok(pop['y'] + pop['h'] <= panel['y'] + 1, f'panel bottom {pop["y"] + pop["h"]:.0f}, sheet top {panel["y"]:.0f}', 'the panel never covers the sheet')
    c.eq(c.attr(button_sel(c, 'layers'), 'aria-pressed'), 'true', 'the Layers button is pressed', what='aria-pressed')
    # one tap, one toggle, the cut redrawn at once, the panel's boxes kept (not rewritten)
    c.js(f"() => document.querySelectorAll('{_POP} input[data-g]').forEach(i => {{ i.__kept = 1 }})")
    for k in ('wind', 'iso', 'cloud'):
        sel = f'{_POP} input[data-g=xsLayers][data-k={k}]'
        before, cut = c.js(f"() => document.querySelector('{sel}').checked"), c.js(_CUT)
        c.tap(f'{_POP} label:has(input[data-g=xsLayers][data-k={k}])')
        c.until(f"(b) => document.querySelector('{sel}').checked !== b", before, timeout=3000, what=f'one tap toggles "{k}"')
        c.wait(400)
        c.ok(c.js(_CUT) != cut, f'cut length {cut} -> {c.js(_CUT)}', f'the cut is redrawn by "{k}", the panel still open')
        c.ok(c.shown(_POP), 'the panel closed', 'the panel stays open')
    c.ok(c.js(f"() => [...document.querySelectorAll('{_POP} input[data-g]')].every(i => i.__kept === 1)"), 'the boxes were rebuilt',
         'the panel is not rewritten by a box (its boxes are the same nodes)')
    # the cross and Escape close it; Flight closes it too
    c.tap(f'{_POP} [data-at=layersClose]')
    c.until(f"!window.__t.shown(document.querySelector('{_POP}'))", what='the cross closes the panel')
    c.tap(button_sel(c, 'layers'))
    c.until(f"window.__t.shown(document.querySelector('{_POP}'))", what='open again')
    c.page.keyboard.press('Escape')
    c.until(f"!window.__t.shown(document.querySelector('{_POP}'))", what='Escape closes the panel')
    c.tap(button_sel(c, 'layers'))
    c.until(f"window.__t.shown(document.querySelector('{_POP}'))", what='open again')
    c.tap(button_sel(c, 'flightTitle'))
    c.until(f"!window.__t.shown(document.querySelector('{_POP}'))", what='Flight takes the sheet and closes the panel')


def _help_at(c, anchor):
    """The frame's "?" asks the Weather chapter at `anchor`; the paragraph is in the manual of the run's language and highlighted."""
    c.tap('#fHelp')
    c.until("location.hash.startsWith('#help')", what='the help screen opens')
    c.eq(c.hash(), f'#help?m=atmosphere&a={anchor}', 'the "?" asks the Weather chapter at the paragraph of the view shown', what='help address')
    c.until("(a) => !!document.querySelector('.f-screen [id=\"' + a + '\"]')", anchor, timeout=8000, what=f'the anchor {anchor} is in the manual')
    c.until("(a) => document.querySelector('.f-screen [id=\"' + a + '\"]').closest('p, li, h1, h2, h3').classList.contains('f-hl')", anchor,
            what='the paragraph is highlighted on arrival')


@case('E13', 'Help lands on the view\'s paragraph', 'E', tags=('atmosphere', 'help'), screens=False, langs4=True, designs=('standard',), night=False,
      rule='V3_SPECIFICATION 7.1 rule 16 (user, 25 Oct: "bien vérifier que l\'aide contextuelle arrive sur le bon paragraphe"); meta.help true')
def e13(c):
    c.open('atmosphere')
    c.until(f"!!document.querySelector('{ATM} [data-at=\"seeExample\"]')", timeout=10000, what='the page says there is no flight')
    _help_at(c, 'atmosphere-flight')
    whole, st = _zoom_cut(c)
    c.ok(st['whole'], f'window {st["from"]}..{st["to"]}', 'the cut is zoomed')
    _help_at(c, 'atmosphere-zoom')
    for setup, anchor in ((None, 'atmosphere-cut'), ('legend', 'atmosphere-legend'), ('infoTitle', 'atmosphere-details'),
                          ('flightTitle', 'atmosphere-settings'), ('layers', 'atmosphere-map')):
        c.open('atmosphere?donnees=demo', flight=True)
        c.until(f"!!document.querySelector('{ATM} .at-dbody svg')", timeout=10000, what='the cross-section is drawn')
        c.settle()
        if setup == 'legend':
            c.tap(f'{ATM} [data-at="legendBtn"]')
            c.until(f"!!document.querySelector('{ATM} .at-legend:not([hidden])')", what='the legend is shown')
        elif setup == 'layers':
            # the Layers are a panel over the map (E12), not a content of the sheet: no close button in the head
            c.tap(button_sel(c, 'layers'))
            c.until(f"window.__t.shown(document.querySelector('{ATM} .at-layerpop'))", what='the Layers panel opens')
        elif setup:
            open_view(c, setup)
        _help_at(c, anchor)


@case('E14', 'Escape closes the legend only', 'E', tags=('atmosphere', 'overlay'), screens=True, designs=('standard',), night=False,
      rule='frame/INTEGRATION.md 9.4: Escape closes the innermost first; a module that closes something calls preventDefault')
def e14(c):
    c.open('atmosphere?donnees=demo', flight=True)
    c.until(f"!!document.querySelector('{ATM} .at-dbody svg')", timeout=10000, what='the cross-section is drawn')
    c.settle()
    c.tap('.f-ov-full')
    c.until("document.documentElement.classList.contains('f-full')", what='full screen on')
    c.tap(f'{ATM} [data-at="legendBtn"]')
    c.until(f"!!document.querySelector('{ATM} .at-legend')", what='the legend is shown')
    c.key('Escape')
    c.until(f"!document.querySelector('{ATM} .at-legend')", what='Escape closes the legend')
    c.ok(c.js("document.documentElement.classList.contains('f-full')"), 'the same Escape also left the full screen',
         'the full screen stays: the module consumed the key')
    c.key('Escape')
    c.until("!document.documentElement.classList.contains('f-full')", what='a second Escape leaves the full screen')


# ------------------------------------------------------------------------------------------------------ E17
@case('E17', '"Load" says what it would cost, asking nothing', 'E', tags=('atmosphere', 'overlay'), screens=False, langs4=True,
      designs=('standard',), night=False,
      rule='lot 0 gap § 14, closed 31 Oct (ergonomics session; ctx.weather.cost of V3 Frame d9609bd7f): "Load (≈ n calls)" before any call')
def e17(c):
    c.open('atmosphere', flight=True)
    want = norm(row(c, 'loadCost')).split('(')[0].strip()   # « Charger », the words before the cost
    c.until("(w) => { const b = [...document.querySelectorAll('.f-ov-right .f-ov-btn')].find(x => /\\d/.test(x.title || '')); return !!b }", want,
            timeout=8000, what='the Load button says its cost')
    title = c.js("() => [...document.querySelectorAll('.f-ov-right .f-ov-btn')].map(x => x.title).find(t => /\\d/.test(t))")
    n = int(''.join(ch for ch in title.split('≈')[-1] if ch.isdigit()) or 0)
    c.ok(n > 0 and norm(title).startswith(want), f'title {title!r}', '"Load (≈ n calls)" with n > 0: nothing is on the device yet')
    c.eq(norm(c.js("() => [...document.querySelectorAll('.f-ov-right .f-ov-btn')].map(x => x.getAttribute('aria-label')).find(t => /\\d/.test(t || ''))") or ''),
         norm(title), 'screen readers hear the same', what='aria-label')
    open_view(c, 'flightTitle')
    c.until("(t) => (document.querySelector('[data-module=\"atmosphere\"] form button[type=submit]') || {}).textContent === t", title,
            timeout=5000, what='the Flight form says the same')
    # the demonstration asks nothing: "Load" alone
    c.open('atmosphere?donnees=demo', flight=True)
    c.until(f"!!document.querySelector('{ATM} [data-at=dbody] svg')", timeout=12000, what='the cut is drawn (demonstration)')
    c.ok(not c.js("() => [...document.querySelectorAll('.f-ov-right .f-ov-btn')].some(x => /≈/.test(x.title || ''))"),
         'a cost is said in the demonstration', 'the demonstration costs nothing: "Load" alone')

# ------------------------------------------------------------------------------------------------------ E16
_FIT = f"""() => {{ const root = document.querySelector('{ATM}'), p = document.querySelector('{ATM} .f-sheet-panel').getBoundingClientRect(),
  b = document.querySelector('{ATM} [data-at=dbody]'), r = document.createRange(); r.selectNodeContents(b);
  const own = r.getBoundingClientRect(), cs = getComputedStyle(root);
  return {{ view: root.clientHeight - (parseFloat(cs.paddingTop) || 0) - (parseFloat(cs.paddingBottom) || 0), panel: p.height,
    blank: p.bottom - own.bottom, pos: root.dataset.sheet }} }}"""


@case('E16', 'The sheet has the height of what it shows, at most half the view; no blank under a content', 'E', tags=('atmosphere', 'sheet'),
      screens=True, designs=('standard',), night=False,
      rule='frame rule since the Map\'s sixth reading (06dcd175b, 31 Oct; ergonomics session: « Atmosphère est encore à 70 % »): '
           'a drawing fills half the view when expanded, a content is as tall as itself, capped at half')
def e16(c):
    c.open('atmosphere?donnees=demo', flight=True)
    c.until(f"!!document.querySelector('{ATM} [data-at=dbody] svg')", timeout=12000, what='the cut is drawn')
    c.settle()
    c.drag(f'{ATM} [data-at=grip]', -600)
    c.settle()
    f = c.js(_FIT)
    c.eq(f['pos'], 'expanded', 'the sheet is expanded', what='data-sheet')
    c.eq(round(f['panel']), round(f['view'] / 2), f'the expanded cut is half the view ({f["view"]:.0f} px)', tol=2, what='expanded height (cut)')
    open_view(c, 'infoTitle')
    c.settle()
    f = c.js(_FIT)
    c.le(f['panel'], f['view'] / 2 + 2, 'Details are never taller than half the view', what='expanded height (Details)')
    c.ok(f['blank'] < 8 or f['panel'] >= f['view'] / 2 - 2, f'{f["blank"]:.0f} px blank under Details in a {f["panel"]:.0f} px sheet',
         'no blank under the content: the sheet stops at its content, or the content scrolls in half the view')

# ------------------------------------------------------------------------------------------------------ E15
_LAYERS_AT = f"""() => {{ const b = document.querySelector('{ATM} [data-at=layersBtn]'), g = document.querySelector('{ATM} [data-at=grip]'),
  r = b && b.getBoundingClientRect(), q = g.getBoundingClientRect(), p = document.querySelector('{ATM} .f-sheet-panel').getBoundingClientRect(),
  pop = document.querySelector('{ATM} .at-layerpop'), o = pop && !pop.hidden ? pop.getBoundingClientRect() : null;
  return {{ inHead: !!(b && b.closest('.f-sheet-head')), leftOfGrip: !!r && r.right <= q.left + 1,
    sameLine: !!r && Math.abs((r.top + r.bottom) / 2 - (q.top + q.bottom) / 2) < 12, shown: !!(b && window.__t.shown(b)),
    cornerButtons: [...document.querySelectorAll('.f-ov-left .f-ov-btn')].filter(x => window.__t.shown(x)).length,
    pop: o && {{ bottom: o.bottom, top: o.top, left: o.left, right: o.right }}, chipLeft: r && r.left, sheetTop: p.top }} }}"""


@case('E15', 'The Layers chip sits on the sheet’s line, left of its grip; its panel opens just above the sheet', 'E', tags=('atmosphere', 'sheet'),
      screens=False, designs=('standard',), night=False,
      rule='ergonomics session, 30 Oct, after the Map (a314a352c, D76; user: « l’onglet Couches en haut, alors que le volet est en bas… »): '
           'a button and the pane it opens are neighbours; the map’s corner keeps only the view’s commands')
def e15(c):
    c.open('atmosphere?donnees=demo', flight=True)
    c.until(f"!!document.querySelector('{ATM} [data-at=dbody] svg')", timeout=12000, what='the cut is drawn (demonstration)')
    c.settle()
    at = c.js(_LAYERS_AT)
    c.eq([at['inHead'], at['leftOfGrip'], at['sameLine'], at['shown']], [True] * 4, 'Layers on the sheet’s line, left of the grip', what=f'{at}')
    c.eq(at['cornerButtons'], 0, 'no button left in the map’s top left corner', what='corner buttons')
    c.tap(f'{ATM} [data-at=layersBtn]')
    c.until(f"window.__t.shown(document.querySelector('{ATM} .at-layerpop'))", what='Layers opens its panel')
    at = c.js(_LAYERS_AT)
    c.eq(c.attr(f'{ATM} [data-at=layersBtn]', 'aria-pressed'), 'true', 'the chip says the panel is open', what='pressed')
    c.ok(at['pop']['bottom'] <= at['sheetTop'] + 1 and at['sheetTop'] - at['pop']['bottom'] < 24, f'{at}',
         'the panel lies just above the sheet, never over it')
    c.ok(abs(at['pop']['left'] - at['chipLeft']) < 6, f'panel left {at["pop"]["left"]:.0f}, chip left {at["chipLeft"]:.0f}', 'the panel is aligned on its chip')
    c.tap(f'{ATM} [data-at=layersBtn]')
    c.until(f"!window.__t.shown(document.querySelector('{ATM} .at-layerpop'))", what='a second tap closes it')
    c.eq(c.attr(f'{ATM} [data-at=layersBtn]', 'aria-pressed'), 'false', 'the chip is released', what='pressed')


_WB_JS = """async () => {
  const W = await import('/modules/atmosphere/world_build.js'), TXm = await import('/modules/atmosphere/texts.js');
  const out = {}, now = () => Date.now() / 1000;
  const mk = (idx, launcher) => {
    const box = document.createElement('div'); box.hidden = true; document.body.append(box);
    const log = { reload: 0, notes: [], jobs: 0 }, st = { idx };
    const ctx = { weather: { world: async () => st.idx }, launcher, notify: m => log.notes.push(m) };
    const F = { T: (k, v) => k + (v ? JSON.stringify(v) : ''), fmtWhen: t => 'at' + Math.round(t) };
    const wb = W.createWorldBuild({ box, ctx, F, reload: async () => { log.reload++ } });
    return { box, log, st, wb, ctx };
  };
  const text = o => o.box.hidden ? '(hidden)' : o.box.textContent.replace(/\\s+/g, ' ').trim();
  const btn = o => !!o.box.querySelector('[data-at=wbBuild]');
  const wait = ms => new Promise(r => setTimeout(r, ms));
  // a launcher that follows a job: progress, then an end the scenario chooses
  let end = null, release = null;
  const L = { job: async (route, body, o) => { out.body = JSON.stringify([route, body]); L.n = (L.n || 0) + 1; L.on = o.onProgress; o.onProgress({ done: 3, total: 25 }); await new Promise(r => release = r); return end } };
  // a. no publication, a launcher: the line and its button
  let o = mk(null, L); await wait(50);
  out.none = [text(o), btn(o)];
  // b. a tap starts the job, once, and says where it is; a second tap changes nothing
  o.box.querySelector('[data-at=wbBuild]').click(); await wait(30);
  o.box.querySelector('[data-at=wbBuild]')?.click(); await wait(30);
  out.building = [text(o), btn(o), L.n];
  // b2. a job that gives no real steps (0 of 1): no « 0/1 », the time elapsed instead, moving on by itself
  const t0 = text(o); L.on({ done: 0, total: 1 }); await wait(1300); out.lapse = [t0, text(o)];
  // c. the end: the layer is read again, the line goes, a note says so
  end = { ok: true, state: 'done', result: { ok: true, built: now() } }; o.st.idx = { built: now() }; release(); await wait(80);
  out.done = [text(o), o.log.reload, o.log.notes.length];
  // d. a failure says why and offers to try again; a refusal too soon says the wait
  L.n = 0; o = mk(null, L); await wait(50);
  o.box.querySelector('[data-at=wbBuild]').click(); await wait(30);
  end = { ok: false, state: 'error', result: { ok: false, reason: 'no-run' } }; release(); await wait(80);
  out.failed = [text(o), btn(o), o.box.querySelector('[role=alert]') ? 'alert' : '-'];
  o.box.querySelector('[data-at=wbBuild]').click(); await wait(30);
  end = { ok: false, status: 429, reason: 'too-soon', wait: 29.2 }; release(); await wait(80);
  const rl0 = o.log.reload; out.soon = [text(o), o.log.reload];
  // e. a fresh publication says nothing, an old one says its date, none without a launcher says where
  out.fresh = text(mk({ built: now() - 3600 }, L)); await wait(50);
  const old = mk({ built: now() - 13 * 3600 }, L); await wait(50); out.old = [text(old), btn(old)];
  const nl = mk(null, null); await wait(50); out.nolauncher = [text(nl), btn(nl)];
  // f. every text exists in the four languages
  out.langs = Object.keys(TXm.TX).filter(k => /^wb/.test(k)).filter(k => { const v = TXm.TX[k]; return !(Array.isArray(v) && v.length === 4 && v.every(x => typeof x === 'string' && x)) });
  out.keys = Object.keys(TXm.TX).filter(k => /^wb/.test(k)).length;
  return out;
}"""


@case('E101', 'Cut window, a pinch at 390: the drawing follows the fingers by a transform during the gesture (never rewritten), then is drawn again ONCE when the fingers are lifted, at the window of the gesture', 'E',
      tags=('sheet', 'atmosphere'), screens=False, designs=('standard',),
      rule='SOG-0910 (the user, 10 Dec: « Le vertical de l\'onglet météo réagit très mal au zoom/scroll. On dirait qu\'il détecte mal plusieurs doigts. Souci de refresh permanent et intempestif ? »); measured: each move of a pinch rebuilt the whole SVG of the cut (about 89 KB through innerHTML); the ergonomist (10 Dec, (b)): the transformation during the gesture, the redraw at the lift. CDP touch events, the demonstration data')
def e101(c):
    c.page.set_viewport_size({'width': 390, 'height': 844})
    c.open('atmosphere?donnees=demo', flight=True)
    c.until(f"!!document.querySelector('{ATM} .at-dbody svg')", timeout=10000, what='the cross-section is drawn')
    c.settle()
    c.wait(600)
    whole = _cut_state(c)
    c.js(f"""() => {{ const b = document.querySelector('{ATM} .at-dbody'); window.__rw = 0; new MutationObserver(() => window.__rw++).observe(b, {{ childList: true }}) }}""")
    x, y = c.js(f"""() => {{ const s = document.querySelector('{ATM} .at-dbody svg'), r = s.getBoundingClientRect(), x = r.left + r.width * .5;
      let y1 = r.top + 20; while (y1 < r.bottom && s.contains(document.elementFromPoint(x, y1 + 4))) y1 += 4;
      return [x, (r.top + y1) / 2] }}""")
    pair = lambda d: [(x - d / 2, y), (x + d / 2, y)]
    _touch(c, 'touchStart', pair(40))
    c.wait(40)
    moves = []
    for k in range(1, 9):
        _touch(c, 'touchMove', pair(40 + 160 * k / 8))
        c.wait(60)
        moves.append(c.js(f"""() => {{ const s = document.querySelector('{ATM} .at-dbody svg'); return [window.__rw, s ? s.style.transform : null] }}"""))
    c.eq(moves[-1][0], 0, f'during the pinch the cut is never rewritten (red before: one rewrite per move) — {moves}', what='rewrites during the gesture')
    c.ok(bool(moves[-1][1]) and 'scale' in moves[-1][1], moves, 'during the pinch the drawing follows the fingers (a transform on the drawing)')
    _touch(c, 'touchEnd', [])
    c.until(f"() => window.__rw >= 1", timeout=4000, what='the cut is drawn again at the lift')
    c.wait(500)
    st = _cut_state(c)
    after = c.js(f"""() => [window.__rw, document.querySelector('{ATM} .at-dbody svg').style.transform]""")
    c.eq(after[0], 1, 'drawn again ONCE at the lift', what='rewrites after the lift')
    c.ok(not after[1], after, 'the new drawing carries no transform')
    span = st['to'] - st['from']
    c.ok(5 <= span < whole['to'] / 3, f'window {st["from"]}..{st["to"]} ({span:.1f} NM), whole {whole["to"]:.1f}', 'the window of the gesture (about a fifth of the flight for fingers five times further apart)')
    c.shot('E101_standard_390_fr.png')
    c.check_errors()


# the cut's live span (NM): during a gesture (SOG-0910 (b)) the drawing carries scaleX(drawn span / live span); otherwise data-window
_LIVE_SPAN = f"""() => {{ const b = document.querySelector('{ATM} .at-dbody'), s = b.querySelector('svg'), w = (b.dataset.window || '').split(',').map(Number);
  const m = /scaleX\\(([-\\d.e]+)\\)/.exec(s ? s.style.transform : ''); return +(((w[1] - w[0]) / (m ? +m[1] : 1)).toFixed(2)) }}"""


@case('E102', 'Cut window, two fingers that slide together at 390 (a real hand: their distance wavers by a few pixels): the window moves, its zoom never changes — at any step; a real pinch still zooms', 'E',
      tags=('sheet', 'atmosphere'), screens=False, designs=('standard',),
      rule='SOG-0910 (the user, 10 Dec, Q-0373: « on peut zoomer, mais si on veut scroller à deux doigts, le zoom change. comme si un doigt restait en place. »): the gesture was read at each finger\'s move alone (the other one seemed still: the distance changed, the zoom too) and every change of the distance zoomed; now read once per frame and classified at its first 10 px. CDP touch events, the demonstration data')
def e102(c):
    c.page.set_viewport_size({'width': 390, 'height': 844})
    c.open('atmosphere?donnees=demo', flight=True)
    c.until(f"!!document.querySelector('{ATM} .at-dbody svg')", timeout=10000, what='the cross-section is drawn')
    c.settle()
    c.wait(600)
    x, y = c.js(f"""() => {{ const s = document.querySelector('{ATM} .at-dbody svg'), r = s.getBoundingClientRect(), x = r.left + r.width * .5;
      let y1 = r.top + 20; while (y1 < r.bottom && s.contains(document.elementFromPoint(x, y1 + 4))) y1 += 4;
      return [x, (r.top + y1) / 2] }}""")
    whole = _cut_state(c)
    _pinch(c, x, y, 40, 200)  # zoomed first: a slide has a window to move
    c.wait(700)
    zoomed = _cut_state(c)
    span0 = zoomed['to'] - zoomed['from']
    c.ok(span0 < whole['to'] / 2 and zoomed['whole'], f'window {zoomed}, whole {whole["to"]:.1f} NM', 'the cut is zoomed by the pinch')

    def slide(dx, dy, jitter, split=False):
        """Two fingers 100 px apart, laid one after the other, sliding together in 8 steps; their distance wavers by ±jitter px;
        split: the first finger's move arrives alone, a frame before the second's (read in between too)."""
        a, b = (x - 50, y), (x + 50, y)
        _touch(c, 'touchStart', [a])
        c.wait(30)
        _touch(c, 'touchStart', [a, b])
        c.wait(30)
        spans = []
        for k in range(1, 9):
            j = jitter if k % 2 else -jitter
            a, b = (a[0] + dx, a[1] + dy), (b[0] + dx, b[1] + dy)
            if split:
                _touch(c, 'touchMove', [a, (b[0] - dx, b[1] - dy)])
                c.wait(40)
                spans.append(c.js(_LIVE_SPAN))
            _touch(c, 'touchMove', [a, (b[0] + j, b[1])])
            c.wait(40)
            spans.append(c.js(_LIVE_SPAN))
        _touch(c, 'touchEnd', [])
        c.wait(700)
        return spans, _cut_state(c)

    spans, st = slide(-15, 0, 6)
    c.ok(all(abs(v - span0) <= span0 * .02 for v in spans), f'span {span0:.2f} NM before, {spans} during', 'two fingers that slide sideways: the zoom never changes, at any step (red before: it changes)')
    c.eq(round(st['to'] - st['from'], 1), round(span0, 1), 'and not after the lift', tol=span0 * .02, what='span after the slide (NM)')
    c.ok(st['from'] > zoomed['from'] + span0 * .1, f'window {zoomed["from"]:.1f}..{zoomed["to"]:.1f} then {st["from"]:.1f}..{st["to"]:.1f} NM', 'the window followed the fingers (to the left: later distances)')
    spans, st1 = slide(15, 0, 0, split=True)
    c.ok(all(abs(v - span0) <= span0 * .02 for v in spans), f'span {span0:.2f} NM before, {spans} during', "one finger's move arriving a frame before the other's: the zoom never changes (« comme si un doigt restait en place »)")
    c.eq(round(st1['to'] - st1['from'], 1), round(span0, 1), 'and not after the lift', tol=span0 * .02, what='span after the split slide (NM)')
    spans, st2 = slide(0, -20, 4)
    c.ok(all(abs(v - span0) <= span0 * .02 for v in spans), f'span {span0:.2f} NM before, {spans} during', 'two fingers that slide upward: the zoom never changes')
    c.eq(round(st2['to'] - st2['from'], 1), round(span0, 1), 'and not after the lift', tol=span0 * .02, what='span after the upward slide (NM)')
    _pinch(c, x, y, 100, 220)
    c.wait(700)
    st3 = _cut_state(c)
    c.ok(st3['to'] - st3['from'] < span0 * .7, f'span {span0:.2f} then {st3["to"] - st3["from"]:.2f} NM', 'a real pinch still zooms')
    c.check_errors()


@case('E100', 'The world line of the Météo says the truth on a refusal too soon: a read just took place, NOT « built just now » (SOG-0525)', 'E', static=True,
      rule='SOG-0525 (the user: GFS never refreshes): the refusal too-soon of the launcher (a read just took place) was said « Synoptique monde construit à l instant » even when that read had failed after reading some forecast times; nothing was built. The sentence says a read has just taken place, in the four languages, without the words built / construit / erstellt / construido')
def e100(c):
    import re
    src = (ROOT / 'modules' / 'atmosphere' / 'texts.js').read_text(encoding='utf-8')
    m = re.search(r"wbSoon: \[(.*?)\]," + chr(10), src.replace(chr(13), ''), flags=re.S)
    parts = re.findall(r"'([^']*)'", m.group(1)) if m else []
    c.eq(len(parts), 4, 'the sentence exists in four languages', what=str(parts))
    c.ok(parts and not any(re.search(r'construit|built|erstellt|construido', x, re.I) for x in parts), str(parts), 'and none of them says the synoptic was built')


@case('E18', 'Synoptic world line: absent or over 12 h old, the Météo screen says so and « Build » runs the launcher’s weather/world job (one at a time), follows it, reads the layer again; without a launcher it says where', 'E',
      tags=('atmosphere',), screens=False, designs=('standard',), night=False,
      rule='SOG-0138 refused (the user’s Météo screen without synoptic: nothing publishes it on his workstation): a line over the map says « World synoptic missing » (or « of <date> » over 12 h) with « Build (2 min) » = weather/world { action: build } through ctx.launcher.job (progress n/25, one build at a time, the end reads the layer again and says so); a failure says why (reason of the launcher) with « Try again »; no launcher: « available with the workstation’s launcher »')
def e18(c):
    c.open('atmosphere', flight=True)
    c.until(f"window.__t.shown(document.querySelector('{ATM} [data-at=wnote]'))", timeout=12000, what='the line is shown: there is no synoptic on this server')
    t = norm(c.js(f"() => document.querySelector('{ATM} [data-at=wnote]').textContent"))
    c.ok(norm(row(c, 'wbNone')) in t and norm(row(c, 'wbNoLauncher')) in t, t, 'it says the synoptic is missing and where to make it (no launcher serves the test page)')
    # the line is the first line of the sheet at the bottom (never over the map nor between the header and the map: E2, B3), above its date slider, its height reserved
    g = c.js(f"() => {{ const n = document.querySelector('{ATM} [data-at=wnote]'), p = document.querySelector('{ATM} [data-at=data]'), w = document.querySelector('{ATM} [data-at=when]'); return [p.contains(n), !!(n.compareDocumentPosition(w) & Node.DOCUMENT_POSITION_FOLLOWING), n.previousElementSibling && n.previousElementSibling.className] }}")
    c.ok(g[0] and g[1], str(g), 'the line is in the sheet at the bottom, first line of its content, before the date slider')
    c.shot('E18_band_390.png')
    r = c.js(_WB_JS)
    c.ok(r['none'][0].startswith('wbNone') and 'wbBuild' in r['none'][0], r['none'][0], 'the line says « missing » and offers « Build »')
    c.ok('regen/job' in r['body'] and '"set":"weather"' in r['body'] and '"verb":"world"' in r['body'] and '"action":"build"' in r['body'], r['body'], 'the button starts weather/world { action: build } through regen/job')
    c.ok(r['building'][0].startswith('wbBuilding') and '3/25' in r['building'][0] and r['building'][1] is False and r['building'][2] == 1, str(r['building']),
         'it follows the job (3/25), the button is gone, a second tap does not start a second build')
    c.ok('3/25' in r['lapse'][0] and ' s' in r['lapse'][0], str(r['lapse']), 'the line says the time elapsed next to the steps')
    c.ok('0/1' not in r['lapse'][1] and r['lapse'][1].startswith('wbBuilding') and r['lapse'][1] != r['lapse'][0] and r['lapse'][1].endswith(' s'), str(r['lapse']),
         'without real steps (0 of 1): no « 0/1 », the time elapsed instead, and it moves on by itself every second')
    c.eq(r['done'], ['(hidden)', 1, 1], 'the end: the line goes, the layer is read again once, a note says so', what='end')
    c.ok(r['failed'][0].startswith('wbFailed') and 'wbWhyNoRun' in r['failed'][0] and r['failed'][1] is True and r['failed'][2] == 'alert', str(r['failed']),
         'a failure says why (NOAA) and offers « Try again »')
    c.ok('wbSoon' in r['soon'][0] and 'wbReread' in r['soon'][0] and not re.search(r'\d+ ?s', r['soon'][0].replace('wbSoon', '')), str(r['soon']), 'a refusal too soon is not a failure and shows no countdown: « built just now » and « Read again »')
    c.ok(r['soon'][1] >= 1, str(r['soon']), 'and the layer is read again at once')
    c.eq(r['fresh'], '(hidden)', 'a publication of less than 12 h says nothing', what='fresh')
    c.ok(r['old'][0].startswith('wbOld') and r['old'][1] is True, str(r['old']), 'a publication of more than 12 h says its date and offers « Build »')
    c.ok('wbNoLauncher' in r['nolauncher'][0] and r['nolauncher'][1] is False, str(r['nolauncher']), 'without a launcher: where to make it, no button')
    c.eq(r['langs'], [], 'every text exists in the four languages', what='texts')


_OM_CORS = {'access-control-allow-origin': '*', 'access-control-expose-headers': 'x-sog-reason'}


def _om_answer(url):
    """An Open-Meteo answer in its own format for a forecast URL (constant values): what the route needs."""
    from urllib.parse import parse_qs, urlparse
    from datetime import datetime, timezone
    q = parse_qs(urlparse(url).query)
    lats, lons = q['latitude'][0].split(','), q['longitude'][0].split(',')
    vars_ = q['hourly'][0].split(',')
    d0 = datetime.fromisoformat(q['start_date'][0]).replace(tzinfo=timezone.utc).timestamp()
    d1 = datetime.fromisoformat(q['end_date'][0]).replace(tzinfo=timezone.utc).timestamp() + 23 * 3600
    times = list(range(int(d0), int(d1) + 1, 3600))
    one = lambda la, lo: {'latitude': float(la), 'longitude': float(lo), 'elevation': 100, 'hourly': {'time': times, **{v: [10] * len(times) for v in vars_}}}
    return [one(a, b) for a, b in zip(lats, lons)]


@case('E19', 'The grid’s read says what it is doing and why it failed: a wait is a line in the layers panel, not a red notification; a refusal says the launcher’s reason (busy), never « offline »; the grid is asked after the route', 'E',
      tags=('atmosphere',), screens=False, designs=('standard',), night=False, langs4=True,
      rule='SOG-0198 (the user’s synoptic build, 10 Nov 14:22): the launcher relays two calls per host and refuses the next one (503, X-SOG-Reason: busy); the grid’s several calls at once were read as « offline » and shown in a red notification: (a) « offline » only with X-SOG-Offline, otherwise the launcher’s reason (busy, timeout, reset, refused, HTTP code); (b) the wait is « reading the grid… » in the panel; the error only once the frame’s replays are spent; (c) the grid is asked once the route is read')
def e19(c):
    import json
    log = []
    gate = {'grid': 'wait'}

    def om(route):
        url = route.request.url
        if '/data/' in url:                                   # the run's static meta: nothing
            return route.fulfill(status=404, headers=_OM_CORS, body='')
        n = len(_om_answer(url))
        log.append(n)
        if n <= 24:                                           # the route: served
            return route.fulfill(status=200, content_type='application/json', headers=_OM_CORS, body=json.dumps(_om_answer(url)))
        while gate['grid'] == 'wait':                          # the grid: held, then refused as the launcher does
            c.page.wait_for_timeout(100)
        route.fulfill(status=503, content_type='application/json', headers={**_OM_CORS, 'x-sog-reason': 'busy'}, body=json.dumps({'error': 'occupé', 'busy': True}))
    c.context.route(re.compile(r'^https://api\.open-meteo\.com/'), om)
    c.open('atmosphere', flight=True)
    c.until("!!document.querySelector('.at-load')", timeout=12000, what='the Load button')
    c.js("() => { document.querySelector('.at-load').click(); return true }")
    c.until("() => !!window.__mp_probe || document.querySelectorAll('[data-module=atmosphere] [data-at=dbody] svg').length > 0", timeout=20000, what='the route is read and drawn')
    c.tap(f'{ATM} [data-at=layersBtn]')
    c.until(f"() => !!document.querySelector('{ATM} .at-layerpop .at-mapnote')", timeout=6000, what='the layers panel has its map line')
    t = norm(c.js(f"() => document.querySelector('{ATM} .at-layerpop .at-mapnote').textContent"))
    c.ok(norm(row(c, 'mapReading')) in t, t, 'the wait is said in the layers panel: reading the grid')
    c.ok(not any(norm(row(c, 'mapUnreachable').split('{')[0]) in norm(n) for n in c.notes()), str(c.notes()), 'and it is not a notification')
    c.ok(log[0] <= 24 and len(log) >= 2 and log[1] > 24, str(log), 'the route’s call went out first, the grid’s after it')
    gate['grid'] = 'go'
    c.until("(w) => (window.__notes || []).some(n => n.replace(/[\\s\u00a0\u202f]+/g, ' ').includes(w))", norm(row(c, 'whyBusy')), timeout=10000, what='the failure is told once the grid answered')
    notes = ' | '.join(c.js("() => window.__notes"))
    c.ok(norm(row(c, 'whyBusy')) in norm(notes), notes, 'the failure says the launcher is busy')
    c.ok(norm(row(c, 'offline')) not in norm(notes), notes, 'and never « offline »')
    t = norm(c.js(f"() => document.querySelector('{ATM} .at-layerpop .at-mapnote').textContent"))
    c.ok(norm(row(c, 'whyBusy')) in t, t, 'the layers panel keeps the reason, with « Load » to try again')


@case('E20', 'The place at a distance along the route (cursor, cut, trajectory of the Météo) is on the rhumb line of the leg, the same path as the Map’s line', 'E',
      tags=('atmosphere',), screens=False, designs=('standard',), night=False,
      rule='SOG-0243 (the user: « un direct se fait au compas »): the Météo module placed the cursor, the cut’s columns and the trajectory by linear interpolation of latitude and longitude in degrees between two route points (atmo.js posAt), which is neither the rhumb line (the straight line of the Mercator map, the Map’s line) nor the great circle: one function (frame/lib/geo.js rhumbAt)')
def e20(c):
    c.open('atmosphere', flight=True)
    r = c.js("""async () => { const A = await import('/modules/atmosphere/atmo.js'), G = await import('/frame/lib/geo.js'), R = { lat: 39.8617, lon: -104.6731 }, E = { lat: 48.5383, lon: 7.6282 }, pts = [R, E], nm = [0, A.gcNm(R, E)],
      psi = lat => Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360)); let worst = 0;
      for (const f of [.1, .3, .5, .7, .9]) { const p = A.posAt(pts, nm, nm[1] * f), t = (psi(p.lat) - psi(R.lat)) / (psi(E.lat) - psi(R.lat)), x = R.lon + (E.lon - R.lon) * t; worst = Math.max(worst, Math.abs(p.lon - x) * Math.cos(p.lat * Math.PI / 180) * 60) }
      return { worst: Math.round(worst * 10) / 10, mid: A.posAt(pts, nm, nm[1] / 2), same: JSON.stringify(G.rhumbAt(R, E, .5)) === JSON.stringify((({ lat, lon }) => ({ lat, lon }))(A.posAt(pts, nm, nm[1] / 2))) } }""")
    c.ok(r['worst'] < 1 and r['same'], f'{r}', 'the place at a distance is on the rhumb line (longitude linear in the Mercator ordinate), the function of the Map’s line')


@case('E21', 'The weather map takes a read place (a place of the route, a point of the grid) within a finger’s reach and reads NOTHING from a tap that takes none: 22 px for a finger, 8 px for a mouse, the nearest wins; most taps of the empty grid open no slice', 'E', tags=('atmosphere',), designs=('standard',), night=False,
      rule='SOG-0343 (the user, from his phone, 14 Nov: « sur l’écran météo, il faut avoir de tout petits doigts pour viser les points météo déjà téléchargés. Ça génère donc des accès parasites »): mapTap took every tap, with no radius and no test of a point, and opened the slice of the touched spot')
def e21(c):
    c.open('atmosphere?donnees=demo')
    c.until("() => !!window.maplibregl && !!document.querySelector('[data-module=\"atmosphere\"] .maplibregl-canvas')", timeout=15000, what='the map')
    c.until("() => !!document.querySelector('[data-module=\"atmosphere\"] [data-at=whenOut]') && /[0-9]/.test(document.querySelector('[data-module=\"atmosphere\"] [data-at=whenOut]').textContent)", timeout=15000, what='the data is drawn')
    c.wait(1500)
    c.js("""() => { const M = window.maplibregl.Map; if (!M.prototype.__atHook) { const o = M.prototype.project; M.prototype.project = function (...a) { window.__atMap = this; return o.apply(this, a) }; M.prototype.__atHook = true } return true }""")
    for _ in range(4):   # a nudge of the wheel on the map: it draws again, the hook keeps the map
        c.page.mouse.move(c.page.viewport_size['width'] / 2, 200)
        c.page.mouse.wheel(0, 1)
        c.wait(600)
        if c.js("() => !!window.__atMap"):
            break
    c.until("() => !!window.__atMap", timeout=6000, what='the map of the screen is kept')
    c.wait(1500)
    xy = lambda la, lo: c.js("""([la, lo]) => { const m = window.__atMap, p = m.project([lo, la]), r = m.getContainer().getBoundingClientRect(); return [r.left + p.x, r.top + p.y] }""", [la, lo])
    slice_open = "() => !!document.querySelector('[data-module=\"atmosphere\"] .at-slice-info')"
    close = "() => { const b = document.querySelector('.f-sheet-close'); if (b) b.click(); return true }"
    phone = c.page.viewport_size['width'] < 700
    def hit(x, y):
        if phone:
            c.page.touchscreen.tap(x, y)
        else:
            c.page.mouse.click(x, y)
        c.wait(700)
        return c.js(slice_open)
    def shut():
        c.js(close)
        c.wait(400)
    # LFRS (47.1569, -1.6078) is the first read place of the route: on it, taken
    x, y = xy(47.1569, -1.6078)
    c.ok(hit(x, y), f'at ({x:.0f}, {y:.0f})', 'a tap on a read place opens its slice')
    shut()
    # 18 px from it: a finger takes it (22 px reach), a mouse does not (8 px)
    far = hit(x + 18, y)
    if phone:
        c.ok(far, 'taken', 'a finger 18 px from a read place takes it')
        shut()
    else:
        c.ok(not far, 'not taken', 'a mouse 18 px from a read place does not take it (8 px reach)')
    # in the empty grid: eight taps on a ring of 70 px around the middle of the route; most of them take nothing (old code: every one opened a slice)
    mx, my = [(a + b) / 2 for a, b in zip(xy(47.1569, -1.6078), xy(43.4367, 5.215))]
    import math
    opened = 0
    for k in range(8):
        a = k * math.pi / 4
        if hit(mx + 70 * math.cos(a), my + 70 * math.sin(a)):
            opened += 1
            shut()
    c.ok(opened <= 5, f'{opened} of 8 taps opened a slice', 'taps of the empty grid read nothing: most of eight taps open no slice')


@case('E99', 'The plain background of the Weather map draws the countries the frame gives (aerodb.zoneOutlines), not a copy of its own', 'E', tags=('atmosphere', 'maps'), screens=False,
      rule='SOG-0468 (3) (the ergonomist: the copy of the outlines, 350 KB, goes): Atmosphere read lib/outlines.js « until it also goes through aerodb »; it now asks aerodb.zoneOutlines() like the Map, and the copy is deleted')
def e99(c):
    c.page.route(re.compile(r'.*tiles\.openfreemap\.org.*'), lambda r: r.abort())
    c.page.add_init_script("""(() => { let ab; Object.defineProperty(window, 'AeroDB', { configurable: true, get() { return ab }, set(v) { ab = v;
      if (v && v.create && !v.__zo) { const o = v.create; v.__zo = 1; v.create = function (...a) { const A = o.apply(this, a), z = A.zoneOutlines;
        if (typeof z === 'function') A.zoneOutlines = (...q) => { window.__zoCalls = (window.__zoCalls || 0) + 1; return z.apply(A, q) };
        return A } } } }) })()""")
    c.open('atmosphere', flight=True, aero=True, wait=False)
    c.until("() => Array.isArray(window.MAPS_OUTLINES) && window.MAPS_OUTLINES.length > 100", timeout=20000, what='the countries of the plain background')
    c.ok((c.js('window.__zoCalls') or 0) >= 1, f"{c.js('window.__zoCalls')}", 'read through aerodb.zoneOutlines()')
    c.eq(c.js("() => performance.getEntriesByType('resource').some(e => /maps\\/lib\\/outlines\\.js/.test(e.name))"), False, 'the copy (lib/outlines.js) is not loaded', what='outlines.js')


@case('E22', 'Details table: no data cell wraps (wind, components, cloud layers), an inversion range holds on one line, two ranges part after the comma', 'E', tags=('atmosphere',), screens=False,
      designs=('standard', 'field', 'cupertino'), night=False,
      rule='the ergonomist, 5 Dec (at 1 280 in field the badge cut « 2 500 ft–3 200 » and put « ft » alone on the next line): a bound never leaves its unit; a range « 2 500 ft–3 200 ft » holds on one line; with several inversions the line breaks between two ranges, after the comma, never inside one. And for the whole table: no data cell wraps (wind « 280/55 kt », components « -51 / 22D », layers « 100 / 100 / 0 »); short of room the column titles take two lines, then the table scrolls sideways in its f-scroll; its seventeen columns set closer (4 px a side), it holds in its sheet at 1 280 in French')
def e22(c):
    c.open('atmosphere?donnees=demo', flight=True)
    c.wait(1500)
    open_view(c, 'infoTitle')
    c.until("!!document.querySelector('[data-at=dbody] .at-flag.inv')", what='the Details table with an inversion badge', timeout=8000)
    # the lines a stretch of text takes, whatever elements it crosses: [start, end[ counted in the element's textContent
    LINES = """window.__lines = (el, start, end) => { const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), r = document.createRange(); let n, at = 0, open = false;
      while ((n = w.nextNode())) { const to = at + n.data.length; if (!open && start < to) { r.setStart(n, start - at); open = true } if (open && end <= to) { r.setEnd(n, end - at); break } at = to }
      return [...new Set([...r.getClientRects()].filter(x => x.width > 0).map(x => Math.round(x.top)))] };
      window.__ranges = el => { let at = 0; return el.textContent.split(', ').map(t => { const s = at; at += t.length + 2; return { t, tops: window.__lines(el, s, s + t.length) } }) }"""
    c.js(f'() => {{ {LINES} }}')
    cut = c.js("""() => [...document.querySelectorAll('[data-at=dbody] table td')].flatMap(td => [...td.textContent.matchAll(/[0-9]+(?:[^0-9a-zA-Z ,][0-9]{3})* ft/g)]
      .filter(m => window.__lines(td, m.index, m.index + m[0].length).length > 1).map(m => m[0]))""")
    c.eq(cut, [], 'every altitude of the table on one line with its unit', what='altitudes cut from their unit')
    # every data cell but the inversion badge: its text on one line (tops of the text itself, 6 px apart at least = another line)
    cells = c.js("""() => [...document.querySelectorAll('[data-at=dbody] table tbody td')].filter(td => !td.querySelector('.at-flag.inv')).map(td => {
      const w = document.createTreeWalker(td, NodeFilter.SHOW_TEXT), tops = []; let n;
      while ((n = w.nextNode())) { const r = document.createRange(); r.selectNodeContents(n); tops.push(...[...r.getClientRects()].filter(x => x.width > 0).map(x => x.top)) }
      tops.sort((a, b) => a - b); return { t: td.textContent.trim(), col: td.cellIndex, lines: tops.filter((t, i) => !i || t - tops[i - 1] > 6).length } })""")
    for col, what in ((8, 'wind'), (9, 'components'), (16, 'cloud layers')):
        c.ok(any(x['col'] == col and '/' in x['t'] for x in cells), f'no {what} cell with a value', f'the {what} column is filled')
    broken = [x['t'] for x in cells if x['lines'] > 1]
    c.ok(not broken, f'{len(broken)} data cells on two lines: {broken[:5]}', 'no data cell wraps')
    if c.width >= 1280 and c.lang == 'fr':
        over = c.js("(() => { const s = document.querySelector('[data-at=dbody] table').closest('.f-scroll'); return s.scrollWidth - s.clientWidth })()")
        c.ok(over <= 0, f'the table passes its f-scroll by {over} px', 'at 1 280 in French the table holds in its sheet')
    badges = c.js("() => [...document.querySelectorAll('[data-at=dbody] .at-flag.inv')].flatMap(e => window.__ranges(e))")
    broken = [b['t'] for b in badges if len(b['tops']) != 1]
    c.ok(not broken, f'inversion ranges on two lines: {broken[:3]}', 'each inversion range holds on one line')
    # the demonstration holds no place with two inversions under the level: the second range is a copy of the badge's own markup,
    # joined as the module joins them, in a badge given no width at all
    two = c.js("""() => { const e = document.querySelector('[data-at=dbody] .at-flag.inv'), one = e.innerHTML; e.innerHTML = one + ', ' + one; e.style.maxWidth = '1px';
      return window.__ranges(e) }""")
    c.eq([len(r['tops']) for r in two], [1, 1], 'two ranges, each on one line, in a badge with no width', what='lines of each range')
    c.ok(two[0]['tops'] != two[1]['tops'], f'both ranges on the line {two[0]["tops"]}', 'the line breaks between the two ranges, after the comma')


# a flight with steps (FL300 from the departure, FL240 at B, FL280 at C) and the quote's TOC / TOD, without profile.path; the trajectory
# of the Météo cut against the frame's path (flightVertical, read by verticalAt) at every 5 NM; then the same with profile.path
_E103_JS = """async () => { const [A, FP, VP] = await Promise.all([import('/modules/atmosphere/atmo.js'), import('/frame/lib/flight_path.js'),
    import('/frame/lib/vertical_path.js')]);
  const pts = [{ id: 'A', lat: 45, lon: 0, alt_ft: 0 }, { id: 'B', lat: 45.5, lon: 2, alt_ft: 24000 }, { id: 'C', lat: 46, lon: 4, alt_ft: 28000 },
      { id: 'D', lat: 46.2, lon: 6, alt_ft: 0 }],
    o = { levelFt: 30000, profile: { tocNm: 60, todNm: 75, climbFpm: 1500, climbKt: 250, descentFpm: 1800, descentKt: 280 }, depFt: 400, arrFt: 900,
      cruiseKt: 420 },
    t = A.trajectory(pts, o), nmOf = t.nmOf,
    v = FP.flightVertical({ level: { ft: 30000 }, profile: { tocNm: 60, todNm: 75 } }, { flown: pts.map((p, i) => ({ ...p, nm: nmOf[i] })),
      depFt: 400, arrFt: 900 }),
    gaps = [];
  for (let nm = 0; nm <= t.total; nm += 5) gaps.push([nm, Math.round(t.computed(nm)), Math.round(VP.verticalAt(v.path, nm))]);
  const worst = gaps.reduce((w, g) => Math.abs(g[1] - g[2]) > Math.abs(w[1] - w[2]) ? g : w, gaps[0]),
    mk = k => v.marks.find(m => m.kind === k)?.nm ?? null;
  // with profile.path: the trajectory is that path, prorated onto the route
  const path = [{ nm: 0, ft: 400 }, { nm: 30, ft: 12000 }, { nm: 45, ft: 12000 }, { nm: 90, ft: 30000 }, { nm: 200, ft: 30000 }, { nm: 260, ft: 900 }],
    tp = A.trajectory(pts, { ...o, path }), k = 260 / tp.total,
    gp = [];
  for (let nm = 0; nm <= tp.total; nm += 5) gp.push(Math.abs(tp.computed(nm) - VP.verticalAt(path, nm * k)));
  return { total: t.total, worst, toc: t.toc, tod: t.tod, vtoc: mk('toc'), vtod: mk('tod'), pathGap: Math.max(...gp) } }"""


@case('E103', 'The trajectory of the Météo cut is the frame\'s vertical path (frame/lib/vertical_path.js, through flightVertical), the '
      'one the Map\'s cut draws: on a flight with steps the cut and the frame agree at every 5 NM, TOC and TOD included; with profile.path, '
      'that path', 'E', tags=('atmosphere',), screens=False, designs=('standard',), night=False,
      rule='SOG-0927 suite 2 (the relay, 12 Dec 2026): atmosphere/atmo.js made its own climb and descent from profile.tocNm / todNm (straight '
      'lines at its own slopes, steps reached at those slopes); it reads the frame\'s path now (verticalPlan / verticalAt, or profile.path '
      'when Fuel wrote it; flightVertical for a flight without one, as the Map), no second copy of the calculation; same screen')
def e103(c):
    c.open('atmosphere?donnees=demo', flight=True)
    r = c.js(_E103_JS)
    w = r['worst']
    c.ok(abs(w[1] - w[2]) <= 10, f'worst at {w[0]} NM: the cut {w[1]} ft, the frame {w[2]} ft ({r})',
         'on a flight with steps the cut\'s altitude is the frame\'s at every 5 NM (±10 ft) — red before: its own straight lines')
    c.ok(r['toc'] is not None and abs(r['toc'] - r['vtoc']) <= .5, f'{r}', 'the TOC of the cut is the frame\'s mark')
    c.ok(r['tod'] is not None and abs(r['tod'] - r['vtod']) <= .5, f'{r}', 'the TOD of the cut is the frame\'s mark (the quote\'s 75 NM before the arrival)')
    c.ok(r['pathGap'] <= 1, f'{r}', 'with profile.path the cut is that path, prorated onto the route')


_COLS_JS = """(root) => {
  const out = { tables: 0, cols: 0, inputs: 0, bad: [] };
  for (const t of document.querySelectorAll(root + ' table.f-table')) {
    const numCols = [...new Set([...t.querySelectorAll('tbody td.f-num')].map(td => td.cellIndex))];
    if (!numCols.length) continue;
    out.tables++;
    for (const ci of numCols) {
      out.cols++;
      const th = t.tHead?.rows[0]?.cells[ci], tds = [...t.querySelectorAll('tbody td.f-num')].filter(td => td.cellIndex === ci);
      if (th && getComputedStyle(th).textAlign !== getComputedStyle(tds[0]).textAlign) out.bad.push(['header', ci, th.textContent.trim().slice(0, 16), getComputedStyle(th).textAlign, getComputedStyle(tds[0]).textAlign]);
      for (const i of tds.flatMap(td => [...td.querySelectorAll('input, textarea')]).filter(i => !['checkbox', 'radio', 'hidden', 'file'].includes(i.type))) {
        out.inputs++;
        if (getComputedStyle(i).textAlign !== 'right') out.bad.push(['input', ci, i.dataset.rk || i.name || '', getComputedStyle(i).textAlign]);
      }
    }
  }
  return out;
}"""


@case('E104', 'Details: in the samples table, the header of a column of numbers is aligned like its numbers',
      'E', tags=('sheet', 'atmosphere', 'design'), screens=False, night=False, designs=('standard',),
      rule='frame/design/primitives.css `.f-table .f-num` (A596): a column of numbers is right-aligned and its th carries f-num too (modules/atmosphere/screen_details.js: a head cell takes the class of its column)')
def e104(c):
    c.open('atmosphere?donnees=demo', flight=True)
    c.wait(1500)
    open_view(c, 'infoTitle')
    c.until("!!document.querySelector('[data-at=dbody] dl')", what='the Details summary list is drawn', timeout=8000)
    c.drag('[data-module="atmosphere"] .f-sheet-grip', -420)
    c.settle()
    c.until("!!document.querySelector('[data-at=dbody] table.at-samples td.f-num')", what='the samples table is drawn', timeout=8000)
    r = c.js(f"({_COLS_JS})('[data-at=dbody]')")
    c.ok(r['tables'] == 1 and r['cols'] >= 8, r, 'the samples table is read: its columns of numbers are found')
    c.eq(r['bad'], [], 'every header of a column of numbers is aligned like its numbers (right)')
    c.check_errors()



@case('K3415', 'Details of the Météo, the climb row: with the REDUCED profile Fuel writes above the declared ceiling (profile.overCeil, no rate), the source '
      'said is « taux par défaut », never « profil de Carburant » — the trajectory is the one of the default rates', 'E', tags=('atmosphere', 'fuel'),
      screens=False, night=False, designs=('standard',),
      rule='The relay, 30 Dec 2026, after 1c3505411a (the reduced profile): screen_details.js said « profil de Carburant » as soon as a profile existed; '
           'the reduced one has no rate, the weather takes its defaults (K3391). Invented LFXC → LFXD')
def k3415(c):
    f = {'schema': 1, 'by': 'fuel', 'updated_at': '2026-10-24T10:00:00Z', 'aircraft': {'type': 'C172', 'registration': 'F-GXXX'},
         'route': {'text': 'LFXC LFXD', 'dep': 'LFXC', 'arr': 'LFXD', 'points': [{'id': 'LFXC', 'lat': 46.40, 'lon': -0.70}, {'id': 'LFXD', 'lat': 45.60, 'lon': 0.40}],
                   'distanceNm': 62, 'trackDeg': 136},
         'level': {'ft': 16000},
         'profile': {'overCeil': {'levelFt': 16000, 'type': 'C172'}, 'declaredCeilingFt': 14000, 'climbLimitFt': 12100}}
    c.open('atmosphere?donnees=demo', docs=[['pilot/ABC/current_flight.json', f, 'document']])
    c.wait(1500)
    open_view(c, 'infoTitle')
    c.until("!!document.querySelector('[data-at=dbody] dl')", what='the Details summary list is drawn', timeout=8000)
    t = c.js("() => (document.querySelector('[data-at=dbody] dl')?.textContent || '').replace(/[\\s\\u00a0\\u202f]+/g, ' ')")
    c.ok('taux par défaut' in t, t, 'the climb row says « taux par défaut » (red before: « profil de Carburant »)', what='source of the climb')
    c.ok('profil de Carburant' not in t, t, 'never « profil de Carburant » for a reduced profile', what='no Fuel profile')
    c.check_errors()


_E105_JS = """async () => { const [WD, A] = await Promise.all([import('/modules/fuel/winds.js'), import('/modules/atmosphere/atmo.js')]);
  const one = (ft, hPa, tC) => ({ levels: [{ hPa, ft, zFt: ft, tC, tdC: null, dir: 270, kt: 50 }] });
  const hi = one(40000, 187.5, -56.5), lo = one(30000, 300.9, -44.4);
  return { fuel40: WD.atLevel(hi, 40000)?.isaDev, atmo40: A.at(hi, 40000)?.isaDev, fuel30: WD.atLevel(lo, 30000)?.isaDev, atmo30: A.at(lo, 30000)?.isaDev,
    isaC: 'isaC' in WD || 'isaC' in A } }"""


@case('E105', 'One ISA for the repo: the ISA deviation that Fuel (the winds aloft of the quote) and the Météo (cut, details, tooltips) read is '
      'the frame\'s isaDeviation, the tropopause included: -56.5 °C at 40 000 ft is ISA +0, not +8; below the tropopause nothing moves',
      'E', tags=('atmosphere', 'fuel'), screens=False, designs=('standard',), night=False,
      rule='SOG-0928 (the relay, 13 Dec 2026): modules/fuel/winds.js had its own ISA (isaC, 15 - 1.9812 °C per 1 000 ft, no tropopause), '
      'read by winds.js atLevel and atmosphere/atmo.js at: wrong above 36 089 ft (-64.2 °C at 40 000 ft, so 7.7 °C of deviation for '
      'standard air); the frame\'s isaAt / isaDeviation (frame/lib/vertical_path.js) is the only one; same screens')
def e105(c):
    c.open('atmosphere?donnees=demo', flight=False)
    r = c.js(_E105_JS)
    c.ok(r['fuel40'] == 0, f'{r}', 'Fuel: -56.5 °C at 40 000 ft is ISA +0 (red before: +8, the ISA line without tropopause)')
    c.ok(r['atmo40'] is not None and abs(r['atmo40']) < .05, f'{r}', 'Météo: -56.5 °C at 40 000 ft is ISA +0 (red before: +7.7)')
    c.ok(r['fuel30'] == 0 and r['atmo30'] is not None and abs(r['atmo30']) < .1, f'{r}', 'below the tropopause nothing moves: -44.4 °C at 30 000 ft is ISA +0')
    c.ok(not r['isaC'], f'{r}', 'no second ISA: isaC is gone from winds.js and atmo.js')



_K2575_NODE = r"""
const { createWx } = await import('./modules/atmosphere/wx.js');
const { fromRecord, fromText } = await import('./modules/atmosphere/flight.js');
const T = k => '<' + k + '>';
const wx = createWx({}, T, () => false);
const dirty = 'Failed to fetch dynamically imported module: http://192.168.1.9:8000/modules/atmosphere/screen_layers.js?apikey=SECRET C:\\Users\\bob\\x.js';
const own = [];
try { fromRecord({}, 'x', 'DEUX POINTS'); } catch (e) { own.push(e); }
try { await fromText('LFRS', { aerodb: { coords: async () => ({}) } }, { err: 'DEUX POINTS TEXTE', from: 'x' }); } catch (e) { own.push(e); }
console.log(JSON.stringify({
  foreign: [new Error(dirty), new TypeError('x'), 'just a string', null, { message: dirty }].map(e => wx.why(e)),
  own: own.map(e => wx.why(e)),
  known: [{ quota: true, resumeAt: 1e12 }, { status: 429 }, { reason: 'busy' }, { reason: 'http-503' }, { offline: true }, { unreachable: true }, { incomplete: true }].map(e => wx.why(e))
}));
"""


@case('K2575', 'ALPHA 7 (BUGS, 23 Dec 2026, audit of the launcher): the Météo module\'s `wx.why` — the words of every failure shown on its screens — says a closed phrase for an error it does not know, never the text of the exception (an address, a module path, a key); the phrases of the module itself (a route of fewer than two points, no file) and the marks of the weather layer keep their words', 'K', static=True, tags=('launcher', 'atmosphere'),
      rule='ALPHA 7 (the ergonomist, 22 Dec 2026): the layer gives the CODE, the screen has the WORDS, never a text of exception on a screen. modules/atmosphere/wx.js why() ended on `String(e?.message || e)`: a failed dynamic import, a refused fetch, a JSON.parse of a dropped file said its own text (address, path) on the status line and in a notification. Run in Node on the real wx.js and flight.js: skipped when Node is not here')
def k2575(c):
    import json
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.ok(True, 'skipped', 'SKIPPED: Node is not here: the words were not run')
        return
    r = subprocess.run([node, '--input-type=module', '-e', _K2575_NODE], cwd=str(ROOT), capture_output=True, text=True, timeout=60)
    out = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else {'error': (r.stderr or '')[:300]}
    c.eq(out.get('foreign'), ['<whyOther>'] * 5, 'an error the module does not know says its closed phrase (whyOther), never its text', what='foreign')
    c.eq(out.get('own'), ['DEUX POINTS', 'DEUX POINTS TEXTE'], 'the module\'s own phrases (marked say) are still said as they are', what='own')
    c.eq(out.get('known'), ['<quotaDay>', '<quotaIp>', '<whyBusy>', '<whyHttp>', '<offline>', '<notReachable>', '<incomplete>'], 'the marks of the weather layer keep their words', what='known')


@case('K2576', 'ALPHA 7 (BUGS, 23 Dec 2026): the Météo module\'s lazy sheet that cannot be loaded (a failed dynamic import) says « This panel could not be loaded. » in four languages, never the text of the import error; the text of the exception goes to the console', 'K', static=True, tags=('launcher', 'atmosphere'),
      rule='ALPHA 7: modules/atmosphere/module.js, the rejection of `LAZY[name]()`, notified `String(e?.message || e)` (an import error carries the address or the path of the module). It notifies T(\'lazyFailed\'), a row of four texts, and the exception goes to console.warn')
def k2576(c):
    src = (ROOT / 'modules' / 'atmosphere' / 'module.js').read_text(encoding='utf-8').replace('\r\n', '\n')
    i = src.index('LAZY[name]()')
    j = src.index('\n    return null;', i)
    block = src[i:j]
    c.ok(not re.search(r'notify\([^)]*(?:\.message|String\()', block), block[-300:], 'the rejection of the lazy import does not notify the text of the exception (red before: String(e?.message || e))')
    c.ok("notify(T('lazyFailed')" in block, block[-300:], 'it notifies the closed phrase lazyFailed')
    c.ok('console.warn(e)' in block, block[-300:], 'and the exception goes to the console')
    for lang in ('fr', 'en', 'de', 'es'):
        t = tx('modules/atmosphere/texts.js', 'lazyFailed', lang)
        c.ok(t and 'import' not in t.lower(), t, f'lazyFailed says a phrase in {lang}')
    c.eq(len(set(tx('modules/atmosphere/texts.js', 'lazyFailed', l) for l in ('fr', 'en', 'de', 'es'))), 4, 'four different texts', what='four')


@case('K2577', 'ALPHA 7 (BUGS, 23 Dec 2026): nothing in modules/atmosphere/*.js sends the text of an exception (`.message`, `String(e)`) to a notification or to a text of the screen — the only reads of a message are the tests of the quota mark and the module\'s own marked phrases (`say`)', 'K', static=True, tags=('launcher', 'atmosphere'),
      rule='ALPHA 7: the guard of the whole module (the lines found by the audit of 23 Dec: module.js 314, wx.js 142, and the screens that call wx.why)')
def k2577(c):
    bad = []
    for p in sorted((ROOT / 'modules' / 'atmosphere').glob('*.js')):
        for n, line in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
            code = line.split('//')[0]
            if re.search(r'String\((?:e|err|error|ex)\b', code) or re.search(r'\b(?:e|err|error|ex)\??\.message\b', code):
                bad.append(f'{p.name}:{n}: {line.strip()}')
    # the allowed reads: the quota mark's test (wx.js), the module's own phrase said by wx.why (say)
    bad = [b for b in bad if 'limit exceeded' not in b and 'e.message : T(' not in b]
    c.eq(bad, [], 'no text of exception reaches a screen from the module (red before: module.js:314, wx.js:142)', what='guard')

_K3086_NODE = r"""
import { pathToFileURL } from 'node:url';
const listeners = [];
globalThis.window = globalThis;
globalThis.document = { visibilityState: 'visible', addEventListener: (t, f) => listeners.push([t, f]), removeEventListener: (t, f) => { const i = listeners.findIndex(x => x[0] === t && x[1] === f); if (i >= 0) listeners.splice(i, 1) } };
const { createWorldBuild } = await import(pathToFileURL('modules/atmosphere/world_build.js').href);
const wait = ms => new Promise(r => setTimeout(r, ms));
const out = {};
const mk = (o = {}) => {
  const log = { demand: 0, reload: 0, notes: 0 }, st = { built: o.built ?? 1000 };
  const box = { hidden: true, innerHTML: '', addEventListener() {} };
  const ctx = {
    weather: { world: async () => ({ built: st.built }) },
    launcher: null, notify: () => log.notes++,
    aerodb: o.noApi ? {} : { demandWorld: async () => { log.demand++; if (o.throws) throw new Error('x'); return { state: o.state || 'fresh' } } }
  };
  const alive = { v: true };
  const wb = createWorldBuild({ box, ctx, F: { T: k => k, fmtWhen: () => '' }, reload: async () => { log.reload++ }, alive: () => alive.v, followMs: 20 });
  return { log, st, wb, alive };
};
let a = mk(); await wait(30); out.once = a.log.demand;            // asked once at display
await a.wb.demand(); out.stays = a.log.demand;                   // a screen that stays does not ask again
document.visibilityState = 'hidden'; a = mk(); await wait(30); out.hidden = [a.log.demand, listeners.length];
document.visibilityState = 'visible'; listeners.forEach(([t, f]) => t === 'visibilitychange' && f()); await wait(30); out.shown = [a.log.demand, listeners.length];
a = mk({ state: 'started' }); await wait(40); a.st.built = 2000; await wait(120); out.started = [a.log.demand, a.log.reload, a.log.notes];
a = mk({ state: 'started' }); await wait(40); a.alive.v = false; a.st.built = 2000; await wait(120); out.gone = a.log.reload;   // the screen left: nothing read again
for (const s of ['refused', 'launcher', 'busy', 'waiting', 'error']) { a = mk({ state: s }); await wait(80); out[s] = [a.log.demand, a.log.reload, a.log.notes]; }
a = mk({ throws: true }); await wait(40); out.throws = [a.log.demand, a.log.reload, a.log.notes];
a = mk({ noApi: true }); await wait(40); out.noApi = [a.log.demand, a.log.notes];
console.log(JSON.stringify(out));
"""


@case('K3086', 'Atmosphere: the Weather screen asks for the world weather ONCE when it is shown in the foreground (ctx.aerodb.demandWorld), says nothing whatever the launcher answers, reads the layer again when a read it started has published, and never asks from a hidden tab or after the screen has gone',
      'K', tags=('atmosphere', 'launcher'), static=True,
      rule="the user, 24 Dec 2026: « Météo à la demande, au plus toutes les 6h » — the launcher no longer reads the NOAA by itself; AeroDB: the screen shown asks, the launcher decides and bounds; no word for « launcher » or « refused » (the kept copy and its age stay); after « started » the layer is read again when the work ends; a screen that stays does not ask again")
def k3086(c):
    import subprocess
    r = subprocess.run(['node', '--input-type=module', '-e', _K3086_NODE], cwd=str(ROOT), capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(r.returncode, 0, 'the probe runs in node', what=r.stderr[-300:] or 'runs')
    g = json.loads(r.stdout)
    c.eq((g['once'], g['stays']), (1, 1), 'asked once when shown; a screen that stays does not ask again', what='once')
    c.eq(g['hidden'], [0, 1], 'a hidden tab asks nothing and waits to be shown', what='hidden')
    c.eq(g['shown'], [1, 0], 'shown at last: asks once and stops waiting', what='shown')
    c.eq(g['started'], [1, 1, 0], 'after « started »: the layer is read again when the published index changes, no note', what='started')
    c.eq(g['gone'], 0, 'a screen that has gone reads nothing again', what='gone')
    c.eq([g[k] for k in ('refused', 'launcher', 'busy', 'waiting', 'error', 'throws')], [[1, 0, 0]] * 6, 'refused, launcher, busy, waiting, error or a throw: asked once, no reload, no note', what='silent')
    c.eq(g['noApi'], [0, 0], 'without the API: nothing asked, nothing said', what='no api')


@case('K3087', 'Atmosphere: the short label of the alternate says the word of the object in every language (« Ausweichflugplatz {id} », never the cut « Ausweich {id} »)',
      'K', tags=('atmosphere', 'i18n'), static=True,
      rule="the ergonomist, 24 Dec 2026 (BACKLOG « un mot par objet et par langue »): Features set « Ausweichflugplatz » everywhere (b024d1cc8b); an abbreviation of a word is not a label; if it overflows, the line wraps")
def k3087(c):
    src = (ROOT / T).read_text(encoding='utf-8')
    short = re.search(r"^  altnShort: \[(.*)\],?$", src, re.M)
    role = re.search(r"^  roleAltn: \[(.*)\],?$", src, re.M)
    c.ok(bool(short and role), '', 'both rows are found in the texts of the module')
    pick = lambda m: re.findall(r"'((?:[^'\\]|\\.)*)'", m.group(1))
    s, r = pick(short), pick(role)
    c.eq((len(s), len(r)), (4, 4), 'four languages each', what='languages')
    c.eq([i for i in range(4) if '{id}' not in s[i]], [], 'each label carries the code of the airfield', what='token')
    c.eq([i for i in (2,) if not s[i].startswith(r[i])], [], 'the German label starts with the word of the object (roleAltn), never a cut of it', what='de')

_K3088_NODE = r"""
const { createWx } = await import('./modules/atmosphere/wx.js');
const { TX } = await import('./modules/atmosphere/texts.js');
const { weatherStore } = await import('./frame/lib/weather_store.js');
const text = (k, p, l = 0) => TX[k][l].replace(/\{(\w+)\}/g, (m, x) => p && x in p ? p[x] : m);
const T = (k, p) => text(k, p);
const clock = { t: Date.parse('2026-12-24T09:00:00Z') };
const m = new Map();
const data = { get: async p => m.has(p) ? JSON.parse(m.get(p)) : null, put: async (p, v) => void m.set(p, JSON.stringify(v)), remove: async p => void m.delete(p), cached: async () => [] };
const json = v => new Response(JSON.stringify(v), { status: 200, headers: { 'content-type': 'application/json' } });
const net = { calls: [], async fetch(url) {
  const u = new URL(url); net.calls.push(u.pathname);
  if (u.pathname.endsWith('/meta.json')) return json({ last_run_initialisation_time: Date.parse('2026-12-24T06:00:00Z') / 1000 });
  const vars = u.searchParams.get('hourly').split(','), from = Date.parse(u.searchParams.get('start_date')), to = Date.parse(u.searchParams.get('end_date'));
  const time = []; for (let t = from; t < to + 864e5; t += 36e5) time.push(t / 1000);
  const hourly = { time }; for (const v of vars) hourly[v] = time.map(() => 1);
  return json({ latitude: 48.75, longitude: 2.5, elevation: 90, hourly });
} };
const store = weatherStore({ data, net, root: 'https://example.test/v3/', now: () => clock.t });
const tA = clock.t - 23 * 36e5 - 321;
await data.put('cache/weather/ledger.json', { entries: [[tA, 8999.5]] });
const ask = () => store.grid([{ lat: 48.7, lon: 2.4 }], Math.round(clock.t / 1000) + 3600, ['temperature_850hPa'], { model: 'meteofrance_seamless' });
let refused = null; try { await ask(); } catch (e) { refused = e; }
const wx = createWx({ weather: store }, T, () => false);
const hhmm = ms => { const d = new Date(ms); return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0'); };
const out = { refused: refused && { quota: refused.quota, resumeAt: refused.resumeAt, exact: refused.resumeAt === tA + 864e5 } };
out.said = refused ? wx.why(refused) : null;
out.hhmm = refused ? hhmm(refused.resumeAt) : null;
out.shareFull = await wx.share();
clock.t = refused.resumeAt - 1; let early = null; try { await ask(); } catch (e) { early = !!e.quota; }
clock.t = refused.resumeAt; let later = null; try { later = !!(await ask()); } catch (e) { later = 'refused:' + e.message; }
out.early = early; out.later = later;
out.held = wx.why({ quota: true, resumeAt: null });
const mkWx = W => createWx({ weather: W }, T, () => false);
out.shares = [await createWx({}, T, () => true).share(), await mkWx({}).share(), await mkWx({ share: async () => { throw new Error('x'); } }).share(),
  await mkWx({ share: async () => ({ kind: 'part', pct: 'abc' }) }).share(), await mkWx({ share: async () => ({ kind: 'under', pct: 1 }) }).share()];
out.words = [{ kind: 'zero', pct: 0 }, { kind: 'under', pct: 1 }, { kind: 'part', pct: 37 }].map(s => wx.shareWord(s));
out.failed = [{ quota: true, resumeAt: 1e12 }, { status: 429 }, { reason: 'busy' }, new Error('x')].map(e => wx.said(e));
out.enveloped = ['mapFailed', 'mapUnreachable'].map(k => [{ quota: true, resumeAt: 1e12 }, { status: 429 }, { reason: 'busy' }].map(e => wx.said(e, k)));
out.shareOf = [0, 80, 89.9, 90, 450, 99999].map(w => wx.shareOf(w));
const { readFileSync } = await import('node:fs');
const mod = readFileSync('./modules/atmosphere/module.js', 'utf8');
const fnLoad = /function loadWord\(\) \{[\s\S]*?\r?\n  \}\r?\n/.exec(mod)[0];
const loadWord = new Function('S', 'T', 'wx', fnLoad + '; return loadWord();');
const L = (cost) => loadWord({ cost }, (k, p) => '<' + k + (p ? JSON.stringify(p) : '') + '>', wx);
out.load = [null, 0, 1, 80, 90, 450].map(L);
const spentExpr = /spentLine = ([\s\S]*?),\r?\n      ac =/.exec(mod)[1];
const spentLine = (w) => new Function('wx', 'T', 'spentW', 'spentNow', 'const spentShare = wx.shareOf(spentW); return ' + spentExpr)(wx, (k, p) => '<' + k + (p ? JSON.stringify(p) : '') + '>', w, Math.round(w));
out.spent = [0, 80, 450].map(spentLine);
out.rows = {};
for (const k of ['quotaDay', 'quotaDayHeld', 'quotaIp', 'stDay', 'notLoaded', 'notLoadedNoShare', 'shareUnder']) out.rows[k] = TX[k].length;
out.figures = []; out.tokens = [];
for (const k of ['quotaDay', 'quotaDayHeld', 'quotaIp', 'stDay', 'notLoaded', 'notLoadedNoShare', 'loadCost', 'stSpent'])
  for (let l = 0; l < 4; l++) {
    if (/\b(9|10)[\s\u00a0\u202f,.]?000\b|appels|calls|Aufrufe|llamadas/.test(TX[k][l])) out.figures.push(k + l);
    const need = k === 'quotaDay' ? '{u}' : ['stDay', 'notLoaded', 'loadCost', 'stSpent'].includes(k) ? '{p}' : null;
    if (need && !TX[k][l].includes(need)) out.tokens.push(k + l);
  }
console.log(JSON.stringify(out));
"""


@case('K3088', 'Atmosphere: the quota is told as a SHARE of the 24 h quota (never a count of calls, never a limit written by hand), and a refusal says the exact local time a new request can leave — full ledger at a known hour: the sentence says that hour and a request at that hour goes',
      'K', tags=('atmosphere', 'i18n'), static=True,
      rule="the ergonomist, 24 Dec 2026 (relayed): « Un nombre affiché doit être vrai et se comprendre » — the line said « 50 appels » for a weight, and « 9 000 » / « 10 000 » were written by hand while the layer's limit is its own (QUOTA.day, margin included); « quota de 24 h » (not « du jour »: the quota rolls); the stop sentence gives {u} = the hour the share falls under the threshold, from the layer's resumeAt (never recalculated by the screen); the provider's 429 phrase carries no figure. Frame: ctx.weather.share() / resumeAt(w), refusal { quota, spent, weight, resumeAt }.")
def k3088(c):
    import subprocess
    r = subprocess.run(['node', '--input-type=module', '-e', _K3088_NODE], cwd=str(ROOT), capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(r.returncode, 0, 'the probe runs in node', what=r.stderr[-400:] or 'runs')
    g = json.loads(r.stdout.strip().splitlines()[-1])
    c.eq(g['refused'], {'quota': True, 'resumeAt': g['refused']['resumeAt'], 'exact': True}, 'a ledger full at a known hour refuses with the instant the first entry leaves (+ 24 h, to the millisecond)', what='refused')
    c.ok(re.fullmatch(r'\d\d:\d\d', g['hhmm'] or '') is not None and g['hhmm'] in g['said'] and '{u}' not in g['said'], g['said'], 'the stop sentence says the local hh:mm of resumeAt, no token left')
    c.eq(g['shareFull'], {'pct': 100, 'kind': 'part'}, 'the share of a full ledger is 100 %', what='share full')
    c.eq((g['early'], g['later']), (True, True), 'a request one millisecond early is still refused; at that very instant it goes', what='at the hour')
    c.ok('{' not in g['held'] and g['held'].startswith('Quota de 24 h'), g['held'], 'no hour to give (a call in flight holds the quota): its own sentence, no empty token')
    c.eq([g['shares'][0], g['shares'][1], g['shares'][2], g['shares'][3], g['shares'][4]], [{'pct': 0, 'kind': 'zero'}, None, None, None, {'pct': 1, 'kind': 'under'}], 'demo: nothing used; no share from the layer, a failure or a malformed answer: none (the line is not written); a share is passed as it is', what='shares')
    c.eq(g['words'], ['0', '<shareUnder>'.replace('<shareUnder>', 'moins de 1'), '37'], 'the word of a share: the integer, « moins de 1 » under 1 %', what='words')
    c.eq(g['rows'], {k: 4 for k in ('quotaDay', 'quotaDayHeld', 'quotaIp', 'stDay', 'notLoaded', 'notLoadedNoShare', 'shareUnder')}, 'four languages for each of these phrases', what='languages')
    c.eq((g['figures'], g['tokens']), ([], []), 'no 9 000 / 10 000 and no « calls » in any language; {u} in the stop sentence, {p} in the share lines', what='words')
    c.eq([x['kind'] for x in g['shareOf']], ['zero', 'under', 'under', 'part', 'part', 'part'], 'a weight is a share of the WHOLE 24 h quota with the layer\'s own threshold: nothing, under 1 %, from 1 %', what='shareOf')
    c.eq(g['load'], ['<load>', '<loadCached>', '<load>', '<load>', '<loadCost{"p":1}>', '<loadCost{"p":5}>'], 'the Load button: unknown or under 1 %: « Charger » alone; nothing to read: « déjà sur l\'appareil »; from 1 %: the share', what='load button')
    c.eq(g['spent'], ['<stCached>', '', '<stSpent{"p":5}>'], 'the status line: no call: « lu dans la réserve »; under 1 %: nothing at all; from 1 %: the share', what='status line')
    c.ok(g['failed'][0].startswith('Quota de 24 h') and g['failed'][1].startswith('Quota gratuit') and g['failed'][2].startswith('Échec : ') and g['failed'][3].startswith('Échec : '), str(g['failed']), 'the 24 h stop sentence and the provider\'s refusal are said ALONE, any other failure stays behind « Échec : »')
    c.ok(all(x[0].startswith('Quota de 24 h') and x[1].startswith('Quota gratuit') and '(' not in x[0][:20] and not x[2].startswith('Quota') for x in g['enveloped']) and g['enveloped'][0][2].startswith('carte : grille non lue (') and g['enveloped'][1][2].startswith('Carte : prévision de la grille injoignable ('), str(g['enveloped']), 'the map\'s two envelopes: a quota cause is said ALONE (no « grille non lue ( », no « injoignable ( »), a real failure keeps its envelope — one rule, wx.said')
    src = (ROOT / 'modules/atmosphere/module.js').read_text(encoding='utf-8') + (ROOT / 'modules/atmosphere/wx.js').read_text(encoding='utf-8')
    c.ok('spentToday' not in src and 'daySpent' not in src, '', 'the screen no longer reads the UTC day count')
