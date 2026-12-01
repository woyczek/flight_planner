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
