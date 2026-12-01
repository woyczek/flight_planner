"""Area K - the family FRA_POINTS of the ENR readers (SOG-0745, lot D): a State whose route sections are published NIL and whose ENR 4.4 gives designated points — Lithuania (contract `v1-package`, frame/aerodb/SPEC.md § 5 octies).

The cases of a family are in their own file. The pages of these cases are INVENTED (the shape of a bilingual page, as the user's tool observed it; the names, the positions and the FRA letters made up, nothing copied from an AIP). The profile `anslt` is, for now, the profile of the cases (valid against the schema, way `ead`): it joins the folder of the profiles with the acquisition through the EAD.

Rules covered
  * K771 the contract « points only » of the ergonomist (1 Dec 2026): a profile that gives `airways` still needs a leg (`no-routes`), a profile that gives points ALONE needs at least one point (`no-points`, a new reason of the closed list) and never a leg.
  * K772 what the reader READS and does not declare: the three route sections are listed in the set (`routeSections`) only because their page itself says NIL; a section that is not NIL, a missing one, another State, a page out of sequence are refused with their reason.
  * K773 the points as printed: the FRA letters of a point are kept as printed (`fraRelevance`), a point that does not print them is refused, a position that is not a point of its own, a point outside the box, two positions of one point in conflict.
"""
import datetime
import sys

from lib import ROOT, case

PROFILE = {'id': 'anslt', 'zone': 'lt', 'kind': 'enr', 'publisher': 'Oro navigacija', 'country': 'Lithuania', 'contents': ['points'], 'rank': 'primary', 'cadence': 'airac', 'licence': 'personal', 'intake': ['ead'],
           'members': {'enr31': 'EY_ENR_3_1_en.pdf', 'enr32': 'EY_ENR_3_2_en.pdf', 'enr33': 'EY_ENR_3_3_en.pdf', 'enr44': 'EY_ENR_4_4_en.pdf'},
           'file': 'anslt_lt_enr_{amendment}_{deposit}.geojson', 'reader': 'fra_points', 'layout': {'bounds': [53, 57, 18, 28]}, 'cases': ['K771', 'K772', 'K773']}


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
