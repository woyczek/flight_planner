"""Area H - designs (PLAN.md section H; frame/design/*).

Rules covered
  * every design resolves the tokens the primitives read (H1);
  * the header name is readable over the header in day and night (H2, WCAG 4.5:1);
  * the overlay buttons are round in standard, cupertino and material, square in metro and swiss (H3);
  * the design mock-up pages load without error (H4);
  * Aqua, the design kept for computers (frame/design/aqua.css): on a computer it is offered, applied, textured and its header
    readable day and night (H5); on a phone it is neither offered nor applied, the device's choice is kept, and not one of its
    images is fetched (H6).

Cases: H1 H2 H3 H4 H5 H6 H7 H8 H9 H10 H11 H12 H13 H15 H16 (H7 / H8: the flight log, « Carnet de vol », the second design kept for computers; H9 / H10: the V2 dressing of buttons, frames and missions; H11 / H12: « Noir »; H13: the mission reader; H15 / H16: « Tactique », 01/01/2027).  Aqua is not in the five designs every case runs in (it never shows on a phone): H5 and H6 seed it.  Note on H1: the plan names `--sog-ink`; the token set of frame/design/tokens.css has no such name, the
text colour is `--sog-fg`, which is what is checked (and `--sog-ink` is not required).
"""
import re
from urllib.parse import urlparse

from lib import Fail, Skip, case, png_rgb

TOKENS = ('--sog-surface', '--sog-fg', '--sog-accent', '--sog-radius')
RADIUS = {'standard': 'round', 'cupertino': 'round', 'material': 'round', 'metro': 'square', 'swiss': 'square'}


@case('H1', 'Tokens resolved', 'H', tags=('design',), screens=False, rule='frame/design/tokens.css: a design sets every token')
def h1(c):
    c.open('fuel')
    missing = [t for t in TOKENS if not c.var(t)]
    c.ok(not missing, f'empty on :root in {c.design}: {missing}', 'every token resolves to a value')


CONTRAST_JS = """() => {
  const parse = s => { const m = /rgba?\\(([^)]+)\\)/.exec(s); if (!m) return null; const p = m[1].split(/[,\\s\\/]+/).filter(Boolean).map(Number); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 } };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4) }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b) };
  // effective background: composite the translucent layers from the element up to the body, over white
  const bg = el => { const layers = []; for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor); if (c && c.a > 0) { layers.push(c); if (c.a >= 1) break } }
    let base = { r: 255, g: 255, b: 255 }; for (const c of layers.reverse()) base = { r: c.r * c.a + base.r * (1 - c.a), g: c.g * c.a + base.g * (1 - c.a), b: c.b * c.a + base.b * (1 - c.a) }; return base };
  const name = document.getElementById('fName'), fg = parse(getComputedStyle(name).color), b = bg(name);
  const L1 = lum({ r: fg.r, g: fg.g, b: fg.b }), L2 = lum(b), hi = Math.max(L1, L2), lo = Math.min(L1, L2);
  return { ratio: (hi + 0.05) / (lo + 0.05), fg: getComputedStyle(name).color, bg: `rgb(${Math.round(b.r)}, ${Math.round(b.g)}, ${Math.round(b.b)})`, tone: document.documentElement.dataset.tone || '' } }"""


@case('H2', 'Contrast of header text', 'H', tags=('design',), screens=False, rule='frame/design DECISIONS contrasts (WCAG AA 4.5:1)')
def h2(c):
    for tone in ('day', 'night'):
        c.open('fuel', tone=tone)
        r = c.js(CONTRAST_JS)
        c.ge(round(r['ratio'], 2), 4.5, f'header name {r["fg"]} over {r["bg"]}', what=f'{c.design} {tone}: contrast ratio')


def radius_px(v, w, h):
    """A computed border-radius (`0px`, `22px`, `50%`, `min(50%, 132px)`) in px for a w x h box."""
    v = v.strip().split(' ')[0] if not v.startswith('min(') else v.strip()
    if v.startswith('min('):
        return min(radius_px(a, w, h) for a in v[4:-1].split(','))
    return float(v[:-1]) / 100 * min(w, h) if v.endswith('%') else float(v.replace('px', ''))


@case('H3', 'Overlay button shape', 'H', tags=('design', 'overlay'), screens=False, rule='frame lot, judgement call 3 (round buttons, square in metro and swiss)')
def h3(c):
    c.open('maps', flight=True)
    r = c.js("""() => { const b = [...document.querySelectorAll('.f-ov-btn')].find(b => window.__t.shown(b)); const cs = getComputedStyle(b), r = b.getBoundingClientRect();
        return { v: cs.borderTopLeftRadius, w: r.width, h: r.height } }""")
    v = r['v']
    px = radius_px(v, r['w'], r['h'])
    if RADIUS[c.design] == 'round':
        c.ge(round(px, 1), 22, f'{c.design}: border-radius {v}', what='overlay button radius in px')
    else:
        c.eq(round(px, 1), 0, f'{c.design} has square overlay buttons', what=f'border-radius {v}')


