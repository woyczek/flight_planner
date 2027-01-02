"""Area C - sheet primitive (PLAN.md section C; frame/INTEGRATION.md 11, frame/lib/test/sheet.html).

Rules covered
  * the frame's own bench passes both at 390 and 1280 (C1);
  * default height: 30 % of the view with a 170 px floor on a phone (user decision of 24 Oct), 35 % on a screen (C2, C3);
  * three positions by drag, `aria-expanded` follows, map + panel = view (C4);
  * the grip row is the title ("Profil..."), without state wording, no second title row, no segmented control (C5);
  * a content has a close button which restores the profile title (C6).

Cases: C1 C2 C3 C4 C5 C6.  Maps and atmosphere are the two users of the primitive; both run with a flight seeded.
"""
from lib import MAP_JS, Fail, Skip, case, tx

FIXED = ('maps', 'atmosphere')
PROFILE = {'maps': ('modules/maps/texts.js', 'ttlProfile'), 'atmosphere': ('modules/atmosphere/texts.js', 'profileTitle')}
STATE_WORDS = ('non chargée', 'non chargé', 'not loaded', 'chargement', 'loading', 'nicht geladen', 'lädt', 'no cargad', 'cargando')


def profile_word(m, lang):
    path, key = PROFILE[m]
    return tx(path, key, lang)


def view_height(c):
    """The height a fixed module may fill, from the real boxes: the window less the header and the bar (phone)."""
    head = c.box('.f-head')
    bar = c.box('#fTabs')
    return c.height - (head['h'] if head['shown'] else 0) - (bar['h'] if bar and bar['shown'] else 0)


@case('C1', 'Bench', 'C', tags=('sheet',), designs=('standard',), rule='frame/INTEGRATION 11; the bench reported 76/76 at both widths')
def c1(c):
    c.page.goto(f'{c.base}/frame/lib/test/sheet.html', wait_until='load')
    try:
        c.page.wait_for_function('window.__sheetBench && window.__sheetBench.done', timeout=30000)
    except Exception:
        raise Fail('the bench never reported done (window.__sheetBench.done)', 'a finished bench', 'frame/lib/test/sheet.html') from None
    r = c.js('({ pass: window.__sheetBench.pass, fail: window.__sheetBench.fail, rows: window.__sheetBench.rows })')
    # rangées { name, ok, detail } du banc : chaque échec nommé, avec ce qu'il a mesuré
    bad = [f"{x.get('name')} ({x.get('detail') or '-'})" for x in (r['rows'] or []) if isinstance(x, dict) and not x.get('ok')][:5]
    c.ok(r['fail'] == 0 and r['pass'] > 0, f"{r['pass']} passed, {r['fail']} failed. First failures: {bad}", 'every assertion of the bench passes')


@case('C2', 'Default height on a phone', 'C', tags=('sheet',), screens=False, rule='user decision of 24 Oct (30 % on a phone)')
def c2(c):
    for m in FIXED:
        c.open(m, flight=True)
        view = view_height(c)
        want = max(0.30 * view, 170)
        panel = c.box('.f-sheet-panel')
        c.eq(c.attr(f'[data-module="{m}"]', 'data-sheet'), 'default', 'the sheet starts at its default position', what=f'#{m} data-sheet')
        c.eq(round(panel['h'], 1), round(want, 1), f'max(30 % of the view {view:.0f} px, 170 px)', tol=2, what=f'#{m} sheet height')


@case('C3', 'Default height on a screen', 'C', phone=False, tags=('sheet',), rule='frame/INTEGRATION 11 (35 % from 761 px)')
def c3(c):
    for m in FIXED:
        c.open(m, flight=True)
        view = view_height(c)
        panel, root = c.box('.f-sheet-panel'), c.box(f'[data-module="{m}"]')
        if panel['w'] < root['w'] * 0.9:
            # the sheet is a side column at this width: the plan asks to assert that layout instead, and say so
            c.ok(panel['h'] >= root['h'] * 0.9, f'#{m}: side column {panel["w"]:.0f}x{panel["h"]:.0f} in a {root["w"]:.0f}x{root["h"]:.0f} root',
                 'a side column as tall as the view')
            continue
        c.eq(round(panel['h'], 1), round(max(0.35 * view, 170), 1), f'max(35 % of the view {view:.0f} px, 170 px)', tol=2, what=f'#{m} sheet height')


