"""The pictures of the Windows installation tutorial (docs/tutorial/installation.<lang>.md, steps 7, 8, 9, 10 and 22), taken on the REAL page of the frame, one language
(the step 16, the Map with the block of the base being built, is taken from the typed course on a bare launcher) one language per picture, in the language of its page: a NEW device, no network (every address outside the machine is refused), the delivered list of airfields and the delivered example sheet.
The example is the one of the text: trigram ABC, home LFRN, route LFRN LFRS, aircraft C172. Nothing of a workstation, no built base; the chart of the last picture is INVENTED
(drawn by this script, the legend says so), never a real chart.
Usage: python tests/v3/capture_tutorial.py <worktree> <output folder> [fr en de es]   (a heavy job: through tests/v3/heavy_lock.py)"""
import json, os, re, socket, subprocess, sys, time, warnings
warnings.filterwarnings('ignore')
sys.stdout.reconfigure(encoding='utf-8')
from playwright.sync_api import sync_playwright
ROOT, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
LANGS = sys.argv[3:] or ['fr', 'en', 'de', 'es']
SIA = 'www.sia.aviation-civile.gouv.fr'
LOCALE = {'fr': 'fr-FR', 'en': 'en-GB', 'de': 'de-DE', 'es': 'es-ES'}
LEGEND = {'fr': "carte d'exemple invent\\351e, pas celle de votre a\\351rodrome", 'en': 'invented example chart, not the one of your airfield',
          'de': 'erfundene Beispielkarte, nicht die Karte Ihres Flugplatzes', 'es': 'carta de ejemplo inventada, no la de su aer\\363dromo'}
TITLE = {'fr': 'LFRN — carte d’exemple inventée', 'en': 'LFRN — invented example chart', 'de': 'LFRN — erfundene Beispielkarte', 'es': 'LFRN — carta de ejemplo inventada'}
os.makedirs(OUT, exist_ok=True)
s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
srv = subprocess.Popen([sys.executable, os.path.join(ROOT, 'tests', 'v3', 'static_server.py'), str(port), ROOT, '--parent', str(os.getpid())], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
base = f'http://127.0.0.1:{port}'
sys.path.insert(0, os.path.join(ROOT, 'tests', 'v3'))
import lib


def pdf(legend):
    # an INVENTED chart: pale ground, a grid, a runway 10/28 of 2.1 km (210 of the 600 points), its numbers, the legend at the top, where the route does not cross it; no other text, nothing real
    c = ('0.97 0.96 0.88 rg 0 0 600 400 re f\n0.8 0.8 0.75 RG 0.5 w\n' + ''.join(f'{x} 0 m {x} 400 l S\n' for x in range(0, 601, 50)) + ''.join(f'0 {y} m 600 {y} l S\n' for y in range(0, 401, 50)) +
         '0.25 0.25 0.3 RG 14 w 190 215 m 410 185 l S\n1 1 1 RG 1.5 w 200 213.6 m 400 186.4 l S\n'
         '0 g BT /F1 20 Tf 160 225 Td (10) Tj ET\nBT /F1 20 Tf 420 160 Td (28) Tj ET\n'
         f'BT /F1 13 Tf 0.2 0.2 0.2 rg 24 372 Td ({legend}) Tj ET\n').encode('latin-1')
    objs = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
            b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 400] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
            b'<< /Length %d >>\nstream\n' % len(c) + c + b'endstream',
            b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>']
    out, offs = bytearray(b'%PDF-1.4\n'), []
    for i, o in enumerate(objs, 1):
        offs.append(len(out)); out += b'%d 0 obj\n' % i + o + b'\nendobj\n'
    x = len(out)
    out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objs) + 1) + b''.join(b'%010d 00000 n \n' % o for o in offs)
    out += b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objs) + 1, x)
    return bytes(out)


CORNERS = [[-1.775, 48.052], [-1.694, 48.052], [-1.694, 48.088], [-1.775, 48.088]]
SET = """([title, b64, corners]) => { const S = window.__mp.S, A = S.ctx.aerodb;
  const geo = { origin: 'automatic', method: 'invented', datum: 'WGS84', frame: 'bl', box: [0, 0, 600, 400], corners };
  A.chartUrl = async (p, o) => { const u = p.icao === 'LFRN' && p.kind === 'VAC' ? 'https://charts.example.test/LFRN/vac.pdf' : null; return u && o?.detail === true ? { url: u, cycle: null, outdated: false } : u };
  A.chartPages = async icao => icao === 'LFRN' ? { state: 'ok', built: '2026-12-09T10:00:00Z', pages: [{ sha256: 'a'.repeat(64), page: 1, aerodrome: 'LFRN', genres: ['VAC'], title, state: 'current', georef: geo, bytes: b64.length, cycle: '2026-10-29', outdated: false }], procedures: {} } : { state: 'paired' };
  A.chartOnly = async () => [];
  A.chartOriginal = async () => { const bin = atob(b64), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return { ok: true, bytes: u.buffer } };
  S.flCharts = null; S.flChartsOpen = null; S.laid = null; return true }"""


