"""Pure AIXM 5.1.1 distance/angle facts; never project or pair a fix.

Quantities and references are published source facts. Missing direction, range
kind, true angle or altitude remain unknown. No chart/route/point resolution.
"""
import json
from aip_aixm_snapshot import scan, scalar, single, instant, GML, XLINK, XSI
from aip_aixm_cells import UUID, reference as _reference, cell, number as _number, measure as _measure

MAX_CHARS = 32000000
MAX_NODES = 400000
MAX_DEPTH = 40
MAX_FEATURES = 10000
MAX_FACT_CHARS = 8000000
MAX_OUTPUT_CHARS = 8000000
NS = '{http://www.aixm.aero/schema/5.1.1}'
KINDS = ('DistanceIndication', 'AngleIndication')
BEARINGS = ('TRUE', 'MAG', 'RDL', 'TRK', 'HDG', 'OTHER')
DIRECTIONS = ('TO', 'FROM', 'OTHER')
CARDINALS = ('N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW', 'NNE', 'ENE', 'ESE', 'SSE', 'SSW', 'WSW', 'WNW', 'NNW', 'OTHER')
CHOICES = {'pointChoice_navaidSystem': 'Navaid', 'pointChoice_fixDesignatedPoint': 'DesignatedPoint'}
REASONS = ('bad-identity', 'ambiguous-snapshot', 'missing-snapshot', 'bad-snapshot',
           'outside-lifetime', 'bad-reference', 'unsupported-reference',
           'unsupported-field', 'bad-values', 'duplicate-uuid')


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def _bearing(cell, field, unread):
    # AngleIndication uses ValBearingType: degrees are fixed by the schema.
    if cell['value'] is None:
        return None
    value = _number(cell)
    if cell['uom'] not in (None, 'DEG'):
        unread.append(field + '-unit')
        return None
    if value is None or not 0 <= value < 360:
        unread.append(field + '-value')
        return None
    return value


def _enum(cell, field, values, unread):
    if cell['value'] is None:
        return None
    if cell['uom'] is not None or cell['value'] not in values:
        unread.append(field)
        return None
    return cell['value']


def _decode(feature, kind):
    uuid = single(feature, GML + 'identifier')
    base = {'feature': kind, 'uuid': uuid.lower() if uuid and UUID.fullmatch(uuid) else None,
            'fixUuid': None, 'reference': None}
    if base['uuid'] is None or feature.find(GML + 'identifier').get('codeSpace') != 'urn:uuid:':
        return base, None, 'bad-identity'
    if feature.get(XSI + 'nil', 'false') not in ('false', '0') or feature.get(XSI + 'type') is not None:
        return base, None, 'bad-values'
    if any(c.tag not in (GML + 'identifier', NS + 'timeSlice') for c in feature):
        return base, None, 'unsupported-field'
    containers = feature.findall(NS + 'timeSlice')
    if len(containers) != 1 or len(containers[0]) != 1 or containers[0][0].tag != NS + kind + 'TimeSlice':
        return base, None, 'ambiguous-snapshot'
    part = containers[0][0]
    if part.get(XSI + 'nil', 'false') not in ('false', '0') or part.get(XSI + 'type') is not None:
        return base, None, 'bad-values'
    validity = part.findall(GML + 'validTime')
    if len(validity) != 1 or len(validity[0]) != 1 or validity[0][0].tag != GML + 'TimeInstant':
        return base, None, 'bad-snapshot'
    stamp = single(part, GML + 'validTime/' + GML + 'TimeInstant/' + GML + 'timePosition')
    if stamp is None:
        return base, None, 'missing-snapshot'
    if instant(stamp) is None:
        return base, None, 'bad-snapshot'
    if single(part, NS + 'interpretation') != 'SNAPSHOT':
        return base, None, 'bad-snapshot'
    periods = part.findall(NS + 'featureLifetime/' + GML + 'TimePeriod')
    if len(periods) > 1:
        return base, None, 'bad-values'
    if periods:
        begin = instant(single(periods[0], GML + 'beginPosition'))
        ends = periods[0].findall(GML + 'endPosition')
        end = instant(scalar(ends[0])) if len(ends) == 1 else None
        unknown_end = len(ends) == 1 and not (ends[0].text or '').strip() and ends[0].get('indeterminatePosition') == 'unknown'
        if begin is None or not (end or unknown_end):
            return base, None, 'bad-values'
        if stamp < begin or end and stamp >= end:
            return base, None, 'outside-lifetime'
    fields = ('distance', 'type', 'minimumReceptionAltitude') if kind == 'DistanceIndication' else ('angle', 'angleType', 'indicationDirection', 'trueAngle', 'cardinalDirection', 'minimumReceptionAltitude')
    allowed = {GML + 'validTime', NS + 'interpretation', NS + 'featureLifetime', NS + 'fix'} | {NS + f for f in fields}
    if any(c.tag not in allowed and not c.tag.startswith(NS + 'pointChoice_') for c in part):
        return base, None, 'unsupported-field'
    fixes = part.findall(NS + 'fix')
    base['fixUuid'] = _reference(fixes[0]) if len(fixes) == 1 else None
    references = [c for c in part if c.tag.startswith(NS + 'pointChoice_')]
    if len(references) != 1:
        return base, None, 'bad-reference'
    label = references[0].tag[len(NS):]
    if label not in CHOICES:
        return base, None, 'unsupported-reference'
    ref = _reference(references[0])
    if ref is not None:
        base['reference'] = {'feature': CHOICES[label], 'uuid': ref}
    if base['fixUuid'] is None or ref is None:
        return base, None, 'bad-reference'
    try:
        cells = {field: cell(part, NS, field) for field in fields}
    except ValueError:
        return base, None, 'bad-values'
    unread = []
    result = {**base, 'minimumReceptionAltitudeFt': _measure(cells['minimumReceptionAltitude'], 'reception-altitude', {'FT': 1, 'M': 1250 / 381}, -2000, 100000, unread)}
    if kind == 'DistanceIndication':
        result['distanceNm'] = _measure(cells['distance'], 'distance', {'NM': 1, 'M': 1 / 1852, 'KM': 1000 / 1852}, 0, 20000, unread)
        result['type'] = _enum(cells['type'], 'distance-type', ('DME', 'GEODETIC', 'OTHER'), unread)
    else:
        result['angleDeg'] = _bearing(cells['angle'], 'angle', unread)
        result['angleType'] = _enum(cells['angleType'], 'angle-type', BEARINGS, unread)
        result['direction'] = _enum(cells['indicationDirection'], 'angle-direction', DIRECTIONS, unread)
        result['trueAngleDeg'] = _bearing(cells['trueAngle'], 'true-angle', unread)
        result['cardinalDirection'] = _enum(cells['cardinalDirection'], 'cardinal-direction', CARDINALS, unread)
    result.update(unread=unread, sourceValues=cells)
    return base, result, None