@case('C4', 'Three positions', 'C', tags=('sheet',), screens=False, rule='frame/INTEGRATION 11')
def c4(c):
    for m in FIXED:
        if m == 'atmosphere':
            # a drawing in the sheet (the demonstration's cut): the height rule of a drawing, as the Map's profile
            c.open('atmosphere?donnees=demo', flight=True)
            c.until("!!document.querySelector('[data-module=\"atmosphere\"] [data-at=dbody] svg')", timeout=12000, what='the cut is drawn')
        else:
            c.open(m, flight=True)
        view = view_height(c)
        grip = f'[data-module="{m}"] .f-sheet-grip'
        default = c.box('.f-sheet-panel')['h']
        head0 = c.box(f'[data-module="{m}"] .f-sheet-head')['h']   # bare at the default position over a drawing, full when expanded
        c.drag(grip, -420)
        c.settle()
        up = c.box('.f-sheet-panel')['h']
        # the sheet is at most half the view, its drawing filling it (modules/maps SPEC § 7.1, sixth reading of 31 Oct; the Weather after it)
        want, rule = view / 2, f'expanded = half the view {view:.0f} px'
        notes = c.box(f'[data-module="{m}"] .mp-notes') if m == 'maps' else None
        if notes and notes['h'] > 0:
            # an expectation CHANGED ON PURPOSE (the ergonomist, 24 and 29 Dec 2026, « Notes de la Carte »): the Map's expanded sheet is its default one plus what the
            # full head adds to the bare one plus the box of its notes (301 px instead of 365 at 390), never above half the view: the profile keeps its height, the notes under it
            grow = c.box(f'[data-module="{m}"] .f-sheet-head')['h'] - head0
            want, rule = min(view / 2, default + grow + notes['h']), f'expanded = default {default:.0f} + head {grow:.0f} + notes {notes["h"]:.0f} px, at most half the view {view:.0f} px'
        c.eq(round(up, 1), round(want, 1), rule, tol=2, what=f'#{m} height after dragging up')
        c.eq(c.attr(f'[data-module="{m}"]', 'data-sheet'), 'expanded', 'data-sheet follows the drag', what=f'#{m} data-sheet')
        c.eq(c.attr(grip, 'aria-expanded'), 'true', 'aria-expanded is true when not collapsed', what=f'#{m} grip aria-expanded (expanded)')
        mp = c.js(MAP_JS, m)
        c.eq(round(mp['h'] + up, 1), round(view, 1), 'map height + panel height = view height', tol=2, what=f'#{m} map {mp["h"]:.0f} + panel {up:.0f}')
        c.drag(grip, 700)
        c.settle()
        down = c.box('.f-sheet-panel')
        c.ok(down['h'] >= 44, f'#{m}: collapsed panel is {down["h"]:.0f} px high', 'head only, at least 44 px (the grip stays reachable)')
        c.le(down['h'], 60, 'the collapsed panel is the head line only', what=f'#{m} collapsed height')
        c.eq(c.attr(f'[data-module="{m}"]', 'data-sheet'), 'collapsed', 'data-sheet follows the drag', what=f'#{m} data-sheet')
        c.eq(c.attr(grip, 'aria-expanded'), 'false', 'aria-expanded is false only when collapsed', what=f'#{m} grip aria-expanded (collapsed)')
        g = c.box(grip)
        c.ok(g['shown'] and g['h'] >= 40, f'#{m}: grip box {g["w"]:.0f}x{g["h"]:.0f}', 'the grip stays visible when collapsed')
        mp = c.js(MAP_JS, m)
        c.eq(round(mp['h'] + down['h'], 1), round(view, 1), 'map height + panel height = view height', tol=2, what=f'#{m} map {mp["h"]:.0f} + panel {down["h"]:.0f}')


