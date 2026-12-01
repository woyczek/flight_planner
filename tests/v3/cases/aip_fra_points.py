"""Area K - the family FRA_POINTS of the ENR readers (SOG-0745, lot D): a State whose route sections are published NIL and whose ENR 4.4 gives designated points — Lithuania (contract `v1-package`, frame/aerodb/SPEC.md § 5 octies).

The cases of a family are in their own file. The pages of these cases are INVENTED (the shape of a bilingual page, as the user's tool observed it; the names, the positions and the FRA letters made up, nothing copied from an AIP). The profile `anslt` is, for now, the profile of the cases (valid against the schema, way `ead`): it joins the folder of the profiles with the acquisition through the EAD.

Rules covered
  * K771 the contract « points only » of the ergonomist (1 Dec 2026): a profile that gives `airways` still needs a leg (`no-routes`), a profile that gives points ALONE needs at least one point (`no-points`, a new reason of the closed list) and never a leg.
  * K772 what the reader READS and does not declare: the three route sections are listed in the set (`routeSections`) only because their page itself says NIL; a section that is not NIL, a missing one, another State, a page out of sequence are refused with their reason.
  * K774 and K775 the capture through the EAD, by the gesture (a made-up library): the number of documents known before, one function that reads the secret and no secret anywhere, one session, each document by its exact name, the originals kept, every failure stopped with its state.
  * K773 the points as printed: the FRA letters of a point are kept as printed (`fraRelevance`), a point that does not print them is refused, a position that is not a point of its own, a point outside the box, two positions of one point in conflict.
"""
import datetime
import sys

from lib import ROOT, case

PROFILE = {'id': 'anslt', 'zone': 'lt', 'kind': 'enr', 'publisher': 'Oro navigacija', 'country': 'Lithuania', 'contents': ['points'], 'rank': 'primary', 'cadence': 'airac', 'licence': 'personal', 'intake': ['ead'],
           'members': {'enr31': 'EY_ENR_3_1_en.pdf', 'enr32': 'EY_ENR_3_2_en.pdf', 'enr33': 'EY_ENR_3_3_en.pdf', 'enr44': 'EY_ENR_4_4_en.pdf'},
           'file': 'anslt_lt_enr_{amendment}_{deposit}.geojson', 'reader': 'fra_points', 'layout': {'bounds': [53, 57, 18, 28]}, 'cases': ['K771', 'K772', 'K773', 'K774', 'K775', 'K776']}


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)


def nil(part, title, day='26 NOV 2026'):
    """One invented page of a section of routes that the State publishes as NIL."""
    return f'AIP LITHUANIA\nORO NAVIGACIJA\nENR {part} {title}\nNIL\nENR 3 ATS MARŠRUTAI\nENR {part} PAGRINDINIAI MARŠRUTAI\nNėra\n{day}\nENR {part}-1'


def points_page(rows=(('AXOPA', '545500N', '0240000E', 'EX'), ('AXOPB', '545600N', '0240000E', 'D'), ('AXOPC', '545700N', '0240000E', 'IA')), day='26 NOV 2026', amdt='AIRAC AMDT 12/26', n=1):
    lines = ['AIP LITHUANIA', 'ORO NAVIGACIJA', 'ENR 4.4 NAME-CODE DESIGNATORS FOR SIGNIFICANT POINTS', amdt]
    for name, lat, lon, flags in rows:
        lines += [f'{name} {lat} {lon}', f'Invented point ({flags})', 'Pavadinimo-kodo žymuo / Name-code designator']
    return '\n'.join(lines + [day, f'ENR 4.4-{n}'])


def members(**change):
    base = {'enr31': [nil('3.1', 'CONVENTIONAL NAVIGATION ROUTES')], 'enr32': [nil('3.2', 'AREA NAVIGATION ROUTES')], 'enr33': [nil('3.3', 'OTHER ROUTES')], 'enr44': [points_page()]}
    return {**base, **change}


def _convert(m, profile=PROFILE):
    _tools()
    from aip import common, readers, sets
    return common.convert_package(readers.load(profile['reader']), profile, sets.Rule(profile), m, datetime.date(2026, 11, 30))


def _why(m, profile=PROFILE):
    _tools()
    from aip import common
    try:
        _convert(m, profile)
        return 'accepted'
    except common.Refusal as e:
        return e.reason


