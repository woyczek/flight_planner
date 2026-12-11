"""Area K - the three-valued logic of the RAD conditions: an unknown atom no longer hides a false conjunct (`tools/route_engine/rad_flight.py`; taken from the user's own commit 69f930642 of 1 December 2026, SOG-0770).

The unknown-level or equipment guard belongs to each atom of a condition, not to the whole expression, so that the three-valued AND and EXC conclude when the other facts suffice (FALSE AND UNKNOWN is FALSE; TRUE AND UNKNOWN stays UNKNOWN). The cases are the user's offline witnesses, kept as they were written (the same invented data and expected values), moved from `tests/test_rad_logic.py` to the frame of the suite: the airports, the points and the space are INVENTED (`ZZAA`, `ZZBB`, `ABCDE`, `ZZFRA`).

Rules covered
  * K1018 a false conjunct decides in either order; K1019 a true conjunct does not decide an unknown level or equipment; K1020 an exception can be false without the unknown vertical data; K1021 numbered alternatives keep the three-valued logic; K1022 implicit connectors, airport shorthand, unconsumed lists, OR notation and unbalanced parentheses stay unread; K1023 the known level atoms keep their behaviour; K1024 the check of a whole flight and the static blocks agree.
  * K371 (in `aerodb.py`) is extended by the user's commit; the fixture of K520 now uses a genuinely unknown branch.
"""
import copy
import sys
from datetime import datetime

from lib import ROOT, case


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from route_engine import engine as E, rad_flight as R
    return E, R


def rad(E):
    value = E.Rad.__new__(E.Rad)
    value.groups = {'EXAMPLE_GROUP': '(ZZCC, ZZDD)'}
    value._match = {}
    value.book = {'sheets': {'Annex 2B': []}}
    value.active = lambda row: True
    return value


def candidate(mode='NOT', condition='DEP ZZCC & ABV FL265 IN ZZFRA'):
    cells = [''] * 17
    cells[3:10] = ['ZZ9001', 'A1', 'ABCDE', 'FGHIJ', '', mode + ' AVBL FOR TFC\n' + condition, 'H24']
    return {'id': 'ZZ9001', 'row': 2, 'sheet': 'Annex 2B', 'values': cells, 'assessment': 'À interpréter'}


def scene():
    E, R = _tools()
    return R, rad(E), {'dep': 'ZZAA', 'arr': 'ZZBB', 'all': {'ABCDE', 'FGHIJ'}, 'points': {'ABCDE', 'FGHIJ'}, 'fl': 350}


@case('K1018', 'RAD logic (1): a false conjunct decides, in either order, whatever the unknown atom is (a level in a space, a flight level reference, an aircraft or a navigation specification unknown, a level with no reference)',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 69f930642): `test_false_conjunct_decides_in_either_order`, invented data')
def k918(c):
    R, rd, ctx = scene()
    got = {}
    for unknown in ('ABV FL265 IN ZZFRA', 'RFL BLW FL195 IN ZZFRA', 'ACFT UNKNOWN', 'PBN UNKNOWN', 'ABOVE FL200'):
        for text in ('DEP ZZCC & ' + unknown, unknown + ' & DEP ZZCC'):
            got[text] = R.condition(text, ctx, rd)
    c.eq(set(got.values()), {False}, 'a false conjunct (the departure is not ZZCC) makes the whole condition false, the unknown atom before or after it', what=f'{len(got)} conditions')


@case('K1019', 'RAD logic (2): a TRUE conjunct does not decide an unknown level or equipment — the condition stays unknown',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 69f930642): `test_true_conjunct_does_not_decide_unknown_level_or_equipment`, invented data')
def k919(c):
    R, rd, ctx = scene()
    got = []
    for atom in ('ABV FL265 IN ZZFRA', 'ACFT UNKNOWN', 'PBN UNKNOWN'):
        got += [R.condition('DEP ZZAA & ' + atom, ctx, rd), R.condition(atom, ctx, rd)]
    c.eq(got, [None] * 6, 'TRUE AND UNKNOWN is UNKNOWN, and an unknown atom alone is UNKNOWN', what='undecided')


