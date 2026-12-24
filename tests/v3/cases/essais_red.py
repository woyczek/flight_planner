"""RED cases of the relectures a l'oeil of 23 Dec 2026 (Essais): each states what the screen MUST do, and is red until Features mends it.  The aircraft of the seeded flight carries an
INVENTED registration (F-GXXX), never a real one.  Gestures and expectations: the relecture of Carburant 1-5 (390 px, fr, invented data, no network), kept by the ergonomist."""
import re

from lib import case

REG = 'F-GXXX'


def _step(c, n):
    c.page.click(f'[data-module=fuel] .fu-steps button[data-step="{n}"]')
    c.settle()


def _set(c, k, val, commit=True):
    loc = c.page.locator(f'[data-module=fuel] [data-k="{k}"]')
    loc.click()
    loc.fill(str(val))
    if commit:
        loc.press('Tab')
    c.wait(400)
    c.settle()


def _val(c, k):
    return c.js("(k) => { const e = document.querySelector('[data-module=fuel] [data-k=\"' + k + '\"]'); return e ? e.value : null }", k)


def _text(c, sel):
    return c.js("(s) => { const e = document.querySelector('[data-module=fuel] ' + s); return e ? e.innerText.replace(/\\s+/g, ' ').trim() : null }", sel)


def _result(c):
    return _text(c, '.fu-result') or ''


def _num(text, unit='kg'):
    m = re.search(r'(\d[\d\s\u202f\u00a0]*)\s*' + unit, text or '')
    return int(re.sub(r'\D', '', m.group(1))) if m else None


def _open(c, flight=True):
    c.open('fuel', flight=flight, airfields=flight, aero=flight, forecast=flight, reg=REG if flight else None)
    c.page.set_default_timeout(8000)
    c.settle()


@case('I139', 'A first user, a BARE station (no account, no launcher, no network, no base): the example sheet « C172 » shipped with the suite, from LFBO to LFBD, gives a quote on the screen', 'I',
      tags=('fuel', 'aerodb', 'aircraft'), designs=('standard',), screens=False,
      rule='relecture of Carburant (23 Dec 2026), case (iv), the ergonomist: EXCEPTION written here, valid ONLY for the cases « on what is delivered » (the shipped list of aerodromes frame/aerodb/airports_extract.json and the shipped example sheets frame/aerodb/demo_sheets.json, '
           'both read only): the REAL aerodromes LFBO and LFBD are allowed because they are what the first user types; no invented data is put under a real call sign, and never the usual aerodrome of the user')
def i139(c):
    flight = {'schema': 1, 'by': 'fuel', 'updated_at': '2026-12-23T10:00:00Z', 'route': {'text': '', 'dep': '', 'arr': '', 'altn': ''}, 'level': {'ft': 6000}}
    c.open('fuel', docs=[['device/identity.json', {'trigram': 'ABC'}, 'cache'], ['pilot/ABC/current_flight.json', flight, 'document']])
    c.until("!!document.querySelector('[data-module=fuel] input[data-k=arr]')", timeout=10000, what='step Flight')
    for k, v in (('dep', 'LFBO'), ('arr', 'LFBD')):
        c.page.fill(f'[data-module=fuel] input[data-k={k}]', v)
    c.js('document.activeElement && document.activeElement.blur && document.activeElement.blur()')
    c.page.locator('[data-module=fuel] input[data-k="ac"]').click()
    c.page.keyboard.type('c172')
    sel = '[data-module=fuel] [data-acsug] [data-ac="sheet:C172-EXEMPLE"]'
    c.until(f"!!document.querySelector('{sel[len('[data-module=fuel] '):]}')", timeout=10000, what='« c172 » finds the example sheet C172-EXEMPLE')
    c.tap(sel)
    c.until_doc('pilot/ABC/current_flight.json', lambda d: ((d or {}).get('aircraft') or {}).get('sheetId') == 'C172-EXEMPLE', 'the flight takes the example sheet')
    c.until("!!document.querySelector('[data-module=fuel] .fu-result .f-tiles b')", timeout=15000, what='the quote is computed (result bar with its tiles)')
    c.settle()
    txt = _result(c)
    line = _text(c, '[data-acline]') or ''
    doc = c.doc('pilot/ABC/current_flight.json') or {}
    c.eq(((doc.get('route') or {}).get('dep'), (doc.get('route') or {}).get('arr')), ('LFBO', 'LFBD'), 'the flight goes from LFBO to LFBD', what='route')
    c.ok(_num(txt) is not None and _num(txt) > 0, txt[:200], 'a quote in kg is on the screen for the C172 from LFBO to LFBD')
    c.ok('exemple' in line, line, 'the sheet is said « exemple » under the field')
    c.check_errors()