@case('K771', 'Source profiles, SOG-0745 lot D (1): the contract « POINTS ONLY » — `no-routes` stays due by every profile whose `contents` holds `airways` (nothing is weakened for anybody else), a profile that gives points ALONE needs at least one point (the new refusal `no-points` of the closed list) and never a leg; the set of such a profile has no leg, no route and says what it read',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0745 (the ergonomist, 1 Dec 2026, way (a)): « `no-routes` ne s\'affaiblit pour personne d\'autre ; un profil sans `airways` n\'exige aucun tronçon, mais au moins un point ; un refus de plus dans la liste close, `no-points` » — the common part `aip.common`, a profile of the case')
def k771(c):
    _tools()
    from aip import common, readers, schema
    import json
    sch = json.loads((ROOT / 'frame' / 'aerodb' / 'sources' / 'schema.json').read_text(encoding='utf-8'))
    c.eq(schema.errors(PROFILE, sch), [], 'the profile of the case (way `ead`, points alone, the four documents by role) is valid against the schema', what='profile')
    c.ok('no-points' in common.REASONS and 'no-routes' in common.REASONS, str(common.REASONS), 'the closed list of the refusals has both')
    g, n_points, n_legs, info, (eff, dep) = _convert(members())
    c.eq((n_points, n_legs, g['routes'], str(eff), str(dep), g['features'][0]['properties']['sog'], sum(1 for f in g['features'] if f['properties']['sog'] == 'airway')), (3, 0, [], '2026-11-26', '2026-11-30', 'point', 0), 'three points, no leg, no route: the set of a State with NIL routes', what='set')
    airways = {**PROFILE, 'contents': ['points', 'airways']}
    c.eq((_why(members(), airways), _why(members(enr44=[points_page(rows=())])), _why(members(enr44=[points_page(rows=())]), airways)), ('no-routes', 'bad-values', 'bad-values'),
         'a profile that gives airways is refused for want of a leg as before (`no-routes`); a section of points with no point is refused by the reader itself (`bad-values`)', what='no-routes stays')
    _tools()

    class Empty:
        FAMILY, MAX_MEMBER_CHARS = 'x', 100
        identify = staticmethod(lambda m, p: {'latest': {'date': '2026-11-26', 'amdt': '12/2026'}})
        read = staticmethod(lambda m, p: {'points': [], 'segments': [], 'extra': (), 'stats': {}})
    from aip import sets
    got = []
    for contents in (['points'], ['points', 'airways']):
        try:
            common.convert_package(Empty, {**PROFILE, 'contents': contents}, sets.Rule(PROFILE), {'enr44': 'x'}, datetime.date(2026, 11, 30))
            got.append('accepted')
        except common.Refusal as e:
            got.append(e.reason)
    c.eq(got, ['no-points', 'no-routes'], 'a reader that gives nothing: `no-points` for a profile of points alone, `no-routes` for one that gives airways', what='reasons')

    class Legs(Empty):
        read = staticmethod(lambda m, p: {'points': [{'id': 'AXOPA', 'lat': 54.0, 'lon': 24.0, 'precision': [1, 1], 'remarks': ''}, {'id': 'AXOPB', 'lat': 54.1, 'lon': 24.0, 'precision': [1, 1], 'remarks': ''}],
                                          'segments': [{'route': 'L1', 'a': {'id': 'AXOPA', 'lat': 54.0, 'lon': 24.0}, 'b': {'id': 'AXOPB', 'lat': 54.1, 'lon': 24.0}, 'nm': 6.0, 'lower': 0, 'upper': 100}], 'extra': ('nm',), 'stats': {}})
    try:
        common.convert_package(Legs, PROFILE, sets.Rule(PROFILE), {'enr44': 'x'}, datetime.date(2026, 11, 30))
        legs = 'accepted'
    except common.Refusal as e:
        legs = e.reason
    c.eq(legs, 'bad-values', 'a reader that gives LEGS to a profile that does not say `airways` is refused: the fact « airways » of the zone would be false', what='no leg for points alone')