@case('K1020', 'RAD logic (3): an exception can be decided without the unknown vertical data (its arrival condition is false) and stays unknown when it cannot be',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 69f930642): `test_exception_can_be_false_without_unknown_vertical_data`, invented data')
def k920(c):
    R, rd, ctx = scene()
    c.eq((R.condition('EXC ARR EXAMPLE_GROUP & ABV FL265 IN ZZFRA', ctx, rd), R.condition('DEP ZZCC EXC ABV FL265 IN ZZFRA', ctx, rd), R.condition('DEP ZZAA EXC ARR ZZBB & ABV FL265 IN ZZFRA', ctx, rd)),
         (True, False, None), 'an exception whose arrival condition is false cannot apply, whatever its unread vertical term; one whose arrival is true stays unknown', what='exceptions')


@case('K1021', 'RAD logic (4): numbered alternatives keep the three-valued logic (false in the first, unknown in the first and false in the second, true by the second)',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 69f930642): `test_numbered_alternatives_preserve_three_valued_logic`, invented data')
def k921(c):
    R, rd, ctx = scene()
    c.eq((R.condition('1. DEP ZZCC & ABV FL265 IN ZZFRA 2. ARR ZZDD', ctx, rd), R.condition('1. DEP ZZAA & ABV FL265 IN ZZFRA 2. ARR ZZDD', ctx, rd), R.condition('1. DEP ZZAA & ABV FL265 IN ZZFRA 2. ARR ZZBB', ctx, rd)),
         (False, None, True), 'the alternatives are combined by the same logic', what='alternatives')


@case('K1022', 'RAD logic (5): implicit connectors, airport shorthand, unconsumed list markers, OR notation, unbalanced parentheses and an over-long condition stay UNREAD — an unread list is never flattened into an AND',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 69f930642): `test_implicit_connectors_and_airport_shorthand_stay_unread`, invented data')
def k922(c):
    R, rd, ctx = scene()
    texts = ('DEP ZZCC VIA ABCDE', 'ARR ZZCC/CD', 'DEP ZZCC UNKNOWN PROSE', 'ABV FL075 A. DEP ZZCC & VIA ABCDE B. ARR ZZDD', '2. DEP ZZCC & ABV FL265 IN ZZFRA',
             'DEP ZZCC & ABV FL265 IN ZZFRA OR ARR ZZBB', 'DEP ZZCC) & ABV FL265 IN ZZFRA', 'DEP ZZCC & (ABV FL265 IN ZZFRA')
    got = [R.condition(t, ctx, rd) for t in texts] + [R.condition('DEP ZZCC & ' + 'X' * (R.MAX_CONDITION + 1), ctx, rd)]
    c.eq(got, [None] * 9, 'each of them is undecided', what='unread')


@case('K1023', 'RAD logic (6): the known level atoms and the boundary behaviour stay the same (above FL300 true, below false, equal to the level undecided)',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 69f930642): `test_known_level_atoms_and_boundary_behaviour_stay_the_same`, invented data')
def k923(c):
    R, rd, ctx = scene()
    c.eq((R.condition('DEP ZZAA & RFL ABV FL300', ctx, rd), R.condition('DEP ZZAA & RFL BLW FL300', ctx, rd), R.condition('DEP ZZAA & RFL ABV FL350', ctx, rd)), (True, False, None), 'the requested level against FL300 and FL350 (the level itself)', what='levels')


@case('K1024', 'RAD logic (7): the check of a whole flight and the static blocks agree (a NOT AVBL rule gives no violation, an ONLY AVBL rule gives one)',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 69f930642): `test_whole_flight_check_and_static_blocks_agree`, invented data')
def k924(c):
    R, rd, ctx = scene()
    leg = {'start': {'id': 'ABCDE'}, 'end': {'id': 'FGHIJ'}, 'via': 'A1', 'kind': 'AIRWAY', 'altitude_start_ft': 35000, 'altitude_end_ft': 35000, 'alerts': []}
    got = {}
    for mode, violations in (('NOT', 0), ('ONLY', 1)):
        rule = candidate(mode)
        summary = R.evaluate(rd, [copy.deepcopy(leg)], 'ZZAA', 'ZZBB', datetime(2026, 12, 1, 10), [rule], {'ABCDE', 'FGHIJ'}, 350)
        rd.book['sheets']['Annex 2B'] = [{'row': 2, 'v': rule['values']}]
        got[mode] = (summary['evaluated_conditions'], len(summary['findings']), len(R.static_blocks(rd, 'ZZAA', 'ZZBB')), violations)
    c.eq(got, {'NOT': (1, 0, 0, 0), 'ONLY': (1, 1, 1, 1)}, 'one condition evaluated, the findings of the flight and the static blocks give the expected number of violations', what='agreement')