@case('H4', 'Demo pages', 'H', tags=('design',), designs=('standard',), rule='design mock-up pages')
def h4(c):
    import glob
    from lib import ROOT
    pages = sorted(p.name for p in (ROOT / 'frame' / 'design').glob('demo_*.html'))
    if not pages:
        raise Skip('no frame/design/demo_*.html page in this tree')
    for p in pages:
        c.errors.clear()
        c.page.goto(f'{c.base}/frame/design/{p}', wait_until='load')
        c.wait(800)
        c.ok(c.js('document.body && document.body.innerText.length > 50'), f'{p} is empty at {c.width}', 'the mock-up page draws')
        c.check_errors()


AQUA = [['device/design.json', {'design': 'aqua', 'tone': 'day'}, 'cache']]
OFFERED_JS = """() => !!document.querySelector('[data-design-pick="aqua"]')"""      # the Design card of Settings


PAGE_TEXT_JS = """() => {
  // text of the view that is not inside a card, a bar or a list (it sits on the page, so on the panel): the first two shown
  const inBox = e => e.closest('.f-card, .f-bar, .f-tiles, .f-list, .f-callout, .f-sheet, button, details');
  const els = [...document.querySelectorAll('#fView :is(h1, h2, p)')].filter(e => window.__t.shown(e) && !inBox(e) && e.textContent.trim()).slice(0, 2);
  return els.map(e => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    e.dataset.h5 = '1'; return { x: r.left, y: r.top, w: Math.min(r.width, 400), h: r.height, fg: cs.color, tag: e.tagName } }) }"""


def _lum(c):
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (x / 255 for x in c[:3])
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def panel_contrast(c, js=None, arg=None):
    """Worst contrast between the page text (not in a card) and the pixels behind it: the text is made transparent, its
    boxes are shot and every 4th pixel compared with the text colour.  Returns (ratio, description).  `js` / `arg`: another
    picker of texts (BOX_TEXT_JS: the texts inside an element)."""
    import re as _re
    texts = c.js(js or PAGE_TEXT_JS, arg) if arg is not None else c.js(js or PAGE_TEXT_JS)
    if not texts:
        raise Skip('no text on the page outside the cards')
    c.js("() => document.querySelectorAll('[data-h5]').forEach(e => e.style.color = 'transparent')")
    data = c.page.screenshot(scale='css')
    c.js("() => document.querySelectorAll('[data-h5]').forEach(e => e.style.color = '')")
    worst, what = 99, ''
    for t in texts:
        fg = tuple(int(v) for v in _re.findall(r'[\d.]+', t['fg'])[:3])
        pts = [(int(t['x'] + i), int(t['y'] + j)) for i in range(0, int(t['w']), 4) for j in range(0, int(t['h']), 4)]
        for px in png_rgb(data, pts):
            a, b = sorted((_lum(fg), _lum(px)))
            r = (b + 0.05) / (a + 0.05)
            if r < worst:
                worst, what = r, f'{t["tag"]} {t["fg"]} over rgb{px}'
    return round(worst, 2), what


def aqua_requests(c):
    """Starts recording the requests for Aqua's images (frame/design/aqua/); returns the list it fills."""
    seen = []
    c.page.on('request', lambda r: seen.append(urlparse(r.url).path) if '/frame/design/aqua/' in r.url else None)
    return seen


@case('H5', 'Aqua on a computer', 'H', tags=('design', 'aqua'), phone=False, rule='frame/design/SPEC.md § 3 (aqua: computers only)')
def h5(c):
    seen = aqua_requests(c)
    for tone in ('day', 'night'):
        c.open('fuel', docs=[['device/design.json', {'design': 'aqua', 'tone': tone}, 'cache']])
        h = c.js("() => ({ design: document.documentElement.dataset.design, desk: document.documentElement.classList.contains('f-desk') })")
        c.ok(h['desk'], f'html.f-desk absent at {c.width} with a mouse', 'the frame marks a computer (INTEGRATION § 9.1)')
        c.eq(h['design'], 'aqua', what=f'design applied on a computer ({tone})')
        r = c.js(CONTRAST_JS)
        c.ge(round(r['ratio'], 2), 4.5, f'header name {r["fg"]} over {r["bg"]}', what=f'aqua {tone}: contrast ratio')
    c.ok(any(p.endswith('/brushed.webp') for p in seen), f'requests: {seen}', 'the brushed metal of the header and rail is drawn')
    # text set on the page itself (not in a card) over the module's panel: worst pixel behind it, day and night
    for target, tone in (('fuel', 'day'), ('fuel', 'night'), ('settings', 'day'), ('settings', 'night')):
        c.open(target, docs=[['device/design.json', {'design': 'aqua', 'tone': tone}, 'cache']])
        c.ok(any(f'/aqua/{tone}/{target}.webp' in p for p in seen), f'requests: {seen[-4:]}', f'the {target} panel ({tone}) is drawn')
        ratio, what = panel_contrast(c)
        c.ge(ratio, 4.5, f'{target} {tone}: {what}', what='contrast of page text over the panel (worst pixel)')
    c.open('settings', docs=AQUA)
    c.ok(c.js(OFFERED_JS), 'no "Aqua" in the Design card', 'Aqua offered on a computer')