@case('K772', 'Source profiles, SOG-0745 lot D (2): what the reader READS and does not declare — the three sections of routes are listed in the set (`routeSections`, each with its pages and dates) only because their page ITSELF says NIL; a section that is not NIL, a section that is missing, another State, a page out of sequence, an impossible date are refused with their reason, and nothing is declared by the profile',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0745 (the ergonomist, 1 Dec 2026): « `publishedNil` est LU, jamais déclaré : le lecteur lit les pages des sections de routes, y trouve NIL, et ne liste que les sections ainsi lues ; le profil ne l\'écrit pas »')
def k772(c):
    g, *_ = _convert(members())
    sections = g['routeSections']
    c.eq(([x['part'] for x in sections], [x['state'] for x in sections], [x['pages'] for x in sections], [x['latest']['date'] for x in sections], [x['publishedNil'] for x in sections]), (['3.1', '3.2', '3.3'], ['published-NIL'] * 3, [1, 1, 1], ['2026-11-26'] * 3, [True] * 3),
         'the three sections are listed because each page says NIL, with their pages and their dates', what='sections')
    c.eq(('publishedNil' in PROFILE, 'routeSections' in PROFILE, 'publishedNil' in g), (False, False, False), 'the profile declares nothing: the key is the set\'s, not the profile\'s', what='not declared')
    m = members()
    refused = {
        'a section that is not NIL': _why({**m, 'enr32': ['AIP LITHUANIA\nORO NAVIGACIJA\nENR 3.2 AREA NAVIGATION ROUTES\nL601 52 00 00N 020 00 00E\n26 NOV 2026\nENR 3.2-1']}),
        'a section that is missing': _why({k: v for k, v in m.items() if k != 'enr33'}),
        'another State': _why({**m, 'enr31': [m['enr31'][0].replace('LITHUANIA', 'ELSEWHERE')]}),
        'another publisher': _why({**m, 'enr31': [m['enr31'][0].replace('ORO NAVIGACIJA', 'SOMEONE')]}),
        'a page out of sequence': _why({**m, 'enr33': [m['enr33'][0].replace('ENR 3.3-1', 'ENR 3.3-2')]}),
        'an impossible date': _why({**m, 'enr31': [m['enr31'][0].replace('26 NOV 2026', '31 FEB 2026')]}),
        'no amendment on the points': _why({**m, 'enr44': [points_page(amdt='')]}),
        'an amendment of another year': _why({**m, 'enr44': [points_page(amdt='AIRAC AMDT 12/25')]}),
        'no title': _why({**m, 'enr32': [m['enr32'][0].replace('AREA NAVIGATION ROUTES', 'SOMETHING ELSE')]}),
    }
    c.eq(refused, {'a section that is not NIL': 'not-routes', 'a section that is missing': 'not-enr', 'another State': 'not-enr', 'another publisher': 'not-enr', 'a page out of sequence': 'not-enr', 'an impossible date': 'no-amendment',
                   'no amendment on the points': 'no-amendment', 'an amendment of another year': 'no-amendment', 'no title': 'not-enr'}, 'each refusal comes with its reason of the closed list; a section of routes with routes in it is « another reader is needed », never read here', what='refusals')
    huge = _why(members(enr44=[points_page().replace('ENR 4.4-1', 'ENR 4.4-' + '9' * 100000)]))
    c.eq(huge, 'not-enr', 'a footer with a number of 100 000 digits is a refusal and not an error: the number of digits is bounded', what='footer digits')
    blank = members(enr33=[nil('3.3', 'OTHER ROUTES'), 'SPECIALUSIS TUŠČIAS PUSLAPIS\nTHIS PAGE INTENTIONALLY LEFT BLANK'])
    c.eq((_why(blank), _why(members(enr33=['SPECIALUSIS TUŠČIAS PUSLAPIS\nTHIS PAGE INTENTIONALLY LEFT BLANK', nil('3.3', 'OTHER ROUTES')]))), ('accepted', 'not-enr'), 'a blank last page is the end of a section; a blank page before the end is a section that is not what it says', what='blank')