@case('I141', 'Carte 01, the loupe: « Ajouter à la route » is OFF, with its reason said under it, when the place found is already the departure or the arrival of the flight (it was a button that did nothing)', 'I',
      tags=('maps',), designs=('standard',), screens=False, night=False,
      rule='relecture of Carte 01 (23 Dec 2026), the ergonomist: a gesture that cannot do anything is off with its reason (« LFXC est déjà le départ du vol. », « LFXD est déjà l\'arrivée du vol. »), never a button that answers nothing; invented aerodromes LFXC and LFXD only; '
           'red before: « Ajouter à la route » is active on the departure and on the arrival and a tap changes nothing (maps/edit.js addPlace gives false)')
def i141(c):
    ad = [{'icao': 'LFXC', 'name': 'LFXC TEST', 'lat': 46.40, 'lon': -0.70, 'elev': 60, 'hardLen': 1200, 'public': True},
          {'icao': 'LFXD', 'name': 'LFXD TEST', 'lat': 45.60, 'lon': 0.40, 'elev': 120, 'hardLen': 1200, 'public': True}]
    sheet = {'id': 'ZZ01', 'name': 'ZZ01', 'icao': 'ZZ01', 'usableFuel': 2000, 'cruise': {'tasKt': 141, 'fuelFlowPerHour': 650, 'ceilingFt': 41000}}
    flight = {'schema': 1, 'by': 'fuel', 'updated_at': '2026-12-23T10:00:00Z', 'planned_at': '2026-12-24T09:00:00Z', 'aircraft': {'type': 'ZZ01', 'sheetId': 'ZZ01', 'registration': REG},
              'route': {'text': 'LFXC LFXD', 'dep': 'LFXC', 'arr': 'LFXD', 'altn': '', 'points': [{'id': 'LFXC', 'lat': 46.40, 'lon': -0.70}, {'id': 'LFXD', 'lat': 45.60, 'lon': 0.40}]}, 'level': {'ft': 27000}}
    c.page.set_default_timeout(8000)
    c.open('maps', docs=[['device/identity.json', {'trigram': 'ABC'}, 'cache'], ['pilot/ABC/current_flight.json', flight, 'document'], ['aircraft/sheets/ZZ01.json', sheet, 'document']],
           aero_extra={'aerodromes': ad}, wait=False)
    c.ready('maps', sheet=True)
    c.js("async () => { window.__mp = await import('/modules/maps/state.js'); return true }")
    c.until("() => !!window.__mp.S.route && window.__mp.S.route.points.length >= 2", timeout=15000, what='the flight is drawn')
    want = {'LFXC': 'LFXC est déjà le départ du vol.', 'LFXD': 'LFXD est déjà l’arrivée du vol.'}
    seen = {}
    for code in ('LFXC', 'LFXD'):
        c.page.click('[data-mp="find"]')
        c.until("() => { const e = document.querySelector('.mp-find'); return !!e && !e.hidden && !!e.querySelector('.mp-find-q') }", timeout=6000, what='the loupe opens its field')
        c.page.fill('.mp-find-q', '')
        c.page.keyboard.type(code)
        c.until("() => document.querySelectorAll('.mp-find-sug [role=option]').length > 0", timeout=8000, what=f'{code} is proposed')
        c.page.keyboard.press('ArrowDown')
        c.page.keyboard.press('Enter')
        c.until("() => !!window.__mp.S.find.pin", timeout=6000, what='a choice puts the mark')
        c.wait(600)
        seen[code] = c.js("""() => { const b = document.querySelector('.mp-find [data-find="add"]');
          return b ? { off: !!(b.disabled || b.getAttribute('aria-disabled') === 'true'), text: document.querySelector('.mp-find').innerText.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim() } : null }""")
        c.js("() => { const q = document.querySelector('.mp-find-q'); if (q) q.focus(); return true }")
        c.page.keyboard.press('Escape')
        c.wait(400)
    for code, s in seen.items():
        c.ok(s is not None and s['off'] and want[code] in s['text'], f'{code}: {s}',
             f'{code} is already on the route: « Ajouter à la route » is off and says « {want[code]} » (red before: active, a tap changes nothing)')


