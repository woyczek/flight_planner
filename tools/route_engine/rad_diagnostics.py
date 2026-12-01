"""Opt-in evidence at the actual RAD evaluator exits; never a second interpreter.

Only workstation tools capture this context. Ordinary solver calls allocate no
trace. One evaluation is retained, bounded, and matched to the returned flight.
"""
from collections import Counter
from contextlib import contextmanager
from contextvars import ContextVar
import hashlib

CURRENT = ContextVar('rad_diagnostic_capture', default=None)
MAX_RULES = 1500
MAX_CELL = 1000
MAX_FRAGMENT = 1000


def signature(legs, dep, arr, when, fl):
    values = (dep, arr, when.isoformat(timespec='minutes'), fl, tuple(
        (leg.get('start'), leg.get('end'), leg.get('via'), leg.get('kind'),
         leg.get('altitude_start_ft'), leg.get('altitude_end_ft'),
         leg.get('natural_start_ft'), leg.get('natural_end_ft'),
         leg.get('time_start_min'), leg.get('time_end_min')) for leg in legs))
    return hashlib.sha256(repr(values).encode('utf-8')).hexdigest()


@contextmanager
def capture():
    state = {}
    token = CURRENT.set(state)
    try:
        yield state
    finally:
        CURRENT.reset(token)


def begin(legs, dep, arr, when, fl):
    state = CURRENT.get()
    if state is None:
        return None
    state.clear()
    state.update(signature=signature(legs, dep, arr, when, fl), rules={}, dropped=0)
    return state


def stalled(state, rule, stage, code, columns=(), fragment='', applicability=None):
    if state is None:
        return
    key = (rule.get('sheet'), rule.get('row'), rule.get('id'))
    if key not in state['rules'] and len(state['rules']) >= MAX_RULES:
        state['dropped'] += 1
        return
    values = rule.get('values') or []
    headers = rule.get('headers') or []
    cells = []
    for column in columns:
        text = str(values[column] or '') if column < len(values) else ''
        cells.append({'column': column + 1, 'header': str(headers[column])[:120] if column < len(headers) else '',
                      'text': text[:MAX_CELL], 'truncated': len(text) > MAX_CELL})
    # These are investigation hints, not proof that a particular datum is absent.
    hints = ['interpreter']
    if code == 'target-unresolved' and len(values) > 7 and values[7]:
        hints = ['target-identity-or-airspace-data']
    elif code == 'no-phase-legs':
        hints = ['procedure-data-or-phase-selection']
    elif code == 'airway-applicability-undecided':
        hints = ['airway-order-or-direction']
    elif stage == 'condition':
        from .rad_flight import reasons_of
        reasons = reasons_of(values)
        if 'aircraft' in reasons:
            hints.append('flight-context-or-equipment-grammar')
        if 'space_unread' in reasons:
            hints.append('airspace-data-or-space-grammar')
    elif stage == 'schedule':
        from .rad_flight import reasons_of
        if 'zone_state' in reasons_of(values):
            hints.append('activation-data-or-activation-grammar')
    state['rules'][key] = {'id': rule.get('id'), 'sheet': rule.get('sheet'), 'row': rule.get('row'),
                           'stage': stage, 'code': code, 'applicability': applicability,
                           'cells': cells, 'fragment': fragment[:MAX_FRAGMENT],
                           'fragment_truncated': len(fragment) > MAX_FRAGMENT, 'investigate': hints}


def report(state, primary):
    from datetime import datetime
    if not primary.get('legs') or not state:
        return {'status': 'unavailable', 'reason': 'no-evaluated-flight', 'rules': []}
    when = datetime.fromisoformat(primary['date'].replace('Z', '+00:00')).replace(tzinfo=None)
    wanted = signature(primary['legs'], primary['dep'], primary['arr'], when, primary['fl'])
    if wanted != state.get('signature'):
        return {'status': 'unavailable', 'reason': 'returned-flight-does-not-match-trace', 'rules': []}
    visible = {(r.get('sheet'), r.get('row'), r.get('id')) for r in primary.get('rad', [])
               if str(r.get('assessment') or '').startswith('À interpréter')}
    rows = [r for key, r in state['rules'].items() if key in visible]
    flown = {(r.get('sheet'), r.get('row'), r.get('id')) for s in primary.get('not_verified', []) for r in s.get('items', [])}
    space_states = {s['state'] for s in primary.get('not_verified', []) if s.get('spaces_only')}
    space_rules = {(r.get('sheet'), r.get('row'), r.get('id')) for r in primary.get('rad', [])
                   if r.get('sheet') == 'Annex 2B' and 'ESPACE' in str(r.get('assessment') or '')}
    for row in rows:
        key = (row['sheet'], row['row'], row['id'])
        row['scope'] = ('flight-target' if key in flown else 'unknown-space-in-crossed-state'
                        if key in space_rules and str(row['id'])[:2] in space_states else 'other-candidate')
    omitted = len(visible - set(state['rules']))
    return {'status': 'captured', 'scope': 'Undecided rules retained in checked.rad; supported evaluation stages only',
            'by_stage': dict(Counter(r['stage'] for r in rows)), 'by_code': dict(Counter(r['code'] for r in rows)),
            'by_scope': dict(Counter(r['scope'] for r in rows)),
            'flight_target_by_stage': dict(Counter(r['stage'] for r in rows if r['scope'] == 'flight-target')),
            'rules': rows, 'undecided_without_trace': omitted, 'dropped': state['dropped'],
            'source': primary.get('rad_source'), 'control_truncated': primary.get('truncated') or [],
            'hints_are_not_proven_missing_data': True}
