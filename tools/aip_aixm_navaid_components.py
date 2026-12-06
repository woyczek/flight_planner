"""Pure AIXM navaid systems/components: explicit source facts, no radio tuning.

The full bounded message is validated before return. Equipment coordinates never
replace a system location; UUID links remain unresolved published associations.
"""
import datetime
import re
import unicodedata
from collections import Counter
from aip_aixm_snapshot import scan, scalar, GML, XLINK, XSI
from aip_aixm_cells import UUID, cell, reference, number
from aip_fact_budget import Budget, encoded

MAX_CHARS, MAX_NODES, MAX_DEPTH, MAX_FEATURES = 32000000, 400000, 40, 20000
MAX_OUTPUT_CHARS = MAX_FACT_CHARS = 16000000
MAX_COMPONENTS, MAX_COMPONENTS_PER_SYSTEM, MAX_SCALARS = 10000, 32, 200000
COMMON = ('designator', 'name', 'emissionClass', 'mobile', 'magneticVariation',
          'magneticVariationAccuracy', 'dateMagneticVariation', 'flightChecked')
FIELDS = {
    'Navaid': ('designator', 'name', 'type', 'flightChecked', 'purpose',
               'signalPerformance', 'courseQuality', 'integrityLevel'),
    'DME': COMMON + ('type', 'channel', 'ghostFrequency', 'displace'),
    'VOR': COMMON + ('type', 'frequency', 'zeroBearingDirection', 'declination'),
    'NDB': COMMON + ('frequency', 'class', 'emissionBand'),
    'TACAN': COMMON + ('channel', 'declination'),
    'Localizer': COMMON + ('frequency', 'magneticBearing', 'magneticBearingAccuracy',
                          'trueBearing', 'trueBearingAccuracy', 'declination',
                          'widthCourse', 'widthCourseAccuracy', 'backCourseUsable'),
    'Glidepath': COMMON + ('frequency', 'slope', 'angleAccuracy', 'rdh', 'rdhAccuracy'),
    'MarkerBeacon': COMMON + ('class', 'frequency', 'axisBearing', 'auralMorseCode'),
}
POSITION_FIELDS = ('horizontalAccuracy', 'elevation', 'geoidUndulation', 'verticalDatum', 'verticalAccuracy')
IGNORED = ('annotation', 'availability', 'authority', 'extension')
CRS = ('urn:ogc:def:crs:EPSG::4326', 'EPSG:4326', 'http://www.opengis.net/def/crs/EPSG/0/4326')
COORDINATE = re.compile(r'^[+-]?[0-9]{1,3}(?:[.][0-9]{1,12})?$')
TIME = re.compile(r'^20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z?$')
REASONS = ('bad-identity', 'bad-snapshot', 'bad-lifetime', 'bad-values',
           'unsupported-field', 'missing-position', 'unsupported-crs',
           'bad-coordinate', 'bad-reference', 'resource-limit', 'duplicate-uuid')


class _Reject(ValueError):
    pass


def _shape(element, children, attrs=()):
    if set(element.attrib) - ({GML+'id'} | set(attrs)) or any(c.tag not in children for c in element):
        raise _Reject('unsupported-field')
    if (element.text or '').strip() or any((c.tail or '').strip() for c in element):
        raise _Reject('bad-values')


def _one(parent, tag, reason='bad-values'):
    found = parent.findall(tag)
    if len(found) != 1:
        raise _Reject(reason)
    return found[0]


def _time(value):
    if not isinstance(value, str) or not TIME.fullmatch(value) or int(value[11:13]) > 23:
        raise _Reject('bad-snapshot')
    try:
        datetime.datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        raise _Reject('bad-snapshot') from None
    return {'value': value, 'timezone': 'Z' if value.endswith('Z') else None}


def _stamp(part, ns):
    valid = _one(part, GML+'validTime', 'bad-snapshot')
    _shape(valid, {GML+'TimeInstant'})
    instant = _one(valid, GML+'TimeInstant', 'bad-snapshot')
    _shape(instant, {GML+'timePosition'})
    position = _one(instant, GML+'timePosition', 'bad-snapshot')
    if position.attrib:
        raise _Reject('bad-snapshot')
    interpretation = _one(part, ns+'interpretation', 'bad-snapshot')
    if interpretation.attrib or scalar(interpretation) != 'SNAPSHOT':
        raise _Reject('bad-snapshot')
    return _time(scalar(position))