_I142_JS = """() => { const t = s => { const e = document.querySelector(s); return e ? e.innerText.replace(/\\s+/g, ' ').trim() : null };
  return { head: t('[data-card="sync"] [data-sync-head]'), card: t('[data-card="sync"]'), state: t('[data-card="state"]') } }"""


@case('I142', 'Synchronisation card on a NEW device with no launcher and no deposit (the tutorial done, a flight planned): it does not say « à envoyer au dépôt : Vols : 1 », nor offer « Tout envoyer » or « Dernier envoi au dépôt », when the « État » card says there is nothing to synchronise', 'I',
      tags=('settings', 'sync'), designs=('standard',), screens=False, night=False, langs4=False,
      rule='relecture of Démarrage (23 Dec 2026), Relais: two screens of the same device contradict each other: « État » says « rien à synchroniser » while Réglages › Synchronisation counts « à envoyer au dépôt : Vols : 1 » and offers « Tout envoyer » / « Dernier envoi au dépôt » to a deposit that does not exist (frame/lib/sync_late.js: no launcher → direct); '
           'expected: no deposit → nothing is counted for it and no gesture is offered')
def i142(c):
    c.open('settings?card=sync', flight=True, level=3, launcher='none', trigram='ABC', wait=False, reg=REG)
    c.until("!!document.querySelector('[data-card=\"sync\"] [data-sync-head]')", timeout=20000, what='the Synchronisation card')
    c.wait(2500)
    c.settle()
    s = c.js(_I142_JS)
    card = s['card'] or ''
    c.ok('Tout envoyer' not in card and 'Dernier envoi au dépôt' not in card, card[:300], 'no « Tout envoyer » nor « Dernier envoi au dépôt » when there is no deposit')
    c.ok('à envoyer au dépôt' not in (s['head'] or ''), str(s['head']), 'the head does not count anything « à envoyer au dépôt » when there is no deposit')
    c.check_errors()


@case('I143', 'The ROOT of the published site (docs/site/build.py --root), ONLINE: a first visit shows the brochure; the app opens from the root only once the app is SET on the device (the mark `sogFrame:configured` of the frame); an address with an anchor or a query goes to the app; `?presentation` shows the brochure on a set device; the mark removed (« Tout réinitialiser »), the brochure again', 'I',
      tags=('site', 'first-start'), designs=('standard',), screens=True, night=False, langs4=False, phone=False,
      rule='the user, 23 Dec 2026 (relayed by the ergonomist): « oui » to a first visitor arriving on the presentation when opening the main address of the site; refined: the mark is a PROOF OF SETTING (« une fois l\'appli « installée », ie. configurée »), a device that only tried and left stays on the brochure, « Passer » is not setting; '
           'built as pages.yml does it (`python docs/site/build.py <out>/site --root <out>`), served from a throw-away folder; skipped on a head without docs/site/build.py; the build reads nothing of data/ and sends nothing')
