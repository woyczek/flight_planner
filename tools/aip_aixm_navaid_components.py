"""Pure AIXM navaid systems/components: explicit source facts, no radio tuning.

The full bounded message is validated before return. Equipment coordinates never
replace a system location; UUID links remain unresolved published associations.
"""
import datetime
import re
import unicodedata
from collections import Counter
from decimal import Decimal, localcontext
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
COORDINATE = re.compile(r'^[+-]?[0-9]{1,3}(?:[.][0-9]{1,30})?$')
MAX_PART_MEMBERS = 256
FREQUENCY = re.compile(r'^[+]?[0-9]{1,13}(?:[.][0-9]{1,15})?$')
FREQUENCY_BANDS = {'VOR': (108000000, 117950000), 'NDB': (190000, 1750000),
                   'Localizer': (108100000, 111950000), 'Glidepath': (329150000, 335000000)}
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


def _lifetime_values(part, ns):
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


def _lifetime(part, ns):
    try:
        return _lifetime_values(part, ns)
    except _Reject:
        raise _Reject('bad-lifetime') from None


def _slice(feature, ns, kind):
    wrappers = feature.findall(ns+'timeSlice')
    selected = []
    for wrapper in wrappers:
        _shape(wrapper, {ns+kind+'TimeSlice'})
        part = _one(wrapper, ns+kind+'TimeSlice', 'bad-snapshot')
        interpretation = _one(part, ns+'interpretation', 'bad-snapshot')
        if interpretation.attrib or scalar(interpretation) not in ('SNAPSHOT', 'BASELINE', 'PERMDELTA', 'TEMPDELTA'):
            raise _Reject('bad-snapshot')
        if scalar(interpretation) == 'SNAPSHOT':
            selected.append(part)
    if len(selected) != 1:
        raise _Reject('bad-snapshot')
    return selected[0], len(wrappers)-1


def read_part(text, *, offset=0, limit=MAX_PART_MEMBERS):
    """One physical-member window; revalidate whole XML and all UUID collisions."""
    if type(offset) is not int or not 0 <= offset <= MAX_FEATURES or type(limit) is not int or not 1 <= limit <= MAX_PART_MEMBERS:
        raise ValueError('invalid navaid part window')
    with localcontext() as context:
        context.prec = 64
        return _read(text, (offset, limit))


def read(text):
    """Whole-message result; all published joint XML/JSON ceilings apply."""
    with localcontext() as context:
        context.prec = 64
        return _read(text, None)


def _link(element):
    uuid = reference(element)
    title = element.get(XLINK+'title')
    if uuid is None or title is not None and (len(title) > 256 or any(unicodedata.category(c) in ('Cc', 'Cf', 'Cs') for c in title)):
        raise _Reject('bad-reference')
    return {'uuid': uuid, 'title': title}