@case('K773', 'Source profiles, SOG-0745 lot D (3): the points as printed — the FRA letters of a point (E, X, A, D, I) are kept as printed on its feature (`fraRelevance`, the page), never given to a point that does not print them (it is refused), a position that is not the row of a point of its own, a point outside the box of the State and two positions of one point in conflict are refused; a FRA relevance is not a leg',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0745 (the ergonomist, 1 Dec 2026, condition 4): « le rôle des points n\'est pas inventé : le rôle imprimé est gardé tel quel ; sinon le champ est absent »')
def k773(c):
    g, *_ = _convert(members())
    points = {f['properties']['id']: f['properties'] for f in g['features'] if f['properties']['sog'] == 'point'}
    c.eq({k: (v['fraRelevance'], v['page']) for k, v in points.items()}, {'AXOPA': (['E', 'X'], 1), 'AXOPB': (['D'], 1), 'AXOPC': (['I', 'A'], 1)}, 'the letters are those printed, in the order printed, with the page', what='roles')
    c.eq([f['geometry']['coordinates'] for f in g['features']], [[24.0, 54.916667], [24.0, 54.933333], [24.0, 54.95]], 'three independent positions in the order of the source', what='coordinates')
    bad = {
        'no FRA letter': _why(members(enr44=[points_page().replace('(EX)', '()')])),
        'a point outside the box': _why(members(enr44=[points_page(rows=(('AXOPA', '995500N', '0240000E', 'E'),))])),
        'a position with no row of its own': _why(members(enr44=[points_page().replace('\n26 NOV 2026\nENR 4.4-1', '\n545800N\n26 NOV 2026\nENR 4.4-1')])),
        'two positions of one point': _why(members(enr44=[points_page(rows=(('AXOPA', '545500N', '0240000E', 'E'), ('AXOPA', '545600N', '0240000E', 'E')))])),
        'a longitude that is not one': _why(members(enr44=[points_page(rows=(('AXOPA', '545500N', '24000E', 'E'),))])),
    }
    c.eq(bad, {k: 'bad-values' for k in ('no FRA letter', 'a point outside the box', 'a position with no row of its own', 'two positions of one point', 'a longitude that is not one')}, 'a point that cannot be read as printed makes the whole page refused: nothing is guessed, no role is invented', what='refused')
    c.eq(sum(1 for f in g['features'] if f['properties']['sog'] == 'airway'), 0, 'a FRA relevance never makes a leg', what='no leg')


class FakeLibrary:
    """A made-up EAD library: the same four calls as `proc_ead.EadLibrary` (open, authority, choose, search, fetch), the documents of the case, the requests noted; it can be told to fail."""
    calls = []
    password_in_errors = False

    def __init__(self, user, password, say=print, **kw):
        self.user, self.password, self.say = user, password, say
        FakeLibrary.calls.append(('new',))
        self.documents = {f'EY_ENR_{p}_en.pdf': f'%PDF-1.4 invented {p}'.encode() for p in ('3_1', '3_2', '3_3', '4_4')}
        self.rows_for = {name: [{'cells': [name, 'Invented title'], 'links': [(name, '/doc/' + name)], 'buttons': []}] for name in self.documents}

    def open(self):
        self.say('open', self.user, self.password)      # a library that says its secret: the module must clean it
        FakeLibrary.calls.append(('open',))
        return True

    def authority(self, prefix):
        FakeLibrary.calls.append(('authority', prefix))
        return prefix == 'EY'

    def choose(self, kind, value):
        FakeLibrary.calls.append(('choose', kind, value))
        return value

    def search(self, name=None, all_pages=False):
        FakeLibrary.calls.append(('search', name))
        rows = [r for n, rs in self.rows_for.items() if n.lower().startswith(name.lower()) for r in rs]
        return {'rows': rows, 'count': len(rows)}

    def fetch(self, row):
        FakeLibrary.calls.append(('fetch', row['links'][0][0]))
        if FakeLibrary.password_in_errors:
            raise OSError('connection to the library failed for ' + self.user + ' with ' + self.password)
        return self.documents[row['links'][0][0]]


SECRET = ('invented-user', 'S3cretWord-invented')
TEXTS = {}


def _ead(c, change=None):
    """Runs `take` on the made-up library; returns (result or ('ead', state, message), data folder content, said, calls)."""
    import json
    import os
    import tempfile
    from pathlib import Path
    from unittest.mock import patch
    _tools()
    from aip import ead_take
    import pdf_guard
    FakeLibrary.calls, FakeLibrary.password_in_errors = [], False
    said = []
    TEXTS.clear()
    TEXTS.update({b'%PDF-1.4 invented 3_1': [nil('3.1', 'CONVENTIONAL NAVIGATION ROUTES')], b'%PDF-1.4 invented 3_2': [nil('3.2', 'AREA NAVIGATION ROUTES')], b'%PDF-1.4 invented 3_3': [nil('3.3', 'OTHER ROUTES')], b'%PDF-1.4 invented 4_4': [points_page()]})
    factory = FakeLibrary
    if change:
        factory = change.get('factory', FakeLibrary)
    with tempfile.TemporaryDirectory() as td:
        data, secrets = Path(td) / 'data', Path(td) / 'secrets'
        data.mkdir()
        secrets.mkdir()
        for name, body in ((change or {}).get('prefill') or {}).items():
            (data / 'local' / 'upload').mkdir(parents=True, exist_ok=True)
            (data / 'local' / 'upload' / name).write_bytes(body)
        if not (change or {}).get('no_secret'):
            (secrets / 'ead.json').write_text(json.dumps({'user': SECRET[0], 'password': SECRET[1]}), encoding='utf-8')
        read = lambda d, path, first=0, count=40, timeout=40: {'pages': len(TEXTS[Path(path).read_bytes()]), 'texts': TEXTS[Path(path).read_bytes()], 'fonts': 0}
        try:
            with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}), patch('pdf_guard.read_text', side_effect=read):
                out = ead_take.take(PROFILE, str(data), str(secrets), factory, datetime.date(2026, 11, 30), said.append)
        except ead_take.EadError as e:
            out = ('ead', e.state, e.message)
        files = {p.relative_to(data).as_posix(): p.read_bytes() for p in data.rglob('*') if p.is_file()}
        return out, files, said, list(FakeLibrary.calls), pdf_guard


