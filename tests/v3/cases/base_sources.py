"""Area K - the raw sources of a zone, on the workstation: the jobs `base/fetch` and `base/purge` (tools/regen/base_sources.py; frame/aerodb/INTEGRATION.md).

Rules covered
  * K52 the Python mirror of shared/aero_zones.js (the launcher has no browser here): the same sources (kind, personal, link, labels x4, provider), the same
    sources for every zone, the same `fileSource` on a list of sample paths; the folders aero_fetch writes in are the ones `file_source` reads.
  * K53 arguments (400), registration, minimal gap; aero_fetch's messages sorted into codes.
  * K54 base/fetch against a fake network (aero_fetch.get and the provider functions replaced; no real download anywhere): downloaded, 304, identical content, an
    HTTP error, a network error, personal skipped, manual with its address and names, a failed source stops no other, files tracked by git counted, cancel.
  * K55 base/purge on a temporary data tree in a temporary git repository: the zone's sources and caches removed, tracked files kept (kept-tracked), sia/base,
    proc/ and other zones never touched, dry run, shared-fr, a path that escapes refused, git failing.
  * K56 the data repository template ignores the raw sources (git check-ignore on a temporary repository).
  * K60 an openAIP export a country does not have (404) is absent, never a failure: one line for the pass, nothing in the launcher's
    console, the zone done, remembered for the AIRAC cycle outside data/ and not asked again; a 5xx stays a failure per file.
  * K57 what aero_fetch takes from a server page or response: ENAIRE file names (strict pattern, resolved under sia/aixm5), the NAV CANADA address (https on its
    own host only), the size of a response (200 MB at most, stopped cleanly).
"""
import datetime
import importlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import types
import urllib.error
import urllib.request
from pathlib import Path

from lib import ROOT, Fail, Skip, case


def _mods():
    """(regen_jobs, le module tools/regen/base_sources.py tel que le lanceur le charge, aero_fetch, data_sync). Les verbes des jeux sont chargés une fois, comme le lanceur."""
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    RJ = importlib.import_module('regen_jobs')
    if ('base', 'fetch') not in RJ.REGISTRY:
        failed = RJ.load_verbs()
        if failed:
            raise Fail(f'load_verbs: {failed}', 'every tools/regen/*.py loads', 'frame/INTEGRATION 15.1')
    fn, check = RJ.REGISTRY[('base', 'fetch')]
    return RJ, types.SimpleNamespace(**fn.__globals__), importlib.import_module('aero_fetch'), importlib.import_module('data_sync')


def _git(DS, data, *a):
    return subprocess.run(DS.git_cmd('-C', str(data), *a), capture_output=True, text=True, encoding='utf-8', errors='replace', env=DS.git_env())


def _repo(DS, td, tracked=()):
    """data/ d'essai : un dépôt git (hors de tout autre dépôt) avec ces fichiers suivis ({ chemin: texte })."""
    data = Path(td) / 'data'
    data.mkdir()
    _git(DS, data, 'init', '-q')
    for rel, text in dict(tracked).items():
        (data / rel).parent.mkdir(parents=True, exist_ok=True)
        (data / rel).write_text(text, encoding='utf-8')
        _git(DS, data, 'add', '--', rel)
    if tracked:
        _git(DS, data, '-c', 'user.name=T', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'initial')
    return data


def _sub(td, name):
    p = Path(td) / name
    p.mkdir()
    return p


def _ctx(DS, data):
    return {'data': str(data), 'secrets': str(Path(data).parent / 'secrets'), 'git_cmd': DS.git_cmd, 'git_env': DS.git_env, 'cache': str(Path(data).parent / 'cache')}


def _run(RJ, BS, verb, args, ctx, cancel=False):
    """Le verbe appelé comme le lanceur le fait (après son contrôle d'arguments) sur un vrai Job : (vue du travail, résultat)."""
    fn, check = RJ.REGISTRY[('base', verb)]
    a = check(args)
    if a is None:
        raise Fail(f'{verb} {args} refused', 'arguments accepted', 'check')
    job = RJ.Job('base', verb, a)
    if cancel:
        job._cancel.set()
    res = fn(job, a, ctx)
    return job.view(), res


class _Net:
    """Le réseau d'essai : remplace aero_fetch.get. routes : { morceau d'adresse: octets | None (304) | ('http', code) | ('os', texte) | fonction(url, since) }. Garde les appels."""

    def __init__(self, AF, routes, on_call=None):
        self.AF, self.routes, self.calls, self.on_call, self.saved = AF, routes, [], on_call, None

    def __call__(self, url, since=None, absent_ok=False, copy=None, limit=None):
        self.calls.append((url, since))
        if self.on_call:
            self.on_call(url)
        for part, v in self.routes.items():
            if part in url:
                if callable(v):
                    v = v(url, since)
                if isinstance(v, tuple) and v[0] == 'http':
                    raise urllib.error.HTTPError(url, v[1], 'x', {}, None)
                if isinstance(v, tuple) and v[0] == 'os':
                    raise OSError(v[1])
                return v
        raise urllib.error.HTTPError(url, 404, 'not found', {}, None)

    def __enter__(self):
        self.saved = self.AF.get
        self.AF.get = self
        return self

    def __exit__(self, *a):
        self.AF.get = self.saved


# ---------------------------------------------------------------------------------------------------------------------------------------------
@case('K52', 'Raw sources: the launcher\'s Python mirror of shared/aero_zones.js (sources, zones, fileSource)', 'K', tags=('aerodb',), phone=False,
      rule='frame/aerodb/INTEGRATION (fetch and purge): the launcher decides from a mirror of the catalogue; the same ids, kinds, personal flags, links, labels x4, zone lists and file attribution as the page')
def k52(c):
    RJ, BS, AF, DS = _mods()
    c.page.goto(f'{c.base}/frame/aerodb/test/vrp_sources.html', wait_until='load')
    c.page.add_script_tag(url=f'{c.base}/shared/carto/aero_zones_geo.js')
    c.page.add_script_tag(url=f'{c.base}/shared/aero_zones.js')
    samples = ['XML_SIA_2026-10-01.xml', 'AIXM4.5_all_FR_OM_2026-10-01.xml', 'sia-airspaces-2026-10-01.xml', 'xml_sia_2026-10-01.xml', 'XML_SIA_2026-10-01.xml.part', 'miam-enr-5-7-tracks.xml',
               'miam-other.xml', 'mora.csv', 'other.xml', 'openaip/gb_asp.geojson', 'openaip/GB_apt.geojson', 'openaip/nat_asp.geojson', 'openaip/xyz.geojson', 'openaip/gb_asp.geojson.part',
               'openaip\\de_nav.geojson', 'aixm5/LE_x_AIP_DS_FULL_Airspace.xml', 'aixm5/le_x.xml', 'aixm5/EG_x.xml', 'geojson/faa_class.geojson', 'geojson/faa_sua.geojson',
               'geojson/faa_mtr.geojson', 'geojson/other.geojson', 'zones/gb/ukmil_enr52.geojson', 'zones/gb/ukmil_ENR-5-2.pdf', 'zones/gb/ukmil_aara-tracks.xml', 'zones/gb/EG_AIP_DS_X_XML.zip',
               'zones/gb/nats-x.xml', 'zones/nat/nat_tracks.json', 'zones/ca/navcan_dah.pdf', 'zones/ca/readme.txt', 'zones/xx/foo.json', 'zones/fr/sia_x.xml', 'zones/fr/other.xml',
               'zones/de/openaip-foo.json', 'zones/gb/xplane_x.txt', 'zones/gb', 'zones/', 'zones', 'base/fr/index.json', 'sia/base/fr/x.json', 'local/eaip/x.pdf', '']
    js = c.js("""(samples) => {
      const A = window.AeroZones, S = {};
      for (const [id, v] of Object.entries(A.SOURCES)) S[id] = { kind: v.kind, personal: v.personal || '', link: v.link || '', provider: v.provider || '', args: v.args || [], label: v.label, rank: v.rank, rhythm: v.rhythm, content: v.content, hand: v.hand };
      return { sources: S, zones: A.zones().map(z => [z.id, z.sources]), fileSource: samples.map(p => A.fileSource(p)), geo: Object.keys(window.AERO_ZONES_GEO) };
    }""", samples)
    py = {k: {'kind': v['kind'], 'personal': v['personal'], 'link': v['link'], 'provider': v['provider'], 'args': list(v['args']), 'label': list(v['label']), 'rank': v['rank'], 'rhythm': v['rhythm'], 'content': list(v['content']), 'hand': v['hand']} for k, v in BS.SOURCES.items()}
    c.eq(sorted(py), sorted(js['sources']), 'the mirror holds exactly the sources of aero_zones.js', what='source ids')
    for sid, want in js['sources'].items():
        c.eq(py[sid], want, f'source {sid}: kind, personal flag, link, provider, args, the four labels, rank, rhythm, content and hand are the page\'s', what=f'source {sid}')
    c.eq(sorted(BS.zone_ids()), sorted(js['geo']), 'the launcher reads the same zone ids as the page', what='zone ids')
    c.ok(len(js['geo']) > 200 and {'fr', 'gb', 'es', 'us', 'ca', 'nat'} <= set(js['geo']), str(len(js['geo'])), 'the zone list is the world: fr, gb, es, us, ca and nat among them')
    bad = [(z, BS.sources_of(z), s) for z, s in js['zones'] if list(BS.sources_of(z)) != s]
    c.eq(bad, [], 'the sources of every zone (COMMON, OWN, EXTRA) are the page\'s, in the same order', what='zone sources')
    got = [BS.file_source(p) for p in samples]
    c.eq([(p, g) for p, g in zip(samples, got)], [(p, w) for p, w in zip(samples, js['fileSource'])], 'file_source gives AeroZones.fileSource on every sample path (zone and source, null for an unknown file)', what='fileSource')
    # the folders aero_fetch writes in are read back by the same rule: one source per provider, with the names it writes
    written = {'openaip': ('gb_asp.geojson', 'gb', 'openaip'), 'faa': ('faa_sua.geojson', 'us', 'faa'), 'enaire': ('LE_x_AIP_DS_FULL_Airspace.xml', 'es', 'enaire'),
               'ukmil': ('ukmil_enr52.geojson', 'gb', 'ukmil'), 'navcan': ('navcan_dah.geojson', 'ca', 'navcan'), 'nat': ('nat_tracks.json', 'nat', 'nat'), 'enr51': ('enr51_fr_2026-10-29.json', 'fr', 'enr51')}
    for prov, (name, zone, src) in written.items():
        rel = BS.FOLDERS[prov].split('/', 1)[1] + '/' + name
        c.eq(BS.file_source(rel), {'zone': zone, 'source': src}, f'what {prov} writes ({rel}) is attributed to {zone}/{src}', what=f'folder of {prov}')
    c.eq(BS.file_source('geojson/faa_class.geojson'), {'zone': 'us', 'source': 'faaclass'}, 'the FAA class layer belongs to faaclass', what='faaclass')
    # every download source of the mirror names an aero_fetch function (or the layers faa takes)
    for sid, v in BS.SOURCES.items():
        if v['kind'] == 'download':
            c.ok(callable(getattr(AF, v['provider'], None)) and v['provider'] in BS.FOLDERS, f'{sid}: {v["provider"]}', f'{sid}: a provider function of aero_fetch with a folder')


# ---------------------------------------------------------------------------------------------------------------------------------------------
@case('K53', 'Raw sources: arguments checked (400), the verbs registered, the minimal gap, aero_fetch\'s messages sorted into codes', 'K', static=True,
      rule='frame/INTEGRATION 15.1: nothing from the page is a path, an address or a command; unknown key or zone or source refused; base/fetch 30 s between two starts')
def k53(c):
    RJ, BS, AF, DS = _mods()
    ids = BS.zone_ids()
    cf, cp = RJ.REGISTRY[('base', 'fetch')][1], RJ.REGISTRY[('base', 'purge')][1]
    c.eq(cf({'zones': ['fr', ' GB']}), {'zones': ['fr', 'gb'], 'personal': []}, 'fetch: zones trimmed and lower-cased, no personal source by default', what='fetch default')
    c.eq(cf({'zones': ['es'], 'personal': ['enaire', 'enaire', 'nats']}), {'zones': ['es'], 'personal': ['enaire', 'nats']}, 'fetch: personal is a sorted set of source ids of the catalogue', what='fetch personal')
    bad = [None, 'fr', {}, {'zones': []}, {'zones': 'fr'}, {'zones': ['zz']}, {'zones': ['fr', 'fr']}, {'zones': ['fr'], 'x': 1}, {'zones': ['fr'], 'what': ['sources']}, {'zones': ['fr'], 'dry': True},
           {'zones': ['fr/../x']}, {'zones': [7]}, {'zones': ids[:61]}, {'zones': ['fr'], 'personal': 'enaire'}, {'zones': ['fr'], 'personal': ['zz']}, {'zones': ['fr'], 'personal': [['a']]},
           {'zones': ['fr'], 'personal': ['xplane'] * (BS.aero_cycles.MAX_PERSONAL+1)}, {'zones': ['fr'], 'personal': ['../x']}, {'zone': 'fr'}]
    c.eq([a for a in bad if cf(a) is not None], [], 'fetch: an unknown zone, source or key, a duplicate, a path, too many are refused', what='fetch refused')
    c.eq(cp({'zones': ['fr']}), {'zones': ['fr'], 'what': ['sources', 'caches'], 'dry': False}, 'purge: both kinds and no dry run by default', what='purge default')
    c.eq(cp({'zones': ['fr', 'gb'], 'what': ['caches', 'sources'], 'dry': True}), {'zones': ['fr', 'gb'], 'what': ['sources', 'caches'], 'dry': True}, 'purge: what in its fixed order, dry kept', what='purge what')
    c.eq(cp({'zones': ['fr'], 'what': ['caches']}), {'zones': ['fr'], 'what': ['caches'], 'dry': False}, 'purge: one kind', what='purge caches')
    bad = [None, 'fr', {}, {'zones': []}, {'zones': ['zz']}, {'zones': ['fr', 'fr']}, {'zones': ['fr'], 'x': 1}, {'zones': ['fr'], 'personal': ['enaire']}, {'zones': ['fr'], 'what': []},
           {'zones': ['fr'], 'what': 'sources'}, {'zones': ['fr'], 'what': ['base']}, {'zones': ['fr'], 'what': ['sources', 'sources']}, {'zones': ['fr'], 'what': ['sources', 'caches', 'x']},
           {'zones': ['fr'], 'dry': 'yes'}, {'zones': ['fr'], 'dry': 1}, {'zones': ids[:61]}, {'zones': ['..']}, {'zones': ['*']}]
    c.eq([a for a in bad if cp(a) is not None], [], 'purge: an unknown zone, kind or key, a non-boolean dry, a duplicate, too many are refused', what='purge refused')
    J = RJ.Jobs(RJ.REGISTRY)
    c.eq(J.start('base', 'fetch', {'zones': ['zz']}).get('status'), 400, 'the launcher answers 400 to an unknown zone (fetch)', what='start fetch')
    c.eq(J.start('base', 'purge', {'zones': ['fr'], 'x': 1}).get('status'), 400, 'the launcher answers 400 to an extra key (purge)', what='start purge')
    c.ok(('base', 'fetch') in RJ.REGISTRY and ('base', 'purge') in RJ.REGISTRY and ('base', 'build') in RJ.REGISTRY, str(sorted(k for k in RJ.REGISTRY if k[0] == 'base')), 'base/fetch, base/purge and base/build are all registered by load_verbs')
    c.eq((RJ.MIN_GAP.get(('base', 'fetch')), RJ.MIN_GAP.get(('base', 'purge'))), (30, None), 'a minimal gap of 30 s between two starts of fetch, none for purge', what='MIN_GAP')
    # the messages of aero_fetch, as codes
    err = [('gb_asp : HTTP 500', ('http', 500)), ('HTTP Error 502: Bad Gateway', ('http', 502)), ('faa_sua : HTTP Error 504: Gateway Time-out', ('http', 504)),
           ('ENAIRE : <urlopen error [Errno 11001] getaddrinfo failed>', ('network', None)), ('gb_apt : timed out', ('network', None)), ('NAV CANADA : ', ('network', None)),
           ('UK Mil AIP : PDF illisible (x)', ('parse', None)), ('NAV CANADA : aucune zone lue dans le DAH (mise en page changée ?)', ('parse', None)),
           ('ENAIRE : jeu Airspace introuvable sur la page', ('parse', None)), ('NAT (FAA) : Expecting value: line 1 column 1 (char 0)', ('parse', None)),
           ('faa_class : service FAA : 400 Bad request', ('parse', None)), ('code pays invalide : zzz', ('parse', None)), (ValueError('x'), ('parse', None)),
           (OSError('boom'), ('network', None)), (urllib.error.HTTPError('u', 503, 'x', {}, None), ('http', 503))]
    got = []
    for item, want in err:
        k = BS.classify(item)
        got.append((str(item)[:40], (k['error'], k.get('status'))))
    c.eq(got, [(str(i)[:40], w) for i, w in err], 'aero_fetch\'s messages and exceptions: HTTP n -> http + status, an unexpected form -> parse, the rest -> network', what='classify')


# ---------------------------------------------------------------------------------------------------------------------------------------------
def _page_enaire():
    return ('<a href="contenido_Datasets/LE_2026_10_AIP_DS_FULL_Airspace.xml">a</a><a href="contenido_Datasets/LE_2026_10_AIP_DS_FULL_EnRoute.xml">b</a>').encode()


def _nasr_zips():
    """Three small NASR zips (FIX, AWY, NAV) in the real layout: two fixes and a VOR, three segments (one with a gap, one with a point nobody knows)."""
    import csv
    import io
    import zipfile

    def zip_of(name, header, rows):
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(header)
        w.writerows(rows)
        out = io.BytesIO()
        with zipfile.ZipFile(out, 'w') as z:
            z.writestr(name, '﻿' + buf.getvalue())
        return out.getvalue()
    fix = zip_of('FIX_BASE.csv', ['EFF_DATE', 'FIX_ID', 'LAT_DECIMAL', 'LONG_DECIMAL'], [['2026/10/29', 'MONPI', '40.5', '-70.5'], ['2026/10/29', 'OATSS', '41.0', '-71.0'], ['2026/10/29', 'AAALL', '42.12', '-71.14']])
    nav = zip_of('NAV_BASE.csv', ['EFF_DATE', 'NAV_ID', 'NAV_TYPE', 'LAT_DECIMAL', 'LONG_DECIMAL'], [['2026/10/29', 'OAL', 'VOR/DME', '38.0', '-117.0'], ['2026/10/29', 'ILC', 'VORTAC', '38.4', '-113.0']])
    head = ['AWY_ID', 'FROM_POINT', 'FROM_PT_TYPE', 'TO_POINT', 'MIN_ENROUTE_ALT', 'MAX_AUTH_ALT', 'AWY_SEG_GAP_FLAG']
    awy = zip_of('AWY_SEG_ALT.csv', head, [['V12', 'MONPI', 'WP   ', 'OATSS', '4000', '', 'N'], ['J80', 'OAL', 'VOR/DME', 'ILC', '18000', '45000', 'N'], ['Q5', 'OATSS', 'WP   ', 'NOWHERE', '18000', '', 'N'], ['V9', 'MONPI', 'WP   ', 'OATSS', '', '', 'Y']])
    return fix, awy, nav


@case('K54', 'Raw sources: base/fetch against a fake network (downloaded, 304, identical, http, network, personal, manual, tracked files, cancel)', 'K', static=True,
      rule='frame/aerodb/INTEGRATION (fetch): aero_fetch writes where it wrote; a failed source stops no other; no commit; files tracked by git that the job modified are counted; cancel between files')
def k54(c):
    RJ, BS, AF, DS = _mods()
    saved = (AF.ukmil, AF.navcan)
    try:
        # --- 1. a mixed run: gb (openAIP: 2 layers, 2 absent; UK Mil from a fake provider), es (no openAIP export; ENAIRE not declared), ca (a 500 on a layer; NAV CANADA times out)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = _repo(DS, td, {'sia/openaip/gb_apt.geojson': '{"old":1}'})
            ctx = _ctx(DS, data)
            head_before = _git(DS, data, 'rev-parse', 'HEAD').stdout

            def fake_ukmil(d):
                return [{'name': 'ukmil_enr52.geojson', 'bytes': 2048, 'features': 3, 'unchanged': True}], []

            def fake_navcan(d):
                raise OSError('timed out')
            AF.ukmil, AF.navcan = fake_ukmil, fake_navcan
            asp = json.dumps({'type': 'FeatureCollection', 'features': [{'type': 'Feature'}]}).encode()
            apt = json.dumps({'type': 'FeatureCollection', 'features': []}).encode()
            net = _Net(AF, {'gb_asp': asp, 'gb_apt': apt, 'gb_nav': ('http', 404), 'gb_rpp': ('http', 403), 'es_': ('http', 404), 'ca_asp': ('http', 500), 'ca_apt': apt, 'ca_nav': ('http', 404), 'ca_rpp': ('http', 404)})
            with net:
                view, res = _run(RJ, BS, 'fetch', {'zones': ['gb', 'es', 'ca']}, ctx)
            z = view['zones']
            c.eq(view['unit'], 'zones', 'the head counts zones', what='unit')
            c.eq((view['done'], view['total'], view['step']), (3, 3, '3 zones sur 3'), 'done / total / step in zones', what='head')
            c.eq(z['gb']['sources']['openaip'], {'state': 'downloaded', 'files': 2, 'bytes': len(asp) + len(apt)}, 'gb openAIP: the two present layers written, the 403 and 404 passed over', what='gb openaip')
            c.eq(z['gb']['sources']['ukmil'], {'state': 'unchanged', 'files': 1, 'bytes': 2048}, 'gb UK Mil: the provider says nothing changed', what='gb ukmil')
            c.eq(z['gb']['sources']['nats'], {'state': 'manual', 'error': 'manual'}, 'gb NATS: never downloaded, a manual source', what='gb nats')
            c.eq((z['gb']['state'], z['gb']['done'], z['gb']['total']), ('done', 2, 2), 'gb: done, 2 of 2 downloadable sources', what='gb zone')
            c.eq(z['es']['sources']['openaip'], {'state': 'skipped', 'error': 'absent'}, 'es: no openAIP export (the four layers absent) is absent, not a failure', what='es openaip')
            c.eq(z['es']['sources']['enaire'], {'state': 'skipped', 'error': 'personal'}, 'es: ENAIRE is a personal licence, not declared: skipped, never fetched', what='es enaire')
            c.eq((z['es']['state'], z['es']['done'], z['es']['total'], z['es'].get('error')), ('done', 1, 1, None), 'es: done (nothing to download is not a failure); the skipped source is not counted', what='es zone')
            nomsg = lambda e: {k: v for k, v in e.items() if k != 'message'}      # `message` (SOG-0368: the sentence of the failure, 240 characters at most) is checked once below
            c.eq(nomsg(z['ca']['sources']['openaip']), {'state': 'failed', 'error': 'http', 'status': 500, 'files': 1, 'bytes': len(apt)}, 'ca openAIP: one layer 500, another written: failed, the file still counted', what='ca openaip')
            c.eq(nomsg(z['ca']['sources']['navcan']), {'state': 'failed', 'error': 'network', 'host': BS.host_of('navcan')}, 'ca NAV CANADA: a time-out is a network failure, said with the SITE (from the table of the hosts), never with the text of the exception', what='ca navcan')
            c.eq({k: z['ca']['sources'][k].get('message') for k in ('openaip', 'navcan')}, {'openaip': 'ca_asp : HTTP 500', 'navcan': None}, 'the sentence the suite writes (« ca_asp : HTTP 500 ») stays on the card; the time-out, which is the text of an exception, carries none (ALPHA 7: it goes to the Journal; the screen has the code and the site)', what='message')
            c.ok(not any(u for u, s in net.calls if 'enaire' in u.lower()), str(net.calls), 'ENAIRE was not asked for anything')
            c.eq(sorted(k for k in z['gb']['sources']), ['nats', 'openaip', 'ukmil'], 'the view carries downloadable, manual and skipped sources; xplane (local) and mora (computed) are left out', what='sources in the view')
            c.eq(res['fetched'], ['gb', 'ca'], 'fetched: the zones where something changed (ca wrote a layer although another failed)', what='fetched')
            c.eq(res['unchanged'], ['es'], 'unchanged: es (nothing there, nothing changed)', what='unchanged')
            c.eq(res['absent'], ['ca_nav', 'ca_rpp', 'es_apt', 'es_asp', 'es_nav', 'es_rpp', 'gb_nav', 'gb_rpp'], 'absent: the layers openAIP does not have (403, 404)', what='absent')
            c.eq([nomsg(f) for f in res['failed']], [{'zone': 'ca', 'source': 'navcan', 'error': 'network', 'host': BS.host_of('navcan')},
                                 {'zone': 'ca', 'source': 'openaip', 'error': 'http', 'status': 500}], 'failed: zone, source, code (+ status), in the order they ran', what='failed')
            c.eq((res['ok'], res['reason']), (False, 'partial'), 'not ok, partial: others succeeded', what='verdict')
            nats = next(m for m in res['manual'] if m['source'] == 'nats')
            c.eq(nats, {'zone': 'gb', 'source': 'nats', 'url': 'https://nats-uk.ead-it.com/cms-nats/opencms/en/Publications/digital-datasets/', 'name': list(BS.SOURCES['nats']['label']),
                        'pickup': True, 'expected': 'EG_*_DS_*_XML.zip'},
                 'manual: the address (https, from the mirror), the four names, and the file base/pickup takes from Downloads (I24)', what='manual nats')
            c.eq([(m['zone'], m['source']) for m in res['manual']], [('gb', 'nats')], 'manual: only the manual / pdf sources of the requested zones (gb: NATS; es and ca have none)', what='manual list')
            c.eq((res['outside_sync'], res['warnings']), (1, [{'code': 'outside-sync', 'count': 1}]), 'one file tracked by git was modified (gb_apt.geojson): outside-sync 1; the new files are not tracked', what='outside sync')
            c.eq((data / 'sia' / 'openaip' / 'gb_apt.geojson').read_bytes(), apt, 'the file is written where aero_fetch writes it (data/sia/openaip/)', what='written')
            c.ok((data / 'sia' / 'openaip' / 'gb_asp.geojson').read_bytes() == asp and not (data / 'sia' / 'openaip' / 'gb_nav.geojson').exists(), 'files', 'only the layers served')
            c.eq(_git(DS, data, 'rev-parse', 'HEAD').stdout, head_before, 'no commit', what='no commit')
            c.ok('gb_apt' in _git(DS, data, 'status', '--short').stdout, _git(DS, data, 'status', '--short').stdout, 'the tracked file shows as modified in the data repository (that is what outside-sync warns about)')
            c.ok(any('échec' in x and 'ca:' in x for x in view['log']) and not any('échec' in x and 'es:' in x for x in view['log']), str(view['log'][:8]),
                 'the journal says the failures (ca), never an absent export (es)')
            c.eq([x for x in view['log'] if x.startswith('openAIP')], ["openAIP : pas d'export pour ca (nav, rpp), es (apt, asp, nav, rpp), gb (nav, rpp)"], 'the absent exports in one line', what='absent line')

            # --- 2. the same run again: a 304 for the files present (If-Modified-Since given), nothing rewritten
            m0 = {n: (data / 'sia' / 'openaip' / n).stat().st_mtime_ns for n in ('gb_asp.geojson', 'gb_apt.geojson')}
            _git(DS, data, '-c', 'user.name=T', '-c', 'user.email=t@t', 'commit', '-q', '-a', '-m', 'sync')
            net = _Net(AF, {'gb_asp': lambda u, s: None if s else asp, 'gb_apt': lambda u, s: None if s else apt, 'gb_nav': ('http', 404), 'gb_rpp': ('http', 403)})
            with net:
                view, res = _run(RJ, BS, 'fetch', {'zones': ['gb']}, ctx)
            c.eq(view['zones']['gb']['sources']['openaip'], {'state': 'unchanged', 'files': 2, 'bytes': len(asp) + len(apt)}, '304 on both files: unchanged', what='304')
            c.ok(all(s for u, s in net.calls if 'gb_asp' in u or 'gb_apt' in u), str(net.calls), 'each present file is asked for with If-Modified-Since')
            c.eq({n: (data / 'sia' / 'openaip' / n).stat().st_mtime_ns for n in m0}, m0, 'a 304 rewrites nothing', what='mtimes')
            c.eq((res['ok'], res['fetched'], res['unchanged'], res['outside_sync'], res['warnings'], 'reason' in res), (True, [], ['gb'], 0, [], False), 'ok, the zone is unchanged, no warning, no reason', what='result 304')
            # --- 3. identical content answered with a 200: never rewritten
            net = _Net(AF, {'gb_asp': asp, 'gb_apt': apt, 'gb_nav': ('http', 404), 'gb_rpp': ('http', 403)})
            with net:
                view, res = _run(RJ, BS, 'fetch', {'zones': ['gb']}, ctx)
            c.eq(view['zones']['gb']['sources']['openaip']['state'], 'unchanged', 'a 200 with the same bytes: unchanged', what='identical')
            c.eq({n: (data / 'sia' / 'openaip' / n).stat().st_mtime_ns for n in m0}, m0, 'identical content is never rewritten (date kept)', what='mtimes identical')
            c.eq(res['unchanged'], ['gb'], 'the zone is unchanged', what='unchanged identical')

        # --- 4. ENAIRE declared (personal) and the previous amendment, tracked, removed: counted outside the sync; NAT; the FAA layers
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = _repo(DS, td, {'sia/aixm5/LE_2026_09_AIP_DS_FULL_Airspace.xml': '<old/>'})
            ctx = _ctx(DS, data)
            nat_json = json.dumps([{'icao_id': 'EGGX', 'transaction_type': 'NAT_TRACK', 'notam_number_formatted': 'N1', 'part_no': 1, 'start_datetime': 'a', 'end_datetime': 'b',
                                    'condition_message': 'A ALPHA BRAVO 50/20\nEAST LVLS 350 360\nWEST LVLS NIL\nNAR NIL\n'}]).encode()
            fc = json.dumps({'type': 'FeatureCollection', 'features': []}).encode()
            nfix, nawy, nnav = _nasr_zips()
            net = _Net(AF, {'DatosDigitales-en.html': _page_enaire(), 'AIP_DS_FULL_Airspace': b'<a/>', 'AIP_DS_FULL_EnRoute': b'<e/>', 'nat.json': nat_json, 'FeatureServer': fc,
                            'NASR_Subscription': b'<p>Current Subscription effective October 29, 2026</p>', '_FIX_CSV.zip': nfix, '_AWY_CSV.zip': nawy, '_NAV_CSV.zip': nnav,
                            'es_': ('http', 404), 'us_': ('http', 404)})
            with net:
                view, res = _run(RJ, BS, 'fetch', {'zones': ['es', 'nat', 'us'], 'personal': ['enaire']}, ctx)
            z = view['zones']
            c.eq((z['es']['sources']['enaire']['state'], z['es']['sources']['enaire']['files']), ('downloaded', 2), 'ENAIRE declared: both datasets downloaded', what='enaire')
            c.ok(sorted(os.listdir(data / 'sia' / 'aixm5')) == ['LE_2026_10_AIP_DS_FULL_Airspace.xml', 'LE_2026_10_AIP_DS_FULL_EnRoute.xml'], str(os.listdir(data / 'sia' / 'aixm5')), 'the previous amendment is removed by aero_fetch')
            c.eq((z['nat']['sources']['nat']['state'], (data / 'sia' / 'zones' / 'nat' / 'nat_tracks.json').is_file()), ('downloaded', True), 'NAT: the tracks file written under zones/nat/', what='nat')
            c.eq({k: v['state'] for k, v in z['us']['sources'].items()}, {'faa': 'downloaded', 'faaclass': 'downloaded', 'openaip': 'skipped'}, 'US: the two FAA sources (sua + mtr + nasr, class) downloaded, no openAIP export (absent)', what='us')
            c.ok(all((data / 'sia' / 'geojson' / f'faa_{l}.geojson').is_file() for l in ('sua', 'mtr', 'class', 'nasr')), str(os.listdir(data / 'sia' / 'geojson')), 'faa_sua, faa_mtr, faa_class and faa_nasr (the fixes and airways of the NASR, SOG-0153 d) written under geojson/')
            c.eq((res['outside_sync'], res['warnings']), (1, [{'code': 'outside-sync', 'count': 1}]), 'the removed amendment was tracked: it counts as modified outside the sync', what='outside enaire')
            c.eq([m['source'] for m in res['manual'] if m['zone'] == 'es'], [], 'es has no manual source; nat none', what='manual es')

        # --- 5. cancel between files: the first request raises the flag; nothing else is requested; the zones not reached say so
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = _repo(DS, td)
            ctx = _ctx(DS, data)
            fn, check = RJ.REGISTRY[('base', 'fetch')]
            job = RJ.Job('base', 'fetch', check({'zones': ['gb', 'fr', 'de']}))
            net = _Net(AF, {'_asp': b'{"features":[]}', '_apt': b'{"features":[]}', '_nav': b'{"features":[]}', '_rpp': b'{"features":[]}'}, on_call=lambda u: job._cancel.set())
            with net:
                res = fn(job, job.data['args'], ctx)
            c.eq(len(net.calls), 1, 'the flag is looked at between two layers: one request only', what='requests')
            c.eq({k: v['state'] for k, v in job.view()['zones'].items()}, {'gb': 'cancelled', 'fr': 'cancelled', 'de': 'cancelled'}, 'the zone in progress and the others are cancelled', what='zone states')
            c.eq((res['ok'], res['reason'], res['fetched']), (False, 'cancelled', ['gb']), 'cancelled, with what was done kept (the file written)', what='result cancelled')
            c.eq((data / 'sia' / 'openaip' / 'gb_asp.geojson').is_file(), True, 'the layer that came is written', what='written before cancel')
            # and a job cancelled before it starts asks for nothing
            net = _Net(AF, {})
            with net:
                view, res = _run(RJ, BS, 'fetch', {'zones': ['gb']}, ctx, cancel=True)
            c.eq((len(net.calls), res['reason']), (0, 'cancelled'), 'cancelled at once: no request', what='cancelled before')

        # --- 6. nothing to fetch: every downloadable source skipped (or none), and the whole-failure verdict
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = _repo(DS, td)
            ctx = _ctx(DS, data)
            g = BS.fetch.__globals__
            old = g['sources_of']
            g['sources_of'] = lambda z: ('sia', 'enaire', 'mora', 'xplane')
            try:
                with _Net(AF, {}) as net:
                    view, res = _run(RJ, BS, 'fetch', {'zones': ['fr']}, ctx)
            finally:
                g['sources_of'] = old
            c.eq((res['ok'], res['reason'], res['fetched'], res['unchanged'], res['failed'], net.calls), (False, 'nothing-to-fetch', [], [], [], []), 'only a manual source and a personal one not declared: nothing to fetch, no request', what='nothing')
            c.eq([(m['zone'], m['source'], 'url' in m) for m in res['manual']], [('fr', 'sia', False)], 'the manual source is still reported (SIA has no address)', what='manual sia')
            with _Net(AF, {'': ('os', 'unreachable')}) as net:
                view, res = _run(RJ, BS, 'fetch', {'zones': ['de', 'it']}, ctx)
            c.eq((res['ok'], res['reason'], [f['error'] for f in res['failed']]), (False, 'failed', ['network'] * 3), 'every source failed (NATS, ENAIRE, DFS): reason failed', what='all failed')
            c.eq({k: v['state'] for k, v in view['zones'].items()}, {'de': 'failed', 'it': 'failed'}, 'both zones failed', what='zones failed')
            with _Net(AF, {'': ('http', 404)}) as net:
                view, res = _run(RJ, BS, 'fetch', {'zones': ['cyn']}, ctx)
            c.eq((view['zones']['cyn']['sources']['openaip'], view['zones']['cyn']['state'], len(net.calls)), ({'state': 'skipped', 'error': 'absent'}, 'done', 0),
                 'a zone without a two-letter code has no openAIP export: absent, the zone done, no request', what='cyn')
    finally:
        AF.ukmil, AF.navcan = saved


# ---------------------------------------------------------------------------------------------------------------------------------------------
def _snapshot(data):
    out = {}
    for d, dirs, files in os.walk(data):
        dirs[:] = [x for x in dirs if x != '.git']
        for f in files:
            p = os.path.join(d, f)
            out[os.path.relpath(p, data).replace(os.sep, '/')] = os.path.getsize(p)
    return out


def _tree(data):
    """Un arbre data/ d'essai : les sources de plusieurs zones, des caches, la base construite, proc/ ; deux fichiers de gb et fr SUIVIS par git."""
    files = {
        'sia/openaip/gb_asp.geojson': 'a' * 100, 'sia/openaip/gb_apt.geojson': 'b' * 50, 'sia/openaip/de_asp.geojson': 'c' * 10,
        'sia/aixm5/LE_x_AIP_DS_FULL_Airspace.xml': 'd' * 20, 'sia/geojson/faa_sua.geojson': 'e' * 30, 'sia/geojson/faa_class.geojson': 'e' * 5,
        'sia/zones/gb/ukmil_enr52.geojson': 'f' * 40, 'sia/zones/gb/ukmil_ENR-5-2.pdf': 'g' * 60, 'sia/zones/gb/sub/y.json': 'h' * 7, 'sia/zones/nat/nat_tracks.json': 'i' * 9,
        'sia/XML_SIA_2026-10-01.xml': 'j' * 200, 'sia/AIXM4.5_all_FR_OM_2026-10-01.xml': 'k' * 300, 'sia/sia-airspaces-2026-10-01.xml': 'l' * 11, 'sia/miam-enr-5-7-tracks.xml': 'm' * 12,
        'sia/miam-other.xml': 'n' * 13, 'sia/mora.csv': 'o' * 14, 'sia/base/fr/2026-10-01/airspaces.json': 'p' * 15, 'sia/base/index.json': 'q' * 16, 'proc/manual/LFPO.json': 'r' * 17,
        'local/eaip/2026-10-01/a.pdf': 's' * 400, 'local/eaip/2026-10-01/b.txt': 't' * 8, 'local/other/z.bin': 'u' * 6, 'AircraftDB/aircraft_db.js': 'v' * 5}
    for rel, text in files.items():
        p = data / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')
    return files


@case('K55', 'Raw sources: base/purge on a temporary data tree (sources and caches removed, tracked files kept, base and proc untouched, dry run, escapes refused)', 'K', static=True,
      rule='frame/aerodb/INTEGRATION (purge): a zone\'s raw sources and caches go; never sia/base, never proc/, never a file tracked by git, never a link or a path out of data/sia and data/local')
def k55(c):
    RJ, BS, AF, DS = _mods()
    TRACKED = ('sia/openaip/gb_apt.geojson', 'sia/AIXM4.5_all_FR_OM_2026-10-01.xml')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = _repo(DS, td)
        files = _tree(data)
        _git(DS, data, 'add', '--', *TRACKED)
        _git(DS, data, '-c', 'user.name=T', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'initial')
        ctx = _ctx(DS, data)
        before = _snapshot(data)
        gb_files = ['sia/openaip/gb_asp.geojson', 'sia/zones/gb/ukmil_enr52.geojson', 'sia/zones/gb/ukmil_ENR-5-2.pdf', 'sia/zones/gb/sub/y.json']
        fr_files = ['sia/XML_SIA_2026-10-01.xml', 'sia/sia-airspaces-2026-10-01.xml', 'sia/miam-enr-5-7-tracks.xml', 'sia/miam-other.xml']
        fr_cache = ['local/eaip/2026-10-01/a.pdf', 'local/eaip/2026-10-01/b.txt']
        want_gb = {'files': len(gb_files), 'bytes': sum(len(files[f]) for f in gb_files)}
        want_fr = {'files': len(fr_files) + len(fr_cache), 'bytes': sum(len(files[f]) for f in fr_files + fr_cache)}
        # --- dry run: the same view and result, nothing removed
        view, res = _run(RJ, BS, 'purge', {'zones': ['gb', 'fr'], 'dry': True}, ctx)
        c.eq(_snapshot(data), before, 'a dry run removes nothing', what='dry tree')
        c.eq(res['removed'], {'gb': want_gb, 'fr': want_fr}, 'the dry run counts what would go: gb (its openaip, its zones/gb tree) and fr (AIXM, XML_SIA, sia-airspaces, miam files, the eAIP cache); the tracked files are not counted', what='dry counts')
        c.eq(res['warnings'], [{'code': 'kept-tracked', 'count': 2}, {'code': 'shared-fr'}], 'two tracked files kept (counted); France is shared', what='dry warnings')
        c.eq((res['ok'], 'reason' in res), (True, False), 'ok', what='dry verdict')
        dry_view = {k: dict(v) for k, v in view['zones'].items()}
        # --- the real purge
        view, res = _run(RJ, BS, 'purge', {'zones': ['gb', 'fr']}, ctx)
        c.eq({k: dict(v) for k, v in view['zones'].items()}, dry_view, 'the same view as the dry run (state done, files, bytes)', what='view')
        c.eq(dry_view, {'gb': {'state': 'done', **want_gb}, 'fr': {'state': 'done', **want_fr}}, 'the view: state, files, bytes by zone', what='view shape')
        c.eq((view['unit'], view['done'], view['total'], view['step']), ('zones', 2, 2, '2 zones sur 2'), 'the head in zones', what='head')
        c.eq(res['removed'], {'gb': want_gb, 'fr': want_fr}, 'the same result as the dry run', what='removed')
        after = _snapshot(data)
        c.eq(sorted(set(before) - set(after)), sorted(gb_files + fr_files + fr_cache), 'exactly the zone\'s sources and caches are gone', what='gone')
        for rel in TRACKED:
            c.ok(rel in after, rel, 'a tracked file is kept')
        c.ok(all(rel in after for rel in ('sia/openaip/de_asp.geojson', 'sia/aixm5/LE_x_AIP_DS_FULL_Airspace.xml', 'sia/geojson/faa_sua.geojson', 'sia/zones/nat/nat_tracks.json', 'sia/mora.csv', 'AircraftDB/aircraft_db.js', 'local/other/z.bin')),
             str(sorted(after)), 'other zones, mora.csv, AircraftDB and other caches untouched')
        c.ok(all(rel in after for rel in ('sia/base/fr/2026-10-01/airspaces.json', 'sia/base/index.json', 'proc/manual/LFPO.json')), str(sorted(after)), 'sia/base and proc/ are never touched, even purging fr')
        c.ok(not (data / 'sia' / 'zones' / 'gb').exists() and not (data / 'local' / 'eaip').exists(), 'folders left', 'the folders the purge emptied are removed (zones/gb, local/eaip)')
        c.ok((data / 'sia' / 'zones' / 'nat').is_dir() and (data / 'sia' / 'openaip').is_dir(), 'folders', 'other folders stay')
        c.eq(res['warnings'], [{'code': 'kept-tracked', 'count': 2}, {'code': 'shared-fr'}], 'warnings: two tracked files kept; France is shared', what='warnings')
        c.eq(_git(DS, data, 'status', '--short').stdout.strip().count('D '), 0, 'nothing tracked was deleted in the data repository', what='git status')

        # --- what: caches only / sources only; a zone with nothing
        data2 = _repo(DS, _sub(td, 'b'))
        _tree(data2)
        ctx2 = _ctx(DS, data2)
        view, res = _run(RJ, BS, 'purge', {'zones': ['fr', 'es'], 'what': ['caches']}, ctx2)
        c.eq(res['removed'], {'fr': {'files': 2, 'bytes': 408}, 'es': {'files': 0, 'bytes': 0}}, 'caches only: fr\'s eAIP cache goes, es has none', what='caches only')
        c.eq(res['warnings'], [], 'no shared-fr when no source is purged', what='caches warnings')
        c.ok((data2 / 'sia' / 'XML_SIA_2026-10-01.xml').is_file() and not (data2 / 'local' / 'eaip').exists(), 'files', 'the SIA files stay, the cache is gone')
        view, res = _run(RJ, BS, 'purge', {'zones': ['es', 'us', 'nat'], 'what': ['sources']}, ctx2)
        c.eq(res['removed'], {'es': {'files': 1, 'bytes': 20}, 'us': {'files': 2, 'bytes': 35}, 'nat': {'files': 1, 'bytes': 9}}, 'sources only: ENAIRE\'s file, the FAA files (sua and class), the NAT tracks', what='sources only')
        c.ok((data2 / 'sia' / 'openaip' / 'gb_asp.geojson').is_file(), 'files', 'gb untouched')
        # --- no repository: everything goes, nothing to keep
        data3 = Path(td) / 'c'
        data3.mkdir()
        _tree(data3)
        view, res = _run(RJ, BS, 'purge', {'zones': ['gb']}, {'data': str(data3), 'secrets': str(Path(td) / 's')})
        c.eq((res['removed']['gb'], res['warnings']), ({'files': want_gb['files'] + 1, 'bytes': want_gb['bytes'] + len(files['sia/openaip/gb_apt.geojson'])}, []),
             'without a data repository nothing is tracked: all of gb goes (its tracked file of the other tree too), no warning', what='no repo')

        # --- an escape: a link inside a zone folder is not followed; the path guard refuses '..' and links
        data4 = _repo(DS, _sub(td, 'd'))
        _tree(data4)
        outside = Path(td) / 'outside'
        outside.mkdir()
        (outside / 'precious.txt').write_text('keep', encoding='utf-8')
        linked = False
        for kind, link, target in (('dir', data4 / 'sia' / 'zones' / 'gb' / 'out', outside), ('file', data4 / 'sia' / 'openaip' / 'gb_link.geojson', outside / 'precious.txt')):
            try:
                os.symlink(target, link, target_is_directory=(kind == 'dir'))
                linked = True
            except (OSError, NotImplementedError):
                if kind == 'dir' and os.name == 'nt':  # no privilege for a symbolic link: a junction, which os.walk follows
                    r = subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(target)], capture_output=True)
                    linked = linked or r.returncode == 0
        ctx4 = _ctx(DS, data4)
        view, res = _run(RJ, BS, 'purge', {'zones': ['gb']}, ctx4)
        c.ok((outside / 'precious.txt').read_text(encoding='utf-8') == 'keep', 'the file outside was removed', 'a link or junction in a zone folder is never followed: the file outside data/ is still there')
        c.ok(not (data4 / 'sia' / 'openaip' / 'gb_asp.geojson').exists(), 'gb_asp left', 'the zone\'s own files are removed all the same')
        if linked:
            c.ok(any(w['code'] == 'unsafe-path' for w in res['warnings']), str(res['warnings']), 'a refused path is counted in the warnings (unsafe-path)')
        sia = os.path.realpath(data4 / 'sia')
        c.eq([BS._inside(p, sia) for p in (str(data4 / 'sia' / 'openaip' / '..' / '..' / 'proc' / 'manual' / 'LFPO.json'), str(data4 / 'sia' / '..' / 'local' / 'other' / 'z.bin'), str(outside / 'precious.txt'),
                                           str(data4 / 'sia' / 'mora.csv'), str(data4 / 'sia' / 'openaip' / 'de_asp.geojson'))], [False, False, False, True, True],
             'the guard: ".." out of data/sia, another folder and a file outside are refused; files inside accepted', what='guard')

        # --- git failing: nothing is guessed, nothing is removed, the zone says so
        data5 = _repo(DS, _sub(td, 'e'))
        _tree(data5)
        ctx5 = dict(_ctx(DS, data5), git_cmd=lambda *a: [sys.executable, '-c', 'import sys; sys.exit(3)'])
        b5 = _snapshot(data5)
        view, res = _run(RJ, BS, 'purge', {'zones': ['gb', 'de']}, ctx5)
        c.eq(({k: (v['state'], v.get('error')) for k, v in view['zones'].items()}, _snapshot(data5) == b5, res['ok'], res['reason']),
             ({'gb': ('failed', 'git'), 'de': ('failed', 'git')}, True, False, 'failed'), 'git cannot say what is tracked: both zones fail (git), nothing is removed', what='git failing')
        # --- cancelled before the first zone
        view, res = _run(RJ, BS, 'purge', {'zones': ['gb', 'de']}, ctx5, cancel=True)
        c.eq((res['ok'], res['reason'], res['removed'], {k: v['state'] for k, v in view['zones'].items()}), (False, 'cancelled', {}, {'gb': 'waiting', 'de': 'waiting'}), 'cancelled: nothing done, the zones not reached stay waiting', what='cancelled')


# ---------------------------------------------------------------------------------------------------------------------------------------------
@case('K56', 'Raw sources: the data repository template ignores them (sia/openaip, zones, aixm5, geojson, miam, the aircraft HTTP cache, __pycache__)', 'K', static=True,
      rule='DECISIONS 30 Oct 2026: the raw sources leave the data repository; the built base (sia/base), proc/ and AircraftDB/aircraft_db.js stay tracked')
def k56(c):
    RJ, BS, AF, DS = _mods()
    tpl = ROOT / 'tools' / 'data_template' / '.gitignore'
    text = tpl.read_text(encoding='utf-8')
    for line in ('sia/AIXM*.xml', 'sia/XML_SIA_*.xml', 'sia/sia-airspaces-*.xml', 'sia/_archives/', 'sia/openaip/', 'sia/zones/', 'sia/aixm5/', 'sia/geojson/', 'sia/miam-*.xml',
                 'AircraftDB/aircraft_http_cache.json', '**/__pycache__/'):
        c.ok(line in text.splitlines(), line, f'the template has the line {line}')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        data.mkdir()
        _git(DS, data, 'init', '-q')
        (data / '.gitignore').write_text(text, encoding='utf-8')

        def ignored(rel):
            return _git(DS, data, 'check-ignore', '-q', '--', rel).returncode == 0
        ign = ['sia/openaip/gb_asp.geojson', 'sia/zones/gb/ukmil_enr52.geojson', 'sia/zones/nat/nat_tracks.json', 'sia/aixm5/LE_x.xml', 'sia/geojson/faa_sua.geojson', 'sia/miam-enr-5-7-tracks.xml',
               'sia/XML_SIA_2026-10-01.xml', 'AircraftDB/aircraft_http_cache.json', 'tools/__pycache__/x.pyc', 'a/b/__pycache__/y.pyc']
        keep = ['sia/base/fr/2026-10-01/airspaces.json', 'sia/base/index.json', 'sia/mora.csv', 'sia/vfr/x.json', 'proc/manual/LFPO.json', 'AircraftDB/aircraft_db.js', 'AircraftDB/aircraft_perf.js']
        c.eq([p for p in ign if not ignored(p)], [], 'the raw sources, the aircraft HTTP cache and the Python caches are ignored', what='not ignored')
        c.eq([p for p in keep if ignored(p)], [], 'the built base, mora.csv, proc/ and the aircraft database stay tracked', what='ignored by mistake')


# ---------------------------------------------------------------------------------------------------------------------------------------------
class _Resp:
    """Une réponse HTTP d'essai pour urlopen : Content-Length annoncé (ou absent) et un corps lu par morceaux."""

    def __init__(self, body, length=None):
        self.body, self.pos, self.headers = body, 0, {'Content-Length': str(length)} if length is not None else {}

    def read(self, n=-1):
        part = self.body[self.pos:] if n < 0 else self.body[self.pos:self.pos + n]
        self.pos += len(part)
        return part

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass


@case('K57', 'Raw sources: what aero_fetch takes from a server (ENAIRE names under sia/aixm5, NAV CANADA on its own host in https, 200 MB per response)', 'K', static=True,
      rule='Security review of 30 Oct 2026 (aero_fetch): a name read from a page writes a file only after proc_pdf.safe_path; an address read from a page is requested only on the host of BASE in https; get() stops at MAX_BYTES')
def k57(c):
    RJ, BS, AF, DS = _mods()
    import navcan_dah as NC
    # --- ENAIRE: a name with a backslash, a dot-dot or a sub-folder is never written; a good one is, and the previous amendment goes
    bad = [r'LE_x\..\..\evil_AIP_DS_FULL_Airspace.xml', 'LE_../../evil_AIP_DS_FULL_Airspace.xml', 'LE_a/b_AIP_DS_FULL_Airspace.xml']
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        (data / 'sia' / 'aixm5').mkdir(parents=True)
        page = ''.join(f'<a href="contenido_Datasets/{n}">x</a>' for n in bad).encode()
        with _Net(AF, {'DatosDigitales-en.html': page, 'AIP_DS_FULL': b'<evil/>'}) as net:
            out, err = AF.enaire(str(data))
        c.eq((out, [u for u, _ in net.calls if 'contenido_Datasets' in u]), ([], []), 'ENAIRE: a name with a backslash, a dot-dot or a slash is not taken from the page; nothing is requested', what='bad names')
        c.eq(sorted(p.relative_to(Path(td)).as_posix() for p in Path(td).rglob('*') if p.is_file()), [], 'nothing is written anywhere in the temporary folder', what='written')
        c.eq(len(err), 2, 'both datasets say they are not found on the page (parse)', what='errors')
        old = data / 'sia' / 'aixm5' / 'LE_2026_09_AIP_DS_FULL_Airspace.xml'
        old.write_bytes(b'<old/>')
        (data / 'sia' / 'aixm5' / 'notes.xml').write_bytes(b'<keep/>')
        with _Net(AF, {'DatosDigitales-en.html': _page_enaire(), 'AIP_DS_FULL_Airspace': b'<a/>', 'AIP_DS_FULL_EnRoute': b'<e/>'}) as net:
            out, err = AF.enaire(str(data))
        c.eq((sorted(os.listdir(data / 'sia' / 'aixm5')), err), (['LE_2026_10_AIP_DS_FULL_Airspace.xml', 'LE_2026_10_AIP_DS_FULL_EnRoute.xml', 'notes.xml'], []),
             'a good name is written under sia/aixm5, the previous amendment of the same dataset removed, another file kept', what='good name')
        c.ok(all(u.startswith(AF.ENAIRE + 'contenido_Datasets/LE_2026_10_') for u, _ in net.calls[1:]), str(net.calls), 'the datasets are requested on the ENAIRE address only')
    # --- NAV CANADA: only https on www.navcanada.ca
    page = ('<a href="http://www.navcanada.ca/dah20260901.pdf"> <a href="https://evil.example/dah20261001.pdf"> <a href="https://www.navcanada.ca.evil.example/dah20261002.pdf">'
            '<a href="//evil.example/dah20261003.pdf"> <a href="/en/dah20260801.pdf">')
    c.eq(NC.current_url(page, '20261029'), 'https://www.navcanada.ca/en/dah20260801.pdf', 'NAV CANADA: http://, another host or a look-alike host are set aside; the relative link is resolved on BASE', what='navcan')
    c.eq(NC.current_url('<a href="https://evil.example/dah20261001.pdf">', '20261029'), None, 'NAV CANADA: no link on its own host -> none (the page says the guide is not found)', what='navcan none')
    c.eq(NC.current_url('<a href="https://www.navcanada.ca/a/dah20260101.pdf"><a href="https://www.navcanada.ca/a/dah20270101.pdf">', '20261029'),
         'https://www.navcanada.ca/a/dah20260101.pdf', 'NAV CANADA: the latest edition already in force', what='navcan in force')
    # --- get(): 200 MB at most, stopped cleanly (an OSError: the source fails as network, the present file is kept)
    saved = (AF._open, AF.MAX_BYTES)
    try:
        AF.MAX_BYTES = 1000
        for body, length, ok in ((b'x' * 999, 999, True), (b'x' * 1000, None, True), (b'x' * 1001, None, False), (b'x' * 10, 5000, False), (b'x' * 3000, 10, False)):
            AF._open = lambda req, timeout, quiet, b=body, n=length: _Resp(b, n)
            try:
                got = AF.get('https://example.invalid/x')
                res = ('ok', len(got))
            except AF.TooLarge as e:
                res = ('too-large', BS.classify(e)['error'])
            c.eq(res, ('ok', len(body)) if ok else ('too-large', 'network'), f'get: {len(body)} bytes, Content-Length {length} -> {"read" if ok else "stopped (network)"}', what=f'get {len(body)}/{length}')
    finally:
        AF._open, AF.MAX_BYTES = saved
    c.eq(AF.MAX_BYTES, 200 * 1024 * 1024, 'the cap is 200 MB per response', what='MAX_BYTES')


# ---------------------------------------------------------------------------------------------------------------------------------------------
@case('K60', 'Raw sources: an openAIP export a country does not have (404) is absent, not a failure; remembered for the cycle; a 5xx stays a failure', 'K', static=True,
      rule='frame/aerodb/INTEGRATION (fetch): a 404 on an optional per-country export is absent (one line per pass, the zone done), remembered per AIRAC cycle outside data/ and not asked again; only a 5xx, a time-out or an unreadable answer is a failure, said per file; the launcher\'s console carries only what needs an action')
def k60(c):
    RJ, BS, AF, DS = _mods()
    lay = json.dumps({'type': 'FeatureCollection', 'features': [{'type': 'Feature'}]}).encode()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = _repo(DS, td)
        ctx = _ctx(DS, data)
        routes = {'kh_apt': lay, 'kh_asp': ('http', 404), 'kh_nav': ('http', 404), 'kh_rpp': ('http', 404), 'iq_': ('http', 404)}
        g = BS.fetch.__globals__
        old = g['sources_of']
        g['sources_of'] = lambda z: ('openaip',)
        try:
            with _Net(AF, dict(routes)) as net:
                view, res = _run(RJ, BS, 'fetch', {'zones': ['kh', 'iq']}, ctx)
            z = view['zones']
            c.eq((z['kh']['state'], z['kh']['sources']['openaip']), ('done', {'state': 'downloaded', 'files': 1, 'bytes': len(lay)}),
                 'kh: the layer it has written, the three it has not are passed over: the zone done', what='kh')
            c.eq((z['iq']['state'], z['iq']['sources']['openaip']), ('done', {'state': 'skipped', 'error': 'absent'}), 'iq: no export at all is absent, the zone done', what='iq')
            c.eq((res['ok'], res['failed'], res['absent']), (True, [], ['iq_apt', 'iq_asp', 'iq_nav', 'iq_rpp', 'kh_asp', 'kh_nav', 'kh_rpp']), 'ok, nothing failed, the absent layers listed', what='result')
            lines = [x for x in view['log'] if 'openAIP' in x or 'échec' in x]
            c.eq(lines, ["openAIP : pas d'export pour iq (apt, asp, nav, rpp), kh (asp, nav, rpp)"], 'one line for the pass, never an « échec » line', what='log')
            saved = json.loads((Path(td) / 'cache' / BS.ABSENT_FILE).read_text(encoding='utf-8'))
            c.eq(saved, {'cycle': BS.airac_start(), 'absent': res['absent']}, 'remembered for the AIRAC cycle, in the cache folder outside data/', what='cache')
            c.ok(not any(p.name == BS.ABSENT_FILE for p in Path(data).rglob('*')), 'data/', 'nothing written in data/ for it')
            # the next pass of the same cycle asks only for what exists
            with _Net(AF, dict(routes)) as net:
                view, res = _run(RJ, BS, 'fetch', {'zones': ['kh', 'iq']}, ctx)
            c.eq(sorted(u.rsplit('/', 1)[-1] for u, _ in net.calls), ['kh_apt.geojson'], 'same cycle: the absent layers are not asked again', what='second pass')
            c.eq((res['absent'], view['zones']['iq']['sources']['openaip']), (['iq_apt', 'iq_asp', 'iq_nav', 'iq_rpp', 'kh_asp', 'kh_nav', 'kh_rpp'], {'state': 'skipped', 'error': 'absent'}),
                 'still said absent', what='second result')
            # another cycle: asked again; a 5xx stays a failure, said per file
            (Path(td) / 'cache' / BS.ABSENT_FILE).write_text(json.dumps({'cycle': '2000-01-01', 'absent': ['kh_asp', 'kh_nav', 'kh_rpp']}), encoding='utf-8')
            with _Net(AF, {**routes, 'kh_asp': ('http', 503)}) as net:
                view, res = _run(RJ, BS, 'fetch', {'zones': ['kh']}, ctx)
            c.eq(sorted(u.rsplit('/', 1)[-1] for u, _ in net.calls), ['kh_apt.geojson', 'kh_asp.geojson', 'kh_nav.geojson', 'kh_rpp.geojson'], 'another cycle: asked again', what='new cycle')
            c.eq((res['failed'], view['zones']['kh']['state'], res['absent']), ([{'zone': 'kh', 'source': 'openaip', 'error': 'http', 'status': 503, 'message': 'kh_asp : HTTP 503'}], 'failed', ['kh_nav', 'kh_rpp']),
                 'a 503 is a failure (http 503); the 404s still absent', what='5xx')
            c.ok(any('kh: openaip échec (http 503)' in x for x in view['log']), str(view['log']), 'the failure is said in the job log, per file')
        finally:
            g['sources_of'] = old
    # aero_fetch asks the launcher's opener not to write an expected absence in its console (outbound absent_ok), and does write the rest
    seen = []

    def fake(req, timeout, quiet):
        seen.append((req.full_url.rsplit('/', 1)[-1], 404 in quiet))
        raise urllib.error.HTTPError(req.full_url, 404, 'not found', {}, None)
    saved = AF._open
    AF._open = fake
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            gone = []
            out, err = AF.openaip(td, ['kh'], layers=('rpp',), absent=gone)
    finally:
        AF._open = saved
    c.eq((seen, out, err, gone), ([('kh_rpp.geojson', True)], [], [], ['kh_rpp']), 'openaip(): asked with absent_ok, the 404 absent, no error', what='absent_ok')
    import contextlib
    import io
    import outbound

    class Answer(urllib.request.BaseHandler):  # le serveur d'essai : répond le code demandé, sans réseau (avant le gestionnaire https)
        handler_order = 100

        def __init__(self, code):
            self.code = code

        def https_open(self, req):
            raise urllib.error.HTTPError(req.full_url, self.code, 'x', {}, None)
    lines = []
    for code, quiet in ((404, (404, 410)), (503, (404, 410)), (404, ())):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                outbound.opener(Answer(code), quiet=quiet).open(urllib.request.Request('https://s3.openaip.net/x/kh_rpp.geojson'), timeout=5)
            except urllib.error.HTTPError:
                pass
        lines.append(buf.getvalue().count('[sortant] échec'))
    c.eq(lines, [0, 1, 1], "the launcher's console: an expected absence (404, quiet) not written; a 503, or a 404 not declared expected, written", what='console')



# ---------------------------------------------------------------------------------------------------------------------------------------------
@case('K61', 'Raw sources: a 304 Not Modified is « unchanged » (the copy kept, nothing in the launcher\'s console); a 304 without a copy asks again without condition', 'K', static=True,
      rule='frame/aerodb/INTEGRATION (fetch): a conditional request answered 304 keeps the local copy and is a success; only a 5xx, a time-out or an unreadable answer is a failure; a 304 with no copy behind it is asked again without condition')
def k61(c):
    import contextlib
    import email.message
    import io
    import urllib.response
    RJ, BS, AF, DS = _mods()
    import outbound  # tools/ est dans le chemin une fois _mods() passé
    lay = json.dumps({'type': 'FeatureCollection', 'features': [{'type': 'Feature'}]}).encode()

    class Server(urllib.request.BaseHandler):  # le serveur d'essai, sans réseau : 304 à une requête conditionnelle (ou toujours), sinon le fichier
        handler_order = 100

        def __init__(self, always_304=False):
            self.always, self.seen = always_304, []

        def https_open(self, req):
            cond, fresh = req.has_header('If-modified-since'), req.has_header('Cache-control')
            self.seen.append(('cond' if cond else 'fresh' if fresh else 'plain', req.full_url.rsplit('/', 1)[-1]))
            if cond or (self.always and not fresh):
                raise urllib.error.HTTPError(req.full_url, 304, 'Not Modified', email.message.Message(), None)
            h = email.message.Message()
            h['Content-Length'] = str(len(lay))
            r = urllib.response.addinfourl(io.BytesIO(lay), h, req.full_url, 200)
            r.msg = 'OK'
            return r

    saved = dict(AF._OPENERS)
    try:
        for always, label in ((False, 'copy present'), (True, 'no copy')):
            srv = Server(always)
            AF._OPENERS.clear()
            for quiet in ((304, 404, 410), (404, 410), (304, ), ()):
                AF._OPENERS[quiet] = outbound.opener(srv, quiet=quiet)
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                path = Path(td) / 'sia' / 'openaip' / 'de_asp.geojson'
                if not always:
                    path.parent.mkdir(parents=True)
                    path.write_bytes(b'{"old": 1}')
                    m0 = path.stat().st_mtime_ns
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    out, err = AF.openaip(td, ['de'], layers=('asp', ))
                if not always:
                    c.eq((out, err, path.read_bytes(), path.stat().st_mtime_ns, srv.seen), ([{'name': 'de_asp.geojson', 'bytes': 10, 'unchanged': True}], [], b'{"old": 1}', m0,
                                                                                         [('cond', 'de_asp.geojson')]),
                         '304: unchanged, the copy kept as it was (bytes and date), one conditional request', what='304 copy')
                else:
                    c.eq((err, path.read_bytes(), srv.seen), ([], lay, [('plain', 'de_asp.geojson'), ('fresh', 'de_asp.geojson')]),
                         '304 with no copy behind it (no condition sent): asked again without condition, the file written, no failure', what='304 no copy')
                c.eq(buf.getvalue().count('[sortant]'), 0, f'{label}: nothing in the launcher\'s console', what=f'console {label}')
        # a 304 again on the fresh request is an error (the server is wrong), said
        srv = Server(True)
        srv.https_open = lambda req: (_ for _ in ()).throw(urllib.error.HTTPError(req.full_url, 304, 'Not Modified', email.message.Message(), None))
        AF._OPENERS.clear()
        for quiet in ((304, ), ()):
            AF._OPENERS[quiet] = outbound.opener(srv, quiet=quiet)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                AF.get('https://s3.openaip.net/x/de_asp.geojson')
                got = 'returned'
            except urllib.error.HTTPError as e:
                got = e.code
        c.eq((got, buf.getvalue().count('[sortant] échec')), (304, 1), 'a 304 to the request without condition is an error, said once', what='304 twice')
    finally:
        AF._OPENERS.clear()
        AF._OPENERS.update(saved)


# ---------------------------------------------------------------------------------------------------------------------------------------------
@case('K64', 'Raw sources: the cycle the workstation holds per dated source (SIA, NATS, ENAIRE), in the plan and the end of base/fetch', 'K', static=True,
      rule='Simplification 1 Nov 2026: base/fetch (plan and end) and base/build give sources: { <dated source>: { cycle | null, current, stale } }, read from the dates the files carry; a source without AIRAC has none')
def k64(c):
    import datetime
    RJ, BS, AF, DS = _mods()
    import aero_cycles as C
    d = datetime.date
    c.eq([C.airac_start(d(2026, 1, 21)), C.airac_start(d(2026, 1, 22)), C.airac_start(d(2026, 10, 28)), C.airac_start(d(2026, 10, 29))],
         ['2025-12-25', '2026-01-22', '2026-10-01', '2026-10-29'], 'the AIRAC calendar (2601 on 22 Jan, 2610 on 1 Oct, 2611 on 29 Oct)', what='calendar')
    names = ['XML_SIA_2026-10-01.xml', 'AIXM4.5_all_FR_OM_2026-10-29.xml', 'sia-airspaces-2026-10-01.xml', 'zones/gb/EG_AIP_DS_FULL_20261001.xml',
             'zones/gb/EG_OBS_DS_AREA1_FULL_20261030.xml', 'aixm5/LE_Amdt_A_2026_10_AIP_DS_FULL_EnRoute.xml', 'aixm5/LE_Amdt_2026_411_AIP_DS_FULL_Airspace.xml',
             'openaip/de_asp.geojson', 'zones/gb/ukmil_enr52.geojson', 'XML_SIA_2026-13-40.xml', 'miam-enr-5-7-tracks.xml']
    c.eq([C.cycled(n) for n in names], [('sia', '2026-10-01'), ('sia', '2026-10-29'), ('sia', '2026-10-01'), ('nats', '2026-10-01'), None, None,
                                        None, None, None, None, None],
         'the cycle in the names: SIA dates, the NATS AIP date only (SOG-0077: the OBS and UAS sets of another date do not date the zone); ENAIRE\'s names say none (« A_2026_10 » is its 10th amendment, not cycle 2610), openAIP, UK Mil, an impossible date: none', what='names')
    # ENAIRE: the cycle is read in the file, the latest validTime start up to today (the EnRoute « A_2026_10 » valid from 29 Oct 2026 is cycle 2611, SOG-0025)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td0:
        sia = Path(td0) / 'sia'
        (sia / 'aixm5').mkdir(parents=True)
        vt = lambda *ds: '<m>' + ''.join(f'<gml:validTime><gml:TimePeriod gml:id="t{i}"><gml:beginPosition>{x}T00:00:00Z</gml:beginPosition></gml:TimePeriod></gml:validTime>' for i, x in enumerate(ds)) + '</m>'
        (sia / 'aixm5' / 'LE_Amdt_A_2026_10_AIP_DS_FULL_EnRoute.xml').write_text(vt('2013-07-01', '2026-10-29', '2026-10-01', '2026-12-17'), encoding='utf-8')   # 2026-12-17: later than today, ignored
        (sia / 'aixm5' / 'LE_Amdt_2026_411_AIP_DS_FULL_Airspace.xml').write_text(vt('2025-10-02', '2026-10-01'), encoding='utf-8')
        (sia / 'aixm5' / 'LE_Amdt_2026_412_AIP_DS_FULL_Obstacles_LEBL.xml').write_text(vt('2026-10-29'), encoding='utf-8')        # not an Airspace / EnRoute set: not read for the cycle
        (sia / 'aixm5' / 'LE_bad_AIP_DS_FULL_EnRoute.xml').write_bytes(b'\xff\xfe not xml')
        today = d(2026, 11, 5)
        c.eq([C.cycled(f'aixm5/{n}', str(sia), today) for n in ('LE_Amdt_A_2026_10_AIP_DS_FULL_EnRoute.xml', 'LE_Amdt_2026_411_AIP_DS_FULL_Airspace.xml', 'LE_Amdt_2026_412_AIP_DS_FULL_Obstacles_LEBL.xml', 'LE_bad_AIP_DS_FULL_EnRoute.xml')],
             [('enaire', '2026-10-29'), ('enaire', '2026-10-01'), None, None], 'ENAIRE: the cycle of the file is its latest validTime start up to today; a later date, another set, an unreadable file: not counted', what='enaire files')
        c.eq(C.report(['aixm5/LE_Amdt_A_2026_10_AIP_DS_FULL_EnRoute.xml', 'aixm5/LE_Amdt_2026_411_AIP_DS_FULL_Airspace.xml'], today, str(sia))['enaire'],
             {'cycle': '2026-10-29', 'current': '2026-10-29', 'stale': False}, 'the source holds the newest of its files: current, not stale (the Airspace set of AMDT 411 does not make it old)', what='enaire report')
    # one rule with the source table (shared/aero_zones.js, mirrored in base_sources): the same source for each dated file, the same zone per source
    c.eq([BS.file_source(n)['source'] for n in names if C.cycled(n)], [C.cycled(n)[0] for n in names if C.cycled(n)], 'each dated file belongs to the source the table says', what='mirror files')
    c.ok(all(s in BS.sources_of(z) for s, z in C.CYCLED.items()), str(C.CYCLED), 'each dated source is a source of its zone in the table')
    c.ok(not any(s in C.CYCLED for z in ('de', 'us', 'ca', 'nat') for s in BS.sources_of(z)), 'others', 'zones fed only by sources without AIRAC have no dated source (Italy is not one of them since SOG-0742 lot A: ENAV is a dated source)')
    rep = C.report(names, d(2026, 11, 1))
    c.eq(rep, {'sia': {'cycle': '2026-10-29', 'current': '2026-10-29', 'stale': False}, 'nats': {'cycle': '2026-10-01', 'current': '2026-10-29', 'stale': True},
               # d5efd8abe (Slovenia, SOG-0765): the source `sloveniacontrol` joins the sources that this case measures, with the value of `lps` (no cycle, a hand-only deposit); nothing else changes
               # 4 Dec 2026 (Hungary): the source `hungarocontrol` joins the sources that this case measures, with the value of `anslt` (the EAD, read by the user's gesture); nothing else changes
               'enaire': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'airnav': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'lfv': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'navpt': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'avians': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'aimbe': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'naviair': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'enav': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'skyguide': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'austrocontrol': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'fintraffic': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'lvnl': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'eans': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'lgs': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'avinor': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'anslt': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'anscr': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'lps': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'albcontrol': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'sloveniacontrol': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'sia_eaip_html': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'hungarocontrol': {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'kazaeronavigatsia': {'cycle': None, 'current': '2026-10-29', 'stale': False}},
         'report: the newest cycle of each source (NATS: the AIP alone dates it, SOG-0077; ENAIRE: none without its folder), stale when older than the cycle in force', what='report')
    c.eq(C.report([], d(2026, 11, 1))['sia'], {'cycle': None, 'current': '2026-10-29', 'stale': False}, 'no file: no cycle, not stale', what='no file')
    # base/fetch: the plan (in the view from the start) and the end carry it
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = _repo(DS, td)
        (data / 'sia' / 'zones' / 'gb').mkdir(parents=True)
        (data / 'sia' / 'XML_SIA_2026-10-01.xml').write_text('<x/>', encoding='utf-8')
        (data / 'sia' / 'zones' / 'gb' / 'EG_AIP_DS_FULL_20261001.xml').write_text('<x/>', encoding='utf-8')
        ctx = _ctx(DS, data)
        with _Net(AF, {'': ('http', 404)}):
            view, res = _run(RJ, BS, 'fetch', {'zones': ['de']}, ctx)
        cur = C.airac_start()
        want = {'sia': {'cycle': '2026-10-01', 'current': cur, 'stale': '2026-10-01' < cur}, 'nats': {'cycle': '2026-10-01', 'current': cur, 'stale': '2026-10-01' < cur},
                # d5efd8abe (Slovenia, SOG-0765): the source `sloveniacontrol` joins the sources that this case measures, with the value of `lps` (no cycle, a hand-only deposit); nothing else changes
                # 4 Dec 2026 (Hungary): the source `hungarocontrol` joins the sources that this case measures, with the value of `anslt` (the EAD, read by the user's gesture); nothing else changes
                'enaire': {'cycle': None, 'current': cur, 'stale': False}, 'airnav': {'cycle': None, 'current': cur, 'stale': False}, 'lfv': {'cycle': None, 'current': cur, 'stale': False}, 'navpt': {'cycle': None, 'current': cur, 'stale': False}, 'avians': {'cycle': None, 'current': cur, 'stale': False}, 'aimbe': {'cycle': None, 'current': cur, 'stale': False}, 'naviair': {'cycle': None, 'current': cur, 'stale': False}, 'enav': {'cycle': None, 'current': cur, 'stale': False}, 'skyguide': {'cycle': None, 'current': cur, 'stale': False}, 'austrocontrol': {'cycle': None, 'current': cur, 'stale': False}, 'fintraffic': {'cycle': None, 'current': cur, 'stale': False}, 'lvnl': {'cycle': None, 'current': cur, 'stale': False}, 'eans': {'cycle': None, 'current': cur, 'stale': False}, 'lgs': {'cycle': None, 'current': cur, 'stale': False}, 'avinor': {'cycle': None, 'current': cur, 'stale': False}, 'anslt': {'cycle': None, 'current': cur, 'stale': False}, 'anscr': {'cycle': None, 'current': cur, 'stale': False}, 'lps': {'cycle': None, 'current': cur, 'stale': False}, 'albcontrol': {'cycle': None, 'current': cur, 'stale': False}, 'sloveniacontrol': {'cycle': None, 'current': cur, 'stale': False}, 'sia_eaip_html': {'cycle': None, 'current': cur, 'stale': False}, 'hungarocontrol': {'cycle': None, 'current': cur, 'stale': False}, 'kazaeronavigatsia': {'cycle': None, 'current': cur, 'stale': False}}
        c.eq((view['sources'], res['sources']), (want, want), 'the plan and the end of base/fetch give the cycle held per dated source', what='fetch sources')


@case('K67', 'Data inventory: the seven places of « data », their size and tracking, read only, never a file path or a content', 'K', static=True,
      rule='SOG-0010 lot E2 (frame/settings/DATA_MAP.md § 5.1): tools/data_inventory.py gives seven rows (data/, data/local/, the raw SIA sources, the device cache, the suite\u2019s working folders, Downloads, the backups left at the root), each with its size, tracked / local / outside, and its writer; nothing is written, no path or content leaves')
def k67(c):
    RJ, BS, AF, DS = _mods()
    import data_inventory as DI
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        root = Path(td) / 'suite'
        (root / 'AircraftDB').mkdir(parents=True)
        (root / 'AircraftDB' / 'aircraft_db.js').write_text('x' * 1000, encoding='utf-8')
        (root / 'data_avant_2026-10-23_100032').mkdir()
        (root / 'data_avant_2026-10-23_100032' / 'old.json').write_text('y' * 500, encoding='utf-8')
        dl = Path(td) / 'Downloads'
        dl.mkdir()
        (dl / 'export_xml_bd_SIA_2026-10-29-v1.zip').write_bytes(b'z' * 2000)
        data = _repo(DS, td, {'airline/settings.json': '{"name":"X"}', 'proc/2026-10-29/LFPG.json': '{}', '.gitignore': 'local/\nsia/*.xml\nsia/*.zip\n'})
        (data / 'local' / 'cifp').mkdir(parents=True)
        (data / 'local' / 'cifp' / 'big.txt').write_text('l' * 3000, encoding='utf-8')
        (data / 'sia').mkdir()
        (data / 'sia' / 'XML_SIA_2026-10-01.xml').write_text('<x/>' * 100, encoding='utf-8')
        (data / 'sia' / 'AIXM4.5_all_FR_OM_2026-10-01.xml').write_text('<y/>' * 50, encoding='utf-8')
        before = sorted(str(p.relative_to(td)) for p in Path(td).rglob('*') if '.git' not in p.parts)
        rows = DI.inventory(str(data), str(root), str(dl), DS.git)
        after = sorted(str(p.relative_to(td)) for p in Path(td).rglob('*') if '.git' not in p.parts)
        c.eq([r['id'] for r in rows], list(DI.PLACES), 'seven rows, in the order of the table', what='ids')
        by = {r['id']: r for r in rows}
        c.eq([by[k]['present'] for k in DI.PLACES], [True, True, True, False, True, True, True], 'what exists on this workstation is present; the device cache is in the browser: absent here', what='present')
        c.eq([by[k]['state'] for k in DI.PLACES], ['tracked', 'local', 'local', 'outside', 'outside', 'outside', 'outside'],
             'tracking from git: the repository tracked, data/local/ ignored (local), the raw sources local, the rest outside the repository', what='states')
        c.eq((by['local']['bytes'], by['raw']['bytes'], by['raw']['files'], by['suite']['bytes'], by['downloads']['bytes'], by['backup']['bytes'], by['backup']['count']),
             (3000, 400 + 200, 2, 1000, 2000, 500, 1), 'sizes: local 3000, the two raw SIA files 600, the suite folders 1000, Downloads 2000, the backup 500 (one)', what='sizes')
        c.eq([by[k]['writer'] for k in DI.PLACES], ['launcher+pilots', 'launcher', 'user', 'app', 'suite', 'user', 'restoration'], 'one writer per place', what='writers')
        c.eq(before, after, 'read only: not a file created, changed or moved', what='read only')
        # a closed list of fields: nothing else (a path, a name, a content) can leave, whatever the folders hold
        allowed = {'id', 'present', 'bytes', 'files', 'truncated', 'state', 'writer', 'count'}
        c.eq(sorted({k for r in rows for k in r} - allowed), [], 'only the closed list of fields leaves: no path, no name, no content', what='fields')
        blob = json.dumps(rows)
        c.ok('XML_SIA' not in blob and 'LFPG' not in blob and 'big.txt' not in blob and 'suite' not in blob.replace('"suite"', ''), blob[:160], 'no file name, no path, no content in the answer')
        # without git: the repository state stays « unknown », never invented; the sizes are still read
        rows2 = {r['id']: r for r in DI.inventory(str(data), str(root), str(dl), None)}
        c.eq([rows2['repo']['state'], rows2['local']['state'], rows2['repo']['bytes'] > 0], ['unknown', 'unknown', True], 'without git the tracking is unknown, not guessed', what='no git')
        # an absent place does not fail
        gone = {r['id']: r for r in DI.inventory(str(Path(td) / 'nope'), str(Path(td) / 'nope2'), '', None)}
        c.eq([gone['repo']['present'], gone['downloads']['present'], gone['backup']['present']], [False, False, False], 'absent places are said absent, no exception', what='absent')
# ---------------------------------------------------------------------------------------------------------------------------------------------
@case('K68', 'base/pickup takes the openAIP exports of Downloads: GeoJSON as it is, the JSON array converted, the XML (openAIP 1.1) said, never a wrong country or a path', 'K', static=True,
      rule='SOG-0027 (5 Nov 2026): « Prendre le fichier téléchargé » accepts an openAIP export dropped in Downloads, at the place of the others (data/sia/openaip/), and says what it does with each file; openAIP stays the fallback behind the official sources')
def k68(c):
    RJ, BS, AF, DS = _mods()
    sq = [[[1, 40], [1.1, 40], [1.1, 40.1], [1, 40.1], [1, 40]]]
    gj = lambda cc: json.dumps({'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'geometry': {'type': 'Polygon', 'coordinates': sq},
                                                                           'properties': {'_id': 'a1', 'name': 'X', 'country': cc, 'upperLimit': {'value': 1}}}]})
    arr = lambda cc, n=2: json.dumps([{'_id': f'p{i}', 'name': f'P{i}', 'country': cc, 'compulsory': True, 'geometry': {'type': 'Point', 'coordinates': [-5.3, 6.8]}} for i in range(n)])
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        dl, data = Path(td) / 'Downloads', Path(td) / 'data'
        dl.mkdir()
        data.mkdir()
        (dl / 'kh_asp.geojson').write_text(gj('KH'), encoding='utf-8')               # GeoJSON: as it is
        (dl / 'kh_rpp.json').write_text(arr('KH'), encoding='utf-8')                 # JSON array: converted
        (dl / 'kh_apt.xml').write_text('<?xml version="1.0"?><OPENAIP DATAFORMAT="1.1"/>', encoding='utf-8')   # openAIP 1.1 XML: said, not read
        (dl / 'kh_hot.xml').write_text('<x/>', encoding='utf-8')                      # hotspots: not used
        (dl / 'iq_nav.json').write_text(arr('FR'), encoding='utf-8')                  # objects of another country than the name: refused
        (dl / 'iq_asp.json').write_text('not json', encoding='utf-8')                 # unreadable: refused
        (dl / 'ie_asp.geojson').write_text(gj('IE'), encoding='utf-8')
        (dl / 'ie_asp (1).geojson').write_text(gj('IE'), encoding='utf-8')            # a duplicate: the latest of the name only
        os.utime(dl / 'ie_asp.geojson', (1_700_000_000, 1_700_000_000))
        (dl / '..evil.geojson').write_text(gj('KH'), encoding='utf-8')
        (dl / 'de_asp.geojson').write_text(gj('DE'), encoding='utf-8')                # a zone not asked for
        ctx = {'data': str(data), 'downloads': lambda: [str(dl)]}
        zones = ['kh', 'iq', 'ie']
        r = BS.pickup(RJ.Job('base', 'pickup', {}), BS.check_pickup({'zones': zones, 'dry': True}), ctx)
        by = {t['zone']: t for t in r['taken']}
        c.eq(sorted(by), ['ie', 'kh'], 'the zones asked for that have a usable export are taken; iq (a wrong country, unreadable) is not; de was not asked for', what='zones')
        c.eq((by['kh']['files'], by['kh']['from'], by['kh']['converted']), (['kh_asp.geojson', 'kh_rpp.geojson'], ['kh_asp.geojson', 'kh_rpp.json'], ['kh_rpp.json']),
             'kh: the GeoJSON as it is, the JSON converted, both written as <country>_<layer>.geojson', what='kh')
        c.eq(by['ie']['from'], ['ie_asp (1).geojson'], 'a duplicate: only one file taken per country and layer, the latest', what='ie')
        c.eq(sorted((x['name'], x['why']) for x in r['skipped']), [('kh_apt.xml', 'format'), ('kh_hot.xml', 'layer')], 'said, not taken: the XML (openAIP 1.1, another format), the hotspots layer', what='skipped')
        c.eq(sorted((f['zone'], f['name'], f['error']) for f in r['failed']), [('iq', 'iq_asp.json', 'unreadable'), ('iq', 'iq_nav.json', 'wrong-country')], 'refused, with the reason', what='failed')
        c.ok(r['dry'] and not (data / 'sia').exists(), json.dumps(r)[:200], 'dry: nothing written')
        # the plan shows the total, the real run takes the same files and writes them where aero_fetch writes
        shown = r['shown']
        c.eq(sorted(shown['openaip']), ['name', 'size'], 'the plan gives what to send back (zips.openaip): the total of the files it would take', what='shown')
        r2 = BS.pickup(RJ.Job('base', 'pickup', {}), BS.check_pickup({'zones': zones, 'dry': False, 'zips': shown}), ctx)
        got = sorted(os.listdir(data / 'sia' / 'openaip'))
        c.eq(got, ['ie_asp.geojson', 'kh_asp.geojson', 'kh_rpp.geojson'], 'written under data/sia/openaip/, by their final names only (no « (1) », no path from the file)', what='written')
        conv = json.loads((data / 'sia' / 'openaip' / 'kh_rpp.geojson').read_text(encoding='utf-8'))
        c.eq((conv['type'], len(conv['features']), conv['features'][0]['geometry']['type'], conv['features'][0]['properties']['compulsory'], 'geometry' in conv['features'][0]['properties']),
             ('FeatureCollection', 2, 'Point', True, False), 'the JSON array became a FeatureCollection: the geometry on the Feature, the rest as properties', what='converted')
        c.eq((data / 'sia' / 'openaip' / 'kh_asp.geojson').read_bytes(), gj('KH').encode(), 'a GeoJSON export is written byte for byte', what='as is')
        # the second pass: the same files are said unchanged
        r3 = BS.pickup(RJ.Job('base', 'pickup', {}), BS.check_pickup({'zones': zones, 'dry': False}), ctx)
        c.eq(sorted(f for t in r3['taken'] for f in t['unchanged']), ['ie_asp.geojson', 'kh_asp.geojson', 'kh_rpp.geojson'], 'a second pass writes nothing: unchanged', what='unchanged')
        # another file arrives between the plan and the take: refused
        (dl / 'kh_nav.geojson').write_text(gj('KH'), encoding='utf-8')
        r4 = BS.pickup(RJ.Job('base', 'pickup', {}), BS.check_pickup({'zones': zones, 'dry': False, 'zips': shown}), ctx)
        c.eq([(f['source'], f['error']) for f in r4['failed']], [('openaip', 'changed')], 'the plan showed other files: nothing taken, the plan is to be made again', what='changed')
        # nothing in Downloads for a zone: nothing said (openAIP is a fallback), and the other sources are untouched by a pickup
        r5 = BS.pickup(RJ.Job('base', 'pickup', {}), BS.check_pickup({'zones': ['us'], 'dry': True}), ctx)
        c.eq((r5['skipped'], [m['source'] for m in r5['missing']], [t['source'] for t in r5['taken']]), ([], [], []), 'no openAIP export for the zone: no line, never « missing »', what='nothing')


@case('K107', 'base/pickup takes the latest zip of EACH NATS set (AIP, OBS, UAS), says what it took, what is missing per set and the cycle that results; a set that arrives after is named and taken by the next pass', 'K', static=True,
      rule='SOG-0126 (10 Nov 2026): gb stayed at the 1 Oct cycle because the pickup took ONE zip (the latest of EG_*_DS_*_XML.zip) and said nothing of the missing set; the AIP of 29 Oct, arrived a minute later, was left in Downloads. The pickup now takes the latest zip per set, names the sets missing or waiting, and gives the cycle of the zone that results')
def k107(c):
    RJ, BS, AF, DS = _mods()
    import zipfile

    def put(dl, zip_name, xml_name, when):
        with zipfile.ZipFile(dl / zip_name, 'w') as z:
            z.writestr(xml_name, '<x/>')
        os.utime(dl / zip_name, (when, when))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        dl, data = Path(td) / 'Downloads', Path(td) / 'data'
        dl.mkdir()
        data.mkdir()
        ctx = {'data': str(data), 'downloads': lambda: [str(dl)], 'today': datetime.date(2026, 12, 10)}   # le cycle en vigueur du banc : 26 nov.
        run = lambda dry, **kw: BS.pickup(RJ.Job('base', 'pickup', {}), BS.check_pickup({'zones': ['gb'], 'dry': dry, **kw}), ctx)
        put(dl, 'EG_AIP_DS_20261001_XML.zip', 'EG_AIP_DS_FULL_20261001.xml', 1_700_000_000)
        put(dl, 'EG_UAS_FR_DS_AREA1_FULL_20261029_XML.zip', 'EG_UAS_FR_DS_AREA1_FULL_20261029.xml', 1_700_000_100)
        r = run(True)
        nats = [t for t in r['taken'] if t['source'] == 'nats']
        c.eq([(x['set'], x['cycle']) for x in nats[0]['sets']], [('AIP', '2026-10-01'), ('UAS', None)], 'the plan takes one zip per set that is there, in ONE entry of the source: the AIP (dating the cycle) and the UAS, not only the latest of them', what='plan taken')
        c.eq((len(nats), nats[0]['zip'], nats[0]['cycle']), (1, 'EG_AIP_DS_20261001_XML.zip+EG_UAS_FR_DS_AREA1_FULL_20261029_XML.zip', '2026-10-01'), 'the entry keeps the form the page reads (zip, size): the names put end to end, the sizes added', what='entry')
        c.eq([(m['set'], m['expected'], m['have']) for m in r['missing'] if m['source'] == 'nats'], [('OBS', 'EG_OBS_DS_*_XML.zip', None)], 'the set that is not in Downloads is named: OBS, with the name expected and nothing in place', what='plan missing')
        c.eq((r['zones']['gb']['cycle'], r['zones']['gb']['before']), ('2026-10-01', None), 'the cycle that results is given (the AIP of 1 Oct), and the one in place before (none)', what='cycle plan')
        c.ok(not (data / 'sia').exists(), '', 'dry: nothing written')
        r = run(False)
        c.eq(sorted(os.listdir(data / 'sia' / 'zones' / 'gb')), ['EG_AIP_DS_FULL_20261001.xml', 'EG_UAS_FR_DS_AREA1_FULL_20261029.xml'], 'the two sets taken are written under data/sia/zones/gb/', what='written')
        # the AIP of 29 Oct and the OBS arrive AFTER the pickup: said waiting, then taken by the next pass; the old AIP stays (nothing purged)
        put(dl, 'EG_AIP_DS_20261029_XML.zip', 'EG_AIP_DS_FULL_20261029.xml', 1_700_000_200)
        put(dl, 'EG_OBS_DS_AREA1_FULL_20261029_XML.zip', 'EG_OBS_DS_AREA1_FULL_20261029.xml', 1_700_000_300)
        r = run(True)
        z = r['zones']['gb']
        c.eq((z['before'], z['cycle']), ('2026-10-01', '2026-10-29'), 'the plan says the zone is at 1 Oct and would be at 29 Oct', what='cycle before after')
        c.eq([(s['set'], s['state'], s.get('have'), s.get('cycle')) for s in z['sets']], [('AIP', 'waiting', '2026-10-01', '2026-10-29'), ('OBS', 'waiting', None, None), ('UAS', 'in-place', None, None)],
             'per set: the AIP of 29 Oct is waiting in Downloads (1 Oct in place), the OBS is waiting, the UAS is in place and not newer', what='sets')
        r = run(False)
        c.eq((r['zones']['gb']['cycle'], sorted(os.listdir(data / 'sia' / 'zones' / 'gb'))),
             ('2026-10-29', ['EG_AIP_DS_FULL_20261001.xml', 'EG_AIP_DS_FULL_20261029.xml', 'EG_OBS_DS_AREA1_FULL_20261029.xml', 'EG_UAS_FR_DS_AREA1_FULL_20261029.xml']),
             'the second pass takes them: the zone is at 29 Oct; the old AIP file is kept', what='second pass')
        c.eq(r['missing'], [], 'nothing missing any more', what='none missing')
        # the plan shown is the plan taken: a newer zip of a set that arrives between the two is refused
        put(dl, 'EG_AIP_DS_20261126_XML.zip', 'EG_AIP_DS_FULL_20261126.xml', 1_700_000_400)
        put(dl, 'EG_OBS_DS_AREA1_FULL_20261126_XML.zip', 'EG_OBS_DS_AREA1_FULL_20261126.xml', 1_700_000_410)
        shown = {t['source']: {'name': t['zip'], 'size': t['size']} for t in run(True)['taken']}
        put(dl, 'EG_OBS_DS_AREA1_FULL_20261203_XML.zip', 'EG_OBS_DS_AREA1_FULL_20261203.xml', 1_700_000_500)
        r = run(False, zips=shown)
        c.eq(([(f['source'], f['error']) for f in r['failed']], r['taken']), ([('nats', 'changed')], []), 'a newer zip of the OBS set arrived after the plan: the source is refused (changed), nothing taken, the plan is to be made again', what='changed')
        r = run(False, zips={'nats': {'name': 'x.zip', 'size': 1}})
        c.eq([(f['source'], f['error']) for f in r['failed']], [('nats', 'changed')], 'a zips that is not the plan: refused', what='other')
        r = run(False, zips={})
        c.eq([(f['source'], f['error']) for f in r['failed']], [('nats', 'not-shown')], 'zips given without the source, while sets are waiting: not shown, nothing taken', what='not shown')
    # a cycle published in advance does not pass in front of the cycle in force: it is said (later), not taken, unless nothing else is there
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        dl, data = Path(td) / 'Downloads', Path(td) / 'data'
        dl.mkdir()
        data.mkdir()
        ctx = {'data': str(data), 'downloads': lambda: [str(dl)], 'today': datetime.date(2026, 11, 9)}   # the cycle in force: 29 Oct
        run = lambda dry: BS.pickup(RJ.Job('base', 'pickup', {}), BS.check_pickup({'zones': ['gb'], 'dry': dry}), ctx)
        put(dl, 'EG_AIP_DS_20261126_XML.zip', 'EG_AIP_DS_FULL_20261126.xml', 1_700_000_900)
        r = run(True)
        c.eq((r['zones']['gb']['cycle'], [(x['set'], x['state'], x['cycle']) for x in r['zones']['gb']['sets'] if x['state'] != 'missing']), ('2026-11-26', [('AIP', 'waiting', '2026-11-26')]), 'only the AIP of 26 Nov (not in force yet) is there: it is taken, nothing else being available', what='future alone')
        put(dl, 'EG_AIP_DS_20261029_XML.zip', 'EG_AIP_DS_FULL_20261029.xml', 1_700_000_100)   # older file, older cycle, in force
        r = run(True)
        x = next(x for x in r['zones']['gb']['sets'] if x['set'] == 'AIP')
        c.eq((r['zones']['gb']['cycle'], x['cycle'], x['zip'], x.get('later')), ('2026-10-29', '2026-10-29', 'EG_AIP_DS_20261029_XML.zip', '2026-11-26'), 'both there: the cycle in force (29 Oct) is taken, the one published in advance is said (later: 26 Nov), not taken', what='future later')


@case('K109', 'base/status says per zone up-to-date / stale (with the reasons) / never-built / failed, and base/update builds only what the state says, nothing when nothing moved (SOG-0071)', 'K', static=True,
      rule='SOG-0071 / V3 § 10.44 (9-10 Nov 2026): « un télécharger ou construire télécharge ou construit tout » -- the launcher gives the state of each zone in ONE call with the reason (never built; failed; a dated source newer than the build; the inputs changed; an old parser; files missing; the dated source older than the cycle in force; a file waiting in Downloads), and « Mettre à jour » builds only the zones that are not up to date and for which a build changes something, idempotent')
def k109(c):
    RJ, BS, AF, DS = _mods()
    import zipfile
    BA = types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__)
    ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
    status, check_s = RJ.REGISTRY[('base', 'status')]
    update, check_u = RJ.REGISTRY[('base', 'update')]
    c.eq((check_s({}), check_s({'zones': ['de', 'it']}), check_s({'zones': ['xx']}), check_s({'zones': []}), check_s({'path': 1}), check_u({'zones': ['de']}), check_u({}), check_u({'zones': ['de'], 'fetch': 'x'})),
         ({'personal': []}, {'zones': ['de', 'it'], 'personal': []}, None, None, None, {'zones': ['de'], 'personal': [], 'fetch': True}, None, None), 'the closed arguments: zones (known ids), personal; update needs its zones, fetch is a boolean', what='check')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, dl = Path(td) / 'data', Path(td) / 'Downloads'
        data.mkdir()
        dl.mkdir()
        parser = ST.parser_version()

        def built(zone, cycle='2026-10-29', version=None, missing=()):
            d = data / 'sia' / 'base' / zone / cycle
            d.mkdir(parents=True, exist_ok=True)
            (d / 'meta.json').write_text(json.dumps({'schema': 2, 'zone': zone, 'cycle': cycle, 'kind': 'meta', 'parserVersion': version or parser, 'data': {}}), encoding='utf-8')
            for k in BA.KINDS:
                if k != 'meta' and k not in missing:
                    (d / f'{k}.json').write_text('{}', encoding='utf-8')

        def feed(zone, name='x', text='a'):
            (data / 'sia' / 'openaip').mkdir(parents=True, exist_ok=True)
            (data / 'sia' / 'openaip' / f'{zone}_asp.geojson').write_text(text, encoding='utf-8')

        def record(zone, personal=()):
            ST.write_record(data, zone, cycle='2026-10-29', builtAt='2026-10-30T10:00:00Z', parserVersion=parser, personal=list(personal), inputs=ST.signature(ST.inputs_of(str(data), zone, set(personal))))
        for z in ('de', 'dk', 'no', 'nl'):
            feed(z)
            built(z, cycle='2026-10-01')
            record(z)
        feed('se')
        built('dk', cycle='2026-10-01', version=13)                      # a format the page no longer reads (below COMPAT 14 of shared/sia_base.js): to rebuild
        record('dk')
        feed('no', text='changed after the build')                                # the inputs changed
        built('se', cycle='2026-10-01', missing=('airways', 'vrp'))              # two files missing
        record('se')
        ST.mark_failed(str(data), 'nl', 'page-error', '2026-10-31T10:00:00Z', 'AIXM4.5_all_FR_OM_2026-10-01.xml : HTTP 404')   # the last build failed, with the text the page gave
        (data / 'sia' / 'XML_SIA_2026-10-29.xml').write_text('<x/>', encoding='utf-8')                  # fr: the SIA of 29 Oct, built at 1 Oct
        built('fr', cycle='2026-10-01')
        (data / 'sia' / 'zones' / 'gb').mkdir(parents=True)
        (data / 'sia' / 'zones' / 'gb' / 'EG_AIP_DS_FULL_20261001.xml').write_text('<x/>', encoding='utf-8')   # gb: NATS of 1 Oct only (read: « personnel »), built at 1 Oct
        built('gb', cycle='2026-10-01')
        ctx = {'data': str(data), 'downloads': lambda: [str(dl)], 'today': datetime.date(2026, 11, 9)}
        run = lambda **a: status(RJ.Job('base', 'status', {}), check_s(a), ctx)
        r = run(zones=['de', 'it', 'dk', 'no', 'se', 'nl', 'fr', 'gb'], personal=['nats'])
        z = r['zones']
        c.eq({k: (v['state'], v['reason']['code'] if v['reason'] else None, v['buildable']) for k, v in z.items()},
             {'de': ('up-to-date', None, False), 'it': ('never-built', 'never-built', True), 'dk': ('stale', 'parser-old', True), 'no': ('stale', 'inputs-changed', True), 'se': ('stale', 'files-missing', True),
              'nl': ('failed', 'failed', True), 'fr': ('stale', 'source-newer', True), 'gb': ('stale', 'source-old', False)},
             'one state per zone: de (not dated: a cycle changing makes it nothing) up to date; it never built; dk old parser; no inputs changed; se files missing; nl failed; fr source newer than the build; gb dated source older than the cycle in force (nothing to build)', what='states')
        c.eq((z['dk']['reason'], z['no']['reason'], z['se']['reason'], z['fr']['reason'], z['gb']['reason'], z['nl']['reason']),
             ({'code': 'parser-old', 'built': 13, 'current': parser}, {'code': 'inputs-changed', 'count': 1, 'names': ['openaip/no_asp.geojson'], 'modified': 1}, {'code': 'files-missing', 'count': 2},
              {'code': 'source-newer', 'source': 'sia', 'cycle': '2026-10-29', 'built': '2026-10-01'}, {'code': 'source-old', 'source': 'nats', 'cycle': '2026-10-01', 'current': '2026-10-29'}, {'code': 'failed', 'error': 'page-error', 'message': 'AIXM4.5_all_FR_OM_2026-10-01.xml : HTTP 404'}),
             'the reasons are codes with their parameters (the page says them in four languages)', what='reasons')
        c.eq((r['counts'], r['current'], r['parserVersion']), ({'up-to-date': 1, 'never-built': 1, 'stale': 5, 'failed': 1}, '2026-10-29', parser), 'the counts, the cycle in force and the parser version', what='counts')
        # a file waiting in Downloads and not taken: the first reason of gb, not buildable until it is taken
        with zipfile.ZipFile(dl / 'EG_AIP_DS_20261029_XML.zip', 'w') as zf:
            zf.writestr('EG_AIP_DS_FULL_20261029.xml', '<x/>')
        z = run(zones=['gb'], personal=['nats'])['zones']['gb']
        c.eq(([r['code'] for r in z['reasons']], z['reason'], z['buildable'], z['state']), (['pickup-waiting', 'source-old'], {'code': 'pickup-waiting', 'source': 'nats', 'set': 'AIP', 'cycle': '2026-10-29', 'zip': 'EG_AIP_DS_20261029_XML.zip'}, False, 'stale'),
             'gb: « AIP 29 OCT in Downloads, not taken » comes first, and nothing is buildable before it is taken', what='waiting')
        # base/update: builds the zones the state says (buildable), not the others; nothing the second time
        said = []

        def fake_build(job, a, cx):
            for zn in a['zones']:
                built(zn, cycle='2026-10-29')
                record(zn)
                said.append(zn)
            return {'ok': True, 'built': list(a['zones']), 'failed': [], 'cycle': '2026-10-29', 'seconds': 0}
        ctx['build'] = fake_build
        up = lambda **a: update(RJ.Job('base', 'update', {}), check_u(a), ctx)
        res = up(zones=['de', 'it', 'dk', 'no', 'se', 'nl', 'fr', 'gb'], personal=['nats'], fetch=False)
        c.eq((sorted(said), sorted(res['built']), res['upToDate'], res['notBuildable'], [w['zone'] for w in res['waiting']], res['nothing']),
             (['dk', 'fr', 'it', 'nl', 'no', 'se'], ['dk', 'fr', 'it', 'nl', 'no', 'se'], ['de'], ['gb'], ['gb'], False), 'update builds the six zones the state says (never built, failed, source newer, inputs changed, old parser, files missing), not de (up to date) nor gb (waits for a file)', what='update')
        said.clear()
        res = up(zones=['de', 'it', 'dk', 'no', 'se', 'nl', 'fr', 'gb'], personal=['nats'], fetch=False)
        c.eq((said, res['nothing'], sorted(res['upToDate']), res['after']['gb']['state']), ([], True, ['de', 'dk', 'fr', 'it', 'nl', 'no', 'se'], 'stale'), 'the second time nothing is built (idempotent): seven zones up to date, gb still waits for its file', what='idempotent')
        c.eq(sorted(os.listdir(data / 'local' / 'build')), ['de.json', 'dk.json', 'fr.json', 'it.json', 'nl.json', 'no.json', 'se.json'], 'what each build read is kept apart, under data/local/ (never published)', what='records')


@case('K114', 'base/status names two more states (SOG-0143): the index declares a cycle whose files are absent, and a zone built without points or airways (source file missing, or a source that carries none); the build never writes an index that points at an absent file', 'K', static=True,
      rule='SOG-0143 (10 Nov 2026): Spain, Sweden and Denmark are in the countries but the app says no base installed / unknown points (NOSLI, MOKNI, ADVOP): the index declares 2026-10-29 for es, se, dk while the 29 Oct build had no ENAIRE file (es: no points, no airways) and openAIP carries neither points nor airways (se, dk); base/status says it in codes (index-orphan, source-missing, and the notice no-points) and the build checks that every file of the folder is on the disk before it writes the index')
def k114(c):
    RJ, BS, AF, DS = _mods()
    BA = types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__)
    ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
    status, check_s = RJ.REGISTRY[('base', 'status')]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        data.mkdir()
        parser = ST.parser_version()

        def built(zone, cycle='2026-10-29', empty=True, skip_files=False):
            d = data / 'sia' / 'base' / zone / cycle
            d.mkdir(parents=True, exist_ok=True)
            if skip_files:
                return
            (d / 'meta.json').write_text(json.dumps({'schema': 2, 'zone': zone, 'cycle': cycle, 'kind': 'meta', 'parserVersion': parser, 'data': {}}), encoding='utf-8')
            for k in BA.KINDS:
                if k != 'meta':
                    (d / f'{k}.json').write_text(json.dumps({'schema': 2, 'zone': zone, 'cycle': cycle, 'kind': k, 'data': [] if empty and k in ('points', 'airways') else [{'id': 'X'}]}), encoding='utf-8')

        def index(**zones):
            (data / 'sia' / 'base').mkdir(parents=True, exist_ok=True)
            (data / 'sia' / 'base' / 'index.json').write_text(json.dumps({'schema': 2, 'kind': 'index', 'zones': {z: {'cycle': cy, 'prefixes': [], 'kb': {}, 'cells': {}} for z, cy in zones.items()}}), encoding='utf-8')
        built('es')              # built without the ENAIRE file read: no points, no airways, the zone has a source that carries them
        built('ie')              # the same, and no file of its source (AirNav) on the workstation
        (data / 'sia' / 'aixm5').mkdir(parents=True)
        (data / 'sia' / 'aixm5' / 'LE_Amdt_A_2026_10_AIP_DS_FULL_EnRoute.xml').write_text('<x/>', encoding='utf-8')     # the ENAIRE file IS on the workstation (as on the user's)
        built('dz')              # openAIP only: a source that carries neither (Algeria: no source of its own that carries points or airways; Norway has one since the lot C, Hungary since its profile)
        built('hu')              # built without them although the zone has since a source of its own (`hungarocontrol`), and no file of it on the workstation
        built('dk', skip_files=True)   # the index declares the cycle, the folder is empty
        built('fr', empty=False)
        index(es='2026-10-29', se='2026-10-29', dk='2026-10-29', fr='2026-10-29', ie='2026-10-29')
        ctx = {'data': str(data), 'downloads': lambda: [], 'today': datetime.date(2026, 11, 9)}
        z = status(RJ.Job('base', 'status', {}), check_s({'zones': ['es', 'hu', 'dz', 'dk', 'fr', 'ie']}), ctx)['zones']
        c.eq({k: (v['state'], v['reason']['code'] if v['reason'] else None, v['buildable'], [n['code'] for n in v['notices']]) for k, v in z.items() if k in ('es', 'hu', 'dz', 'dk', 'ie')},
             {'es': ('stale', 'source-unread', False, []), 'dz': ('up-to-date', None, False, ['no-points']), 'dk': ('stale', 'index-orphan', True, []), 'ie': ('stale', 'source-missing', False, []), 'hu': ('stale', 'source-missing', False, [])},
             'es: built without points or airways although ENAIRE carries them and its file is there: not read, the « personnel » box does not declare it (not buildable as it is); ie: the file of the source is not on the workstation; dz: openAIP carries neither, said as a notice, the zone is not stale for it; hu: it has a source of its own and no file of it on the workstation; dk: the index declares a cycle whose files are absent: rebuild', what='states')
        z2 = status(RJ.Job('base', 'status', {}), check_s({'zones': ['es'], 'personal': ['enaire']}), ctx)['zones']['es']
        c.eq((z2['reason'], z2['buildable']), ({'code': 'source-unbuilt', 'source': 'enaire'}, True), 'with the box declared the file is readable and the zone was built before it: rebuild', what='declared')
        c.eq((z['es']['reason'], z['dz']['notices'][0], z['dk']['reason'], z['hu']['reason']), ({'code': 'source-unread', 'source': 'enaire', 'why': 'personal'}, {'code': 'no-points', 'source': 'openaip'}, {'code': 'index-orphan', 'cycle': '2026-10-29', 'count': 14}, {'code': 'source-missing', 'source': 'hungarocontrol'}),
             'the codes with their parameters: the source that is missing, the source that carries nothing, the cycle the index declares and the number of files absent', what='params')
        c.eq((z['fr']['state'], z['fr']['notices']), ('up-to-date', []), 'a zone with its points and airways is up to date, no notice', what='fr')
        # the build never writes an index that points at an absent file (counter-test)
        index(fr='2026-10-29')
        before = (data / 'sia' / 'base' / 'index.json').read_text(encoding='utf-8')
        texts = {f'{k}.json': json.dumps({'schema': 2, 'zone': 'nl', 'cycle': '2026-10-29', 'kind': k, 'parserVersion': parser, 'data': []}) for k in BA.KINDS}
        entry = {'cycle': '2026-10-29', 'prefixes': [], 'kb': {}, 'cells': {}}
        real = os.replace

        def lossy(a, b, *x, **k):      # a file lost between the writing and the index: the folder is swapped in, then points.json is gone (SOG-0568: install writes beside, then swaps)
            r = real(a, b, *x, **k)
            if '.new-' in str(a):
                os.remove(os.path.join(str(b), 'points.json'))
            return r
        BA.os.replace = lossy
        try:
            try:
                BA.install(str(data), 'nl', '2026-10-29', texts, entry)
                lost = None
            except ValueError as e:
                lost = str(e)
        finally:
            BA.os.replace = real
        c.eq((bool(lost) and 'points.json absent' in lost, (data / 'sia' / 'base' / 'index.json').read_text(encoding='utf-8') == before), (True, True), 'a file of the folder is absent when the index is to be written: the zone is not published, the index is untouched', what='no orphan index')
        paths, written = BA.install(str(data), 'nl', '2026-10-29', texts, entry)
        c.eq(('sia/base/index.json' in paths, json.loads((data / 'sia' / 'base' / 'index.json').read_text(encoding='utf-8'))['zones']['nl']['cycle']), (True, '2026-10-29'), 'a complete folder: the index is written', what='index written')


@case('K116', 'A refused request (400) names its reason in words and codes; a read-only job does not overwrite the last job that wrote (SOG-0144)', 'K', static=True,
      rule='SOG-0144 (10 Nov 2026): « Sélection : 78 zones » and « Le lanceur a refusé la demande (arguments invalides) »: base/build takes 60 zones at most and said nothing of it; every refusal of the jeu base says which rule (too-many-zones with max and count, unknown-zone, bad-source, unknown-field…) in English words with a code and its parameters for the page to translate; and base/status no longer replaces, in tools/.regen_last.json, the last job that wrote (the build whose failure text was lost)')
def k116(c):
    import json
    import os
    import tempfile
    import time
    RJ, BS, AF, DS = _mods()
    jobs = RJ.Jobs(RJ.REGISTRY, {})
    zones = ['fr', 'de', 'es']
    many = (['fr', 'de', 'es', 'it', 'gb', 'ie', 'us', 'ca', 'se', 'no'] * 8)[:78]
    many = sorted({*many}) if False else [f'{a}{b}' for a in 'abcdefghij' for b in 'abcdefgh'][:78]
    got = {k: jobs.start('base', 'build', a) for k, a in {
        'many': {'zones': many}, 'unknown': {'zones': ['fr', 'xx']}, 'twice': {'zones': ['fr', 'fr']}, 'none': {'zones': []}, 'missing': {}, 'text': {'zones': [3]}, 'field': {'zones': zones, 'path': '/'},
        'source': {'zones': zones, 'personal': ['A B']}, 'source2': {'zones': zones, 'personal': ['x' * 50]}}.items()}
    c.eq({k: (v['status'], v.get('reason')) for k, v in got.items()},
         {'many': (400, 'too-many-zones'), 'unknown': (400, 'unknown-zone'), 'twice': (400, 'duplicate-zone'), 'none': (400, 'no-zone'), 'missing': (400, 'zones-missing'), 'text': (400, 'bad-zone'), 'field': (400, 'unknown-field'), 'source': (400, 'bad-source'), 'source2': (400, 'bad-source')},
         'each refusal of base/build gives its reason as a code', what='codes')
    c.eq((got['many']['max'], got['many']['count'], got['many']['message'], got['unknown']['zone'], got['unknown']['message'], got['source']['source'], got['source']['message'], got['field']['message']),
         (60, 78, '60 zones at most per request, 78 given', 'xx', 'unknown zone: xx', 'A B', 'source not admitted: A B', 'unknown field: path'),
         'and in words, with its parameters: 60 zones at most per request, 78 given; unknown zone: xx; source not admitted: A B; unknown field: path', what='words')
    ok = jobs.start('base', 'status', {'zones': ['fr'], 'personal': ['nats']})
    c.eq(ok.get('ok'), True, 'a valid request still starts', what='valid')
    for _ in range(100):
        if jobs.view(ok['job'])['state'] != 'running':      # base/status is a read: it runs beside and is followed by its id
            break
        time.sleep(0.1)
    other = {v: RJ.Jobs(RJ.REGISTRY, {}).start('base', v, a) for v, a in (('update', {'zones': ['fr'], 'fetch': 'x'}), ('status', {'zones': 'fr'}), ('fetch', {'zones': ['fr'], 'personal': ['nope']}), ('purge', {'zones': ['fr'], 'what': ['all']}), ('pickup', {'zones': ['fr'], 'dry': 1}))}
    c.eq({k: v.get('reason') for k, v in other.items()}, {'update': 'bad-field', 'status': 'zones-missing', 'fetch': 'bad-source', 'purge': 'bad-field', 'pickup': 'bad-field'}, 'the other verbs of the set say theirs: fetch not a boolean, zones not a list, a source of the catalogue that does not exist, what not sources or caches, dry not a boolean', what='other verbs')
    c.eq(jobs.start('nope', 'nope', {}).get('message'), 'unknown operation nope/nope', 'an unknown operation keeps its own message', what='unknown op')
    # the last job that wrote is kept next to a read-only one
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        store = os.path.join(td, '.regen_last.json')
        reg = {('t', 'build'): (lambda job, a, ctx: {'ok': False, 'reason': 'failed', 'message': 'HTTP 404'}, lambda a: {}), ('base', 'status'): (lambda job, a, ctx: {'ok': True}, lambda a: {})}
        j = RJ.Jobs(reg, {}, min_gap={}, store=store)
        for key in (('t', 'build'), ('base', 'status')):
            started = j.start(*key, {})
            for _ in range(100):
                if j.view(started['job'])['state'] != 'running':      # a read (base/status) runs beside, in `reads`, and never takes the place: it is followed by its id, as the page does
                    break
                time.sleep(0.05)
            time.sleep(0.1)
        saved = json.load(open(store, encoding='utf-8'))
        c.eq((saved['job']['verb'], saved['work']['verb'], saved['work']['result']['message'], j.cur.data['verb']), ('build', 'build', 'HTTP 404', 'build'), 'tools/.regen_last.json: `job` is the last job that held the place (the build: a read never does, since 59d20408c6) and `work` the last job that wrote (the build, with its result): a status does not erase the text of a failure', what='work kept')
        again = RJ.Jobs(reg, {}, min_gap={}, store=store)
        c.eq((again.work or {}).get('verb'), 'build', 'and it is read back at the next start of the launcher', what='work reloaded')


@case('K119', 'base/pickup says what is already in place and what is there but not read (SOG-0150): « Rien à prendre » no longer hides three NATS sets that the « personnel » box does not declare', 'K', static=True,
      rule='SOG-0150 (10 Nov 2026): « Mettre à jour » worked for every zone but gb; the pickup of gb answered only the openAIP lines (« gb_apt.xml n\'est pas lu ») although the three NATS zips were in Downloads: they were already in place, so `taken` was empty and nothing said that they were there and that NATS, a personal-use source, was not read because the box does not declare it; the pickup now says inPlace and, when the page gives the box (personal), unread; declared, nothing is unread')
def k119(c):
    RJ, BS, AF, DS = _mods()
    import zipfile

    def put(dl, zip_name, xml_name):
        with zipfile.ZipFile(dl / zip_name, 'w') as z:
            z.writestr(xml_name, '<x/>')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        dl, data = Path(td) / 'Downloads', Path(td) / 'data'
        dl.mkdir()
        data.mkdir()
        put(dl, 'EG_AIP_DS_20261029_XML.zip', 'EG_AIP_DS_FULL_20261029.xml')
        put(dl, 'EG_OBS_DS_AREA1_FULL_20261029_XML.zip', 'EG_OBS_DS_AREA1_FULL_20261029.xml')
        put(dl, 'EG_UAS_FR_DS_AREA1_FULL_20261029_XML.zip', 'EG_UAS_FR_DS_AREA1_FULL_20261029.xml')
        (dl / 'gb_apt.xml').write_text('<OPENAIP DATAFORMAT="1.1"/>', encoding='utf-8')
        ctx = {'data': str(data), 'downloads': lambda: [str(dl)], 'today': datetime.date(2026, 11, 9)}
        run = lambda dry, **kw: BS.pickup(RJ.Job('base', 'pickup', {}), BS.check_pickup({'zones': ['gb'], 'dry': dry, **kw}), ctx)
        c.eq((BS.check_pickup({'zones': ['gb'], 'personal': ['nats']}), BS.check_pickup({'zones': ['gb'], 'personal': 'nats'}), BS.check_pickup({'zones': ['gb'], 'personal': ['N A']})),
             ({'zones': ['gb'], 'dry': True, 'personal': ['nats']}, None, None), 'the pickup takes the « personnel » box as `personal` (a list of source identifiers), nothing else new', what='check')
        r = run(False)
        c.eq((len(r['taken']), 'unread' in r, [s['name'] for s in r['skipped']]), (1, False, ['gb_apt.xml']), 'the first pass takes the three NATS sets; without the box given, nothing is said unread (the page did not say what it declares)', what='first')
        r = run(True, personal=[])
        c.eq((r['taken'], r['inPlace'], r['unread'], [s['name'] for s in r['skipped']]),
             ([], [{'zone': 'gb', 'source': 'nats', 'sets': ['AIP', 'OBS', 'UAS']}], [{'zone': 'gb', 'source': 'nats', 'why': 'personal', 'cycle': '2026-10-29', 'sets': ['AIP', 'OBS', 'UAS']}], ['gb_apt.xml']),
             'the next pass has nothing to take, but says the three sets are IN PLACE and, the box not declaring NATS, that they are there and NOT READ (the same as for ENAIRE: source-unread), next to the openAIP line', what='unread')
        r = run(True, personal=['nats'])
        c.eq((r['taken'], len(r['inPlace']), 'unread' in r), ([], 1, False), 'the box declares NATS: in place, nothing unread: the next build reads them', what='declared')
        r = run(True)
        c.eq((len(r['inPlace']), 'unread' in r), (1, False), 'without `personal` the pickup says what is in place and does not guess what the box declares', what='unknown box')
        ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
        status, check_s = RJ.REGISTRY[('base', 'status')]
        (data / 'sia' / 'base' / 'gb' / '2026-10-29').mkdir(parents=True)
        for k in types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__).KINDS:
            (data / 'sia' / 'base' / 'gb' / '2026-10-29' / f'{k}.json').write_text(json.dumps({'data': [] if k in ('points', 'airways') else [{'id': 'x'}]}), encoding='utf-8')
        (data / 'sia' / 'base' / 'gb' / '2026-10-29' / 'meta.json').write_text(json.dumps({'parserVersion': ST.parser_version(), 'data': {}}), encoding='utf-8')
        z = status(RJ.Job('base', 'status', {}), check_s({'zones': ['gb'], 'personal': []}), ctx)['zones']['gb']
        z2 = status(RJ.Job('base', 'status', {}), check_s({'zones': ['gb'], 'personal': ['nats']}), ctx)['zones']['gb']
        c.eq((z['reason'], z['buildable'], z2['reason'], z2['buildable']), ({'code': 'source-unread', 'source': 'nats', 'why': 'personal'}, False, {'code': 'source-unbuilt', 'source': 'nats'}, True),
             'and the line of gb says it: built without points or airways, the NATS files are there but the box does not declare them (source-unread); declared, they are read by the next build (source-unbuilt)', what='status')


# ---------------------------------------------------------------------------------------------------------------------------------------------
@case('K70', 'Ireland (AirNav eAIP): the current issue read from the AIM page, ENR 4.4 points and ENR 3.3 routes read from invented pages in the real markup, written by the launcher under its AIRAC date', 'K', static=True,
      rule='Lot C2 (5 Nov 2026): the zone ie gets its points and airways from the official eAIP (HTML tables, DMS coordinates); the address of the issue is read from the page and checked; the file carries the issue date (its cycle); no licence found: personal-licence source; fixtures are INVENTED in the real markup (the code repository is public, frame/aerodb/test/fixtures/SOURCES.md)')
def k70(c):
    RJ, BS, AF, DS = _mods()
    import airnav_eaip as A
    import aero_cycles as C
    fx = ROOT / 'frame' / 'aerodb' / 'test' / 'fixtures' / 'airnav'
    aim, p44, p33 = [(fx / n).read_text(encoding='utf-8') for n in ('aim-extract.html', 'EI-ENR-4.4-extract.html', 'EI-ENR-3.3-Z999.html')]
    p41 = (ROOT / 'tests' / 'fixtures' / 'enr_navaid_join' / 'navaids.html').read_text(encoding='utf-8')
    # 1. the address of the issue is read on the page and checked
    c.eq(A.current_issue(aim), ('https://www.airnav.ie/AIRAC/2026-10-29-AIRAC/html/index.html', '2026-10-29'), 'the current issue: its address and its date (« 29 OCT 2026 ») after « Currently Effective Issue »', what='issue')
    bad = lambda href, label='eAIP (Electronic AIP) Ireland 29 OCT 2026': A.current_issue(f'<b>Currently Effective Issue:</b><ul><li><a href="{href}">{label}</a></li></ul>')
    c.eq([bad('http://www.airnav.ie/AIRAC/2026-10-29-AIRAC/html/index.html'), bad('https://evil.example/AIRAC/2026-10-29-AIRAC/html/index.html'), bad('https://www.airnav.ie/../x/html/index.html'),
          bad('https://www.airnav.ie/AIRAC/2026-10-29-AIRAC/html/index.html?x=1'), bad('https://www.airnav.ie/a/b/c/html/index.html'), bad('https://www.airnav.ie/AIRAC/2026-10-29-AIRAC/html/index.html', 'no date here'),
          bad('https://www.airnav.ie/AIRAC/2026-10-29-AIRAC/html/index.html', 'eAIP Ireland 31 FEB 2026'), A.current_issue('<p>nothing</p>')], [None] * 8,
         'refused: http, another host, a « .. », a query, a path off the pattern, a label without a date, an impossible date, no section', what='refusals')
    c.eq((A.page_url('https://www.airnav.ie/AIRAC/2026-10-29-AIRAC/html/index.html', 'EI-ENR-4.4-en-IE.html'), A.out_name('2026-10-29')),
         ('https://www.airnav.ie/AIRAC/2026-10-29-AIRAC/html/eAIP/EI-ENR-4.4-en-IE.html', 'airnav_ie_enr_20261029.geojson'), 'the page address is built from the issue address, the file name carries the date', what='names')
    # 2. coordinates, points, route
    c.eq([A.dms('511020N'), A.dms('0083040W'), A.dms('512345.6N'), A.dms('0071530.2W'), A.dms('1230000N'), A.dms('5260N'), A.dms('0900000N'), A.dms('x')], [51.172222, -8.511111, 51.396, -7.258389, None, None, None, None],
         'DMS: DDMMSS[.s] N/S, DDDMMSS[.s] E/W; a degree out of range or a wrong length is none', what='dms')
    pts = A.parse_enr44(p44)
    c.eq([(p['id'], p['lat'], p['lon']) for p in pts], [('TSTAA', 51.172222, -8.511111), ('TSTAB', 51.333472, -9.000069)], 'ENR 4.4: the two points, names and positions', what='enr44')
    segs = A.parse_enr33(p33)
    c.eq(segs, [{'route': 'Z999', 'a': {'id': 'TSD', 'lat': 51.396, 'lon': -7.258389}, 'b': {'id': 'TSTAC', 'lat': 52.5, 'lon': -7.0}, 'lower': 7500, 'upper': 24500, 'nm': 33.0, 'trk': 18,
                     'dir': 'F', 'levelDirections': {'F': ['odd']},
                     'directionEvidence': {'method': 'series-by-direction', 'columns': [{'column': 'F', 'text': 'Odd(1)'}, {'column': 'B', 'text': ''}],
                                          'reference': 'printed-route-point-order',
                                          'notes': [{'reference': '2', 'text': 'Highest usable level FL240', 'column': 8, 'scope': 'leg', 'upperFt': 24000, 'source': 'inline-and-footer'}]},
                     'directionBands': {'F': {'upper': 24000, 'upperExclusive': False}}}],
         'ENR 3.3: the route Z999, one segment between its two points (a navaid is named by the code in brackets), FL075 to FL 245 in feet, distance and track', what='enr33')
    c.eq([A.level_ft(x) for x in ('FL245', 'FL 245', '3000 ft', 'GND', 'UNL', '', 'x')], [24500, 24500, 3000, 0, float('inf'), None, None], 'levels', what='levels')
    g, n, m = A.convert(p44, p33, '2026-10-29')
    c.eq((n, m, g['issue'], [f['properties']['sog'] for f in g['features']]), (2, 1, '2026-10-29', ['point', 'point', 'airway']), 'the GeoJSON: two points and one airway, the edition named', what='geojson')
    json.dumps(g, allow_nan=False)  # no infinity or NaN in the file: an unlimited level is written « UNL »
    for page, what in (('<p>nothing</p>', 'ENR 4.4'),):
        try:
            A.convert(page, p33, '2026-10-29')
            got = 'read'
        except ValueError as e:
            got = str(e)
        c.ok('ENR 4.4' in got, got, 'a page that gives no point is refused, said (a layout changed), never an empty file')
    # 3. the launcher: the page AIM, the three pages (ENR 4.4, 3.3, 4.1), the file written under its date, the previous edition removed, the same edition not read again
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        folder = data / 'sia' / 'zones' / 'ie'
        folder.mkdir(parents=True)
        (folder / 'airnav_ie_enr_20260903.geojson').write_text('{}', encoding='utf-8')
        (folder / 'airnav_notes.txt').write_text('keep', encoding='utf-8')
        net = _Net(AF, {'aeronautical-information-management': aim.encode(), 'EI-ENR-4.4-en-IE.html': p44.encode(), 'EI-ENR-3.3-en-IE.html': p33.encode(), 'EI-ENR-4.1-en-IE.html': p41.encode()})
        with net:
            out, err = AF.airnav(str(data))
        c.eq((err, [(f['name'], f['features'], f['edition'], f['unchanged']) for f in out]), ([], [('airnav_ie_enr_20261029.geojson', 3, '2026-10-29', False)]), 'written: three features, the edition', what='airnav')
        c.eq(sorted(os.listdir(folder)), ['airnav_ie_enr_20261029.geojson', 'airnav_notes.txt'], 'the previous edition is removed, another file kept', what='folder')
        c.ok(all(u.startswith('https://www.airnav.ie/') for u, _ in net.calls), str(net.calls), 'only airnav.ie is asked')
        with _Net(AF, {'aeronautical-information-management': aim.encode()}) as net2:
            out2, err2 = AF.airnav(str(data))
        c.eq((err2, [f['unchanged'] for f in out2], len(net2.calls)), ([], [True], 1), 'the same edition again: unchanged, only the AIM page is read', what='unchanged')
        with _Net(AF, {'aeronautical-information-management': ('http', 503)}) as net3:
            out3, err3 = AF.airnav(str(data / 'x'))
        c.eq((out3, [BS.classify(e)['error'] for e in err3]), ([], ['http']), 'a 503 on the AIM page: a failure, said as http', what='503')
    # 4. the cycle and the source table
    c.eq((C.cycled('zones/ie/airnav_ie_enr_20261029.geojson'), C.cycled('zones/ie/airnav_ie_enr_20261028.geojson'), C.cycled('zones/ie/other_20261029.geojson'), C.CYCLED['airnav']),
         (('airnav', '2026-10-29'), ('airnav', '2026-10-01'), None, 'ie'), 'the date of the file is the cycle of the zone ie (28 Oct belongs to cycle 2610)', what='cycle')
    c.eq(BS.file_source('zones/ie/airnav_ie_enr_20261029.geojson'), {'zone': 'ie', 'source': 'airnav'}, 'the file belongs to the source airnav of the zone ie', what='file_source')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = _repo(DS, td)
        ctx = _ctx(DS, data)
        net = _Net(AF, {'aeronautical-information-management': aim.encode(), 'EI-ENR-4.4-en-IE.html': p44.encode(), 'EI-ENR-3.3-en-IE.html': p33.encode(), 'EI-ENR-4.1-en-IE.html': p41.encode(), 'ie_': ('http', 404)})
        with net:
            view, res = _run(RJ, BS, 'fetch', {'zones': ['ie'], 'personal': []}, ctx)
        c.eq(view['zones']['ie']['sources']['airnav'], {'state': 'skipped', 'error': 'personal'}, 'no licence found: the source is personal, not fetched without the owner\'s declaration', what='personal')
        with net:
            view, res = _run(RJ, BS, 'fetch', {'zones': ['ie'], 'personal': ['airnav']}, ctx)
        c.eq((view['zones']['ie']['sources']['airnav']['state'], res['sources']['airnav']), ('downloaded', {'cycle': '2026-10-29', 'current': C.airac_start(), 'stale': '2026-10-29' < C.airac_start()}),
             'declared: downloaded, and the cycle the workstation holds for airnav is the edition\'s', what='declared')
    # Direction is read from the published columns, never inferred from the MAG track.
    airway = next(f['properties'] for f in g['features'] if f['properties']['sog'] == 'airway')
    c.eq((airway['dir'], airway['levelDirections'], airway['directionRequired'], g['directionAudit']['known']),
         ('F', {'F': ['odd']}, True, 1), 'the published forward odd series survives the GeoJSON export, with its audit', what='direction')


@case('K71', 'Ireland: the build reads the points and the airways of the eAIP file (sog: point, sog: airway) like those of the other sources', 'K', tags=('aerodb',), phone=False,
      rule='Lot C2: AeroSources.geojson reads the GeoJSON of tools/airnav_eaip.py into aero.points and aero.airways, in the shapes of the AIXM and X-Plane readers')
def k71(c):
    c.page.goto(f'{c.base}/frame/aerodb/test/vrp_sources.html', wait_until='load')
    c.page.wait_for_function('!!window.AeroSources', timeout=30000)
    got = c.js("""() => {
      const f = (props, geometry) => ({ type: 'Feature', properties: props, geometry });
      const fc = { type: 'FeatureCollection', features: [
        f({ sog: 'point', id: 'TSTAA', remarks: 'x' }, { type: 'Point', coordinates: [-8.511111, 51.172222] }),
        f({ sog: 'point' }, { type: 'Point', coordinates: [-8, 51] }),
        f({ sog: 'airway', route: 'Z999', a: 'TSD', b: 'TSTAC', lower: 7500, upper: 24500, nm: 33.0, trk: 18 }, { type: 'LineString', coordinates: [[-7.258389, 51.396], [-7.0, 52.5]] }),
        f({ sog: 'airway', route: 'Z998', a: 'A', b: 'B', lower: 'UNL', upper: null }, { type: 'LineString', coordinates: [[-7, 51], [-7, 52]] }),
        f({ sog: 'airway', route: 'Z997', a: 'A', b: 'B' }, { type: 'LineString', coordinates: [[-7, 51]] })
      ] };
      const r = AeroSources.geojson(fc, 'airnav_ie_enr_20261029.geojson');
      return { points: r.aero.points, airways: r.aero.airways, airspaces: r.airspaces.length };
    }""")
    c.eq(got['points'], [{'id': 'TSTAA', 'type': 'ICAO', 'lat': 51.172222, 'lon': -8.511111}], 'a point: id, type ICAO, lat, lon; one without an id is not read', what='points')
    c.eq([(w['route'], w['a'], w['b'], w['lower'], w['upper'], w['nm']) for w in got['airways']],
         [('Z999', {'id': 'TSD', 'lat': 51.396, 'lon': -7.258389}, {'id': 'TSTAC', 'lat': 52.5, 'lon': -7.0}, 7500, 24500, 33.0), ('Z998', {'id': 'A', 'lat': 51, 'lon': -7}, {'id': 'B', 'lat': 52, 'lon': -7}, float('inf'), None, 60.0)],
         'an airway: its two ends with their positions, limits in feet (UNL is infinity, absent is none), the distance given or computed; a one-position line is not read', what='airways')
    c.eq(got['airspaces'], 0, 'no airspace from these features', what='airspaces')


# ---------------------------------------------------------------------------------------------------------------------------------------------
@case('K73', 'Raw SIA sources: read from data/local/sources/sia/<cycle>/ with a fall-back on the root of data/sia/, moved by base/move-sources with a manifest and an undo, never purged', 'K', static=True,
      rule='DATA_MAP § 4 and § 6.2, lot C2 (5 Nov 2026): the raw SIA XML leave the root of data/sia/ (the mix of the previous cycle\'s sources and the current base is what « toujours périmé » was); the build reads the new place then the old; the move copies, checks (size and SHA-256), then removes the old one except a tracked file; a manifest old → new undoes it; nothing is purged, nothing overwritten')
def k73(c):
    import importlib
    RJ, BS, AF, DS = _mods()
    B = importlib.import_module('regen.base')
    C = importlib.import_module('aero_cycles')
    # 1. the build reads the old place first (data/sia/: the page reads it without the route of the job), then the new; a name at both places is read at data/sia/ (SOG-0144)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        sia, new = data / 'sia', data / 'local' / 'sources' / 'sia'
        (new / '2026-10-29').mkdir(parents=True)
        (new / '2026-10-01').mkdir(parents=True)
        sia.mkdir(parents=True)
        (sia / 'XML_SIA_2026-10-01.xml').write_text('legacy-1001', encoding='utf-8')            # only at the old place
        (sia / 'AIXM4.5_all_FR_OM_2026-10-29.xml').write_text('legacy-1029', encoding='utf-8')  # at both: this one wins (SOG-0144)
        (new / '2026-10-29' / 'AIXM4.5_all_FR_OM_2026-10-29.xml').write_text('new-1029', encoding='utf-8')
        (new / '2026-10-29' / 'XML_SIA_2026-10-29.xml').write_text('new-xml-1029', encoding='utf-8')
        (new / '2026-10-01' / 'sia-airspaces-2026-10-01.xml').write_text('new-air', encoding='utf-8')
        (new / '2026-10-29' / 'notes.txt').write_text('x', encoding='utf-8')                   # not a raw SIA name
        (new / 'not-a-date').mkdir()
        (new / 'not-a-date' / 'XML_SIA_2026-10-01.xml').write_text('x', encoding='utf-8')       # a folder that is not a cycle date
        inputs = B.list_inputs(str(data))
        read = lambda rel: Path(inputs[rel]).read_text(encoding='utf-8')
        c.eq({k: read(k) for k in sorted(inputs)}, {'AIXM4.5_all_FR_OM_2026-10-29.xml': 'legacy-1029', 'XML_SIA_2026-10-01.xml': 'legacy-1001', 'XML_SIA_2026-10-29.xml': 'new-xml-1029', 'sia-airspaces-2026-10-01.xml': 'new-air'},
             'data/sia/ is read first, the new place for what is not there; a name at both: data/sia/ (the copy the page reads without the route of the job); a non-SIA name and a folder that is not a cycle date: not read', what='precedence')
        legacy, moved = B.split_inputs(str(data), inputs)
        c.eq((legacy, [(m['source'], m['cycle'], m['name']) for m in moved]), (['AIXM4.5_all_FR_OM_2026-10-29.xml', 'XML_SIA_2026-10-01.xml'], [('sia', '2026-10-29', 'XML_SIA_2026-10-29.xml'),
                                                                                  ('sia', '2026-10-01', 'sia-airspaces-2026-10-01.xml')]),
             'what the page is offered: the entries of data/sia/ apart, and { source, cycle, name } for the new place (it reads /data/local/sources/sia/<cycle>/<name>)', what='split')
        c.eq(B.cycle_of(inputs), '2026-10-29', 'the cycle of the build is the newest date of the SIA names, wherever the files are', what='cycle')
        c.eq(C.report(BS.sia_rels(str(data)), root=str(sia))['sia']['cycle'], '2026-10-29', 'the cycle the workstation holds for the SIA counts the new place', what='held cycle')
    # 2. base/move-sources: plan, move, the same again, a tracked file, a conflict, a manifest, the undo
    for bad in (None, 'x', {'dry': 'no'}, {'undo': 1}, {'path': 'C:/x'}, {'dry': True, 'what': 'all'}):
        c.ok(BS.check_move(bad) is None, repr(bad), f'check_move refuses {bad!r}')
    c.eq((BS.check_move({}), BS.check_move({'dry': False, 'undo': True})), ({'dry': True, 'undo': False}, {'dry': False, 'undo': True}), 'dry by default, no undo by default', what='args')
    c.ok(('base', 'move-sources') in RJ.REGISTRY or ('base', 'move-sources') in BS.VERBS, 'verbs', 'the verb is registered with the base set')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = _repo(DS, td, {'sia/XML_SIA_2026-10-01.xml': 'tracked-old'})
        ctx = _ctx(DS, data)
        sia = data / 'sia'
        for n, t in (('XML_SIA_2026-10-29.xml', 'xml-1029'), ('AIXM4.5_all_FR_OM_2026-10-29.xml', 'aixm-1029'), ('mora.csv', 'm'), ('Lisez_moi.txt', 'r')):
            (sia / n).write_text(t, encoding='utf-8')
        run = lambda **a: BS.move_sources(RJ.Job('base', 'move-sources', {}), BS.check_move(a), ctx)
        r = run()
        c.eq((r['dry'], sorted(m['name'] for m in r['moved']), r['ok']), (True, ['AIXM4.5_all_FR_OM_2026-10-29.xml', 'XML_SIA_2026-10-01.xml', 'XML_SIA_2026-10-29.xml'], True),
             'the plan: the three raw SIA files of the root, not mora.csv nor the readme', what='plan')
        c.ok(not (data / 'local').exists() and (sia / 'XML_SIA_2026-10-29.xml').is_file(), str(os.listdir(data)), 'dry: nothing written, nothing moved')
        r = run(dry=False)
        new = data / 'local' / 'sources' / 'sia'
        c.eq((sorted(str(p.relative_to(new)).replace('\\', '/') for p in new.rglob('*') if p.is_file()), r['ok']),
             (['2026-10-01/XML_SIA_2026-10-01.xml', '2026-10-29/AIXM4.5_all_FR_OM_2026-10-29.xml', '2026-10-29/XML_SIA_2026-10-29.xml', '_manifest.json'], True),
             'copied under their cycle (the date of the file), with the manifest', what='moved')
        c.eq((sorted(os.listdir(sia)), r['kept']), (['Lisez_moi.txt', 'XML_SIA_2026-10-01.xml', 'mora.csv'], [{'name': 'XML_SIA_2026-10-01.xml', 'why': 'tracked'}]),
             'the old copies are removed, except the one git tracks (kept, said): removing it would delete it for every workstation', what='old copies')
        c.eq((new / '2026-10-29' / 'XML_SIA_2026-10-29.xml').read_text(), 'xml-1029', 'the content is the file\'s, checked by its SHA-256', what='content')
        man = json.loads((new / '_manifest.json').read_text(encoding='utf-8'))
        c.eq(sorted((m['from'], m['to']) for m in man['moves'])[0], ('sia/AIXM4.5_all_FR_OM_2026-10-29.xml', 'local/sources/sia/2026-10-29/AIXM4.5_all_FR_OM_2026-10-29.xml'), 'the manifest says old → new', what='manifest')
        c.ok(all(len(m['sha256']) == 64 and m['size'] > 0 for m in man['moves']), str(man)[:200], 'with the size and the SHA-256 of each')
        r = run(dry=False)
        c.eq((r['moved'], sorted(r['already']), r['ok']), ([], ['XML_SIA_2026-10-01.xml'], True), 'the same again: nothing to move (the tracked one is at both places, identical)', what='again')
        # a different file at the new place: neither is touched
        (sia / 'XML_SIA_2026-11-26.xml').write_text('old-1126', encoding='utf-8')
        (new / '2026-11-26').mkdir()
        (new / '2026-11-26' / 'XML_SIA_2026-11-26.xml').write_text('other', encoding='utf-8')
        r = run(dry=False)
        c.eq((r['conflicts'], r['moved'], (sia / 'XML_SIA_2026-11-26.xml').read_text(), (new / '2026-11-26' / 'XML_SIA_2026-11-26.xml').read_text()), ([{'name': 'XML_SIA_2026-11-26.xml', 'why': 'different'}], [], 'old-1126', 'other'),
             'a different file of the same name at the new place: a conflict, said, neither touched, never overwritten', what='conflict')
        # the undo reads the manifest backwards, never over a file that came back
        (sia / 'XML_SIA_2026-10-29.xml').write_text('came back by hand', encoding='utf-8')
        r = run(undo=True)
        c.eq(sorted((x['name'], x['why']) for x in r['conflicts']), [('XML_SIA_2026-10-01.xml', 'present'), ('XML_SIA_2026-10-29.xml', 'present')],
             'undo, plan: the return path of two files is taken (one came back by hand, the tracked one never left): said', what='undo plan')
        r = run(undo=True, dry=False)
        c.eq((sorted(m['name'] for m in r['moved']), (sia / 'XML_SIA_2026-10-29.xml').read_text(), (sia / 'AIXM4.5_all_FR_OM_2026-10-29.xml').read_text()),
             (['AIXM4.5_all_FR_OM_2026-10-29.xml'], 'came back by hand', 'aixm-1029'), 'undo: the free path gets its file back, verified; a file that came back by hand is never overwritten', what='undo')
        left = json.loads((new / '_manifest.json').read_text(encoding='utf-8'))['moves']
        c.eq([os.path.basename(m['to']) for m in left], ['XML_SIA_2026-10-01.xml', 'XML_SIA_2026-10-29.xml'], 'the manifest keeps what could not be undone', what='manifest left')
    # 3. « Purger » of France reaches the new place; nothing else under local/sources
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = _repo(DS, td)
        ctx = _ctx(DS, data)
        for rel in ('local/sources/sia/2026-10-29/XML_SIA_2026-10-29.xml', 'local/sources/nats/2026-10-29/EG_x.xml', 'local/eaip/2026-10-29/a.pdf'):
            (data / rel).parent.mkdir(parents=True, exist_ok=True)
            (data / rel).write_text('x', encoding='utf-8')
        view, res = _run(RJ, BS, 'purge', {'zones': ['fr'], 'dry': True}, ctx)
        c.eq(res['removed']['fr']['files'], 2, 'purge of fr (dry): the raw SIA file of the new place and the eAIP cache; the other sources are not France\'s', what='purge')


@case('K90', 'base/move-sources under the synchronisation of data/ (SOG-0030): refused while the launcher\'s synchronisation lock is held, the plan still answers, the lock is taken for the move and given back', 'K', static=True,
      rule='SOG-0030 (last item): a real move writes in data/ while a synchronisation (git) may be rewriting it; the job takes the launcher\'s synchronisation lock without waiting, refuses with « syncing » when it is held, and holds it during the move so that no synchronisation starts in the middle')
def k90(c):
    import threading
    RJ, BS, AF, DS = _mods()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = _repo(DS, td, {})
        sia = data / 'sia'
        sia.mkdir()
        (sia / 'XML_SIA_2026-10-29.xml').write_text('xml-1029', encoding='utf-8')
        lock = threading.Lock()
        ctx = {**_ctx(DS, data), 'sync_lock': lock}
        run = lambda **a: BS.move_sources(RJ.Job('base', 'move-sources', {}), BS.check_move(a), ctx)
        new = data / 'local' / 'sources' / 'sia' / '2026-10-29' / 'XML_SIA_2026-10-29.xml'
        with lock:                                                      # a synchronisation is running
            held, plan = run(dry=False), run()
            undo = run(dry=False, undo=True)
        c.eq((held['ok'], held['reason'], held['moved'], new.exists(), (sia / 'XML_SIA_2026-10-29.xml').is_file()), (False, 'syncing', [], False, True), 'a real move under the synchronisation: refused, nothing moved', what='refused')
        c.eq((undo['ok'], undo['reason']), (False, 'syncing'), 'the undo too', what='undo')
        c.eq((plan['ok'], plan['dry'], [m['name'] for m in plan['moved']]), (True, True, ['XML_SIA_2026-10-29.xml']), 'the plan (dry) still answers: it writes nothing', what='plan')
        seen = []
        glob = BS.move_sources.__globals__                              # the module the launcher loaded (BS may be a copy of its names)
        orig = glob['_move_sources']

        def spy(job, args, cx):
            seen.append(lock.locked())                                  # the lock is held while the move runs
            return orig(job, args, cx)
        glob['_move_sources'] = spy
        try:
            r = run(dry=False)
        finally:
            glob['_move_sources'] = orig
        c.eq((r['ok'], new.read_text(encoding='utf-8'), seen, lock.locked()), (True, 'xml-1029', [True], False), 'the lock is free: the file moves, the lock was held during the move and is given back', what='moved')
        c.eq(BS.move_sources(RJ.Job('base', 'move-sources', {}), BS.check_move({'dry': False}), {k: v for k, v in ctx.items() if k != 'sync_lock'})['ok'], True, 'a launcher without the lock in its context (a test, an older one) moves as before', what='no lock')


@case('K95', 'airline/migrate: today\'s single airline copied into data/airline/<code>/ (the plan first, an empty fleet said, the index, nothing deleted or overwritten, hostile arguments refused)', 'K',
      static=True, rule='V3_SPECIFICATION 10.38 step 1 (SOG-0039): a one-shot migration in the launcher, dry by default, data/airline/settings.json kept as a copy, a code ^[a-z0-9]{2,8}$ proposed from the name and confirmed, every file of data/airline/ untrusted (10.36)')
def k95(c):
    import json
    RJ, BS, AF, DS = _mods()
    fn, check = RJ.REGISTRY[('airline', 'migrate')]
    for bad in (None, 'x', {'dry': 'no'}, {'code': '../x'}, {'code': 'A'}, {'code': 'ABC'}, {'code': 'abcdefghi'}, {'code': 5}, {'dry': True, 'path': 'C:/x'}):
        c.ok(check(bad) is None, repr(bad), f'airline/migrate refuses {bad!r}')
    c.eq((check({}), check({'dry': False, 'code': 'dfa'})), ({'dry': True, 'code': None}, {'dry': False, 'code': 'dfa'}), 'dry by default, no code by default', what='args')
    mod = types.SimpleNamespace(**fn.__globals__)
    c.eq([mod.propose(x) for x in ('DEFA Virtual', 'Air Inter VA', 'Éole-Air', '!!', '', 'A', 'Supercalifragilistic Air')], ['defa', 'air', 'eole', '', '', '', 'supercal'],
         'the proposed code: the first word, without accents, lower case, letters and digits, two to eight characters', what='propose')
    settings = {'name': 'DEFA Virtual', 'site': 'https://flotte.defa-virtual.fr', 'schema': 1, 'updated_at': '2026-11-01T12:15:54.619Z', 'by': 'ALF'}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        (data / 'airline').mkdir(parents=True)
        ctx = {'data': str(data)}
        run = lambda **a: fn(RJ.Job('airline', 'migrate', {}), check(a), ctx)
        r = run()
        c.eq((r['ok'], r['reason'] if 'reason' in r else None), (False, 'no-source'), 'no settings.json: nothing to migrate, said', what='no source')
        (data / 'airline' / 'settings.json').write_text(json.dumps(settings), encoding='utf-8')
        (data / 'airline' / 'map_profiles.json').write_text('{"schema": 1, "profiles": []}', encoding='utf-8')
        # the plan: names and sizes, nothing written
        r = run()
        c.eq((r['ok'], r['dry'], r['proposed'], r['code'], r['name'], sorted(f['name'] for f in r['files']), r['fleet'], r['index']),
             (True, True, 'defa', 'defa', 'DEFA Virtual', ['fleet.json', 'map_profiles.json', 'settings.json'], 'empty', 'created'), 'the plan: code proposed from the name, three files, the fleet empty (said), an index to create', what='plan')
        c.ok(not (data / 'airline' / 'defa').exists() and not (data / 'airline' / 'index.json').exists() and all(set(f) == {'name', 'bytes'} for f in r['files']), str(os.listdir(data / 'airline')),
             'dry: nothing written; the plan gives names and sizes, no path')
        # the run with the code the user confirmed
        r = run(dry=False, code='dfa')
        folder = data / 'airline' / 'dfa'
        c.eq((r['ok'], r['code'], sorted(os.listdir(folder)), json.loads((folder / 'fleet.json').read_text(encoding='utf-8')), json.loads((folder / 'settings.json').read_text(encoding='utf-8')) == settings),
             (True, 'dfa', ['fleet.json', 'map_profiles.json', 'settings.json'], {'schema': 1, 'aircraft': []}, True), 'the run: the settings and the map profiles copied, an empty fleet', what='run')
        c.eq(json.loads((data / 'airline' / 'index.json').read_text(encoding='utf-8')), {'schema': 1, 'airlines': [{'code': 'dfa', 'name': 'DEFA Virtual'}]}, 'the index lists the airline', what='index')
        c.eq(json.loads((data / 'airline' / 'settings.json').read_text(encoding='utf-8')), settings, 'nothing deleted: the old settings.json stays as a copy', what='old copy')
        c.ok(not list(folder.glob('*.tmp')), str(os.listdir(folder)), 'no temporary file left')
        # again: refused, nothing changed (never overwritten)
        before = {p.name: p.read_bytes() for p in folder.iterdir()}
        r = run(dry=False, code='dfa')
        c.eq((r['ok'], r.get('reason'), r['conflicts'], {p.name: p.read_bytes() for p in folder.iterdir()} == before), (False, 'exists', [{'name': 'settings.json', 'why': 'exists'}], True),
             'a second run: refused (the folder has its settings), nothing overwritten', what='again')
        # a second airline: the index grows; an existing fleet.json of the destination is kept and said
        (data / 'airline' / 'aiv').mkdir()
        (data / 'airline' / 'aiv' / 'fleet.json').write_text('{"schema": 1, "aircraft": [{"registration": "F-ABCD", "sheet": "A320"}]}', encoding='utf-8')
        (data / 'airline' / 'settings.json').write_text(json.dumps({'name': 'Air Inter VA'}), encoding='utf-8')
        r = run(dry=False, code='aiv')
        c.eq((r['conflicts'], json.loads((data / 'airline' / 'aiv' / 'fleet.json').read_text(encoding='utf-8'))['aircraft'][0]['registration'], [a['code'] for a in json.loads((data / 'airline' / 'index.json').read_text(encoding='utf-8'))['airlines']]),
             ([{'name': 'fleet.json', 'why': 'exists'}], 'F-ABCD', ['dfa', 'aiv']), 'an existing fleet is kept and said; the index lists both', what='kept fleet')
        # hostile: a name that is no code proposes nothing; the code is always checked
        (data / 'airline' / 'settings.json').write_text(json.dumps({'name': '../../x <img src=x>'}), encoding='utf-8')
        r = run()
        c.eq((r['ok'], r.get('reason'), r['code']), (False, 'bad-code', ''), 'a name with no usable word: no code proposed, said', what='bad name')
        (data / 'airline' / 'settings.json').write_text('{not json', encoding='utf-8')
        c.eq(run().get('reason'), 'no-source', 'an unreadable settings.json is « no source », never half read', what='unreadable')


@case('K96', 'roadmap/priorities: organisation/PRIORITES.json read and replaced by the launcher (no organisation folder said, bad entries refused in a block, a hostile file filtered, atomic write)', 'K',
      static=True, rule='SOG-0066: the user priorities are written by the launcher, 5000 entries at most (SOG-0870, it was 500), ids SOG-nnnn, milestones of frame/help/roadmap.json, integer ranks; a file read is untrusted (10.36)')
def k96(c):
    RJ, BS, AF, DS = _mods()
    fn, check = RJ.REGISTRY[('roadmap', 'priorities')]
    mod = types.SimpleNamespace(**fn.__globals__)
    ok_set = {'action': 'set', 'items': {'SOG-0001': {'rank': 1}}}
    for bad in (None, 'x', {}, {'action': 'x'}, {'action': 'get', 'items': {}}, {'action': 'set'}, {'action': 'set', 'items': []}, {'action': 'set', 'items': {'SOG-0001': 5}},
                {'action': 'set', 'items': {'x' * 30: {'rank': 1}}}, {'action': 'set', 'items': {f'SOG-{n:04d}': {'rank': 1} for n in range(5001)}}, {'action': 'get', 'path': 'C:/x'}):
        c.ok(check(bad) is None, repr(bad)[:60], f'roadmap/priorities refuses {repr(bad)[:50]}')
    c.eq((check({'action': 'get'}), check(ok_set)), ({'action': 'get'}, ok_set), 'the two good shapes pass', what='check')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        root = Path(td)
        (root / 'frame' / 'help').mkdir(parents=True)
        (root / 'frame' / 'help' / 'roadmap.json').write_text(json.dumps({'milestones': [{'id': 'alpha.5'}, {'id': 'beta.1'}]}), encoding='utf-8')
        ctx = {'root': str(root), 'data': str(root / 'data')}
        run = lambda **a: fn(RJ.Job('roadmap', 'priorities', {}), check(a), ctx)
        c.eq((run(action='get').get('reason'), run(action='set', items={}).get('reason'), (root / 'organisation').exists()), ('no-organisation', 'no-organisation', False),
             'no organisation folder: said, nothing created', what='no organisation')
        org = root / 'organisation'
        org.mkdir()
        f = org / 'PRIORITES.json'
        r = run(action='get')
        c.eq((r['ok'], r['items'], r['exists']), (True, {}, False), 'no file yet: nothing, said', what='absent')
        good = {'SOG-0002': {'milestone': 'beta.1', 'rank': 2}, 'SOG-0001': {'milestone': 'alpha.5', 'rank': 1}, 'SOG-0003': {'rank': 3}}
        r = run(action='set', items=good)
        doc = json.loads(f.read_text(encoding='utf-8'))
        c.eq((r['ok'], r['count'], doc['schema'], list(doc['items']), doc['items']['SOG-0001'], bool(re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', doc['updated'])), list(org.glob('*.tmp'))),
             (True, 3, 'sog-priorities/1', ['SOG-0001', 'SOG-0002', 'SOG-0003'], {'milestone': 'alpha.5', 'rank': 1}, True, []), 'a set writes the file: the schema, the date, the entries by rank, no temporary file', what='set')
        r = run(action='get')
        c.eq((r['items'], r['dropped'], r['exists'], r['updated'] == doc['updated']), (good, 0, True, True), 'a get gives back what was set', what='get')
        # SOG-0323: the regeneration keeps a long question, context and answer whole (2000 / 2000 / 600 signs; 300 / 500 / 160 before)
        sys.path.insert(0, str(c.root / 'tools'))
        import recette_build as RB
        q = {'questions': {'Q-0099': {'question': 'q' * 1999 + '!', 'context': 'c' * 1999 + '!', 'options': ['o' * 599 + '!', 'b']}}}
        (org / 'DECISIONS_A_PRENDRE.json').write_text(json.dumps(q), encoding='utf-8')
        row = ([x for x in RB.decisions(str(org), {}) if x['id'] == 'Q-0099'] or [{}])[0]
        c.eq((len(row.get('question', '')), len(row.get('context', '')), [len(o) for o in row.get('options', [])]), (2000, 2000, [600, 1]), 'a long question, context and answer are kept whole by tools/recette_build.py (SOG-0323)', what='long decision')
        (org / 'DECISIONS_A_PRENDRE.json').unlink()
        # « no milestone » (the Backlog column of the roadmap, SOG-0256): an empty milestone is a milestone-less entry, written and read back as such
        nomile = {**good, 'SOG-0001': {'milestone': '', 'rank': 1}}
        r = run(action='set', items=nomile)
        c.eq((r['ok'], run(action='get')['items']['SOG-0001']), (True, {'milestone': '', 'rank': 1}), 'an empty milestone means « no milestone »: accepted, kept', what='no milestone')
        run(action='set', items=good)
        before = f.read_bytes()
        for bad in ({'SOG-12': {'rank': 1}}, {'SOG-0001': {'milestone': 'nope'}}, {'SOG-0001': {'rank': 0}}, {'SOG-0001': {'rank': True}}, {'SOG-0001': {'rank': 1.5}}, {'SOG-0001': {}},
                    {'SOG-0001': {'rank': 100000}}, {'SOG-0001': {'rank': 1, 'x': 1}}, {'SOG-0001': {'milestone': 3}}):
            r = run(action='set', items={**good, **bad})
            c.ok(r.get('reason') == 'bad-items' and f.read_bytes() == before, (r.get('reason'), r.get('bad')), f'a bad entry {repr(bad)[:50]} refuses the whole set, nothing written')
        # a hostile file: wrong schema, junk, unknown milestone, too many entries
        f.write_text('{not json', encoding='utf-8')
        c.eq((run(action='get')['items'], run(action='get')['exists']), ({}, True), 'an unreadable file reads as nothing', what='unreadable')
        f.write_text(json.dumps({'schema': 'other/1', 'items': good}), encoding='utf-8')
        c.eq(run(action='get')['items'], {}, 'a file of another schema reads as nothing', what='foreign')
        hostile = {'schema': 'sog-priorities/1', 'updated': 'x' * 100, 'items': {'SOG-0001': {'rank': 1}, 'SOG-0002': {'milestone': 'nope', 'rank': 2}, 'SOG-0003': {'milestone': 'nope'}, '../x': {'rank': 1},
                   'SOG-0004': 'a', 'SOG-0005': {'rank': -1}, 'SOG-0006': {'rank': 3, 'extra': '<img>'}, '__proto__': {'rank': 1}}}
        f.write_text(json.dumps(hostile), encoding='utf-8')
        r = run(action='get')
        c.eq((r['items'], r['dropped'], r['updated']), ({'SOG-0001': {'rank': 1}, 'SOG-0002': {'rank': 2}, 'SOG-0006': {'rank': 3}}, 5, ''),
             'a hostile file is filtered: bad ids, ranks and shapes dropped, an unknown milestone removed (the rank stays), extra keys ignored, a long date ignored', what='hostile')
        f.write_text(json.dumps({'schema': 'sog-priorities/1', 'items': {f'SOG-{n:04d}': {'rank': n + 1} for n in range(9000)}}), encoding='utf-8')
        c.eq(len(run(action='get')['items']), 5000, 'at most 5000 entries are read (SOG-0870: it was 500)', what='cap')


@case('K470', 'roadmap_build reports: a key with a trailing newline and a fiche in non-ASCII digits are dropped, a valid entry stays', 'K',
      static=True, rule='SOG-0410: SIGNALEMENTS_FICHES.json is untrusted (10.36): keys ^SIG-[0-9a-f]{10}$ and fiches ^SOG-\\d{4}$ match whole and in ASCII only (`$` accepts a final newline, `\\d` accepts Arabic-Indic digits)')
def k470(c):
    sys.path.insert(0, str(c.root / 'tools'))
    import roadmap_build as RB
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        items = {'SIG-abcdef0123\n': {'fiche': 'SOG-0001'}, 'SIG-abcdef0124': {'fiche': 'SOG-\u0663\u0663\u0663\u0663'},
                 'SIG-abcdef0125': {'fiche': 'SOG-0002', 'answer': 'ok', 'refused': False}}
        (Path(td) / 'SIGNALEMENTS_FICHES.json').write_text(json.dumps({'schema': 'sog-signalements-fiches/1', 'items': items}), encoding='utf-8')
        c.eq(RB.read_reports(td), {'SIG-abcdef0125': {'fiche': 'SOG-0002', 'answer': 'ok', 'refused': False}}, 'only the valid entry stays', what='reports')


@case('K123', 'recette/verdict: organisation/RECETTE.json read and replaced by the launcher (no organisation folder said, bad entries refused in a block, a refusal needs a comment, a hostile file filtered, atomic write)', 'K',
      static=True, rule='SOG-0167: the user\u2019s verdicts on the functional tests are written by the launcher: 1000 entries at most, ids SOG-nnnn, ok or ko, a comment of 2000 signs (required for a refusal; 600 before SOG-0303), an ISO UTC date; a file read is untrusted')
def k123(c):
    RJ, BS, AF, DS = _mods()
    fn, check = RJ.REGISTRY[('recette', 'verdict')]
    ok_set = {'action': 'set', 'items': {'SOG-0001': {'verdict': 'ok'}}}
    for bad in (None, 'x', {}, {'action': 'x'}, {'action': 'get', 'items': {}}, {'action': 'set'}, {'action': 'set', 'items': []}, {'action': 'set', 'items': {'SOG-0001': 5}},
                {'action': 'set', 'items': {'x' * 30: {'verdict': 'ok'}}}, {'action': 'set', 'items': {f'SOG-{n:04d}': {'verdict': 'ok'} for n in range(1001)}}, {'action': 'get', 'path': 'C:/x'}):
        c.ok(check(bad) is None, repr(bad)[:60], f'recette/verdict refuses {repr(bad)[:50]}')
    c.eq((check({'action': 'get'}), check(ok_set)), ({'action': 'get'}, ok_set), 'the two good shapes pass', what='check')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        root = Path(td)
        ctx = {'root': str(root)}
        run = lambda **a: fn(RJ.Job('recette', 'verdict', {}), check(a), ctx)
        c.eq((run(action='get').get('reason'), run(action='set', items={}).get('reason'), (root / 'organisation').exists()), ('no-organisation', 'no-organisation', False),
             'no organisation folder: said, nothing created', what='no organisation')
        org = root / 'organisation'
        org.mkdir()
        f = org / 'RECETTE.json'
        r = run(action='set', items={'SOG-٠٠٠١': {'verdict': 'ok'}})   # Arabic-indic digits are digits for \d, not for an identifier (SOG-0241 audit)
        c.eq((r['ok'], r.get('reason'), f.exists()), (False, 'bad-items', False), 'an identifier with non-ASCII digits is refused in a block, nothing written', what='non-ASCII digits')
        r = run(action='get')
        c.eq((r['ok'], r['items'], r['exists']), (True, {}, False), 'no file yet: nothing, said', what='absent')
        good = {'SOG-0002': {'verdict': 'ko', 'comment': 'le bouton reste gris', 'at': '2026-11-10T09:30:00Z'}, 'SOG-0001': {'verdict': 'ok', 'at': '2026-11-10T09:31:00Z'}}
        r = run(action='set', items=good)
        doc = json.loads(f.read_text(encoding='utf-8'))
        c.eq((r['ok'], r['count'], doc['schema'], list(doc['items']), doc['items']['SOG-0002'], bool(re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', doc['updated'])), list(org.glob('*.tmp'))),
             (True, 2, 'sog-recette/1', ['SOG-0001', 'SOG-0002'], good['SOG-0002'], True, []), 'a set writes the file: the schema, the date, the entries by identifier, no temporary file', what='set')
        r = run(action='get')
        c.eq((r['items'], r['dropped'], r['exists'], r['updated'] == doc['updated']), (good, 0, True, True), 'a get gives back what was set', what='get')
        # a set MERGES by identifier (11 Nov: 14 answers lost when the screen, which had not read them, sent only its own): what the file holds stays, only `drop` takes an entry out
        r = run(action='set', items={'SOG-0003': {'verdict': 'ok'}})
        c.eq((r['ok'], r['count'], sorted(run(action='get')['items'])), (True, 3, sorted([*good, 'SOG-0003'])), 'a set of ONE entry keeps the others already written', what='merge')
        r = run(action='set', items={}, drop=['SOG-0003', 'SOG-0009'])
        c.eq((r['ok'], r['count'], sorted(run(action='get')['items'])), (True, 2, sorted(good)), 'drop takes entries out (one the file does not hold changes nothing), nothing else', what='drop')
        c.eq(check({'action': 'set', 'items': {}, 'drop': 'SOG-0001'}), None, 'drop must be a list', what='drop shape')
        r = run(action='set', items={'SOG-0003': {'verdict': 'ok'}})
        c.eq(r['ok'], True, 'the file is complete again for what follows', what='refill')
        run(action='set', items={}, drop=['SOG-0003'])
        # SOG-0303: a comment of 5000 signs (2000 before the 26 Nov 2026) is kept whole by the launcher and by the regeneration (recette_build); 5001 is refused (below)
        long_c = 'é' * 4999 + '!'
        r = run(action='set', items={'SOG-0003': {'verdict': 'ko', 'comment': long_c}})
        sys.path.insert(0, str(c.root / 'tools'))
        import recette_build as RB
        c.eq((r['ok'], run(action='get')['items'].get('SOG-0003', {}).get('comment') == long_c, RB.verdicts(str(org)).get('SOG-0003', {}).get('comment') == long_c), (True, True, True),
             'a comment of 5000 signs is written, read back and kept whole by tools/recette_build.py (SOG-0303)', what='5000 comment')
        run(action='set', items={}, drop=['SOG-0003'])
        # SOG-0329: « accepter avec réserves » is a third verdict that needs its comment; what is already written is not rewritten; the regeneration counts it as a verdict
        existing = json.loads(f.read_text(encoding='utf-8'))['items']
        r = run(action='set', items={'SOG-0009': {'verdict': 'reserve', 'comment': 'le libellé est coupé à 390', 'at': '2026-11-13T16:15:00Z'}})
        after = json.loads(f.read_text(encoding='utf-8'))['items']
        c.eq((r['ok'], after['SOG-0009'], {k: after[k] for k in existing}, RB.verdicts(str(org)).get('SOG-0009', {}).get('verdict')), (True, {'verdict': 'reserve', 'comment': 'le libellé est coupé à 390', 'at': '2026-11-13T16:15:00Z'}, existing, 'reserve'),
             'a verdict « reserve » with its comment is written and read back by the regeneration; the verdicts already there are not rewritten (SOG-0329)', what='reserve')
        run(action='set', items={}, drop=['SOG-0009'])
        before = f.read_bytes()
        for bad in ({'SOG-12': {'verdict': 'ok'}}, {'SOG-0003': {'verdict': 'maybe'}}, {'SOG-0003': {}}, {'SOG-0003': {'verdict': 'ko'}}, {'SOG-0003': {'verdict': 'ko', 'comment': '   '}}, {'SOG-0003': {'verdict': 'reserve'}}, {'SOG-0003': {'verdict': 'reserve', 'comment': '  '}},
                    {'SOG-0003': {'verdict': 'ok', 'comment': 'x' * 5001}}, {'SOG-0003': {'verdict': 'ok', 'comment': 'a\x00b'}}, {'SOG-0003': {'verdict': 'ok', 'at': 'yesterday'}},
                    {'SOG-0003': {'verdict': 'ok', 'extra': 1}}, {'SOG-0003': {'verdict': 'ok', 'comment': 3}}):
            r = run(action='set', items={**good, **bad})
            c.ok(r.get('reason') == 'bad-items' and f.read_bytes() == before, (r.get('reason'), r.get('bad')), f'a bad entry {repr(bad)[:50]} refuses the whole set, nothing written (a refusal needs its comment)')
        # a hostile file: wrong schema, junk, a refusal without comment, too many entries
        f.write_text('{not json', encoding='utf-8')
        c.eq((run(action='get')['items'], run(action='get')['exists']), ({}, True), 'an unreadable file reads as nothing', what='unreadable')
        f.write_text(json.dumps({'schema': 'other/1', 'items': good}), encoding='utf-8')
        c.eq(run(action='get')['items'], {}, 'a file of another schema reads as nothing', what='foreign')
        hostile = {'schema': 'sog-recette/1', 'updated': 'x' * 100, 'items': {'SOG-0001': {'verdict': 'ok'}, 'SOG-0002': {'verdict': 'ko'}, '../x': {'verdict': 'ok'}, 'SOG-0004': 'a',
                   'SOG-0005': {'verdict': 'ok', 'comment': '<img src=x onerror=1>', 'at': '2026-11-10T09:30:00Z'}, '__proto__': {'verdict': 'ok'}}}
        f.write_text(json.dumps(hostile), encoding='utf-8')
        r = run(action='get')
        c.eq((list(r['items']), r['dropped'], r['updated']), (['SOG-0001', 'SOG-0005'], 4, ''), 'a hostile file is filtered: bad ids and shapes, a refusal without comment dropped, a long date ignored', what='hostile')
        f.write_text(json.dumps({'schema': 'sog-recette/1', 'items': {f'SOG-{n:04d}': {'verdict': 'ok'} for n in range(1500)}}), encoding='utf-8')
        c.eq(len(run(action='get')['items']), 1000, 'at most 1000 entries are read', what='cap')


@case('K171', 'recette/decision: organisation/DECISIONS_REPONSES.json read and replaced by the launcher (no organisation folder said, bad entries refused in a block, a hostile file filtered, atomic write) (SOG-0241)', 'K',
      static=True, rule='SOG-0241: the user’s answers to the points to decide (the « À trancher » tab of the recette) are written by the launcher: 1000 entries at most, ids Q-nnnn, a choice 0 to 9 or none, a free text of 5000 signs (2000 before 26 Nov 2026), one of the two at least, nothing else written; same guards as recette/verdict')
def k171(c):
    RJ, BS, AF, DS = _mods()
    fn, check = RJ.REGISTRY[('recette', 'decision')]
    good_set = {'action': 'set', 'items': {'Q-0001': {'choice': 0}}}
    for bad in (None, 'x', {}, {'action': 'x'}, {'action': 'get', 'items': {}}, {'action': 'set'}, {'action': 'set', 'items': []}, {'action': 'set', 'items': {'Q-0001': 5}},
                {'action': 'set', 'items': {'x' * 30: {'choice': 1}}}, {'action': 'set', 'items': {f'Q-{n:04d}': {'choice': 0} for n in range(1001)}}, {'action': 'get', 'path': 'C:/x'}):
        c.ok(check(bad) is None, repr(bad)[:60], f'recette/decision refuses {repr(bad)[:50]}')
    c.eq((check({'action': 'get'}), check(good_set)), ({'action': 'get'}, good_set), 'the two good shapes pass', what='check')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        root = Path(td)
        ctx = {'root': str(root)}
        run = lambda **a: fn(RJ.Job('recette', 'decision', {}), check(a), ctx)
        c.eq((run(action='get').get('reason'), run(action='set', items={}).get('reason'), (root / 'organisation').exists()), ('no-organisation', 'no-organisation', False),
             'no organisation folder: said, nothing created', what='no organisation')
        org = root / 'organisation'
        org.mkdir()
        f = org / 'DECISIONS_REPONSES.json'
        r = run(action='set', items={'Q-٠٠٠١': {'choice': 0}})   # Arabic-indic digits are digits for \d, not for an identifier (SOG-0241 audit)
        c.eq((r['ok'], r.get('reason'), f.exists()), (False, 'bad-items', False), 'an identifier with non-ASCII digits is refused in a block, nothing written', what='non-ASCII digits')
        r = run(action='get')
        c.eq((r['ok'], r['items'], r['exists']), (True, {}, False), 'no file yet: nothing, said', what='absent')
        good = {'Q-0002': {'choice': None, 'text': 'plutôt la deuxième, mais sans le bouton', 'at': '2026-11-11T09:30:00Z'}, 'Q-0001': {'choice': 1, 'text': '', 'at': '2026-11-11T09:31:00Z'}}
        r = run(action='set', items=good)
        doc = json.loads(f.read_text(encoding='utf-8'))
        c.eq((r['ok'], r['count'], doc['schema'], list(doc['items']), doc['items']['Q-0002'], bool(re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', doc['updated'])), list(org.glob('*.tmp'))),
             (True, 2, 'sog-decisions/1', ['Q-0001', 'Q-0002'], good['Q-0002'], True, []), 'a set writes the file: the schema, the date, the entries by identifier, no temporary file', what='set')
        r = run(action='get')
        c.eq((r['items'], r['dropped'], r['exists'], r['updated'] == doc['updated']), (good, 0, True, True), 'a get gives back what was set', what='get')
        # a set MERGES by identifier (11 Nov: 14 answers lost when the screen, which had not read them, sent only its own): what the file holds stays, only `drop` takes an entry out
        r = run(action='set', items={'Q-0003': {'choice': 0}})
        c.eq((r['ok'], r['count'], sorted(run(action='get')['items'])), (True, 3, sorted([*good, 'Q-0003'])), 'a set of ONE entry keeps the others already written', what='merge')
        r = run(action='set', items={}, drop=['Q-0003', 'Q-0009'])
        c.eq((r['ok'], r['count'], sorted(run(action='get')['items'])), (True, 2, sorted(good)), 'drop takes entries out (one the file does not hold changes nothing), nothing else', what='drop')
        c.eq(check({'action': 'set', 'items': {}, 'drop': 'SOG-0001'}), None, 'drop must be a list', what='drop shape')
        r = run(action='set', items={'Q-0003': {'choice': 0}})
        c.eq(r['ok'], True, 'the file is complete again for what follows', what='refill')
        run(action='set', items={}, drop=['Q-0003'])
        r = run(action='set', items={'Q-0003': {'choice': 0, 'text': 'é' * 5000}})      # SOG-0303: a free text of 5000 signs is kept (2000 before 26 Nov 2026)
        c.eq((r['ok'], len(run(action='get')['items'].get('Q-0003', {}).get('text', ''))), (True, 5000), 'a free text of 5000 signs is written and read back whole (SOG-0303)', what='5000 text')
        run(action='set', items={}, drop=['Q-0003'])
        before = f.read_bytes()
        for bad in ({'Q-12': {'choice': 0}}, {'SOG-0003': {'choice': 0}}, {'Q-0003': {}}, {'Q-0003': {'choice': None}}, {'Q-0003': {'choice': None, 'text': '   '}}, {'Q-0003': {'choice': 10}},
                    {'Q-0003': {'choice': -1}}, {'Q-0003': {'choice': True}}, {'Q-0003': {'choice': '1'}}, {'Q-0003': {'choice': 0, 'text': 'x' * 5001}}, {'Q-0003': {'choice': 0, 'text': 'a\x00b'}},
                    {'Q-0003': {'choice': 0, 'at': 'yesterday'}}, {'Q-0003': {'choice': 0, 'extra': 1}}, {'Q-0003': {'choice': 0, 'text': 3}}):
            r = run(action='set', items={**good, **bad})
            c.ok(r.get('reason') == 'bad-items' and f.read_bytes() == before, (r.get('reason'), r.get('bad')), f'a bad entry {repr(bad)[:50]} refuses the whole set, nothing written')
        # a hostile file: wrong schema, junk, bad ids and shapes, too many entries
        f.write_text('{not json', encoding='utf-8')
        c.eq((run(action='get')['items'], run(action='get')['exists']), ({}, True), 'an unreadable file reads as nothing', what='unreadable')
        f.write_text(json.dumps({'schema': 'other/1', 'items': good}), encoding='utf-8')
        c.eq(run(action='get')['items'], {}, 'a file of another schema reads as nothing', what='foreign')
        hostile = {'schema': 'sog-decisions/1', 'updated': 'x' * 100, 'items': {'Q-0001': {'choice': 0}, 'Q-0002': {'choice': None, 'text': ''}, '../x': {'choice': 0}, 'Q-0004': 'a',
                   'Q-0005': {'choice': None, 'text': '<img src=x onerror=1>', 'at': '2026-11-11T09:30:00Z'}, '__proto__': {'choice': 0}}}
        f.write_text(json.dumps(hostile), encoding='utf-8')
        r = run(action='get')
        c.eq((list(r['items']), r['dropped'], r['updated']), (['Q-0001', 'Q-0005'], 4, ''), 'a hostile file is filtered: bad ids and shapes, an empty answer dropped, a long date ignored', what='hostile')
        f.write_text(json.dumps({'schema': 'sog-decisions/1', 'items': {f'Q-{n:04d}': {'choice': 0} for n in range(1500)}}), encoding='utf-8')
        c.eq(len(run(action='get')['items']), 1000, 'at most 1000 entries are read', what='cap')


@case('K127', 'LFV (Sweden) wired as a source (SOG-0153 b): the pickup converts AIP_OFFLINE.zip of Downloads without unpacking it (plan first, then the file written, a foreign archive refused), the cycle comes from the edition date, the file belongs to zone se and source lfv, the catalogue and the mirror know it with its licence line', 'K', static=True,
      rule='SOG-0153 (b) (10 Nov 2026): the user left AIP_OFFLINE.zip (988 MB) in Downloads; « Mettre à jour » takes it by conversion (tools/lfv_eaip.py) — the archive is opened for its pages ENR 4.4 and ENR 3.2 only and sia/zones/se/lfv_se_enr_<date>.geojson (160 KB) is the only thing written; LFV is a personal-use source (no reuse condition in the archive), declared by the single box of Données (modules/data: PERSONAL lfv); the file is zone se, source lfv, cycle of its edition; K52 and L1 compare the mirrors')
def k127(c):
    import importlib
    import json
    import zipfile
    RJ, BS, AF, DS = _mods()
    AC = importlib.import_module('aero_cycles')
    cell = lambda t: f'<td rowspan="1" colspan="1"><span>{t}</span></td>'
    row = lambda rid, *cells: f'<tr id="{rid}">' + ''.join(cell(x) for x in cells) + '</tr>'
    cover = '<html><body><h1>SWEDEN</h1><p>Effective date : 29 OCT 2026</p></body></html>'
    enr44 = '<table>' + row('NOSLIENR44', 'NOSLI', '590422N 0171529E', 'N850, T31') + row('MOKNIENR44', 'MOKNI', '573847N 0150405E', 'N850') + '</table>'
    n850 = '<table>' + row('723', 'N850 (RNAV)') + ''.join(row(i, '∆', f'{i} {pos}') + row(i + 'row8', 'FL 660') + row(i + 'row9', 'FL 095') for i, pos in (('NOSLI', '590422N 0171529E'), ('MOKNI', '573847N 0150405E'))) + '</table>'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        dl, data = Path(td) / 'Downloads', Path(td) / 'data'
        dl.mkdir()
        data.mkdir()
        with zipfile.ZipFile(dl / 'AIP_OFFLINE (1).zip', 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('ES-Cover Page-en-GB.html', cover)
            z.writestr('eAIP/ES-ENR 4.4-en-GB.html', enr44)
            z.writestr('eAIP/ES-ENR 3.2 N850-en-GB.html', n850)
            z.writestr('documents/PDF/ES-ENR 6.1.pdf', b'%PDF' + b'0' * 5000)
        ctx = {'data': str(data), 'downloads': lambda: [str(dl)], 'today': datetime.date(2026, 11, 10)}
        run = lambda dry: BS.pickup(RJ.Job('base', 'pickup', {}), BS.check_pickup({'zones': ['se'], 'dry': dry}), ctx)
        r = run(True)
        t = r['taken']
        c.eq((len(t), t[0]['source'], t[0]['zone'], t[0]['files'], t[0]['points'], t[0]['segments'], t[0]['cycle'], t[0]['zip']), (1, 'lfv', 'se', ['lfv_se_enr_20261029.geojson'], 2, 1, '2026-10-29', 'AIP_OFFLINE (1).zip'),
             'the plan converts the archive of Downloads (« (1) » of a second download included) and says what it would write: the file, its points and segments, its cycle', what='plan')
        c.ok(not (data / 'sia' / 'zones' / 'se').exists(), 'nothing written by the plan', 'the plan writes nothing')
        r = run(False)
        out = data / 'sia' / 'zones' / 'se' / 'lfv_se_enr_20261029.geojson'
        g = json.loads(out.read_text(encoding='utf-8'))
        c.eq((out.is_file(), sorted(p.name for p in out.parent.iterdir()), len(g['features']), g['issue']), (True, ['lfv_se_enr_20261029.geojson'], 3, '2026-10-29'), 'the run writes the GeoJSON of the edition and nothing else (the archive is not unpacked, no .tmp left)', what='written')
        c.eq((AC.cycled('zones/se/lfv_se_enr_20261029.geojson'), BS.file_source('zones/se/lfv_se_enr_20261029.geojson'), AC.ZONE_SOURCE.get('se'), 'lfv' in AC.PERSONAL_CYCLED),
             (('lfv', '2026-10-29'), {'zone': 'se', 'source': 'lfv'}, 'lfv', True), 'the cycle is the edition’s, the file is zone se and source lfv, a personal-use source read only when the box declares it', what='mirror')
        c.eq((BS.sources_of('se')[0], BS.SOURCES['lfv']['kind'], BS.SOURCES['lfv']['personal'], BS.PICKUP['lfv']['zip']), ('lfv', 'manual', 'licence', 'AIP_OFFLINE*.zip'), 'zone se lists LFV first; the source is manual, personal-use, expected as AIP_OFFLINE*.zip', what='catalog')
        # a foreign archive: refused, said, nothing written
        (dl / 'AIP_OFFLINE (1).zip').unlink()
        with zipfile.ZipFile(dl / 'AIP_OFFLINE.zip', 'w') as z:
            z.writestr('index.html', '<html/>')
        out.unlink()
        r = run(False)
        c.eq((r['taken'], [f['error'][:19] for f in r['failed']], out.exists()), ([], ['ce n’est pas l’eAIP'], False), 'an archive that is not the LFV eAIP: said (« ce n’est pas l’eAIP hors ligne de LFV »), nothing taken, nothing written', what='foreign')
        (dl / 'AIP_OFFLINE.zip').unlink()
        r = run(True)
        c.eq((r['taken'], r['missing']), ([], [{'zone': 'se', 'source': 'lfv', 'expected': 'AIP_OFFLINE*.zip'}]), 'no archive in Downloads: the name expected is said', what='missing')
    cat = (ROOT / 'frame' / 'aerodb' / 'catalogue.js').read_text(encoding='utf-8')
    zj = (ROOT / 'shared' / 'aero_zones.js').read_text(encoding='utf-8')
    c.ok("id: 'lfv'" in cat and "zones: ['se']" in cat and 'ES-GEN 0.1' in cat and "se: ['lfv']" in zj and "personal: 'licence'" in zj[zj.index('lfv: {'):zj.index('lfv: {') + 3500], 'catalogue.js / aero_zones.js',
         'the catalogue entry (with the licence line in four languages) and the JS mirror exist, personal-use')


def _nasr_development_run(c, N, zips):
    """`main()` of tools/faa_nasr.py (4 Dec 2026, the form of Q-0222): the shared opener, a bounded body, a manifest that keeps the address that served. NOTHING can leave the machine: the two web handlers
    of the opener are replaced by invented answers, and the two ways of reaching a host raise (and are counted) if anything else tried."""
    import contextlib
    import hashlib
    import io
    import urllib.request
    import urllib.response
    from email.message import Message
    from unittest.mock import patch
    import outbound
    real = outbound.opener
    subscription = b'<p>Current Subscription effective <b>October 29, 2026</b></p>'
    asked = [N.url(kind, '2026-10-29') for kind in N.KINDS]
    sets = dict(zip(asked, zips))

    def run(moved=None):
        calls, tried = [], []

        def answer(request):
            u = request.full_url
            calls.append(u)
            headers, code, body = Message(), 200, sets.get(u, subscription)
            if u == N.PAGE and moved:
                headers['Location'], code, body = moved, 302, b''
            r = urllib.response.addinfourl(io.BytesIO(body), headers, u, code)
            r.msg = 'OK' if code == 200 else 'Found'
            return r

        class Https(urllib.request.HTTPSHandler):
            def https_open(self, request):
                return answer(request)

        class Http(urllib.request.HTTPHandler):
            def http_open(self, request):
                return answer(request)

        def closed(*a, **k):
            tried.append(str(a[:1]))
            raise OSError('no network in a case')

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            with patch('outbound.opener', side_effect=lambda *h, **k: real(Https(), Http(), *h, **k)), patch('outbound.log'), patch('socket.create_connection', closed), patch('socket.getaddrinfo', closed), \
                    contextlib.redirect_stdout(io.StringIO()):
                try:
                    N.main([td])
                    said = ''
                except Exception as e:      # the kind of the refusal is compared below
                    said = type(e).__name__
            written = sorted(p.name for p in Path(td).iterdir())
            manifest = json.loads((Path(td) / 'faa_nasr.manifest.json').read_text(encoding='utf-8')) if 'faa_nasr.manifest.json' in written else None
        return said, calls, written, manifest, tried

    both = ['faa_nasr.geojson', 'faa_nasr.manifest.json']
    said, calls, written, manifest, tried = run()
    c.eq((said, calls, written, tried), ('', [N.PAGE, *asked], both, []), 'the page then the three sets, through the shared opener; the GeoJSON and its manifest are written', what='run')
    bodies = [subscription, *zips]
    c.eq((manifest or {}).get('files') and [(f['url'], f['requestedUrl'], f['sha256'], f['bytes']) for f in manifest['files']],
         [(u, u, hashlib.sha256(b).hexdigest(), len(b)) for u, b in zip([N.PAGE, *asked], bodies)], 'the manifest keeps, for each answer, the address asked, the one that served, its digest and its size', what='manifest')
    moved = 'https://www.faa.gov/invented-subscription'
    said, calls, written, manifest, tried = run(moved)
    first = ((manifest or {}).get('files') or [{}])[0]
    c.eq((said, calls[:2], first.get('url'), first.get('requestedUrl'), tried), ('', [N.PAGE, moved], moved, N.PAGE, []), 'a redirect on the same host is followed: the manifest keeps the address that served', what='same host')
    for target in ('https://elsewhere.invalid/capture', 'http://www.faa.gov/capture'):
        said, calls, written, manifest, tried = run(target)
        c.eq((said, calls, written, tried), ('HTTPError', [N.PAGE], [], []), 'a redirect to another host or down to http is refused before the second request; nothing is written', what=target)
    with patch.object(N, 'PAGE_MAX', 10, create=True):
        said, calls, written, manifest, tried = run()
    c.eq((said, calls, written, tried), ('ValueError', [N.PAGE], [], []), 'an answer over its bound is refused; nothing is written', what='bound')
    c.eq((c.root / 'tools' / 'faa_nasr.py').read_text(encoding='utf-8').count('urlopen('), 0, 'the tool opens no address by itself', what='bare urlopen')


@case('K131', 'FAA NASR as a source of points and airways for the zone us (SOG-0153 d): the three CSV sets (FIX, AWY, NAV) of the cycle in force are read and written as the GeoJSON the build reads, the addresses computed, the gaps and unknown points dropped, the limits filled by family; its development run reads through the shared opener, keeps the address that served in a manifest and never leaves the host or https', 'K', static=True,
      rule='SOG-0153 (d) (10 Nov 2026, the user: « FAA : free of use and redistribute »): the zone us had no point and no airway; the NASR (public domain) gives 10 936 points and 17 624 segments for the cycle of 29 Oct (read on the real files: 0.4 s, 4.9 MB of GeoJSON): V (8 575), T, J, Q, colour airways; the route engine refuses a segment with no limits, so the missing ones are filled by the airway’s family (V, T: 0 to 17 999 ft, J, Q: 18 000 to 60 000 ft)')
def k131(c):
    import importlib
    import sys
    sys.path.insert(0, str(c.root / 'tools'))
    N = importlib.import_module('faa_nasr')
    RJ, BS, AF, DS = _mods()
    fix, awy, nav = _nasr_zips()
    g, n_pts, n_seg = N.convert(fix, awy, nav, '2026-10-29')
    props = [f['properties'] for f in g['features']]
    pts = {p['id']: f['geometry']['coordinates'] for p, f in zip(props, g['features']) if p['sog'] == 'point'}
    aw = [p for p in props if p['sog'] == 'airway']
    c.eq((n_pts, n_seg, sorted(pts)), (4, 2, ['ILC', 'MONPI', 'OAL', 'OATSS']), 'the points that an airway names plus the navaids (4), the two good segments: the gap segment and the one with an unknown point are dropped', what='counts')
    c.eq(pts['MONPI'], [-70.5, 40.5], 'positions in GeoJSON order (lon, lat), from FIX_BASE; a VOR from NAV_BASE', what='position')
    c.eq([(a['route'], a['a'], a['b'], a['lower'], a['upper']) for a in aw], [('V12', 'MONPI', 'OATSS', 4000, 17999), ('J80', 'OAL', 'ILC', 18000, 45000)],
         'the minimum en-route altitude is the lower limit, the maximum authorised altitude the upper; a Victor airway with none stops at 17 999 ft', what='limits')
    c.eq(('dir' in aw[0], g['name'], g['issue']), (False, 'faa_nasr', '2026-10-29'), 'no direction invented; the shape of the Irish and Swedish files', what='shape')
    c.eq((N.url('FIX', '2026-10-29'), N.url('AWY', '2026-11-26'), N.current_cycle('<p>Current Subscription effective  <b>October 29, 2026</b></p>'), N.current_cycle('<p>nothing</p>')),
         ('https://nfdc.faa.gov/webContent/28DaySub/extra/29_Oct_2026_FIX_CSV.zip', 'https://nfdc.faa.gov/webContent/28DaySub/extra/26_Nov_2026_AWY_CSV.zip', '2026-10-29', None),
         'the addresses are computed (host, path and date fixed), the cycle in force is read from the subscription page', what='urls')
    bad = []
    for kind, iso in (('FIX; rm', '2026-10-29'), ('FIX', '10/29/2026'), ('../x', '2026-10-29')):
        try:
            N.url(kind, iso)
            bad.append((kind, iso))
        except ValueError:
            pass
    c.eq(bad, [], 'a bad kind or date is refused', what='refused')
    try:
        N.convert(awy, awy, nav, '2026-10-29')
        got = 'accepted'
    except ValueError as e:
        got = 'FIX_BASE' in str(e)
    c.eq(got, True, 'a zip that is not the one expected: said (FIX_BASE.csv absent), nothing written', what='wrong zip')
    c.eq((BS.file_source('geojson/faa_nasr.geojson'), 'nasr' in BS.SOURCES['faa']['args']), ({'zone': 'us', 'source': 'faa'}, True), 'the file is of zone us, source faa; the source asks for the nasr layer', what='mirror')
    _nasr_development_run(c, N, (fix, awy, nav))


@case('K139', 'base/pickup with `build: true` chains the build of the zones whose file it took (SOG-0180: « prendre le fichier lance de lui-même la construction de cette zone »): one gesture, the result carries what was built, a failure of the build is said, a dry run builds nothing', 'K', static=True,
      rule='SOG-0180 (10 Nov 2026, acceptance of SOG-0162: « si on clique sur « mettre à jour », puis « prendre le fichier téléchargé », il se passe quoi ? l’information dit « cliquez sur recalculer ». le bouton n’existe plus »): the verbs side: base/pickup takes `build: true` (with the same `personal` as the box): after the files are taken, base/update (no download) builds those zones only; its answer is `update` in the result (built, failed, excluded, after); a dry run (the plan) never builds')
def k139(c):
    import zipfile
    RJ, BS, AF, DS = _mods()
    built = []

    def put(dl, zip_name, xml_name):
        with zipfile.ZipFile(dl / zip_name, 'w') as z:
            z.writestr(xml_name, '<x/>')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        dl, data = Path(td) / 'Downloads', Path(td) / 'data'
        dl.mkdir()
        data.mkdir()
        put(dl, 'EG_AIP_DS_20261029_XML.zip', 'EG_AIP_DS_FULL_20261029.xml')
        put(dl, 'EG_OBS_DS_AREA1_FULL_20261029_XML.zip', 'EG_OBS_DS_AREA1_FULL_20261029.xml')
        put(dl, 'EG_UAS_FR_DS_AREA1_FULL_20261029_XML.zip', 'EG_UAS_FR_DS_AREA1_FULL_20261029.xml')

        def fake_build(job, a, cx):
            built.append((a['zones'], a['personal']))
            return {'ok': True, 'built': list(a['zones']), 'failed': [], 'cycle': '2026-10-29', 'cycles': {}, 'folders': {}, 'commits': [], 'seconds': 0, 'excluded': [{'source': 'xplane', 'why': 'local-only', 'message': 'xplane : lu sur ce poste seulement'}]}
        ctx = {'data': str(data), 'downloads': lambda: [str(dl)], 'today': datetime.date(2026, 11, 9), 'build': fake_build}
        run = lambda **kw: BS.pickup(RJ.Job('base', 'pickup', {}), BS.check_pickup({'zones': ['gb'], **kw}), ctx)
        c.eq((BS.check_pickup({'zones': ['gb'], 'build': True}), BS.check_pickup({'zones': ['gb'], 'build': 'yes'})), ({'zones': ['gb'], 'dry': True, 'build': True}, None), 'the argument `build` is a boolean, nothing else new', what='check')
        r = run(dry=True, build=True, personal=['nats'])
        c.eq((built, 'update' in r), ([], False), 'a dry run (the plan) builds nothing', what='dry')
        r = run(dry=False, build=True, personal=['nats', 'xplane'])
        c.eq((built, r['update']['built'], r['update']['excluded'][0]['source'], r['ok']), ([(['gb'], ['nats', 'xplane'])], ['gb'], 'xplane', True), 'the files taken, the zone gb built in the same gesture with the box of the page, its answer in `update`, what was set aside said', what='chained')
        c.ok('after' in r['update'], str(sorted(r['update'])), 'and the state of the zone after (base/status) comes with it')
        built.clear()
        r = run(dry=False, build=False, personal=['nats'])
        c.eq((built, 'update' in r), ([], False), 'without `build` nothing changes: the files are in place, nothing is built', what='no build')

        def failing(job, a, cx):
            return {'ok': False, 'reason': 'failed', 'message': 'the build page did not start', 'built': [], 'failed': [{'zone': z, 'error': 'page-error'} for z in a['zones']]}
        (data / 'sia' / 'zones' / 'gb').mkdir(parents=True, exist_ok=True)
        for f in list((data / 'sia' / 'zones' / 'gb').iterdir()):
            f.unlink()
        ctx['build'] = failing
        r = run(dry=False, build=True, personal=['nats'])
        c.eq((r['ok'], r['reason'], r['update']['failed'][0]['error']), (False, 'build-failed', 'page-error'), 'a build that fails is said (build-failed) with its zone and reason: the files stay taken', what='failing')


@case('K153', 'FAA NASR: when the subscription page refuses the launcher (HTTP 403), the cycle is computed from the AIRAC calendar and the data sets are read from nfdc.faa.gov; the launcher never poses as another browser; when nothing answers, the refusal is said with what is kept (SOG-0219)', 'K', static=True,
      rule='SOG-0219 (10 Nov 2026, the launcher\'s console: « [sortant] échec : www.faa.gov/…/NASR_Subscription/ : HTTP 403 » twice): the HTML page of the subscription answers 403 to the launcher, which declares itself as it is (outbound.UA). Not worked around by posing as a browser. The cycle of the NASR follows the 28-day AIRAC calendar: it is computed (the cycle in force, then the previous one) and the three CSV sets are read from their own host, nfdc.faa.gov; if those do not answer either, the message says the page refuses automatic access, which cycles were tried, and that the points and airways already there are kept')
def k153(c):
    import datetime
    import importlib
    import json
    import sys
    import tempfile
    import urllib.error
    from pathlib import Path
    sys.path.insert(0, str(c.root / 'tools'))
    RJ, BS, AF, DS = _mods()
    N = importlib.import_module('faa_nasr')
    AC = importlib.import_module('aero_cycles')
    fix, awy, nav = _nasr_zips()
    cur = AC.airac_start(datetime.date.today())
    prev = AC.airac_start(datetime.date.fromisoformat(cur) - datetime.timedelta(days=1))
    zips = {'FIX': fix, 'AWY': awy, 'NAV': nav}
    kept = AF.get
    asked = []
    refuse = lambda u: (_ for _ in ()).throw(urllib.error.HTTPError(u, 403, 'Forbidden', {}, None))
    try:
        def fake(missing=()):
            def get(url, *a, **k):
                asked.append(url)
                if url == N.PAGE:
                    refuse(url)
                for kind in zips:
                    if url.endswith(f'_{kind}_CSV.zip'):
                        if any(m in url for m in missing):
                            raise urllib.error.HTTPError(url, 404, 'Not Found', {}, None)
                        return zips[kind]
                raise AssertionError(url)
            return get
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            AF.get = fake()
            r = AF.nasr(td)
            urls = [u for u in asked if u != N.PAGE]
            d = datetime.date.fromisoformat(cur)
            c.eq((r['features'] > 0, [u.split('/')[-1] for u in urls], (Path(td) / 'sia' / 'geojson' / 'faa_nasr.geojson').is_file(), json.loads((Path(td) / 'sia' / 'geojson' / 'faa_nasr.geojson').read_text(encoding='utf-8'))['issue']),
                 (True, [f'{d.day:02d}_{N.MONTHS[d.month - 1]}_{d.year}_{k}_CSV.zip' for k in ('FIX', 'AWY', 'NAV')], True, cur),
                 'the page answers 403: the cycle in force is computed from the AIRAC calendar and the three sets are read from nfdc.faa.gov (the file is written, its issue is that cycle)', what='fallback')
            asked.clear()
            d2 = datetime.date.fromisoformat(prev)
            AF.get = fake(missing=(f'{datetime.date.fromisoformat(cur).day:02d}_{N.MONTHS[datetime.date.fromisoformat(cur).month - 1]}_{datetime.date.fromisoformat(cur).year}',))
            r = AF.nasr(td)
            c.eq(json.loads((Path(td) / 'sia' / 'geojson' / 'faa_nasr.geojson').read_text(encoding='utf-8'))['issue'], prev, 'the cycle in force not published yet (404): the previous one is read', what='previous')
            AF.get = lambda url, *a, **k: refuse(url)
            try:
                AF.nasr(td)
                said = ''
            except ValueError as e:
                said = str(e)
            c.ok('refuse l’accès automatique' in said and 'nfdc.faa.gov' in said and cur in said and 'gardés' in said and '403' in said and 'Choisir le fichier' in said, said,
                 'nothing answers: the page refuses automatic access, the host and the cycles tried are named, what is kept is said, and the repli too (the three sets downloaded in a browser, then « Choisir le fichier… »)')
            (Path(td) / 'local' / 'upload').mkdir(parents=True)
            put = lambda k: (Path(td) / 'local' / 'upload' / f'{d.day:02d}_{N.MONTHS[d.month - 1]}_{d.year}_{k}_CSV.zip').write_bytes(zips[k])
            put('FIX')                                           # the user chose the sets by hand, one by one (K146 recognises them and puts them under the FAA's own name)
            try:
                AF.nasr(td)
                said = ''
            except ValueError as e:
                said = str(e)
            c.ok('déjà déposés' in said and 'FIX' in said.split('déjà déposés')[1] and 'il manque AWY, NAV' in said, said[-200:], 'one set deposited: the message says which are there and which are missing (the screen asks for the rest)')
            put('AWY')
            put('NAV')
            r = AF.nasr(td)
            c.eq((r['features'] > 0, json.loads((Path(td) / 'sia' / 'geojson' / 'faa_nasr.geojson').read_text(encoding='utf-8'))['issue']), (True, cur), 'with the three sets deposited by hand the layer is built from them when the FAA refuses', what='deposited')
    finally:
        AF.get = kept
    ob = importlib.import_module('outbound')
    c.ok(ob.UA and 'Mozilla' not in ob.UA and 'Chrome' not in ob.UA, ob.UA, 'the launcher keeps declaring itself as it is: it never poses as a browser to get past a refusal')


@case('K158', 'base/status says per zone whether the sources the launcher can download are already there for the cycle in force: `download { done, cycle, at, sources: { id: { present, at } } }` (SOG-0180), read only', 'K', static=True,
      rule='SOG-0180 (Réglages, 10 Nov 2026): « sources du cycle déjà présentes » had no field: base/status gave state and reasons only, base/fetch dated its sources only for sia, nats and enaire. Per zone: `download` lists the downloadable sources of the zone (not the hand-dropped, not the local-only; ENAIRE only with its personal box; openAIP not counted when it has no export of the country), whether a file is there and when, `done` = each has a file written since the start of the cycle in force, `at` = the oldest of the last file dates, `cycle` = the cycle in force; no network, nothing written')
def k158(c):
    RJ, BS, AF, DS = _mods()
    ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
    status, check_s = RJ.REGISTRY[('base', 'status')]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        (data / 'sia' / 'openaip').mkdir(parents=True)
        (data / 'sia' / 'geojson').mkdir(parents=True)
        stamp = lambda p, iso: os.utime(p, (datetime.datetime.fromisoformat(iso).timestamp(),) * 2)
        put = lambda rel, iso: ((data / 'sia' / rel).write_text('{}', encoding='utf-8'), stamp(data / 'sia' / rel, iso))
        (data / 'sia' / 'zones' / 'de').mkdir(parents=True)
        put('openaip/de_asp.geojson', '2026-11-01T10:00:00+00:00')              # de: fetched since the cycle began (29 Oct)
        put('zones/de/dfs_ed_procedures.xml', '2026-11-02T10:00:00+00:00')       # de: and the DFS file, a day later
        put('openaip/no_asp.geojson', '2026-10-10T10:00:00+00:00')              # no: fetched, but for the previous cycle
        put('geojson/faa_sua.geojson', '2026-11-05T08:30:00+00:00')              # us: the FAA layers, not the class layer yet
        ctx = {'data': str(data), 'downloads': lambda: [], 'today': datetime.date(2026, 11, 9), 'cache': str(Path(td) / 'cache')}
        run = lambda **a: status(RJ.Job('base', 'status', {}), check_s(a), ctx)
        z = run(zones=['de', 'no', 'it', 'us', 'cyn'])['zones']
        d = {k: v['download'] for k, v in z.items()}
        c.eq((d['de']['done'], d['de']['cycle'], d['de']['at'], sorted(d['de']['sources'])), (True, '2026-10-29', '2026-11-01T10:00:00Z', ['dfs', 'openaip']),
             'de: its two downloadable sources (openAIP, DFS) are there, written since the start of the cycle in force: done; `at` is the OLDEST of their dates', what='done')
        c.eq((d['no']['done'], d['no']['sources']['openaip']['present'], d['no']['at']), (False, True, '2026-10-10T10:00:00Z'), 'no: a file is there but older than the cycle: present, not done', what='old')
        c.eq((d['it']['done'], d['it']['at'], d['it']['sources']['openaip']), (False, None, {'present': False, 'at': None}), 'it: nothing downloaded: not present, no date', what='none')
        c.eq((d['us']['done'], {k: v['present'] for k, v in d['us']['sources'].items()}, d['us']['at']), (False, {'openaip': False, 'faa': True, 'faaclass': False}, '2026-11-05T08:30:00Z'),
             'us: faa is there, faaclass is not: not done; the oldest date is the only one', what='us')
        c.eq((d['cyn']['done'], d['cyn']['sources']), (False, {}), 'a zone without country code has no openAIP export to wait for: nothing downloadable, not done', what='no code')
        BS.absent_save(ctx, '2026-10-29', {f'it_{k}' for k in ('asp', 'apt', 'nav', 'rpp')})
        z2 = run(zones=['it'])['zones']['it']['download']
        c.eq((z2['done'], z2['sources']), (False, {}), 'openAIP has no export of it for this cycle (the launcher knows it): it is not waited for', what='absent')
        c.ok(not [x for x in (data / 'sia').rglob('*') if x.is_file() and x.name not in ('de_asp.geojson', 'no_asp.geojson', 'faa_sua.geojson', 'dfs_ed_procedures.xml')], 'written', 'read only: nothing was written')


@case('K159', 'A refused download never stops the rest: base/update with one source answering 403 (the FAA) downloads the other zones, builds the zones whose sources are there, and says the failed zone with its reason (SOG-0219 / SOG-0180)', 'K', static=True,
      rule='SOG-0219 (10 Nov 2026, the user: « NASR subscriptions : 403 … ça bloque la mise à jour qui s\'arrête dessus »): « Mettre à jour » stopped on the 403 of the FAA and the other zones were neither downloaded nor rebuilt. A download that fails is a failure of ITS zone and source: base/fetch keeps going with the others (`failed: [{ zone, source, error: http, status: 403 }]`, `reason: partial`), base/update then reads the state and builds what it can; the failed zone is said in the result')
def k159(c):
    RJ, BS, AF, DS = _mods()
    update, check_u = RJ.REGISTRY[('base', 'update')]
    geo = json.dumps({'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [10, 51]}, 'properties': {'_id': 'a', 'name': 'X', 'country': 'DE'}}]}).encode()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = _repo(DS, td, {})
        ctx = _ctx(DS, data)
        asked = []
        ctx['build'] = lambda job, a, cx: (asked.append(list(a['zones'])), {'ok': True, 'built': [z for z in a['zones'] if z != 'us'], 'failed': [{'zone': 'us', 'error': 'no-input'}]})[1]
        net = _Net(AF, {'de_asp': geo, 'de_apt': geo, 'de_': ('http', 404), 'NASR_Subscription': ('http', 403), 'nfdc.faa.gov': ('http', 403), 'FeatureServer': ('http', 403), 'us_': ('http', 404)})
        with net:
            res = update(RJ.Job('base', 'update', {}), check_u({'zones': ['de', 'us'], 'personal': []}), ctx)
        f = res['fetched']
        c.eq((f['ok'], f['fetched'], sorted((x['zone'], x['source'], x['error'], x.get('status')) for x in f['failed'] if x['zone'] == 'us')), (False, ['de'], [('us', 'faa', 'http', 403), ('us', 'faaclass', 'http', 403)]),
             'the FAA answers 403: its zone is a failure with its source and its status; the other zone (de) was downloaded all the same', what='fetch')
        c.eq((len(asked), sorted(asked[0]) if asked else None, res['built'], [x['zone'] for x in res['failed']]), (1, ['de', 'us'], ['de'], ['us']),
             'then the update went on: the state was read and the zones to build were built (de built; us, whose sources are not there, said in `failed`), it did not stop on the 403', what='built')
        c.ok((data / 'sia' / 'openaip' / 'de_asp.geojson').is_file(), 'de_asp', 'and the files of the zone that answered are on the workstation')


@case('K160', 'base/status says `personal-undeclared` { source } for a zone built with a personal-licence source that the box no longer declares, before `inputs-changed`, not buildable; declared again, the zone is up to date (SOG-0226)', 'K', static=True,
      rule='SOG-0226 (Réglages, 10 Nov 2026): zone_states([se], personal=[]) answered « inputs-changed : zones/se/lfv_se_enr_20261029.geojson » for a zone built with lfv when the box no longer declares it; the screen could not tell « personal source » from a file name. A dedicated code `personal-undeclared { source }` (the build carries a source of PERSONAL_CYCLED, `personal` does not declare it), placed before inputs-changed (its own files are no longer counted as changed inputs), NOT buildable (a build without the declaration would drop the source: the user declares it first)')
def k160(c):
    RJ, BS, AF, DS = _mods()
    BA = types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__)
    ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
    status, check_s = RJ.REGISTRY[('base', 'status')]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        (data / 'sia' / 'zones' / 'gb').mkdir(parents=True)
        (data / 'sia' / 'zones' / 'gb' / 'EG_AIP_DS_FULL_20261029.xml').write_text('<x/>', encoding='utf-8')
        d = data / 'sia' / 'base' / 'gb' / '2026-10-29'
        d.mkdir(parents=True)
        parser = ST.parser_version()
        (d / 'meta.json').write_text(json.dumps({'schema': 2, 'zone': 'gb', 'cycle': '2026-10-29', 'kind': 'meta', 'parserVersion': parser, 'data': {}}), encoding='utf-8')
        for k in BA.KINDS:
            if k != 'meta':
                (d / f'{k}.json').write_text('{}', encoding='utf-8')
        ST.write_record(data, 'gb', cycle='2026-10-29', builtAt='2026-10-30T10:00:00Z', parserVersion=parser, personal=['nats'], inputs=ST.signature(ST.inputs_of(str(data), 'gb', {'nats'})))
        ctx = {'data': str(data), 'downloads': lambda: [], 'today': datetime.date(2026, 11, 9)}
        run = lambda **a: status(RJ.Job('base', 'status', {}), check_s(a), ctx)['zones']['gb']
        z = run(zones=['gb'], personal=[])
        c.eq(([x['code'] for x in z['reasons']], z['reasons'][0], z['state'], z['buildable']), (['personal-undeclared'], {'code': 'personal-undeclared', 'source': 'nats'}, 'stale', False),
             'built with NATS, the box does not declare it any more: one reason, with the source, no « inputs-changed » for its own file, stale but not buildable', what='undeclared')
        z = run(zones=['gb'], personal=['nats'])
        c.eq((z['state'], z['reasons']), ('up-to-date', []), 'declared again: up to date', what='declared')
        (data / 'sia' / 'zones' / 'gb' / 'EG_OBS_DS_FULL_20261029.xml').write_text('<y/>', encoding='utf-8')
        z = run(zones=['gb'], personal=[])
        c.eq([x['code'] for x in z['reasons']][0], 'personal-undeclared', 'the code comes before the others (inputs-changed): it is the one the screen says first', what='order')


@case('K162', 'UK Mil AIP: when the server cuts the TLS connection of the launcher, the message says so (before any HTTP request: not the agent) and gives the repli; a PDF chosen by hand is taken (SOG-0234)', 'K', static=True,
      rule='SOG-0234 (10 Nov 2026, the console: « [sortant] échec : www.aidu.mod.uk/aip/pdf/enr/ENR-5-2.pdf : URLError (SSLEOFError) » twice): an SSL EOF is the end of the TLS handshake, before any HTTP request: the user agent plays no part, and the rule stands (no browser posed, no certificate check lowered). The layer says so, gives the direct address and the repli: the PDF downloaded in a browser and chosen by hand (« Choisir le fichier… », recognised under its own name `ENR-5-2.pdf`), which the layer then reads')
def k162(c):
    import ssl
    import sys
    import tempfile
    import urllib.error
    from pathlib import Path
    sys.path.insert(0, str(c.root / 'tools'))
    RJ, BS, AF, DS = _mods()
    kept = AF.get
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            def cut(url, *a, **k):
                raise urllib.error.URLError(ssl.SSLEOFError(8, 'EOF occurred in violation of protocol'))
            AF.get = cut
            out, errs = AF.ukmil(td)
            c.ok(out == [] and len(errs) == 1 and 'poignée de main TLS' in errs[0] and 'avant toute requête HTTP' in errs[0] and 'www.aidu.mod.uk' in errs[0] and 'Choisir le fichier' in errs[0], str(errs), 'the cut TLS connection: said as such, with the direct address and the repli')
            (Path(td) / 'local' / 'upload').mkdir(parents=True)
            (Path(td) / 'local' / 'upload' / 'ENR-5-2.pdf').write_bytes(b'%PDF-1.4 not an AIP')
            out, errs = AF.ukmil(td)
            c.ok(any(o['name'] == 'ukmil_ENR-5-2.pdf' for o in out) and (Path(td) / 'sia' / 'zones' / 'gb' / 'ukmil_ENR-5-2.pdf').is_file(), str(out) + str(errs), 'the PDF chosen by hand is taken when the connection fails (kept beside the others; an unreadable layout is said, not hidden)')
    finally:
        AF.get = kept
    ob = importlib.import_module('outbound') if 'importlib' in globals() else __import__('outbound')
    c.ok('Mozilla' not in ob.UA, ob.UA, 'and the launcher still declares itself as it is')


@case('K165', 'aero_fetch: a mute host no longer holds the one job slot — the connection (TCP and TLS) is given 15 s, the time for a request (reading) is unchanged', 'K', static=True,
      rule='Lot of 11 Nov 2026, challenge a of AeroDB (granted by the ergonomics session): every request of aero_fetch had a single time of 120 s for everything, so a host that does not answer the connection (a firewall that drops) held the only job slot for two minutes per request (the NASR path alone about six minutes). The connection now has its own 15 s (CONNECT_TIMEOUT, TCP and TLS handshake); once connected, the socket gets the time of a request (TIMEOUT) again: a slow server that answers is not cut')
def k165(c):
    import socket
    import threading
    import time
    RJ, B, AF, DS = _mods()
    seen = []
    real = socket.create_connection

    def spy(addr, timeout=socket._GLOBAL_DEFAULT_TIMEOUT, *a, **k):
        seen.append(timeout)
        return real(addr, timeout, *a, **k)

    srv = socket.socket()
    srv.bind(('127.0.0.1', 0))
    srv.listen(5)
    port = srv.getsockname()[1]
    held = []

    def serve():
        while True:
            try:
                conn, _ = srv.accept()
            except OSError:
                return
            held.append(conn)                 # accepts, never answers : a server that is connected but mute

    threading.Thread(target=serve, daemon=True).start()
    AF._OPENERS.clear()
    kept = AF.TIMEOUT
    socket.create_connection = spy
    try:
        c.eq(getattr(AF, 'CONNECT_TIMEOUT', None), 15, 'a connection time of 15 s', what='constant')
        AF.TIMEOUT = 2
        t0 = time.time()
        try:
            AF.get(f'http://127.0.0.1:{port}/x')
            err = 'no error'
        except OSError as e:
            err = 'OSError'
        took = time.time() - t0
        c.eq((err, 1.5 <= took < 6), ('OSError', True), f'a server that is connected but never answers is read for the time of a request (TIMEOUT, here 2 s: {took:.1f} s), not cut at the connection time', what='read time')
        c.eq(seen[:1], [min(15, 2)], 'the TCP connection is asked with the smaller of the two times (here TIMEOUT 2 s)', what='tcp timeout small')
        AF.TIMEOUT = 120
        # the connection asked for the connection time, and the socket then gets the time of a request
        import urllib.request

        def one(url):
            seen.clear()
            AF._OPENERS.clear()
            try:
                AF._open(urllib.request.Request(url), AF.TIMEOUT, ())
            except OSError:
                pass
            return seen[:1]
        socket.create_connection = lambda addr, timeout=None, *a, **k: (seen.append(timeout), (_ for _ in ()).throw(OSError('refused')))[1]
        c.eq((one(f'http://127.0.0.1:{port}/'), one('https://127.0.0.1:9/')), ([15], [15]), 'a request of 120 s asks its connection (http and https) for 15 s', what='tcp timeout')
    finally:
        socket.create_connection = real
        AF.TIMEOUT = kept
        AF._OPENERS.clear()
        srv.close()
        for k in held:
            k.close()


@case('K166', 'A file chosen by hand and read for want of network is DATED in the result line (« déposé le … »): a stale deposit is never taken for a reading of the day (NASR, UK Mil AIP)', 'K', static=True,
      rule='Lot of 11 Nov 2026, challenge c of AeroDB (granted for its first half by the ergonomics session; no clean-up of data/local/upload/: the user decided): when the network fails the layer reads the files the user put in data/local/upload/ whatever their age, and said nothing of it: an old NASR could be read as the one of the day. The result of the source now carries `deposited` (the date of the file, AAAA-MM-JJ) and the job log says « fichier déposé à la main le … (le réseau n’a pas répondu) »; a reading that reached the network carries no date')
def k166(c):
    import datetime
    import os
    import ssl
    import sys
    import tempfile
    import urllib.error
    from pathlib import Path
    sys.path.insert(0, str(c.root / 'tools'))
    RJ, BS, AF, DS = _mods()
    import faa_nasr as N
    kept, kept_convert = AF.get, N.convert
    when = datetime.datetime(2026, 10, 2, 12, 0).timestamp()
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            def cut(url, *a, **k):
                raise urllib.error.URLError(ssl.SSLEOFError(8, 'EOF'))
            AF.get = cut
            up = Path(td) / 'local' / 'upload'
            up.mkdir(parents=True)
            (up / 'ENR-5-2.pdf').write_bytes(b'%PDF-1.4 not an AIP')
            os.utime(up / 'ENR-5-2.pdf', (when, when))
            out, errs = AF.ukmil(td)
            c.eq([o.get('deposited') for o in out if o['name'] == 'ukmil_ENR-5-2.pdf'], ['2026-10-02'], 'UK Mil: the PDF read from data/local/upload/ for want of network carries the date of the file', what='ukmil')
            entry, files, errors, mods, cancelled = BS._fetch_source(RJ.Job('base', 'fetch', {}), td, 'gb', 'ukmil', absent=[], known=set())
            c.eq(entry.get('deposited'), '2026-10-02', 'and so does the line of the source in the result of base/fetch (the page says « déposé le … »)', what='entry')
            # the NASR: three sets deposited by hand, the FAA refusing
            iso = '2026-10-29'
            for k in N.KINDS:
                p = up / os.path.basename(N.url(k, iso))
                p.write_bytes(b'PK')
                os.utime(p, (when + 86400, when + 86400))
            N.convert = lambda *a, **k: ({'type': 'FeatureCollection', 'features': []}, 1, 1)
            AF.get = lambda url, *a, **k: (_ for _ in ()).throw(urllib.error.HTTPError(url, 403, 'Forbidden', {}, None))
            r = AF.nasr(td)
            c.eq((r.get('deposited'), r['features']), ('2026-10-03', 2), 'NASR: the layer read from the sets deposited by hand carries their date (the oldest of the three files)', what='nasr')
            # a reading that reached the network carries no date
            AF.get = lambda url, *a, **k: b'%PDF-1.4 not an AIP'
            out, errs = AF.ukmil(td)
            c.ok(all('deposited' not in o for o in out), str(out), 'a reading that reached the network carries no deposit date')
    finally:
        AF.get = kept
        N.convert = kept_convert


@case('K174', 'Portugal (NAV Portugal eAIP, family F1): the edition read in the title of ENR 4.4, the points of ENR 4.4 and the legs of ENR 3.x read from real page extracts, the file written under its date, the previous edition removed, the same edition not read again; wired as a personal-licence source (SOG-0240)', 'K', static=True,
      rule='SOG-0240, step 2 of the F1 family (the ergonomics session, 11 Nov 2026): NAV Portugal publishes its AIP as an Annex 15 eAIP at a fixed address (…/eAIP_Current/…/LP-ENR-4.4-en-PT.html); the pages were opened and extracts kept as fixtures (frame/aerodb/test/fixtures/eaip_pt/, address and date in their header). tools/eaip_annexe15.py reads the Table-row-type tables: ENR 4.4 (name-code, coordinates on two lines, routes, remarks; a row without readable coordinates is not a point), ENR 3.x (route designator row, one row per point, the leg row with track, distance and limits in two stacked lines). The edition is the « valid from » date of the title; the launcher reads ENR 4.4 first and nothing else when the edition is already there; only the profile’s host and base are asked. Same regime as Sweden: personal-licence source (the tick), the zone published in the user’s data repository; the licence line says what NAV Portugal states (reproduction and redistribution by prior agreement, GEN 0.1)')
def k174(c):
    import json
    import os
    import tempfile
    from pathlib import Path
    RJ, BS, AF, DS = _mods()
    import aero_cycles as C
    import eaip_annexe15 as E
    fx = ROOT / 'frame' / 'aerodb' / 'test' / 'fixtures' / 'eaip_pt'
    p44 = (fx / 'LP-ENR-4.4-extract.html').read_text(encoding='utf-8')
    p33 = (fx / 'LP-ENR-3.3-extract.html').read_text(encoding='utf-8')
    prof = E.PROFILES['pt']
    c.eq((E.issue_of_title(p44), E.issue_of_title(p33), E.issue_of_title('<title>AIP x valid from 31 FEB 2026</title>'), E.issue_of_title('<p>nothing</p>')), ('2026-10-01', '2026-10-01', None, None),
         'the edition is the « valid from » date of the page title; an impossible date or no title: none', what='issue')
    pts = E.parse_points(p44)
    c.eq([(p['id'], p['lat'], p['lon']) for p in pts], [('ABALO', 32.331111, -18.130278), ('ABLEG', 40.722778, -8.431111), ('ABONU', 38.5975, -28.007222)],
         'ENR 4.4: the three points (coordinates on two lines, three layouts of the same row), the row without readable coordinates is not one', what='points')
    c.ok('FIR BDRY' in pts[0]['remarks'] and pts[2]['remarks'].startswith('NIL'), str([p['remarks'] for p in pts]), 'their remarks are kept')
    segs = E.parse_routes(p33)
    c.eq([(s['route'], s['a']['id'], s['b']['id'], s['lower'], s['upper'], s['nm'], s['trk']) for s in segs], [('A44', 'ROSAL', 'ALAGU', 10500, 19500, 24.7, 281), ('A44', 'ALAGU', 'ODPAK', 10500, 19500, 15.0, 281)],
         'ENR 3.3: the route A44, two legs between its three points, FL 105 to FL 195 in feet, distance and track', what='legs')
    g, n, m = E.convert_tables(prof, p44, [p33], '2026-10-01')
    c.eq((n, m, g['issue'], g['name'], sorted(f['properties']['id'] for f in g['features'] if f['properties']['sog'] == 'point')), (6, 2, '2026-10-01', 'navpt_pt_enr', ['ABALO', 'ABLEG', 'ABONU', 'ALAGU', 'ODPAK', 'ROSAL']),
         'the GeoJSON: the three points of ENR 4.4 and the three the route names and ENR 4.4 does not list, two legs', what='geojson')
    json.dumps(g, allow_nan=False)
    for page, what in (('<p>nothing</p>', 'ENR 4.4'),):
        try:
            E.convert_tables(prof, page, [p33], '2026-10-01')
            got = 'read'
        except ValueError as e:
            got = str(e)
        c.ok('ENR 4.4' in got, got, 'a page that gives no point is refused, said (a layout changed), never an empty file')
    try:
        E.convert_tables(prof, p44, ['<p>nothing</p>'], '2026-10-01')
        got = 'read'
    except ValueError as e:
        got = str(e)
    c.ok('ENR 3' in got, got, 'an ENR 3 that gives no leg is refused too (a NIL section is the business of a State whose profile says so)')
    c.eq([E.page_url(prof, 'LP-ENR-4.4-en-PT.html')[:30]] + [bool(E.out_re(prof).fullmatch(x)) for x in ('navpt_pt_enr_20261001.geojson', 'navpt_pt_enr_2026100.geojson', 'x/navpt_pt_enr_20261001.geojson')], ['https://ais.nav.pt/wp-content/', True, False, False],
         'only the profile’s pages are asked, only its file names are removed', what='names')
    try:
        E.page_url(prof, '../x.html')
        got = 'asked'
    except ValueError:
        got = 'refused'
    c.eq(got, 'refused', 'a page name that the profile does not hold is refused', what='refused page')
    # the launcher: ENR 4.4 first (the edition), the routes, the file under its date, the previous edition removed, the same edition not read again
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        folder = data / 'sia' / 'zones' / 'pt'
        folder.mkdir(parents=True)
        (folder / 'navpt_pt_enr_20260903.geojson').write_text('{}', encoding='utf-8')
        (folder / 'notes.txt').write_text('keep', encoding='utf-8')
        net = _Net(AF, {'LP-ENR-4.4-en-PT.html': p44.encode(), 'LP-ENR-3.1-en-PT.html': b'<title>x valid from 01 OCT 2026</title><p>NIL</p>', 'LP-ENR-3.3-en-PT.html': p33.encode()})
        with net:
            out, err = AF.navpt(str(data))
        c.eq((err, [(f['name'], f['features'], f['edition'], f['unchanged']) for f in out]), ([], [('navpt_pt_enr_20261001.geojson', 8, '2026-10-01', False)]), 'written: eight features, the edition', what='written')
        c.eq(sorted(os.listdir(folder)), ['navpt_pt_enr_20261001.geojson', 'notes.txt'], 'the previous edition is removed, another file kept', what='folder')
        c.ok(all(u.startswith('https://ais.nav.pt/') for u, _ in net.calls) and len(net.calls) == 3, str(net.calls), 'only ais.nav.pt is asked: ENR 4.4, 3.1, 3.3')
        with _Net(AF, {'LP-ENR-4.4-en-PT.html': p44.encode()}) as net2:
            out2, err2 = AF.navpt(str(data))
        c.eq((err2, [f['unchanged'] for f in out2], len(net2.calls)), ([], [True], 1), 'the same edition again: unchanged, only ENR 4.4 is read', what='unchanged')
        with _Net(AF, {'LP-ENR-4.4-en-PT.html': ('http', 403)}) as net3:
            out3, err3 = AF.navpt(str(data))
        c.ok(out3 == [] and err3 and 'NAV Portugal' in err3[0], str(err3), 'a host that refuses: a failure said with its name, nothing written, nothing worked round')
    # the wiring: cycle of the file, personal licence, zone, the same lists everywhere
    c.eq((C.cycled('zones/pt/navpt_pt_enr_20261001.geojson'), C.CYCLED.get('navpt'), 'navpt' in C.PERSONAL_CYCLED), (('navpt', '2026-10-01'), 'pt', True), 'the date of the file is its cycle (AIRAC), the source is personal-licence', what='cycle')
    z = (ROOT / 'shared' / 'aero_zones.js').read_text(encoding='utf-8')
    c.ok("navpt: {" in z and "pt: ['navpt']" in z and "provider: 'navpt'" in z and "personal: 'licence'" in z[z.index('navpt: {'):z.index('navpt: {') + 1800], 'aero_zones.js', 'the catalogue of the page holds the source, its zone and its personal licence (K52 compares the launcher’s mirror)')
    cat = (ROOT / 'frame' / 'aerodb' / 'catalogue.js').read_text(encoding='utf-8')
    c.ok("id: 'navpt'" in cat and 'NAV Portugal' in cat and 'GEN 0.1' in cat, 'catalogue.js', 'Sources and licences: the line of NAV Portugal says what the publisher states')


def _iso_image(tree, label='EAIP_PORTUGAL'):
    """Une image ISO 9660 NIVEAU 1 fabriquée (noms 8.3 en majuscules, un secteur par dossier) pour les essais : tree = { nom: octets | { sous-dossier } }. Jamais un fichier de l'utilisateur."""
    import struct
    SEC = 2048
    dirs, files = [], []

    def collect(t, path):
        dirs.append((path, t))
        for n, v in sorted(t.items()):
            if isinstance(v, dict):
                collect(v, path + (n,))
            else:
                files.append((path + (n,), v))
    collect(tree, ())
    dext = {p: 18 + i for i, (p, _) in enumerate(dirs)}
    nxt, fext = 18 + len(dirs), {}
    for p, v in files:
        fext[p] = nxt
        nxt += max(1, -(-len(v) // SEC))

    def rec(name, ext, size, isdir):
        nb = name if isinstance(name, bytes) else name.encode('ascii')
        n = 33 + len(nb) + (1 if len(nb) % 2 == 0 else 0)
        return (bytes([n, 0]) + struct.pack('<I', ext) + struct.pack('>I', ext) + struct.pack('<I', size) + struct.pack('>I', size) + bytes(7) + bytes([2 if isdir else 0, 0, 0])
                + struct.pack('<H', 1) + struct.pack('>H', 1) + bytes([len(nb)]) + nb + b'\x00' * (n - 33 - len(nb)))
    img = bytearray(nxt * SEC)
    root = rec(b'\x00', dext[()], SEC, True)
    pvd = bytearray(SEC)
    pvd[0:7] = b'\x01CD001\x01'
    pvd[40:72] = label.encode().ljust(32)
    pvd[80:88] = struct.pack('<I', nxt) + struct.pack('>I', nxt)
    pvd[156:156 + len(root)] = root
    img[16 * SEC:17 * SEC] = pvd
    img[17 * SEC:17 * SEC + 7] = b'\xffCD001\x01'
    for p, t in dirs:
        parent = p[:-1] if p else ()
        data = rec(b'\x00', dext[p], SEC, True) + rec(b'\x01', dext[parent], SEC, True)
        for n, v in sorted(t.items()):
            if isinstance(v, dict):
                data += rec(n + '', dext[p + (n,)], SEC, True)
            else:
                data += rec(n + ';1', fext[p + (n,)], len(v), False)
        img[dext[p] * SEC:dext[p] * SEC + len(data)] = data
    for p, v in files:
        img[fext[p] * SEC:fext[p] * SEC + len(v)] = v
    return bytes(img)


@case('K176', 'An eAIP taken by hand is read by its CONTENT: a zip carrying an ISO (any Windows name), the ISO alone, a zip of the folder or the extracted folder; the ISO is read in pure Python (ISO 9660 level 1, 8.3 names, pages found by their title); every refusal says why (SOG-0244)', 'K', static=True,
      rule='SOG-0244 (the user, 11 Nov: « je télécharge l\'AIP (une iso) du portugal… ça ne marche pas, et je ne peux pas savoir ce qui ne va pas, ni passer le fichier que je viens de télécharger… sais-tu lire les ISOs ? »): the file of NAV Portugal is a zip with ONE member, an ISO 9660 level 1 image (names cut to 8.3 : LP_ENR31.HTM) of the site; tools/iso9660.py reads it in pure Python, read-only and bounded; tools/eaip_annexe15.py finds the pages by the title (« AIP for PORTUGAL … (section ENR-4.4) valid from … ») in a zip carrying an ISO, an ISO, a zip carrying the folder, the folder; « Choisir le fichier… » recognises these by content (source navpt, name navpt_eaip.zip / navpt_eaip.iso) and a refusal says why (« ISO illisible : … », « aucune page de « AIP for PORTUGAL » »); « Mettre à jour » takes the file in the launcher\'s folders (the latest edition IN FORCE, else the nearest to come, said) before the site. The ISO here is built by the case, the pages are reduced extracts: never a file of the user')
def k176(c):
    import io
    import json
    import os
    import sys
    import tempfile
    import zipfile
    from pathlib import Path
    sys.path.insert(0, str(c.root / 'tools'))
    import importlib
    ISO = importlib.import_module('iso9660')
    E = importlib.import_module('eaip_annexe15')
    BU = importlib.import_module('base_upload')
    RJ, BS, AF, DS = _mods()
    fx = c.root / 'frame' / 'aerodb' / 'test' / 'fixtures' / 'eaip_pt'
    p44 = (fx / 'LP-ENR-4.4-extract.html').read_text(encoding='utf-8')
    p33 = (fx / 'LP-ENR-3.3-extract.html').read_text(encoding='utf-8')
    edition = lambda t, d: t.replace('valid from 01 OCT 2026', f'valid from {d}')
    p31 = p33.replace('section ENR-3.3', 'section ENR-3.1')
    other = '<html><head><title>AIP for GERMANY (section ENR-4.4)valid from 01 OCT 2026</title></head><body></body></html>'
    pages = lambda d: {'LP_ENR31.HTM': edition(p44, d).encode(), 'LP_ENR22.HTM': edition(p31, d).encode(), 'LP_ENR24.HTM': edition(p33, d).encode(), 'LP_ENR32.HTM': other.encode()}
    tree = lambda d: {'EAIP': {'HTML': {'EAIP': pages(d)}}, 'INDEX.HTM': b'<html/>'}
    # 1. the reader of images
    img = _iso_image(tree('15 JAN 2020'))
    iso = ISO.Iso(io.BytesIO(img))
    walk = iso.walk()
    c.eq((iso.label, iso.joliet, sorted(walk)[:3], len(walk)), ('EAIP_PORTUGAL', False, ['EAIP/HTML/EAIP/LP_ENR22.HTM', 'EAIP/HTML/EAIP/LP_ENR24.HTM', 'EAIP/HTML/EAIP/LP_ENR31.HTM'], 5), 'the image is read in pure Python: its label, level-1 names (the « ;1 » dropped), its five files', what='walk')
    c.eq(iso.read(walk['EAIP/HTML/EAIP/LP_ENR31.HTM'])[:6], b'<!-- E', 'and a file of it', what='read')

    def refused(fn, *a):
        try:
            fn(*a)
            return 'read'
        except ValueError as e:                     # ISO.IsoError is a ValueError
            return str(e)
    c.eq([refused(ISO.Iso, io.BytesIO(b'x' * 70000)), refused(lambda: ISO.Iso(io.BytesIO(img[:20 * 2048])).walk())], ['pas une image ISO 9660 (signature CD001 absente)', 'extent hors de l’image'], 'garbage and a cut image are refused, said', what='refused iso')
    old = ISO.MAX_ENTRIES
    ISO.MAX_ENTRIES = 3
    try:
        c.eq(refused(ISO.Iso(io.BytesIO(img)).walk), 'trop d’entrées dans l’image', 'too many entries: refused (bounded)', what='bounded')
    finally:
        ISO.MAX_ENTRIES = old
    # 2. the four forms, the same pages found by their TITLE (the names are mangled, the decoy page of another AIP is ignored)
    prof = E.PROFILES['pt']
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        td = Path(td)
        (td / 'a.iso').write_bytes(img)
        with zipfile.ZipFile(td / 'AIP ISO (1).zip', 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('EAIP_PORTUGAL.ISO', img)
        with zipfile.ZipFile(td / 'dossier.zip', 'w') as z:
            for n, b in pages('15 JAN 2020').items():
                z.writestr(f'AIP/eAIP/html/eAIP/{n}', b)
        folder = td / 'aip portugal 2611'
        (folder / 'eAIP' / 'html' / 'eAIP').mkdir(parents=True)
        for n, b in pages('15 JAN 2020').items():
            (folder / 'eAIP' / 'html' / 'eAIP' / n.replace('LP_ENR31.HTM', 'LP-ENR-4.4-en-PT.html')).write_bytes(b)
        got = {}
        for what, p in (('iso', td / 'a.iso'), ('zip+iso', td / 'AIP ISO (1).zip'), ('zip+folder', td / 'dossier.zip'), ('folder', folder)):
            a, b, issue = E.read_package(prof, str(p))
            g, n, m = E.convert_tables(prof, a, b, issue)
            got[what] = (issue, n, m)
        c.eq(got, {k: ('2020-01-15', 6, 4) for k in ('iso', 'zip+iso', 'zip+folder', 'folder')}, 'an ISO, a zip carrying an ISO (any name), a zip carrying the folder, the extracted folder: the same edition, six points, four legs (the route of the extract is in both ENR 3 pages)', what='forms')
        # 3. every refusal says why
        (td / 'junk.bin').write_bytes(b'x' * 100)
        with zipfile.ZipFile(td / 'de.zip', 'w') as z:
            z.writestr('X.ISO', _iso_image({'EAIP': {'HTML': {'EAIP': {'LP_ENR31.HTM': other.encode()}}}}))
        with zipfile.ZipFile(td / 'two.zip', 'w') as z:
            z.writestr('A.ISO', img)
            z.writestr('B.ISO', img)
        (td / 'cut.iso').write_bytes(img[:22 * 2048])
        why = {n: refused(E.read_package, prof, str(td / n)) for n in ('junk.bin', 'de.zip', 'two.zip', 'cut.iso')}
        c.ok(why['junk.bin'] == 'ni zip, ni image ISO, ni dossier' and why['two.zip'] == 'plusieurs images ISO dans le zip' and why['cut.iso'].startswith('ISO illisible') and 'AIP for PORTUGAL' in why['de.zip'], str(why),
             'a junk file, a zip with two images, a cut image, the AIP of another State: each refused with its reason in clear')
        # 4. « Choisir le fichier… » recognises them by content
        rec = {n: BU.recognise(str(td / n), n) for n in ('a.iso', 'AIP ISO (1).zip', 'dossier.zip')}
        c.eq({n: (r['source'], r['zone'], r['name'], r['cycle']) for n, r in rec.items()}, {'a.iso': ('navpt', 'pt', 'navpt_eaip.iso', '2020-01-15'), 'AIP ISO (1).zip': ('navpt', 'pt', 'navpt_eaip.zip', '2020-01-15'), 'dossier.zip': ('navpt', 'pt', 'navpt_eaip.zip', '2020-01-15')},
             'the file chosen by hand is recognised by its content, whatever its name: the source navpt, the zone pt, its canonical name, its edition', what='recognise')
        try:
            BU.recognise(str(td / 'de.zip'), 'de.zip')
            got = 'recognised'
        except BU.Refused as e:
            got = (e.reason, 'AIP for PORTUGAL' in e.message)
        c.eq(got, ('unrecognised', True), 'the ISO of another AIP: refused, with the reason (no page of « AIP for PORTUGAL »)', what='refused upload')
        c.ok('navpt' in BU.EXPECTED, str(BU.EXPECTED), 'and the source is in the closed list of the expected ones')
        # 5. « Mettre à jour » takes the file in the launcher's folders before the site: the latest edition in force, else the nearest to come
        data = td / 'data'
        (data / 'sia' / 'zones' / 'pt').mkdir(parents=True)
        dl = td / 'dl'
        dl.mkdir()
        with zipfile.ZipFile(dl / 'AIP ISO.zip', 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('EAIP_PORTUGAL.ISO', _iso_image(tree('15 JAN 2020')))
        with zipfile.ZipFile(dl / 'AIP ISO (1).zip', 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('EAIP_PORTUGAL.ISO', _iso_image(tree('26 NOV 2099')))
        with zipfile.ZipFile(dl / 'EG_AIP_DS_20261001_XML.zip', 'w') as z:
            z.writestr('EG_AIP_DS_20261001.xml', '<x/>')
        (dl / 'broken.iso').write_bytes(b'\x00' * 40000)
        net = _Net(AF, {})
        with net:
            out, err = AF.navpt(str(data), downloads=lambda: [str(dl)])
        c.eq((err, [(f['name'], f['edition'], f['from'], f.get('future'), f['features']) for f in out], net.calls), ([], [('navpt_pt_enr_20200115.geojson', '2020-01-15', 'AIP ISO.zip', None, 10)], []),
             'two zips in Downloads: the edition IN FORCE is taken (not the one of 2099 that is not yet), no call to the site, the other zip (not an eAIP) is not looked at', what='fetch')
        c.eq(out[0].get('older_than_cycle'), True, 'an edition older than the AIRAC cycle in force is taken but SIGNALLED (older_than_cycle): never a silent « up to date »', what='older')
        deep = td / 'deep'
        (deep / 'x' / 'eAIP' / 'html' / 'eAIP').mkdir(parents=True)
        (deep / 'x' / 'eAIP' / 'html' / 'eAIP' / 'LP-ENR-4.4-en-PT.html').write_bytes(edition(p44, '15 JAN 2020').encode())
        c.ok('aucune page' in refused(E.read_package, prof, str(deep)) or 'manque' in refused(E.read_package, prof, str(deep)), refused(E.read_package, prof, str(deep)), 'an extracted folder is read at ONE known relative path, never searched in depth (pages two levels down are not found)')
        c.ok(any('broken.iso' in r for r in out[0].get('refused', [])) and 'ISO illisible' in ' '.join(out[0].get('refused', [])), str(out[0].get('refused')), 'an image that does not read is said in the result, in clear, and the source does not fail for it')
        os.remove(dl / 'AIP ISO.zip')
        os.remove(data / 'sia' / 'zones' / 'pt' / 'navpt_pt_enr_20200115.geojson')
        with net:
            out, err = AF.navpt(str(data), downloads=lambda: [str(dl)])
        c.eq((err, out[0]['edition'], out[0].get('future'), out[0]['from']), ([], '2099-11-26', True, 'AIP ISO (1).zip'), 'only an edition to come: it is taken and said (future)', what='future')
        c.eq(sorted(os.listdir(data / 'sia' / 'zones' / 'pt')), ['navpt_pt_enr_20991126.geojson'], 'one file in the zone, named by its edition', what='folder')
    # 6. a route that the page does not name is said, never guessed (the edition of 26 Nov 2026 of the real site has 73 of them)
    unnamed = p33.replace('A44<br>(RNAV 5)', '')
    st = {}
    c.eq((E.parse_routes(unnamed, st), st), ([], {'unnamed': 1}), 'a route block with an empty designator: its legs are not read, counted', what='unnamed')
    g, n, m = E.convert_tables(prof, p44, [p33, unnamed], '2026-10-01')
    c.eq((m, g.get('skipped')), (2, {'routes_without_name': 1}), 'and the result says it (skipped)', what='skipped')


@case('K177', 'The Portugal chain, launcher side, end to end: « Choisir le fichier… » (the real upload handler) recognises a zip carrying an ISO and says the edition, then the download of the zone takes it (base/fetch through the jobs, the tick of navpt declared) and writes the layer; without the tick nothing is read (SOG-0244)', 'K', static=True,
      rule='SOG-0244, the join between the screen and the launcher (the ergonomics session, 12 Nov): the screen (L84, a fake launcher) and K176 (the readers alone) were not joined. Here the REAL upload handler (base_upload.receive, the body of POST /__setup/base/upload) receives a fabricated zip carrying an ISO named like Windows names it, answers { ok, source: navpt, zone: pt, name: navpt_eaip.zip, cycle: <edition> } and puts it in data/local/upload/; the REAL jobs run base/fetch for zone pt with the personal tick of navpt, which takes the file from the launcher\'s folders (no network) and writes data/sia/zones/pt/navpt_pt_enr_<edition>.geojson; without the tick (a personal-licence source) nothing is read. The ISO is built by the case; the building of the zone is the browser job covered elsewhere (K42 to K51). The page side of the chain is L84')
def k177(c):
    import io
    import json
    import os
    import tempfile
    import time
    import zipfile
    from pathlib import Path
    RJ, BS, AF, DS = _mods()
    import base_upload as BU
    fx = ROOT / 'frame' / 'aerodb' / 'test' / 'fixtures' / 'eaip_pt'
    p44 = (fx / 'LP-ENR-4.4-extract.html').read_text(encoding='utf-8').replace('valid from 01 OCT 2026', 'valid from 15 JAN 2020')
    p33 = (fx / 'LP-ENR-3.3-extract.html').read_text(encoding='utf-8').replace('valid from 01 OCT 2026', 'valid from 15 JAN 2020')
    iso = _iso_image({'EAIP': {'HTML': {'EAIP': {'LP_ENR31.HTM': p44.encode(), 'LP_ENR24.HTM': p33.encode()}}}})
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('EAIP_PORTUGAL.ISO', iso)
    blob = buf.getvalue()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = _repo(DS, td, {})
        __import__('personal_use').write(str(data), True)      # SOG-0772 : le lanceur tient la coche (la garde de regen_jobs.Jobs.start) : `personal=['navpt']` est lu
        # 1. the upload
        code, out = BU.receive(io.BytesIO(blob), len(blob), 'EAIP ISO (1).zip', str(data), busy=None, merge_pending=None)
        c.eq((code, out.get('ok'), out.get('source'), out.get('zone'), out.get('name'), out.get('cycle')), (200, True, 'navpt', 'pt', 'navpt_eaip.zip', '2020-01-15'),
             'the zip carrying an ISO, named « EAIP ISO (1).zip », is recognised by its content: the source, the zone, its canonical name and the EDITION it carries (the screen says it on the line)', what='upload')
        c.ok((data / 'local' / 'upload' / 'navpt_eaip.zip').is_file(), 'not there', 'and it is put where the launcher looks for what the user chose')
        # 2. the download of the zone through the jobs: without the tick nothing is read, with it the file is taken (no network: any request would fail the case)
        ctx = _ctx(DS, data)
        ctx['downloads'] = lambda: [str(data / 'local' / 'upload')]
        jobs = RJ.Jobs(RJ.REGISTRY, ctx, min_gap={})

        def play(personal):
            s = jobs.start('base', 'fetch', {'zones': ['pt'], 'personal': personal})
            end = time.time() + 60
            v = jobs.view(s['job'])
            while v.get('state') == 'running' and time.time() < end:
                time.sleep(0.1)
                v = jobs.view(s['job'])
            return v
        net = _Net(AF, {})
        with net:
            v = play([])
            c.eq((v['state'], (v['result'] or {}).get('fetched'), os.path.exists(data / 'sia' / 'zones' / 'pt')), ('done', [], False), 'without the tick of navpt (a personal-licence source) nothing is read and nothing is written', what='no tick')
            v = play(['navpt'])
        res = v['result'] or {}
        zone = (v.get('zones') or {}).get('pt') or {}
        c.eq((v['state'], res.get('fetched'), res.get('failed'), [u for u, _ in net.calls if 'nav.pt' in u]), ('done', ['pt'], [], []), 'with the tick the download of pt takes the file the user chose: the zone is fetched, nothing failed, the site was not asked', what='fetch')
        layer = data / 'sia' / 'zones' / 'pt' / 'navpt_pt_enr_20200115.geojson'
        g = json.loads(layer.read_text(encoding='utf-8')) if layer.is_file() else {}
        c.eq((g.get('issue'), len(g.get('features') or []), zone.get('sources', {}).get('navpt', {}).get('state')), ('2020-01-15', 8, 'downloaded'), 'the layer is written under its edition (six points, two legs) and the line of the source says downloaded', what='layer')


@case('K178', 'Publication per zone (SOG-0258): base/status says per zone when it was built and whether its build commit is published (an ancestor of the known remote branch, no network); « Publier » first gives the plan — the other zones that leave with it, the NUMBER of the user\'s files, never their names — then the synchronisation, said as it is', 'K', static=True,
      rule='SOG-0258 (the ergonomics session, 12 Nov 2026: A + B): A) base/status carries per zone `builtAt` and `publish { state: published | unpublished | unknown, commit, at }`: published when the last commit that touched sia/base/<zone>/ is an ancestor of the remote branch the last synchronisation saw (four git calls for all the zones, no network), unpublished when that commit is not sent or the zone was changed since; unknown without repository or without a known remote branch. B) the verb base/publish { zone, dry } : the plan (default) lists what leaves with the zone: the other built zones not published (their names), the number of the user\'s files committed and not sent, the number to commit (never a name); the real run is the synchronisation of data/ (a push carries every unsent commit: no isolation of a zone, said), with the author\'s trigram')
def k178(c):
    import json
    import os
    import subprocess
    import tempfile
    from pathlib import Path
    RJ, BS, AF, DS = _mods()
    import zone_publish as ZP

    def git(cwd, *a):
        r = subprocess.run(DS.git_cmd('-C', str(cwd), '-c', 'user.name=T', '-c', 'user.email=t@t', *a), capture_output=True, text=True, encoding='utf-8', env=DS.git_env())
        return r.returncode, r.stdout.strip()

    def commit(cwd, rel, text, msg):
        p = Path(cwd) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')
        git(cwd, 'add', '--', rel)
        git(cwd, 'commit', '-q', '-m', msg)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        td = Path(td)
        remote, data = td / 'remote.git', td / 'data'
        subprocess.run(DS.git_cmd('init', '-q', '--bare', str(remote)), check=True, env=DS.git_env())
        data.mkdir()
        git(data, 'init', '-q')
        git(data, 'checkout', '-q', '-b', 'main')
        git(data, 'remote', 'add', 'origin', str(remote))
        commit(data, 'README.md', 'x', 'initial')
        commit(data, 'sia/base/fr/2026-10-29/meta.json', '{}', 'Base aéronautique fr 2026-10-29 construite sur le poste')
        commit(data, 'sia/base/de/2026-10-29/meta.json', '{}', 'Base aéronautique de 2026-10-29 construite sur le poste')
        git(data, 'push', '-q', '-u', 'origin', 'main')
        # sent: fr, de. Then: gb built and NOT sent, de changed after its commit (not committed), the user's files (one committed not sent, one to commit)
        commit(data, 'sia/base/gb/2026-10-29/meta.json', '{}', 'Base aéronautique gb 2026-10-29 construite sur le poste')
        (data / 'sia' / 'base' / 'de' / '2026-10-29' / 'meta.json').write_text('{"changed": true}', encoding='utf-8')
        commit(data, 'pilot/RBR/current_flight.json', '{}', 'RBR : 1 fichier(s)')
        (data / 'notes').mkdir()
        (data / 'notes' / 'private_name.json').write_text('{}', encoding='utf-8')
        st = ZP.states(str(data), ['fr', 'de', 'gb', 'zz'])
        c.eq({z: v['state'] for z, v in st.items()}, {'fr': 'published', 'de': 'unpublished', 'gb': 'unpublished'}, 'published: its build commit is on the remote; unpublished: not sent (gb) or changed since (de); a zone with no build commit (zz) is absent', what='states')
        c.ok(all(len(v['commit']) == 40 and v['at'].endswith('Z') for v in st.values()), str(st), 'with the commit and its date')
        p = ZP.plan(str(data), 'gb')
        c.eq((p['ok'], p['state'], p['ahead'], p['commits'], p['otherFiles'], p['pending']), (True, 'unpublished', ['de'], 2, 1, 1), 'the plan of gb: the zone de leaves with it, two commits are not sent, ONE file of the user is committed and not sent, one is to commit', what='plan gb')
        c.ok('current_flight' not in json.dumps(p) and 'private_name' not in json.dumps(p), json.dumps(p), 'and the plan never names a file of the user')
        p = ZP.plan(str(data), 'fr')
        c.eq((p['state'], p['ahead'], p['nothing']), ('published', ['de', 'gb'], False), 'the plan of a published zone still says what would leave (the other zones) and that there is something to send', what='plan fr')
        c.eq([ZP.plan(str(data), z).get('reason') for z in ('../x', 'zz')], ['bad-zone', 'not-built'], 'a bad zone and a zone never built are refused with their reason', what='refused')
        nored = td / 'noremote'
        nored.mkdir()
        git(nored, 'init', '-q')
        commit(nored, 'sia/base/fr/2026-10-29/meta.json', '{}', 'Base aéronautique fr')
        c.eq((ZP.states(str(nored), ['fr'])['fr']['state'], ZP.states(str(nored), ['fr'])['fr']['reason'], ZP.plan(str(nored), 'fr')['reason']), ('unknown', 'no-remote', 'no-remote'), 'without a known remote branch nothing is said published: unknown, no-remote', what='no remote')
        plain = td / 'plain'
        plain.mkdir()
        c.eq(ZP.plan(str(plain), 'fr')['reason'], 'no-repo', 'and a folder that is not a repository: no-repo', what='no repo')
        # the verb
        fn, check = RJ.REGISTRY[('base', 'publish')]
        c.eq([check(a) for a in ({'zone': 'gb'}, {'zone': 'gb', 'dry': False}, {'zone': 'GB'}, {'zone': 'gb', 'x': 1}, {'zone': 'gb', 'dry': 'no'}, {}, None)],
             [{'zone': 'gb', 'dry': True}, {'zone': 'gb', 'dry': False}, None, None, None, None, None], 'the verb takes a zone and dry (the plan by default) and nothing else', what='check')
        ran = []
        ctx = {'data': str(data), 'base_publish': lambda author: (ran.append(author), {'ok': True, 'pushed': True, 'committed': 1})[1]}
        job = RJ.Job('base', 'publish', {}, author='RBR')
        r = fn(job, check({'zone': 'gb'}), ctx)
        c.eq((r['ok'], r['ahead'], ran), (True, ['de'], []), 'the plan runs nothing: no synchronisation', what='dry')
        r = fn(job, check({'zone': 'gb', 'dry': False}), ctx)
        c.eq((r['ok'], ran, r['sync']['pushed']), (True, ['RBR'], True), 'the real run is the synchronisation with the trigram of the page', what='run')
        r = fn(RJ.Job('base', 'publish', {}, author=''), check({'zone': 'gb', 'dry': False}), ctx)
        c.eq((r['ok'], r['reason'], ran), (False, 'no-author', ['RBR']), 'without a trigram nothing is synchronised', what='no author')
    # base/status carries the keys (the state of the zones, the same source as the page)
    src = (c.root / 'tools' / 'regen' / 'base_state.py').read_text(encoding='utf-8')
    c.ok("'builtAt': (rec or {}).get('builtAt')" in src and "out[z]['publish'] = pub.get(z)" in src, 'base_state.py', 'base/status gives builtAt and publish per zone')


@case('K179', 'base/cycle: the LIST of the cycle — every source, how it is taken, and its real state in three steps (downloaded · built · published); late is not missing; the next cycle apart; what the suite does not read yet is a line with its reason; names only, nothing opened, nothing written (SOG-0259)', 'K', static=True,
      rule='SOG-0259 (the user: « une liste globale de tous les refreshs à faire, avec une coche de la part de l\'outil quand c\'est fait »; the ergonomics session accepted the contract, 12 Nov 2026): the read-only verb base/cycle gives { cycle: { inForce, next, ids }, items: [ { id, label, regime: auto | hand | local, zones, steps: { download: { state: done | late | missing | waiting | n/a, cycle, at }, build: { zones, upToDate }, publish: { published, unpublished, unknown } }, why, hand: { link, expected, inDownloads } } ], next: { cycle, items: [ { id, state: in-downloads | to-take | will-be-taken, files } ] }, unread: [ { id, files, reason: no-reader | format, note } ] }; `late` = taken but older than the cycle in force (UK Mil of 6 Oct), distinct from `missing`; the NEXT cycle is apart (what Downloads already holds for it, what is still to take); a file the suite does not read (AIP Canada, Naviair, openAIP XML) is a line with its reason, a name that can be of two States (EK_: Denmark OR Faroe) is said as it is; only the NAMES of the first level of the download folders are listed, no file is opened, nothing is written; the ticks are set by the tool from the real state')
def k179(c):
    import datetime
    import os
    import tempfile
    from pathlib import Path
    RJ, BS, AF, DS = _mods()
    fn, check = RJ.REGISTRY[('base', 'cycle')]
    c.eq([check(a) for a in ({}, {'personal': ['nats']}, {'personal': 'x'}, {'x': 1}, None)], [{'personal': []}, {'personal': ['nats']}, None, None, None], 'the verb takes personal (a list of source ids) and nothing else', what='check')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        td = Path(td)
        data = _repo(DS, td, {})
        (data / 'sia' / 'openaip').mkdir(parents=True)
        old = datetime.datetime(2026, 10, 1).timestamp()
        new = datetime.datetime(2026, 11, 1).timestamp()
        (data / 'sia' / 'XML_SIA_2026-10-01.xml').write_text('<x/>', encoding='utf-8')
        for rel, t in (('openaip/fr_apt.geojson', new), ('geojson/faa_class.geojson', old)):
            p = data / 'sia' / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('{}', encoding='utf-8')
            os.utime(p, (t, t))
        dl = td / 'dl'
        dl.mkdir()
        for n in ('export_xml_bd_SIA_2026-11-26-v02.zip', 'EG_AIP_DS_20261126_XML (1).zip', 'RAD_2612_v1_6.xlsx', 'eurocontrol-airac-2612-fra-points-26-nov-2026.xlsx', 'EK_ENR_3_1_en.pdf', 'EK_ENR_3_1_en (1).pdf', 'BG_ENR_4_4_en.pdf',
                  'enreng29-october-2026.pdf', 'fr_apt.xml', 'notes.txt'):
            (dl / n).write_bytes(b'x')
        before = sorted(str(p.relative_to(td)) for p in td.rglob('*'))
        ctx = {**_ctx(DS, data), 'downloads': lambda: [str(dl)], 'today': datetime.date(2026, 11, 12)}
        r = fn(RJ.Job('base', 'cycle', {}), check({'personal': []}), ctx)
        c.eq((r['ok'], r['cycle']), (True, {'inForce': '2026-10-29', 'next': '2026-11-26', 'ids': {'inForce': '2611', 'next': '2612'}}), 'the cycle in force, the next one, and their EUROCONTROL identifiers (2611 = 29 Oct, 2612 = 26 Nov)', what='cycle')
        by = {i['id']: i for i in r['items']}
        c.eq((by['sia']['regime'], by['sia']['steps']['download']['state'], by['sia']['steps']['download'].get('cycle'), by['sia']['why']), ('hand', 'late', '2026-10-01', 'older-than-cycle'), 'the SIA held is of 1 Oct: taken, but late (not missing), with its cycle', what='late')
        c.eq((by['sia']['hand']['inDownloads'], by['openaip']['regime'], by['openaip']['steps']['download']['state'], by['faaclass']['steps']['download']['state']), (['export_xml_bd_SIA_2026-11-26-v02.zip'], 'auto', 'done', 'late'), 'the file of the next cycle is listed under the SIA, whose held file stays late; a source the launcher takes by itself is `auto`: openAIP of this cycle done, the FAA classes of 1 Oct late', what='auto')
        c.eq((by['lfv']['steps']['download']['state'], by['lfv']['why']), ('missing', 'no-file'), 'a hand source with no file at all is `missing` (and its link is in `hand`)', what='missing')
        c.ok(isinstance(by['sia']['steps']['build']['zones'], int) and set(by['sia']['steps']['publish']) == {'published', 'unpublished', 'unknown'}, str(by['sia']['steps']), 'the three steps of every line: download, build, publish (counts of the zones it feeds)')
        nx = {i['id']: i for i in r['next']['items']}
        c.eq((r['next']['cycle'], nx['sia']['state'], nx['sia']['files'], nx['nats']['state'], nx['eurocontrol_rad']['files'], nx['openaip']['state'], nx['lfv']['state']),
             ('2026-11-26', 'in-downloads', ['export_xml_bd_SIA_2026-11-26-v02.zip'], 'in-downloads', ['RAD_2612_v1_6.xlsx', 'eurocontrol-airac-2612-fra-points-26-nov-2026.xlsx'], 'will-be-taken', 'to-take'),
             'the NEXT cycle apart: what Downloads already holds for 26 Nov (by the names), what the launcher will take when it is in force, what is still to take by hand', what='next')
        un = {u['id']: u for u in r['unread']}
        c.eq((sorted(un), un['naviair']['files'], un['naviair']['reason'], 'Danemark OU les Féroé' in un['naviair']['note'], un['navcan_aip']['files'], un['openaip_xml']['reason']),
             (['navcan_aip', 'naviair', 'openaip_xml'], ['BG_ENR_4_4_en.pdf', 'EK_ENR_3_1_en (1).pdf', 'EK_ENR_3_1_en.pdf'], 'no-reader', True, ['enreng29-october-2026.pdf'], 'format'),
             'what the suite does not read yet is a line with its reason: AIP Canada, Naviair (the note says EK_ is Denmark OR Faroe), the XML of openAIP; a stray file (notes.txt) is not one', what='unread')
        after = sorted(str(p.relative_to(td)) for p in td.rglob('*'))
        c.eq(before, after, 'read only: nothing written, no folder created', what='read only')
    c.ok(('base', 'cycle') in RJ.READ_ONLY, 'not read-only', 'the verb is read-only for the job slot: it does not replace the last work')


@case('K280', 'Sources: rank, rhythm and content in the catalogue (SOG-0369): a source with NO rhythm (DIRCAM, openAIP) is never « late » (its line says its age), a source with a rhythm keeps its rule, the state of a CONTENT comes from the PRIMARY sources and a secondary one never makes it « done »; the catalogue of the sources and the Data screen say the same rhythm', 'K', static=True,
      rule='SOG-0369 (the ergonomics session, 16 Nov 2026, from the survey): « DIRCAM pas à jour » came from the date of the FILE against the start of the AIRAC cycle (DIRCAM has no cycle), and the red of openAIP the same; three fields in the catalogue — rank (primary | secondary), rhythm (airac | editions | daily | none), content — and a source with no rhythm is never « périmée »: it says its age.')
def k280(c):
    import datetime
    import os
    import re
    import tempfile
    from pathlib import Path
    RJ, BS, AF, DS = _mods()
    fn, check = RJ.REGISTRY[('base', 'cycle')]
    c.eq({sid: (v['rank'], v['rhythm']) for sid, v in BS.SOURCES.items() if sid in ('sia', 'dircam', 'openaip', 'navpt', 'nat', 'xplane')},
         {'sia': ('primary', 'airac'), 'dircam': ('primary', 'none'), 'openaip': ('secondary', 'none'), 'navpt': ('primary', 'editions'), 'nat': ('primary', 'daily'), 'xplane': ('secondary', 'none')},
         'the facts of the catalogue: the official publishers are primary, openAIP and X-Plane secondary; DIRCAM and openAIP have no rhythm, the Portuguese eAIP is published by editions, the NAT tracks daily', what='facts')
    cat = (ROOT / 'frame' / 'aerodb' / 'catalogue.js').read_text(encoding='utf-8')
    said = dict(re.findall(r"\n    id: '(\w+)',\r?\n    rhythm: '(\w+)',", cat))
    only = {'vatsim', 'sia_helistations', 'basulm'}      # named by the catalogue for its card, mirrored by no fetch of the launcher: basulm is read by the job `basulm/import` from the export the pilot downloaded (its page asks for a sign-in, nothing is taken by the cycle; the mention and the address of the exports come from this entry); vatsim is built by tools/regen/vatspy.py from the VATSpy data and read by « Construire » (SOG-0914); sia_helistations is read by the job `helistations/import` (SOG-0844), not by the cycle of the base
    c.eq(sorted(k for k, v in said.items() if k not in only and BS.SOURCES.get(k, {}).get('rhythm') != v), [], 'the rhythm of every source the two catalogues share is the same (frame/aerodb/catalogue.js and the mirror of shared/aero_zones.js)', what='two catalogues')
    c.ok({'sia', 'dircam', 'openaip', 'navpt', 'nat'} <= set(said), str(sorted(said)), 'the catalogue of the sources carries a rhythm for the sources the cycle list judges')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        td = Path(td)
        data = _repo(DS, td, {})
        old = datetime.datetime(2026, 10, 1, 12, 0).timestamp()      # midi : le même jour en UTC où que soit le poste
        for rel in ('XML_SIA_2026-10-01.xml', 'miam-enr-5-7-tracks.xml', 'openaip/fr_apt.geojson', 'geojson/faa_class.geojson'):
            p = data / 'sia' / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('<x/>' if rel.endswith('.xml') else '{}', encoding='utf-8')
            os.utime(p, (old, old))
        dl = td / 'dl'
        dl.mkdir()
        ctx = {**_ctx(DS, data), 'downloads': lambda: [str(dl)], 'today': datetime.date(2026, 11, 12)}
        r = fn(RJ.Job('base', 'cycle', {}), check({'personal': [], 'zone': 'fr'}), ctx)
        by = {i['id']: i for i in r['items']}
        got = {k: (by[k]['steps']['download']['state'], by[k]['steps']['download'].get('ageDays'), by[k]['rank'], by[k]['rhythm']) for k in ('dircam', 'openaip', 'sia', 'faaclass')}
        c.eq(got, {'dircam': ('done', 42, 'primary', 'none'), 'openaip': ('done', 42, 'secondary', 'none'), 'sia': ('late', 42, 'primary', 'airac'), 'faaclass': ('late', 42, 'primary', 'airac')},
             'a file of 1 Oct against the cycle of 29 Oct: DIRCAM and openAIP (no rhythm) are `done` and say their age (42 days), the SIA (AIRAC) and the FAA layer (AIRAC) stay `late`', what='lines')
        c.ok(by['dircam'].get('why') is None and 'airspace' in by['openaip']['content'] and by['dircam']['content'] == ['aar_tracks'], str(by['dircam']), 'a line carries its rank, rhythm and content, and no reason when it is not late')
        ct = {x['id']: x for x in r['zoneView']['contents']}
        c.eq((ct['aar_tracks']['state'], ct['aar_tracks']['by'], ct['airspace']['state'], ct['airspace']['by'], ct['airspace']['secondary'], ct['mora']['state']),
             ('done', ['dircam'], 'late', ['sia'], ['openaip'], 'secondary-only'),
             'the state of a content (France): the refuelling tracks are `done` (DIRCAM has no rhythm), the airspace is `late` because the SIA is: openAIP (secondary) is said apart and never makes it `done`; the MORA has no primary source', what='contents')
@case('K283', 'Catalogue and cycle list (SOG-0368): the catalogue says HOW the hand enters each source (`hand`: only | fallback | none; NAV Portugal is `only`, Iceland `fallback`) and the cycle list renders it (`handMode`); a hand deposit of Iceland (avians_is_enr_dep_AAAAMMJJ.geojson) is in the line of the cycle list (`steps.download.deposited`, `datedBy: file`), not only in the entry of base/fetch, so « déposé le … » survives a reload', 'K', static=True,
      rule='Ergonomist 16 Nov 2026 (Réglages): the screen labels Iceland « à prendre à la main » (wrong: the launcher takes it, the deposit is a fallback) because NAV Portugal and Avians both say `fetch: { how: \'launcher\', provider, pick }`; and « déposé le …, édition non connue » vanishes after a reload because `deposited` / `datedBy` were only in the entry of base/fetch. Decision (10:02, replacing the `fetch.pick.fallback` of 10:00): the field `hand`.')
def k283(c):
    import datetime
    import os
    import re
    import tempfile
    from pathlib import Path
    RJ, BS, AF, DS = _mods()
    c.eq({k: v['hand'] for k, v in BS.SOURCES.items()},
         # d5efd8abe (Slovenia, SOG-0765): the source `sloveniacontrol` joins the sources that this case measures, with the value of `lps` (no cycle, a hand-only deposit); nothing else changes
         # 4 Dec 2026 (Hungary): the source `hungarocontrol` joins the sources that this case measures, with the value of `anslt` (the EAD, read by the user's gesture); nothing else changes
         {'sia': 'only', 'nats': 'only', 'lfv': 'only', 'dircam': 'only', 'navpt': 'fallback', 'aimbe': 'only', 'naviair': 'only', 'enav': 'only', 'skyguide': 'only', 'austrocontrol': 'only', 'fintraffic': 'fallback', 'lvnl': 'fallback', 'eans': 'fallback', 'anslt': 'only', 'anscr': 'only', 'lps': 'only', 'albcontrol': 'only', 'sloveniacontrol': 'only', 'sia_eaip_html': 'only', 'hungarocontrol': 'only', 'kazaeronavigatsia': 'only', 'lgs': 'none', 'avinor': 'none', 'avians': 'fallback', 'ukmil': 'fallback', 'openaip': 'fallback', 'faa': 'fallback',
          'faaclass': 'none', 'enaire': 'none', 'airnav': 'none', 'dfs': 'none', 'enr51': 'none', 'navcan': 'none', 'nat': 'none', 'xplane': 'none', 'mora': 'none'},
         'the catalogue says how the hand enters each source: `only` (the launcher tries nothing: SIA, NATS, LFV, DIRCAM and NAV Portugal, SOG-0318), `fallback` (taken alone, the deposit is only a fallback: Iceland, UK Mil, openAIP, FAA), `none` (the others)', what='hand')
    cat = (ROOT / 'frame' / 'aerodb' / 'catalogue.js').read_text(encoding='utf-8')
    c.ok('fallback: true' not in cat, '', 'the first proposal (`fetch.pick.fallback`) is not in the catalogue: one field says it, `hand`')
    fn, check = RJ.REGISTRY[('base', 'cycle')]

    def line(files):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            td = Path(td)
            data = _repo(DS, td, {})
            for rel in files:
                p = data / 'sia' / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text('{}', encoding='utf-8')
            ctx = {**_ctx(DS, data), 'downloads': lambda: [], 'today': datetime.date(2026, 11, 16)}
            r = fn(RJ.Job('base', 'cycle', {}), check({'personal': ['avians']}), ctx)
            return {i['id']: i for i in r['items']}['avians']['steps']['download']
    ctx0 = None
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = _repo(DS, Path(td), {})
        r = fn(RJ.Job('base', 'cycle', {}), check({'personal': []}), {**_ctx(DS, data), 'downloads': lambda: [], 'today': datetime.date(2026, 11, 16)})
        modes = {i['id']: (i['regime'], i['handMode']) for i in r['items']}
    c.eq((modes['navpt'], modes['avians'], modes['sia'], modes['openaip'], modes['enaire']), (('auto', 'fallback'), ('auto', 'fallback'), ('hand', 'only'), ('auto', 'fallback'), ('auto', 'none')),
         'the cycle list renders `handMode` on each line next to `regime`: NAV Portugal has the regime « auto » yet `fallback` as hand mode (its three pages are taken by the launcher since 23 Dec 2026, the package taken by hand is looked at first, SOG-0318), Iceland `fallback`', what='handMode')
    dep = line(['zones/is/avians_is_enr_dep_20261110.geojson'])
    c.eq((dep.get('deposited'), dep.get('datedBy')), ('2026-11-10', 'file'), 'a hand deposit of Iceland is in the LINE of the cycle list: the date of the deposit (read in the name of the file) and `datedBy: file`', what='deposit')
    site = line(['zones/is/avians_is_enr_20261029.geojson'])
    c.eq(('deposited' in site, 'datedBy' in site), (False, False), 'an edition taken from the site has neither', what='site')
    none = line([])
    c.eq(('deposited' in none, 'datedBy' in none), (False, False), 'nothing there: neither', what='none')
    two = line(['zones/is/avians_is_enr_dep_20261105.geojson', 'zones/is/avians_is_enr_dep_20261110.geojson'])
    c.eq(two.get('deposited'), '2026-11-10', 'two deposits: the most recent date', what='two')
    # base/status: the zone says that it is built on a hand deposit (the list of the countries knows it without opening the sheet)
    ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
    status, check_s = RJ.REGISTRY[('base', 'status')]

    def zone_line(files, recorded=True):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = Path(td) / 'data'
            for rel in files:
                p = data / 'sia' / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text('{}', encoding='utf-8')
            built = data / 'sia' / 'base' / 'is' / '2026-10-29'
            built.mkdir(parents=True)
            (built / 'meta.json').write_text(json.dumps({'schema': 2, 'zone': 'is', 'cycle': '2026-10-29', 'kind': 'meta', 'parserVersion': ST.parser_version(), 'data': {}}), encoding='utf-8')
            for k in types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__).KINDS:
                if k != 'meta':
                    (built / f'{k}.json').write_text('{"data": [1]}' if k == 'points' else '{}', encoding='utf-8')
            if recorded:
                ST.write_record(data, 'is', cycle='2026-10-29', builtAt='2026-11-11T10:00:00Z', parserVersion=ST.parser_version(), personal=['avians'], inputs=ST.signature(ST.inputs_of(str(data), 'is', {'avians'})))
            return status(RJ.Job('base', 'status', {}), check_s({'zones': ['is'], 'personal': ['avians']}), {'data': str(data), 'downloads': lambda: [], 'today': datetime.date(2026, 11, 16)})['zones']['is']
    z1 = zone_line(['zones/is/avians_is_enr_dep_20261110.geojson'])
    c.eq((z1.get('datedBy'), z1.get('deposited')), ('file', '2026-11-10'), 'base/status: a zone built on a hand deposit says `datedBy: file` and the date of the deposit (read in the name; no edition)', what='zone deposit')
    z2 = zone_line(['zones/is/avians_is_enr_20261029.geojson'])
    c.eq(('datedBy' in z2, 'deposited' in z2), (False, False), 'a zone built on an edition taken from the site has neither', what='zone site')
    z3 = zone_line(['zones/is/avians_is_enr_dep_20261105.geojson', 'zones/is/avians_is_enr_dep_20261110.geojson'], recorded=False)
    c.eq((z3.get('datedBy'), z3.get('deposited')), ('file', '2026-11-10'), 'with no record of the build, the files there are read: the most recent deposit', what='zone no record')


@case('K180', 'base/status never says « personal-undeclared » for a source that does not feed the zone, and an edition in force of a State that publishes by editions is not a past cycle (SOG-0260: the screen said « 69 zones attendent un fichier » and « NAV Portugal 2610 : cycle passé » for a base all built at 29 Oct)', 'K', static=True,
      rule='SOG-0260 (the screen of 12 Nov 9:57 against the launcher: 83 zones built and published, « 4 à jour · 2 à reconstruire · 69 attendent un fichier »): (1) the record of a build keeps the personal sources DECLARED at that build (a global list: airnav, enaire, lfv, nats…), and base/status flagged `personal-undeclared` for each of them in EVERY zone, even Afghanistan, which none of them feeds: with a page that does not declare them, all the zones came back `stale`, not buildable (« attendent un fichier »); the code is now given only for a source that feeds the zone (the sources of the catalogue for that zone). (2) NAV Portugal publishes by editions (« valid from 01 OCT 2026 » stays in force until the next one), not at each AIRAC: its file dated 1 Oct was a cycle older than the cycle in force (29 Oct), so the zone was `source-old` (« cycle passé, téléchargez le cycle 2611 »); the cycle of an edition-based source is the cycle in force when its edition is already in force (aero_cycles.EDITION_SOURCES)')
def k180(c):
    import datetime
    import json
    import tempfile
    import types
    from pathlib import Path
    RJ, BS, AF, DS = _mods()
    import aero_cycles as C
    BA = types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__)
    ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
    status, check_s = RJ.REGISTRY[('base', 'status')]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        parser = ST.parser_version()

        def built(zone, cycle, personal, files=()):
            d = data / 'sia' / 'base' / zone / cycle
            d.mkdir(parents=True)
            (d / 'meta.json').write_text(json.dumps({'schema': 2, 'zone': zone, 'cycle': cycle, 'kind': 'meta', 'parserVersion': parser, 'data': {}}), encoding='utf-8')
            for k in BA.KINDS:
                if k != 'meta':
                    (d / f'{k}.json').write_text('{"data": [1]}' if k == 'points' else '{}', encoding='utf-8')
            ST.write_record(data, zone, cycle=cycle, builtAt='2026-10-30T10:00:00Z', parserVersion=parser, personal=personal, inputs=ST.signature(ST.inputs_of(str(data), zone, set(personal))))
        (data / 'sia' / 'zones' / 'gb').mkdir(parents=True)
        (data / 'sia' / 'zones' / 'gb' / 'EG_AIP_DS_FULL_20261029.xml').write_text('<x/>', encoding='utf-8')
        (data / 'sia' / 'zones' / 'pt').mkdir(parents=True)
        (data / 'sia' / 'zones' / 'pt' / 'navpt_pt_enr_20261001.geojson').write_text('{}', encoding='utf-8')
        # the records list the sources declared at build time, whatever feeds the zone (af is fed by none of them)
        decl = ['airnav', 'enaire', 'lfv', 'nats', 'navpt']
        built('af', '2026-10-29', decl)
        built('gb', '2026-10-29', decl)
        built('pt', '2026-10-29', decl)
        ctx = {'data': str(data), 'downloads': lambda: [], 'today': datetime.date(2026, 11, 12)}
        run = lambda zones, personal: status(RJ.Job('base', 'status', {}), check_s({'zones': zones, 'personal': personal}), ctx)['zones']
        z = run(['af', 'gb', 'pt'], [])
        c.eq(([x['code'] for x in z['af']['reasons']], z['af']['state']), ([], 'up-to-date'), 'Afghanistan, fed by none of the personal sources, is up to date for a page that declares none of them (it was stale, not buildable: « attend un fichier »)', what='af')
        c.eq(sorted({x['source'] for x in z['gb']['reasons'] if x['code'] == 'personal-undeclared'}), ['nats'], 'the United Kingdom, fed by NATS, still says so for NATS only (not for ENAIRE, AirNav, LFV)', what='gb')
        c.eq(sorted({x['source'] for x in z['pt']['reasons'] if x['code'] == 'personal-undeclared'}), ['navpt'], 'Portugal likewise for NAV Portugal only', what='pt')
        # an edition in force of a State that publishes by editions is not a past cycle
        rep = C.report(['zones/pt/navpt_pt_enr_20261001.geojson', 'zones/gb/EG_AIP_DS_FULL_20261029.xml'], datetime.date(2026, 11, 12))
        c.eq((rep['navpt']['cycle'], rep['navpt']['stale'], rep['nats']['cycle']), ('2026-10-29', False, '2026-10-29'), 'the edition of 1 Oct of NAV Portugal, in force, counts as the cycle in force (29 Oct): not stale', what='edition')
        rep2 = C.report(['zones/pt/navpt_pt_enr_20261126.geojson'], datetime.date(2026, 11, 12))
        c.eq((rep2['navpt']['cycle'], rep2['navpt']['stale']), ('2026-11-26', False), 'an edition to come keeps its own cycle', what='future edition')
        z = run(['pt'], ['navpt'])
        c.eq([x['code'] for x in z['pt']['reasons'] if x['code'] in ('source-old', 'source-newer')], [], 'and base/status no longer says « source-old » (« cycle passé ») for the edition in force', what='no source-old')


@case('K181', 'Portugal, the join with the screen (SOG-0244): the view of base/fetch carries what the screen says (edition, from, future, older_than_cycle, skipped, refused); base/status says `pickup-waiting` for navpt when a package is in Downloads, and base/pickup takes it', 'K', static=True,
      rule='Réglages L86 (12 Nov 2026) found two gaps on the launcher side: (1) _fetch_source built the line of a source from the files rendered by the provider but kept only the counts, so `edition`, `from`, `future`, `older_than_cycle`, `skipped`, `refused` never reached the view of base/fetch (the screen can say them, it did not receive them); (2) base/status emitted `pickup-waiting` only for NATS and the SIA, so the line of Portugal offered « Choisir le fichier… » and never « Prendre le fichier téléchargé » although a recognised package (a zip carrying an ISO, an ISO, a folder) was in Downloads, and base/pickup did not know navpt. Now: the fields are on the line; the status says pickup-waiting { source: navpt, zip } for a package newer than the layer taken (names only: nothing is read); base/pickup takes it (the plan first, then the layer written under its edition), says what it could not take (unrecognised, with the reason) and what is missing')
def k181(c):
    import datetime
    import io
    import json
    import tempfile
    import time
    import zipfile
    from pathlib import Path
    RJ, BS, AF, DS = _mods()
    fx = ROOT / 'frame' / 'aerodb' / 'test' / 'fixtures' / 'eaip_pt'
    ed = lambda t: t.replace('valid from 01 OCT 2026', 'valid from 15 JAN 2020')
    p44 = ed((fx / 'LP-ENR-4.4-extract.html').read_text(encoding='utf-8'))
    p33 = ed((fx / 'LP-ENR-3.3-extract.html').read_text(encoding='utf-8'))
    iso = _iso_image({'EAIP': {'HTML': {'EAIP': {'LP_ENR31.HTM': p44.encode(), 'LP_ENR24.HTM': p33.encode()}}}})
    status, check_s = RJ.REGISTRY[('base', 'status')]
    pickup, check_p = RJ.REGISTRY[('base', 'pickup')]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        td = Path(td)
        data = _repo(DS, td, {})
        __import__('personal_use').write(str(data), True)      # SOG-0772 : le lanceur tient la coche (la garde de regen_jobs.Jobs.start)
        dl = td / 'dl'
        dl.mkdir()
        with zipfile.ZipFile(dl / 'EAIP ISO (1).zip', 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('EAIP_PORTUGAL.ISO', iso)
        ctx = {**_ctx(DS, data), 'downloads': lambda: [str(dl)], 'today': datetime.date(2026, 11, 12)}
        # 1. the status says that a package waits (names only)
        st = status(RJ.Job('base', 'status', {}), check_s({'zones': ['pt'], 'personal': ['navpt']}), ctx)['zones']['pt']
        wait = [r for r in st['reasons'] if r['code'] == 'pickup-waiting']
        c.eq([(r['source'], r['zip']) for r in wait], [('navpt', 'EAIP ISO (1).zip')], 'a package recognised by its shape in Downloads and newer than the layer taken: pickup-waiting { source: navpt, zip } (the screen offers « Prendre le fichier téléchargé »)', what='waiting')
        cyc, check_c = RJ.REGISTRY[('base', 'cycle')]
        item = lambda: next(i for i in cyc(RJ.Job('base', 'cycle', {}), check_c({'zone': 'pt', 'personal': ['navpt']}), ctx)['zoneView']['sources'] if i['id'] == 'navpt')
        it = item()
        c.eq((it['steps']['download']['state'], it.get('why'), (it.get('hand') or {}).get('inDownloads')), ('waiting', 'newer-in-downloads', ['EAIP ISO (1).zip']),
             'the list of the cycle agrees with the status (SOG-0318, the card of Portugal contradicted itself): the source whose package waits in Downloads is « waiting » with the name of the package, not « fait » / « missing »', what='cycle waiting')
        # 2. the pickup: the plan, then the layer written
        plan = pickup(RJ.Job('base', 'pickup', {}), check_p({'zones': ['pt']}), ctx)
        t = [x for x in plan['taken'] if x['source'] == 'navpt']
        c.eq([(x['zone'], x['zip'], x['edition']) for x in t], [('pt', 'EAIP ISO (1).zip', '2020-01-15')], 'the plan of base/pickup shows the package and its edition', what='plan')
        c.ok(not (data / 'sia' / 'zones' / 'pt').exists(), 'written', 'and writes nothing')
        real = pickup(RJ.Job('base', 'pickup', {}), check_p({'zones': ['pt'], 'dry': False}), ctx)
        t = [x for x in real['taken'] if x['source'] == 'navpt']
        layer = data / 'sia' / 'zones' / 'pt' / 'navpt_pt_enr_20200115.geojson'
        c.eq(([(x['zone'], x['zip'], x['edition'], x.get('older_than_cycle')) for x in t], layer.is_file()), ([('pt', 'EAIP ISO (1).zip', '2020-01-15', True)], True), 'the pickup takes it: the layer is written under its edition, the edition older than the cycle is said', what='taken')
        time.sleep(0.05)
        st = status(RJ.Job('base', 'status', {}), check_s({'zones': ['pt'], 'personal': ['navpt']}), ctx)['zones']['pt']
        c.eq([r for r in st['reasons'] if r['code'] == 'pickup-waiting'], [], 'taken: nothing waits any more', what='not waiting')
        c.ok(item()['steps']['download']['state'] != 'waiting', str(item()['steps']['download']), 'and the list of the cycle no longer says waiting')
        # a package that is not read: said with its reason
        (dl / 'broken.iso').write_bytes(b'\x00' * 40000)
        (dl / 'EAIP ISO (1).zip').unlink()
        bad = pickup(RJ.Job('base', 'pickup', {}), check_p({'zones': ['pt'], 'dry': False}), ctx)
        c.eq([(f['source'], f['error'], 'ISO illisible' in f.get('message', ''), f['zip']) for f in bad['failed'] if f['source'] == 'navpt'], [('navpt', 'unrecognised', True, 'broken.iso')], 'an image that does not read is a failure said with its reason (and its name), not a silence', what='failed')
        # 3. the line of the source in the view of base/fetch carries the fields
        (data / 'sia' / 'zones' / 'pt' / 'navpt_pt_enr_20200115.geojson').unlink()
        (dl / 'broken.iso').unlink()
        with zipfile.ZipFile(dl / 'EAIP ISO (1).zip', 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('EAIP_PORTUGAL.ISO', iso)
        jobs = RJ.Jobs(RJ.REGISTRY, ctx, min_gap={})
        net = _Net(AF, {})
        with net:
            s = jobs.start('base', 'fetch', {'zones': ['pt'], 'personal': ['navpt']})
            end = time.time() + 60
            v = jobs.view(s['job'])
            while v.get('state') == 'running' and time.time() < end:
                time.sleep(0.1)
                v = jobs.view(s['job'])
        line = ((v.get('zones') or {}).get('pt') or {}).get('sources', {}).get('navpt', {})
        c.eq({k: line.get(k) for k in ('state', 'edition', 'from', 'older_than_cycle')}, {'state': 'downloaded', 'edition': '2020-01-15', 'from': 'EAIP ISO (1).zip', 'older_than_cycle': True},
             'the line of the source in the view of base/fetch carries the edition, the file NAME and the signal « older than the cycle » (the screen says them)', what='view')


@case('K182', 'base/cycle { zone }: the view PER ZONE for the country sheet — all its sources (auto and by hand) with their three steps for THIS zone, and « what adding it will ask » (sources, files by hand, personal use, what is not read yet) (SOG-0262)', 'K', static=True,
      rule='SOG-0262 (the redesign of the Data screen, 12 Nov 2026): the sheet of a country needs what base/cycle did not give: `zoneView` { zone, known, inCoverage, state { state, builtCycle, builtAt, expectedCycle, publish, notices, reasons[codes] }, sources: [the lines of the list, with the three steps counted for this zone alone], addWillAsk { sources, auto, hand: [{ id, expected }], personal, noReader } }; for a country outside the coverage addWillAsk says what adding it will take (the sources, the files to take by hand, the sources under personal use, and what the suite does not read yet: Denmark, Greenland, Faroe, Canada); an unknown zone is `known: false`')
def k182(c):
    import datetime
    import tempfile
    from pathlib import Path
    RJ, BS, AF, DS = _mods()
    fn, check = RJ.REGISTRY[('base', 'cycle')]
    c.eq([check({'zone': z}) for z in ('gb', 'GB', '../x', 5)], [{'personal': [], 'zone': 'gb'}, None, None, None], 'the zone argument is a zone identifier and nothing else', what='check')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        td = Path(td)
        data = _repo(DS, td, {})
        (data / 'sia').mkdir(parents=True)
        ctx = {**_ctx(DS, data), 'downloads': lambda: [], 'today': datetime.date(2026, 11, 12)}
        view = lambda z, personal=(): fn(RJ.Job('base', 'cycle', {}), check({'zone': z, 'personal': list(personal)}), ctx).get('zoneView')
        v = view('pt', ['navpt'])
        c.eq((v['known'], v['inCoverage'], v['state']['state'], v['state']['reasons']), (True, False, 'never-built', ['never-built']), 'a country outside the coverage: known, not in the coverage, never built', what='pt')
        ask = v['addWillAsk']
        c.eq((ask['personal'], 'navpt' in ask['auto'], ask['hand'], ask['noReader']), (['navpt'], True, [], []), 'what adding Portugal will ask: NAV Portugal (taken by the launcher, personal use), no file by hand, nothing unread', what='ask pt')
        v = view('gb', ['nats'])
        by = {i['id']: i for i in v['sources']}
        c.eq((sorted(by)[:3], by['nats']['regime'], by['nats']['hand']['expected'][:1], v['addWillAsk']['hand'][0]['id'], v['addWillAsk']['personal']), (['mora', 'nats', 'openaip'], 'hand', ['EG_AIP_DS_*_XML.zip'], 'nats', ['nats']),
             'the United Kingdom: its sources, NATS by hand with the file pattern it expects, under personal use', what='gb')
        c.eq([(view('dk')['addWillAsk']['noReader']), (view('ca')['addWillAsk']['noReader']), view('xx')], [[], ['navcan_aip'], {'zone': 'xx', 'known': False}], 'Canada says what the suite does not read yet; Denmark no longer does (SOG-0742 lot A reads its ENR 3.2: only the Faroe Islands and Greenland files stay unread: `fo` and `gl` still say Naviair); an unknown zone is `known: false`', what='noReader')
        c.eq([view('fo')['addWillAsk']['noReader'], view('gl')['addWillAsk']['noReader']], [['naviair'], ['naviair']], 'the Faroe Islands and Greenland: the Naviair files that the suite does not read', what='noReader fo gl')


@case('K185', 'Sources « indisponibles chez l\'éditeur » (DIRCAM, UK Mil; SOG-0273): the catalogue carries `unavailable` and base/cycle shelves them apart — state `unavailable`, never « late » nor « to do », absent from the next cycle\'s to-take list — and the FAA is ONE deliverable (the full subscription) whose page and file addresses follow the cycle', 'K',
      rule='SOG-0273 (12 Nov 2026, the user: the DIRCAM and UK Mil sites « cassés depuis 1 an »): a source whose publisher no longer publishes is not late and is not to be done; base/cycle gives `unavailable: [ids]`, items with `unavailable: { since }`, download state `unavailable` (why `unavailable-at-publisher`) and, for the next cycle, state `unavailable`. The catalogue (AeroCatalogue.stepsOf → unavailable { since, note[4] }) and the launcher (base_cycle.UNAVAILABLE) say the same: compared here (K183 is the page side). The FAA entry of the catalogue is the 28DaySubscription of the cycle: page …/NASR_Subscription/<date>/, file on nfdc.faa.gov.')
def k185(c):
    import datetime
    import tempfile
    from pathlib import Path
    RJ, BS, AF, DS = _mods()
    import importlib
    BC = RJ.REGISTRY[('base', 'cycle')][0].__globals__
    fn, check = RJ.REGISTRY[('base', 'cycle')]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        td = Path(td)
        data = _repo(DS, td, {})
        (data / 'sia').mkdir(parents=True)
        ctx = {**_ctx(DS, data), 'downloads': lambda: [], 'today': datetime.date(2026, 11, 12)}
        r = fn(RJ.Job('base', 'cycle', {}), check({}), ctx)
    by = {i['id']: i for i in r['items']}
    c.eq(r['unavailable'], ['ukmil'], 'the shelved source (UK Mil only: DIRCAM is read from the SIA CD), apart', what='list')
    c.eq([(by[k]['steps']['download']['state'], by[k]['why'], by[k]['unavailable']) for k in ('ukmil',)], [('unavailable', 'unavailable-at-publisher', {'since': '2025-11'})], 'never « late », never « missing »: unavailable, and since when', what='state')
    c.eq(('mora' in by, [x['id'] for x in r['local'] if x['id'] == 'mora'], all(i['regime'] != 'local' for i in r['items'])), (False, ['mora'], True), 'computed or local sources (MORA, X-Plane) are not items to do: under `local`, « quand ça change », with their date', what='local')
    nx = {i['id']: i['state'] for i in r['next']['items']}
    c.eq((nx.get('ukmil'), nx.get('sia')), ('unavailable', 'to-take'), 'the next cycle: nothing to take for them, the others unchanged', what='next')
    c.eq(BC['UNAVAILABLE'], {'ukmil': '2025-11'}, 'the launcher side of the list (K183 and the catalogue say the same)', what='py')
    c.page.goto(f'{c.base}/frame/aerodb/test/catalogue.html', wait_until='load')
    j = c.js("""() => { const C = AeroCatalogue, o = {};
      for (const id of ['dircam', 'ukmil', 'sia']) { const s = C.stepsOf(id, '2612'); o[id] = s && s.unavailable ? { since: s.unavailable.since, n4: s.unavailable.note.length === 4 } : null; }
      const f = C.stepsOf('adds', '2612');
      return { o, page: f.page.url, files: f.files.map(x => [x.name, x.url, x.verified]) }; }""")
    c.eq(j['o'], {'dircam': None, 'ukmil': {'since': '2025-11', 'n4': True}, 'sia': None}, 'the catalogue says the same: unavailable { since, note ×4 } on UK Mil only', what='catalogue')
    c.eq((j['page'], j['files']), ('https://www.faa.gov/air_traffic/flight_info/aeronav/aero_data/NASR_Subscription/2026-11-26/',
                                   [['28DaySubscription_Effective_<AAAA-MM-JJ>.zip', 'https://nfdc.faa.gov/webContent/28DaySub/28DaySubscription_Effective_2026-11-26.zip', True]]),
         'the FAA: ONE file, the full subscription of the cycle; its page and its address are those of the cycle', what='faa')


@case('K187', 'NAT routes on demand, launcher side (SOG-0263): base/update { zones: [nat], fetch: true } downloads the NAT message and builds the nat zone — the verb natEnsure() asks for; the tracks keep the validity (from, to) of their message', 'K', static=True,
      rule='SOG-0263 (12 Nov 2026): the page asks the launcher for base/update on the nat zone when the routes it holds are expired (AeroDb.natEnsure, K186). This case checks the launcher side: the arguments are admitted (zones [nat], personal [], fetch), the NAT message is downloaded, nat_tracks.json is written with the validity of the message (from, to per track), the nat zone is handed to the build; nothing else is fetched (no other zone, no cycle file).')
def k187(c):
    RJ, BS, AF, DS = _mods()
    update, check_u = RJ.REGISTRY[('base', 'update')]
    msg = json.dumps([{'transaction_type': 'NAT_TRACK', 'icao_id': 'EGGX', 'notam_number_formatted': 'EGGX1112/26', 'part_no': 1, 'start_datetime': '2026-11-12T11:30:00Z', 'end_datetime': '2026-11-12T19:00:00Z',
                       'condition_message': 'A ALPHA BRAVO 50/20\nEAST LVLS 350 360\nWEST LVLS NIL\nNAR NIL\n'}]).encode()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = _repo(DS, td, {})
        ctx = _ctx(DS, data)
        asked = []
        ctx['build'] = lambda job, a, cx: (asked.append(list(a['zones'])), {'ok': True, 'built': list(a['zones']), 'failed': []})[1]
        net = _Net(AF, {'datanat/nat.json': msg})
        arg = check_u({'zones': ['nat'], 'personal': [], 'fetch': True})
        c.ok(arg is not None, str(arg), 'the arguments of natEnsure() are admitted by base/update')
        with net:
            res = update(RJ.Job('base', 'update', {}), arg, ctx)
        f = (res.get('fetched') or {})
        doc = json.loads((data / 'sia' / 'zones' / 'nat' / 'nat_tracks.json').read_text(encoding='utf-8'))
        t = doc['tracks'][0]
        c.eq((f.get('ok'), f.get('fetched'), len(doc['tracks']), t['from'], t['to']), (True, ['nat'], 1, '2026-11-12T11:30:00Z', '2026-11-12T19:00:00Z'), 'the NAT message is taken; the track keeps the validity of its message', what='fetch')
        c.eq((asked, res.get('built')), ([['nat']], ['nat']), 'the nat zone, and only it, is handed to the build', what='build')
        c.ok(all('datanat' in u or 'nat' in u.lower() for u, _ in net.calls), str([u for u, _ in net.calls]), 'nothing else was downloaded')


@case('K189', 'A leftover built folder of a LATER cycle (built early, old parser) is not « the built cycle » of a zone: base/status follows the cycle the sources support, not the newest folder (the UK Maintenance rebuild « construite, 0 fichier écrit » stayed « pas à jour »)', 'K', static=True,
      rule='Ergonomist (12 Nov 2026, the user rebuilt the United Kingdom: « toujours pas à jour ») : data/sia/base/gb/ holds 2026-10-29 (built now, parser 28, the record says so) and 2026-11-26 (built on 9 Nov when the UAS file of 26 Nov arrived early, parser 21). base/status took the NEWEST folder as the built one: builtCycle 2026-11-26, parser-old 21 → 28, source-unbuilt, for ever, because a rebuild of the cycle 2026-10-29 never touches the 26 Nov folder. The built cycle is now the newest folder that is not later than the cycle the sources support (or the cycle in force); the later folder is not counted (it is stale only once its own cycle comes).')
def k189(c):
    RJ, BS, AF, DS = _mods()
    BA = types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__)
    ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
    status, check_s = RJ.REGISTRY[('base', 'status')]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        (data / 'sia' / 'zones' / 'gb').mkdir(parents=True)
        (data / 'sia' / 'zones' / 'gb' / 'EG_AIP_DS_FULL_20261029.xml').write_text('<x/>', encoding='utf-8')
        parser = ST.parser_version()
        for cyc, ver in (('2026-10-29', parser), ('2026-11-26', max(1, parser - 7))):
            d = data / 'sia' / 'base' / 'gb' / cyc
            d.mkdir(parents=True)
            (d / 'meta.json').write_text(json.dumps({'schema': 2, 'zone': 'gb', 'cycle': cyc, 'kind': 'meta', 'parserVersion': ver, 'data': {}}), encoding='utf-8')
            for k in BA.KINDS:
                if k != 'meta':
                    (d / f'{k}.json').write_text('{}', encoding='utf-8')
        ST.write_record(data, 'gb', cycle='2026-10-29', builtAt='2026-11-12T13:20:47Z', parserVersion=parser, personal=['nats'], inputs=ST.signature(ST.inputs_of(str(data), 'gb', {'nats'})))
        ctx = {'data': str(data), 'downloads': lambda: [], 'today': datetime.date(2026, 11, 12)}
        z = status(RJ.Job('base', 'status', {}), check_s({'zones': ['gb'], 'personal': ['nats']}), ctx)['zones']['gb']
        c.eq((z['state'], [r['code'] for r in z['reasons']], z['builtCycle']), ('up-to-date', [], '2026-10-29'), 'the cycle the sources support is built and current: the leftover 2026-11-26 folder (parser 21) is not the built cycle, the zone is up to date', what='leftover')


@case('K190', 'A source the publisher no longer publishes (UK Mil: the server cuts the TLS connection) is NOT a failure of the operation: base/fetch says it apart (`unavailable`, state `unavailable` on its line), the operation stays ok and the zone « done » (SOG-0273)', 'K', static=True,
      rule='Ergonomist (12 Nov 2026, the user rebuilt the United Kingdom: « des échecs intermédiaires »): the fetch of gb tries openAIP and UK Mil; UK Mil (ENR-5-2.pdf, last taken 6 Oct) answers SSLEOF; that was a `failed` entry, so the chain said « partial » and the zone « failed » for a source that is unavailable at the publisher and that nothing can fix. Now such a source (base_sources.UNAVAILABLE, the same list as base_cycle and the catalogue) is counted apart: the line says `unavailable` with its error and since when, `ok` stays true, the other sources count.')
def k190(c):
    RJ, BS, AF, DS = _mods()
    fetch, check_f = RJ.REGISTRY[('base', 'fetch')]
    c.eq(BS.UNAVAILABLE, RJ.REGISTRY[('base', 'cycle')][0].__globals__['UNAVAILABLE'], 'the launcher says the same in both places (cycle and fetch)', what='same list')
    geo = json.dumps({'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [-1, 51]}, 'properties': {'_id': 'a', 'name': 'X', 'country': 'GB'}}]}).encode()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = _repo(DS, td, {})
        ctx = _ctx(DS, data)
        net = _Net(AF, {'gb_asp': geo, 'gb_apt': geo, 'gb_': ('http', 404), 'aidu.mod.uk': ('os', '[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol')})
        job = RJ.Job('base', 'fetch', {})
        with net:
            res = fetch(job, check_f({'zones': ['gb'], 'personal': []}), ctx)
        c.eq((res['ok'], res['failed'], [(u['zone'], u['source'], u['since']) for u in res.get('unavailable', [])]), (True, [], [('gb', 'ukmil', '2025-11')]), 'UK Mil cut by the server: said apart, not a failure; the operation is ok', what='apart')
        line = (job.view().get('zones', {}).get('gb', {}).get('sources', {}) if hasattr(job, 'view') else {}).get('ukmil', {})
        c.ok(not line or line.get('state') == 'unavailable', str(line), 'its line says unavailable')


@case('K191', 'Persistent journal: the LAST result of pickup, fetch, build and update is kept in data/local/last_results.json when the job ends (lists capped, texts cleaned, no path of the workstation), and base/last (read-only) gives it back (SOG-0265)', 'K', static=True,
      rule='Ergonomist (12 Nov 2026): the launcher keeps ONE job in memory; the result of the previous pickup / fetch was lost as soon as another operation ran or the launcher restarted, and the country sheet could not say « le fil de la dernière opération ». Each job of the four verbs now writes its result under its verb in data/local/last_results.json (never committed): state, end, ok, reason, args and the result trimmed (50 items per list, 300 characters per text, secrets cleaned, the data folder path replaced by « data », keys starting with « _ » dropped). `base/last` reads it (no argument, read-only). Nothing is written for the other verbs, and a journal that cannot be written never stops the job.')
def k191(c):
    import time
    RJ, BS, AF, DS = _mods()
    last, check_l = RJ.REGISTRY[('base', 'last')]
    c.eq((check_l({}), check_l({'x': 1}), ('base', 'last') in RJ.READ_ONLY), ({}, None, True), 'no argument; read-only', what='check')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = _repo(DS, td, {})
        ctx = _ctx(DS, data)
        c.eq(last(RJ.Job('base', 'last', {}), {}, ctx), {'ok': True, 'results': {}}, 'no journal yet: empty', what='empty')
        jobs = RJ.Jobs(RJ.REGISTRY, ctx, min_gap={})
        geo = json.dumps({'type': 'FeatureCollection', 'features': []}).encode()
        with _Net(AF, {'de_': ('http', 404)}):
            s = jobs.start('base', 'fetch', {'zones': ['de'], 'personal': []})
            end = time.time() + 60
            v = jobs.view(s['job'])
            while v.get('state') == 'running' and time.time() < end:
                time.sleep(0.1)
                v = jobs.view(s['job'])
        time.sleep(0.2)
        doc = json.loads((data / 'local' / 'last_results.json').read_text(encoding='utf-8'))
        c.eq((sorted(doc), doc['base/fetch']['state'], doc['base/fetch']['job'] == s['job'], 'result' in doc['base/fetch']), (['base/fetch'], 'done', True, True), 'the fetch left its result under its verb', what='written')
        # the trim: caps, paths, private keys
        big = {'failed': [{'zone': f'z{i}', 'message': 'texte du lanceur ' * 60 + str(data)} for i in range(80)], '_points': [1, 2, 3], 'ok': False}
        t = jobs._trim(big)
        c.eq((len(t['failed']), t['failed'][-1], len(t['failed'][0]['message']), '_points' in t, str(data) in json.dumps(t)), (51, {'more': 30}, 300, False, False), 'lists capped at 50 (the rest counted), texts at 300, private keys and the data path gone', what='trim')
        got = last(RJ.Job('base', 'last', {}), {}, ctx)
        c.eq(sorted(got['results']), ['base/fetch'], 'base/last gives the journal back', what='read')
        s = jobs.start('base', 'ead-update', {'zones': ['de']})      # SOG-0824: no account, a zone that the EAD does not read: nothing is asked of anybody
        end = time.time() + 60
        v = jobs.view(s['job'])
        while v.get('state') == 'running' and time.time() < end:
            time.sleep(0.1)
            v = jobs.view(s['job'])
        time.sleep(0.2)
        kept = last(RJ.Job('base', 'last', {}), {}, ctx)['results']
        c.eq((sorted(kept), kept['base/ead-update']['args'], [k for k in ('plan', 'results', 'stopped') if k in kept['base/ead-update']['result']]), (['base/ead-update', 'base/fetch'], {'zones': ['de']}, ['plan', 'results', 'stopped']),
             'SOG-0824: the reading with the EAD is kept with its arguments and its result: the step of a country survives the reload of the page', what='ead-update')
        (data / 'local' / 'last_results.json').write_text('{broken', encoding='utf-8')
        c.eq(last(RJ.Job('base', 'last', {}), {}, ctx), {'ok': True, 'results': {}}, 'a broken journal: empty, no error', what='broken')


@case('K196', 'proc/eaip-fetch: « no procedure could be read » no longer loses the RUNWAYS (LFOE, SOG-0203): the aerodrome file is written without procedure (runways, charts, counts) and the job still says the failure, with `runwaysKept`', 'K', static=True,
      rule='Ergonomist / AeroDB survey 12 Nov 2026 (LFOE: « 0 page lue sur 2 », « aucune procédure lue », not even the runways): when no procedure was read the job returned failed and wrote NOTHING, so the runways read from the AD 2.12 page were lost with it and the base had no file for the aerodrome (EBBE-like records are « procEmpty », K194). Now a document that carries runways is installed with `procedures: []` (the file of the aerodrome: runways, charts, pages, formats, warnings; the index entry with zero counts); the result stays `ok: false, reason: failed` with the same message and adds `runwaysKept: true`.')
def k196(c):
    import types as _t
    RJ, BS, AF, DS = _mods()
    fn, check = RJ.REGISTRY[('proc', 'eaip-fetch')]
    G = fn.__globals__
    old = G['SOURCES']['eaip']['read']
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = _repo(DS, td, {})
        ctx = {**_ctx(DS, data)}
        doc = {'schema': 1, 'icao': 'LFOE', 'cycle': '2026-10-29', 'procedures': [], 'runways': [{'id': '04', 'length': 3001}, {'id': '22', 'length': 3001}], 'charts': {'items': [{'path': 'Cartes/LFOE/x.pdf', 'kind': 'IAC'}]}, 'warnings': [], 'formats': []}
        G['SOURCES']['eaip']['read'] = lambda env: {'docs': [doc], 'warnings': [], 'formats': [], 'dropped': []}
        try:
            res = fn(RJ.Job('proc', 'eaip-fetch', {}), check({'icao': 'LFOE'}), ctx)
        finally:
            G['SOURCES']['eaip']['read'] = old
        f = data / 'proc' / 'manual' / 'LFOE.json'
        rec = json.loads(f.read_text(encoding='utf-8')) if f.is_file() else {}
        c.eq((res.get('ok'), res.get('reason'), res.get('runwaysKept'), [r['id'] for r in rec.get('runways', [])], rec.get('procedures')), (False, 'failed', True, ['04', '22'], []),
             'no procedure read: still the failure, but the aerodrome file exists with its runways and no procedure', what='kept')
        idx = json.loads((data / 'proc' / 'manual' / 'index.json').read_text(encoding='utf-8'))['aerodromes']['LFOE']
        c.eq((idx['SID'], idx['STAR'], idx['APP']), (0, 0, 0), 'the index entry says zero procedures (the coverage lists it as procEmpty, K194)', what='index')


@case('K207', 'base/cycle.datasets: one line per OTHER dataset of the Data screen (procedures, world weather, NAT tracks, VFR points, aircraft, performance sheets) with its state (up-to-date / todo / n/a), its date and what it says of itself, read on the workstation without network (SOG-0273, Réglages)', 'K', static=True,
      rule='Réglages (12 Nov 2026, Data screen redesign): the header « Cycle AIRAC 2611 · n done on m » and the single « Tout mettre à jour » cover the other sets too. Each set tells what it already knows of itself: procedures — the newest CIFP cycle (data/proc/<cycle>/index.json) against the cycle in force, the aerodromes read by hand; world weather — the GFS run and build time of data/weather/world/index.json (« old » beyond 12 h: a run every 6 h); NAT tracks — the end of validity of their messages (« expired »); VFR points, aircraft, performance sheets — a file and its date, no due date (`n/a`). An absent set is `todo` with `why: absent`. The failure of the last operation comes from `base/last`.')
def k207(c):
    import datetime
    import tempfile
    import time as _t
    from pathlib import Path
    RJ, BS, AF, DS = _mods()
    fn, check = RJ.REGISTRY[('base', 'cycle')]
    now = _t.time()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        (data / 'sia').mkdir(parents=True)
        ctx = {'data': str(data), 'downloads': lambda: [], 'today': datetime.date(2026, 11, 12)}
        ds = lambda: {d['id']: d for d in fn(RJ.Job('base', 'cycle', {}), check({}), ctx)['datasets']}
        empty = ds()
        c.eq(({k: (v['state'], v.get('why')) for k, v in empty.items()}, [len(v['label']) for v in empty.values()]), ({k: ('todo', 'absent') for k in ('procedures', 'weather', 'nat', 'vfr', 'aircraft', 'sheets')}, [4] * 6), 'nothing on the workstation: every set is todo / absent, with its four-language label', what='empty')
        w = lambda rel, obj: (rel.parent.mkdir(parents=True, exist_ok=True), rel.write_text(json.dumps(obj), encoding='utf-8'))
        w(data / 'proc' / '2026-10-29' / 'index.json', {'schema': 1, 'aerodromes': {'KATL': {'reader': 1}, 'KJFK': {'reader': 1}}})      # SOG-0864: stamped entries (an unstamped index is stale)
        # SOG-0428 (8dc6c032c): a terrain read by hand is up to date when its record says the cycle in force — one of unknown cycle is not
        w(data / 'proc' / 'manual' / 'index.json', {'schema': 1, 'aerodromes': {'LFBO': {'cycle': '2026-10-29'}}})
        w(data / 'weather' / 'world' / 'index.json', {'schema': 1, 'run': int(now) - 7200, 'built': int(now) - 3600})
        end = datetime.datetime.fromtimestamp(now - 86400, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        w(data / 'sia' / 'zones' / 'nat' / 'nat_tracks.json', {'tracks': [], 'messages': [{'to': end}]})
        w(data / 'sia' / 'vfr' / 'index.json', {'schema': 2, 'generatedAt': '2026-11-10T10:28:38+00:00', 'aerodromes': [{'ad': 'LFAB'}, {'ad': 'LFAC'}]})
        (data.parent / 'x').mkdir()
        w(data / 'AircraftDB' / 'aircraft_db.js', {})
        w(data / 'planner' / 'flight_performance_database_merged.fpdb.json', {})
        full = ds()
        c.eq((full['procedures']['state'], full['procedures']['cycle'], full['procedures']['counts'], full['weather']['state'], full['nat']['state'], full['nat']['why'], full['vfr']['state'], full['vfr']['counts'], full['aircraft']['state'], full['sheets']['state']),
             ('up-to-date', '2026-10-29', {'cifp': 2, 'eaip': 1}, 'up-to-date', 'todo', 'expired', 'n/a', {'aerodromes': 2}, 'n/a', 'n/a'),
             'procedures: CIFP cycle 2026-10-29 = the cycle in force; weather built an hour ago; NAT messages ended yesterday = todo / expired; VFR, aircraft, sheets: a date and no due date', what='full')
        w(data / 'weather' / 'world' / 'index.json', {'schema': 1, 'run': int(now) - 90000, 'built': int(now) - 86400})
        w(data / 'proc' / '2026-10-29' / 'index.json', {'schema': 1, 'aerodromes': {'KATL': {}}})
        (data / 'proc' / 'manual' / 'index.json').unlink()
        old = fn(RJ.Job('base', 'cycle', {}), check({}), {**ctx, 'today': datetime.date(2026, 11, 27)})['datasets']
        o = {d['id']: d for d in old}
        c.eq((o['weather']['state'], o['weather']['why'], o['procedures']['state'], o['procedures']['why']), ('todo', 'old', 'todo', 'older-than-cycle'), 'weather built a day ago is old; the CIFP cycle of 29 Oct while the 26 Nov cycle is in force (nothing read by hand): procedures todo / older-than-cycle', what='late')


@case('K213', 'UK Mil stays « indisponible chez l\'éditeur » and the catalogue says what that costs, in four languages (SOG-0273 point 5): what is missing = the zones of the MILITARY AIP (low flying, tactical areas, naval training); what is already covered by the NATS set = the exercise and training areas of the CIVIL AIP', 'K', tags=('aerodb',), phone=False,
      rule='Ergonomist 12 Nov 2026 (evening): measured on the cycle of 29 Oct 2026, none of the 56 areas of the military ENR 5.2 (26 low-flying areas, 30 tactical areas by levels, 1 naval training area) is in the NATS set (0/56 by designator, 0/56 by name, 5/56 by outline at 0.7 and over, all coincidences with FIR / TMA / R), while the NATS set carries the AIAA, MTA, AARA and TRA of the civil AIP. No reader of the civil PDF. The four texts say both halves and name the NATS set.')
def k213(c):
    c.page.goto(f'{c.base}/frame/aerodb/test/catalogue.html', wait_until='load')
    n = c.js("() => AeroCatalogue.stepsOf('ukmil', '2612').unavailable.note")
    want = [('AIP militaire', 'AIP civil'), ('military AIP', 'civil AIP'), ('Militär-AIP', 'zivilen AIP'), ('AIP militar', 'AIP civil')]
    c.eq([len(n)] + [all(w in t for w in ws) and 'NATS' in t for t, ws in zip(n, want)], [4, True, True, True, True],
         'the four notes name the military AIP as what is missing and the civil AIP as what NATS already covers', what='texts')
    c.eq(len({t for t in n}), 4, 'four distinct texts (no language left in another)', what='distinct')


@case('K217', 'The GeoNames extract (shared/carto/villes_geonames.csv) holds the inhabited places of Portugal and Ireland as it does for the other countries of the zones, and nothing in it is malformed (SOG-0102): at least 900 towns for PT and 500 for IE, every row with a finite latitude and longitude in range, an integer population and a known country', 'K', static=True,
      rule='Ergonomist 12 Nov 2026 (roadmap pass, SOG-0102): the extract held 2 towns for Portugal and 43 for Ireland (DECISIONS, 22 Oct) while the criterion of the other countries is the inhabited places (class P) of 500 inhabitants and more (cities500); tools/update_cities_geonames.py PT IE refills them from the GeoNames country extracts (same host as the catalogue, CC BY 4.0). A compiled file never carries a non-finite number.')
def k217(c):
    import csv
    import math
    with open(ROOT / 'shared' / 'carto' / 'villes_geonames.csv', encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    n = {}
    for r in rows:
        n[r['country']] = n.get(r['country'], 0) + 1
    c.ok(n.get('PT', 0) >= 900 and n.get('IE', 0) >= 500, str({k: n.get(k, 0) for k in ('PT', 'IE')}), 'Portugal holds at least 900 towns and Ireland at least 500 (500 inhabitants and more, as the other countries)')
    bad = []
    for r in rows:
        try:
            la, lo, p = float(r['lat']), float(r['lon']), int(r['population'])
            ok = math.isfinite(la) and math.isfinite(lo) and -90 <= la <= 90 and -180 <= lo <= 180 and p >= 0 and len(r['country']) == 2 and r['name'].strip() and '�' not in r['name']
        except (ValueError, TypeError, KeyError):
            ok = False
        if not ok:
            bad.append(r.get('geonameid'))
    c.ok(not bad, str(bad[:5]), 'every row has a finite latitude and longitude in range, an integer population, a two-letter country and a readable name')
    ids = [r['geonameid'] for r in rows]
    c.ok(len(ids) == len(set(ids)), str(len(ids) - len(set(ids))), 'no geonameid twice (the refill replaced the rows of the two countries, it did not add to them)')


@case('K243', 'Iceland (Avians eAIP, SOG-0368): the edition is READ on the editions page (date AAAA_MM_JJ in an absolute link), the list of route pages is READ in menu.html (one page per route, names with spaces), requests one at a time with a pause and a size bound, stop at the first refusal of the host, a missing page is said with its address, « n pages lues sur m » is written; the pages saved by hand are the fallback; shapes of the real site, invented points', 'K', static=True,
      rule='User report 16 Nov 2026 (SIG-2065df6937: « la récupération AVIANS échoue ») and the ergonomist\'s reading of the site the same morning: the profile `is` of SOG-0240 had GUESSED addresses (`/html/eAIP/`, `AAAA-MM-JJ`, `BI-ENR-4.4-en-GB.html`) and a title check « AIP for ICELAND » that no page has (the real pages have no <title>); the real forms: the editions page links absolutely « https://eaip.isavia.is/A_10-2026_2026_10_29/ » (the date as AAAA_MM_JJ in the segment, either host), the pages are under <edition>/eAIP/, the summary is menu.html, the names carry SPACES (« BI-ENR 4.4-en-GB.html »), ENR 3.1 / 3.3 / 3.4 are NIL and the ENR 3.2 is ONE PAGE PER ROUTE (31, named in menu.html); their tables have no Table-row-type classes (one row per point in ENR 4.4, a point row then a leg row per point in a route page). tools/avians_eaip.py reads those forms, tools/avians_site.py takes them (one request at a time, 0.5 s pause, bounds per page, stop at the first refusal, 404 said with its address, the count written), base_upload.recognise takes pages saved by hand by their CONTENT, aero_fetch.avians falls back on them. Tested on a FAKE network that serves the REAL forms of addresses with INVENTED points (no page of Avians is copied); the real network was not tried by the session: the first « Mettre à jour » of the user is the real test')
def k243(c):
    import datetime
    import json
    import os
    import sys
    import tempfile
    import urllib.error
    from pathlib import Path
    sys.path.insert(0, str(ROOT / 'tests' / 'v3'))
    RJ, BS, AF, DS = _mods()
    import aero_cycles as C
    import avians_eaip as A
    import avians_fixture as F
    import avians_site as S
    import base_upload as BU
    today = datetime.date(2026, 11, 16)
    found = A.editions(F.EDITIONS)
    c.eq(found, [('2026-10-29', 'A_10-2026_2026_10_29'), ('2026-11-26', 'A_11-2026_2026_11_26')], 'the editions are the LINKS of the page (absolute, either host, the date AAAA_MM_JJ in the segment); the undated link is not an edition', what='editions')
    c.eq((A.pick_edition(found, today), A.pick_edition(found, datetime.date(2026, 11, 26))[0], A.pick_edition(found, datetime.date(2026, 1, 1))), (('2026-10-29', F.BASE), '2026-11-26', None),
         'the edition in force is the most recent not after today (the 26 Nov waits); its base is the link\'s segment under https://eaip.avians.is/ + « eAIP/ » (both hosts serve it); none before the first', what='pick')
    hostile = ('<a href="https://evil.example/A_10-2026_2026_10_29/">x</a><a href="https://eaip.avians.is/A_10-2026_2026_10_29/?x=1">q</a><a href="http://eaip.avians.is/A_10-2026_2026_10_29/">h</a><a href="https://eaip.avians.is:8443/A_10-2026_2026_10_29/">p</a>'
               '<a href="https://eaip.avians.is/A_10-2026_2026_13_29/">bad date</a><a href="https://eaip.avians.is/x/../A_10-2026_2026_10_29/">dd</a><a href="https://eaip.avians.is/A_10-2026_2026_10_29/BI.html">deeper</a><a href="https://u:p@eaip.avians.is/A_10-2026_2026_10_29/">u</a>')
    c.eq(A.editions(hostile), [], 'another host, a parameter, http, a port, an impossible date, « .. », a deeper path or credentials are never an edition', what='hostile')
    c.eq(A.page_url(F.BASE, 'BI-ENR 3.2 UT587-en-GB.html'), F.BASE + 'BI-ENR%203.2%20UT587-en-GB.html', 'the names have SPACES: encoded in the address', what='url')
    c.eq(A.route_names(F.menu()), ['BI-ENR 3.2 UT587-en-GB.html', 'BI-ENR 3.2 Y23-en-GB.html', 'BI-ENR 3.2 Y25-en-GB.html'], 'the route pages are READ in the summary (English pages only, one per route, space or %20, anchors dropped, no duplicate); ENR 3.1 and the others are not routes', what='menu')
    c.eq(len(A.route_names(F.menu(tuple(f'Y{i}' for i in range(100))))), 100, 'a summary with 100 routes is fine', what='100')
    try:
        A.route_names(F.menu(tuple(f'Y{i}' for i in range(101))))
        got = None
    except ValueError as e:
        got = str(e)
    c.ok(got and '100' in got, str(got), 'more than 100 route pages in the summary: refused (not the summary expected)')
    c.eq(A.route_names(F.menu((), extra='<a href="BI-ENR 3.2 ../../x-en-GB.html">x</a><a href="BI-ENR 3.2 ut1-en-GB.html">y</a><a href="https://evil.example/BI-ENR 3.2 Y1-en-GB.html">z</a><a href="BI-ENR 3.2 Y1-en-GB.html.exe">w</a>')), [], 'a name that is not strictly « BI-ENR 3.2 <route>-en-GB.html » (a path, lower case, another host, a suffix) is never a page to take', what='strict names')
    # SOG-0368 (refus de l'utilisateur, 16 nov) : le VRAI sommaire écrit ses liens entre APOSTROPHES (130 liens ENR 3.2, aucun entre guillemets) ; la page affichée n'était pas sa source
    real = ("<html><body><div class='menu'><a href='BI-ENR 3.1-en-GB.html#ENR-3.1'>ENR 3.1</a>"
            "<a href='BI-ENR 3.2 UT587-is-IS.html#ENR-3.2-UT587' title='x'>UT587</a><a href='BI-ENR 3.2 UT587-en-GB.html#ENR-3.2-UT587' title='x'>UT587</a><a href='BI-ENR 3.2 UT587-en-GB.html#ENR-3.2-UT587-1'>UT587</a>"
            "<a  href = 'BI-ENR%203.2%20Y688-en-GB.html'>Y688</a><a href=\"BI-ENR 3.2 Y23-en-GB.html#ENR-3.2-Y23\">Y23</a><a href='BI-ENR 3.2 Y25-en-GB.html\">bad</a></div></body></html>")
    c.eq(A.route_names(real), ['BI-ENR 3.2 UT587-en-GB.html', 'BI-ENR 3.2 Y23-en-GB.html', 'BI-ENR 3.2 Y688-en-GB.html'],
         'the REAL summary writes its links between APOSTROPHES (href = « BI-ENR 3.2 UT587-en-GB.html#ENR-3.2-UT587 » between apostrophes): both forms are read, the English pages only, one per route, anchors dropped, a quote not closed by its own kind is not a link', what='apostrophes')
    c.eq(A.editions(F.EDITIONS.replace('"', "'")), found, 'the page of the editions, with its links between apostrophes, gives the same editions', what='editions apostrophes')
    c.eq((A.designator_of("<table class='table ENR_3_2_UT587 x'><tr/></table>"), A.designator_of('<table class="ENR_3_2_Y23"></table>'), A.designator_of("<table class='ENR_4_4'></table>")), ('UT587', 'Y23', None),
         'a route page is recognised by the class of its table, whichever quotes the page uses', what='designator apostrophes')
    pts = A.parse_points(F.points_page())
    c.eq((len(pts), pts[0]), (20, {'id': 'ABETU', 'lat': 66.319444, 'lon': -23.160556, 'remarks': 'IAF BIIS'}), 'ENR 4.4: one row per point (`<tr id="…ENR44">`, no class), the name, the coordinates « 661910N 0230938W »', what='points')
    r, segs = A.parse_route(F.UT587)
    c.eq((r, len(segs), segs[0]['a']['id'], segs[0]['b']['id'], segs[0]['lower'], segs[0]['upper'], segs[0]['nm'], segs[0]["trk"]), ('UT587', 3, 'ABIBA', 'LILGO', 19500, 28500, 30.5, 338),
         'a route page: the point rows then the leg rows (nested tables flattened): the limits upper first, the true track, the distance', what='route')
    c.eq((segs[1]['b']['id'], segs[2]['a']['id']), ('QQ', 'QQ'), 'a beacon named « NAME NDB \'QQ\' » has the code between apostrophes as its identifier', what='beacon')
    c.eq(A.parse_route(F.Y23)[1][0]['lower'], 5000, 'a limit in feet (« 5000 ft »)', what='feet')
    c.eq((A.recognise(F.points_page()), A.recognise(F.UT587), A.recognise('<html><body>x</body></html>')), (('points', None), ('route', 'UT587'), None), 'a page is recognised by its CONTENT, whatever its name: ENR 4.4, a route page, another page nothing', what='recognise')
    try:
        A.tables('<table>' * 20 + '</table>' * 20)
        got = None
    except ValueError as e:
        got = str(e)
    c.ok(got and 'profonds' in got, str(got), 'tables nested too deep: refused (an untrusted page)')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        folder = data / 'sia' / 'zones' / 'is'
        (data / 'local' / 'upload').mkdir(parents=True)
        pauses, limits = [], []
        ED = 'https://eaip.avians.is/'
        # the fake network matches by « part of the address »: the specific pages first, the editions page (a prefix of every address) last, the overrides before all
        site = lambda **over: {**{k: v for k, v in F.SITE.items() if k != ED}, ED: F.SITE[ED], **over}
        orig_pause = AF._pause
        AF._pause = lambda s: pauses.append(s)
        try:
            with _Net(AF, site()) as net:
                real = AF.get
                AF.get = lambda url, since=None, absent_ok=False, copy=None, limit=None: (limits.append(limit), real(url, since, absent_ok, copy))[1]
                out, err = AF.avians(str(data), today=today)
                AF.get = real
            urls = [u for u, _ in net.calls]
            c.eq((err, [(f['name'], f['edition'], f['unchanged'], f['pages']) for f in out]), ([], [('avians_is_enr_20261029.geojson', '2026-10-29', False, {'read': 3, 'of': 3})]), 'written under the date of the edition in the link, with the count « 3 pages read of 3 »', what='written')
            c.eq(urls, [ED, F.BASE + 'menu.html', F.BASE + 'BI-ENR%204.4-en-GB.html'] + [F.BASE + f'BI-ENR%203.2%20{d}-en-GB.html' for d in ('UT587', 'Y23', 'Y25')], 'the requests: the editions page, the summary, the ENR 4.4, then each route page, ONE at a time, nothing else (no guessed address)', what='requests')
            c.eq((limits, len(pauses), set(pauses)), ([1048576, 16 * 1048576, 4 * 1048576, 4 * 1048576, 4 * 1048576, 4 * 1048576], 4, {S.PAUSE_S}), 'a size bound per request (1 Mo, 16 Mo for the summary, 4 Mo a page) and a pause before the ENR 4.4 and each route page', what='bounds')
            g = json.loads((folder / 'avians_is_enr_20261029.geojson').read_text(encoding='utf-8'))
            routes = sorted({f['properties']['route'] for f in g['features'] if f['properties'].get('sog') == 'airway'})
            c.eq((routes, sum(1 for f in g['features'] if f['properties'].get('sog') == 'airway'), g['pages'], g['issue']), (['UT587', 'Y23', 'Y25'], 6, {'read': 3, 'of': 3}, '2026-10-29'), 'the routes of the three pages (6 legs) are in the file, and the count', what='geojson')
            # the second pass: the complete file is there: one request
            pauses.clear()
            with _Net(AF, site()) as net2:
                out2, err2 = AF.avians(str(data), today=today)
            c.eq((err2, [f['unchanged'] for f in out2], len(net2.calls)), ([], [True], 1), 'a COMPLETE edition already there is not read again: one request (the editions page)', what='unchanged')
            # a missing page (404): said with its address, the others kept, the count written
            os.remove(folder / 'avians_is_enr_20261029.geojson')
            gone = site(**{F.BASE + 'BI-ENR%203.2%20Y23-en-GB.html': ('http', 404)})
            with _Net(AF, gone) as net3:
                out3, err3 = AF.avians(str(data), today=today)
            c.eq((err3, out3[0]['pages']['read'], out3[0]['pages']['of'], out3[0]['pages']['missing'], len(net3.calls)), ([], 2, 3, [F.BASE + 'BI-ENR%203.2%20Y23-en-GB.html'], 6), 'a page that is missing (404) is said with its address, the other pages are kept, the host is not stopped (all six requests)', what='404')
            c.eq(json.loads((folder / 'avians_is_enr_20261029.geojson').read_text(encoding='utf-8'))['pages'], {'read': 2, 'of': 3, 'missing': [F.BASE + 'BI-ENR%203.2%20Y23-en-GB.html']}, 'the count is written in the file', what='count written')
            with _Net(AF, site()) as net4:
                out4, err4 = AF.avians(str(data), today=today)
            c.eq((out4[0]['pages'], out4[0]['unchanged'], len(net4.calls)), ({'read': 3, 'of': 3}, False, 6), 'an INCOMPLETE file does not stop the next pass: every page is read again and the file is completed', what='completed')
            # a refusal of the host (429): stop at once, nothing more asked, what was read is kept and said
            os.remove(folder / 'avians_is_enr_20261029.geojson')
            refuse = site(**{F.BASE + 'BI-ENR%203.2%20Y23-en-GB.html': ('http', 429)})
            with _Net(AF, refuse) as net5:
                out5, err5 = AF.avians(str(data), today=today)
            asked = [u for u, _ in net5.calls]
            c.eq((err5, out5[0]['pages']['read'], out5[0]['pages']['of'], 'Y25' in ' '.join(asked), '429' in out5[0].get('stopped', '')), ([], 1, 3, False, True), 'the first refusal of the host (429) STOPS the taking: the last page is never asked, the page already read is kept, the refusal is said', what='429')
            # the site does not answer at all: nothing written, the address tried is said, the hand fallback is offered
            shutil_target = folder / 'avians_is_enr_20261029.geojson'
            os.remove(shutil_target)
            with _Net(AF, {'eaip.avians.is': ('os', 'timed out')}):
                out6, err6 = AF.avians(str(data), today=today)
            c.ok(out6 == [] and err6 and 'https://eaip.avians.is/' in err6[0] and 'rien n’a été écrit' in err6[0] and 'déposer à la main' in ' '.join(err6) and os.listdir(folder) == [], str(err6), 'the site does not answer: nothing written (no partial file), the address tried is said, the pages saved by hand are offered')
            # the pages saved by hand: recognised by their CONTENT (the name of the file chosen does not matter), then read when the site fails
            up = data / 'local' / 'upload'
            names = {}
            for label, text in (('ENR 4.4', F.points_page()), ('UT587', F.UT587), ('Y25', F.Y25), ('other', '<html><body><p>not a page of the AIP</p></body></html>')):
                f = Path(td) / f'{label}.html'
                f.write_text(text, encoding='utf-8')
                try:
                    names[label] = BU.recognise(str(f), 'whatever name I gave.html')
                except BU.Refused as e:
                    names[label] = e.reason
            c.eq([(k, v['source'], v['zone'], v['name']) if isinstance(v, dict) else (k, v) for k, v in names.items()],
                 [('ENR 4.4', 'avians', 'is', 'avians_is_enr_4.4.html'), ('UT587', 'avians', 'is', 'avians_is_enr_3.2_UT587.html'), ('Y25', 'avians', 'is', 'avians_is_enr_3.2_Y25.html'), ('other', 'unrecognised')],
                 'the upload recognises an ENR 4.4 page and a route page by their CONTENT and gives them a canonical name; another HTML page is « unrecognised »', what='upload')
            # SOG-0368 (refus de l'utilisateur) : le PDF d'Avians (BI-ENR 4.4.pdf, BI-ENR 3.2 <route>.pdf) reste refusé (pas de second lecteur pour un repli), mais la phrase dit QUOI déposer : la PAGE
            pdf = Path(td) / 'enr.pdf'
            pdf.write_bytes(b'%PDF-1.4 x')
            said = {}
            for hint in ('BI-ENR 4.4.pdf', 'BI-ENR 3.2 UT587-en-GB.pdf', 'BI-ENR 3.2 UT587 (2).pdf', 'other.pdf'):
                try:
                    BU.recognise(str(pdf), hint)
                    said[hint] = None
                except BU.Refused as e:
                    said[hint] = (e.reason, 'PAGE' in e.message and 'Enregistrer sous' in e.message and 'PDF' in e.message)
            c.eq(said, {'BI-ENR 4.4.pdf': ('unrecognised', True), 'BI-ENR 3.2 UT587-en-GB.pdf': ('unrecognised', True), 'BI-ENR 3.2 UT587 (2).pdf': ('unrecognised', True), 'other.pdf': ('unrecognised', False)},
                 'a PDF of the Avians eAIP stays refused, with a sentence that says what to deposit (the PAGE: open it by the link of the card, then Save as); any other PDF keeps the general refusal', what='avians pdf')
            bom = Path(td) / 'bom.html'
            bom.write_bytes(b'\xef\xbb\xbf' + F.UT587.encode('utf-8'))
            c.eq(BU.recognise(str(bom), 'x.html')['name'], 'avians_is_enr_3.2_UT587.html', 'a page saved with a byte-order mark is recognised too', what='bom')
            for n, text in (('avians_is_enr_4.4.html', F.points_page()), ('avians_is_enr_3.2_UT587.html', F.UT587), ('avians_is_enr_3.2_Y25.html', F.Y25), ('avians_is_enr_3.2_Y23.html', '<html>garbage under a canonical name</html>')):
                (up / n).write_text(text, encoding='utf-8')
            with _Net(AF, {'eaip.avians.is': ('os', 'timed out')}):
                out7, err7 = AF.avians(str(data), today=today)
            c.eq((err7, out7[0]['from'], out7[0]['datedBy'], out7[0]['pages'], out7[0].get('edition'), out7[0]['deposited'] == min(datetime.date.today(), today).isoformat(), out7[0]['name'].startswith('avians_is_enr_dep_')), ([], 'pages déposées', 'file', {'read': 2, 'of': 2}, None, True, True),
                 'the site fails: the pages deposited by hand are read (a file under a canonical name that is not a page is ignored: re-recognised by its content); the entry has NO edition (the pages do not say theirs): `deposited` is the date of the deposit, `datedBy: file`, and the file is not named like an edition',
                 what='hand')
        finally:
            AF._pause = orig_pause
    c.eq((C.cycled('zones/is/avians_is_enr_20261029.geojson'), C.CYCLED.get('avians'), 'avians' in C.PERSONAL_CYCLED), (('avians', '2026-10-29'), 'is', True), 'the date of the file is its cycle, the source is personal-licence (the box stays required: the licence of Avians is not read)', what='cycle')
    import eaip_annexe15 as E
    c.eq(sorted(E.PROFILES['is']), ['host', 'hosts', 'label', 'name', 'source', 'zone'], 'the profile no longer holds the guessed addresses, the title or the page names', what='profile')
    z = (ROOT / 'shared' / 'aero_zones.js').read_text(encoding='utf-8')
    cat = (ROOT / 'frame' / 'aerodb' / 'catalogue.js').read_text(encoding='utf-8')
    c.ok("avians: {" in z and "is: ['avians']" in z and "provider: 'avians'" in z and "personal: 'licence'" in z[z.index('avians: {'):z.index('avians: {') + 1600] and "id: 'avians'" in cat and "is: 'avians'" in (ROOT / 'frame' / 'aerodb' / 'aerodb.js').read_text(encoding='utf-8'),
         'wiring', 'the page\'s catalogue, the catalogue of sources and the cycled zones all hold the source and its zone')
    # the size bound of a request
    class Resp:
        def __init__(self, n, declared=True):
            self.headers = {'Content-Length': str(n)} if declared else {}
            self.left = n

        def read(self, k):
            k = min(k, self.left)
            self.left -= k
            return b'x' * k
    c.eq(len(AF._body(Resp(1000), 2000)), 1000, 'a response under the bound is read', what='body')
    for declared in (True, False):
        try:
            AF._body(Resp(3 * 1048576, declared), 2 * 1048576)
            got = None
        except AF.TooLarge:
            got = 'TooLarge'
        c.eq(got, 'TooLarge', f'a response over the bound of the request is refused ({"declared" if declared else "counted while reading"}); the bound never goes above the general one', what=f'bound {declared}')

@case('K279', 'Iceland (Avians), what is written (SOG-0368, Sécurisation 16 Nov 2026): a deposit by hand has NO edition (its date is the date of the DEPOSIT, capped at today, `datedBy: file`, a file that is not named like an edition so no cycle) and never replaces an edition taken from the site; a PARTIAL taking (a refusal in the middle) is written only if nothing better is there and removes no previous edition; digits are 0-9 only; the deposit holds 100 routes at most', 'K', static=True,
      rule='Sécurisation, review of SOG-0368 (relayed by the ergonomist, 16 Nov 2026): the date of a deposit is the date of the FILE (os.replace), so a page of 2024 deposited today became « the edition of today », dated the current cycle with no alert, and the clean-up could replace a MORE RECENT edition taken from the site; a refusal in the middle wrote a partial file then removed the previous COMPLETE edition; « UT٥٨٧ » (Arabic digits) was recognised. A deposit is never proof of freshness (ergonomist: « déposé le …, édition non connue », never « à jour »).')
def k279(c):
    import datetime
    import json
    import os
    import sys
    import tempfile
    from pathlib import Path
    sys.path.insert(0, str(ROOT / 'tests' / 'v3'))
    RJ, BS, AF, DS = _mods()
    import aero_cycles as C
    import avians_eaip as A
    import avians_fixture as F
    today = datetime.date(2026, 11, 16)
    ED = 'https://eaip.avians.is/'
    site = lambda **over: {**{k: v for k, v in F.SITE.items() if k != ED}, ED: F.SITE[ED], **over}
    Y23 = F.BASE + 'BI-ENR%203.2%20Y23-en-GB.html'
    Y25 = F.BASE + 'BI-ENR%203.2%20Y25-en-GB.html'
    down = {'eaip.avians.is': ('os', 'timed out')}
    # the digits are 0-9 only
    arabic = 'UT٥٨٧'
    c.eq((A.DESIGNATOR.fullmatch(arabic), A.DESIGNATOR.fullmatch('UT587') is not None, A.EDITION_SEG.search('A_10-2026_٢٠٢٦_10_29'), A.DEPOSIT.fullmatch(f'avians_is_enr_3.2_{arabic}.html'),
          A.designator_of(F.UT587.replace('ENR_3_2_UT587', f'ENR_3_2_{arabic}')), A.recognise(F.UT587.replace('UT587', arabic))), (None, True, None, None, None, None),
         'Arabic-Indic digits are not a designator, an edition segment or a deposit name (re.ASCII); a page whose designator is written with them is not recognised', what='ascii')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        folder = data / 'sia' / 'zones' / 'is'
        up = data / 'local' / 'upload'
        up.mkdir(parents=True)

        def deposit(extra=()):
            for n, text in (('avians_is_enr_4.4.html', F.points_page()), ('avians_is_enr_3.2_UT587.html', F.UT587), ('avians_is_enr_3.2_Y25.html', F.Y25), *extra):
                (up / n).write_text(text, encoding='utf-8')
        orig_pause = AF._pause
        real_avians = AF.avians
        AF._pause = lambda s: None
        try:
            # a deposit dated in the FUTURE (clock, copy) is capped at today; no edition, no cycle
            deposit()
            future = datetime.datetime(2027, 6, 1).timestamp()
            for f in up.iterdir():
                os.utime(f, (future, future))
            ent, err = A.from_deposit([str(up)], today)
            c.eq((err, ent[0]['deposited'], ent[0].get('edition'), ent[0]['datedBy'], ent[0]['name']), ([], '2026-11-16', None, 'file', 'avians_is_enr_dep_20261116.geojson'),
                 'the date of a deposit is the date of the DEPOSIT, capped at today (a file of 2027 is not the edition of 2027); no `edition` (the pages do not say theirs); the file is named « avians_is_enr_dep_… », not like an edition', what='future')
            c.eq((C.cycled('zones/is/avians_is_enr_dep_20261116.geojson'), C.cycled('zones/is/avians_is_enr_20261029.geojson')), (None, ('avians', '2026-10-29')),
                 'the file of a deposit has NO cycle (never « up to date »), the file of an edition taken from the site has its cycle', what='cycle')
            # the deposit is written
            with _Net(AF, down):
                out, err = AF.avians(str(data), today=today)
            c.eq((err, out[0]['datedBy'], out[0]['deposited'], sorted(os.listdir(folder))), ([], 'file', '2026-11-16', ['avians_is_enr_dep_20261116.geojson']), 'a deposit by hand is written under its own name', what='dep written')
            # the site answers: the edition replaces the deposit (the zone holds ONE of them)
            with _Net(AF, site()):
                out, err = AF.avians(str(data), today=today)
            c.eq((err, out[0]['pages'], sorted(os.listdir(folder))), ([], {'read': 3, 'of': 3}, ['avians_is_enr_20261029.geojson']), 'a complete taking from the site removes the deposit: one file, the edition', what='site over dep')
            # a deposit NEVER replaces an edition taken from the site
            with _Net(AF, down):
                out, err = AF.avians(str(data), today=today)
            c.ok(out == [] and err and 'ne la remplacent pas' in err[0] and sorted(os.listdir(folder)) == ['avians_is_enr_20261029.geojson'], str(err), 'the site fails, pages are deposited: the edition taken from the site stays (said), no deposit file is written')
            # a PARTIAL taking: nothing better is there -> written
            os.remove(folder / 'avians_is_enr_20261029.geojson')
            refuse23 = site(**{Y23: ('http', 429)})
            with _Net(AF, refuse23):
                out, err = AF.avians(str(data), today=today)
            c.eq((err, out[0]['pages'], os.listdir(folder)), ([], {'read': 1, 'of': 3}, ['avians_is_enr_20261029.geojson']), 'a partial taking is written when nothing better is there', what='partial alone')
            refuse25 = site(**{Y25: ('http', 429)})
            with _Net(AF, refuse25):
                out, err = AF.avians(str(data), today=today)
            c.eq((err, out[0]['pages']['read']), ([], 2), 'the same edition, more complete: the partial file is replaced', what='partial more')
            with _Net(AF, refuse23):
                out, err = AF.avians(str(data), today=today)
            c.ok(out == [] and err and 'gardé' in err[0], str(err), 'the same edition, LESS complete (read 1, 2 are there): refused, said, nothing written')
            c.eq(json.loads((folder / 'avians_is_enr_20261029.geojson').read_text(encoding='utf-8'))['pages']['read'], 2, 'the more complete file is still there', what='kept more')
            # an older COMPLETE edition: a partial new edition removes nothing and is not written; a complete one removes it
            old = folder / 'avians_is_enr_20260903.geojson'
            old.write_text('{"type":"FeatureCollection","features":[],"pages":{"read":3,"of":3}}', encoding='utf-8')
            os.remove(folder / 'avians_is_enr_20261029.geojson')
            with _Net(AF, refuse25):
                out, err = AF.avians(str(data), today=today)
            c.ok(out == [] and err and sorted(os.listdir(folder)) == ['avians_is_enr_20260903.geojson'], str(err), 'a refusal in the middle with an older COMPLETE edition there: the older edition stays, the partial one is not written')
            with _Net(AF, site()):
                out, err = AF.avians(str(data), today=today)
            c.eq((err, out[0]['pages'], sorted(os.listdir(folder))), ([], {'read': 3, 'of': 3}, ['avians_is_enr_20261029.geojson']), 'a COMPLETE taking removes the previous editions', what='complete removes')
            # an edition more recent than the one taken is never removed
            newer = folder / 'avians_is_enr_20270101.geojson'
            newer.write_text('{"type":"FeatureCollection","features":[],"pages":{"read":3,"of":3}}', encoding='utf-8')
            os.remove(folder / 'avians_is_enr_20261029.geojson')
            with _Net(AF, site()):
                out, err = AF.avians(str(data), today=today)
            c.ok(newer.exists(), str(err), 'a taking of an OLDER edition never removes a more recent file')
            # a PARTIAL file from the site does not block a COMPLETE deposit (audit 217); a complete one still does
            for f in folder.iterdir():
                f.unlink()
            with _Net(AF, refuse23):
                AF.avians(str(data), today=today)
            c.eq(sorted(os.listdir(folder)), ['avians_is_enr_20261029.geojson'], 'setup: a partial file taken from the site (1 page of 3)', what='setup partial')
            with _Net(AF, down):
                out, err = AF.avians(str(data), today=today)
            c.eq((err, out[0]['datedBy'], sorted(os.listdir(folder))), ([], 'file', ['avians_is_enr_dep_20261116.geojson']),
                 'the deposit (complete) replaces the partial file of the site: one file in the zone, so the builder reads the deposit only', what='partial site replaced')
            with _Net(AF, site()):
                AF.avians(str(data), today=today)
            with _Net(AF, down):
                out, err = AF.avians(str(data), today=today)
            c.ok(out == [] and err and 'ne la remplacent pas' in err[0] and sorted(os.listdir(folder)) == ['avians_is_enr_20261029.geojson'], str(err), 'a COMPLETE file from the site still blocks the deposit')
            # the deposit holds 100 routes at most
            for f in up.iterdir():
                f.unlink()
            deposit([(f'avians_is_enr_3.2_Y{i}.html', F.route_page(f'Y{i}', F.pts_of('KEFLA', 'GRIMS'))) for i in range(1, 130)])
            got, day = A.deposited([str(up)], today)
            c.eq(len([k for k in got if k != 'points']), 100, 'more than 100 route pages deposited: 100 are kept (as the summary of the site)', what='100 routes')
            # the card of a failed taking (audit 217 addendum): the sentence with the address, `pages` and `stopped` reach the view and `failed`
            # the clock is the case's own (16 Nov 2026), as everywhere above: the verb `fetch` calls aero_fetch.avians without a date, so it read the DAY's one and, from 26 Nov, took
            # an edition of the site that the fixture does not hold (red since 26 Nov); the date is given here for the three takings below, the expectations are the same
            AF.avians = lambda data_, downloads=None, today_=None, **kw: real_avians(data_, downloads, today_ or today, **kw)
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td2:
                data2 = _repo(DS, td2)
                z = data2 / 'sia' / 'zones' / 'is'
                z.mkdir(parents=True)
                (z / 'avians_is_enr_20260903.geojson').write_text('{"type":"FeatureCollection","features":[],"pages":{"read":3,"of":3}}', encoding='utf-8')
                with _Net(AF, site(**{Y23: ('http', 429)})):
                    view, res = _run(RJ, BS, 'fetch', {'zones': ['is'], 'personal': ['avians']}, _ctx(DS, data2))
                src = view['zones']['is']['sources']['avians']
                f = (res.get('failed') or [{}])[0]
                c.eq((src.get('state'), src.get('pages'), '429' in str(src.get('stopped')), 'gardé' in str(src.get('message')), len(str(src.get('message'))) <= 240, f.get('pages'), f.get('message') == src.get('message'), f.get('stopped') == src.get('stopped')),
                     ('failed', {'read': 1, 'of': 3}, True, True, True, {'read': 1, 'of': 3}, True, True),
                     'a failed taking says WHY on its card: `message` (the sentence, 240 characters at most), `pages` { read, of } and `stopped` (the refusal of the host), in the view of the zone AND in `failed`', what='failed card')
                # the sentence of a third-party host never inverts or hides a part of the screen: control characters and format marks (U+202E, U+200B…) are removed, then 240 characters
                with _Net(AF, site(**{Y23: ('os', 'timed out ‮tail​' + 'x' * 400)})):
                    view, res = _run(RJ, BS, 'fetch', {'zones': ['is'], 'personal': ['avians']}, _ctx(DS, data2))
                src = view['zones']['is']['sources']['avians']
                bad = [ch for ch in str(src.get('message')) + str(src.get('stopped')) + str(res['failed'][0].get('message')) + str(res['failed'][0].get('stopped')) if ch in '‮​']
                c.eq((bad, 'tail' in src['message'], 'tail' in src['stopped'], len(src['message']) <= 240, len(src['stopped']) <= 240, res['failed'][0].get('stopped') == src['stopped']), ([], True, True, True, True, True),
                     'the sentence of a host with U+202E, a control character and U+200B reaches the card without them (`message` AND `stopped`, in the view and in `failed`), 240 characters at most', what='clean sentence')
                (z / 'avians_is_enr_20260903.geojson').unlink()
                with _Net(AF, {'eaip.avians.is': ('os', 'timed out')}):
                    view, res = _run(RJ, BS, 'fetch', {'zones': ['is'], 'personal': ['avians']}, _ctx(DS, data2))
                src = view['zones']['is']['sources']['avians']
                c.ok(src.get('state') == 'failed' and src.get('error') == 'network' and src.get('host') == 'eaip.avians.is' and 'message' not in src and 'timed out' not in str(src), str(src), 'a site that does not answer (ALPHA 7): the card says the code and the SITE tried (host), never the text of the exception')
        finally:
            AF._pause = orig_pause
            AF.avians = real_avians


def _sg():
    """(fonction ajouter, contrôle, fonction lire, contrôle de lecture, espace de noms du module, Job) du jeu « signalement », chargé comme le lanceur le charge."""
    RJ = _mods()[0]
    fn, check = RJ.REGISTRY[('signalement', 'ajouter')]
    rd, check_rd = RJ.REGISTRY[('signalement', 'lire')]
    return fn, check, rd, check_rd, fn.__globals__, RJ.Job


def _png(w, h, size=0):
    import struct
    import zlib
    ihdr = struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)
    b = b'\x89PNG\r\n\x1a\n' + struct.pack('>I', 13) + b'IHDR' + ihdr + struct.pack('>I', zlib.crc32(b'IHDR' + ihdr)) + struct.pack('>I', 0) + b'IEND' + struct.pack('>I', zlib.crc32(b'IEND'))
    return b + b'\0' * max(0, size - len(b))


def _jpg(w, h):
    return b'\xff\xd8\xff\xe0\x00\x04ab\xff\xc0\x00\x0b\x08' + h.to_bytes(2, 'big') + w.to_bytes(2, 'big') + b'\x01\x01\x11\x00\xff\xd9'


def _webp(w, h):
    body = b'WEBP' + b'VP8X' + (10).to_bytes(4, 'little') + b'\0\0\0\0' + (w - 1).to_bytes(3, 'little') + (h - 1).to_bytes(3, 'little')
    return b'RIFF' + len(body).to_bytes(4, 'little') + body


def _b64(raw):
    import base64
    return base64.b64encode(raw).decode()


GOOD_SG = {'kind': 'bug', 'title': 'Le bouton ne répond pas', 'text': 'Je touche « Démarrer » et rien ne se passe.\n\tDeuxième ligne.', 'screen': 'fuel',
           'ctx': {'version': '3.0.0-alpha.5', 'lang': 'fr', 'design': 'swiss', 'size': 'phone', 'tone': 'day'}}


@case('K262', 'signalement/ajouter and signalement/lire: organisation/SIGNALEMENTS.json written by the launcher (no organisation folder said and nothing created, closed lists, a title of 80 and a text of 5000 without control characters, an unknown key refused, the identifier made here, 1000 entries, what the file already holds kept as it is, an unreadable file never replaced, a pilot report taken once) (SOG-0316)', 'K',
      static=True, rule='SOG-0316 (the user, Q-0046: his own reports go « direct chez » the ergonomist, in organisation/SIGNALEMENTS.json): a launcher verb on the existing job route, same guards as recette/verdict; Sécurisation (13 Nov): closed lists for kind and screen, no free field, identifier generated here, 1000 entries refused by code, an unreadable file refused not replaced, a pilot text is untrusted (the folder is not an identity: « signalé depuis le dossier de »)')
def k262(c):
    fn, check, rd, check_rd, G, Job = _sg()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        root = Path(td)
        ctx = {'root': str(root)}
        ajout = lambda a: fn(Job('signalement', 'ajouter', {}), check(a), ctx)
        for bad, why in ((None, 'none'), ({}, 'empty'), ({**GOOD_SG, 'extra': 1}, 'an unknown key'), ({**GOOD_SG, 'kind': 'feat'}, 'a kind outside the list'), ({**GOOD_SG, 'screen': '../x'}, 'a screen outside the list'),
                         ({**GOOD_SG, 'title': ''}, 'an empty title'), ({**GOOD_SG, 'title': 'x' * 81}, 'a title of 81'), ({**GOOD_SG, 'title': 'a\nb'}, 'a line break in the title'), ({**GOOD_SG, 'text': 'x' * 5001}, 'a text of 5001'),
                         ({**GOOD_SG, 'text': 'a\x00b'}, 'a NUL in the text'), ({**GOOD_SG, 'text': 'a\x1bb'}, 'an escape in the text'), ({**GOOD_SG, 'ctx': {'path': 'C:/x'}}, 'a free key in the context'),
                         ({**GOOD_SG, 'ctx': {'design': 'neon'}}, 'a design outside the list'), ({**GOOD_SG, 'ctx': {'version': '../1'}}, 'a version with a path'), ({**GOOD_SG, 'ctx': {'version': 'v' * 41}}, 'a version of 41 signs')):
            c.ok(check(bad) is None, repr(bad)[:50], f'refused: {why}')
        c.ok(check({**GOOD_SG, 'title': 'x' * 80, 'text': 'y' * 5000}) is not None and check({**GOOD_SG, 'ctx': {'version': 'alpha.6-25-g1a2b3c4d5e'}}) is not None, '', 'a title of 80, a text of 5000 and a version of the form milestone-n-gSHA are accepted')
        c.eq((ajout(GOOD_SG).get('reason'), (root / 'organisation').exists(), rd(Job('signalement', 'lire', {}), {}, ctx).get('reason')), ('no-organisation', False, 'no-organisation'),
             'no organisation folder: said, nothing created (the ergonomist poste is the one that has it)', what='no organisation')
        org = root / 'organisation'
        org.mkdir()
        r = ajout({**GOOD_SG, 'title': ' ' + GOOD_SG['title'] + ' '})
        f = org / 'SIGNALEMENTS.json'
        doc = json.loads(f.read_text(encoding='utf-8'))
        sid = r.get('id', '')
        e = doc['items'].get(sid, {})
        c.ok(r.get('ok') and re.fullmatch(r'SIG-[0-9a-f]{10}', sid), r, 'an add gives the identifier made here')
        c.eq((doc['schema'], list(doc['items']), e.get('title'), e.get('text'), e.get('state'), e.get('kind'), e.get('screen'), e.get('ctx'), bool(re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', e.get('at', ''))), 'images' in e, list(org.glob('*.tmp'))),
             ('sog-signalements/1', [sid], GOOD_SG['title'], GOOD_SG['text'], 'new', 'bug', 'fuel', GOOD_SG['ctx'], True, False, []), 'the entry is written: the schema, the cleaned title, the text with its tab and line break, the state new, the date, no temporary file', what='entry')
        # the ergonomist works in the file: what a later add does not create is kept AS IT IS (unknown keys, state, fiche)
        doc['items'][sid].update({'state': 'fiche', 'fiche': 'SOG-0400', 'note': 'à moi'})
        doc['items']['SIG-aaaaaaaaaa'] = {'whatever': [1, 2]}
        f.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        before = json.loads(f.read_text(encoding='utf-8'))['items']
        r2 = ajout({**GOOD_SG, 'title': 'Second'})
        after = json.loads(f.read_text(encoding='utf-8'))['items']
        c.eq(({k: after[k] for k in before}, list(after)[-1] == r2['id'], len(after)), (before, True, 3), 'a second add keeps every entry already there as it is (unknown keys, state, fiche included) and appends', what='kept')
        got = rd(Job('signalement', 'lire', {}), check_rd({}), ctx)
        c.eq((got['ok'], got['count'], got['items'][sid], got['items']['SIG-aaaaaaaaaa'], got['items'][r2['id']]), (True, 3, {'state': 'fiche', 'fiche': 'SOG-0400'}, {'state': 'new'}, {'state': 'new'}), 'a read says the state of the entries (a fiche with its number)', what='read')
        c.ok(check_rd({'ids': ['../x']}) is None and check_rd({'ids': ['SIG-%010x' % i for i in range(21)]}) is None and check_rd({'x': 1}) is None, '', 'a read refuses an identifier that is not one, more than twenty, and any other key')
        # an unreadable or other-schema file is refused, never replaced
        for body in ('{not json', json.dumps({'schema': 'other/1', 'items': {}}), json.dumps({'schema': 'sog-signalements/1', 'items': []})):
            f.write_text(body, encoding='utf-8')
            r = ajout(GOOD_SG)
            c.eq((r.get('reason'), f.read_text(encoding='utf-8')), ('unreadable', body), f'an unreadable file ({body[:18]}) is refused and left as it is', what='unreadable')
        # 1000 entries at most
        f.write_text(json.dumps({'schema': 'sog-signalements/1', 'items': {f'SIG-{n:010x}': {'title': 't'} for n in range(1000)}}), encoding='utf-8')
        b0 = f.read_bytes()
        c.eq((ajout(GOOD_SG).get('reason'), f.read_bytes() == b0), ('too-many', True), 'the 1001st entry is refused by code, the file untouched', what='1001')
        # a pilot report taken into the file: text only, marked, taken once
        f.unlink()
        org_a = {'folder': 'ABC', 'ref': 'sig-2026-0001'}
        r = ajout({**GOOD_SG, 'origin': org_a})
        e = json.loads(f.read_text(encoding='utf-8'))['items'][r['id']]
        c.eq((r['ok'], e.get('from'), e.get('folder'), e.get('ref'), 'images' in e), (True, 'pilote', 'ABC', 'sig-2026-0001', False), 'a pilot report taken over is marked « pilote » with the folder it was found in', what='origin')
        c.eq(ajout({**GOOD_SG, 'origin': org_a}).get('reason'), 'already', 'the same report is taken once', what='already')
        c.eq(rd(Job('signalement', 'lire', {}), {}, ctx)['refs'], ['ABC/sig-2026-0001'], 'a read lists the pilot reports already taken (folder/reference), to say « n not taken »', what='refs')
        for bad in ({'folder': '../..', 'ref': 'abcd'}, {'folder': 'ABC', 'ref': '../../x'}, {'folder': 'ABC'}, {'folder': 'ABC', 'ref': 'abcd', 'x': 1}, 'ABC'):
            c.ok(check({**GOOD_SG, 'origin': bad}) is None, repr(bad), f'a forged origin {bad!r} is refused')
    # the list of screens follows the modules of the suite
    mods = sorted(p.name for p in (ROOT / 'modules').iterdir() if p.is_dir() and not p.name.startswith(('_', '.')))
    c.eq([m for m in mods if m not in G['SCREENS']], [], 'every module of the suite is a screen the verb knows (add the new one to SCREENS)', what='screens')


@case('K263', 'signalement/ajouter, the captures: up to three png, jpeg or webp recognised by their BYTES (svg, html, a renamed file refused), 1.5 MiB and not a byte more, dimensions bounded from the header, names made by the verb, exclusive creation, organisation/images/ never created and never a link, images first then the JSON, a JSON failure removes the images of this job and only them, bytes held in memory once for two minutes and never in the job (SOG-0316)', 'K',
      static=True, rule='SOG-0316 (Sécurisation, 13 Nov): the type comes from the bytes (PNG 89 50 4E 47, JPEG FF D8 FF, WebP RIFF..WEBP), 1.5 MiB checked on the bytes received, 8000 x 8000 and 40 million pixels at most (a small PNG may decompress to gigabytes), names ^SIG-[0-9a-f]{10}-[1-3]\\.(png|jpg|webp)$ made by the verb, O_EXCL, no write outside organisation/images/, a reserve in memory (token, single use, 2 minutes, 6 entries, 27 MiB) emptied on use, failure and expiry; the job keeps sizes and types, never a byte')
def k263(c):
    fn, check, rd, check_rd, G, Job = _sg()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        root = Path(td)
        ctx = {'root': str(root)}
        ajout = lambda a: fn(Job('signalement', 'ajouter', {}), check(a), ctx)
        org = root / 'organisation'
        org.mkdir()
        img = org / 'images'
        f = org / 'SIGNALEMENTS.json'
        im = lambda raw, **k: {'data': _b64(raw), **k}
        png = _png(1200, 800)
        # no images folder: said, never created, nothing written, nothing held
        r = ajout({**GOOD_SG, 'images': [im(png)]})
        c.eq((r.get('reason'), img.exists(), f.exists(), G['held']()[0]), ('no-images-dir', False, False, 0), 'a capture without organisation/images/: said, the folder is not created, nothing written, nothing left in the reserve', what='no images dir')
        r0 = ajout(GOOD_SG)
        c.ok(r0['ok'] and not img.exists(), r0, 'a report without capture needs no images folder')
        img.mkdir()
        # the three types, recognised by their bytes whatever the page says (name, type)
        raws = [(_png(300, 200), 'png'), (_jpg(640, 480), 'jpg'), (_webp(1000, 700), 'webp')]
        sent = {**GOOD_SG, 'images': [im(raw, name='../../evil.svg', type='image/svg+xml') for raw, _ in raws]}
        a = check(sent)
        c.ok(a is not None and 'data' not in json.dumps(a) and not re.search(r'[A-Za-z0-9+/]{200,}', json.dumps(a)) and a['images'] == [{'type': e, 'size': len(r)} for r, e in raws], str(a)[:200],
             'the arguments the job keeps carry sizes and types, never a byte (nor the name of the page)')
        c.eq(G['held']()[0], 1, 'the bytes are in the reserve, one entry', what='held')
        r = fn(Job('signalement', 'ajouter', {}), a, ctx)
        sid = r['id']
        names = sorted(p.name for p in img.iterdir())
        c.eq((r['ok'], r['images'], names, G['held']()[0]), (True, 3, [f'{sid}-1.png', f'{sid}-2.jpg', f'{sid}-3.webp'], 0), 'the three captures are written under names the verb made, the extension said by the bytes, the reserve emptied', what='three')
        c.eq([(img / n).read_bytes() for n in names], [raws[0][0], raws[1][0], raws[2][0]], 'the files are the bytes received', what='bytes')
        c.eq((json.loads(f.read_text(encoding='utf-8'))['items'][sid]['images'], [p.name for p in root.rglob('evil*')], [p.name for p in org.glob('*.tmp')]), (names, [], []), 'the entry lists exactly those names; nothing was written under the name of the page', what='names')
        # SOG-0335: the photos a pilot attached (reduced on his device, read and checked by the page) travel with the report, checked again here like any capture
        r = ajout({**GOOD_SG, 'origin': {'folder': 'ABC', 'ref': 'sig-2026-0002'}, 'images': [im(_jpg(640, 480))]})
        e = json.loads(f.read_text(encoding='utf-8'))['items'][r['id']]
        c.eq((r['ok'], len(e.get('images', [])), e.get('from')), (True, 1, 'pilote'), 'a pilot report taken over keeps the photos attached to it (checked here again by signature)', what='pilot photos')
        c.ok(check({**GOOD_SG, 'origin': {'folder': 'ABC', 'ref': 'sig-2026-0003'}, 'images': [im(b'GIF89a' + bytes(40))]}) is None, '', 'a pilot photo that is not png, jpeg or webp is refused by the verb too')
        # refused by the bytes
        svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
        for raw, why in ((svg, 'an svg'), (b'<html><script>1</script></html>', 'an html'), (b'<svg/>' + _png(10, 10), 'an svg followed by a png'), (b'', 'nothing'), (b'GIF89a' + b'\0' * 20, 'a gif'), (_png(10, 10)[:20], 'a cut png'), (b'RIFF\0\0\0\0WAVEfmt ', 'a wav')):
            c.ok(check({**GOOD_SG, 'images': [im(raw, name='shot.png', type='image/png')]}) is None, why, f'{why} renamed .png is refused by its bytes')
        c.ok(check({**GOOD_SG, 'images': [{'data': 'not base64 !!'}]}) is None and check({**GOOD_SG, 'images': [{'data': 12}]}) is None and check({**GOOD_SG, 'images': ['x']}) is None and check({**GOOD_SG, 'images': [{'data': _b64(png), 'path': 'C:/x'}]}) is None, '', 'a bad base64, a number, a string, an unknown key of the image are refused')
        c.eq(G['held']()[0], 0, 'every refusal above held nothing', what='nothing held')
        # sizes: 1.5 MiB accepted, one byte more refused (on the bytes, not the header)
        c.ok(check({**GOOD_SG, 'images': [im(_png(100, 100, G['IMAGE_MAX']))]}) is not None, '', '1.5 MiB exactly is accepted')
        G['_HELD'].clear()
        c.ok(check({**GOOD_SG, 'images': [im(_png(100, 100, G['IMAGE_MAX'] + 1))]}) is None and G['held']()[0] == 0, '', '1.5 MiB + 1 byte is refused, and nothing is held')
        # four captures: the fourth refused
        c.ok(check({**GOOD_SG, 'images': [im(png)] * 4}) is None and G['held']()[0] == 0, '', 'four captures: refused, nothing held')
        # dimensions read from the header: a small file may decompress to gigabytes
        for w, h, ok in ((8000, 5000, True), (8001, 100, False), (100, 8001, False), (7000, 7000, False), (6000, 6000, True), (0, 10, False)):
            a = check({**GOOD_SG, 'images': [im(_png(w, h))]})
            c.ok((a is not None) == ok, (w, h), f'a png of {w} x {h} is {"accepted" if ok else "refused"} (8000 x 8000 and 40 million pixels at most)')
            G['_HELD'].clear()
        c.ok(check({**GOOD_SG, 'images': [im(_jpg(30000, 30000))]}) is None and check({**GOOD_SG, 'images': [im(_webp(30000, 30000))]}) is None, '', 'a jpeg and a webp of 30 000 x 30 000 are refused as well')
        # the reserve: single use, two minutes, six entries, a total of bytes
        tok = G['hold']([('png', png)])
        c.eq((G['take'](tok)[0][0], G['take'](tok)), ('png', None), 'a token is used once', what='single use')
        tok = G['hold']([('png', png)], now=1000.0)
        c.eq((G['take'](tok, now=1000.0 + G['HOLD_S'] + 1), G['held']()[0]), (None, 0), 'a token expires after two minutes, and the expired entry is dropped', what='expiry')
        toks = [G['hold']([('png', png)]) for _ in range(6)]
        c.eq((all(toks), G['hold']([('png', png)])), (True, None), 'a seventh entry is refused', what='seventh')
        for t in toks:
            G['take'](t)
        big = [('png', b'\0' * G['IMAGE_MAX'])] * 3
        toks = [G['hold'](big) for _ in range(6)]
        c.eq((all(toks), G['hold']([('png', b'\0')])), (True, None), 'the reserve is also capped in bytes (27 MiB): one byte more is refused', what='bytes cap')
        c.eq(check({**GOOD_SG, 'images': [im(png)]}), None, 'a launcher whose reserve is full refuses the arguments (by code, nothing kept)', what='full')
        for t in toks:
            G['take'](t)
        # a job whose token is gone (taken, expired) writes nothing
        a = check({**GOOD_SG, 'images': [im(png)]})
        G['take'](a['_ref'])
        n_before = len(list(img.iterdir()))
        r = fn(Job('signalement', 'ajouter', {}), a, ctx)
        c.eq((r.get('reason'), len(list(img.iterdir())) == n_before), ('expired', True), 'a token already used or expired: refused by code, nothing written', what='reused token')
        # a name collision: a new identifier, nothing overwritten
        tok_hex = G['secrets'].token_hex
        clash = 'a1b2c3d4e5'
        keep = img / f'SIG-{clash}-1.png'
        keep.write_bytes(b'KEEP')
        seq = iter([clash, '0a0b0c0d0e'])
        G['secrets'].token_hex = lambda n=5: next(seq)
        try:
            r = ajout({**GOOD_SG, 'images': [im(png)]})
        finally:
            G['secrets'].token_hex = tok_hex
        c.eq((r.get('id'), keep.read_bytes(), (img / 'SIG-0a0b0c0d0e-1.png').exists()), ('SIG-0a0b0c0d0e', b'KEEP', True), 'a name already there: a new identifier, the existing file is not overwritten', what='collision')
        # the JSON fails: the images this job created are removed, the others stay
        others = sorted(p.name for p in img.iterdir())
        (org / 'SIGNALEMENTS.json.tmp').mkdir()
        r = ajout({**GOOD_SG, 'images': [im(png), im(png)]})
        c.eq((r.get('reason'), sorted(p.name for p in img.iterdir())), ('failed', others), 'the JSON cannot be written: the images of this job are removed, and only them', what='json failure')
        (org / 'SIGNALEMENTS.json.tmp').rmdir()
        # organisation/images/ as a link: refused
        link = root / 'elsewhere'
        link.mkdir()
        __import__('shutil').rmtree(img)
        try:
            os.symlink(str(link), str(img), target_is_directory=True)
            linked = True
        except (OSError, NotImplementedError):
            linked = False
        if linked:
            r = ajout({**GOOD_SG, 'images': [im(png)]})
            c.eq((r.get('reason'), list(link.iterdir())), ('no-images-dir', []), 'organisation/images/ is a link: refused, nothing written through it', what='symlink')
        else:
            c.ok(True, '', 'symbolic links are not allowed on this machine: that case is skipped')
    c.ok(not G['_HELD'], '', 'the reserve is empty at the end')


@case('K264', 'POST /__setup/regen/job (and its cancel / release) is refused above 16 MiB by its Content-Length, BEFORE any byte of the body is read; a job start of a few MiB (captures of a report) still reaches the verbs (audit 202)', 'K',
      static=True, rule='Sécurisation, audit 202 (13 Nov): `_post_regen_job` read the whole body (up to MAX_UPLOAD, 512 MiB) then `json.loads` it: a job start never carries more than a few MiB (the biggest, the recette, about 2 MiB; the reports of SOG-0316 about 6 MiB; big deposits go through /regen/job/put with its own bound), so the route refuses above 16 MiB (413) as the local network already is; the other routes keep their bounds')
def k264(c):
    import http.client
    import shutil
    import socket
    import subprocess
    import tempfile
    import time
    CRLF = chr(13) + chr(10)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        root = Path(td) / 'root'
        shutil.copytree(c.root / 'tools', root / 'tools', ignore=shutil.ignore_patterns('__pycache__', '_verify', 'demo', '.regen_last.json'))
        data = root / 'data'
        data.mkdir()
        (data / 'data_tree.js').write_text('window.DATA_TREE = {};\n', encoding='utf-8')
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
        s.close()
        tmp = Path(td) / 'tmp'
        tmp.mkdir()
        log = open(Path(td) / 'launcher.log', 'w')
        p = subprocess.Popen([sys.executable, str(root / 'tools' / 'launch.py'), '--port', str(port), '--no-browser', '--no-sim', '--data', str(data)], stdout=log, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, cwd=td, env={**os.environ, 'TEMP': str(tmp), 'TMP': str(tmp), 'TMPDIR': str(tmp)})
        try:
            hdr = {'X-SOG-Setup': '1', 'Sec-Fetch-Site': 'same-origin'}
            for _ in range(60):
                try:
                    http.client.HTTPConnection('127.0.0.1', port, timeout=5).request('GET', '/', headers=hdr)
                    break
                except OSError:
                    time.sleep(0.5)

            def head_only(route, n):
                """The request line and headers with a Content-Length of n, and NO body: a server that reads the body first waits; one that refuses by the length answers at once. (status line, answered)"""
                sk = socket.create_connection(('127.0.0.1', port), timeout=6)
                sk.sendall((f'POST {route} HTTP/1.1{CRLF}Host: 127.0.0.1:{port}{CRLF}X-SOG-Setup: 1{CRLF}Sec-Fetch-Site: same-origin{CRLF}Content-Type: application/json{CRLF}Content-Length: {n}{CRLF}{CRLF}').encode())
                try:
                    got = sk.recv(4096).decode('utf-8', 'replace')
                except OSError:
                    got = ''
                sk.close()
                return got.split(CRLF)[0], bool(got)
            for route in ('/__setup/regen/job', '/__setup/regen/job/cancel', '/__setup/regen/job/release'):
                line, answered = head_only(route, 16 * 1024 * 1024 + 1)
                c.ok(answered and ' 413 ' in line, line, f'{route}: 16 MiB + 1 byte is refused by its length, at once, without reading the body')
            # a job start of a few MiB still reaches the verbs (here: an unknown operation, 400, not 413)
            con = http.client.HTTPConnection('127.0.0.1', port, timeout=30)
            con.request('POST', '/__setup/regen/job', body=json.dumps({'set': 'nowhere', 'verb': 'none', 'args': {'pad': 'x' * (6 * 1024 * 1024)}}), headers={**hdr, 'Content-Type': 'application/json'})
            r = con.getresponse()
            r.read()
            c.eq(r.status, 400, 'a job start of 6 MiB (the captures of a report) reaches the launcher and is answered by it (unknown operation)', what='6 MiB')
        finally:
            p.terminate()
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()
            log.close()


@case('K269', "The launcher's state files are written under a lock and a replacement Windows refuses (« fichier occupé », WinError 32) is tried again three times, then said as an OSError — it no longer takes the request down (SOG-0339)", 'K',
      static=True, rule="SOG-0339 (the user's launcher log, 14 Nov): `PermissionError: [WinError 32]` in `_lnmperf` → `_write_json` → `os.replace` on tools/.lnmperf.json, an exception nobody caught, the request fell; now `_write_json` takes a lock per file, writes a temporary of its own (two requests no longer share `.tmp`), tries `os.replace` again after 0.05, 0.2 and 0.5 s when the file is busy, removes the temporary and raises OSError when it never works; the Little Navmap folder route answers a readable 503 instead of raising")
def k269(c):
    import importlib
    import tempfile
    import threading
    import time as _t
    tools = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    L = importlib.import_module('launch')
    real = os.replace
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        f = os.path.join(td, 'state.json')
        calls = []

        def busy_twice(a, b):
            calls.append(_t.monotonic())
            if len(calls) <= 2:
                raise PermissionError(13, 'The process cannot access the file because it is being used by another process', None, 32)
            return real(a, b)
        os.replace = busy_twice
        try:
            L._write_json(f, {'a': 1})
        finally:
            os.replace = real
        c.eq((len(calls), json.loads(open(f, encoding='utf-8').read())), (3, {'a': 1}), 'a replacement refused twice then accepted: written at the third try', what='retry')
        c.ok(calls[2] - calls[0] >= 0.2, calls, 'the tries are spaced (0.05 s, then 0.2 s)')
        # never accepted: OSError, the temporary removed, the old file untouched
        os.replace = lambda a, b: (_ for _ in ()).throw(PermissionError(13, 'busy', None, 32))
        try:
            raised = None
            try:
                L._write_json(f, {'a': 2})
            except OSError as e:
                raised = e
        finally:
            os.replace = real
        c.ok(isinstance(raised, OSError) and json.loads(open(f, encoding='utf-8').read()) == {'a': 1} and not [n for n in os.listdir(td) if n.endswith('.tmp')], raised, 'a replacement never accepted: an OSError (the caller says it), no temporary left, the file as it was')
        # a refusal that is not « busy » is raised at once (no waiting)
        n0 = []
        os.replace = lambda a, b: (n0.append(1), (_ for _ in ()).throw(FileNotFoundError(2, 'gone')))[1]
        t0 = _t.monotonic()
        try:
            try:
                L._write_json(os.path.join(td, 'x.json'), {})
            except OSError:
                pass
        finally:
            os.replace = real
        c.ok(len(n0) == 1 and _t.monotonic() - t0 < 0.2, n0, 'an error that is not « file busy » is raised at once, never retried')
        # two threads write the same file: no crossing (each its own temporary, one lock), the file is one of the two documents, whole
        errs = []

        def w(k):
            try:
                for i in range(25):
                    L._write_json(f, {'by': k, 'i': i, 'pad': 'x' * 2000})
            except Exception as e:
                errs.append(repr(e))
        ts = [threading.Thread(target=w, args=(k,)) for k in range(4)]
        [x.start() for x in ts]
        [x.join() for x in ts]
        got = json.loads(open(f, encoding='utf-8').read())
        c.ok(not errs and got.get('by') in range(4) and not [n for n in os.listdir(td) if n.endswith('.tmp')], errs[:2], 'four threads writing the same file together: no error, a whole document, no temporary left')
        # the Little Navmap folder route: a write that fails says so (503), it does not raise
        src = open(L.__file__, encoding='utf-8').read()
        c.ok("_write_json(nosim_dirs.state(LNMPERF_STATE), {'folder': folder})      # un essai n'écrit jamais le vrai réglage (tools/nosim_dirs.py)\n            except OSError" in src and "'error': 'ecriture'" in src and '_replace_retry(tmp, path)' in src, '', 'the folder route and the file route catch the write error and answer a readable 503')


@case('K513', 'The test paths of the recette in tools/recette_build.py (RECETTE_CHEMINS.json): read as an UNTRUSTED input (only the fields of the schema are copied, every text and number bounded, the ids matched), a path waiting for its fiche stays out until the fiche is delivered, an unreadable file gives no `paths` and the list of before, the bounds are the ones of frame/lib/recette_paths.js', 'K',
      static=True, rule="the ergonomist's Q4 of 21 Nov 2026 (the user has 99 essays without a verdict): the relay writes organisation/RECETTE_CHEMINS.json (a few paths of use, the majors, the essays without test); tools/recette_build.py embeds it in frame/help/recette.json under `paths`; the page reads it again with frame/lib/recette_paths.js (A361). Nothing is read from the file but the fields of the schema; an unreadable file changes nothing of today's list")
def k513(c):
    import importlib
    import json
    import re
    import sys
    import tempfile
    from pathlib import Path
    sys.path.insert(0, str(c.root / 'tools'))
    RB = importlib.import_module('recette_build')
    backlog = '\n'.join(f'### {i} — Titre {i}\n- **Thème :** Pilote\n- **État :** {s}\n' for i, s in (('SOG-0001', 'Livré, à valider'), ('SOG-0002', 'Livré, à valider'), ('SOG-0003', 'Planifié'), ('SOG-0004', 'Livré, à valider')))
    step = lambda g, f, **kw: {'gesture': g, 'expect': 'e', 'fiches': f, **kw}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        org = Path(td)
        (org / 'BACKLOG.md').write_text(backlog, encoding='utf-8')
        (org / 'RECETTE_TESTS.json').write_text(json.dumps({'tests': {f'SOG-000{n}': {'test': 'x', 'since': '2026-11-01'} for n in (1, 2, 4)}}), encoding='utf-8')
        out = lambda: RB.build(str(org))
        write = lambda d: (org / 'RECETTE_CHEMINS.json').write_text(d if isinstance(d, str) else json.dumps(d), encoding='utf-8')
        today = out()
        c.eq('paths' in today, False, 'no file: no `paths`, the list of today', what='absent')
        good = {'schema': 1, 'preamble': 'Relance.', 'order': ['C1', 'C2'], 'majors_first': ['SOG-0001'], 'no_test': {'SOG-0004': 'rien de visible', 'SOG-9999': 'inconnue'},
                'paths': [{'id': 'C1', 'title': 'Un', 'where': 'ordinateur', 'note': 'n', 'steps': [step('a', ['SOG-0001', 'SOG-0002']), step('b', ['SOG-0002'], optional=True)]},
                          {'id': 'C2', 'title': 'Deux', 'show_when_delivered': 'SOG-0003', 'steps': [step('c', ['SOG-0003'])]},
                          {'id': 'C7', 'title': 'Atelier', 'folded': True, 'ref': 'SOG-0004', 'covers': ['SOG-0001'], 'steps': []}]}
        write(good)
        d = out()
        P = d.get('paths') or {}
        c.eq(([p['id'] for p in P.get('paths', [])], P.get('order'), P.get('majors_first'), P.get('preamble')), (['C1', 'C7'], ['C1', 'C2'], ['SOG-0001'], 'Relance.'),
             'the paths in the file: the one that waits for SOG-0003 (planned) stays out, its order and the majors are kept', what='built')
        c.eq(([k for k in P['paths'][0]], P['paths'][0]['steps'][1].get('optional'), P['paths'][1].get('folded'), P['paths'][1].get('ref'), P['paths'][1].get('covers')),
             (['id', 'title', 'where', 'steps', 'note'], True, True, 'SOG-0004', ['SOG-0001']), 'the fields of a path: only the ones of the schema; optional, folded, ref and covers kept', what='fields')
        c.eq([(n['id'], n['title']['fr'], n['reason']) for n in P['no_test']], [('SOG-0004', 'Titre SOG-0004', 'rien de visible')], 'an essay without test: its title read in the backlog, its reason; an unknown fiche is dropped', what='no test')
        c.eq({k: v for k, v in d.items() if k != 'paths'} == {k: v for k, v in today.items()}, True, 'the paths change nothing else of the document (tests, decisions, apps)', what='rest')
        # the fiche is delivered: its path appears
        (org / 'BACKLOG.md').write_text(backlog.replace('Planifié', 'Livré, à valider'), encoding='utf-8')
        c.eq([p['id'] for p in out()['paths']['paths']], ['C1', 'C2', 'C7'], 'once SOG-0003 is delivered the path C2 is shown', what='delivered')
        (org / 'BACKLOG.md').write_text(backlog, encoding='utf-8')
        # an unreadable file, a file of another schema, a file with nothing to show: no `paths`
        for name, raw in (('invalid JSON', '{"paths": ['), ('a list', '[1, 2]'), ('another schema', json.dumps({**good, 'schema': 2})), ('nothing to show', json.dumps({'schema': 1, 'paths': [{'id': 'x'}], 'majors_first': ['no']}))):
            write(raw)
            c.eq('paths' in out(), False, f'{name}: no `paths`, the list of today', what=name)
        # the hostile file: nothing is read but the fields; texts and numbers bounded; ids matched
        L = RB.PATH_LIMITS
        hostile_steps = [step('g\x01' * 800, ['SOG-0001', 'SOG-1', 'sog-0002', 5, None, 'SOG-0001'] + [f'SOG-{1000 + i}' for i in range(40)], optional='yes', extra=1), step('', ['SOG-0002']), 'x', None] + [step(f's{i}', []) for i in range(60)]
        hostile_paths = [{'id': 'C1', 'title': 't\x00' * 400, 'where': 'w' * 400, 'note': 'n' * 900, 'ref': 'nope', 'folded': 'yes', '__proto__': {'y': 1}, 'constructor': 'x',
                          'steps': hostile_steps, 'covers': ['SOG-0001'] * 3 + [f'SOG-{2000 + i}' for i in range(200)]},
                         {'id': 'C1', 'title': 'dup', 'steps': [step('z', [])]}, {'id': 'C1000', 'title': 'long', 'steps': [step('z', [])]}, 'x'] + [{'id': f'C{i + 10}', 'steps': [step('z', [])]} for i in range(60)]
        write({'schema': 1, 'preamble': 'p' * 900, 'order': ['C1', 7, 'x', 'C1000'], 'majors_first': ['SOG-0001', 'SOG-12', 3, 'SOG-0001'], '__proto__': {'x': 1}, 'extra': 1, 'paths': hostile_paths,
               'no_test': {**{f'SOG-{i:04d}': 'r' * 900 for i in (1, 2, 3, 4)}, 'nope': 'x', 'SOG-0001 ': 'x'}})
        H = out()['paths']
        p0 = H['paths'][0]
        c.eq((len(H['preamble']), H['order'], H['majors_first'], len(H['paths'])), (L['preamble'], ['C1'], ['SOG-0001'], L['paths'] - 3), 'a hostile file: the preamble bounded, the order and the majors matched and without doubles, thirty paths read at most (the duplicate, the badly formed id and the string are among them: twenty-seven kept)', what='hostile top')
        c.eq((len(p0['title']), len(p0['where']), len(p0['note']), 'ref' in p0, 'folded' in p0, sorted(p0), len(p0['steps']), len(p0['covers'])),
             (L['title'], L['where'], L['note'], False, False, ['covers', 'id', 'note', 'steps', 'title', 'where'], L['steps'] - 3, L['covers']), 'a hostile path: texts and counts bounded, a wrong `ref` or `folded` dropped, no key copied from the file', what='hostile path')
        s0 = p0['steps'][0]
        c.eq((len(s0['gesture']), bool(re.search(r'[\x00-\x1f]', s0['gesture'] + p0['title'])), s0['fiches'][:2], len(s0['fiches']), 'optional' in s0, sorted(s0)), (L['gesture'], False, ['SOG-0001', 'SOG-1000'], L['fiches'], False, ['expect', 'fiches', 'gesture']),
             'a hostile step: no control character, only SOG-nnnn ids without doubles, twelve at most, `optional` only when true, no extra key', what='hostile step')
        c.eq(all(len(n['reason']) == L['reason'] for n in H['no_test']) and [n['id'] for n in H['no_test']] == ['SOG-0001', 'SOG-0002', 'SOG-0003', 'SOG-0004'], True, 'the reasons of the essays without test are bounded, a badly formed id is dropped', what='hostile no test')
        # the bounds are the ones of the page
        js = (c.root / 'frame' / 'lib' / 'recette_paths.js').read_text(encoding='utf-8')
        lim = {k: int(v) for k, v in re.findall(r'^  (\w+): (\d+),?$', js[js.index('export const LIMITS'):js.index('/** Un texte')], re.M)}
        c.eq({k: lim.get('noTest' if k == 'no_test' else k) for k in L}, L, 'the bounds of tools/recette_build.py are the ones of frame/lib/recette_paths.js (what the builder lets through, the page lets through)', what='limits')


@case('K270', "recette/verdict keeps the history of a fiche (SOG-0351): an entry put back to test is its history alone, twenty verdicts at most, a hostile history refused, a verdict is never erased by a write that does not carry it, the generator carries the history", 'K',
      static=True, rule="SOG-0351 (the user lost a comment by putting a test back): RECETTE.json items may carry `history` (twenty { verdict, comment?, at? } at most, a failure or reservations with their comment); an entry without verdict is valid only with a non-empty history (a fiche put back to test); a `set` that replaces a verdict or sends the entry without its history keeps the old history and adds the replaced verdict (once); a file read from elsewhere is cleaned; tools/recette_build.py bounds and carries `history`")
def k270(c):
    RJ, BS, AF, DS = _mods()
    fn, check = RJ.REGISTRY[('recette', 'verdict')]
    ko = {'verdict': 'ko', 'comment': 'le bouton reste gris', 'at': '2026-11-14T10:00:00Z'}
    back = {'history': [ko], 'at': '2026-11-14T10:05:00Z'}
    for bad in ({'history': []}, {'history': [ko] * 21, 'at': '2026-11-14T10:05:00Z'}, {'history': [{'verdict': 'ko'}]}, {'history': [{**ko, 'x': 1}]}, {'history': [{**ko, 'history': []}]}, {'history': 'x'},
                {'history': [ko], 'comment': 'x'}, {'history': [ko], 'at': 'hier'}, {'verdict': 'ok', 'history': [{'verdict': 'meh'}]}, {}):
        c.ok(check({'action': 'set', 'items': {'SOG-0001': bad}}) is not None, '', 'the shape passes the argument check (the entry is checked by the verb)')
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            (Path(td) / 'organisation').mkdir()
            r = fn(RJ.Job('recette', 'verdict', {}), check({'action': 'set', 'items': {'SOG-0001': bad}}), {'root': td})
            c.ok(r.get('reason') == 'bad-items', repr(bad)[:70], f'refused in a block: {repr(bad)[:60]}')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        root = Path(td)
        (root / 'organisation').mkdir()
        f = root / 'organisation' / 'RECETTE.json'
        run = lambda **a: fn(RJ.Job('recette', 'verdict', {}), check(a), {'root': str(root)})
        items = lambda: json.loads(f.read_text(encoding='utf-8'))['items']
        c.ok(run(action='set', items={'SOG-0001': back})['ok'] and items()['SOG-0001'] == back, items(), 'a fiche put back to test is written as its history alone (no verdict)')
        c.eq(run(action='get')['items']['SOG-0001'], back, 'and read back as it was written', what='read')
        # a new verdict sent without the history: the history is kept
        run(action='set', items={'SOG-0001': {'verdict': 'ok', 'at': '2026-11-14T11:00:00Z'}})
        c.eq(items()['SOG-0001'], {'verdict': 'ok', 'at': '2026-11-14T11:00:00Z', 'history': [ko]}, 'a verdict sent without its history keeps the old history (nothing is erased)', what='kept')
        # a verdict replaced: it goes to the history, once
        run(action='set', items={'SOG-0001': {'verdict': 'reserve', 'comment': 'coupé à 390', 'at': '2026-11-14T12:00:00Z'}})
        run(action='set', items={'SOG-0001': {'verdict': 'reserve', 'comment': 'coupé à 390', 'at': '2026-11-14T12:00:00Z'}})
        c.eq([h['verdict'] for h in items()['SOG-0001']['history']], ['ko', 'ok'], 'a verdict replaced enters the history, once (a second identical write adds nothing)', what='replaced')
        # put back to test: the verdict goes in
        run(action='set', items={'SOG-0001': {'history': [ko], 'at': '2026-11-14T12:30:00Z'}})
        e = items()['SOG-0001']
        c.eq(['verdict' in e, [h['verdict'] for h in e['history']]], [False, ['ko', 'ok', 'reserve']], 'put back to test: no verdict, the reservations are in the history (comment kept)', what='put back')
        c.ok(any(h.get('comment') == 'coupé à 390' for h in e['history']), e, 'the comment of the verdict put back is in the history')
        # twenty at most, the oldest leave
        for n in range(25):
            run(action='set', items={'SOG-0001': {'verdict': 'ko', 'comment': f'c{n}', 'at': f'2026-11-15T{n:02d}:00:00Z'}})
        c.eq([len(items()['SOG-0001']['history']), items()['SOG-0001']['history'][-1]['comment']], [20, 'c23'], 'twenty at most, the latest kept', what='cap')
        # a hostile file: a bad history is dropped with its entry (counted)
        f.write_text(json.dumps({'schema': 'sog-recette/1', 'items': {'SOG-0002': {'verdict': 'ok', 'history': 'x'}, 'SOG-0003': {'history': [{'verdict': 'ko'}]}, 'SOG-0004': back}}), encoding='utf-8')
        g = run(action='get')
        c.eq([sorted(g['items']), g['dropped']], [['SOG-0004'], 2], 'a hostile file: the entries with a bad history are dropped and counted', what='hostile')
    # the generator carries the history, bounded
    import importlib
    tools = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    RB = importlib.import_module('recette_build')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        org = Path(td)
        (org / 'RECETTE.json').write_text(json.dumps({'schema': 'sog-recette/1', 'items': {'SOG-0301': {'history': [ko, {'verdict': 'meh'}] + [ko] * 30 + [{**ko, 'comment': 'x' * 6000}]}}}), encoding='utf-8')
        h = RB.histories(str(org))
        c.eq([sorted(h), len(h['SOG-0301']), len(h['SOG-0301'][-1]['comment'])], [['SOG-0301'], 20, 5000], 'recette_build.histories: twenty at most, the unknown verdict dropped, a comment bounded to 5000', what='build')


@case('K369', 'DFS lot 3 (the chain of the Data screen: « Mettre à jour » = `base/fetch` then `base/build`): `base/fetch` runs the job `dfsproc/build` AFTER the sources of the zone `de` are fetched — nothing else to press —, once for several zones, never for another zone, and its answer (the counts, or a short code) is in the result of the fetch, which the journal `base/last` keeps; a failure of the procedures (an answer or an exception) stops nothing',
      'K', static=True,
      rule='DFS lot 3 (the relay, 19 Nov, after Settings: the screen does NOT call `base/update`; it chains `base/fetch` then `base/build` and reads the result in `base/last`; no delay on the page). Fake sources, fake procedures job. The first version of the chain was in `base/update`: it would never have run from the page.')
def k369(c):
    import datetime
    import importlib
    import sys
    import tempfile
    from pathlib import Path
    sys.path.insert(0, str(c.root / 'tools'))
    RJ, BS, AF, DS = _mods()
    calls = []
    fetch_fn, check_f = RJ.REGISTRY[('base', 'fetch')]
    ns = fetch_fn.__globals__      # the module as the launcher loaded it (BS is a copy of it)
    keep = (ns['_fetch_source'], RJ.REGISTRY.get(('dfsproc', 'build')))

    def source(job, data, z, s, **kw):
        calls.append(f'fetch:{z}')
        return {'state': 'unchanged', 'files': 1, 'bytes': 10}, [], [], [], False

    def procs(job, a, ctx):
        calls.append('procedures')
        return {'ok': True, 'aerodromes': 35, 'procedures': 2396, 'kept': [], 'effective': '2026-10-29', 'counts': {'holds': 1560}, 'message': 'not copied'}
    try:
        ns['_fetch_source'] = source
        RJ.REGISTRY[('dfsproc', 'build')] = (procs, lambda a: {} if a == {} else None)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = Path(td) / 'data'
            data.mkdir()
            ctx = {'data': str(data), 'downloads': lambda: [], 'today': datetime.date(2026, 11, 9)}

            def run(zones):
                calls.clear()
                r = fetch_fn(RJ.Job('base', 'fetch', {}), check_f({'zones': zones, 'personal': []}), ctx)
                return r, list(calls)
            r, seen = run(['de'])
            c.eq((seen[-1], seen.count('procedures'), set(seen[:-1]), r['procedures']), ('procedures', 1, {'fetch:de'}, {'de': {'ok': True, 'aerodromes': 35, 'procedures': 2396, 'kept': [], 'effective': '2026-10-29', 'counts': {'holds': 1560}}}),
                 'zone de: the sources of the zone are fetched FIRST, then the procedures job, once; the counts are in the result under procedures.de (the message of the job is not copied); `base/last` keeps this result', what='order')
            r, seen = run(['dk'])
            c.eq(('procedures' in r, 'procedures' in seen), (False, False), 'another zone: no procedures job, no key in the result', what='other zone')
            r, seen = run(['dk', 'de', 'no'])
            c.eq((seen.count('procedures'), sorted(r['procedures'])), (1, ['de']), 'several zones: the job once, when de is among them', what='several')
            RJ.REGISTRY[('dfsproc', 'build')] = (lambda job, a, ctx: {'ok': False, 'reason': 'fetch', 'message': 'x' * 400}, lambda a: {})
            r, seen = run(['de'])
            c.eq((r['ok'], r['procedures']), (True, {'de': {'ok': False, 'reason': 'fetch'}}), 'a procedures job that answers a refusal: the fetch of the zone is a success, the reason is said, the message is not copied', what='refusal')

            def boom(job, a, ctx):
                raise RuntimeError('boom')
            RJ.REGISTRY[('dfsproc', 'build')] = (boom, lambda a: {})
            r, seen = run(['de'])
            c.eq((r['ok'], r['procedures']), (True, {'de': {'ok': False, 'reason': 'error'}}), 'a procedures job that raises: nothing stops, `error` is said', what='exception')
            RJ.REGISTRY.pop(('dfsproc', 'build'))
            r, seen = run(['de'])
            c.eq((r['ok'], r['procedures']), (True, {'de': {'ok': False, 'reason': 'absent'}}), 'a launcher without the job: `absent`, no crash', what='absent')
    finally:
        ns['_fetch_source'] = keep[0]
        if keep[1] is not None:
            RJ.REGISTRY[('dfsproc', 'build')] = keep[1]


@case('K521', 'base/fetch of the source `enr51` (France) reads the ENR 1.7 table of levels with the ENR 5.1: one page each, once per cycle, the ENR 5.1 of the cycle already there is not asked again; route/levels_fr.json is written with its cycle and counted among the files written (SOG-0568)', 'K', static=True,
      rule='SOG-0568 (23 Nov 2026): SOG-0530 decided and delivered « the ENR 1.7 is read with the ENR 5.1, once per cycle, same host, one page » but only the /__aero/fetch dispatcher (aero_fetch.fetch) chained enr17 after enr51; base/fetch (_fetch_source) called aero_fetch.enr51 alone, so no « update » of France ever asked the ENR 1.7 page and route/levels_fr.json was never written (the route screen: « tableau de la France non lu »). No new host and no new page; the pages are simulated (no real network)')
def k521(c):
    RJ, BS, AF, DS = _mods()
    AC = importlib.import_module('aero_cycles')
    cur = AC.airac_start()
    kept = (AF.get, sys.modules.get('sia_enr17'), sys.modules.get('sia_enr51'))
    urls = []
    pages = []

    class Job:
        data = {}

        def cancelled(self):
            return False

        def log(self, *a):
            pass

        def step(self, *a, **k):
            pass

    class P17:
        @staticmethod
        def parse(page):
            return {'lower': {'ifr': [1]}, 'upper': {'ifr': [2]}}

    class P51:
        @staticmethod
        def parse(page):
            return [{'id': 'LFR1'}]

    def page(url, *a, **k):
        (urls if 'ENR-5.1' in url or 'ENR-1.7' in url else pages).append(url.rsplit('/', 1)[-1])      # the five pages of the routes (sia_pages, 22 Dec 2026) are counted apart: this case is about the ENR 5.1 and 1.7
        return b'<html></html>'

    AF.get = page
    sys.modules['sia_enr17'], sys.modules['sia_enr51'] = P17, P51
    import aero_eaip_html
    taken = aero_eaip_html.take
    aero_eaip_html.take = lambda data, today=None: ([], [])      # the READING of the five pages is not this case (K2409): the pages here are empty stand-ins
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = Path(td)
            levels = data / 'route' / 'levels_fr.json'
            # ---- the ENR 5.1 of the cycle is there (France « up to date » since the 5.1 landed): ONLY the ENR 1.7 is asked
            (data / 'sia' / 'zones' / 'fr').mkdir(parents=True)
            (data / 'sia' / 'zones' / 'fr' / f'enr51_fr_{cur}.json').write_text(json.dumps({'schema': 1, 'zone': 'fr', 'cycle': cur, 'zones': []}), encoding='utf-8')
            entry, files, errors, mods, cancelled = BS._fetch_source(Job(), str(data), 'fr', 'enr51')
            c.eq((urls, levels.is_file(), 'route/levels_fr.json' in mods, entry['state'], errors), (['FR-ENR-1.7-fr-FR.html'], True, True, 'downloaded', []), 'the ENR 5.1 of the cycle held: base/fetch asks the ENR 1.7 page alone, writes route/levels_fr.json and counts it among the written files', what='1.7 alone')
            doc = json.loads(levels.read_text(encoding='utf-8'))
            c.eq(doc.get('cycle'), cur, 'the table carries the cycle it was read for', what='cycle')
            # ---- a second call: the two files of the cycle are there, nothing is asked
            urls.clear()
            entry, files, errors, mods, cancelled = BS._fetch_source(Job(), str(data), 'fr', 'enr51')
            c.eq((urls, entry['state'], mods), ([], 'unchanged', []), 'both files of the cycle held: one reading per cycle and per page, nothing asked, nothing written', what='once per cycle')
            # ---- nothing held: both pages, the ENR 5.1 then the ENR 1.7
            for f in (levels, data / 'sia' / 'zones' / 'fr' / f'enr51_fr_{cur}.json'):
                f.unlink()
            urls.clear()
            entry, files, errors, mods, cancelled = BS._fetch_source(Job(), str(data), 'fr', 'enr51')
            c.eq((urls, sorted(m.rsplit('/', 1)[-1] for m in mods if not m.startswith('local/'))), (['FR-ENR-5.1-fr-FR.html', 'FR-ENR-1.7-fr-FR.html'], [f'enr51_fr_{cur}.json', 'levels_fr.json']), 'nothing held: the two pages of the SIA eAIP (same host), the two files written', what='both pages')
            # ---- the ENR 1.7 page that cannot be read (layout changed): the failure is said, nothing is invented, the ENR 5.1 stays
            levels.unlink()

            class Bad:
                @staticmethod
                def parse(page):
                    raise ValueError('layout changed')
            sys.modules['sia_enr17'] = Bad
            urls.clear()
            entry, files, errors, mods, cancelled = BS._fetch_source(Job(), str(data), 'fr', 'enr51')
            c.eq((entry['state'], levels.exists(), (data / 'sia' / 'zones' / 'fr' / f'enr51_fr_{cur}.json').is_file()), ('failed', False, True), 'an unreadable ENR 1.7 page: the source is said failed, no table written, the ENR 5.1 file kept', what='unreadable page')
    finally:
        aero_eaip_html.take = taken
        AF.get = kept[0]
        for name, mod in (('sia_enr17', kept[1]), ('sia_enr51', kept[2])):
            if mod is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = mod


def _gain_zone(data, ST, BA, zone, version, cycle, inputs=()):
    """Une zone construite sur un dossier inventé : ses fichiers compilés (`{}`), la version du lecteur qui l'a lue, les fichiers bruts donnés (chemins relatifs à data/sia)."""
    d = data / 'sia' / 'base' / zone / cycle
    d.mkdir(parents=True, exist_ok=True)
    (d / 'meta.json').write_text(json.dumps({'schema': 2, 'zone': zone, 'cycle': cycle, 'kind': 'meta', 'parserVersion': version, 'data': {}}), encoding='utf-8')
    for k in BA.KINDS:
        if k != 'meta':
            (d / f'{k}.json').write_text('{}', encoding='utf-8')
    for rel in inputs:
        f = data / 'sia' / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text('x', encoding='utf-8')


@case('K522', 'base/status: a country built by an OLDER reader is « up to date » (its data serve) and says in `gains` what a relecture (no download) or an update (one page) would bring — never « parser-old » above the format the page still reads; a piece the code expects and the country never read (France: route/levels_fr.json) is an `update` gain (SOG-0568)', 'K', static=True,
      rule='SOG-0568 (the user, 23 Nov 2026: « tous les pays sont à mettre à jour. le souci, on ne va pas le faire, simplement pour une évolution mineure du parser »): every country built before the reader 31 was `stale` / `parser-old` (the brown of the out-of-date) although its data serve. Now: `parser-old` only BELOW the format shared/sia_base.js COMPAT still reads; otherwise the zone is up to date and `gains` { redo, update } lists, from tools/base_gains.py (one line per reader evolution, label in four languages, scope by country or by source), the gains the reader that built it does not have: `redo` = a relecture of the sources already on the workstation, no download; `update` = a piece never read (a page to download). A zone to rebuild offers no relecture')
def k522(c):
    RJ, BS, AF, DS = _mods()
    AC = importlib.import_module('aero_cycles')
    BG = importlib.import_module('base_gains')
    BA = types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__)
    ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
    status, check_s = RJ.REGISTRY[('base', 'status')]
    cur = AC.airac_start()
    parser = ST.parser_version()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        data.mkdir()
        _gain_zone(data, ST, BA, 'fr', 28, cur, [f'XML_SIA_{cur}.xml', f'AIXM4.5_all_FR_OM_{cur}.xml', f'zones/fr/enr51_fr_{cur}.json'])      # the French sources there (the SIA, SOG-0791: its lines of gain are carried by its files), read by the reader 28
        _gain_zone(data, ST, BA, 'gb', 30, cur, ['zones/gb/EG_AIP_DS_FULL_20261001.xml'])
        _gain_zone(data, ST, BA, 'it', 30, cur, ['openaip/it_apt.geojson'])             # a country no line of the table names
        _gain_zone(data, ST, BA, 'se', 28, cur, ['openaip/se_asp.geojson'])             # openAIP airspaces, read by the reader 28
        _gain_zone(data, ST, BA, 'dk', 13, cur, ['openaip/dk_asp.geojson'])             # a format the page no longer reads
        _gain_zone(data, ST, BA, 'no', 28, cur)                                         # no source file on the workstation
        _gain_zone(data, ST, BA, 'nl', 28, cur, ['openaip/nl_asp.geojson'])
        (data / 'sia' / 'base' / 'nl' / cur / 'navaids.json').unlink()                  # a file missing: a zone to rebuild
        ctx = {'data': str(data), 'downloads': lambda: []}
        z = status(RJ.Job('base', 'status', {}), check_s({'zones': ['fr', 'gb', 'it', 'se', 'dk', 'no', 'nl'], 'personal': []}), ctx)['zones']
        ids = lambda k, key: [g['id'] for g in z[k]['gains'][key]]
        c.eq({k: (v['state'], v['buildable']) for k, v in z.items()},
             {'fr': ('up-to-date', False), 'gb': ('up-to-date', False), 'it': ('up-to-date', False), 'se': ('up-to-date', False), 'dk': ('stale', True), 'no': ('up-to-date', False), 'nl': ('stale', True)},
             'built by an older reader (28, 30): up to date, nothing to rebuild; below the format the page reads (13): to rebuild, with its reason; a missing file: to rebuild', what='states')
        c.eq([x['code'] for x in z['dk']['reasons']], ['parser-old'], '`parser-old` stays for the format the page no longer reads', what='parser-old')
        c.eq((ids('fr', 'redo'), ids('fr', 'update')), (['v29-fr-usual-names', 'v33-fr-volume-limits', 'v37-magnetic-declination'], ['fr-levels-table']), 'France read by 28: the usual names, the limits and hours of its FIR, UIR and free-route areas and the magnetic declination (a relecture), and the levels table never read (an update)', what='fr')
        c.eq((ids('gb', 'redo'), ids('gb', 'update'), ids('gb', 'waitsTick')), ([], [], ['v31-gb-uir-fra']), 'the United Kingdom read by 30, its only file being NATS (the personal licence) and the box not ticked: the London UIR is not a relecture, it waits for the tick', what='gb')
        c.eq((ids('it', 'redo'), ids('it', 'update')), (['v37-magnetic-declination', 'v38-openaip-nature'], []), 'Italy, built on the airport layer of openAIP by 30: only what that layer brings, the magnetic declination (version 37) and the nature of the aerodromes (version 38), nothing else', what='it')
        # 4 Dec 2026, reader 36: the same airspace file now also brings the class A to E areas published without a type; a relecture, no download (the line is scoped like that of 29)
        c.eq((ids('se', 'redo'), ids('se', 'update')), (['v29-openaip-hours', 'v36-openaip-untyped'], []), 'by source: the openAIP airspaces on the workstation, read by 28: the hours of the areas, and the areas of class A to E published without a type', what='se')
        c.eq((ids('no', 'redo'), ids('no', 'update')), ([], []), 'no gain for a country the scope does not reach', what='no')
        c.eq((z['nl']['gains'], z['dk']['gains']), ({'redo': [], 'update': [], 'waitsTick': []}, {'redo': [], 'update': [], 'waitsTick': []}), 'a zone to rebuild offers no relecture', what='stale')
        g = z['fr']['gains']['redo'][0]
        c.eq((g['kind'], [isinstance(x, str) and bool(x.strip()) for x in g['label']], 'source' in g), ('absent', [True] * 4, False), 'a gain: its kind and one sentence per language', what='shape')
        c.eq(z['fr']['gains']['update'][0]['source'], 'enr51', 'a piece to download says its source', what='piece source')
        # the table of France read: the levels file of the cycle there, the update gain goes
        (data / 'route').mkdir()
        (data / 'route' / 'levels_fr.json').write_text(json.dumps({'schema': 1, 'zone': 'fr', 'cycle': cur}), encoding='utf-8')
        z = status(RJ.Job('base', 'status', {}), check_s({'zones': ['fr'], 'personal': []}), ctx)['zones']
        c.eq(ids('fr', 'update'), [], 'route/levels_fr.json read: the piece is no longer missing', what='piece read')
        (data / 'route' / 'levels_fr.json').write_text('[' * 70000, encoding='utf-8')
        z = status(RJ.Job('base', 'status', {}), check_s({'zones': ['fr'], 'personal': []}), ctx)['zones']
        c.eq(ids('fr', 'update'), ['fr-levels-table'], 'an unreadable (or too large) file is not a piece', what='piece unreadable')
        # built by the CURRENT reader: nothing missing for the versions
        _gain_zone(data, ST, BA, 'gb', parser, cur, ['zones/gb/EG_AIP_DS_FULL_20261001.xml'])
        z = status(RJ.Job('base', 'status', {}), check_s({'zones': ['gb'], 'personal': []}), ctx)['zones']
        c.eq((z['gb']['state'], z['gb']['gains']), ('up-to-date', {'redo': [], 'update': [], 'waitsTick': []}), 'built by the current reader: plain green, nothing offered', what='current')


@case('K1111', 'base/status: a gain that rests ONLY on sources of the personal licence that the box does not declare is not a « relecture possible » — it waits for the tick (`gains.waitsTick`, the same label, no gesture) because the relecture would not read the file; once the tick is set, a country BUILT by the launcher (with the record that base/build always writes) is « to redo » (`stale`, `inputs-changed`): the update brings the gain; a source that is not personal is a relecture without the tick',
      'K', static=True, tags=('personal-use',),
      rule='SOG-0772 (the ergonomist, 2 Dec 2026): « que dit la fiche d\'un pays dont le gain ne tient qu\'à une source personal SANS coche ? L\'attendu : la coche d\'abord (waitsTick), pas « relecture possible » » ; the tree carries the record of the build, as `tools/regen/base.py` writes it — a tree with no record is a country built before SOG-0260 and is not the real state')
def k1111(c):
    RJ, BS, AF, DS = _mods()
    AC = importlib.import_module('aero_cycles')
    SB = importlib.import_module('regen.base_state')
    BA = types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__)
    ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
    status, check_s = RJ.REGISTRY[('base', 'status')]
    cur = AC.airac_start()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        data.mkdir()

        def built(zone, version, files, personal=()):
            """A country built by the reader `version` WITHOUT the tick, with its points, and the record of the build as base.py writes it (the signature of the files that the build reads, the list `personal` of that build)."""
            _gain_zone(data, ST, BA, zone, version, cur, files)
            d = data / 'sia' / 'base' / zone / cur
            for k in ('points', 'airways'):
                (d / f'{k}.json').write_text(json.dumps({'schema': 2, 'zone': zone, 'cycle': cur, 'kind': k, 'data': [{'id': 'AXOPA'}] if k == 'points' else []}), encoding='utf-8')
            SB.write_record(str(data), zone, cycle=cur, builtAt='2026-12-02T10:00:00Z', parserVersion=version, personal=list(personal), inputs=SB.signature(SB.inputs_of(str(data), zone, list(personal)), None))
        built('cz', 31, ['zones/cz/anscr_cz_enr_2026-11-26_2026-12-01.geojson'])      # a file of ANSCR only (personal licence)
        built('sk', 31, ['zones/sk/lps_sk_enr_2026-11-26_2026-12-01.geojson', 'openaip/sk_asp.geojson'])      # LPS (personal) AND openAIP (not): the gain of version 32 rests on LPS only
        built('fr', 28, [f'XML_SIA_{cur}.xml', f'AIXM4.5_all_FR_OM_{cur}.xml', f'zones/fr/enr51_fr_{cur}.json'])      # sources that are not personal
        ctx = {'data': str(data), 'downloads': lambda: []}

        def read(personal, zones=('cz', 'sk', 'fr')):
            z = status(RJ.Job('base', 'status', {}), check_s({'zones': list(zones), 'personal': personal}), ctx)['zones']
            return {k: (z[k]['state'], [r['code'] for r in z[k]['reasons']], tuple([g['id'] for g in z[k]['gains'][key]] for key in ('redo', 'update', 'waitsTick'))) for k in zones}
        none, wait = ([], [], []), ([], [], ['v32-airway-level-series'])
        # 4 Dec 2026, reader 36: Slovakia also holds the airspace file of openAIP, which is not of the personal licence; a relecture reads it without any tick and brings the line of 36
        beside = (['v36-openaip-untyped'], [], ['v32-airway-level-series'])
        c.eq(sorted(SB.inputs_of(str(data), 'sk', [])), ['openaip/sk_asp.geojson'], 'box not ticked: what a build of Slovakia reads is the openAIP file, never that of LPS', what='what a reread reads')
        got = read([])
        c.eq((got['cz'], got['sk']), (('up-to-date', [], wait), ('up-to-date', [], beside)),
             'box not ticked: the Czech and the Slovak files are of the personal licence — the gain of version 32 waits for the tick, it is NOT a relecture (not even an update); in Slovakia the other file, openAIP, does not change that (the gain of 32 rests on LPS) and offers its own relecture, that of version 36', what='no tick')
        c.eq(got['fr'], ('up-to-date', [], (['v29-fr-usual-names', 'v33-fr-volume-limits', 'v37-magnetic-declination'], ['fr-levels-table'], [])), 'France, a source that is not personal: a relecture and an update without any tick', what='not personal')
        got = read(['anscr', 'lps'])
        c.eq((got['cz'], got['sk']), ((('stale', ['inputs-changed'], none)), (('stale', ['inputs-changed'], none))),
             'box ticked for the two sources: the file is a NEW input of the build record, the country is `stale` (« to redo »: the update reads the file and brings the gain), and a country with a reason offers no gain', what='ticked')
        got = read(['lps'])
        c.eq((got['cz'], got['sk']), (('up-to-date', [], wait), ('stale', ['inputs-changed'], none)), 'the box is per source: ticked for LPS only, Slovakia is to redo and the Czech Republic still waits', what='per source')
        z = status(RJ.Job('base', 'status', {}), check_s({'zones': ['cz'], 'personal': []}), ctx)['zones']['cz']
        g = z['gains']['waitsTick'][0]
        c.eq((z['state'], sorted(g), [isinstance(x, str) and bool(x.strip()) for x in g['label']]), ('up-to-date', ['id', 'kind', 'label'], [True] * 4), 'the zone stays up to date; the waiting gain has the same shape and the same four-language words as a relecture', what='shape')


def _built_with_record(data, ST, BA, SB, cur, zone, version, files, personal=()):
    """A country BUILT with the record that `base/build` writes (base.py: the signature of the files that the build reads, the list `personal` of that build), the box declaring `personal` at that build; with its points."""
    _gain_zone(data, ST, BA, zone, version, cur, files)
    d = data / 'sia' / 'base' / zone / cur
    for k in ('points', 'airways'):
        (d / f'{k}.json').write_text(json.dumps({'schema': 2, 'zone': zone, 'cycle': cur, 'kind': k, 'data': [{'id': 'AXOPA'}] if k == 'points' else []}), encoding='utf-8')
    SB.write_record(str(data), zone, cycle=cur, builtAt='2026-12-02T10:00:00Z', parserVersion=version, personal=list(personal), inputs=SB.signature(SB.inputs_of(str(data), zone, list(personal)), None))


@case('K1134', 'base/status (SOG-0773): `personalUnread` — the sources of the personal licence whose file is on the workstation and that the build in place did not read for lack of the tick; identifiers only; it stays after a reread without the tick (when the gain is gone), goes once the box declares the source, is empty for a source that is not personal, and coexists with `waitsTick`',
      'K', static=True, tags=('personal-use',),
      rule='SOG-0773 (the ergonomist, 2 Dec 2026): « base/status donne, dans une liste à part, par zone, les sources personal dont le fichier est présent mais n\'a pas été lu faute de coche. La liste est fermée et bornée, avec des identifiants de source seulement, jamais de chemin ni de nom de fichier. » — played on trees that carry the record of the build, as base.py writes it')
def k1134(c):
    RJ, BS, AF, DS = _mods()
    AC = importlib.import_module('aero_cycles')
    SB = importlib.import_module('regen.base_state')
    BA = types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__)
    ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
    status, check_s = RJ.REGISTRY[('base', 'status')]
    cur = AC.airac_start()
    cz = 'zones/cz/anscr_cz_enr_2026-11-26_2026-12-01.geojson'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        data.mkdir()
        ctx = {'data': str(data), 'downloads': lambda: []}

        def read(personal, zones):
            z = status(RJ.Job('base', 'status', {}), check_s({'zones': list(zones), 'personal': personal}), ctx)['zones']
            return {k: (z[k]['state'], z[k]['personalUnread'], [g['id'] for g in z[k]['gains']['waitsTick']], [g['id'] for g in z[k]['gains']['redo']]) for k in zones}
        # built by the reader 31 with no tick: the gain waits AND the file is said unread
        _built_with_record(data, ST, BA, SB, cur, 'cz', 31, [cz])
        c.eq(read([], ['cz'])['cz'], ('up-to-date', ['anscr'], ['v32-airway-level-series'], []), 'built without the tick, the file of ANSCR on the workstation: the source is listed, and the gain waits for the tick (both at once)', what='waits')
        # the pilot REREADS without the tick (the build record of a build by the current reader, the box not declaring the source): the gain is gone, the source stays listed
        _built_with_record(data, ST, BA, SB, cur, 'cz', SB.parser_version(), [cz])
        c.eq(read([], ['cz'])['cz'], ('up-to-date', ['anscr'], [], []), 'a reread without the tick: the gain disappears, the list still says that the file of ANSCR was not read', what='reread no tick')
        # the box declares the source: it is no longer « unread for lack of the tick » (the reason of the rebuild says it, K1135)
        c.eq(read(['anscr'], ['cz'])['cz'][:2], ('stale', []), 'the box ticked: the list is empty', what='ticked')
        # a source that is not personal: never listed
        _built_with_record(data, ST, BA, SB, cur, 'fr', 28, [f'zones/fr/enr51_fr_{cur}.json'])
        c.eq(read([], ['fr'])['fr'][1], [], 'a source that is not personal is never listed', what='not personal')
        # built WITH the tick, then the box is cleared: the reason `personal-undeclared` says it, the source was READ by the build: not listed
        _built_with_record(data, ST, BA, SB, cur, 'cz', SB.parser_version(), [cz], personal=['anscr'])
        got = status(RJ.Job('base', 'status', {}), check_s({'zones': ['cz'], 'personal': []}), ctx)['zones']['cz']
        c.eq((got['personalUnread'], [r['code'] for r in got['reasons']]), ([], ['personal-undeclared']), 'a source that the build READ and that the box no longer declares is `personal-undeclared`, not « unread »', what='undeclared')
        # identifiers only, from the closed list, bounded
        every = status(RJ.Job('base', 'status', {}), check_s({'zones': ['cz', 'fr'], 'personal': []}), ctx)['zones']
        listed = [x for z in every.values() for x in z['personalUnread']]
        c.eq(all(isinstance(x, str) and x in AC.PERSONAL_CYCLED and '/' not in x and '.' not in x for x in listed) and all(len(z['personalUnread']) <= len(AC.PERSONAL_CYCLED) for z in every.values()), True, 'only identifiers of the closed list of the personal sources, never a path or a file name', what='closed')


@case('K1135', 'base/status (SOG-0773, point 8): once the box declares a source that the build in place had not read, the reason of the rebuild NAMES it (`firstRead`, with `modified` = 0) and is not « one source file modified »; a real modification of a file that the build had read, and a NEW file of a source that it had read, carry `modified` and no `firstRead`',
      'K', static=True, tags=('personal-use',),
      rule='SOG-0773 point 8 (the ergonomist): « après la coche, la raison de reconstruction nomme cette source, et non « 1 fichier source modifié » » — the launcher tells the two apart by the record of the build (`inputs` and `personal`): a file that the record does not know, of a personal source that its `personal` list does not hold, is a FIRST reading')
def k1135(c):
    RJ, BS, AF, DS = _mods()
    AC = importlib.import_module('aero_cycles')
    SB = importlib.import_module('regen.base_state')
    BA = types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__)
    ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
    status, check_s = RJ.REGISTRY[('base', 'status')]
    cur = AC.airac_start()
    lps = 'zones/sk/lps_sk_enr_2026-11-26_2026-12-01.geojson'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        data.mkdir()
        ctx = {'data': str(data), 'downloads': lambda: []}

        def reason(personal, zone):
            z = status(RJ.Job('base', 'status', {}), check_s({'zones': [zone], 'personal': personal}), ctx)['zones'][zone]
            r = next((x for x in z['reasons'] if x['code'] == 'inputs-changed'), None)
            return (z['state'], None if r is None else (r['count'], r['modified'], r.get('firstRead')), z['personalUnread'])
        # built by the launcher WITHOUT the tick; the file of LPS on the workstation; then the box declares LPS
        _built_with_record(data, ST, BA, SB, cur, 'sk', SB.parser_version(), [lps, 'openaip/sk_asp.geojson'])
        c.eq(reason(['lps'], 'sk'), ('stale', (1, 0, ['lps']), []), 'the first reading of LPS: one file, none modified, LPS named', what='first read')
        # a REAL modification: built WITH the tick (the record holds LPS and the signature of its file), then the file changes
        _built_with_record(data, ST, BA, SB, cur, 'sk', SB.parser_version(), [lps, 'openaip/sk_asp.geojson'], personal=['lps'])
        (data / 'sia' / lps).write_text('changed', encoding='utf-8')
        c.eq(reason(['lps'], 'sk'), ('stale', (1, 1, None), []), 'a file that the build had read and that changed: one modification, no first reading', what='modified')
        # a NEW file of a source that the build had read (another amendment of LPS): a modification, not a first reading
        _built_with_record(data, ST, BA, SB, cur, 'sk', SB.parser_version(), [lps, 'openaip/sk_asp.geojson'], personal=['lps'])
        (data / 'sia' / 'zones' / 'sk' / 'lps_sk_enr_2026-12-01_2026-12-02.geojson').write_text('x', encoding='utf-8')
        c.eq(reason(['lps'], 'sk')[1:], ((1, 1, None), []), 'a new file of a source that the build had read is a modification, not the first reading of the source', what='new file')
        # both at once: the first reading of ANSCR and the change of a file of LPS read before — a country with the two sources
        _built_with_record(data, ST, BA, SB, cur, 'cz', SB.parser_version(), ['zones/cz/anscr_cz_enr_2026-11-26_2026-12-01.geojson'])
        c.eq(reason(['anscr'], 'cz'), ('stale', (1, 0, ['anscr']), []), 'one more country: the same (the record says that ANSCR was not read)', what='cz')
        # a record with no list `personal` (an old record): nothing is claimed
        rec = SB.read_record(str(data), 'cz')
        SB.write_record(str(data), 'cz', **{k: v for k, v in rec.items() if k not in ('zone', 'personal')})
        c.eq(reason(['anscr'], 'cz')[1], (1, 1, None), 'a record that does not say which sources it read: the launcher does not guess, it is a plain change', what='old record')


@case('K1136', 'base/status (SOG-0773): the record of the build is read as UNTRUSTED — a list `personal` with an element that is not a string (a list, a dictionary, a number) does not raise, the strings only count; a `personal` that is not a list claims nothing',
      'K', static=True, tags=('personal-use',),
      rule='SOG-0773 (BUGS, after the debt noted by Security on 2 Dec): the verb never falls on the content of a file of data/local — `data/local/build/<zone>.json` is read as not trusted')
def k1136(c):
    RJ, BS, AF, DS = _mods()
    AC = importlib.import_module('aero_cycles')
    SB = importlib.import_module('regen.base_state')
    BA = types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__)
    ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
    status, check_s = RJ.REGISTRY[('base', 'status')]
    cur = AC.airac_start()
    lps = 'zones/sk/lps_sk_enr_2026-11-26_2026-12-01.geojson'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        data.mkdir()
        ctx = {'data': str(data), 'downloads': lambda: []}
        _built_with_record(data, ST, BA, SB, cur, 'sk', SB.parser_version(), [lps, 'openaip/sk_asp.geojson'])
        record = SB.read_record(str(data), 'sk')
        got = {}
        for label, personal in (('hostile', [[], {}, 3, None, 'lps']), ('not a list', 'lps'), ('only hostile', [[], {}])):
            SB.write_record(str(data), 'sk', **{**{k: v for k, v in record.items() if k != 'zone'}, 'personal': personal})
            for declared in ([], ['lps']):
                try:
                    z = status(RJ.Job('base', 'status', {}), check_s({'zones': ['sk'], 'personal': declared}), ctx)['zones']['sk']
                    r = next((x for x in z['reasons'] if x['code'] == 'inputs-changed'), None)
                    got[(label, tuple(declared))] = (z['personalUnread'], None if r is None else (r['modified'], r.get('firstRead')))
                except Exception as e:      # the verb must NEVER fall on the content of that file
                    got[(label, tuple(declared))] = type(e).__name__
        c.eq(got, {('hostile', ()): ([], None), ('hostile', ('lps',)): ([], (1, None)),
                   ('not a list', ()): (['lps'], None), ('not a list', ('lps',)): ([], (1, None)),
                   ('only hostile', ()): (['lps'], None), ('only hostile', ('lps',)): ([], (0, ['lps']))},
             'no exception: a `personal` that holds the string « lps » among hostile elements says LPS was read — not listed, and its file that the record does not know is a modification, not a first reading; a `personal` that is not a list claims nothing (listed unticked, a plain change ticked); one with no string at all says nothing was read: listed unticked, the first reading of LPS ticked', what='untrusted record')


@case('K1159', 'base/status (SOG-0777): the Irish airway direction is a PIECE gain, an UPDATE (never a reread): the country ie holds a file of its source (airnav) that was written before the direction was read — « direction of the airways (not there today) » is offered as an update; waiting for the tick while the box does not declare the personal source; gone once the file carries `directionAudit`; for no other country; its country is read from the PROFILE of the source',
      'K', static=True, tags=('personal-use', 'airnav'),
      rule='SOG-0777 (the ergonomist, 2 Dec 2026): « une ligne `piece`, c\'est-à-dire une mise à jour, jamais une relecture » ; « la portée se lit du profil, pas d\'une liste recopiée. Un cas rouge sans la ligne, sur un fichier inventé sans `directionAudit`. »')
def k1159(c):
    RJ, BS, AF, DS = _mods()
    AC = importlib.import_module('aero_cycles')
    BG = importlib.import_module('base_gains')
    SB = importlib.import_module('regen.base_state')
    BA = types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__)
    ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
    status, check_s = RJ.REGISTRY[('base', 'status')]
    cur = AC.airac_start()
    name = 'zones/ie/airnav_ie_enr_' + cur.replace('-', '') + '.geojson'
    line = [g for g in BG.GAINS if g['id'] == 'ie-airway-direction']
    c.eq((len(line), BG.source_zone('airnav'), line[0]['source'], 'zones' not in line[0], 'since' not in line[0]), (1, 'ie', 'airnav', True, True),
         'one line, a piece of the source airnav; the country is NOT written in the table: it is the zone of the profile of the source', what='line')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        data.mkdir()
        ctx = {'data': str(data), 'downloads': lambda: []}

        def read(personal, zones=('ie', 'cz')):
            z = status(RJ.Job('base', 'status', {}), check_s({'zones': list(zones), 'personal': personal}), ctx)['zones']
            return {k: (z[k]['state'], tuple([g['id'] for g in z[k]['gains'][key]] for key in ('redo', 'update', 'waitsTick'))) for k in zones}
        _built_with_record(data, ST, BA, SB, cur, 'ie', SB.parser_version(), [name], personal=['airnav'])

        def put(text, personal=('airnav',)):
            """The Irish file as a BUILD of the launcher saw it: its content, and the record of the build with its signature (a file changed after the record would be `inputs-changed`)."""
            (data / 'sia' / name).write_text(text, encoding='utf-8')
            SB.write_record(str(data), 'ie', cycle=cur, builtAt='2026-12-02T10:00:00Z', parserVersion=SB.parser_version(), personal=list(personal), inputs=SB.signature(SB.inputs_of(str(data), 'ie', list(personal)), None))
        put(json.dumps({'type': 'FeatureCollection', 'features': []}))      # the file as it was written BEFORE the direction was read: no `directionAudit`
        _built_with_record(data, ST, BA, SB, cur, 'cz', SB.parser_version(), ['zones/cz/anscr_cz_enr_2026-11-26_2026-12-01.geojson'], personal=['anscr'])
        got = read(['airnav', 'anscr'])
        c.eq(got['ie'][1], ([], ['ie-airway-direction', 'ie-airway-ceilings', 'ie-airway-navaids'], []), 'the file has none of the three marks: the THREE lines are offered, as UPDATES (the source is declared), never a reread', what='update')
        c.eq(got['cz'][1], ([], [], []), 'another country is not offered it', what='other country')
        gain = status(RJ.Job('base', 'status', {}), check_s({'zones': ['ie'], 'personal': ['airnav', 'anscr']}), ctx)['zones']['ie']['gains']['update'][0]
        profile = importlib.import_module('aip.sources').load()['airnav']
        both = status(RJ.Job('base', 'status', {}), check_s({'zones': ['ie'], 'personal': ['airnav', 'anscr']}), ctx)['zones']['ie']['gains']['update']
        c.eq(({g['source'] for g in both}, {g['pages'] for g in both}), ({'airnav'}, {3}), 'the lines name the SAME source and the same three documents: ONE gesture, ONE download (the screen counts the pages of a source once)', what='one gesture')
        c.eq((gain['source'], gain['pages'], gain['pages'] == len(profile['layout']['parts']), sorted(gain)), ('airnav', 3, True, ['id', 'kind', 'label', 'pages', 'source']),
             '« Avec téléchargement de {n} pages » : n is COUNTED on the profile (the documents of `layout.parts`: ENR 3.3, ENR 4.1 and ENR 4.4), never written; the page AIM that finds the edition is the means, not a page', what='pages')
        c.eq(BS._pieces_only(str(data), 'ie', {'airnav'}, ctx), {'airnav'}, 'the gesture of a country up to date that lacks only this piece asks that source ALONE (no other page, no reread)', what='pieces only')
        put(json.dumps({'type': 'FeatureCollection', 'features': []}), personal=())      # the country BUILT without the tick: the build did not read the file of airnav
        got = read([])
        c.eq(got['ie'], ('up-to-date', ([], [], ['ie-airway-direction', 'ie-airway-ceilings', 'ie-airway-navaids'])), 'built without the tick, the box not declaring the personal source: the update would not read it, the gain waits for the tick (no update, no reread)', what='waits')
        # the piece of France (a path, a source that is not personal) is UNCHANGED: an update, with its source and no `pages`, whatever the box says
        _built_with_record(data, ST, BA, SB, cur, 'fr', 28, [f'zones/fr/enr51_fr_{cur}.json'])
        for personal in ([], ['airnav', 'anscr']):
            fr = status(RJ.Job('base', 'status', {}), check_s({'zones': ['fr'], 'personal': personal}), ctx)['zones']['fr']['gains']
            piece = [g for g in fr['update'] if g['id'] == 'fr-levels-table']
            c.eq((len(piece), piece[0]['source'], 'pages' in piece[0], [g['id'] for g in fr['waitsTick']]), (1, 'enr51', False, []), 'the piece of France: still an update, its source, no number of pages, never waiting for a tick', what='france ' + str(len(personal)))
        # the file carries the audit: the piece is there
        put(json.dumps({'type': 'FeatureCollection', 'features': [], 'directionAudit': {'complete': True}}))
        c.eq(read(['airnav', 'anscr'])['ie'][1], ([], ['ie-airway-ceilings', 'ie-airway-navaids'], []), 'a file read WITH the direction but WITHOUT the level notes (no `levelNotes`): the direction line is gone, the two others are offered (red without the line)', what='audit only')
        put(json.dumps({'type': 'FeatureCollection', 'features': [], 'directionAudit': {'complete': True}, 'levelNotes': {'ceilings': 0, 'minima': 0}}))
        c.eq(read(['airnav', 'anscr'])['ie'][1], ([], ['ie-airway-navaids'], []), 'a file read without the ENR 4.1 (no `navaidJoin`): « airways better read » alone is offered', what='before the join')
        put(json.dumps({'type': 'FeatureCollection', 'features': [], 'directionAudit': {'complete': True}, 'levelNotes': {'ceilings': 0, 'minima': 0}, 'navaidJoin': {'datum': 'WGS84', 'reference': 'invented'}}))
        c.eq(read(['airnav', 'anscr'])['ie'][1], ([], [], []), 'the file carries the three marks: nothing is offered', what='present')
        # an unreadable or oversize file has no audit
        put('[' * 70000)
        c.eq(read(['airnav', 'anscr'])['ie'][1][1], ['ie-airway-direction', 'ie-airway-ceilings', 'ie-airway-navaids'], 'an unreadable file has none of the marks: the three lines are offered', what='unreadable')


@case('K1160', 'Ireland download (SOG-0777): the edition in force is read AGAIN when the file that the workstation holds was written before the direction was read (no `directionAudit`) — the same four requests to the same host as a new edition; with the audit it is not read again (one request); all or nothing: a refusal of the host, a page that gives no point or no leg leave the file in place, byte for byte',
      'K', static=True, tags=('airnav',),
      rule='SOG-0777 (the ergonomist): « tout ou rien : si la reprise échoue ou si l\'hôte refuse, le fichier en place reste, et le refus n\'est pas contourné » ; « aucun hôte nouveau : la même requête que le téléchargement d\'aujourd\'hui »')
def k1160(c):
    RJ, BS, AF, DS = _mods()
    fx = ROOT / 'frame' / 'aerodb' / 'test' / 'fixtures' / 'airnav'
    aim, p44, p33 = [(fx / n).read_text(encoding='utf-8') for n in ('aim-extract.html', 'EI-ENR-4.4-extract.html', 'EI-ENR-3.3-Z999.html')]
    p41 = (ROOT / 'tests' / 'fixtures' / 'enr_navaid_join' / 'navaids.html').read_text(encoding='utf-8')
    routes = {'aeronautical-information-management': aim.encode(), 'EI-ENR-4.4-en-IE.html': p44.encode(), 'EI-ENR-3.3-en-IE.html': p33.encode(), 'EI-ENR-4.1-en-IE.html': p41.encode()}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        folder = data / 'sia' / 'zones' / 'ie'
        folder.mkdir(parents=True)
        path = folder / 'airnav_ie_enr_20261029.geojson'
        old = json.dumps({'type': 'FeatureCollection', 'features': []}).encode('utf-8')      # written BEFORE the direction was read: no audit
        path.write_bytes(old)
        # all or nothing: the host refuses a page, or the page gives no leg: the file stays as it was
        for label, bad in (('a refusal of the host', {**routes, 'EI-ENR-3.3-en-IE.html': ('http', 503)}), ('a page with no leg', {**routes, 'EI-ENR-3.3-en-IE.html': b'<p>nothing</p>'})):
            with _Net(AF, bad) as net:
                out, err = AF.airnav(str(data))
            c.eq((out, bool(err), path.read_bytes() == old), ([], True, True), f'{label}: an error is said, nothing is written, the file in place is the same bytes', what=label)
        with _Net(AF, routes) as net:
            out, err = AF.airnav(str(data))
        c.eq((err, [(f['name'], f['unchanged']) for f in out], len(net.calls), all(u.startswith('https://www.airnav.ie/') for u, _ in net.calls)), ([], [('airnav_ie_enr_20261029.geojson', False)], 4, True),
             'a file without the audit: the edition is read again, four requests (the AIM page, ENR 4.4, ENR 3.3, ENR 4.1), only the host of today', what='reread')
        got = json.loads(path.read_text(encoding='utf-8'))
        c.eq(('directionAudit' in got, any('dir' in f['properties'] for f in got['features'] if f['properties'].get('sog') == 'airway')), (True, True), 'the new file carries the audit and the direction of the leg', what='written')
        with _Net(AF, {'aeronautical-information-management': aim.encode()}) as net2:
            out2, err2 = AF.airnav(str(data))
        c.eq((err2, [f['unchanged'] for f in out2], len(net2.calls)), ([], [True], 1), 'with the audit: not read again, only the AIM page is asked', what='unchanged')
        # a file read WITH the direction but WITHOUT the level notes is read again as well (the mark `levelNotes` is the second line of the gain)
        path.write_text(json.dumps({'type': 'FeatureCollection', 'features': [], 'directionAudit': {'complete': True}}), encoding='utf-8')
        with _Net(AF, routes) as net3:
            out3, err3 = AF.airnav(str(data))
        c.eq((err3, [f['unchanged'] for f in out3], len(net3.calls), 'levelNotes' in json.loads(path.read_text(encoding='utf-8'))), ([], [False], 4, True), 'the audit without the level notes: read again (four requests), the mark is written', what='audit only')
        path.write_text(json.dumps({'type': 'FeatureCollection', 'features': [], 'directionAudit': {'complete': True}, 'levelNotes': {'ceilings': 0, 'minima': 0}}), encoding='utf-8')
        with _Net(AF, routes) as net4:
            out4, err4 = AF.airnav(str(data))
        c.eq((err4, [f['unchanged'] for f in out4], len(net4.calls), 'navaidJoin' in json.loads(path.read_text(encoding='utf-8'))), ([], [False], 4, True), 'a file read without the ENR 4.1: read again, the mark of the join is written', what='before the join')
        for odd in ('[' * 70000, '[]', 'not json'):
            path.write_text(odd, encoding='utf-8')
            c.eq(AF.airnav_has_direction(str(path)), False, 'an unreadable file, a list or a text has no direction: read again', what='odd ' + odd[:6])


@case('K1392', 'Ireland download: a conversion that is refused writes ONE fixed sentence and not a word of the exception — an unresolved navaid (its identifier is read on the page), a page with no leg, a beacon row whose id has no value (read as absent: the point stays unresolved), a TypeError or an AttributeError of the reader; the cause goes to the console of the launcher, one line, bounded, without a control character; the file in place stays',
      'K', static=True, tags=('airnav',),
      rule='the ergonomist, 4 Dec 2026 (through the relay): « pour tout ValueError de convert, airnav() écrit UNE phrase fixe… le texte de l’exception va au journal du lanceur, borné, jamais à l’écran. Cela couvre aussi l’identifiant lu sur la page »')
def k1392(c):
    import contextlib
    import io
    from unittest.mock import patch
    RJ, BS, AF, DS = _mods()
    import airnav_eaip as A
    import console_log
    said = "AirNav Ireland : édition en vigueur refusée à la lecture (page changée ?) ; rien n’est remplacé."
    fx = ROOT / 'frame' / 'aerodb' / 'test' / 'fixtures' / 'airnav'
    nav = ROOT / 'tests' / 'fixtures' / 'enr_navaid_join'
    aim, p44 = [(fx / n).read_bytes() for n in ('aim-extract.html', 'EI-ENR-4.4-extract.html')]
    printed = (nav / 'routes.html').read_text(encoding='utf-8')
    position = '515700.0N\u00a00070000.0W'      # as the invented page prints it: a NO-BREAK space between the two coordinates
    blank = printed.replace(position, '')      # the ENR 3.3 names the point by its navaid alone
    c.eq((printed.count(position), blank != printed), (1, True), 'the position of the point is really taken out of the invented page: written with a plain space, nothing was replaced and no point was blank', what='blank')
    navaids = (nav / 'navaids.html').read_text(encoding='utf-8')
    web = lambda routes, beacons: {'aeronautical-information-management': aim, 'EI-ENR-4.4-en-IE.html': p44, 'EI-ENR-3.3-en-IE.html': routes.encode(), 'EI-ENR-4.1-en-IE.html': beacons.encode()}
    refusals = (('an unresolved navaid', web(blank, '<table class="ENR-table"></table>'), ('ValueError', 'unresolved or conflicting navaid reference: TSD')),
                ('a page with no leg', web('<p>nothing</p>', navaids), ('ValueError', 'ENR 3.3')),
                ('an attribute without a value', web(blank, '<table class="ENR-table"><tr id></tr></table>'), ('ValueError', 'unresolved or conflicting navaid reference: TSD')))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        folder = data / 'sia' / 'zones' / 'ie'
        folder.mkdir(parents=True)
        path = folder / 'airnav_ie_enr_20261029.geojson'
        old = json.dumps({'type': 'FeatureCollection', 'features': []}).encode('utf-8')
        path.write_bytes(old)

        def refused(pages):
            console_log._state.update({'last': None, 'count': 0})
            window = io.StringIO()
            with _Net(AF, pages), contextlib.redirect_stdout(window):
                out, err = AF.airnav(str(data))
            return out, err, window.getvalue()
        for label, pages, cause in refusals:
            out, err, window = refused(pages)
            c.eq((out, err, path.read_bytes() == old), ([], [said], True), f'{label}: the one sentence, nothing of the exception; nothing is written, the file in place is the same bytes', what=label)
            c.ok(all(w in window for w in cause), window[-400:], 'the cause is in the console of the launcher', what=label + ' console')
        c.eq(BS.classify(said)['error'], 'parse', 'the screen files the sentence as a page that is not read, not as a network failure', what='class')
        with patch.object(A, 'convert', side_effect=ValueError('first' + chr(27) + '[31m' + chr(10) + 'second ' + 'X' * 5000)):
            out, err, window = refused(web(printed, navaids))
        lines = window.rstrip(chr(10)).split(chr(10))
        c.eq((err, len(lines), chr(27) in window, len(lines[0]) <= 300, 'first' in lines[0] and 'second' in lines[0]), ([said], 1, False, True, True),
             'a long cause with an escape and a line break: ONE line of at most 300 signs, no control character', what='bounded')
        for kind in (TypeError, AttributeError):      # no invented page of this case raises them any more (the readers take an attribute without a value as absent): the reader is made to
            with patch.object(A, 'convert', side_effect=kind('invented cause')):
                out, err, window = refused(web(printed, navaids))
            c.eq((out, err, path.read_bytes() == old, kind.__name__ in window and 'invented cause' in window), ([], [said], True, True),
                 f'a {kind.__name__} of the reader: the same one sentence, its cause in the console; the file in place stays', what=kind.__name__)


@case('K523', 'The table of gains (tools/base_gains.py) is complete: every reader version above 28 up to the current one has its line (or a `nogain` line), one sentence per language, a known kind, unique ids — no version of the reader without its line (SOG-0568)', 'K', static=True,
      rule='SOG-0568, the lasting rule (the ergonomist, 23 Nov 2026): every evolution of a reader that changes the compiled data declares its gain in the table, one line per evolution with its scope and its label in four languages; no rise of the reader version without its line; a version with no effect for the pilot has its line marked `nogain` and does NOT make a country « relecture possible ». This case reads VERSION (shared/sia_base.js) and PARSER_VERSION (frame/aerodb/catalogue.js) and compares them with the table')
def k523(c):
    sys.path.insert(0, str(c.root / 'tools'))
    BG = importlib.import_module('base_gains')
    sb = (c.root / 'shared' / 'sia_base.js').read_text(encoding='utf-8')
    cat = (c.root / 'frame' / 'aerodb' / 'catalogue.js').read_text(encoding='utf-8')
    version = int(re.search(r'const VERSION =\s*(\d+)', sb).group(1))
    pv = int(re.search(r'const PARSER_VERSION = (\d+)', cat).group(1))
    c.eq((version, BG.latest_version()), (pv, pv), 'the reader version of shared/sia_base.js, the one of the catalogue and the last line of the table are the same number: a rise of the reader without its line is refused', what='latest')
    have = {g['since'] for g in BG.GAINS if 'since' in g}
    c.eq(sorted(set(range(29, version + 1)) - have), [], 'every version from 29 to the current one has a line (or a nogain line)', what='versions')
    bad = [g['id'] for g in BG.GAINS if not (isinstance(g.get('label'), list) and len(g['label']) == 4 and all(isinstance(x, str) and x.strip() for x in g['label']) or g.get('nogain'))]
    c.eq(bad, [], 'each gain says one sentence per language [fr, en, de, es]', what='labels')
    c.eq(sorted({g['kind'] for g in BG.GAINS if not g.get('nogain')} - set(BG.KINDS)), [], 'two kinds only: « absent » (a piece missing today) and « better »', what='kinds')
    c.eq(len({g['id'] for g in BG.GAINS}), len(BG.GAINS), 'unique ids', what='ids')
    c.eq([g['id'] for g in BG.GAINS if 'piece' in g and ('source' not in g or 'since' in g)], [], 'a piece gain names the source to download and carries no version', what='pieces')
    sia = ['XML_SIA_2026-10-29.xml', 'AIXM4.5_all_FR_OM_2026-10-29.xml']      # SOG-0791: a line of the SIA is carried by its files
    redo = lambda zone, built, sources: [g['id'] for g in BG.pending(zone, built, sources, lambda g: True, files=sia)['redo']]
    c.eq(redo('cz', 31, ['anscr']), ['v32-airway-level-series'], 'a held eAIP airway source that publishes its levels by direction gets the gain of version 32 (its scope is proved by K1051)', what='v32 scope')
    c.eq(redo('cz', 32, ['anscr']), [], 'a source already read by parser 32 is not offered that gain again', what='v32 read')
    c.eq(redo('fr', 32, ['sia']), ['v33-fr-volume-limits', 'v37-magnetic-declination'], 'France read by 32 is offered the limits and hours of its FIR, UIR and free-route areas, and the magnetic declination', what='v33 fr')
    c.eq((redo('fr', 37, ['sia']), redo('gb', 32, ['nats']), redo('es', 32, ['enaire']), redo('de', 32, ['dfs']), redo('it', 32, ['openaip'])), ([], [], [], [], []),
         'read by 37 nothing is offered again; the official identifiers (NATS, ENAIRE, DFS) are a `nogain` line: no country goes to « relecture possible » for them', what='v33 codes')
    c.eq((redo('fr', 37, ['enr51']), redo('it', 31, ['openaip'])), ([], []), 'a country that no line names with these files (Italy: the airport layer is not among them), or France read by the current reader: nothing is offered', what='unrelated sources')


@case('K524', 'base/fetch of a country that is UP TO DATE and lacks only a piece (France: the ENR 1.7 levels table) asks that page alone: no other source of the country is called again (SOG-0568)', 'K', static=True,
      rule='SOG-0568 (the ergonomist: « le geste ne lit QUE ce qui manque, pas tout le pays : une lecture par cycle et par page »): base/fetch called every downloadable source of the zone, whatever it lacked. For a zone `up-to-date` whose `gains.update` lists a piece with its source, only these sources are called (enr51 here, which asks the ENR 1.7 alone since the ENR 5.1 of the cycle is held); a zone to update keeps every source; the pages are simulated (no real network)')
def k524(c):
    RJ, BS, AF, DS = _mods()
    AC = importlib.import_module('aero_cycles')
    BA = types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__)
    ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
    fetch, check_f = RJ.REGISTRY[('base', 'fetch')]
    cur = AC.airac_start()
    parser = ST.parser_version()
    urls = []
    kept = (AF.get, sys.modules.get('sia_enr17'))

    class P17:
        @staticmethod
        def parse(page):
            return {'lower': {'ifr': [1]}, 'upper': {'ifr': [2]}}

    def get(url, *a, **k):
        urls.append(url.rsplit('/', 1)[-1])
        raise OSError('simulated: the real network is never reached')

    AF.get = get
    sys.modules['sia_enr17'] = P17
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = Path(td) / 'data'
            data.mkdir()
            _gain_zone(data, ST, BA, 'fr', parser, cur, [f'zones/fr/enr51_fr_{cur}.json'])
            ctx = {'data': str(data), 'downloads': lambda: []}
            r = fetch(RJ.Job('base', 'fetch', {}), check_f({'zones': ['fr'], 'personal': []}), ctx)
            c.eq(sorted(set(urls)), ['FR-ENR-1.7-fr-FR.html', 'FR-cover-fr-FR.html'], 'France up to date, only the levels table missing: the ENR 1.7 page is asked, then the five route pages (all or nothing: here the first of them is refused) — no ENR 5.1, no openAIP, no other source', what='narrowed')
            # the zone to update (a source of the cycle newer than the build: not up to date): every source is called again, as before
            urls.clear()
            (data / 'sia' / 'XML_SIA_2100-01-01.xml').write_text('<x/>', encoding='utf-8')
            r = fetch(RJ.Job('base', 'fetch', {}), check_f({'zones': ['fr'], 'personal': []}), ctx)
            c.ok(len(set(urls)) > 1, str(sorted(set(urls))), 'a zone that is not up to date keeps every source of the country')
    finally:
        AF.get = kept[0]
        if kept[1] is None:
            sys.modules.pop('sia_enr17', None)
        else:
            sys.modules['sia_enr17'] = kept[1]


@case('K525', 'A reread is ALL OR NOTHING per country: the files of the country are written beside, then replace the folder of the cycle at once — a failure or a stop before the end leaves the country wholly in its previous reading, never a mix of two reader versions (SOG-0568)', 'K', static=True,
      rule='SOG-0568 (the ergonomist, 23 Nov 2026: « une relecture est TOUT OU RIEN PAR PAYS… un échec en cours de pays laisse ce pays entièrement dans sa lecture d\'avant »): base.install wrote the 12 files of a zone one by one into data/sia/base/<zone>/<cycle>/ (each atomic, the zone not): a failure between two files mixed an old and a new reading. Now install writes them all into <cycle>.new-… and swaps the folder (two renames); a failure before the swap removes the staging folder and touches nothing; a swap that cannot be done puts the old folder back; the leftovers of an interrupted swap are healed (an <cycle>.old-… whose <cycle> is missing comes back); a file the new reading no longer has is gone with the old folder; identical files replace nothing')
def k525(c):
    RJ, BS, AF, DS = _mods()
    BA = types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__)
    kinds = [k for k in BA.KINDS]
    cycle = '2026-10-29'

    def texts(tag):
        return {f'{k}.json': json.dumps({'schema': 2, 'zone': 'xx', 'cycle': cycle, 'kind': k, 'tag': tag, 'data': []}) for k in kinds}
    entry = {'inForce': cycle, 'cycles': {cycle: {'parserVersion': 31}}}

    def state(folder):
        return {n: (folder / n).read_text(encoding='utf-8') for n in sorted(os.listdir(folder))}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td)
        zdir = data / 'sia' / 'base' / 'xx'
        folder = zdir / cycle
        (data / 'sia' / 'base').mkdir(parents=True)
        # the previous reading, with a file the new reading no longer has
        BA.install(str(data), 'xx', cycle, texts('old'), entry)
        (folder / 'legacy.json').write_text('{"schema":2}', encoding='utf-8')
        before = state(folder)
        c.eq(sorted(before), sorted([f'{k}.json' for k in kinds] + ['legacy.json']), 'the previous reading is there', what='setup')
        # ---- 1. a failure in the middle of the writing (the 8th file cannot be written): nothing of the country moved, nothing is left beside it
        bad = texts('new')
        bad['points.json'] = 12345      # not a text: the write fails after the earlier files of the staging folder were written
        try:
            BA.install(str(data), 'xx', cycle, bad, entry)
            raised = False
        except Exception:
            raised = True
        c.eq((raised, state(folder), sorted(os.listdir(zdir))), (True, before, [cycle]), 'a failure before the end: the country is wholly in its previous reading, byte for byte, and no staging folder is left', what='failure')
        # ---- 2. a swap that cannot be done: the old folder comes back
        real = os.replace
        calls = []

        def flaky(a, b, *x, **k):
            calls.append((os.path.basename(str(a)), os.path.basename(str(b))))
            if '.new-' in str(a):
                raise PermissionError('simulated: a file of the folder is open elsewhere')
            return real(a, b, *x, **k)
        BA.os.replace = flaky
        try:
            try:
                BA.install(str(data), 'xx', cycle, texts('new'), entry)
                raised = False
            except OSError:
                raised = True
        finally:
            BA.os.replace = real
        c.eq((raised, state(folder), sorted(os.listdir(zdir))), (True, before, [cycle]), 'the replacement refused (a file open elsewhere): the previous reading is put back, nothing is left beside', what='swap refused')
        # ---- 3. identical files replace nothing
        BA.install(str(data), 'xx', cycle, {n: t for n, t in state(folder).items() if n != 'legacy.json'}, entry)
        ino = os.stat(folder).st_ino   # (the file the reading does not have was removed by that very replacement)
        paths, written = BA.install(str(data), 'xx', cycle, texts('old'), entry)
        c.eq((written, os.stat(folder).st_ino == ino), (0, True), 'the same reading again: no file written, the folder is not replaced', what='identical')
        # ---- 4. a new reading replaces the whole folder: all new, the file it no longer has is gone, nothing beside
        (folder / 'legacy.json').write_text('{"schema":2}', encoding='utf-8')
        paths, written = BA.install(str(data), 'xx', cycle, texts('new'), entry)
        after = state(folder)
        c.eq((sorted(after), {json.loads(t)['tag'] for t in after.values()}, sorted(os.listdir(zdir))), (sorted(f'{k}.json' for k in kinds), {'new'}, [cycle]), 'the whole reading is the new one (no old file mixed in), the file the new reading no longer has is gone', what='replaced')
        # ---- 5. the leftovers of an interrupted swap: <cycle> missing and <cycle>.old-… there: the previous reading comes back; a staging folder is removed
        os.replace(folder, zdir / f'{cycle}.old-1-1')
        (zdir / f'{cycle}.new-2-2').mkdir()
        BA.recover_swaps(str(zdir))
        c.eq((sorted(os.listdir(zdir)), {json.loads(t)['tag'] for t in state(folder).values()}), ([cycle], {'new'}), 'an interrupted swap is healed: the folder of the cycle is back in its previous reading, the staging folder is gone', what='recover')


@case('K652', 'signalement/ajouter, SOG-0647: a text of 5000 signs (5001 refused); a file that would pass 4 Mio is refused by too-big BEFORE it is written (the old file identical and readable, no capture, no temporary file left); a series of reports of 5000 signs ends by too-big before 1000, the file always readable',
      'K', static=True, rule='SOG-0647 (the user: 2000 signs are too few for a report; Sécurisation: 5000, FILE_MAX unchanged at 4 Mio): at 5000 signs a thousand reports no longer fit in 4 Mio, and the file would then pass what the reading accepts (FILE_MAX): `ajouter` wrote without counting, so it would have written a file that the launcher then refuses to read, for ever. The guard counts the bytes before the temporary file and answers too-big; the values are written in clear here (5000, 5001, 4 Mio), never read from the constants')
def k542(c):
    fn, check, rd, check_rd, G, Job = _sg()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        root = Path(td)
        ctx = {'root': str(root)}
        ajout = lambda a: fn(Job('signalement', 'ajouter', {}), check(a), ctx)
        org = root / 'organisation'
        org.mkdir()
        img = org / 'images'
        img.mkdir()
        f = org / 'SIGNALEMENTS.json'
        FOUR_MIO = 4 * 1024 * 1024
        c.ok(check({**GOOD_SG, 'text': 'y' * 5000}) is not None, '', 'a text of exactly 5000 signs is accepted')
        c.ok(check({**GOOD_SG, 'text': 'y' * 5001}) is None, '', 'a text of 5001 signs is refused at the writing')
        dump = lambda doc: (json.dumps(doc, ensure_ascii=False, indent=1) + '\n').encode('utf-8')
        reports = lambda n: {'schema': 'sog-signalements/1', 'updated': '2026-11-10T08:00:00Z', 'items': {f'SIG-{k:010x}': {'kind': 'bug', 'title': 't', 'text': 'a' * 5000, 'screen': 'fuel', 'at': '2026-11-01T10:00:00Z', 'state': 'new'} for k in range(n)}}
        # a file just below 4 Mio (it is read), the next report of 5000 signs cannot fit
        n = FOUR_MIO // 5200
        while len(dump(reports(n + 1))) <= FOUR_MIO - 100:
            n += 1
        while len(dump(reports(n))) > FOUR_MIO - 100:
            n -= 1
        f.write_bytes(dump(reports(n)))
        b0 = f.read_bytes()
        c.ok(FOUR_MIO - 5400 < len(b0) <= FOUR_MIO - 100 and n < 1000, (n, len(b0)), 'the file holds fewer than 1000 reports and is just below 4 Mio (it is read): less than one report of room')
        before = rd(Job('signalement', 'lire', {}), check_rd({}), ctx)
        c.ok(before.get('ok') and before.get('count') == n, str(before)[:120], 'it is readable')
        r = ajout({**GOOD_SG, 'text': 'z' * 5000, 'images': [{'data': _b64(_png(300, 200))}]})
        after = rd(Job('signalement', 'lire', {}), check_rd({}), ctx)
        c.eq((r.get('ok'), r.get('reason'), f.read_bytes() == b0, sorted(p.name for p in img.iterdir()), list(org.glob('*.tmp')) + list(org.glob('.*.tmp')), G['held']()[0], after.get('ok'), after.get('count')),
             (False, 'too-big', True, [], [], 0, True, n), 'a report that would carry the file past 4 Mio: too-big, the old file identical byte for byte and still readable, no capture left on the disk, no temporary file, the reserve emptied', what='too-big')
        # the series: from a file of 750 reports, reports of 5000 signs are added until the refusal, which comes before 1000 and leaves the file readable
        f.write_bytes(dump(reports(750)))
        done, last = 0, None
        for _ in range(80):
            last = ajout({**GOOD_SG, 'text': 'q' * 5000})
            if not last.get('ok'):
                break
            done += 1
            c.ok(f.stat().st_size <= FOUR_MIO, f.stat().st_size, f'after the add number {done}: the file is not above 4 Mio') if done % 10 == 0 else None
        c.eq((last.get('ok'), last.get('reason')), (False, 'too-big'), 'the series ends by too-big (not by a file that the reading would refuse)', what='end of the series')
        doc = json.loads(f.read_text(encoding='utf-8'))
        c.ok(750 < len(doc['items']) < 1000 and f.stat().st_size <= FOUR_MIO and rd(Job('signalement', 'lire', {}), check_rd({}), ctx).get('ok'), (len(doc['items']), f.stat().st_size), 'it ends before 1000 reports, the file is not above 4 Mio and is readable')



def _rec_big(c, verb, fname, schema, qid, mk):
    """recette/verdict and recette/decision, Sécurisation's guard (26 Nov 2026): a `set` that would carry the file past 2 Mio (what the reading accepts) is refused by `too-big`, the old file identical byte for byte and readable, no temporary file."""
    RJ = _mods()[0]
    fn, check = RJ.REGISTRY[('recette', verb)]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        root = Path(td)
        org = root / 'organisation'
        org.mkdir()
        f = org / fname
        run = lambda **a: fn(RJ.Job('recette', verb, {}), check(a), {'root': str(root)})
        TWO_MIO = 2 * 1024 * 1024
        first = {qid(n): mk('a' * 5000) for n in range(1, 301)}      # 300 entries of 5000 signs: about 1.5 Mio, readable
        r = run(action='set', items=first)
        b0 = f.read_bytes()
        c.ok(r['ok'] and TWO_MIO - 700000 < len(b0) < TWO_MIO, (r.get('reason'), len(b0)), '300 entries of 5000 signs are written: the file is below 2 Mio')
        more = {qid(n): mk('b' * 5000) for n in range(301, 601)}      # 300 more would make about 3 Mio
        r = run(action='set', items=more)
        after = run(action='get')
        c.eq((r.get('ok'), r.get('reason'), f.read_bytes() == b0, list(org.glob('*.tmp')), after.get('ok'), len(after.get('items') or {})),
             (False, 'too-big', True, [], True, 300), 'a set that would pass 2 Mio: too-big, the old file identical byte for byte and still readable, no temporary file', what='too-big')
        r = run(action='set', items={qid(1): mk('c' * 5000)})
        c.eq((r.get('ok'), len(run(action='get')['items'])), (True, 300), 'a set that fits is still written (one entry replaced)', what='fits')


@case('K650', 'recette/verdict, the size guard (Sécurisation, 26 Nov 2026): a `set` that would carry RECETTE.json past 2 Mio is refused by too-big BEFORE the temporary file, the old file identical and readable', 'K', static=True,
      rule='Sécurisation, on the 5000-sign comment of the recette: the verb wrote json.dumps(doc) without counting the bytes while the reading refuses a file of more than FILE_MAX (2 Mio): the page’s 900 000 was the only brake and a direct call of the verb could make a file that the launcher never reads again; the bytes are counted before the .tmp, the answer is `too-big`; red before: the file passes 2 Mio and `get` says nothing')
def k550(c):
    _rec_big(c, 'verdict', 'RECETTE.json', 'sog-recette/1', lambda n: f'SOG-{n:04d}', lambda t: {'verdict': 'ko', 'comment': t})


@case('K651', 'recette/decision, the size guard (Sécurisation, 26 Nov 2026): a `set` that would carry DECISIONS_REPONSES.json past 2 Mio is refused by too-big BEFORE the temporary file, the old file identical and readable', 'K', static=True,
      rule='Sécurisation, on the 5000-sign free text of the recette: same guard as recette/verdict (K650) for the answers to the points to decide; red before: the file passes 2 Mio')
def k551(c):
    _rec_big(c, 'decision', 'DECISIONS_REPONSES.json', 'sog-decisions/1', lambda n: f'Q-{n:04d}', lambda t: {'choice': 0, 'text': t})


@case('K1219', 'Scope of the maps, the state PER KIND of this workstation (lot 2 Périmètre): `base/scope` gives, per zone, `kinds` = the six sorts (airways and points, SID, STAR, approaches, VFR charts, ground; the sorts to come are in `sorts`), each `{ state, held, … , sources, gesture }` of the closed lists, derived by the table of the scope and nothing more read — on an invented base, France holds 25 airways read and its procedures partly (a page not read), the register reads STARs for Canada with no SID, no value is a path or a file name, and the keys of `kinds` are the sorts of the table',
      'K', static=True,
      rule='lot 2 Périmètre (the ergonomist, 2 Dec 2026, lot 2 of the scope view): the state of THIS workstation by type, with closed values, bounded, no path nor file name; the answer of the existing verb, no new reading')
def k1219(c):
    RJ, _B, _AF, _DS = _mods()
    sys.path.insert(0, str(ROOT / 'tools'))
    import scope_rows as R
    import scope_table as T
    fn, _check = RJ.REGISTRY[('base', 'scope')]

    def w(path, obj):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(obj, f)
    seg = lambda i: {'route': 'A1', 'a': {'id': f'P{i}', 'lat': 40.0, 'lon': 1.0}, 'b': {'id': f'P{i + 1}', 'lat': 40.1, 'lon': 1.1}, 'lower': 9500, 'upper': 46000}
    aero = lambda *codes: {'fields': ['icao', 'name', 'lat', 'lon', 'elev', 'bearing', 'magVar'], 'rows': [[a, a, 40.0, 1.0, 10, 0, 0] for a in codes]}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = os.path.join(td, 'data')
        now = T.base_state.parser_version()
        for name, rows, codes in (('fr', [seg(i) for i in range(25)], ('LFAA',)), ('ca', [], ('CYAA',)), ('ie', [seg(i) for i in range(5)], ('EIAA',)), ('am', [], ('UDAA',))):
            for kind, doc in (('airways', rows), ('airspaces', []), ('points', []), ('aeroindex', aero(*codes))):
                w(os.path.join(data, 'sia', 'base', name, '2026-11-26', kind + '.json'), {'schema': 2, 'data': doc})
            w(os.path.join(data, 'sia', 'base', name, '2026-11-26', 'meta.json'), {'schema': 2, 'zone': name, 'cycle': '2026-11-26', 'kind': 'meta', 'parserVersion': now, 'data': {}})
        w(os.path.join(data, 'sia', 'base', 'am', '2026-10-01.json'), {'schema': 1, 'aero': {'airways': [seg(i) for i in range(30)]}})      # the old whole file, that the engine still reads (the frozen fallback)
        w(os.path.join(data, 'local', 'xplane', 'net_2610.json'), {'schema': 1, 'source': 'X', 'cycle': '2610', 'zones': {'ca': {'points': [], 'airways': []}}})      # the live fallback network, for Canada
        w(os.path.join(data, 'sia', 'base', 'index.json'), {'schema': 2, 'zones': {z: {'cycle': '2026-11-26', 'prefixes': [p]} for z, p in (('fr', 'LF'), ('ca', 'CY'), ('ie', 'EI'), ('am', 'UD'))}})
        w(os.path.join(data, 'proc', '2026-11-26', 'index.json'), {'schema': 1, 'aerodromes': {'CYAA': {'SID': 0, 'STAR': 2, 'APP': 0, 'status': 'official'}, 'LFAA': {'SID': 1, 'STAR': 1, 'APP': 1, 'status': 'official'}}})
        w(os.path.join(data, 'proc', 'manual', 'index.json'), {'schema': 1, 'aerodromes': {'LFAA': {'SID': 1, 'STAR': 1, 'APP': 1, 'status': 'check', 'pages_unread': 4, 'doubt': 0, 'partial': 0}}})
        answer = fn(RJ.Job('base', 'scope', {}), {}, {'data': data})
        table = T.build(data)
    kinds = {zn: v['kinds'] for zn, v in answer['zones'].items()}
    flat = [x for ks in kinds.values() for k in ks.values() for x in k.values()]
    strings = [x for v in flat for x in (v if isinstance(v, list) else [v]) if isinstance(x, str)]
    c.eq((answer['scope']['sorts'], answer['scope']['kindStates'], all(list(ks) == list(R.SORTS) for ks in kinds.values())), (list(R.SORTS), list(R.STATES), True), 'the sorts and the states of the vocabulary; every zone has exactly the sorts of the table, in its order', what='vocabulary')
    c.eq((kinds['fr']['airways']['state'], kinds['fr']['airways']['held'], kinds['fr']['airways']['cycle'], kinds['fr']['sid']['state'], kinds['fr']['sid']['held'], kinds['fr']['sid']['flagged'], kinds['fr']['sid']['known'], kinds['fr']['sid']['gesture']),
         ('read', 25, '2026-11-26', 'partial', 1, 1, 1, 'read-procedures'), 'France: 25 airways read at the cycle in force; the procedures read in part (a page of the reading of the workstation is not read): a flag, the gesture to read them', what='France')
    c.eq((kinds['ca']['sid']['state'], kinds['ca']['star']['state'], kinds['ca']['star']['held'], kinds['ca']['star']['items'], kinds['ca']['approach']['state']), ('none', 'read', 1, 2, 'none'), 'Canada: the register reads STARs, not SID nor approaches: `none` for the two, `read` for the STAR (the type is not « missing »)', what='Canada')
    c.eq((kinds['fr']['sid']['partialBy'], kinds['ie']['airways']['state'], kinds['ie']['airways']['partialBy'], [k for zn, ks in kinds.items() for k, v in ks.items() if 'partialBy' in v and v['state'] != 'partial']), ('reader', 'partial', 'station', []), 'a partial says where it comes from: the procedures flagged by their own reading are `reader`; a few airways with a source that a gesture can bring (rebuild) are `station`; `partialBy` only on a `partial`', what='partialBy')
    c.eq((kinds['am']['airways']['state'], kinds['am']['airways']['fallback'], kinds['ca']['airways']['state'], kinds['ca']['airways']['fallback'], kinds['fr']['airways']['fallback']), ('none', 'xplane-frozen', 'none', 'xplane', ''), 'a `none` with a fallback gives its source as a closed identifier: the frozen whole file (`xplane-frozen`) for a State with no official source of airways, the live network of the workstation (`xplane`) for Canada; none for a zone read', what='fallback')
    bad = [(zn, k, f) for zn, ks in kinds.items() for k, v in ks.items() for f in v if f not in ('state', 'held', 'sense', 'items', 'flagged', 'known', 'sorts', 'cycle', 'fallback', 'partialBy', 'sources', 'gesture')]
    states = [(zn, k) for zn, ks in kinds.items() for k, v in ks.items() if v['state'] not in R.STATES or v['gesture'] not in R.GESTURES]
    c.eq((bad, states, [s for s in strings if '/' in s or chr(92) in s or s.endswith('.json')]), ([], [], []), 'only the closed fields; every state and gesture of the closed lists; no value is a path nor a file name', what='closed')
    derived = ('partialBy', 'fallback')      # the two facts derived from the same rows and layers
    strip = lambda d: {k: {f: v for f, v in r.items() if f not in derived} for k, r in d.items()}
    c.eq({st['zone']: strip(st['rows']) for st in table['states']}, {zn: strip(ks) for zn, ks in kinds.items()}, 'the `kinds` are the rows of the table of the scope as they are (nothing read more), but the two derived facts', what='same as the table')


@case('K1221', 'Scope of the maps, a LIST of zones as the argument of `base/scope` (lot 2 of the scope view): `{ zones: [identifiers] }`, the same closed list as `base/status` (known identifiers, 1 to 60, nothing else) — only those zones are computed and returned, each IDENTICAL to its entry in the answer for all the zones, and the loop of the other zones is not run; an invalid list is refused (400)',
      'K', static=True,
      rule='Lot 2 of the scope view (the ergonomist, rule A, 2 Dec 2026): the page keeps the table by zone with the `builtAt` of the zone as the key and asks again only for the zones that changed; a closed argument, Security reads it')
def k1221(c):
    RJ, _B, _AF, _DS = _mods()
    sys.path.insert(0, str(ROOT / 'tools'))
    import scope_table as T
    fn, check = RJ.REGISTRY[('base', 'scope')]

    def w(path, obj):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(obj, f)
    seg = lambda i: {'route': 'A1', 'a': {'id': f'P{i}', 'lat': 40.0, 'lon': 1.0}, 'b': {'id': f'P{i + 1}', 'lat': 40.1, 'lon': 1.1}, 'lower': 9500, 'upper': 46000}
    aero = lambda *codes: {'fields': ['icao', 'name', 'lat', 'lon', 'elev', 'bearing', 'magVar'], 'rows': [[a, a, 40.0, 1.0, 10, 0, 0] for a in codes]}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = os.path.join(td, 'data')
        now = T.base_state.parser_version()
        for name, rows, codes in (('fr', [seg(i) for i in range(25)], ('LFAA',)), ('ie', [seg(i) for i in range(5)], ('EIAA',)), ('ca', [], ('CYAA',))):
            for kind, doc in (('airways', rows), ('airspaces', []), ('points', []), ('aeroindex', aero(*codes))):
                w(os.path.join(data, 'sia', 'base', name, '2026-11-26', kind + '.json'), {'schema': 2, 'data': doc})
            w(os.path.join(data, 'sia', 'base', name, '2026-11-26', 'meta.json'), {'schema': 2, 'zone': name, 'cycle': '2026-11-26', 'kind': 'meta', 'parserVersion': now, 'data': {}})
        w(os.path.join(data, 'sia', 'base', 'index.json'), {'schema': 2, 'zones': {z: {'cycle': '2026-11-26', 'prefixes': [p]} for z, p in (('fr', 'LF'), ('ie', 'EI'), ('ca', 'CY'))}})
        w(os.path.join(data, 'proc', '2026-11-26', 'index.json'), {'schema': 1, 'aerodromes': {'LFAA': {'SID': 1, 'STAR': 1, 'APP': 1, 'status': 'official'}}})
        full = fn(RJ.Job('base', 'scope', {}), {}, {'data': data})
        seen = []
        real = T.airways_of
        T.airways_of = lambda d, z: (seen.append(z), real(d, z))[1]
        try:
            two = fn(RJ.Job('base', 'scope', {}), {'zones': ['ie', 'fr']}, {'data': data})
        finally:
            T.airways_of = real
    c.eq((sorted(two['zones']), all(two['zones'][z] == full['zones'][z] for z in two['zones']), two['scope'] == full['scope'], 'ca' in full['zones']), (['fr', 'ie'], True, True, True), 'only the zones asked for, each identical to its entry in the answer for all the zones; the vocabulary is the same', what='the zones asked for')
    c.eq(sorted(seen), ['fr', 'ie'], 'the loop of the other zones is not run (the reading of the airways of `ca` is not made)', what='the others are not computed')
    big = [f'z{n:02d}' for n in range(61)]
    c.eq((check({'zones': ['fr', 'ie']}), check({'zones': []}), check({'zones': ['zz-unknown']}), check({'zones': 'fr'}), check({'zones': ['fr'], 'personal': []}), check({'zones': ['fr'], 'x': 1}), check({'zones': big}), check({}), check(None)),
         ({'zones': ['fr', 'ie']}, None, None, None, None, None, None, {}, {}), 'the argument is a closed list of known identifiers (1 to 60) and nothing else; no argument: all the zones, as before', what='the argument')


@case('K1246', 'Scope of the maps, the two types of airspaces PER KIND of this workstation (SOG-0782 (b)): `base/scope` gives `kinds.airspace` (ENR 2: FIR, UIR, CTA, TMA, CTR, free route; the rest under `other`) and `kinds.prd` (ENR 5: P, R, D; TRA, TSA, MOA, W, A; the rest under `other`), counted from the spaces of an OFFICIAL source only (a `geojson` space is official in the zones us, ca and gb): `read` at the cycle in force, `partial` / `station` for an older cycle, `none` with the fallback `openaip` where only openAIP gives them, `reader-idle` where an official source is declared and nothing is held; the Readers column changes nothing here',
      'K', static=True,
      rule='SOG-0782 (b), the ergonomist (3 Dec 2026): two types, the same owed sorts for every State; on this workstation: official spaces at the cycle in force = read, an older cycle = partial (station), none with openAIP = none with the fallback; the proof of a kind is the Readers column and changes nothing here')
def k1246(c):
    RJ, _B, _AF, _DS = _mods()
    sys.path.insert(0, str(ROOT / 'tools'))
    import scope_rows as R
    import scope_table as T
    fn, _check = RJ.REGISTRY[('base', 'scope')]

    def w(path, obj):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(obj, f)
    sp = lambda t, src: {'type': t, 'src': src, 'name': f'INVENTED {t}'}
    zones = {
        'fr': ('2026-11-26', [sp('FIR', 'sia'), sp('UIR', 'sia'), sp('CTA', 'sia'), sp('TMA', 'sia'), sp('TMA', 'sia'), sp('CTR', 'sia'), sp('FRA', 'sia'), sp('RMZ', 'sia'), sp('SIV', 'sia'),
                              sp('P', 'sia'), sp('R', 'sia'), sp('R', 'dircam'), sp('D', 'sia'), sp('TRA', 'sia'), sp('SUR', 'sia'), sp('CTR', 'openaip'), 'not a space', {'type': 5, 'src': 'sia'}]),
        'gb': ('2026-11-26', [sp('FIR', 'aixm5'), sp('CTA', 'aixm5'), sp('R', 'aixm5'), sp('MOA', 'geojson'), sp('TRA', 'geojson')]),
        'ca': ('2026-11-26', [sp('R', 'geojson'), sp('D', 'geojson'), sp('CTR', 'openaip')]),
        'de': ('2026-11-26', [sp('CTR', 'openaip'), sp('D', 'openaip'), sp('W', 'openaip')]),
        'es': ('2026-10-29', [sp('TMA', 'aixm5'), sp('P', 'aixm5')]),
        'it': ('2026-11-26', [sp('CTR', 'geojson'), sp('D', 'xplane')]),
        'us': ('2026-11-26', []),
    }
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = os.path.join(td, 'data')
        for z, (cycle, spaces) in zones.items():
            w(os.path.join(data, 'sia', 'base', z, cycle, 'airspaces.json'), {'schema': 2, 'data': spaces})
        w(os.path.join(data, 'sia', 'base', 'fr', '2026-11-26', 'meta.json'), {'schema': 2, 'zone': 'fr', 'cycle': '2026-11-26', 'kind': 'meta', 'parserVersion': 1, 'data': {}})      # built by an OLDER reader, at the cycle in force: up to date (the re-reading is the line of the gain)
        w(os.path.join(data, 'sia', 'base', 'index.json'), {'schema': 2, 'zones': {z: {'cycle': '2026-11-26', 'prefixes': [z.upper()]} for z in zones}})
        answer = fn(RJ.Job('base', 'scope', {}), {}, {'data': data})
    k = {z: {t: answer['zones'][z]['kinds'][t] for t in R.SPACE_TYPES} for z in zones}
    fr, prd = k['fr']['airspace'], k['fr']['prd']
    c.eq((answer['scope']['sorts'][-2:], list(answer['zones']['fr']['kinds'])[-2:]), (['airspace', 'prd'], ['airspace', 'prd']), 'the two types are two more sorts of the table', what='sorts')
    c.eq((fr['state'], fr['held'], fr['sorts'], fr['sources'], fr['cycle'], fr['gesture'], 'partialBy' in fr),
         ('read', 9, {'FIR': 1, 'UIR': 1, 'CTA': 1, 'TMA': 2, 'CTR': 1, 'FRA': 1, 'other': 2}, ['sia'], '2026-11-26', 'none', False),
         'France, spaces of ENR 2: the counts by kind from the official spaces only (the openAIP CTR, a line that is no space and a type that is no text count nothing); read at the cycle in force, although the base was built by an older reader (« to redo » is for an older cycle only)', what='airspace')
    c.eq((prd['state'], prd['held'], prd['sorts'], prd['sources']), ('read', 6, {'P': 1, 'R': 2, 'D': 1, 'TRA': 1, 'TSA': 0, 'MOA': 0, 'W': 0, 'A': 0, 'other': 1}, ['dircam', 'sia']),
         'the zones P R D: the DIRCAM zone is official, SUR goes to `other` of prd', what='prd')
    c.eq((k['gb']['airspace']['sources'], k['gb']['prd']['sources'], k['gb']['prd']['sorts']['MOA'], k['ca']['prd']['state'], k['ca']['prd']['sources'], k['ca']['airspace']['state'], k['ca']['airspace']['fallback']),
         (['nats'], ['nats', 'ukmil'], 1, 'read', ['navcan'], 'none', 'openaip'), 'the source of a space is said by `src` and, for aixm5 and geojson, by the zone: nats and ukmil for the United Kingdom, navcan for Canada, whose spaces of ENR 2 come from openAIP only', what='sources')
    es = k['es']['airspace']
    c.eq((es['state'], es['partialBy'], es['gesture'], es['cycle'], es['sorts']['TMA']), ('partial', 'station', 'rebuild', '2026-10-29', 1), 'an older cycle: partial, of the workstation (to rebuild), the official spaces still counted', what='older cycle')
    de, it, us = k['de'], k['it']['airspace'], k['us']
    c.eq((de['airspace']['state'], de['airspace']['fallback'], de['airspace']['held'], de['airspace']['sources'], de['airspace']['gesture'] != 'none', de['prd']['fallback']),
         ('none', 'openaip', 0, ['dfs'], True, 'openaip'), 'only openAIP: none with the fallback; the official source declared (dfs) stays said with its gesture', what='fallback')
    c.eq((it['state'], it['fallback'], k['it']['prd']['fallback'], us['airspace']['state'], us['airspace']['sources'], us['prd']['state']),
         ('none', '', 'xplane', 'reader-idle', ['faa', 'faaclass'], 'reader-idle'), 'a geojson of a zone with no official converter is nothing official; the spaces of X-Plane are a fallback; a zone with an official source and no space: a reader idle', what='unofficial and idle')
    flat = [x for z in k.values() for t in z.values() for v in t.values() for x in (v if isinstance(v, list) else v.values() if isinstance(v, dict) else [v])]
    c.eq(([x for x in flat if isinstance(x, str) and ('/' in x or chr(92) in x or x.endswith('.json'))], sorted({t['fallback'] for z in k.values() for t in z.values()})), ([], ['', 'openaip', 'xplane']), 'no path nor file name; the fallbacks of a closed list', what='closed')
    c.eq((R.space_sort('TMA'), R.space_sort('SUR'), R.space_sort('GLD'), R.space_sort(None), R.space_sort('other'), R.SPACE_OWED),
         (('airspace', 'TMA'), ('prd', 'other'), ('airspace', 'other'), None, ('airspace', 'other'), {'airspace': ('FIR', 'CTA', 'TMA', 'CTR'), 'prd': ('P', 'R', 'D')}), 'the boundary between the two types, and the owed sorts', what='boundary')


@case('K1249', 'base/status carries `scopeSorts`, the list of the sorts that are measured (SOG-0782, asked by the screen): the very array of `scope.sorts` of `base/scope` (`scope_rows.SORTS`), a constant that is there in every successful answer, without a zone, without a base and when the table of the scope cannot be computed — no reading of a file more',
      'K', static=True,
      rule='SOG-0782 (the ergonomics relay and BUGS, 3 Dec 2026): the page writes its count line, its title and its quarters at the opening, before base/scope answers and even if it fails, and reads its kept table again when the list grows')
def k1249(c):
    RJ, BS, _AF, DS = _mods()
    sys.path.insert(0, str(ROOT / 'tools'))
    import scope_rows as R
    import scope_table as T
    scope, _check = RJ.REGISTRY[('base', 'scope')]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = os.path.join(td, 'data')
        os.makedirs(os.path.join(data, 'sia', 'base'))
        ctx = _ctx(DS, data)
        _view, empty = _run(RJ, BS, 'status', {}, ctx)
        _view, one = _run(RJ, BS, 'status', {'zones': ['fr']}, ctx)
        listed = scope(RJ.Job('base', 'scope', {}), {}, {'data': data})['scope']['sorts']
        real = T.build
        T.build = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('boom'))
        try:
            _view, broken = _run(RJ, BS, 'status', {'zones': ['fr']}, ctx)
            failed = scope(RJ.Job('base', 'scope', {}), {}, {'data': data})
        finally:
            T.build = real
    c.eq((empty['ok'], empty['scopeSorts'], one['scopeSorts'], broken['scopeSorts']), (True, list(R.SORTS), list(R.SORTS), list(R.SORTS)), 'in every successful answer: no zone asked, one zone asked, and when the table of the scope fails', what='always there')
    c.eq((listed, empty['scopeSorts'] == listed, failed['ok']), (list(R.SORTS), True, False), 'the very list of `scope.sorts`; a closed list of the sorts of the table (eight today, the two types of airspaces last)', what='same as base/scope')
    c.eq((empty['scopeSorts'][-2:], empty['scopeSorts'] is R.SORTS, all(isinstance(x, str) for x in empty['scopeSorts'])), (['airspace', 'prd'], False, True), 'a copy of identifiers', what='closed')


# what the V2 maintenance panel offers for the sources of five countries: the list of the remaining actions, then the card of a zone
_K1360_CARD = r"""src => { const s = document.querySelector(`#mtAeroPanel [data-zone-src="${src}"]`), li = s && s.closest('li'); if (!li) return null;
  const b = li.querySelector('[data-aero-drop]'), e = li.querySelector('[data-aero-elsewhere]');
  return { button: b ? b.textContent.trim() : null, line: e ? e.textContent.trim() : null, text: li.textContent.replace(/\s+/g, ' '),
    how: [...li.querySelectorAll('p.mt-small')].filter(p => !p.querySelector('button, a')).map(p => p.textContent.trim()).filter(Boolean) }; }"""
_K1360_LINE = {'fr': 'Cette source se lit dans Données.', 'en': 'This source is read in Data.', 'de': 'Diese Quelle wird in Daten gelesen.', 'es': 'Esta fuente se lee en Datos.'}
# SOG-0808, in clear: the module the line names, what no card sent there may ask for, and a part of the instructions NATS keeps
_K1360_MODULE = {'fr': 'Données', 'en': 'Data', 'de': 'Daten', 'es': 'Datos'}
_K1360_CHOOSE = ('Choisir le fichier', 'Choose the file', 'Datei wählen', 'Elegir el archivo')


@case('K1360', 'The V2 maintenance panel draws « Déposer les fichiers… » only for a source whose drop it reads, an XML one (NATS); every other source a file is provided for (PDF, EAD, the offline eAIP '
      'packages) says « Cette source se lit dans Données. » in its place, on the card of the zone and in the list of the remaining actions, and its card writes no instructions of its own: no '
      '« Choisir le fichier », no second mention of Données; the Swedish card takes nothing from Downloads; NATS keeps its button and its instructions', 'K',
      designs=('standard',), night=False, screens=False, tags=('maintenance',),
      rule='SOG-0808 (the ergonomist, 4 Dec 2026): « Le panneau V2 ne dessine « Déposer les fichiers… » que pour une source dont il sait lire le dépôt, c’est-à-dire un XML » ; the panel kept only the XML '
           'files of a drop and answered a PDF, and the Swedish AIP_OFFLINE.zip, with « aucun XML complet »; then « pour une source envoyée à Données, le panneau V2 n’écrit plus le mode d’emploi »')
def k1360(c):
    c.page.add_init_script("""try { localStorage.setItem('suiteLevel:v1', '4');
      localStorage.setItem('aeroZones:v1', JSON.stringify({ on: { gb: true, lt: true, cz: true, se: true, nl: true }, src: {} })); } catch (e) {}""")
    asked = []                                                          # what the page asks of the Downloads folder: answered here, with nothing
    c.page.route(re.compile(r'/__setup/downloads'), lambda r: (asked.append(r.request.url.split('/__setup/')[1]), r.fulfill(status=200, content_type='application/json', body='{"files": []}')))
    # three files the page asks for belong to a post and git holds none of them (data/data_tree.js, the two aircraft bases of AircraftDB/): answered here with an empty script, as an installation
    # without a data folder (the marker unset: the page reads examples/). The case depends on no file of the post, on a clean checkout as on a station that holds them
    c.page.route(re.compile(r'^https?://[^/]+/(data/data_tree\.js|AircraftDB/aircraft_(db|perf)\.js)(\?|$)'),
                 lambda r: r.fulfill(status=200, content_type='application/javascript', body='/* invented by K1360: nothing of a post */\n'))
    c.page.goto(f'{c.base}/apps/settings/maintenance.html#mt-aero-base', wait_until='load')
    c.until("() => !!document.querySelector('#mtAeroTodo li') && !!document.querySelector('#mtAeroTable tbody tr')", what='the list of the actions and the table of the sources', timeout=30000)
    c.eq(c.js("() => window.DataFiles.base()"), 'examples/', 'the panel does without a data folder: it reads the examples of the repository')
    todo = c.js("() => [...document.querySelectorAll('#mtAeroTodo [data-todo-src], #mtAeroTodo [data-aero-elsewhere]')].map(e => [e.dataset.todoSrc || e.dataset.aeroElsewhere, e.dataset.todoSrc ? 'button' : 'line', e.textContent.trim()])")
    got = {src: (kind, text) for src, kind, text in todo}
    line = _K1360_LINE[c.lang]
    drop = {'fr': 'Prendre les derniers ZIP', 'en': 'Take the latest ZIPs', 'de': 'Neueste ZIPs übernehmen', 'es': 'Tomar los últimos ZIP'}[c.lang]
    c.eq({s: got.get(s) for s in ('nats', 'anslt', 'anscr', 'lfv', 'lvnl')},
         {'nats': ('button', drop), 'anslt': ('line', line), 'anscr': ('line', line), 'lfv': ('line', line), 'lvnl': ('line', line)},
         'the list of the actions: the XML source keeps its button, the PDF, EAD and eAIP-package ones have the line in its place', what=str(got))
    cards = {}
    for zone, src, label in (('lt', 'anslt', 'Oro navigacija'), ('cz', 'anscr', 'AIP CZECH REPUBLIC'), ('se', 'lfv', 'LFV'), ('gb', 'nats', 'NATS')):
        c.js("label => [...document.querySelectorAll('#mtAeroTable tbody tr')].find(tr => tr.textContent.includes(label)).querySelector('td').click()", label)   # the row of the table opens the card of its zone
        c.until(f"() => !!document.querySelector('#mtAeroPanel [data-zone-src=\"{src}\"]')", what=f'the card of {zone}', timeout=15000)
        c.wait(300)
        cards[src] = c.js(_K1360_CARD, src)
    c.eq({s: (v['button'] is not None, v['line']) for s, v in cards.items()}, {'anslt': (False, line), 'anscr': (False, line), 'lfv': (False, line), 'nats': (True, None)},
         'the card of the zone: the same rule, at the place of the button', what=str({s: (v['button'], v['line']) for s, v in cards.items()}))
    said = {s: (v['how'], [w for w in _K1360_CHOOSE if w in v['text']], len(re.findall(rf'\b{_K1360_MODULE[c.lang]}\b', v['text']))) for s, v in cards.items() if s != 'nats'}
    c.eq(said, {s: ([], [], 1) for s in ('anslt', 'anscr', 'lfv')}, 'a card sent to Data: no instructions of its own, nothing to choose, the module named once, by the line',
         what=str({s: v['text'][:300] for s, v in cards.items() if s != 'nats'}))
    c.ok(len(cards['nats']['how']) == 1 and 'AIXM 5.1' in cards['nats']['how'][0], str(cards['nats']['how'])[:300], 'NATS keeps its instructions')
    c.ok(not [a for a in asked if 'AIP_OFFLINE' in a], str(asked)[:300], 'the Swedish card takes nothing from Downloads (the panel kept only XML files of that archive, which has none)')
    if c.lang == 'fr':
        c.shot(f'K1360_{c.width}_fr_carte.png')



@case('K1581', "Sources de ce pays, the form of a dropped file (SOG-0861): the optional header `X-SOG-Source` names the source whose row started the drop and serves ONLY to choose the refusal — a PDF or a zip (the first 5 bytes of the received file) that the `intake` of that profile does not take is refused `unrecognised` with `code: 'form-not-taken'` and `takes` (a CLOSED list: pdf, package, pages, drawn from `intake`, never from the header); a file of the right form that nothing recognises keeps `unrecognised` alone; without the header, with a malformed or an unknown one, nothing changes; the bounds of `receive` (empty, too large) stay before it and nothing is written",
      'K', static=True, tags=('airways-readers',),
      rule="SOG-0861 (the ergonomist, 9 Dec 2026: « un fichier déposé dont la FORME n'est pas dans `intake` du profil du pays … un code de refus fermé, un seul … sans lire le fichier ») and the four conditions of Sécurisation (the header chooses only the refusal; its form is tested before any use; 5 bytes read without consuming the stream; `takes` from a closed list)")
def k1581(c):
    import io
    import zipfile
    sys.path.insert(0, str(ROOT / 'tools'))
    import base_upload as BU
    from aip import sources
    pdf = b'%PDF-1.4\n% invented\n%%EOF\n'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        z.writestr('invented/readme.txt', 'an invented archive that no source owns')
    zipped = buf.getvalue()
    saved = (BU._pdf_first, BU._profiled_pdf, BU._aim_be)
    BU._pdf_first, BU._profiled_pdf, BU._aim_be = (lambda path, data: ([], 0)), (lambda *a: None), (lambda *a: None)      # an invented PDF is not read by a subprocess here
    try:
        def drop(body, target=None, hint='x', length=None):
            with tempfile.TemporaryDirectory() as td:
                stream = io.BytesIO(body)
                code, out = BU.receive(stream, len(body) if length is None else length, hint, td, **({'target': target} if target is not None else {}))
                left = sorted(os.listdir(os.path.join(td, 'local', 'upload'))) if os.path.isdir(os.path.join(td, 'local', 'upload')) else []
                return code, {k: v for k, v in out.items() if k != 'message'}, left, stream.tell()
        code, out, left, pos = drop(pdf, 'eans')
        c.eq((code, out.get('reason'), out.get('code'), out.get('takes'), left), (422, 'unrecognised', 'form-not-taken', ['package'], []), 'a PDF dropped on the row of Estonia (a profile that takes a package): refused with the code and the form it takes, nothing is kept', what='pdf for a package')
        code, out, left, pos = drop(zipped, 'eans')
        c.eq((code, out.get('reason'), out.get('code'), 'takes' in out), (422, 'unrecognised', None, False), 'a zip that no source owns, dropped for Estonia: the generic refusal, unchanged (the form is the right one)', what='zip not recognised')
        c.eq(drop(zipped, 'aimbe')[1].get('takes'), ['pdf'], 'a zip for a profile that takes a PDF: takes [pdf]', what='zip for pdf')
        c.eq((drop(zipped, 'avians')[1].get('takes'), drop(pdf, 'lgs')[1].get('takes'), drop(zipped, 'lgs')[1].get('takes')), (['pages'], [], []), 'the pages of Iceland; a profile that takes nothing by deposit (fetch only) gives an EMPTY list, not an absent one', what='pages and none')
        base = {'pdf': drop(pdf)[1], 'zip': drop(zipped)[1]}
        c.eq(('takes' in base['pdf'], base['pdf'].get('code'), 'takes' in base['zip'], base['zip'].get('code')), (False, None, False, None), 'without the header nothing changes: no `takes`, no new code', what='no header')
        ignored = ['zz9', 'EANS', 'e', 'x' * 25, 'eans ', '../eans', 'eans\n', 'ea ns', 'é' + 'ans', '']
        c.eq([drop(pdf, t)[1] for t in ignored], [base['pdf']] * len(ignored), 'a header outside its form (capitals, one sign, 25, a space, a path, a line break, an accent, empty) or a source that no profile has is ignored: the answer of the drop without it', what='ignored')
        c.eq(drop(pdf, 'aimbe')[1], base['pdf'], 'a PDF for a profile that takes a PDF: the form is not judged, the ordinary recognition decides (the same answer as without the header)', what='right form')
        closed, drawn = {'pdf', 'package', 'pages'}, {}
        for sid, prof in sources.load().items():
            for body in (pdf, zipped):
                t = drop(body, sid)[1].get('takes')
                if t is not None:
                    drawn[(sid, body[:2])] = t
                    want = [f for f in ('pdf', 'package', 'pages') if {'pdf': 'deposit-pdf', 'package': 'deposit-package', 'pages': 'deposit-pages'}[f] in prof['intake']]
                    c.ok(set(t) <= closed and t == want, t, want, f'`takes` of {sid} is drawn from its intake, in the order of the closed list', what='takes of ' + sid)
        c.ok(len(drawn) >= 10, len(drawn), '>= 10', 'the loop met refusals for many profiles', what='loop')
        code, out, left, pos = drop(pdf, 'eans', length=len(pdf) + 50)
        c.eq((code, out.get('reason'), out.get('code')), (400, 'empty', None), 'the body that stops before its length is refused as before (the bounds of `receive` come first); the header changes nothing', what='short body')
        code, out, left, pos = drop(b'', 'eans', length=BU.MAX_BYTES + 1)
        c.eq((code, out.get('reason')), (413, 'too-large'), 'a body larger than the bound is refused before any read, header or not', what='too large')
        code, out, left, pos = drop(pdf, 'eans')
        c.eq(pos, len(pdf), 'the whole body is read once, by `receive`: the form is read from the file received, never from the stream', what='stream')
        c.eq(drop(b'%P', 'eans')[1], drop(b'%P')[1], 'a file shorter than the five bytes is not judged by its form', what='short file')
    finally:
        BU._pdf_first, BU._profiled_pdf, BU._aim_be = saved


@case('K1590', 'base/update hands the page the end of a build that stopped as a WHOLE: `reason` « stopped » and `stopped` { why, zones } (SOG-0837: without them the page said « cause inconnue » and « rien de nouveau » for the countries not reached)', 'K', static=True,
      rule='SOG-0837 (the relay, 9 Dec 2026: every reader of the build result): base/update copied `reason` and `failed` of the build but not `stopped`; with `reason` « stopped » alone the page could not say why the build stopped nor which countries it did not reach')
def k1590(c):
    RJ, BS, AF, DS = _mods()
    update, check_u = RJ.REGISTRY[('base', 'update')]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = _repo(DS, td, {})
        ctx = _ctx(DS, data)
        stopped = {'why': 'page-error', 'zones': ['de', 'us']}
        ctx['build'] = lambda job, a, cx: {'ok': False, 'reason': 'stopped', 'built': [], 'failed': [], 'stopped': stopped}
        g = update.__globals__
        old = g['zone_states']
        g['zone_states'] = lambda d, zones, personal, cx: {z: {'state': 'never-built', 'buildable': True, 'reasons': []} for z in zones}
        try:
            res = update(RJ.Job('base', 'update', {}), check_u({'zones': ['de', 'us'], 'personal': [], 'fetch': False}), ctx)
        finally:
            g['zone_states'] = old
        c.eq((res['ok'], res['reason'], res['built'], res['failed'], res.get('stopped')), (False, 'stopped', [], [], stopped),
             'the update carries the stop: reason, nobody built or failed, and why and which zones were not reached', what='stopped')


@case('K1668', 'roadmap/priorities, the temperature of a capacity and the amendment of a fiche (the refounded roadmap): `heat` takes an id of the CLOSED list of organisation/CAPACITES.json '
      '(not retired, form function.n), a word of the closed list (chaud, tiede, froid), at most 7 « chaud » (a delayed bloc is heated like any other: the temperature is its gesture); `amend` a SOG-nnnn; a comment is bounded (1 000) and cleaned; '
      '`set` keeps the temperatures and the amendments; a CAPACITES.json missing, unreadable or too big refuses everything; a hostile PRIORITES.json is filtered', 'K', static=True,
      rule='the ergonomist (11 Dec 2026): « la clé doit être un id de la liste fermée du fichier ; heat vaut chaud, tiède ou froid ; la limite de 7 chaudes est aussi tenue par le lanceur ; le commentaire '
      'est borné et traité comme une entrée non fiable » ; blocs.equipe.retarde: a capacity of a delayed bloc may be « chaud » (the ergonomist, 12 Dec: the temperature is the gesture of that bloc); CAPACITES.json read as untrusted (size, 500 ids, form, unreadable = refuse)')
def k1668(c):
    RJ, BS, AF, DS = _mods()
    fn, check = RJ.REGISTRY[('roadmap', 'priorities')]
    good = {'action': 'heat', 'id': 'fuel.1', 'heat': 'chaud'}
    for bad in ({'action': 'heat'}, {'action': 'heat', 'id': 'fuel.1'}, {'action': 'heat', 'id': 5, 'heat': 'chaud'}, {'action': 'heat', 'id': 'fuel.1', 'heat': 'chaud', 'x': 1},
                {'action': 'heat', 'id': 'fuel.1', 'heat': 'chaud', 'comment': 5}, {'action': 'heat', 'id': 'fuel.1', 'heat': 'chaud', 'comment': 'x' * 4001}, {'action': 'amend', 'id': 'SOG-0001'},
                {'action': 'amend', 'comment': 'x'}, {'action': 'amend', 'id': 'SOG-0001', 'comment': 'x', 'heat': 'chaud'}):
        c.ok(check(bad) is None, repr(bad)[:60], f'roadmap/priorities refuses {repr(bad)[:55]}')
    c.eq((check(good), check({'action': 'amend', 'id': 'SOG-0001', 'comment': ''})), (good, {'action': 'amend', 'id': 'SOG-0001', 'comment': ''}), 'the good shapes pass', what='check')
    caps_doc = {'blocs': {'vol': {'titre': 'Vol'}, 'equipe': {'titre': 'Équipe', 'retarde': True}},
                'fonctions': [{'id': 'fuel', 'bloc': 'vol', 'capacites': [{'id': f'fuel.{i}', 'plan': 'en cours'} for i in range(1, 12)] + [{'id': 'fuel.12', 'plan': 'retiré'}, {'id': 'FUEL.13', 'plan': 'livré'},
                              {'id': 'fuel.1234', 'plan': 'livré'}]},
                              {'id': 'odv', 'bloc': 'equipe', 'capacites': [{'id': 'odv.1', 'plan': 'annoncé'}]}]}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        root = Path(td)
        (root / 'frame' / 'help').mkdir(parents=True)
        (root / 'frame' / 'help' / 'roadmap.json').write_text(json.dumps({'milestones': [{'id': 'alpha.5'}]}), encoding='utf-8')
        org = root / 'organisation'
        org.mkdir()
        (org / 'CAPACITES.json').write_text(json.dumps(caps_doc, ensure_ascii=False), encoding='utf-8')
        ctx = {'root': str(root), 'data': str(root / 'data')}
        run = lambda **a: fn(RJ.Job('roadmap', 'priorities', {}), check(a), ctx)
        r = run(action='heat', id='fuel.1', heat='chaud', comment='pourquoi\x00 ‮​ cette température')
        c.eq((r.get('ok'), r.get('hot')), (True, 1), 'a temperature is written', what='heat')
        got = run(action='get')
        c.eq(got['caps']['fuel.1']['comment'], 'pourquoi  cette température', 'the comment is cleaned of control, bidirectional and zero-width signs', what='comment cleaned')
        for i in range(2, 8):
            run(action='heat', id=f'fuel.{i}', heat='chaud')
        c.eq([run(action='heat', id='fuel.8', heat='chaud').get('reason'), run(action='heat', id='fuel.8', heat='tiede').get('ok'), run(action='heat', id='fuel.1', heat='chaud').get('ok')],
             ['too-hot', True, True], 'the eighth « chaud » is refused by the launcher; a lower one passes; the same capacity may be set « chaud » again', what='seven hot')
        run(action='heat', id='fuel.7', heat='tiede')
        c.eq([run(action='heat', id='odv.1', heat='chaud').get('ok'), run(action='get')['caps']['odv.1']['heat'], run(action='heat', id='odv.1', heat='froid').get('ok')], [True, 'chaud', True],
             'a capacity of a delayed bloc may be « chaud » like any other (the temperature is the gesture of that bloc), and « froid »', what='delayed bloc')
        run(action='heat', id='fuel.7', heat='chaud')
        c.eq([run(action='heat', id=i, heat='froid').get('reason') for i in ('fuel.12', 'FUEL.13', 'fuel.1234', 'fuel.99', '../x', 'odv.2')], ['bad-id'] * 6,
             'a retired capacity, a bad form, an unknown id: refused', what='closed list')
        c.eq([run(action='heat', id='fuel.1', heat=h).get('reason') for h in ('brulant', 'Chaud', '')], ['bad-heat'] * 3, 'the word is of the closed list, nothing else', what='closed heat')
        c.eq(run(action='heat', id='fuel.1', heat='tiede', comment='x' * 1001).get('reason'), 'bad-comment', 'a comment over 1 000 signs is refused, never cut', what='long comment')
        c.eq(run(action='heat', id='fuel.1', heat='tiede', comment='x' * 1000).get('ok'), True, 'a comment of 1 000 signs passes', what='comment bound')
        # the amendment of a fiche
        c.eq([run(action='amend', id='SOG-0042', comment='à changer').get('ok'), run(action='amend', id='SOG-004', comment='x').get('reason'), run(action='amend', id='SOG-0042x', comment='x').get('reason')],
             [True, 'bad-id', 'bad-id'], 'amend: a SOG-nnnn only', what='amend')
        # `set` (the old verb) keeps the temperatures and the amendments
        run(action='set', items={'SOG-0001': {'rank': 1}})
        got = run(action='get')
        c.eq([sorted(got['items']), got['items']['SOG-0042'].get('comment'), len(got['caps'])], [['SOG-0001', 'SOG-0042'], 'à changer', 9], 'set keeps the amendments and the temperatures', what='set keeps')
        run(action='amend', id='SOG-0042', comment='')
        c.eq(sorted(run(action='get')['items']), ['SOG-0001'], 'an empty amendment removes the entry', what='amend removed')
        # the invisible signs a model reads (tags U+E0000, soft hyphen, variation selector, Arabic mark, Hangul filler) and a lone surrogate are removed; the joiner and the narrow no-break space stay
        r = run(action='heat', id='fuel.3', heat='tiede', comment='a\U000e0041\u00ad\ufe0f\u061c\u3164b\u200d\u202fc\ud800d')
        c.eq(run(action='get')['caps']['fuel.3']['comment'], 'ab\u200d\u202fcd', 'invisible and lone-surrogate signs are removed, the joiner and the narrow no-break space stay', what='invisible signs')
        # a date read from the file is a UTC stamp or nothing; a milestone that is a list or a rank that is a string never raises
        doc = json.loads((org / 'PRIORITES.json').read_text(encoding='utf-8'))
        doc['caps']['fuel.3']['at'] = 'hello'
        doc['items'].update({'SOG-0500': {'milestone': ['x'], 'rank': '1'}, 'SOG-0501': {'milestone': ['x'], 'rank': 2}})
        doc['updated'] = 'not a date'
        (org / 'PRIORITES.json').write_text(json.dumps(doc), encoding='utf-8')
        got = run(action='get')
        c.eq([got['caps']['fuel.3'].get('at'), got['updated'], sorted(got['items'])], [None, '', ['SOG-0001', 'SOG-0501']], 'a bad date is dropped, a list as milestone does not raise (the entry keeps its rank)', what='untrusted dates')
        # what is written must be readable: the file stays under 1 MB, the refusal says so, nothing already there is lost
        big, limit = 'x' * 1000, fn.__globals__['FILE_MAX']
        fn.__globals__['FILE_MAX'] = 30000   # the real limit is 1 MB: the same rule, played small
        try:
            reasons = [run(action='amend', id=f'SOG-{n:04d}', comment=big).get('reason') for n in range(1, 80)]
            n_ok = [r is None for r in reasons].count(True)
            c.ok('too-big' in reasons and (org / 'PRIORITES.json').stat().st_size <= 30000, [n_ok, reasons[-1]], 'the writes stop at the size the reader accepts: « too-big », the file stays readable')
            c.eq(len([k for k, v in run(action='get')['items'].items() if v.get('comment')]), n_ok, 'every amendment answered ok is still there (no silent loss)', what='no loss')
        finally:
            fn.__globals__['FILE_MAX'] = limit
        # an existing file that cannot be read is never replaced by a fresh one
        (org / 'PRIORITES.json').write_text('{not json', encoding='utf-8')
        c.eq([run(action='set', items={'SOG-0001': {'rank': 1}}).get('reason'), run(action='amend', id='SOG-0001', comment='x').get('reason'), run(action='heat', id='fuel.1', heat='froid').get('reason'),
              (org / 'PRIORITES.json').read_text(encoding='utf-8')], ['bad-file'] * 3 + ['{not json'], 'an existing PRIORITES.json that cannot be read is refused (« bad-file »), never started again from nothing', what='unreadable file')
        (org / 'PRIORITES.json').unlink()
        run(action='heat', id='fuel.1', heat='chaud')
        run(action='heat', id='fuel.2', heat='chaud')
        doc = json.loads((org / 'PRIORITES.json').read_text(encoding='utf-8'))
        # the file is untrusted: an unknown id, an unknown word, an id of a bad form are dropped on reading
        doc = json.loads((org / 'PRIORITES.json').read_text(encoding='utf-8'))
        doc['caps'].update({'zzz.1': {'heat': 'chaud'}, 'fuel.9': {'heat': 'brulant'}, '../x': {'heat': 'chaud'}, 'fuel.10': {'heat': 'chaud', 'comment': 5}})
        (org / 'PRIORITES.json').write_text(json.dumps(doc), encoding='utf-8')
        names = sorted(run(action='get')['caps'])
        c.ok('zzz.1' not in names and 'fuel.9' not in names and '../x' not in names, names, 'a hostile file: unknown id, unknown word, bad form dropped')
        # CAPACITES.json: unreadable, too big or missing → everything refused with a reason
        (org / 'CAPACITES.json').write_text('{not json', encoding='utf-8')
        r1 = run(action='heat', id='fuel.1', heat='froid')
        (org / 'CAPACITES.json').write_text(json.dumps(dict(caps_doc, pad='x' * (2 * 1024 * 1024))), encoding='utf-8')
        r2 = run(action='heat', id='fuel.1', heat='froid')
        (org / 'CAPACITES.json').unlink()
        r3 = run(action='heat', id='fuel.1', heat='froid')
        c.eq([r1.get('reason'), r2.get('reason'), r3.get('reason')], ['no-capacities'] * 3, 'CAPACITES.json unreadable, too big or missing: no temperature is written', what='untrusted list')
        (org / 'CAPACITES.json').write_text(json.dumps({'fonctions': [{'id': 'fuel', 'bloc': 'vol', 'capacites': [{'id': f'fuel.{i % 999 + 1}', 'plan': 'livré'} for i in range(2000)]
                                                                     + [{'id': f'a{n}.1', 'plan': 'livré'} for n in range(0)]}]}), encoding='utf-8')
        c.eq(run(action='heat', id='fuel.5', heat='froid').get('ok'), True, 'a big list of capacities is bounded, not refused (500 ids at most)', what='bounded list')


@case('K1683', 'Iceland (Avians), a page deposited by hand and REFUSED is said with its file and its reason, never « aucune page » (SOG-0838): an endless tag, a page that is neither the ENR 4.4 nor a route, a file over 4 MB; the reason is kept behind a failed taking from the site too; a deposit that reads is unchanged',
      'K', static=True,
      rule='SOG-0838 (the relay, 7 Dec 2026): since SOG-0831 the reader refuses a tag left unfinished after 4 096 signs (a ValueError), and the deposit swallowed it: the screen said « aucune page déposée à la main » for a page the pilot HAD dropped. Red before: the line says no page, the file and its reason are nowhere')
def k1668(c):
    import datetime
    import tempfile
    from pathlib import Path
    sys.path.insert(0, str(ROOT / 'tests' / 'v3'))
    RJ, BS, AF, DS = _mods()
    import avians_eaip as A
    import avians_fixture as F
    today = datetime.date(2026, 12, 7)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        up = Path(td) / 'data' / 'local' / 'upload'
        up.mkdir(parents=True)

        def put(name, text):
            (up / name).write_text(text, encoding='utf-8')

        def clear():
            for f in up.iterdir():
                f.unlink()
        # one page, an endless tag: refused, said with the file and the reason (not « aucune page »)
        put('avians_is_enr_4.4.html', F.points_page() + '<' + 'x' * 5000)
        ent, err = A.from_deposit([str(up)], today)
        text = ' | '.join(err)
        c.ok(not ent and 'avians_is_enr_4.4.html' in text and 'refusée' in text and 'balise' in text and 'jamais finie' in text and 'aucune page déposée à la main :' not in text, text,
             'an endless tag: the file is named, « refusée », the reason (une balise de la page n’est jamais finie) is written, and the line is not « aucune page déposée à la main »')
        c.ok(len(err) == 1 and 'avians_is_enr_4.4.html' in err[0] and 'jamais finie' in err[0], err, 'ONE line, and it carries the file and its reason: the screen shows the FIRST error of a taking only (regen/base_sources.py)')
        # the points page reads, ONE route page is refused (a comment never closed): the pilot is told which one
        clear()
        put('avians_is_enr_4.4.html', F.points_page())
        put('avians_is_enr_3.2_UT587.html', F.UT587 + '<!-- jamais fermé ' + 'y' * 5000)
        ent, err = A.from_deposit([str(up)], today)
        text = ' | '.join(err)
        c.ok(not ent and 'avians_is_enr_3.2_UT587.html' in text and 'commentaire' in text, text, 'a route page refused leaves « no route »: the file and its reason are said (un commentaire jamais fermé)')
        # a file of the right name that is not a page of the eAIP, and a file over 4 MB
        clear()
        put('avians_is_enr_4.4.html', '<html><body><p>autre chose</p></body></html>')
        put('avians_is_enr_3.2_Y25.html', 'x' * (A.PAGE_MAX + 10))
        ent, err = A.from_deposit([str(up)], today)
        text = ' | '.join(err)
        c.ok(not ent and "ni l’ENR 4.4 ni une page de route" in text and 'plus de 4 Mo' in text and 'avians_is_enr_3.2_Y25.html' in text, text, 'a page that is neither the ENR 4.4 nor a route, and a file over 4 MB: each named with its reason')
        # nothing deposited at all: the line of before
        clear()
        ent, err = A.from_deposit([str(up)], today)
        c.eq((ent, len(err), 'aucune page déposée à la main (' in err[0]), ([], 1, True), 'no file: the line of before, alone', what='none')
        # a deposit that reads: unchanged (the entry, no error)
        clear()
        put('avians_is_enr_4.4.html', F.points_page())
        put('avians_is_enr_3.2_UT587.html', F.UT587)
        put('avians_is_enr_3.2_Y25.html', F.Y25)
        ent, err = A.from_deposit([str(up)], today)
        c.eq((err, len(ent), ent[0]['datedBy']), ([], 1, 'file'), 'a deposit that reads gives its entry and no error', what='reads')
        # behind a failed taking from the site: the refusals follow the site's errors and the invitation to deposit
        clear()
        put('avians_is_enr_4.4.html', F.points_page() + '<' + 'x' * 5000)
        data = Path(td) / 'data'
        orig = AF._pause
        AF._pause = lambda s: None
        try:
            with _Net(AF, {'eaip.avians.is': ('os', 'timed out')}):
                out, err = AF.avians(str(data), today=today)
        finally:
            AF._pause = orig
        text = ' | '.join(err)
        c.ok(not out and 'ou déposer à la main' in text and 'avians_is_enr_4.4.html' in text and 'jamais finie' in text and 'avians_is_enr_4.4.html' in err[0] and 'jamais finie' in err[0], text,
             'the site is down and the deposit is refused: the file refused and its reason come FIRST (the screen shows the first error only), then the error of the site and the invitation')


@case('K1698', 'tools/recette_build.py, two things the page cannot guess: the title of a fiche is never cut in the middle of a sentence (a title of 224 signs is kept whole; beyond 400 it ends at a word with « … », fr and translations alike), and the output says FIRST how many answers of the user wait for the sessions (« recette : N réponses pas encore prises en compte »)', 'K',
      static=True, rule="the ergonomist's rule of 14 Dec 2026 (the mechanism fault of the recette page): 67 answers had never been taken up, the generator said « 54 points à trancher, 0 sans réponse »; and Q-0167 (the user, 1 Dec: the title of a fiche in the tests tab is cut — SOG-0228, 213 signs, ended « … et mener de « 7 à reconstruire » : the generator cut every title at 200 signs, mid-phrase, without a mark)")
def k6zz(c):
    import importlib
    import json
    import re
    import subprocess
    import sys
    import tempfile
    from pathlib import Path
    sys.path.insert(0, str(c.root / 'tools'))
    RB = importlib.import_module('recette_build')
    long_fr = 'Données : en attendant la refonte, replier « Paquets de pays », rapetisser et ranger à droite les « Mettre à jour », dire ce que compte « Zones de la couverture (75) », et mener de « 7 à reconstruire » aux 7 zones'
    huge = ' '.join(f'mot{i}' for i in range(120))
    c.eq(len(long_fr), 213, 'the title of the case is the one of SOG-0228 (213 signs)', what='fixture')
    backlog = '\n'.join(f'### {i} — {t}\n- **Thème :** Pilote\n- **État :** Livré, à valider\n' for i, t in (('SOG-0001', long_fr), ('SOG-0002', huge), ('SOG-0003', 'Court')))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        org = Path(td)
        (org / 'BACKLOG.md').write_text(backlog, encoding='utf-8')
        (org / 'RECETTE_TESTS.json').write_text(json.dumps({'tests': {f'SOG-000{n}': {'test': 'x', 'since': '2026-11-01'} for n in (1, 2, 3)}}), encoding='utf-8')
        (org / 'roadmap_i18n.json').write_text(json.dumps({'SOG-0001': {'en': long_fr.replace('Données', 'Data'), 'de': huge, 'es': 'Corto'}}), encoding='utf-8')
        q = lambda i: {'since': '2026-12-01', 'question': f'Question {i} ?', 'options': ['Oui', 'Non']}
        (org / 'DECISIONS_A_PRENDRE.json').write_text(json.dumps({'questions': {f'Q-000{n}': q(n) for n in (1, 2, 3)}}), encoding='utf-8')
        (org / 'DECISIONS_REPONSES.json').write_text(json.dumps({'items': {'Q-0001': {'choice': 0, 'text': '', 'at': '2026-12-01T10:00:00Z'}, 'Q-0002': {'choice': 1, 'text': 'non', 'at': '2026-12-02T10:00:00Z'}}}), encoding='utf-8')
        doc = RB.build(str(org))
        t = {x['id']: x['title'] for x in doc['tests']}
        c.eq(t['SOG-0001']['fr'], long_fr, 'a title of 213 signs is kept whole, not cut at 200', what='long title whole')
        c.eq(t['SOG-0001']['en'], long_fr.replace('Données', 'Data'), 'its translation too', what='translation whole')
        c.eq(t['SOG-0003']['fr'], 'Court', 'a short title is untouched', what='short')
        cut = [t['SOG-0002']['fr'], t['SOG-0001']['de']]
        c.eq([(len(x) <= 400, x.endswith('…'), x[:-1] == ' '.join(huge.split()[:len(x[:-1].split())]) and not x[:-1].endswith(' ')) for x in cut], [(True, True, True)] * 2, 'a title beyond 400 signs ends at a word, with « … », fr and translations alike', what='huge title')
        out = Path(td) / 'recette.json'
        run = subprocess.run([sys.executable, str(c.root / 'tools' / 'recette_build.py'), '--org', str(org), '--out', str(out)], capture_output=True, text=True, encoding='utf-8', check=False,
                             env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})   # the child's own console encoding (the case reads its output as UTF-8)
        lines = run.stdout.splitlines()
        c.eq(lines[0] if lines else '', 'recette : 2 réponses pas encore prises en compte', 'the first line of the output says how many answers wait for the sessions', what='headline')
        c.ok(not re.search(r'\b\d+ points à trancher, \d+ sans réponse', run.stdout), run.stdout, 'the old line « N points à trancher, M sans réponse » (answered ones counted « to decide ») is gone')



@case('K2445', 'ALPHA 7 (the ergonomist, 22 Dec 2026, seen by Essais with the network cut): « Données › Construire ce pays » never shows the text of an exception — no « urlopen », « WinError », « Errno », « Traceback » in the view, the result or the failed list of base/fetch; a failed source says a CODE (network, http, parse) and the SITE that does not answer (from the table of the hosts) or « offline » (no route), the sentence being the page\'s',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 22 Dec 2026 (ALPHA 7): « le lanceur rend un code de liste fermée, jamais un texte libre ; aucune chaîne d\'exception ne sort du lanceur vers un écran ou une réponse /__setup/ : elle va au Journal du lanceur »')
def k2445(c):
    RJ, BS, AF, DS = _mods()
    saved = (AF.enr51_pages, AF.get)

    def refuse(url, *a, **k):      # the other sources of France (openAIP: s3.openaip.net) are called by « Construire ce pays » as well: nothing real is reached (23 Dec 2026: the guard of the bench refuses a real attempt)
        raise OSError('simulated: the real network is never reached')
    AF.get = refuse
    raw = re.compile(r'urlopen|WinError|Errno|Traceback|getaddrinfo|\\\\Users|C:\\\\', re.I)
    seen = {}
    try:
        for what, text in (('refused', 'ENR 5.1 : <urlopen error [WinError 10061] No connection could be made because the target machine actively refused it>'),
                           ('no route', 'ENR 5.1 : <urlopen error [Errno 11001] getaddrinfo failed>'),
                           ('timeout', 'ENR 5.1 : <urlopen error timed out>')):
            AF.enr51_pages = lambda data, today=None, _t=text: ([], [_t])
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                data = _repo(DS, td, {})
                ctx = _ctx(DS, data)
                view, res = _run(RJ, BS, 'fetch', {'zones': ['fr']}, ctx)
            entry = view['zones']['fr']['sources']['enr51']
            shown = json.dumps([view, res])      # what a screen or an answer carries: the whole view, the `log` of the job included (GET regen/job serves it; the detail goes to the console of the launcher, Essais 23 Dec 2026)
            m = raw.search(shown)
            seen[what] = ({k: entry.get(k) for k in ('state', 'error', 'offline', 'host')}, m and shown[max(0, m.start() - 60):m.end() + 40] or False, 'message' in entry)
    finally:
        AF.enr51_pages, AF.get = saved
    host = BS.host_of('enr51')
    c.ok(host == 'www.sia.aviation-civile.gouv.fr', host, 'the site comes from the table of the hosts')
    c.eq(seen, {'refused': ({'state': 'failed', 'error': 'network', 'offline': None, 'host': host}, False, False),
                'no route': ({'state': 'failed', 'error': 'network', 'offline': True, 'host': None}, False, False),
                'timeout': ({'state': 'failed', 'error': 'network', 'offline': None, 'host': host}, False, False)},
         'a refused connection and a time-out say the SITE that does not answer; a name that does not resolve says « offline »; nothing of the exception (urlopen, WinError, Errno, getaddrinfo, a path) is in the view or the result, and no `message`', what='codes')


@case('K2448', 'ALPHA 7 (the ergonomist, 22 Dec 2026): « aucune chaîne d\'exception vers un écran ni vers une réponse /__setup/ » — answers of tools/launch.py provoked into failure (a write refused with a path of the workstation, the IVAO or VATSIM site unreachable, a child output with a trace) carry a CODE and a constant sentence, never « Errno », « WinError », « urlopen », « Traceback », a path or the text of the exception; the detail goes to the console of the launcher',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 22 Dec 2026 (ALPHA 7), relayed 23 Dec: « Le lot « codes fermés » : OUI. La règle vaut pour TOUTE réponse /__setup/ : aucune chaîne d\'exception vers un écran ni vers une réponse ; elle va au Journal du lanceur. Cas rouge d\'abord : une réponse de launch.py provoquée en échec ne porte ni « Errno », ni « Traceback », ni texte d\'exception »')
def k2448(c):
    import contextlib
    import importlib
    import io
    import urllib.error
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    raw = re.compile(r'urlopen|WinError|Errno|Traceback|getaddrinfo|Permission|actively|C:\\\\|Users|bob|timed out|File "', re.I)
    leak = r'C:\Users\bob\data\secrets\ivao.json'
    KEY = 'TESTKEY-7f3a9c1e-not-a-real-key'      # a recognisable value: it must be in NO answer and not on the console (Sécurisation, 23 Dec 2026)
    answers = {}
    saved = (L._write_secret, L.outbound, dict(L._vatsim), urllib.request.HTTPSHandler.https_open)
    err = io.StringIO()
    reached = []

    def refuse(path, obj):
        reached.append(path)      # the ONE function that writes the secrets folder (state_roots.write_secret, 26 Dec 2026): the case refuses there, so that it can never write a file of the workstation it runs on
        raise PermissionError(13, 'Permission denied', leak)

    def refused_connection(*a, **k):
        raise urllib.error.URLError(ConnectionRefusedError(10061, 'No connection could be made because the target machine actively refused it'))

    class Net:
        urlopen = staticmethod(refused_connection)
    try:
        L._write_secret = refuse
        L.outbound = Net()
        urllib.request.HTTPSHandler.https_open = lambda self, req: refused_connection()      # VATSIM is read by the opener of the table (23 Dec 2026): the transport of https is the one that refuses, nothing leaves the machine
        L._vatsim.update(at=0, data=None)
        with contextlib.redirect_stdout(err):
            answers['secrets_save'] = L.secrets_save({'scope': 'app', 'service': 'ivao', 'values': {'apiKey': KEY}})
            answers['site_remove'] = L.site_remove('https://example.org/')
            answers['vatsim'] = L.vatsim_bookings()
            answers['ivao'] = L.ivao_fail(urllib.error.URLError(OSError(11001, 'getaddrinfo failed')))
            answers['fault'] = L._fault(OSError(13, 'denied', leak), 'x')
            answers['out'] = L._out('fine line\nTraceback (most recent call last):\n  File "C:\\Users\\bob\\x.py", line 3, in f\nOSError: [Errno 13] denied\nlast fine line', 'x')
    finally:
        L._write_secret, L.outbound, urllib.request.HTTPSHandler.https_open = saved[0], saved[1], saved[3]
        L._vatsim.clear()
        L._vatsim.update(saved[2])
    shown = json.dumps(answers, ensure_ascii=False)
    m = raw.search(shown)
    c.ok(not m, shown[max(0, (m.start() if m else 0) - 80):(m.end() if m else 0) + 80], 'no answer carries the text of an exception, a path or a trace')
    c.eq((answers['fault']['code'], answers['secrets_save'], answers['out']), ('denied', {'ok': False, 'code': 'denied', 'message': L.FAULTS['denied']}, 'fine line\nlast fine line'),
         'a refused write says the CODE and the constant sentence; the lines of a trace of a child are removed, the others stay', what='codes')
    # ALPHA 7 (23 Dec 2026, « le lanceur donne le CODE, l'écran a les MOTS ») : EVERY answer that carries a constant sentence carries the code of the closed list beside it, the screen says the words (faultWords of frame/lib/fault_text.js)
    c.eq({k: answers[k].get('code') for k in ('secrets_save', 'site_remove', 'vatsim', 'ivao')}, {'secrets_save': 'denied', 'site_remove': 'denied', 'vatsim': 'network', 'ivao': 'network'},
         'a refused write is `denied`; a site that does not answer or a name that does not resolve is `network`: the code of the closed list beside every sentence of the launcher', what='code beside the sentence')
    c.ok('Permission denied' in err.getvalue() and 'bob' not in err.getvalue(), err.getvalue()[:300], 'the detail goes to the console of the launcher, still without the account of the workstation')
    c.ok(KEY not in shown and KEY not in err.getvalue(), 'key in an answer or on the console', 'the value sent to secrets_save is in no answer and not on the console')
    c.eq(len(reached), 2, 'secrets_save and site_remove both went through the refused write, none through another way', what='the write funnel was reached')





@case('K2493', 'ALPHA 7 (Frame, 23 Dec 2026): the answers of the IVAO sign-in that carry an English sentence of service carry the CODE of the closed list beside it — a discovery that does not answer is `network`, a token that is not one is `invalid` — and the answer that the screen treats by its status (409, « no IVAO application here ») carries none; nothing else changes in them',
      'K', static=True, tags=('launcher',),
      rule='V3 Frame, 23 Dec 2026: « donne un `code` aux réponses de ivao/oauth qui n\'en ont pas, sauf le 409 : l\'écran le traite à part, par le statut »')
def k2493(c):
    import importlib
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    saved = (L.ivao_oauth_cfg, L.ivao_oidc_meta)
    got = {}
    try:
        L.ivao_oauth_cfg = lambda: None
        got['no application'] = L.ivao_oauth_start('dev', 'http://127.0.0.1:8000/x')
        L.ivao_oauth_cfg = lambda: ('id', 'secret', 'https://api.example.test')

        def down(*a, **k):
            raise OSError('simulated: no network')
        L.ivao_oidc_meta = down
        got['discovery'] = L.ivao_oauth_start('dev', 'http://127.0.0.1:8000/x')
        got['token'] = L.ivao_oauth_revoke('x')
    finally:
        L.ivao_oauth_cfg, L.ivao_oidc_meta = saved
    c.ok('simulated' not in json.dumps(got) and 'OSError' not in json.dumps(got) and 'URLError' not in json.dumps(got), json.dumps(got)[:200], 'the answer of a discovery that fails carries a constant sentence, never the reason of the failure (the console has it)')
    c.eq({k: (v.get('status'), v.get('code')) for k, v in got.items()}, {'no application': (409, None), 'discovery': (502, 'network'), 'token': (400, 'invalid')},
         'the discovery that does not answer is `network` (502), a token that is not one `invalid` (400); the 409 stays without a code (the screen reads its status)', what='ivao oauth codes')


@case('K2540', 'Security audit of tools/launch.py, n° 1 (BLOCKING, 23 Dec 2026): POST /__setup/batch, through the REAL handler on a throwaway data folder — a device writes or deletes only where the batch is meant to write: `Local/x`, `LOCAL/x`, `local/x`, `GIT~1/x`, `Local/personal_use.json`, `Local/xplane.json`, `x/../Local/y`, `local./x` (and the other excluded folders in any case, a name not in the list) are refused (400) with a text AND with `text: null`, the folder is left as it was; the paths the frame writes today are still accepted, and a deletion of one still deletes',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation audit of launch.py (23 Dec 2026), n° 1: « FRAME_SKIP est sensible à la casse, et le test porte sur le chemin brut, alors que Windows ignore la casse … avec text: null, il supprime n\'importe quel fichier de data/local/ … alias 8.3 possible (GIT~1/HEAD) ». Fix: the path is tested in lower case against the excluded folders, no component carries `~digit`, the first folder is one of a closed list')
def k2540(c):
    import importlib
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    seen = []

    class Fake:
        _lan = lambda self: True
        _relay = lambda self: False
        headers = {}

        def _json(self, out, code=200):
            seen.append((code, out))

    def tree(root):
        out = {}
        for dp, dn, fn in os.walk(root):
            for d in dn:
                out[os.path.relpath(os.path.join(dp, d), root)] = None
            for f in fn:
                with open(os.path.join(dp, f), 'rb') as fh:
                    out[os.path.relpath(os.path.join(dp, f), root)] = fh.read()
        return out

    def send(path, text):
        seen.clear()
        L.Setup._post_batch(Fake(), '/__setup/batch', json.dumps({'parent': L.frame_tree()[0], 'author': 'XYZ', 'message': 'x', 'changes': [{'path': path, 'text': text}]}).encode())
        return seen[-1]
    saved = (L.DATA, dict(L._frame_memo))
    try:
        with tempfile.TemporaryDirectory() as tmp:
            L.DATA = os.path.join(tmp, 'data')
            for rel, text in (('local/personal_use.json', '{"on":true}'), ('local/xplane.json', '{}'), ('local/x.json', 'keep'), ('weather/w.json', 'w'),
                              ('sia/raw.json', 'r'), ('_conflits/c.json', 'c'), ('pilot/ABC/flight.json', '{"a":1}')):
                os.makedirs(os.path.dirname(os.path.join(L.DATA, rel)), exist_ok=True)
                with open(os.path.join(L.DATA, rel), 'w', encoding='utf-8') as f:
                    f.write(text)
            before = tree(L.DATA)
            bad = ['Local/x.json', 'LOCAL/x.json', 'local/x.json', 'GIT~1/x.json', 'Local/personal_use.json', 'Local/xplane.json', 'x/../Local/y.json', 'local./x.json',
                   'WEATHER/w.json', 'weather/w.json', 'sia/raw.json', 'SIA/raw.json', 'SIA/base/x.json', '_CONFLITS/c.json', '_conflits/c.json', '_AVANT~1/c.json', 'pilot/_Conflits/c.json',
                   'pilot/PROGRA~1/x.json', 'pilot/ABC/x~1.json', 'pilot/ABC/_INDEX.json', 'Pilot/ABC/x.json', 'zzz/x.json', 'x.json', '.git/HEAD', '.GIT/HEAD', 'pilot/.git/x.json']
            got = {}
            for p in bad:
                for text in ('{"x":1}', None):
                    got[(p, text is None)] = send(p, text)[0]
            c.eq({k: v for k, v in got.items() if v != 400}, {}, 'every excluded or unknown path is refused (400), written or deleted', what='refused')
            after = tree(L.DATA)
            c.eq(sorted(k for k in set(before) | set(after) if before.get(k, 0) != after.get(k, 0)), [], 'the throwaway data folder is exactly as it was', what='tree')
            # the paths the frame writes today are still accepted
            good = ['pilot/ABC/current_flight.json', 'pilot/ABC/signalements/a.json', 'missions/m1/map.json', 'missions/affectations.json', 'airline/settings.json', 'airline/fleet.json', 'airline/map_profiles.json',
                    'aircraft/sheets/a.json', 'planner/flight_performance_database_merged.fpdb.json', 'cr/reports/2026/id.json', 'utilisateurs/ABC.json', 'disponibilites/ABC/2026-W43.json',
                    'disponibilites/ABC.json', 'config/centre.json', 'AircraftDB/aircraft_db.json', 'sia/base/fr/2026-10-29/airports.json', 'sia/vfr/LFXC.json', 'proc/manual/x.json', 'proc/local/x.json',
                    'proc-seen/x.json', 'references/fleet.json', 'registry/x.json', 'scoop/x.json', 'hydro/x.json', 'helistations/x.json', 'pelicandromes/x.json', 'atc/2026-W43.json', 'odv/2026-W43.json',
                    'route/index.json', 'lab/x.json']
            codes = {p: send(p, '{}\n')[0] for p in good}
            c.eq({k: v for k, v in codes.items() if v != 200}, {}, 'the paths of the documents the frame writes (pilot, missions, airline, aircraft, planner, cr, V2 folders, sia/base and sia/vfr…) are accepted', what='accepted')
            c.ok(all(os.path.isfile(os.path.join(L.DATA, *p.split('/'))) for p in good), '', 'and written')
            c.eq(send('pilot/ABC/current_flight.json', None)[0], 200, 'a deletion of a data file is accepted', what='delete')
            c.ok(not os.path.exists(os.path.join(L.DATA, 'pilot', 'ABC', 'current_flight.json')), '', 'and deletes it')
    finally:
        L.DATA = saved[0]
        L._frame_memo.clear()
        L._frame_memo.update(saved[1])


@case('K2541', 'Security audit of tools/launch.py, n° 1, against drift: every write prefix that a module or the frame declares (`prefix:` in modules/*/meta.js, frame/aerodb/aerodb.js, frame/app.js, frame/settings/access.js…; the device-only `cache/` and `device/` never leave the device) is accepted by `batch_path_ok` of the launcher; a new prefix outside its closed list turns the case red',
      'K', static=True, tags=('launcher',),
      rule='BUGS, 23 Dec 2026 (after the OK of Sécurisation on 6b5af136e0): the closed list BATCH_ROOTS of tools/launch.py is deduced from what the modules declare; a module that declares a new folder must add it there, or its batch is refused (400) on the user\'s screen')
def k2541(c):
    import importlib
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    found = {}
    for sub in ('frame', 'modules'):
        for f in sorted((c.root / sub).rglob('*.js')):
            if 'test' in f.relative_to(c.root).parts or 'node_modules' in f.parts:
                continue
            for m in re.finditer(r"\bprefix:\s*(['\"`])([^'\"`\n]+)\1", f.read_text(encoding='utf-8', errors='replace')):
                p = re.sub(r'\$\{[^}]*\}', 'ABC', m.group(2))
                if not p.startswith(('cache/', 'device/')):
                    found.setdefault(p, f.relative_to(c.root).as_posix())
    c.ok(len(found) >= 20 and {'pilot/', 'missions/', 'airline/', 'sia/base/'} <= set(found), sorted(found), 'the declared prefixes are found (a reading that finds nothing would pass for nothing)')
    refused = {p: src for p, src in found.items() if not L.batch_path_ok(p + ('x.json' if p.endswith('/') else ''))}
    c.eq(refused, {}, 'every prefix a module declares is accepted by batch_path_ok: add its folder to BATCH_ROOTS in tools/launch.py', what='refused prefixes')


@case('K2542', 'Security audit of tools/launch.py, n° 1, the twin rule of tools/data_sync.py: `data_path` (the path of a file in conflict, which the synchronisation WRITES) refuses a short 8.3 name (a component with `~digit`: `GIT~1` is `.git`) and a `.git` component in any case, and still accepts the paths of the data repository',
      'K', static=True, tags=('launcher',),
      rule='BUGS, 23 Dec 2026, with the OK of principle of Sécurisation: « la même règle ~\\d (aucun composant ~chiffre) » for data_path, « la règle de data_file » of the launcher; data_path writes (resolve, the copy of the kept files), so the case of `.git` matters too')
def k2542(c):
    import importlib
    sys.path.insert(0, str(c.root / 'tools'))
    DS = importlib.import_module('data_sync')
    with tempfile.TemporaryDirectory() as tmp:
        data = os.path.join(tmp, 'data')
        os.makedirs(data)
        bad = ['GIT~1/x', 'GIT~1/hooks/y.json', 'PROGRA~1/y.json', 'pilot/ABC/x~1.json', 'pilot/_AVANT~1/c.json', '.GIT/config', '.git/HEAD', 'a/.Git/x.json', 'a\\b.json', 'C:x.json', '../x.json',
               'con.json', 'a/./b.json', '/x.json', 'a/b./c.json']
        good = ['pilot/ABC/flight.json', 'missions/m1/map.json', 'airline/settings.json', 'sia/base/fr/2026-10-29/airports.json', 'cr/reports/2026/id.json', 'AircraftDB/aircraft_db.json',
                'utilisateurs/ABC.json', 'pilot/ABC/a~b.json', 'registry/fr_immat.json', '.gitignore', 'proc/local/x.json']
        c.eq({p: DS.data_path(data, p) for p in bad if DS.data_path(data, p)}, {}, 'a short 8.3 name, a `.git` component in any case and the paths refused before are refused', what='refused')
        c.eq([p for p in good if DS.data_path(data, p) != os.path.join(data, *p.split('/'))], [], 'the paths of the data repository are accepted as before', what='accepted')


@case('K2543', 'Security audit of tools/launch.py, n° 1, the twin rule of tools/data_sync.py, case (a): a file in conflict whose path `data_path` refuses (`~digit`, `.git`) is NEVER skipped in silence — the pass ends in failure, its message names the path, the merge is cancelled and the file of the workstation is untouched (a fake remote repository, no network)',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation, 23 Dec 2026, condition on 1ab9fa1d65: « le refus d\'un chemin doit rester VISIBLE : un fichier refusé figure dans la note ou le rapport de synchro, jamais ignoré en silence »; resolve() raises, run() turns it into the message of the pass')
def k2543(c):
    import importlib
    import shutil
    sys.path.insert(0, str(c.root / 'tools'))
    DS = importlib.import_module('data_sync')
    tmp = Path(tempfile.mkdtemp(prefix='sog-refused-'))

    def g(cwd, *a):
        r = subprocess.run(['git', '-C', str(cwd), *a], capture_output=True, text=True, encoding='utf-8', errors='replace')
        return r.returncode, (r.stdout + r.stderr).strip()

    def put(root, rel, obj):
        p = Path(root, *rel.split('/'))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj), encoding='utf-8')
    try:
        bare, a, b = (tmp / x for x in ('remote.git', 'A', 'B'))
        g(tmp, 'init', '-q', '--bare', '-b', 'main', str(bare))
        g(tmp, 'clone', '-q', str(bare), str(a))
        rel = 'cr/ABC/x~1.json'
        put(a, rel, {'updated_at': '2026-10-29T10:00:00Z', 'v': 0})
        for d in (a,):
            g(d, 'config', 'user.name', 'essai')
            g(d, 'config', 'user.email', 'essai@example.invalid')
        c.ok(DS.run(str(a), 'AAA')['ok'], '', 'the first pass of A sends the file')
        g(tmp, 'clone', '-q', str(bare), str(b))
        g(b, 'config', 'user.name', 'essai')
        g(b, 'config', 'user.email', 'essai@example.invalid')
        put(a, rel, {'updated_at': '2026-10-29T11:00:00Z', 'v': 'A'})
        put(b, rel, {'updated_at': '2026-10-29T12:00:00Z', 'v': 'B'})
        c.ok(DS.run(str(a), 'AAA')['ok'], '', 'A sends its version')
        mine = Path(b, *rel.split('/')).read_text(encoding='utf-8')
        r = DS.run(str(b), 'BBB')
        c.ok(not r['ok'] and 'x~1.json' in r['message'] and 'refusé' in r['message'], json.dumps(r, ensure_ascii=False)[:300], 'the pass fails and its message names the refused path')
        c.ok(not Path(b, '.git', 'MERGE_HEAD').exists() and not DS.unmerged(str(b)), '', 'the merge is cancelled: nothing pending')
        c.eq(Path(b, *rel.split('/')).read_text(encoding='utf-8') != '' and json.loads(Path(b, *rel.split('/')).read_text(encoding='utf-8'))['v'], 'B', 'the file of the workstation is as it was', what='file')
        try:
            DS.resolve(str(b), 'GIT~1/x.json')
            said = ''
        except RuntimeError as e:
            said = str(e)
        c.ok('refusé' in said and 'GIT~1/x.json' in said, said, 'resolve() on `GIT~1/x.json` raises, naming the path, and writes nothing')
        c.ok('GIT~1' not in os.listdir(b), '', 'nothing written under GIT~1 (the name itself: Windows reads GIT~1 as .git)')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('K2544', 'Security audit of tools/launch.py, n° 1, case (b): the gesture « Reprendre le nouvel historique » no longer drops in silence a file outside the pool whose path `data_path` refuses (`outils/PROGRA~1/y.txt`): the gesture stops, says « Reprise interrompue » with the path, and data/ is put back as it was',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation, 23 Dec 2026, condition on 1ab9fa1d65: the copy back of the kept files (rewritten_resume) skipped a refused path without a word; it ends the gesture as resolve() ends the pass')
def k2544(c):
    import importlib
    import shutil
    sys.path.insert(0, str(c.root / 'tools'))
    DS = importlib.import_module('data_sync')
    tmp = Path(tempfile.mkdtemp(prefix='sog-refused-resume-'))

    def g(cwd, *a):
        r = subprocess.run(['git', '-C', str(cwd), *a], capture_output=True, text=True, encoding='utf-8', errors='replace')
        return r.returncode, (r.stdout + r.stderr).strip()

    def put(repo, rel, text):
        f = repo / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding='utf-8')
    try:
        bare, a, b = tmp / 'remote.git', tmp / 'a', tmp / 'b'
        g(tmp, 'init', '-q', '--bare', '-b', 'main', str(bare))
        g(tmp, 'clone', '-q', str(bare), str(a))
        for k, val in (('user.name', 'essai'), ('user.email', 'essai@example.invalid')):
            g(a, 'config', k, val)
        put(a, 'cr/ABC/a.json', '{"v": 1}\n')
        g(a, 'add', '-A')
        g(a, 'commit', '-qm', 'one')
        g(a, 'push', '-q', '-u', 'origin', 'main')
        g(tmp, 'clone', '-q', str(bare), str(b))
        for k, val in (('user.name', 'pilote'), ('user.email', 'pilote@example.invalid')):
            g(b, 'config', k, val)
        put(b, 'outils/PROGRA~1/y.txt', 'mon fichier\n')
        put(b, 'outils/A_ok.txt', 'un autre\n')   # before the refused one in the order of git: it would be copied first
        g(b, 'add', '-A')
        g(b, 'commit', '-qm', 'local change outside the pool')
        g(a, 'checkout', '-q', '--orphan', 'new')
        g(a, 'commit', '-qm', 'rewritten')
        g(a, 'push', '-q', '-f', 'origin', 'new:main')
        before = g(b, 'rev-parse', 'HEAD')[1]
        import builtins
        real_open, writes = builtins.open, []

        def spy(file, mode='r', *args, **kw):
            if 'w' in mode and str(file).startswith(str(b)) and os.sep + '.git' + os.sep not in str(file):
                writes.append(str(file))
            return real_open(file, mode, *args, **kw)
        builtins.open = spy
        try:
            r = DS.rewritten_resume(str(b), 'ABC')
        finally:
            builtins.open = real_open
        c.eq(writes, [], 'nothing is copied back before every kept path is checked: no file is written when one is refused', what='writes')
        c.ok(not r.get('ok') and 'PROGRA~1' in r.get('message', '') and 'refusé' in r['message'], json.dumps(r, ensure_ascii=False)[:300], 'the gesture stops and says which path is refused')
        c.eq(g(b, 'rev-parse', 'HEAD')[1], before, 'data/ is put back as it was (the same commit)', what='head')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('K2545', 'Audit of the launcher (BUGS, 23 Dec 2026, point 2): the sandbox of the .html and .svg files of data/ and the guard of its .js files are decided on the path the server READS (decoded, normalised), not on the string received — `/%64ata/…`, `/data/x/e.htm%6c`, `/data/x.j%73`, `/DATA/…`, a trailing dot get the same answer as `/data/x/e.html`; the plain paths are unchanged',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation audit of tools/launch.py, 23 Dec 2026, point 2: « le bac à sable des .html et .svg de data/ et la garde des .js se décident sur le chemin BRUT de la requête : le script s\'exécute dans l\'origine du lanceur »')
def k2545(c):
    import http.client
    import threading
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    page, svg, bad = '<script>parent.pwned = 1</script>', '<svg xmlns="http://www.w3.org/2000/svg"><script>1</script></svg>', 'parent.pwned = 1;\n'
    good = 'window.AIRCRAFT_PERF = {"a": 1};\n'

    def fill(data):                  # invented fixtures: a page, an image, a script that is not data, a script that is
        (data / 'x').mkdir(parents=True)
        (data / 'x' / 'e.html').write_text(page, encoding='utf-8')
        (data / 'x' / 'e.svg').write_text(svg, encoding='utf-8')
        (data / 'x.js').write_text(bad, encoding='utf-8')
        (data / 'ok.js').write_text(good, encoding='utf-8')

    def get(port, path):
        k = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
        try:
            k.request('GET', path, headers={'Sec-Fetch-Site': 'same-origin'})
            r = k.getresponse()
            body = r.read()
            return r.status, (r.getheader('Content-Security-Policy') or '').startswith('sandbox'), body
        finally:
            k.close()
    # the two layouts: the data folder chosen with --data (outside the folder of the suite), and the usual one (data/ inside it; on Windows `/DATA/` is the same folder)
    saved = (L.ROOT, L.DATA, L.Setup.port, L.Setup.purge)
    seen = {}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td, 'suite')
        root.mkdir()
        (root / 'index.html').write_text('<p>page of the suite</p>', encoding='utf-8')
        outer = Path(td, 'suite2')       # the suite of the `--data` layout: a folder of the case, never the checkout (its data/ is the workstation's: the data guard refuses it)
        outer.mkdir()
        for name, (r, d) in {'--data': (outer, Path(td, 'other')), 'in the suite': (root, root / 'data')}.items():
            fill(d)
            L.ROOT, L.DATA, L.Setup.purge = str(r), str(d), False
            server = L.Server(('127.0.0.1', 0), lambda *a, **k: L.Setup(*a, directory=L.ROOT, **k))
            L.Setup.port = server.server_port
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                port = server.server_port
                seen[name] = {p: get(port, p) for p in (
                    '/data/x/e.html', '/data/x/e.svg', '/data/x.js', '/data/ok.js',
                    '//data/x/e.html', '/%64ata/x/e.html', '/data/x/e.htm%6c', '/data/x/%65.svg', '/data//x/e.html', '/data/y/../x/e.html', '/data/x/./e.html',
                    '/data/x/e.html.', '/data/x/e.html%20', '/data/x.j%73', '/%64ata/x.js', '/DATA/x/e.html', '/DATA/x.js', '/data/x/..%2fe.html', '/data/ok.j%73', '/data/x/e.HTML')}
                seen[name]['/index.html'] = get(port, '/index.html') if name == 'in the suite' else None
            finally:
                server.shutdown(); server.server_close(); worker.join(timeout=5)
                L.ROOT, L.DATA, L.Setup.port, L.Setup.purge = saved
    for name, got in seen.items():
        anchor = {p: got[p][:2] for p in ('/data/x/e.html', '/data/x/e.svg')}
        c.eq(anchor, {'/data/x/e.html': (200, True), '/data/x/e.svg': (200, True)}, f'{name}: the plain paths of a page and an image of data/ are served in a sandbox', what=f'{name} plain')
        c.eq((got['/data/x.js'][0], got['/data/ok.js'][:2], got['/data/ok.js'][2].strip()), (403, (200, False), good.strip().encode()), f'{name}: a script of data/ that is not data is refused, one that is data is served', what=f'{name} scripts')
        # the paths that DECODE to the same file: the same answer as the plain one — never the page served without its sandbox, never the script served
        for p in ('//data/x/e.html', '/%64ata/x/e.html', '/data/x/e.htm%6c', '/data/x/%65.svg', '/data//x/e.html', '/data/y/../x/e.html', '/data/x/./e.html', '/data/x/e.HTML'):
            c.eq(got[p][:2], (200, True), f'{name}: {p} reads the same file as the plain path: served in the same sandbox', what=f'{name} {p}')
        for p in ('/data/x.j%73', '/%64ata/x.js'):
            c.eq(got[p][0], 403, f'{name}: {p} reads the script that is not data: refused like the plain path', what=f'{name} {p}')
        c.eq(got['/data/ok.j%73'][:2], (200, False), f'{name}: the encoded name of a script that is data is served like the plain one', what=f'{name} ok')
        # the paths that may or may not reach the file (the case of the name, a dot, a space, a `..` that leaves the folder): never served without the sandbox, never the script
        for p in ('/DATA/x/e.html', '/data/x/e.html.', '/data/x/e.html%20', '/data/x/..%2fe.html'):
            c.ok(got[p][0] in (403, 404) or got[p][1], (p, got[p][:2]), f'{name}: {p} is not served as a page without its sandbox')
        c.ok(got['/DATA/x.js'][0] in (403, 404), (name, got['/DATA/x.js'][:2]), f'{name}: /DATA/x.js is not served')
    c.eq(seen['in the suite']['/index.html'][:2], (200, False), 'a page of the suite itself is served without the sandbox of data/', what='suite page')


@case('K2546', 'Audit of the launcher (BUGS, 23 Dec 2026, remarks of Sécurisation on c1fcfa80d4): with the data folder chosen OUTSIDE the suite, an old `data/` left inside the suite is served in the sandbox too (`/DATA/e.html` falls back on it on Windows), and the NTFS stream `::$DATA` of a page or a script of data/ is refused, never served',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation, 23 Dec 2026, on the fix of point 2: « disposition --data hors de la suite : /DATA/x retombe sur ROOT/data/x, servi sans sandbox ; flux de données NTFS /data/x/e.html::$DATA »')
def k2546(c):
    import http.client
    import threading
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    page = '<script>parent.pwned = 1</script>'

    def get(port, path):
        k = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
        try:
            k.request('GET', path, headers={'Sec-Fetch-Site': 'same-origin'})
            r = k.getresponse()
            body = r.read()
            return r.status, (r.getheader('Content-Security-Policy') or '').startswith('sandbox'), b'pwned' in body
        finally:
            k.close()
    saved = (L.ROOT, L.DATA, L.Setup.port, L.Setup.purge)
    with tempfile.TemporaryDirectory() as td:
        suite, other = Path(td, 'suite'), Path(td, 'other')
        (suite / 'data' / 'x').mkdir(parents=True)      # the old copy left in the suite
        (other / 'x').mkdir(parents=True)               # the folder chosen with --data
        for d in (suite / 'data', other):
            (d / 'e.html').write_text(page, encoding='utf-8')
            (d / 'x' / 'e.html').write_text(page, encoding='utf-8')
            (d / 'x.js').write_text('parent.pwned = 1;\n', encoding='utf-8')
        L.ROOT, L.DATA, L.Setup.purge = str(suite), str(other), False
        server = L.Server(('127.0.0.1', 0), lambda *a, **k: L.Setup(*a, directory=L.ROOT, **k))
        L.Setup.port = server.server_port
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            got = {p: get(server.server_port, p) for p in ('/data/e.html', '/DATA/e.html', '/Data/e.html', '/DATA/x/e.html', '/DATA/x.js',
                                                         '/data/x/e.html::$DATA', '/data/x/e.html::$data', '/data/x/e.html%3a%3a$DATA', '/data/x.js::$DATA', '/data/x.js%3a%3a%24DATA')}
        finally:
            server.shutdown(); server.server_close(); worker.join(timeout=5)
            L.ROOT, L.DATA, L.Setup.port, L.Setup.purge = saved
    c.eq(got['/data/e.html'][:2], (200, True), 'the page of the data folder chosen with --data is served in the sandbox', what='plain')
    for p in ('/DATA/e.html', '/Data/e.html', '/DATA/x/e.html'):
        c.ok(got[p][0] in (403, 404) or got[p][1], (p, got[p]), f'{p}: the old data/ of the suite is never served as a page without its sandbox')
    c.ok(got['/DATA/x.js'][0] in (403, 404) or not got['/DATA/x.js'][2], got['/DATA/x.js'], '/DATA/x.js: the old script of the suite is not served')
    for p in [q for q in got if '::' in q or '%3a' in q]:
        c.eq((got[p][0], got[p][2]), (404, False), f'{p}: the NTFS stream of a page or a script of data/ is refused by _refused (a path with « : » is « not found »), never served', what=p)


@case('K2550', 'Security audit of tools/launch.py (23 Dec 2026, n. 3): POST /__setup/secrets never sends the saved GitLab token to another host — an instance change without a new token is refused, an instance that is not exactly https://host[:port] (http, a path, credentials, a fragment) is refused, nothing written; the same instance, or a new one WITH its own token, is saved',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation audit, 23 Dec 2026 (n. 3, confirmed): « secrets_save accepte service:\'gitlab\' avec instance seule, sans le contrôle de gitlab_admin_save (jamais l\'ancien jeton au nouvel hôte) et sans valider https ; GET /__setup/gitlab/admin envoie ensuite PRIVATE-TOKEN à cet hôte. Correctif : refuser un changement d\'instance sans jeton neuf, valider ^https://host(:port)?$ »')
def k2550(c):
    import contextlib
    import io
    import shutil
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    tmp = Path(tempfile.mkdtemp(prefix='sog-k2550-'))
    kept, kept_say = L.SECRETS, L.say
    L.SECRETS = str(tmp)      # a throwaway folder of secrets: the real one is never read nor written
    L.say = lambda m='': None

    class Fake:
        out = None

        def _json(self, out, code=200):
            self.out = (code, out)

    def post(values, service='gitlab'):
        f = Fake()
        L.Setup._post_secrets(f, '/__setup/secrets', json.dumps({'scope': 'app', 'service': service, 'values': values}).encode())
        return f.out[1]
    f_gl = tmp / 'gitlab.json'
    read = lambda: json.loads(f_gl.read_text(encoding='utf-8'))
    try:
        c.ok(post({'instance': 'https://gitlab.example.org', 'project': 'grp/data', 'token': 'glpat-INVENTED-1'})['ok'], '', 'the first save of the instance with its token')
        before = f_gl.read_text(encoding='utf-8')
        refused = {}
        refused['no token'] = post({'instance': 'https://evil.example.net'})
        refused['no token, other port'] = post({'instance': 'https://gitlab.example.org:8443'})
        for name, inst in (('http', 'http://gitlab.example.org'), ('path', 'https://h.example.org/x'), ('credentials', 'https://u:p@h.example.org'),
                           ('at sign', 'https://gitlab.example.org@evil.example.net'), ('fragment', 'https://h.example.org#f'), ('query', 'https://h.example.org?x=1'),
                           ('no scheme', 'gitlab.example.org')):
            refused[name] = post({'instance': inst, 'token': 'glpat-INVENTED-2'})
        c.ok(all(v.get('ok') is False for v in refused.values()), json.dumps({k: v.get('ok') for k, v in refused.items()}), 'a change of instance without a new token, and an instance that is not https://host[:port], are all refused')
        c.eq(f_gl.read_text(encoding='utf-8'), before, 'nothing written by a refused save: the token stays with its instance', what='file unchanged')
        c.ok(all(v.get('code') == 'invalid' for v in refused.values()), json.dumps({k: v.get('code') for k, v in refused.items()}), 'a refusal says the code of the closed list and a constant sentence')
        ok = post({'instance': 'https://gitlab.example.org', 'project': 'grp/other'})
        c.ok(ok['ok'] and read()['token'] == 'glpat-INVENTED-1' and read()['project'] == 'grp/other', json.dumps(ok)[:120], 'the same instance without a token (and another project): saved, the token kept')
        ok = post({'instance': 'HTTPS://GITLAB.EXAMPLE.ORG/'})
        c.ok(ok['ok'] and read()['token'] == 'glpat-INVENTED-1', json.dumps(ok)[:120], 'the same instance written with another case and a final « / »: the same, accepted')
        ok = post({'instance': 'https://other.example.org:8443', 'token': 'glpat-INVENTED-3'})
        c.ok(ok['ok'] and read()['instance'] == 'https://other.example.org:8443' and read()['token'] == 'glpat-INVENTED-3', json.dumps(ok)[:120], 'a new instance WITH its own token (host and port): saved')
        ok = post({'instance': '', 'token': ''})
        c.ok(ok['ok'] and 'instance' not in read() and 'token' not in read(), json.dumps(ok)[:120], 'both the instance and the token cleared: allowed (no token left to send anywhere)')
        c.ok(post({'instance': 'https://gitlab.example.org'})['ok'], '', 'an instance set while no token is saved: allowed (there is none to leak)')
    finally:
        L.SECRETS, L.say = kept, kept_say
        shutil.rmtree(tmp, ignore_errors=True)


@case('K2551', 'Security audit of tools/launch.py (23 Dec 2026, n. 6): POST /__setup/ivao/oauth/start is for the workstation and the relay only — a paired device of the local network is refused (403) and no request is created; the workstation and a relay device still get theirs',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation audit, 23 Dec 2026 (n. 6): « POST /__setup/ivao/oauth/start, accepté du réseau local, crée une demande device=\'\' identique à celle du poste : un appareil peut faire passer son propre code IVAO au poste et trois demandes saturent le quota du poste (429 pendant 10 min). Restreindre au poste »')
def k2551(c):
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    kept = L.ivao_oauth_start, dict(L._ivao_oidc)
    made = []
    L.ivao_oauth_start = lambda device, redirect: (made.append((device, redirect)), {'ok': True, 'url': 'https://auth.example.test/?state=x'})[1]

    class Fake:
        relay_device = None
        out = None

        def __init__(self, lan=False, relay=False, dev=None):
            self._lan, self._relay = (lambda: lan), (lambda: relay)
            self.relay_device = dev
            self._ivao_redirect = lambda: 'https://relay.example.test/cb' if relay else 'http://127.0.0.1:8000/cb'

        def _json(self, out, code=200):
            self.out = (code, out)

    def start(**k):
        f = Fake(**k)
        L.Setup._post_ivao_oauth(f, '/__setup/ivao/oauth/start', b'{}')
        return f.out
    try:
        got = {'lan': start(lan=True), 'lan again': start(lan=True), 'poste': start(), 'relay': start(relay=True, dev={'id': 'dev-1', 'trigram': 'TST'})}
        c.eq(got['lan'][0], 403, 'a paired device of the local network is refused: ' + json.dumps(got['lan']), what='lan refused')
        c.eq(got['lan again'][0], 403, 'every time', what='lan refused again')
        c.eq(made, [('', 'http://127.0.0.1:8000/cb'), ('dev-1', 'https://relay.example.test/cb')], 'the refused requests created nothing; the workstation (device empty) and the relay device (its own id) each got one', what='requests made')
        c.eq(got['lan'][1].get('code'), 'denied', 'the refusal says the code of the closed list like the other refusals of the launcher', what='code')
        c.eq((got['poste'][0], got['relay'][0]), (200, 200), 'the workstation and the relay still answer 200', what='allowed')
    finally:
        L.ivao_oauth_start = kept[0]
        L._ivao_oidc.clear()
        L._ivao_oidc.update(kept[1])


@case('K2552', 'Security audit of tools/launch.py (23 Dec 2026, n. 3, remarks of Sécurisation): saving the GitLab instance — clearing the instance alone is allowed while a token is kept (without an instance nothing is sent), the NORMALISED form (trimmed, no final « / », lower case) is what is written, and Unicode digits in the port are refused',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation, 23 Dec 2026, on K2550: « le code refuse d\'effacer l\'instance seule quand un jeton est gardé ; écris la forme normalisée avant l\'écriture (HTTPS://Hôte/ passait la validation, enregistré brut, refusé en silence par gitlab_cfg) ; re.ASCII sur le motif (chiffres Unicode dans le port) »')
def k2552(c):
    import shutil
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    tmp = Path(tempfile.mkdtemp(prefix='sog-k2552-'))
    kept, kept_say = L.SECRETS, L.say
    L.SECRETS = str(tmp)      # a throwaway folder of secrets: the real one is never read nor written
    L.say = lambda m='': None
    f_gl = tmp / 'gitlab.json'
    read = lambda: json.loads(f_gl.read_text(encoding='utf-8'))
    save = lambda values: L.secrets_save({'scope': 'app', 'service': 'gitlab', 'values': values})
    try:
        c.ok(save({'instance': 'https://gitlab.example.org', 'project': 'grp/data', 'token': 'glpat-INVENTED-1'})['ok'], '', 'the first save')
        r = save({'instance': ''})
        c.ok(r['ok'] and 'instance' not in read() and read()['token'] == 'glpat-INVENTED-1' and L.gitlab_cfg() is None, json.dumps(r)[:120],
             'the instance cleared alone while a token is kept: allowed (gitlab_cfg has no instance, the token goes nowhere)')
        r = save({'instance': ' HTTPS://New.Example.ORG:8443/ ', 'token': 'glpat-INVENTED-2'})
        c.ok(r['ok'] and read()['instance'] == 'https://new.example.org:8443' and L.gitlab_cfg() is not None, json.dumps(read())[:160],
             'the instance written is the normalised one (trimmed, final « / » removed, lower case), the one gitlab_cfg reads')
        before = f_gl.read_text(encoding='utf-8')
        r = save({'instance': 'https://h.example.org:\u0668\u0660\u0668\u0660', 'token': 'glpat-INVENTED-3'})
        c.ok(r['ok'] is False and f_gl.read_text(encoding='utf-8') == before, json.dumps(r)[:120], 'Unicode digits in the port: refused, nothing written')
    finally:
        L.SECRETS, L.say = kept, kept_say
        shutil.rmtree(tmp, ignore_errors=True)


@case('K2553', 'Security audit of tools/launch.py (23 Dec 2026, n. 3, Sécurisation): the GitLab instance is read the SAME way in the four places of the launcher that look at it — written by secrets_save and gitlab_admin_save, read by gitlab_cfg and gitlab_where: an instance in mixed case is the same normalised host everywhere, a port in Arabic-Indic digits is refused (or not read) everywhere, an ordinary host is unchanged',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation, 23 Dec 2026: « UNE fonction gitlab_instance(value) (strip, sans « / » final, minuscules, 500 signes, motif avec re.ASCII ; la forme normalisée ou None) appelée aux quatre endroits, pour qu\'un cinquième ne dérive pas »')
def k2553(c):
    import shutil
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    tmp = Path(tempfile.mkdtemp(prefix='sog-k2553-'))
    kept = (L.SECRETS, L.say, L._data_gitlab_project, L.gitlab_admin_test)
    L.SECRETS = str(tmp)      # a throwaway folder of secrets: the real one is never read nor written
    L.say = lambda m='': None
    L._data_gitlab_project = lambda: ('', '')
    L.gitlab_admin_test = lambda: {}      # no network: the test of the token is not what is looked at here
    f_gl = tmp / 'gitlab.json'
    mixed, arabic, plain = ' HTTPS://Gitlab.Example.ORG:8443/ ', 'https://h.example.org:\u0668\u0660', 'https://gitlab.example.org'
    seen = {}
    try:
        for name, inst in (('mixed', mixed), ('arabic', arabic), ('plain', plain)):
            row = {}
            if f_gl.exists():
                f_gl.unlink()
            ok = L.secrets_save({'scope': 'app', 'service': 'gitlab', 'values': {'instance': inst, 'project': 'grp/data', 'token': 'glpat-INVENTED'}})['ok']
            row['secrets_save'] = (ok, json.loads(f_gl.read_text(encoding='utf-8')).get('instance') if ok else None)
            if f_gl.exists():
                f_gl.unlink()
            ok = L.gitlab_admin_save({'instance': inst, 'project': 'grp/data', 'token': 'glpat-INVENTED'}).get('saved') is True
            row['gitlab_admin_save'] = (ok, json.loads(f_gl.read_text(encoding='utf-8')).get('instance') if ok else None)
            f_gl.write_text(json.dumps({'instance': inst, 'project': 'grp/data', 'token': 'glpat-INVENTED'}), encoding='utf-8')      # written by hand: what an older launcher or a person left there
            cfg = L.gitlab_cfg()
            row['gitlab_cfg'] = (cfg is not None, cfg[0][:-len('/api/v4')].replace('https://', '', 1) if cfg else None)
            host = L.gitlab_where()['instance']
            row['gitlab_where'] = (bool(host), host or None)
            seen[name] = row
    finally:
        L.SECRETS, L.say, L._data_gitlab_project, L.gitlab_admin_test = kept
        shutil.rmtree(tmp, ignore_errors=True)
    shown = json.dumps(seen)
    c.eq({k: v[0] for k, v in seen['arabic'].items()}, {k: False for k in seen['arabic']}, 'a port in Arabic-Indic digits: refused by the two writers, not read by the two readers ' + shown, what='arabic digits')
    c.eq({k: v for k, v in seen['plain'].items()}, {'secrets_save': (True, 'https://gitlab.example.org'), 'gitlab_admin_save': (True, 'https://gitlab.example.org'),
                                                    'gitlab_cfg': (True, 'gitlab.example.org'), 'gitlab_where': (True, 'gitlab.example.org')}, 'an ordinary host is unchanged in the four places', what='plain host')
    c.eq({k: v for k, v in seen['mixed'].items()}, {'secrets_save': (True, 'https://gitlab.example.org:8443'), 'gitlab_admin_save': (True, 'https://gitlab.example.org:8443'),
                                                    'gitlab_cfg': (True, 'gitlab.example.org:8443'), 'gitlab_where': (True, 'gitlab.example.org:8443')}, 'an instance in mixed case, with a final « / »: the same normalised host written and read in the four places', what='mixed case')


@case('K2554', 'Security audit of tools/launch.py (23 Dec 2026, n. 3, Sécurisation): data_sync.gitlab_instance(value) — the one rule of a GitLab instance: https://host[:port] in its normalised form (trimmed, no final « / », lower case, at most 500 characters, ASCII only), or None',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation, 23 Dec 2026: « UNE fonction gitlab_instance(value) … rend la forme normalisée ou None »')
def k2554(c):
    sys.path.insert(0, str(c.root / 'tools'))
    DS = importlib.import_module('data_sync')
    f = DS.gitlab_instance
    c.eq([f('https://gitlab.example.org'), f(' HTTPS://Gitlab.Example.ORG:8443// '), f('https://a.b-c.example')], ['https://gitlab.example.org', 'https://gitlab.example.org:8443', 'https://a.b-c.example'],
         'an ordinary host unchanged; a mixed case, a space and final slashes normalised; a port kept', what='accepted')
    bad = ['', None, 0, 'gitlab.example.org', 'http://gitlab.example.org', 'https://h.example.org/x', 'https://u:p@h.example.org', 'https://h.example.org@evil.example.net',
           'https://h.example.org#f', 'https://h.example.org?x=1', 'https://h.example.org:', 'https://h.example.org:\u0668\u0660', 'https://h\u00e9.example.org', 'https://' + 'a' * 600 + '.example.org']
    c.eq([f(v) for v in bad], [None] * len(bad), 'nothing, no scheme, http, a path, credentials, an at sign, a fragment, a query, an empty port, Unicode digits or letters, more than 500 characters: None', what='refused')


def _chart_review_ask(L, data, path, command='GET', body=b'', headers=None, said=None):
    """One request through the launcher's OWN route of the chart workbench (Setup._chart_review, over the real vac_server) on a socket-less request: (status, headers, body); the console of the launcher goes to `said`."""
    import io
    h = L.Setup.__new__(L.Setup)
    h.command, h.path, h.port, h.client_address, h.request_version, h.requestline = command, path, 8042, ('127.0.0.1', 50000), 'HTTP/1.1', command + ' ' + path + ' HTTP/1.1'
    h.server = types.SimpleNamespace(lan=False, server_port=8042)
    h.headers = {'Host': '127.0.0.1:8042', **(headers or {})}
    h.rfile, h.wfile, h.close_connection = io.BytesIO(body), io.BytesIO(), False
    kept = (L.DATA, L.say)
    try:
        L.DATA = data
        L.say = lambda m='': said.append(str(m)) if said is not None else None
        h._chart_review()
    finally:
        L.DATA, L.say = kept
    head, _, raw = h.wfile.getvalue().partition(b'\r\n\r\n')
    lines = head.decode('latin-1').split('\r\n')
    hd = {k.strip().lower(): v.strip() for k, _, v in (x.partition(':') for x in lines[1:])}
    return int(lines[0].split()[1]), hd, raw


def _chart_review_batch(td):
    """An invented batch of the workbench under <td>/local/chart-review (one aerodrome, one retained original); returns (data folder, token of the page, the name of the retained PDF)."""
    import hashlib
    data = Path(td) / 'local' / 'chart-review'
    (data / 'sources').mkdir(parents=True)
    (data / 'base').mkdir()
    good = b'%PDF-1.4 invented original'
    name = hashlib.sha256(good).hexdigest() + '.pdf'
    (data / 'sources' / name).write_bytes(good)
    src = {'file': str(data / 'sources' / name), 'sha256': hashlib.sha256(good).hexdigest()}
    (data / 'index.json').write_text(json.dumps({'aerodromes': [{'icao': 'LFXX', 'sources': {'VAC-aaaaaaaaaaaa': src}}]}), encoding='utf-8')
    (data / 'base' / 'LFXX.json').write_text(json.dumps({'ad': 'LFXX', 'vac': {'sources': {'VAC-aaaaaaaaaaaa': src}, 'charts': {}}}), encoding='utf-8')
    return data, name


@case('K2670', 'ALPHA 7 (the audit of 23 Dec 2026, point 7): the route of the chart workbench on the launcher (/__setup/chart-review/…, the handler of the user\'s own vac_server) renders to the page NO exception text and NO path of the workstation — an error that carried `str(exc)` (a 400 from a ValueError, a 500 from an OSError) is answered with a CODE of the closed list (FAULTS: `invalid`, `failed`) and the constant sentence of that code; the cleaned text goes to the console of the launcher',
      'K', static=True, tags=('launcher',),
      rule='ALPHA 7 (the ergonomist, 22 Dec 2026): a code of a closed list and a constant sentence, never the text of an exception or a path; tools/report-vfr/vac_server.py is the user\'s file, so the boundary (tools/launch.py) closes it')
def k2572(c):
    import re
    from unittest.mock import patch
    sys.path.insert(0, str(c.root / 'tools'))
    sys.path.insert(0, str(c.root / 'tools' / 'report-vfr'))
    L = importlib.import_module('launch')
    with tempfile.TemporaryDirectory() as td:
        data, _ = _chart_review_batch(td)
        shown = _chart_review_ask(L, td, '/__setup/chart-review/')[2].decode('utf-8')
        token = re.search(r'name="vac-token" content="([^"]+)"', shown).group(1)
        secret, where = 'invented-detail-4417', str(data / 'base' / 'LFXX.json')
        said = []
        with patch('vac_server.read', side_effect=ValueError(f'{secret} in {where}')):
            st400, _, b400 = _chart_review_ask(L, td, '/__setup/chart-review/api/ad/LFXX', said=said)
        with patch('vac_server.read', side_effect=OSError(f'{secret} cannot read {where}')):
            st500, _, b500 = _chart_review_ask(L, td, '/__setup/chart-review/api/feedback/LFXX', 'POST', b'{}', {'X-VAC-Token': token, 'Content-Length': '2'}, said)
        seen = b400.decode('utf-8') + b500.decode('utf-8')
        c.ok(secret not in seen and Path(td).name not in seen and str(Path(td).resolve()) not in seen and 'ValueError' not in seen and 'OSError' not in seen, seen[:300], 'neither the text of the exception nor a folder of the workstation reaches the page')
        j400, j500 = json.loads(b400), json.loads(b500)
        c.eq(((st400, j400.get('code'), j400.get('error')), (st500, j500.get('code'), j500.get('error'))),
             ((400, 'invalid', L.FAULTS['invalid']), (500, 'failed', L.FAULTS['failed'])), 'the status stays, the answer carries the CODE of the closed list and its constant sentence (`error`, the key the workbench reads)', what='codes')
        c.ok(len(said) == 2 and all(secret in m for m in said) and not any(str(Path(td).resolve()) in m for m in said), str(said)[:300], 'the console of the launcher has the detail of each failure, cleaned of the path of the workstation')


@case('K2671', 'ALPHA 7 (the audit of 23 Dec 2026, point 7): what the route of the chart workbench answers when nothing failed is unchanged — the page, a retained original (bytes and length), the constant refusals (403, 404, 409) as written by the handler — and the write that succeeds keeps its fields (`revision`, `patch`, `savedPoints`, `savedFields`) with the path of the file written given relative to the data folder (« data/… »), never as a path of the workstation',
      'K', static=True, tags=('launcher',),
      rule='ALPHA 7: closing the leak at the boundary changes no success; `path` stays for the line « Écrit : … » of the workbench, as `data/local/chart-review/corrections/<ICAO>.json`')
def k2573(c):
    import re
    from unittest.mock import patch
    sys.path.insert(0, str(c.root / 'tools'))
    sys.path.insert(0, str(c.root / 'tools' / 'report-vfr'))
    L = importlib.import_module('launch')
    with tempfile.TemporaryDirectory() as td:
        data, name = _chart_review_batch(td)
        page = _chart_review_ask(L, td, '/__setup/chart-review/')
        token = re.search(r'name="vac-token" content="([^"]+)"', page[2].decode('utf-8')).group(1)
        c.ok(page[0] == 200 and page[1]['content-type'].startswith('text/html') and int(page[1]['content-length']) == len(page[2]), str(page[:2]), 'the page: 200, HTML, its exact length')
        pdf = _chart_review_ask(L, td, '/__setup/chart-review/source/VAC-aaaaaaaaaaaa/LFXX')
        c.eq((pdf[0], pdf[1]['content-type'], pdf[2], int(pdf[1]['content-length'])), (200, 'application/pdf', b'%PDF-1.4 invented original', len(b'%PDF-1.4 invented original')), 'a retained original: bytes, type and length as before', what='original')
        missing = _chart_review_ask(L, td, '/__setup/chart-review/nothing')
        stale = _chart_review_ask(L, td, '/__setup/chart-review/api/feedback/LFXX', 'POST', b'{"expectedRevision": "stale"}', {'X-VAC-Token': token, 'Content-Length': '29'})
        nope = _chart_review_ask(L, td, '/__setup/chart-review/api/feedback/LFXX', 'POST', b'{}', {'X-VAC-Token': 'wrong', 'Content-Length': '2'})
        c.eq(((missing[0], json.loads(missing[2])), (stale[0], json.loads(stale[2])), (nope[0], json.loads(nope[2]))),
             ((404, {'error': 'Page introuvable'}), (409, {'error': 'Visual review changed; reload before saving.'}), (403, {'error': 'Session invalide'})), 'a constant refusal keeps its status and its words (no exception text in them)', what='constant refusals')
        said = []
        body = json.dumps({'patch': {}, 'expectedRevision': None}).encode()
        with patch('vac_server.normalise_patch', return_value={'points': [], 'fields': []}):
            ok = _chart_review_ask(L, td, '/__setup/chart-review/api/corrections/LFXX', 'POST', body, {'X-VAC-Token': token, 'Content-Length': str(len(body))}, said)
        j = json.loads(ok[2])
        written = data / 'corrections' / 'LFXX.json'
        c.ok(ok[0] == 200 and written.is_file() and int(ok[1]['content-length']) == len(ok[2]), str(ok[:2]), 'the write that succeeds: 200, the file written under the review folder')
        c.eq((sorted(j), str(j.get('path')).replace('\\', '/'), j.get('savedPoints'), j.get('savedFields'), j.get('patch')), (['patch', 'path', 'revision', 'savedFields', 'savedPoints'], 'data/local/chart-review/corrections/LFXX.json', 0, 0, {'points': [], 'fields': []}),
             'its answer keeps its fields; the path is relative to the data folder', what='success')
        c.ok(str(Path(td).resolve()) not in ok[2].decode('utf-8') and Path(td).name not in ok[2].decode('utf-8'), ok[2].decode('utf-8')[:300], 'no path of the workstation in the success either')


def _chart_review_fake(L, td, status, header, body, ctype='application/json; charset=utf-8'):
    """The launcher's route with a vac_server that is a FAKE (declares `ctype`, writes `header` for the length, answers `status` and `body`): (status, headers, body) as the page receives them."""
    from unittest.mock import patch

    def mounted(request, data, mount):
        request.send_response(status)
        request.send_header('Content-Type', ctype)
        request.send_header(header, str(len(body)))
        request.end_headers()
        request.wfile.write(body)
    with patch.dict(sys.modules, {'vac_server': types.SimpleNamespace(mounted=mounted)}):
        return _chart_review_ask(L, td, '/__setup/chart-review/api/ad/LFXX', said=[])


@case('K2672', 'ALPHA 7 (the audit of 23 Dec 2026, point 7, remark of Sécurisation): an answer of the chart workbench that DECLARES JSON but is not readable (a 400 whose body is a text) is passed on as it is — the page receives an answer, the handler of the launcher raises nothing — and no answer is invented in its place',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation, 23 Dec 2026: `json.loads` of an unreadable body cut the connection; the raw answer goes through unchanged')
def k2574(c):
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    with tempfile.TemporaryDirectory() as td:
        for status in (400, 500):
            for body in (b'not json at all {', b'\xff\xfe\x00 bytes that are no UTF-8'):
                st, hd, got = _chart_review_fake(L, td, status, 'Content-Length', body)
                c.eq((st, got, hd.get('content-length')), (status, body, str(len(body))), 'the raw answer reaches the page unchanged (status, bytes, length)', what=f'unreadable {status} {body[:6]!r}')


@case('K2673', 'ALPHA 7 (the audit of 23 Dec 2026, point 7, remark of Sécurisation): the boundary of the chart workbench reads the headers of the answer without regard to case — a `content-length` or `content-type` in lower case still has its length rewritten when the 400 / 500 answer is replaced by its code, so the page never receives a length that is not the one of the body',
      'K', static=True, tags=('launcher',),
      rule='headers are case-insensitive (RFC 9110); vac_server writes `Content-Length` but the boundary must not depend on it')
def k2578(c):
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    with tempfile.TemporaryDirectory() as td:
        body = json.dumps({'error': 'invented-detail-4417 in C:\\somewhere'}).encode()
        for header, ctype in (('content-length', 'application/json'), ('CONTENT-LENGTH', 'Application/JSON; charset=utf-8')):
            st, hd, got = _chart_review_fake(L, td, 400, header, body, ctype)
            j = json.loads(got)
            c.eq((st, j, hd.get('content-length')), (400, {'error': L.FAULTS['invalid'], 'code': 'invalid'}, str(len(got))), 'the answer is replaced by its code and the length in the header is the one of the new body', what=header)


# ---- BUGS, audit of tools/launch.py of 23 Dec 2026 (items 4, 5, 8, 11, 13): the cases below drive the real handler with a fake request
def _caps_request(L, command, path, body=b'', *, lan=False, relay=False, length=None, forbid_read=False, cookie=None):
    """Drives the REAL do_GET / do_POST of the launcher (its gates, its limits, its route table) with a fake request object, no socket:
    returns (status, answer decoded from JSON or None). `lan`: the request comes from a paired device of the local network; `relay`: from a
    paired device of the pilots' relay; neither: the workstation itself. `forbid_read`: the body must not be read at all (a refusal on the announced length).
    `cookie`: the token of a device paired by the REAL device_access (the relay's cookie is sent and `paired` is not replaced)."""
    import io

    class NoRead:
        def read(self, n=-1):
            raise AssertionError('the body was read')

    class Fake(L.Setup):
        def __init__(self):
            self.command, self.path, self.port, self.close_connection = command, path, 8000, False
            self.client_address = ('192.168.1.20' if lan else '127.0.0.1', 50000)
            self.server = types.SimpleNamespace(lan=lan, relay=relay)
            host = 'relay.example.test' if relay else '192.168.1.10:8000' if lan else '127.0.0.1:8000'
            self.headers = {'Host': host, 'Sec-Fetch-Site': 'same-origin', 'X-SOG-Setup': '1', 'Origin': f'http://{host}',
                            'Content-Length': str(len(body) if length is None else length), **({'X-Forwarded-Proto': 'https'} if relay else {}), **({'Cookie': 'sog_relay=' + cookie} if cookie else {})}
            self.rfile, self.wfile, self.status = (NoRead() if forbid_read else io.BytesIO(body)), io.BytesIO(), None

        def send_response(self, code, message=None):
            self.status = code

        def send_header(self, key, value):
            pass

        def end_headers(self):
            pass
    f = Fake()
    kept = (L.device_access.paired, dict(L.LAN), L.RELAY.host)
    try:
        if not cookie:
            L.device_access.paired = lambda token, channel: {'id': 'dev1', 'trigram': 'ABC', 'name': 'Invented phone'}
        L.LAN['hosts'] = {'192.168.1.10:8000'}
        L.RELAY.host = 'relay.example.test' if relay else ''
        getattr(f, 'do_' + command)()
    except AssertionError as e:      # the body was read although it had to be refused on its announced length
        return str(e), None
    finally:
        L.device_access.paired = kept[0]
        L.LAN.clear()
        L.LAN.update(kept[1])
        L.RELAY.host = kept[2]
    raw = f.wfile.getvalue()
    try:
        return f.status, json.loads(raw.decode('utf-8')) if raw else None
    except ValueError:
        return f.status, raw[:80]


@case('K2555', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, item 4): the request body of a device of the pilots\' RELAY is capped like the local network\'s (16 MiB), not at the 512 MiB of the workstation — batch, net and sync read it in memory — refused on the announced length (413) without reading a byte; the workstation keeps its own ceiling',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation audit of 23 Dec 2026, item 4 (confirmed): « Le plafond du corps ne vaut 16 Mio que pour le réseau local. Un appareil du RELAIS a droit à 512 Mio sur batch, net et sync, lus en mémoire. Correctif : le même plafond que le réseau local pour le relais, hors la route d\'envoi en flux. »')
def k2555(c):
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    big = 100 * 1024 * 1024      # above the 16 MiB of the local network, under the 512 MiB of the workstation
    reached = []
    saved = (L.frame_batch, L.frame_net, L.data_sync.run, L.registry_bridge, L.DATA)
    try:
        L.frame_batch = lambda a: (reached.append('batch') or {'ok': True}, 200)
        L.frame_net = lambda a, **k: (reached.append('net') or 200, {}, b'{}')
        L.data_sync.run = lambda *a, **k: (reached.append('sync') or {'ok': True})
        L.registry_bridge = lambda: None
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            L.DATA = td
            relay = {p: _caps_request(L, 'POST', f'/__setup/{p}', b'{}', relay=True, length=big, forbid_read=True)[0] for p in ('batch', 'net', 'sync')}
            lan = {p: _caps_request(L, 'POST', f'/__setup/{p}', b'{}', lan=True, length=big, forbid_read=True)[0] for p in ('batch', 'net', 'sync')}
            c.eq((relay, lan), ({p: 413 for p in relay}, {p: 413 for p in lan}),
                 'a device of the relay and a device of the local network are both refused (413) on the announced length of 100 MiB, the body never read', what='413 on the announced length')
            c.eq(reached, [], 'no handler was reached by an oversize body', what='handler reached')
            small = {p: _caps_request(L, 'POST', f'/__setup/{p}', b'{}', relay=True)[0] for p in ('batch', 'net', 'sync')}
            c.eq(small, {'batch': 200, 'net': 200, 'sync': 200}, 'a small body from a relay device still reaches its route (batch, net, sync)', what='relay small body')
            reached.clear()
            own = _caps_request(L, 'POST', '/__setup/net', b'{}', length=big)[0]
            c.eq((own, reached), (200, ['net']), 'the workstation itself keeps its own ceiling (512 MiB): 100 MiB is not refused for it', what='workstation')
    finally:
        L.frame_batch, L.frame_net, L.data_sync.run, L.registry_bridge, L.DATA = saved


@case('K2556', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, item 5): GET /__setup/lnmperf-folder and /__setup/lnmperf, open to a paired device of the local network, no longer say the absolute folder of the workstation (it holds the name of the Windows account) nor the folders found on it — the folder is cleaned (« data », « ~ »), the suggestions are empty; the workstation itself still reads both whole',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation audit of 23 Dec 2026, item 5: « GET /__setup/lnmperf-folder et /__setup/lnmperf (public=\'lan\') rendent à un appareil appairé des chemins absolus du poste (compte Windows). Correctif : restreindre au poste, ou nettoyer. » The callers (frame/aerodb/lnmperf.js: the passage reads `folder` as a key and shows it, the card offers the suggestions to the workstation that can write the setting) need the routes on a paired device: cleaned, not restricted.')
def k2556(c):
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    saved = (L.DATA, L.LNMPERF_STATE, L.nosim_dirs.home)
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            root = Path(td)
            home = root / 'home'
            (home / 'Documents' / 'Little Navmap Files').mkdir(parents=True)
            folder = root / 'sheets'
            folder.mkdir()
            (folder / 'invented.lnmperf').write_text('<x/>', encoding='utf-8')
            L.DATA, L.LNMPERF_STATE, L.nosim_dirs.home = str(root), str(root / '.lnmperf.json'), lambda: str(home)      # the fixture folder is under the data folder: « data » is what the cleaning says for it
            (root / '.lnmperf.json').write_text(json.dumps({'folder': str(folder)}), encoding='utf-8')
            got = {who: {r: _caps_request(L, 'GET', f'/__setup/{r}', **{who: True} if who else {}) for r in ('lnmperf-folder', 'lnmperf')} for who in ('', 'lan')}
            own, dev = got[''], got['lan']
            c.eq((own['lnmperf-folder'][0], own['lnmperf'][0], dev['lnmperf-folder'][0], dev['lnmperf'][0]), (200, 200, 200, 200),
                 'both routes answer the workstation and the paired device (a paired phone reads the sheets: the routes stay open to it)', what='statuses')
            c.eq((own['lnmperf-folder'][1]['folder'], own['lnmperf'][1]['folder'], own['lnmperf-folder'][1]['suggestions']),
                 (str(folder), str(folder), [str(home / 'Documents' / 'Little Navmap Files')]), 'the workstation itself reads the folder and the suggestions whole', what='workstation')
            shown = json.dumps(dev, ensure_ascii=False)
            c.ok(str(root) not in shown and td not in shown and str(root).replace('\\', '\\\\') not in shown, shown[:300], 'no absolute path of the workstation in what a paired device reads')
            c.eq((dev['lnmperf-folder'][1]['suggestions'], dev['lnmperf-folder'][1]['exists'], dev['lnmperf'][1]['files'][0]['name']), ([], True, 'invented.lnmperf'),
                 'the folders found on the workstation are not offered to a device (it cannot set the folder: PUT is refused to it); the rest of the answer is the same', what='rest of the answer')
            c.ok(dev['lnmperf-folder'][1]['folder'] != '' and dev['lnmperf-folder'][1]['folder'] == dev['lnmperf'][1]['folder'],
                 (dev['lnmperf-folder'][1]['folder'], dev['lnmperf'][1]['folder']), 'the cleaned folder is not empty and is the same in both answers (the reader of the sheets keeps it as a key)')
            c.eq(_caps_request(L, 'PUT', '/__setup/lnmperf-folder', json.dumps({'folder': str(folder)}).encode(), lan=True)[0], 403, 'a device still cannot set the folder', what='PUT refused')
    finally:
        L.DATA, L.LNMPERF_STATE, L.nosim_dirs.home = saved


@case('K2557', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, items 8 and 13): every GET of /__setup/ goes through the gates of the local network and of the relay (they do not call `_allowed()` themselves: personal, xplane, ivao/oauth) — a paired device of either channel reads neither the saved folder of X-Plane (it holds the account name) nor the personal-use tick; and GET status says no host name and no Little Navmap base to the relay',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation audit of 23 Dec 2026, items 13 (« xplane rend le chemin du poste à un appareil appairé ») and 8 (« GET /__setup/status donne lnm et le nom d\'hôte au relais »), rechecked by the real do_GET: the first is refused by the gates (the route is `poste`), the second is real for the relay (its server is not the local network\'s: `lan` is false there)')
def k2557(c):
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    secret = r'C:\Users\bob\X-Plane 12'
    saved = (L.xplane_net.status, L.xplane_net.config_read, L.personal_use.certified, L.lnm_db_kinds)
    try:
        L.xplane_net.status = lambda data, tick: {'configured': True, 'state': 'ok', 'cycle': None, 'zones': None, 'built': None}
        L.xplane_net.config_read = lambda data: secret
        L.personal_use.certified = lambda data: True
        L.lnm_db_kinds = lambda: ['navigraph', 'userdata']
        own = _caps_request(L, 'GET', '/__setup/xplane')
        c.eq((own[0], own[1].get('path')), (200, secret), 'the workstation itself reads the saved folder of X-Plane (the field of Données shows it)', what='workstation')
        for who in ('lan', 'relay'):
            for route in ('xplane', 'personal'):
                st, out = _caps_request(L, 'GET', f'/__setup/{route}', **{who: True})
                c.ok(st == 403 and 'bob' not in json.dumps(out), (who, route, st, out), f'a paired device of the {who} is refused on GET {route}, and the answer holds no path')
            st, out = _caps_request(L, 'GET', '/__setup/ivao/oauth', **{who: True})
            c.eq((st, sorted(out)), (200, ['app', 'relay']), f'GET ivao/oauth answers the {who} device with its two booleans and nothing else', what='ivao oauth')
        # item 8: the status a paired device reads
        poste, lan, relay = (_caps_request(L, 'GET', '/__setup/status', **kw)[1] for kw in ({}, {'lan': True}, {'relay': True}))
        c.eq((poste['lnm'], lan['lnm'], relay['lnm']), (['navigraph', 'userdata'], [], []), 'the Little Navmap bases are the workstation\'s: neither the local network nor the relay reads them', what='lnm')
        c.eq((relay['host'], poste['host'] != '', lan['host'] == poste['host']), ('', True, True),
             'the name of the workstation does not go to the relay (the page falls back to the host it reached); the workstation and the local network (whose pairing page says it) keep it', what='host name')
    finally:
        L.xplane_net.status, L.xplane_net.config_read, L.personal_use.certified, L.lnm_db_kinds = saved


@case('K2558', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, item 11): a URL that http.client refuses (a space in the path) on POST /__setup/net no longer raises out of the handler (a dropped connection and a trace on the console) — it is answered 502 like any call that does not go through',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation audit of 23 Dec 2026, item 11 (rechecked): `http.client.InvalidURL` is neither an OSError nor a ValueError, `frame_net` caught neither')
def k2558(c):
    import http.client
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    bad = 'https://api.vatsim.net/v2/a b'

    class Opener:      # no network: it does what the opener does with this request before it connects, http.client's own check of the path
        def open(self, req, timeout=None):
            http.client.HTTPConnection('example.invalid').putrequest(req.get_method(), req.selector)
            raise AssertionError('http.client accepted the path')
    try:
        http.client.HTTPConnection('example.invalid').putrequest('GET', '/v2/a b')
        refused = False
    except http.client.InvalidURL:
        refused = True
    c.ok(refused, '', 'http.client refuses a path with a space by InvalidURL, before any connection (the premise of the audit)')
    kept = L.NET_OPENER
    got = {}
    try:
        L.NET_OPENER = Opener()
        for who in ({}, {'relay': True}):
            name = next(iter(who), 'poste')
            try:
                got[name] = _caps_request(L, 'POST', '/__setup/net', json.dumps({'url': bad}).encode(), **who)[0]
            except Exception as e:      # an exception out of the handler: what the audit says
                got[name] = e.__class__.__name__
    finally:
        L.NET_OPENER = kept
    c.eq(got, {'poste': 502, 'relay': 502}, 'the call is answered 502 (a call that does not go through), on both channels, and nothing leaves the handler', what='invalid url')


@case('K2559', 'Security audit of device_access.py (BUGS, with the written agreement of Sécurisation, 23 Dec 2026, item 9): a pairing code made of Unicode digits (Arabic-Indic « ١٢٣٤٥٦٧٨ ») is counted as a wrong code and raises nothing — `\\d` matched it and hmac.compare_digest refuses a non-ASCII str (a TypeError out of the pairing); the right code of eight ASCII digits is still accepted',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation audit of 23 Dec 2026, item 9, and its written agreement for the fix: `re.fullmatch(r\'[0-9]{8}\', c)` and `c.isascii()` before hmac.compare_digest; any code that does not conform is counted as a failure, answer \'wrong\' (the code says \'bad\')')
def k2559(c):
    sys.path.insert(0, str(c.root / 'tools'))
    D = importlib.import_module('device_access')
    saved = (D.state, D.devices, D._save)
    try:
        D.state = {'codes': {}, 'fails': {}, 'wrong': {ch: [] for ch in D.CHANNELS}, 'closed': {ch: False for ch in D.CHANNELS}}
        D.devices, D._save = (lambda: []), (lambda rows: None)      # nothing is written: no list of devices
        code = D.new_code('ABC', ('lan',))
        try:
            res = D.attempt('192.168.1.20', '\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668', 'Invented', 'lan')
        except TypeError as e:
            res = ('TypeError', str(e)[:60])
        c.eq((res[0], len(D.state['wrong']['lan']), D.state['fails'].get('192.168.1.20', (0,))[0]), ('bad', 1, 1),
             'Arabic-Indic digits: a refusal counted once (the hour and the address), no exception', what='unicode digits')
        ok = D.attempt('192.168.1.21', code, 'Invented', 'lan')
        c.eq((ok[0], ok[2]), ('ok', 'ABC'), 'the right code of eight ASCII digits is still accepted', what='right code')
    finally:
        D.state, D.devices, D._save = saved


def _obj_posts_missing(src):
    """The POST paths whose handler parses the body with json.loads and then uses the result (`.get`, `[…]`, `in`, or passed to a call) without `isinstance(<it>, dict)` and that are not declared `obj=True`
    in their @route: a route added tomorrow that forgets it is named here. Read from the source by `ast` (the decorators included), so a copy of it can be tested."""
    import ast
    cls = next(n for n in ast.parse(src).body if isinstance(n, ast.ClassDef) and n.name == 'Setup')
    declared, found = set(), {}
    for fn in (n for n in cls.body if isinstance(n, ast.FunctionDef)):
        paths = []
        for d in fn.decorator_list:
            if isinstance(d, ast.Call) and getattr(d.func, 'id', '') == 'route' and d.args and getattr(d.args[0], 'value', '') == 'POST':
                paths += [a.value for a in d.args[1:] if isinstance(a, ast.Constant)]
                if any(k.arg == 'obj' and getattr(k.value, 'value', False) is True for k in d.keywords):
                    declared.update(paths)
        parsed = {t.id for n in ast.walk(fn) if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call) and ast.unparse(n.value.func) == 'json.loads'
                  for t in n.targets if isinstance(t, ast.Name)}
        for name in parsed:
            nodes = list(ast.walk(fn))
            used = any((isinstance(n, ast.Call) and any(getattr(x, 'id', '') == name for x in n.args)) or (isinstance(n, ast.Attribute) and n.attr == 'get' and getattr(n.value, 'id', '') == name) or (isinstance(n, ast.Subscript) and getattr(n.value, 'id', '') == name)
                       or (isinstance(n, ast.Compare) and any(isinstance(o, ast.In) for o in n.ops) and any(getattr(x, 'id', '') == name for x in n.comparators)) for n in nodes)
            checked = any(isinstance(n, ast.Call) and getattr(n.func, 'id', '') == 'isinstance' and len(n.args) == 2 and getattr(n.args[0], 'id', '') == name
                          and getattr(n.args[1], 'id', '') == 'dict' for n in nodes)
            if used and not checked:
                found[fn.name] = paths
    return sorted(p for ps in found.values() for p in ps if p not in declared), found


OBJECT_POSTS = ('adopt', 'aero-fetch', 'aircraft-db', 'aircraft-publish', 'clone', 'defa-site', 'lan', 'relax', 'secrets', 'site-allow', 'site-remove', 'sync-remote', 'vfr-import')
OBJECT_POSTS_HANDED_ON = ('carry', 'stop')      # declared `obj=True` too, but the scan of the guard does not find their handler: `carry` hands the body to tools/data_carry.answer, which tests it (SOG-0978); `stop` does not read it at all, the route only refuses a body that is not an object (26 Dec 2026)


@case('K2580', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, item 12): a JSON body that is not an object (`[]`, `null`, `1`, `"x"`) on the 14 routes of the workstation that read an object is refused 400 `{ ok: false, code: \'invalid\', message }` by do_POST — no exception out of the handler, nothing executed, the tree of files unchanged',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation audit of 23 Dec 2026, item 12, rechecked: `[]` gave an AttributeError on 13 paths of the workstation (adopt, aero-fetch, aircraft-db, aircraft-publish, clone, defa-site, lan, relax, secrets, site-allow, site-remove, sync-remote, vfr-import); the ergonomist put it before the tag: a body that is not an object is refused (400, code `invalid`), never turned into `{}` in silence')
def k2578(c):
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    saved = L.DATA
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            L.DATA = td
            before = sorted(str(p.relative_to(td)) for p in Path(td).rglob('*'))
            got = {}
            for name in OBJECT_POSTS + OBJECT_POSTS_HANDED_ON:
                for body in (b'[]', b'null', b'1', b'"x"', b'[' * (40 if name == 'stop' else 60000)):      # the last: nested so deep that json.loads raises RecursionError
                    try:
                        st, out = _caps_request(L, 'POST', f'/__setup/{name}', body)
                    except Exception as e:      # an exception out of the handler: the defect of the audit
                        st, out = e.__class__.__name__, None
                    if (st, out) != (400, {'ok': False, 'code': 'invalid', 'message': L.FAULTS['invalid']}):
                        got[f'{name} {body.decode()[:6]}'] = (st, out)
            c.eq(got, {}, 'every body that is not an object is refused 400 with the code `invalid` and the constant sentence, on the 14 routes', what='refused')
            c.eq(sorted(str(p.relative_to(td)) for p in Path(td).rglob('*')), before, 'nothing was written: the tree of files is the same', what='tree')
        # the rest is as it was: an object and an empty body still reach the handler; a text that is not JSON no longer does (K2800: an illegible body is refused too, never read as `{}`)
        reached = []
        kept = (L.relax_set, L.site_remove, L.secrets_save)
        try:
            L.relax_set = lambda on: (reached.append(('relax', on)) or {'ok': True})
            L.site_remove = lambda url: (reached.append(('site-remove', url)) or {'ok': True})
            L.secrets_save = lambda a: (reached.append(('secrets', sorted(a))) or {'ok': True})
            got = [_caps_request(L, 'POST', '/__setup/relax', b'{"on": true}')[0], _caps_request(L, 'POST', '/__setup/relax', b'')[0],
                   _caps_request(L, 'POST', '/__setup/site-remove', b'{"url": "https://example.org/"}')[0], _caps_request(L, 'POST', '/__setup/site-remove', b'not json')[0],
                   _caps_request(L, 'POST', '/__setup/secrets', b'{"scope": "app"}')[0]]
        finally:
            L.relax_set, L.site_remove, L.secrets_save = kept
        c.eq((got, reached), ([200, 200, 200, 400, 200], [('relax', True), ('relax', False), ('site-remove', 'https://example.org/'), ('secrets', ['scope'])]),
             'an object and an empty body reach their handlers exactly as before; a text that is not JSON is refused 400 and reaches none', what='unchanged')
        # the guard: a handler of a POST route that parses the body and uses it as an object without testing it (`isinstance(a, dict)`) is declared `obj=True` — a route added tomorrow that forgets it is named here
        src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
        missing, found = _obj_posts_missing(src)
        c.eq(missing, [], 'every POST handler that reads its JSON body as an object without testing it is declared `obj=True` in its @route', what='routes without obj')
        c.eq(sorted(p.rsplit('/', 1)[1] for ps in found.values() for p in ps), sorted(OBJECT_POSTS),
             'the handlers the guard finds are the 13 paths of the audit (the others test `isinstance(a, dict)` themselves)', what='handlers found')
        c.eq(sorted(L.ROUTE_OBJ), sorted('/__setup/' + n for n in OBJECT_POSTS + OBJECT_POSTS_HANDED_ON + ('sync', 'gitlab/admin')), 'the table of the launcher holds exactly those paths, /__setup/sync and /__setup/gitlab/admin (they test `isinstance(a, dict)` themselves; K2800 declares them `obj=True`: the trigram rule of the synchronisation, no body read as `{}`)', what='ROUTE_OBJ')
        c.eq(_obj_posts_missing(src.replace("'/__setup/relax', public='poste', obj=True", "'/__setup/relax', public='poste'"))[0], ['/__setup/relax'],
             'a copy of the source without `obj=True` on a path: the guard goes red and names the path', what='red copy')
    finally:
        L.DATA = saved


@case('K2581', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, remark of Sécurisation on item 11): a relayed host that leads to a non-public address (NotPublic) is answered 403 with the code `denied` and the constant sentence on both paths of frame_net — the address (an address of the network of the workstation) goes to the console only, cleaned',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation, 23 Dec 2026: the URLError branch of frame_net gave `str(e.reason)` raw, the next one `_clean(e)`; the text of a NotPublic can carry an address or a path of the workstation: the page gets the closed code, the console the cleaned text')
def k2579(c):
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    leak = r'adresse non publique : 192.168.7.7 C:\Users\bob\x'
    said = []

    class Opener:
        def __init__(self, wrapped):
            self.wrapped = wrapped

        def open(self, req, timeout=None):
            raise (urllib.error.URLError(L.NotPublic(leak)) if self.wrapped else L.NotPublic(leak))
    kept = (L.NET_OPENER, L.say)
    got = {}
    try:
        L.say = lambda m='': said.append(m)
        for wrapped in (True, False):
            L.NET_OPENER = Opener(wrapped)
            for who in ({}, {'relay': True}):
                got[f"{'urlerror' if wrapped else 'direct'} {next(iter(who), 'poste')}"] = _caps_request(L, 'POST', '/__setup/net', json.dumps({'url': 'https://api.vatsim.net/v2/x'}).encode(), **who)
    finally:
        L.NET_OPENER, L.say = kept
    shown = json.dumps(got, ensure_ascii=False)
    c.ok('192.168' not in shown and 'bob' not in shown and 'Users' not in shown, shown[:300], 'no address and no path of the workstation in the answers')
    c.eq({k: (v[0], (v[1] or {}).get('code'), (v[1] or {}).get('error')) for k, v in got.items()}, {k: (403, 'denied', L.FAULTS['denied']) for k in got},
         'every answer is 403 with the code `denied` and the constant sentence', what='closed code')
    c.ok(len(said) == 4 and all('192.168.7.7' in m and 'bob' not in m for m in said), said, 'the console says the address, the account of the workstation cleaned out')


UNC_FORMS = ['\\\\h\\s', '//h/s', '\\\\?\\UNC\\h\\s', '\\\\.\\pipe\\x', '\\\\?\\C:\\x', '/\\h/s', '\\/h\\s']      # a UNC path, its device prefixes, and the mixed-slash forms that Windows reads as UNC too


class _UncTrap:
    """Counts every call that would TOUCH a UNC path (a stat, an open, a listing, a real path: each one opens an outgoing SMB session on Windows, so the NTLM hash leaves the workstation): the call is recorded, then fails like a host that does not answer. No network is ever used."""

    NAMES = (('os.path', 'isdir'), ('os.path', 'isfile'), ('os.path', 'exists'), ('os.path', 'islink'), ('os.path', 'realpath'), ('os.path', 'getsize'), ('os', 'stat'), ('os', 'lstat'), ('os', 'listdir'), ('os', 'scandir'), ('os', 'makedirs'), ('builtins', 'open'))

    def __init__(self):
        self.calls, self.saved = [], []

    @staticmethod
    def _unc(a):
        s = os.fspath(a) if isinstance(a, (str, bytes, os.PathLike)) else ''
        s = s.decode('utf-8', 'replace') if isinstance(s, bytes) else s
        return s.replace('\\', '/').startswith('//')

    def __enter__(self):
        import builtins
        for mod, name in self.NAMES:
            m = {'os.path': os.path, 'os': os, 'builtins': builtins}[mod]
            real = getattr(m, name)
            self.saved.append((m, name, real))

            def wrap(*a, _real=real, _name=name, **k):
                if a and self._unc(a[0]):
                    self.calls.append(_name)
                    if _name in ('isdir', 'isfile', 'exists', 'islink'):
                        return False      # what the real test answers for a host that does not answer
                    if _name == 'realpath':
                        return a[0]      # a real path that cannot be resolved comes back as it was given
                    raise OSError('simulated: the host does not answer')
                return _real(*a, **k)
            setattr(m, name, wrap)
        return self

    def __exit__(self, *e):
        for m, name, real in reversed(self.saved):
            setattr(m, name, real)


@case('K2565', 'Securisation audit of launch.py (23 Dec 2026, no. 15): the own Output folder kept in data/local/xp_output.json is read back through the SAME refusal of the shape of a path as the X-Plane folder (a UNC path, \\\\?\\ and \\\\.\\ prefixes, a relative path, « .. », a control character): a value of that shape is never tested with isdir (a UNC test opens an outgoing SMB session and gives the NTLM hash away), the answer is « not set »; a local folder is read as before',
      'K', static=True, tags=('launcher',),
      rule='Securisation 23 Dec 2026: « un chemin UNC choisi par une page ouvre une session SMB sortante » ; BUGS: one function (xplane_net.path_shape) serves every place that takes a folder from a page or from a setting')
def k2565(c):
    sys.path.insert(0, str(c.root / 'tools'))
    XN = importlib.import_module('xplane_net')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        td = os.path.realpath(td)
        data, good = os.path.join(td, 'data'), os.path.join(td, 'Sim', 'Output')
        os.makedirs(os.path.join(data, 'local'))
        os.makedirs(good)

        def keep(name, folder):
            with open(os.path.join(data, 'local', name), 'w', encoding='utf-8') as f:
                json.dump({'folder': folder}, f)
        bad = UNC_FORMS + ['Sim/Output', 'Sim\\Output', os.path.join(td, 'a', '..', 'Sim'), good + '\x07']
        got = {}
        keep('xp_output.json', good)
        got['local'] = XN.own_output(data)
        for form in bad:
            keep('xp_output.json', form)
            with _UncTrap() as t:
                got[form] = (XN.own_output(data), t.calls)
        c.eq({k: v for k, v in got.items() if k != 'local'}, {f: ('', []) for f in bad},
             'a setting of the shape of a UNC path (or relative, with « .. », with a control character) is « not set » and nothing is tested on it: no isdir, no stat, no open', what='setting read back')
        c.eq(got['local'], good, 'a local folder, kept by the setting, is read as before', what='local folder')
        XN.config_write(data, os.path.join(td, 'Sim'))      # the X-Plane folder is the local one; only its own-Output setting is of the bad shape
        keep('xp_output.json', UNC_FORMS[0])
        with _UncTrap() as t:
            st = XN.status(data)
        c.eq((t.calls, st.get('state'), st.get('output')), ([], 'ok', 'found'), 'the status of the X-Plane folder, with an own-Output setting of that shape: nothing touched, the Output of the X-Plane folder is the one found', what='status')


@case('K2568', 'Securisation audit of launch.py (23 Dec 2026, no. 15): the X-Plane folder (xplane_net.set_path, check_folder, status) keeps refusing a UNC path, the \\\\?\\ and \\\\.\\ prefixes and the mixed-slash forms BEFORE any test on them (nothing is written, no isdir / stat / open), and a local folder is still accepted: the same shape function serves the three places that take a folder from a page',
      'K', static=True, tags=('launcher',),
      rule='Securisation 23 Dec 2026: « un chemin UNC choisi par une page ouvre une session SMB sortante » ; BUGS: xplane_net.path_shape is the one function')
def k2568(c):
    sys.path.insert(0, str(c.root / 'tools'))
    XN = importlib.import_module('xplane_net')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        td = os.path.realpath(td)
        data, good = os.path.join(td, 'data'), os.path.join(td, 'Sim')
        os.makedirs(os.path.join(data, 'local'))
        os.makedirs(os.path.join(good, 'Output'))
        got = {}
        for form in UNC_FORMS:
            with _UncTrap() as t:
                got[form] = (XN.set_path(data, form), XN.check_folder(form), XN.path_shape(form) != '', t.calls, os.path.exists(XN.config_path(data)))
        c.eq(got, {f: ((400, {'ok': False, 'reason': 'refused'}), (False, got[f][1][1]), True, [], False) for f in UNC_FORMS}, 'a UNC form is refused by set_path and check_folder, nothing is tested on it, nothing is written', what='refused')
        c.ok(all(got[f][1][1] in ('unc', 'relative') for f in UNC_FORMS), str({f: got[f][1][1] for f in UNC_FORMS}), 'the reason is `unc` (or `relative` for a mixed-slash form on a system that reads it so), never a test on the disk')
        c.eq((XN.set_path(data, good)[0], XN.path_shape(good), XN.path_problem(good)), (200, '', ''), 'a local folder is accepted as before', what='accepted')
@case('K2566', 'Securisation audit of launch.py (23 Dec 2026, no. 15): the folder that a page chooses for the Fuel Phase Monitor journals or the landing files (stats/output and stats/landings, action `set`) is refused BEFORE any test on it when it is a UNC path, takes a \\\\?\\ or \\\\.\\ prefix, is relative, has « .. » or a control character (answer `refused`, nothing written, no isdir / stat / open on it: a UNC test opens an outgoing SMB session); a local folder is accepted as before',
      'K', static=True, tags=('launcher',),
      rule='Securisation 23 Dec 2026: « un chemin UNC choisi par une page ouvre une session SMB sortante » ; BUGS: regen/stats._set_folder asks xplane_net.path_shape, the same function as the X-Plane folder')
def k2566(c):
    sys.path.insert(0, str(c.root / 'tools'))
    S = importlib.import_module('regen.stats')
    RJ = importlib.import_module('regen_jobs')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        td = os.path.realpath(td)
        data, good = os.path.join(td, 'data'), os.path.join(td, 'Sim', 'Output')
        os.makedirs(data)
        os.makedirs(good)
        ctx = {'data': data, 'secrets': td}
        job = RJ.Job('stats', 'output', {}, author='TST')
        bad = UNC_FORMS + ['Sim/Output', 'Sim\\Output', os.path.join(td, 'a', '..', 'Sim'), good + '\x07']
        got = {}
        for verb, fn, setting in (('output', S.output, 'xp_output.json'), ('landings', S.landings, 'landings_folder.json')):
            for form in bad:
                with _UncTrap() as t:
                    r = fn(job, {'action': 'set', 'folder': form}, ctx)
                got[verb, form] = (r.get('reason'), t.calls, os.path.exists(os.path.join(data, 'local', setting)))
        c.eq(got, {(v, f): ('refused', [], False) for v in ('output', 'landings') for f in bad},
             'a folder of that shape is refused (`refused`), nothing is tested on it, nothing is written', what='refused')
        os.makedirs(os.path.join(data, 'local'), exist_ok=True)
        keep = lambda form: Path(data, 'local', 'landings_folder.json').write_text(json.dumps({'folder': form}), encoding='utf-8')
        seen = {}
        for form in bad:
            keep(form)
            with _UncTrap() as t:
                seen[form] = (S._landings_own(data), t.calls)
        c.eq(seen, {f: ('', []) for f in bad}, 'a landing-files folder kept by the setting, of that shape, is read as « not set », nothing is tested on it', what='setting read back')
        r = (S.output(job, {'action': 'set', 'folder': good}, ctx), S.landings(job, {'action': 'set', 'folder': good}, ctx))
        c.eq([x.get('ok') for x in r] + [os.path.isfile(os.path.join(data, 'local', n)) for n in ('xp_output.json', 'landings_folder.json')], [True, True, True, True], 'a local folder is accepted and kept, as before', what='accepted')


@case('K2567', 'Securisation audit of launch.py (23 Dec 2026, no. 15): PUT /__setup/lnmperf-folder refuses, before any test on it, a folder that is a UNC path, takes a \\\\?\\ or \\\\.\\ prefix, is relative, has « .. » or a control character (400, error `absent`, tools/.lnmperf.json untouched, no isdir / stat / open / real path on it: each opens an outgoing SMB session); GET and lnmperf_folder() read a kept folder of that shape as « not set », still without touching it; a local folder is accepted as before',
      'K', static=True, tags=('launcher',),
      rule='Securisation 23 Dec 2026: « PUT lnmperf-folder accepte un chemin UNC (authentification SMB sortante) » ; BUGS: the handler asks xplane_net.path_shape, the same function as the X-Plane folder')
def k2567(c):
    import types
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    N = importlib.import_module('nosim_dirs')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        td = os.path.realpath(td)
        state, good = os.path.join(td, 'lnmperf.json'), os.path.join(td, 'Documents', 'Little Navmap Files')
        os.makedirs(good)
        old = (L.LNMPERF_STATE, L.DATA, N._on)
        L.LNMPERF_STATE, L.DATA, N._on = state, os.path.join(td, 'data'), False
        try:
            def ask(method, folder=None):
                me = types.SimpleNamespace(_allowed=lambda: True, _lan=lambda: False, path='/__setup/lnmperf-folder', command=method, _json=lambda d, code=200: (code, d))
                return L.Setup._lnmperf(me, json.dumps({'folder': folder}).encode('utf-8') if method == 'PUT' else b'')
            kept = {'folder': good}
            Path(state).write_text(json.dumps(kept), encoding='utf-8')
            bad = UNC_FORMS + ['Little Navmap Files', 'Documents\\Little Navmap Files', os.path.join(td, 'a', '..', 'Documents'), good + '\x07']
            got = {}
            for form in bad:
                with _UncTrap() as t:
                    code, d = ask('PUT', form)
                got['PUT', form] = (code, d.get('error'), t.calls, json.loads(Path(state).read_text(encoding='utf-8')) == kept)
            c.eq(got, {('PUT', f): (400, 'absent', [], True) for f in bad}, 'a folder of that shape is refused (400, `absent`), nothing is tested on it, the setting is intact', what='PUT refused')
            seen = {}
            for form in bad:
                Path(state).write_text(json.dumps({'folder': form}), encoding='utf-8')
                with _UncTrap() as t:
                    code, d = ask('GET')
                    seen[form] = (code, d.get('folder'), d.get('exists'), L.lnmperf_folder(), t.calls)
            c.eq(seen, {f: (200, '', False, '', []) for f in bad}, 'a kept folder of that shape is read as « not set » (GET and lnmperf_folder), without touching it', what='kept setting')
            Path(state).write_text(json.dumps(kept), encoding='utf-8')
            other = os.path.join(td, 'Documents')
            code, d = ask('PUT', other)
            c.eq((code, d.get('ok'), json.loads(Path(state).read_text(encoding='utf-8'))), (200, True, {'folder': other}), 'a local folder is accepted and kept, as before', what='PUT accepted')
        finally:
            L.LNMPERF_STATE, L.DATA, N._on = old




@case('K2569', 'Securisation audit of launch.py (23 Dec 2026, no. 15): nosim_dirs.allowed (a folder set by hand under --no-sim) asks the form of the path BEFORE resolving it: a UNC path, a \\\\?\\ or \\\\.\\ prefix, a relative path, « .. » or a control character is not allowed and is never resolved (realpath on a UNC path opens an outgoing SMB session); a folder under the fake profile is allowed as before, one outside it is not, and outside --no-sim everything is allowed',
      'K', static=True, tags=('launcher',),
      rule='Securisation 23 Dec 2026: agreement of the owner of tools/nosim_dirs.py; BUGS: allowed() asks xplane_net.path_shape before realpath')
def k2569(c):
    sys.path.insert(0, str(c.root / 'tools'))
    N = importlib.import_module('nosim_dirs')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        td = os.path.realpath(td)
        profile, inside, outside = os.path.join(td, 'profile'), os.path.join(td, 'profile', 'Documents'), os.path.join(td, 'elsewhere')
        os.makedirs(inside)
        os.makedirs(outside)
        old = (N._on, N._profile)
        try:
            N._on, N._profile = True, profile
            bad = UNC_FORMS + ['Documents', os.path.join(profile, 'a', '..', 'Documents'), inside + '\x07']
            got = {}
            for form in bad:
                with _UncTrap() as t:
                    got[form] = (N.allowed(form), t.calls)
            c.eq(got, {f: (False, []) for f in bad}, 'a path of a refused form is not allowed under --no-sim and is never resolved (no realpath on it)', what='refused')
            c.eq((N.allowed(inside), N.allowed(profile), N.allowed(outside), N.allowed('')), (True, True, False, False), 'a folder under the fake profile is allowed as before, one outside it and the empty path are not', what='local')
            N._on = False
            c.eq(N.allowed(UNC_FORMS[0]), True, 'outside --no-sim nothing changes: allowed answers true without any test', what='not under --no-sim')
        finally:
            N._on, N._profile = old


# ---- K2585-K2589 : la version montrée est celle de la suite (config/repository_tree › release.version) + le SHA court, jamais un nom d'étiquette
_VER_TAG = 'backup/v3-avant-refactoring-2026-12-22'
_VER_CFG = 'window.REPOSITORY_TREE = {\n  release:{date:"2026-01-01",version:"9.9.9-test",id:"XPS-9.9.9-test"},\n};\n'


def _ver_fixture(tmp, config=_VER_CFG):
    """Un dépôt git jetable (un commit, une étiquette de sauvegarde posée dessus, config/repository_tree si config) ; rend (dossier, sha court)."""
    D = importlib.import_module('data_sync')
    root = os.path.join(tmp, 'suite')
    os.makedirs(os.path.join(root, 'config'))
    if config is not None:
        Path(root, 'config', 'repository_tree').write_text(config, encoding='utf-8', newline='')
    Path(root, 'f.txt').write_text('un', encoding='utf-8')

    def g(*a):
        r = subprocess.run(D.git_cmd('-C', root, '-c', 'user.name=essai', '-c', 'user.email=essai@example.invalid', *a), capture_output=True, text=True,
                           encoding='utf-8', errors='replace', env=D.git_env())
        return r.returncode, r.stdout.strip()
    g('init', '-q')
    g('add', '-A')
    g('commit', '-qm', 'un')
    g('tag', _VER_TAG)
    return root, g('rev-parse', '--short=7', 'HEAD')[1]


def _ver_tools(c):
    tools = str(c.root / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    return importlib.import_module('suite_update'), importlib.import_module('launch'), importlib.import_module('data_sync')


@case('K2585', 'BUGS (23 Dec 2026, a screen said « SOG backup/v3-avant-refactoring-…-g8e5d2fdbc6 »): suite_update.current(root)[\'version\'] is the release version of config/repository_tree followed by « + » and the short SHA of HEAD — never `git describe`, never the name of a tag or of a branch',
      'K', static=True, tags=('launcher',),
      rule='BUGS 23 Dec 2026: the version shown is the suite\'s (config/repository_tree › release.version) + the 7-sign SHA; a backup tag laid on the commit is not a version')
def k2585(c):
    SU, L, D = _ver_tools(c)
    if not D.git_exe():
        raise Skip('no git here')
    with tempfile.TemporaryDirectory(prefix='sog-ver-') as tmp:
        root, sha = _ver_fixture(tmp)
        v = SU.current(root)['version']
        c.ok(_VER_TAG not in v and 'backup' not in v and '-g' not in v, v, 'no tag name, no git describe in the version')
        c.eq(v, f'9.9.9-test+{sha}', 'the release version of the configuration, « + », the short SHA', what='version')


@case('K2586', 'BUGS (23 Dec 2026): the launcher\'s status (launch.suite_version(), served in /__setup/status) carries the same value — « 9.9.9-test+<sha7> » on a checkout with a backup tag, with the commit date beside it',
      'K', static=True, tags=('launcher',),
      rule='BUGS 23 Dec 2026: one value, written once (suite_update.current), read by the status')
def k2586(c):
    SU, L, D = _ver_tools(c)
    if not D.git_exe():
        raise Skip('no git here')
    saved = (L.ROOT, dict(L._suite_version))
    with tempfile.TemporaryDirectory(prefix='sog-ver-') as tmp:
        root, sha = _ver_fixture(tmp)
        try:
            L.ROOT = root
            L._suite_version.update(at=0.0, v=None)
            v = L.suite_version()
        finally:
            L.ROOT = saved[0]
            L._suite_version.update(saved[1])
    c.eq(v and v['version'], f'9.9.9-test+{sha}', 'the status version: the suite\'s, + the short SHA, not the name of the tag', what='status version')
    c.ok(v and _VER_TAG not in json.dumps(v) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', v['date']), str(v), 'no tag name anywhere in the answer; the date of the commit stays')


@case('K2587', 'BUGS (23 Dec 2026): a checkout whose configuration cannot be read (no config/repository_tree, or no release version in it) shows the short SHA alone — never a tag',
      'K', static=True, tags=('launcher',),
      rule='BUGS 23 Dec 2026: no release.version → the short SHA only, never the name of a tag')
def k2587(c):
    SU, L, D = _ver_tools(c)
    if not D.git_exe():
        raise Skip('no git here')
    got = {}
    for name, cfg in (('no file', None), ('no release', 'window.REPOSITORY_TREE = {\n  repository:{web:"https://example.invalid/x"},\n};\n')):
        with tempfile.TemporaryDirectory(prefix='sog-ver-') as tmp:
            root, sha = _ver_fixture(tmp, cfg)
            got[name] = (SU.current(root)['version'], sha)
    c.eq({k: v[0] == v[1] for k, v in got.items()}, {'no file': True, 'no release': True}, 'the short SHA alone', what='sha only')
    c.ok(not any(_VER_TAG in v[0] or '+' in v[0] for v in got.values()), str(got), 'no tag name, no « + » without a release version')


@case('K2588', 'BUGS (23 Dec 2026): without git (the suite installed by an archive) the status says the release version alone (K3217), no SHA',
      'K', static=True, tags=('launcher',),
      rule='BUGS 23 Dec 2026, changed 26 Dec 2026 (K3217): launch.suite_version() on a folder that is not a git checkout is the release stamp (version without SHA), no more None')
def k2588(c):
    SU, L, D = _ver_tools(c)
    saved = (L.ROOT, dict(L._suite_version))
    with tempfile.TemporaryDirectory(prefix='sog-ver-') as tmp:
        os.makedirs(os.path.join(tmp, 'config'))
        Path(tmp, 'config', 'repository_tree').write_text(_VER_CFG, encoding='utf-8', newline='')
        try:
            L.ROOT = tmp
            L._suite_version.update(at=0.0, v=None)
            v = L.suite_version()
        finally:
            L.ROOT = saved[0]
            L._suite_version.update(saved[1])
    c.eq(v, {'version': '9.9.9-test', 'date': '2026-01-01', 'time': '', 'web': None}, 'no .git: the release version alone, no SHA', what='no git')


@case('K2589', 'BUGS (23 Dec 2026): the screen of the suite updates reads the same value — plan()[\'current\'][\'version\'] (apply() builds its sentence from the same current()) carries « 9.9.9-test+<sha7> », never a tag name',
      'K', static=True, tags=('launcher',),
      rule='BUGS 23 Dec 2026: the consumers of current()[\'version\'] (plan, apply: frame/settings/launcher.js « Version en place », « Suite passée à ») show the suite\'s version')
def k2589(c):
    SU, L, D = _ver_tools(c)
    if not D.git_exe():
        raise Skip('no git here')
    with tempfile.TemporaryDirectory(prefix='sog-ver-') as tmp:
        root, sha = _ver_fixture(tmp)
        p = SU.plan(root, 'stable', fetch=False)
        c.eq(p['current']['version'], f'9.9.9-test+{sha}', 'plan(): the current version, the suite\'s + the short SHA', what='plan version')
        c.ok(_VER_TAG not in json.dumps(p), json.dumps(p)[:200], 'no tag name in the plan')



def _suite_host_tables(N, root):
    """The closed tables of the suite that the list of the contacted sites reads: those of net_hosts (a table that does not exist yet is empty: the case is red, not an error) and the four of the launcher's other modules."""
    sys.path.insert(0, str(root / 'tools'))
    import chart_cache
    import launch
    import proc_sia
    import vatspy
    own = [getattr(N, name, {}) for name in ('BASE_FETCH', 'AIRCRAFT_DB', 'WORLD_WEATHER', 'VATSIM_BOOKINGS', 'EAD_ACCOUNT', 'PYTHON_LIBS')]
    return [*own, N.publishers(), launch.NET_HOSTS, chart_cache.HOSTS, dict.fromkeys(proc_sia.SIA_HOSTS), vatspy.HOSTS]


@case('K2664', 'The closed table of the hosts says the sites that the suite contacts BY ITSELF (the ergonomist, 23 Dec 2026, decisions D to H): the list computed from the real tables (`net_hosts.listing`) holds nomads.ncep.noaa.gov (« Météo »), '
      'atc-bookings.vatsim.net (« Réseaux de vol (VATSIM) »), aeronav.faa.gov (with the sources of the base), www.ead.eurocontrol.int (« Base aéronautique (EAD, avec votre compte) »), pypi.org and files.pythonhosted.org (« Bibliothèques Python »); '
      'and no host written in the code of those readers is missing from it (an address that is read from the source files, nothing is opened)', 'K', static=True, tags=('launcher', 'security'),
      rule='Sécurisation / the ergonomist, 23 Dec 2026: a site contacted that is absent from the list of the contacted sites is a false declaration of the screen; every host written by a reader is in the list')
def k2664(c):
    sys.path.insert(0, str(c.root / 'tools'))
    N = importlib.import_module('net_hosts')
    tables = _suite_host_tables(N, c.root)
    rows = dict(N.listing(tables))
    want = {'nomads.ncep.noaa.gov': 'Météo', 'atc-bookings.vatsim.net': 'Réseaux de vol (VATSIM)', 'aeronav.faa.gov': N.BASE_USAGE, 'www.ead.eurocontrol.int': 'Base aéronautique (EAD, avec votre compte)',
            'pypi.org': 'Bibliothèques Python', 'files.pythonhosted.org': 'Bibliothèques Python'}
    c.eq({h: rows.get(h) for h in want}, want, 'the six hosts are in the list computed from the real tables, each with its usage (the words of the ergonomist)', what='listing')
    c.eq({h: N.USAGE.get(h) for h in want}, want, 'and each has its line in USAGE (the table of the words), derived from its table, never written twice', what='usage')
    c.ok('aeronav.faa.gov' in N.BASE_SOURCES['faa'], N.BASE_SOURCES['faa'], 'the CIFP host is with the sources of the base, so the sentence of the gesture (base/hosts, derived from BASE_SOURCES) names the FAA')

    import aip.sources as S
    c.eq(sorted(h for h in S.HOSTS if not rows.get(h)), [], 'every host of the profiles (`aip.sources.HOSTS`, a publisher that a profile adds included) is in the list with a usage: READ from there (`net_hosts.publishers()`), never copied', what='publishers read')

    def written(rel, pattern=r'https://([A-Za-z0-9.-]+)'):
        return sorted({h.lower() for h in re.findall(pattern, (c.root / rel).read_text(encoding='utf-8')) if '.' in h})
    missing = {rel: [h for h in written(rel) if h not in rows] for rel in ('tools/build_world_weather.py', 'tools/install_libs.py', 'tools/regen/proc.py', 'tools/proc_ead.py')}
    c.eq({k: v for k, v in missing.items() if v}, {}, 'every https host written in build_world_weather.py (FILTER), install_libs.py (INDEX), regen/proc.py (CIFP_URL) and proc_ead.py (HOST) is in the list of the contacted sites', what='anti-drift')
    c.ok('nomads.ncep.noaa.gov' in written('tools/build_world_weather.py'), 'FILTER', 'the guard reads the file: the host of FILTER is one of those it looked at (the case does not pass on an empty read)')


@case('K2665', '`net_hosts.opener(tables, what, quiet)` passes `quiet` to the opener of the launcher: a 404 asked under `quiet=(404,)` is not written in the failure journal, without `quiet` it is (no network: the transport is replaced by one that answers 404)', 'K', static=True, tags=('launcher',),
      rule='Optimisation asks the door of the table for the expected absence of a forecast edition (23 Dec 2026): the 404 of an edition not yet published is not a failure to journal')
def k2665(c):
    import io
    import urllib.error
    import urllib.request
    sys.path.insert(0, str(c.root / 'tools'))
    N = importlib.import_module('net_hosts')
    O = importlib.import_module('outbound')
    table = {'nomads.example': 'Météo'}
    journal = []
    saved = (urllib.request.OpenerDirector.open, O.log)

    def down(self, fullurl, data=None, timeout=None):
        raise urllib.error.HTTPError(fullurl, 404, 'Not Found', {}, io.BytesIO(b''))
    out = {}
    try:
        urllib.request.OpenerDirector.open = down
        O.log = lambda url, e, what='': journal.append((str(url), getattr(e, 'code', None), what))
        for name, kw in (('quiet', {'quiet': (404,)}), ('loud', {})):
            journal.clear()
            try:
                N.opener((table,), what='forecast', **kw).open('https://nomads.example/x')
            except urllib.error.HTTPError as e:
                out[name] = (e.code, len(journal))
    finally:
        urllib.request.OpenerDirector.open, O.log = saved
    c.eq(out, {'quiet': (404, 0), 'loud': (404, 1)}, 'a 404 under quiet=(404,) is raised and not journalled; without quiet it is journalled once', what='quiet')


@case('K2666', 'The text `origins` of tools/install_libs.py (the sites that the installation of the Python libraries contacts) is DERIVED from the closed table `net_hosts.PYTHON_LIBS`, in the four languages: the hosts of the text are exactly those of the table (not one more, not one less), '
      'a host added to the table changes the text without touching the sentence, and `INDEX` cites no other host than the table\'s', 'K', static=True, tags=('launcher', 'security'),
      rule='the ergonomist, 23 Dec 2026 (H): « le texte `origins` existe ; il devient DÉRIVÉ de la table (cas d\'égalité), pas écrit à la main »; « aucun autre index »')
def k2666(c):
    sys.path.insert(0, str(c.root / 'tools'))
    N = importlib.import_module('net_hosts')
    IL = importlib.import_module('install_libs')
    table = getattr(N, 'PYTHON_LIBS', {})
    name = re.compile(r'[a-z0-9-]+(?:\.[a-z0-9-]+)+')
    for i, lang in enumerate(IL.LANGS):
        text = IL.origins(lang) if hasattr(IL, 'origins') else IL.M['origins'][i]
        c.eq(sorted(set(name.findall(text))), sorted(table), f'{lang}: the hosts of the text are those of PYTHON_LIBS, no more, no less', what=f'equal {lang}')
    saved = dict(table)
    try:
        table['added.example'] = 'Bibliothèques Python'
        grown = [IL.origins(lang) if hasattr(IL, 'origins') else IL.M['origins'][i] for i, lang in enumerate(IL.LANGS)]
    finally:
        table.clear()
        table.update(saved)
    c.ok(all('added.example' in t for t in grown), grown, 'a host added to the table is in the four texts (the sentence is not touched)')
    c.ok(N.host_of(IL.INDEX) in table, N.host_of(IL.INDEX), 'the host of INDEX is in the table')
    src = (c.root / 'tools' / 'install_libs.py').read_text(encoding='utf-8')
    c.eq(sorted({h.lower() for h in re.findall(r'https://([A-Za-z0-9.-]+)', src) if h.lower() not in table}), [], 'install_libs.py cites no other index: every https address it writes is on a host of the table', what='no other index')


ILLEGIBLE_BODIES = (b'[NaN]', b'[1e999]', b'[{"a": 1, "a": 2}]', b'{"a": 1, "a": 2}', b'{"a": NaN}', b'{"a": "\xe9"}', b'{')      # what safe_json.loads_strict calls illegible: a list with a NaN or a repeated key in it, a repeated key, NaN, bytes that are not UTF-8, a cut text


@case('K2800', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, item 12, condition of Sécurisation): on EVERY route declared `obj=True` (read from `launch.ROUTE_OBJ`, never copied), a body the strict reader calls illegible — `[NaN]`, a repeated key, `{"a": NaN}`, bytes that are not UTF-8, a cut `{` — is refused 400 with a closed code, and NOTHING happens: no handler effect, no process, no socket, no thread, no file opened for writing, the tree and the state of the launcher unchanged',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation, 23 Dec 2026, on the move of `_is_obj` to safe_json.loads_strict (90d961ab75): « chaque gestionnaire qui reçoit un corps illisible le refuse lui-même et n\'en tire jamais une valeur, sinon `[NaN]` passerait là où `_is_obj` le refusait autrefois » — the handlers read the body with json.loads, which takes NaN and a repeated key, turns bytes that are not UTF-8 or a cut text into `{}` and acts on it (a job, a clone, a request to the site)')
def k2800(c):
    import builtins
    import io
    import socket
    import threading
    import time
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    reached = []

    class Effect(Exception):
        pass

    def trap(name):
        def f(*a, **k):
            reached.append(name)
            raise Effect(name)
        return f

    class Proxy:      # a module the handler reaches (data_sync…): every attribute is a trap
        def __init__(self, name):
            self.name = name

        def __getattr__(self, attr):
            return trap(f'{self.name}.{attr}')
    extra = {'/__setup/sync', '/__setup/gitlab/admin'}      # sync: open to the network and the relay, it reads an object and a trigram; gitlab/admin: a body that is not an object was read as `{}`, which saves the file of the secret again and tests the instance (sweep of 23 Dec 2026)
    paths = sorted(set(L.ROUTE_OBJ) | extra)
    handlers = sorted({L.ROUTES[('POST', p)][0] for p in paths})
    keep = {'json', 're', 'safe_json', 'device_access'}      # device_access: the gates of the request use it before any handler
    safe = {'_fault', 'say', '_clean', 'fault_code'}      # the console and the closed codes: no effect
    swapped = {}
    for name in handlers:
        for g in getattr(L.Setup, name).__code__.co_names:      # every function and module the handler names is a trap: the first use is recorded and stops the handler
            v = vars(L).get(g)
            if g in swapped or g in keep or g in safe:
                continue
            if isinstance(v, types.FunctionType):
                swapped[g] = v
                setattr(L, g, trap(g))
            elif isinstance(v, types.ModuleType):
                swapped[g] = v
                setattr(L, g, Proxy(g))
    opened = []

    def guarded_open(real):
        def f(file, mode='r', *a, **k):
            if isinstance(mode, str) and set(mode) & set('wax+'):
                opened.append(str(file))
                raise Effect('open ' + str(file))
            return real(file, mode, *a, **k)
        return f
    nets = (('subprocess.Popen', subprocess, 'Popen'), ('socket.connect', socket.socket, 'connect'), ('socket.getaddrinfo', socket, 'getaddrinfo'),
            ('socket.create_connection', socket, 'create_connection'), ('Thread.start', threading.Thread, 'start'))
    kept = [(o, a, getattr(o, a)) for _, o, a in nets] + [(builtins, 'open', builtins.open), (io, 'open', io.open)]

    def state():
        return {k: repr(v) for k, v in vars(L).items() if isinstance(v, (dict, list, set)) and not k.startswith('__')}
    saved_data = L.DATA
    got = {}
    try:
        for label, o, a in nets:
            setattr(o, a, trap(label))
        builtins.open, io.open = guarded_open(builtins.open), guarded_open(io.open)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            L.DATA = td
            before = (sorted(str(p.relative_to(td)) for p in Path(td).rglob('*')), state())
            for p in paths:
                for body in ILLEGIBLE_BODIES:
                    del reached[:], opened[:]
                    try:
                        st, out = _caps_request(L, 'POST', p, body)
                    except Exception as e:      # an exception out of the handler: a refusal that is not one
                        st, out = e.__class__.__name__, None
                    if not (st == 400 and isinstance(out, dict) and out.get('ok') is False and out.get('code') in L.FAULTS) or reached or opened:
                        got[f'{p.rsplit("/", 1)[1]} {body.decode("utf-8", "replace")}'] = (st, out, list(reached), list(opened))
            for p in paths:      # a paired device of the network or of the relay never reaches a route of the workstation, whatever the body
                for who in ({'lan': True}, {'relay': True}):
                    del reached[:], opened[:]
                    try:
                        st, out = _caps_request(L, 'POST', p, b'[NaN]', **who)
                    except Exception as e:
                        st, out = e.__class__.__name__, None
                    if st not in (400, 403, 404) or reached or opened:
                        got[f'{p.rsplit("/", 1)[1]} {next(iter(who))}'] = (st, out, list(reached), list(opened))
            for who in ({}, {'lan': True}):      # the synchronisation never runs without a valid trigram (the rules of frame_batch): none, ANON, a wrong shape, a wrong type
                for author in ('', 'ANON', 'anon', 'A', 'ABCDEF', 'A B', '+++', 5, ['ABC'], None):
                    del reached[:], opened[:]
                    body = json.dumps({'gesture': True} if author is None else {'author': author, 'gesture': True}).encode()
                    try:
                        st, out = _caps_request(L, 'POST', '/__setup/sync', body, **who)
                    except Exception as e:
                        st, out = e.__class__.__name__, None
                    if not (st == 400 and isinstance(out, dict) and out.get('ok') is False and out.get('code') in L.FAULTS) or reached or opened:
                        got[f'sync author {author!r} {next(iter(who), "poste")}'] = (st, out, list(reached), list(opened))
            after = (sorted(str(p.relative_to(td)) for p in Path(td).rglob('*')), state())
    finally:
        L.DATA = saved_data
        for o, a, v in kept:
            setattr(o, a, v)
        for g, v in swapped.items():
            setattr(L, g, v)
    c.eq(got, {}, 'every illegible body, on every route of ROUTE_OBJ, is refused 400 with `ok: false` and a closed code, before any effect (the entries: route and body, then status, answer, effects, files opened for writing)', what='refused')
    c.eq(after[0], before[0], 'the folder of data is the same', what='tree')
    c.eq(after[1], before[1], 'no table, list or set of the launcher changed', what='state')
    # a valid body with a valid trigram goes through as before: the trigram in capitals reaches the synchronisation, the relay's is its device's
    ran = []
    kept = (L.data_sync.run, L.registry_bridge, L.sync_status_reset, L.DATA)
    try:
        L.data_sync.run = lambda data, author, name='', gesture=False, decision=None, build=False: (ran.append((author, gesture)) or {'ok': True})
        L.registry_bridge, L.sync_status_reset = (lambda: None), (lambda: None)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            L.DATA = td
            sts = [_caps_request(L, 'POST', '/__setup/sync', json.dumps({'author': 'abc', 'gesture': True}).encode())[0],
                   _caps_request(L, 'POST', '/__setup/sync', json.dumps({'author': 'Z9'}).encode(), lan=True)[0],
                   _caps_request(L, 'POST', '/__setup/sync', json.dumps({'author': 'XYZ'}).encode(), relay=True)[0]]
    finally:
        L.data_sync.run, L.registry_bridge, L.sync_status_reset, L.DATA = kept
    c.eq((sts, ran), ([200, 200, 200], [('ABC', True), ('Z9', False), ('ABC', False)]),
         'a valid trigram (lower case is put in capitals) reaches the synchronisation, from the workstation and from a device of the network; a relayed device signs with its own trigram, never the page\'s', what='valid author')
    c.ok(extra <= set(L.ROUTE_OBJ), sorted(L.ROUTE_OBJ), 'the table ROUTE_OBJ holds the routes of the audit, /__setup/sync and /__setup/gitlab/admin')
    # the trigram of a paired device: the form the pairing imposes, and the real pairing (device_access, a folder thrown away, no network) through the guard of /__setup/sync
    D = L.device_access
    kept = (D.FILE, dict(D._devices), D.state, L.data_sync.run, L.registry_bridge, L.sync_status_reset, L.DATA, D.OLD)
    ran, signed, made = [], {}, {}
    try:
        L.data_sync.run = lambda data, author, name='', gesture=False, decision=None, build=False: (ran.append(author) or {'ok': True})
        L.registry_bridge, L.sync_status_reset = (lambda: None), (lambda: None)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            L.DATA = td
            D.FILE = os.path.join(td, 'devices.json')
            D.OLD = {ch: os.path.join(td, ch + '.old.json') for ch in D.CHANNELS}      # the old files of the launcher are never read nor removed
            D._devices.update(mtime=None, list=[])
            D.state = {'codes': {}, 'fails': {}, 'wrong': {ch: [] for ch in D.CHANNELS}, 'closed': {ch: False for ch in D.CHANNELS}}
            for tri in ('abc', 'A1', 'Z9Z9Z'):      # what the pairing accepts: 2 to 5 letters or digits, put in capitals (not ANON: K2836)
                code = D.new_code(tri, ('relay',))
                res = D.attempt('192.168.1.5', code, 'Invented phone', 'relay')
                made[tri] = res[0] + ' ' + res[2]
                del ran[:]
                st = _caps_request(L, 'POST', '/__setup/sync', json.dumps({'author': 'SPOOF', 'gesture': True}).encode(), relay=True, cookie=res[1])
                signed[tri] = (st[0], list(ran))
            refused = {tri: D.new_code(tri, ('relay',)) for tri in ('', 'A', 'ABCDEF', 'A B', '+++', '\u0661\u0662', 'ANON')}      # what it refuses: nothing, one letter, six, a space, a sign, Arabic-Indic digits, ANON (K2836)
            D._save([{'id': 'x', 'hash': 'h', 'channel': 'relay', 'trigram': 'abcdef', 'label': '', 'at': D._iso(), 'last': '', 'expires': D._iso(time.time() + 3600)}])
            D._devices.update(mtime=None, list=[])
            hand = D.devices()      # a line written by hand with a trigram out of the form is dropped at the reading: such a device is never paired
    finally:
        D.FILE, D.state, L.data_sync.run, L.registry_bridge, L.sync_status_reset, L.DATA, D.OLD = kept[0], kept[2], kept[3], kept[4], kept[5], kept[6], kept[7]
        D._devices.update(kept[1])
    c.eq(made, {'abc': 'ok ABC', 'A1': 'ok A1', 'Z9Z9Z': 'ok Z9Z9Z'}, 'the real pairing makes a device of each trigram of the form, in capitals (ANON is refused at the pairing: K2836; the sync guard of an ANON line written before is played there)', what='paired')
    c.eq(signed, {'abc': (200, ['ABC']), 'A1': (200, ['A1']), 'Z9Z9Z': (200, ['Z9Z9Z'])},
         'a relayed device signs the synchronisation with its own trigram, never the page\'s: it passes the guard (ANON, which the guard refuses as frame_batch does, can no longer be paired: K2836 plays an ANON line written before)', what='relay signs')
    c.eq(refused, {k: None for k in refused}, 'the pairing refuses a trigram out of the form (none, one letter, six, a space, a sign, non-ASCII digits): no such device exists', what='out of form')
    c.eq(hand, [], 'a line of the file of devices with a trigram out of the form is dropped at the reading', what='hand-written line')


@case('K2987', 'Données: a zone of a PACKAGE source whose file is SEEN in Downloads (reason `pickup-waiting`) is « attend un fichier » in the three classifications (updatePlan, downloadPlan, balanceOf) — not « un paquet complet à prendre » — as waitKind says; without that reason, or with `source-missing` alone, the zone keeps taking the package (SOG-0370, the ergonomist: « le paquet pris à la main reste regardé EN PREMIER »)',
      'K', static=True, tags=('data',),
      rule='SOG-0370 (AeroDB, from the reds of Essais): since 435a0cb424 Portugal is a `package` source, and modules/data/model_status.js tested `PKG.includes(zone) && !z.buildable` before `pickup-waiting`: a package zone whose file is seen in Downloads left « attend un fichier » (« 1 zone a un paquet complet à prendre », « Tout mettre à jour (5) ») while its badge and the state cell of its sheet still said « Un fichier à prendre »: the sheet contradicted itself. The file seen wins over the package in the three functions; only `pickup-waiting` (not the whole HAND list, not `source-missing`); the EAD, buildable and awaitsTick tests stay before.')
def k2987(c):
    import shutil
    node = shutil.which('node')
    if not node:
        raise Skip('Node is not here: model_status.js was not run')
    script = r"""
const fs = require('fs');
const zs = fs.readFileSync('modules/data/zone_stale.js', 'utf8');
const ms = fs.readFileSync('modules/data/model_status.js', 'utf8').replace(/import\s*\{[^}]*\}\s*from\s*'\.\/zone_stale\.js';[^\n]*/, '');
const A = new Function((zs + '\n' + ms).replace(/^export /gm, '') + '\nreturn { updatePlan, downloadPlan, balanceOf, waitKind, setPackageZones, setEadZones, setHandSources };')();
const z = (reasons, buildable) => ({ state: 'stale', reasons, buildable: !!buildable, reason: reasons[0] || null });
const seen = { code: 'pickup-waiting', source: 'navpt', zip: 'EAIP ISO (1).zip' }, missing = { code: 'source-missing', source: 'navpt' }, newer = { code: 'source-newer', source: 'navpt' };
const zones = {
  pt: z([seen]),                  // package zone, file seen
  pm: z([missing]),               // package zone, source-missing alone
  pn: z([newer]),                 // package zone, nothing seen
  pb: z([seen], true),            // package zone, file seen, buildable
  gb: z([seen]),                  // not a package zone, file seen
  ee: z([seen]),                  // EAD zone, file seen: stays EAD
};
const status = { zones };
const ids = Object.keys(zones);
const where = (plan, id) => Object.keys(plan).filter(k => Array.isArray(plan[k]) && plan[k].some(x => (x && x.zone ? x.zone : x) === id));
const run = hand => {
  A.setPackageZones(['pt', 'pm', 'pn', 'pb']); A.setEadZones(['ee']); A.setHandSources(hand);
  const u = A.updatePlan(status, ids), d = A.downloadPlan(status, ids), b = A.balanceOf(status, ids);
  const o = {};
  for (const id of ids) o[id] = [where(u, id).join('+'), where(d, id).join('+'), where(b, id).join('+'), A.waitKind(zones[id])];
  return o;
};
console.log(JSON.stringify({ plain: run([]), hand: run(['navpt']) }));
"""
    r = subprocess.run([node, '-e', script], cwd=str(c.root), capture_output=True, text=True, timeout=60)
    got = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else {'error': (r.stderr or '')[:400]}
    for label in ('plain', 'hand'):
        g = got.get(label) or got
        c.eq(g.get('pt'), ['waiting', 'waiting', 'waiting', 'hand'], f'{label}: a package zone whose file is seen in Downloads waits for a file in updatePlan, downloadPlan and balanceOf (the sheet says one thing: « Un fichier à prendre »), as waitKind says', what=f'{label} seen')
        c.eq(g.get('pm'), ['pkg', 'pkg', 'pkg', 'hand'], f'{label}: a package zone with `source-missing` alone keeps taking the package (only the file SEEN wins)', what=f'{label} missing')
        c.eq(g.get('pn'), ['pkg', 'pkg', 'pkg', None], f'{label}: a package zone with no file seen keeps taking the package', what=f'{label} nothing seen')
        c.eq(g.get('pb'), ['build', 'waiting', 'rebuild', 'hand'], f'{label}: a buildable package zone with a file seen: unchanged (updatePlan builds it, balanceOf rebuilds it, downloadPlan keeps saying the file waits as it always did)', what=f'{label} buildable')
        c.eq(g.get('gb'), ['waiting', 'waiting', 'waiting', 'hand'], f'{label}: a zone that is not a package zone, file seen: unchanged', what=f'{label} no package')
        c.eq(g.get('ee'), ['ead', 'ead', 'ead', 'hand'], f'{label}: an EAD zone, file seen: stays « à lire avec l\'EAD » (the EAD test stays before)', what=f'{label} ead')


@case('K2848', 'The detail of a failure stays at the launcher\'s console (BUGS, 23 Dec 2026, need of Frame, which stops showing the free `message` of a failed synchronisation, remote repository or update): through the REAL handlers (/__setup/sync from the workstation and from a paired device, base_publish_sync, /__setup/sync-remote, /__setup/sync-rewritten GET and POST, /__setup/update), a failure writes ONE console line « … : detail », the detail passed through data_sync.clean_text (no token of an address, no path of the workstation), a success or a question put to the user writes nothing more, and the JSON answer is the same with and without the line',
      'K', static=True, tags=('launcher',),
      rule='BUGS, 23 Dec 2026: « Frame va cesser d\'afficher à l\'écran le message libre des échecs ; le DÉTAIL doit alors rester à la CONSOLE du lanceur, sinon plus personne ne le voit » — data_sync.run, check_remote, set_remote, rewritten_plan, rewritten_resume and update_suite wrote it only into the answer (and sync.json); the line is data_sync.journal_failure, never an exception text, never a path, never a token')
def k2848(c):
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    CL = importlib.import_module('console_log')
    DS, SU = L.data_sync, L.suite_update
    secret, home = 'jeton-invente-7f3a', 'C:\\Users\\Invented Person\\work'
    absent = object()

    class Patch:      # every replacement is undone, whatever happens
        def __init__(self):
            self.saved = []

        def set(self, obj, name, value):
            self.saved.append((obj, name, vars(obj).get(name, absent)))
            setattr(obj, name, value)

        def undo(self):
            for obj, name, old in reversed(self.saved):
                delattr(obj, name) if old is absent else setattr(obj, name, old)

    def leak(td, with_data=True):      # what git or an exception can carry: an address with its credentials, a path of the workstation, the data folder
        return f"fatal: weird failure with https://compte:{secret}@hote.example.test/depot.git in {home}\\x" + (f" and {td}/sia/x.json" if with_data else '') + ' after a strange step'

    def fake_git(text, ok_for=()):      # the lowest level of data_sync.git: the process; a command named in ok_for succeeds, any other one fails with the leaky text
        def run(cmd, *a, **k):
            good = any(w in ' '.join(str(x) for x in cmd) for w in ok_for)
            return subprocess.CompletedProcess(cmd, 0 if good else 1, 'a1b2\trefs/heads/main\n' if good else '', '' if good else text)
        return run

    def boom(error):
        def f(*a, **k):
            raise error
        return f

    def norm(x):      # what changes from one pass to the next (the date, the durations) is not the answer
        if isinstance(x, dict):
            return {k: norm(v) for k, v in x.items() if k not in ('at', 'timings')}
        return [norm(v) for v in x] if isinstance(x, (list, tuple)) else x

    def scenario(build, fire):
        """Plays the request twice on a fresh folder: with the console line, and with the helper replaced by a no-op; returns (lines, answer, answer without the line, folder)."""
        outs = []
        for journal in (True, False):
            p, lines = Patch(), []
            with tempfile.TemporaryDirectory(prefix='k2848-', ignore_cleanup_errors=True) as td:
                try:
                    os.makedirs(os.path.join(td, '.git'))
                    p.set(L, 'DATA', td)
                    p.set(CL, 'emit', lambda msg='', *a, **k: lines.append(str(msg)) or [])
                    p.set(L, 'registry_bridge', lambda: None)
                    p.set(L, 'sync_status_reset', lambda: None)
                    if not journal:
                        p.set(DS, 'journal_failure', lambda *a, **k: None)
                    build(p, td)
                    answer = fire()
                finally:
                    p.undo()
            outs.append((lines, answer, td))
        return outs[0][0], outs[0][1], outs[1][1], outs[0][2]

    def post(path, body, **who):
        return lambda: _caps_request(L, 'POST', path, json.dumps(body).encode(), **who)
    plan_ok = {'ok': True, 'sha': 'a' * 40, 'channel': 'stable', 'current': {}, 'target': 'x', 'commits': 1, 'message': ''}

    def sync_fail(p, td):
        p.set(DS, 'is_repo', lambda d: True)
        p.set(DS, '_commit_local', boom(RuntimeError(leak(td))))

    def sync_ok(p, td):
        p.set(DS, 'is_repo', lambda d: True)
        p.set(DS, '_commit_local', lambda *a, **k: None)
        p.set(DS, 'untrack_indexes', lambda *a, **k: [])
        p.set(DS, 'branch_info', lambda d: ('main', '', ''))

    def sync_ask(p, td):
        sync_ok(p, td)
        p.set(DS, '_commit_local', lambda data, who, env, res, *a, **k: res.update(ask={'why': ['delete'], 'deletedTotal': 3}))

    def remote(ok_for, current=None, confirmed=False):
        def build(p, td):
            p.set(DS, 'git_exe', lambda: 'git')
            p.set(subprocess, 'run', fake_git(leak(td, False), ok_for))
            p.set(L, 'confirm_remote', lambda old, new: (confirmed, 'Invented refusal.'))
            if current:
                p.set(DS, 'remote_info', lambda d: {'repo': True, 'remote': 'origin', 'url': current, 'branch': 'main'})
        return build

    def rewritten(ok_for):
        def build(p, td):
            p.set(DS, 'is_repo', lambda d: True)
            p.set(DS, '_target', lambda d: ('origin/main', 'origin'))
            p.set(DS, 'rewritten', lambda d, t='': False)
            p.set(subprocess, 'run', fake_git(leak(td), ok_for))
        return build

    def update(plan=None, hold=True, ok_for=()):
        def build(p, td):
            p.set(L, 'ROOT', td)
            p.set(DS, 'git_exe', lambda: 'git')
            p.set(SU, '_git', lambda root, *a: (0, '') if any(w in a for w in ok_for) else (1, leak(td, False)))
            p.set(SU, 'current', lambda root: {'version': '9.9.9', 'head': 'h', 'branch': '', 'dirty': False})
            p.set(L, 'regen', lambda: types.SimpleNamespace(hold=lambda n: hold, release=lambda: None))
            if plan:
                p.set(SU, 'plan', lambda root, channel, fetch=True: dict(plan))
        return build
    url = 'https://hote.example.test/depot.git'
    # name: (build, fire, expected count of lines, prefix of the first line)
    plays = {
        'sync, workstation, failure': (sync_fail, post('/__setup/sync', {'author': 'ABC', 'gesture': True}), 1, '  Synchronisation en échec : '),
        'sync, workstation, success': (sync_ok, post('/__setup/sync', {'author': 'ABC', 'gesture': True}), 0, ''),
        'sync, a question put to the user': (sync_ask, post('/__setup/sync', {'author': 'ABC', 'gesture': True}), 0, ''),
        'sync, paired device, failure': (sync_fail, post('/__setup/sync', {'author': 'ABC'}, lan=True), 2, '  Synchronisation en échec : '),
        'sync, base publication, failure': (sync_fail, lambda: (200, L.base_publish_sync('ABC')), 1, '  Synchronisation en échec : '),
        'remote, check, failure': (remote(()), post('/__setup/sync-remote', {'url': url}), 1, '  Dépôt distant : '),
        'remote, check, success': (remote(('ls-remote',)), post('/__setup/sync-remote', {'url': url}), 0, ''),
        'remote, save, failure': (remote(('ls-remote',), url), post('/__setup/sync-remote', {'url': url, 'save': True}), 1, '  Dépôt distant : '),
        'remote, save, success': (remote(('ls-remote', 'remote'), url), post('/__setup/sync-remote', {'url': url, 'save': True}), 0, ''),
        'remote, save, another repository not confirmed': (remote(('ls-remote',), 'https://autre.example.test/x.git'), post('/__setup/sync-remote', {'url': url, 'save': True}), 0, ''),
        'rewritten, plan, failure': (rewritten(()), lambda: _caps_request(L, 'GET', '/__setup/sync-rewritten'), 1, '  Reprise après réécriture en échec : '),
        'rewritten, plan, success': (rewritten(('fetch',)), lambda: _caps_request(L, 'GET', '/__setup/sync-rewritten'), 0, ''),
        'rewritten, resume, failure (one line, not two)': (rewritten(()), post('/__setup/sync-rewritten', {'author': 'ABC'}), 1, '  Reprise après réécriture en échec : '),
        'update, fetch, failure': (update(), post('/__setup/update', {'channel': 'stable'}), 1, '  Mise à jour de la suite en échec (fetch-failed) : '),
        'update, busy': (update(plan_ok, hold=False), post('/__setup/update', {'channel': 'stable'}), 1, '  Mise à jour de la suite en échec (busy) : '),
        'update, git refuses': (update(plan_ok), post('/__setup/update', {'channel': 'stable'}), 1, '  Mise à jour de la suite en échec (failed) : '),
        'update, success (only its own line)': (update(plan_ok, ok_for=('checkout',)), post('/__setup/update', {'channel': 'stable'}), 1, '  Suite mise à jour (stable) : '),
    }
    ended = {      # how each play really ended (the stubs must produce the failure: a play that never failed would pass for nothing)
        'sync, workstation, failure': [False], 'sync, workstation, success': [True], 'sync, a question put to the user': [False], 'sync, paired device, failure': [False],
        'sync, base publication, failure': [False], 'remote, check, failure': [False], 'remote, check, success': [True], 'remote, save, failure': [True, False],
        'remote, save, success': [True, True], 'remote, save, another repository not confirmed': [True, False], 'rewritten, plan, failure': [False], 'rewritten, plan, success': [True],
        'rewritten, resume, failure (one line, not two)': [False], 'update, fetch, failure': [False], 'update, busy': [False], 'update, git refuses': [False], 'update, success (only its own line)': [True]}
    got, same, leaked, detail, how = {}, {}, {}, {}, {}
    for name, (build, fire, count, prefix) in plays.items():
        lines, answer, quiet, td = scenario(build, fire)
        got[name] = (len(lines), all(ln.startswith(prefix) for ln in lines[:1]))
        same[name] = None if json.dumps(norm(answer), sort_keys=True, default=str) == json.dumps(norm(quiet), sort_keys=True, default=str) else (norm(answer), norm(quiet))      # None: the same answer
        body = answer[1] if isinstance(answer, tuple) and isinstance(answer[1], dict) else {}
        how[name] = [body['ok']] if 'ok' in body else [body[k]['ok'] for k in ('check', 'saved') if k in body]
        low = [ln.lower() for ln in lines]
        leaked[name] = [ln for ln in lines if secret in ln or 'Invented Person' in ln or td.lower() in ln.lower() or td.replace('\\', '/').lower() in ln.lower()]
        if count and 'en échec' in prefix or prefix == '  Dépôt distant : ':
            detail[name] = sum('weird failure' in ln for ln in low)
    c.eq(got, {k: (v[2], True) for k, v in plays.items()}, 'a failure writes ONE console line of the right form (two for a paired device: the pass, and the line that already said who asked), a success or a question put to the user writes nothing more (the update\'s own « Suite mise à jour » line stays)', what='lines')
    c.eq(how, ended, 'each play ends as meant (the failures are real failures of the real functions, the successes real successes)', what='outcomes')
    c.eq(leaked, {k: [] for k in plays}, 'no line holds the token of an address, the path of the workstation or the folder of the data', what='leaks')
    c.eq(same, {k: None for k in plays}, 'the JSON answer is the same with and without the console line (the message stays in the answer: the page decides)', what='answers')
    c.eq({k: v for k, v in detail.items() if v != 1 and not k.startswith(('update, busy', 'sync, paired'))}, {}, 'the detail is in exactly ONE line (the line the launcher already wrote for a paired device, who asked, keeps its own copy)', what='detail once')
    # the helper alone: its rules, whatever it is given
    helper = getattr(DS, 'journal_failure', None)
    lines, p = [], Patch()
    try:
        p.set(CL, 'emit', lambda msg='', *a, **k: lines.append(str(msg)) or [])
        if helper:
            long_text = 'x' * 900 + ' ' + 'END'
            for r in ({'ok': True, 'message': 'fine'}, {'ok': False, 'ask': {'n': 1}, 'message': 'a question'}, {'ok': False, 'refused': True, 'message': 'to confirm'}, None, 'text', 5, [], {},
                      {'ok': False, 'message': f'a\nb https://u:{secret}@h.example.test/r.git {home}\\y\r\n12:00:00 forged line'},
                      {'ok': False, 'message': long_text, 'reason': 'failed'}, {'ok': False, 'refused': ['a.json'], 'message': 'files refused'}):
                helper('Invented', r)
            helper('Invented', {'ok': False, 'message': 'one'}, {'ok': True}, {'ok': False, 'message': 'two'})
            p.set(CL, 'emit', boom(OSError('the console is closed')))
            helper('Invented', {'ok': False, 'message': 'never raises'})
    finally:
        p.undo()
    c.ok(helper is not None, '', 'data_sync.journal_failure exists')
    c.eq(len(lines), 5, 'the helper says nothing for a success, a question put to the user (ask), an address to confirm (refused: true) or something that is not a report; it says one line per failed report (a list of refused files is not a refusal to confirm)', what='helper lines')
    if len(lines) == 5:
        c.eq(lines[0], '  Invented : a b https://h.example.test/r.git ~\\work\\y 12:00:00 forged line', 'one line: the credentials and the path cleaned, the line breaks gone (a message cannot forge a console line)', what='cleaned')
        c.eq((len(lines[1]), lines[1].startswith('  Invented (failed) : '), lines[1].endswith('END')), (300 + len('  Invented (failed) : '), True, True), 'cut to 300 characters (the end of the text, where git says why), after the cleaning', what='cut')
        c.eq(lines[2:], ['  Invented : files refused', '  Invented : one', '  Invented : two'], 'a failed report with a list of refused files is journaled; several reports, one line each', what='several')


def _clone_play(route, *, text='', rc=1, git=True, files=(), repo=False, url='https://hote.example.test/depot.git', journal=True, body=None):
    """Plays POST /__setup/clone or /__setup/adopt through the REAL handler, on a throw-away folder, with git replaced at its lowest level (the process: no network, no
    real git): a `clone` command ends with `rc` and a message holding `text` plus an address with credentials and a path of the workstation, any other command succeeds.
    Returns (answer, console lines, secret, folder). `files`: files of data/ ; `repo`: data/ holds a .git ; journal False: the helper of the console is a no-op."""
    L = importlib.import_module('launch')
    CL = importlib.import_module('console_log')
    secret, lines, saved, absent = 'jeton-invente-7f3a', [], [], object()

    def put(obj, name, value):
        saved.append((obj, name, vars(obj).get(name, absent)))
        setattr(obj, name, value)

    def fake(cmd, *a, **k):
        failing = 'clone' in cmd
        err = f"{text} fatal: unable to reach https://compte:{secret}@hote.example.test/depot.git/ from C:\\Users\\Invented Person\\work\\x" if failing and rc else ''
        return subprocess.CompletedProcess(cmd, rc if failing else 0, '', err)
    with tempfile.TemporaryDirectory(prefix='k29-', ignore_cleanup_errors=True) as td:
        data = os.path.join(td, 'data')
        try:
            os.makedirs(os.path.join(data, '.git') if repo else data)
            for f in files:
                Path(data, f).write_text('x', encoding='utf-8')
            put(L, 'DATA', data)
            put(CL, 'emit', lambda msg='', *a, **k: lines.append(str(msg)) or [])
            put(subprocess, 'run', fake)
            put(L.data_sync, 'git_exe', (lambda: 'git') if git else (lambda: None))
            put(L, 'confirm_adopt', lambda u: (True, ''))
            put(L, 'has_data', lambda served=False: rc == 0)
            put(L, 'ensure_lfs', lambda *a, **k: None)
            put(L, 'mark_instance', lambda: None)
            if not journal:
                put(L.data_sync, 'journal_failure', lambda *a, **k: None)
            answer = _caps_request(L, 'POST', '/__setup/' + route, json.dumps({'url': url, 'author': 'ABC', **(body or {})}).encode())
        finally:
            for obj, name, old in reversed(saved):
                delattr(obj, name) if old is absent else setattr(obj, name, old)
    return answer, lines, secret, td


def _reason_of(route, **kw):
    """(status, closed reason or None, message) of a play."""
    (st, out), _, _, _ = _clone_play(route, **kw)
    return st, (out or {}).get('reason', None), (out or {}).get('message')


@case('K2910', 'The detail of a failed clone or adoption of the data repository goes to the launcher\'s console (BUGS, 23 Dec 2026, request of Sécurisation and the ergonomics session: « le détail est dans la fenêtre noire » must be true): through the REAL handlers /__setup/clone and /__setup/adopt, git failing at the level of the process (no network), one line holds the detail of git cleaned (no token of the address, no path of the workstation, no folder of the data), a success writes nothing, the JSON answer is the same with and without the line',
      'K', static=True, tags=('launcher',),
      rule='BUGS, 23 Dec 2026: the clone returned the cleaned output of git in its answer only, the adoption its summary phrase; the screen stops showing the free text and sends the user to the console: the detail must be there, cleaned by data_sync.clean_text')
def k2910(c):
    sys.path.insert(0, str(c.root / 'tools'))
    got, leaked = {}, {}
    plays = {'clone': ('clone', {'text': 'Authentication failed for it.'}, ('  Clone des données en échec : ',)),
             'clone, unknown failure': ('clone', {'text': 'strange.'}, ('  Clone des données en échec : ',)),
             'adopt': ('adopt', {'text': 'Repository not found.', 'files': ('x.txt',)}, ('  Clone refusé par git : ', '  Reprise de data/ en échec : ')),
             'clone, success': ('clone', {'rc': 0}, ()), 'adopt, a wish only (dry)': ('adopt', {'body': {'dry': True}, 'files': ('x.txt',)}, ())}
    for name, (route, kw, prefixes) in plays.items():
        (st, out), lines, secret, td = _clone_play(route, **kw)
        (_, quiet), _, _, _ = _clone_play(route, journal=False, **kw)
        got[name] = (len(lines), [ln[:len(p)] for ln, p in zip(lines, prefixes)] == list(prefixes), json.dumps(out, sort_keys=True) == json.dumps(quiet, sort_keys=True), any(('Authentication failed' in ln or 'Repository not found' in ln or 'strange' in ln) for ln in lines) == (name in ('clone', 'clone, unknown failure', 'adopt')))
        leaked[name] = [ln for ln in lines if secret in ln or 'Invented Person' in ln or td.lower() in ln.lower() or 'compte:' in ln]
    c.eq(got, {k: (len(v[2]), True, True, True) for k, v in plays.items()}, 'a failed clone writes one line with the detail of git (an adoption two: what git said, then the summary of the adoption), a success or a dry run nothing, and the answer is the same with and without the lines', what='lines')
    c.eq(leaked, {k: [] for k in plays}, 'no line holds the credentials of the address (the host stays), the path of the workstation or the folder of the data', what='leaks')


def _reason_case(c, expected):
    """Plays the clone and the adoption of each scenario of `expected` {name: (route, args, reason, message prefix)} and compares the closed reason and the start of the sentence, which does not change."""
    sys.path.insert(0, str(c.root / 'tools'))
    got = {}
    for name, (route, kw, reason, said) in expected.items():
        st, why, message = _reason_of(route, **kw)
        got[name] = (st, why, str(message).startswith(said))
    c.eq(got, {k: (200, v[2], True) for k, v in expected.items()}, 'the answer carries the closed `reason` of the failure and the same sentence `message` as before', what='reasons')


ACCESS_CLONE, ACCESS_ADOPT = 'Accès refusé : identifiant, mot de passe ou jeton incorrect, ou accès au dépôt pas encore donné.', 'Accès refusé : identifiant, mot de passe ou jeton, clé SSH, ou accès au dépôt pas encore donné. data/ est inchangé.'


@case('K2911', 'Clone and adoption of the data repository: a refused access (authentication, token, key) is `reason: access` in the answer, `message` unchanged, from the text of git (BUGS, 23 Dec 2026)', 'K', static=True, tags=('launcher',),
      rule='BUGS, 23 Dec 2026 (relay and Sécurisation): a CLOSED reason added to the answer of POST /__setup/clone and /__setup/adopt, never a free sentence; `message` stays for an older screen')
def k2911(c):
    _reason_case(c, {'clone, authentication failed': ('clone', {'text': 'Authentication failed for it.'}, 'access', ACCESS_CLONE),
                     'clone, 403': ('clone', {'text': 'The requested URL returned error: 403.'}, 'access', ACCESS_CLONE),
                     'clone, ssh key': ('clone', {'text': 'Permission denied (publickey).'}, 'access', 'Permission denied'),
                     'adopt, authentication failed': ('adopt', {'text': 'Authentication failed for it.', 'files': ('x.txt',)}, 'access', ACCESS_ADOPT)})


@case('K2912', 'Clone and adoption of the data repository: an address with no repository is `reason: not-found` in the answer, `message` unchanged (BUGS, 23 Dec 2026)', 'K', static=True, tags=('launcher',),
      rule='BUGS, 23 Dec 2026: the closed reason `not-found`, from the text of git (not found, does not exist, 404), never from a local error (a file not found in the middle of a resumption is no missing repository)')
def k2912(c):
    _reason_case(c, {'clone, repository not found': ('clone', {'text': 'remote: Repository not found.'}, 'not-found', 'remote: Repository'),
                     'clone, 404': ('clone', {'text': 'The requested URL returned error: 404.'}, 'not-found', 'The requested URL'),
                     'adopt, repository not found': ('adopt', {'text': 'Repository not found.', 'files': ('x.txt',)}, 'not-found', 'Dépôt introuvable à cette adresse. data/ est inchangé.')})
    D = importlib.import_module('data_sync')
    c.eq(D.with_reason({'ok': False, 'message': 'Reprise interrompue, data/ remis comme avant : [Errno 2] file not found'}).get('reason'), None, 'a local error of a resumption that says « not found » is no missing repository', what='local error')


@case('K2913', 'Clone of the data repository: a data/ folder that is already there and not empty is `reason: not-empty`, `message` unchanged; an adoption on a data/ that is already a git repository has NO reason (the sentence of `not-empty` would send the pilot back to the gesture that just failed), `message` unchanged, a console line written (BUGS, 23 Dec 2026)', 'K', static=True, tags=('launcher',),
      rule='BUGS, 23 Dec 2026 (relay): the closed reason `not-empty` is the clone\'s (data/ exists and is not empty) only; the adoption of a data/ that is already a repository says its sentence and « see the black window »')
def k2913(c):
    _reason_case(c, {'clone, data/ not empty': ('clone', {'files': ('x.txt',)}, 'not-empty', 'Le dossier data/ existe déjà et n’est pas vide : il est laissé tel quel.'),
                     'adopt, data/ already a repository': ('adopt', {'repo': True, 'files': ('x.txt',)}, None, 'data/ est déjà un dépôt git : régler son dépôt distant (« Enregistrer »).')})
    (_, out), lines, _, _ = _clone_play('adopt', repo=True, files=('x.txt',))
    c.eq((len(lines), lines[0][:len('  Reprise de data/ en échec : ')] if lines else '', 'reason' in out), (1, '  Reprise de data/ en échec : ', False), 'the adoption of a data/ that is already a repository writes its console line and carries no reason', what='adopt on a repository')


@case('K2914', 'Clone and adoption of the data repository: no Git on the workstation is `reason: no-git`, `message` unchanged (BUGS, 23 Dec 2026)', 'K', static=True, tags=('launcher',),
      rule='BUGS, 23 Dec 2026: the closed reason `no-git`, from git_exe() answering nothing')
def k2914(c):
    _reason_case(c, {'clone, no git': ('clone', {'git': False}, 'no-git', 'Git n’est pas installé (https://git-scm.com) : utilisez l’archive des données.'),
                     'adopt, no git': ('adopt', {'git': False, 'files': ('x.txt',)}, 'no-git', 'Git n’est pas installé sur cet ordinateur (https://git-scm.com).')})


@case('K2915', 'Clone and adoption of the data repository: an address the launcher refuses (REMOTE_RE) is `reason: url`, `message` (REMOTE_HELP) unchanged (BUGS, 23 Dec 2026)', 'K', static=True, tags=('launcher',),
      rule='BUGS, 23 Dec 2026: the closed reason `url`, from the address refused before any git command')
def k2915(c):
    _reason_case(c, {'clone, bad address': ('clone', {'url': 'ftp://hote.example.test/x'}, 'url', 'Adresse invalide'),
                     'adopt, bad address': ('adopt', {'url': 'ftp://hote.example.test/x', 'files': ('x.txt',)}, 'url', 'Adresse invalide')})


@case('K2916', 'Clone and adoption of the data repository: an unknown failure has NO `reason` (the screen says « see the black window »), a success none either, and the answer holds nothing but what it held, `reason` added when it is known (BUGS, 23 Dec 2026)', 'K', static=True, tags=('launcher',),
      rule='BUGS, 23 Dec 2026: no invented reason; the closed list is {access, not-found, not-empty, no-git, url}')
def k2916(c):
    sys.path.insert(0, str(c.root / 'tools'))
    (st, out), _, _, _ = _clone_play('clone', text='something else entirely.')
    (_, ok), _, _, _ = _clone_play('clone', rc=0)
    (_, dry), _, _, _ = _clone_play('adopt', body={'dry': True}, files=('x.txt',))
    c.eq((st, 'reason' in out, out['ok'], out['message'].startswith('something else entirely.')), (200, False, False, True), 'an unknown failure: no `reason`, the cleaned text of git in `message`', what='unknown')
    c.eq(ok, {'ok': True, 'message': 'Données récupérées.'}, 'a success is the same two keys as before, no `reason`', what='success')
    c.eq('reason' in dry, False, 'a dry run of the adoption has no `reason`', what='dry')
    D = importlib.import_module('data_sync')
    codes = {code for code, _, _ in D.FAULT_REASONS}
    c.eq(codes, {'access', 'not-found', 'not-empty', 'no-git', 'url'}, 'the closed list of the reasons is the five agreed ones', what='list')
    c.eq(D.with_reason({'ok': False, 'message': 'x', 'reason': 'other'}).get('reason'), 'other', 'a reason already given is left alone', what='kept')


# K2840: the launcher opens no connection to a host that is in no closed table. The scan reads the SYNTAX TREE of tools/*.py, tools/regen/*.py and tools/route_engine/*.py (never the text): a host written as a
# literal (a bare name or an address) that is passed to a network call, or assigned to a constant named ...HOST, ...HOSTS, ...URL or ...URLS, must be in a table that the launcher reads or in the closed list of
# exemptions below (each with its REASON; the list only shrinks). LIMITS, said here: a host built at run time (a variable, the environment, a configuration, a page) is not seen: it is a host of the
# user or of the instance (the group `config`/`user` of the view of the sites), never one that the code writes; the loopback is never a host of the suite; I123 (Essais) reads the literals that BEGIN with http(s)://.
_K2840_CALLS = {'urlopen', 'Request', 'urlretrieve', 'download', '_download', 'GET', 'open', 'get', 'post', 'fetch', 'import_rad', 'wait_for', 'run', 'Popen', 'call', 'check_call', 'check_output',
                'HTTPSConnection', 'HTTPConnection', 'create_connection', 'getaddrinfo', 'gethostbyname', 'gethostbyname_ex'}      # a literal ADDRESS (https://host/...) in the arguments of these is a host that is opened
_K2840_BARE = {'import_rad', 'HTTPSConnection', 'HTTPConnection', 'create_connection', 'getaddrinfo', 'gethostbyname', 'gethostbyname_ex'}      # and a literal NAME alone (`'host.tld'`) is one only in these (d.get('a.b') is not a host)
_K2840_FILES = {'ai', 'avi', 'bat', 'bin', 'cfg', 'cmd', 'css', 'csv', 'dat', 'db', 'dll', 'exe', 'geojson', 'gz', 'htm', 'html', 'ico', 'ini', 'jpeg', 'jpg', 'js', 'json', 'jsonl', 'kml', 'lock', 'log', 'map', 'md', 'ndjson',
                'part', 'pbf', 'pdf', 'png', 'ps1', 'py', 'sh', 'sqlite', 'svg', 'tar', 'tmp', 'toml', 'tsv', 'ttf', 'txt', 'webp', 'whl', 'woff', 'woff2', 'xls', 'xlsx', 'xml', 'yaml', 'yml', 'zip', 'zst'}
_K2840_NAME = re.compile(r'(?:HOST|HOSTS|URL|URLS)$')
_K2840_BARE_RE = re.compile(r'[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)+', re.I)
# the hosts that the scan finds and that are in no table, one line each with the REASON (closed: a host leaves it when it enters a table or when the code that writes it is gone; the ceiling only goes down)
_K2840_EXEMPT = {
    'creativecommons.org': 'a link: the licence of the VATSpy sectors, written in the file that the page reads (tools/vatspy.py LICENCE_URL); nothing is requested from it',
    'github.com': 'a link: the repository of the VATSpy sectors, written in the file that the page reads (tools/vatspy.py REPO_URL); the requests go to the hosts of vatspy.HOSTS',
    'cdn.jsdelivr.net': 'build: tools/build_aero_zones.py, an authoring tool run by hand (Natural Earth contours); the launcher never imports it',
    'davidmegginson.github.io': 'build: tools/build_airports_extract.py, an authoring tool run by hand (OurAirports); the launcher never imports it',
    'ourairports.com': 'build: tools/build_airports_extract.py, an authoring tool run by hand (OurAirports); the launcher never imports it',
    'download.geonames.org': 'build: tools/update_cities_geonames.py, an authoring tool run by hand (GeoNames cities); the launcher never imports it',
    'www.python.org': 'build: the package builder (tools/pkg_lock.py, pkg_relock.py HOSTS, the embeddable Python), run by the maintainer through publish_dist.py; the launcher never imports it',
}
_K2840_CEILING = 7


def _k2840_host(s, bare):
    """The host (lowercase) of a literal address, or of a literal name when `bare`; None for anything else (a sentence, a file name, an address in digits, the loopback)."""
    import urllib.parse
    s = s.strip()
    if not s or any(ch.isspace() for ch in s):
        return None
    if re.match(r'https?://', s, re.I):
        try:
            h = urllib.parse.urlsplit(s).hostname
        except ValueError:
            return None
    elif bare:
        h = s
    else:
        return None
    if not h or not _K2840_BARE_RE.fullmatch(h):
        return None
    tld = h.rsplit('.', 1)[1].lower()
    return h.lower() if tld.isalpha() and len(tld) >= 2 and tld.lower() not in _K2840_FILES else None


def _k2840_scan(sources):
    """{ host: ['file:line what', ...] } of the hosts written in `sources` ({ path: text }): by ast, the docstrings out, the files that do not parse skipped."""
    import ast
    import warnings
    out = {}
    for rel, text in sorted(sources.items()):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                tree = ast.parse(text)
        except (SyntaxError, ValueError):
            continue
        docs = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body
                and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant) and isinstance(n.body[0].value.value, str)}

        def strings(node):
            return [s for s in ast.walk(node) if isinstance(s, ast.Constant) and isinstance(s.value, str) and id(s) not in docs]
        for n in ast.walk(tree):
            if isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value is not None:
                names = [t.id if isinstance(t, ast.Name) else t.attr for t in (n.targets if isinstance(n, ast.Assign) else [n.target]) if isinstance(t, (ast.Name, ast.Attribute))]
                if any(_K2840_NAME.search(x) for x in names):
                    for s in strings(n.value):
                        h = _k2840_host(s.value, True)
                        if h:
                            out.setdefault(h, []).append(f'{rel}:{s.lineno} constant {names[0]}')
            elif isinstance(n, ast.Call):
                f = n.func
                name = f.attr if isinstance(f, ast.Attribute) else getattr(f, 'id', '')
                if name in _K2840_CALLS:
                    for a in [*n.args, *(k.value for k in n.keywords)]:
                        for s in strings(a):
                            h = _k2840_host(s.value, name in _K2840_BARE)
                            if h:
                                out.setdefault(h, []).append(f'{rel}:{s.lineno} call {name}')
    return out


def _k2840_known():
    """The hosts of the tables that the launcher reads: every table of tools/net_hosts.py (its capitals: dicts, tuples, sets), the publishers (aip.sources.HOSTS), the chart cache, the procedures of the SIA, the
    sectors (vatspy) and the relay of the pages (launch.NET_HOSTS): read NOW from the live tables, never copied."""
    sys.path.insert(0, str(ROOT / 'tools'))
    N = importlib.import_module('net_hosts')
    L = importlib.import_module('launch')
    tables = [v for k, v in vars(N).items() if k.isupper() and isinstance(v, (dict, tuple, list, set, frozenset))]
    tables += [N.publishers(), importlib.import_module('chart_cache').HOSTS, importlib.import_module('proc_sia').SIA_HOSTS, importlib.import_module('vatspy').HOSTS, L.NET_HOSTS]
    out = set()
    for t in tables:
        for h in t:
            h = _k2840_host(str(h), True)
            if h:
                out.add(h)
    return out


def _k2840_tree():
    """{ path: text } of tools/*.py, tools/regen/*.py and tools/route_engine/*.py (the test files out)."""
    srcs = {}
    for d in ('tools', 'tools/regen', 'tools/route_engine'):
        for p in sorted((ROOT / d).glob('*.py')):
            if not p.name.startswith('test_'):
                srcs[p.relative_to(ROOT).as_posix()] = p.read_text(encoding='utf-8', errors='replace')
    return srcs


@case('K2840', 'The launcher opens no connection to a host that is in no closed table: every host written as a literal and passed to a network call (urlopen, Request, http.client, create_connection, a git verb, import_rad...) or '
      'assigned to a constant named ...HOST, ...HOSTS, ...URL, ...URLS, in tools/*.py, tools/regen/*.py and tools/route_engine/*.py, is in a table of the launcher (net_hosts, aip.sources, chart_cache, proc_sia, vatspy, '
      'launch.NET_HOSTS) or in the closed list of exemptions of this case (each with its reason; it only shrinks); the host of Overpass is read by ground.py from net_hosts.GROUND_FETCH, never written there; the scan turns RED '
      'on a new host written in a source and on Overpass taken out of its table', 'K', static=True, tags=('launcher', 'security'),
      rule='Sécurisation and the ergonomist, 23 Dec 2026 (overpass-api.de was read by itself by the launcher, in a constant HOST, and in no table: I123 reads the literals that begin with https:// only): « aucune ouverture réseau du lanceur vers un hôte absent des tables »')
def k2840(c):
    sys.path.insert(0, str(c.root / 'tools'))
    N = importlib.import_module('net_hosts')
    known = _k2840_known()
    c.ok(len(known) >= 40, len(known), 'the tables are read and are not empty (a table that was moved would make every host look unknown)', what='tables read')
    found = _k2840_scan(_k2840_tree())
    c.ok(len(found) >= 25, len(found), 'the scan reads the syntax trees of the three folders (it sees a few dozens of hosts)', what='scan alive')
    unlisted = {h: v[:3] for h, v in sorted(found.items()) if h not in known and h not in _K2840_EXEMPT}
    c.eq(unlisted, {}, 'every host that the launcher\'s code writes for a network call or a constant HOST/URL is in a closed table or exempt with its reason (a new host needs its line in net_hosts, with its usage)', what='hosts in no table')
    c.eq(sorted(h for h in _K2840_EXEMPT if h not in found or h in known), [], 'an exemption that the code no longer writes, or whose host has entered a table, LEAVES the list', what='stale exemptions')
    c.ok(all(isinstance(w, str) and len(w) > 12 for w in _K2840_EXEMPT.values()) and len(_K2840_EXEMPT) <= _K2840_CEILING, f'{len(_K2840_EXEMPT)} <= {_K2840_CEILING}', 'every exemption has its reason, and the list never grows (the ceiling only goes down)', what='exemptions closed')
    # Overpass: the host of ground.py comes from the closed table, and is written nowhere else in the folder
    G = importlib.import_module('regen.ground')
    c.ok(list(N.GROUND_FETCH) == [G.HOST] and G.URL.startswith(f'https://{G.HOST}/') and G.HOST in N.USAGE and G.HOST in known, G.HOST, 'ground.py reads its host from net_hosts.GROUND_FETCH (one source of truth), which USAGE carries', what='ground host')
    c.eq(sorted(f for f, v in ((rel, [x for x in found.get(G.HOST, []) if x.startswith(rel + ':')]) for rel in _k2840_tree()) if v), [], 'the host of Overpass is written in no source of the folders: only in its table', what='no copy of the host')
    # RED, proved: a host written in a source (as Overpass was) that is in no table is found, in every form the scan reads; what is not a host is not
    newhost = {'tools/zz_const.py': "import urllib.request\nNEW_HOST = 'brand-new.example.org'\nurllib.request.urlopen('https://' + NEW_HOST)\n",
               'tools/zz_call.py': "import urllib.request\nurllib.request.urlopen('https://second-new.example.org/x')\n",
               'tools/zz_conn.py': "import http.client, socket\nhttp.client.HTTPSConnection('third-new.example.org')\nsocket.create_connection(('fourth-new.example.org', 443))\n",
               'tools/zz_git.py': "import subprocess\nsubprocess.run(['git', 'clone', 'https://fifth-new.example.org/r.git'])\n",
               'tools/zz_url.py': "class P:\n    API_URL = f'https://sixth-new.example.org/v1/{1}'\n"}
    got = _k2840_scan(newhost)
    c.eq(sorted(got), ['brand-new.example.org', 'fifth-new.example.org', 'fourth-new.example.org', 'second-new.example.org', 'sixth-new.example.org', 'third-new.example.org'],
         'RED: a new host written as a constant HOST, as an address in a call, in http.client, in create_connection, in a git verb, or in an f-string constant URL is found', what='red, new host')
    c.ok(all(h not in known and h not in _K2840_EXEMPT for h in got), sorted(got), 'and none of them is in a table or in the exemptions: the case would fail on each', what='red, unlisted')
    quiet = {'tools/zz_ok.py': '"""doc: https://doc.example.org/"""\nimport urllib.request\nx = d.get("user.name")\nurllib.request.urlopen("http://127.0.0.1:8773/x")\ny = open("data.json")\nTEXT = "see regen.proc"\n'}
    c.eq(_k2840_scan(quiet), {}, 'a docstring, a key such as user.name, the loopback and a file name are not hosts', what='no false alarm')
    # RED, proved: the old form of ground.py (the host written in a constant), with Overpass taken out of its table, is found; with the table it is not
    old = {'tools/regen/ground.py': "HOST = 'overpass-api.de'\nURL = f'https://{HOST}/api/interpreter?data='\nGET = lambda u: urllib.request.urlopen(u)\n"}
    saved = (dict(N.GROUND_FETCH), dict(N.USAGE))
    try:
        c.eq(sorted(h for h in _k2840_scan(old) if h not in _k2840_known()), [], 'with Overpass in its table, the old form of ground.py is accepted (the table is what makes it known)', what='table in')
        N.GROUND_FETCH.clear()
        N.USAGE.pop('overpass-api.de', None)
        c.eq(sorted(h for h in _k2840_scan(old) if h not in _k2840_known()), ['overpass-api.de'], 'RED: with Overpass taken out of its table (net_hosts.GROUND_FETCH and its usage), the host written by ground.py is found in no table', what='red, overpass out')
    finally:
        N.GROUND_FETCH.clear()
        N.GROUND_FETCH.update(saved[0])
        N.USAGE.clear()
        N.USAGE.update(saved[1])
    c.ok('overpass-api.de' in _k2840_known(), 'restored', 'the tables are put back: nothing of the test stays', what='restored')


@case('K2735', 'Security audit (BUGS SOG, 23 Dec 2026): the IVAO discovery document is followed only to `ivao.aero` — the authorization, token and revocation points must be https on `ivao.aero` or `*.ivao.aero` (exact host, no credentials, no port but 443, no fragment, no backslash), else `ivao_oidc_meta` refuses BEFORE anything is asked or kept (no request to the named host, nothing cached, the sign-in and the revocation answer with the constant sentence and the code `network`, no pending sign-in); a document whose points are on api.ivao.aero / opensso.ivao.aero passes',
      'K', static=True, tags=('launcher',),
      rule='Audit launch.py 23 Dec 2026 (Sécurisation, R2): the secret and the code go to the host that the discovery names — only IVAO\'s own')
def k2735(c):
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    tmp = Path(tempfile.mkdtemp(prefix='sog-k2735-'))
    kept = L.SECRETS, L.NO_REDIRECT_OPEN, dict(L._ivao_oidc)
    doc, seen = {}, []

    class Resp:
        def read(self):
            return json.dumps(doc).encode()

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake(req, timeout=20, what=''):
        seen.append(req.full_url)
        return Resp()
    good = {'authorization_endpoint': 'https://opensso.ivao.aero/authorize', 'token_endpoint': 'https://api.ivao.aero/oauth/token', 'revocation_endpoint': 'https://api.ivao.aero/oauth/revoke'}
    bad = ['https://evil.example/x', 'https://ivao.aero.evil.example/x', 'https://evilivao.aero/x', 'https://ivao.aero@evil.example/x', 'http://api.ivao.aero/x',
           'https://api.ivao.aero:8443/x', 'https://api.ivao.aero/x#f', 'https://api.ivao.aero\\@evil.example/x', 'https://API.ivao.aero/x', '/x']
    refused, leaks, started = [], [], []
    try:
        L.SECRETS, L.NO_REDIRECT_OPEN = str(tmp), fake
        (tmp / 'ivao_oauth.json').write_text(json.dumps({'clientId': 'cid', 'clientSecret': 'S3CRET', 'discovery': 'https://api.ivao.aero/.well-known/openid-configuration'}), encoding='utf-8')
        for key in good:
            for url in bad:
                L._ivao_oidc.update(meta=None, at=0.0, pending={})
                seen.clear()
                doc.clear()
                doc.update(good, **{key: url})
                try:
                    L.ivao_oidc_meta('https://api.ivao.aero/.well-known/openid-configuration')
                    refused.append((key, url, 'passed'))
                except ValueError:
                    pass
                if L._ivao_oidc['meta'] or seen != ['https://api.ivao.aero/.well-known/openid-configuration']:
                    leaks.append((key, url, 'cached or asked', seen[1:]))
                if key != 'authorization_endpoint':
                    continue
                answer = L.ivao_oauth_start('d1', 'https://relay/__relay/ivao/callback')
                started.append((url, answer.get('ok'), answer.get('code'), len(L._ivao_oidc['pending'])))
        L._ivao_oidc.update(meta=None, at=0.0, pending={})
        seen.clear()
        doc.clear()
        doc.update(good, revocation_endpoint='https://evil.example/revoke')
        rv = L.ivao_oauth_revoke('RT-long-enough')
        c.ok(rv == {'ok': True, 'revoked': False} and seen == ['https://api.ivao.aero/.well-known/openid-configuration'], str((rv, seen)), 'a revocation point on another host is never asked (the token is not sent there)')
        L._ivao_oidc.update(meta=None, at=0.0, pending={})
        doc.clear()
        doc.update(good)
        meta = L.ivao_oidc_meta('https://api.ivao.aero/.well-known/openid-configuration')
        L._ivao_oidc.update(meta=None, at=0.0, pending={})
        doc.pop('revocation_endpoint')
        no_rev = L.ivao_oidc_meta('https://api.ivao.aero/.well-known/openid-configuration')
    finally:
        L.SECRETS, L.NO_REDIRECT_OPEN = kept[0], kept[1]
        L._ivao_oidc.clear()
        L._ivao_oidc.update(kept[2])
    c.eq(refused, [], 'each of the three points on another host, in http, with a port, an identifier, a fragment or a backslash is refused', what='points that passed')
    c.eq(leaks, [], 'a refusal asks nothing of the named host and keeps nothing', what='request or cache after a refusal')
    c.eq(sorted({(a, b) for _, a, b, _ in started}), [(False, 'network')], 'the sign-in on a refused document answers the constant refusal (code network)', what='sign-in refused')
    c.eq(sum(n for *_, n in started), 0, 'no sign-in is left pending by a refusal', what='pending')
    c.eq(meta, good, 'a document whose points are on api.ivao.aero / opensso.ivao.aero passes', what='good document')
    c.eq(no_rev.get('revocation_endpoint'), '', 'the revocation point stays optional (absent: no revocation)', what='no revocation point')


@case('K2736', 'Security audit (BUGS SOG, 23 Dec 2026): every `fetch` of shared/mission_core/core.js that carries a header SET BY THE PILOT (the report sending: `config.header` = X-API-Key or Authorization) says `redirect: \'error\'` — Fetch strips only `Authorization` when a redirection leaves the host, so an `X-API-Key` would follow it to ANOTHER host; the constant-header fetch to the launcher is left alone; the check itself is proved by a copy of the file with the line removed',
      'K', static=True, tags=('launcher',),
      rule='Audit launch.py/core.js 23 Dec 2026 (Sécurisation), written agreement of FEATURES (option a): « redirect: \'error\' » on the report sending')
def k2736(c):
    src = (c.root / 'shared' / 'mission_core' / 'core.js').read_text(encoding='utf-8')

    def calls(text):
        out = []
        for m in re.finditer(r'\bfetch\(', text):
            depth, i = 0, m.end() - 1
            while i < len(text):
                depth += (text[i] == '(') - (text[i] == ')')
                i += 1
                if depth == 0:
                    break
            out.append(text[m.start():i])
        return out

    def unsafe(text):
        """The fetch calls that hand a variable `headers` (not an object literal of constants) and do not refuse a redirection."""
        return [x[:60] for x in calls(text) if re.search(r'\bheaders\s*[,}]|headers\s*:\s*[^\s{]', x) and "redirect: 'error'" not in x]

    found = [x for x in calls(src) if re.search(r'\bheaders\s*[,}]', x)]
    c.ok(len(found) >= 1 and 'config.header' in src, len(found), 'the sending of the report (headers from config.header) is found: the check is not empty')
    c.eq(unsafe(src), [], 'every fetch that carries a header of the pilot refuses a redirection (redirect: \'error\')', what='fetch without redirect: error')
    c.ok(unsafe(src.replace("redirect: 'error'", '')) != [], 'the same check on a copy without the line is RED', 'the check holds the line')


def _nature_run(c):
    """The nature of an aerodrome, by the real entries: `AeroSources.geojson` reads an invented openAIP layer (one airport per type 0..13 and five odd ones), `SiaBase.zoneBodies` writes `aerodromes.json` and `aeroindex.json` of the zone, `SiaBase.aeroIndex` meets records that carry a nature that is not of the list. Run in Node on the real files; None where Node is not here."""
    from cases.aerodb import _magvar_run
    return _magvar_run(c, r"""
const W = load(['shared/carto/aero_zones_geo.js', 'shared/aero_zones.js', 'shared/carto/aero_symbols.js', 'shared/aero_sources.js', 'shared/sia_base.js']);
const L = 'ABCDEFGHIJKLMN';
const feat = (icao, type) => ({ type: 'Feature', properties: { _id: icao.toLowerCase(), icaoCode: icao, name: 'INVENTED ' + icao, type, trafficType: 0, private: false, elevation: { value: 100, unit: 0 } }, geometry: { type: 'Point', coordinates: [7.5, 46.5] } });
const rows = []; for (let t = 0; t <= 13; t++) rows.push(['XXT' + L[t], t]);
rows.push(['XXQS', '8'], ['XXQN', null], ['XXQU', 99], ['XXQF', 8.5], ['XXQM', -1]);
const ads = W.AeroSources.geojson({ type: 'FeatureCollection', features: rows.map(r => feat(...r)) }, 'xx_apt.geojson').aero.aerodromes;
const bodies = W.SiaBase.zoneBodies('xx', { airspaces: [], aero: { aerodromes: ads, navaids: [], points: [], vrp: [], airways: [], obstacles: [] }, obstacleMax: {}, moraCells: [] }, { cycle: '2026-10-29', cities: [] });
const doc = x => JSON.parse(JSON.stringify(x)).data;
const stored = Object.fromEntries(doc(bodies.aerodromes).map(a => [a.icao, 'nature' in a ? a.nature : '(absent)']));
const idx = doc(bodies.aeroindex), col = idx.fields.indexOf('nature');
const bad = W.SiaBase.aeroIndex(['ferme', 'bogus', 'constructor', {}, 8, 'FERME', ''].map((nature, i) => ({ icao: 'XXZ' + L[i], name: 'A', lat: 1, lon: 1, type: 'AD', nature }))
  .concat([{ icao: 'XXZN', name: 'A', lat: 1, lon: 1, type: 'AD' }]));
console.log(JSON.stringify({
  table: W.AeroSources.AERO_NATURE, fields: idx.fields,
  type: Object.fromEntries(ads.map(a => [a.icao, a.type])), nature: Object.fromEntries(ads.map(a => [a.icao, 'nature' in a ? a.nature : '(absent)'])), stored,
  index: Object.fromEntries(idx.rows.map(r => [r[0], r[col]])), hostile: Object.fromEntries(bad.rows.map(r => [r[0], r[bad.fields.indexOf('nature')]]))
}));
""")


@case('K2737', 'The nature of an aerodrome, the closed one (the ergonomist, 23 Dec 2026): an openAIP airport of type 8 (closed) is written `nature: ferme` by the reader of the page (`AeroSources.geojson`), from the ONE closed table `AeroSources.AERO_NATURE` (openAIP code → nature); the ordinary types (0, 2, 3, 9) carry NO `nature` (the field is absent), the heliports (4, 7 → HP) and the military (5 → MIL) are unchanged, an unknown or non-integer type (99, -1, 8.5, the text « 8 », null) gives no nature, never a guessed one; the field reaches `aerodromes.json` AND, as the LAST column of `aeroindex.json`, the index; a record whose nature is not of the table is written `null` in the index',
      'K', static=True, tags=('aerodb',),
      rule='the ergonomist, 23 Dec 2026 (arbitration of BUGS): `type` stays AD / HP / MIL, one more attribute `nature` is written by the reader alone, a closed list; AeroDB serves `natureOf` / `natureWord` from the constant `AeroSources.AERO_NATURE` and reads the column of the light index; a base built before the field reads « without nature », no reader requires it. Reader entered by `AeroSources.geojson`, writers by `SiaBase.zoneBodies` / `SiaBase.aeroIndex`, in Node on the real files (invented airports XX*, no network): skipped when Node is not here.')
def k2737(c):
    out = _nature_run(c)
    if out is None:
        return
    L = 'ABCDEFGHIJKLMN'
    absent = '(absent)'
    c.eq(out.get('table', {}).get('8'), 'ferme', 'the table of the closed list has the entry 8 → ferme', what='table')
    plain = {str(t): out.get('table', {}).get(str(t)) for t in (0, 2, 3, 9, 4, 5, 7)}
    c.eq(plain, {k: None for k in plain}, 'the ordinary aerodromes (0, 2, 3, 9), the heliports (4, 7) and the military (5) are not in the table', what='plain')
    ids = {t: 'XXT' + L[t] for t in (0, 2, 3, 9, 4, 5, 7, 8)}
    odd = ['XXQS', 'XXQN', 'XXQU', 'XXQF', 'XXQM']
    want = {ids[8]: 'ferme', **{ids[t]: absent for t in (0, 2, 3, 9, 4, 5, 7)}, **{k: absent for k in odd}}
    pick = lambda d: {k: d.get(k) for k in want}
    c.eq(pick(out.get('nature', {})), want, 'the reader writes `nature: ferme` for the type 8 and nothing for the others (field absent): the ordinary, the heliports, the military, and the unknown or odd types (99, -1, 8.5, « 8 », null)', what='reader')
    c.eq(pick(out.get('type', {})), {**{ids[t]: 'AD' for t in (0, 2, 3, 9, 8)}, ids[4]: 'HP', ids[7]: 'HP', ids[5]: 'MIL', **{k: 'AD' for k in odd}}, 'the common `type` is unchanged: AD, HP for 4 and 7, MIL for 5', what='type')
    c.eq(pick(out.get('stored', {})), want, 'aerodromes.json of the zone keeps the field as the reader wrote it', what='stored')
    c.eq(out.get('fields', [])[-1:], ['nature'], 'the light index has `nature` as its LAST column (after `type`)', what='column')
    c.eq(pick(out.get('index', {})), {k: (v if v != absent else None) for k, v in want.items()}, 'aeroindex.json: the code of the table for the closed aerodrome, null for every other', what='index')
    c.eq(out.get('hostile'), {'XXZA': 'ferme', 'XXZB': None, 'XXZC': None, 'XXZD': None, 'XXZE': None, 'XXZF': None, 'XXZG': None, 'XXZN': None},
         'a record that carries a nature outside the table (« bogus », « constructor », an object, a number, « FERME », empty) is written null in the index; the code of the table is kept; a record with none gets null', what='hostile')


@case('K2738', 'The nature of an aerodrome, the rest of the closed list (the ergonomist, 23 Dec 2026): `AeroSources.AERO_NATURE` is EXACTLY the closed list — 1 → planeur, 6 → ulm, 8 → ferme, 10 → hydro, 11 and 12 → piste, 13 → altiport, a code more or less turns it red — and the reader writes `nature` from it for every one of them, the ordinary types (0, 2, 3, 9) and the heliports and military (4, 7, 5) staying without a nature; the nature of each reaches `aerodromes.json` and the last column of `aeroindex.json`',
      'K', static=True, tags=('aerodb',),
      rule='the ergonomist, 23 Dec 2026: a closed list written by the reader alone (ulm 6, planeur 1, piste 11 and 12, altiport 13, hydro 10, ferme 8; the ordinary aerodromes 0, 2, 3, 9 have none; an unknown type has none, never a guessed one); the names are CODES, the labels in four languages are the business of the screens that read AeroDB `natureOf`. In Node on the real files like K2737 (invented airports XXT*, no network): skipped when Node is not here.')
def k2738(c):
    out = _nature_run(c)
    if out is None:
        return
    L = 'ABCDEFGHIJKLMN'
    closed = {'1': 'planeur', '6': 'ulm', '8': 'ferme', '10': 'hydro', '11': 'piste', '12': 'piste', '13': 'altiport'}
    c.eq(out.get('table'), closed, 'the table is exactly the closed list of the decision: seven codes of openAIP, six natures (`piste` for 11 and 12)', what='table')
    ids = {t: 'XXT' + L[t] for t in range(14)}
    want = {ids[t]: closed.get(str(t), '(absent)') for t in range(14)}
    c.eq({k: out.get('nature', {}).get(k) for k in want}, want, 'the reader writes the nature of the table for 1, 6, 8, 10, 11, 12 and 13, and nothing (field absent) for 0, 2, 3, 4, 5, 7 and 9', what='reader')
    c.eq({k: out.get('stored', {}).get(k) for k in want}, want, 'aerodromes.json keeps the nature as the reader wrote it', what='stored')
    c.eq({k: out.get('index', {}).get(k) for k in want}, {k: (v if v != '(absent)' else None) for k, v in want.items()}, 'the last column of aeroindex.json carries the code of the table, null for the aerodromes without nature', what='index')
    heli = {ids[4]: 'HP', ids[7]: 'HP', ids[5]: 'MIL', ids[6]: 'AD', ids[1]: 'AD', ids[13]: 'AD'}
    c.eq({k: out.get('type', {}).get(k) for k in heli}, heli, 'the common `type` does not change with the nature: AD for the ulm, the glider and the altiport, HP for the heliports, MIL for the military', what='type')
    odd = {k: out.get('nature', {}).get(k) for k in ('XXQS', 'XXQN', 'XXQU', 'XXQF', 'XXQM')}
    c.eq(odd, {k: '(absent)' for k in odd}, 'an unknown or non-integer type (« 8 », null, 99, 8.5, -1) has no nature', what='odd')


def _zip_blob(names, body=b'x'):
    """A zip built in memory: one stored entry per name (the fixtures of K2956-K2958, invented)."""
    import io
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_STORED) as z:
        for n in names:
            z.writestr(n, body)
    return buf.getvalue()


def _zip_bare_record(count, cd_size):
    """A zip that is only its end-of-directory record, announcing `count` entries and a directory of `cd_size` bytes (nothing else: a hostile zip that costs 22 bytes)."""
    import struct
    return b'PK\x05\x06' + struct.pack('<HHHHIIH', 0, 0, count, count, cd_size, 0, 0)


@case('K2956', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, zip openings): `zip_guard.open_zip_bytes(data)` opens a zip received in memory with EXACTLY the checks of `open_zip(path)` — the entry count and the directory size of the end record, read before the directory is built, over MAX_MEMBERS or CD_MAX is `BadZipFile(\'trop de membres\')` — and a normal zip is opened as before; the same bytes get the same verdict by path and in memory',
      'K', static=True, tags=('launcher',),
      rule='Ergonomist via the relay, 23 Dec 2026: « tout fichier tiers est une entrée non fiable » — the zips read by the launcher open through tools/zip_guard before any other use. The guard took a path only; the zip of GeoNames arrives in memory (urlopen().read()), and writing it to disk to open it would add a file and a window. One sister function, no new rule: the same bounds, read by the same code on a file object')
def k2956(c):
    import tempfile
    import zipfile
    sys.path.insert(0, str(c.root / 'tools'))
    import zip_guard
    opener = getattr(zip_guard, 'open_zip_bytes', None)
    c.ok(opener is not None, 'open_zip_bytes', 'the guard has its function for a zip in memory')
    small = _zip_blob(['a.txt', 'b.txt', 'c.txt'])
    six = _zip_blob([f'm{i}.txt' for i in range(6)])
    bare = _zip_bare_record(65535, 0xFFFFFFF0)                      # no entries at all, but a directory announced at 4 GB
    notzip = b'not a zip at all' * 10
    keep = (zip_guard.MAX_MEMBERS, zip_guard.CD_MAX)

    def verdict(open_one, blob):
        try:
            with open_one(blob) as z:
                return 'opened ' + str(len(z.namelist()))
        except zipfile.BadZipFile as e:
            return 'refused ' + str(e)

    got = {}
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            def by_path(blob):
                p = os.path.join(td, 'z.zip')
                with open(p, 'wb') as f:
                    f.write(blob)
                return zip_guard.open_zip(p)
            for bounds in ((200000, 64 * 1024 * 1024), (5, 64 * 1024 * 1024), (200000, 100)):
                zip_guard.MAX_MEMBERS, zip_guard.CD_MAX = bounds
                for name, blob in (('small', small), ('six', six), ('bare', bare), ('notzip', notzip)):
                    mem = verdict(opener, blob) if opener else 'missing'
                    got[(bounds, name)] = (mem, verdict(by_path, blob))
    finally:
        zip_guard.MAX_MEMBERS, zip_guard.CD_MAX = keep
    differ = {k: v for k, v in got.items() if v[0] != v[1]}
    c.eq(differ, {}, 'a zip in memory gets the verdict of the same bytes in a file, whatever the bounds (the entries: bounds and blob, then the verdict in memory and by path)', what='same verdict')
    big = (200000, 64 * 1024 * 1024)
    c.eq((got[(big, 'small')][0], got[(big, 'six')][0], got[(big, 'bare')][0]), ('opened 3', 'opened 6', 'refused trop de membres'), 'with the real bounds: a normal zip opens, a directory announced at 4 GB is refused by the guard (not by the library), before the directory is read', what='real bounds')
    c.eq((got[((5, 64 * 1024 * 1024), 'six')][0], got[((200000, 100), 'small')][0]), ('refused trop de membres', 'refused trop de membres'), 'one entry over MAX_MEMBERS, or a directory over CD_MAX: refused, with the message of the guard', what='both bounds')


@case('K2957', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, zip openings): the zip of GeoNames that `update_cities_geonames.rows_of` receives in memory goes through the guard of tools/zip_guard before the directory is built — a zip over the bounds makes `main` stop with a message on the error output and a non-zero exit code, the CSV left as it was and no trace; a normal zip is still read',
      'K', static=True, tags=('launcher',),
      rule='Ergonomist via the relay, 23 Dec 2026: « tout fichier tiers est une entrée non fiable ». tools/update_cities_geonames.py:34 built `zipfile.ZipFile(io.BytesIO(data))` on what the site answered: the directory (up to millions of entries) is built in memory before any check. The fixtures are zips built here and a fake `urlopen` (no network); the real `rows_of` and `main`')
def k2957(c):
    import contextlib
    import importlib
    import io
    import tempfile
    sys.path.insert(0, str(c.root / 'tools'))
    import zip_guard
    saved_out = sys.stdout
    sys.stdout = io.TextIOWrapper(io.BytesIO(), encoding='utf-8')             # the tool reconfigures stdout when imported
    try:
        U = importlib.import_module('update_cities_geonames')
    finally:
        sys.stdout = saved_out
    row = '\t'.join(['1', 'Ville', 'Ville', '', '-21.1', '55.5', 'P', 'PPL', 'RE', '', '', '', '', '', '1234'])
    good = _zip_blob(['RE.txt'], (row + '\n').encode())
    hostile = _zip_blob(['RE.txt'] + [f'x{i}.txt' for i in range(5)], (row + '\n').encode())
    asked = []

    class Reply:
        def __init__(self, blob):
            self.blob = blob

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return self.blob

    def fake(blob):
        def urlopen(url, timeout=None):
            asked.append(url if isinstance(url, str) else url.full_url)
            if not asked[-1].startswith('https://download.geonames.org/'):
                raise AssertionError('a request to another host: ' + asked[-1])
            return Reply(blob)
        return urlopen

    def run(blob, args=('RE',)):
        out, err, code = io.StringIO(), io.StringIO(), None
        kept = (U.urllib.request.urlopen, U.CSV, zip_guard.MAX_MEMBERS)
        try:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                U.CSV = os.path.join(td, 'villes.csv')
                before = b'"name","lat","lon","population","country","geonameid"\n"Old","1","2","5","FR","9"\n'
                with open(U.CSV, 'wb') as f:
                    f.write(before)
                U.urllib.request.urlopen = fake(blob)
                zip_guard.MAX_MEMBERS = 5
                try:
                    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                        U.main(list(args))
                except SystemExit as e:
                    code = e.code if e.code is not None else 0
                except Exception as e:                                         # a trace: the case says which
                    code = 'raised ' + type(e).__name__
                with open(U.CSV, 'rb') as f:
                    after = f.read()
        finally:
            U.urllib.request.urlopen, U.CSV, zip_guard.MAX_MEMBERS = kept
        return code, err.getvalue(), after == before, after
    code, err, untouched, _ = run(hostile)
    c.ok(isinstance(code, int) and code != 0, repr(code), 'a zip over the bounds: the tool stops with a non-zero exit code (not a trace, not a success)')
    c.ok(untouched and err.strip() != '' and 'Traceback' not in err, repr((untouched, err[:120])), 'the CSV is as it was and a message is on the error output')
    code, err, untouched, after = run(good)
    c.ok(code is None and not untouched and b'"Ville"' in after and b'"Old"' in after, repr((code, after[:200])), 'a normal zip is still read: the rows of the country are added, those of the other countries kept')
    c.eq(sorted(set(asked)), ['https://download.geonames.org/export/dump/RE.zip'], 'the only address asked is the one of the site (the fake answered; no network)', what='hosts')


@case('K2958', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, zip openings): the launcher\'s own decompression (`launch.extract_data`, the caller of `regen_jobs.zip_check`) refuses a zip over the entry bound (guard of zip_guard, before the directory is built) or over the unpacked size (`zip_check`, TooLarge) and writes nothing in data/; a normal archive of the data is still extracted — the callers of `zip_check` were all verified to open through the guard',
      'K', static=True, tags=('launcher',),
      rule='Audit item « tools/regen_jobs.py opens a zip without the guard »: re-verified, false as stated — zip_check takes an already-open ZipFile and no function of regen_jobs.py opens one; its four callers (launch.extract_data, proc_cifp, regen/base_sources, regen/base_state) open by zip_guard.open_zip (K2959 sweeps it). This case pins the real path of the launcher: it is green before and after (no change in regen_jobs.py)')
def k2958(c):
    import contextlib
    import importlib
    import io
    import tempfile
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    import regen_jobs
    import zip_guard
    tree = _zip_blob(['pack/data_tree.js', 'pack/a.json'], b'{}')
    over_count = _zip_blob(['pack/data_tree.js'] + [f'pack/x{i}.json' for i in range(5)], b'{}')
    over_size = _zip_blob(['pack/data_tree.js', 'pack/big.bin'], b'0' * 200)
    kept = (L.DATA, zip_guard.MAX_MEMBERS, regen_jobs.MAX_UNZIP)
    got = {}
    try:
        for name, blob, members, unpacked in (('normal', tree, 200000, 1 << 30), ('over the entries', over_count, 5, 1 << 30), ('over the size', over_size, 200000, 100)):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                L.DATA = os.path.normpath(os.path.join(td, 'data'))
                os.makedirs(L.DATA)
                z = os.path.join(td, 'archive.zip')
                with open(z, 'wb') as f:
                    f.write(blob)
                zip_guard.MAX_MEMBERS, regen_jobs.MAX_UNZIP = members, unpacked
                with contextlib.redirect_stdout(io.StringIO()):
                    res = L.extract_data(z, quiet=True)
                got[name] = (res, sorted(os.path.relpath(os.path.join(d, f), L.DATA).replace('\\', '/') for d, _, fs in os.walk(L.DATA) for f in fs))
    finally:
        L.DATA, zip_guard.MAX_MEMBERS, regen_jobs.MAX_UNZIP = kept
    c.eq(got, {'normal': (True, ['a.json', 'data_tree.js']), 'over the entries': (False, []), 'over the size': (False, [])},
         'an archive of the data is extracted; one over the entry bound or the unpacked size is refused (False) and nothing is written in data/', what='extract_data')


def _zip_openers(src):
    """The line numbers of the calls that open a zip by the library (`zipfile.ZipFile(...)` or `ZipFile(...)`) in a source text."""
    import ast
    return [n.lineno for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call) and (
        (isinstance(n.func, ast.Attribute) and n.func.attr == 'ZipFile') or (isinstance(n.func, ast.Name) and n.func.id == 'ZipFile'))]


def _unguarded_checks(src):
    """The names of the functions that call `zip_check` without any `zip_guard.open_zip(...)` in the same function: a zip that was opened some other way."""
    import ast

    def calls(node, attr):
        return [n for n in ast.walk(node) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == attr]
    return sorted(f.name for f in ast.walk(ast.parse(src)) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and calls(f, 'zip_check') and not any(
        isinstance(x.func.value, ast.Name) and x.func.value.id == 'zip_guard' for x in calls(f, 'open_zip')))


@case('K2959', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, zip openings): no `zipfile.ZipFile(` call in tools/regen_jobs.py nor in tools/update_cities_geonames.py (a zip is opened by tools/zip_guard only), the latter opens its zip by `zip_guard.open_zip_bytes`, and every function that calls `zip_check` opens its zip by `zip_guard.open_zip`; a source that brings the library call back, or a `zip_check` on a zip opened otherwise, is caught',
      'K', static=True, tags=('launcher',),
      rule='Ergonomist via the relay, 23 Dec 2026: « tout fichier tiers est une entrée non fiable » — the guard must not be bypassable by the next edit: an `ast` sweep (not a regex) of the two files of the audit and of the callers of `zip_check`, with a simulated red for each rule')
def k2959(c):
    tools = c.root / 'tools'

    def text(*p):
        return tools.joinpath(*p).read_text(encoding='utf-8')
    c.eq({n: _zip_openers(text(n)) for n in ('regen_jobs.py', 'update_cities_geonames.py')}, {'regen_jobs.py': [], 'update_cities_geonames.py': []},
         'no call of `ZipFile` in the two files (the lines found)', what='no library opening')
    c.ok('zip_guard.open_zip_bytes(' in text('update_cities_geonames.py'), 'update_cities_geonames.py', 'the tool opens its zip by the guard for a zip in memory')
    callers = {n: _unguarded_checks(text(*n.split('/'))) for n in ('launch.py', 'proc_cifp.py', 'regen/base_sources.py', 'regen/base_state.py')}
    c.eq(callers, {n: [] for n in callers}, 'every function that calls zip_check opens its zip by zip_guard.open_zip (the names found)', what='callers of zip_check')
    c.eq(_zip_openers('import io, zipfile\ndef f(d):\n    with zipfile.ZipFile(io.BytesIO(d)) as z:\n        return z\n'), [3], 'simulated red: the library call is found', what='sweep sees a call')
    c.eq(_zip_openers('from zipfile import ZipFile\ndef f(p):\n    return ZipFile(p)\n'), [3], 'simulated red: the bare name is found too', what='sweep sees a bare call')
    c.eq(_unguarded_checks('import zipfile\ndef g(p):\n    z = zipfile.ZipFile(p)\n    regen_jobs.zip_check(z)\ndef h(p):\n    with zip_guard.open_zip(p) as z:\n        regen_jobs.zip_check(z)\n'), ['g'],
         'simulated red: a zip_check on a zip opened otherwise is found (g), the guarded one (h) is not', what='sweep sees an unguarded check')


@case('K2983', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, zip openings, the downloaded wheels and Python): no `zipfile.ZipFile(` call in tools/pkg_wheel.py, tools/pkg_build.py nor tools/pkg_relock.py (a zip is opened by tools/zip_guard only), and each of them opens its archive by `zip_guard.open_zip(`, at the exact place where it used to build the directory; a source that brings the library call back is caught',
      'K', static=True, tags=('launcher', 'delivery', 'security'),
      rule='Ergonomist and Sécurisation, 23 Dec 2026: « tout fichier tiers est une entrée non fiable » — the guard must not be bypassable by the next edit: the `ast` sweep of K2959 (same `_zip_openers`), extended to the three files that open the downloaded archives, with a simulated red; the sweep also counts the guarded openings (3 in all: one per file) so that deleting an opening is no way to pass')
def k2983(c):
    import ast
    tools = c.root / 'tools'
    names = ('pkg_wheel.py', 'pkg_build.py', 'pkg_relock.py')
    srcs = {n: tools.joinpath(n).read_text(encoding='utf-8') for n in names}
    c.eq({n: _zip_openers(s) for n, s in srcs.items()}, {n: [] for n in names}, 'no call of `ZipFile` in the three files (the lines found)', what='no library opening')

    def guarded(src):
        return [n.lineno for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'open_zip'
                and isinstance(n.func.value, ast.Name) and n.func.value.id == 'zip_guard']
    c.eq({n: len(guarded(s)) for n, s in srcs.items()}, {n: 1 for n in names}, 'each file opens its one archive by `zip_guard.open_zip(` (the count of guarded openings per file)', what='guarded opening')
    c.eq(_zip_openers('import zipfile\ndef f(p):\n    with zipfile.ZipFile(p) as z:\n        return z\n'), [3], 'simulated red: the library call that the three files used to hold is found', what='sweep sees a call')
    c.eq(guarded('import zip_guard\ndef f(p):\n    return zip_guard.open_zip(p)\ndef g(p):\n    return other.open_zip(p)\n'), [3], 'simulated red: only `zip_guard.open_zip` counts as a guarded opening', what='sweep counts the guard')


@case('K2984', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, zip openings, the downloaded wheels and Python): `import zip_guard` resolves wherever tools/pkg_wheel.py, pkg_build.py and pkg_relock.py run — each puts its own folder on sys.path before importing it (loaded by path, from another working folder, in an isolated interpreter) — and tools/zip_guard.py is in the delivery list of tools/ with pkg_wheel.py and pkg_build.py (pkg_relock.py, the maintainer\'s tool, is not delivered)',
      'K', static=True, tags=('launcher', 'delivery', 'security'),
      rule='BUGS brief of 23 Dec 2026: the new import of the three files must hold where they run — a package that ships pkg_wheel.py and pkg_build.py without tools/zip_guard.py would break at import. The interpreter is isolated (-I: no PYTHONPATH, no current folder), started in an empty folder, loads each file by its path and says where `zip_guard` came from; nothing else runs')
def k2984(c):
    import subprocess
    import tempfile
    tools = c.root / 'tools'
    pd = tools.joinpath('publish_dist.py').read_text(encoding='utf-8').split('TOOLS = (', 1)[1].split(').split()', 1)[0]
    listed = {n: re.search(rf'\b{re.escape(n)}\b', pd) is not None for n in ('zip_guard.py', 'pkg_wheel.py', 'pkg_build.py', 'pkg_relock.py')}
    c.eq(listed, {'zip_guard.py': True, 'pkg_wheel.py': True, 'pkg_build.py': True, 'pkg_relock.py': False}, 'zip_guard.py is delivered with the two delivered tools that import it; pkg_relock.py (maintainer) is not in the list', what='delivery list')
    code = ("import importlib.util, os, sys\n"
            "for name in sys.argv[2:]:\n"
            "    sys.modules.pop('zip_guard', None)\n"
            "    spec = importlib.util.spec_from_file_location('probe_' + name, os.path.join(sys.argv[1], name + '.py'))\n"
            "    m = importlib.util.module_from_spec(spec)\n"
            "    spec.loader.exec_module(m)\n"
            "    print(name, os.path.normcase(os.path.realpath(m.zip_guard.__file__)) == os.path.normcase(os.path.realpath(os.path.join(sys.argv[1], 'zip_guard.py'))))\n")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        r = subprocess.run([sys.executable, '-I', '-c', code, str(tools), 'pkg_wheel', 'pkg_build', 'pkg_relock'], cwd=td, capture_output=True, text=True, timeout=120)
    c.eq((r.returncode, r.stdout.split('\n')[:3]), (0, ['pkg_wheel True', 'pkg_build True', 'pkg_relock True']), 'each file, loaded by path from another folder in an isolated interpreter, imports tools/zip_guard.py (the first line of the error output, if any, is the cause)', what='import resolves ' + r.stderr.strip()[-200:].replace('\n', ' '))


def _nasr_member_zip(entries=1):
    """A small zip in memory (the shape of an FAA CSV set): `entries` files, the first one `A.csv` of two rows."""
    import io
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        z.writestr('A.csv', 'ID,V\nx,1\ny,2\n')
        for i in range(entries - 1):
            z.writestr(f'f{i}.txt', '')
    return buf.getvalue()


@case('K2985', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, zip openings, the FAA zip in memory): faa_nasr.rows opens its zip by the common guard first — a zip whose directory announces more members than zip_guard.MAX_MEMBERS (lowered here) is refused with faa_nasr\'s own error (ValueError, « trop de fichiers ») BEFORE `_end_record` is called and before any zip is built; an ordinary zip is read as before',
      'K', static=True, tags=('launcher', 'security'),
      rule='Ergonomist and Sécurisation, 23 Dec 2026: the guard that the downloaded archives and the GeoNames zip go through also stands in front of the zip in memory of the FAA (tools/faa_nasr.py), WITHOUT removing the protections of its own `_end_record` (zip64 refused, 500 entries, 512 KiB of directory), which stay after it; the refusal is the error that the callers of faa_nasr already catch (ValueError), no trace, nothing written. Spies on `_end_record` and on the library opening prove the order')
def k2985(c):
    import zipfile
    sys.path.insert(0, str(c.root / 'tools'))
    N = importlib.import_module('faa_nasr')
    import zip_guard
    hostile = _nasr_member_zip(5)                       # five members: over a bound lowered to 3, under every bound of faa_nasr
    normal = _nasr_member_zip(1)
    kept = (zip_guard.MAX_MEMBERS, N._end_record, zipfile.ZipFile)
    calls = {'end': 0, 'open': 0}

    def spy_end(blob):
        calls['end'] += 1
        return kept[1](blob)

    class SpyZip(kept[2]):
        def __init__(self, *a, **k):
            calls['open'] += 1
            super().__init__(*a, **k)
    try:
        N._end_record, zipfile.ZipFile = spy_end, SpyZip
        zip_guard.MAX_MEMBERS = 3
        try:
            list(N.rows(hostile, 'A.csv'))
            said = None
        except ValueError as e:
            said = str(e)
        except Exception as e:      # noqa: BLE001
            said = 'LEAK ' + type(e).__name__
        c.ok(said is not None and 'LEAK' not in said and 'trop de fichiers' in said and said.startswith('A.csv'), str(said), 'a zip that announces 5 members over a bound of 3: refused by faa_nasr\'s own error (ValueError « A.csv : … trop de fichiers »), no other exception')
        c.eq(calls, {'end': 0, 'open': 0}, 'refused BEFORE `_end_record` was called and before any zip was built (the spy counts)', what='order')
        zip_guard.MAX_MEMBERS = kept[0]
        got = list(N.rows(normal, 'A.csv'))
        c.eq((got, calls['end'] >= 1), ([{'ID': 'x', 'V': '1'}, {'ID': 'y', 'V': '2'}], True), 'an ordinary zip is read as before, and the protections of its own end record still run (the spy sees the call)', what='normal')
    finally:
        zip_guard.MAX_MEMBERS, N._end_record, zipfile.ZipFile = kept


@case('K2986', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, zip openings, the FAA zip in memory): no `zipfile.ZipFile(` call in tools/faa_nasr.py — its zips are opened by tools/zip_guard only (`open_zip` for the subscription on disk, `open_zip_bytes` for the zip in memory) — and the protections of its own end record are still there (`_end_record` called in `rows`, the bounds MAX_INNER_ENTRIES and MAX_INNER_DIRECTORY, the zip64 refusal); a source that brings the library call back is caught',
      'K', static=True, tags=('launcher', 'security'),
      rule='Ergonomist and Sécurisation, 23 Dec 2026: the `ast` sweep of K2959 / K2983 (same `_zip_openers`) extended to tools/faa_nasr.py, with the count of the guarded openings (one on disk, one in memory) so that deleting an opening is no way to pass, and a check that the guard was an addition, not a replacement: the old protections are still called')
def k2986(c):
    import ast
    src = (c.root / 'tools' / 'faa_nasr.py').read_text(encoding='utf-8')
    c.eq(_zip_openers(src), [], 'no call of `ZipFile` in tools/faa_nasr.py (the lines found)', what='no library opening')

    def guarded(s, attr):
        return [n.lineno for n in ast.walk(ast.parse(s)) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == attr
                and isinstance(n.func.value, ast.Name) and n.func.value.id == 'zip_guard']
    c.eq((len(guarded(src, 'open_zip')), len(guarded(src, 'open_zip_bytes')), len(guarded(src, 'check_bytes'))), (1, 1, 1), 'one opening on disk by `zip_guard.open_zip(` (sub_blobs), one in memory by `zip_guard.open_zip_bytes(` (rows) after the one check `zip_guard.check_bytes(` that comes first', what='guarded openings')
    rows = [f for f in ast.walk(ast.parse(src)) if isinstance(f, ast.FunctionDef) and f.name == 'rows'][0]
    names = sorted({n.func.id for n in ast.walk(rows) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)})
    c.ok('_end_record' in names and 'MAX_INNER_ENTRIES' in ast.unparse(rows) and 'MAX_INNER_DIRECTORY' in ast.unparse(rows), str(names), 'rows still calls `_end_record` and tests MAX_INNER_ENTRIES and MAX_INNER_DIRECTORY: the guard was added, nothing removed')
    c.eq(_zip_openers('import io, zipfile\ndef f(d):\n    return zipfile.ZipFile(io.BytesIO(d))\n'), [3], 'simulated red: the library call that rows used to hold is found', what='sweep sees a call')


# ---- the site of the company read by the launcher (POST /__setup/defa-site, tools/launch.py defa_refresh, tools/company_site.py): the host is FREE by nature (the pilot's own site), so it is BOUNDED by rules ----

def _company_world(td, site, routes):
    """The launcher's `defa_refresh` over a throwaway data folder: no real network, no DNS, no child process. The transport is a fake that COUNTS every open and answers by
    `routes(url)` (an answer built by `_answer`); everything above it is the REAL code: the opener of the launcher (the redirection handler included), the bounds, the child's
    command line (a fake `subprocess.run` that COUNTS the children). `site`: what the airline setting of the data folder says (None: no setting). Returns (L, CS, world)."""
    import email.message
    import io
    import urllib.request
    import urllib.response
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    L, CS = importlib.import_module('launch'), importlib.import_module('company_site')
    data = os.path.join(td, 'data')
    for d in ('airline', 'references', 'tmp'):
        os.makedirs(os.path.join(data, d), exist_ok=True)
    Path(data, 'data_tree.js').write_text('let data = {};', encoding='utf-8')
    if site is not None:
        Path(data, 'airline', 'settings.json').write_text(json.dumps({'name': 'Invented Virtual', 'site': site}), encoding='utf-8')
    world = {'opens': [], 'children': [], 'read': 0, 'console': [], 'tmp': os.path.join(data, 'tmp'), 'out': os.path.join(data, 'references')}

    class Stream:
        closed = False

        def __init__(self, body, endless):
            self.body, self.endless, self.pos = body, endless, 0

        def read(self, n=-1):
            n = 65536 if n is None or n < 0 else n
            part = b'x' * n if self.endless else self.body[self.pos:self.pos + n]
            self.pos += len(part)
            world['read'] += len(part)
            return part

        def close(self):
            self.closed = True

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def answer(code=200, ctype='text/html; charset=utf-8', body=b'<html>invented</html>', length=True, location=None, endless=False):
        h = email.message.Message()
        if ctype is not None:
            h['Content-Type'] = ctype
        if length is True:
            h['Content-Length'] = str(len(body))
        elif length:
            h['Content-Length'] = str(length)
        if location:
            h['Location'] = location
        r = urllib.response.addinfourl(Stream(body, endless), h, 'https://x/', code=code)
        r.msg = 'invented'
        return r
    world['answer'] = answer

    class Transport(urllib.request.HTTPSHandler):
        handler_order = 100      # before the real HTTPSHandler: nothing here ever reaches a socket

        def https_open(self, req):
            world['opens'].append(req.full_url)
            return routes(req.full_url, answer)

    class TransportHttp(urllib.request.HTTPHandler):
        handler_order = 100

        def http_open(self, req):
            world['opens'].append(req.full_url)
            return routes(req.full_url, answer)

    def with_transport(op):
        op.add_handler(Transport())
        op.add_handler(TransportHttp())      # an address in http that a bound did not refuse is counted too, never sent
        return op
    world['saved'] = (CS.OPENER, L.outbound.urlopen, L.DATA, L.DEFA_STATE, L.defa_types_pass, L.say, L.subprocess, tempfile.tempdir, L.airline_host)
    # the new door (the opener of company_site, real redirection handler) AND the old one (outbound.urlopen): whichever the code takes is counted
    CS.OPENER = lambda host: with_transport(CS._opener(host))
    L.outbound.urlopen = lambda req, timeout=None, absent_ok=False: with_transport(L.outbound.opener()).open(req, timeout=timeout)
    L.DATA, L.DEFA_STATE = data, os.path.join(td, 'defa_state.json')
    L.defa_types_pass = lambda *a: {'codes': [], 'started': False}
    L.say = lambda msg='': world['console'].append(str(msg))
    tempfile.tempdir = world['tmp']

    def run(cmd, **kw):
        world['children'].append((cmd[1:2], os.path.getsize(cmd[2]) if os.path.exists(cmd[2]) else None))
        return types.SimpleNamespace(returncode=0, stdout='1 invented record', stderr='')
    L.subprocess = types.SimpleNamespace(run=run, SubprocessError=subprocess.SubprocessError, PIPE=subprocess.PIPE)
    return L, CS, world


def _company_restore(L, CS, world):
    CS.OPENER, L.outbound.urlopen, L.DATA, L.DEFA_STATE, L.defa_types_pass, L.say, L.subprocess, tempfile.tempdir, L.airline_host = world['saved']


SITE = 'https://flotte.example.org/'
PAGE = {'flotte': 'https://flotte.example.org/flotte.php', 'log': 'https://flotte.example.org/log_vols.php'}


def _company_state(L):
    return json.loads(Path(L.DEFA_STATE).read_text(encoding='utf-8'))


def _company_new_day(L):
    """Forget the attempt of today (the reading of its own accord is once a day: the case asks twice)."""
    s = _company_state(L)
    s['last'] = ''
    for rec in (s.get('companies') or {}).values():      # the attempt of the day is one PER COMPANY (the record of each says its company and its host)
        rec['last'] = ''
    Path(L.DEFA_STATE).write_text(json.dumps(s), encoding='utf-8')


def _company_post(L, name, body, keep_head=False):
    """The REAL route function of the launcher called with a fake request: (status, answer)."""
    class Fake:
        def __init__(self):
            self.out = []

        def _lan(self):
            return False

        def _json(self, out, code=200):
            self.out.append((code, out))
    f = Fake()
    if name == '_post_company_site' and isinstance(body, dict) and 'auto' not in body:
        body = {'author': 'ABC', **body}      # the verb commits in the name of an author (a trigram): the cases that are not about it send one
    getattr(L.Setup, name)(f, '/__setup/x', body if isinstance(body, bytes) else json.dumps(body).encode())
    code, out = f.out[-1]
    if name == '_post_company_site' and not keep_head and isinstance(out, dict) and re.fullmatch(r'[0-9a-f]{40}', str(out.get('head'))):
        out = {k: v for k, v in out.items() if k != 'head'}      # the head of the tree after the commit: read by the case that is about the commit
    return code, out


def _company_path(L, code='default'):
    """The airline setting of a company: the root of airline/ for `default`, airline/<code>/ for the others (V3: one folder per company)."""
    return Path(L.DATA, 'airline', 'settings.json') if code == 'default' else Path(L.DATA, 'airline', code, 'settings.json')


def _company_file(L, code='default'):
    p = _company_path(L, code)
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else None


def _company_set(L, site, code='default'):
    p = _company_path(L, code)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({'name': 'Invented Virtual', 'site': site}), encoding='utf-8')


def _company_confirmed(L, code='default'):
    """`confirmed_host` of a company, in tools/.defa_site.json (one host PER code)."""
    return (_company_state(L).get('confirmed_host') or {}).get(code, '')


@case('K2674', 'The site of the company (decision J, 23 Dec 2026): `pages` that name another host than the airline setting read by the LAUNCHER are refused closed (`denied`) before any call — no open, no child process, nothing kept; the host of the setting is read (the control); a read of its own accord reads only the host that a gesture of THIS workstation confirmed (`confirmed_host`), and says `changed` when the synchronised setting moved to another host',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, decision J of 23 Dec 2026: « l\'hôte demandé doit être CELUI du réglage lu par le lanceur (pas une adresse libre venue de la page) »; the faults of the closed list (denied), a constant sentence, the detail to the console')
def k2674(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _company_world(td, SITE, lambda url, answer: answer())
        try:
            good = L.defa_refresh(force=True, pages=dict(PAGE))
            control = (w['opens'][:], len(w['children']), [(good['pages'][p].get('ok'), good['pages'][p].get('code')) for p in ('flotte', 'log')])
            w['opens'].clear(), w['children'].clear()
            other = {'flotte': 'https://evil.example.net/flotte.php', 'log': 'https://flotte.example.org.evil.example.net/log_vols.php'}
            bad = L.defa_refresh(force=True, pages=other)
            lured = L.defa_refresh(force=True, pages={'flotte': 'https://flotte.example.org@evil.example.net/x', 'log': 'https://evil.example.net/'})
            subdomain = L.defa_refresh(force=True, pages={'flotte': 'https://www.flotte.example.org/x', 'log': 'https://example.org/x'})
        finally:
            _company_restore(L, CS, w)
        c.eq(control, ([PAGE['flotte'], PAGE['log']], 2, [(True, None), (True, None)]), 'the control: the pages of the host that the setting names are read (one open and one child each) and kept', what='control')
        c.eq((w['opens'], w['children']), ([], []), 'a page that names another host (a lookalike, a suffix, a user part, a sibling name) opens nothing and starts no child', what='no call')
        c.eq([(r['pages'][p].get('ok'), r['pages'][p].get('code'), r['pages'][p].get('message')) for r in (bad, lured, subdomain) for p in ('flotte', 'log')],
             [(False, c_, L.FAULTS[c_]) for c_ in ('denied', 'denied', 'invalid', 'denied', 'denied', 'denied')], 'each refusal carries a code of the closed list and its constant sentence (a user part is not an exact host: `invalid`)', what='codes')
        c.ok('evil' not in json.dumps([bad, lured, subdomain]) and not any('evil' in ln for ln in w['console']), json.dumps(bad)[:200], 'neither the answer nor the console says the address that the page gave')
        c.eq(sorted(os.listdir(w['out'])) + sorted(os.listdir(w['tmp'])), [], 'nothing is kept: no file written for the pages, no temporary file', what='nothing kept')
    # the gesture of THIS workstation confirms the host (then reads: a read that fails leaves it confirmed); of its own accord only a confirmed host is read; the setting is synchronised, a poisoned one is never read
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        mode = {'fail': True}
        L, CS, w = _company_world(td, 'https://a.example.org/', lambda url, answer: answer(code=500, body=b'') if mode['fail'] else answer())
        pa, pb = {'flotte': 'https://a.example.org/flotte.php', 'log': ''}, {'flotte': 'https://b.example.org/flotte.php', 'log': ''}
        seen = []
        try:
            r = L.defa_refresh(force=True, pages=pa)
            seen.append((len(w['opens']), r['pages']['flotte'].get('ok'), _company_confirmed(L)))
            mode['fail'] = False
            _company_new_day(L)
            w['opens'].clear()
            r = L.defa_refresh(auto=True, pages=pa)
            seen.append((len(w['opens']), r['pages']['flotte'].get('ok')))
            _company_set(L, 'https://b.example.org/')
            _company_new_day(L)
            w['opens'].clear()
            r = L.defa_refresh(auto=True, pages=pb)
            f = r['pages']['flotte']
            seen.append((len(w['opens']), f.get('ok'), f.get('code'), f.get('why'), f.get('host'), _company_confirmed(L)))
            _company_new_day(L)
            r = L.defa_refresh(force=True, pages=pb)
            seen.append((len(w['opens']), r['pages']['flotte'].get('ok'), _company_confirmed(L)))
        finally:
            _company_restore(L, CS, w)
        c.eq(seen, [(1, False, 'a.example.org'), (1, True), (0, False, 'denied', 'changed', 'b.example.org', 'a.example.org'), (1, True, 'b.example.org')],
             'the gesture to A confirms A even when its read fails; a read of its own accord reads A; the setting moved to B: no call, `denied` + `changed` + the host B, A still the confirmed one; the gesture to B reads B and confirms it', what='confirmation')
    # a request that says it is of its own accord is NEVER a gesture, whatever else it says; the gesture is what the page declares (the launcher cannot tell a click from a `force` that a page sets)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _company_world(td, 'https://a.example.org/', lambda url, answer: answer())
        pa = {'flotte': 'https://a.example.org/flotte.php', 'log': ''}
        try:
            code, r = _company_post(L, '_post_defa_site', {'auto': True, 'force': True, 'pages': pa})
            lured = (code, len(w['opens']), r['pages']['flotte'].get('code'), r['pages']['flotte'].get('why'), _company_confirmed(L))
            code, r = _company_post(L, '_post_defa_site', {'force': True, 'pages': pa})
            gesture = (code, len(w['opens']), r['pages']['flotte'].get('ok'), _company_confirmed(L))
        finally:
            _company_restore(L, CS, w)
        c.eq((lured, gesture), ((200, 0, 'denied', 'unconfirmed', ''), (200, 1, True, 'a.example.org')), 'POST { auto, force } is of its own accord: no call, `denied` + `unconfirmed`, nothing confirmed; POST { force } alone is the gesture', what='auto and force')
    # ONE writer, ONE reader: the site is written where the launcher reads it (airline/settings.json, field `site`) by the launcher, which confirms in the same call the host it has just written
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _company_world(td, 'https://a.example.org/', lambda url, answer: answer())
        seen = {}
        try:
            seen['write'] = (_company_post(L, '_post_company_site', {'site': 'https://b.example.org'}), _company_file(L), _company_confirmed(L))
            before = (_company_file(L), _company_confirmed(L))
            seen['auto'] = _company_post(L, '_post_company_site', {'site': 'https://c.example.org', 'auto': True})[0]
            seen['no site'] = [_company_post(L, '_post_company_site', b)[0] for b in ({}, {'name': 'x'}, {'site': 'https://c.example.org', 'extra': 1}, {'site': 7}, b'not json', [])]
            seen['kept'] = (_company_file(L), _company_confirmed(L)) == before
            seen['idn'] = (_company_post(L, '_post_company_site', {'site': 'https://exämple.org/'}), _company_file(L)['site'], _company_confirmed(L))
            w['opens'].clear()
            r = L.defa_refresh(auto=True, pages={'flotte': 'https://xn--exmple-cua.org/flotte.php', 'log': ''})      # the confirmed host written in ASCII is read, as it is
            seen['read'] = (len(w['opens']), r['pages']['flotte'].get('ok'))
        finally:
            _company_restore(L, CS, w)
        c.eq(seen['write'], ((200, {'ok': True, 'host': 'b.example.org'}), {'name': 'Invented Virtual', 'site': 'https://b.example.org'}, 'b.example.org'), 'the verb writes the field `site` of airline/settings.json (the other fields kept) and confirms the host it wrote, the answer is { ok, host }', what='write')
        c.eq((seen['auto'], seen['no site'], seen['kept']), (403, [400] * 6, True), 'a body with `auto` is refused (403), a body without `site`, with another field, a `site` that is not a text or not a JSON object is refused (400): the file and `confirmed_host` are unchanged', what='refused')
        c.eq(seen['idn'], ((200, {'ok': True, 'host': 'xn--exmple-cua.org'}), 'https://xn--exmple-cua.org/', 'xn--exmple-cua.org'), 'a name with special characters is converted ONCE to its ASCII form (`xn--…`), kept in the file, confirmed and answered as it is (nothing decoded)', what='idn')
        c.eq(seen['read'], (1, True), 'and a read of its own accord reads that confirmed host', what='idn read')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _company_world(td, None, lambda url, answer: answer())
        try:
            got = (_company_post(L, '_post_company_site', {'site': 'https://flotte.example.org'}), _company_file(L), _company_confirmed(L))
        finally:
            _company_restore(L, CS, w)
        c.eq(got, ((200, {'ok': True, 'host': 'flotte.example.org'}), {'site': 'https://flotte.example.org'}, 'flotte.example.org'), 'with no airline file yet the verb creates it with the field `site` alone, and confirms', what='no file')
    # V3: ONE FOLDER PER COMPANY (airline/<code>/settings.json; `default` = airline/settings.json at the root); the page sends the code in every call, the launcher keeps none; `confirmed_host` is PER CODE
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _company_world(td, 'https://d.example.org/', lambda url, answer: answer())
        _company_set(L, 'https://a.example.org/', 'aa')
        _company_set(L, 'https://b.example.org/', 'bb')
        pg = lambda h: {'flotte': f'https://{h}.example.org/flotte.php', 'log': ''}
        read = lambda **k: _company_post(L, '_post_defa_site', k)[1]['pages']['flotte']
        seen = {}
        try:
            seen['gestures'] = [read(force=True, code='aa', pages=pg('a')).get('ok'), read(force=True, code='bb', pages=pg('b')).get('ok'), (_company_state(L).get('confirmed_host') or {})]
            _company_set(L, 'https://c.example.org/', 'bb')      # the setting of B is synchronised to another host
            _company_new_day(L)
            w['opens'].clear()
            a_, opens_a = read(auto=True, code='aa', pages=pg('a')), len(w['opens'])
            _company_new_day(L)      # the attempt of the day is one per company: the other is asked again here too
            b_ = read(auto=True, code='bb', pages=pg('c'))
            seen['own accord'] = (a_.get('ok'), opens_a, b_.get('code'), b_.get('why'), b_.get('host'), len(w['opens']))
            _company_new_day(L)
            d_ = read(auto=True, code='default', pages=pg('d'))
            seen['default'] = (d_.get('code'), d_.get('why'), d_.get('host'), len(w['opens']))
            d_ = read(force=True, code='default', pages=pg('d'))
            seen['root'] = (d_.get('ok'), len(w['opens']), _company_confirmed(L, 'default'), _company_confirmed(L, 'aa'))
            other = read(force=True, code='aa', pages=pg('d'))
            seen['other company'] = (other.get('code'), len(w['opens']))
            seen['verb'] = (_company_post(L, '_post_company_site', {'site': 'https://a2.example.org', 'code': 'aa'}), _company_file(L, 'aa')['site'], _company_confirmed(L, 'aa'), _company_confirmed(L, 'bb'), _company_file(L, 'bb')['site'])
            seen['no folder'] = (_company_post(L, '_post_company_site', {'site': 'https://x.example.org', 'code': 'zz'})[0], (Path(L.DATA) / 'airline' / 'zz').exists(), _company_confirmed(L, 'zz'))
        finally:
            _company_restore(L, CS, w)
        c.eq(seen['gestures'], [True, True, {'aa': 'a.example.org', 'bb': 'b.example.org'}], 'a gesture per company confirms the host of THAT company (airline/aa/settings.json, airline/bb/settings.json), one host per code', what='gestures')
        c.eq(seen['own accord'], (True, 1, 'denied', 'changed', 'c.example.org', 1), 'the setting of B moved: of its own accord A is read (one open) and B is refused (`changed`, no call): nothing is shared between companies', what='two companies')
        c.eq(seen['default'], ('denied', 'unconfirmed', 'd.example.org', 1), 'the root `default` company, never confirmed, inherits nothing from the others: `unconfirmed`, no call', what='default unconfirmed')
        c.eq((seen['root'], seen['other company']), ((True, 2, 'd.example.org', 'a.example.org'), ('denied', 2)), '`default` reads airline/settings.json at the root; the pages of the setting of another company are refused for this code, no call', what='root and others')
        c.eq(seen['verb'], ((200, {'ok': True, 'host': 'a2.example.org'}), 'https://a2.example.org', 'a2.example.org', 'b.example.org', 'https://c.example.org/'), 'the verb with a code writes airline/<code>/settings.json and confirms THAT code only', what='verb with a code')
        c.eq(seen['no folder'], (404, False, ''), 'a company that has no folder gets none from the verb (`missing`): nothing written, nothing confirmed', what='no folder')


    # ONE writer of the field `site`: the generic batch of the frame (POST /__setup/frame, `frame_batch`) writes the whole TEXT of a file and could put an old `site` back over what the verb wrote and confirmed
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _company_world(td, 'https://a.example.org/', lambda url, answer: answer())
        _company_set(L, 'https://z.example.org/', 'aa')
        seen = {}

        def batch(rel, text):
            head, _ = L.frame_tree()
            return L.frame_batch({'parent': head, 'author': 'ABC', 'message': 'invented', 'changes': [{'path': rel, 'text': text if isinstance(text, str) else json.dumps(text)}]})
        try:
            for rel, code in (('airline/settings.json', 'default'), ('airline/aa/settings.json', 'aa')):
                cur = _company_file(L, code)
                st = Path(L.DEFA_STATE).read_bytes() if os.path.exists(L.DEFA_STATE) else b''
                moved = batch(rel, {**cur, 'site': 'https://old.example.org/'})
                seen[code + ' moved'] = (moved[1], moved[0].get('ok'), moved[0].get('code'), moved[0].get('path'), moved[0].get('message', '').startswith('The site of a company is written by its own verb'), _company_file(L, code) == cur, (Path(L.DEFA_STATE).read_bytes() if os.path.exists(L.DEFA_STATE) else b'') == st)
                other = batch(rel, {**cur, 'name': 'Renamed'})
                seen[code + ' other field'] = (other[1], other[0].get('ok'), _company_file(L, code))
                dropped = batch(rel, {'name': 'No site'})
                seen[code + ' dropped'] = (dropped[1], _company_file(L, code) == {**cur, 'name': 'Renamed'})
            seen['absent with site'] = (batch('airline/bb/settings.json', {'site': 'https://b.example.org/'})[1], os.path.exists(Path(L.DATA, 'airline', 'bb')))
            seen['absent without site'] = (batch('airline/bb/settings.json', {'name': 'Second'})[1], _company_file(L, 'bb'))
            seen['not json'] = (batch('airline/cc/settings.json', 'not json')[1], Path(L.DATA, 'airline', 'cc', 'settings.json').read_text(encoding='utf-8'))
            seen['elsewhere'] = batch('airline/other.json', {'site': 'https://old.example.org/'})[1]
            # the same files by another spelling of the path (Windows and macOS: one file): the guard reads the path without the case
            seen['cases'] = {}
            for rel, code in (('Airline/Settings.json', 'default'), ('AIRLINE/aa/SETTINGS.JSON', 'aa'), ('airline/AA/settings.json', 'aa')):
                cur = _company_file(L, code)
                moved = batch(rel, {**cur, 'site': 'https://old.example.org/'})
                seen['cases'][rel] = (moved[1], moved[0].get('code'), moved[0].get('path'), _company_file(L, code) == cur)
            same = os.path.exists(os.path.join(L.DATA, 'AIRLINE', 'aa', 'SETTINGS.JSON'))      # a file system that reads the two spellings as one file (a case-sensitive one would keep two files)
            seen['same'] = batch('airline/AA/settings.json', {**_company_file(L, 'aa'), 'name': 'Third'})[1] if same else 200
            head, _ = L.frame_tree()      # a valid change AND a change of the `site` in the same batch: refused as a WHOLE, nothing written at all
            whole = L.frame_batch({'parent': head, 'author': 'ABC', 'message': 'invented', 'changes': [{'path': 'airline/aa/notes.json', 'text': '{}'}, {'path': 'airline/settings.json', 'text': json.dumps({**_company_file(L), 'site': 'https://old.example.org/'})}]})
            seen['whole'] = (whole[1], os.path.exists(Path(L.DATA, 'airline', 'aa', 'notes.json')), _company_file(L)['site'], L.frame_tree()[0] == head)
        finally:
            _company_restore(L, CS, w)
        c.eq({k: v for k, v in seen.items() if k.endswith(' moved')}, {'default moved': (400, False, 'invalid', 'airline/settings.json', True, True, True), 'aa moved': (400, False, 'invalid', 'airline/aa/settings.json', True, True, True)},
             'a batch that changes the `site` of airline/settings.json or airline/<code>/settings.json is refused: 400 { ok: false, code: `invalid`, path, message } (a 400 that names a path is a refusal for good for the data layer of the frame), nothing written, the state of the launcher unchanged', what='site moved')
        c.eq({k: v for k, v in seen.items() if k.endswith(' other field')}, {'default other field': (200, True, {'name': 'Renamed', 'site': 'https://a.example.org/'}), 'aa other field': (200, True, {'name': 'Renamed', 'site': 'https://z.example.org/'})},
             'the other fields changed with the SAME `site`: the batch passes as before', what='other field')
        c.eq({k: v for k, v in seen.items() if k.endswith(' dropped')}, {'default dropped': (400, True), 'aa dropped': (400, True)}, 'a text that drops the `site` of the file is a change of it: refused', what='dropped')
        c.eq(seen['cases'], {'Airline/Settings.json': (400, None, 'Airline/Settings.json', True), 'AIRLINE/aa/SETTINGS.JSON': (400, None, 'AIRLINE/aa/SETTINGS.JSON', True), 'airline/AA/settings.json': (400, 'invalid', 'airline/AA/settings.json', True)},
             'a batch that changes the `site` through another spelling of the path (case) is refused like the lower-case one: 400 with the path as received, nothing written; the spelling of the FIRST folder is already refused by `batch_path_ok` (no code), the one of a later folder reaches the guard of the site: `invalid`', what='case of the path')
        c.eq(seen['same'], 200, 'the same spelling with the `site` identical passes', what='case, same site')
        c.eq(seen['whole'], (400, False, 'https://a.example.org/', True), 'a batch with a valid change AND a change of the `site` is refused as a whole: the valid change is not written either, the head of the data is the same', what='whole')
        c.eq((seen['absent with site'], seen['absent without site'], seen['not json'], seen['elsewhere']), ((400, False), (200, {'name': 'Second'}), (200, 'not json'), 200),
             'a file that does not exist yet cannot get a `site` from the batch (the first setting is the verb\'s), one without `site` is written as before; a text that is not JSON and a file elsewhere are treated as before', what='others')


    # the verb COMMITS itself, by the path of `frame_batch` (the file written and committed in the name of the author, never left « modified » in the tree of data/)
    DS = importlib.import_module('data_sync')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _company_world(td, 'https://a.example.org/', lambda url, answer: answer())
        _company_set(L, 'https://z.example.org/', 'aa')
        g = lambda *a: _git(DS, L.DATA, *a).stdout.strip()
        g('init', '-q')
        g('add', '-A')
        g('-c', 'user.name=T', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'initial')
        seen = {}
        try:
            n0 = g('rev-list', '--count', 'HEAD')
            seen['ok'] = _company_post(L, '_post_company_site', {'site': 'https://b.example.org', 'code': 'aa', 'author': 'xyz'}, keep_head=True)
            seen['after'] = (g('log', '-1', '--format=%an|%ae'), g('rev-list', '--count', 'HEAD'), g('status', '--porcelain'), _company_file(L, 'aa')['site'], _company_confirmed(L, 'aa'), L.frame_tree()[0], g('rev-parse', 'HEAD'))
            n1 = g('rev-list', '--count', 'HEAD')
            refused = {}
            for label, body in (('no author', json.dumps({'site': 'https://c.example.org', 'code': 'aa'}).encode()), ('empty', {'site': 'https://c.example.org', 'code': 'aa', 'author': ''}), ('one sign', {'site': 'https://c.example.org', 'code': 'aa', 'author': 'A'}),
                                ('six signs', {'site': 'https://c.example.org', 'code': 'aa', 'author': 'ABCDEF'}), ('anon', {'site': 'https://c.example.org', 'code': 'aa', 'author': 'anon'}), ('free name', {'site': 'https://c.example.org', 'code': 'aa', 'author': 'a b'}),
                                ('not text', {'site': 'https://c.example.org', 'code': 'aa', 'author': 7}), ('extra key', {'site': 'https://c.example.org', 'code': 'aa', 'author': 'ABC', 'parent': 'x'}),
                                ('local address', {'site': 'https://192.168.1.5/', 'code': 'aa', 'author': 'ABC'}), ('auto', {'site': 'https://c.example.org', 'code': 'aa', 'author': 'ABC', 'auto': True}), ('no folder', {'site': 'https://c.example.org', 'code': 'zz', 'author': 'ABC'})):
                got = _company_post(L, '_post_company_site', body)
                refused[label] = (got[0], got[1].get('ok'), got[1].get('code'))
            seen['refused'] = (refused, g('rev-list', '--count', 'HEAD'), g('status', '--porcelain'), _company_file(L, 'aa')['site'], _company_confirmed(L, 'aa'), (n0, n1))
            merge = Path(L.DATA, '.git', 'MERGE_HEAD')      # a merge waits in data/: frame_batch writes WITHOUT a commit and says so (`warning`), the verb relays it as a short closed code
            merge.write_text('0' * 40 + '\n', encoding='utf-8')
            try:
                got = _company_post(L, '_post_company_site', {'site': 'https://d.example.org', 'code': 'aa', 'author': 'ABC'})
            finally:
                merge.unlink()
            seen['merge'] = (got, g('rev-list', '--count', 'HEAD'), g('status', '--porcelain'), _company_file(L, 'aa')['site'], _company_confirmed(L, 'aa'))
        finally:
            _company_restore(L, CS, w)
        c.eq((seen['ok'][0], seen['ok'][1].get('ok'), seen['ok'][1].get('host'), list(seen['ok'][1])), (200, True, 'b.example.org', ['ok', 'host', 'head']), 'the answer of the verb: { ok, host, head }', what='answer')
        c.eq(seen['after'][:5], ('XYZ|xyz@defa.local', str(int(n0) + 1), '', 'https://b.example.org', 'b.example.org'), 'one local commit in the name of the author (upper case, as frame_batch), the file clean in the git tree, the host confirmed', what='commit')
        c.ok(seen['ok'][1].get('head') == seen['after'][5], seen['ok'][1], 'the head that the verb returns is the head of the tree after the commit (the one the frame reads again)')
        c.eq(seen['refused'][0], {'no author': (400, False, 'invalid'), 'empty': (400, False, 'invalid'), 'one sign': (400, False, 'invalid'), 'six signs': (400, False, 'invalid'), 'anon': (400, False, 'invalid'), 'free name': (400, False, 'invalid'),
                                  'not text': (400, False, 'invalid'), 'extra key': (400, False, 'invalid'), 'local address': (403, False, 'denied'), 'auto': (403, False, 'denied'), 'no folder': (404, False, 'missing')},
             'an author that is not a trigram (as frame_batch counts it), a key that is not closed, a local address, `auto`, a company without folder: refused', what='refusals')
        c.eq(seen['merge'], ((200, {'ok': True, 'host': 'd.example.org', 'warning': 'merge-pending'}), str(int(n0) + 1), 'M airline/aa/settings.json', 'https://d.example.org', 'd.example.org'),
             'a merge waiting in data/: the file is written, NO commit, the host confirmed (the write took place) and the answer carries `warning` as a closed code, only then', what='merge pending')
        c.eq(seen['refused'][1:5], (str(int(n0) + 1), '', 'https://b.example.org', 'b.example.org'), 'a refused write commits nothing, writes nothing, confirms nothing (the commit count, the git tree, the file and the confirmed host are those of the last good write)', what='nothing')


@case('K2675', 'The site of the company: with no airline set on the workstation (no setting file, no `site`, a site that is not a public one) NOTHING is contacted, whatever the page sends — also from an older page that sends no addresses; the answer is closed (`denied`) and says why (`unset`, no host); a company set but never confirmed by a gesture of this workstation is read by no read of its own accord (`unconfirmed`, with the host)',
      'K', static=True, tags=('launcher',),
      rule='decision J of 23 Dec 2026: « un poste sans compagnie ne contacte rien »; the launcher reads the setting, the page only says which pages')
def k2675(c):
    seen, own = {}, {}
    for label, site in (('no file', None), ('no site', ''), ('local site', 'https://192.168.1.20/'), ('http site', 'http://flotte.example.org/'), ('no dot', 'https://intranet/')):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            L, CS, w = _company_world(td, site, lambda url, answer: answer())
            try:
                a = L.defa_refresh(auto=True, pages=dict(PAGE))      # of its own accord, first (it is once a day)
                own[label] = (w['opens'][:], [(a['pages'][p].get('code'), a['pages'][p].get('why'), a['pages'][p].get('host', 'no host')) for p in ('flotte', 'log')])
                r = L.defa_refresh(force=True, pages=dict(PAGE))
                old = L.defa_refresh(force=True)      # an older page: no addresses, the defaults of DEFA_SITE
                blank = L.defa_refresh(force=True, pages={'flotte': '', 'log': ''})
            finally:
                _company_restore(L, CS, w)
            seen[label] = (w['opens'], w['children'], [r['pages'][p].get('code') for p in ('flotte', 'log')], [old['pages'][p].get('code') for p in ('flotte', 'log')], [blank['pages'][p].get('ok') for p in ('flotte', 'log')])
    c.eq({k: (v[0], v[1]) for k, v in seen.items()}, {k: ([], []) for k in seen}, 'no company site set: no open, no child, whatever the page sends', what='no call')
    c.eq({k: v[2] for k, v in seen.items()}, {k: ['denied', 'denied'] for k in seen}, 'the answer is closed: `denied` for each page', what='codes')
    c.eq({k: v[3] for k, v in seen.items()}, {k: ['denied', 'denied'] for k in seen}, 'an older page that sends no addresses does not make the launcher fall back on the address of the code', what='older page')
    c.eq({k: v[4] for k, v in seen.items()}, {k: [False, False] for k in seen}, 'a page with no address is not imported (as before)', what='blank')
    readers = [str(f.relative_to(c.root)) for f in sorted((c.root / 'tools').rglob('*.py')) if '__pycache__' not in f.parts and re.search(r'suiteVA|suiteSources', f.read_text(encoding='utf-8', errors='replace'))]
    c.eq(readers, [], 'what the browser keeps (suiteVA:v1, suiteSources:v1) confirms nothing: no path of the launcher reads those keys', what='browser keys')
    c.eq(own, {k: ([], [('denied', 'unset', 'no host')] * 2) for k in seen}, 'a read of its own accord with no setting read by the launcher (the V2 setting of the browser alone, a local, private, http or dotless site): no call, `denied` and `unset`, and no host said', what='unset')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _company_world(td, SITE, lambda url, answer: answer())
        try:
            a = L.defa_refresh(auto=True, pages=dict(PAGE))
        finally:
            _company_restore(L, CS, w)
        c.eq((w['opens'], w['children'], [(a['pages'][p].get('code'), a['pages'][p].get('why'), a['pages'][p].get('host')) for p in ('flotte', 'log')]), ([], [], [('denied', 'unconfirmed', 'flotte.example.org')] * 2),
             'a public site set but never confirmed by a gesture of this workstation: no read of its own accord, `denied` + `unconfirmed` + the host (the screen can say it)', what='unconfirmed')


@case('K2676', 'The site of the company: http, a user part, a port, an address that is local or private (loopback, 10/8, 172.16/12, 192.168/16, 169.254/16, fc00::/7, fe80::/10, a name without a dot, .local…, a number written in decimal or hexadecimal) is refused BEFORE the call, even when the setting says that very host',
      'K', static=True, tags=('launcher',),
      rule='decision J of 23 Dec 2026: « https seul ; une adresse locale ou privée est refusée » — by the FORM of the address and of the name (no DNS here: a public name that resolves to a private address is not seen)')
def k2676(c):
    forms = [('http', 'http://flotte.example.org/flotte.php', 'flotte.example.org'), ('user part', 'https://pilot:pw@flotte.example.org/flotte.php', 'flotte.example.org'),
             ('port', 'https://flotte.example.org:8443/flotte.php', 'flotte.example.org'), ('localhost', 'https://localhost/flotte.php', 'localhost'),
             ('loopback', 'https://127.0.0.1/flotte.php', '127.0.0.1'), ('10/8', 'https://10.20.30.40/flotte.php', '10.20.30.40'), ('172.16/12', 'https://172.16.5.6/flotte.php', '172.16.5.6'),
             ('192.168/16', 'https://192.168.1.20/flotte.php', '192.168.1.20'), ('169.254/16', 'https://169.254.169.254/flotte.php', '169.254.169.254'),
             ('::1', 'https://[::1]/flotte.php', '::1'), ('fc00::/7', 'https://[fc00::1]/flotte.php', 'fc00::1'), ('fe80::/10', 'https://[fe80::1]/flotte.php', 'fe80::1'),
             ('mapped', 'https://[::ffff:127.0.0.1]/flotte.php', '::ffff:127.0.0.1'), ('no dot', 'https://intranet/flotte.php', 'intranet'), ('.local', 'https://printer.local/flotte.php', 'printer.local'),
             ('.internal', 'https://flotte.internal/flotte.php', 'flotte.internal'), ('decimal', 'https://2130706433/flotte.php', '2130706433'), ('hexadecimal', 'https://0x7f.0.0.1/flotte.php', '0x7f.0.0.1'),
             ('backslash', 'https://flotte.example.org\\@evil.example.net/x', 'flotte.example.org')]
    got = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _company_world(td, SITE, lambda url, answer: answer())
        try:
            for label, url, host in forms:
                L.airline_host = lambda code='default', host=host: host      # the setting says that very host: the refusal comes from the form of the address, not from a mismatch
                r = L.defa_refresh(force=True, pages={'flotte': url, 'log': ''})
                got[label] = r['pages']['flotte'].get('code')
            L.airline_host = w['saved'][-1]
            upper = L.defa_refresh(force=True, pages={'flotte': 'https://FLOTTE.Example.org/flotte.php', 'log': ''})      # the same host written in capitals is the same host
            ref = (w['opens'][:], len(w['children']))
        finally:
            _company_restore(L, CS, w)
    c.eq({k: v for k, v in got.items() if v not in ('denied', 'invalid')}, {}, 'every form is refused with a code of the closed list (`denied` or `invalid`), none is read', what='refused')
    # a code of company that is not `default` or two to eight signs of [a-z0-9] (the expression of the frame) — and never `perso` — reads nothing and writes nothing, in either verb
    bad = ['A_b', 'perso', 'abcdefghi', '..', 'a', 'AB', 'a-b', '', '../x', 'aa/bb', 7, None, ['aa'], 'con', 'prn', 'aux', 'nul', 'com1', 'com9', 'lpt1', 'lpt9', 'com0']      # the last nine: the reserved names of Windows (a folder `airline/con`)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _company_world(td, SITE, lambda url, answer: answer())
        _company_set(L, 'https://flotte.example.org/', 'aa')
        try:
            before = (sorted(str(p.relative_to(L.DATA)) for p in Path(L.DATA).rglob('*')), _company_state(L).get('confirmed_host') if os.path.exists(L.DEFA_STATE) else {})
            reads = [_company_post(L, '_post_defa_site', {'force': True, 'code': k, 'pages': dict(PAGE)})[1]['pages']['flotte'].get('code') for k in bad]
            writes = [_company_post(L, '_post_company_site', {'site': SITE, 'code': k})[0] for k in bad]
            after = (sorted(str(p.relative_to(L.DATA)) for p in Path(L.DATA).rglob('*')), _company_state(L).get('confirmed_host') if os.path.exists(L.DEFA_STATE) else {})
            ok_codes = [_company_post(L, '_post_defa_site', {'force': True, 'code': k, 'pages': dict(PAGE)})[1]['pages']['flotte'].get('code') for k in ('aa', 'a1b2c3d4', 'default', 'conn', 'com', 'lpt10', 'nulls')]
        finally:
            _company_restore(L, CS, w)
        c.eq(([r for r in reads if r not in ('invalid', 'denied')], [x for x in writes if x not in (400, 403)], w['opens'][:0]), ([], [], []), 'an invalid code (a hyphen, an underscore, capitals, one or nine signs, a path, `perso`, not a text) is refused by the read and by the write', what='bad codes')
        c.eq((after, [r for r in ok_codes if r in ('invalid',)]), (before, []), 'and nothing was read or written for them: the files and the confirmations are as they were; the valid shapes are not refused as codes', what='nothing')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _company_world(td, SITE, lambda url, answer: answer())
        try:
            before = (_company_file(L), _company_confirmed(L) if os.path.exists(L.DEFA_STATE) else None)
            verb = {label: _company_post(L, '_post_company_site', {'site': url})[0] for label, url, host in forms}
            kept = (_company_file(L), _company_confirmed(L) if os.path.exists(L.DEFA_STATE) else None) == before
        finally:
            _company_restore(L, CS, w)
    c.eq({k: v for k, v in verb.items() if v not in (400, 403)}, {}, 'the verb that writes the site refuses the same 19 forms (400 or 403)', what='verb forms')
    c.ok(kept, kept, 'and writes nothing and confirms nothing for them')
    c.eq({label: CS.check(url, host)[1] for label, url, host in forms if CS.check(url, host)[1] not in ('denied', 'invalid')}, {}, 'and the rule of the ADDRESS refuses each of them by itself, the setting naming that very host (the gesture is not the only barrier)', what='address rule')
    c.eq(ref, (['https://FLOTTE.Example.org/flotte.php'], 1), 'before the call nothing was opened for them; the capitals of the same host are read (the control: the only open of the whole case)', what='no call')
    c.eq(upper['pages']['flotte'].get('ok'), True, 'the control is read and kept', what='control')
    c.ok(CS.public('93.184.216.34') and not CS.public('100.64.0.1') and not CS.public('') and CS.public('flotte.example.org'), CS.public('100.64.0.1'), 'a global address and a public name are public; the shared address space, an empty name are not')


@case('K2677', 'The site of the company: a redirection that leaves the host (another host, a downgrade to http, another port) is refused — the second address is never opened, no child; a redirection inside the host is followed',
      'K', static=True, tags=('launcher',),
      rule='decision J of 23 Dec 2026: « redirections limitées à cet hôte » (net_hosts.redirects through net_hosts.opener: https, the exact host, three hops); the transport is a fake, the redirection handler is the real one')
def k2677(c):
    def routes_for(target):
        def routes(url, answer):
            return answer(code=302, body=b'', location=target) if url.endswith('/flotte.php') else answer()
        return routes
    seen = {}
    for label, target in (('other host', 'https://evil.example.net/flotte.php'), ('downgrade', 'http://flotte.example.org/page.php'), ('port', 'https://flotte.example.org:8443/page.php'),
                          ('sub host', 'https://www.flotte.example.org/page.php'), ('same host', 'https://flotte.example.org/ailleurs.php')):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            L, CS, w = _company_world(td, SITE, routes_for(target))
            try:
                r = L.defa_refresh(force=True, pages={'flotte': PAGE['flotte'], 'log': ''})
            finally:
                _company_restore(L, CS, w)
            seen[label] = (w['opens'], len(w['children']), r['pages']['flotte'].get('ok'), r['pages']['flotte'].get('code'))
    first = [PAGE['flotte']]
    c.eq({k: v for k, v in seen.items() if k != 'same host'}, {k: (first, 0, False, 'network') for k in ('other host', 'downgrade', 'port', 'sub host')},
         'a redirection to another host, to http, to another port or to a sibling name stops at the first address: it is the only one opened, no child, `network`', what='left the host')
    c.eq(seen['same host'], (first + ['https://flotte.example.org/ailleurs.php'], 1, True, None), 'a redirection inside the host is followed (the control)', what='same host')


@case('K2678', 'The site of the company: an answer larger than the ceiling (declared, or streamed without a length), or of a type that is not text, is refused closed — read by pieces up to the ceiling and no further, no child, no temporary file, nothing kept; an answer of exactly the ceiling is read',
      'K', static=True, tags=('launcher',),
      rule='decision J of 23 Dec 2026: « plafond de lecture de quelques Mio avant toute lecture ; réponse lue comme entrée non fiable » (company_site.MAX_BYTES, 4 Mio; a type and a size bounded)')
def k2678(c):
    seen = {}
    for label, route in (('declared', lambda url, a: a(body=b'', length=4 * 1024 * 1024 + 1)), ('streamed', lambda url, a: a(endless=True, length=False)),
                         ('octet-stream', lambda url, a: a(ctype='application/octet-stream')), ('no type', lambda url, a: a(ctype=None)), ('bad length', lambda url, a: a(length='many')),
                         ('exact', lambda url, a: a(body=b'x' * (4 * 1024 * 1024))), ('html', lambda url, a: a(ctype='text/html'))):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            L, CS, w = _company_world(td, SITE, route)
            try:
                r = L.defa_refresh(force=True, pages={'flotte': PAGE['flotte'], 'log': ''})
                state = Path(L.DEFA_STATE).read_text(encoding='utf-8')
            finally:
                _company_restore(L, CS, w)
            seen[label] = (r['pages']['flotte'].get('ok'), r['pages']['flotte'].get('code'), len(w['children']), w['read'], os.listdir(w['tmp']), os.listdir(w['out']), len(state))
    cap = 4 * 1024 * 1024
    refused = {k: v for k, v in seen.items() if k not in ('exact', 'html')}
    c.eq({k: v[:3] for k, v in refused.items()}, {k: (False, 'invalid', 0) for k in refused}, 'an answer over the ceiling, of a type that is not text or with a length that is not a number: refused (`invalid`), no child', what='refused')
    c.ok(seen['declared'][3] == 0 and seen['streamed'][3] <= cap + 65536 and seen['octet-stream'][3] == 0, (seen['declared'][3], seen['streamed'][3]), 'a declared size is refused before any read; an endless stream is read to the ceiling plus one piece and stopped')
    c.eq({k: (v[4], v[5]) for k, v in refused.items()}, {k: ([], []) for k in refused}, 'nothing is kept: no temporary file left, no file written for the page', what='nothing kept')
    c.ok(all(v[6] < 5000 for v in seen.values()), [v[6] for v in seen.values()], 'the state file does not hold a body')
    c.eq({k: seen[k][:3] for k in ('exact', 'html')}, {'exact': (True, None, 1), 'html': (True, None, 1)}, 'an answer of exactly the ceiling, and a plain text/html answer, are read (the controls)', what='controls')


@case('K2679', 'The site of the company is NAMED in the list of the sites that the pages contact (GET /__setup/sites): `company` = { host, name in four languages: « Le site de votre compagnie »… } when a public site is set, absent when none is set (no file, no site, a local or private one)',
      'K', static=True, tags=('launcher',),
      rule='decision J of 23 Dec 2026: « nommé dans les sites contactés comme « le site de votre compagnie » avec l\'hôte qu\'il a réglé »; a dynamic line (no table line), the words said by the launcher in the four languages, like PAGE_NAMES')
def k2679(c):
    seen = {}
    for label, site in (('set', SITE), ('no file', None), ('local', 'https://192.168.1.20/'), ('no dot', 'https://intranet/'), ('http', 'http://flotte.example.org/')):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            L, CS, w = _company_world(td, site, lambda url, answer: answer())
            try:
                v = L.sites_view()
            finally:
                _company_restore(L, CS, w)
            seen[label] = v.get('company')
    c.eq(seen['set'], {'host': 'flotte.example.org', 'name': CS.NAME, 'confirmed': False}, 'the host that the pilot set, with its name on the screen, not yet confirmed by a gesture of this workstation', what='set')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _company_world(td, SITE, lambda url, answer: answer())
        try:
            L.defa_refresh(force=True, pages=dict(PAGE))
            after = L.sites_view()['company']['confirmed']
            _company_set(L, 'https://autre.example.org/')
            moved = L.sites_view()['company']
        finally:
            _company_restore(L, CS, w)
        c.eq((after, moved['host'], moved['confirmed']), (True, 'autre.example.org', False), '`confirmed` is true after the gesture and false once the synchronised setting names another host', what='confirmed')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _company_world(td, SITE, lambda url, answer: answer())
        try:
            _company_post(L, '_post_company_site', {'site': 'https://exämple.org/'})
            kept = L.sites_view()['company']
        finally:
            _company_restore(L, CS, w)
        c.eq((kept['host'], kept['confirmed']), ('xn--exmple-cua.org', True), '`company.host` is the name that the launcher kept (the ASCII form as it is, nothing decoded): the screen writes it by textContent', what='retained name')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _company_world(td, SITE, lambda url, answer: answer())
        _company_set(L, 'https://a.example.org/', 'aa')
        try:
            views = [L.sites_view(k).get('company') for k in ('default', 'aa', 'zz', 'A_b', 'perso')]
        finally:
            _company_restore(L, CS, w)
        c.eq([v and v['host'] for v in views], ['flotte.example.org', 'a.example.org', None, None, None], 'the list follows the code that the page sends (`?code=`): the root for `default`, airline/<code>/ otherwise; a company with no setting, an invalid code and `perso` have no line', what='by code')
    c.ok(len(CS.NAME) == 4 and all(isinstance(x, str) and x.strip() for x in CS.NAME) and CS.NAME[0] == 'Le site de votre compagnie', CS.NAME, 'the name is said in four languages, French first')
    c.eq({k: v for k, v in seen.items() if k != 'set'}, {k: None for k in seen if k != 'set'}, 'no site set, or one that is not public: the line is absent', what='absent')


@case('K2849', 'The site of the company can be REMOVED by its verb (`site: \'\'`, nothing else): the field is written out of airline/<code>/settings.json (the other fields kept), the host confirmed for THAT code is erased with it, no read is ever made again for the old host (the setting reads \'\', the reads are refused `unset` with no call, of its own accord or by a gesture), the answer is { ok, host: \'\', head }; a second removal is the same answer with nothing written; the other companies, `last`, `pages` and the produced files are not touched; `null`, an absent field, http, a bare word are refused as before; the removal goes through the SAME controls as the setting (code, author, `auto`, no folder, the lock, the batch guards, a merge that waits)',
      'K', static=True, tags=('launcher',),
      rule='decision J of 23 Dec 2026, Features request: « l\'hôte retenu est celui qu\'un geste de CE poste a posé, et le retirer est aussi un geste » — the verb of the setting, the same controls, no door opened (the page sends no host)')
def k2849(c):
    DS = importlib.import_module('data_sync')
    A, B = 'https://a.example.org', 'https://b.example.org'
    pa = {'flotte': 'https://a.example.org/flotte.php', 'log': 'https://a.example.org/log_vols.php'}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _company_world(td, None, lambda url, answer: answer())
        g = lambda *a: _git(DS, L.DATA, *a).stdout.strip()
        verb = lambda body, **k: _company_post(L, '_post_company_site', body, **k)
        read = lambda **k: _company_post(L, '_post_defa_site', k)[1]['pages']['flotte']
        files = lambda: sorted(str(p.relative_to(L.DATA)) for p in Path(L.DATA).rglob('*') if p.is_file() and '.git' not in p.parts)
        seen = {}
        try:
            for code, name in (('aa', 'Invented A'), ('bb', 'Invented B'), ('default', 'Invented Root')):
                _company_set(L, 'https://old.example.org/', code)
                p = _company_path(L, code)
                p.write_text(json.dumps({'name': name, 'site': 'https://old.example.org/', 'colour': '#123456'}), encoding='utf-8')
            g('init', '-q')
            g('add', '-A')
            g('-c', 'user.name=T', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'initial')
            seen['set'] = [verb({'site': u, 'code': k})[0] for u, k in ((A, 'aa'), (B, 'bb'), (SITE, 'default'))]
            read(force=True, code='default', pages={'flotte': PAGE['flotte'], 'log': ''})      # a read that writes `last` and `pages`: the removal must leave them as they are
            state0, files0, def0, bb0, n0, head0 = _company_state(L), files(), _company_file(L), _company_file(L, 'bb'), g('rev-list', '--count', 'HEAD'), L.frame_tree()[0]
            w['opens'].clear()
            kids = len(w['children'])      # the child of the read of the control above
            seen['before'] = (L.airline_host('aa'), _company_confirmed(L, 'aa'), _company_file(L, 'aa'))
            # the removal
            out = verb({'site': '', 'code': 'aa', 'author': 'xyz'}, keep_head=True)
            seen['answer'] = (out[0], sorted(out[1]), out[1].get('ok'), out[1].get('host'), out[1].get('head') == L.frame_tree()[0], out[1].get('head') != head0)
            seen['after'] = (_company_file(L, 'aa'), _company_confirmed(L, 'aa'), (_company_state(L).get('confirmed_host') or {}).get('aa', 'absent'), g('log', '-1', '--format=%an|%ae'), g('rev-list', '--count', 'HEAD'), g('status', '--porcelain'), L.airline_host('aa'))
            seen['others'] = (_company_file(L) == def0, _company_confirmed(L, 'default'), _company_file(L, 'bb') == bb0, _company_confirmed(L, 'bb'), L.airline_host('bb'), L.airline_host())
            st = _company_state(L)
            seen['kept'] = ((st.get('companies'), st.get('auto')) == (state0.get('companies'), state0.get('auto')), files() == files0)      # the attempt and the pages are ONE RECORD PER COMPANY (`companies`): the removal leaves them as they are
            # no read is made for the old host any more: by a gesture, of its own accord, by the page of the old host, by the page of another host
            _company_new_day(L)
            gest = read(force=True, code='aa', pages=pa)
            _company_new_day(L)
            own = read(auto=True, code='aa', pages=pa)
            other = read(force=True, code='aa', pages={'flotte': 'https://elsewhere.example.org/flotte.php', 'log': ''})
            seen['reads'] = ([(r.get('ok'), r.get('code'), r.get('why'), r.get('host', 'no host')) for r in (gest, own, other)], w['opens'][:], len(w['children']) - kids, _company_confirmed(L, 'aa'), L.sites_view('aa').get('company'))
            # the second removal: the same answer, nothing written, no commit
            n1, snap = g('rev-list', '--count', 'HEAD'), (_company_file(L, 'aa'), files())
            again = verb({'site': '', 'code': 'aa'}, keep_head=True)
            seen['again'] = (again[0], again[1].get('ok'), again[1].get('host'), sorted(again[1]), again[1].get('head') == L.frame_tree()[0], g('rev-list', '--count', 'HEAD') == n1, (_company_file(L, 'aa'), files()) == snap, g('status', '--porcelain'))
            # blank after the strip is the removal too (the setting strips as well)
            blank = verb({'site': '   ', 'code': 'bb'})
            seen['blank'] = (blank, _company_file(L, 'bb'), _company_confirmed(L, 'bb'), L.airline_host('bb'))
            # the field the verb of the setting reads: the setting of the default company, removed and set again
            seen['reset'] = (verb({'site': '', 'code': 'default'})[0], L.airline_host(), verb({'site': SITE})[0], L.airline_host(), _company_confirmed(L, 'default'))
            # refused as before: nothing removed, nothing written, nothing committed
            n2, snap = g('rev-list', '--count', 'HEAD'), (_company_file(L), _company_confirmed(L), files(), g('status', '--porcelain'))
            refused = {}
            for label, body in (('null', {'site': None}), ('absent', {}), ('number', {'site': 0}), ('false', {'site': False}), ('list', {'site': []}), ('http', {'site': 'http://x'}), ('word', {'site': 'x'}), ('https only', {'site': 'https://'}),
                                ('no author', json.dumps({'site': ''}).encode()), ('anon', {'site': '', 'author': 'anon'}), ('one sign', {'site': '', 'author': 'A'}), ('extra key', {'site': '', 'author': 'ABC', 'parent': 'x'}),
                                ('auto', {'site': '', 'author': 'ABC', 'auto': True}), ('perso', {'site': '', 'code': 'perso'}), ('bad code', {'site': '', 'code': 'A_b'}), ('reserved', {'site': '', 'code': 'con'}), ('no folder', {'site': '', 'code': 'zz'})):
                got = verb(body)
                refused[label] = (got[0], got[1].get('ok'), got[1].get('code'))
            seen['refused'] = (refused, (g('rev-list', '--count', 'HEAD'), _company_file(L), _company_confirmed(L), files(), g('status', '--porcelain')) == (n2, snap[0], snap[1], snap[2], snap[3]), Path(L.DATA, 'airline', 'zz').exists())
            # the guards of the batch: a batch sent with the head from before the removal is a conflict; a batch that puts the field back is refused (only the verb writes it)
            late = L.frame_batch({'parent': head0, 'author': 'ABC', 'message': 'invented', 'changes': [{'path': 'airline/aa/notes.json', 'text': '{}'}]})
            head = L.frame_tree()[0]
            back = L.frame_batch({'parent': head, 'author': 'ABC', 'message': 'invented', 'changes': [{'path': 'airline/aa/settings.json', 'text': json.dumps({**_company_file(L, 'aa'), 'site': 'https://old.example.org/'})}]})
            same = L.frame_batch({'parent': head, 'author': 'ABC', 'message': 'invented', 'changes': [{'path': 'airline/aa/settings.json', 'text': json.dumps({**_company_file(L, 'aa'), 'colour': '#654321'})}]})
            seen['batch'] = ((late[1], late[0].get('conflict'), os.path.exists(Path(L.DATA, 'airline', 'aa', 'notes.json'))), (back[1], back[0].get('code')), (same[1], _company_file(L, 'aa')))
            # a merge that waits in data/: the file is written WITHOUT a commit, the answer says so, the host is erased
            verb({'site': B, 'code': 'bb'})
            n3 = g('rev-list', '--count', 'HEAD')
            merge = Path(L.DATA, '.git', 'MERGE_HEAD')
            merge.write_text('0' * 40 + '\n', encoding='utf-8')
            try:
                got = verb({'site': '', 'code': 'bb'})
            finally:
                merge.unlink()
            seen['merge'] = (got, g('rev-list', '--count', 'HEAD') == n3, g('status', '--porcelain'), 'site' in _company_file(L, 'bb'), _company_confirmed(L, 'bb'), L.airline_host('bb'))
        finally:
            _company_restore(L, CS, w)
        c.eq(seen['set'], [200, 200, 200], 'the three companies have a site set and confirmed by the verb (the setup of the case)', what='setup')
        c.eq(seen['before'], ('a.example.org', 'a.example.org', {'name': 'Invented A', 'site': A, 'colour': '#123456'}), 'before the removal the launcher reads the host of the setting and has it confirmed', what='before')
        c.eq(seen['answer'], (200, ['head', 'host', 'ok'], True, '', True, True), 'the answer of the removal is { ok: true, host: \'\', head }, the head being the head of the tree after the commit', what='answer')
        c.eq(seen['after'], ({'name': 'Invented A', 'colour': '#123456'}, '', 'absent', 'XYZ|xyz@defa.local', str(int(n0) + 1), '', ''), 'the setting is written WITHOUT `site` (the other fields kept), the host of that code is erased from `confirmed_host`, one commit in the name of the author, the git tree clean, the launcher reads no host', what='after')
        c.eq(seen['others'], (True, 'flotte.example.org', True, 'b.example.org', 'b.example.org', 'flotte.example.org'), 'the other companies are not touched: their files, their confirmed hosts, their hosts read by the launcher', what='others')
        c.eq(seen['kept'], (True, True), '`last`, `pages`, `auto` and the files that the launcher produces are as they were', what='kept')
        c.eq(seen['reads'], ([(False, 'denied', 'unset', 'no host')] * 3, [], 0, '', None), 'after the removal NO read leaves for the old host, by a gesture, of its own accord, with the pages of the old host or of another host: refused `denied` / `unset`, no host in the refusal, no call, no child process, nothing confirmed again, and the list of the sites has no line for it', what='no read')
        c.eq(seen['again'], (200, True, '', ['head', 'host', 'ok'], True, True, True, ''), 'a second removal, with nothing to remove, is the same answer: nothing written, nothing committed', what='again')
        c.eq(seen['blank'], ((200, {'ok': True, 'host': ''}), {'name': 'Invented B', 'colour': '#123456'}, '', ''), 'a blank site (after the strip, as the setting strips) is the removal too', what='blank')
        c.eq(seen['reset'], (200, '', 200, 'flotte.example.org', 'flotte.example.org'), 'the root company: removed (the launcher reads no host), then set again by the verb (read and confirmed): the removal leaves the verb working', what='reset')
        c.eq(seen['refused'], ({'null': (400, False, 'invalid'), 'absent': (400, False, 'invalid'), 'number': (400, False, 'invalid'), 'false': (400, False, 'invalid'), 'list': (400, False, 'invalid'), 'http': (400, False, 'invalid'), 'word': (400, False, 'invalid'), 'https only': (400, False, 'invalid'),
                                'no author': (400, False, 'invalid'), 'anon': (400, False, 'invalid'), 'one sign': (400, False, 'invalid'), 'extra key': (400, False, 'invalid'), 'auto': (403, False, 'denied'), 'perso': (403, False, 'denied'), 'bad code': (400, False, 'invalid'),
                                'reserved': (400, False, 'invalid'), 'no folder': (404, False, 'missing')}, True, False),
             '`null`, an absent field, a number, `false`, a list, http, a bare word, https with no host: refused as before; and the removal is held to the SAME controls (author, `auto`, code, no folder): refused, nothing written, nothing committed, nothing erased', what='refused')
        c.eq(seen['batch'], ((409, True, False), (400, 'invalid'), (200, {'name': 'Invented A', 'colour': '#654321'})), 'the guards of the batch are unchanged: a batch sent with the head from before the removal is a conflict (409, nothing written); a batch that puts the field back is refused (400); another field passes', what='batch guards')
        c.eq(seen['merge'], ((200, {'ok': True, 'host': '', 'warning': 'merge-pending'}), True, 'M airline/bb/settings.json', False, '', ''), 'a merge waiting in data/: the setting is written without the field, NO commit, the host erased, and the answer carries the closed code `warning`', what='merge pending')


# ---- the site of the company: the state and the files of the reader say WHOSE they are (the guard; the folder per company comes after) ----

def _company_get(L, name, query):
    """The REAL GET route of the launcher called with a fake request: the answer."""
    class Fake:
        path = '/__setup/x?' + query

        def _allowed(self):
            return True

        def _json(self, out, code=200):
            self.out = (code, out)
    f = Fake()
    getattr(L.Setup, name)(f, '/__setup/x')
    return f.out[1]


def _guard_ask(fn, *a):
    """The answer of a function that should take the code of the company; a launcher that takes none (the state and the files are one for the whole launcher) answers the same for every company."""
    try:
        return fn(*a)
    except TypeError:
        return fn()


def _guard_page(kind, reg):
    """An invented page of the site (the fleet or the flight log), one aircraft."""
    if kind == 'log':
        return f'<table><tr><td>2026-01-02</td><td>1:00</td><td>ABC</td><td>CALL1</td><td>{reg}</td><td>ZZQ1</td><td>LFPG</td><td>LFPO</td><td>x</td></tr></table>'.encode()
    return f'<h2>ALAT</h2><table><tr><td>ZZQ1</td><td>{reg}</td><td>-</td><td>-</td><td>CALL1</td><td>LFPG</td><td>LFPG</td><td>10</td><td>Oui</td></tr></table>'.encode()


def _guard_meta(path):
    """The META of a produced file ({} when there is none), the registrations it holds."""
    text = Path(path).read_text(encoding='utf-8') if Path(path).exists() else ''
    m = re.search(r'const META = (\{[^\n]*\});', text)
    return (json.loads(m.group(1)) if m else {}), re.findall(r'"registration":"([^"]+)"', text)


def _guard_world(td, sites):
    """The world of `_company_world` with two companies (aa on a.example.org, bb on b.example.org), a site that answers one invented aircraft per company, and the REAL scripts that produce the files (a local
    child, no network: the page they read is the invented one). Returns (L, CS, world, reads) with `reads` the command lines of the children."""
    def routes(url, answer):
        who = 'FAAAA' if '//a.example.org' in url else 'FBBBB'
        return answer(body=_guard_page('log' if 'log_vols' in url else 'fleet', who))
    L, CS, w = _company_world(td, None, routes)
    for code, host in sites.items():
        _company_set(L, f'https://{host}/', code)
    cmds = []

    def run(cmd, **kw):
        cmds.append(cmd)
        return subprocess.run(cmd, **kw)
    L.subprocess = types.SimpleNamespace(run=run, SubprocessError=subprocess.SubprocessError, PIPE=subprocess.PIPE)
    return L, CS, w, cmds


def _slot(L, code, name):
    """Where a company's produced file is (the folder per company, 29 Dec: `references/<code>/`; `default` keeps the address that the pages load)."""
    return Path(L.DATA, 'references', *(() if code == 'default' else (code,)), name)


def _kept_all(L):
    """Every copy set aside under references/ (the folder and the folders of the companies), as relative names."""
    root = Path(L.DATA, 'references')
    return sorted(str(p.relative_to(root)).replace(os.sep, '/') for p in root.rglob('*') if p.name.endswith('.kept'))


GUARD_SITES = {'aa': 'a.example.org', 'bb': 'b.example.org'}
GUARD_PAGES = lambda h: {'flotte': f'https://{h}/flotte.php', 'log': f'https://{h}/log_vols.php'}


@case('K2807', 'The site of the company: the state of the reader and the files it produces SAY whose they are (the company code and the confirmed host) — the files that are read for the company `aa` are read as ABSENT for `bb` (« jamais ») and the daily attempt of `aa` does not stop the reading of `bb`; an old state or file with no company is read as absent and never erased',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 23 Dec 2026: the guard first (the state and the produced files say which company and which host they come from; another company reads as the same state as no record); nothing is erased, the next reading REMAKES the files (28 Oct rule: compiled files are never purged); the folder per company comes after')
def k2807(c):
    seen = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w, cmds = _guard_world(td, GUARD_SITES)
        fleet, log = (lambda code: (_slot(L, code, 'aircraft_fleet.js'), _slot(L, code, 'defa_reference.js')))('aa')
        bfleet, blog = (lambda code: (_slot(L, code, 'aircraft_fleet.js'), _slot(L, code, 'defa_reference.js')))('bb')
        read = lambda **k: L.defa_refresh(pages=GUARD_PAGES(GUARD_SITES[k['code']]), **k)
        try:
            read(force=True, code='aa')
            seen['aa files'] = [[_guard_meta(p)[0].get('company'), _guard_meta(p)[0].get('host')] for p in (fleet, log)]
            seen['aa rows'] = _guard_meta(fleet)[1]
            aa_bytes = (fleet.read_bytes(), log.read_bytes())
            seen['aa record'] = (_company_state(L).get('companies') or {}).get('aa', {}).get('company')
            seen['children'] = [[a for a in cmd if a.startswith('--company=') or a.startswith('--host=')] for cmd in cmds]
            seen['bb state'] = [(lambda s: (s.get('last'), s.get('pages')))(_guard_ask(L.defa_state, 'bb'))]
            seen['bb types'] = [t for t in _guard_ask(L.unknown_types, 'bb') if t == 'ZZQ1']
            seen['aa types'] = [t for t in _guard_ask(L.unknown_types, 'aa') if t == 'ZZQ1']
            read(force=True, code='bb')
            seen['bb rows'] = _guard_meta(bfleet)[1]
            seen['bb files'] = [[_guard_meta(p)[0].get('company'), _guard_meta(p)[0].get('host')] for p in (bfleet, blog)]
            seen['kept'] = (_guard_meta(fleet)[1], _guard_meta(fleet)[0].get('company'), (fleet.read_bytes(), log.read_bytes()) == aa_bytes, _kept_all(L))
            _company_new_day(L)
            w['opens'].clear()
            a_ = read(auto=True, code='aa')
            seen['aa again'] = (a_.get('ran'), len(w['opens']))
            b_ = read(auto=True, code='bb')      # `aa` was attempted today, `bb` was not: the attempt of the day is one per company
            seen['bb after aa'] = (b_.get('ran'), b_.get('skipped'), len(w['opens']), [o for o in w['opens'] if '//a.example.org' not in o and '//b.example.org' not in o])
            seen['bb rows after'] = _guard_meta(bfleet)[1]
        finally:
            _company_restore(L, CS, w)
    c.eq(seen['aa files'], [['aa', 'a.example.org']] * 2, 'the files produced for `aa` carry the company and the host they were read from (the META of the fleet and of the reference)', what='aa files')
    c.eq((seen['aa rows'], seen['aa record']), (['F-AAAA'], 'aa'), 'the state records the attempt under the company `aa`, and the fleet holds what the page of `aa` said', what='aa record')
    c.eq(seen['children'], [['--company=aa', '--host=a.example.org']] * 2, 'the launcher tells each child which company and which host it reads for', what='child')
    c.eq(seen['bb state'], [('', {})], 'asked for `bb`, the state of the reading of `aa` (the attempt, the pages) is the state of NO record: « jamais »', what='bb state')
    c.eq((seen['aa types'], seen['bb types']), (['ZZQ1'], []), 'the types of the files that were read for `aa` are not looked up for `bb`', what='types')
    c.eq((seen['bb rows'], seen['bb files']), (['F-BBBB'], [['bb', 'b.example.org']] * 2), 'the reading for `bb` makes the files of `bb` (references/bb/): the aircraft of `aa` are not merged into the fleet of `bb`', what='bb files')
    c.eq(seen['kept'], (['F-AAAA'], 'aa', True, []), 'the file of `aa` is in its own folder (references/aa/): the reading for `bb` replaces nothing of it, nothing is set aside, byte for byte', what='kept')
    c.eq((seen['aa again'], seen['bb after aa']), ((True, 2), (True, None, 4, [])), 'the attempt of the day of `aa` does not stop the reading of `bb` (two opens each, the hosts of their own company only)', what='per company')
    c.eq(seen['bb rows after'], ['F-BBBB'], 'and its fleet is the fleet of `bb` again', what='bb again')
    # an OLD state and OLD files with no company: read as absent (the reading is not skipped, the types are not looked up), never erased by the guard, remade by the next reading with the old ones set aside
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w, cmds = _guard_world(td, GUARD_SITES)
        sys.path.insert(0, str(ROOT / 'AircraftDB'))
        try:
            DF = importlib.import_module('datafile')
        finally:
            sys.path.remove(str(ROOT / 'AircraftDB'))
        old_row = {'operator': 'ALAT', 'type': 'ZZQ9', 'variant': '', 'registration': 'F-OLD1', 'tacticalNumber': '', 'number': '', 'callsigns': [], 'base': '', 'operational': True, 'location': '', 'locationAt': ''}
        fleet = _slot(L, 'default', 'aircraft_fleet.js')
        fleet.write_text(DF.render(['an old file'], {'rows': [old_row]}, 'dataOverride:fleet:v1', 'window.DEFA_FLEET = data.rows;'), encoding='utf-8', newline='\n')
        today = datetime.datetime.now().isoformat(timespec='seconds')
        old_state = {'auto': True, 'last': today, 'pages': {'flotte': {'at': today, 'ok': True, 'message': 'old record'}}, 'confirmed_host': {'aa': 'a.example.org'}}
        Path(L.DEFA_STATE).write_text(json.dumps(old_state, indent=1), encoding='utf-8')
        before = (Path(L.DEFA_STATE).read_bytes(), fleet.read_bytes())
        try:
            asked = _guard_ask(L.defa_state, 'aa')
            via_get = _company_get(L, '_get_defa_site', 'code=aa')
            L.sites_view('aa')
            types = [t for t in _guard_ask(L.unknown_types, 'aa') if t == 'ZZQ9']
            seen['old read'] = ((asked.get('last'), asked.get('pages')), (via_get.get('last'), via_get.get('pages')), types, (Path(L.DEFA_STATE).read_bytes(), fleet.read_bytes()) == before)
            r = L.defa_refresh(auto=True, code='aa', pages=GUARD_PAGES('a.example.org'))      # « already read today » is the word of an old record that is not the company's: it reads
            seen['old refresh'] = (r.get('ran'), r.get('skipped'), len(w['opens']), r.get('note'))
            seen['old remade'] = _guard_meta(_slot(L, 'aa', 'aircraft_fleet.js'))
            seen['old kept'] = (fleet.read_bytes() == before[1] and _kept_all(L) == [])      # the old file is the file of the folder of `default`: untouched, nothing set aside
            after = _company_state(L)
            seen['old state kept'] = (after.get('last'), after.get('pages'))
        finally:
            _company_restore(L, CS, w)
    c.eq(seen['old read'], (('', {}), ('', {}), [], True), 'an old state and an old file with no company read as absent for `aa` (the state, the answer of the route, the types) — and reading them writes nothing, the bytes are the same', what='old read')
    c.eq(seen['old refresh'], (True, None, 2, ''), 'the old record « read today » does not stop the next reading (it reads, two opens), and there is nothing to say: no file is set aside', what='old refresh')
    c.eq((seen['old remade'][1], seen['old remade'][0].get('company')), (['F-AAAA'], 'aa'), 'the next reading makes the file for `aa` in its own folder (the old aircraft are not attributed to it)', what='old remade')
    c.eq(seen['old kept'], True, 'the old file stays where it was, byte for byte (the folder of `default`), never erased, nothing set aside', what='old kept')
    c.eq(seen['old state kept'], (old_state['last'], old_state['pages']), 'the old attempt and the old pages stay in the file of the state (no company: never read, never erased)', what='old state kept')


@case('K2808', 'The site of the company: the routes that tell the state (GET /__setup/defa-site?code=) and the sites (GET /__setup/sites?code=) show for `bb` nothing of the reading of `aa` — no attempt, no page, no message, no host that `aa` confirmed',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 23 Dec 2026: the state of a company is shown to that company only; another company reads as « jamais » (the state of no record)')
def k2808(c):
    seen = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w, cmds = _guard_world(td, GUARD_SITES)
        try:
            L.defa_refresh(force=True, code='aa', pages=GUARD_PAGES('a.example.org'))
            aa = _company_get(L, '_get_defa_site', 'code=aa')
            bb = _company_get(L, '_get_defa_site', 'code=bb')
            sites = _company_get(L, '_get_sites', 'code=bb')
            seen['aa'] = (bool(aa.get('last')), sorted(aa.get('pages') or {}))
            seen['bb'] = (bb.get('last'), bb.get('pages'))
            seen['bb leaks'] = [k for k in ('a.example.org', 'F-AAAA', 'invented record') if k in json.dumps([bb, sites])]
            seen['sites'] = (sites['company']['host'], sites['company']['confirmed'])
            seen['code echo'] = [_company_get(L, '_get_defa_site', 'code=' + q).get('company') for q in ('x' * 3000 + '<b>', 'perso', 'AA_b', 'bb')]
        finally:
            _company_restore(L, CS, w)
    c.eq(seen['aa'], (True, ['flotte', 'log']), 'the state asked for `aa` shows its attempt and its two pages (the control)', what='aa')
    c.eq(seen['bb'], ('', {}), 'the state asked for `bb` shows no attempt and no page: the reading of `aa` is no record of `bb`', what='bb')
    c.eq(seen['bb leaks'], [], 'nothing of `aa` (its host, its aircraft, the message of its reading) is in the answers for `bb`', what='leaks')
    c.eq(seen['code echo'], ['', '', '', 'bb'], 'the answer says the company only when it is a code that the launcher accepts (never the string of the page, of any length, back)', what='code echo')
    c.eq(seen['sites'], ('b.example.org', False), 'the list of the sites names the site of `bb`, not confirmed by a gesture of `bb` (the gesture of `aa` confirms nothing for it)', what='sites')


def _kept_text(company, n, host=None):
    """A produced file of `company` (its stamp in the META), `n` makes its content differ."""
    return ('(() => {\n  \'use strict\';\n  const META = ' + json.dumps({'updatedAt': f'2026-01-01T00:00:{n:02d}.000Z', 'company': company, 'host': host or company + '.example.org'}, separators=(',', ':')) + ';\n  let data = {"rows": [' + str(n) + ']};\n})();\n').encode('utf-8')


@case('K2809', 'The site of the company: a file that a reading would set aside (`.kept`) is never followed through a link — a link or a thing that is not a plain file at the source, or a link at the destination, refuses the reading of the page (the file in place keeps its bytes, no child, no copy), and the plain case still copies, without a temporary file left',
      'K', static=True, tags=('launcher',),
      rule='Security, 23 Dec 2026 (C1 of the review of 15b821be96): data/references/ is a folder of the data repository that any pilot can fill; the copy follows no link, in or out, and leaves no temporary file')
def k2809(c):
    seen = {}
    legacy = b'(() => {\n  \'use strict\';\n  const META = {"updatedAt":"2026-01-01T00:00:00.000Z"};\n  let data = {"rows": []};\n})();\n'
    real = os.path.islink
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w, cmds = _guard_world(td, GUARD_SITES)
        fleet = _slot(L, 'aa', 'aircraft_fleet.js')
        fleet.parent.mkdir()
        read = lambda: L.defa_refresh(force=True, code='aa', pages={'flotte': 'https://a.example.org/flotte.php', 'log': ''})['pages']['flotte']
        children = lambda: [cmd for cmd in cmds if any('update_fleet.py' in str(a) for a in cmd)]

        def plant(*names):
            """Stand in for a link by name where the system cannot make one (Windows without the right: WinError 1314 would make the case pass without testing)."""
            os.path.islink = lambda p: os.path.basename(str(p)) in names or real(p)
        try:
            for label, names in (('dest link', ('aircraft_fleet.js.legacy.kept',)), ('source link', ('aircraft_fleet.js',)), ('folder link', ('aa',))):
                fleet.write_bytes(legacy)
                plant(*names)
                r = read()
                os.path.islink = real
                seen[label] = (r.get('ok'), r.get('code') in L.FAULTS and r.get('message') == L.FAULTS[r.get('code')], fleet.read_bytes() == legacy, len(children()), sorted(os.listdir(fleet.parent)))
            fleet.unlink()
            fleet.mkdir()
            r = read()
            seen['not a file'] = (r.get('ok'), fleet.is_dir(), len(children()))
            fleet.rmdir()
            fleet.write_bytes(legacy)
            r = read()
            seen['plain'] = (r.get('ok'), Path(str(fleet) + '.legacy.kept').read_bytes() == legacy, len(children()), [n for n in os.listdir(fleet.parent) if '.part' in n or n.endswith('.tmp')])
        finally:
            os.path.islink = real
            _company_restore(L, CS, w)
    for k in ('dest link', 'source link', 'folder link'):
        c.eq(seen[k][:4], (False, True, True, 0), f'{k}: the reading of the page is refused closed with a code and its constant sentence, the file in place keeps its bytes, no child ran', what=k)
    c.eq((seen['dest link'][4], seen['folder link'][4]), (['aircraft_fleet.js'], ['aircraft_fleet.js']), 'a link at the destination, or the folder of the company that is a link: nothing is copied, no temporary file is left', what='dest left')
    c.eq(seen['not a file'], (False, True, 0), 'a directory where the file should be: refused, left as it is, no child', what='not a file')
    c.eq(seen['plain'], (True, True, 1, []), 'the control: an old plain file is copied byte for byte, the page is read, no temporary file is left', what='plain')


@case('K2842', 'The site of the company: the copies set aside (`references/*.kept`) are not carried by the synchronisation — a pass of data_sync.run on a throwaway repository, with or without the gesture, commits and sends the pool and neither commits nor pushes anything under references/ (it only lists it among the changes outside the pool)',
      'K', static=True, tags=('launcher',),
      rule='Security, 23 Dec 2026 (C3 of the review of 15b821be96): data_sync commits only the paths of its POOL (`git add -A` of those paths); references/ is not in it, so a `.kept` stays on the workstation')
def k2842(c):
    sys.path.insert(0, str(c.root / 'tools'))
    DS = importlib.import_module('data_sync')
    tmp = Path(tempfile.mkdtemp(prefix='sog-kept-'))
    names = ('aircraft_fleet.js.aa.kept', 'aircraft_fleet.js.legacy.2.kept', 'defa_reference.js.bb.kept')
    try:
        remote, a = str(tmp / 'remote.git'), str(tmp / 'A')
        sh = lambda *args, cwd=str(tmp): subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True, text=True).stdout
        sh('init', '--bare', '-b', 'main', remote)
        sh('clone', '-q', remote, a)
        sh('config', 'user.name', 'essai', cwd=a)
        sh('config', 'user.email', 'essai@example.invalid', cwd=a)
        pool = Path(a, 'disponibilites', 'AAA', '2026-W44.json')
        pool.parent.mkdir(parents=True)
        pool.write_text(json.dumps({'updated_at': '2026-10-29T10:00:00Z', 'dispos': {'lun': 'x'}}), encoding='utf-8')
        refs = Path(a, 'references')
        refs.mkdir()
        for name in names:
            (refs / name).write_bytes(_kept_text('aa', 1))
        before = sorted(DS.outside_changes(a))
        r1 = DS.run(a, 'AAA')
        pool.write_text(json.dumps({'updated_at': '2026-10-30T10:00:00Z', 'dispos': {'lun': 'y'}}), encoding='utf-8')
        r2 = DS.run(a, 'AAA', '', True, None, False)
        tracked = sh('ls-files', cwd=a).split()
        sent = sh('ls-tree', '-r', '--name-only', 'main', cwd=remote).split()
        after = sorted(DS.outside_changes(a))
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    c.eq((r1.get('ok'), r2.get('ok')), (True, True), 'the passes (without and with the gesture) are made', what='passes')
    c.eq((sent, [t for t in tracked if t.startswith('references')]), (['disponibilites/AAA/2026-W44.json'], []), 'the pool is sent, nothing under references/ is committed or pushed', what='carried')
    c.eq((before, after), ([f'references/{n}' for n in sorted(names)],) * 2, 'the copies stay on the workstation, listed among the changes outside the pool (which the synchronisation ignores)', what='outside')


@case('K2843', 'The site of the company: the copies set aside are never overwritten — a different content goes to the next name (`<file>.<company>.<n>.kept`), an identical one creates nothing, the tenth different copy is refused (OSError: the reading replaces nothing); the state of the reading, saved by several at once, keeps every record and leaves no temporary file',
      'K', static=True, tags=('launcher',),
      rule='Security, 23 Dec 2026 (C2 and r2 of the review of 15b821be96): « rien n\'est effacé » holds for a second switch of company (aa, bb, aa, bb); .defa_site.json is read and written again by several requests')
def k2843(c):
    import threading
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    CS = importlib.import_module('company_site')
    seen = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        f = Path(td, 'aircraft_fleet.js')
        names = lambda: sorted(n for n in os.listdir(td) if n != 'aircraft_fleet.js')
        f.write_bytes(_kept_text('bb', 1))
        CS.keep(str(f), 'aa', 'a.example.org')
        f.write_bytes(_kept_text('bb', 2))
        CS.keep(str(f), 'aa', 'a.example.org')
        seen['two'] = (names(), Path(td, 'aircraft_fleet.js.bb.kept').read_bytes() == _kept_text('bb', 1) and Path(td, 'aircraft_fleet.js.bb.2.kept').read_bytes() == _kept_text('bb', 2))
        CS.keep(str(f), 'aa', 'a.example.org')      # the same content again
        seen['same'] = names()
        f.write_bytes(_kept_text('aa', 3, 'a.example.org'))
        CS.keep(str(f), 'aa', 'a.example.org')      # the company's own file: left alone
        seen['own'] = names()
        for n in range(3, 10):
            f.write_bytes(_kept_text('bb', n))
            CS.keep(str(f), 'aa', 'a.example.org')
        seen['nine'] = len(names())
        f.write_bytes(_kept_text('bb', 10))
        try:
            CS.keep(str(f), 'aa', 'a.example.org')
            seen['tenth'] = 'copied'
        except OSError:
            seen['tenth'] = 'refused'
        seen['after tenth'] = (len(names()), f.read_bytes() == _kept_text('bb', 10), [n for n in names() if '.part' in n])
    c.eq(seen['two'], (['aircraft_fleet.js.bb.2.kept', 'aircraft_fleet.js.bb.kept'], True), 'a different content is set aside under the next name; both copies are kept, the first untouched (aa, bb, aa, bb loses nothing)', what='two copies')
    c.eq((seen['same'], seen['own']), (['aircraft_fleet.js.bb.2.kept', 'aircraft_fleet.js.bb.kept'],) * 2, 'an identical content creates nothing, the file of the company itself is left alone', what='same and own')
    c.eq((seen['nine'], seen['tenth'], seen['after tenth']), (9, 'refused', (9, True, [])), 'nine copies at most: the tenth is refused (OSError, the reading replaces nothing), nothing is erased, no temporary file is left', what='bound')
    # the state of the reading is read and written again by the verbs and the passes at once: no record is lost, no half file is read
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _company_world(td, SITE, lambda url, answer: answer())
        codes = [f'c{n:02d}' for n in range(40)]
        errors = []

        def save(code):
            try:
                L._defa_save({'auto': True, 'last': '2026-12-23T10:00:00', 'pages': {'flotte': {'ok': True}}, 'confirmed_host': {code: f'{code}.example.org'}, 'company': code, 'host': f'{code}.example.org'})
            except Exception as e:
                errors.append(repr(e))
        try:
            ts = [threading.Thread(target=save, args=(k,)) for k in codes]
            [t.start() for t in ts]
            [t.join() for t in ts]
            doc = _company_state(L)
            seen['threads'] = (errors, sorted(doc.get('companies') or {}) == codes, sorted(doc.get('confirmed_host') or {}) == codes, [n for n in os.listdir(td) if n.endswith(('.tmp', '.part'))])
        finally:
            _company_restore(L, CS, w)
    c.eq(seen['threads'], ([], True, True, []), 'forty saves at once keep the forty records and the forty confirmations, leave no temporary file', what='saves at once')


def _legacy_world(td, sites, rows=None, stamp=None, state=None, kept=None, code='aa'):
    """A guard world (see `_guard_world`) with an OLD fleet file (no stamp unless `stamp`) at the address that the pages load (the folder of `default`) and an OLD state (no company), what a workstation holds before the companies: the aircraft of the page (F-AAAA, its place and the date since which it is there) and one added by hand (F-HAND). `code`: the company whose host the old state confirms."""
    L, CS, w, cmds = _guard_world(td, sites)
    sys.path.insert(0, str(ROOT / 'AircraftDB'))
    try:
        DF = importlib.import_module('datafile')
    finally:
        sys.path.remove(str(ROOT / 'AircraftDB'))
    row = lambda reg, at: {'operator': 'ALAT', 'type': 'ZZQ1', 'variant': '', 'registration': reg, 'tacticalNumber': '', 'number': '', 'callsigns': ['CALL1'], 'base': 'LFPG', 'operational': True, 'location': 'LFPG', 'locationAt': at}
    fleet = Path(L.DATA, 'references', 'aircraft_fleet.js')
    fleet.write_text(DF.render(['an old file'], {'rows': rows or [row('F-AAAA', '2020-01-01T00:00:00Z'), row('F-HAND', '2021-02-02T00:00:00Z')]}, 'dataOverride:fleet:v1', 'window.DEFA_FLEET = data.rows; window.DEFA_FLEET_META = META;',
                                '2026-01-01T00:00:00.000Z', stamp), encoding='utf-8', newline='\n')
    today = datetime.datetime.now().isoformat(timespec='seconds')
    old_state = state or {'auto': True, 'last': today, 'pages': {'flotte': {'at': today, 'url': 'https://a.example.org/flotte.php', 'ok': True, 'message': 'old record'}}, 'confirmed_host': {code: 'a.example.org'}}
    Path(L.DEFA_STATE).write_text(json.dumps(old_state, indent=1), encoding='utf-8')
    for name in kept or ():
        Path(L.DATA, 'references', name).write_bytes(b'x')
    return L, CS, w, cmds, fleet, fleet.read_bytes(), old_state


ONE_SITE = {'aa': 'a.example.org'}
ADOPT_PAGES = {'flotte': 'https://a.example.org/flotte.php', 'log': ''}
LEGACY_DATES = ('locationAt":"2020-01-01T00:00:00Z"', 'locationAt":"2021-02-02T00:00:00Z"')


@case('K2844', 'The site of the company, the FIRST reading with an old file and an old state (no company), ONE company set on the workstation and nothing that says another: the old file and the old state are ADOPTED — the mark is put and nothing else changes (the lines, the dates « emplacement depuis », the attempt of the day, the pages), no copy set aside, no note; for `default` in place (the address of the pages), for a company with a code in a COPY in its folder (the old file stays)',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 23 Dec 2026 (via the relay): adopt on a FACT READ, not on a guess; the adoption puts the mark and changes nothing else; the folder per company (29 Dec 2026): the old file is copied, never moved or erased')
def k2844(c):
    seen = {}
    for code in ('default', 'aa'):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            L, CS, w, cmds, legacy_path, legacy, old_state = _legacy_world(td, {code: 'a.example.org'}, code=code)
            slot = _slot(L, code, 'aircraft_fleet.js')
            before = Path(L.DEFA_STATE).read_bytes()
            try:
                st = L.defa_state(code)
                seen[code, 'state view'] = (st.get('last') == old_state['last'], sorted(st.get('pages')), st.get('alone'), Path(L.DEFA_STATE).read_bytes() == before)
                auto = L.defa_refresh(auto=True, code=code, pages=ADOPT_PAGES)      # « read today » is the word of the old state, adopted: nothing is read
                seen[code, 'auto'] = (auto.get('skipped'), len(w['opens']))
                expected = re.sub(r'const META = \{"updatedAt":"2026-01-01T00:00:00.000Z"\};', 'const META = {"updatedAt":"2026-01-01T00:00:00.000Z","company":"%s","host":"a.example.org"};' % code, legacy.decode('utf-8'))
                dest = CS.settle(L.DATA, code, 'a.example.org', 'aircraft_fleet.js', True)
                seen[code, 'unit'] = (Path(dest) == slot, slot.read_text(encoding='utf-8') == expected and expected != legacy.decode('utf-8'), legacy_path.read_bytes() == legacy if code != 'default' else True)
                r = L.defa_refresh(force=True, code=code, pages=ADOPT_PAGES)
                meta, regs = _guard_meta(slot)
                text = slot.read_text(encoding='utf-8')
                seen[code, 'read'] = (r.get('ran'), r.get('note', ''), regs, meta.get('company'), LEGACY_DATES[0] in text, LEGACY_DATES[1] in text, _kept_all(L))
                seen[code, 'record'] = (_company_state(L).get('companies') or {}).get(code, {}).get('company')
                seen[code, 'old'] = legacy_path.read_bytes() == legacy if code != 'default' else None
            finally:
                _company_restore(L, CS, w)
        c.eq(seen[code, 'state view'], (True, ['flotte'], True, True), f'`{code}`: the old attempt and the old pages are the company\'s (adopted on the fact that it is alone), and reading them writes nothing', what=f'{code} state view')
        c.eq(seen[code, 'auto'], (True, 0), f'`{code}`: a reading of its own accord the same day is skipped (the old attempt counts), nothing is opened', what=f'{code} auto')
        c.eq(seen[code, 'unit'], (True, True, True), f'`{code}`: the adoption puts the mark in the META of the file of the company and changes nothing else (byte for byte); the old file stays as it was when it is copied', what=f'{code} unit')
        c.eq(seen[code, 'read'], (True, '', ['F-AAAA', 'F-HAND'], code, True, True, []), f'`{code}`: the reading that follows keeps the lines (the one added by hand too) and the dates since which an aircraft is where it is, sets nothing aside, says no note', what=f'{code} read')
        c.eq(seen[code, 'record'], code, f'`{code}`: the state now holds the record of the company with its mark', what=f'{code} record')
    c.ok(seen['aa', 'old'], 'the old file', 'a company with a code copies the old file into its folder: the old one is not moved, not stamped, not erased')


@case('K2845', 'The site of the company, the FIRST reading with an old file and an old state when SEVERAL companies are set: they are read again — the old file is set aside (`.legacy.kept`, byte for byte), the old state stays in the file, and the reading says it ONCE (`note: reread`, a closed code, never a path), not at the next reading',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 23 Dec 2026 (via the relay): in every case but one company, the old is kept aside and the reading says so once; the old file is the file of `default` (the address of the pages)')
def k2845(c):
    seen = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w, cmds, fleet, legacy, old_state = _legacy_world(td, {'default': 'a.example.org', 'bb': 'b.example.org'}, code='default')
        try:
            st = L.defa_state('default')
            seen['state'] = (st.get('last'), st.get('pages'), st.get('alone'))
            first = L.defa_refresh(force=True, code='default', pages=ADOPT_PAGES)
            kept = Path(str(fleet) + '.legacy.kept')
            seen['first'] = (first.get('note'), kept.exists() and kept.read_bytes() == legacy, _guard_meta(fleet)[1], _guard_meta(fleet)[0].get('company'), LEGACY_DATES[0] in fleet.read_text(encoding='utf-8'))
            seen['text'] = json.dumps(first)
            second = L.defa_refresh(force=True, code='default', pages=ADOPT_PAGES)
            seen['second'] = (second.get('note', ''), _kept_all(L))
            after = _company_state(L)
            seen['old state'] = (after.get('last'), after.get('pages'))
        finally:
            _company_restore(L, CS, w)
    c.eq(seen['state'], ('', {}, False), 'with two companies the old state is no company\'s: « jamais »', what='state')
    c.eq(seen['first'], ('reread', True, ['F-AAAA'], 'default', False), 'the old file is read again for the company (the lines of the page only, the dates start again) and the old one is set aside byte for byte', what='first')
    c.ok(os.path.basename(str(fleet)) not in seen['text'] and 'kept' not in seen['text'] and 'references' not in seen['text'], seen['text'][:200], 'the answer says the closed code, never the path of a file')
    c.eq(seen['second'], ('', ['aircraft_fleet.js.legacy.kept']), 'the next reading says nothing and sets nothing more aside (the file is the company\'s now)', what='second')
    c.eq(seen['old state'], (old_state['last'], old_state['pages']), 'the old attempt and the old pages stay in the file of the state, never erased', what='old state')


@case('K2846', 'The site of the company, ONE company set but a fact that says it is not the same: the host that the old file keeps is not today\'s, the host that the old state keeps (its confirmed host, the address of its pages) is not today\'s, or a copy set aside by an earlier reading is there — nothing is adopted: the old file is set aside and read again, the note is said once',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 23 Dec 2026 (via the relay): adopt only when nothing on the workstation says that there was another company or another host')
def k2846(c):
    seen = {}
    old_pages = {'flotte': {'at': '2026-01-01T00:00:00', 'url': 'https://old.example.org/flotte.php', 'ok': True, 'message': 'old record'}}
    for label, kw in (('file host', {'stamp': {'host': 'old.example.org'}}),
                      ('confirmed host', {'state': {'auto': True, 'last': '2026-01-01T00:00:00', 'pages': {}, 'confirmed_host': {'default': 'old.example.org'}}}),
                      ('page host', {'state': {'auto': True, 'last': '2026-01-01T00:00:00', 'pages': old_pages, 'confirmed_host': {'default': 'a.example.org'}}}),
                      ('a copy aside', {'kept': ['defa_reference.js.bb.kept']})):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            L, CS, w, cmds, fleet, legacy, old_state = _legacy_world(td, {'default': 'a.example.org'}, code='default', **kw)
            try:
                st = L.defa_state('default')
                r = L.defa_refresh(force=True, code='default', pages=ADOPT_PAGES)
                kept = Path(str(fleet) + '.legacy.kept')
                seen[label] = (st.get('last'), st.get('alone'), r.get('note'), kept.exists() and kept.read_bytes() == legacy, _guard_meta(fleet)[1], LEGACY_DATES[0] in fleet.read_text(encoding='utf-8'))
            finally:
                _company_restore(L, CS, w)
    c.eq(seen, {k: ('', False, 'reread', True, ['F-AAAA'], False) for k in seen}, 'each fact refuses the adoption: the old state is no one\'s, the old file is set aside byte for byte and read again (the dates start again), the note is said', what='no adoption')


# ---- the folder per company (29 Dec 2026): the files that the launcher produces are in references/<code>/ (`default`: the address that the pages load) ----

@case('K2901', 'The site of the company, the FOLDER PER COMPANY: changing company ten times (aa, bb, aa, bb…) refuses no reading, sets nothing aside (no `.kept`), says no note, and leaves each company its own files (references/<code>/) intact byte for byte',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 29 Dec 2026: the guard goes with the folder per company; changing company moves nothing and uses up no copy; each company reads its own files')
def k2901(c):
    seen = {'runs': [], 'refused': [], 'notes': [], 'intact': []}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w, cmds = _guard_world(td, GUARD_SITES)
        files = lambda code: [_slot(L, code, n) for n in ('aircraft_fleet.js', 'defa_reference.js')]
        try:
            for n in range(10):
                code = ('aa', 'bb')[n % 2]
                other = {p: p.read_bytes() for p in files('bb' if code == 'aa' else 'aa') if p.exists()}
                r = L.defa_refresh(force=True, code=code, pages=GUARD_PAGES(GUARD_SITES[code]))
                seen['runs'].append(r.get('ran'))
                seen['refused'].append(r.get('refused'))
                seen['notes'].append(r.get('note', ''))
                seen['intact'].append((n < 2 and not other) or (bool(other) and all(p.read_bytes() == b for p, b in other.items())))
            seen['kept'] = _kept_all(L)
            seen['rows'] = {code: (_guard_meta(files(code)[0])[1], _guard_meta(files(code)[0])[0].get('company'), _guard_meta(files(code)[1])[0].get('company')) for code in GUARD_SITES}
            seen['tree'] = sorted(str(p.relative_to(Path(L.DATA, 'references'))).replace(os.sep, '/') for p in Path(L.DATA, 'references').rglob('*') if p.is_file())
        finally:
            _company_restore(L, CS, w)
    c.eq((seen['runs'], seen['refused'], seen['notes']), ([True] * 10, [None] * 10, [''] * 10), 'ten readings, one after the other for `aa` and `bb`: every one is made, none is refused, none says that a file was set aside', what='ten readings')
    c.eq((seen['intact'], seen['kept']), ([True] * 10, []), 'the files of the company that is NOT read are the same bytes before and after each reading, and no copy is set aside anywhere under references/', what='intact')
    c.eq(seen['rows'], {'aa': (['F-AAAA'], 'aa', 'aa'), 'bb': (['F-BBBB'], 'bb', 'bb')}, 'each company holds the aircraft of its own site, marked with its own company', what='rows')
    c.eq(seen['tree'], ['aa/aircraft_fleet.js', 'aa/defa_reference.js', 'bb/aircraft_fleet.js', 'bb/defa_reference.js'], 'two folders, two files each, nothing else under references/ (no file at the address of `default`)', what='tree')


@case('K2902', 'The site of the company, the folder per company is NOT carried by the synchronisation: references/<code>/ is outside POOL (the path of `produced` never starts with a folder of the pool, whatever the code) and a pass of data_sync.run on a throwaway repository, with or without the gesture, commits and sends the pool and nothing of references/aa/ or references/bb/ (it only lists them among the changes outside the pool)',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 29 Dec 2026: the produced files of a company must not go to the repository of the other companies; proof by the code, like K2842')
def k2902(c):
    sys.path.insert(0, str(c.root / 'tools'))
    DS = importlib.import_module('data_sync')
    CS = importlib.import_module('company_site')
    top = lambda code: os.path.relpath(CS.produced('/d', code, 'aircraft_fleet.js'), '/d').replace(os.sep, '/').split('/')[0]
    tops = {code: top(code) for code in ('default', 'aa', 'airline', 'sia', 'config', 'registry', 'odv', 'cr', 'missions', 'atc')}
    c.eq([CS.produced('/d', code, 'aircraft_fleet.js') for code in ('disponibilites', 'utilisateurs', 'Airline', 'perso', '../airline')], [''] * 5, 'a name that is not a code (too long, upper case, `perso`, a path) gives no address', what='no address')
    tmp = Path(tempfile.mkdtemp(prefix='sog-folder-'))
    names = ('references/aa/aircraft_fleet.js', 'references/aa/defa_reference.js', 'references/bb/aircraft_fleet.js', 'references/aa/aircraft_fleet.js.legacy.kept', 'references/airline/aircraft_fleet.js')
    try:
        remote, a = str(tmp / 'remote.git'), str(tmp / 'A')
        sh = lambda *args, cwd=str(tmp): subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True, text=True).stdout
        sh('init', '--bare', '-b', 'main', remote)
        sh('clone', '-q', remote, a)
        sh('config', 'user.name', 'essai', cwd=a)
        sh('config', 'user.email', 'essai@example.invalid', cwd=a)
        pool = Path(a, 'disponibilites', 'AAA', '2026-W44.json')
        pool.parent.mkdir(parents=True)
        pool.write_text(json.dumps({'updated_at': '2026-10-29T10:00:00Z', 'dispos': {'lun': 'x'}}), encoding='utf-8')
        for name in names:
            Path(a, name).parent.mkdir(parents=True, exist_ok=True)
            Path(a, name).write_bytes(_kept_text('aa', 1))
        before = sorted(DS.outside_changes(a))
        r1 = DS.run(a, 'AAA')
        pool.write_text(json.dumps({'updated_at': '2026-10-30T10:00:00Z', 'dispos': {'lun': 'y'}}), encoding='utf-8')
        r2 = DS.run(a, 'AAA', '', True, None, False)
        tracked = sh('ls-files', cwd=a).split()
        sent = sh('ls-tree', '-r', '--name-only', 'main', cwd=remote).split()
        after = sorted(DS.outside_changes(a))
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    c.eq(tops, {k: 'references' for k in tops}, 'whatever the code (even the name of a folder of the pool: airline, sia, config…), the produced file is under references/, which is not in POOL', what='top folder')
    c.ok(not any(t == p or t.startswith(p + '/') for t in tops.values() for p in DS.POOL), tops, 'no top folder of `produced` is a folder of the pool')
    c.eq((r1.get('ok'), r2.get('ok')), (True, True), 'the passes (without and with the gesture) are made', what='passes')
    c.eq((sent, [t for t in tracked if t.startswith('references')]), (['disponibilites/AAA/2026-W44.json'], []), 'the pool is sent, nothing under references/ is committed or pushed', what='carried')
    c.eq((before, after), (sorted(names),) * 2, 'the folders of the companies and their copies stay on the workstation, listed among the changes outside the pool (which the synchronisation ignores)', what='outside')


@case('K2903', 'The site of the company, the BOUND of the copies set aside is reached (nine `.kept`) and a reading would have to set a tenth aside: the reading is REFUSED closed (`refused: \'kept-full\'`) BEFORE anything is moved, copied, written, asked to the site or run — the data folder and the state are identical byte for byte — while the reading of a company whose own file is in place is NOT refused; the screen says it in four languages from that closed field',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 29 Dec 2026 (via the relay): the bound stays as a safeguard; if it is reached it refuses the CHANGE, before moving anything; « Rien n\'a été modifié » must be true')
def k2903(c):
    seen = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w, cmds = _guard_world(td, GUARD_SITES)
        read = lambda code: L.defa_refresh(force=True, code=code, pages=GUARD_PAGES(GUARD_SITES[code]))
        tree = lambda: {str(p.relative_to(td)): p.read_bytes() for p in sorted(Path(td).rglob('*')) if p.is_file()}
        try:
            read('aa')
            read('bb')
            foreign = _slot(L, 'aa', 'aircraft_fleet.js')
            foreign.write_bytes(_kept_text('bb', 99))      # a file that is not the file of `aa` (another company) where hers is read
            for n in range(1, 10):
                Path(str(foreign) + ('.bb.kept' if n == 1 else f'.bb.{n}.kept')).write_bytes(_kept_text('bb', n))
            for n in range(1, 10):
                Path(str(_slot(L, 'bb', 'defa_reference.js')) + ('.legacy.kept' if n == 1 else f'.legacy.{n}.kept')).write_bytes(_kept_text('cc', n))      # nine copies next to a file that IS the company's own
            before, opens, children = tree(), len(w['opens']), len(cmds)
            r = read('aa')
            seen['refused'] = (r.get('refused'), 'ran' in r, len(w['opens']) - opens, len(cmds) - children)
            seen['same'] = tree() == before
            seen['text'] = r == {**L.defa_state('aa'), 'refused': 'kept-full'}      # the state as the route tells it, and the one closed field: nothing else (no path, no name of file)
            room = getattr(CS, 'room', lambda *a: 'absent')
            seen['unit'] = (room(L.DATA, 'aa', 'a.example.org', False), room(L.DATA, 'bb', 'b.example.org', False), room(L.DATA, '../x', 'a.example.org', False), room(L.DATA, None, 'a.example.org', False))
            try:
                CS.keep(str(foreign), 'aa', 'a.example.org')
                seen['keep'] = 'copied'
            except OSError as e:
                seen['keep'] = type(e).__name__
            seen['keep tree'] = tree() == before
            r = read('bb')      # the company whose files are its own: nine copies are there, none is needed
            seen['own'] = (r.get('ran'), r.get('refused'), len(w['opens']) - opens, _guard_meta(_slot(L, 'bb', 'aircraft_fleet.js'))[1])
            after = tree()
            seen['aa untouched'] = all(after.get(k) == v for k, v in before.items() if k.replace(os.sep, '/').startswith('data/references/aa/'))
        finally:
            _company_restore(L, CS, w)
    c.eq(seen['refused'], ('kept-full', False, 0, 0), 'the reading that would need a tenth copy answers the closed field `refused: kept-full`, is not run, asks nothing to the site (no open), starts no child', what='refused')
    c.ok(seen['same'], 'tree', 'Rien n\'a été modifié is TRUE: every file under the data folder, the copies and the state of the reader are the same bytes before and after the refusal (nothing moved, copied, written, no attempt recorded)')
    c.ok(seen['text'], 'answer', 'the answer is the state of the company as the route tells it plus the closed field `refused`: no path, no name of file')
    c.eq(seen['unit'], ('kept-full', '', '', ''), '`room` says it for the company that has a foreign file to set aside, and nothing for the company whose files are its own, for a code that is refused, or for no code', what='room')
    c.eq((seen['keep'], seen['keep tree']), ('Full', True), 'the unit that sets a file aside still refuses the tenth copy (a subclass of OSError), and refuses it before it writes', what='keep')
    c.eq((seen['own'][:2], seen['own'][3]), ((True, None), ['F-BBBB']), 'the reading of the company whose own file is in place is NOT refused, with nine copies next to it, and it makes its fleet', what='own')
    c.ok(seen['aa untouched'], 'aa', 'what the refusal left in the folder of `aa` is still there after the other company was read')
    js = Path(c.root, 'shared', 'defa_site.js').read_text(encoding='utf-8')
    base = ('Flotte et journal non relus sur le site de la compagnie : trop d’anciens fichiers sont gardés sur ce poste. Rien n’a été modifié.', 'Fleet and flight log not read again from the company’s website: too many old files are kept on this computer. Nothing has been modified.',
            'Flotte und Flugbuch wurden nicht neu von der Website der Fluggesellschaft gelesen: Auf diesem Rechner sind zu viele alte Dateien aufbewahrt. Nichts wurde geändert.', 'Flota y diario no releídos desde el sitio de la aerolínea: se conservan demasiados archivos antiguos en este equipo. No se ha modificado nada.')
    c.ok("s?.refused === 'kept-full'" in js and all(p in js for p in base), js[:200], 'the screen reads the closed field and says the sentence in French, English, German and Spanish (« Rien n’a été modifié. » ends it)')
    # the tail « Signalez-le… » names the button of the header of the frame by its EXACT label, read from frame/app.js (if the label of the frame changes, this case goes red), and is said only when that button is in the page and shown
    app = Path(c.root, 'frame', 'app.js').read_text(encoding='utf-8')
    m = re.search(r"son nom entier, l'icône seule\n\s*report: \[('[^\n]*?'),\s*('[^\n]*?'),\s*('[^\n]*?'),\s*'([^\n]*?)'\s*\]", app)
    labels = [x.strip("'") for x in m.groups()] if m else []
    tails = ('Signalez-le par le bouton « {} », en haut de l’écran : cela ne devrait pas arriver.', 'Report it with the button “{}”, at the top of the screen: this should not happen.',
             'Melden Sie es mit der Schaltfläche „{}“ oben auf dem Bildschirm: Das sollte nicht vorkommen.', 'Comuníquelo con el botón «{}», en la parte superior de la pantalla: no debería ocurrir.')
    c.ok(len(labels) == 4 and all(t.format(lab) in js for t, lab in zip(tails, labels)), labels, 'the tail is said in four languages with the EXACT label of the button « Signaler » of the frame (frame/app.js, `report`)')
    c.ok("document.getElementById('fSignal')" in js and 'signal && !signal.hidden' in js and "'fSignal'" in app and 'hidden' in app, 'fSignal', 'the tail is said only when the button `fSignal` is in the page and not hidden (a fact read at the notification, no observer, no timer); a page without the frame says the sentence only')
    c.ok('MutationObserver' not in js and 'setInterval' not in js, 'js', 'and nothing in the file watches the button')


@case('K2904', 'The site of the company, a poste with ONE company `default` reads what it read before the folders: the files stay at the address that the pages load (references/aircraft_fleet.js), the personal aircraft at theirs, and the rows that the types pass reads are the rows of THE company (its file, its folder), never those of another',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 29 Dec 2026: a poste with one company must see exactly what it saw; the pages (data_files.js, examples/, jeu_essai) are not changed; shared/defa_site.js sends a `code` only when the caller gives one')
def k2904(c):
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    CS = importlib.import_module('company_site')
    d = os.path.join('x', 'data')
    got = {'default': CS.produced(d, 'default', 'aircraft_fleet.js'), 'none': CS.produced(d, None, 'aircraft_personal.js'), 'aa': CS.produced(d, 'aa', 'defa_reference.js')}
    c.eq({k: os.path.relpath(v, d).replace(os.sep, '/') for k, v in got.items()}, {'default': 'references/aircraft_fleet.js', 'none': 'references/aircraft_personal.js', 'aa': 'references/aa/defa_reference.js'}, 'the address of `default` and of the personal file is the one that the pages load; another company has its folder', what='addresses')
    seen = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w, cmds = _guard_world(td, {'default': 'a.example.org', 'aa': 'a.example.org', 'bb': 'b.example.org'})
        try:
            for code in ('default', 'bb'):
                L.defa_refresh(force=True, code=code, pages=GUARD_PAGES('b.example.org' if code == 'bb' else 'a.example.org'))
            Path(L.DATA, 'references', 'aircraft_personal.js').write_text(Path(L.DATA, 'references', 'aircraft_fleet.js').read_text(encoding='utf-8'), encoding='utf-8')
            rows = lambda code, name='aircraft_fleet.js': [r.get('registration') for r in L._data_rows(name, 'rows', code)]
            seen['rows'] = (rows('default'), rows('bb'), rows('aa'), rows(None, 'aircraft_personal.js'))
        finally:
            _company_restore(L, CS, w)
    c.eq(seen['rows'], (['F-AAAA'], ['F-BBBB'], [], ['F-AAAA']), 'the rows that the types pass reads: `default` its file, `bb` its folder, `aa` (nothing read yet) nothing, the personal file as before', what='rows by company')
    # the page asks the launcher for a company only when the caller says which (the V2 pages do not: they stay `default`); the launcher validates it
    import shutil
    node = shutil.which('node')
    if not node:
        c.ok(True, 'skipped', 'SKIPPED: Node is not here: the requests of the page were not run')
        return
    script = r"""
const fs = require('fs'), vm = require('vm');
const calls = [];
const window = {}; window.window = window;
const ctx = vm.createContext({ window, console, location: { protocol: 'http:', origin: 'http://127.0.0.1:8773', href: 'http://127.0.0.1:8773/x' },
  sessionStorage: { getItem: () => '1', setItem() {} }, localStorage: { getItem: () => null }, setTimeout() {}, URL,
  fetch: (url, o) => { calls.push([String(url), o.method, o.body === undefined ? null : o.body]); return Promise.resolve({ ok: true, json: async () => ({}) }); } });
vm.runInContext(fs.readFileSync('shared/defa_site.js', 'utf8'), ctx);
(async () => {
  const D = window.DefaSite;
  await D.status(); await D.status({ code: 'aa' }); await D.status({ code: 'a/b?x=1&y' });
  await D.refresh({ force: true }); await D.refresh({ force: true, code: 'aa' }); await D.refresh({ auto: true });
  await D.setAuto(true);
  console.log(JSON.stringify(calls));
})();
"""
    r = subprocess.run([node, '-e', script], cwd=str(c.root), capture_output=True, text=True, timeout=60)
    try:
        calls = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        calls = [r.stdout[-300:], r.stderr[-300:]]
    root = 'http://127.0.0.1:8773/__setup/defa-site'
    pages = '"pages":{"flotte":"","log":""}'
    c.eq(calls, [[root, 'GET', None], [root + '?code=aa', 'GET', None], [root + '?code=a%2Fb%3Fx%3D1%26y', 'GET', None],
                 [root, 'POST', '{"refresh":true,"force":true,"auto":false,' + pages + '}'], [root, 'POST', '{"refresh":true,"force":true,"auto":false,' + pages + ',"code":"aa"}'],
                 [root, 'POST', '{"refresh":true,"force":false,"auto":true,' + pages + '}'], [root, 'POST', '{"auto_enabled":true}']],
         'without the option the requests are exactly those of before (same URL, same body: the V2 pages stay `default`); with `{ code: \'aa\' }` the GET carries `?code=aa` (encoded) and the POST a `code` field, nothing else changes', what='requests')


@case('K2905', 'The site of the company, nothing is built from what the page says: a code that is not a company code (`../x`, `aa/../bb`, upper case, a reserved name, `perso`, thousands of signs, not a string) reads nothing, writes nothing, creates no folder, asks nothing to the site — the data folder is identical byte for byte and the state keeps no record of it — and the helper that settles a file refuses it, as it refuses a file name that has a separator',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 29 Dec 2026: the company code goes through `code_fault` before any path is built (the page sends it)')
def k2905(c):
    seen = {'settle': [], 'name': [], 'produced': []}
    bad = ['../x', 'aa/../bb', 'AA', 'con', 'perso', 'x' * 3000, 'aa\\bb', '', 'a' * 9, '..', 5, ['aa'], {'a': 1}]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w, cmds = _guard_world(td, GUARD_SITES)
        tree = lambda: sorted((str(p.relative_to(td)), p.read_bytes() if p.is_file() else None) for p in Path(td, 'data').rglob('*'))      # the data folder (the state of the reader may be written with no record of the code)
        try:
            before, opens = tree(), len(w['opens'])
            for code in bad:
                try:
                    L.defa_refresh(force=True, code=code, pages=GUARD_PAGES('a.example.org'))
                except (TypeError, ValueError, AttributeError):
                    pass      # an error of the launcher for a value that is not a string: never a path
                try:
                    CS.settle(L.DATA, code, 'a.example.org', 'aircraft_fleet.js', True)
                    seen['settle'].append('made')
                except OSError:
                    seen['settle'].append('refused')
                seen['produced'].append(CS.produced(L.DATA, code, 'aircraft_fleet.js'))
            seen['tree'] = tree() == before
            seen['opens'] = len(w['opens']) - opens
            seen['records'] = sorted((_company_state(L).get('companies') or {}))
            for name in ('../x.js', 'a/b.js', ''):
                try:
                    CS.settle(L.DATA, 'aa', 'a.example.org', name, True)
                    seen['name'].append('made')
                except OSError:
                    seen['name'].append('refused')
            seen['name tree'] = tree() == before
        finally:
            _company_restore(L, CS, w)
    c.ok(seen['tree'] and seen['opens'] == 0 and len(cmds) == 0 and seen['records'] == [], (seen['tree'], seen['opens'], len(cmds), seen['records']), 'a code that is not a code: nothing is written or created in the data folder, no record in the state, no open, no child')
    c.eq((seen['settle'], seen['produced']), (['refused'] * len(bad), [''] * len(bad)), 'the helper that settles a file refuses each of them (OSError) before creating any folder, and `produced` builds no address', what='settle')
    c.eq((seen['name'], seen['name tree']), (['refused'] * 3, True), 'and a name of file that has a separator or is empty', what='name')


def _migrate(L, code, dry=False, auto=False, lock=None, raw=False, data=None):
    """The REAL verb `airline/migrate` (tools/regen/airline.py) on the data folder of the world, with the context that the launcher gives it (the state of the reader, the lock of the reading); `raw`: the arguments without the check of the verb (a hostile body that would get past it)."""
    import importlib.util
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    spec = importlib.util.spec_from_file_location('regen_airline_k2906', ROOT / 'tools' / 'regen' / 'airline.py')
    A = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(A)
    args = {'dry': dry, 'code': code}
    if not raw:
        args = A.check_migrate(args)
    return A.migrate(types.SimpleNamespace(log=lambda *a, **k: None, auto=auto), args, {'data': data or L.DATA, 'defa_state': L.DEFA_STATE, 'defa_lock': lock if lock is not None else L.DEFA_LOCK})


@case('K2906', 'The site of the company, a poste of ONE company `default` whose site was confirmed by a gesture, then the REAL `airline/migrate` (the setting is copied to airline/aa/, the old one stays): the copy is the SAME company (same public site, same name) — it is counted once, takes the confirmed host, the old state (or the record of `default`) and the files (copied into its folder, the old ones stay), sets no copy aside, and the site is asked only at the host of the gesture; a copy that says another site is another company: nothing is taken',
      'K', static=True, tags=('launcher',),
      rule='BUGS / Réglages, 29 Dec 2026: after airline/migrate the old settings.json stays, so two settings are seen; the migrated company must not be read as « another company » (alone, confirmed host, state, files)')
def k2906(c):
    seen = {}
    for label, marked in (('old poste', False), ('marked poste', True)):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            if marked:
                L, CS, w, cmds = _guard_world(td, {'default': 'a.example.org'})
                L.defa_refresh(force=True, code='default', pages=GUARD_PAGES('a.example.org'))      # the gesture: confirms the host for `default`, makes its files and its record
                legacy_path = _slot(L, 'default', 'aircraft_fleet.js')
                legacy = legacy_path.read_bytes()
                _company_new_day(L)
            else:
                L, CS, w, cmds, legacy_path, legacy, old_state = _legacy_world(td, {'default': 'a.example.org'}, code='default', state={'auto': True, 'last': '', 'pages': {'flotte': {'at': '2026-01-01T00:00:00', 'url': 'https://a.example.org/flotte.php', 'ok': True, 'message': 'old record'}}, 'confirmed_host': {'default': 'a.example.org'}})
            try:
                opens = len(w['opens'])
                m = _migrate(L, 'aa')
                seen[label, 'migrate'] = (m.get('ok'), m.get('site'), CS.same(L.DATA, 'aa'), CS.same(L.DATA, 'default'), _company_file(L, 'default') is not None)
                st = L.defa_state('aa')
                seen[label, 'state'] = (st.get('alone'), st.get('confirmed_host'), L.sites_view('aa')['company']['confirmed'])
                r = L.defa_refresh(auto=True, code='aa', pages=GUARD_PAGES('a.example.org'))      # of its own accord: only the host that a gesture confirmed
                slot = _slot(L, 'aa', 'aircraft_fleet.js')
                meta, regs = _guard_meta(slot)
                seen[label, 'read'] = (r.get('ran'), r.get('note', ''), r.get('refused'), regs, meta.get('company'), meta.get('host'), _kept_all(L), sorted({o.split('/')[2] for o in w['opens'][opens:]}), len(w['opens']) - opens)
                seen[label, 'old'] = (legacy_path.read_bytes() == legacy) if not marked else (_guard_meta(legacy_path)[0].get('company') == 'default')
                seen[label, 'confirmed'] = _company_confirmed(L, 'aa')
                L.defa_refresh(auto=True, code='default', pages=GUARD_PAGES('a.example.org'))
                seen[label, 'default'] = (_kept_all(L), _guard_meta(legacy_path)[0].get('company'))
            finally:
                _company_restore(L, CS, w)
        c.eq(seen[label, 'migrate'], (True, 'confirmed', True, False, True), f'{label}: the verb copies the setting and keeps the old one, carries the host that the gesture confirmed (`site: confirmed`); the copy is the same company as `default`', what=f'{label} migrate')
        c.eq(seen[label, 'state'], (True, {'aa': 'a.example.org'}, True), f'{label}: the migrated company is ALONE (counted once), has the host that the migration carried from `default`, and the sites list says it is confirmed', what=f'{label} state')
        c.eq(seen[label, 'read'], (True, '', None, ['F-AAAA'] if marked else ['F-AAAA', 'F-HAND'], 'aa', 'a.example.org', [], ['a.example.org'], 2), f'{label}: the first reading under the new code is made of its own accord, adopted (the lines, the one added by hand too), no copy set aside, no note, and only the host of the gesture is asked (two opens)', what=f'{label} read')
        c.eq((seen[label, 'old'], seen[label, 'confirmed']), (True, 'a.example.org'), f'{label}: the old file is still there as it was, and the confirmation is kept for the new code', what=f'{label} old')
        c.eq(seen[label, 'default'], ([], 'default'), f'{label}: `default` goes on reading its own files, nothing set aside either', what=f'{label} default')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:      # the control: a copy that says another site is another company
        L, CS, w, cmds, legacy_path, legacy, old_state = _legacy_world(td, {'default': 'a.example.org'}, code='default')
        try:
            _migrate(L, 'aa')
            _company_set(L, 'https://b.example.org/', 'aa')
            opens = len(w['opens'])
            st = L.defa_state('aa')
            r = L.defa_refresh(auto=True, code='aa', pages=GUARD_PAGES('b.example.org'))
            seen['other'] = (CS.same(L.DATA, 'aa'), st.get('alone'), st.get('confirmed_host'), st.get('last'), [p.get('why') for p in r.get('pages', {}).values()], len(w['opens']) - opens, legacy_path.read_bytes() == legacy, _slot(L, 'aa', 'aircraft_fleet.js').exists())
        finally:
            _company_restore(L, CS, w)
    c.eq(seen['other'], (False, False, {'aa': 'a.example.org'}, '', ['changed', 'changed'], 0, True, False), 'a copy that was changed to ANOTHER site afterwards is another company — not alone, no state taken, no file of `default` taken; the host carried at the migration is no longer the setting, so the reading of its own accord says `changed` and asks nothing', what='other site')


def _six_world(td, site, confirmed=None, state=None):
    """A data folder with the setting of `default` (its site) and, when `confirmed` (the host that a gesture of this workstation confirmed for `default`) or `state` is given, the state of the reader."""
    L, CS, w = _company_world(td, site, lambda url, answer: answer())
    if state is not None or confirmed is not None:
        Path(L.DEFA_STATE).write_text(json.dumps(state if state is not None else {'auto': True, 'confirmed_host': {'default': confirmed}}, indent=1), encoding='utf-8')
    return L, CS, w


@case('K2907', 'The site of the company, the REAL `airline/migrate` carries the host that the gesture of this workstation confirmed for `default` to the NEW code only when the site that it copied is EXACTLY that host (lower case, IDNA, https, port 443, public): another host, a suffix, a port, a private address, no confirmed host, or no state: nothing is carried (the state is the same bytes, or still absent), nothing is read from the network',
      'K', static=True, tags=('launcher',),
      rule='Security (via BUGS), 29 Dec 2026, conditions 1, 3, 5 and 6: identity of the host, public at the time, no network read by the migration; a site that comes from another pilot by the synchronisation is never the confirmed host')
def k2907(c):
    rows = [('same host', 'https://flotte.example.org/', 'flotte.example.org', 'confirmed'),
            ('upper case and a path', 'https://Flotte.Example.ORG/page', 'flotte.example.org', 'confirmed'),
            ('international name', 'https://exämple.org/', 'xn--exmple-cua.org', 'confirmed'),
            ('another host', 'https://flotte.example.org/', 'old.example.org', 'none'),
            ('a suffix', 'https://flotte.example.org/', 'example.org', 'none'),
            ('a longer name', 'https://flotte.example.org/', 'xflotte.example.org', 'none'),
            ('a port', 'https://flotte.example.org:8443/', 'flotte.example.org', 'none'),
            ('not https', 'http://flotte.example.org/', 'flotte.example.org', 'none'),
            ('private address', 'https://192.168.0.1/', '192.168.0.1', 'none'),
            ('loopback', 'https://localhost/', 'localhost', 'none'),
            ('no confirmed host', 'https://flotte.example.org/', None, 'none'),
            ('no state at all', 'https://flotte.example.org/', None, 'none')]
    seen = {}
    for label, site, confirmed, want in rows:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            L, CS, w = _six_world(td, site, confirmed if label != 'no confirmed host' else None, {'auto': True, 'last': '2026-01-01T00:00:00'} if label == 'no confirmed host' else None)
            try:
                before = Path(L.DEFA_STATE).read_bytes() if Path(L.DEFA_STATE).exists() else None
                r = _migrate(L, 'aa')
                after = Path(L.DEFA_STATE).read_bytes() if Path(L.DEFA_STATE).exists() else None
                state = json.loads(after) if after else {}
                seen[label] = (r.get('ok'), r.get('site'), (state.get('confirmed_host') or {}).get('aa'), after == before, len(w['opens']), Path(L.DATA, 'airline', 'aa', 'settings.json').exists())
            finally:
                _company_restore(L, CS, w)
        if want == 'confirmed':
            c.eq(seen[label], (True, 'confirmed', confirmed, False, 0, True), f'{label}: the host of the copied site is the confirmed host of `default`, carried to `aa` (the host as the launcher keeps it), no read of the network', what=label)
        else:
            c.eq(seen[label], (True, 'none', None, True, 0, True), f'{label}: nothing is carried (the migration is made, the state is the same bytes or still absent), no read of the network', what=label)


@case('K2908', 'The site of the company, the carry of the confirmed host is made IN the migration gesture only, for the NEW code only, and never over a host that is already confirmed: a job that is not the gesture of the pilot (`auto`), a plan (dry), a second migration, a code that already has its confirmed host, a lock that is not given: nothing is carried; when it is carried, the state of the reader keeps everything else and no temporary file stays, the lock is given back',
      'K', static=True, tags=('launcher',),
      rule='Security (via BUGS), 29 Dec 2026, conditions 2 and 4: only in the gesture of migration (a verb of this workstation, never `auto`), never an overwrite, written under the lock of the reading and by an atomic replace')
def k2908(c):
    import threading
    sys.path.insert(0, str(c.root / 'tools'))
    RP = importlib.import_module('regen_policy')
    c.ok(('airline', 'migrate') not in RP.AUTO_OK, sorted(RP.AUTO_OK), 'the verb is not one of the closed list that a page may start of its own accord (AUTO_OK): `auto: true` in a body is ignored for it')
    route = next((ln for ln in (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8').splitlines() if ln.lstrip().startswith("@route('POST', '/__setup/regen/job'")), '')
    c.ok("public='poste'" in route, route, 'the route that starts the verb answers this workstation only (never a device of the local network or the relay)')
    base = {'auto': False, 'last': '2026-01-01T00:00:00', 'companies': {'zz': {'company': 'zz', 'host': 'z.example.org', 'last': 'L', 'pages': {}}}, 'confirmed_host': {'default': 'flotte.example.org', 'zz': 'z.example.org'}}
    seen = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _six_world(td, 'https://flotte.example.org/', state=base)
        try:
            raw = lambda: Path(L.DEFA_STATE).read_bytes()

            def reset():
                __import__('shutil').rmtree(Path(L.DATA, 'airline', 'aa'), ignore_errors=True)
                Path(L.DATA, 'airline', 'index.json').unlink(missing_ok=True)
            before = raw()
            seen['dry'] = (_migrate(L, 'aa', dry=True).get('site'), raw() == before)
            seen['auto'] = (_migrate(L, 'aa', auto=True).get('site'), raw() == before)
            reset()
            busy = types.SimpleNamespace(acquire=lambda timeout=None: False, release=lambda: None)
            seen['busy lock'] = (_migrate(L, 'aa', lock=busy).get('site'), raw() == before)
            reset()
            lock = threading.Lock()
            r = _migrate(L, 'aa', lock=lock)
            after = json.loads(raw())
            seen['carried'] = (r.get('site'), after.get('confirmed_host'), after.get('auto'), after.get('last'), after.get('companies') == base['companies'], lock.locked(), [n for n in os.listdir(Path(L.DEFA_STATE).parent) if '.part' in n])
            done = raw()
            r = _migrate(L, 'aa')      # a second migration: the folder of the company is there, nothing is written, nothing is carried
            seen['second'] = (r.get('reason'), r.get('site'), raw() == done)
            reset()
            Path(L.DEFA_STATE).write_text(json.dumps({**base, 'confirmed_host': {**base['confirmed_host'], 'aa': 'keep.example.org'}}, indent=1), encoding='utf-8')
            before = raw()
            r = _migrate(L, 'aa')      # the code already has a confirmed host (another one): never overwritten
            seen['already'] = (r.get('site'), raw() == before, json.loads(raw())['confirmed_host']['aa'])
        finally:
            _company_restore(L, CS, w)
    c.eq(seen['dry'], ('none', True), 'a plan (dry) carries nothing and writes nothing', what='dry')
    c.eq(seen['auto'], ('none', True), 'a job that is not the gesture of the pilot (`auto`) carries nothing', what='auto')
    c.eq(seen['busy lock'], ('none', True), 'the lock of the reading is not given in time: nothing is carried, the state is the same bytes', what='busy')
    c.eq(seen['carried'], ('confirmed', {'default': 'flotte.example.org', 'zz': 'z.example.org', 'aa': 'flotte.example.org'}, False, '2026-01-01T00:00:00', True, False, []), 'carried: the confirmed hosts of the others are kept, the choice of the automatic reading, the attempt and the records of the other companies are as they were, the lock is given back, no temporary file stays', what='carried')
    c.eq(seen['second'], ('exists', 'none', True), 'a second migration refuses (the folder of the company exists) and carries nothing', what='second')
    c.eq(seen['already'], ('none', True, 'keep.example.org'), 'a code that already has its confirmed host keeps it: nothing is overwritten', what='already')


@case('K2909', 'The site of the company, a code that is not a company code is refused BEFORE anything is written by the migration and by the carry: `default` (it stays at the root of airline/), `perso`, the names that Windows reserves, a path, upper case, a code that is too long or too short, not a string — by the check of the verb and by the verb itself (a body that gets past the check)',
      'K', static=True, tags=('launcher',),
      rule='Security (via BUGS), 29 Dec 2026, condition 6: a code outside the closed list is refused first (`code_fault`), no folder is made, nothing is carried')
def k2909(c):
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    RJ, BS, AF, DS = _mods()
    fn, check = RJ.REGISTRY[('airline', 'migrate')]
    bad = ['default', 'perso', 'con', 'prn', 'aux', 'nul', 'com1', 'lpt9', '../x', 'a/b', 'AA', 'a', 'abcdefghi', '', 5]
    seen = {'check': [], 'verb': [], 'tree': [], 'carry': []}
    CS = importlib.import_module('company_site')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _six_world(td, 'https://flotte.example.org/', 'flotte.example.org')
        try:
            tree = lambda: sorted((str(p.relative_to(td)), p.read_bytes() if p.is_file() else None) for p in Path(td).rglob('*'))
            before = tree()
            for code in bad:
                seen['check'].append(check({'dry': False, 'code': code}))
                if isinstance(code, str) and code and '/' not in code and code == code.lower() and 2 <= len(code) <= 8:
                    seen['verb'].append(_migrate(L, code, raw=True).get('reason'))
                seen['carry'].append(CS.carry(L.DEFA_STATE, L.DATA, code, None))
            seen['tree'] = tree() == before
        finally:
            _company_restore(L, CS, w)
    c.eq(seen['check'], [None] * len(bad), 'the check of the verb refuses each of them (a 400 for the screen)', what='check')
    c.eq(seen['verb'], ['bad-code'] * len(seen['verb']), 'the verb refuses the ones that would pass the shape of a code (`default`, `perso`, the reserved names), even without the check', what='verb')
    c.eq((seen['carry'], seen['tree']), (['' ] * len(bad), True), 'the carry refuses them too, and the data folder and the state are the same bytes after all of it', what='carry')


# ---- the page relay (POST /__setup/net, launch.frame_net) reaches the site of a company only when THIS workstation confirmed that host for that code (company_site.company_host) ----

RELAY_PLAIN = (403, None, json.dumps({'error': 'site non relayé'}).encode())      # the refusal as it always was: no reason, no header
RELAY_UNCONF = (403, 'unconfirmed', json.dumps({'error': 'site non relayé', 'reason': 'unconfirmed'}).encode())
RELAY_PAGE = b'<html>invented</html>'
RELAY_NO = object()      # no `code` in the body
RELAY_HEADERS = {'Accept': '*/*', 'Accept-encoding': 'gzip'}


def _relay_world(td, site=None):
    """The REAL `frame_net` of the launcher over a throwaway data folder: the opener of the relay is a fake that COUNTS what it is asked to open (url, method, headers, body) and never reaches a socket."""
    import io
    L, CS, w = _company_world(td, site, lambda url, answer: answer())
    w['net'], w['net_kept'] = [], L.NET_OPENER

    class Resp:
        status = 200
        headers = {'Content-Type': 'text/html'}

        def __init__(self):
            self.b = io.BytesIO(RELAY_PAGE)

        def read1(self, n=-1):
            return self.b.read1(n)

        def read(self, n=-1):
            return self.b.read(n)

        def close(self):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    class Fake:
        def open(self, req, timeout=None):
            w['net'].append((req.full_url, req.get_method(), dict(req.header_items()), req.data))
            return Resp()
    L.NET_OPENER = Fake()
    return L, CS, w


def _relay_restore(L, CS, w):
    L.NET_OPENER = w['net_kept']
    _company_restore(L, CS, w)


def _relay_confirm(L, **hosts):
    """What a gesture of this workstation leaves in tools/.defa_site.json: the host confirmed per code (an invented state file, not the gesture)."""
    p = Path(L.DEFA_STATE)
    s = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {'auto': True}
    s['confirmed_host'] = hosts
    p.write_text(json.dumps(s), encoding='utf-8')


def _relay_call(L, url, code=RELAY_NO, method=None, **kw):
    """(status, reason header, body) of the REAL frame_net; the body of a refusal is the whole body."""
    a = {'url': url, **({'method': method} if method else {}), **({} if code is RELAY_NO else {'code': code})}
    st, h, out = L.frame_net(a, **kw)
    return st, h.get('X-SOG-Reason'), out


def _relay_row(L, w, url, code, **kw):
    """The answer of the relay, or ('OPENED', answer) when something was opened."""
    n = len(w['net'])
    got = _relay_call(L, url, code, **kw)
    return got if len(w['net']) == n else ('OPENED', got)


@case('K2950', 'The page relay and the site of a company: `default` (no `code`, or `code: default`) and a company other than `default` (its `code`) are relayed to the host of their setting ONLY when that host is the one this workstation confirmed for that code — one opening, the right host, a GET with the headers of always; the hosts of the application (NET_HOSTS) are relayed as before, with or without a `code`, whatever it says',
      'K', static=True, tags=('launcher',),
      rule='BUGS / Security, 23 Dec 2026: a company other than default had no way through the relay (`site not relayed`); the host that the synchronisation brought into the setting was reachable without a gesture of this workstation — the same rule as the read of its own accord (company_site.gate)')
def k2950(c):
    seen = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _relay_world(td, SITE)
        _company_set(L, 'https://aa.example.org/', 'aa')
        _relay_confirm(L, default='flotte.example.org', aa='aa.example.org')
        APP = 'https://api.open-meteo.com/v1/forecast'
        try:
            for label, url, code in (('no code', PAGE['flotte'] + '?x=1', RELAY_NO), ('default', PAGE['flotte'], 'default'), ('aa', 'https://aa.example.org/flotte.php', 'aa'),
                                     ('aa without code', 'https://aa.example.org/flotte.php', RELAY_NO), ('default host with aa', PAGE['flotte'], 'aa'),
                                     ('app host', APP, RELAY_NO), ('app host, code', APP, 'aa'), ('app host, bad code', APP, 'AA'), ('app host, number', APP, 5)):
                n = len(w['net'])
                seen[label] = (_relay_call(L, url, code), w['net'][n:])
            seen['slots'] = (L._net_slots['all'], sum(L._net_slots['host'].values()))
        finally:
            _relay_restore(L, CS, w)
    ok = lambda url: ((200, None, RELAY_PAGE), [(url, 'GET', RELAY_HEADERS, None)])
    no = (RELAY_PLAIN, [])
    c.eq([seen['no code'], seen['default']], [ok(PAGE['flotte'] + '?x=1'), ok(PAGE['flotte'])], '`default` with its host confirmed: with no `code` and with `code: default` the same relay as always, one opening, a GET, the headers of always', what='default')
    c.eq(seen['aa'], ok('https://aa.example.org/flotte.php'), 'a company other than `default` with its host confirmed for its code: relayed, ONE opening, the host of its setting', what='company')
    c.eq([seen['aa without code'], seen['default host with aa']], [no, no], 'the host of `aa` without its code is not the host of `default`, and the host of `default` with the code of `aa` is not the host of `aa`: refused as always, nothing opened', what='other company')
    c.eq([seen['app host'], seen['app host, code'], seen['app host, bad code'], seen['app host, number']], [ok(APP)] * 4, 'a host of the application is relayed as before: the `code` neither opens nor closes anything for it, whatever it says', what='app hosts')
    c.eq(seen['slots'], (0, 0), 'the slots of the relay are given back', what='slots')


@case('K2951', 'The page relay refuses the site of a company with ONE closed form, `unconfirmed` (403, `X-SOG-Reason: unconfirmed`, body { error, reason }), when the host IS the one of the setting but this workstation did not confirm it for that code (never, confirmed for another code, setting changed since); every other refusal (another company\'s host, a host that is not the setting, a code that is not a company code, `perso`, a path, a bad type, no setting) is the 403 of always, with no reason — and nothing is ever opened',
      'K', static=True, tags=('launcher',),
      rule='BUGS / Security, 23 Dec 2026: the code only chooses the allowed host, it is never built into a path before its check (company_site.code_fault); the refusal says nothing more than the page already knows (the host of its own setting)')
def k2951(c):
    seen = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _relay_world(td, SITE)
        AA = 'https://aa.example.org/flotte.php'
        try:
            for code in ('aa', 'bb', 'perso'):
                _company_set(L, f'https://{code}.example.org/', code)
            Path(L.DATA, 'x').mkdir()
            Path(L.DATA, 'x', 'settings.json').write_text(json.dumps({'name': 'Invented', 'site': 'https://x.example.org/'}), encoding='utf-8')      # what `../x` would read if the code were built into a path
            _relay_confirm(L)
            seen['never'] = (_relay_row(L, w, AA, 'aa'), _relay_row(L, w, PAGE['flotte'], RELAY_NO), _relay_row(L, w, PAGE['flotte'], 'default'))
            _relay_confirm(L, bb='aa.example.org')
            seen['other code'] = _relay_row(L, w, AA, 'aa')
            _relay_confirm(L, aa='old.example.org', default='old.example.org')      # confirmed, then the setting changed (the synchronisation rewrote it)
            seen['changed'] = (_relay_row(L, w, AA, 'aa'), _relay_row(L, w, 'https://old.example.org/x', 'aa'), _relay_row(L, w, PAGE['flotte'], RELAY_NO), _relay_row(L, w, 'https://old.example.org/x', RELAY_NO))
            _relay_confirm(L, aa='aa.example.org', bb='bb.example.org', perso='perso.example.org', **{'../x': 'x.example.org', 'AA': 'aa.example.org', 'con': 'aa.example.org', 'zz': 'zz.example.org'})
            bad = {'perso': ('https://perso.example.org/', 'perso'), '../x': ('https://x.example.org/', '../x'), 'upper': (AA, 'AA'), 'long': (AA, 'a' * 3000), 'number': (AA, 5), 'none': (AA, None), 'list': (AA, ['aa']),
                   'dict': (AA, {'aa': 1}), 'true': (AA, True), 'empty': (AA, ''), 'reserved': (AA, 'con'), 'one sign': (AA, 'a'), 'space': (AA, 'aa '), 'newline': (AA, 'aa\n'), 'slash': (AA, 'aa/bb'),
                   'no setting': ('https://zz.example.org/', 'zz'), 'bb host with aa': ('https://bb.example.org/', 'aa'), 'subdomain': ('https://sub.aa.example.org/', 'aa'), 'other host': ('https://evil.example.org/', 'aa'),
                   'http': ('http://aa.example.org/', 'aa'), 'no host': ('https:///x', 'aa'), 'not a url': ('aa', 'aa'), 'empty url': ('', 'aa')}
            seen['bad'] = {k: _relay_row(L, w, u, code) for k, (u, code) in bad.items()}
            _company_set(L, 'https://127.0.0.1/', 'aa')      # a private address is no site, even confirmed
            _relay_confirm(L, aa='127.0.0.1')
            seen['private'] = _relay_row(L, w, 'https://127.0.0.1/', 'aa')
            seen['opened'] = list(w['net'])
        finally:
            _relay_restore(L, CS, w)
    c.eq(seen['never'], (RELAY_UNCONF, RELAY_UNCONF, RELAY_UNCONF), 'the host of the setting, never confirmed (a company, `default` with no code, `default` with its code): the closed refusal `unconfirmed`, nothing opened', what='never')
    c.eq(seen['other code'], RELAY_UNCONF, 'a host confirmed for ANOTHER code does not open this one: `unconfirmed`', what='other code')
    c.eq(seen['changed'], (RELAY_UNCONF, RELAY_PLAIN, RELAY_UNCONF, RELAY_PLAIN), 'a setting changed since the confirmation (a company, then `default`): the new host is `unconfirmed`, the old host is not the setting any more and is refused as a foreign host, nothing opened', what='changed')
    c.eq(seen['bad'], {k: RELAY_PLAIN for k in seen['bad']}, 'a code that is not a company code (`perso`, `../x`, upper case, 3000 signs, not a string, empty, reserved, a path), a host that is not the setting (another company, a subdomain, a stranger), no setting, http, no host, no url: the 403 of always, with no reason and no header, even where a state says that host is confirmed', what='refused')
    c.eq(seen['private'], RELAY_PLAIN, 'a setting that is a private address is no site, confirmed or not: the 403 of always', what='private')
    c.eq(seen['opened'], [], 'not one opening in the whole table', what='no opening')


@case('K2952', 'The page relay, what the code does NOT change: the company relay (`site_ok` false) never gets the site of a company, with a `code` or without, confirmed or not, and learns no reason; a guest (`own` false) is relayed like the page, one slot of the guests; the method is GET only for the site (405), and the headers and the body of a call to an application host are the same with and without a `code`; the route (`POST /__setup/net`) hands the body to the relay as it is',
      'K', static=True, tags=('launcher',),
      rule='BUGS / Security, 23 Dec 2026: the `code` only chooses the allowed host; the company relay (paired device on the local network) keeps the white list of the application alone')
def k2952(c):
    import io
    seen = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _relay_world(td, SITE)
        _company_set(L, 'https://aa.example.org/', 'aa')
        AA, APP = 'https://aa.example.org/flotte.php', 'https://api.open-meteo.com/v1/forecast'
        off = lambda url, code: _relay_row(L, w, url, code, site_ok=False)
        try:
            _relay_confirm(L, default='flotte.example.org', aa='aa.example.org')
            seen['relay'] = [off(AA, 'aa'), off(PAGE['flotte'], RELAY_NO), off(PAGE['flotte'], 'default'), off(APP, 'aa')[1]]
            _relay_confirm(L)      # nothing confirmed: the company relay still learns no reason
            seen['relay unconfirmed'] = [off(AA, 'aa'), off(PAGE['flotte'], RELAY_NO)]
            _relay_confirm(L, aa='aa.example.org')
            n = len(w['net'])
            seen['guest'] = (_relay_call(L, AA, 'aa', own=False), _relay_call(L, AA, 'aa', own=True), w['net'][n:], (L._net_slots['all'], L._net_slots['guest'], sum(L._net_slots['host'].values())))
            n = len(w['net'])
            seen['methods'] = [_relay_call(L, AA, 'aa', method=m) for m in ('POST', 'PUT', 'HEAD', 'DELETE')] + [_relay_call(L, AA, RELAY_NO, method='POST')]
            seen['methods opened'] = len(w['net']) - n
            n = len(w['net'])
            body = {'url': APP, 'method': 'POST', 'accept': 'application/json', 'contentType': 'text/plain', 'body': 'invented'}
            for extra in ({}, {'code': 'aa'}, {'code': 'AA'}, {'code': None}):
                L.frame_net({**body, **extra})
            seen['app calls'] = w['net'][n:]

            class Req:
                def __init__(self, lan=False, relay=False):
                    self._lan, self._relay = (lambda: lan), (lambda: relay)
                    self.sent, self.heads, self.wfile = [], [], io.BytesIO()

                def send_response(self, code):
                    self.sent.append(code)

                def send_header(self, k, v):
                    self.heads.append((k, v))

                def end_headers(self):
                    pass

                def _json(self, out, code=200):
                    self.sent.append(code)
            routes = []
            for lan, relay in ((False, False), (True, False), (False, True)):
                r, n = Req(lan, relay), len(w['net'])
                L.Setup._post_net(r, '/__setup/net', json.dumps({'url': AA, 'code': 'aa'}).encode())
                routes.append((r.sent, [h for h in r.heads if h[0] == 'X-SOG-Reason'], r.wfile.getvalue(), len(w['net']) - n))
            seen['route'] = routes
            r, n = Req(), len(w['net'])
            L.Setup._post_net(r, '/__setup/net', b'not json')
            seen['route bad'] = (r.sent, len(w['net']) - n)
            seen['slots'] = (L._net_slots['all'], L._net_slots['guest'], sum(L._net_slots['host'].values()))
        finally:
            _relay_restore(L, CS, w)
    c.eq(seen['relay'], [RELAY_PLAIN, RELAY_PLAIN, RELAY_PLAIN, (200, None, RELAY_PAGE)], 'the company relay (`site_ok` false): the site of a company is refused with the 403 of always whatever the code, confirmed or not; an application host still goes through (200)', what='company relay')
    c.eq(seen['relay unconfirmed'], [RELAY_PLAIN, RELAY_PLAIN], 'and it learns no reason: an unconfirmed host is the same plain refusal for it', what='no reason')
    c.eq(seen['guest'][:2], ((200, None, RELAY_PAGE), (200, None, RELAY_PAGE)), 'a guest (`own` false) is relayed like the page when the host is confirmed', what='guest')
    c.eq(seen['guest'][2:], ([(AA, 'GET', RELAY_HEADERS, None)] * 2, (0, 0, 0)), 'the same GET, the same headers, and the slots (the guest one included) are given back', what='guest slots')
    c.eq((seen['methods'], seen['methods opened']), ([(405, None, json.dumps({'error': 'méthode refusée'}).encode())] * 4 + [RELAY_PLAIN], 0), 'the site is GET only: a POST, PUT, HEAD, DELETE of a confirmed company is refused 405; without its `code` the host is not the one of `default` and the refusal is the plain 403; nothing opened', what='methods')
    h = {'Accept': 'application/json', 'Accept-encoding': 'gzip', 'Content-type': 'text/plain'}
    c.eq(seen['app calls'], [('https://api.open-meteo.com/v1/forecast', 'POST', h, b'invented')] * 4, 'a call to an application host: the same method, headers and body with no `code`, a code of a company, a bad code, a null code', what='app calls')
    c.eq(seen['route'], [([200], [], RELAY_PAGE, 1), ([200], [], RELAY_PAGE, 1), ([403], [], RELAY_PLAIN[2], 0)], 'the route hands the body to the relay: the page of the workstation and a guest are relayed (one opening), the company relay is refused with no reason', what='route')
    c.eq(seen['route bad'], ([400], 0), 'a body that is not JSON is refused 400 as before, nothing opened', what='route bad')
    c.eq(seen['slots'], (0, 0, 0), 'all the slots are given back', what='slots')


# the callers of `airline_host` (the RAW setting of a company): each one is pinned and classed, so that a new door to the site of a company cannot appear without this case turning red
RELAY_CALLERS = {
    'tools/launch.py:sites_view': 'a', 'tools/launch.py:defa_state': 'a', 'tools/launch.py:_data_rows': 'a',      # a: shows or compares the setting, opens nothing
    'tools/launch.py:defa_refresh': 'b',      # b: opens only after the gate of the read (company_site.gate: the gesture confirms, the read of its own accord needs the confirmed host)
    'tools/launch.py:company_host': 'c', 'tools/launch.py:frame_net': 'c',      # c: the relay; the host it may open is company_site.company_host (setting AND confirmed)
}
RELAY_USERS = ('tools/launch.py:relay_host', 'tools/launch.py:frame_net')      # the functions of the relay that choose a company host: they must go through company_host
RELAY_OPENS = {'urlopen', 'create_connection', 'HTTPSConnection', 'HTTPConnection', 'HTTPSHandler', 'Request', 'fetch', 'opener', 'NET_OPENER', 'OPENER', 'frame_net', 'defa_refresh', 'getaddrinfo'}


def _relay_sweep(files):
    """The problems of the callers of `airline_host` in a { path: text } of the launcher's Python: a caller that is not pinned, a class `a` that opens a connection (itself or in what it calls directly), a class `b` that does not go through `gate`,
    a class `c` or a function of the relay that does not go through `company_host`. The references count whether they are calls or a function handed over (`airline_host` passed as an argument)."""
    import ast
    funcs, problems = {}, []
    for path, text in files.items():
        tree = ast.parse(text)
        for node in tree.body:
            for f in ([node] if isinstance(node, ast.FunctionDef) else [m for m in node.body if isinstance(m, ast.FunctionDef)] if isinstance(node, ast.ClassDef) else []):
                funcs[f'{path}:{f.name}'] = f
        module = [n for n in tree.body if not isinstance(n, (ast.FunctionDef, ast.ClassDef))]
        funcs[f'{path}:<module>'] = ast.Module(body=module, type_ignores=[])
    names = lambda node: {n.id for n in ast.walk(node) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)}

    def opens(key):
        direct = names(funcs[key])
        hop = set()
        for n in ast.walk(funcs[key]):
            if isinstance(n, ast.Call):
                f = n.func
                target = f'{key.split(":")[0]}:{f.id}' if isinstance(f, ast.Name) else f'tools/company_site.py:{f.attr}' if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == 'company_site' else ''
                if target in funcs and target != key:
                    hop |= names(funcs[target])
        return sorted(RELAY_OPENS & (direct | hop))
    found = {k for k, f in funcs.items() if not k.endswith(':airline_host') and 'airline_host' in names(f)}
    for key in sorted(found - set(RELAY_CALLERS)):
        problems.append(f'new caller of airline_host: {key}')
    for key, kind in RELAY_CALLERS.items():
        if key not in funcs:
            problems.append(f'pinned caller missing: {key}')
        elif kind == 'a' and opens(key):
            problems.append(f'{key} (a) opens a connection: {opens(key)}')
        elif kind == 'b' and 'gate' not in names(funcs[key]):
            problems.append(f'{key} (b) does not go through the gate')
        elif kind == 'c' and 'company_host' not in names(funcs[key]):
            problems.append(f'{key} (c) does not go through company_host')
    for key in RELAY_USERS:
        if key not in funcs or 'company_host' not in names(funcs[key]):
            problems.append(f'{key} does not go through company_host')
    return problems


@case('K2953', 'The host of the site of a company that the launcher CONTACTS is the one that this workstation confirmed, never the raw setting that the synchronisation can change: `default` with no confirmed host, or a site changed in data/ without a gesture, is refused `unconfirmed` and nothing is opened; the gesture of the read (`force`) confirms it and the relay passes; and a sweep of the code pins every caller of `airline_host` and what it may do (a new caller, a caller that shows the setting but opens, a relay back on the raw setting: red)',
      'K', static=True, tags=('launcher',),
      rule='BUGS / Security, 23 Dec 2026: « le trou que le n° 8 ferme pour la lecture » — the relay opened the host of the setting without a confirmed host; Security: a sweep of the callers of airline_host, each classed (shows the setting / goes through the gate / goes through company_host)')
def k2953(c):
    seen = {}
    A, B = 'https://a.example.org/flotte.php', 'https://b.example.org/flotte.php'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _relay_world(td, None)
        read = lambda code, host: L.defa_refresh(force=True, code=code, pages={'flotte': f'https://{host}/flotte.php', 'log': ''})
        try:
            _company_set(L, 'https://a.example.org/')
            seen['hole'] = (_relay_row(L, w, A, RELAY_NO), _relay_row(L, w, A, 'default'))      # a setting that came by the synchronisation: no gesture yet
            read('default', 'a.example.org')      # the gesture: confirms the host of the setting, then reads
            n = len(w['net'])
            seen['confirmed'] = (_relay_call(L, A), w['net'][n:], _company_confirmed(L))
            _company_set(L, 'https://b.example.org/')      # the synchronisation rewrites the file: a new host, no gesture
            n = len(w['net'])
            seen['moved'] = (_relay_row(L, w, B, RELAY_NO), _relay_row(L, w, B, 'default'), _relay_row(L, w, A, RELAY_NO), len(w['net']) - n)
            read('default', 'b.example.org')      # the gesture on the new host
            n = len(w['net'])
            seen['again'] = (_relay_call(L, B), [u for u, *_ in w['net'][n:]], _company_confirmed(L), _relay_row(L, w, A, RELAY_NO))
            _company_set(L, 'https://aa.example.org/', 'aa')      # a company other than default: the same
            seen['company'] = [_relay_row(L, w, 'https://aa.example.org/f', 'aa')]
            read('aa', 'aa.example.org')
            n = len(w['net'])
            seen['company'] += [_relay_call(L, 'https://aa.example.org/f', 'aa'), len(w['net']) - n, _company_confirmed(L, 'aa')]
        finally:
            _relay_restore(L, CS, w)
    c.eq(seen['hole'], (RELAY_UNCONF, RELAY_UNCONF), '`default` with a site in its setting and no host confirmed by a gesture of this workstation: refused `unconfirmed`, nothing opened (the host that the synchronisation brought is not reachable)', what='hole')
    c.eq(seen['confirmed'], ((200, None, RELAY_PAGE), [('https://a.example.org/flotte.php', 'GET', RELAY_HEADERS, None)], 'a.example.org'), 'after the gesture of the read (`force`): the host is confirmed and the relay passes, one opening, the right host', what='confirmed')
    c.eq(seen['moved'], (RELAY_UNCONF, RELAY_UNCONF, RELAY_PLAIN, 0), 'the site changed in data/ without a gesture (the file rewritten): the new host is refused `unconfirmed`, the old one is not the setting any more (the plain refusal), nothing opened', what='moved')
    c.eq(seen['again'], ((200, None, RELAY_PAGE), ['https://b.example.org/flotte.php'], 'b.example.org', RELAY_PLAIN), 'the gesture of the read on the new host confirms it: the relay passes (one opening, the new host) and the old host stays refused', what='again')
    c.eq(seen['company'], [RELAY_UNCONF, (200, None, RELAY_PAGE), 1, 'aa.example.org'], 'a company other than `default`: refused until the gesture of the read for ITS code, then relayed (one opening)', what='company')
    # the sweep of the callers of `airline_host`
    root = ROOT / 'tools'
    files = {p.relative_to(ROOT).as_posix(): p.read_text(encoding='utf-8') for pat in ('*.py', 'regen/*.py', 'route_engine/*.py') for p in sorted(root.glob(pat))}
    c.eq(_relay_sweep(files), [], 'every caller of `airline_host` in tools/ is pinned and does what its class allows (a: shows the setting and opens nothing; b: opens only after the gate of the read; c: goes through company_host), and the relay goes through company_host', what='sweep')
    launch = files['tools/launch.py']
    pre = 'return bool(host) and (host in NET_HOSTS or host == company_host())'
    sims = {
        'a new caller that opens a connection': ({**files, 'tools/x.py': 'import urllib.request\ndef go(code):\n    return urllib.request.urlopen("https://" + airline_host(code))\n'}, 'new caller of airline_host: tools/x.py:go'),
        'a new caller that only hands the function over': ({**files, 'tools/x.py': 'def go(code):\n    return helper(airline_host)\n'}, 'new caller of airline_host: tools/x.py:go'),
        'a caller of class a that opens': ({**files, 'tools/launch.py': launch.replace('**company_site.view(airline_host(code), defa_state(code), code)}', '**company_site.view(airline_host(code), NET_OPENER.open(airline_host(code)) and defa_state(code), code)}')}, 'tools/launch.py:sites_view (a) opens a connection'),
        'a caller of class a that calls a reader': ({**files, 'tools/launch.py': launch.replace('**company_site.view(airline_host(code), defa_state(code), code)}', '**company_site.view(airline_host(code), company_site.fetch(airline_host(code), 1) and defa_state(code), code)}')}, 'tools/launch.py:sites_view (a) opens a connection'),
        'the redirection of the relay back on the raw setting': ({**files, 'tools/launch.py': launch.replace(pre, 'return bool(host) and (host in NET_HOSTS or host == airline_host())')}, 'new caller of airline_host: tools/launch.py:relay_host'),
        'the read that skips the gate': ({**files, 'tools/launch.py': launch.replace('company_site.gate(', '(lambda *a: None)(')}, 'tools/launch.py:defa_refresh (b) does not go through the gate'),
    }
    for label, (variant, expect) in sims.items():
        c.ok(label.startswith('a new caller') or variant['tools/launch.py'] != launch, label, f'the simulation is a real change: {label}')
        c.ok(any(p.startswith(expect) for p in _relay_sweep(variant)), _relay_sweep(variant), f'red when it happens, in memory: {label}')


@case('K2954', 'The verb `POST /__setup/company-site` is THE gesture that makes a site relayable: it confirms for the code it writes, and for that code only, the host that it wrote (not the one read back), only on a real success — a company other than `default` is then relayed, a setting rewritten without a gesture (the synchronisation) is `unconfirmed` again, the removal erases it, a refused or failed write confirms nothing, a merge waiting in data/ keeps the confirmation; the SAME site again changes no byte of the file (even one that is not in the canonical form), calls no batch, makes no commit and gives the same head; no other path (a batch, a read of its own accord; the migration is K2907-K2908) confirms',
      'K', static=True, tags=('launcher',),
      rule='BUGS / Security, 23 Dec 2026: « sans lui, une compagnie ≠ default (migrée sans geste) serait refusée `unconfirmed` à vie par le relais »; Security: the identical site is confirmed without a rewrite of the file (no commit without a change of meaning)')
def k2954(c):
    DS = importlib.import_module('data_sync')
    A, B = 'https://a.example.org/', 'https://b.example.org/'
    seen = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        L, CS, w = _relay_world(td, None)
        g = lambda *a: _git(DS, L.DATA, *a).stdout.strip()
        verb = lambda body, **k: _company_post(L, '_post_company_site', body, **k)
        state = lambda: Path(L.DEFA_STATE).read_bytes() if Path(L.DEFA_STATE).exists() else b''
        files = lambda: sorted(str(p.relative_to(L.DATA)) for p in Path(L.DATA).rglob('*') if p.is_file() and '.git' not in p.parts)
        digest = lambda code: __import__('hashlib').sha1(_company_path(L, code).read_bytes()).hexdigest() if _company_path(L, code).exists() else None
        relay = lambda host, code: _relay_row(L, w, f'https://{host}/x', code)
        passes = lambda host, code: (lambda n: (_relay_call(L, f'https://{host}/x', code)[0], len(w['net']) - n))(len(w['net']))
        try:
            for code in ('aa', 'bb', 'default'):
                _company_set(L, 'https://old.example.org/', code)
            g('init', '-q')
            g('add', '-A')
            g('-c', 'user.name=T', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'initial')
            # the gesture: a company other than default, written by the verb, is confirmed for that code only, and relayed
            seen['write'] = (verb({'site': A, 'code': 'aa'}), _company_confirmed(L, 'aa'), _company_confirmed(L, 'bb'), _company_confirmed(L, 'default'), passes('a.example.org', 'aa'), relay('a.example.org', 'bb'), relay('old.example.org', 'default'))
            seen['host written'] = (verb({'site': 'https://Flotte.Example.org/x?y=1', 'code': 'bb'}), _company_confirmed(L, 'bb'), passes('flotte.example.org', 'bb'))
            # the synchronisation rewrites the setting of aa without a gesture: the new host is unconfirmed, the old one is not the setting
            _company_set(L, B, 'aa')
            seen['synchronised'] = (relay('b.example.org', 'aa'), relay('a.example.org', 'aa'), _company_confirmed(L, 'aa'))
            # the removal erases it
            seen['removal'] = (verb({'site': '', 'code': 'bb'}), _company_confirmed(L, 'bb'), relay('flotte.example.org', 'bb'))
            # the identical site, in a form that is NOT the canonical one (compact, an escaped accent, CRLF): confirmed, not a byte moved, no batch, no commit, the same head
            _company_path(L, 'aa').write_bytes('{"name":"Invent\\u00e9","site":"https://a.example.org/","colour":"#123456"}\r\n'.encode())
            g('add', '-A')
            g('-c', 'user.name=T', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'form')
            _relay_confirm(L)
            h0, n0, d0, f0 = L.frame_tree()[0], g('rev-list', '--count', 'HEAD'), digest('aa'), files()
            calls, kept = [], L.frame_batch
            L.frame_batch = lambda *a, **k: (calls.append(1), kept(*a, **k))[1]
            try:
                same = verb({'site': A, 'code': 'aa'}, keep_head=True)
                again = verb({'site': A, 'code': 'aa'}, keep_head=True)
            finally:
                L.frame_batch = kept
            seen['same'] = (same[0], sorted(same[1]), same[1].get('ok'), same[1].get('host'), same[1].get('head') == h0, again[1].get('head') == h0, len(calls), digest('aa') == d0, g('rev-list', '--count', 'HEAD') == n0, files() == f0,
                            g('status', '--porcelain'), _company_confirmed(L, 'aa'), passes('a.example.org', 'aa'))
            # a different site: written and committed as before
            diff = verb({'site': B, 'code': 'aa'}, keep_head=True)
            seen['different'] = (diff[0], diff[1].get('head') != h0, diff[1].get('head') == L.frame_tree()[0], g('rev-list', '--count', 'HEAD') == str(int(n0) + 1), json.loads(_company_path(L, 'aa').read_text(encoding='utf-8')).get('site'), _company_confirmed(L, 'aa'))
            # refused or failed: nothing confirmed, not one byte of the state moved
            _relay_confirm(L)
            snap = (state(), files(), g('rev-list', '--count', 'HEAD'))
            bad = {'http': {'site': 'http://a.example.org/', 'code': 'aa'}, 'private': {'site': 'https://192.168.1.1/', 'code': 'aa'}, 'local': {'site': 'https://localhost/', 'code': 'aa'}, 'port': {'site': 'https://a.example.org:8443/', 'code': 'aa'},
                   'word': {'site': 'x', 'code': 'aa'}, 'perso': {'site': A, 'code': 'perso'}, 'bad code': {'site': A, 'code': 'A_b'}, 'no folder': {'site': A, 'code': 'zz'}, 'auto': {'site': A, 'code': 'aa', 'auto': True}, 'no author': json.dumps({'site': A, 'code': 'aa'}).encode(),
                   'extra': {'site': A, 'code': 'aa', 'confirm': True}, 'null': {'site': None, 'code': 'aa'}}
            got = {k: (verb(b)[0] if not isinstance(b, bytes) else _company_post(L, '_post_company_site', b)[0]) for k, b in bad.items()}
            L.frame_batch = lambda *a, **k: ({'ok': False, 'message': 'invented'}, 500)
            try:
                got['batch fails'] = verb({'site': A, 'code': 'aa'})[0]
            finally:
                L.frame_batch = kept
            seen['refused'] = (got, (state(), files(), g('rev-list', '--count', 'HEAD')) == snap, _company_confirmed(L, 'aa'))
            # a merge that waits in data/: the file is written without a commit, and the host that the pilot typed is confirmed
            merge = Path(L.DATA, '.git', 'MERGE_HEAD')
            merge.write_text('0' * 40 + '\n', encoding='utf-8')
            n1 = g('rev-list', '--count', 'HEAD')
            try:
                got = verb({'site': A, 'code': 'aa'})
            finally:
                merge.unlink()
            seen['merge'] = (got, g('rev-list', '--count', 'HEAD') == n1, json.loads(_company_path(L, 'aa').read_text(encoding='utf-8')).get('site'), _company_confirmed(L, 'aa'))
            # no other path confirms: a batch that changes another field, a read of its own accord, the migration of `default` to a new code
            _relay_confirm(L)
            snap = state()
            head = L.frame_tree()[0]
            L.frame_batch({'parent': head, 'author': 'ABC', 'message': 'invented', 'changes': [{'path': 'airline/aa/settings.json', 'text': json.dumps({**json.loads(_company_path(L, 'aa').read_text(encoding='utf-8')), 'colour': '#654321'})}]})
            batch = state() == snap
            L.defa_refresh(auto=True, code='aa', pages={'flotte': 'https://a.example.org/flotte.php', 'log': ''})
            auto = _company_confirmed(L, 'aa')
            seen['others'] = (batch, auto, relay('a.example.org', 'aa'))

            def delta(action):
                s0 = _company_state(L).get('confirmed_host')
                action()
                return _company_state(L).get('confirmed_host') != s0
            seen['detector'] = (delta(lambda: _relay_confirm(L, aa='a.example.org')), delta(lambda: None))      # the red, simulated: a confirmation put by another path than the verb is seen by the check
        finally:
            L.frame_batch = kept
            _relay_restore(L, CS, w)
    c.eq(seen['write'], ((200, {'ok': True, 'host': 'a.example.org'}), 'a.example.org', '', '', (200, 1), RELAY_PLAIN, RELAY_UNCONF), 'the verb writes the site of a company other than `default` and confirms that host for THAT code only: the relay passes (one opening), another code and `default` are not confirmed by it (the host of `bb` is not that of `aa`: refused; the one of `default` stays `unconfirmed`)', what='write')
    c.eq(seen['host written'], ((200, {'ok': True, 'host': 'flotte.example.org'}), 'flotte.example.org', (200, 1)), 'the host confirmed is the one that the verb WROTE (normalised, lower case), not one read back: relayed', what='host written')
    c.eq(seen['synchronised'], (RELAY_UNCONF, RELAY_PLAIN, 'a.example.org'), 'the setting rewritten without a gesture (the synchronisation) after the confirmation: the new host is `unconfirmed`, the old one is refused as a foreign host, nothing opened', what='synchronised')
    c.eq(seen['removal'], ((200, {'ok': True, 'host': ''}), '', RELAY_PLAIN), 'the removal erases the confirmation with the site: the relay refuses (no setting)', what='removal')
    c.eq(seen['same'], (200, ['head', 'host', 'ok'], True, 'a.example.org', True, True, 0, True, True, True, '', 'a.example.org', (200, 1)), 'the SAME site again (the file in a form that is not the canonical one): `ok`, the host confirmed, NO call of the batch, not a byte of the file moved, no commit, the head the same (twice), the tree clean, relayed', what='same')
    c.eq(seen['different'], (200, True, True, True, 'https://b.example.org/', 'b.example.org'), 'another site: written and committed as before (one commit more, the head moved), confirmed', what='different')
    c.eq(seen['refused'], ({'http': 400, 'private': 403, 'local': 403, 'port': 400, 'word': 400, 'perso': 403, 'bad code': 400, 'no folder': 404, 'auto': 403, 'no author': 400, 'extra': 400, 'null': 400, 'batch fails': 500}, True, ''), 'refused (http, a private or local address, a port, a bare word, `perso`, a bad code, no folder, `auto`, no author, an extra key, null) or failed (the batch refuses): nothing confirmed, the state, the files and the commits as they were', what='refused')
    c.eq(seen['merge'], ((200, {'ok': True, 'host': 'a.example.org', 'warning': 'merge-pending'}), True, 'https://a.example.org/', 'a.example.org'), 'a merge waiting in data/: the file is written WITHOUT a commit, the answer says so, and the host that the pilot typed (the one written) is confirmed', what='merge')
    c.eq(seen['others'], (True, '', RELAY_UNCONF), 'no other path confirms: a batch that changes another field leaves the state as it is, a read of its own accord does not confirm, the relay says `unconfirmed`', what='others')
    c.eq(seen['detector'], (True, False), 'the check of the confirmation sees a confirmation put by another path than the verb (red, simulated in memory), and sees none when nothing happens', what='detector')


@case('K2836', 'Pairing refuses the trigram ANON, at BOTH places (BUGS, 23 Dec 2026, from K2800): the code asked for a pilot (POST /__setup/devices) and the trigram put on a device afterwards (POST /__setup/devices/name) answer 400 with the closed code `reserved` (a code of its own, added to FAULTS) and its constant sentence (no free text), in any case (`ANON`, `anon`, `Anon`); every OTHER refusal of these routes (a trigram out of the form, a device unknown or already named) stays 400 `invalid`; revoking a device ANON stays allowed; no code is issued, no device is made, the file of devices is the same byte for byte, the trigram of a device stays what it was; `ABC` still passes at both places; a device ANON that EXISTS already (a line written before) is still read as it is, never removed, and its relayed synchronisation is still refused (K2800)',
      'K', static=True, tags=('launcher',),
      rule='K2800 showed that a device named ANON can be paired today but that /__setup/sync refuses it (the pilot ANON writes nothing, as frame_batch): such a device is a pairing that can never work; the fault is refused at the pairing, with the same closed code as any invalid trigram (alpha 7: the launcher gives the code, the screen has the words)')
def k2836(c):
    import time
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    D = L.device_access
    kept = (D.FILE, dict(D._devices), D.state, L.data_sync.run, L.registry_bridge, L.sync_status_reset, L.DATA, D.OLD)
    ran, got, shape = [], {}, {}
    want = {'ok': False, 'code': 'reserved', 'message': L.FAULTS['reserved']}      # ANON: a code of its own
    other = {'ok': False, 'code': 'invalid', 'message': L.FAULTS['invalid']}      # every other refusal stays `invalid`

    def post(path, **body):
        return _caps_request(L, 'POST', '/__setup/devices' + path, json.dumps(body).encode())

    def file_bytes():
        return Path(D.FILE).read_bytes() if os.path.exists(D.FILE) else None
    try:
        L.data_sync.run = lambda data, author, name='', gesture=False, decision=None, build=False: (ran.append(author) or {'ok': True})
        L.registry_bridge, L.sync_status_reset = (lambda: None), (lambda: None)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            L.DATA = td
            D.FILE = os.path.join(td, 'devices.json')
            D.OLD = {ch: os.path.join(td, ch + '.old.json') for ch in D.CHANNELS}      # the old files of the launcher are never read nor removed
            D._devices.update(mtime=None, list=[])
            D.state = {'codes': {}, 'fails': {}, 'wrong': {ch: [] for ch in D.CHANNELS}, 'closed': {ch: False for ch in D.CHANNELS}}
            # 1. asking a code for ANON: refused, no code, no device, no file
            for tri in ('ANON', 'anon', 'Anon'):
                st, out = post('', trigram=tri)
                if (st, out) != (400, want) or D.pending() or file_bytes() is not None:
                    got['code ' + tri] = (st, out, D.pending(), file_bytes())
            for tri in ('A', 'ABCDEF', 'A B', '+++', 5, ['ABC'], None, ''):      # a trigram out of the form: `invalid`, never `reserved`
                st, out = post('', trigram=tri) if tri is not None else post('')
                if (st, out) != (400, other) or D.pending() or file_bytes() is not None:
                    got['code form ' + repr(tri)] = (st, out, D.pending(), file_bytes())
            # 2. the code of a pilot who is not ANON still passes, and pairs a device (the line is written)
            st, out = post('', trigram='abc')
            shape['code ABC'] = (st, out.get('ok'), out.get('trigram'), isinstance(out.get('code'), str), sorted(out))
            res = D.attempt('192.168.1.5', out.get('code') or '', 'Invented phone', 'lan')
            shape['paired ABC'] = (res[0], res[2], [d['trigram'] for d in D.listing()])
            after_abc = file_bytes()
            # 3. a device of the console has no trigram: ANON is refused at the naming, the line and the file stay as they were
            console = D.console_code()
            res = D.attempt('192.168.1.6', console, 'Invented tablet', 'lan')
            tablet = next(d['id'] for d in D.listing() if not d['trigram'])
            before = file_bytes()
            for tri in ('ANON', 'anon', 'Anon'):
                st, out = post('/name', id=tablet, trigram=tri)
                tris = [d['trigram'] for d in D.listing() if d['id'] == tablet]
                if (st, out) != (400, want) or tris != [''] or file_bytes() != before:
                    got['name ' + tri] = (st, out, tris, file_bytes() == before)
            for tri in ('A', 'ABCDEF', '+++', 5):      # out of the form: `invalid`; a device that does not exist: `invalid` too
                st, out = post('/name', id=tablet, trigram=tri)
                if (st, out) != (400, other) or file_bytes() != before:
                    got['name form ' + repr(tri)] = (st, out, file_bytes() == before)
            st, out = post('/name', id='nobody', trigram='XYZ')
            if (st, out) != (400, other) or file_bytes() != before:
                got['name unknown'] = (st, out, file_bytes() == before)
            # 4. the same device takes ABC
            st, out = post('/name', id=tablet, trigram='abc')
            shape['name ABC'] = (st, out, [d['trigram'] for d in D.listing() if d['id'] == tablet])
            # 5. a device ANON written BEFORE (by hand: the file of an older launcher) is read as it is and its synchronisation stays refused
            old = {'id': 'old1', 'hash': D._hash('invented-token'), 'channel': 'relay', 'trigram': 'ANON', 'label': 'Invented old phone',
                   'at': D._iso(), 'last': '', 'expires': D._iso(time.time() + 3600)}
            D._save(D.devices() + [old])
            D._devices.update(mtime=None, list=[])
            del ran[:]
            st, out = _caps_request(L, 'POST', '/__setup/sync', json.dumps({'author': 'SPOOF', 'gesture': True}).encode(), relay=True, cookie='invented-token')
            shape['old ANON'] = ([d['trigram'] for d in D.listing() if d['id'] == 'old1'], st, (out or {}).get('code'), list(ran))
            # 6. the functions themselves: None / False, never a code or a device
            shape['direct'] = (D.new_code('ANON'), D.new_code('anon', ('relay',)), D.name(tablet, 'ANON'), D.name('old1', 'ANON'), [D.reserved(t) for t in ('ANON', 'anon', 'Anon', 'ABC', 'ANONY', '', None)])
            # 7. revoking is not pairing: the line ANON written before can still be removed by its trigram
            st, out = post('/revoke', trigram='ANON')
            shape['revoke'] = (st, out, [d['id'] for d in D.listing() if d['trigram'] == 'ANON'])
    finally:
        D.FILE, D.state, L.data_sync.run, L.registry_bridge, L.sync_status_reset, L.DATA, D.OLD = kept[0], kept[2], kept[3], kept[4], kept[5], kept[6], kept[7]
        D._devices.update(kept[1])
    c.eq(got, {}, 'ANON, anon and Anon are refused 400 with exactly {ok: false, code: reserved, message: FAULTS[reserved]} at the code asked for a pilot and at the naming; every other refusal (out of the form, unknown device) is 400 {ok: false, code: invalid, message: FAULTS[invalid]}; never a code issued, a device made, a change in the file of devices (byte for byte) nor in the trigram of the device (the entries: the gesture, then status, answer, state)', what='ANON refused')
    c.eq((want['message'], other['message'], L.FAULTS['reserved'] != L.FAULTS['invalid'], 'reserved' in L.FAULTS), ('This identifier is reserved.', 'The request is not valid.', True, True), 'reserved is a code of the closed list with its own constant English sentence', what='reserved in FAULTS')
    c.eq(shape['code ABC'], (200, True, 'ABC', True, ['code', 'expires_in', 'ok', 'trigram']), 'ABC still gets its code, in capitals, with the usual answer', what='ABC code')
    c.eq(shape['paired ABC'], ('ok', 'ABC', ['ABC']), 'the code of ABC pairs a device of ABC', what='ABC paired')
    c.eq(shape['name ABC'], (200, {'ok': True}, ['ABC']), 'the device of the console takes the trigram ABC', what='ABC named')
    c.eq(shape['old ANON'], (['ANON'], 400, 'invalid', []), 'a device ANON paired BEFORE is kept as it is (listed, never removed) and the synchronisation of a relayed ANON stays refused 400 invalid: data_sync.run is not called', what='existing ANON')
    c.eq(shape['direct'], (None, None, False, False, [True, True, True, False, False, False, False]), 'new_code and name refuse ANON themselves (None, False), whatever the route; reserved() is true for ANON in any case, and for nothing else', what='functions')
    c.eq(shape['revoke'], (200, {'ok': True, 'removed': 1}, []), 'revoking by the trigram ANON is not refused as reserved: the line written before is removed', what='revoke')



class _CountingBody(io.BytesIO):
    """A response body that records how many bytes were asked of it and how many were given."""
    asked = 0
    given = 0

    def read(self, n=-1):
        out = super().read(n)
        self.asked += 1 if n is None or n < 0 else n
        self.given += len(out)
        return out


def _fake_https(L, plan):
    """Replaces the transport of https for a case (nothing leaves the machine): `plan(i, request)` answers the i-th request with `(code, headers, body)`; returns what was asked. The real opener of the table, its redirect handler and the journal stay."""
    import email.message
    import urllib.response
    asked, bodies = [], []

    def https_open(self, req):
        i = len(asked)
        asked.append((req.full_url, dict(req.header_items())))
        code, headers, body = plan(i, req)
        msg = email.message.Message()
        for k, v in headers.items():
            msg[k] = v
        resp = urllib.response.addinfourl(_CountingBody(body), msg, req.full_url, code)
        resp.msg = 'fake'
        bodies.append(resp.fp)
        return resp
    return https_open, asked, bodies


@case('K2667', 'The ATC bookings of VATSIM (`launch.vatsim_bookings`, the route /__setup/vatsim-bookings; the ergonomist, 23 Dec 2026, decision D) are read by the OPENER of the closed table (https, three hops at most, the honest User-Agent, the failure journal), '
      'with a CEILING on the body read BEFORE the JSON is parsed (`VATSIM_MAX`: one byte more is refused, never more than the ceiling plus one byte is read, nothing is kept), a copy kept 5 minutes (two calls in the window ask ONCE), a redirection to a host outside the table refused, '
      'and the host is in the list of the contacted sites (no network: the transport of https is replaced, the opener, the redirects and the journal are the real ones)', 'K', static=True, tags=('launcher', 'security'),
      rule='the ergonomist (23 Dec 2026, D): « l\'ouvreur de la table, un plafond de lecture AVANT la lecture du JSON, la réponse gardée 5 min au moins » ; Sécurisation: a host read outside the table is a false declaration of the screen')
def k2667(c):
    import contextlib
    import urllib.request
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    N = importlib.import_module('net_hosts')
    ok_body = json.dumps([{'id': 1, 'cid': 100001, 'callsign': 'LFPG_TWR', 'start': '2026-12-24 10:00:00', 'end': '2026-12-24 12:00:00'}]).encode()
    saved_state = dict(L._vatsim)
    saved_open = urllib.request.HTTPSHandler.https_open
    console = io.StringIO()
    out = {}

    def play(plan):
        https_open, asked, bodies = _fake_https(L, plan)
        urllib.request.HTTPSHandler.https_open = https_open
        L._vatsim.update(at=0.0, data=None)
        return asked, bodies
    try:
        with contextlib.redirect_stdout(console):
            # (a) two calls in the window: ONE request, the second answer is the copy; the client is the honest one
            asked, _ = play(lambda i, req: (200, {'Content-Type': 'application/json'}, ok_body))
            first, second = L.vatsim_bookings(), L.vatsim_bookings()
            out['a'] = (len(asked), first == second, len(first.get('bookings', [])), asked[0][1].get('User-agent', '').startswith('SOG-launcher/') if asked else None, asked[0][0] if asked else None)
            # (b) a body past the ceiling: a closed refusal, never more than ceiling + 1 byte read, nothing kept, asked again next time
            big = b'[' + b'1,' * (L.VATSIM_MAX if hasattr(L, 'VATSIM_MAX') else 1 << 20) + b'1]'
            asked, bodies = play(lambda i, req: (200, {'Content-Type': 'application/json'}, big))
            refused = L.vatsim_bookings()
            out['b'] = (refused.get('code') in ('invalid', 'failed'), 'bookings' not in refused, L._vatsim['data'], max((b.given for b in bodies), default=None), len(asked))
            L.vatsim_bookings()
            out['b2'] = len(asked)
            # a body under the ceiling that nests too deep for the JSON reader (RecursionError, neither OSError nor ValueError): the closed refusal, nothing kept
            deep = b'[' * ((L.VATSIM_MAX if hasattr(L, 'VATSIM_MAX') else 1 << 20) // 2)
            asked, _ = play(lambda i, req: (200, {'Content-Type': 'application/json'}, deep))
            nested = L.vatsim_bookings()
            out['r'] = (nested.get('code'), 'bookings' in nested, L._vatsim['data'], len(asked))
            # (c) a redirection to a host outside the table: refused, one request only, nothing kept
            asked, _ = play(lambda i, req: (302, {'Location': 'https://evil.example/api/booking'}, b''))
            red = L.vatsim_bookings()
            out['c'] = (red.get('code'), 'bookings' in red, len(asked), L._vatsim['data'])
            # a redirection inside the table is followed (the hop is still the table's), nothing else changes
            asked, _ = play(lambda i, req: (302, {'Location': 'https://atc-bookings.vatsim.net/api/booking?page=1'}, b'') if i == 0 else (200, {}, ok_body))
            out['c2'] = (len(L.vatsim_bookings().get('bookings', [])), [u for u, _h in asked])
    finally:
        urllib.request.HTTPSHandler.https_open = saved_open
        L._vatsim.clear()
        L._vatsim.update(saved_state)
    c.eq(out['a'], (1, True, 1, True, 'https://atc-bookings.vatsim.net/api/booking'), 'two calls inside the 5 minutes ask the site ONCE (the second answer is the kept copy), with the honest User-Agent of the launcher, at the address of the table', what='a: one request')
    ceiling = getattr(L, 'VATSIM_MAX', None)
    c.eq(ceiling, 8 << 20, 'the ceiling of the body is 8 MiB, the one of the relay, until the size of a real list is measured (a ceiling too low would break the function in silence)', what='ceiling')
    c.eq(out['r'], ('invalid', False, None, 1), 'a body of nested `[` under the ceiling (RecursionError of the JSON reader) is the closed refusal `invalid`, nothing kept', what='nested')
    c.eq(out['b'][:3] + (out['b'][3] is not None and out['b'][3] <= (ceiling or 0) + 1, out['b'][4]), (True, True, None, True, 1), 'a body of ceiling + a few bytes: a closed refusal (`invalid` or `failed`), no `bookings`, nothing kept, and at most ceiling + 1 byte was read', what='b: ceiling')
    c.eq(out['b2'], 2, 'a refusal keeps nothing: the next call asks again', what='b: nothing kept')
    c.eq(out['c'], ('network', False, 1, None), 'a redirection to a host outside the table is refused (`network`), after ONE request, nothing kept', what='c: redirect refused')
    c.eq(out['c2'], (1, ['https://atc-bookings.vatsim.net/api/booking', 'https://atc-bookings.vatsim.net/api/booking?page=1']), 'a redirection to the same host (a host of the table, https) is followed', what='c: redirect in the table')
    # (d) the host is the table's and is in the list of the contacted sites; the opener is the table's (the address is written once)
    host = N.host_of(L.VATSIM_BOOKINGS)
    rows = dict(N.listing([N.VATSIM_BOOKINGS]))
    c.eq((host, rows.get(host)), ('atc-bookings.vatsim.net', 'Réseaux de vol (VATSIM)'), 'the host of the address is in the list of the contacted sites, with its usage', what='d: listed')
    src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    body = src.split('def vatsim_bookings():')[1].split('\n\n\n')[0]
    c.ok('net_hosts.opener' in body and 'outbound.urlopen' not in body, body[:200], 'vatsim_bookings opens by the opener of the table, no longer by `outbound.urlopen`')


@case('K2668', 'The route /__setup/vatsim-bookings stays the route of the workstation only (public \'poste\', not open to the relay): a paired device of the local network or of the relay is refused (403) by the gates, whose table is ROUTES; the page of the workstation is the only caller (no module of tools/ calls '
      '`vatsim_bookings` by itself: no read without a gesture); a call that the handler refuses reads nothing', 'K', static=True, tags=('launcher', 'security'),
      rule='the ergonomist (23 Dec 2026, D): « refusée à un appareil appairé : inchangé » ; « sur un GESTE (l\'ouverture du Planning). Aucune lecture d\'office »')
def k2668(c):
    import contextlib
    import types
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    D = importlib.import_module('device_access')
    c.eq(L.ROUTES.get(('GET', '/__setup/vatsim-bookings')), ('_get_vatsim_bookings', 'poste', False), 'the route is public \'poste\' and not open to the relay: the two gates refuse a paired device', what='route entry')

    class Fake:
        _lan_gate, _relay_gate = L.Setup._lan_gate, L.Setup._relay_gate
        _open_unpaired = lambda self, path: False  # noqa: E731
        _local_host = lambda self: True  # noqa: E731
        _proxy_belt = lambda self: False  # noqa: E731
        client_address = ('192.168.1.20', 5000)
        command, path, port = 'GET', '/__setup/vatsim-bookings', 8999

        def __init__(self, relay):
            self.server = types.SimpleNamespace(lan=not relay, relay=relay)
            self.headers = {'Cookie': '', 'X-Forwarded-Proto': 'https', 'Host': 'x'}
            self.said = []

        _lan = lambda self: not self.server.relay  # noqa: E731
        _relay = lambda self: self.server.relay  # noqa: E731

        def _json(self, obj, code=200):
            self.said.append((code, obj))
    saved = (D.paired, L.RELAY.host)
    got = {}
    try:
        D.paired = lambda token, channel: {'tri': 'ABC'}
        L.RELAY.host = 'relay.example.test'
        for name, relay in (('lan', False), ('relay', True)):
            f = Fake(relay)
            done = (f._relay_gate() if relay else f._lan_gate())
            got[name] = (done, f.said)
    finally:
        D.paired, L.RELAY.host = saved
    c.eq(got, {'lan': (True, [(403, {'error': 'réservé au poste'})]), 'relay': (True, [(403, {'error': 'réservé au poste'})])}, 'a paired device of the local network and one of the relay both get 403 on this route', what='paired refused')

    class Refusing:
        _allowed = lambda self: False  # noqa: E731
        said = []

        def _json(self, obj, code=200):
            self.said.append((code, obj))
    calls = []
    saved_v = L.vatsim_bookings
    try:
        L.vatsim_bookings = lambda: calls.append(1) or {}
        r = Refusing()
        L.Setup._get_vatsim_bookings(r, '/__setup/vatsim-bookings')
    finally:
        L.vatsim_bookings = saved_v
    c.eq((r.said, calls), ([(403, {'error': 'refusé'})], []), 'a request that does not come from the page of the workstation gets 403 and reads nothing', what='handler')
    callers = []
    for f in sorted((c.root / 'tools').rglob('*.py')):
        if '__pycache__' in f.parts:
            continue
        text = f.read_text(encoding='utf-8', errors='replace')
        for m in re.finditer(r'(?<![A-Za-z_])vatsim_bookings\(', text):
            line = text[:m.start()].count('\n') + 1
            callers.append((f.name, text.splitlines()[line - 1].strip()[:60]))
    c.eq(sorted(callers), [('launch.py', 'def vatsim_bookings():'), ('launch.py', 'return self._json(vatsim_bookings())')], 'the only call of vatsim_bookings in tools/ is the route (nothing calls it by itself: no read without a gesture)', what='callers')


@case('K2801', 'The SIA is the authority on the nature of an aerodrome (the ergonomist, 23 Dec 2026, « sources officielles d\'abord »): through the real `AeroSources.merge`, an openAIP aerodrome of nature `ferme` whose ICAO code the SIA already publishes is dropped whole and lends its nature to no SIA aerodrome — the SIA record is kept as it is, without `nature` — while an openAIP aerodrome the SIA does not publish keeps its nature (a closed one, a microlight one, one without a code)',
      'K', static=True, tags=('aerodb',),
      rule='the ergonomist, 23 Dec 2026 (arbitration of BUGS): « le SIA fait autorité : un terrain que le SIA publie n\'hérite d\'aucune nature d\'openAIP, fermé compris » (rule « sources officielles d\'abord »); written in the head comment of `AeroSources.merge`, locked here so that nobody « corrects » the merge. In Node on the real files (invented aerodromes LFXA, XXTB, XXTC, no network): skipped when Node is not here.')
def k2801(c):
    from cases.aerodb import _magvar_run
    out = _magvar_run(c, r"""
const W = load(['shared/carto/aero_zones_geo.js', 'shared/aero_zones.js', 'shared/carto/aero_symbols.js', 'shared/aero_sources.js']);
const feat = (icao, name, type, at) => ({ type: 'Feature', properties: { _id: (icao || name).toLowerCase(), ...(icao ? { icaoCode: icao } : {}), name, type, trafficType: 0, private: false, elevation: { value: 100, unit: 0 } }, geometry: { type: 'Point', coordinates: at } });
const fc = { type: 'FeatureCollection', features: [feat('LFXA', 'OPENAIP NAME OF A', 8, [7.5, 46.5]), feat('XXTB', 'INVENTED B', 8, [8.5, 46.5]), feat('XXTC', 'INVENTED C', 6, [9.5, 46.5]), feat('', 'NO CODE D', 1, [10.5, 46.5])] };
const sia = { airspaces: [], aero: { aerodromes: [{ id: 'LFXA', icao: 'LFXA', name: 'SIA NAME OF A', type: 'AD', lat: 46.5, lon: 7.5, elev: 100 }], navaids: [], points: [], vrp: [], airways: [], obstacles: [] } };
const before = JSON.stringify(sia.aero.aerodromes[0]);
const part = W.AeroSources.geojson(fc, 'xx_apt.geojson');
const read = part.aero.aerodromes.map(a => [a.icao || a.name, a.nature || null]);
const base = W.AeroSources.merge(sia, part, { src: 'openaip' });
const out = Object.fromEntries(base.aero.aerodromes.map(a => [a.icao || a.name, { name: a.name, nature: 'nature' in a ? a.nature : '(absent)' }]));
console.log(JSON.stringify({ read, out, kept: JSON.stringify(base.aero.aerodromes[0]) === before, count: base.aero.aerodromes.length }));
""")
    if out is None:
        return
    c.eq(sorted(map(tuple, out.get('read', []))), [('LFXA', 'ferme'), ('NO CODE D', 'planeur'), ('XXTB', 'ferme'), ('XXTC', 'ulm')], 'the reader gives LFXA its nature (closed) before the merge: the merge is what keeps it from the SIA record', what='openAIP side')
    c.eq(out.get('out', {}).get('LFXA'), {'name': 'SIA NAME OF A', 'nature': '(absent)'}, 'the SIA aerodrome whose code openAIP also publishes as closed: the SIA record, its name, NO nature (the SIA is the authority)', what='SIA kept')
    c.eq((out.get('kept'), out.get('count')), (True, 4), 'the SIA record is byte for byte what it was, and the three other aerodromes of openAIP are added', what='untouched')
    c.eq({k: out.get('out', {}).get(k, {}).get('nature') for k in ('XXTB', 'XXTC', 'NO CODE D')}, {'XXTB': 'ferme', 'XXTC': 'ulm', 'NO CODE D': 'planeur'},
         'an openAIP aerodrome the SIA does not publish keeps its nature: closed, microlight, and one without an ICAO code', what='openAIP kept')


class _Upstream:
    """Every way this process has to reach a site, counted and refused: the opener of `regen_jobs`, `urllib.request.OpenerDirector.open`, `http.client.HTTPConnection.connect`, `socket.create_connection`, `socket.getaddrinfo`, `socket.socket.connect`
    (an address that is not the loopback); and the processes it starts, listed. `calls`: what was tried; `argv`: the command lines."""
    LOOP = ('127.0.0.1', 'localhost', '::1', '')

    def __init__(self):
        self.calls, self.argv, self.undo = [], [], []

    def _swap(self, owner, name, new):
        self.undo.append((owner, name, getattr(owner, name)))
        setattr(owner, name, new)

    def __enter__(self):
        import http.client
        import socket
        import urllib.parse
        import urllib.request
        RJ = importlib.import_module('regen_jobs')
        seen = self

        def watch(kind, orig, pick):
            def wrapper(*a, **k):
                host = str(pick(*a, **k))
                if host not in seen.LOOP:
                    seen.calls.append((kind, host))
                    raise OSError('refused by the case: no request to a site')
                return orig(*a, **k)
            return wrapper
        self._swap(socket, 'create_connection', watch('create_connection', socket.create_connection, lambda address, *a, **k: address[0]))
        self._swap(socket, 'getaddrinfo', watch('getaddrinfo', socket.getaddrinfo, lambda host, *a, **k: host or ''))
        self._swap(socket.socket, 'connect', watch('connect', socket.socket.connect, lambda s, address: address[0] if isinstance(address, tuple) else address))
        self._swap(http.client.HTTPConnection, 'connect', watch('http.connect', http.client.HTTPConnection.connect, lambda s: s.host))
        self._swap(urllib.request.OpenerDirector, 'open', watch('opener', urllib.request.OpenerDirector.open, lambda s, url, *a, **k: urllib.parse.urlsplit(getattr(url, 'full_url', url)).hostname or ''))

        class Closed:
            def open(self, *a, **k):
                seen.calls.append(('regen_jobs._OPENER', ''))
                raise OSError('refused by the case: no request to a site')
        self._swap(RJ, '_OPENER', Closed())
        orig_init = subprocess.Popen.__init__

        def init(p, args, *a, **k):
            seen.argv.append([str(x) for x in (args if isinstance(args, (list, tuple)) else [args])])
            return orig_init(p, args, *a, **k)
        self._swap(subprocess.Popen, '__init__', init)
        return self

    def __exit__(self, *exc):
        for owner, name, old in reversed(self.undo):
            setattr(owner, name, old)
        return False


@case('K2802', 'Rebuilding a zone from the reader 37 to the reader 38 asks NO site (the user: « Cette donnée est très chère. on limite au maximum les impacts sur les serveurs upstream. Bloquant. »): `base/status` offers the relecture of the zone built by 37 (the line of 38); the REAL `base/build` job it leads to runs with every opener of the process replaced and counted (and the sockets, the name lookups, the processes listed): zero request, the only files read are those already under data/sia, git is asked nothing but local verbs; the page builds from those files with a counted `fetch` — the only address it asks is the application\'s own (the cities of the application) — and writes the nature and the version of the reader',
      'K', static=True, tags=('aerodb', 'launcher'),
      rule='the user, 23 Dec 2026, through the ergonomist: the bump to 38 is conditioned by a rebuild that reads what the station already holds and asks the sites of origin NOTHING (blocking). Python side: the verb `base/build` (tools/regen/base.py) with the fake browser of the D5 cases (the browser itself has a dead proxy and no name resolution, K42); page side: `SiaBase.buildZones` in Node on an invented openAIP layer with a `fetch` that counts and serves only the cities file of the application. A control first: the same trap sees a call that goes out.')
def k2802(c):
    from cases.aerodb import _D5Run, _d5_lines, _d5_modules, _d5_scene, _magvar_run
    RJ, B, fn, check = _d5_modules()
    AC = importlib.import_module('aero_cycles')
    SB = importlib.import_module('regen.base_state')
    BA = types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__)
    ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
    status, check_s = RJ.REGISTRY[('base', 'status')]
    cur = AC.airac_start()
    with _Upstream() as net:      # the control: a request to a site is seen, and refused
        try:
            RJ.download('https://upstream.example/file.zip')
        except OSError:
            pass
        c.eq([k for k, _h in net.calls], ['regen_jobs._OPENER'], 'control: the trap sees a call of the opener of the jobs (it would see the others too)', what='control')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, fake = _d5_scene(td, ticked=True)
        _built_with_record(data, ST, BA, SB, cur, 'ch', 37, [])      # Switzerland, built by the reader 37 on the airport layer of openAIP that the scene holds
        with _Upstream() as net:
            z = status(RJ.Job('base', 'status', {}), check_s({'zones': ['ch'], 'personal': []}), {'data': str(data), 'downloads': lambda: []})['zones']['ch']
            offered = [g['id'] for g in z['gains']['redo']]
            run = _D5Run(RJ, data, fake, {'zones': ['ch'], 'personal': []})
            view = run.wait(180)
        c.eq((z['state'], z['parserVersion'], offered), ('up-to-date', 37, ['v38-openaip-nature']), 'the zone built by 37 is up to date and is offered the relecture of the version 38 (the page runs `base/build` and nothing else for it: zones.js `reread`)', what='offered')
        c.eq((view['result']['ok'], view['result']['built'], view['result']['instances']), (True, ['ch'], 1), 'the real job builds the zone with one instance', what='built')
        c.eq(net.calls, [], 'zero request: not one opener of the process, not one socket to an address that is not the loopback, not one name looked up, during the status and the whole job', what='no request')
        goes = {x for a in net.argv for x in a if x in ('fetch', 'pull', 'push', 'clone', 'ls-remote', 'submodule')} | {a[i + 1] for a in net.argv for i, x in enumerate(a[:-1]) if x == 'remote' and a[i + 1] in ('update', 'prune', 'show')}
        c.eq(goes, set(), 'git is asked no verb that goes to a remote (fetch, pull, push, clone, ls-remote, submodule, remote update / prune / show): `remote get-url` only reads the local configuration', what='git')
        sites = [x for a in net.argv for x in a if '://' in x and not x.startswith('http://127.0.0.1:')]
        c.eq((sites, any('#job=' in x for a in net.argv for x in a)), ([], True), 'the processes the job starts carry no address but the launcher\'s own: the browser is given the page of the launcher and the job', what='processes')
        offer = json.loads(_d5_lines(fake, 'claim.json')[0])
        local = sorted(B.list_inputs(str(data)))
        c.eq((sorted(offer['inputs']), any('://' in x for x in offer['inputs']), 'openaip/ch_apt.geojson' in offer['inputs']), (local, False, True),
             'the files the page may read are exactly those under data/sia (data/local/sources/sia for the raw files of the SIA): names of files the station holds, never an address', what='inputs')
    # the page side: the build of the zone from its files, with a `fetch` that counts
    out = _magvar_run(c, r"""
const urls = [];
const asset = async (u) => { urls.push(String(u)); const m = /\/shared\/carto\/([^?]+)/.exec(String(u)); return m && fs.existsSync('shared/carto/' + m[1]) ? new Response(fs.readFileSync('shared/carto/' + m[1])) : new Response('', { status: 404 }); };
const MC = class { constructor() { const me = this; this.port1 = {}; this.port2 = { postMessage() { setTimeout(() => me.port1.onmessage && me.port1.onmessage(), 0); } }; } };
const W = load(['shared/carto/aero_zones_geo.js', 'shared/aero_zones.js', 'shared/carto/aero_symbols.js', 'shared/aero_sources.js', 'shared/sia_base.js'], { fetch: asset, MessageChannel: MC, File, Blob, Response, AbortSignal, DOMException, TextEncoder, ReadableStream });
const feat = (icao, name, type, at) => ({ type: 'Feature', properties: { _id: icao.toLowerCase(), icaoCode: icao, name, type, trafficType: 0, private: false, elevation: { value: 100, unit: 0 } }, geometry: { type: 'Point', coordinates: at } });
const fc = { type: 'FeatureCollection', features: [feat('LSXA', 'INVENTED A', 8, [7.5, 46.5]), feat('LSXB', 'INVENTED B', 6, [8.5, 46.5]), feat('LSXC', 'INVENTED C', 0, [9.5, 46.5])] };
const file = Object.assign(new File([JSON.stringify(fc)], 'ch_apt.geojson'), { __rel: 'openaip/ch_apt.geojson' });
(async () => {
  const got = {};
  await W.SiaBase.buildZones([], { zones: ['ch'], cycle: '2026-10-29', extra: { openaip: [file] }, personal: [], onZone: async (zone, texts) => { got.nature = Object.fromEntries(JSON.parse(texts['aerodromes.json']).data.map(a => [a.icao, 'nature' in a ? a.nature : '(absent)'])); got.version = JSON.parse(texts['meta.json']).parserVersion; got.files = Object.keys(texts).length; } });
  console.log(JSON.stringify({ urls, ...got }));
})().catch(e => console.log(JSON.stringify({ error: String(e && e.stack || e).slice(0, 300) })));
""")
    if out is None:
        return
    c.eq(out.get('error'), None, 'the page builds the zone from the files it was given', what='page ran')
    c.eq(out.get('urls'), ['http://127.0.0.1/shared/carto/villes_geonames.csv'], 'the page asked ONE address, the cities file that the application carries (same origin as the page): no other `fetch`, none to a site', what='page fetch')
    c.eq(out.get('nature'), {'LSXA': 'ferme', 'LSXB': 'ulm', 'LSXC': '(absent)'}, 'the zone rebuilt carries the nature (closed, microlight; none for an ordinary one)', what='page nature')
    c.ok((out.get('version') or 0) >= 38 and out.get('files', 0) >= 13, str(out.get('version')), 'the zone is written by the reader 38 or later: the version is in its meta, with its thirteen files')


@case('K3111', 'base/pickup takes, from Downloads, the files of the SEVEN sources whose file is a package or a PDF recognised by its CONTENT (eans, lvnl, sloveniacontrol, albcontrol, kazaeronavigatsia, sia_eaip_html: a zip; aimbe: the PDF of its profile): the newest zips (twelve at most) are judged by the same recogniser as « Choose the file… », the newest one that the profile of the source recognises is taken, a zip of another source is not touched, a refusal of the profile is said with its code, a take refuses what the plan did not show, and nothing is written on a plan',
      'K', static=True, tags=('aerodb',),
      rule="the ergonomist through the relay, 28 Dec 2026 (lot « les quatre voies d'une source »): « lire Téléchargements pour eans, lvnl, aimbe, sloveniacontrol, albcontrol, kazaeronavigatsia, sia_eaip_html. Un commit, relu par Sécurisation avant la pose »")
def k3111(c):
    RJ, BS, AF, DS = _mods()
    import base_upload as BU
    from aip import sources as SRC
    profiles = SRC.load()
    # the closed list is the list of the profiles that take such a deposit, and each source is a source of the zone of its profile (so that the verb asks for it)
    for s, form in BS.DEPOSIT_PICKUP.items():
        p = profiles[s]
        c.ok(('deposit-package' if form == 'zip' else 'deposit-pdf') in p['intake'] and s in BS.sources_of(p['zone']), f'{s}: {p["intake"]}', f'{s} takes a deposit of its form and is a source of its zone', what=s)
    c.eq(sorted(BS.DEPOSIT_PICKUP), ['aimbe', 'albcontrol', 'eans', 'kazaeronavigatsia', 'lvnl', 'sia_eaip_html', 'sloveniacontrol'], 'the seven sources of the order, nothing else', what='closed list')
    pdf_name = BS._deposit_pdf_name('aimbe')
    c.ok(bool(pdf_name) and bool(pdf_name.match('EB_ENR_3_2_en.pdf')) and bool(pdf_name.match('EB_ENR_3_2_en (1).pdf')) and not pdf_name.match('EB_ENR_3_2_en.pdf.exe') and not pdf_name.match('x/EB_ENR_3_2_en.pdf'), str(pdf_name), 'the name of the PDF comes from the profile (its members), with the « (1) » of a second download', what='pdf name')
    real_recognise, real_receive, real_max = BU.recognise, BU.receive, BU.MAX_BYTES
    judged, received = [], []
    verdicts = {}

    def recognise(path, hint='', today=None, data=None):
        judged.append(os.path.basename(path))
        v = verdicts.get(os.path.basename(path))
        if isinstance(v, Exception):
            raise v
        if v is None:
            raise BU.Refused('unrecognised', 'ni de ces sources', BU.EXPECTED)
        return v

    def receive(rfile, length, hint, data, busy=None, merge_pending=None, expect_source=None, target=None):
        received.append((hint, length, expect_source, rfile.read(4)))
        v = outcomes.get(expect_source, (200, {'ok': True, 'name': f'{expect_source}_x.geojson', 'cycle': '2026-12-17'}))
        return v
    outcomes = {}
    BU.recognise, BU.receive = recognise, receive
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            dl, data = Path(td) / 'Downloads', Path(td) / 'data'
            dl.mkdir()
            data.mkdir()
            put = lambda name, body, at: ((dl / name).write_bytes(body), os.utime(dl / name, (at, at)))
            put('lvnl_new.zip', b'PK\x03\x04new!', 1_700_000_300)
            put('lvnl_old.zip', b'PK\x03\x04old!', 1_700_000_100)
            put('other.zip', b'PK\x03\x04sia!', 1_700_000_400)         # the zip of another source: judged, not ours
            put('eans_bad.zip', b'PK\x03\x04bad!', 1_700_000_200)
            put('not_a_zip.zip', b'PK\x03\x04zzz!', 1_700_000_050)
            put('notes.txt', b'PK\x03\x04no', 1_700_000_999)             # not a zip by its name: never judged
            put('EB_ENR_3_2_en.pdf', b'%PDF-old', 1_700_000_010)
            put('EB_ENR_3_2_en (1).pdf', b'%PDF-new', 1_700_000_500)
            put('EB_ENR_3_2_fr.pdf', b'%PDF-fr!', 1_700_000_600)       # another document: the name of the profile is the only one asked
            verdicts.update({
                'lvnl_new.zip': {'source': 'lvnl', 'zone': 'nl', 'name': 'lvnl_nl_enr_2026-12-17_2026-12-20.geojson', 'cycle': '2026-12-17'},
                'lvnl_old.zip': {'source': 'lvnl', 'zone': 'nl', 'name': 'lvnl_nl_enr_old.geojson', 'cycle': '2026-11-19'},
                'other.zip': {'source': 'sia', 'zone': 'fr', 'name': 'export_xml_bd_SIA_2026-12-17.zip', 'cycle': '2026-12-17'},
                'eans_bad.zip': BU.Refused('unrecognised', 'refus', BU.EXPECTED, code='bad-values', source='eans'),
                'not_a_zip.zip': BU.Refused('type', 'zip illisible'),
            })
            ctx = {'data': str(data), 'downloads': lambda: [str(dl)], 'today': datetime.date(2026, 12, 20)}
            job = lambda: RJ.Job('base', 'pickup', {})
            plan = BS.pickup(job(), BS.check_pickup({'zones': ['nl', 'ee', 'be', 'al'], 'dry': True}), ctx)
            by = {t['source']: t for t in plan['taken']}
            c.eq(sorted(by), ['aimbe', 'lvnl'], 'the plan takes the newest package that its profile recognises (lvnl) and the PDF of the profile (aimbe)', what='plan sources')
            c.eq((by['lvnl']['zip'], by['lvnl']['files'], by['lvnl']['cycle'], by['lvnl']['recognised']), ('lvnl_new.zip', ['lvnl_nl_enr_2026-12-17_2026-12-20.geojson'], '2026-12-17', True), 'lvnl: the newest zip that the profile owns, its canonical name and its cycle', what='lvnl')
            c.eq((by['aimbe']['zip'], by['aimbe']['recognised'], by['aimbe']['size']), ('EB_ENR_3_2_en (1).pdf', False, 8), 'aimbe: the newest file of the NAME of the profile; the plan does not read a PDF (the reader opens it only under data/local/upload/)', what='aimbe plan')
            c.eq([(f['source'], f['error'], f['zip']) for f in plan['failed']], [('eans', 'bad-values', 'eans_bad.zip')], 'a package that the profile of eans recognised and its reader refused: said with its code, never taken', what='refused')
            c.eq([(m['source'], m['form'], m['expected']) for m in plan['missing']], [('albcontrol', 'package', '*.zip')], 'albcontrol: no zip of its own: said missing, the form says what is wanted (a package)', what='missing')
            c.eq(received, [], 'a plan receives nothing', what='dry')
            c.ok(not (data / 'local').exists() and sorted(os.listdir(data)) == [], str(os.listdir(data)), 'a plan writes nothing')
            c.ok(sorted(judged) == ['eans_bad.zip', 'lvnl_new.zip', 'lvnl_old.zip', 'not_a_zip.zip', 'other.zip'], str(judged), 'only the zips are judged, once each (never notes.txt nor a PDF)')
            # the take: only what the plan showed; the same judge installs it
            zips = {s: {'name': t['zip'], 'size': t['size']} for s, t in by.items()}
            received.clear()
            res = BS.pickup(job(), BS.check_pickup({'zones': ['nl', 'be'], 'dry': False, 'zips': zips}), ctx)
            c.eq(sorted((r[0], r[2], r[3]) for r in received), [('EB_ENR_3_2_en (1).pdf', 'aimbe', b'%PDF'), ('lvnl_new.zip', 'lvnl', b'PK\x03\x04')], 'the take hands each file to the receiver of « Choose the file… » with the source it expects', what='received')
            c.eq(sorted((t['source'], t['files'], t['recognised']) for t in res['taken']), [('aimbe', ['aimbe_x.geojson'], True), ('lvnl', ['lvnl_x.geojson'], True)], 'what the receiver wrote is what the take says', what='taken')
            c.eq((res['ok'], res['failed']), (True, []), 'nothing failed', what='ok')
            # shown / changed
            received.clear()
            res = BS.pickup(job(), BS.check_pickup({'zones': ['nl', 'be'], 'dry': False, 'zips': {'lvnl': {'name': 'lvnl_new.zip', 'size': 1}}}), ctx)
            c.eq(sorted((f['source'], f['error']) for f in res['failed']), [('aimbe', 'not-shown'), ('lvnl', 'changed')], 'a source that the plan did not show is not taken; another file than the shown one is not taken', what='not shown / changed')
            c.eq((received, res['taken']), ([], []), 'and nothing was received', what='nothing taken')
            # a refusal of the receiver is said with its code
            outcomes['lvnl'] = (409, {'ok': False, 'reason': 'busy', 'message': 'x'})
            outcomes['aimbe'] = (422, {'ok': False, 'reason': 'unrecognised', 'code': 'wrong-source', 'message': 'x'})
            res = BS.pickup(job(), BS.check_pickup({'zones': ['nl', 'be'], 'dry': False, 'zips': zips}), ctx)
            c.eq(sorted((f['source'], f['error']) for f in res['failed']), [('aimbe', 'wrong-source'), ('lvnl', 'busy')], 'a refusal of the receiver: its code (or its reason), the file stays where it was', what='receiver refusal')
            c.eq((res['ok'], res['taken'], (dl / 'lvnl_new.zip').exists()), (False, [], True), 'nothing taken, nothing removed from Downloads', what='refused take')
            outcomes.clear()
            # a package of ANOTHER zone than the one asked for is not taken for it
            verdicts['lvnl_new.zip'] = {'source': 'lvnl', 'zone': 'xx', 'name': 'x.geojson', 'cycle': None}
            plan = BS.pickup(job(), BS.check_pickup({'zones': ['nl'], 'dry': True}), ctx)
            c.eq(([t['source'] for t in plan['taken']], [m['source'] for m in plan['missing']]), ([], ['lvnl']), 'a package that belongs to another zone: missing here, never taken', what='zone')
            # a package under a name that the page cannot give back (an accent: check_pickup asks PICKUP_NAME, ASCII) is SAID with a closed code, never ignored, never offered in the plan, never sent to the page
            verdicts['lvnl_new.zip'] = {'source': 'lvnl', 'zone': 'nl', 'name': 'x.geojson', 'cycle': None}
            put('Paquet été.zip', b'PK\x03\x04acc!', 1_900_000_000)
            put('Refus été.zip', b'PK\x03\x04ref!', 1_900_000_100)
            verdicts['Paquet été.zip'] = {'source': 'albcontrol', 'zone': 'al', 'name': 'albcontrol_x.geojson', 'cycle': '2026-12-17'}
            verdicts['Refus été.zip'] = BU.Refused('unrecognised', 'refus', BU.EXPECTED, code='bad-values', source='eans')
            plan = BS.pickup(job(), BS.check_pickup({'zones': ['al', 'ee'], 'dry': True}), ctx)
            c.eq((plan['taken'], sorted((f['source'], f['error'], 'zip' in f) for f in plan['failed'])), ([], [('albcontrol', 'rename-file', False), ('eans', 'bad-values', False)]), 'an accented name: the plan says `rename-file` (no name sent to the page), a refusal of the profile keeps its code and sends no name either, nothing is taken', what='accent')
            c.ok(all(BS.PICKUP_NAME.match(t.get('zip') or 'x') for t in plan['taken']) and BS.check_pickup({'zones': ['al'], 'dry': False, 'zips': {'albcontrol': {'name': 'Paquet été.zip', 'size': 8}}}) is None, 'check', 'the page could not give that name back: check_pickup refuses it (that is why it is never offered)')
            (dl / 'Paquet été.zip').unlink()
            (dl / 'Refus été.zip').unlink()
            # twelve zips at most are judged, the newest ones
            for i in range(20):
                put(f'many_{i:02d}.zip', b'PK\x03\x04' + bytes([i]), 1_800_000_000 + i)
            judged.clear()
            BS.pickup(job(), BS.check_pickup({'zones': ['al'], 'dry': True}), ctx)
            c.eq((len(judged), judged[0], 'many_07.zip' in judged, 'many_08.zip' in judged), (12, 'many_19.zip', False, True), 'twelve zips at most are examined, the newest first', what='bound')
            # a zip over the receiver ceiling is not judged
            BU.MAX_BYTES = 6
            judged.clear()
            BS.pickup(job(), BS.check_pickup({'zones': ['al'], 'dry': True}), ctx)
            c.ok(len(judged) >= 1, str(judged), 'the zips within the ceiling are still judged')
            c.ok(all((dl / n).stat().st_size <= 6 for n in judged), str(judged), 'every zip judged is within the ceiling')
    finally:
        BU.recognise, BU.receive, BU.MAX_BYTES = real_recognise, real_receive, real_max


@case('K3112', 'The two files that « Choose the file… » did not place and the Downloads reading did not know are RECOGNISED BY THEIR CONTENT: the YAML of the pelican sites (its `schema` key says pelicandromes and the reader of the launcher accepts it; a text, 256 KB at most) is placed where `pelican/import` reads it, and the order of operations of the scooping zones (a PDF with the header of the annex) is placed where `scoop/import` reads it; `scoop/import` reads Downloads too (a copy staged in the folder of the files chosen, a PDF of the right size only) and `pelican/import` reads that folder too; the name alone never recognises anything',
      'K', static=True, tags=('aerodb',),
      rule="the ergonomist through the relay, 28 Dec 2026, from BUGS: « Pélicandromes, voie 4 : la reconnaissance doit rester par le CONTENU, le schéma pelicandromes version 1, jamais le nom seul, taille bornée » ; « Écopage, voies 3 et 4 : lire aussi Téléchargements ; faire reconnaître le PDF par base_upload.py. Le document officiel à en-tête n'entre jamais dans le dépôt »")
def k3112(c):
    RJ, BS, AF, DS = _mods()
    import base_upload as BU
    from regen import pelican as PE, scoop as SC
    good = 'schema: pelicandromes\nschema_version: 1\ndatum: WGS84\nsites:\n  - nom: Essai\n    oaci: LFXC\n    categorie: principal\n    latitude: 43.7\n    longitude: 4.4\n    statut: valide\n    source: essai\n'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        root = Path(td)
        data, dl = root / 'data', root / 'Downloads'
        data.mkdir()
        dl.mkdir()
        recognised = lambda text, hint='whatever.txt': (lambda p: (p.write_bytes(text if isinstance(text, bytes) else text.encode('utf-8')), BU.recognise(str(p), hint))[1])(root / 'cand.bin')
        r = recognised(good)
        c.eq((r['source'], r['name'], r['zone']), ('pelicandromes', 'pelicandromes_positions.yaml', ''), 'the YAML is recognised by its content, whatever its name (here: whatever.txt)', what='pelican')
        c.eq(recognised('\ufeff' + good)['source'], 'pelicandromes', 'a byte order mark in front is read through', what='bom')
        for what, text in (('another schema', good.replace('schema: pelicandromes', 'schema: other')), ('no schema', 'hello: world\n'), ('binary', b'\x00\x01schema: pelicandromes\n'), ('too big', good + '# ' + 'x' * (BU.PELICAN_MAX + 10))):
            try:
                recognised(text, 'pelicandromes_positions.yaml')
                c.ok(False, what, f'{what}: refused, whatever the name says')
            except BU.Refused as e:
                c.eq(e.reason, 'type', f'{what}: not a file of ours (the name « pelicandromes_positions.yaml » changes nothing)', what=what)
        for what, text in (('wrong datum', good.replace('WGS84', 'NAD27')), ('wrong version', good.replace('schema_version: 1', 'schema_version: 2'))):
            try:
                recognised(text)
                c.ok(False, what, f'{what}: refused')
            except BU.Refused as e:
                c.eq((e.reason, e.code), ('unrecognised', 'bad-values'), f'{what}: it is a file of pelican sites that the reader refuses: said, with the code of a bad value', what=what)
        # placed by the receiver where pelican/import reads it, and read there although Downloads is empty
        status, body = BU.receive(io.BytesIO(good.encode('utf-8')), len(good), 'positions du moment.txt', str(data))
        c.eq((status, body.get('ok'), body.get('source'), body.get('name')), (200, True, 'pelicandromes', 'pelicandromes_positions.yaml'), 'the receiver places the file under the name the reader looks for', what='receive')
        c.ok((data / 'local' / 'upload' / 'pelicandromes_positions.yaml').read_text(encoding='utf-8') == good, 'placed', 'the file is in data/local/upload/, unchanged')
        fn, check = RJ.REGISTRY[('pelican', 'import')]
        res = fn(RJ.Job('pelican', 'import', {}), check({}), {'data': str(data), 'downloads': lambda: [str(dl)]})
        c.eq((res['ok'], res['sites'], res['file']['name']), (True, 1, 'pelicandromes_positions.yaml'), 'pelican/import reads the file of the folder of the files chosen when Downloads has none', what='pelican import')
        (dl / 'pelicandromes_positions_2.yaml').write_text(good.replace('Essai', 'Autre').replace('LFXC', 'LFXD'), encoding='utf-8')
        os.utime(dl / 'pelicandromes_positions_2.yaml', (2_000_000_000, 2_000_000_000))
        res = fn(RJ.Job('pelican', 'import', {}), check({}), {'data': str(data), 'downloads': lambda: [str(dl)]})
        c.eq(res['file']['name'], 'pelicandromes_positions_2.yaml', 'a newer file of Downloads goes first: the most recent of the two folders', what='newest')
        (dl / 'pelicandromes_positions_2.yaml').unlink()
        # the order of operations: the annex header found in the texts, never the name, never a page number
        c.eq(BU._scoop_ono(['Ordre d’opérations national 2026', 'Zone Département Nom Latitude Longitude\nZONE 1 - 33 Gironde X N 44°50′ W 000°34′'])['name'], 'ONO.pdf', 'the header of the annex (any page) recognises the order', what='scoop')
        c.eq(BU._scoop_ono(['x', 'ZONE   DÉPARTEMENT  NOM  LATTITUDE  LONGITUDE'])['source'], 'scoop', 'the typo of the first edition is read through', what='typo')
        c.eq((BU._scoop_ono(['Ordre d’opérations national 2026', 'Some other table']), BU._scoop_ono([])), (None, None), 'a PDF without the header is not the order, whatever its name', what='no header')
        c.ok('scoop' in BU.EXPECTED and 'pelicandromes' in BU.EXPECTED, str(BU.EXPECTED), 'both are in the closed list of what this deposit takes')
        # scoop/import reads Downloads: the PLAN writes nothing (it shows name, size and hash, the counts come with the take); the take copies the file into the folder of the files chosen, where the PDF reader reads it
        import hashlib
        seen = []
        real_read = SC.read_pdf

        def read_pdf(d, path):
            seen.append(path)
            raise SC.Refused('pdf', message='stub')
        SC.read_pdf = read_pdf
        upload = data / 'local' / 'upload'
        try:
            sfn, scheck = RJ.REGISTRY[('scoop', 'import')]
            sctx = {'data': str(data), 'downloads': lambda: [str(dl)]}
            run = lambda **a: sfn(RJ.Job('scoop', 'import', {}), scheck(a), sctx)
            r = run()
            c.eq((r['ok'], r['reason'], r['expected']), (False, 'no-file', 'ONO*.pdf'), 'nothing in either folder: no file', what='none')
            body = b'%PDF-1.4 order'
            (dl / 'ONO_FDF_2026.pdf').write_bytes(body)
            os.utime(dl / 'ONO_FDF_2026.pdf', (1_900_000_000, 1_900_000_000))
            (dl / 'ONO_notes.pdf').write_bytes(b'not a pdf at all')            # the right name, not a PDF: passed over
            os.utime(dl / 'ONO_notes.pdf', (1_950_000_000, 1_950_000_000))
            shown = {'name': 'ONO_FDF_2026.pdf', 'size': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
            r = run()
            c.eq((r['ok'], r['counted'], r['file'], r['sites'], seen), (True, False, shown, 0, []), 'the plan of a file of Downloads shows its name, size and hash; no count, the PDF reader is not asked', what='plan')
            c.eq(sorted(os.listdir(upload)), ['pelicandromes_positions.yaml'], 'a plan writes NOTHING: the folder of the files chosen holds only what the first part put there (the YAML), no copy of the PDF', what='plan writes nothing')
            r = run(dry=False, file=shown)
            staged = upload / 'ONO_FDF_2026.pdf'
            c.eq((r['reason'], staged.read_bytes(), [Path(p) == staged for p in seen]), ('pdf', body, [True]), 'the take copies the PDF into data/local/upload/ and gives the reader THAT copy; the file that is not a PDF is passed over', what='take')
            c.ok(not (upload / 'ONO_notes.pdf').exists() and not any(n.startswith('.recv-') for n in os.listdir(upload)), str(os.listdir(upload)), 'a file of the right name that is not a PDF is never copied, no half copy is left')
            before = staged.stat().st_mtime_ns
            seen.clear()
            run(dry=False, file=shown)
            c.eq((staged.stat().st_mtime_ns, len(seen)), (before, 1), 'a second take does not copy it again (same size, same content)', what='idempotent')
            # a file that is more than the ceiling is not copied, and nothing is left (the file grew since it was looked at)
            real_max = SC.MAX_BYTES
            (dl / 'ONO_big.pdf').write_bytes(b'%PDF-' + b'x' * 20)
            os.utime(dl / 'ONO_big.pdf', (2_000_000_000, 2_000_000_000))
            SC.MAX_BYTES = 10
            try:
                c.eq(SC._stage(str(dl / 'ONO_big.pdf'), str(upload)), '', 'a file over the ceiling is not copied', what='ceiling')
                c.ok(not (upload / 'ONO_big.pdf').exists() and not any(n.startswith('.recv-') for n in os.listdir(upload)), str(os.listdir(upload)), 'and nothing is left behind')
                real_usable = SC._usable
                SC._usable = lambda p: True      # the file passed the first look, then grew: the copy itself is bounded
                try:
                    c.eq(SC._stage(str(dl / 'ONO_big.pdf'), str(upload)), '', 'a file that grows after the first look: the copy stops at the ceiling', what='grown')
                finally:
                    SC._usable = real_usable
                (dl / 'ONO_big.pdf').write_bytes(b'%PDF-' + b'x' * (5 << 20))
                SC.MAX_BYTES = 1 << 20
                at_removal, real_remove, real_usable = [], os.remove, SC._usable
                SC._usable = lambda p: True
                os.remove = lambda p: (at_removal.append(os.path.getsize(p)), real_remove(p))[1]
                try:
                    SC._stage(str(dl / 'ONO_big.pdf'), str(upload))
                finally:
                    os.remove, SC._usable = real_remove, real_usable
                c.ok(len(at_removal) == 1 and at_removal[0] <= (2 << 20), str(at_removal), 'the copy STOPS at the ceiling (it had written no more than one block over it when it was removed), it does not copy the whole file first')
                c.ok(not (upload / 'ONO_big.pdf').exists() and not any(n.startswith('.recv-') for n in os.listdir(upload)), str(os.listdir(upload)), 'the half copy is removed')
            finally:
                SC.MAX_BYTES = real_max
            (dl / 'ONO_big.pdf').unlink()
            (dl / 'ONO_notes.pdf').unlink()
            os.utime(upload / 'ONO_FDF_2026.pdf', (2_100_000_000, 2_100_000_000))
            (dl / 'ONO_FDF_2026.pdf').write_bytes(b'%PDF-1.4 older')
            r = run()
            c.eq((r['ok'], r['file']['name'], r.get('counted')), (False, 'ONO_FDF_2026.pdf', None), 'the more recent of the two folders is read (here the copy in the folder of the files chosen): the reader is asked, not a plan of Downloads', what='newest of two')
        finally:
            SC.read_pdf = real_read


# SOG-0935 follow-up (23 Dec 2026): the field `site` of the company is written by ONE verb of the launcher (POST /__setup/company-site) and by no generic batch. The writers of
# airline[/<code>]/settings.json that still put `site` through the generic path, as « file:function »: the list only shrinks. The three sessions that own them (Features: the website
# module; Settings: the airline wizard; Frame: the import of a configuration) empty it as each one migrates; the case is red for a NEW writer outside the list and for an entry that has migrated (stale)
COMPANY_SITE_MIGRATION = ['modules/website/module.js:saveAirline']
COMPANY_SITE_PATH = re.compile(r"airline/(?:\$\{[^}]+\}/)?settings\.json|\$\{airlineBase\([^)]*\)\}settings\.json|\b(?:SETTINGS|AIRLINE)\b")
COMPANY_SITE_FN = re.compile(r'(?:\basync\s+)?\bfunction\s*\*?\s*(\w+)\s*\(|\b(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?(?:\([^()]*\)|\w+)\s*=>')


def _site_scrub(src):
    """(the text without its comments, the text without its comments, strings, templates and regular expressions): same length, newlines kept (a reading by shape, not a parser)."""
    plain, code, n, i, prev = list(src), list(src), len(src), 0, ''

    def blank(a, b, both):
        for k in range(a, min(b, n)):
            if src[k] not in '\r\n':
                code[k] = ' '
                if both:
                    plain[k] = ' '
    while i < n:
        ch = src[i]
        if src.startswith('//', i):
            j = src.find('\n', i)
            j = n if j < 0 else j
            blank(i, j, True)
            i = j
            continue
        if src.startswith('/*', i):
            j = src.find('*/', i + 2)
            j = n if j < 0 else j + 2
            blank(i, j, True)
            i = j
            continue
        if ch in '\'"':
            j = i + 1
            while j < n and src[j] != ch and src[j] != '\n':
                j += 2 if src[j] == '\\' else 1
            blank(i, j + 1, False)
            i, prev = j + 1, ')'
            continue
        if ch == '`':
            j = i + 1
            while j < n and src[j] != '`':
                if src[j] == '\\':
                    j += 2
                elif src.startswith('${', j):
                    d, j = 1, j + 2
                    while j < n and d:
                        d += (src[j] == '{') - (src[j] == '}')
                        j += 1
                else:
                    j += 1
            blank(i, j + 1, False)
            i, prev = j + 1, ')'
            continue
        if ch == '/' and (prev == '' or prev in '(,=:[!&|?{};'):
            j, cls = i + 1, False
            while j < n and src[j] != '\n':
                if src[j] == '\\':
                    j += 2
                    continue
                cls = True if src[j] == '[' else False if src[j] == ']' else cls
                if src[j] == '/' and not cls:
                    break
                j += 1
            blank(i, j + 1, False)
            i, prev = j + 1, ')'
            continue
        prev = ch if not ch.isspace() else prev
        i += 1
    return ''.join(plain), ''.join(code)


def _site_close(code, i, o='{', c='}'):
    d = 0
    for k in range(i, len(code)):
        d += (code[k] == o) - (code[k] == c)
        if d == 0 and code[k] == c:
            return k
    return -1


def _site_writers(src):
    """The names of the functions of a script that WRITE `site` into the file of a company through the generic path: they name that file (a path, or the constants SETTINGS and AIRLINE), they write
    (put, batch, writes), they carry `site` (the word, or a spread of an `airline` object), and they do NOT call the verb (the word company-site or companySite). A function is read WITHOUT the
    named functions nested in it (the nested one is judged on its own)."""
    plain, code = _site_scrub(src)
    spans = []
    for m in COMPANY_SITE_FN.finditer(code):
        if m.group(1):
            p = code.find('(', m.end() - 1)
            q = _site_close(code, p, '(', ')')
            b = code.find('{', q)
            e = _site_close(code, b) if q > 0 and b > 0 else -1
        else:
            k = m.end()
            while k < len(code) and code[k].isspace():
                k += 1
            if code.startswith('{', k):
                e = _site_close(code, k)
            else:
                d, e = 0, k
                while e < len(code):
                    d += (code[e] in '([{') - (code[e] in ')]}')
                    if d < 0 or (code[e] == ';' and d == 0):
                        break
                    e += 1
        if e > 0:
            spans.append((m.group(1) or m.group(2), m.start(), e + 1))
    found = []
    for name, a, b in spans:
        own, own_code = list(plain[a:b]), list(code[a:b])
        for _, a2, b2 in spans:
            if (a2, b2) != (a, b) and a <= a2 and b2 <= b:
                for k in range(a2 - a, b2 - a):
                    own[k] = own_code[k] = ' ' if own[k] not in '\r\n' else own[k]
        own, own_code = ''.join(own), ''.join(own_code)
        if COMPANY_SITE_PATH.search(own) and re.search(r'\.put\s*\(|\.batch\s*\(|\bwrites\s*:', own_code) and re.search(r'\bsite\b|\.\.\.\s*[\w.]*airline\b', own_code) and not re.search(r'company-site|companySite', own):
            found.append(name)
    return found


@case('K2804', 'The field `site` of a company is written by NO generic batch: every function of the screens that puts `site` into airline[/<code>]/settings.json goes through the verb of the launcher (POST /__setup/company-site), but those of the MIGRATION LIST (the website module, the airline wizard, the import of a configuration), which the launcher refuses until they migrate; a new writer outside the list, and an entry that has migrated, both turn the case red',
      'K', static=True, tags=('launcher',),
      rule='decision J of 23 Dec 2026 and the guard of the launcher (company_site.site_moved: the generic batch refuses, whole, a change of `site`, 400 `invalid` + `path`): « confirmé = écrit » holds only if no screen can produce such a batch. The case reads the SOURCES of every writer of the company file; red first with the three writers that have not migrated, green once the list is empty')
def k2804(c):
    fx = {
        'writer': "async function save(s) { const f = await s.ctx.data.get(SETTINGS); await s.ctx.data.put(SETTINGS, { ...f, site: s.site }); }",
        'spread': "async function save2(s) { await d.put('airline/settings.json', { ...f, ...airline, by }); }",
        'template': "async function go(v, site) { const todo = [['settings', `airline/${v.code}/settings.json`, { name: v.name, site }]]; for (const [p, path, body] of todo) await ad.put(path, body); }",
        'migrated': "async function save(s) { await fetch('/__setup/company-site', { method: 'POST', body: JSON.stringify({ site: s.site, author }) }); await s.ctx.data.put(SETTINGS, { ...f, name }); }",
        'migrated by name': "async function save(s) { await companySite(s.site); await s.ctx.data.put(SETTINGS, { ...f, site: s.site }); }",
        'no site': "async function kind(s) { await ad.put(SETTINGS, { ...f, kind: 'x' }); }",
        'other file': "async function dev(s) { await own.put('device/settings.json', { site: 1 }); }",
        'comment only': "// airline/settings.json put( site )\nasync function read(s) { return s.ctx.data.get(SETTINGS); }",
        'string only': "async function say(s) { const t = 'put( site ) airline/settings.json'; return t; }",
        'nested': "async function outer(s) { const inner = async () => { await ad.put(SETTINGS, { site }); }; return inner; }",
    }
    seen = {k: _site_writers(v) for k, v in fx.items()}
    c.eq(seen, {'writer': ['save'], 'spread': ['save2'], 'template': ['go'], 'migrated': [], 'migrated by name': [], 'no site': [], 'other file': [], 'comment only': [], 'string only': [], 'nested': ['inner']},
         'the reading finds a put of `site` into the file of a company (by a constant, a path, a template, a spread of the airline object), and passes the function that calls the verb, a write with no `site`, another file, a comment, a string; a nested function is judged on its own', what='fixtures')
    names = ['frame/settings/*.js', 'modules/website/*.js', 'frame/lib/*.js', 'frame/store/*.js']
    files = sorted({p for g in names for p in ROOT.glob(g)})
    c.ok(len(files) > 20 and ROOT / 'frame' / 'settings' / 'access.js' in files and ROOT / 'modules' / 'website' / 'module.js' in files, [p.name for p in files][:6], 'the writers are read where they are: the screens of the settings, the website module, the library and the store of the frame')
    found = {f'{p.relative_to(ROOT).as_posix()}:{n}' for p in files for n in _site_writers(p.read_text(encoding='utf-8', errors='replace'))}
    page = ROOT / 'apps' / 'settings' / 'premier_lancement.html'
    for block in re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', page.read_text(encoding='utf-8'), re.S):
        found |= {f'apps/settings/premier_lancement.html:{n}' for n in _site_writers(block)}
    c.eq(sorted(found - set(COMPANY_SITE_MIGRATION)), [], 'no NEW writer of `site` through the generic path: a screen writes the field by POST /__setup/company-site (author = the trigram) and by nothing else', what='new writers')
    c.eq(sorted(set(COMPANY_SITE_MIGRATION) - found), [], 'every entry of the migration list is still a writer (one that has migrated leaves the list: the list only shrinks)', what='stale entries')


_LAUNCHER_WHAT = {'base', 'nat', 'eaip', 'procedures', 'charts', 'aircraft', 'weather', 'bookings', 'ead', 'pypi', 'rad', 'sectors', 'ground'}      # the closed list of the reasons, said here so that a code added to the code is a decision (and a line of words)
_LAUNCHER_BOUNDS = {None, 'every-6h', 'per-cycle', 'per-terrain-retry'}
_LAUNCHER_WHEN = ('auto', 'need', 'page-open', 'gesture')      # what STARTS the read, said by the code: the keeper alone (auto), a need (need), the opening of a screen (page-open), the pilot (gesture)


def _launcher_tables(c):
    """The closed tables that the LAUNCHER reads by itself (never the relay of the pages, `launch.NET_HOSTS`, which `sites_view` already says in `relay`): { name: the live table }."""
    sys.path.insert(0, str(c.root / 'tools'))
    N = importlib.import_module('net_hosts')
    S = importlib.import_module('aip.sources')
    return {'base': {h for s, hs in N.BASE_SOURCES.items() if s != 'nat' for h in hs}, 'nat': set(N.BASE_SOURCES['nat']), 'eaip': set(N.publishers()), 'aircraft': set(N.AIRCRAFT_DB), 'weather': set(N.WORLD_WEATHER), 'bookings': set(N.VATSIM_BOOKINGS),
            'ead': set(N.EAD_ACCOUNT), 'pypi': set(N.PYTHON_LIBS), 'rad': set(N.RAD_HOST), 'ground': set(N.GROUND_FETCH), 'charts': set(importlib.import_module('chart_cache').HOSTS), 'procedures': set(importlib.import_module('proc_sia').SIA_HOSTS),
            'sectors': set(importlib.import_module('vatspy').HOSTS)}, S


@case('K2832', 'The view of the sites of the launcher (`GET /__setup/sites`, `launch.sites_view`) gains a group `launcher`: what the LAUNCHER reads by itself, DERIVED from the closed tables (net_hosts, aip.sources, chart_cache, proc_sia, vatspy), one row { host, what, when, bound, page, steps } per host and reason; '
      '`what` is a code of a closed list, `when` is `auto`, `need`, `page-open` or `gesture` (taken from the code that starts the read: the class of every key of regen_policy.AUTO_OK, the keeper of the world weather), `bound` a code of a closed list that an `auto` and a `need` read always has (never a sentence), `page` a screen of the jobs of the launcher or None; '
      'a host ADDED to a table appears without touching the view; a key added to AUTO_OK without its class is red', 'K',
      static=True, tags=('launcher', 'security'),
      rule='the ergonomist, 23 Dec 2026 (backlog « Sites que la suite peut contacter »): the screen must say what the launcher contacts BY ITSELF, from the tables, never from a list copied by hand; the words belong to the screen')
def k2832(c):
    from unittest import mock
    import shutil
    pins, td = [], ''
    off = os.environ.pop('SOG_NO_WEATHER_AUTO', None)      # the runner may stop the keeper of the weather: the view says what the code does, so the case reads it with the keeper allowed, then stopped
    try:
        tables, _ = _launcher_tables(c)
        L = importlib.import_module('launch')
        td = tempfile.mkdtemp(prefix='k2832_')      # the view reads the user's sites file and the airline setting of the data folder: a throwaway root, so that the result never depends on the station that plays the case
        pins.extend([mock.patch.object(L, 'DATA', os.path.join(td, 'data')), mock.patch.object(L, 'SITES_FILE', os.path.join(td, 'sites.json'))])
        for pin in pins:
            pin.start()
        v = L.sites_view()
        c.ok({'fixed', 'config', 'user', 'modules', 'pages', 'pageNames', 'relay'} <= set(v), sorted(v), 'the groups of the view that already existed are still there', what='old groups')
        rows = v.get('launcher')
        c.ok(isinstance(rows, list) and rows, str(rows)[:200], 'the view has a group `launcher`: a list of rows', what='group')
        rows = rows if isinstance(rows, list) else []
        c.ok(all(isinstance(r, dict) and set(r) == {'host', 'what', 'when', 'bound', 'page', 'steps'} for r in rows), str(rows[:2]), 'every row is exactly { host, what, when, bound, page, steps }', what='shape')
        code = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
        c.ok(all(isinstance(r.get('what'), str) and code.fullmatch(r['what']) and r['when'] in _LAUNCHER_WHEN and (r['bound'] is None or code.fullmatch(str(r['bound']))) for r in rows), str(rows[:2]),
             'no free sentence: `what` and `bound` are short codes, `when` is one of the four words of the list', what='codes')
        c.ok(all(r.get('what') in _LAUNCHER_WHAT for r in rows) and all(r.get('bound') in _LAUNCHER_BOUNDS for r in rows), sorted({str(r.get('what')) for r in rows} | {str(r.get('bound')) for r in rows}),
             'every `what` and every `bound` is in its closed list', what='closed lists')
        c.eq([r['host'] for r in rows if r['when'] in ('auto', 'need') and r['bound'] is None and (r['what'], r['when']) != ('nat', 'need')], [], 'a read that starts without a gesture (`auto`) or by a need (`need`) always says its bound, the NAT of a flight excepted: its bound (one reading an hour, the age rule) is kept by the page, in aerodb.js, not by the launcher: K2943 reads the constant', what='auto and need have a bound')
        screens = importlib.import_module('jobs_view').SCREEN
        c.eq([r['host'] for r in rows if (r['when'] == 'page-open') != (isinstance(r['page'], list) and bool(r['page'])) or (r['page'] is not None and not (isinstance(r['page'], list) and set(r['page']) <= set(screens)))], [], '`page` is None, except on a `page-open` row where it is the list, never empty, of the screens (codes of jobs_view.SCREEN) that open the read', what='page')
        c.eq([r['host'] for r in rows if r['when'] == 'gesture' and r['bound'] is not None], [], 'a read at a gesture has no bound (None)', what='gesture no bound')
        c.eq(len({(r['host'], r['what'], r['when']) for r in rows}), len(rows), 'one row per host, reason and class (the nat says two: a screen and a flight)', what='unique')
        by = {(r['host'], r['what']): r for r in rows}
        for what, hosts in tables.items():
            if what == 'eaip':
                hosts = hosts - tables['base']      # a publisher that is also a source of the base is said once, as `base`
            c.eq(sorted(h for h in hosts if (h, what) not in by), [], f'every host of the closed table of « {what} » is in the view with that reason', what=f'table {what}')
        c.ok(all(h in set().union(*tables.values()) for h, _ in by), sorted(h for h, _ in by if h not in set().union(*tables.values())), 'the view names no host that is in none of the tables', what='no extra host')
        N = importlib.import_module('net_hosts')
        P = importlib.import_module('regen_policy')
        W = importlib.import_module('weather_keep')
        rad = by.get(('www.nm.eurocontrol.int', 'rad'), {})
        c.eq((rad.get('when'), rad.get('bound')), ('gesture', None), 'the RAD (RAD_HOST) is read at the request of the pilot while the take without a gesture is switched off (regen.rad.AUTO_TAKE is False): K2841 says the class from the constant', what='rad')
        c.ok(('route', 'rad-take') in P.AUTO_OK and list(N.RAD_HOST) == ['www.nm.eurocontrol.int'], 'AUTO_OK', 'and the code agrees: route/rad-take is in AUTO_OK')
        nm = by.get(('nomads.ncep.noaa.gov', 'weather'), {})
        c.eq((nm.get('when'), nm.get('bound'), W.RUN), ('auto', 'every-6h', 21600), 'the world weather (NOAA) is read by the launcher by itself, one run every six hours (weather_keep.RUN)', what='weather')
        nat = {r['when']: (r['bound'], r['page']) for r in rows if (r['host'], r['what']) == ('nms.aim.faa.gov', 'nat')}
        c.eq(nat, {'page-open': (None, ['maps']), 'need': (None, None)}, 'the NAT tracks (the zone `nat`, said `nat`, not a country) have TWO rows: taken without a gesture when the Map opens (AUTO_NAT, class `page-open`, the screens of PAGE_OF) and taken when a flight that crosses the Atlantic needs them (class `need`, NEED_CALLERS); the launcher keeps no limit of its own on either (the age rule is the page\'s): no bound', what='nat')
        c.eq(sorted(r['host'] for r in rows if r['what'] == 'base' and r['when'] != 'gesture'), [], 'no country is read without a gesture: every row of the base is `gesture`', what='no country by itself')
        sia = {r['what']: (r['when'], r['bound']) for r in rows if r['host'] == 'www.sia.aviation-civile.gouv.fr'}
        c.eq(sia, {'base': ('gesture', None), 'procedures': ('need', 'per-cycle'), 'charts': ('gesture', None)}, 'the SIA host: the base at a gesture, the procedures of a field when a need asks (proc/eaip-fetch: a field, once per cycle), the charts at the click on the title of a chart (case K2943)', what='sia')
        gnd = by.get(('overpass-api.de', 'ground'), {})
        G = importlib.import_module('regen.ground')
        c.eq((gnd.get('when'), gnd.get('bound'), gnd.get('steps')), ('need', 'per-terrain-retry', [list(s) for s in G.RETRY_STEPS]), 'the ground layer (Overpass, net_hosts.GROUND_FETCH) is read when a field needs it (ground/fetch is in AUTO_OK, class `need`), once per cycle for a field, the wait after its failures being the steps of `regen.ground.RETRY_STEPS`, read from the code and not copied', what='ground')
        c.eq(sorted(r['host'] for r in rows if r.get('steps') is not None), ['overpass-api.de'], 'only a row of the bound `per-terrain-retry` carries steps', what='steps only there')
        c.eq({w: by[h, w]['when'] for h, w in (('pypi.org', 'pypi'), ('www.ead.eurocontrol.int', 'ead'), ('raw.githubusercontent.com', 'sectors'), ('doc8643.icao.int', 'aircraft'), ('atc-bookings.vatsim.net', 'bookings'))},
             dict.fromkeys(('pypi', 'ead', 'sectors', 'aircraft', 'bookings'), 'gesture'), 'the libraries, the EAD, the sectors, the aircraft types and the ATC bookings (the button « Fetch VATSIM », case K2943) are read at a gesture only', what='gestures')
        # every key of AUTO_OK is CLASSED (a verb added to AUTO_OK without its class is red), and the verbs that are classed `None` contact no host
        LS = importlib.import_module('launcher_sites')
        c.eq((sorted(set(P.AUTO_OK) - set(LS.AUTO_KIND)), sorted(set(LS.AUTO_KIND) - set(P.AUTO_OK))), ([], []), 'every key of regen_policy.AUTO_OK is classed in launcher_sites.AUTO_KIND, and no class stays for a key that left it', what='AUTO_OK classed')
        c.eq(sorted(k for k, v in LS.AUTO_KIND.items() if v not in ('need', 'page-open', None)), [], 'a class is `need`, `page-open` or None (a verb that contacts no host of the tables)', what='classes')
        c.eq(sorted(k for k, v in LS.AUTO_KIND.items() if v is None), [('base', 'charts-build'), ('vfr', 'build')], 'the two verbs of AUTO_OK that open no connection are the ones classed None (they read the charts already on the disk)', what='no host')
        unclassed = lambda ok: sorted(set(ok) - set(LS.AUTO_KIND))
        c.eq((unclassed(P.AUTO_OK), unclassed(set(P.AUTO_OK) | {('zz', 'new')})), ([], [('zz', 'new')]), 'RED: a key added to AUTO_OK without its class is found by the same comparison (it would fail the case above)', what='red, key unclassed')
        kept = LS.AUTO_KIND.pop(('route', 'rad-take'))
        try:
            with mock.patch.object(importlib.import_module('regen.rad'), 'AUTO_TAKE', True):      # the row only leaves `gesture` when the take without a gesture is switched on (K2841)
                got_rad = {r['host']: r['when'] for r in LS.rows(env={}) if r['what'] == 'rad'}
            c.eq(got_rad, {'www.nm.eurocontrol.int': 'auto'}, 'a key of AUTO_OK that has no class is said `auto`, the most open word, until it is classed', what='unclassed says auto')
        finally:
            LS.AUTO_KIND[('route', 'rad-take')] = kept
        # the bound of the ground layer, proved on the real function: a field held for the cycle is not asked again; a failure is
        G = importlib.import_module('regen.ground')
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            cur = importlib.import_module('aero_cycles').airac_start()
            os.makedirs(os.path.join(td, 'proc', 'ground'))
            with open(os.path.join(td, 'proc', 'ground', 'LFPO.json'), 'w', encoding='utf-8') as f:
                json.dump({'icao': 'LFPO', 'cycle': cur, 'items': [{'id': 1}]}, f)
            os.makedirs(os.path.join(td, 'local'))
            with open(os.path.join(td, 'local', 'ground_state.json'), 'w', encoding='utf-8') as f:
                json.dump({'schema': 1, 'aerodromes': {'LFPG': {'at': cur + 'T00:00:00Z', 'ok': False, 'reason': 'failed', 'message': 'x'}}}, f)
            c.eq((G._held(td, 'LFPO'), G._held(td, 'LFPG'), G._held(td, 'LFBO')), (('file', cur), None, None), 'ground bound: a field whose file is of the cycle is held (not asked again), a failure is never held (asked again), a field with nothing is asked', what='ground bound')
        # a host ADDED to a table appears (the live tables are read, never a copy): in the base, the world weather, the libraries, the chart cache
        S = importlib.import_module('chart_cache')
        saved = [(N.BASE_SOURCES, dict(N.BASE_SOURCES)), (N.WORLD_WEATHER, dict(N.WORLD_WEATHER)), (N.PYTHON_LIBS, dict(N.PYTHON_LIBS)), (S.HOSTS, dict(S.HOSTS))]
        try:
            N.BASE_SOURCES['zz'] = ('base.added.example',)
            N.WORLD_WEATHER['weather.added.example'] = 'Météo'
            N.PYTHON_LIBS['libs.added.example'] = 'Bibliothèques Python'
            S.HOSTS['charts.added.example'] = S.HOSTS['www.aurora.nats.co.uk']
            grown = {(r['host'], r['what']): r for r in L.sites_view()['launcher']}
        finally:
            for t, old in saved:
                t.clear()
                t.update(old)
        c.eq(sorted(k for k in grown if k not in by), [('base.added.example', 'base'), ('charts.added.example', 'charts'), ('libs.added.example', 'pypi'), ('weather.added.example', 'weather')],
             'a host added to a table appears in the view, with the reason of its table', what='added hosts')
        c.eq(grown[('weather.added.example', 'weather')]['when'], 'auto', 'and it takes the `when` and the bound of its table', what='added weather')
        c.eq([r['host'] for r in L.sites_view()['launcher'] if 'added.example' in r['host']], [], 'the tables are put back: nothing of the test stays', what='restored')
        os.environ['SOG_NO_WEATHER_AUTO'] = '1'
        stopped = {(r['host'], r['what']): r for r in L.sites_view()['launcher']}
        c.eq((stopped['nomads.ncep.noaa.gov', 'weather']['when'], stopped['nomads.ncep.noaa.gov', 'weather']['bound']), ('gesture', None), 'with the keeper stopped (SOG_NO_WEATHER_AUTO=1) the world weather is a read at a gesture: the view says what the code does', what='keeper stopped')
    finally:
        for pin in reversed(pins):
            pin.stop()
        if td:
            shutil.rmtree(td, ignore_errors=True)
        os.environ.pop('SOG_NO_WEATHER_AUTO', None)
        if off is not None:
            os.environ['SOG_NO_WEATHER_AUTO'] = off


@case('K2833', 'The block of the help « Sites que la suite peut contacter » is GENERATED (tools/help_sites.py, a pure function `sites_block(lang)`) from the same view as the launcher: one line per row of the view, in the four languages, the words in ONE table of the generator, no host missing; '
      'the manual of the administrator in fr, en, de, es carries that block (between its two markers) equal to the generated one, under the heading of its language, and no manual says « Hôtes que la page peut contacter » any more', 'K', static=True, tags=('launcher',),
      rule='the ergonomist, 23 Dec 2026: the section is renamed in the four languages and its content is generated from the closed tables, never written by hand; the words x4 live in the generator, not in the launcher')
def k2833(c):
    sys.path.insert(0, str(c.root / 'tools'))
    H = importlib.import_module('help_sites')
    LS = importlib.import_module('launcher_sites')
    N = importlib.import_module('net_hosts')
    heads = {'fr': 'Sites que la suite peut contacter', 'en': 'Sites the suite can contact', 'de': 'Websites, die die Suite kontaktieren kann', 'es': 'Sitios que la suite puede contactar'}
    c.eq({lang: H.heading(lang) for lang in heads}, heads, 'the heading of the section, in the four languages (the words of the ergonomist)', what='headings')
    rows = LS.rows(env={})
    c.ok(len(rows) >= 20, len(rows), 'the rows are those of the real tables (a few dozens of sites)', what='rows')
    blocks = {lang: H.sites_block(lang) for lang in heads}
    for lang, text in blocks.items():
        lines = [x for x in text.split('\n') if x.strip().startswith('- `')]
        c.eq(len(lines), len(rows), f'{lang}: one line per row of the view', what=f'lines {lang}')
        c.eq(sorted(h for h in {r['host'] for r in rows} if f'`{h}`' not in text), [], f'{lang}: no host of the view is missing', what=f'hosts {lang}')
        c.ok(not re.search(r'\b(page-open|per-cycle|per-terrain-retry|every-6h|once-per-need)\b', text) and '{pages}' not in text, text[:200], f'{lang}: no code of the view leaks into the text (the words are in the table of the generator)', what=f'no code {lang}')
    c.eq(len({blocks[lang] for lang in heads}), 4, 'the four blocks are four different texts (each language has its own words)', what='four texts')
    for code in sorted(_LAUNCHER_WHAT | set(_LAUNCHER_WHEN) | {'every-6h', 'per-cycle', 'per-terrain-retry'}):
        c.ok(all(H.WORDS[lang].get(code) for lang in heads), code, f'the word of « {code} » exists in the four languages', what=f'word {code}')
    saved = dict(N.WORLD_WEATHER)
    try:
        N.WORLD_WEATHER['weather.added.example'] = 'Météo'
        grown = H.sites_block('en')
    finally:
        N.WORLD_WEATHER.clear()
        N.WORLD_WEATHER.update(saved)
    c.ok('`weather.added.example`' in grown, grown[:200], 'a host added to a table appears in the generated block without touching the generator', what='added')
    manuals = {'fr': 'docs/MANUEL_ADMINISTRATEUR.md', 'en': 'docs/en/MANUEL_ADMINISTRATEUR.md', 'de': 'docs/de/MANUEL_ADMINISTRATEUR.md', 'es': 'docs/es/MANUEL_ADMINISTRATEUR.md'}
    for lang, rel in manuals.items():
        text = (c.root / rel).read_text(encoding='utf-8').replace('\r\n', '\n')
        m = re.search(re.escape(H.BEGIN) + r'\n(.*?)\n' + re.escape(H.END), text, re.S)
        c.ok(m is not None, rel, f'{lang}: the manual of the administrator carries the generated block between its two markers', what=f'markers {lang}')
        c.eq(m.group(1) if m else None, blocks[lang].strip('\n'), f'{lang}: the block of the manual is the generated one (python tools/help_sites.py --write writes it)', what=f'equal {lang}')
        c.ok(f'**{heads[lang]}**' in text, rel, f'{lang}: the bullet that holds the block is named « {heads[lang]} »', what=f'bullet {lang}')
    left = [p.relative_to(c.root).as_posix() for p in sorted((c.root / 'docs').rglob('MANUEL_*.md')) + sorted((c.root / 'docs').rglob('TUTORIAL*.md')) if 'Hôtes que la page peut contacter' in p.read_text(encoding='utf-8')
            or 'Hosts the page may contact' in p.read_text(encoding='utf-8')]
    c.eq(left, [], 'no manual or tutorial of docs/ says « Hôtes que la page peut contacter » (nor its translations) any more', what='old name')
    # the four ways to say what starts a read, in the four languages, in the block of every manual of the administrator; the first two words of the first version are gone from the section
    shown = {'fr': ('sans geste', 'quand un vol en a besoin', 'à l’ouverture de la Carte', 'à votre demande'), 'en': ('automatically', 'when a flight needs it', 'when the Map opens', 'at your request'),
             'de': ('automatisch', 'wenn ein Flug es braucht', 'beim Öffnen von Karte', 'auf Ihre Anfrage'), 'es': ('automáticamente', 'cuando un vuelo lo necesita', 'al abrir el Mapa', 'a petición suya')}
    old = {'fr': ('de lui-même', 'quand vous le demandez'), 'en': ('by itself', 'when you ask'), 'de': ('von selbst', 'auf Ihre Anforderung'), 'es': ('por sí mismo', 'cuando usted lo pide')}
    for lang, rel in manuals.items():
        text = (c.root / rel).read_text(encoding='utf-8').replace('\r\n', '\n')
        sec = text[text.index(f'**{heads[lang]}**'):text.index(H.END)]
        c.eq([w for w in shown[lang] if w not in sec], [], f'{lang}: the section says the four starts of a read (the words of the ergonomist, those of the jobs of the launcher for « at your request »)', what=f'four starts {lang}')
        c.eq([w for w in old[lang] if w in sec], [], f'{lang}: the section keeps none of the two old words', what=f'old words {lang}')
    wjobs = (c.root / 'frame' / 'lib' / 'jobs_view.js').read_text(encoding='utf-8')
    c.ok(all(H.WORDS[lang]['gesture'] in wjobs for lang in heads), [H.WORDS[lang]['gesture'] for lang in heads], 'the word of `gesture` is, in the four languages (German included: « auf Ihre Anfrage », the relay\'s decision), the one of `update-data` in frame/lib/jobs_view.js', what='gesture words = jobs_view')
    c.eq(H.pages_word('fr', ['maps', 'fuel']), 'la Carte ou de Carburant', 'the screens are joined in the language of the sentence (« à l’ouverture de la Carte ou de Carburant »)', what='join')
    named = {code for codes in LS.PAGE_OF.values() for code in codes}
    c.eq(sorted((lang, code) for lang in heads for code in named if code not in H.PAGES[lang]), [], 'every screen that a row names has its name in the four languages', what='screen names')
    try:
        H.pages_word('fr', [])
        refused = False
    except ValueError:
        refused = True
    c.ok(refused, 'ValueError', 'a `page-open` row that names no screen makes the generator refuse (no vague word)', what='refuses')
    # the bound of the ground layer is said from `regen.ground.RETRY_STEPS` (never copied): the sentence in four languages, then a change of the constant in memory changes the words, and a wait that cannot be said is refused
    G = importlib.import_module('regen.ground')
    gnd = next(r for r in rows if r['what'] == 'ground')
    said = {'fr': 'pas de nouvel essai avant 10 min ; avant 1 h après 3 échecs ; avant 6 h après 6 échecs', 'en': 'no new attempt before 10 min; before 1 h after 3 failures; before 6 h after 6 failures',
            'de': 'kein neuer Versuch vor 10 min; vor 1 h nach 3 Fehlschlägen; vor 6 h nach 6 Fehlschlägen', 'es': 'ningún nuevo intento antes de 10 min; antes de 1 h tras 3 fallos; antes de 6 h tras 6 fallos'}
    c.eq({lang: H.steps_word(lang, gnd['steps']) for lang in heads}, said, 'the steps of the wait after a failure, in the four languages (10 min, then 1 h after 3 failures, then 6 h after 6), made from the steps of the view', what='steps sentence')
    c.eq([said[lang] in blocks[lang] for lang in heads], [True] * 4, 'and the sentence is in the block of every language', what='steps in block')
    saved_steps = G.RETRY_STEPS
    try:
        G.RETRY_STEPS = ((1, 1800), (2, 7200), (5, 43200))
        changed = {lang: H.sites_block(lang) for lang in heads}
    finally:
        G.RETRY_STEPS = saved_steps
    c.eq([(all(w in changed[lang] for w in ('30 min', '2 h', '12 h')) and said[lang] not in changed[lang]) for lang in heads], [True] * 4,
         'RED if the words were copied: RETRY_STEPS changed in memory changes the words of the four blocks (30 min, 2 h, 12 h)', what='steps follow the constant')
    c.eq(H.sites_block('fr') == blocks['fr'], True, 'and the constant put back gives the same block', what='steps restored')
    refusals = []
    for bad in ([[1, 601]], [[1, 0]], [[2, 600]], [[1, 600], [1, 3600]], [[1, 3600], [3, 600]], []):
        try:
            H.steps_word('fr', bad)
        except ValueError:
            refusals.append(True)
        else:
            refusals.append(False)
    c.eq(refusals, [True] * 6, 'a wait that is not whole minutes or hours, a first step that is not one failure, steps that do not grow, or none at all: the generator refuses (red, never a vague word)', what='steps refused')
    c.eq([H.duration(s) for s in (60, 600, 3600, 21600, 90000)], ['1 min', '10 min', '1 h', '6 h', '25 h'], 'a duration is said from the seconds: minutes below the hour, whole hours otherwise', what='duration')


@case('K2834', 'The view of the sites of the launcher agrees with the guardian of the hosts (I123 of Essais): every host of the tables that I123 reads as the launcher\'s own (BASE_SOURCES, AIRCRAFT_DB, aip.sources.HOSTS, chart_cache.HOSTS, proc_sia.SIA_HOSTS, vatspy.HOSTS, WORLD_WEATHER, VATSIM_BOOKINGS, EAD_ACCOUNT, PYTHON_LIBS, RAD_HOST) is in the view, '
      'and every host of the view is a host I123 knows; the hosts of `USAGE` (its table of words) are in the view or in the relay of the pages (`launch.NET_HOSTS`), none is left over', 'K', static=True, tags=('launcher',),
      rule='the ergonomist, 23 Dec 2026: the new view must not contradict I123 (« every host written in tools/ is in a closed table »): the two read the same tables, the view only adds the reason')
def k2834(c):
    tables, S = _launcher_tables(c)
    L = importlib.import_module('launch')
    N = importlib.import_module('net_hosts')
    from unittest import mock
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, mock.patch.object(L, 'DATA', os.path.join(td, 'data')), mock.patch.object(L, 'SITES_FILE', os.path.join(td, 'sites.json')):      # a throwaway root: the view reads the sites file and the airline setting, the result never depends on the station
        view = {r['host'] for r in L.sites_view().get('launcher', [])}
    own = set().union(*tables.values())
    c.eq(sorted(own - view), [], 'every host of the launcher\'s own tables (the ones I123 reads) is in the view', what='tables in view')
    i123 = set(N.USAGE) | set(S.HOSTS) | set(L.NET_HOSTS) | {h for hs in N.BASE_SOURCES.values() for h in hs} | set(N.AIRCRAFT_DB) | set(importlib.import_module('chart_cache').HOSTS) \
        | set(importlib.import_module('proc_sia').SIA_HOSTS) | set(importlib.import_module('vatspy').HOSTS)
    c.eq(sorted(view - i123), [], 'every host of the view is a host that I123 knows (a table that it reads)', what='view in I123')
    c.eq(sorted(set(N.USAGE) - view - set(L.NET_HOSTS)), [], 'every host of USAGE is in the view or in the relay of the pages: none is said by the words and absent from both', what='usage covered')
    c.eq(sorted(set(L.NET_HOSTS) & view - own), [], 'the relay of the pages (launch.NET_HOSTS) is not duplicated into the launcher\'s group unless a table of the launcher reads the same host', what='relay not copied')


# K2943: who OPENS each read that the view of the sites says, read in the TEXT of the pages (frame/, modules/, apps/, shared/; the tests, the archives, the help bundle out). The view says `page-open` for the refresh of the
# zone nat and names its screens (launcher_sites.PAGE_OF); it says `gesture` for the ATC bookings (a button) and for the charts (a click): this case reads the pages and fails on a caller that the table does not name, on a screen that the
# table names and that no longer calls, and on a read that the view says `gesture` and that a page starts by itself. LIMIT, said here: a text scan (comment lines out), not an execution; the screens are the modules (`modules/<name>/`) whose name is a screen of `jobs_view.SCREEN`.
def _k2941_js(root):
    out = {}
    for d in ('frame', 'modules', 'apps', 'shared'):
        for p in sorted((root / d).rglob('*.js')):
            rel = p.relative_to(root).as_posix()
            if not any(s in '/' + rel for s in ('/test/', '/_archives/', '/node_modules/', 'docs_bundle')):
                out[rel] = p.read_text(encoding='utf-8', errors='replace')
    return out


def _k2941_scan(files):
    """What the pages do, from their text: { natCallers: { file: [lines] }, natSenders: [files], autoBad: [file:line], netCalls: { file: context }, bookingsRoute: [files], chartPrepare: [files], openChart: [files] }."""
    got = {'natCallers': {}, 'natSenders': [], 'autoBad': [], 'netCalls': {}, 'bookingsRoute': [], 'chartPrepare': [], 'openChart': []}
    for rel, text in sorted(files.items()):
        lines = text.split('\n')
        for n, ln in enumerate(lines, 1):
            if ln.lstrip().startswith(('//', '/*', '*')):
                continue
            if re.search(r'natEnsure\??\.?\(', ln) and not re.search(r'async\s+natEnsure', ln):
                got['natCallers'].setdefault(rel, []).append(n)
            if re.search(r'autoImport\(', ln) and not re.search(r'function\s+autoImport', ln) and "'IVAO'" not in ' '.join(lines[n - 1:n + 2]):
                got['autoBad'].append(f'{rel}:{n}')
            if re.search(r'importNetwork\(', ln) and not re.search(r'function\s+importNetwork', ln) and "'IVAO'" not in ln and rel != 'shared/atc_sessions.js':      # the file itself calls it from autoImport, whose callers are checked above
                got['netCalls'].setdefault(rel, '\n'.join(lines[max(0, n - 12):n]))
            if 'vatsim-bookings' in ln:
                got['bookingsRoute'].append(rel)
            if 'chart-cache/prepare' in ln:
                got['chartPrepare'].append(rel)
            if re.search(r'openChart\(', ln):
                got['openChart'].append(rel)
        for m in re.finditer(r"verb:\s*'update'", text):
            near = text[m.start():m.start() + 600]
            if re.search(r'auto:\s*true', near) and "'nat'" in near:
                got['natSenders'].append(rel)
    return {k: (sorted(set(v)) if isinstance(v, list) else v) for k, v in got.items()}


def _k2941_screens(callers, screens):
    """(the screens that the callers belong to, the callers that belong to none): a caller `modules/<name>/...` belongs to the screen <name> when it is a screen of jobs_view.SCREEN; any other file is unmapped."""
    found, unmapped = set(), []
    for rel in callers:
        m = re.match(r'modules/([a-z]+)/', rel)
        if m and m.group(1) in screens:
            found.add(m.group(1))
        else:
            unmapped.append(rel)
    return sorted(found), sorted(unmapped)


@case('K2943', 'The pages open the reads that the view of the sites says: the refresh of the zone nat (`natEnsure`, the one sender of `base/update` with `auto: true`) is called by the screens that PAGE_OF names and by no other (a caller outside the table, or a screen of the table that no longer calls, is red); '
      'the ATC bookings of VATSIM are asked only by the button of the planning of the orders (the automatic import of the pages is IVAO\'s), and a chart is opened only by a click (`openTap`): the two are `gesture` in the view', 'K', static=True, tags=('launcher',),
      rule='the ergonomist, 23 Dec 2026: the screens of a `page-open` row are DERIVED from the code of the pages, and what the view says of the pages is checked against their text')
def k2941(c):
    sys.path.insert(0, str(c.root / 'tools'))
    LS = importlib.import_module('launcher_sites')
    screens = importlib.import_module('jobs_view').SCREEN
    files = _k2941_js(c.root)
    c.ok(len(files) > 300 and 'frame/aerodb/aerodb.js' in files and 'modules/maps/data.js' in files, len(files), 'the scan reads the pages (a few hundreds of files)', what='scan alive')
    got = _k2941_scan(files)
    found, unmapped = _k2941_screens(got['natCallers'], screens)
    c.eq(got['natSenders'], ['frame/aerodb/aerodb.js'], 'the only page file that sends `base/update` for the zone nat with `auto: true` is the one of AeroDB (natEnsure)', what='nat sender')
    fuel = files['modules/fuel/module.js']      # Fuel no longer reads the nat when it opens (the ergonomist, 29 Dec 2026): its only call is the button « Read the NAT tracks » (natRead, which the click handler and its own retry call)
    calls = [ln for ln in fuel.split('\n') if 'natRead(' in ln and not ln.lstrip().startswith(('//', '/*', '*')) and 'async function natRead' not in ln]
    c.ok(calls and all('data-do="natre' in ln or 'RF.waitFree(' in ln for ln in calls), calls, 'every call of natRead in Fuel is the handler of a click (`natread`, `natreread`) or the wait of that same gesture: Fuel starts nothing when it opens, the call is a gesture', what='fuel gesture')
    c.eq(([x for x in found if x != 'fuel'], unmapped), (sorted(LS.PAGE_OF[('base', 'update')]), sorted(LS.NEED_CALLERS)), 'the screens that call natEnsure when they open are exactly the ones of PAGE_OF (maps), and the only caller that is no screen is the one that LS.NEED_CALLERS names (the need of a flight, frame/aerodb/base_absent.js)', what='nat callers = PAGE_OF')
    c.eq(sorted(got['natCallers']), ['frame/aerodb/base_absent.js', 'modules/fuel/module.js', 'modules/maps/data.js'], 'the callers are the base of the frame (the need of a flight), the Fuel module (the button « Read the NAT tracks », a gesture) and the data of the Map (once per mounting)', what='nat files')
    c.eq(got['autoBad'], [], 'every automatic import of the ATC sessions (`autoImport`) names IVAO: none starts the VATSIM bookings by itself', what='autoImport IVAO')
    c.eq(sorted(got['netCalls']), ['apps/cpco/odv_planning.js'], 'the one page that calls importNetwork with a network that it does not write is the planning of the orders, in the handler of the buttons', what='importNetwork callers')
    ctx = got['netCalls'].get('apps/cpco/odv_planning.js', '')
    c.ok('[data-atc-net]' in ctx and 'onclick' in ctx, ctx[-200:], 'and it is the click handler of `[data-atc-net]` (the buttons « Fetch VATSIM » / « Fetch IVAO »): a gesture', what='importNetwork click')
    c.eq((got['bookingsRoute'], got['chartPrepare'], got['openChart']), (['shared/atc_sessions.js'], ['frame/aerodb/chart_open.js'], ['modules/maps/flight_charts.js']), 'the route of the VATSIM bookings is named by shared/atc_sessions.js alone, the opening of a chart by chart_open.js alone, called by flight_charts.js alone', what='single doors')
    fl = files['modules/maps/flight_charts.js']
    tap = fl[fl.index('export function openTap(e'):]
    c.ok("e.target.closest('.mp-fl-open')" in tap[:400] and tap.index('openChart(') < tap.index('\n}\n'), 'openTap', 'and the call to openChart is inside `openTap(e, …)`, the handler of a click on the title of a chart: a gesture', what='openChart click')
    # RED, proved on sources written here: a caller that the table does not name, a library file that calls, a table that names a screen that does not call, a second sender, an automatic import of VATSIM
    fake = {'modules/report/x.js': 'const r = s.ctx.aerodb.natEnsure();\n', 'frame/lib/y.js': 'A.natEnsure?.()\n', 'apps/z.js': "SuiteAtc.autoImport(w, 'VATSIM');\n",
            'modules/data/n.js': "launcher.job('regen/job', { set: 'base', verb: 'update', auto: true, args: { zones: ['nat'] } });\n",
            'modules/fuel/comment.js': '// natEnsure() is not a call\n/* natEnsure() */\n'}
    red = _k2941_scan(fake)
    c.eq(_k2941_screens(red['natCallers'], screens), (['report'], ['frame/lib/y.js']), 'RED: a module of another screen that calls natEnsure is a screen that PAGE_OF does not name, and a file of the frame that calls is a caller that belongs to no screen (a comment is no call)', what='red, callers')
    c.eq((red['autoBad'], red['natSenders']), (['apps/z.js:1'], ['modules/data/n.js']), 'RED: an automatic import of VATSIM and a second sender of the refresh of nat are found', what='red, auto')
    c.ok(_k2941_screens({'modules/fuel/module.js': [1], 'modules/maps/data.js': [1]}, screens)[0] != sorted(set(LS.PAGE_OF[('base', 'update')]) | {'data'}), 'differs', 'RED: a table that names a screen that does not call (`data`) is not what the pages do', what='red, table')


@case('K2841', 'Sites the suite can contact: the line of the RAD (www.nm.eurocontrol.int) says the read starts by itself (`need`, « when a flight needs it ») ONLY when the take without a gesture is switched on (`regen.rad.AUTO_TAKE` is True) AND route/rad-take is in AUTO_OK; in every other case it says « at your request »: the class is DEDUCED from the constant and from the table, never written by hand; '
      'the case switches the constant inside the test and sees the row, the bound and the text of the manual change with it, in the four languages',
      'K', tags=('launcher',), static=True,
      rule='Sécurisation (23 Dec 2026, then 29 Dec 2026, K2841): « la ligne du RAD n\'y est classée « automatique » que si AUTO_TAKE est True ET (route, rad-take) est dans AUTO_OK ; sinon « à la demande » ; le cas bascule AUTO_TAKE dans le test et voit la ligne basculer avec lui » ; the ergonomist (23 Dec 2026): nothing is written by hand')
def k2841(c):
    import importlib
    import sys
    from unittest import mock
    sys.path.insert(0, str(c.root / 'tools'))
    LS = importlib.import_module('launcher_sites')
    H = importlib.import_module('help_sites')
    RAD = importlib.import_module('regen.rad')
    P = importlib.import_module('regen_policy')
    key = ('route', 'rad-take')
    host = 'www.nm.eurocontrol.int'

    def row():
        return [(r['when'], r['bound']) for r in LS.rows(env={}) if r['host'] == host and r['what'] == 'rad']

    def line(lang):
        return [x for x in H.sites_block(lang).split('\n') if f'`{host}`' in x]
    saying = {'fr': ('quand un vol en a besoin', 'à votre demande'), 'en': ('when a flight needs it', 'at your request'),
              'de': ('wenn ein Flug es braucht', 'auf Ihre Anfrage'), 'es': ('cuando un vuelo lo necesita', 'a petición suya')}
    seen = {'shipped': (RAD.AUTO_TAKE, key in P.AUTO_OK), 'off': row(), 'off text': {lang: [(w[0] in x, w[1] in x) for x in line(lang)] for lang, w in saying.items()}}
    with mock.patch.object(RAD, 'AUTO_TAKE', True):
        seen['on'] = row()
        seen['on text'] = {lang: [(w[0] in x, w[1] in x) for x in line(lang)] for lang, w in saying.items()}
        with mock.patch.object(P, 'AUTO_OK', {k for k in P.AUTO_OK if k != key}):
            seen['on, not in AUTO_OK'] = row()
    with mock.patch.object(RAD, 'AUTO_TAKE', 1):      # only the boolean True switches the row on
        seen['truthy but not True'] = row()
    want = {'shipped': (False, True), 'off': [('gesture', None)], 'off text': {lang: [(False, True)] for lang in saying},
            'on': [('need', 'per-cycle')], 'on text': {lang: [(True, False)] for lang in saying},
            'on, not in AUTO_OK': [('gesture', None)], 'truthy but not True': [('gesture', None)]}
    c.eq(seen, want, 'the row of the RAD follows the constant and the table: gesture while the take is off (as shipped), `need` with its bound when it is on and in AUTO_OK, gesture again without AUTO_OK or with a value that is not True; the generated text of the four languages follows', what='RAD row deduced')



@case('K2497', 'ALPHA 7 (the ergonomist, 23 Dec 2026, « info retirée : la remettre ailleurs »): the last failed read of the world forecast says a CLOSED reason, the HTTP status (a number) and the NOAA host (a constant of the suite) — never the output or the exception of the reader; the text goes to the console of the launcher; the screen has the words in four languages and draws the host only when it is in its closed table',
      'K', static=True, tags=('launcher',),
      rule='V3 relay, 23 Dec 2026 (the ergonomist): « le statut reste, la phrase sort, l\'adresse reste si son hôte est dans la table fermée » ; k2497 is the world read (weather/world)')
def k2497(c):
    import shutil
    sys.path.insert(0, str(ROOT / 'tools'))
    sys.path.insert(0, str(ROOT / 'tools' / 'regen'))
    W = importlib.import_module('regen.weather') if (ROOT / 'tools' / 'regen' / '__init__.py').exists() else importlib.import_module('weather')
    src = (ROOT / 'tools' / 'regen' / 'weather.py').read_text(encoding='utf-8')
    c.eq(re.findall(r"'message'", src), [], 'weather.py returns no `message` of the reader any more (the closed reason, the status and the host say it)', what='no message key')
    said_text = 'lecture impossible : HTTP Error 503: Service Unavailable C:\\Users\\pilot\\secret\\run.grib'
    seen_lines = []
    job = types.SimpleNamespace(detail=lambda line: seen_lines.append(line))
    r = W._failed(job, 'failed', said_text, 0.0, [1])
    c.eq((r['ok'], r['reason'], r.get('http'), r.get('host'), 'message' in r), (False, 'failed', 503, 'nomads.ncep.noaa.gov', False), 'a failed read: the reason, the status 503, the NOAA host, and no message', what='failed')
    c.eq(seen_lines, [said_text], 'the text of the reader goes to the console of the launcher, whole (the screen does not draw it)', what='console')
    r2 = W._failed(types.SimpleNamespace(detail=lambda line: None), 'no-run', 'nothing written', 0.0, [])
    c.eq((r2['reason'], r2.get('status'), r2.get('host'), r2.get('reached')), ('no-run', None, 'nomads.ncep.noaa.gov', False), 'no status without an HTTP code in the text; the read that reached no forecast time says it did not reach the NOAA', what='no status')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        os.makedirs(Path(td) / 'local')
        (Path(td) / 'local' / 'last_results.json').write_text(json.dumps({'weather/world': {'ended': 1760000000, 'ok': False, 'reason': 'failed', 'http': 503, 'host': 'nomads.ncep.noaa.gov', 'message': 'C:\\Users\\pilot\\secret'}}), encoding='utf-8')
        last = W._last(td)
    c.eq((last['reason'], last.get('http'), last.get('host'), 'message' in last), ('failed', 503, 'nomads.ncep.noaa.gov', False), 'the last result kept by the launcher is served without any `message` (an old entry that has one is not served)', what='last')
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    mod = (ROOT / 'modules' / 'data').as_uri()
    script = ("Promise.all([import(process.argv[2]+'/model_world.js'),import(process.argv[2]+'/texts.js')]).then(([M,T])=>{const o={};"
              "o.ok=M.worldLast({ended:1760000000,ok:false,reason:'failed',http:503,host:'nomads.ncep.noaa.gov',message:'C:/secret'});"
              "o.alien=M.worldLast({ended:1760000000,ok:false,reason:'failed',http:503,host:'evil.example',message:'x'});"
              "o.odd=M.worldLast({ended:1760000000,ok:false,reason:'failed',http:'503; drop',host:'nomads.ncep.noaa.gov'});o.big=M.worldLast({ended:1760000000,ok:false,reason:'failed',http:99999});"
              "const W=T.TX.world;o.rows=[W.lastCode,W.lastAddr];process.stdout.write(JSON.stringify(o));}).catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)})")
    with tempfile.TemporaryDirectory() as td:
        js = Path(td) / 'w.mjs'
        js.write_text(script, encoding='utf-8')
        out = subprocess.run([node, str(js), mod], capture_output=True, encoding='utf-8', timeout=60)
    c.ok(out.returncode == 0, out.stderr[:600], 'the model runs in node', what='node')
    got = json.loads(out.stdout)
    c.eq((got['ok'].get('http'), got['ok'].get('host'), 'message' in got['ok']), (503, 'nomads.ncep.noaa.gov', False), 'the screen model keeps the status and the host of the closed table, and no message', what='model')
    c.eq((got['alien'].get('host', ''), got['odd'].get('http'), got['big'].get('http')), ('', None, None), 'a host that is not in the closed table is dropped; a status that is not a number of three digits is dropped', what='model guards')
    c.ok(all(isinstance(r, list) and len(r) == 4 and all(isinstance(x, str) and x for x in r) for r in got['rows']), str(got['rows']), 'the status and the address have a sentence in each of the four languages')
    c.eq(re.findall(r'l\.message|\.message\b', (ROOT / 'modules' / 'data' / 'world.js').read_text(encoding='utf-8')), [], 'world.js draws no message', what='world.js')

@case('K2560', 'ALPHA 7 (BUGS, 23 Dec 2026): base_upload.receive — a write that fails or a file that cannot be read says a CONSTANT sentence under `disk` (507) or `type` (415), never the text of the exception (a path of the workstation, « Errno », the text of a reader); the detail goes to the console of the launcher, cleaned (the data folder is « data »)',
      'K', static=True, tags=('launcher',),
      rule='ALPHA 7 (the ergonomist, 22 Dec 2026): « aucune chaîne d\'exception vers un écran ni vers une réponse /__setup/ » ; audit de Sécurisation du 23 déc. 2026, n° 7 : tools/base_upload.py no(\'disk\'|\'type\', str(e)[:120])')
def k2560(c):
    import contextlib
    import io
    import zipfile
    sys.path.insert(0, str(c.root / 'tools'))
    U = importlib.import_module('base_upload')
    console_log = importlib.import_module('console_log')
    MARK = 'LEAKMARK-4f1c'
    body = b'%PDF-1.4\n% an invented document\n'

    def gone(*a, **k):
        raise OSError(13, f'{MARK} Permission denied', LEAKPATH[0])

    def recognising(**info):
        return lambda *a, **k: dict({'source': 's', 'zone': 'z', 'name': 'n.pdf', 'kind': '', 'cycle': ''}, **info)
    LEAKPATH = ['']
    scenes = {
        'folder': ({}, True),      # the data folder is a FILE: makedirs fails with its path in the text
        'replace': ({'os.replace': gone}, False),      # the PDF cannot take its work name
        'read': ({'recognise': gone}, False),
        'read value': ({'recognise': lambda *a, **k: (_ for _ in ()).throw(ValueError(f'{MARK} {LEAKPATH[0]}'))}, False),
        'take': ({'recognise': recognising(take=[('m', 'b')]), 'zipfile.ZipFile': gone}, False),
        'stage': ({'recognise': recognising(stage={'n': 1}), 'stage_piece': gone}, False),
        'enr': ({'recognise': recognising(pdf_enr=True, s={'geojson': {}}), '_write_pdf_enr': gone}, False),
        'aimbe': ({'recognise': recognising(aimbe=True), '_write_aimbe': gone}, False),
        'bhansa': ({'recognise': recognising(bhansa=True), '_write_bhansa': gone}, False),
    }
    seen = {}
    for name, (patches, as_file) in scenes.items():
        with tempfile.TemporaryDirectory() as tmp:
            data = os.path.join(tmp, 'data')
            LEAKPATH[0] = data
            if as_file:
                open(data, 'wb').close()
            else:
                os.makedirs(data)
            saved = []
            for key, value in patches.items():
                holder, _, attr = key.rpartition('.')
                target = {'': U, 'os': os, 'zipfile': zipfile}[holder]
                saved.append((target, attr, getattr(target, attr)))
                setattr(target, attr, value)
            con = io.StringIO()
            console_log._state.update(last=None, count=0)      # identical lines that follow each other are counted, not written again: one scene, one fresh console
            try:
                with contextlib.redirect_stdout(con):
                    status, out = U.receive(io.BytesIO(body), len(body), 'x.pdf', data)
            finally:
                for target, attr, old in reversed(saved):
                    setattr(target, attr, old)
            seen[name] = (status, out, con.getvalue(), data)
    shown = json.dumps({k: v[1] for k, v in seen.items()}, ensure_ascii=False)
    dirty = [k for k, (s, o, say, data) in seen.items() if MARK in json.dumps(o) or data in json.dumps(o) or data.replace('\\', '\\\\') in json.dumps(o) or 'Errno' in json.dumps(o) or 'WinError' in json.dumps(o)]
    c.eq(dirty, [], 'no answer of the intake carries the text of an exception or a path of the workstation: ' + shown[:300], what='no leak')
    c.eq({k: (v[0], v[1].get('reason'), v[1].get('message')) for k, v in seen.items()},
         {k: (507 if k not in ('read', 'read value', 'take') else 415, 'disk' if k not in ('read', 'read value', 'take') else 'type', 'The file could not be written on this computer.' if k not in ('read', 'read value', 'take') else 'The file could not be read.') for k in scenes},
         'the answer is the status and the reason of the closed list with ONE constant sentence per reason (the screen says the words from the reason)', what='constant sentences')
    quiet = [k for k, (s, o, say, data) in seen.items() if (MARK not in say and k != 'folder') or data in say or 'upload (' not in say]
    c.eq(quiet, [], 'the detail of each failure is on the console of the launcher, cleaned (the data folder is « data », never its path)', what='console')

@case('K2561', 'ALPHA 7 (BUGS, 23 Dec 2026): POST /__setup/aero-fetch (the download buttons of Maintenance) — an error of aero_fetch that carries the text of an exception (a path of the workstation, « Errno ») does not leave the launcher: the answer says ONE constant sentence and the detail (cleaned) is on the console; a sentence written by the suite (a `Failure`: unknown provider, an HTTP status) still reaches the screen, cleaned',
      'K', static=True, tags=('launcher',),
      rule='ALPHA 7 (the ergonomist, 22 Dec 2026): « aucune chaîne d\'exception vers un écran ni vers une réponse /__setup/ » ; audit de Sécurisation du 23 déc. 2026, n° 7 : tools/aero_fetch.py f\'… : {e}\' rendu sans nettoyage par launch.py')
def k2561(c):
    import contextlib
    import io
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    AF = importlib.import_module('aero_fetch')
    console_log = importlib.import_module('console_log')
    MARK = 'LEAKMARK-9b2e'
    leak = r'C:\Users\bob\suite\data\sia\aixm5\x.xml'
    seen = []

    class Fake:
        headers = {}

        def _lan(self):
            return False

        def _json(self, out, code=200):
            seen.append((code, out))

    def refused(*a, **k):
        raise OSError(13, f'{MARK} Permission denied', leak)
    saved = (AF.get, L.DATA)
    con = io.StringIO()
    console_log._state.update(last=None, count=0)
    with tempfile.TemporaryDirectory() as tmp:
        try:
            AF.get, L.DATA = refused, tmp
            with contextlib.redirect_stdout(con):
                L.Setup._post_aero_fetch(Fake(), '/__setup/aero-fetch', json.dumps({'provider': 'enaire'}).encode())
                L.Setup._post_aero_fetch(Fake(), '/__setup/aero-fetch', json.dumps({'provider': 'nowhere'}).encode())
        finally:
            AF.get, L.DATA = saved
    shown = json.dumps([o for s, o in seen], ensure_ascii=False)
    c.eq(len(seen), 2, 'both requests are answered', what='answers')
    c.ok(not re.search(r'LEAKMARK|bob|Errno|Permission|WinError|x\.xml', shown), shown[:300], 'the answer of a failed download carries no text of an exception and no path of the workstation')
    c.eq(seen[0][1].get('errors'), [AF.SCREEN_FAILED], 'the failure of a site or a disk is ONE constant sentence', what='constant')
    c.eq(seen[1][1].get('errors'), ['fournisseur inconnu : nowhere'], 'a sentence written by the suite (a `Failure`) still reaches the screen', what='own sentence')
    out = con.getvalue()
    c.ok(MARK in out and 'bob' not in out and 'x.xml' in out, out[:300], 'the detail is on the console of the launcher, with the account of the workstation cleaned out')
