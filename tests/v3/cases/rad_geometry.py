"""Area K - the published VOLUMES that a RAD rule names are looked up, bounded, and never promoted to a verdict (`tools/route_engine/rad_geometry.py`; the user's commit a615cfb72 of 2 December 2026, SOG-0770).

An Annex 2B rule can name a volume by its exact published `code` (a FIR, a UIR, a cell of free route). The lookup reads the published base of the States crossed by the flight, bounded per file, per lookup and per flight, and reports what it found — the source cycle and hash, the vertical bounds, the published hours, the activation, the remarks, the contour, the nodes of the flight profile that fall in it. A volume found is still `unverifiable`: no input certifies the accuracy of a boundary or an activation, a missing clock is never H24, and a missing identifier is not a proof that the flight missed the volume.

Rules covered
  * K1065 an exact code gives the hash, the activity, the 3D candidates and the reasons; K1066 a name or a designator of another family is never an alias; K1067 a missing, complex or conditional activity is not H24; K1068 the array of remarks is kept as published; K1069 an incomplete ring or a giant number is no partial geometry.
  * K1070 the natural profile is chosen like the RAD evaluator does, a crossing between two nodes is not a hit; K1071 sectors, a document of another zone and duplicate limits; K1072 the whole-flight assessment says « identified, not qualified »; K1073 a limit relative to the ground is not compared with a flight level.
  * K1074 the limit of the report is explicit; K1075 the read budget is not a claim of missing geometry; K1076 the work limits and the unknown altitudes are reported; K1077 a long official code, and a code looked up once per flight; K1078 the real hook of the engine reads the published file and leaves the review.
"""
import copy
import gzip
import json
import sys
from datetime import datetime
from types import SimpleNamespace

from lib import ROOT, case
from cases.airway_permissions import published, request
from cases.rad_logic import candidate, rad

VOLUME = {'code': 'ZZFRA', 'name': 'INVENTED VOLUME', 'type': 'FRA', 'lower': 'FL100', 'upper': 'FL400',
          'rings': [[[-2, 2], [-2, 8], [2, 8], [2, 2]]], 'hours': ['H24'], 'act': '', 'rem': ''}
LEG = {'start': {'id': 'ABCDE', 'lat': 0, 'lon': 3}, 'end': {'id': 'FGHIJ', 'lat': 0, 'lon': 7},
       'via': 'A1', 'kind': 'AIRWAY', 'altitude_start_ft': 35000, 'altitude_end_ft': 35000, 'alerts': []}
WHEN = datetime(2026, 12, 1, 10)


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from route_engine import engine as E, plan, rad_flight as R, rad_geometry as G
    return E, G, R, plan


def store(root, rows):
    folder = root / 'sia/base/zz/2026-11-26'
    path = folder / 'airspaces.json'
    path.write_text(json.dumps({'schema': 2, 'zone': 'zz', 'cycle': '2026-11-26', 'kind': 'airspaces', 'data': rows}), encoding='utf-8')
    return SimpleNamespace(data_dir=root, zone_prefix={'zz': 'ZZ'}, cycles={'zz': '2026-11-26'}), path


def context(R, leg=None):
    return R.context([copy.deepcopy(LEG if leg is None else leg)], 'ZZAA', 'ZZBB')


def volume_rule(code):
    rule = candidate()
    rule['values'][4:8] = ['', '', '', code]
    return rule


