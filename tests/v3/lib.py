"""Shared machinery of the V3 non-regression suite (tests/v3/PLAN.md).

What lives here:
  * the case registry and the `@case(...)` decorator;
  * `Fail` / `Skip`, the two ways a case ends other than passing;
  * `Ctx`, what a case receives: the page, the design / width / language of the run and measuring helpers;
  * the seeding functions (`seed_flight`, `seed_pending`, `seed_identity`, `seed_flights`, `seed_plan`), which write into
    the frame's IndexedDB cache without any launcher (the one place to fix when a cache schema changes);
  * the journey steps (`Ctx.step`, `Ctx.skip_step`): a journey case (area J) names the step it is on, a failure says it;
  * the run loop of one (case, design, width, language, tone) combination and the worker that executes them.

Standard library and Playwright only.  Nothing here knows about the report format (see run.py).
"""
import datetime
import importlib
import json
import os
import re
import sys
import time
import struct
import traceback
import zlib
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent          # tests/v3
ROOT = HERE.parent.parent                       # repository root
SHOTS = HERE / 'shots'
SHOTS_ENV = 'SOG_SHOTS'                         # 'all' (run.py --shots all): captures in every language, as before 24/12/2026
SHOTS_KEPT_BY = frozenset({'L212', 'A502', 'K1902', 'N114'})     # these cases use the path c.shot gives back: always written


def find_chrome():
    """The Chromium to drive: SOG_CHROME, else the newest Playwright build (/opt/pw-browsers, ~/.cache/ms-playwright, and on
    Windows %LOCALAPPDATA%\\ms-playwright), else on Windows the installed Chrome (Program Files, Program Files (x86),
    %LOCALAPPDATA%\\Google\\Chrome), else Playwright's own default (None). The build number changes with the container
    image: never a constant."""
    env = os.environ.get('SOG_CHROME')
    if env:
        return env
    import glob
    local = os.environ.get('LOCALAPPDATA', '')
    found = []
    for root in ('/opt/pw-browsers', os.path.expanduser('~/.cache/ms-playwright'), *([os.path.join(local, 'ms-playwright')] if local else [])):
        found += glob.glob(os.path.join(root, 'chromium-*', 'chrome-linux', 'chrome'))
        found += glob.glob(os.path.join(root, 'chromium-*', 'chrome-linux*', 'chrome'))
        found += glob.glob(os.path.join(root, 'chromium-*', 'chrome-win*', 'chrome.exe'))
    found = sorted(set(f for f in found if os.path.isfile(f) and (os.name == 'nt' or os.access(f, os.X_OK))))
    if found:
        return found[-1]
    if os.name == 'nt':  # Chrome installed on the computer (Playwright drives it through executable_path)
        for base in (os.environ.get('PROGRAMFILES', ''), os.environ.get('PROGRAMFILES(X86)', ''), local):
            f = os.path.join(base, 'Google', 'Chrome', 'Application', 'chrome.exe') if base else ''
            if f and os.path.isfile(f):
                return f
    return None


def playwright_chromium():
    """Playwright's own Chromium if it is installed (its path), else None."""
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            path = p.chromium.executable_path
        return path if path and os.path.isfile(path) else None
    except Exception:
        return None


CHROME = find_chrome()


def preflight(browser=True):
    """Checked once in the main process before any worker starts: a worker that dies in its initializer is recreated by
    multiprocessing.Pool for ever, and the run never ends (seen on 24 Oct 2026). Returns a list of problems (empty = fine)."""
    problems = []
    if not browser:      # a pass of static cases only (the repository rules, no page): no Playwright and no Chromium are needed (the farm plays K2653 and K2654 without installing either)
        return problems
    try:
        import playwright  # noqa: F401
    except Exception:
        problems.append('the Playwright Python package is missing: pip install playwright')
    if CHROME is None and not (not problems and playwright_chromium()):
        problems.append('no Chromium found: set SOG_CHROME=<path to chrome> (Windows: SOG_CHROME="C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"),'
                        ' or install one with: python -m playwright install chromium')
    elif not os.path.exists(CHROME):
        problems.append(f'Chromium not found at {CHROME} (SOG_CHROME)')
    return problems

DESIGNS = ('standard', 'metro', 'swiss', 'cupertino', 'material')
LANGS = ('fr', 'en', 'de', 'es')
LANGS4 = ('en', 'de', 'es')
PHONE = (390, int(os.environ.get('SOG_PHONE_H', '844')))   # SOG_PHONE_H=667: the phone of the user (captures for the ergonomist)
SCREEN = (1280, 800)
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import bench_browser as BB  # noqa: E402  (the network wall of every Chromium of the bench)
from reader_case_files import READER_CASE_FILES  # noqa: E402  (GENERATED: tools/build_reader_tables.py)
CASE_FILES = ('frame', 'overlay', 'sheet', 'maps', 'maps_recode', 'atmosphere', 'fuel', 'flightlog', 'designs', 'repo', 'aerodb', 'base_sources', 'aip_bhansa', 'aip_check_reader', 'aip_site_fetch', 'aip_source_flow', 'data', 'aircraft', 'missions', 'journeys', 'refusals', 'essais_red', 'fra_routes', 'rad_diagnostics', 'route_core', 'click_order', 'rad_logic', 'airway_permissions', 'rad_geometry', 'ead_pdf', 'ead_update', 'aip_package_fetch', 'source_atlas', 'source_references', 'reader_progress', 'proc_kinds', 'proc_pure_readers', 'regen_reads', 'vfr_drawn_readers', 'airnav_directions', 'proc_narrative_star', 'space_readers', 'proc_serial_inline', 'author_tests', 'proc_bounds', 'proc_done', 'rad_take', 'fra_take', 'gain_proofs', 'studio_profile', 'data_hatch', 'chart_pages', 'planches', 'sigmet', 'report', 'msfs', 'tracks', 'activity') + READER_CASE_FILES      # the case files of the readers are named in the DECLARATION of each reader (tools/build_reader_tables.py)


# ------------------------------------------------------------------------------------------------------ outcomes
class Fail(Exception):
    """A rule that does not hold: what was measured, what was expected, which rule says so."""

    def __init__(self, measured, expected, rule=''):
        super().__init__(f'{measured} (expected {expected})')
        self.measured, self.expected, self.rule = measured, expected, rule


# A predicate given to wait_for_function (c.until, or the page directly) that is an ASYNC function returns a promise, and a promise is truthy: the wait ends at once and nothing
# is waited for (F435, N123: an unstable case that passed by luck, 12 Dec 2026).  Refused at the root, for every wait that goes through the page of a case.
# What the frame remembers of the launcher of an address (`sog.launcher.seen`, frame/app.js readLauncherSeen / keepLauncherSeen, SOG-0133) decides how a page starts:
# a launcher remembered = drawn at once; « none » or nothing = the frame waits for the answer of the detection, 600 ms at most (SOG-0603), and under load a fake launcher
# no longer answers in time (A503, A506).  So `open` writes the memory, always, BEFORE the application loads: the default is « what the detection would return now » — the
# same GET /__setup/status asked from the seed page (the routes of the case are on the context, the fake launcher answers), normalised as `launcher.detect` does
# (frame/store/transport_launcher.js; the order of the keys counts: the frame compares JSON.stringify).  A case that plays the detection itself says so (`launcher='unseen'`).
_LAUNCHER_JS = """async ([mode, patch, wait]) => {
  const KEY = 'sog.launcher.seen';
  const norm = j => ({
    data: !!j.data, dataGit: !!j.dataGit, host: String(j.host || ''), lan: !!j.lan,
    lnm: Array.isArray(j.lnm) ? j.lnm.filter(k => typeof k === 'string').map(k => k.slice(0, 40)).slice(0, 20) : [],
    version: j.version && typeof j.version.version === 'string' ? { version: j.version.version.slice(0, 80), date: String(j.version.date || '').slice(0, 10),
      time: /^\\d{2}:\\d{2}$/.test(j.version.time || '') ? j.version.time : '', web: typeof j.version.web === 'string' ? j.version.web.slice(0, 200) : null } : null,
    app: '', suite: '' });
  const put = v => { localStorage.setItem(KEY, JSON.stringify(v)); return v.none ? 'none' : 'present' };
  if (mode === 'unseen') { localStorage.removeItem(KEY); return 'unseen' }
  if (mode === 'none') return put({ none: true });
  if (mode === 'present') return put({ ...norm({ server: true, host: 'TEST' }), ...patch });
  let j = null;                                    // 'auto': the detection, asked now (a header says it is the probe of the suite: a delay put on the launcher does not hold it)
  const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), wait);
  try {
    const r = await fetch('/__setup/status', { cache: 'no-store', signal: ctl.signal, headers: { 'x-sog-probe': '1' } });
    j = r.ok ? await r.json() : null;
  } catch (e) {
    if (e && e.name === 'AbortError') { localStorage.removeItem(KEY); return 'late' }
  } finally { clearTimeout(timer) }
  return put(j && j.server ? { ...norm(j), ...patch } : { none: true });
}"""
LAUNCHER_PROBE_MS = 3000
LAUNCHER_STATES = ('unseen', 'none', 'present')


def launcher_args(state):
    """`launcher=` of `open` / `c.launcher(...)` -> (mode, patch) for _LAUNCHER_JS, or None (touch nothing).  None / 'auto': what the detection would return now;
    'present' / 'none' / 'unseen'; a dict: the fields of « present » it replaces; False / 'keep': the case manages the memory itself."""
    if state is False or state == 'keep':
        return None
    if state is None or state == 'auto':
        return 'auto', {}
    if isinstance(state, dict):
        return 'present', state
    if state in LAUNCHER_STATES:
        return state, {}
    raise ValueError(f'launcher: {state!r} is not one of None, False, {LAUNCHER_STATES} or a dict')


_ASYNC_PREDICATE = re.compile(r'^\s*\(?\s*async\s*(function\b|\(|[\w$]+\s*=>)')


def refuse_async_predicate(expr):
    """Fail when `expr` (a JavaScript predicate for wait_for_function) is an async function or an async IIFE; a synchronous predicate that returns a promise by another way is not seen."""
    if isinstance(expr, str) and _ASYNC_PREDICATE.match(expr):
        shown = ' '.join(expr.split())[:90]
        raise Fail(f'async predicate: wait_for_function does not wait for a promise (it is truthy, the wait ends at once): {shown}',
                   'a synchronous predicate: start the promise before, let it set a flag, then wait on the flag')


def guard_waits(page):
    """The wait_for_function of this page refuses an async predicate (refuse_async_predicate); the wait is otherwise the page's own."""
    wait = page.wait_for_function

    def guarded(expression, *args, **kwargs):
        refuse_async_predicate(expression)
        return wait(expression, *args, **kwargs)
    page.wait_for_function = guarded
    return page


_STACK_ORIGIN = re.compile(r'https?://(?:127\.0\.0\.1|localhost)(?::\d+)?')
_STACK_PATH = re.compile(r"(?:[A-Za-z]:[\\/]|/(?:Users|home)/)[^\s'\"<>|)\]]*")


def stack_lines(stack, n=4, cut=160):
    """The first `n` frames of the stack of a page error (Playwright's `error.stack`), one text each, cut to `cut` characters: the address of the suite
    (« http://127.0.0.1:8123 ») is dropped, so a frame reads `at f (/modules/maps/screen.js?v=ab12:381:20)` — a path RELATIVE to the suite —, and every path of
    the computer becomes `<path>`.  The first line (the message, which the error already carries) is not a frame.  [] for a stack that is not text."""
    if not isinstance(stack, str):
        return []
    frames = [x.strip() for x in stack.replace('\r', '').split('\n') if x.strip()[:3] == 'at ' or x.strip()[:1] == '@']
    return [_STACK_PATH.sub('<path>', _STACK_ORIGIN.sub('', f))[:cut] for f in frames[:n]]


