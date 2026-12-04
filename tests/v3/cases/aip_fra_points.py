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
    names = sorted(n for n in files if n != 'local/ead/anslt.json')
    c.eq((len(names), all(n.startswith('local/upload/anslt-lt-') and n.endswith('.pdf') for n in names), all(n.split('-')[-1][:-4] == __import__('hashlib').sha256(files[n]).hexdigest() for n in names), 'local/ead/anslt.json' in files),
         (4, True, True, True), 'the four originals are kept under local/upload, the name carries the hash of the content; beside them only the stamp of the cycle of a session that was tried (SOG-0825), and nothing else is written', what='retained')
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
    c.eq((stop[0][:2], SECRET[1] in stop[0][2]), (('ead', 'outside-ead'), False), 'the SystemExit that the library raises for an address or a redirect outside the EAD is a refusal with its text cleaned of the secret, never an exit of the job', what='SystemExit')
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


def _ead_run(c, change=None, call=None):
    """Runs `call(data, secrets)` on a made-up data folder and a made-up library (the same documents as `_ead`): returns (result or ('refused', code, message), files of the folder, calls of the library)."""
    import json
    import os
    import tempfile
    from pathlib import Path
    from unittest.mock import patch
    _tools()
    import base_upload as BU
    FakeLibrary.calls, FakeLibrary.password_in_errors = [], False
    TEXTS.clear()
    TEXTS.update({b'%PDF-1.4 invented 3_1': [nil('3.1', 'CONVENTIONAL NAVIGATION ROUTES')], b'%PDF-1.4 invented 3_2': [nil('3.2', 'AREA NAVIGATION ROUTES')], b'%PDF-1.4 invented 3_3': [nil('3.3', 'OTHER ROUTES')], b'%PDF-1.4 invented 4_4': [points_page()]})
    change = change or {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, secrets = Path(td) / 'data', Path(td) / 'secrets'
        data.mkdir()
        secrets.mkdir()
        for name, body in (change.get('prefill') or {}).items():
            (data / 'local' / 'upload').mkdir(parents=True, exist_ok=True)
            (data / 'local' / 'upload' / name).write_bytes(body)
        if not change.get('no_secret'):
            (secrets / 'ead.json').write_text(json.dumps({'user': SECRET[0], 'password': SECRET[1]}), encoding='utf-8')
        read = lambda d, path, first=0, count=40, timeout=40: {'pages': len(TEXTS[Path(path).read_bytes()]), 'texts': TEXTS[Path(path).read_bytes()], 'fonts': 0}
        try:
            with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}), patch('personal_use.certified', return_value=change.get('certified', True)), patch('pdf_guard.read_text', side_effect=read), patch('proc_ead.EadLibrary', change.get('factory', FakeLibrary)):
                out = (call or (lambda d, s: BU.ead_install(d, 'anslt', s, datetime.date(2026, 11, 30))))(str(data), str(secrets))
        except BU.Refused as e:
            out = ('refused', e.code, e.message)
        files = {p.relative_to(data).as_posix(): p.read_bytes() for p in data.rglob('*') if p.is_file()}
        return out, files, list(FakeLibrary.calls)


