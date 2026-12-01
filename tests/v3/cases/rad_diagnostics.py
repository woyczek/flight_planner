"""Area K - the EXACT stopping stage of an undecided RAD rule (`tools/route_engine/rad_diagnostics.py`, instrumented in `rad_flight.evaluate`; taken from the user's own commit 97f7f9bb4 of 1 December 2026, SOG-0770).

The trace is opt-in (`rad_diagnostics.capture()`), bounded, matched to the flight that it explains, and changes nothing of the evaluation. The cases are the user's offline witnesses, kept as they were written (the same invented data and expected values), moved from `tests/test_rad_diagnostics.py` to the frame of the suite: the rules, points and airports are INVENTED (`ZZ9001`, `ABCDE`, `LFZZ`, `EGZZ`).

Rules covered
  * K1011 the trace has no effect on the evaluation or on the candidates and names the stage, the code, the source cell and the expression; K1012 a schedule that is not readable and a target that is not found are two codes; K1013 a rule with no leg of its phase and two rules with the same identifier are named; K1014 a trace is never attached to another flight; K1015 the bounds are explicit and a later decided evaluation does not inherit an old reason; K1016 the context is restored after an exception; K1017 the scope is the actual classification of the space, not the prefix of the State.
"""
import sys
from datetime import datetime

from lib import ROOT, case


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from route_engine import rad_diagnostics as D, rad_flight as R
    return D, R


class Rad:
    groups = {}

    def match(self, expression, airport):
        return airport in expression.split(',')


WHEN = datetime(2026, 12, 1, 10)
LEGS = [{'start': {'id': 'ABCDE'}, 'end': {'id': 'FGHIJ'}, 'via': 'A1', 'kind': 'AIRWAY',
         'altitude_start_ft': 35000, 'altitude_end_ft': 35000, 'time_start_min': 0, 'time_end_min': 10}]


def rule(condition='NOT AVBL FOR TFC\nDEP LFZZ & FLT-TYPE (M)', clock='H24', **changes):
    values = [''] * 17
    values[3:10] = ['ZZ9001', 'A1', 'ABCDE', 'FGHIJ', '', condition, clock]
    result = {'id': 'ZZ9001', 'sheet': 'Annex 2B', 'row': 2, 'values': values,
              'headers': [f'Column {i}' for i in range(1, 18)], 'assessment': 'À interpréter'}
    result.update(changes)
    return result


def evaluate(R, candidates, legs=LEGS):
    return R.evaluate(Rad(), legs, 'LFZZ', 'EGZZ', WHEN, candidates, {'ABCDE', 'FGHIJ', 'A1'}, 350)


def primary(candidates):
    return {'legs': LEGS, 'dep': 'LFZZ', 'arr': 'EGZZ', 'date': '2026-12-01T10:00Z', 'fl': 350,
            'rad': candidates, 'rad_source': {'file': 'invented.xlsx', 'start': '2026-11-26'}}


def traced(D, R, candidates, result=None):
    with D.capture() as state:
        evaluate(R, candidates)
        return D.report(state, result if result is not None else primary(candidates))


@case('K1011', 'RAD diagnostics (1): the trace has no effect on the evaluation or on the candidates, and an undecided rule is named by its stage, its code, its source cell (column and text) and the expression evaluated',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 97f7f9bb4): `test_trace_has_no_effect_on_evaluation_or_candidates`, invented data')
def k911(c):
    D, R = _tools()
    plain, tr = [rule()], [rule()]
    expected = evaluate(R, plain)
    with D.capture() as state:
        actual = evaluate(R, tr)
        report = D.report(state, primary(tr))
    c.eq((actual == expected, tr == plain), (True, True), 'the evaluation and the candidates are the same with and without the trace', what='no effect')
    item = report['rules'][0]
    c.eq((item['stage'], item['code'], item['cells'][0]['column'], item['cells'][0]['text'] == rule()['values'][8], 'FLT-TYPE' in item['fragment'], D.CURRENT.get()),
         ('condition', 'condition-undecided', 9, True, True, None), 'the stage, the code, the cell of the condition and the expression are named, the context is released', what='the stopping stage')