@case('K774', 'Source profiles, SOG-0745 lot D (4): the capture through the EAD, by the gesture — the number of documents is KNOWN before it (nothing is asked of the EAD), ONE function reads the secret (the one of today), the library is asked once for each document by its exact name, the originals are kept content-addressed under `local/upload/`, the pages are read by the bounded child, the four documents go to the reader of the family; the secret reaches no file, no message said and no error',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0745 (the ergonomist, 1 Dec 2026): « UNE fonction lit le secret, celle d\'aujourd\'hui ; aucun nouveau lecteur du dossier des secrets, aucun champ nouveau ; le secret ne passe dans aucun journal, argument, adresse ou message d\'erreur ; le nombre de documents est borné et dit AVANT le geste ; EAD fabriqué dans les cas »')
def k774(c):
    _tools()
    from aip import ead_take
    c.eq(ead_take.plan(PROFILE), {'n': 4, 'documents': ['EY_ENR_3_1_en.pdf', 'EY_ENR_3_2_en.pdf', 'EY_ENR_3_3_en.pdf', 'EY_ENR_4_4_en.pdf']}, 'the gesture announces 4 documents before anything is asked of the EAD: « 4 documents seront lus avec votre accès EAD » (the three sections of routes count, as the ergonomist asked)', what='plan')
    FakeLibrary.calls = []
    ead_take.plan(PROFILE)
    c.eq(FakeLibrary.calls, [], 'the plan opens no library and reads no secret', what='plan asks nothing')
    out, files, said, calls, _ = _ead(c)
    g, n_points, n_legs, info, (eff, dep), proof = out
    c.eq((n_points, n_legs, [x['part'] for x in g['routeSections']], str(eff), str(dep), g['provenance']['via'], g['provenance']['fullAip'], g['editionVerified']), (3, 0, ['3.1', '3.2', '3.3'], '2026-11-26', '2026-11-30', 'EAD Basic AIP Library', False, False), 'the four documents give the set of the case, and its provenance says the library and that it is not a full AIP', what='result')
    c.eq(calls, [('new',), ('open',), ('authority', 'EY'), ('choose', 'type', 'AIP'), ('choose', 'part', 'ENR'), ('search', 'EY_ENR_3_1_en'), ('search', 'EY_ENR_3_2_en'), ('search', 'EY_ENR_3_3_en'), ('search', 'EY_ENR_4_4_en'),
                      ('fetch', 'EY_ENR_3_1_en.pdf'), ('fetch', 'EY_ENR_3_2_en.pdf'), ('fetch', 'EY_ENR_3_3_en.pdf'), ('fetch', 'EY_ENR_4_4_en.pdf')],
         'one session, the authority of the documents, one search and one fetch for each document, in the order of the profile', what='calls')
    names = sorted(files)
    c.eq((len(names), all(n.startswith('local/upload/anslt-lt-') and n.endswith('.pdf') for n in names), all(n.split('-')[-1][:-4] == __import__('hashlib').sha256(files[n]).hexdigest() for n in names)),
         (4, True, True), 'the four originals are kept under local/upload, the name carries the hash of the content, and nothing else is written', what='retained')
    leaked = [n for n, b in files.items() if SECRET[1].encode() in b or SECRET[0].encode() in b]
    c.eq((leaked, any(SECRET[1] in x or SECRET[0] in x for x in said), SECRET[1] in str(g) or SECRET[0] in str(g)), ([], False, False), 'the secret reaches no file, no line that the library says (the case gives one that says it), and not the set', what='no secret')
    gone = _ead(c, {'no_secret': True})
    c.eq((gone[0], ('open',) in gone[3], ('new',) in gone[3]), (('ead', 'no-credentials', 'no access to the EAD is declared'), False, False), 'with no access declared the library is not even built', what='no credentials')
    # a library that fails with the secret in its words
    class Leaky(FakeLibrary):
        def fetch(self, row):
            raise OSError('connection failed for ' + self.user + ' with ' + self.password)
    class Stops(FakeLibrary):
        def fetch(self, row):
            raise SystemExit('adresse hors de www.ead.eurocontrol.int refusée: ' + self.password)
    stop = _ead(c, {'factory': Stops})
    c.eq((stop[0][:2], SECRET[1] in stop[0][2]), (('ead', 'failed'), False), 'the SystemExit that the library raises for an address or a redirect outside the EAD is a refusal with its text cleaned of the secret, never an exit of the job', what='SystemExit')
    import hashlib
    real = b'%PDF-1.4 invented 3_1'
    name = 'anslt-lt-' + hashlib.sha256(real).hexdigest() + '.pdf'
    other = _ead(c, {'prefill': {name: b'%PDF-1.4 somebody else put this here'}})
    c.eq((len(other[0]), other[1]['local/upload/' + name]), (6, real), 'a file already under the name of the hash that does NOT hold the document received is replaced by it: the pages read are those of the document taken, never those of another file', what='existing file')
    leak = _ead(c, {'factory': Leaky})
    c.eq((leak[0][:2], SECRET[1] in leak[0][2] or SECRET[0] in leak[0][2]), (('ead', 'failed'), False), 'an error of the library that says the secret is cleaned of it before it leaves', what='error cleaned')