class Skip(Exception):
    """A case that cannot run here (seeding impossible, feature absent): the reason, never a silent PASS."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


# ------------------------------------------------------------------------------------------------------ registry
REGISTRY = {}                                   # id -> Case, in declaration order


class Case:
    def __init__(self, id, title, area, fn, tags, langs4, screens, phone, designs, static, night, rule, tone=None, screens4=False):
        self.id, self.title, self.area, self.fn = id, title, area, fn
        self.tags, self.langs4, self.screens, self.phone = tuple(tags), langs4, screens, phone
        self.designs, self.static, self.night, self.rule = designs, static, night, rule
        self.tone = tone                        # forces the tone of every run (A10)
        self.screens4 = screens4                # langs4 at 1280 too (en, de, es): a case whose budget on a wide screen depends on the length of the words

    def runs(self):
        """The (width, design, lang, tone) combinations of the case, following PLAN.md section 0."""
        if self.static:
            return [(0, '-', '-', '-')]
        out = []
        if self.phone:
            for d in self.designs or DESIGNS:
                out.append((PHONE[0], d, 'fr', self.tone or 'day'))
            if self.langs4:
                out += [(PHONE[0], 'standard', l, 'day') for l in LANGS4]
            if self.area == 'A' and self.night:
                out.append((PHONE[0], 'standard', 'fr', 'night'))
        if self.screens:
            out.append((SCREEN[0], 'standard', 'fr', self.tone or 'day'))
            if self.langs4 and (not self.phone or self.screens4):
                out += [(SCREEN[0], 'standard', l, 'day') for l in LANGS4]
        return out


def case(id, title, areas, tags=(), langs4=False, screens=True, phone=True, designs=None, static=False, night=True,
         rule='', tone=None, screens4=False):
    """Registers a case.  `areas` is the plan's area letter; `screens`: also once at 1280 in `standard`; `phone`:
    run at 390 in the five designs (`designs` narrows them); `langs4`: also in en, de, es (phone, `standard`); `screens4`: also in en, de, es at 1280;
    `static`: no browser; `night`: (area A only) one extra run with the night tone."""
    def deco(fn):
        if id in REGISTRY:
            raise RuntimeError(f'duplicate case id {id}')
        made = Case(id, title, areas, fn, tags, langs4, screens, phone, designs, static, night, rule, tone, screens4)
        if not made.runs():
            # a case with neither a phone run nor a 1280 run is selected by NO pass and is skipped without a word (K3340 and K3343 stayed so
            # for days: green « on today's code », never played): the declaration is refused, the case does not exist half-declared
            raise RuntimeError(f'case {id} runs nowhere (screens=False and phone=False, not static): it would be selected by no pass; give it screens=True or phone=True')
        REGISTRY[id] = made
        return fn
    return deco


def load_cases():
    """Imports every file of tests/v3/cases/ (filling REGISTRY) and returns the registry."""
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    for name in CASE_FILES:
        importlib.import_module(f'cases.{name}')
    importlib.import_module('cases.known_failures')
    return REGISTRY


# ------------------------------------------------------------------------------------------------------ seeding
# The frame reads its documents from IndexedDB `sogFrame` (frame/store/frame_data.js: stores docs / pending / meta /
# conflicts) when no launcher answers.  A seed is written there from any same-origin page before the application is
# loaded: `docs` rows { path, text, base, rev, at, policy } are what `FrameData.get()` reads first.
_SEED_JS = """async (docs) => {
  const db = await new Promise((res, rej) => {
    const r = indexedDB.open('sogFrame');
    r.onupgradeneeded = () => {
      const d = r.result;
      for (const [n, o] of [['docs', { keyPath: 'path' }], ['pending', { keyPath: 'path' }], ['meta', { keyPath: 'key' }],
                            ['conflicts', { keyPath: 'id', autoIncrement: true }]])
        if (!d.objectStoreNames.contains(n)) d.createObjectStore(n, o);
    };
    r.onsuccess = () => res(r.result);
    r.onerror = () => rej(r.error);
  });
  await new Promise((res, rej) => {
    const tx = db.transaction(['docs', 'pending'], 'readwrite'), s = tx.objectStore('docs'), pd = tx.objectStore('pending');
    for (const [path, val, policy] of docs) {
      const text = JSON.stringify(val, null, 1) + '\\n';
      s.put({ path, text, base: text, rev: '', at: Date.now(), policy });
      pd.delete(path);   // a seed REPLACES the document: an earlier write that still waits (the held flight, SOG-0279) goes
    }
    tx.oncomplete = res;
    tx.onerror = () => rej(tx.error);
  });
  db.close();
  return docs.length;
}"""

# The planned flight the maps module draws (same shape as modules/maps/test/index.html writes): LFRS -> LFML, FL270.
FLIGHT = {
    'schema': 1, 'by': 'fuel', 'updated_at': '2026-10-24T10:00:00Z',
    'aircraft': {'type': 'C30J', 'registration': 'F-RAJA'},
    'route': {
        'text': 'LFRS LUGEN NEPIX LFML', 'dep': 'LFRS', 'arr': 'LFML', 'altn': 'LFMT',
        'points': [{'id': 'LFRS', 'lat': 47.1569, 'lon': -1.6078}, {'id': 'LUGEN', 'lat': 46.5833, 'lon': -1.2},
                   {'id': 'NEPIX', 'lat': 44.9, 'lon': 2.4}, {'id': 'LFML', 'lat': 43.4367, 'lon': 5.215}],
        'distanceNm': 366, 'trackDeg': 125},
    'level': {'ft': 27000},
    'profile': {'climbFpm': 1800, 'climbKt': 220, 'descentFpm': 1800, 'descentKt': 280, 'tocNm': 62, 'todNm': 78},
}


def _seed(page, base, docs):
    base = base or _W['base']
    page.goto(base + '/frame/manifest.webmanifest')      # same origin, no script of the application runs
    return page.evaluate(_SEED_JS, docs)


def seed_identity(page, trigram='ABC', base=None):
    """device/identity.json (cache policy): the device's trigram."""
    return _seed(page, base, [['device/identity.json', {'trigram': trigram}, 'cache']])


def flight_docs(started=False, trigram='ABC', steps=False, reg=None):
    """The documents of a planned flight; `started=True` adds `started.at` = now (a flight under way); `steps=True` climbs
    to FL310 at NEPIX (a point with `alt_ft`: a level step)."""
    f = json.loads(json.dumps(FLIGHT))
    if reg:
        f['aircraft']['registration'] = reg        # a case of its own: an INVENTED registration (F-GXXX); the default fixture is left as it is
    if steps:
        f['route']['points'][2]['alt_ft'] = 31000
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    if started:
        f['started'] = {'at': now}
    f['updated_at'] = now
    return [['device/identity.json', {'trigram': trigram}, 'cache'], [f'pilot/{trigram}/current_flight.json', f, 'document']]


# A synthetic forecast for the planned flight, written where the shared weather store reads it (cache/weather/<model>/<cell>/<day>.json,
# frame/lib/weather_store.js, ctx.weather): the Weather chip of the map then draws the vertical cut without any network.  The places,
# variables, model and cells are the ones the module itself asks for (section.js / atmo.js), the values a standard atmosphere.
_FORECAST_JS = r"""async (route) => {
  const [Sx, A, W] = await Promise.all([import('/modules/atmosphere/section.js'), import('/modules/atmosphere/atmo.js'),
    import('/frame/lib/weather_store.js')]);
  const pts = route.points.map(p => ({ id: p.id, lat: p.lat, lon: p.lon, alt_ft: 0 }));
  const mid = pts[Math.floor(pts.length / 2)], model = A.modelFor(mid.lat, mid.lon).id, size = W.cellSize(model);
  const vars = Sx.sectionVars(route.levelFt, pts), cells = new Map();
  for (const p of Sx.sectionPlaces(pts)) { const c = W.cellOf(p.lat, p.lon, size); cells.set(c.id, c) }
  const day0 = Date.parse(new Date().toISOString().slice(0, 10)), docs = [];
  const val = (v, h) => {
    const m = /^(.*)_(\d+)hPa$/.exec(v), name = m ? m[1] : v, hm = m ? 44330 * (1 - Math.pow(+m[2] / 1013.25, 0.19029)) : 0;
    const t = { temperature: Math.max(-56, 15 - 0.0065 * hm), relative_humidity: 60, cloud_cover: 30, geopotential_height: hm,
      wind_speed: 15 + hm / 400, wind_direction: 260 + h, temperature_2m: 12, dew_point_2m: 8, pressure_msl: 1015, surface_pressure: 1000,
      cloud_cover_low: 40, cloud_cover_mid: 30, cloud_cover_high: 20, freezing_level_height: 2800, cape: 50, visibility: 20000,
      precipitation: 0, wind_speed_10m: 8, wind_direction_10m: 270 }[name];
    return t == null ? 0 : t;
  };
  for (const c of cells.values()) for (let d = 0; d < 2; d++) {
    const day = new Date(day0 + d * 864e5).toISOString().slice(0, 10), times = Array.from({ length: 24 }, (_, h) => (day0 + d * 864e5) / 1000 + h * 3600);
    const vs = {}; for (const v of vars) vs[v] = times.map((_, h) => val(v, h));
    docs.push([W.PREFIX + model + '/' + c.id + '/' + day + '.json', { schema: 1, model, cell: c.id, size, lat: c.lat, lon: c.lon,
      elevation: 100, day, times, vars: vs, refused: [], run: null, at: Date.now() }, 'cache']);
  }
  return docs;
}"""


def seed_forecast(page, base=None, route=None, level_ft=27000):
    """cache/weather/**: a synthetic forecast for the planned flight of FLIGHT (see _FORECAST_JS); returns the number of files."""
    base = base or _W['base']
    page.goto(base + '/frame/manifest.webmanifest')
    docs = page.evaluate(_FORECAST_JS, {'points': (route or FLIGHT['route'])['points'], 'levelFt': level_ft})
    return _seed(page, base, docs)


def seed_flight(page, started=False, trigram='ABC', base=None):
    """pilot/<trigram>/current_flight.json (+ the identity that names it): the planned flight, started or not."""
    return _seed(page, base, flight_docs(started, trigram))


def pending_doc(flights=1):
    """cache/flightlog/pending.json, schema 2 (frame/INTEGRATION.md section 10.1)."""
    rows = []
    for i in range(flights):
        rows.append({
            'date': f'2026-10-{23 - i:02d}', 'dep': 'LFRS', 'arr': 'LFML', 'registration': 'F-ZBMC', 'source': 'website',
            'handoff': {'family': 'AIRBORNE', 'values': {
                'metadata.date': f'2026-10-{23 - i:02d}', 'aircraft.0.callsign': 'TEST', 'aircraft.0.type': 'C30J',
                'aircraft.0.registration': 'F-ZBMC', 'navigation.dep': 'LFRS', 'navigation.arr': 'LFML'}}})
    return {'schema': 2, 'updated_at': '2026-10-24T10:00:00Z', 'flights': rows}


def forget(page, paths, base=None):
    """Removes seeded documents (to get a state with a pending flight and no identity, for instance)."""
    base = base or _W['base']
    page.goto(base + '/frame/manifest.webmanifest')
    return page.evaluate("""async (paths) => {
      const db = await new Promise((res, rej) => { const r = indexedDB.open('sogFrame'); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error) });
      await new Promise((res, rej) => { const tx = db.transaction('docs', 'readwrite'); for (const p of paths) tx.objectStore('docs').delete(p);
        tx.oncomplete = res; tx.onerror = () => rej(tx.error) });
      db.close(); return paths.length }""", paths)


def seed_pending(page, flights=1, base=None):
    """cache/flightlog/pending.json (cache policy): `flights` reports still to write."""
    return _seed(page, base, [['cache/flightlog/pending.json', pending_doc(flights), 'cache']])


# ---- seeds of the journeys (PLAN.md section N) -------------------------------------------------------------------------
def seed_plan(page, started=False, trigram='ABC', base=None):
    """A complete flight plan: the planned flight (started or not) AND the published base that knows its aerodromes and
    points (`aero_docs(airfields=True)`), so that fuel can read the route again by itself (typed route, "Démarrer le vol"
    re-reading the weather and the route) instead of only finding it in the record."""
    return _seed(page, base, flight_docs(started, trigram) + aero_docs(airfields=True))


_REGS = ('F-ZBMA', 'F-ZBMB', 'F-ZBMC', 'F-ZBMD', 'F-ZBME')