@case('K1012', 'RAD diagnostics (2): a schedule that is not readable and a target that is not found are two different codes',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 97f7f9bb4): `test_schedule_and_missing_space_are_separate`, invented data')
def k912(c):
    D, R = _tools()
    report = traced(D, R, [rule(clock='MON ACT')])
    c.eq((report['rules'][0]['code'], 'activation-data-or-activation-grammar' in report['rules'][0]['investigate']), ('schedule-syntax', True), 'a schedule that is not readable', what='schedule')
    candidates = [rule()]
    candidates[0]['values'][4:8] = ['', '', '', 'ZZFRA']
    c.eq(traced(D, R, candidates)['rules'][0]['code'], 'target-unresolved', 'a target that is not found', what='target')


@case('K1013', 'RAD diagnostics (3): a departure rule with no leg of its phase and two rules with the same identifier are named',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 97f7f9bb4): `test_no_terminal_legs_and_duplicate_identifiers`, invented data')
def k913(c):
    D, R = _tools()
    candidates = [rule(sheet='Annex 3A DEP')]
    candidates[0]['values'][4:9] = ['LFZZ', 'SYN1', '', 'NOT AVBL FOR TFC', 'H24']
    c.eq(traced(D, R, candidates)['rules'][0]['code'], 'no-phase-legs', 'a departure rule with no departure leg', what='no legs')
    c.eq(traced(D, R, [rule(), rule(row=3)])['by_code'], {'duplicate-rule-id': 2}, 'two rules with the same identifier', what='duplicates')


@case('K1014', 'RAD diagnostics (4): a trace is never attached to another flight (another level): the report says unavailable and lists nothing',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 97f7f9bb4): `test_report_never_attaches_trace_to_another_flight`, invented data')
def k914(c):
    D, R = _tools()
    candidates = [rule()]
    wrong = primary(candidates)
    wrong['fl'] = 340
    report = traced(D, R, candidates, wrong)
    c.eq((report['status'], report['rules']), ('unavailable', []), 'another level: unavailable', what='another flight')


@case('K1015', 'RAD diagnostics (5): the bounds are explicit (a cell and an expression are clipped and say so) and a later decided evaluation cannot inherit an old stopping reason',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 97f7f9bb4): `test_bounds_and_trace_reset_are_explicit`, invented data')
def k915(c):
    D, R = _tools()
    candidates = [rule(condition='X' * 5000)]
    with D.capture() as state:
        evaluate(R, candidates)
        item = D.report(state, primary(candidates))['rules'][0]
        c.eq((item['cells'][0]['truncated'], len(item['cells'][0]['text']) == D.MAX_CELL, item['fragment_truncated']), (True, True, True), 'a cell and an expression above the bound are clipped and say so', what='bounds')
        decided = [rule(condition='NOT AVBL FOR TFC\nDEP EGZZ')]
        evaluate(R, decided)
        c.eq(D.report(state, primary(decided))['rules'], [], 'a later, decided evaluation does not inherit an old reason', what='reset')


@case('K1016', 'RAD diagnostics (6): the context of the trace is restored even when an exception goes through it',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 97f7f9bb4): `test_context_is_restored_even_on_exception`, invented data')
def k916(c):
    D, R = _tools()
    try:
        with D.capture():
            raise RuntimeError('invented interruption')
    except RuntimeError:
        pass
    c.eq(D.CURRENT.get(), None, 'the context is released', what='restored')


@case('K1017', 'RAD diagnostics (7): the scope uses the actual classification of the space, not the prefix of the State alone: a rule of an unknown space in a crossed State is told from another candidate',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 97f7f9bb4): `test_scope_uses_actual_space_classification_not_just_state_prefix`, invented data')
def k917(c):
    D, R = _tools()
    candidates = [rule(), rule(id='ZZ9002', row=3)]
    candidates[0]['values'][4:8] = ['', '', '', 'ZZFRA']
    candidates[1]['values'][4:8] = ['A1', '', 'FGHIJ', '']
    result = primary(candidates)
    result['not_verified'] = [{'state': 'ZZ', 'spaces_only': 1, 'items': []}]
    c.eq(traced(D, R, candidates, result)['by_scope'], {'unknown-space-in-crossed-state': 1, 'other-candidate': 1}, 'the scope of each undecided rule', what='scope')