def read(text):
    candidates = []
    stamps = set()
    unsupported = 0
    charged = 0

    def consume(ns, feature):
        nonlocal unsupported, charged
        if ns != NS:
            raise ValueError('unsupported indication schema version')
        kind = next((name for name in KINDS if feature.tag == NS + name), None)
        if kind is None:
            unsupported += 1
            return
        for time in feature.findall(NS + 'timeSlice/' + NS + kind + 'TimeSlice/' + GML + 'validTime/' + GML + 'TimeInstant/' + GML + 'timePosition'):
            stamp = instant(scalar(time))
            if stamp:
                stamps.add(stamp)
                if len(stamps) > 1:
                    raise ValueError('mixed indication snapshots')
        base, record, reason = _decode(feature, kind)
        charged += len(dump(record if record is not None else {**base, 'reason': reason}))
        if charged > MAX_FACT_CHARS:
            raise ValueError('indication retained-fact bound')
        aliases = {value.lower() for node in feature.findall(GML + 'identifier') if (value := scalar(node)) and UUID.fullmatch(value)}
        candidates.append([base, record, reason, aliases])

    count = scan(text, consume, max_chars=MAX_CHARS, max_nodes=MAX_NODES,
                 max_depth=MAX_DEPTH, max_features=MAX_FEATURES)
    if not candidates:
        raise ValueError('no supported AIXM indication')
    seen = {}
    for i, (base, record, reason, aliases) in enumerate(candidates):
        for uuid in aliases:
            seen.setdefault(uuid, []).append(i)
    for indices in seen.values():
        if len(indices) > 1:
            for i in indices:
                candidates[i][1] = None
                candidates[i][2] = 'duplicate-uuid'
    out = {'snapshot': next(iter(stamps), None), 'indications': [], 'rejected': [],
           'stats': {'features': count, 'unsupported_features': unsupported,
                     'indications': 0, 'rejected': 0, 'unread_fields': 0}}
    charged = len(dump(out))
    for base, record, reason, aliases in candidates:
        key = 'indications' if record is not None else 'rejected'
        item = record if record is not None else {**base, 'reason': reason}
        charged += len(dump(item)) + bool(out[key])
        if charged > MAX_OUTPUT_CHARS:
            raise ValueError('indication output bound')
        out[key].append(item)
    out['stats'].update(indications=len(out['indications']), rejected=len(out['rejected']),
                        unread_fields=sum(len(r['unread']) for r in out['indications']))
    if len(dump(out)) > MAX_OUTPUT_CHARS:
        raise ValueError('indication output bound')
    return out