def flight_rows(n=3, reports=2):
    """The `n` flights of the journeys' flight log, most recent first, one per day over the last days (UTC), each with its
    callsign, registration, block minutes (60, 90, 120...) and `report`: the `reports` first have a report of their own, the
    others only have a line of the website log (they lack a report)."""
    today = datetime.datetime.now(datetime.timezone.utc).date()
    rows = []
    for i in range(n):
        h, dur = 9 + i, 60 + 30 * i
        end = (h * 60 + dur)
        rows.append({'date': (today - datetime.timedelta(days=i + 1)).isoformat(), 'time': f'{h:02d}:00', 'durationMin': dur,
                     'landing': f'{end // 60 % 24:02d}:{end % 60:02d}', 'callsign': f'TEST {i + 1}', 'registration': _REGS[i % len(_REGS)],
                     'type': 'C30J', 'dep': 'LFRS', 'arr': 'LFML', 'mission': 'TRANSPORT', 'report': i < reports})
    return rows


def flights_docs(n=3, reports=2, trigram='ABC'):
    """Documents of `n` flights (flight_rows): all of them in the website log (`pilot/<trigram>/site_log.json`, schema 1), and
    the `reports` first also as reports of their own (`cr/reports/<year>/<id>.json`, `sog-report/1`): flightlog merges them
    (the report wins), so `n - reports` flights lack a report and flightlog publishes them as pending itself."""
    rows = flight_rows(n, reports)
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    docs = [[f'pilot/{trigram}/site_log.json', {
        'schema': 1, 'updated_at': now, 'by': 'website',
        'entries': [{k: r[k] for k in ('date', 'time', 'durationMin', 'callsign', 'registration', 'type', 'dep', 'arr', 'mission')}
                    | {'trigram': trigram, 'variant': ''} for r in rows]}, 'document']]
    for i, r in enumerate(rows):
        if not r['report']:
            continue
        cid = f'AIRLIFT-{r["date"][:4]}-{i + 1:03d}'
        docs.append([f'cr/reports/{r["date"][:4]}/{cid}.json', {
            'schema': 'sog-report/1', 'family': 'AIRLIFT', 'by': trigram, 'updated_at': now,
            'metadata': {'date': r['date'], 'missionId': cid, 'reportedBy': trigram},
            'aircraft': [{'callsign': r['callsign'], 'type': r['type'], 'registration': r['registration']}],
            'navigation': {'dep': r['dep'], 'arr': r['arr']},
            'timeline': {'takeoff': r['time'], 'landing': r['landing'], 'tz': 'Z'},
            'statistics': {'blockMinutes': r['durationMin']}}, 'document'])
    return docs


def seed_flights(page, n=3, reports=2, trigram='ABC', base=None):
    """The flight log of a pilot: `n` flights, `reports` of them with a report (see flights_docs); returns the rows
    (flight_rows) so that a case can compute the totals it expects.  The identity is seeded with them."""
    _seed(page, base, [['device/identity.json', {'trigram': trigram}, 'cache']] + flights_docs(n, reports, trigram))
    return flight_rows(n, reports)


# JavaScript (argument: a module name) returning the box of the map area of a fixed module's root: the first child that
# grows (flex-grow > 0, at least 40 px high), else the first visible one (frame/INTEGRATION.md section 9.3, placement).
MAP_JS = """(m) => { const root = document.querySelector('[data-module="' + m + '"]');
  const kids = [...root.children].filter(c => c.offsetHeight >= 40 && getComputedStyle(c).position !== 'absolute');
  const el = kids.find(c => getComputedStyle(c).flexGrow > 0) || kids[0]; return window.__t.box(el) }"""

# ------------------------------------------------------------------------------------------------------ page helpers
# Installed on every page: small measuring functions, so that a case reads boxes with one round trip.
_HELPERS_JS = r"""
window.__t = (() => {
  const q = (s, root) => (root || document).querySelector(s);
  const qa = (s, root) => [...(root || document).querySelectorAll(s)];
  const shown = e => {
    if (!e) return false;
    const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && cs.display !== 'none' && cs.visibility !== 'hidden';
  };
  const box = e => {
    if (!e) return null;
    const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    return { x: r.left, y: r.top, w: r.width, h: r.height, l: r.left, t: r.top, r: r.right, b: r.bottom,
             display: cs.display, shown: shown(e), text: (e.textContent || '').trim().slice(0, 200) };
  };
  // every floating notification ever asked (text), whatever its lifetime and whether it waited its turn (one at a time on a phone, SOG-0131): window.__notes, from the frame's event
  window.__notes = [];
  window.addEventListener('frame-note', e => window.__notes.push(((e.detail.text || '') + (e.detail.label || '')).trim()));
  // every floating notification actually put in the page (#fNotes), in the order shown: window.__shown (what was ASKED is __notes, what was SHOWN is here: a queue that never shows a note is seen)
  window.__shown = [];
  new MutationObserver(ms => { for (const m of ms) for (const n of m.addedNodes) if (n.nodeType === 1 && n.classList.contains('f-note')) window.__shown.push((n.querySelector('span')?.textContent || '').trim()); })
    .observe(document, { childList: true, subtree: true });
  return { q, qa, shown, box };
})();
"""

STUB_STYLE = json.dumps({'version': 8, 'name': 'test', 'sources': {'base': {
    'type': 'geojson', 'data': {'type': 'FeatureCollection', 'features': []},
    'attribution': '<a href="https://openfreemap.org">OpenFreeMap</a> © OpenMapTiles Data from OpenStreetMap'}},
    'layers': [{'id': 'background', 'type': 'background', 'paint': {'background-color': '#e8eef3'}},
               {'id': 'none', 'type': 'fill', 'source': 'base', 'paint': {'fill-color': '#ccc'}}]})

# The same stub for the NIGHT tone: the map asks the style `/styles/dark` at night (modules/maps/lib/map_base.js STYLE_NIGHT), and a stub left light made the signs and codes of the
# night map unreadable on a capture (the ergonomist, 23 Dec 2026): a dark background, of the dark of the real night base, so that a night capture proves something.
STUB_STYLE_NIGHT = json.dumps({'version': 8, 'name': 'test-night', 'sources': {'base': {
    'type': 'geojson', 'data': {'type': 'FeatureCollection', 'features': []},
    'attribution': '<a href="https://openfreemap.org">OpenFreeMap</a> © OpenMapTiles Data from OpenStreetMap'}},
    'layers': [{'id': 'background', 'type': 'background', 'paint': {'background-color': '#0f1317'}},
               {'id': 'none', 'type': 'fill', 'source': 'base', 'paint': {'fill-color': '#1b2229'}}]})


def stub_style_for(url):
    """The stub style that answers a request of a base map style: dark for `/styles/dark` (the night base), the light one for any other."""
    return STUB_STYLE_NIGHT if '/styles/dark' in url else STUB_STYLE

# Console errors that are not the page's fault: blocked network (tiles, CDN, the launcher's endpoints under /__).
_NET_RE = re.compile(r'net::ERR_|ERR_BLOCKED|ERR_INTERNET|ERR_NAME|ERR_CONNECTION|ERR_FAILED|ERR_ABORTED|android\.clients\.google\.com'
                     r'|tile|openfreemap|versatiles|amazonaws|unpkg|jsdelivr|cdnjs|open-meteo', re.I)
_CODE_EXT = ('.js', '.mjs', '.css', '.html')


ASSERT_TRACE_ENV = 'SOG_ASSERT_TRACE'      # '1' (run.py --trace-asserts): every check is noted in the result of its run (res['asserts']), to compare a case before and after a rewrite
TRACE_CUT = 120                            # each piece of a noted check is cut to this length


class Asserts:
    """Assertions shared by the browser context and the static one: each raises Fail with the measured value, the expected one
    and the rule.  With SOG_ASSERT_TRACE=1 each check is also noted, in order, as [kind, label, expected, verdict, measured]
    (`asserts`): two runs of the same case check the same things when their lists agree on the first four fields
    (assert_trace.py); the measured value is said, not compared (it may carry a time)."""

    def _note(self, kind, label, expected, ok, measured):
        """Notes one check when the trace is asked (read at each call: a worker inherits the environment of its pass)."""
        if os.environ.get(ASSERT_TRACE_ENV) != '1':
            return
        cut = lambda v: (v if isinstance(v, str) else repr(v))[:TRACE_CUT]
        self.__dict__.setdefault('asserts', []).append([kind, cut(label), cut(expected), bool(ok), cut(measured)])

    def eq(self, measured, expected, rule='', tol=0, what=''):
        pre = f'{what}: ' if what else ''
        if isinstance(expected, (int, float)) and isinstance(measured, (int, float)):
            good = abs(measured - expected) <= tol
            self._note('eq', what or rule, f'{_r(expected)}' + (f' ± {tol}' if tol else ''), good, _r(measured))
            if not good:
                raise Fail(f'{pre}{_r(measured)}', f'{_r(expected)}' + (f' ± {tol}' if tol else ''), rule)
        else:
            self._note('eq', what or rule, expected, measured == expected, measured)
            if measured != expected:
                raise Fail(f'{pre}{measured!r}', f'{expected!r}', rule)

    def ok(self, cond, measured, expected, rule='', what=''):
        self._note('ok', what or rule, expected, cond, measured)
        if not cond:
            raise Fail(f'{what}: {measured}' if what else measured, expected, rule)

    def le(self, measured, limit, rule='', what=''):
        self._note('le', what or rule, f'<= {_r(limit)}', not measured > limit, _r(measured))
        if measured > limit:
            raise Fail(f'{what + ": " if what else ""}{_r(measured)}', f'<= {_r(limit)}', rule)

    def ge(self, measured, limit, rule='', what=''):
        self._note('ge', what or rule, f'>= {_r(limit)}', not measured < limit, _r(measured))
        if measured < limit:
            raise Fail(f'{what + ": " if what else ""}{_r(measured)}', f'>= {_r(limit)}', rule)

    def skip(self, reason):
        raise Skip(reason)