@case('K777', 'Source profiles, SOG-0745 lot D (5): the capture through the EAD is INSTALLED by the ordinary writer — the set of the profile is written atomically under data/sia/zones/lt/ (name from the profile, dates read from the pages), the originals kept are those of THIS capture only (an older capture of the same source goes, the files of another source and the names that are not an original stay), the secret reaches nothing that is returned or written, a refusal writes nothing',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0745 (the ergonomist and Sécurisation, 1 Dec 2026): « le jeu est écrit comme tout jeu d\'un profil ; les originaux gardés sont ceux de la prise ; le secret ne passe dans aucun résultat » — made-up library, invented pages, a made-up data folder')
def k777(c):
    import hashlib
    import json
    _tools()
    import base_upload as BU
    out, files, calls = _ead_run(c)
    name = 'sia/zones/lt/anslt_lt_enr_20261126_20261130.geojson'
    g = json.loads(files[name]) if name in files else {}
    c.eq((out.get('ok'), out.get('source'), out.get('zone'), out.get('name'), out.get('via'), out.get('documents'), out.get('points'), out.get('segments')), (True, 'anslt', 'lt', 'anslt_lt_enr_20261126_20261130.geojson', 'ead', 4, 3, 0), 'the writer answers with the name from the profile, the points, no leg, the way (« ead ») and the number of documents', what='result')
    c.eq(([x['part'] for x in g.get('routeSections', [])], g.get('provenance', {}).get('via')), (['3.1', '3.2', '3.3'], 'EAD Basic AIP Library'), 'the set installed lists the three sections read NIL and says how it was taken', what='set')
    originals = sorted(n for n in files if n.startswith('local/upload/'))
    c.eq((len(originals), sorted(f.split('-')[-1][:-4] for f in originals) == sorted(hashlib.sha256(b).hexdigest() for b in (b'%PDF-1.4 invented 3_1', b'%PDF-1.4 invented 3_2', b'%PDF-1.4 invented 3_3', b'%PDF-1.4 invented 4_4'))), (4, True), 'the four originals of the capture are kept', what='originals')
    leaked = [n for n, b in files.items() if SECRET[1].encode() in b or SECRET[0].encode() in b]
    c.eq((leaked, SECRET[1] in str(out) or SECRET[0] in str(out)), ([], False), 'the secret is in no file written and not in the result', what='no secret')
    old = 'anslt-lt-' + 'a' * 64 + '.pdf'
    other = 'lvnl-nl-' + 'b' * 64 + '.pdf'
    note = 'anslt-lt-notes.txt'
    out2, files2, _ = _ead_run(c, {'prefill': {old: b'%PDF-1.4 an older capture', other: b'%PDF-1.4 another source', note: b'a note'}})
    c.eq((('local/upload/' + old) in files2, ('local/upload/' + other) in files2, ('local/upload/' + note) in files2, sum(1 for n in files2 if n.startswith('local/upload/anslt-lt-') and n.endswith('.pdf'))), (False, True, True, 4), 'the original of an older capture of THIS source is removed once the set is installed; the file of another source and a name that is not an original stay', what='retention')
    gone = _ead_run(c, {'no_secret': True, 'prefill': {old: b'%PDF-1.4 an older capture'}})
    c.eq((gone[0], [n for n in gone[1] if n.startswith('sia/')], ('open',) in gone[2], ('local/upload/' + old) in gone[1]), (('refused', 'no-credentials', 'no access to the EAD is declared'), [], False, True), 'with no access declared nothing is written, the library is not even opened and the older original stays', what='no credentials')
    plan = BU.ead_plan('anslt')
    c.eq((plan['n'], plan['zone'], len(plan['documents'])), (4, 'lt', 4), 'the plan says the four documents before the gesture', what='plan')
    for bad in ('sia', 'nope', 7):
        try:
            BU.ead_plan(bad)
            why = 'accepted'
        except BU.Refused as e:
            why = e.code
        c.eq(why, 'not-ead', 'a source whose profile does not take the EAD (or that does not exist) is refused by the plan: ' + repr(bad), what='plan refuses ' + repr(bad))
    try:
        BU.ead_install('x', 'sia', 'y')
        why = 'accepted'
    except BU.Refused as e:
        why = e.code
    c.eq(why, 'not-ead', 'the installation refuses a source that does not take the EAD, before anything is asked', what='install refuses')