def _lifetime(part, ns):
    items = part.findall(ns+'featureLifetime')
    if not items:
        return None
    if len(items) != 1:
        raise _Reject('bad-lifetime')
    _shape(items[0], {GML+'TimePeriod'})
    period = _one(items[0], GML+'TimePeriod', 'bad-lifetime')
    _shape(period, {GML+'beginPosition', GML+'endPosition'})
    result = {}
    for key in ('beginPosition', 'endPosition'):
        entry = _one(period, GML+key, 'bad-lifetime')
        qualifier = entry.get('indeterminatePosition')
        if list(entry) or set(entry.attrib)-{'indeterminatePosition'} or qualifier not in (None, 'unknown', 'before', 'after', 'now'):
            raise _Reject('bad-lifetime')
        text = (entry.text or '').strip()
        if bool(text) == (qualifier is not None):
            raise _Reject('bad-lifetime')
        if text:
            _time(text)
        result[key] = {'value': text or None, 'indeterminate': qualifier}
    return result


def _link(element):
    uuid = reference(element)
    title = element.get(XLINK+'title')
    if uuid is None or title is not None and (len(title) > 256 or any(unicodedata.category(c) in ('Cc', 'Cf', 'Cs') for c in title)):
        raise _Reject('bad-reference')
    return {'uuid': uuid, 'title': title}