class Ctx(Asserts):
    """What a case receives.  `page`, `design`, `width`, `lang`, `tone`, plus helpers.  Nothing is hidden: a case may
    use `page` (a Playwright page) directly."""

    def __init__(self, page, context, base, case, width, design, lang, tone):
        self.page, self.context, self.base, self.case = page, context, base, case
        self.width, self.design, self.lang, self.tone = width, design, lang, tone
        self.phone = 0 < width <= 760
        self.cur_step = ''                     # journey cases: the step being walked ("P3 step 4 (open #report)"), named in a failure
        self.skipped_steps = []                # journey cases: steps that need a network or a backend the suite lacks, with the reason
        self.errors = []                       # JavaScript errors and failed code files since the page opened
        self.stacks = {}                       # index in `errors` -> the first frames of the stack of that page error (stack_lines)
        self.launcher_state = None             # what `open` remembers of the launcher by default (c.launcher(state) changes it for the rest of the case)
        self.warnings = []                     # not failures: things worth reading in a report
        self.height = PHONE[1] if self.phone else SCREEN[1]
        guard_waits(page)
        context.on('page', guard_waits)            # a page the page opens: the same guard
        page.on('pageerror', self._pageerror)
        page.on('console', self._console)
        page.on('response', self._response)

    # -- error capture
    def _pageerror(self, e):
        """A JavaScript error of the page: the message goes to `errors` (as always), the first frames of its stack to `stacks` under the same index."""
        frames = stack_lines(getattr(e, 'stack', None))
        if frames:
            self.stacks[len(self.errors)] = frames
        self.errors.append('pageerror: ' + str(e)[:300])

    def error_stacks(self, k=3):
        """[{'error': the message, 'stack': [frames]}] for the first `k` page errors that carried a stack: what a red keeps to be investigated."""
        return [{'error': self.errors[i][:160], 'stack': self.stacks[i]} for i in sorted(self.stacks)[:k]]

    def _console(self, m):
        if m.type != 'error':
            return
        text, url = m.text or '', (m.location or {}).get('url', '') or ''
        if text.startswith('Failed to load resource'):
            return                               # judged by `_response` (status, host, file type)
        if _NET_RE.search(text) or _NET_RE.search(url):
            return
        self.errors.append('console.error: ' + text[:300])

    def _response(self, r):
        u = urlparse(r.url)
        if r.status < 400 or u.hostname not in ('127.0.0.1', 'localhost'):
            return
        if u.path.startswith('/__') or not u.path.lower().endswith(_CODE_EXT):
            return                               # data endpoints a launcher would answer: not a page error
        self.errors.append(f'missing file {r.status}: {u.path}')

    # -- journeys (PLAN.md section N): a journey case walks numbered steps and says which one broke
    def step(self, journey, n, name):
        """Names the step about to be walked; a failure from here on is reported as "<journey> step <n> (<name>): ..."."""
        self.cur_step = f'{journey} step {n} ({name})'

    def skip_step(self, reason):
        """The current step cannot be done in this suite (no network, no backend): it is recorded with its reason, shown in the
        report under the case, and the case goes on; it is never a silent pass."""
        self.skipped_steps.append(f'{self.cur_step}: {reason}')

    def stepped(self, text):
        return f'{self.cur_step}: {text}' if self.cur_step else str(text)

    def check_errors(self):
        if self.errors:
            raise Fail(self.errors[0] + (f' (+{len(self.errors) - 1} more)' if len(self.errors) > 1 else ''),
                       'no JavaScript error from load to the end of the case',
                       'pages rechargées, sans erreur JavaScript (CLAUDE.md, before each commit, 3)')

    # -- navigation and seeding
    def open(self, target='fuel', flight=False, started=False, trigram='ABC', pending=0, wait=True, steps=False, aero=False,
             tone=None, airfields=False, flights=0, reports=0, forecast=False, docs=(), airspaces=(), airways=(), aero_extra=None, identity=None,
             app=None, launcher=None, level=2, tutorial=True, reg=None):
        """Seeds the cache, then loads `frame/index.html#<target>` and waits for the screen.  `target` is the part after
        '#', e.g. 'maps', 'help?m=maps', 'settings'.  Always seeded: the design and tone of the run (device/design.json,
        which the frame applies over the localStorage mirror; `tone` overrides the run's) and a trigram (`trigram=''`: none,
        and the frame then asks for one in a notification that covers the bottom of the screen).  `flight`: the planned flight; `started`: it
        is under way; `pending`: that many reports still to write; `airfields`: the published base also knows the aerodromes and
        points of the seeded route (seed_plan); `flights` / `reports`: a flight log of that many flights, `reports` of them with
        a report (seed_flights); `forecast`: a synthetic forecast of the seeded flight in the weather store (seed_forecast);
        `docs`: more documents [[path, value, policy], ...]; `airspaces`: more airspaces for the published base (implies `aero`);
        `airways`: airway segments for the published base (implies `aero`; `synthetic_airways()`); `aero_extra`: more of the published base
        (implies `aero`; see aero_docs, D27's LFQN); `identity`: more keys of the device identity (e.g. `{'simbrief': '12345'}`);
        `level`: the usage level of the device (`device/level.json`, 1 discovery, 2 everyday, 3 full): 2 by default, so that a case keeps the screen of an everyday device whatever the level of a device that has NO level yet (the first start of a new device is level 1); None: nothing is seeded, the device is new; `tutorial`: True (the default) seeds `device/tutorial.json` `{done: true}` so that the tutorial of the first start never covers the page; False: nothing is seeded (the cases of the tutorial); a document of `docs=` for the same path wins; `app`: the application of the frame (`?app=maintenance`; none: Pilot); `launcher`: what the device remembers of its launcher when the page starts (`sog.launcher.seen`,
        written at EVERY open: see _LAUNCHER_JS) — None: what the detection returns now (the fake launcher of the case answers /__setup/status: present, else none);
        'present' / 'none' / 'unseen' (the key absent: the frame waits for the detection, 600 ms at most) / a dict (fields of « present » replaced); False: leave it to the case."""
        docs = [['device/design.json', {'design': self.design, 'tone': tone or self.tone}, 'cache']] + [list(d) for d in docs]
        if level is not None and not any(d[0] == 'device/level.json' for d in docs):
            docs.append(['device/level.json', {'level': level}, 'cache'])
        if tutorial and not any(d[0] == 'device/tutorial.json' for d in docs):
            docs.append(['device/tutorial.json', {'done': True}, 'cache'])
        if trigram:
            docs.append(['device/identity.json', {'trigram': trigram, **(identity or {})}, 'cache'])
        if flight:
            docs += flight_docs(started, trigram or 'ABC', steps, reg)
        if aero or airfields or airspaces or airways or aero_extra:
            docs += aero_docs(airfields=airfields, airspaces_extra=airspaces, airways=airways, extra=aero_extra)
        if flights and trigram:
            docs += flights_docs(flights, reports, trigram)
        if pending:
            docs.append(['cache/flightlog/pending.json', pending_doc(pending), 'cache'])
        _seed(self.page, self.base, docs)
        self.remember_launcher(launcher)
        if forecast:
            seed_forecast(self.page, self.base)
        self.page.goto(f'{self.base}/frame/index.html{"?app=" + app if app else ""}#{target}', wait_until='load')
        if wait:
            self.ready(target, sheet=flight)

    def remember_launcher(self, state=None):
        """Writes `sog.launcher.seen` on the page the case is on (a page of the origin): `state` as `open(launcher=)`; None takes the state of `c.launcher(...)` (auto: the detection now)."""
        state = self.launcher_state if state is None else state
        args = launcher_args(state)
        if args is None:
            return
        got = self.page.evaluate(_LAUNCHER_JS, [args[0], args[1], LAUNCHER_PROBE_MS])
        if got == 'late':
            self.warnings.append(f'launcher: /__setup/status did not answer within {LAUNCHER_PROBE_MS} ms at open: the memory is left unseen (the frame waits for the detection)')
        return got

    def launcher(self, state):
        """What every later `open` of the case remembers of the launcher (`open(launcher=)` for one open): 'present', 'none', 'unseen', a dict, 'auto' (the default: what the
        detection would return), False (the case writes the key itself).  Written at once when the page is on the origin of the suite."""
        launcher_args(state)
        self.launcher_state = state
        if state not in (False, 'keep') and self.page.url.startswith(self.base):
            self.remember_launcher(state)

    def slow_launcher(self, ms):
        """/__setup/status of the fake launcher answers `ms` late (the detection of a launcher reached through a relay or a phone) — put AFTER the routes of the case (the last route
        registered is asked first; it holds, then passes the request on).  The probe of `open` (header x-sog-probe) is not held: the memory is what the launcher answers, not when."""
        def held(route):
            if urlparse(route.request.url).path.endswith('/__setup/status') and not route.request.headers.get('x-sog-probe'):
                self.page.wait_for_timeout(ms)
            route.fallback()
        self.context.route(re.compile(r'/__setup/status'), held)

    def ready(self, target, sheet=False):
        """Waits for the screen of `target` to be drawn: its module root, and its overlay when it is fixed (the sheet
        is not awaited: a map without a flight has none)."""
        name = re.match(r'[a-z]+', target).group(0) if target else ''
        p = self.page
        if name in ('maps', 'atmosphere', 'fuel', 'report', 'flightlog'):
            p.wait_for_function(f"!!document.querySelector('[data-module=\"{name}\"]')", timeout=20000)
        else:
            p.wait_for_function("!!document.querySelector('#fView > *')", timeout=20000)
        if name in ('maps', 'atmosphere'):
            p.wait_for_function("""() => { const o = document.querySelector('.f-overlay');
                return o && o.getBoundingClientRect().width > 0 }""", timeout=20000)
            if sheet:
                p.wait_for_function("() => { const s = document.querySelector('.f-sheet-panel'); return s && s.getBoundingClientRect().height > 0 }", timeout=20000)
        if name == 'fuel':                       # mounted for good: the body is inert while the current flight is being read
            p.wait_for_function("() => { const b = document.querySelector('[data-module=fuel] [data-body]'); return !!b && !b.inert }", timeout=20000)
        self.settle()

    def settle(self, quiet=350, timeout=6000):
        """Waits until the overlay, the sheet panel and the header stop moving (heights transition for 200 ms)."""
        js = """(quiet) => new Promise(res => {
          const sel = ['.f-head', '.f-overlay', '.f-sheet-panel', '#fTabs'];
          const key = () => sel.map(s => { const e = document.querySelector(s); if (!e) return '-'; const r = e.getBoundingClientRect();
            return [r.left, r.top, r.width, r.height].map(Math.round).join(',') }).join('|');
          let last = key(), since = performance.now();
          const tick = () => { const k = key(); if (k !== last) { last = k; since = performance.now() }
            if (performance.now() - since >= quiet) res(true); else setTimeout(tick, 50) };
          tick(); setTimeout(() => res(false), %d);
        })""" % timeout
        return self.page.evaluate(js, quiet)

    def hash(self):
        return self.page.evaluate('location.hash')

    def go(self, target):
        """Changes the address inside the page (a module change, no reload) and waits for the screen."""
        self.page.evaluate('(h) => { location.hash = h }', '#' + target)
        self.ready(target)

    # -- measuring
    def doc(self, path):
        """The JSON document `path` as the frame's cache holds it (IndexedDB `sogFrame`, store `docs`), or None."""
        return self.page.evaluate("""async (path) => {
          const db = await new Promise((res, rej) => { const r = indexedDB.open('sogFrame'); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error) });
          const row = await new Promise(res => { const q = db.transaction('docs').objectStore('docs').get(path); q.onsuccess = () => res(q.result) });
          db.close(); return row ? JSON.parse(row.text) : null }""", path)

    def js(self, expr, arg=None):
        return self.page.evaluate(expr, arg) if arg is not None else self.page.evaluate(expr)

    def box(self, sel):
        """Box of the first match of `sel` (or None): x, y, w, h, l, t, r, b, display, shown, text."""
        return self.page.evaluate('(s) => window.__t.box(window.__t.q(s))', sel)

    def boxes(self, sel):
        return self.page.evaluate('(s) => window.__t.qa(s).map(window.__t.box)', sel)

    def shown(self, sel):
        return bool(self.page.evaluate('(s) => window.__t.shown(window.__t.q(s))', sel))

    def count(self, sel):
        return self.page.evaluate('(s) => document.querySelectorAll(s).length', sel)

    def grip(self):
        """The grip's label (title): what a bare head says instead of a title (V3 spec 7.1.13)."""
        return self.js("() => (document.querySelector('.f-sheet-head .f-sheet-grip') || {}).title || ''")

    def text(self, sel):
        return self.page.evaluate('(s) => { const e = document.querySelector(s); return e ? e.textContent.trim() : null }', sel)

    def attr(self, sel, name):
        return self.page.evaluate('([s, n]) => { const e = document.querySelector(s); return e ? e.getAttribute(n) : null }', [sel, name])

    def style(self, sel, prop):
        return self.page.evaluate('([s, p]) => { const e = document.querySelector(s); return e ? getComputedStyle(e)[p] : null }', [sel, prop])

    def var(self, name, sel=':root'):
        """Computed value of a custom property (e.g. '--f-head-h')."""
        return self.page.evaluate('([s, n]) => getComputedStyle(document.querySelector(s)).getPropertyValue(n).trim()', [sel, name])

    def px(self, name, sel=':root'):
        """A length custom property, in px (a probe element resolves calc(), %, var())."""
        return self.page.evaluate("""([s, n]) => { const h = document.querySelector(s), p = document.createElement('div');
          p.style.cssText = 'position:absolute;visibility:hidden;width:var(' + n + ');height:0'; h.append(p);
          const w = p.getBoundingClientRect().width; p.remove(); return w }""", [sel, name])

    def doc(self, path):
        """The seeded or written document `path` as the APPLICATION reads it (IndexedDB `sogFrame`: the write that still waits first, then the cached copy), parsed; None when there is none.
        The write that waits comes first because the current flight is HELD (SOG-0279): written at once, kept in the queue until its gesture, so the cached copy alone would not show it."""
        text = self.page.evaluate("""async (p) => { const db = await new Promise((res, rej) => { const r = indexedDB.open('sogFrame');
            r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error) });
          const get = st => new Promise(res => { const q = db.transaction(st).objectStore(st).get(p); q.onsuccess = () => res(q.result); q.onerror = () => res(null) });
          const pend = await get('pending'), row = pend && typeof pend.text === 'string' ? pend : await get('docs');
          db.close(); return row && typeof row.text === 'string' ? row.text : null }""", path)
        try:
            return json.loads(text) if text else None
        except ValueError:
            return None

    def doc_paths(self, prefix):
        """Paths of the cached documents that start with `prefix`."""
        return self.page.evaluate("""async (pre) => { const db = await new Promise((res, rej) => { const r = indexedDB.open('sogFrame');
            r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error) });
          const rows = await new Promise(res => { const q = db.transaction('docs').objectStore('docs').getAllKeys(); q.onsuccess = () => res(q.result); q.onerror = () => res([]) });
          db.close(); return rows.filter(k => String(k).startsWith(pre)) }""", prefix)

    def until_doc(self, path, test, what='', timeout=6000):
        """Waits until `test(document)` holds for the cached document `path` (None while it does not exist); returns it.  Fail with
        the last value read when it never does (a write the application owes: the 300 ms debounce of fuel, flightlog's publication)."""
        end = time.time() + timeout / 1000
        last = None
        while True:
            last = self.doc(path)
            try:
                if test(last):
                    self._note('until_doc', what or path, 'true', True, '')
                    return last
            except Exception:
                pass
            if time.time() > end:
                self._note('until_doc', what or path, 'true', False, json.dumps(last, ensure_ascii=False)[:TRACE_CUT])
                raise Fail(f'{path} never became: {what or "the expected value"}; last read: {json.dumps(last, ensure_ascii=False)[:160]}', what or 'the expected document')
            self.page.wait_for_timeout(150)

    def note_log(self):
        """Texts of every notification added since the page opened (a toast lives 6 s: the log keeps them)."""
        return self.page.evaluate('window.__notes || []')

    def notes(self):
        """Texts of the frame's floating notifications (#fNotes)."""
        return self.page.evaluate("[...document.querySelectorAll('#fNotes .f-note')].map(n => n.textContent.trim())")

    def pick(self, by_lang, default=None):
        """The string of the run's language out of a {fr, en, de, es} dict."""
        return by_lang.get(self.lang, by_lang.get('fr') if default is None else default)

    # -- acting
    def tap(self, target, timeout=5000):
        """Touch on a phone, click on a screen, with Playwright's actionability checks: an element covered by
        another one makes the case fail (the tap would not reach it)."""
        loc = self.page.locator(target).first if isinstance(target, str) else target
        try:   # a verb under the folded « Plus » of the base panel: the fold is opened first, as a finger would
            loc.evaluate("el => { const d = el.closest('details[data-verbs-more]'); if (d) d.open = true }", timeout=800)
        except Exception:
            pass
        try:
            loc.tap(timeout=timeout) if self.phone else loc.click(timeout=timeout)
        except Exception as e:                     # Playwright TimeoutError: not visible, covered, unstable
            raise Fail(f'cannot {"tap" if self.phone else "click"} {target}: {str(e).splitlines()[0][:160]}',
                       'the control is visible, enabled and not covered', 'touch reach') from None
        self.page.wait_for_timeout(120)

    def key(self, name):
        self.page.keyboard.press(name)
        self.page.wait_for_timeout(150)

    def wait(self, ms=200):
        self.page.wait_for_timeout(ms)

    # What a wait that gives up says of the page (SOG-0594, « instable sous charge » is not a cause): the bounds are the ergonomist's: the address, readyState,
    # at most five of the errors already captured, the visible text and the frame's notifications, EACH CUT; never the content of localStorage, sessionStorage
    # or IndexedDB, never a header of a request.
    SNAP_TEXT, SNAP_ERRORS, SNAP_NOTES = 200, 5, 3

    def snapshot(self):
        """One bounded line on the state of the page, for the failure of a wait; never raises."""
        try:
            s = self.page.evaluate(r"""([n, k]) => { const cut = (x, m) => String(x == null ? '' : x).replace(/\s+/g, ' ').trim().slice(0, m);
              return { url: cut(location.href, 160), ready: document.readyState, text: cut(document.body ? document.body.innerText : '', n),
                       notes: [...document.querySelectorAll('#fNotes .f-note')].slice(0, k).map(e => cut(e.textContent, 100)) } }""", [self.SNAP_TEXT, self.SNAP_NOTES])
        except Exception as e:
            return f'page unreadable ({type(e).__name__})'
        errs = [e[:120] for e in self.errors[:self.SNAP_ERRORS]]
        more = f' (+{len(self.errors) - self.SNAP_ERRORS} more)' if len(self.errors) > self.SNAP_ERRORS else ''
        return f"page {s['url']} · readyState {s['ready']} · errors {errs}{more} · notes {s['notes']} · text «{s['text']}»"

    def until(self, expr, arg=None, timeout=4000, what='', diag=''):
        """Waits for a JavaScript predicate; Fail if it never holds (the failure carries a bounded snapshot of the page, `snapshot()`).
        `diag`: a JavaScript expression (synchronous) giving the state the wait depends on, read when the wait gives up and said in the
        failure (JSON, cut to 400 characters; an expression that throws says so) — for the waits whose cause of a red under load is not known."""
        refuse_async_predicate(expr)
        try:
            self.page.wait_for_function(expr, arg=arg, timeout=timeout)
            self._note('until', what or expr, 'true', True, '')
        except Exception:
            self._note('until', what or expr, 'true', False, f'not within {timeout} ms')
            raise Fail(f'never true within {timeout} ms: {what or expr[:80]} — {self.snapshot()}{self._diag(diag)}', 'it becomes true') from None

    def _diag(self, diag):
        """The state asked by `until(diag=)`, one bounded piece; never raises."""
        if not diag:
            return ''
        try:
            v = self.page.evaluate(f'() => JSON.stringify(({diag}))')
        except Exception as e:
            return f' · state unreadable ({type(e).__name__})'
        return f' · state {str(v)[:400]}'

    def quiet(self, expr, arg=None, quiet=500, timeout=8000):
        """Waits until the value of a JavaScript expression stops changing for `quiet` ms (it is read every 50 ms, compared as JSON)
        and returns that value: a state to wait on instead of a fixed pause, for "nothing else happens" checks (the number of
        notifications, a list of options).  Fail if it keeps changing for `timeout` ms."""
        js = """([src, arg, quiet, timeout]) => new Promise((res, rej) => {
          const read = () => { try { return JSON.stringify((new Function('arg', 'return (' + src + ')'))(arg)) } catch (e) { return 'ERR ' + e } };
          let last = read(), since = performance.now(); const t0 = since;
          const tick = () => { const v = read(), now = performance.now();
            if (v !== last) { last = v; since = now }
            if (now - since >= quiet) res(last === undefined ? null : JSON.parse(last));
            else if (now - t0 > timeout) rej(new Error('still changing: ' + last)); else setTimeout(tick, 50) };
          tick() })"""
        try:
            return self.page.evaluate(js, [expr, arg, quiet, timeout])
        except Exception as e:
            raise Fail(f'never quiet within {timeout} ms: {expr[:80]} ({str(e).splitlines()[0][:80]})', f'unchanged for {quiet} ms') from None

    def shot(self, name, force=False):
        """Writes tests/v3/shots/<name> and returns its path ('' when nothing is written).  Captures are read in French only
        (ESSAIS_REGLES, 26/11, point 5; the ergonomist, 24/12/2026: every French run is kept, night and every design included):
        in a run in another language nothing is written, unless SOG_SHOTS=all (run.py --shots all), the case uses the path it is
        given back (SHOTS_KEPT_BY), or `force` (the capture of a failure, A1).  No verdict depends on a capture."""
        if not force and self.lang != 'fr' and os.environ.get(SHOTS_ENV) != 'all' and self.case.id not in SHOTS_KEPT_BY:
            return ''
        SHOTS.mkdir(exist_ok=True)
        path = SHOTS / name
        try:
            self.page.screenshot(path=str(path))
            return f'tests/v3/shots/{name}'
        except Exception:
            return ''

    def mark(self, sel, text, attr='title'):
        """Selector of the element of `sel` whose `attr` (or text) equals `text` once all kinds of spaces (the frame puts a
        narrow no-break space before ':' in French) are collapsed; Fail if there is none."""
        ok = self.page.evaluate("""([sel, text, attr]) => { const n = s => (s || '').replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim();
          document.querySelectorAll('[data-t-mark]').forEach(e => e.removeAttribute('data-t-mark'));
          const e = [...document.querySelectorAll(sel)].find(e => n(attr === 'text' ? e.textContent : e.getAttribute(attr)) === n(text));
          if (e) e.setAttribute('data-t-mark', '1'); return !!e }""", [sel, text, attr])
        if not ok:
            raise Fail(f'no {sel} with {attr} {text!r}', 'a control with the expected label in the language of the run')
        return '[data-t-mark="1"]'

    def pixels(self, points):
        """Colours (r, g, b) of the pixels `points` ([(x, y), ...], CSS pixels of the window) as drawn, from a screenshot."""
        return png_rgb(self.page.screenshot(scale='css'), [(int(x), int(y)) for x, y in points])

    def drag(self, sel, dy, steps=20, step_ms=50):
        """Slow pointer drag of the centre of `sel` by `dy` px (slower than the 0.8 px/ms flick of the sheet, so the release
        snaps to the nearest position)."""
        b = self.box(sel)
        if not b or not b['shown']:
            raise Fail(f'cannot drag {sel}: not displayed', 'a visible handle')
        x, y = b['x'] + b['w'] / 2, b['y'] + b['h'] / 2
        m = self.page.mouse
        m.move(x, y)
        m.down()
        for i in range(1, steps + 1):
            m.move(x, y + dy * i / steps)
            self.page.wait_for_timeout(step_ms)
        m.up()
        self.page.wait_for_timeout(450)


