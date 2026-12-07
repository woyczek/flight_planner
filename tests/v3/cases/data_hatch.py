"""Area L - the hatches of the map of the countries (Données): a pitch FIXED on the screen (SOG-0842).

Rules covered
  * L251 (SOG-0842) the two hatches of the map of the countries (« d-redo » à relire, « d-mix » vert et orange) have, at rest, the same pitch in CSS pixels whatever the frame the map starts from (the coverage, the whole
    world) and whatever the final zoom, and it is the pitch of the legend (6 px and 10 px); each hatch keeps its own pattern; and the two colours of the green and orange hatch (5 px each) are seen on a country of the starting view, at the start and after two steps of
    the wheel on it, at 1280 and at 390.
"""
import importlib
import re

from lib import SHOTS, case

_MEASURE = """() => {
  const svg = document.querySelector('[data-wmap]'), k = svg.getScreenCTM().a, w = id => +svg.querySelector('#' + id).getAttribute('width') * k;
  const part = (id, i) => +svg.querySelectorAll('#' + id + ' rect')[i].getAttribute('width') * k;
  return { redo: w('d-redo'), mix: w('d-mix'), redoStripe: part('d-redo', 0), mixA: part('d-mix', 0), mixB: part('d-mix', 1), vw: svg.viewBox.baseVal.width, scale: k, w: svg.getBoundingClientRect().width, h: svg.getBoundingClientRect().height }
}"""
_LEGEND = """() => {
  const root = document.querySelector('[data-module=data]'), px = a => { const e = document.createElement('span'); e.className = 'd-sw'; e.setAttribute(a, ''); root.appendChild(e); const bg = getComputedStyle(e).backgroundImage; e.remove(); return Math.max(...[...bg.matchAll(/([\d.]+)px/g)].map(m => +m[1])) };
  return { redo: px('data-redo'), mix: px('data-mix') }
}"""


def _shot(c, name):
    """The map and its legend only (the element), for the ergonomist to read."""
    SHOTS.mkdir(exist_ok=True)
    c.page.locator('[data-world-map]').screenshot(path=str(SHOTS / name))


def _colours(c):
    """How many pixels of the green and orange country that shows the most on the screen are green and how many orange (the capture of its visible box); { zone, green, orange, w, h }."""
    import io
    from PIL import Image
    box = c.js("""() => { const v = document.querySelector('[data-wmap]').getBoundingClientRect(); let best = null;
      for (const p of document.querySelectorAll('[data-wmap] path[data-mix]')) { const r = p.getBoundingClientRect(), x0 = Math.max(r.left, v.left), y0 = Math.max(r.top, v.top), x1 = Math.min(r.right, v.right), y1 = Math.min(r.bottom, v.bottom);
        if (x1 > x0 && y1 > y0 && (!best || (x1 - x0) * (y1 - y0) > best.width * best.height)) best = { zone: p.dataset.zone, x: x0, y: y0, width: x1 - x0, height: y1 - y0 } }
      return best }""")
    if not box:
        return {'zone': None, 'green': 0, 'orange': 0, 'w': 0, 'h': 0}
    zone = box.pop('zone')
    im = Image.open(io.BytesIO(c.page.screenshot(clip=box))).convert('RGB')
    px = list(im.getdata())   # the colours of the capture are the tokens seen through the stroke and the antialiasing: a green pixel has its green well above its red, an orange one its red well above its blue and above its green
    return {'zone': zone, 'green': sum(1 for r, g, b in px if g - r >= 40 and g - b >= 25), 'orange': sum(1 for r, g, b in px if r - b >= 60 and r - g >= 25), 'w': round(box['width']), 'h': round(box['height'])}


@case('L251', 'Données: the hatches of the map of the countries keep ONE pitch on the screen — the same in CSS pixels whatever the frame the map starts from and whatever the zoom, the pitch of the legend (SOG-0842)',
      'L', tags=('data',), langs4=False, designs=('standard',), screens=True, night=False,
      rule='SOG-0842 (the user, 7 Dec 2026: « léger bug de hachures. il faut avoir les mêmes hachures, soit recalculées au zoom, soit une fois pour toutes… sur la vue maintenance / données »; rule of the ergonomist: a pitch FIXED on the screen, recomputed at the zoom, in CSS pixels, at any zoom, on a computer and on a phone, the reference zoom is refused): the patterns were in user space with a pitch of cell × 1.1 (cell = the width of the starting frame / 110)')