@case('K1025', 'RAD/FRA rules reading, SOG-0771: the answer of the calculation and of the check carries `rad.reading`, an integer equal to the constant `RULES_READING` of the engine (a positive integer, incremented at each change of the reading of the RAD/FRA rules that can change a verdict; SOG-0770 is 1) — and nothing without a RAD book',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0771 (the ergonomist, 1 Dec 2026, on the finding of Features): « aucun numéro existant ne change avec le moteur : une constante RULES_READING, renvoyée dans rad.reading, un entier ; l\'ergonome l\'accepte s\'il n\'y en a aucune autre »')
def k1025(c):
    _tools()
    from route_engine import rules_reading, view
    reading = rules_reading.RULES_READING
    c.eq((type(reading) is int, reading >= 1), (True, True), 'the constant is a positive integer (not a boolean)', what='constant')
    plan = lambda **extra: {'primary': dict({'ok': False, 'error': 'invented', 'rad_source': {'title': 'Invented RAD', 'start': '2026-11-26'}, 'rad_summary': {}, 'rad': []}, **extra)}
    got = {}
    for mode in ('calculate', 'validate'):
        answer = view.to_view(plan(), {'fl': 350, 'mode': mode})
        got[mode] = (answer['rad'] or {}).get('reading')
    c.eq(got, {'calculate': reading, 'validate': reading}, 'the answer of the calculation and the answer of the check say the reading of the rules, an integer equal to the constant', what='rad.reading')
    c.eq((view.to_view({'primary': {'ok': False, 'error': 'invented'}}, {'fl': 350, 'mode': 'validate'})['rad'], type(got['validate']) is int), (None, True), 'without a RAD book `rad` stays null (no reading is said), and the reading is an integer', what='no RAD book')


def hscene():
    """The scene of the shared-prefix cases: invented airports and points, a level for each point; `check(text)` reads one condition on a copy of the scene."""
    R, rd, ctx = scene()
    ctx['alt'] = {'ABCDE': 35000, 'FGHIJ': 35000}

    def check(text, **change):
        value = copy.deepcopy(ctx)
        value.update(change)
        return R.condition(text, value, rd)
    return R, rd, ctx, check


HLEG = {'start': {'id': 'ABCDE'}, 'end': {'id': 'FGHIJ'}, 'via': 'A1', 'kind': 'AIRWAY', 'altitude_start_ft': 35000, 'altitude_end_ft': 35000, 'alerts': []}