def _read(text, window):
    """Return bounded source descriptions without joins, serviceability or IO."""
    budget = Budget(MAX_FACT_CHARS)
    stats = {k: 0 for k in ('features', 'supported_features', 'unsupported_features',
                           'systems', 'equipment', 'rejected', 'components_examined',
                           'scalar_slots_examined', 'ignored_parts', 'selected_features')}
    candidates, seen = [], Counter()
    member_index = 0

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

    def position(part, ns, unread):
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
        latitude, longitude = map(Decimal, values)
        lat, lon = float(latitude), float(longitude)
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            raise _Reject('bad-coordinate')
        cells = {key: source(point, ns, key) for key in POSITION_FIELDS}
        accuracy = cells['horizontalAccuracy']
        if accuracy['value'] is not None and (number(accuracy) is None or not 0 <= Decimal(accuracy['value']) <= 100000 or accuracy['uom'] not in ('M', 'KM', 'FT', 'NM')):
            raise _Reject('bad-values')
        rounded_lat = latitude.quantize(Decimal('0.000001'))
        rounded_lon = longitude.quantize(Decimal('0.000001'))
        rounded = rounded_lat != latitude or rounded_lon != longitude
        axis_explicit = any(e.get('axisLabels') is not None for e in (point, pos))
        if not axis_explicit:
            unread.append({'field': 'position-axis-unconfirmed', 'count': 1})
        if rounded:
            unread.append({'field': 'position-rounded', 'count': 1})
        if any(cells[k]['present'] for k in ('elevation', 'geoidUndulation', 'verticalDatum', 'verticalAccuracy')):
            unread.append({'field': 'vertical-values-uninterpreted', 'count': 1})
        return {'sourceCoordinates': values, 'axisOrderConfirmed': axis_explicit, 'rounded': rounded, 'lat': float(rounded_lat), 'lon': float(rounded_lon), 'datum': 'WGS84',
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
        nonlocal member_index
        index = member_index
        member_index += 1
        kind = feature.tag[len(ns):] if feature.tag.startswith(ns) else ''
        identifiers = feature.findall(GML+'identifier')
        uuids = [scalar(e).lower() for e in identifiers if scalar(e) and UUID.fullmatch(scalar(e))]
        for uuid in uuids:
            seen[uuid] += 1
        if kind not in FIELDS:
            stats['unsupported_features'] += 1
            return
        stats['supported_features'] += 1
        if window is not None and not window[0] <= index < window[0]+window[1]:
            return
        stats['selected_features'] += 1
        uuid = uuids[0] if len(identifiers) == len(uuids) == 1 else None
        fact = reason = None
        try:
            if uuid is None or identifiers[0].get('codeSpace') != 'urn:uuid:' or set(identifiers[0].attrib) != {'codeSpace'}:
                raise _Reject('bad-identity')
            _shape(feature, {GML+'identifier', ns+'timeSlice'})
            part, ignored_slices = _slice(feature, ns, kind)
            allowed = {GML+'validTime'} | {ns+k for k in FIELDS[kind]+IGNORED+('interpretation', 'featureLifetime', 'location')}
            if kind == 'Navaid':
                allowed |= {ns+k for k in ('navaidEquipment', 'servedAirport', 'runwayDirection')}
            _shape(part, allowed)
            stamp = _stamp(part, ns)
            fields = {key: source(part, ns, key) for key in FIELDS[kind]}
            frequency = fields.get('frequency')
            hz = None
            unread = [{'field': key, 'count': len(part.findall(ns+key))} for key in IGNORED if part.findall(ns+key)]
            if ignored_slices:
                unread.append({'field': 'timeSlice', 'count': ignored_slices})
            if frequency and frequency['value'] is not None:
                units = {'HZ': 1, 'KHZ': 1000, 'MHZ': 1000000}
                raw = frequency['value']
                if not FREQUENCY.fullmatch(raw) or frequency['uom'] not in units:
                    raise _Reject('bad-values')
                converted = Decimal(raw)*units[frequency['uom']]
                if not 0 < converted <= 1000000000000:
                    raise _Reject('bad-values')
                band = FREQUENCY_BANDS.get(kind)
                if band is not None and not band[0] <= converted <= band[1]:
                    unread.append({'field': 'frequency-outside-type-band', 'count': 1})
                else:
                    hz = float(converted)
            stats['ignored_parts'] += sum(v['count'] for v in unread if v['field'] in IGNORED or v['field'] == 'timeSlice')
            links = {key: [_link(v) for v in part.findall(ns+key)] for key in ('servedAirport', 'runwayDirection')} if kind == 'Navaid' else {}
            if any(len(v) > 32 for v in links.values()):
                raise _Reject('resource-limit')
            fact = budget.object({'feature': kind, 'uuid': uuid, 'snapshot': stamp,
                'lifetime': _lifetime(part, ns), 'sourceValues': fields,
                'position': position(part, ns, unread), 'components': components(part, ns) if kind == 'Navaid' else budget.array([]),
                'references': links, 'frequencyHz': hz, 'unread': unread, 'requiresReview': True})
        except _Reject as error:
            reason = str(error)
            if reason not in REASONS:
                raise
        candidates.append((kind, uuid, uuids, fact, reason))

    stats['features'] = scan(text, consume, max_chars=MAX_CHARS, max_nodes=MAX_NODES,
                             max_depth=MAX_DEPTH, max_features=MAX_FEATURES)
    if not stats['supported_features']:
        raise ValueError('no supported AIXM navaid component')
    if window is not None and window[0] > stats['features']:
        raise ValueError('navaid part offset beyond message')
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
    envelope = {'systems': budget.array(systems), 'equipment': budget.array(equipment),
                'rejected': budget.array(rejected), 'stats': stats}
    if window is not None:
        offset, limit = window
        following = offset+limit
        envelope['part'] = {'offset': offset, 'limit': limit, 'totalMembers': stats['features'],
                            'nextOffset': following if following < stats['features'] else None}
    result = budget.finish(budget.object(envelope))
    if len(encoded(result)) > MAX_OUTPUT_CHARS:
        raise ValueError('navaid component output bound')
    return result