def read(text):
    """Return bounded source descriptions without joins, serviceability or IO."""
    budget = Budget(MAX_FACT_CHARS)
    stats = {k: 0 for k in ('features', 'supported_features', 'unsupported_features',
                           'systems', 'equipment', 'rejected', 'components_examined',
                           'scalar_slots_examined', 'ignored_parts')}
    candidates, seen = [], Counter()

    def tick(key, limit):
        stats[key] += 1
        if stats[key] > limit:
            raise _Reject('resource-limit')

    def source(owner, ns, name):
        tick('scalar_slots_examined', MAX_SCALARS)
        try:
            result = cell(owner, ns, name)
        except ValueError:
            raise _Reject('bad-values') from None
        nodes = owner.findall(ns+name)
        return {'present': bool(nodes), 'nil': nodes[0].get(XSI+'nil', 'false') in ('true', '1') if nodes else None, **result}

    def position(part, ns):
        holder = _one(part, ns+'location', 'missing-position')
        _shape(holder, {ns+'ElevatedPoint'})
        point = _one(holder, ns+'ElevatedPoint', 'missing-position')
        _shape(point, {GML+'pos'} | {ns+k for k in POSITION_FIELDS}, ('srsName', 'srsDimension', 'axisLabels', 'uomLabels'))
        pos = _one(point, GML+'pos', 'missing-position')
        if list(pos) or set(pos.attrib)-{'srsName', 'srsDimension', 'axisLabels', 'uomLabels'}:
            raise _Reject('bad-coordinate')
        refs = {e.get('srsName') for e in (point, pos) if e.get('srsName') is not None}
        if not refs or not refs.issubset(CRS) or any(e.get('srsDimension', '2') != '2' or e.get('axisLabels') not in (None, 'Lat Long', 'latitude longitude') or e.get('uomLabels') not in (None, 'deg deg') for e in (point, pos)):
            raise _Reject('unsupported-crs')
        values = (scalar(pos) or '').split()
        if len(values) != 2 or any(not COORDINATE.fullmatch(v) for v in values):
            raise _Reject('bad-coordinate')
        lat, lon = map(float, values)
        if not -90 <= lat <= 90 or not -180 <= lon <= 180:
            raise _Reject('bad-coordinate')
        cells = {key: source(point, ns, key) for key in POSITION_FIELDS}
        accuracy = cells['horizontalAccuracy']
        if accuracy['value'] is not None and (number(accuracy) is None or not 0 <= number(accuracy) <= 100000 or accuracy['uom'] not in ('M', 'KM', 'FT')):
            raise _Reject('bad-values')
        return {'lat': round(lat, 6), 'lon': round(lon, 6), 'datum': 'WGS84',
                'crs': point.get('srsName') or pos.get('srsName'), 'sourceValues': cells}

    def components(part, ns):
        holders = part.findall(ns+'navaidEquipment')
        if len(holders) > MAX_COMPONENTS_PER_SYSTEM:
            raise _Reject('resource-limit')
        result = []
        for holder in holders:
            tick('components_examined', MAX_COMPONENTS)
            _shape(holder, {ns+'NavaidComponent'})
            component = _one(holder, ns+'NavaidComponent')
            _shape(component, {ns+k for k in ('collocationGroup', 'providesNavigableLocation', 'markerPosition', 'theNavaidEquipment')})
            result.append(budget.object({'id': component.get(GML+'id'),
                'collocationGroup': source(component, ns, 'collocationGroup'),
                'providesNavigableLocation': source(component, ns, 'providesNavigableLocation'),
                'markerPosition': source(component, ns, 'markerPosition'),
                'equipment': _link(_one(component, ns+'theNavaidEquipment', 'bad-reference'))}))
        return budget.array(result)

    def consume(ns, feature):
        kind = feature.tag[len(ns):] if feature.tag.startswith(ns) else ''
        identifiers = feature.findall(GML+'identifier')
        uuids = [scalar(e).lower() for e in identifiers if scalar(e) and UUID.fullmatch(scalar(e))]
        for uuid in uuids:
            seen[uuid] += 1
        if kind not in FIELDS:
            stats['unsupported_features'] += 1
            return
        stats['supported_features'] += 1
        uuid = uuids[0] if len(identifiers) == len(uuids) == 1 else None
        fact = reason = None
        try:
            if uuid is None or identifiers[0].get('codeSpace') != 'urn:uuid:' or set(identifiers[0].attrib) != {'codeSpace'}:
                raise _Reject('bad-identity')
            _shape(feature, {GML+'identifier', ns+'timeSlice'})
            wrapper = _one(feature, ns+'timeSlice', 'bad-snapshot')
            _shape(wrapper, {ns+kind+'TimeSlice'})
            part = _one(wrapper, ns+kind+'TimeSlice', 'bad-snapshot')
            allowed = {GML+'validTime'} | {ns+k for k in FIELDS[kind]+IGNORED+('interpretation', 'featureLifetime', 'location')}
            if kind == 'Navaid':
                allowed |= {ns+k for k in ('navaidEquipment', 'servedAirport', 'runwayDirection')}
            _shape(part, allowed)
            stamp = _stamp(part, ns)
            fields = {key: source(part, ns, key) for key in FIELDS[kind]}
            frequency = fields.get('frequency')
            hz = None
            if frequency and frequency['value'] is not None:
                numeric = number(frequency)
                units = {'HZ': 1, 'KHZ': 1000, 'MHZ': 1000000}
                if numeric is None or numeric <= 0 or frequency['uom'] not in units or numeric*units[frequency['uom']] > 1000000000000:
                    raise _Reject('bad-values')
                hz = round(numeric*units[frequency['uom']], 6)
            unread = [{'field': key, 'count': len(part.findall(ns+key))} for key in IGNORED if part.findall(ns+key)]
            stats['ignored_parts'] += sum(v['count'] for v in unread)
            links = {key: [_link(v) for v in part.findall(ns+key)] for key in ('servedAirport', 'runwayDirection')} if kind == 'Navaid' else {}
            if any(len(v) > 32 for v in links.values()):
                raise _Reject('resource-limit')
            fact = budget.object({'feature': kind, 'uuid': uuid, 'snapshot': stamp,
                'lifetime': _lifetime(part, ns), 'sourceValues': fields,
                'position': position(part, ns), 'components': components(part, ns) if kind == 'Navaid' else budget.array([]),
                'references': links, 'frequencyHz': hz, 'unread': unread, 'requiresReview': True})
        except _Reject as error:
            reason = str(error)
            if reason not in REASONS:
                raise
        candidates.append((kind, uuid, uuids, fact, reason))

    stats['features'] = scan(text, consume, max_chars=MAX_CHARS, max_nodes=MAX_NODES,
                             max_depth=MAX_DEPTH, max_features=MAX_FEATURES)
    if not candidates:
        raise ValueError('no supported AIXM navaid component')
    systems, equipment, rejected = [], [], []
    for kind, uuid, uuids, fact, reason in candidates:
        if any(seen[u] > 1 for u in uuids):
            fact, reason = None, 'duplicate-uuid'
        if fact is None:
            rejected.append(budget.object({'feature': kind, 'uuid': uuid, 'reason': reason}))
            stats['rejected'] += 1
        elif kind == 'Navaid':
            systems.append(fact)
            stats['systems'] += 1
        else:
            equipment.append(fact)
            stats['equipment'] += 1
    result = budget.finish(budget.object({'systems': budget.array(systems),
        'equipment': budget.array(equipment), 'rejected': budget.array(rejected), 'stats': stats}))
    if len(encoded(result)) > MAX_OUTPUT_CHARS:
        raise ValueError('navaid component output bound')
    return result