@case('H6', 'Aqua kept off a phone', 'H', tags=('design', 'aqua'), screens=False, designs=('standard',),
      rule='frame/design/SPEC.md § 3 (aqua: nothing skeuomorphic on a phone)')
def h6(c):
    seen = aqua_requests(c)
    c.open('settings', docs=AQUA)
    h = c.js("() => ({ design: document.documentElement.dataset.design, desk: document.documentElement.classList.contains('f-desk'),"
             " mirror: localStorage.getItem('sogFrame:design') })")
    c.ok(not h['desk'], 'html.f-desk on a phone', 'no f-desk at 390 with touch')
    c.eq(h['design'], 'standard', what='design applied on a phone with aqua chosen')
    c.ok('"aqua"' in (h['mirror'] or ''), f'mirror {h["mirror"]}', "the device's choice (aqua) is kept")
    c.ok(not c.js(OFFERED_JS), '"Aqua" offered in the Design card', 'Aqua not offered on a phone')
    c.go('fuel')
    c.wait(6000)                                  # late loads (the help, the precache) included
    c.eq(seen, [], what='requests for frame/design/aqua/ on a phone')



FLIGHTLOG = [['device/design.json', {'design': 'flightlog', 'tone': 'day'}, 'cache']]
FL_OFFERED_JS = """() => !!document.querySelector('[data-design-pick="flightlog"]')"""


def flightlog_requests(c):
    """Starts recording the requests for the flight log's images (frame/design/flightlog/); returns the list it fills."""
    seen = []
    c.page.on('request', lambda r: seen.append(urlparse(r.url).path) if '/frame/design/flightlog/' in r.url else None)
    return seen


@case('H7', 'Flight log (Carnet de vol) on a computer', 'H', tags=('design', 'flightlog'), phone=False,
      rule='frame/design/SPEC.md § 3 (flightlog: computers only, like aqua)')
def h7(c):
    seen = flightlog_requests(c)
    for tone in ('day', 'night'):
        c.open('fuel', docs=[['device/design.json', {'design': 'flightlog', 'tone': tone}, 'cache']])
        h = c.js("() => ({ design: document.documentElement.dataset.design, desk: document.documentElement.classList.contains('f-desk') })")
        c.ok(h['desk'], f'html.f-desk absent at {c.width} with a mouse', 'the frame marks a computer (INTEGRATION § 9.1)')
        c.eq(h['design'], 'flightlog', what=f'design applied on a computer ({tone})')
        r = c.js(CONTRAST_JS)
        c.ge(round(r['ratio'], 2), 4.5, f'header name {r["fg"]} over {r["bg"]}', what=f'flightlog {tone}: contrast ratio')
    c.ok(any(p.endswith('/brushed.webp') for p in seen), f'requests: {seen}', 'the brushed aluminium of the header and rail is drawn')
    c.ok(any(p.endswith('/parchment.webp') for p in seen), f'requests: {seen}', 'the parchment of the page is drawn')
    for target, tone in (('fuel', 'day'), ('fuel', 'night'), ('settings', 'day'), ('settings', 'night')):
        c.open(target, docs=[['device/design.json', {'design': 'flightlog', 'tone': tone}, 'cache']])
        c.ok(any(f'/flightlog/{tone}/{target}.webp' in p for p in seen), f'requests: {seen[-4:]}', f'the {target} panel ({tone}) is drawn')
        ratio, what = panel_contrast(c)
        c.ge(ratio, 4.5, f'{target} {tone}: {what}', what='contrast of page text over the panel (worst pixel)')
    c.open('settings', docs=FLIGHTLOG)
    c.ok(c.js(FL_OFFERED_JS), 'no "Carnet de vol" in the Design card', 'the flight log offered on a computer')


@case('H8', 'Flight log (Carnet de vol) kept off a phone', 'H', tags=('design', 'flightlog'), screens=False, designs=('standard',),
      rule='frame/design/SPEC.md § 3 (flightlog: nothing skeuomorphic on a phone)')
