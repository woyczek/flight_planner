"""Independent, pure post-reading vertical checks; never repairs a source fact.

READS: supplied observation, reference and exact binding facts from published sources.
WRITES: none. Returns a separate audit family, never VAC/VACH reader products.
An obstacle summit is not terrain. Only a source-qualified base elevation can
control an AGL/ASFC pair. AAL means aerodrome, never a runway threshold by default.
"""
import copy
import datetime
import math
import re

READER = {'name': 'vac_vertical_control', 'version': 1, 'schema': 1}
MAX_FACTS = 4096
MAX_BINDINGS = 4096
TYPES = ('all', 'glider', 'helicopter', 'jet', 'powered-aircraft', 'towing', 'turboprop', 'ultralight')
ORIGINS = ('threshold', 'aerodrome', 'terrain')
OBS_KEYS = {'id', 'cycle', 'subject', 'kind', 'aircraftTypes', 'altitudeFt', 'heightFt',
            'altitudeReference', 'heightReference', 'heightOrigin', 'verticalDatum',
            'altitudeUncertaintyFt', 'heightUncertaintyFt', 'source'}
REF_KEYS = {'id', 'cycle', 'subject', 'kind', 'elevationFt', 'verticalDatum',
            'uncertaintyFt', 'basis', 'source'}


def number(n, low, high):
    return type(n) in (int, float) and low <= n <= high and math.isfinite(n)


def identifier(s):
    return isinstance(s, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:/-]{0,95}', s) is not None


def source(s):
    if not isinstance(s, dict) or set(s) - {'sha256', 'page', 'box'} or (not isinstance(s.get('sha256'), str) or not re.fullmatch('[a-f0-9]{64}', s['sha256'])):
        return False
    if 'page' in s and (type(s['page']) is not int or not 1 <= s['page'] <= 2000):
        return False
    if 'box' in s:
        b = s['box']
        if 'page' not in s or not isinstance(b, list) or len(b) != 4 or any(not number(n, -10000, 10000) for n in b) or b[0] > b[2] or b[1] > b[3]:
            return False
    return True


def cycle(s):
    if s is None:
        return True
    if not isinstance(s, str) or not re.fullmatch('20[0-9]{2}-[0-9]{2}-[0-9]{2}', s):
        return False
    try:
        datetime.date.fromisoformat(s)
    except ValueError:
        return False
    return True


def common(r, keys):
    return (isinstance(r, dict) and set(r) == keys and identifier(r['id'])
            and (r['subject'] is None or identifier(r['subject'])) and cycle(r['cycle'])
            and (r['verticalDatum'] is None or identifier(r['verticalDatum'])) and source(r['source']))


def observation(r):
    if not common(r, OBS_KEYS) or r['kind'] not in ('track', 'threshold', 'obstacle'):
        return False
    if not isinstance(r['aircraftTypes'], list) or len(r['aircraftTypes']) > len(TYPES) or any(t not in TYPES for t in r['aircraftTypes']) or r['aircraftTypes'] != sorted(set(r['aircraftTypes'])):
        return False
    if any(r[k] is not None and not number(r[k], -2000 if k == 'altitudeFt' else 0, 100000) for k in ('altitudeFt', 'heightFt')):
        return False
    if any(r[k] is not None and not number(r[k], 0, 1000) for k in ('altitudeUncertaintyFt', 'heightUncertaintyFt')):
        return False
    return (r['altitudeReference'] in (None, 'AMSL', 'MSL', 'STD')
            and r['heightReference'] in (None, 'AGL', 'ASFC', 'AAL', 'THR')
            and r['heightOrigin'] in (None, *ORIGINS))


def reference(r):
    return (common(r, REF_KEYS) and r['kind'] in ORIGINS
            and number(r['elevationFt'], -2000, 30000)
            and (r['uncertaintyFt'] is None or number(r['uncertaintyFt'], 0, 1000))
            and r['basis'] in ('published-elevation', 'published-obstacle-base'))