# Where the seconds of a run go (24/12/2026, the optimisation of the cases, lot 0): each helper below adds its OWN time to
# `c.t[name]` (a helper called by another one, e.g. `settle` inside `open`, is counted once, under itself); the run gives the
# sums in res['t'] with the creation of its context and its close, run.py sums them per case and per pass.  No verdict depends
# on it: a wrapper only reads the clock.
TIMED = ('open', 'ready', 'settle', 'wait', 'tap', 'key', 'drag', 'shot', 'until', 'until_doc', 'quiet', 'pixels', 'js')


def _timed(name, fn):
    def run(self, *a, **k):
        stack = self.__dict__.setdefault('_t_stack', [])
        stack.append(0.0)                      # the time of the timed helpers this one calls
        t0 = time.perf_counter()
        try:
            return fn(self, *a, **k)
        finally:
            spent = time.perf_counter() - t0
            inner = stack.pop()
            t = self.__dict__.setdefault('t', {})
            t[name] = t.get(name, 0.0) + spent - inner
            if stack:
                stack[-1] += spent
    run.__name__, run.__doc__, run.__wrapped__ = fn.__name__, fn.__doc__, fn
    return run


for _name in TIMED:
    setattr(Ctx, _name, _timed(_name, getattr(Ctx, _name)))