def h8(c):
    seen = flightlog_requests(c)
    c.open('settings', docs=FLIGHTLOG)
    h = c.js("() => ({ design: document.documentElement.dataset.design, desk: document.documentElement.classList.contains('f-desk'),"
             " mirror: localStorage.getItem('sogFrame:design') })")
    c.ok(not h['desk'], 'html.f-desk on a phone', 'no f-desk at 390 with touch')
    c.eq(h['design'], 'standard', what='design applied on a phone with flightlog chosen')
    c.ok('"flightlog"' in (h['mirror'] or ''), f'mirror {h["mirror"]}', "the device's choice (flightlog) is kept")
    c.ok(not c.js(FL_OFFERED_JS), '"Carnet de vol" offered in the Design card', 'the flight log not offered on a phone')
    c.go('fuel')
    c.wait(6000)
    c.eq(seen, [], what='requests for frame/design/flightlog/ on a phone')


_FORM_JS = """() => { const h = document.documentElement, nav = document.querySelector('.f-nav');
  return { w: innerWidth, desk: h.classList.contains('f-desk'), land: h.classList.contains('f-land'), design: h.dataset.design || '',
           rail: !!nav && getComputedStyle(nav).display !== 'none' } }"""


@case('A42', 'One criterion for the layout and the computer\u2019s design: Aqua exactly on the rail with labels', 'A', tags=('design', 'aqua'), phone=False,
      designs=('standard',), night=False,
      rule='user 30 Oct (widening a window: phone → Aqua → icon rail without texture → Aqua): html.f-desk ⇔ the computer\u2019s layout (rail with labels) ⇔ Aqua; never on the icon rail nor on the bottom bar')
def a42(c):
    seen = []
    for w, h in ((390, 844), (800, 600), (1280, 800)):            # a phone-sized window, a computer window wider than high, a screen
        c.page.set_viewport_size({'width': w, 'height': h})
        c.open('fuel', docs=[['device/design.json', {'design': 'aqua', 'tone': 'day'}, 'cache']])
        seen.append(c.js(_FORM_JS))
    c.eq([(s['w'], s['rail'], s['desk'], s['design']) for s in seen],
         [(390, False, False, 'standard'), (800, True, True, 'aqua'), (1280, True, True, 'aqua')],
         'with a mouse: the bottom bar and standard at 390; the rail with labels and Aqua at 800 (wider than high) and 1280', what='forms')
    # the user's gesture: one page, the window widened step by step — at each width, Aqua exactly with the rail with labels
    c.page.set_viewport_size({'width': 700, 'height': 640})
    c.open('fuel', docs=[['device/design.json', {'design': 'aqua', 'tone': 'day'}, 'cache']])
    steps = []
    for w in range(700, 1301, 60):
        c.page.set_viewport_size({'width': w, 'height': 640})
        c.until(f"() => innerWidth === {w} && document.documentElement.classList.contains('f-desk') === (innerWidth > 760)",
                 what=f'the frame follows the width {w}')
        steps.append(c.js(_FORM_JS))
    bad = [s for s in steps if s['rail'] != s['desk'] or (s['design'] == 'aqua') != s['rail'] or s['land']]
    c.eq(bad, [], 'widening a computer window: never the icon rail, Aqua exactly with the rail with labels', what='states that disagree')


# ---- the V2 dressing of the computer designs (the user, 1 Jan 2027: « découpage boutons, habillage des cadres » ; SPEC.md § 3)
DRESS_JS = """() => {
  const cs = (s) => { const e = document.querySelector(s); return e ? getComputedStyle(e) : null };
  const card = cs('.f-card:not(.f-float)'), title = cs('.f-card > h2:not(.f-sr)'), tabs = cs('.f-tabs');
  return { stitch: !!card && card.backgroundImage.includes('repeating-linear-gradient'), outline: card && card.outlineStyle, title: title && title.backgroundImage.includes('gradient'),
           tabs: tabs && tabs.backgroundImage.includes('gradient'), tabsPad: tabs && tabs.paddingTop } }"""


@case('H9', 'Aqua and the flight log dress buttons, frames and the missions screens (computer)', 'H', tags=('design', 'aqua', 'flightlog'), phone=False,
      rule='frame/design/SPEC.md § 3 (the user, 1 Jan 2027: the V2 dressing back on computers, same DOM, same functions); standard unchanged')