@case('K775', 'Source profiles, SOG-0745 lot D (5): the capture through the EAD stops, saying why — a library that does not open, an authority that is not offered, a document that is missing or twice in the list, a list that is not complete, a document that is not a PDF or is too large, a document with more pages than the bound; nothing is guessed and nothing is read of another document',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0745 (the ergonomist, 1 Dec 2026): « EAD fabriqué dans les cas » — the made-up library of K774, each failure told to the user by its state')
def k775(c):
    _tools()
    from aip import ead_take

    def state(**methods):
        out = _ead(c, {'factory': type('L', (FakeLibrary,), methods)})[0]
        return out[1] if isinstance(out, tuple) and out[0] == 'ead' else 'accepted'
    two = lambda self, name=None, all_pages=False: {'rows': self.rows_for['EY_ENR_3_1_en.pdf'] * 2, 'count': 2} if name == 'EY_ENR_3_1_en' else FakeLibrary.search(self, name, all_pages)
    none = lambda self, name=None, all_pages=False: {'rows': [], 'count': 0} if name == 'EY_ENR_3_2_en' else FakeLibrary.search(self, name, all_pages)
    partial = lambda self, name=None, all_pages=False: {'rows': self.rows_for['EY_ENR_3_1_en.pdf'], 'count': 5} if name == 'EY_ENR_3_1_en' else FakeLibrary.search(self, name, all_pages)
    c.eq({'library does not open': state(open=lambda self: False), 'authority not offered': state(authority=lambda self, prefix: False), 'a document twice': state(search=two), 'a document missing': state(search=none), 'an incomplete list': state(search=partial),
          'not a PDF': state(fetch=lambda self, row: b'<html>login</html>'), 'too large': state(fetch=lambda self, row: b'%PDF-1.4 ' + b'x' * (ead_take.MAX_BYTES + 1)), 'a result that is not bytes': state(fetch=lambda self, row: None)},
         {'library does not open': 'library-unavailable', 'authority not offered': 'country-or-section-unavailable', 'a document twice': 'missing-or-ambiguous-documents', 'a document missing': 'missing-or-ambiguous-documents', 'an incomplete list': 'missing-or-ambiguous-documents',
          'not a PDF': 'document-unavailable-or-invalid', 'too large': 'document-unavailable-or-invalid', 'a result that is not bytes': 'document-unavailable-or-invalid'}, 'each failure stops the capture with its state', what='states')
    bad = {}
    for name, profile in {'two authorities': {**PROFILE, 'members': {**PROFILE['members'], 'enr44': 'LT_ENR_4_4_en.pdf'}}, 'a name that is not a PDF': {**PROFILE, 'members': {**PROFILE['members'], 'enr44': 'EY_ENR_4_4_en.txt'}},
                          'no document': {**PROFILE, 'members': {}}, 'too many': {**PROFILE, 'members': {f'r{i}': f'EY_ENR_{i}_en.pdf' for i in range(13)}}}.items():
        try:
            ead_take.plan(profile)
            bad[name] = 'accepted'
        except ead_take.EadError as e:
            bad[name] = e.state
    c.eq(bad, {k: 'failed' for k in ('two authorities', 'a name that is not a PDF', 'no document', 'too many')}, 'a profile whose documents are not those of one authority, are not PDFs, are none or too many is refused before anything', what='profile')
    out = _ead(c)[0]
    c.ok(isinstance(out, tuple) and len(out) == 6, str(out)[:80], 'the made-up library with its documents gives a result: the failures above are not an accident of the fixture')


@case('K776', 'Source profiles, SOG-0745 lot D (6): a route sections published NIL, PROVED by the source, make the official network of the zone EMPTY and the X-Plane fallback is silent — measured on an INVENTED flight that crosses the zone, with a FALSE X-Plane network: before the set of the source the route follows the fallback airway, after it the fallback adds nothing; a set that does not prove the three sections leaves the fallback as today; the definition is the single one of SOG-0738 (the engine and `xplane/build` read it)',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0745 (the ergonomist, 1 Dec 2026, condition 3): « NIL prouvé = réseau officiel VIDE, et le repli se tait ; si le NIL n\'est pas prouvé (sections non lues), la zone reste sans réseau officiel et le repli joue comme aujourd\'hui ; mesure avant et après sur un vol de référence qui traverse la zone, avec un vol INVENTÉ et un faux X-Plane » — the definition of `route_engine/official.py`')
def k776(c):
    import gzip
    import json
    import os
    import tempfile
    from pathlib import Path
    from unittest.mock import patch
    _tools()
    import route_fixture as RF
    import aero_cycles      # BEFORE the patch of the folder of the profiles
    import xplane_net as X
    from aip import sources
    from route_engine import import_books as I, plan as PL, view, results_cache
    from route_engine import official as O
    pt = lambda i, lat, lon: {'id': i, 'type': 'ICAO', 'lat': lat, 'lon': lon}
    pos = {'PTAAA': (51.7, -1.0), 'PTBBB': (50.5, 4.0), 'PTCCC': (48.5, 9.0), 'PTDDD': (47.0, 13.0), 'PTEEE': (47.4, 14.0)}
    air = lambda route, ids: [{'route': route, 'a': pt(a, *pos[a]), 'b': pt(b, *pos[b]), 'lower': 0, 'upper': 66000} for a, b in zip(ids, ids[1:])]
    seg = lambda route, a, b: {'route': route, 'a': {'id': a[0], 'lat': a[1], 'lon': a[2]}, 'b': {'id': b[0], 'lat': b[1], 'lon': b[2]}, 'lower': 0, 'upper': 66000, 'dir': 'FB'}
    net = {'schema': 1, 'source': 'X-Plane (Navigraph), personnel', 'cycle': '2610', 'zones': {
        'yy': {'points': [], 'airways': [seg('UN700', ('PTEEE', *pos['PTEEE']), ('YYAAA', 46.0, 15.0)), seg('UN700', ('YYAAA', 46.0, 15.0), ('YYBBB', 44.2, 17.8))]}}}
    prof = dict(PROFILE, id='nilland', zone='yy', members={k: v for k, v in PROFILE['members'].items()}, file='nilland_yy_enr_{amendment}_{deposit}.geojson', cases=['K776'])
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = os.path.join(td, 'data')
        os.makedirs(data)
        RF.make_base(data)
        d = os.path.join(data, 'sia', 'base', 'xx', '2026-10-29')
        rows = [['EGLL', 'LONDON HEATHROW', 51.47, -0.45, 83, 0, 0], ['LQXX', 'FAR AIRFIELD', 43.8, 18.3, 1700, 0, 0]]
        for k, v in {'aeroindex': {'fields': ['icao', 'name', 'lat', 'lon', 'elev', 'bearing', 'magVar'], 'rows': rows}, 'points': [pt(k, *v) for k, v in pos.items()], 'navaids': [], 'airways': air('L601', list(pos))}.items():
            with open(os.path.join(d, k + '.json'), 'w', encoding='utf-8') as f:
                json.dump({'schema': 2, 'zone': 'xx', 'cycle': '2026-10-29', 'kind': k, 'data': v}, f)
        rad = os.path.join(td, 'RAD_2611_v1_0.xlsx')
        RF.write_xlsx(rad, RF.rad_sheets())
        radz = os.path.join(data, 'route', 'rad.json.gz')
        I.write(radz, I.merge([], [I.read_book(rad)[1]]))
        fra = os.path.join(data, 'route', 'fra.json.gz')
        with gzip.open(fra, 'wt', encoding='utf-8') as f:
            json.dump([], f)
        folder = Path(td) / 'sources'
        folder.mkdir()
        (folder / 'schema.json').write_bytes((ROOT / 'frame' / 'aerodb' / 'sources' / 'schema.json').read_bytes())
        (folder / 'nilland.json').write_text(json.dumps(prof), encoding='utf-8')
        results_cache.ENABLED = False
        from route_engine import engine
        floor = engine.Nav.XPLANE_MIN_OFFICIAL
        engine.Nav.XPLANE_MIN_OFFICIAL = 3
        O.FACTS = ({'ps': ('primary', 'airac', ('points', 'airways'))}, lambda z: ('ps',) if z == 'xx' else ())
        X.save(data, net)

        def run():
            res = PL.compute(view.to_request({'action': 'compute', 'adep': 'EGLL', 'adest': 'LQXX', 'date': '2026-11-10T10:30', 'alternatives': False, 'proposals': False, 'fl': 350}), data, radz, fra)
            p = res['primary']
            return p.get('route'), [l.get('src') for l in p.get('legs', [])]

        def write_set(drop=None, mixed=None):
            g = json.loads(json.dumps(_convert(members())[0]))
            g['routeSections'] = [x for x in g['routeSections'] if x['part'] != drop]
            if mixed is not None:      # a set written under data/ is NOT trusted: `part` of mixed types
                g['routeSections'] = [dict(x, part=mixed[i % len(mixed)] if i == 0 else x['part']) for i, x in enumerate(g['routeSections'])]
            zone = Path(data) / 'sia' / 'zones' / 'yy'
            zone.mkdir(parents=True, exist_ok=True)
            for old in zone.glob('*.geojson'):
                old.unlink()
            (zone / 'nilland_yy_enr_20261126_20261130.geojson').write_text(json.dumps(g), encoding='utf-8')
        try:
            with patch.object(sources, 'FOLDER', str(folder)):
                before = run()
                flags_before = (O.is_official('yy', 0, data=data), sorted(O.nil_zones(data)))
                write_set()
                after = run()
                flags_after = (O.is_official('yy', 0, data=data), sorted(O.nil_zones(data)), O.zones([], data=data))
                write_set(drop='3.3')
                not_proved = run()
                flags_partial = (O.is_official('yy', 0, data=data), sorted(O.nil_zones(data)))
                corrupt = []
                for bad in (1, None, ['3.1'], {'a': 1}, 3.1):
                    write_set(mixed=[bad])
                    try:
                        corrupt.append((sorted(O.nil_zones(data)), O.zones([], data=data), run()[0] is not None))
                    except Exception as e:
                        corrupt.append(('raised', type(e).__name__))
        finally:
            results_cache.ENABLED = True
            engine.Nav.XPLANE_MIN_OFFICIAL = floor
            O.FACTS = None
    c.ok(before[0] and 'UN700' in before[0] and 'xplane' in before[1], str(before), 'BEFORE the set of the source: the invented flight follows the fallback airway of the zone (PTEEE UN700 YYBBB), as today')
    c.eq((flags_before, flags_after, flags_partial), ((False, []), (True, ['yy'], {'yy'}), (False, [])), 'the zone is NIL-proved once its set lists the three sections read as NIL, and only then: with two of the three it is not', what='definition')
    c.ok('UN700' not in (after[0] or '') and 'xplane' not in after[1], str(after), 'AFTER the set that proves the three sections NIL: the official network of the zone is empty and the fallback adds NOTHING (no UN700, no leg from X-Plane)')
    c.ok(not_proved[0] and 'UN700' in not_proved[0], str(not_proved), 'a set that does not prove the three sections (the 3.3 not read) leaves the fallback as today')
    c.eq(corrupt, [([], set(), True)] * 5, 'a set whose `part` are not texts (a number, nothing, a list, a table) proves nothing and raises NOTHING: the zone is not proved, the route engine and the fallback of the other zones go on', what='corrupt set')
    import regen.xplane as XP
    c.ok(hasattr(XP.official, 'nil_zones'), 'the verb xplane/build reads the same definition', 'xplane/build takes the single definition of the official network (`official.nil_zones`)')