def png_rgb(data, points):
    """Colours (r, g, b) of the pixels `points` ([(x, y), ...]) of a PNG (8 bits, RGB or RGBA, not interlaced: what Playwright writes),
    decoded with the standard library only."""
    assert data[:8] == b'\x89PNG\r\n\x1a\n', 'not a PNG'
    pos, idat, w = 8, b'', 0
    while pos < len(data):
        n, kind = struct.unpack('>I4s', data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if kind == b'IHDR':
            w, h, depth, ctype, _, _, inter = struct.unpack('>IIBBBBB', body)
            assert depth == 8 and ctype in (2, 6) and inter == 0, f'unsupported PNG ({depth} bits, type {ctype}, interlace {inter})'
        elif kind == b'IDAT':
            idat += body
        pos += 12 + n
    bpp = 3 if ctype == 2 else 4
    raw, stride, rows, prev = zlib.decompress(idat), w * bpp, [], bytearray(w * bpp)
    for y in range(h):
        f, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(line)
        prev = line
    return [tuple(rows[y][x * bpp:x * bpp + 3]) for x, y in points]


def _r(v):
    return round(v, 2) if isinstance(v, float) else v


# ------------------------------------------------------------------------------------------------------ one run
def init_script(design, tone, lang):
    d = json.dumps({'design': design, 'tone': tone})
    return (f"try {{ localStorage.setItem('sogFrame:design', {json.dumps(d)}); "
            f"localStorage.setItem('sogFrame:lang', {json.dumps(lang)}) }} catch (e) {{}}")


def _client_without_early_polls(route):
    """Serves frame/lib/launcher.js with FIRST_POLLS_MS emptied (see run_one)."""
    # the page asks with its cache validators (If-None-Match, If-Modified-Since): the real launcher answers 304 with NO body, and the bench would see no declaration. The bench asks for the whole file.
    r = route.fetch(headers={k: v for k, v in route.request.headers.items() if k.lower() not in ('if-none-match', 'if-modified-since')})
    body, n = re.subn(r'(export const FIRST_POLLS_MS = )\[[^\]]*\]', r'\1[]', r.text(), count=1)
    if n != 1:  # the declaration changed its form: the bench would serve the early reads to every case, without saying so
        raise RuntimeError('tests/v3/lib.py: FIRST_POLLS_MS is not declared as « export const FIRST_POLLS_MS = [...] » in frame/lib/launcher.js: the bench cannot empty it')
    route.fulfill(response=r, body=body)


# ------------------------------------------------------------------------------------------------------ the network is cut (BUGS / Sécurisation, 22 Dec 2026, after ten real requests to the SIA)
def net_guard():
    """tools/net_guard.py (Sécurisation) once the network of THIS process is cut: nothing but this computer answers, and the processes it starts inherit the cut through their
    environment.  Done at the start of a pass (run.py) and of every worker (worker_init: a spawned process does not inherit the patch of Python, only the environment)."""
    if str(ROOT / 'tools') not in sys.path:
        sys.path.insert(0, str(ROOT / 'tools'))
    import net_guard as NG
    NG.cut(())
    return NG


def _attempts(clear=False):
    """The hosts this process tried to reach and was refused (net_guard.attempts, written by BUGS: the host alone), [] while the function does not exist yet."""
    try:
        import net_guard as NG
    except ImportError:
        return []
    fn = getattr(NG, 'attempts', None)
    return list(fn(clear=clear)) if fn else []


def attempts_known():
    """Does the guard tell the attempts (the rule G2 below can be kept)?  The report says it, so that a pass without it is not taken for a pass that tried nothing."""
    try:
        import net_guard as NG
    except ImportError:
        return False
    return callable(getattr(NG, 'attempts', None))


# ------------------------------------------------------------------------------------------------------ the data of the workstation (the relay and the ergonomist, 23 Dec 2026, D297)
# A case reads a FIXTURE, never the data repository of the workstation (data/ of the checkout, and the one of the main checkout that a worktree of the code finds through the common git
# directory).  An audit hook of Python (it sees open, listdir, scandir, glob, the writes and the removals of THIS process, and can raise) watches every path under a protected root, in two modes:
#   `note`   (on request only, `run.py --data-guard note`, for an inquiry; it was the default until 30 Dec 2026): it NOTES each access, with the kind and the path RELATIVE to the data folder (never a content), and refuses nothing; the run keeps its verdict and
#            carries `data_touched`; report.json and the last line of the pass give the list: the cases to put on a fixture;
#   `refuse` (THE DEFAULT since 30 Dec 2026, the ergonomist: in `note` a case that read the real data was seen only on the last line of a pass, and whoever replayed one case saw nothing): the access raises PermissionError, and `run_one` turns the run into an ERROR « lecture hors fixture : data/… »
#            even when the case swallowed the exception (the same rule as the network, G2).
_DG = {'armed': False, 'roots': [], 'attempts': [], 'lock': None, 'mode': 'refuse'}
_DG_READ = {'os.listdir', 'os.scandir', 'glob.glob'}
_DG_WRITE = {'os.mkdir', 'os.rmdir', 'os.remove', 'os.rename', 'os.chmod', 'os.truncate', 'shutil.rmtree', 'shutil.copyfile', 'shutil.copytree', 'shutil.move', 'shutil.copymode', 'shutil.copystat'}
DATA_GUARD_ENV = 'SOG_BENCH_DATA_GUARD'            # how the mode reaches the workers of a pass (spawned processes inherit the environment)
# The cases that READ the data of the workstation BY CONSTRUCTION (the real base of a zone, a real ground file): in the default mode (`refuse`) they are left out of the pass, as a visible SKIP with the file and
# the reason, until their owner puts them on a throw-away fixture; `run.py --data-guard note` plays them (an inquiry, the list of what they read goes to the report).  {case id: (what it reads, why)}; measured by the
# `note` pass of 30 Dec 2026 on ce99b14ac6 (paths RELATIVE to data/, never a content).
DATA_READERS = {}      # EMPTY since 30 Dec 2026 (D297 on a ground invented at LFXC, the ten route cases on an invented base): every case reads a fixture; keep it for the next case that reads the real base


import threading as _threading
_DG_BUSY = _threading.local()
_DG_PARENTS = {}                                     # folder as written -> its real folder (one realpath per folder, not per open); emptied at each run, so a link made by a case is seen


def _dg_strip(p):
    """Without the \\\\?\\ prefix that realpath and the system give on Windows (\\\\?\\UNC\\ becomes \\\\)."""
    if p.startswith('\\\\?\\UNC\\'):
        return '\\\\' + p[8:]
    return p[4:] if p.startswith('\\\\?\\') else p


def _dg_abs(p):
    """The REAL absolute path: links and junctions followed (a link outside data/ that points into it, a data/ that is itself a junction to another disk: Synology), the Windows long-path prefix removed.
    The real folder of the parent is cached; the last name is followed only when it is itself a link or a junction."""
    try:
        a = _dg_strip(os.path.abspath(os.fsdecode(p)))
        parent, name = os.path.split(a)
        real = _DG_PARENTS.get(parent)
        if real is None:
            real = _DG_PARENTS[parent] = _dg_strip(os.path.realpath(parent))
        full = os.path.join(real, name) if name else real
        if name:                                  # the last name is followed when it is a link or a junction (a reparse point: lstat, Python 3.11 has no os.path.isjunction)
            try:
                attrs = getattr(os.lstat(full), 'st_file_attributes', 0)
            except OSError:                       # a name that does not exist (yet): a folder of the data repository the checkout does not have is still a root to watch
                attrs = 0
            if attrs & 0x400 or os.path.islink(full):
                full = _dg_strip(os.path.realpath(full))
        return full
    except Exception:  # noqa: BLE001 - what is not a path (a file descriptor, None) is not ours
        return ''


def _dg_rel(p, roots):
    """'data/<relative path>' (forward slashes, the case of the letters as written) when `p` is a protected root or under one, else ''."""
    a = _dg_abs(p)
    if not a:
        return ''
    n = os.path.normcase(a)
    for r in roots:
        k = os.path.normcase(r)
        if n == k or n.startswith(k + os.sep):
            return ('data/' + a[len(r):].lstrip('\\/').replace('\\', '/')).rstrip('/')
    return ''


def data_roots():
    """The data folders no case may touch, REAL paths: <checkout>/data and <main checkout>/data (the parent of the common git directory, any git from 2.5 on: asked without --path-format and
    resolved from the root of this checkout); [] where neither can be told."""
    out = [_dg_abs(ROOT / 'data')]
    try:
        import subprocess
        com = subprocess.run(['git', 'rev-parse', '--git-common-dir'], cwd=str(ROOT), capture_output=True, text=True, encoding='utf-8', timeout=20).stdout.strip()
        if com:
            out.append(_dg_abs(Path(os.path.join(str(ROOT), com)).parent / 'data'))
    except Exception:  # noqa: BLE001
        pass
    return sorted({r for r in out if r}, key=os.path.normcase)


def _dg_audit(event, args):
    if not _DG['armed'] or not args or getattr(_DG_BUSY, 'on', False):
        return
    _DG_BUSY.on = True                            # the guard's own realpath must not be judged by the guard; per THREAD, so the real access of another thread is still judged
    try:
        _dg_judge(event, args)
    finally:
        _DG_BUSY.on = False


def _dg_judge(event, args):
    try:
        if event == 'open':
            hit = _dg_rel(args[0], _DG['roots'])
            if not hit:
                return
            mode, flags = (args[1] if len(args) > 1 else None), (args[2] if len(args) > 2 else None)
            write = (isinstance(mode, str) and any(ch in mode for ch in 'wax+')) or (isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC))
            kind = 'écriture' if write else 'lecture'
        elif event in _DG_READ or event in _DG_WRITE:
            hit = next((h for h in (_dg_rel(a, _DG['roots']) if isinstance(a, (str, bytes, os.PathLike)) else '' for a in args[:2]) if h), '')
            if not hit and event == 'glob.glob' and isinstance(args[0], str):      # a pattern: its fixed beginning is the folder
                hit = _dg_rel(re.split(r'[*?\\[]', args[0])[0] or '.', _DG['roots'])
            if not hit:
                return
            kind = 'écriture' if event in _DG_WRITE else 'lecture'
        else:
            return
    except Exception:  # noqa: BLE001 - the guard never fails a case by its own error
        return
    with _DG['lock']:
        _DG['attempts'].append((kind, hit))
    if _DG['mode'] == 'refuse':
        raise PermissionError(f'{kind} hors fixture : {hit} (the bench keeps a case away from the data of the workstation: read a fixture)')


class data_guard_paused:
    """`with lib.data_guard_paused():` — the watch of the data folder is OFF inside, for a case that COUNTS the system calls of the launcher on a throw-away tree of the temp folder (I39): the guard's own realpath
    and lstat would be counted with them (650 calls for 650 folders, seen in the wide pass of the train 0e05ce3acf).  It does not look at data/ of the workstation: a case that reads it does not go here."""
    def __enter__(self):
        self.was = _DG['armed']
        _DG['armed'] = False

    def __exit__(self, *a):
        _DG['armed'] = self.was


def data_guard(mode=None, roots=None):
    """Arms the watch in THIS process (once; `mode` 'note' or 'refuse', by default the environment variable of the pass, else 'refuse'; `roots` replaces the protected folders, for a test of the guard).
    Done at the start of a pass (run.py, which gives the mode to its workers through the environment) and of every worker (worker_init)."""
    import threading
    mode = mode or os.environ.get(DATA_GUARD_ENV) or 'refuse'
    if mode not in ('note', 'refuse'):
        raise ValueError(f'data guard: mode {mode!r} is not note or refuse')
    if _DG['lock'] is None:
        _DG['lock'] = threading.Lock()
    _DG['mode'] = mode
    _DG_PARENTS.clear()
    _DG['roots'] = [_dg_abs(r) for r in roots] if roots is not None else (_DG['roots'] or data_roots())
    if not _DG['armed']:
        sys.addaudithook(_dg_audit)               # a hook cannot be removed: `armed` is its switch
        _DG['armed'] = True
    return mode


def data_attempts(clear=False):
    """[(kind, 'data/<relative path>')] of the accesses of this process since the last clear."""
    if _DG['lock'] is None:
        return []
    with _DG['lock']:
        out = list(_DG['attempts'])
        if clear:
            _DG['attempts'].clear()
            _DG_PARENTS.clear()
    return out


def data_roots_found():
    """How many distinct data folders the guard watches (2 in a worktree of the code, 1 in the main checkout or where the common git directory cannot be told): a guard with a single root is seen in report.json."""
    return len(_DG['roots'])


CLOSE_CAP_S = 30           # the most a run waits for the end of its browser context (23 Dec 2026: K2317 ended on a reload still asking its files, and ctx.close() never came back)
_BROWSER_NAME = re.compile(r'chrome|chromium|headless_shell|msedge', re.I)


def _processes():
    """[(pid, parent pid, image name)] of every process of the machine, without a library (ctypes on Windows, `ps` elsewhere); [] when it cannot be read."""
    out = []
    try:
        if os.name == 'nt':
            import ctypes
            from ctypes import wintypes

            class ENTRY(ctypes.Structure):
                _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD), ('th32ProcessID', wintypes.DWORD), ('th32DefaultHeapID', ctypes.c_size_t),
                            ('th32ModuleID', wintypes.DWORD), ('cntThreads', wintypes.DWORD), ('th32ParentProcessID', wintypes.DWORD), ('pcPriClassBase', wintypes.LONG),
                            ('dwFlags', wintypes.DWORD), ('szExeFile', ctypes.c_char * 260)]
            k = ctypes.windll.kernel32
            k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
            snap = k.CreateToolhelp32Snapshot(0x2, 0)
            e = ENTRY()
            e.dwSize = ctypes.sizeof(ENTRY)
            ok = k.Process32First(snap, ctypes.byref(e))
            while ok:
                out.append((e.th32ProcessID, e.th32ParentProcessID, e.szExeFile.decode('mbcs', 'replace')))
                ok = k.Process32Next(snap, ctypes.byref(e))
            k.CloseHandle(snap)
        else:
            import subprocess
            for ln in subprocess.run(['ps', '-e', '-o', 'pid=,ppid=,comm='], capture_output=True, text=True).stdout.splitlines():
                parts = ln.split(None, 2)
                if len(parts) == 3 and parts[0].isdigit() and parts[1].isdigit():
                    out.append((int(parts[0]), int(parts[1]), parts[2]))
    except Exception:  # noqa: BLE001 - nothing to kill is better than a watchdog that fails
        return []
    return out