def h9(c):
    # standard first: none of the dressing (the tokens are absent, the rules of primitives.css draw nothing)
    c.open('fuel')
    d = c.js(DRESS_JS)
    c.eq([d['stitch'], d['title'], d['tabs'], d['tabsPad'] in (None, '0px')], [False, False, False, True], what=f'standard: no dressing {d}')
    for design, stitched in (('flightlog', True), ('aqua', False)):
        seen = []
        c.page.on('request', lambda r, seen=seen, design=design: seen.append(urlparse(r.url).path) if f'/frame/design/{design}/' in r.url else None)
        for tone in ('day', 'night'):
            docs = [['device/design.json', {'design': design, 'tone': tone}, 'cache']]
            c.open('fuel', docs=docs)
            d = c.js(DRESS_JS)
            c.eq([d['stitch'], d['outline'], d['title'], d['tabs'], d['tabsPad']], [stitched, 'none', True, True, '4px'], what=f'{design} {tone}: card stitch (in its background, never an outline), title rule, tabs rail {d}')
            for target in ('missions', 'cpco'):
                c.open(target, app='company', wait=False, docs=docs)
                c.until(f"() => document.documentElement.dataset.landmark === '{target}'", timeout=15000, what=f'{target} shown')
                c.wait(1500)
                c.ok(any(f'/{design}/{tone}/{target}.webp' in p for p in seen), f'requests: {seen[-4:]}', f'{design}: the {target} panel ({tone}) is drawn')
                ratio, what = panel_contrast(c)
                c.ge(ratio, 4.5, f'{design} {target} {tone}: {what}', what='contrast of page text over the panel (worst pixel)')


@case('H10', 'The missions dressing kept off a phone', 'H', tags=('design', 'aqua', 'flightlog'), screens=False, designs=('standard',),
      rule='frame/design/SPEC.md § 3 (nothing skeuomorphic on a phone: not one image byte)')
def h10(c):
    seen = []
    c.page.on('request', lambda r: seen.append(urlparse(r.url).path) if re.search(r'/frame/design/(aqua|flightlog)/', r.url) else None)
    for design in ('aqua', 'flightlog'):
        for target in ('missions', 'cpco'):
            c.open(target, app='company', wait=False, docs=[['device/design.json', {'design': design, 'tone': 'day'}, 'cache']])
            c.until(f"() => document.documentElement.dataset.landmark === '{target}'", timeout=15000, what=f'{target} shown')
            c.until("() => !!document.documentElement.dataset.design", timeout=10000, what='a design applied')
            c.eq(c.js("() => document.documentElement.dataset.design"), 'standard', what=f'{design} chosen, {target} on a phone: standard applied')
    c.wait(4000)
    c.eq(seen, [], what='requests for frame/design/aqua/ or flightlog/ on a phone')


# ---- « Noir » (black): the V2 « outil sombre » palette as a design of its own, computers only (the user, 1 Jan 2027: « style noir
# (pas nuit) du plus bel effet pour toute la partie missions » ; the ergonomist: key `black`, offered to the whole suite)
BLACK_JS = """() => { const s = getComputedStyle(document.documentElement), v = (n) => s.getPropertyValue(n).trim();
  return { design: document.documentElement.dataset.design, desk: document.documentElement.classList.contains('f-desk'),
           accent: v('--sog-accent'), fg: v('--sog-fg'), surface: v('--sog-surface'), scheme: s.colorScheme } }"""


@case('H11', 'Black (« Noir ») on a computer: dark by nature, its night another state', 'H', tags=('design', 'black'), phone=False,
      rule='frame/design/SPEC.md § 3 (black: computers only; night visibly another state, text ≥ 4.5:1)')
def h11(c):
    seen = []
    c.page.on('request', lambda r: seen.append(urlparse(r.url).path) if '/frame/design/' in r.url and r.url.endswith(('.webp', '.png', '.jpg')) else None)
    got = {}
    for tone in ('day', 'night'):
        for target in ('fuel', 'missions'):
            kw = {'app': 'company', 'wait': False} if target == 'missions' else {}
            c.open(target, docs=[['device/design.json', {'design': 'black', 'tone': tone}, 'cache']], **kw)
            c.until(f"() => document.documentElement.dataset.landmark === '{target}'", timeout=15000, what=f'{target} shown')
            c.until("() => document.documentElement.dataset.design === 'black'", timeout=10000, what='black applied')
            b = c.js(BLACK_JS)
            c.eq([b['design'], b['desk'], b['scheme']], ['black', True, 'dark'], what=f'black {tone} on {target}: applied, dark')
            r = c.js(CONTRAST_JS)
            c.ge(round(r['ratio'], 2), 4.5, f'header name {r["fg"]} over {r["bg"]}', what=f'black {tone}: header contrast')
            got[tone] = b
    c.ok(got['day']['accent'] != got['night']['accent'] and got['day']['fg'] != got['night']['fg'], str(got),
         'the night of black is another state: another accent and another ink than its day')
    c.eq(seen, [], what='images requested by black (none: tokens only)')
    c.open('settings', docs=[['device/design.json', {'design': 'black', 'tone': 'day'}, 'cache']])
    c.ok(c.js("() => !!document.querySelector('[data-design-pick=\"black\"]')"), 'no « Noir » in the Design card', 'black offered on a computer')


@case('H12', 'Black (« Noir ») kept off a phone', 'H', tags=('design', 'black'), screens=False, designs=('standard',),
      rule='frame/design/SPEC.md § 3 (black: computers only; the choice is kept, standard applied)')