def l251(c):
    D = importlib.import_module('cases.data')
    gain = D._L181_GAINS['hours']

    def tweak(w):   # three countries up to date with something to re-read: the hatch « à relire » is drawn on the map
        for z in ('de', 'fi', 'no'):
            w['zs'][z] = {**D._zst('up-to-date'), 'builtAt': '2026-10-29T10:00:00Z', 'publish': {'state': 'published', 'at': '2026-10-30T12:00:00Z'},
                          'gains': {'redo': [{'id': gain['id'], 'kind': gain['kind'], 'label': gain['label']}], 'update': []}}
    cover = D._l102_world()[2]
    table = D._l102_scope(cover)
    table['zones']['pl']['kinds']['airways'] = D._scope_kind('read', 300, cycle='2026-10-01')   # a medium country, a part up to date and a part to redo: the hatch green and orange
    D._l102_open(c, world_tweak=tweak, scope=table)
    c.until("document.querySelectorAll('[data-wmap] path[data-mix]').length >= 2", timeout=15000, what='the countries green and orange')
    c.ok(c.count('[data-wmap] path[data-redo]') >= 3 and c.js("document.querySelector('[data-wmap] path[data-zone=pl]').hasAttribute('data-mix')"), str(c.count('[data-wmap] path[data-redo]')), 'countries hatched « à relire » and Poland (a medium country) hatched green and orange')
    leg = c.js(_LEGEND)
    c.eq(leg, {'redo': 6, 'mix': 10}, 'the legend: 6 px for the hatch « à relire », 10 px for the green and orange one', what='legend')
    shots = {}
    shots['home'] = c.js(_MEASURE)
    near = lambda m, what: c.ok(abs(m['redo'] - leg['redo']) < .06 and abs(m['mix'] - leg['mix']) < .06, str(m), f'{what}: the pitch is the pitch of the legend, in CSS pixels')
    near(shots['home'], 'at rest, the frame of the coverage')
    _shot(c, f'L251_{c.width}_home.png')
    both = lambda m, what: c.ok(m['green'] >= 8 and m['orange'] >= 8, str(m), f'{what}: the two colours of the green and orange hatch are seen on {m["zone"]} (green {m["green"]} px, orange {m["orange"]} px)')
    both(_colours(c), 'in the starting view')
    at = c.js("(() => { const r = document.querySelector('[data-wmap] path[data-zone=es]').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2] })()")
    for _ in range(2):   # two steps of the wheel on the green and orange country: it stays in the view
        c.page.mouse.move(at[0], at[1])
        c.page.mouse.wheel(0, -300)
        c.wait(250)
    c.wait(300)
    shots['zoom'] = c.js(_MEASURE)
    _shot(c, f'L251_{c.width}_zoom.png')
    c.ok(shots['zoom']['vw'] < shots['home']['vw'] * .8, str(shots), 'the map is zoomed in (the view is narrower)')
    near(shots['zoom'], 'two steps of the wheel')
    both(_colours(c), 'after two steps of the wheel')
    c.tap('[data-act=map-zoom][data-dir=in]')   # the button zooms too
    c.wait(300)
    shots['wheel'] = c.js(_MEASURE)
    c.ok(shots['wheel']['vw'] < shots['zoom']['vw'], str(shots), 'the button zoomed in a little more')
    near(shots['wheel'], 'after the button')
    w0, h0 = c.page.viewport_size['width'], c.page.viewport_size['height']
    c.page.set_viewport_size({'width': max(360, w0 - 120), 'height': h0})   # the map changes its size: the pitch follows
    c.wait(500)
    shots['narrow'] = c.js(_MEASURE)
    c.ok(abs(shots['narrow']['w'] - shots['wheel']['w']) > 20 or c.width <= 400, str(shots), 'the map has another width')
    near(shots['narrow'], 'a narrower window')
    c.page.set_viewport_size({'width': w0, 'height': h0})
    c.wait(500)
    c.tap('[data-act=world-toggle]')
    c.wait(500)
    shots['world'] = c.js(_MEASURE)
    c.ok(shots['world']['vw'] > shots['home']['vw'], str(shots), 'the whole world: another frame')
    near(shots['world'], 'the whole world')
    c.eq([round(shots['home']['redoStripe'], 2), round(shots['home']['mixA'], 2), round(shots['home']['mixB'], 2)], [3, 5, 5], 'each hatch keeps its own pattern: stripe of half the pitch, two halves for the mix', what='patterns')
    c.shot(f'L251_{c.width}_world.png')
    c.check_errors()