@case('K1057', 'RAD hierarchy (1): one explicit ARR / DEP prefix is shared by the sequential A. / B. alternatives that follow it — the airport decides when it is false, the alternatives decide when it is true',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (1b9efeefd, 1 Dec 2026): `test_shared_prefix_and_alternative_leaves`, invented data')
def k1057(c):
    R, rd, ctx, check = hscene()
    got = [check('1. ARR ZZBB A. VIA ABCDE B. VIA OTHER'), check('1. ARR ZZCC A. VIA ABCDE B. VIA OTHER'), check('DEP ZZAA A. VIA OTHER B. VIA THIRD'),
           check('ARR/DEP ZZAA A. VIA OTHER B. VIA ABCDE'), check('DEP/ARR EXAMPLE_GROUP A. VIA ABCDE B. VIA OTHER')]
    c.eq(got, [True, False, False, True, False], 'the true prefix keeps the true alternative; a false prefix is false whatever the leaves; the prefix is read as an airport, a pair or a group', what='shared prefix')


@case('K1058', 'RAD hierarchy (2): an unknown leaf stays unknown, a false prefix still decides, a true leaf still decides (the three-valued logic is kept above the alternatives)',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (1b9efeefd): `test_unknown_leaf_and_false_prefix_keep_three_valued_logic`, invented data')
def k1058(c):
    R, rd, ctx, check = hscene()
    got = [check('ARR ZZBB A. PBN UNKNOWN B. VIA OTHER'), check('ARR ZZCC A. PBN UNKNOWN B. VIA OTHER'), check('ARR ZZBB A. PBN UNKNOWN B. VIA ABCDE'), check('ARR ZZBB A. PBN UNKNOWN B. FLT-TYPE (M)')]
    c.eq(got, [None, False, True, None], 'unknown with a false other leaf; false by the prefix; true by the other leaf; unknown with two unread leaves', what='three-valued')


@case('K1059', 'RAD hierarchy (3): the profile-level lists and the exact boundary — below FL245 on one list, above on the other; a level exactly on the boundary or no level is unknown',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (1b9efeefd): `test_profile_level_lists_and_exact_boundary`, invented data')
def k1059(c):
    R, rd, ctx, check = hscene()
    text = '1. ARR ZZBB A. VIA (ABCDE, FGHIJ) & BLW FL245 AT (ABCDE, FGHIJ) B. VIA (OTHER, THIRD) & ABV FL245 AT (OTHER, THIRD)'
    got = [check(text)]
    for alt in ({'ABCDE': 24000, 'FGHIJ': 35000}, {'ABCDE': 24500, 'FGHIJ': 35000}, {}):
        got.append(check(text, alt=alt))
    c.eq(got, [False, True, None, None], 'all above: false; one point below: true; one point exactly on FL245: unknown; no level at all: unknown', what='levels')


@case('K1060', 'RAD hierarchy (4): numbered parents keep their own prefixes — each « 1. » / « 2. » shares its own airport with its own children',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (1b9efeefd): `test_numbered_parents_keep_their_own_prefixes`, invented data')
def k1060(c):
    R, rd, ctx, check = hscene()
    text = '1. ARR ZZCC A. VIA ABCDE B. VIA OTHER 2. DEP ZZAA A. VIA THIRD B. VIA FGHIJ'
    c.eq((check(text), check(text, dep='ZZDD')), (True, False), 'true by the second parent (departure ZZAA, the point FGHIJ); false when the departure is another', what='parents')


@case('K1061', 'RAD hierarchy (5): a malformed or unsupported scope stays unread — a gap or a repeat in the labels, an empty child, I) / II), EXC, OR, AND-THEN, a leading level, no prefix, an unbalanced parenthesis',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (1b9efeefd): `test_malformed_and_unsupported_scopes_stay_unread`, invented data')
def k1061(c):
    R, rd, ctx, check = hscene()
    texts = ['ARR ZZCC A. VIA ABCDE C. VIA OTHER', 'ARR ZZCC B. VIA ABCDE C. VIA OTHER', 'ARR ZZCC A. VIA ABCDE B.', 'ARR ZZCC A. VIA ABCDE B. VIA OTHER A. VIA THIRD',
             'ARR ZZCC A. VIA ABCDE B. VIA OTHER I) VIA THIRD II) VIA LAST', 'ARR ZZCC A. VIA ABCDE B. VIA OTHER EXC DEP ZZAA', 'ARR ZZCC A. VIA ABCDE B. VIA OTHER OR DEP ZZAA',
             'ABV FL075 A. DEP ZZCC & VIA ABCDE B. ARR ZZDD', 'VIA ABCDE AND-THEN A. VIA FGHIJ B. VIA OTHER', 'A. VIA ABCDE B. VIA FGHIJ', 'ARR ZZCC) A. VIA ABCDE B. VIA OTHER']
    c.eq({t: check(t) for t in texts}, {t: None for t in texts}, f'{len(texts)} structures that the form does not cover are all unknown: nothing is read into them', what='unread')


@case('K1062', 'RAD hierarchy (6): the check of a flight and the static blocks agree on a shared prefix (a NOT rule gives one violation, an ONLY rule none)',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (1b9efeefd): `test_known_not_only_violations_and_static_blocks_agree`, invented data')
def k1062(c):
    R, rd, ctx, check = hscene()
    got = {}
    for mode, expected in (('NOT', 1), ('ONLY', 0)):
        rule = candidate(mode, '1. DEP ZZAA A. ARR ZZBB B. ARR ZZDD')
        summary = R.evaluate(rd, [copy.deepcopy(HLEG)], 'ZZAA', 'ZZBB', datetime(2026, 12, 1, 10), [rule], {'ABCDE', 'FGHIJ'}, 350)
        rd.book['sheets']['Annex 2B'] = [{'row': 2, 'v': rule['values']}]
        got[mode] = (len(summary['findings']), len(R.static_blocks(rd, 'ZZAA', 'ZZBB')), expected)
    c.eq(got, {'NOT': (1, 1, 1), 'ONLY': (0, 0, 0)}, 'the findings of the flight and the static blocks give the same number of violations', what='agreement')


@case('K1063', 'RAD hierarchy (7): the size bound and the deeper scopes stay unread — a child longer than the bound, an unopened or unclosed parenthesis, a second numbered level after the children',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (1b9efeefd): `test_size_bound_and_unsupported_deeper_scopes`, invented data')
def k1063(c):
    R, rd, ctx, check = hscene()
    texts = ['ARR ZZCC A. VIA ABCDE B. ' + 'X' * R.MAX_CONDITION, 'ARR ZZCC A. VIA (ABCDE B. VIA OTHER', 'ARR ZZCC A. VIA ABCDE B. VIA OTHER)', 'ARR ZZCC A. VIA ABCDE B. VIA OTHER 1. DEP ZZAA 2. ARR ZZBB']
    c.eq([check(t) for t in texts], [None] * 4, 'each one is unknown, the long one without being read', what='bounds')


@case('K1064', 'RAD hierarchy (8): a COMPULSORY rule whose condition shares an airport prefix is decided for the whole flight — one condition evaluated, no finding, no « À interpréter » left',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the FRA branch (1b9efeefd): `test_whole_flight_compulsory_condition_is_decided`, invented data')
def k1064(c):
    R, rd, ctx, check = hscene()
    rule = candidate()
    rule['values'][8] = 'COMPULSORY FOR TFC\n1. ARR ZZCC A. VIA ABCDE & BLW FL245 AT ABCDE B. VIA FGHIJ & ABV FL245 AT FGHIJ'
    summary = R.evaluate(rd, [copy.deepcopy(HLEG)], 'ZZAA', 'ZZBB', datetime(2026, 12, 1, 10), [rule], {'ABCDE', 'FGHIJ'}, 350)
    c.eq((summary['evaluated_conditions'], summary['findings'], 'interpréter' in rule['assessment']), (1, [], False), 'the condition is evaluated (true by the second child), nothing is found, the rule is no longer « to interpret »', what='compulsory')


@case('K1686', 'RAD forms (1), SOG-0915: « ONLY AVBL AND COMPULSORY FOR TFC » (EG2822, refused by the Eurocontrol validator) is a rule of its own — the route is allowed only for the traffic of the condition AND that traffic must take it: flown without the condition, or the condition met and not flown, is an infraction; both or neither is not',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0915 lot of 12 December (relay decision (1)): the third validation of the user (LFPO-BIKF FL380) refused EG2822M; the mode was read as « syntax unknown » and the rule stayed « à interpréter »; invented data')
def k1686(c):
    R, rd, ctx = scene()
    got = {}
    for flown in (True, False):
        for condition in ('ARR ZZBB', 'ARR ZZCC'):
            rule = candidate()
            rule['values'][8] = 'ONLY AVBL AND COMPULSORY FOR TFC' + chr(10) + condition
            leg = copy.deepcopy(HLEG)
            leg['via'] = 'A1' if flown else 'A2'
            summary = R.evaluate(rd, [leg], 'ZZAA', 'ZZBB', datetime(2026, 12, 1, 10), [rule], {'ABCDE', 'FGHIJ'}, 350)
            got[(flown, condition)] = (summary['evaluated_conditions'], len(summary['findings']))
    c.eq(got, {(True, 'ARR ZZBB'): (1, 0), (True, 'ARR ZZCC'): (1, 1), (False, 'ARR ZZBB'): (1, 1), (False, 'ARR ZZCC'): (1, 0)},
         'decided in all four cases; flown and the condition met: no finding; flown and the condition not met: one; not flown and the condition met: one (compulsory); neither: none', what='four combinations')


@case('K1684', 'RAD forms (2), SOG-0915: a target of several points « A/B/C » (EG3182, refused by the Eurocontrol validator; « A / B » with spaces too) is read — the rule applies as soon as the route touches one of them; none touched and all known: not applicable; none touched and a name unknown (maybe a space): left to interpret; more than sixteen: not read',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0915 lot of 12 December (relay decision (1)): the third validation of the user refused EG3182A (« BESGA/DEVBI/BARKU »); the target was not a point and the rule stayed « à interpréter »; invented data')
def k1684(c):
    R, rd, ctx = scene()
    known = {'ABCDE', 'FGHIJ', 'KKKKK', 'LLLLL'}
    got = {}
    for text in ('ABCDE/KKKKK', 'KKKKK / ABCDE', 'KKKKK/LLLLL', 'KKKKK/QQQQQ', 'QQQQQ/ABCDE'):
        rule = candidate()
        rule['values'][4:8] = ['', '', '', text]
        rule['values'][8] = 'NOT AVBL FOR TFC' + chr(10) + 'ARR ZZBB'
        summary = R.evaluate(rd, [copy.deepcopy(HLEG)], 'ZZAA', 'ZZBB', datetime(2026, 12, 1, 10), [rule], known, 350)
        got[text] = (summary['evaluated_conditions'], len(summary['findings']))
    c.eq(got, {'ABCDE/KKKKK': (1, 1), 'KKKKK / ABCDE': (1, 1), 'KKKKK/LLLLL': (1, 0), 'KKKKK/QQQQQ': (0, 0), 'QQQQQ/ABCDE': (1, 1)},
         'a touched point applies the rule (one finding); two known points not touched: decided, nothing found; an unknown name with none touched: not decided', what='point lists')
    c.eq((R.slash_points('A1/B22'), R.slash_points('A/B'), R.slash_points('EGPXFIR/EGPXUIR (X)'), R.slash_points('/'.join(['PT%03d' % n for n in range(17)])), R.slash_points('ABCDE')), (['A1', 'B22'], None, None, None, None),
         'the list: two to sixteen names of two to eight characters; a single name, a name of one character, any other word, more than sixteen: not read', what='slash_points')


@case('K1685', 'RAD forms (3), SOG-0915: a parenthesis left open in the PUBLISHED text of a rule (EG2880 « ARR (BELFAST_GROUP, EGNS ») is said to be a fault of the source, never closed by guess — the rule stays « to interpret », its stall code and its line name the fault; a rule undecided for another reason keeps its own code',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0915 lot of 12 December (relay decision (1)): the third validation of the user refused EG2880A; the engine said « condition undecided » as for any unread form; invented data')
def k1685(c):
    R, rd, ctx = scene()
    import route_engine.rad_diagnostics as D
    got = {}
    for text in ('ARR (ZZBB, ZZCC', 'ARR ZZBB) & VIA ABCDE', 'ARR ZZBB & PBN UNKNOWN', 'ARR (ZZBB, ZZCC)'):
        rule = candidate()
        rule['values'][8] = 'NOT AVBL FOR TFC' + chr(10) + text
        with D.capture() as cap:
            summary = R.evaluate(rd, [copy.deepcopy(HLEG)], 'ZZAA', 'ZZBB', datetime(2026, 12, 1, 10), [rule], {'ABCDE', 'FGHIJ'}, 350)
        codes = sorted(v['code'] for v in (cap.get('rules') or {}).values())
        got[text] = (codes, summary['evaluated_conditions'], 'faute de la source' in rule['assessment'])
    c.eq(got, {'ARR (ZZBB, ZZCC': (['source-unbalanced-parenthesis'], 0, True), 'ARR ZZBB) & VIA ABCDE': (['source-unbalanced-parenthesis'], 0, True),
               'ARR ZZBB & PBN UNKNOWN': (['condition-undecided'], 0, False), 'ARR (ZZBB, ZZCC)': ([], 1, False)},
         'an open or a surplus parenthesis: its own code and the line « faute de la source », nothing decided; an unread atom: the usual code; a closed list: decided', what='unbalanced')


def zleg(**change):
    """A leg of an airway of the zone gb, level 350 (invented), for the « IN EG » cases."""
    leg = copy.deepcopy(HLEG)
    leg.update(source_zone='gb', altitude_start_ft=35000, altitude_end_ft=35000)
    leg.update(change)
    return leg


@case('K1687', 'RAD forms (4), SOG-0915: « ABV FL155 IN EG » and « RFL ABV FL105 IN (EG, EBBUWLS) » are decided TRUE — and only TRUE — when a leg of an airway of the zone gb with no end on a FIR limit is held at the level; a border, another zone, no zone, a direct, no limit list, a level not held: left to interpret, never « outside EG »',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0915 lot of 12 December (relay decision (1)): « IN EG » by the zone of the legs, in one direction only; the validator refused EG2608C and EG2299A on the fourth plan of the user; invented data')
def k1687(c):
    R, rd, ctx = scene()
    known = {'ABCDE', 'FGHIJ'}

    def run(text, leg=None, border=frozenset(), fl=350):
        rule = candidate()
        rule['values'][8] = 'NOT AVBL FOR TFC' + chr(10) + text
        summary = R.evaluate(rd, [leg or zleg()], 'ZZAA', 'ZZBB', datetime(2026, 12, 1, 10), [rule], known, fl, border=border)
        return (summary['evaluated_conditions'], len(summary['findings']))
    got = {'held': run('ABV FL155 IN EG'), 'border': run('ABV FL155 IN EG', border={'FGHIJ'}), 'no border list': run('ABV FL155 IN EG', border=None), 'other zone': run('ABV FL155 IN EG', zleg(source_zone='fr')),
           'no zone': run('ABV FL155 IN EG', zleg(source_zone=None)), 'direct': run('ABV FL155 IN EG', zleg(kind='DCT')), 'below': run('ABV FL155 IN EG', zleg(altitude_start_ft=12000, altitude_end_ft=12000)),
           'rfl list': run('RFL ABV FL105 IN (EG, EBBUWLS)'), 'rfl too low': run('RFL ABV FL105 IN (EG, EBBUWLS)', fl=100), 'other state': run('ABV FL155 IN LF'), 'glued': run('ABV FL155 IN EG VIA FGHIJ')}
    c.eq(got, {'held': (1, 1), 'border': (0, 0), 'no border list': (0, 0), 'other zone': (0, 0), 'no zone': (0, 0), 'direct': (0, 0), 'below': (0, 0), 'rfl list': (1, 1), 'rfl too low': (0, 0), 'other state': (0, 0), 'glued': (1, 1)},
         'only a held level on a leg of the zone gb away from every FIR limit decides (one finding); every other case stays to interpret; « IN EG VIA X » is read as a conjunction', what='in a State')


@case('K1688', 'RAD forms (5), SOG-0915: on the fourth plan of the user (KJFK-LFPO FL370, F260 at KONAN) EG2608 item 3 and EG2299 item 1 — « ABV FL155 IN EG VIA AMPIT AND-THEN VIA (KONAN, MOTOX, VABIK) » and « ARR (…PARIS_GROUP…) & RFL ABV FL105 IN (EG, EBBUWLS) » with its exceptions — are infractions, as the validator said',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0915 lot of 12 December (relay decision (1)): the user lifted the confidentiality of his routes (11 Dec, 23:00); the rule texts are those of RAD 2612 (rows 2936 and 2787), the groups and the zones are invented')
def k1688(c):
    R, rd, ctx = scene()
    rd.groups = {'PARIS_GROUP': '(LFPO, LFPG)', 'BRUSSELS_GROUP': '(EBBR)', 'FARNBOROUGH_GROUP': '(EGLF)'}

    def leg(a, b, via, kind, zone, alt0, alt1):
        return {'start': {'id': a}, 'end': {'id': b}, 'via': via, 'kind': kind, 'source_zone': zone, 'altitude_start_ft': alt0, 'altitude_end_ft': alt1, 'alerts': []}
    legs = [leg('KJFK', 'CANDR', 'DEEZZ6', 'SID', None, 0, 15000), leg('CANDR', 'NICSO', 'Q480', 'AIRWAY', 'us', 37000, 37000), leg('NICSO', 'GISTI', 'NATX', 'NAT', None, 37000, 37000),
            leg('GISTI', 'DEXEN', 'DCT', 'DCT', None, 37000, 37000), leg('DEXEN', 'AMPIT', 'UY124', 'AIRWAY', 'gb', 37000, 37000), leg('AMPIT', 'HON', 'L15', 'AIRWAY', 'gb', 37000, 37000),
            leg('HON', 'DVR', 'L10', 'AIRWAY', 'gb', 37000, 37000), leg('DVR', 'KONAN', 'UL9', 'AIRWAY', 'gb', 37000, 26000), leg('KONAN', 'ADUTO', 'DCT', 'DCT', None, 26000, 26000),
            leg('ADUTO', 'MOPIL', 'DCT', 'DCT', None, 26000, 26000), leg('MOPIL', 'LFPO', 'MOPIL9E', 'STAR', None, 26000, 3000)]
    known = {x for l in legs for x in (l['start']['id'], l['end']['id'])} | {'MOTOX', 'VABIK', 'SUMUM', 'MORAG', 'LIPGO', 'EMJEE', 'ENJEX', 'CESQA', 'GAPLI', 'GIBSO', 'ROKKE', 'BAKUR', 'SLANY', 'OKSAW', 'ABTUM'}
    border = frozenset({'KONAN', 'DEXEN'})
    airway = lambda name, p, q: ({('HON', 'DVR'), ('DVR', 'DTY')}, set()) if name == 'L10' else None
    pad = lambda row: row + [''] * (17 - len(row))
    eg2608 = chr(10).join(['NOT AVBL FOR TFC', '1. ARR (EGGW, EGSC, EGSS)', '2. DEP EGBB', '3. ABV FL155 IN EG', '   VIA AMPIT AND-THEN VIA (KONAN, MOTOX, VABIK)', '----------', 'COMPULSORY FOR TFC', 'DEP EGPK & VIA SUMUM & ABV FL065'])
    eg2299 = chr(10).join(['NOT AVBL FOR TFC', '1. ARR (BRUSSELS_GROUP, EBLG, PARIS_GROUP, EH**) & RFL ABV FL105 IN (EG, EBBUWLS) EXC',
                           '    a. DEP (FARNBOROUGH_GROUP, EGDR, EGDY, EGHF, EGHH, EGHI, EGHQ, EGHR, EGKA, EGKR, EGMD, EGSC, EGSH, EGSS, EGTE, EGVP)', '    b. VIA ((MORAG, LIPGO) DCT EMJEE DCT KONAN)',
                           '    c. DEP (EGGW, EGWU) & VIA ABTUM', '    d. VIA (ENJEX DCT CESQA DCT KONAN)', '    e. VIA (GAPLI DCT GIBSO DCT ROKKE DCT KONAN)', '    f. VIA ((BAKUR, SLANY) DCT OKSAW DCT KONAN)',
                           '2. ARR (EGKB, EGLC) & RFL ABV FL125 IN EG', '3. ARR EGKK EXC', '    a. BLW FL125 AT KONAN', '    b. VIA EDYYBUTA'])
    r1 = {'id': 'EG2608', 'row': 2936, 'sheet': 'Annex 2B', 'values': pad(['NEW', '', '', 'EG2608', 'L10', 'HON', 'DTY', '', eg2608, 'H24' + chr(10) + '----------' + chr(10) + 'H24']), 'assessment': 'À interpréter'}
    r2 = {'id': 'EG2299', 'row': 2787, 'sheet': 'Annex 2B', 'values': pad(['NEW', '', '', 'EG2299', '', '', '', 'KONAN', eg2299, 'H24']), 'assessment': 'À interpréter'}
    got = {}
    for rule, other in ((r1, 'EG2299'), (r2, 'EG2608')):
        for with_border in (True, False):
            summary = R.evaluate(rd, copy.deepcopy(legs), 'KJFK', 'LFPO', datetime(2026, 12, 11, 21, 55), [copy.deepcopy(rule)], known, 370, airway=airway, border=border if with_border else None)
            got[(rule['id'], with_border)] = (summary['evaluated_conditions'], [f['id'] for f in summary['findings']])
    c.eq(got, {('EG2608', True): (1, ['EG2608']), ('EG2608', False): (0, []), ('EG2299', True): (1, ['EG2299']), ('EG2299', False): (0, [])},
         'with the FIR limits of the network the two rules are decided and found (as the validator); without them, still to interpret', what='the fourth plan')