def h12(c):
    c.open('settings', docs=[['device/design.json', {'design': 'black', 'tone': 'day'}, 'cache']])
    c.until("() => !!document.documentElement.dataset.design", timeout=10000, what='a design applied')  # never read before it is set (H11's race)
    h = c.js("() => ({ design: document.documentElement.dataset.design, desk: document.documentElement.classList.contains('f-desk'),"
             " mirror: localStorage.getItem('sogFrame:design') })")
    c.ok(not h['desk'], 'html.f-desk on a phone', 'no f-desk at 390 with touch')
    c.eq(h['design'], 'standard', what='design applied on a phone with black chosen')
    c.ok('"black"' in (h['mirror'] or ''), f'mirror {h["mirror"]}', "the device's choice (black) is kept")
    c.ok(not c.js("() => !!document.querySelector('[data-design-pick=\"black\"]')"), '« Noir » offered in the Design card', 'black not offered on a phone')


# ---- « Tactique »: the V2 navy and cyan design, computers only (the user, 1 Jan 2027: his « style noir » for the missions);
# dark by nature, titles alone in Orbitron, no image
TACTIQUE_JS = """() => { const f = (s) => [...document.querySelectorAll(s)].filter(e => !e.classList.contains('f-sr') && e.getClientRects().length)
    .map(e => { const c = getComputedStyle(e); return [c.fontFamily, c.textTransform] });
  return { cards: f('.f-view .f-card > h2'), pages: f('.f-view h1'), body: getComputedStyle(document.body).fontFamily } }"""


@case('H15', 'Tactique on a computer: dark by nature, its night another state, titles alone in Orbitron', 'H', tags=('design', 'tactique'),
      phone=False, rule='frame/design/SPEC.md § 3 (tactique: computers only; night visibly another state, text ≥ 4.5:1; Orbitron on titles only)')
def h15(c):
    seen, fonts = [], []
    c.page.on('request', lambda r: seen.append(urlparse(r.url).path) if re.search(r'/frame/design/.*\.(webp|png|jpg)$', urlparse(r.url).path) else None)
    c.page.on('request', lambda r: fonts.append(urlparse(r.url).path) if 'orbitron' in r.url else None)
    for target in ('fuel', 'missions'):  # standard first: a font already read would not be requested a second time
        kw = {'app': 'company', 'wait': False} if target == 'missions' else {}
        c.open(target, docs=[['device/design.json', {'design': 'standard', 'tone': 'day'}, 'cache']], **kw)
        c.until(f"() => document.documentElement.dataset.landmark === '{target}'", timeout=15000, what=f'{target} shown')
        c.wait(1000)
    c.eq(fonts, [], what='Orbitron requested by the standard design')
    del seen[:]
    got = {}
    for tone in ('day', 'night'):
        for target in ('fuel', 'missions'):
            kw = {'app': 'company', 'wait': False} if target == 'missions' else {}
            c.open(target, docs=[['device/design.json', {'design': 'tactique', 'tone': tone}, 'cache']], **kw)
            c.until(f"() => document.documentElement.dataset.landmark === '{target}'", timeout=15000, what=f'{target} shown')
            c.until("() => document.documentElement.dataset.design === 'tactique'", timeout=10000, what='tactique applied')
            b = c.js(BLACK_JS)
            c.eq([b['design'], b['desk'], b['scheme']], ['tactique', True, 'dark'], what=f'tactique {tone} on {target}: applied, dark')
            r = c.js(CONTRAST_JS)
            c.ge(round(r['ratio'], 2), 4.5, f'header name {r["fg"]} over {r["bg"]}', what=f'tactique {tone}: header contrast')
            wanted = '.f-view .f-card > h2' if target == 'fuel' else '.f-view h1'
            c.until(f"() => !!document.querySelector('{wanted}')", timeout=15000, what=f'{target}: a title drawn')
            t = c.js(TACTIQUE_JS)
            titles = t['cards'] + t['pages']
            c.ok(titles and all('SOG Orbitron' in f and case_ == 'uppercase' for f, case_ in titles), str(titles),
                 'every card and page title in SOG Orbitron, uppercase', f'tactique {tone} on {target}: titles')
            c.ok('Orbitron' not in t['body'], t['body'], 'the body text is not in Orbitron', f'tactique {tone} on {target}: body')
            got[tone] = b
    c.ok(got['day']['accent'] != got['night']['accent'] and got['day']['fg'] != got['night']['fg'], str(got),
         'the night of tactique is another state: another accent and another ink than its day')
    c.eq(seen, [], what='images requested by tactique (none: tokens, gradients and a font)')
    c.ok(any(p.endswith('/shared/fonts/orbitron-latin-wght.woff2') for p in fonts), str(fonts), 'the Orbitron font requested')
    c.open('settings', docs=[['device/design.json', {'design': 'tactique', 'tone': 'day'}, 'cache']])
    c.ok(c.js("() => !!document.querySelector('[data-design-pick=\"tactique\"]')"), 'no « Tactique » in the Design card', 'tactique offered on a computer')