@case('K1065', 'RAD volumes (1): an exact published code loads with the hash of its source, its activity and its 3D candidates — and stays unverifiable, its boundary accuracy not being qualified',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (a615cfb72): `test_exact_published_code_loads_with_hash_hours_and_3d_candidates`, invented published base')
def k1065(c):
    E, G, R, plan = _tools()
    with published() as (root, _nav, _rad, _fra):
        nav, _ = store(root, [VOLUME])
        result = G.VolumeLookup(nav)('ZZFRA', context(R))
        match = result['matches'][0]
        c.eq((result['status'], match['activity'], len(match['source']['sha256']), len(match['profile_node_candidates']), 'boundary-accuracy-unqualified' in match['reasons']),
             ('unverifiable', 'h24', 64, 2, True), 'found and unverifiable; published H24; a SHA256 of the source; the two nodes of the profile inside; the boundary accuracy named as not qualified', what='exact code')


@case('K1066', 'RAD volumes (2): a name, or a designator of the family of another volume, never creates an alias — only the exact published code is found',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (a615cfb72): `test_names_and_nats_style_designators_never_create_aliases`, invented published base')
def k1066(c):
    E, G, R, plan = _tools()
    with published() as (root, _nav, _rad, _fra):
        nav, _ = store(root, [dict(VOLUME, code='ZZSFRA', name='ZZFRA')])
        lookup = G.VolumeLookup(nav)
        c.eq((lookup('ZZFRA', context(R))['status'], bool(lookup('ZZSFRA', context(R))['matches'])), ('missing', True), 'the name of a volume is not its code; its own code is found', what='aliases')


@case('K1067', 'RAD volumes (3): a missing, complex or conditional activity is NOT H24 — hours missing, HX, NOTAM, a conditional remark, hours that are not H24, an activation missing: unread, with the reason',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (a615cfb72): `test_missing_complex_and_conditional_activity_is_not_h24`, invented published base')
def k1067(c):
    E, G, R, plan = _tools()
    changes = ({'hours': None}, {'hours': ['HX']}, {'hours': ['H24'], 'act': 'NOTAM'}, {'hours': ['H24'], 'rem': 'CONDITIONAL'}, {'hours': ['08:00-20:00']}, {'act': None})
    got = []
    with published() as (root, _nav, _rad, _fra):
        for change in changes:
            nav, _ = store(root, [dict(VOLUME, **change)])
            match = G.VolumeLookup(nav)('ZZFRA', context(R))['matches'][0]
            got.append((match['activity'], 'activation-unread' in match['reasons']))
    c.eq(got, [('unread', True)] * len(changes), 'none of the six is read as H24, each says that its activation is unread', what='activity')


@case('K1068', 'RAD volumes (4): the published array of remarks is preserved — an empty array keeps H24, a conditional remark makes the activity unread and is kept as it was published',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (a615cfb72): `test_published_remark_array_is_preserved`, invented published base')
def k1068(c):
    E, G, R, plan = _tools()
    with published() as (root, _nav, _rad, _fra):
        nav, _ = store(root, [dict(VOLUME, rem=[])])
        first = G.VolumeLookup(nav)('ZZFRA', context(R))['matches'][0]
        nav, _ = store(root, [dict(VOLUME, rem=['CONDITIONAL'])])
        second = G.VolumeLookup(nav)('ZZFRA', context(R))['matches'][0]
        c.eq(((first['activity'], first['rem']), (second['activity'], second['rem'])), (('h24', []), ('unread', ['CONDITIONAL'])), 'no remark: H24 and an empty array; a conditional remark: unread and kept', what='remarks')


@case('K1069', 'RAD volumes (5): an incomplete ring and a giant number are not a partial geometry — no vertex, no candidate, the reason says it',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (a615cfb72): `test_incomplete_rings_and_giant_numbers_are_not_partial_geometry`, invented published base')
def k1069(c):
    E, G, R, plan = _tools()
    got = []
    with published() as (root, _nav, _rad, _fra):
        for rings in ([VOLUME['rings'][0], [[0, 0], [1, 1]]], [[[0, 0], [1, 10 ** 400], [2, 2]]]):
            nav, _ = store(root, [dict(VOLUME, rings=rings)])
            match = G.VolumeLookup(nav)('ZZFRA', context(R))['matches'][0]
            got.append((match['vertices'], match['profile_node_candidates'], 'incomplete-contour' in match['reasons']))
    c.eq(got, [(0, [], True)] * 2, 'a ring of two points, a number of 400 digits: the whole volume is refused as geometry', what='rings')


@case('K1070', 'RAD volumes (6): the profile altitude follows the natural choice of the RAD evaluator, and a segment that crosses the volume between its two nodes is NOT a hit (no hit does not prove a miss)',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (a615cfb72): `test_profile_altitude_natural_choice_and_crossing_between_nodes`, invented published base')
def k1070(c):
    E, G, R, plan = _tools()
    with published() as (root, _nav, _rad, _fra):
        nav, _ = store(root, [VOLUME])
        lookup = G.VolumeLookup(nav)
        leg = copy.deepcopy(LEG)
        leg.update(altitude_start_ft=5000, altitude_end_ft=5000, natural_start_ft=35000, natural_end_ft=35000)
        flown = lookup('ZZFRA', context(R, leg))['matches'][0]['profile_node_candidates']
        natural = lookup('ZZFRA', R.context([leg], 'ZZAA', 'ZZBB', natural=True))['matches'][0]['profile_node_candidates']
        crossing_leg = copy.deepcopy(LEG)
        crossing_leg['start']['lon'] = 0
        crossing_leg['end']['lon'] = 10
        crossing = lookup('ZZFRA', context(R, crossing_leg))
        c.eq((flown, len(natural), crossing['matches'][0]['profile_node_candidates'], crossing['status']), ([], 2, [], 'unverifiable'),
             'at the flown altitude (5000 ft) the nodes are below the volume; at the natural one (FL350) they are inside; a leg across the volume with both nodes outside gives no candidate', what='profile')


@case('K1071', 'RAD volumes (7): sectors, the document of another zone and a duplicate of the limit are refused — a sector is no volume, another zone owns nothing, over 16 records the budget says so',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (a615cfb72): `test_sectors_wrong_document_ownership_and_duplicate_limits`, invented published base')
def k1071(c):
    E, G, R, plan = _tools()
    with published() as (root, _nav, _rad, _fra):
        nav, path = store(root, [dict(VOLUME, type='SECTOR'), {'type': []}])
        first = G.VolumeLookup(nav)('ZZFRA', context(R))['status']
        nav, path = store(root, [VOLUME] * (G.MAX_MATCHES + 1))
        second = G.VolumeLookup(nav)('ZZFRA', context(R))['reason']
        document = json.loads(path.read_text(encoding='utf-8'))
        document['zone'] = 'other'
        path.write_text(json.dumps(document), encoding='utf-8')
        third = G.VolumeLookup(nav)('ZZFRA', context(R))['status']
        c.eq((first, second, third), ('missing', 'match-budget', 'missing'), 'a sector and a malformed row: missing; one record too many: the match budget; a file whose zone is another: missing', what='ownership')


@case('K1072', 'RAD volumes (8): the assessment of the whole flight says that the volume is IDENTIFIED and not qualified — no finding, the code in the report, the review kept',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (a615cfb72): `test_whole_flight_assessment_reports_present_but_unqualified`, invented published base')
def k1072(c):
    E, G, R, plan = _tools()
    with published() as (root, _nav, _rad, _fra):
        nav, _ = store(root, [VOLUME])
        rule = volume_rule('ZZFRA')
        summary = R.evaluate(rad(E), [copy.deepcopy(LEG)], 'ZZAA', 'ZZBB', WHEN, [rule], {'ABCDE', 'FGHIJ'}, 350, volume_lookup=G.VolumeLookup(nav))
        c.eq((summary['findings'], summary['volume_targets'][0]['code'], 'identifié' in rule['assessment'], 'aucun polygone' in rule['assessment'], summary['review_conditions']),
             ([], 'ZZFRA', True, False, 1), 'no finding; the volume is reported; the text says identified; it no longer says « no polygon »; one condition stays to review', what='assessment')


@case('K1073', 'RAD volumes (9): a vertical limit relative to the ground is not compared with a flight level — the lower limit is unread, the datum is named, no candidate',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (a615cfb72): `test_ground_relative_limits_do_not_compare_with_flight_level`, invented published base')
def k1073(c):
    E, G, R, plan = _tools()
    with published() as (root, _nav, _rad, _fra):
        nav, _ = store(root, [dict(VOLUME, lower='1000 ft ASFC')])
        match = G.VolumeLookup(nav)('ZZFRA', context(R))['matches'][0]
        c.eq((match['lower_ft'], 'vertical-datum-unread' in match['reasons'], match['profile_node_candidates']), (None, True, []), '1000 ft above the ground is no height above the sea: nothing is compared', what='datum')


@case('K1074', 'RAD volumes (10): the limit of the report is explicit — 257 rules naming a volume: 256 looked up and reported, the report says it is limited, the 257 conditions stay to review',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (a615cfb72): `test_flight_volume_report_limit_is_explicit`, invented rules')
def k1074(c):
    E, G, R, plan = _tools()
    rules = []
    for i in range(257):
        rule = volume_rule(f'ZZF{i:03d}')
        rule['id'] = f'ZZ9{i:03d}'
        rule['values'][3] = rule['id']
        rules.append(rule)
    called = []

    def lookup(code, ctx):
        called.append(code)
        return {'code': code, 'status': 'missing', 'matches': []}
    result = R.evaluate(rad(E), [copy.deepcopy(LEG)], 'ZZAA', 'ZZBB', WHEN, rules, {'ABCDE', 'FGHIJ'}, 350, volume_lookup=lookup)
    c.eq((len(called), len(result['volume_targets']), result['volume_targets_limited'], result['review_conditions']), (256, 256, True, 257), '256 lookups, 256 reported, the limit said, 257 to review', what='limit')


@case('K1075', 'RAD volumes (11): a source that the read budget stops is not a claim of missing geometry — the reason is the budget, with no match',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (a615cfb72): `test_source_read_budget_is_not_a_missing_geometry_claim`, invented published base')
def k1075(c):
    E, G, R, plan = _tools()
    with published() as (root, _nav, _rad, _fra):
        nav, _ = store(root, [VOLUME])
        lookup = G.VolumeLookup(nav)
        lookup.source_bytes = 0
        result = lookup('ZZFRA', context(R))
        c.eq((result['reason'], result['matches']), ('source-read-budget', []), 'nothing was read: the answer is the budget, not « missing »', what='budget')


@case('K1076', 'RAD volumes (12): the work limits and the unknown altitudes are reported — the shape work, the point work (the scan is said limited) and two nodes with no altitude',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (a615cfb72): `test_work_limits_and_unknown_altitude_are_reported`, invented published base')
def k1076(c):
    E, G, R, plan = _tools()
    with published() as (root, _nav, _rad, _fra):
        nav, _ = store(root, [VOLUME])
        lookup = G.VolumeLookup(nav)
        lookup.shape_work = [0]
        first = lookup('ZZFRA', context(R))['matches'][0]
        lookup = G.VolumeLookup(nav)
        lookup.point_work = [0]
        second = lookup('ZZFRA', context(R))['matches'][0]
        ctx = context(R)
        ctx['alt_nodes'] = [None, None]
        third = G.VolumeLookup(nav)('ZZFRA', ctx)['matches'][0]
        c.eq((('geometry-work-budget' in first['reasons'], first['profile_scan_limited']), (second['profile_scan_limited'], second['profile_node_candidates']), third['unread_profile_nodes']),
             ((True, True), (True, []), 2), 'the shape budget, the point budget, the two nodes without altitude: each said, none promoted', what='work')


@case('K1077', 'RAD volumes (13): a long official volume code (ten characters) is found, and a code named by two rules is looked up ONCE per flight',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (a615cfb72): `test_long_official_volume_code_and_same_code_lookup_once_per_flight`, invented published base')
def k1077(c):
    E, G, R, plan = _tools()
    with published() as (root, _nav, _rad, _fra):
        code = 'ZZCTRLFRAX'
        nav, _ = store(root, [dict(VOLUME, code=code)])
        rules = [volume_rule(code), volume_rule(code)]
        for i, rule in enumerate(rules):
            rule['id'] = f'ZZ900{i}'
            rule['values'][3] = rule['id']
        lookup = G.VolumeLookup(nav)
        summary = R.evaluate(rad(E), [copy.deepcopy(LEG)], 'ZZAA', 'ZZBB', WHEN, rules, {'ABCDE', 'FGHIJ'}, 350, volume_lookup=lookup)
        c.eq((lookup.looked_up, len(summary['volume_targets']), all('identifié' in r['assessment'] for r in rules)), (1, 1, True), 'one lookup, one target in the report, both rules say identified', what='once')


@case('K1078', 'RAD volumes (14): the real hook of the engine (`plan.compute`) reads the published file, reports the matches and leaves the review — the verdict is never « conform »',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (a615cfb72): `test_real_engine_hook_reads_published_json_without_removing_review`, invented published base')
def k1078(c):
    E, G, R, plan = _tools()
    with published() as (root, _nav, rad_file, fra_file):
        store(root, [VOLUME])
        with gzip.open(rad_file, 'rt', encoding='utf-8') as stream:
            books = json.load(stream)
        row = candidate()
        row['values'][4:8] = ['', '', '', 'ZZFRA']
        books[0]['sheets']['Annex 2B'] = [{'row': 2, 'v': row['values']}]
        with gzip.open(rad_file, 'wt', encoding='utf-8') as stream:
            json.dump(books, stream)
        result = plan.compute(request(), str(root), str(rad_file), str(fra_file))['primary']
        c.eq((bool(result['rad_summary']['volume_targets'][0]['matches']), any(r.get('code') == 'rad_unread' for r in result['unverifiable']), result['verdict'] != 'conform'),
             (True, True, True), 'the volume is found through the engine, the unread RAD stays in the review, the verdict is not conform', what='hook')