def kill_browsers_below(pid):
    """Kills the browser processes (Chromium and its helpers) that descend from `pid`, and only those: the driver of Playwright and this process stay.  Returns how many.
    The calls that wait on the browser (a context closing, a page) then end with « Target … closed » at once, and the worker goes on with a fresh browser."""
    procs = _processes()
    kids = {}
    for p, pp, name in procs:
        kids.setdefault(pp, []).append((p, name))
    todo, below, seen = [pid], [], {pid}
    while todo:
        for p, name in kids.get(todo.pop(), []):
            if p not in seen:
                seen.add(p)
                todo.append(p)
                below.append((p, name))
    n = 0
    for p, name in below:
        if _BROWSER_NAME.search(name):
            try:
                os.kill(p, 9 if os.name != 'nt' else 15)
                n += 1
            except OSError:
                pass
    return n


def close_context(ctx, cap):
    """ctx.close() under a ceiling: after `cap` seconds a timer kills the browser of this process, which frees the call. Returns '' when it closed in time, else a sentence for the report."""
    import threading
    fired = []

    def fire():
        fired.append(kill_browsers_below(os.getpid()))
    t = threading.Timer(cap, fire)
    t.daemon = True
    t.start()
    try:
        ctx.close()
    except Exception:  # noqa: BLE001 - a context that cannot close is not the verdict of the case
        pass
    finally:
        t.cancel()
    if fired:
        return f'the browser context did not close within {cap:g} s (a request or a reload still in flight at the end of the case): the browser was closed by force ({fired[0]} process(es))'
    return ''


def run_one(browser, base, case_id, width, design, lang, tone, timeout=15000):
    """One run, then G2: a run that TRIED to reach a real host fails, even if the case swallowed the exception (the guard refused it, nothing left the computer)."""
    if _DG['mode'] == 'refuse' and case_id in DATA_READERS:      # reads the data of the workstation by construction: out of the default pass, said with the file and the reason (30 Dec 2026)
        what, why = DATA_READERS[case_id]
        return {'id': case_id, 'width': width, 'design': design, 'lang': lang, 'tone': tone, 'status': 'SKIP', 'secs': 0.0,
                'reason': f'reads {what} ({why}): out of the default pass (data guard refuse) until it reads a fixture; `run.py --data-guard note` plays it'}
    _attempts(clear=True)
    before_run = data_attempts(clear=True)        # what this process did before its first run: the import of the case modules (worker_init, run.py), noted once, on the first run
    if before_run and not _DG.get('import_given'):
        _DG['import_given'] = True
        imported = sorted({tuple(t) for t in before_run})
    else:
        imported = []
    res = _run_one(browser, base, case_id, width, design, lang, tone, timeout)
    tried = sorted(set(_attempts(clear=True)))
    touched = sorted(set(data_attempts(clear=True)))
    if touched and _DG['mode'] == 'refuse':       # the data of the workstation: the same rule as the network, even if the case swallowed the exception
        before = {k: res.get(k) for k in ('status', 'measured') if res.get('status') in ('FAIL', 'ERROR')}
        res.update(status='ERROR', measured=' ; '.join(f'{k} hors fixture : {p[:120]}' for k, p in touched[:6]) + (f' (+{len(touched) - 6})' if len(touched) > 6 else ''),
                   expected='aucun accès au dossier de données du poste : un cas lit une fixture (le banc refuse, même si le cas a avalé l\'exception)', rule='data guard, the relay and the ergonomist, 23 Dec 2026 (D297)')
        if before and 'before' not in res:
            res['before'] = before
    elif touched:                                 # note mode: the verdict stays, the list goes to the report
        res['data_touched'] = [list(t) for t in touched[:40]]
    if imported:                                  # the accesses made while the case modules were imported (they belong to no case): in meta.data_guard.import
        res['data_import'] = [list(t) for t in imported[:40]]
    if tried:
        before = {k: res.get(k) for k in ('status', 'measured') if res.get('status') in ('FAIL', 'ERROR')}
        res.update(status='ERROR', measured='réseau tenté : ' + ', '.join(str(h)[:100] for h in tried[:10]) + (f' (+{len(tried) - 10})' if len(tried) > 10 else ''),
                   expected='aucune tentative vers un hôte réel (G2) : rien ne sort du poste, même si le cas a avalé l\'exception', rule='G2, Sécurisation, 22 Dec 2026')
        if before:
            res['before'] = before
    return res


def _run_one(browser, base, case_id, width, design, lang, tone, timeout=15000):
    """Executes one combination of one case in a fresh browser context; returns a result dict."""
    case = REGISTRY[case_id]
    res = {'id': case_id, 'width': width, 'design': design, 'lang': lang, 'tone': tone, 'status': 'PASS'}
    t0 = time.time()
    if case.static:
        c = None
        sc = StaticCtx()
        try:
            case.fn(sc)
            if sc.skipped_steps:
                res['skipped_steps'] = list(sc.skipped_steps)
        except Skip as s:
            res.update(status='SKIP', reason=s.reason)
        except Fail as f:
            res.update(status='FAIL', measured=str(f.measured), expected=str(f.expected), rule=f.rule or case.rule)
        except Exception:
            res.update(status='ERROR', measured=traceback.format_exc()[-600:], expected='no exception in the test', rule='')
        if getattr(sc, 'asserts', None):
            res['asserts'] = sc.asserts
        res['secs'] = round(time.time() - t0, 1)
        return res
    w, h = (PHONE if width <= 760 else SCREEN)
    opts = dict(viewport={'width': w, 'height': h}, locale={'fr': 'fr-FR', 'en': 'en-US', 'de': 'de-DE', 'es': 'es-ES'}[lang])
    if width <= 760:
        opts.update(device_scale_factor=2, has_touch=True, is_mobile=False)
    opts.setdefault('service_workers', 'block')
    t_ctx = time.perf_counter()
    ctx = browser.new_context(**opts)
    page = ctx.new_page()
    page.set_default_timeout(timeout)
    # no network: tiles, CDN and the rest never answer in the cloud, and a test must not depend on them: the wall of the browser (bench_browser.py), idempotent, first in the chain (the stubs below are asked before it)
    BB.wall(ctx)
    # the base map style is answered with an empty one (a background only): MapLibre runs, as with tiles, with nothing to fetch
    ctx.route(re.compile(r'^https://tiles\.openfreemap\.org/styles/'),
              lambda route: route.fulfill(status=200, content_type='application/json', body=stub_style_for(route.request.url)))
    # the client of the launcher polls a job EARLY (FIRST_POLLS_MS: 60, 120, 250, 500 ms, then every second): the fake launchers of the cases script their answers for the regular pace
    # of one second (a state read before the first view, between two, a failure read after the first job...), so the bench serves the client without the early polls; the early polls
    # have a case of their own (A623), which puts the real reads back into the array of the client
    ctx.route(re.compile(r'/frame/lib/launcher\.js(\?|$)'), _client_without_early_polls)
    # the lists delivered with the application hold REAL sites (the 21 of BASULM: the Map draws them where the view is in France): no case sees them unless it says so; the answer is 404, as when no file is placed
    # (the cases of the lists serve their own by a route of the page, asked before this one; K3571 reads the file on the disk)
    ctx.route(re.compile(r'/frame/aerodb/basulm_hydro\.json(\?|$)'), lambda route: route.fulfill(status=404, body=''))
    page.add_init_script(_HELPERS_JS)
    page.add_init_script(init_script(design, tone, lang))
    c = Ctx(page, ctx, base, case, width, design, lang, tone)
    t_ctx = time.perf_counter() - t_ctx       # the context, its page, its routes and its scripts, before the case starts
    try:
        case.fn(c)
        c.check_errors()
    except Skip as s:
        res.update(status='SKIP', reason=s.reason)
    except Fail as f:
        res.update(status='FAIL', measured=c.stepped(f.measured), expected=str(f.expected), rule=f.rule or case.rule)
        if c.errors and not str(f.measured).startswith(c.errors[0][:20]):
            res['errors'] = c.errors[:3]
    except Exception as e:
        if c.errors:                              # a page error often explains a later timeout: say it first
            res.update(status='FAIL', measured=c.stepped(c.errors[0]), expected='no JavaScript error', rule=case.rule)
        else:
            res.update(status='ERROR', measured=c.stepped(f'{type(e).__name__}: {str(e).splitlines()[0][:200]}'),
                       expected='no exception in the test', rule='', trace=traceback.format_exc()[-800:])
    if c.skipped_steps:
        res['skipped_steps'] = list(c.skipped_steps)
    if res['status'] in ('FAIL', 'ERROR') and c.stacks:
        res['stacks'] = c.error_stacks()      # the stack of a page error: a red under load is investigated from it (the message alone does not say where)
    if res['status'] in ('FAIL', 'ERROR') or case.id == 'A1':
        name = f'{case.id}_{design}_{width}' + (f'_{lang}' if lang != 'fr' else '') + ('_night' if tone == 'night' else '') + '.png'
        shot = c.shot(name, force=True)
        if shot:
            res['shot'] = shot
    t_close = time.perf_counter()
    stuck = close_context(ctx, getattr(c, 'close_cap', CLOSE_CAP_S))
    t = {k: v for k, v in getattr(c, 't', {}).items()}
    t.update(context=t_ctx, close=time.perf_counter() - t_close)
    res['t'] = {k: round(v, 2) for k, v in sorted(t.items()) if v >= 0.005}      # seconds per helper of this run (TIMED); the rest of `secs` is the case's own code and direct page calls
    if getattr(c, 'asserts', None):
        res['asserts'] = c.asserts
    if stuck:                                  # a close that hangs is said, never a freeze: the case ran to its end, so a green turns ERROR, a red keeps its verdict and says it too
        res['browser_lost'] = True             # the worker gives the next run a fresh browser (worker_run)
        res['close_hung'] = stuck
        if res['status'] == 'PASS':
            res.update(status='ERROR', measured=stuck, expected='the browser context closes at the end of the case', rule='')
    res['secs'] = round(time.time() - t0, 1)
    return res


TOUCHED = None          # paths chosen by --changed / --for (None: the whole tree); set by run.py for the static cases


class StaticCtx(Asserts):
    """What a static case (no browser) receives: the repository root, a git helper and `touched`, the changed paths when
    the run was chosen by --changed / --for (None otherwise: check the whole tree)."""
    root = ROOT

    def __init__(self):
        self.skipped_steps = []

    def skip_step(self, reason):
        """A part of this case cannot be judged here (and why): recorded under the case in the report, the case goes on; never a silent pass."""
        self.skipped_steps.append(reason)

    @property
    def touched(self):
        return TOUCHED

    def git(self, *args):
        import subprocess
        p = subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
        return p.returncode, p.stdout, p.stderr


# ------------------------------------------------------------------------------------------------------ workers
_W = {}


def worker_init(base, parent=None, hello=None):
    """Starts a Playwright browser in a worker process (one browser per worker, one fresh context per run).  `parent`: the pass that owns this worker;
    when that process is gone (killed the hard way) the worker closes its browser and exits (parent_watch.py), it never lives on alone.  `hello`: a queue on which each run says
    which worker begins it (run_journal.Bound counts the wait for an answer from there)."""
    from playwright.sync_api import sync_playwright
    net_guard()                                   # before anything else of this worker: the environment is inherited, the patch of Python is not
    data_guard()                                  # and the data of the workstation is watched (the hook of Python is per process; the mode comes from the pass through the environment)
    load_cases()
    pw = sync_playwright().start()
    BB.refuse_outside(pw)                         # from here, a browser that does not come from bench_browser.launch is REFUSED in this worker (the code refuses, not a brief)
    _W['hello'] = hello
    _W.update(pw=pw, base=base, browser=BB.launch(pw, executable_path=CHROME, args=['--no-sandbox', '--force_low_power_gpu']))
    if parent:
        import parent_watch
        parent_watch.watch(parent, worker_close)