@case('H16', 'Tactique kept off a phone', 'H', tags=('design', 'tactique'), screens=False, designs=('standard',),
      rule='frame/design/SPEC.md § 3 (tactique: computers only; the choice is kept, standard applied)')
def h16(c):
    c.open('settings', docs=[['device/design.json', {'design': 'tactique', 'tone': 'day'}, 'cache']])
    c.until("() => !!document.documentElement.dataset.design", timeout=10000, what='a design applied')  # never read before it is set (H11's race)
    h = c.js("() => ({ design: document.documentElement.dataset.design, desk: document.documentElement.classList.contains('f-desk'),"
             " mirror: localStorage.getItem('sogFrame:design') })")
    c.ok(not h['desk'], 'html.f-desk on a phone', 'no f-desk at 390 with touch')
    c.eq(h['design'], 'standard', what='design applied on a phone with tactique chosen')
    c.ok('"tactique"' in (h['mirror'] or ''), f'mirror {h["mirror"]}', "the device's choice (tactique) is kept")
    c.ok(not c.js("() => !!document.querySelector('[data-design-pick=\"tactique\"]')"), '« Tactique » offered in the Design card', 'tactique not offered on a phone')


# ---- the missions dressing (the user, 1 Jan 2027: « habillage des missions elles mêmes », « habillage du registre ») : the
# envelope of the reader in its image, the pages in paper by day; texts measured over their real pixels
BOX_TEXT_JS = """(sel) => {
  const els = [...document.querySelectorAll(sel)].flatMap(b => [...b.querySelectorAll('h3, p, dt, dd, b, .rd-kick, .rd-lab')])
    .filter(e => window.__t.shown(e) && e.textContent.trim() && !e.querySelector('p, dt, dd, b')).slice(0, 8);
  return els.map(e => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    e.dataset.h5 = '1'; return { x: r.left, y: r.top, w: Math.min(r.width, 400), h: r.height, fg: cs.color, tag: e.tagName } }) }"""


@case('H13', 'Aqua and the flight log dress the mission reader: the envelope in its image, the pages in paper by day', 'H',
      tags=('design', 'aqua', 'flightlog', 'missions'), phone=False,
      rule='frame/design/SPEC.md § 3 (the missions dressing: backgrounds only, same DOM and gestures; text ≥ 4.5:1 over its real pixels)')
def h13(c):
    import datetime
    import json
    from cases.missions import M, _DW_CLEAR, _TEXTS_JS, _DW_SECRET_REGISTRY, _DW_READ
    at = lambda m: (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=m)).strftime('%Y-%m-%dT%H:%M:%SZ')
    RD = f'{M} [data-reader]'
    seen = []
    c.page.on('request', lambda r: seen.append(urlparse(r.url).path) if re.search(r'/frame/design/(aqua|flightlog)/', r.url) else None)
    for design in ('flightlog', 'aqua'):
        for tone in ('day', 'night'):
            idx = {'updatedAt': at(0), 'assignments': [
                {'mission': 'X-905A', 'title': 'Recherche cachée', 'pilot': 'ABC', 'callsign': 'TEST31', 'takeoff': at(20), 'status': 'affectée', 'role': 'mission'}]}
            c.page.goto(c.base + '/frame/manifest.webmanifest')
            c.js(_DW_CLEAR)
            c.js(_TEXTS_JS, [['missions/mission_registry.yaml', _DW_SECRET_REGISTRY],
                             ['missions/X_TIR/X-905A/missionX-905A.yaml', _DW_READ % ('X-905A', 'Recherche cachée')],
                             ['missions/affectations.json', json.dumps(idx)]])
            c.open('missions', wait=False, app='company', docs=[['device/design.json', {'design': design, 'tone': tone}, 'cache']])
            c.until(f"!!document.querySelector('{M} [data-list] [data-id=\"X-905A\"]')", timeout=20000, what='the list')
            c.until(f"() => document.documentElement.dataset.design === '{design}'", timeout=10000, what=f'{design} applied')
            c.tap(f'{M} [data-list] [data-id="X-905A"]')
            c.until(f"!!document.querySelector('{M} .ms-actions [data-rd-read]')", timeout=10000, what='« Lire la mission »')
            c.tap(f'{M} [data-rd-read]')
            c.until(f"!!document.querySelector('{RD} [data-rd-env]')", timeout=6000, what='the envelope')
            c.wait(800)
            e = c.js(f"""() => {{ const env = document.querySelector('{RD} .rd-env'), seal = document.querySelector('{RD} .rd-seal');
              return {{ img: getComputedStyle(env).backgroundImage, seal: seal ? getComputedStyle(seal).visibility : null }} }}""")
            c.ok('pli-sealed.webp' in e['img'] and e['seal'] in (None, 'hidden'), str(e), f'{design} {tone}: the sealed envelope is the image, the drawn seal hidden')
            ratio, what = panel_contrast(c, BOX_TEXT_JS, f'{RD} .rd-envwrap')
            c.ge(ratio, 4.5, f'{design} {tone} envelope: {what}', what='contrast of the envelope label over its real pixels')
            c.tap(f'{RD} [data-rd-open]')
            c.until(f"!!document.querySelector('{RD} [data-rd-pages]')", timeout=6000, what='the reader')
            c.wait(800)
            img = c.js(f"() => getComputedStyle(document.querySelector('{RD} .rd-page')).backgroundImage")
            c.eq('mission-page.webp' in img, tone == 'day', f'{design} {tone}: the page in paper by day only, the surface of the design at night ({img[:80]})')
            ratio, what = panel_contrast(c, BOX_TEXT_JS, f'{RD} .rd-page')
            c.ge(ratio, 4.5, f'{design} {tone} page: {what}', what='contrast of the page text over its real pixels')