def wipe(page):
    page.goto(base + '/frame/manifest.webmanifest')
    page.evaluate("""async () => { localStorage.clear(); sessionStorage.clear(); await new Promise(res => { const r = indexedDB.deleteDatabase('sogFrame'); r.onsuccess = r.onerror = r.onblocked = () => res() }) }""")



import base64


def map_clip(page):
    """The box of the Map."""
    return page.evaluate("""() => { const m = window.__mp.S.box.getBoundingClientRect();
      return { x: Math.floor(m.left), y: Math.floor(m.top), width: Math.ceil(m.width), height: Math.ceil(m.height) } }""")


def shot_card(page, path):
    box = page.locator('.f-tuto-card').bounding_box()
    page.screenshot(path=path, clip={'x': box['x'], 'y': box['y'], 'width': box['width'], 'height': box['height']})


try:
    with sync_playwright() as pw:
        b = lib.BB.launch(pw, executable_path=lib.CHROME, args=['--no-sandbox'])
        for lang in LANGS:
            ctx = b.new_context(viewport={'width': 1280, 'height': 800}, locale=LOCALE[lang])
            ctx.route(re.compile(r'^https?://(?!127\.0\.0\.1|localhost)'), lambda r: r.abort('blockedbyclient'))
            # the style of the base map is answered with an empty one (a background only), as the bench of the suite does: MapLibre runs with nothing to fetch
            ctx.route(re.compile(r'^https://tiles\.openfreemap\.org/styles/'), lambda r: r.fulfill(status=200, content_type='application/json', body=lib.STUB_STYLE))
            # a launcher serves the device for the third card (its sentence names the site the data is downloaded from): the answer of the status only
            ctx.route(re.compile(r'/__setup/'), lambda r: r.fulfill(status=200 if r.request.url.split('?')[0].endswith('/__setup/status') else 404, content_type='application/json',
                                                                    body=json.dumps({'server': True, 'data': False, 'dataGit': False, 'host': 'POSTE', 'lan': False, 'lnm': []} if r.request.url.split('?')[0].endswith('/__setup/status') else {})))
            # a floating note goes away by itself after six seconds; a picture is taken at the pace of a script, so the six seconds of the notes are stretched (this picture only shows what a note says)
            ctx.add_init_script("(() => { const st = window.setTimeout; window.setTimeout = (f, ms, ...a) => st(f, ms === 6000 ? 180000 : ms, ...a) })()")
            page = ctx.new_page()
            page.on('pageerror', lambda e: print('PAGEERROR', str(e)[:300]))
            wipe(page)
            page.goto(base + '/frame/index.html#fuel', wait_until='load')
            page.wait_for_selector('.f-tuto-card h2', timeout=20000)
            page.wait_for_timeout(1200)
            shot_card(page, f'{OUT}/install_07_card1.{lang}.png')
            page.locator('[data-next]').click()
            page.wait_for_selector('[data-tuto-tri]'); page.locator('[data-tuto-tri]').fill('ABC'); page.wait_for_timeout(300)
            shot_card(page, f'{OUT}/install_08_card2.{lang}.png')
            page.locator('[data-next]').click()
            page.wait_for_selector('[data-home]'); page.wait_for_timeout(1200)
            # the site named in the sentence is the publisher of the French AIP (the table of the launcher is not built here: the name is given to the field as AeroDB gives it)
            # no real launcher here: the request of the country answers « started » (the only state that gives the sentence « the data of … is downloaded from …, then prepared in the background »), as the launcher does for a country not yet built
            page.evaluate(f"() => {{ const r = window.SogFrame?.aerodb?.reference; if (r) {{ r.sites = async () => [{{ name: '{SIA}' }}]; r.add = async () => ({{ state: 'started' }}) }}; return !!r }}")
            h = page.locator('[data-home] input[data-k="home"]'); h.click(); h.press_sequentially('LFRN', delay=70)
            # the code typed in full is alone in its list (nothing to propose, no line to click): the pilot LEAVES the field (the rule of the 24 Dec 2026: the name, the sentence and the request of the country go at the exit, not at the keystroke)
            h.evaluate('e => e.blur()')
            # the sentence of the country, in the language of the page (never a delay): it is written by the request, after the name line
            page.wait_for_function("() => { const s = document.querySelector('[data-home-says]'); return !!s && s.textContent.trim().length > 20 }", timeout=15000)
            page.wait_for_timeout(500)
            if page.locator('.f-note').count():
                raise SystemExit('a floating note is on the card 3: the picture would show it')
            shot_card(page, f'{OUT}/install_09_card3.{lang}.png')
            page.locator('[data-next]').click()
            page.wait_for_selector('.f-tuto', state='detached', timeout=20000)
            ctx.unroute(re.compile(r'/__setup/'))   # the launcher answered for the third card only: the rest of the walk is a device with none
            page.evaluate("() => localStorage.setItem('sog.launcher.seen', JSON.stringify({ none: true }))")
            page.wait_for_selector('input[data-k="ac"]', timeout=20000); page.wait_for_timeout(1200)
            ac = page.locator('input[data-k="ac"]'); ac.click(); ac.press_sequentially('C172', delay=70); page.wait_for_timeout(1000)
            page.locator('[data-acsug] [role=option]').first.click(); page.wait_for_timeout(1000)
            blk = page.locator('[data-block="aircraft"]').bounding_box()
            page.screenshot(path=f'{OUT}/install_10_aircraft.{lang}.png', clip={'x': blk['x'] - 14, 'y': blk['y'] - 36, 'width': 511, 'height': 216})
            for k, v in (('dep', 'LFRN'), ('arr', 'LFRS')):
                i = page.locator(f'input[data-k="{k}"]'); i.fill(v); i.press('Tab'); page.wait_for_timeout(500)
            fl = page.locator('input[data-k="fl"]'); fl.fill('060'); fl.press('Tab'); page.wait_for_timeout(500)
            page.locator('.fu-step:not([hidden]) .fu-next button').click(); page.wait_for_timeout(800)
            rt = page.locator('textarea[data-k="rtext"]'); rt.fill('LFRN LFRS'); rt.press('Tab'); page.wait_for_timeout(1000)
            for _ in range(4):
                nb = page.locator('.fu-step:not([hidden]) .fu-next button')
                if not nb.count():
                    break
                nb.click(); page.wait_for_timeout(900)
            page.locator('.fu-step:not([hidden]) button').first.click()
            page.wait_for_timeout(2500)
            page.goto(base + '/frame/index.html#maps', wait_until='load')
            page.wait_for_timeout(5000)
            page.evaluate("async () => { window.__mp = await import('/modules/maps/state.js'); return true }")
            try:
                page.wait_for_function('() => !!window.__mp.S.map', timeout=15000)
            except Exception:
                print('NO MAP', page.evaluate("() => [Object.keys(window.__mp.S).slice(0, 60), location.hash, typeof window.maplibregl]"))
                page.screenshot(path=f'{OUT}/{lang}_nomap.png')
                raise
            page.evaluate("() => { window.__mp.S.map.jumpTo({ center: [-1.68, 47.62], zoom: 7.4 }); return true }")
            page.wait_for_timeout(1500)
            # the step 16 (the Map with the route alone, the block of the base being built) is NOT taken here: it is the state of a station with a launcher, taken from the typed course on a bare launcher
            for _ in range(6):   # the notes of the bench (no GPS, no access) do not cover the chart
                if not page.locator('.f-note [data-x]').count():
                    break
                page.locator('.f-note [data-x]').first.click(); page.wait_for_timeout(250)
            # the invented chart of the aerodrome of departure, laid with its slider
            page.evaluate(SET, [TITLE[lang], base64.b64encode(pdf(LEGEND[lang])).decode(), CORNERS])
            for _ in range(2):
                page.locator('[data-follow-toggle]').click(); page.wait_for_timeout(500)
            page.wait_for_selector('.mp-follow details[data-fold=dep] li', timeout=15000)
            page.locator('.mp-follow li[data-chart-kind=VAC] [data-lay]').click()
            page.wait_for_selector('.mp-lay-chip [type=range]', timeout=20000)
            page.wait_for_timeout(800)
            page.locator('.mp-lay-chip [data-lay-go]').click()
            page.evaluate("() => { window.__mp.S.map.fitBounds([[-1.775, 48.052], [-1.694, 48.088]], { padding: { top: 100, bottom: 24, left: 24, right: 84 }, duration: 0 }); return true }")
            page.wait_for_timeout(2500)
            page.screenshot(path=f'{OUT}/install_22_laid.{lang}.png', clip=map_clip(page))
            print(lang, 'done')
            ctx.close()
        b.close()
finally:
    srv.terminate()