def i143(c):
    import os, socket, subprocess, sys, tempfile
    from pathlib import Path
    root = Path(__file__).resolve().parents[3]
    build = root / 'docs' / 'site' / 'build.py'
    if not build.exists():
        c.skip('the site of presentation (docs/site/build.py) is not on this head')
    out = Path(tempfile.mkdtemp(prefix='i143_site_'))
    r0 = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(root / 'tools' / 'build_pages.py'), str(out / 'v3')], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=400)
    c.eq(r0.returncode, 0, 'the app is built first, as pages.yml does (tools/build_pages.py <out>/v3)', what=(r0.stdout + r0.stderr)[-400:])
    r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(build), str(out / 'site'), '--root', str(out)], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=240)
    c.eq(r.returncode, 0, 'the site builds as pages.yml builds it (docs/site/build.py <out>/site --root <out>)', what=(r.stdout + r.stderr)[-400:])
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    srv = subprocess.Popen([sys.executable, str(root / 'tests' / 'v3' / 'static_server.py'), str(port), str(out), '--parent', str(os.getpid())], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        base = f'http://127.0.0.1:{port}'
        for _ in range(60):
            try:
                with socket.create_connection(('127.0.0.1', port), timeout=0.2):
                    break
            except OSError:
                c.wait(100)
        p = c.page

        def land(path='/', mark=None):
            p.goto(base + '/site/index.fr.html', wait_until='load')               # an origin to write the storage on
            p.evaluate("(m) => { localStorage.clear(); if (m !== null) localStorage.setItem('sogFrame:configured', m) }", mark)
            p.goto(base + path, wait_until='commit')
            for _ in range(40):
                u = p.url
                if '/site/index.' in u or '/v3/frame/' in u:
                    break
                c.wait(100)
            return p.url.replace(base, '')
        brochure = lambda u: u.startswith('/site/index.') and u.endswith('.html')
        c.ok(brochure(land('/')), land('/'), 'a first visit, nothing set: the root shows the brochure')
        c.ok(brochure(land('/', mark=None)), land('/'), 'a device that tried the app and left without setting anything: the brochure still (no mark)')
        got = land('/', mark='1')
        c.ok(got.startswith('/v3/frame/'), got, 'the app is SET on the device (the mark is « 1 »): the root leads to the app')
        c.ok(brochure(land('/', mark='0')), land('/', mark='0'), 'a mark that is not « 1 » is not a proof of setting: the brochure')
        got = land('/#fuel', mark=None)
        c.ok(got.startswith('/v3/frame/') and got.endswith('#fuel'), got, 'an address with an anchor goes to the app, anchor kept, even on a device not set')
        got = land('/?join=abc', mark=None)
        c.ok(got.startswith('/v3/frame/') and 'join=abc' in got, got, 'an address with a query (?join=…) goes to the app, query kept')
        c.ok(brochure(land('/?presentation', mark='1')), land('/?presentation', mark='1'), '`?presentation` shows the brochure on a device that is set')
        c.ok(brochure(land('/', mark=None)), land('/'), 'the mark removed (« Tout réinitialiser »): the brochure again')
    finally:
        srv.terminate()


@case('I144', 'The bench answers the style of the NIGHT base map with a DARK background (a capture at night must prove something), the style of the day base with the light one', 'I',
      tags=('bench', 'maps'), designs=('standard',), screens=False, night=False, tone='night',
      rule='the ergonomist, 23 Dec 2026: the stub of the base map stayed light at night and the signs and codes of the night Map were unreadable on its captures; the map asks `/styles/dark` at night (maps/lib/map_base.js STYLE_NIGHT)')
def i144(c):
    c.open('maps', tutorial=False, trigram='', level=None, launcher='none', wait=False)
    got = c.js("""async () => { const out = {};
      for (const k of ['dark', 'positron']) {
        const r = await fetch('https://tiles.openfreemap.org/styles/' + k); const j = await r.json();
        out[k] = ((j.layers || []).find(l => l.type === 'background') || { paint: {} }).paint['background-color'] || '' }
      return out }""")
    def lum(h):
        h = h.lstrip('#'); r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4)); return 0.2126 * r + 0.7152 * g + 0.0722 * b
    c.ok(got.get('dark') and lum(got['dark']) < 60, got, 'the style of the night base (`/styles/dark`) has a dark background (luminance < 60 of 255)')
    c.ok(got.get('positron') and lum(got['positron']) > 200, got, 'the style of the day base (`/styles/positron`) keeps its light background')


_SITE_CACHE = {}