@case('C5', 'Grip row is the title', 'C', tags=('sheet',), screens=False, langs4=True,
      rule='V3_SPECIFICATION 7.1.6 (user: "J\'aime la proposition de volet de la part de météo")')
def c5(c):
    for m in FIXED:
        c.open(m, flight=True)
        if m == 'maps':
            # a drawing's head is bare (V3 spec 7.1.13): no title written over it, the handle says what it is; while the cut is still on its way
            # the head carries the waiting title (dataHead, `coming`), so the case waits for the bare head, the condition it checks, never for a delay
            c.until("!!document.querySelector('[data-module=\"maps\"] .f-sheet-head-bare')", timeout=12000, what='#maps the head turns bare (the cut is there)')
            c.ok(not c.shown('.f-sheet-head .f-sheet-title'), f'#{m}: a title is shown over the profile', 'the bare head carries no title')
            title = c.grip()
            c.ok(title.startswith(tx('modules/maps/texts.js', 'dataProfile', c.lang)), f'#{m} grip label {title!r}', 'starts with the name of the drawing')
        else:
            title = c.text('.f-sheet-head .f-sheet-title') or ''
            c.ok(title.startswith(profile_word(m, c.lang)), f'#{m} title {title!r}', f'starts with "{profile_word(m, c.lang)}"')
        low = title.lower()
        c.ok(not any(w in low for w in STATE_WORDS), f'#{m} title {title!r}', 'no state wording (not loaded / loading) in the title')
        c.eq(c.count('.mp-seg'), 0, 'no segmented control row', what=f'#{m} .mp-seg elements')
        extra = c.js("""() => { const p = document.querySelector('.f-sheet-panel'), out = [];
          for (const e of p.children) { if (e.classList.contains('f-sheet-head')) continue; if (!window.__t.shown(e)) continue;
            if (/^H[1-6]$/.test(e.tagName) || /(^|[-_ ])(title|ttl|heading)/.test(e.className)) out.push(e.tagName + '.' + e.className) }
          return out }""")
        c.ok(not extra, f'#{m}: a second title row in the panel: {extra}', 'the grip row is the only title')


@case('C6', 'Close returns to the profile', 'C', tags=('sheet',), screens=False, langs4=True, rule='frame/INTEGRATION 11')
def c6(c):
    for m in FIXED:
        c.open(m, flight=True)
        c.ok(not c.shown('.f-sheet-close'), f'#{m}: the close button is displayed on the profile', 'hidden on the profile')
        if m == 'maps':
            c.tap('[data-mp="layers"]')                   # Layers, on the sheet's line
        else:
            c.tap(c.mark('.f-ov-right .f-ov-btn', tx('modules/atmosphere/texts.js', 'infoTitle', c.lang)))   # Details
        c.until("window.__t.shown(document.querySelector('.f-sheet-close'))", what=f'#{m} content opens with a close button')
        c.tap('.f-sheet-close')
        c.until("!window.__t.shown(document.querySelector('.f-sheet-close'))", what=f'#{m} the close button hides again')
        if m == 'maps':
            title = c.grip()
            c.ok(title.startswith(tx('modules/maps/texts.js', 'dataProfile', c.lang)), f'#{m} grip label after closing {title!r}', 'the bare profile head is back')
        else:
            title = c.text('.f-sheet-head .f-sheet-title') or ''
            c.ok(title.startswith(profile_word(m, c.lang)), f'#{m} title after closing {title!r}', f'starts with "{profile_word(m, c.lang)}"')