@case('K778', 'Source profiles, SOG-0745 lot D (6): the launcher verb base/ead { source, action } and nothing else — « status » is the plan (the number of documents, nothing asked of the EAD), « take » is the gesture; a WRITER job (neither read-only nor parallel), it refuses while a merge waits in data/, it refuses with no access declared, and nothing it answers holds the secret',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0745 (the ergonomist, 1 Dec 2026): « par son geste seulement ; le nombre de documents est dit AVANT le geste » — the verb takes no path from the page; made-up library')
def k778(c):
    import importlib
    import json
    _tools()
    import regen_jobs
    V = importlib.import_module('regen.base_ead')
    key = ('base', 'ead')
    c.ok(key in V.VERBS and V.VERBS[key][1] is V.check, '', 'the verb is base/ead')
    c.ok(key not in regen_jobs.READ_ONLY and key not in regen_jobs.PARALLEL, '', 'a writer job: neither read-only nor parallel')
    failed = [] if key in regen_jobs.REGISTRY else regen_jobs.load_verbs()      # in a full pass another case has already loaded the verbs: loading them twice would refuse every file
    c.ok(failed == [] and key in regen_jobs.REGISTRY, str(failed), 'the launcher loads it with the other verbs, no file refused')
    good = {'source': 'anslt', 'action': 'status'}
    c.eq([V.check(x) for x in (good, {'source': 'anslt', 'action': 'take'})], [good, {'source': 'anslt', 'action': 'take'}], 'the two actions are taken', what='check ok')
    bad = [None, 'x', [], {}, {'source': 'anslt'}, {'action': 'take'}, {**good, 'path': 'x'}, {**good, 'action': 'drop'}, {**good, 'source': '../x'}, {**good, 'source': 3}, {**good, 'source': ''}, {**good, 'source': 'A' * 40}]
    c.eq([V.check(x) for x in bad], [None] * len(bad), 'nothing else is taken: no path, no other action, no malformed source', what='check refuses')

    class Job:
        def __init__(self):
            self.steps = []
            self.lines = []
            self.cancelled = lambda: False

        def step(self, *a):
            self.steps.append(a)

        def log(self, line):      # as regen_jobs.Job: « take » hands its journal to the door of the EAD (SOG-0825)
            self.lines.append(str(line))
    ctx = lambda secrets, data: {'data': data, 'secrets': secrets, 'today': datetime.date(2026, 11, 30)}
    st = _ead_run(c, call=lambda d, s: V.run(Job(), good, ctx(s, d)))
    c.eq((st[0]['ok'], st[0]['n'], st[0]['zone'], len(st[0]['documents']), st[2], [n for n in st[1] if n.startswith('sia/') or n.startswith('local/')]), (True, 4, 'lt', 4, [], []), '« status »: four documents, nothing asked of the EAD (no library built), nothing written', what='status')
    other = _ead_run(c, call=lambda d, s: V.run(Job(), {'source': 'sia', 'action': 'status'}, ctx(s, d)))
    c.eq((other[0]['ok'], other[0].get('code')), (False, 'not-ead'), 'a source that does not take the EAD is refused', what='status other')
    jobs = []

    def go(d, s):
        j = Job()
        jobs.append(j)
        return V.run(j, {'source': 'anslt', 'action': 'take'}, ctx(s, d))
    take = _ead_run(c, call=go)
    c.eq((take[0].get('ok'), take[0].get('via'), take[0].get('documents'), 'sia/zones/lt/anslt_lt_enr_20261126_20261130.geojson' in take[1], SECRET[1] in json.dumps(take[0], default=str) or SECRET[0] in json.dumps(take[0], default=str), len(jobs[0].steps) >= 1), (True, 'ead', 4, True, False, True), '« take »: the set is installed, the way is said, the job says its step and the secret is in nothing it answers', what='take')
    from unittest.mock import patch
    with patch('regen_jobs.merge_pending', return_value='waiting'):
        wait = _ead_run(c, call=lambda d, s: V.run(Job(), {'source': 'anslt', 'action': 'take'}, ctx(s, d)))
    c.eq((wait[0].get('ok'), wait[0].get('reason'), wait[2], [n for n in wait[1] if n.startswith('sia/') or n.startswith('local/')]), (False, 'merge-pending', [], []), 'while a merge waits in data/ the gesture refuses: no library built, nothing written', what='merge pending')
    nosecret = _ead_run(c, {'no_secret': True}, call=lambda d, s: V.run(Job(), {'source': 'anslt', 'action': 'take'}, ctx(s, d)))
    c.eq((nosecret[0].get('ok'), nosecret[0].get('code'), nosecret[2]), (False, 'no-credentials', []), 'with no access declared the answer says so and no library is built', what='no credentials')
    nofolder = _ead_run(c, call=lambda d, s: V.run(Job(), {'source': 'anslt', 'action': 'take'}, ctx('', d)))
    c.eq((nofolder[0].get('ok'), nofolder[0].get('code'), nofolder[2]), (False, 'no-credentials', []), 'with no folder of secrets the verb never reads one relative to its own working folder', what='no folder')
    FakeLibrary.password_in_errors = False

    class Leaky(FakeLibrary):
        def fetch(self, row):
            raise OSError('connection failed for ' + self.user + ' with ' + self.password)
    leak = _ead_run(c, {'factory': Leaky}, call=lambda d, s: V.run(Job(), {'source': 'anslt', 'action': 'take'}, ctx(s, d)))
    c.eq((leak[0].get('ok'), leak[0].get('code'), SECRET[1] in json.dumps(leak[0], default=str) or SECRET[0] in json.dumps(leak[0], default=str), [n for n in leak[1] if n.startswith('sia/')]), (False, 'failed', False, []), 'a library that fails with the secret in its words: the answer is a refusal with the text cleaned and nothing installed', what='leaky')


@case('K779', 'Source profiles, SOG-0745 lot D (7): the profile of Lithuania is in the folder of the profiles — `anslt`, zone lt, taken through the EAD (`intake: [ead]`, no host), personal licence, the reader of the family, and the same declaration as the one the cases of the family use; the index of the screen of the sources names it',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0745 (the ergonomist, 1 Dec 2026): « licence: personal, local, jamais publié ; aucun hôte neuf » — the profile is the only declaration of the source')
def k779(c):
    import json
    _tools()
    from aip import sources
    prof = sources.load().get('anslt')
    c.ok(prof is not None, 'anslt', 'the profile is in the folder and valid (`sources.load`)')
    shown = {k: v for k, v in (prof or {}).items() if k != 'cases'}
    mine = {k: v for k, v in PROFILE.items() if k != 'cases'}
    c.eq(shown, mine, 'the profile of the folder is the one the cases of the family read (nothing is declared twice with a different content)', what='same profile')
    c.eq((prof.get('intake'), prof.get('licence'), 'host' in prof, sources.hand_of(prof['intake'])), (['ead'], 'personal', False, 'only'), 'taken through the EAD, personal, no host', what='way')
    c.eq(sources.problems(), [], 'no profile has a problem', what='problems')
    index = json.loads((ROOT / 'frame' / 'aerodb' / 'sources' / 'index.json').read_text(encoding='utf-8'))
    row = [s for s in index['sources'] if s['id'] == 'anslt']
    c.eq((len(row), row[0]['zone'], row[0]['intake'], row[0]['personal'], row[0]['contents']), (1, 'lt', ['ead'], True, ['points']), 'the index of the screen of the sources names it, with its way in and its contents', what='index')


@case('K782', 'Source profiles, SOG-0745 lot D (8): the list of the cycle (base/cycle) NAMES the sources that the launcher takes (the profiles with `fetch`: Latvia, Norway, Finland) with their presence and the date of the taking, and a set TAKEN THROUGH THE EAD (Lithuania) is a set like a deposit: present, dated by its own dates (the cycle, and the day the pages were taken in `set.inForce.deposited`), never « missing » when it is installed',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0742/0745 (the ergonomist, 1 Dec 2026, through the relay): « base/cycle nomme les sources prises par un profil fetch, avec leur présence et leur date ; la case TÉLÉCHARGÉ redeviendra « ✓ le {d} » » and « Pages prises par EAD le {dep}. Dernier amendement lu : {amd}. » — read from the set installed, never from the page')
def k782(c):
    import json
    import os
    import tempfile
    _tools()
    import regen_jobs
    failed = [] if ('base', 'cycle') in regen_jobs.REGISTRY else regen_jobs.load_verbs()      # idem
    c.ok(failed == [] and ('base', 'cycle') in regen_jobs.REGISTRY, str(failed), 'the launcher loads the verbs')
    fn, check = regen_jobs.REGISTRY[('base', 'cycle')]

    class Job:
        data = {}

        def step(self, *a):
            pass

        def log(self, *a):
            pass

        def cancelled(self):
            return False
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = os.path.join(td, 'data')
        for zone, name in (('lv', 'lgs_lv_enr_20261126.geojson'), ('no', 'avinor_no_enr_20261126.geojson'), ('fi', 'fintraffic_fi_enr_20261126_20261130.geojson'), ('lt', 'anslt_lt_enr_20261126_20261130.geojson')):
            os.makedirs(os.path.join(data, 'sia', 'zones', zone))
            with open(os.path.join(data, 'sia', 'zones', zone, name), 'w', encoding='utf-8') as f:
                json.dump({'type': 'FeatureCollection', 'features': []}, f)
        res = fn(Job(), check({}), {'data': data, 'today': datetime.date(2026, 11, 30), 'secrets': os.path.join(td, 'secrets'), 'downloads': lambda: []})
    items = {i['id']: i for i in res['items']}
    for sid in ('lgs', 'avinor', 'fintraffic'):
        step = items[sid]['steps']['download']
        c.eq((items[sid]['regime'], step['state'], bool(step.get('at'))), ('auto', 'done', True), f'{sid}: a source that the launcher takes is named in the list with its presence and the date of the taking', what=sid)
    lt = items['anslt']
    c.eq((lt['regime'], lt['steps']['download']['state'], lt['steps']['download'].get('cycle'), (lt.get('set') or {}).get('inForce', {}).get('deposited'), (lt.get('set') or {}).get('inForce', {}).get('effective')), ('hand', 'done', '2026-11-26', '2026-11-30', '2026-11-26'),
         'the set taken through the EAD is present, in the cycle of its amendment, and says the day the pages were taken and the amendment read', what='ead')
    # SOG-0764: the set in force of a points-only source taken by the EAD says its route sections — proved NIL, or not read — for the card (the page guesses nothing)
    from route_engine import official

    def sections(*parts, state='published-NIL', published=True):
        return [{'part': x, 'state': state, 'publishedNil': published, 'page': 'ENR ' + x} for x in parts]

    def lt_item(payload, zone_file='anslt_lt_enr_20261126_20261130.geojson', raw=None):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = os.path.join(td, 'data')
            for zone, name in (('lt', zone_file), ('lv', 'lgs_lv_enr_20261126.geojson')):
                os.makedirs(os.path.join(data, 'sia', 'zones', zone))
                with open(os.path.join(data, 'sia', 'zones', zone, name), 'w', encoding='utf-8') as f:
                    f.write(raw) if raw is not None and zone == 'lt' else json.dump(dict({'type': 'FeatureCollection', 'features': []}, **payload), f)
            out = fn(Job(), check({}), {'data': data, 'today': datetime.date(2026, 11, 30), 'secrets': os.path.join(td, 'secrets'), 'downloads': lambda: []})
            nil = 'lt' in official.nil_zones(data)
        its = {i['id']: i for i in out['items']}
        return (its['anslt'].get('set') or {}).get('inForce', {}).get('routeSections', 'absent'), (its['lgs'].get('set') or {}).get('inForce', {}).get('routeSections', 'absent'), nil
    two = lt_item({'routeSections': sections('3.1', '3.2')})
    three = lt_item({'routeSections': sections('3.1', '3.2', '3.3')})
    c.eq((two[0], three[0]), ({'nil': ['3.1', '3.2'], 'unread': ['3.3']}, {'nil': ['3.1', '3.2', '3.3'], 'unread': []}),
         'the card of a points-only set taken by the EAD gets the sections proved NIL and the sections not read, from the pages read (`routeSections` of the set in force)', what='sections')
    c.eq((two[2], three[2]), (False, True), 'the same proof as the official network: the State is official-and-empty (nil_zones) exactly when no section is left unread', what='same proof')
    odd = [lt_item({}), lt_item({'routeSections': 'x'}), lt_item({}, raw='{broken'), lt_item({'routeSections': sections('3.1', '9.9') + sections('3.2', state='published', published=False) + ['x', None, {'part': 7}]})]
    c.eq([o_[0] for o_ in odd], ['absent', 'absent', 'absent', {'nil': ['3.1'], 'unread': ['3.2', '3.3']}],
         'no list, a list that is not one, a file that is not readable: nothing is said (never an exception, never a guess); a section that is not proved NIL, a part outside 3.1-3.3 and a thing that is not a section are not NIL', what='odd sets')
    c.eq(three[1], 'absent', 'a source that is not a points-only source taken by the EAD (Latvia) carries no `routeSections`', what='other sources')
    c.eq((official.route_sections(None, 'zones/lt/x.geojson'), official.route_sections('/nowhere', '../escape.geojson'), official.route_sections('/nowhere', None)), (None, None, None), 'without data, outside data/sia or with no name: None', what='no data')


# Branded English NIL sections and a separate FRA subsection (the Hungarian points-only reading).
# Every page below is invented; no original page, coordinate or point name is used.


def _headed_fixture():
    p = {**PROFILE, 'id': 'invented', 'zone': 'xx', 'country': 'Invented Republic', 'publisher': 'Invented AIS',
         'layout': {'bounds': [40, 50, 10, 30], 'sectionStyle': 'headed', 'pointsPart': '4.4.1'},
         'members': {**PROFILE['members'], 'enr44nil': 'XX_ENR_4_4_en.pdf'}}
    def page(part, n, body, title=None, joined=False):
        owner = 'AIP Invented Republic' + ('12 NOV 2026' if joined else '')
        head = ['Invented AIS', owner, f'ENR {part} - {n}']
        return '\n'.join(head + ([f'ENR {part} {title}'] if title else []) + body + ['12 NOV 2026', 'AIRAC AMDT 012/2026', '12 NOV 2026'])
    titles = {'3.1':'CONVENTIONAL NAVIGATION ROUTES', '3.2':'AREA NAVIGATION ROUTES', '3.3':'OTHER ROUTES', '4.4':'NAME-CODE DESIGNATORS FOR SIGNIFICANT POINTS'}
    m = {role:[page(part,1,['NIL'],titles[part]),page(part,2,['THIS PAGE IS INTENTIONALLY LEFT BLANK'],joined=True)]
         for role,part in [('enr31','3.1'),('enr32','3.2'),('enr33','3.3'),('enr44nil','4.4')]}
    m['enr44'] = [page('4.4.1',1,['AXOPA 460000N','0180000E','Nil (I) FL245-FL660','(E) 9500 FT AMSL-FL245','See also','PANEL chart,'], 'NAME-CODE DESIGNATORS FOR FRA SIGNIFICANT POINTS'),
                  page('4.4.1',2,['AXOPB 460100N','0180000E','Nil Nil No published relevance'])]
    return p,m,page


@case('K899', 'Points-only ENR: branded English NIL/blank pages and a distinct FRA subsection, never Lithuanian assumptions', 'K', static=True, tags=('airways-readers',))
def k899(c):
    import copy
    _tools()
    from aip import common,readers,sets
    R = readers.load('fra_points')
    p,m,page = _headed_fixture()
    packet = common.convert_package(R,p,sets.Rule(p),m,'2026-12-01')
    got=R.read(m,p)
    c.eq((packet[1],packet[2],packet[3]['part'],got['stats']['explicit_nil_relevance']),(2,0,'4.4.1',1),what='actual subsection, no invented routes')
    c.eq([(v['id'],v['fraRelevance']) for v in got['points']],[('AXOPA',['I','E']),('AXOPB',[])],what='published roles, explicit NIL distinct')
    c.eq([(v['part'],v['publishedNil'],v['pages']) for v in packet[3]['routeSections']],[('3.1',True,2),('3.2',True,2),('3.3',True,2)],what='NIL read from every original section')
    changes = [
        ('enr31',0,'NIL','NOT NIL','not-routes'),
        ('enr32',0,'NIL','NIL\nZ901 460000N 0180000E','not-routes'),
        ('enr33',1,'THIS PAGE IS INTENTIONALLY LEFT BLANK','NIL trailing unread text','not-routes'),
        ('enr31',1,'Invented Republic','Another Republic','not-enr'),
        ('enr31',1,'ENR 3.1 - 2','ENR 3.2 - 2','not-enr'),
        ('enr44',1,'12 NOV 2026','31 NOV 2026','no-amendment'),
        ('enr44',0,'AMDT 012/2026','AMDT 012/2025','no-amendment'),
        ('enr44',0,'Nil (I)','Nil unknown','bad-values'),
        ('enr44',1,'AXOPB 460100N','AXOPB invalid','bad-values'),
        ('enr44',1,'AXOPB 460100N','AXOPA 460100N','bad-values')]
    for role,index,old,new,expected in changes:
        bad=copy.deepcopy(m);bad[role][index]=bad[role][index].replace(old,new)
        try:common.convert_package(R,p,sets.Rule(p),bad,'2026-12-01');why='accepted'
        except common.Refusal as e:why=e.reason
        c.eq(why,expected,what='damaged section refused: '+old)
    bad=copy.deepcopy(m);bad['enr44nil']=bad['enr44']
    try:R.identify(bad,p);why='accepted'
    except common.Refusal as e:why=e.reason
    c.eq(why,'not-enr',what='ENR 4.4 cannot silently replace 4.4.1')
    bad=copy.deepcopy(m);bad['enr31'].append(page('3.1',3,['NIL']))
    try:R.identify(bad,p);why='accepted'
    except common.Refusal as e:why=e.reason
    c.eq(why,'not-enr',what='blank inside a section never accepted')