# a file the static server failed to give (not a fault of the page): the run is played once more, and the report says so
LOAD_FAILURE = re.compile(r'Failed to fetch dynamically imported module|Importing a module script failed|missing file 503|'
                          r'net::ERR_(?:CONNECTION_\w+|EMPTY_RESPONSE|ADDRESS_IN_USE)')


# the browser itself fell (not the page): the run is played once more in a fresh browser before it counts as an error (30 Oct
# 2026: « Target crashed » under load on four cases green alone), and the report says « replayed after a browser crash »
CRASH = re.compile(r'Target crashed|Connection closed|Browser has been closed|browser has disconnected|'
                   r'Target page, context or browser has been closed')


def _relaunch():
    try:
        _W['browser'].close()
    except Exception:
        pass
    _W['browser'] = BB.launch(_W['pw'], executable_path=CHROME, args=['--no-sandbox', '--force_low_power_gpu'])


def _run_or_crash(job):
    """run_one, or a crash: (result, crash text or '')."""
    try:
        res = run_one(_W['browser'], _W['base'], *job)
    except Exception as e:                        # the browser fell outside the case (a context, a page that cannot open)
        return None, f'{type(e).__name__}: {str(e).splitlines()[0][:160] if str(e) else ""}'
    hit = res['status'] == 'ERROR' and CRASH.search(str(res.get('measured', '')))
    return res, hit.group(0) if hit else ''


def worker_run(job):
    case_id, width, design, lang, tone = job
    if _W.get('hello') is not None:               # the pass learns which worker has this run, and since when
        try:
            _W['hello'].put((tuple(job), os.getpid(), time.time()))
        except Exception:
            pass
    res, crash = _run_or_crash(job)
    if res and res.get('browser_lost'):          # the context did not close and its browser was killed (close_context): the next run starts on a fresh one
        _relaunch()
    if crash:
        _relaunch()
        res, again = _run_or_crash(job)
        if again:                                 # twice: an error, said as a crash; a fresh browser for the next run
            _relaunch()
            res = {'id': case_id, 'width': width, 'design': design, 'lang': lang, 'tone': tone, 'status': 'ERROR',
                   'measured': f'browser crashed twice: {again}', 'expected': 'no crash', 'rule': '', 'secs': 0}
        res['retried'] = f'replayed after a browser crash ({crash})'
        res['crashed'] = True
        return res
    why = ' '.join([str(res.get('measured', ''))] + [str(x) for x in res.get('errors', [])])
    if res['status'] in ('FAIL', 'ERROR') and LOAD_FAILURE.search(why):
        first = LOAD_FAILURE.search(why).group(0)
        res, crash = _run_or_crash(job)
        if crash:
            _relaunch()
            res = res or {'id': case_id, 'width': width, 'design': design, 'lang': lang, 'tone': tone, 'status': 'ERROR',
                          'measured': f'browser crashed: {crash}', 'expected': 'no crash', 'rule': '', 'secs': 0}
            res['crashed'] = True
        res['retried'] = f'played twice: {first} on the first try (load failure of the static server)'
    return res


def worker_close():
    try:
        _W['browser'].close()
        _W['pw'].stop()
    except Exception:
        pass


# ------------------------------------------------------------------------------------------------------ texts
_STR = re.compile(r"""'((?:[^'\\\n]|\\.)*)'|"((?:[^"\\\n]|\\.)*)"|`((?:[^`\\]|\\.)*)`""", re.S)
_UNESC = {'n': '\n', 't': '\t', "'": "'", '"': '"', '\\': '\\', '`': '`'}
_TX_CACHE = {}


def _unesc(s):
    return re.sub(r'\\(u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|.)', lambda m: chr(int(m.group(1)[1:], 16)) if m.group(1)[0] in 'ux' and len(m.group(1)) > 1
                  else _UNESC.get(m.group(1), m.group(1)), s)


def tx_row(path, key, after=None, n=0):
    """The four translations (fr, en, de, es) a module or the frame writes as `key: ['..', '..', '..', '..']` in its
    source file (a path relative to the repository).  The tests then check that the screen shows the row of the run's
    language, whatever the wording is.  `after`: a text to find first (a table whose key names repeat); `n`: which
    occurrence after it (0 = first)."""
    src = _TX_CACHE.setdefault(path, (ROOT / path).read_text(encoding='utf-8'))
    start = src.index(after) if after else 0
    hits = list(re.finditer(r'\b' + re.escape(key) + r'\s*:\s*\[', src[start:]))
    if len(hits) <= n:
        raise RuntimeError(f'translation row {key!r} not found in {path}')
    i = start + hits[n].end()
    out = []
    while len(out) < 4:
        m = _STR.search(src, i)
        if not m:
            break
        gap = src[i:m.start()]
        if re.search(r'[\]\[{}]', gap):
            break
        out.append(_unesc(next(g for g in m.groups() if g is not None)))
        i = m.end()
    if len(out) != 4:
        raise RuntimeError(f'translation row {key!r} of {path} has {len(out)} entries, not 4')
    return tuple(out)


def tx(path, key, lang, **kw):
    """One translation of `tx_row` in the language `lang` ('fr', 'en', 'de', 'es')."""
    return tx_row(path, key, **kw)[LANGS.index(lang)]


def norm(s):
    """Text with every kind of space (the frame writes a narrow no-break space before ':' in French) collapsed to one blank."""
    return re.sub(r'[\s  ]+', ' ', s or '').strip()


# A tiny published SIA base (zone `fr`, split format, frame/aerodb/SPEC.md section 2): three airspaces over the middle of the
# seeded route (around NEPIX, 44.9N 2.4E), nothing else.  With it the map offers airspace lists and the "database not
# published" notice goes away.
def synthetic_airways():
    """A few synthetic airway segments (frame/aerodb/SPEC.md section 2: { route, a, b, lower, upper (ft), nm }) along the seeded
    flight LFRS -> LFML: the upper airway UT460 (FL195-FL460) through TSA01..TSA05 (TSA03 bent 30 NM to the north), whose ends are
    not known to aerodb (airway ends the published points do not list); UZ99, a shorter way TSA02 -> TSA04 open from FL330 only
    (a floor too high for the seeded FL270); UL9, a low airway (6 500-19 500 ft) far to the north, a detour of more than 40 % between two fixes TSA10 and
    TSA11 on the line's ends, that no level makes shorter than the line."""
    import math

    def gc(a, b):
        r = math.pi / 180
        h = math.sin((b[0] - a[0]) * r / 2) ** 2 + math.cos(a[0] * r) * math.cos(b[0] * r) * math.sin((b[1] - a[1]) * r / 2) ** 2
        return round(2 * 3440.065 * math.asin(math.sqrt(h)), 1)
    fix = {'TSA01': (46.785, -0.926), 'TSA02': (46.041, 0.439), 'TSA03': (45.8, 1.804), 'TSA04': (44.553, 3.168),
           'TSA05': (43.809, 4.533), 'TSA10': (46.9, -1.3), 'TSA12': (49.0, 1.0), 'TSA11': (43.6, 4.9)}

    def seg(route, a, b, lower, upper):
        return {'route': route, 'a': {'id': a, 'lat': fix[a][0], 'lon': fix[a][1]}, 'b': {'id': b, 'lat': fix[b][0], 'lon': fix[b][1]},
                'lower': lower, 'upper': upper, 'nm': gc(fix[a], fix[b])}
    return ([seg('UT460', a, b, 19500, 46000) for a, b in [('TSA01', 'TSA02'), ('TSA02', 'TSA03'), ('TSA03', 'TSA04'), ('TSA04', 'TSA05')]]
            + [seg('UZ99', 'TSA02', 'TSA04', 33000, 46000)]
            + [seg('UL9', 'TSA10', 'TSA12', 6500, 19500), seg('UL9', 'TSA12', 'TSA11', 6500, 19500)])


def _aero_cycle(today=None):
    """Cycle de la base semée : le cycle AIRAC en vigueur (début « AAAA-MM-JJ », 28 jours depuis l'AIRAC 2401 du 25 janvier
    2024), ou le suivant dans les 3 derniers jours du cycle (publié en avance, comme le ferait le poste) ; ainsi la ligne de fin de
    cycle du bloc d'état (frame/INTEGRATION.md § 15.3) ne s'allume pas d'elle-même au fil du calendrier."""
    ref = datetime.date(2024, 1, 25)
    today = today or datetime.datetime.now(datetime.timezone.utc).date()
    cur = ref + datetime.timedelta(days=(today - ref).days // 28 * 28)
    nxt = cur + datetime.timedelta(days=28)
    return (nxt if (nxt - today).days <= 3 else cur).isoformat()


AERO_CYCLE = _aero_cycle()


def aero_docs(cycle=AERO_CYCLE, airfields=False, airspaces_extra=(), airways=(), extra=None):
    """`extra`: { kind: rows } more rows for the aerodromes / vrp kinds of the base (they come after the route's own), and `cells`: more cells of the index { 'lat': [[lon0, lon1]] }."""
    extra = extra or {}
    def ring(lat0, lat1, lon0, lon1):
        return [[lat0, lon0], [lat0, lon1], [lat1, lon1], [lat1, lon0], [lat0, lon0]]
    airspaces = [   # levels above FL195: the seeded flight is at FL270, so the "IFR route" display profile draws these
        {'type': 'CTA', 'cls': 'C', 'name': 'TESTVILLE CTA 1', 'lower': 'FL195', 'upper': 'FL460', 'rings': [ring(44.0, 46.0, 1.0, 3.8)]},
        {'type': 'TMA', 'cls': 'D', 'name': 'TESTVILLE TMA 2', 'lower': 'FL200', 'upper': 'FL300', 'rings': [ring(44.4, 45.6, 1.6, 3.2)]},
        {'type': 'R', 'name': 'R 99 TEST', 'lower': 'SFC', 'upper': 'UNL', 'rings': [ring(44.6, 45.2, 2.0, 2.8)]},
    ]
    airspaces = airspaces + list(airspaces_extra)      # a case's own spaces (D15: low ones, drawn by the thresholds, not the flight level)
    cells = {str(y): [[-2, 6]] if airways else [[0, 4]] for y in range(43, 50 if airways else 47)}
    cells.update(extra.get('cells') or {})

    def kind(k, data):
        return [f'sia/base/fr/{cycle}/{k}.json', {'schema': 2, 'zone': 'fr', 'cycle': cycle, 'kind': k, 'parserVersion': 1,
                                                  'data': data, 'updated_at': f'{cycle}T00:00:00Z'}, 'reference']
    docs = [['sia/base/index.json', {'zones': {'fr': {'cycle': cycle, 'prefixes': ['LF'], 'kb': {}, 'cells': cells}}}, 'reference'],
            kind('meta', {}), kind('airspaces', airspaces)]
    if airways:           # a case's own airway segments (F8: synthetic_airways())
        docs.append(kind('airways', list(airways)))
    if airfields:         # the four points of lib.FLIGHT and its alternate, so that a typed route resolves (journey P1)
        pts = {p['id']: p for p in FLIGHT['route']['points']}
        altn = {'id': 'LFMT', 'lat': 43.5762, 'lon': 3.963}
        docs.append(kind('aerodromes', [{'icao': i, 'name': i + ' TEST', 'lat': p['lat'], 'lon': p['lon'], 'elev': 100}
                                        for i, p in [('LFRS', pts['LFRS']), ('LFML', pts['LFML']), ('LFMT', altn)]]))
        docs.append(kind('points', [{'id': i, 'lat': pts[i]['lat'], 'lon': pts[i]['lon'], 'type': 'RNAV'} for i in ('LUGEN', 'NEPIX')]))
    for k in ('aerodromes', 'vrp', 'cities', 'points', 'navaids'):   # a case's own aerodromes, VRPs, towns, points and navaids, beside those of the route
        if extra.get(k):
            docs = [d for d in docs if d[0] != f'sia/base/fr/{cycle}/{k}.json'] + [kind(k, (extra.get(k) or []) + ([x for d in docs if d[0] == f'sia/base/fr/{cycle}/{k}.json' for x in d[1]['data']]))]
    return docs