FRAME_JS = """() => {
  const cs = (s) => { const e = document.querySelector(s); return e ? getComputedStyle(e) : null };
  const view = cs('.f-view'), card = cs('.f-view .f-card:not(.f-float)'), title = cs('.f-view .f-card > h2:not(.f-sr)'), nav = cs('.f-nav');
  return { view: view.borderImageSource, viewW: view.borderLeftWidth, card: card && card.borderImageSource, cardW: card && card.borderLeftWidth,
           plate: title && title.backgroundImage, caps: title && title.textTransform, nav: nav.color } }"""

PLATE_JS = """() => [...document.querySelectorAll('.f-view .f-card > h2:not(.f-sr), .f-nav a:not([aria-current]) .f-nav-lab, .f-nav a[aria-current] .f-nav-lab')]
  .filter(e => window.__t.shown(e) && e.textContent.trim()).slice(0, 8).map(e => { const g = document.createRange(); g.selectNodeContents(e);
    const r = g.getBoundingClientRect(), cs = getComputedStyle(e);  // the text itself, not the plate's padding (the plane sits there)
    e.dataset.h5 = '1'; return { x: r.left, y: r.top, w: Math.min(r.width, 400), h: r.height, fg: cs.color, tag: e.tagName } })"""


@case('H14', 'The frame of the computer designs: wood or aluminium around the content, riveted cards, engraved title plates, leather rail', 'H',
      tags=('design', 'aqua', 'flightlog'), phone=False,
      rule='frame/design/SPEC.md § 3 (the ergonomist, 1 Jan 2027, step 4: at most 12 px a side, no page frame under 1200 px, plate text 4.5:1, at most 250 kB of frame images)')
def h14(c):
    # standard: no frame at all
    c.open('fuel')
    d = c.js(FRAME_JS)
    c.eq([d['view'], d['card']], ['none', 'none'], what=f'standard: no frame {d}')
    for design in ('flightlog', 'aqua'):
        for tone in ('day', 'night'):
            docs = [['device/design.json', {'design': design, 'tone': tone}, 'cache']]
            c.open('fuel', docs=docs)
            d = c.js(FRAME_JS)
            c.ok('url(' in d['view'] or 'gradient' in d['view'], str(d), f'{design} {tone}: the content is framed at 1440')
            c.eq(d['viewW'], '12px', what=f'{design} {tone}: page frame at most 12 px a side')
            if design == 'flightlog':
                c.eq(['frame.webp' in (d['card'] or ''), d['cardW'], 'plane-plaque.webp' in (d['plate'] or ''), d['caps']], [True, '12px', True, 'uppercase'],
                     what=f'flightlog {tone}: riveted card (one border image), engraved plate, text in capitals by CSS {d}')
                ratio, what = panel_contrast(c, PLATE_JS)
                c.ge(ratio, 4.5, f'flightlog {tone}: {what}', what='contrast of the plate titles and the leather rail (worst pixel)')
                weight = c.js("""() => performance.getEntriesByType('resource').filter(e => /frame\\/design\\/flightlog\\/(wood|leather-navy|frame|plane-plaque)\\.webp/.test(e.name))
                                     .reduce((s, e) => s + (e.decodedBodySize || e.transferSize || 0), 0)""")
                c.ok(0 < weight <= 250_000, f'{weight} bytes', 'flightlog: the frame images weigh at most 250 kB')
            c.page.set_viewport_size({'width': 1150, 'height': 800})
            c.wait(300)
            c.eq(c.js("() => getComputedStyle(document.querySelector('.f-view')).borderLeftWidth"), '0px', what=f'{design} {tone}: no page frame under 1200 px')
            c.page.set_viewport_size({'width': c.width, 'height': 900})