def _published_v3(c):
    """The V3 app built as pages.yml builds it (`tools/build_pages.py <out>/v3`), once per process, served from a throw-away folder by the static server of the bench; (base url, process)."""
    import os, socket, subprocess, sys, tempfile
    from pathlib import Path
    root = Path(__file__).resolve().parents[3]
    if 'out' not in _SITE_CACHE:
        out = Path(tempfile.mkdtemp(prefix='i145_site_'))
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(root / 'tools' / 'build_pages.py'), str(out / 'v3')], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=400)
        c.eq(r.returncode, 0, 'the app is built as pages.yml builds it (tools/build_pages.py <out>/v3)', what=(r.stdout + r.stderr)[-400:])
        _SITE_CACHE['out'] = out
    out = _SITE_CACHE['out']
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    srv = subprocess.Popen([sys.executable, str(root / 'tests' / 'v3' / 'static_server.py'), str(port), str(out), '--parent', str(os.getpid())], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            with socket.create_connection(('127.0.0.1', port), timeout=0.2):
                break
        except OSError:
            c.wait(100)
    return f'http://127.0.0.1:{port}', srv


_TRIAL = ('hello', 'keepdemo', 'keepmap')


@case('I145', 'The published frame (built as pages.yml builds it) loads WITHOUT the three trial modules (hello, keepdemo, keepmap): not in the menu, never asked for, and no request of the page ends in an error status', 'I',
      tags=('site', 'security'), designs=('standard',), screens=True, phone=False, night=False,
      rule='Sécurisation (24 Dec 2026), bugs-trial-modules cb403afc5c: the trial modules leave the published site and the delivery archive (tools/trial_modules.py); a published frame that asked for a file that is not served would show a 404 in the network panel; runs with the wall of the bench, the site is served from a throw-away local folder; skipped on a head without tools/trial_modules.py')
def i145(c):
    from pathlib import Path
    if not (Path(__file__).resolve().parents[3] / 'tools' / 'trial_modules.py').exists():
        c.skip('tools/trial_modules.py is not on this head')
    base, srv = _published_v3(c)
    try:
        bad, asked = [], []
        c.page.on('response', lambda r: bad.append((r.status, r.url.replace(base, ''))) if r.url.startswith(base) and r.status >= 400 and '/__' not in r.url else None)   # the endpoints of the launcher (/__setup/status...) do not exist on a static site: asked, never a trial module's
        c.page.on('request', lambda r: asked.append(r.url.replace(base, '')) if r.url.startswith(base) else None)
        c.page.goto(base + '/v3/frame/', wait_until='load')
        c.until("() => !!document.querySelector('#fMenu') && document.querySelectorAll('#fMenu li a').length >= 3", timeout=20000, what='the frame is up with its menu')
        c.wait(2500)
        menu = c.js("() => [...document.querySelectorAll('#fMenu li a')].map(a => (a.getAttribute('href') || '') + ' ' + (a.textContent || '').trim())")
        c.eq([m for m in menu if any(t in m for t in _TRIAL)], [], 'the menu of the published frame holds no trial module', what='menu')
        c.eq([u for u in asked if any(f'/modules/{t}/' in u for t in _TRIAL)], [], 'the published frame never asks for a file of a trial module', what='asked')
        c.eq(bad, [], 'no request of the published frame ends in an error status (no 404 in the network panel)', what='error statuses')
        c.ok(not any((Path(_SITE_CACHE['out']) / 'v3' / 'modules' / t).exists() for t in _TRIAL), '', 'the built site holds no folder of a trial module')
    finally:
        srv.terminate()


@case('I146', 'The frame on a DEVELOPMENT workstation (localStorage sogFrame:dev = 1) still lists the three trial modules in its menu, though the published version does not serve them (404 by their own address): the frame stays up', 'I',
      tags=('site', 'security'), designs=('standard',), screens=True, phone=False, night=False,
      rule='Sécurisation (24 Dec 2026), bugs-trial-modules cb403afc5c: frame/app.js adds hello, keepdemo and keepmap to the menu on a development workstation only; the published site does not serve them: a developer opening the published app sees the entries, never a published user; skipped on a head without tools/trial_modules.py')
def i146(c):
    from pathlib import Path
    if not (Path(__file__).resolve().parents[3] / 'tools' / 'trial_modules.py').exists():
        c.skip('tools/trial_modules.py is not on this head')
    base, srv = _published_v3(c)
    try:
        c.page.add_init_script("try { localStorage.setItem('sogFrame:dev', '1') } catch (e) {}")
        c.page.goto(base + '/v3/frame/', wait_until='load')
        c.until("() => !!document.querySelector('#fMenu') && document.querySelectorAll('#fMenu li a').length >= 3", timeout=20000, what='the frame is up with its menu')
        c.wait(1500)
        menu = ' | '.join(c.js("() => [...document.querySelectorAll('#fMenu li a')].map(a => (a.getAttribute('href') || '') + ' ' + (a.textContent || '').trim())"))
        c.ok(all(t in menu for t in ('#hello', '#keepdemo', '#keepmap')), menu[:400], 'the development workstation still lists the three trial modules in the menu')
        st = c.js("""async () => { const o = {}; for (const t of ['hello', 'keepdemo', 'keepmap']) { try { o[t] = (await fetch('/v3/modules/' + t + '/meta.js', { cache: 'no-store' })).status } catch (e) { o[t] = 'err' } } return o }""")
        c.eq(st, {t: 404 for t in _TRIAL}, 'the published version does not serve them (404 by their own address)', what='served')
        c.ok(c.js("() => document.querySelectorAll('#fMenu li a').length") >= 3, '', 'the frame stays up with the other entries of its menu')
        c.errors[:] = [e for e in c.errors if not any(f'/modules/{t}/' in e for t in _TRIAL)]      # the 404 of their own files IS the case: the bench's watch of missing files must not fail it (the other errors still do)
    finally:
        srv.terminate()