@case('K3059', 'The gestures of the sheet at the two heights it will have on the Map (the default and the expanded one, whatever the gap between them): a slow drag shorter than half the gap comes back, longer goes to the other; a flick goes one step whatever the distance; the grip toggles default <-> collapsed and never reaches the expanded one',
      'C', tags=('sheet',), screens=False, rule="The ergonomist (24 Dec 2026), the sheet of the Map: expanded = default + the notes box (285 px instead of 365 on a phone, a gap of 66 px instead of 146): « ton cas de geste aux deux hauteurs (glisser, accroche à mi-chemin, coup de pouce) est une CONDITION de la pose » — the snap goes to the nearest of the three heights, the flick (0.8 px/ms) goes one step, a touch on the grip never expands. Written on the MEASURED heights, so it holds at 365 and at 285.")
def k3059(c):
    c.open('maps', flight=True)
    root, grip = '[data-module="maps"]', '[data-module="maps"] .f-sheet-grip'
    h = lambda: c.box('.f-sheet-panel')['h']
    pos = lambda: c.attr(root, 'data-sheet')
    c.drag(grip, -420)
    c.settle()
    top = h()
    c.tap(grip)        # from the expanded one a touch goes back to the default one
    c.settle()
    dflt = h()
    gap = top - dflt
    c.eq(pos(), 'default', 'a touch on the grip of the expanded sheet brings it to the default one', what='toggle from expanded')
    c.ge(gap, 40, 'the expanded height is above the default one by at least 40 px', what='gap')
    # a slow drag (20 steps of 50 ms: far under 0.8 px/ms): the release goes to the NEAREST of the heights
    c.drag(grip, -round(gap * .3))
    c.settle()
    c.eq([round(h()), pos()], [round(dflt), 'default'], 'a drag up shorter than half the gap comes back to the default height', tol=2, what='short up')
    c.drag(grip, -round(gap * .7))
    c.settle()
    c.eq([round(h()), pos()], [round(top), 'expanded'], 'a drag up longer than half the gap goes to the expanded height', tol=2, what='long up')
    c.drag(grip, round(gap * .3))
    c.settle()
    c.eq([round(h()), pos()], [round(top), 'expanded'], 'a drag down shorter than half the gap comes back to the expanded height', tol=2, what='short down')
    c.drag(grip, round(gap * .7))
    c.settle()
    c.eq([round(h()), pos()], [round(dflt), 'default'], 'a drag down longer than half the gap goes to the default height (not below)', tol=2, what='long down')
    # a flick: faster than 0.8 px/ms (40 px every 16 ms), LONG: one step whatever the distance — the distance alone would go further
    fast = dict(steps=5, step_ms=16)
    c.drag(grip, -200, **fast)
    c.settle()
    c.eq([round(h()), pos()], [round(top), 'expanded'], 'a flick up from the default height goes to the expanded one', tol=2, what='flick up')
    c.drag(grip, 260, **fast)
    c.settle()
    c.eq([round(h()), pos()], [round(dflt), 'default'], 'a long flick down from the expanded height goes ONE step: the default height, not the collapsed one the distance would give', tol=2, what='flick down from expanded')
    c.drag(grip, 260, **fast)
    c.settle()
    c.eq(pos(), 'collapsed', 'a flick down from the default height goes to the collapsed one', what='flick down from default')
    c.drag(grip, -300, **fast)
    c.settle()
    c.eq([round(h()), pos()], [round(dflt), 'default'], 'a long flick up from the collapsed height goes ONE step: the default height, not the expanded one the distance would give', tol=2, what='flick up from collapsed')
    c.tap(grip)
    c.settle()
    # the grip: collapsed <-> default, never the expanded one
    c.tap(grip)
    c.settle()
    c.eq([round(h()), pos()], [round(dflt), 'default'], 'a touch on the grip of the collapsed sheet brings it to the default height', tol=2, what='touch up')
    c.tap(grip)
    c.settle()
    c.eq(pos(), 'collapsed', 'a touch on the grip of the default sheet collapses it (never the expanded one)', what='touch down')
    c.check_errors()