def check(observations, references, bindings):
    """One result per supplied observation. No spatial guess, mixed-row pair,
    category union, fixed tolerance, current date, IO or base lookup.

    bindings names exact input ids. More than one reference is ambiguous, not
    a choice of whichever passes. Rounding uncertainties are caller-supplied
    source facts; unknown uncertainty cannot certify agreement.
    """
    for rows in (observations, references):
        if not isinstance(rows, list) or len(rows) > MAX_FACTS:
            raise ValueError('vertical facts bound')
    if not isinstance(bindings, list) or len(bindings) > MAX_BINDINGS:
        raise ValueError('vertical bindings bound')
    if any(not observation(o) for o in observations) or any(not reference(r) for r in references):
        raise ValueError('vertical fact contract')
    oo = {o['id']: o for o in observations}
    rr = {r['id']: r for r in references}
    if len(oo) != len(observations) or len(rr) != len(references):
        raise ValueError('duplicate vertical fact')
    links = {}
    for b in bindings:
        if not isinstance(b, dict) or set(b) != {'observation', 'reference'} or not identifier(b['observation']) or not identifier(b['reference']) or b['observation'] not in oo or b['reference'] not in rr:
            raise ValueError('vertical binding contract')
        links.setdefault(b['observation'], set()).add(b['reference'])
    out = []
    for o in sorted(observations, key=lambda x: x['id']):
        ids = sorted(links.get(o['id'], ()))
        r = rr[ids[0]] if len(ids) == 1 else None
        reasons = []
        if not ids:
            reasons.append('reference-unbound' if references else 'reference-missing')
        elif len(ids) != 1:
            reasons.append('reference-ambiguous')
        if o['altitudeFt'] is None:
            reasons.append('altitude-unread')
        if o['altitudeReference'] not in ('AMSL', 'MSL'):
            reasons.append('altitude-reference-unqualified')
        if r:
            if o['source'] == r['source'] or (o['source']['sha256'] == r['source']['sha256'] and ('box' not in o['source'] or 'box' not in r['source'])):
                reasons.append('control-not-independent')
            if o['subject'] is None or o['subject'] != r['subject']:
                reasons.append('subject-unqualified')
            if o['cycle'] is None or o['cycle'] != r['cycle']:
                reasons.append('edition-unqualified')
            if o['verticalDatum'] is None or o['verticalDatum'] != r['verticalDatum']:
                reasons.append('vertical-datum-unqualified')
            if o['heightFt'] is None:
                if o['kind'] != 'threshold' or r['kind'] != 'threshold':
                    reasons.append('height-unread')
            else:
                expected = {'threshold': ('THR',), 'aerodrome': ('AAL',), 'terrain': ('AGL', 'ASFC')}[r['kind']]
                if o['heightOrigin'] != r['kind'] or o['heightReference'] not in expected:
                    reasons.append('height-origin-unqualified')
                if r['kind'] == 'terrain' and r['basis'] not in ('published-elevation', 'published-obstacle-base'):
                    reasons.append('terrain-unqualified')
            uncertainty = [o['altitudeUncertaintyFt'], r['uncertaintyFt']]
            if o['heightFt'] is not None:
                uncertainty.append(o['heightUncertaintyFt'])
            if any(u is None for u in uncertainty):
                reasons.append('precision-unqualified')
        delta = tolerance = None
        state = 'unverifiable'
        if not reasons:
            delta = o['altitudeFt'] - (o['heightFt'] or 0) - r['elevationFt']
            tolerance = sum(uncertainty)
            state = 'consistent' if abs(delta) <= tolerance else 'conflict'
        out.append({'id': o['id'], 'subject': o['subject'], 'aircraftTypes': list(o['aircraftTypes']),
                    'state': state, 'reasons': reasons, 'differenceFt': delta, 'toleranceFt': tolerance,
                    'observation': copy.deepcopy(o), 'references': [copy.deepcopy(rr[k]) for k in ids]})
    return {'reader': dict(READER), 'results': out, 'stats': {s: sum(r['state'] == s for r in out) for s in ('consistent', 'conflict', 'unverifiable')}}
