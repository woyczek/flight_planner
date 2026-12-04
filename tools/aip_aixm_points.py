"""Pure bounded AIXM point/navaid snapshots with explicit CRS and AD scope.

No IO, registry, matching, procedure enrichment or base publication. Snapshot
facts never qualify a different document's datum or a future operational date.
"""
import datetime
import json
import math
import re
import unicodedata
import xml.etree.ElementTree as ET

MAX_CHARS = 32000000
MAX_NODES = 400000
MAX_DEPTH = 40
MAX_FEATURES = 20000
MAX_OUTPUT_CHARS = 8000000
MAX_FIELD = 128
GML = '{http://www.opengis.net/gml/3.2}'
XLINK = '{http://www.w3.org/1999/xlink}'
XSI = '{http://www.w3.org/2001/XMLSchema-instance}'
VERSIONS = ('http://www.aixm.aero/schema/5.1', 'http://www.aixm.aero/schema/5.1.1')
KINDS = {'DesignatedPoint': ('DesignatedPointTimeSlice', 'Point'), 'Navaid': ('NavaidTimeSlice', 'ElevatedPoint')}
CRS = ('urn:ogc:def:crs:EPSG::4326', 'EPSG:4326', 'http://www.opengis.net/def/crs/EPSG/0/4326')
_UUID = re.compile(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')
_ID = re.compile(r'^[A-Z0-9]{1,7}$')
_AD = re.compile(r'^[A-Z][A-Z0-9]{1,7}$')
_NUMBER = re.compile(r'^[+-]?[0-9]{1,3}(?:[.][0-9]{1,12})?$')
_TIME = re.compile(r'^20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$')
_XML_ID = re.compile(r'^[A-Za-z_][A-Za-z0-9_.-]{0,119}$')
REASONS = ('bad-identity', 'ambiguous-snapshot', 'missing-snapshot', 'bad-snapshot',
           'bad-scope', 'missing-position', 'unsupported-crs', 'bad-coordinate',
           'duplicate-identifier', 'duplicate-uuid', 'outside-lifetime', 'bad-values')


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def _text(element):
    if element is None or list(element) or element.get(XSI + 'nil', 'false') not in ('false', '0'):
        return None
    value = (element.text or '').strip()
    if len(value) > MAX_FIELD or any(unicodedata.category(c) in ('Cc', 'Cf', 'Cs') for c in value):
        return None
    return value


def _one(element, path):
    values = element.findall(path)
    return _text(values[0]) if len(values) == 1 else None


def _optional(element, path):
    values = element.findall(path)
    if not values:
        return None, True
    if len(values) != 1:
        return None, False
    item = values[0]
    if item.get(XSI + 'nil') in ('true', '1'):
        return None, not list(item) and not (item.text or '').strip()
    value = _text(item)
    return value or None, value is not None


def _instant(value):
    if not isinstance(value, str) or not _TIME.fullmatch(value):
        return None
    try:
        datetime.datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ')
    except ValueError:
        return None
    return value


def _feature(feature, ns):
    """Return source identity, a qualified candidate or one fixed refusal code."""
    kind = next((name for name in KINDS if feature.tag == ns + name), None)
    if kind is None:
        raise ValueError('unsupported AIXM point feature')
    slice_name, position_name = KINDS[kind]
    uuid = _one(feature, GML + 'identifier')
    ident = scope = None
    if uuid is None or not _UUID.fullmatch(uuid):
        return (ident, None, scope), None, None, 'bad-identity'
    uuid = uuid.lower()
    identifier = feature.find(GML + 'identifier')
    if identifier.get('codeSpace') != 'urn:uuid:':
        return (ident, uuid, scope), None, None, 'bad-identity'
    slices = feature.findall(ns + 'timeSlice/' + ns + slice_name)
    if len(slices) != 1:
        return (ident, uuid, scope), None, None, 'ambiguous-snapshot'
    part = slices[0]
    ident = _one(part, ns + 'designator')
    airports = part.findall(ns + 'airportHeliport')
    if airports:
        if len(airports) != 1:
            return (ident, uuid, scope), None, None, 'bad-scope'
        airport = airports[0]
        code, href = airport.get(XLINK + 'title'), airport.get(XLINK + 'href', '')
        if not href.startswith('urn:uuid:') or not _UUID.fullmatch(href[9:]) or code is not None and (len(code) > 256 or any(unicodedata.category(c) in ('Cc', 'Cf', 'Cs') for c in code)):
            return (ident, uuid, scope), None, None, 'bad-scope'
        scope = {'designator': code if code and _AD.fullmatch(code) else None, 'uuid': href[9:].lower(), 'title': code}
    identity = (ident if isinstance(ident, str) and _ID.fullmatch(ident) else None, uuid, scope)
    stamp = _one(part, GML + 'validTime/' + GML + 'TimeInstant/' + GML + 'timePosition')
    if stamp is None:
        return identity, None, None, 'missing-snapshot'
    if _instant(stamp) is None:
        return identity, None, None, 'bad-snapshot'
    if identity[0] is None or _one(part, ns + 'interpretation') != 'SNAPSHOT':
        return identity, None, stamp, 'bad-identity'
    lifetime = part.findall(ns + 'featureLifetime/' + GML + 'TimePeriod')
    if len(lifetime) > 1:
        return identity, None, stamp, 'bad-values'
    if lifetime:
        period = lifetime[0]
        begin = _instant(_one(period, GML + 'beginPosition'))
        ends = period.findall(GML + 'endPosition')
        end = _instant(_text(ends[0])) if len(ends) == 1 else None
        unknown_end = len(ends) == 1 and not (ends[0].text or '').strip() and ends[0].get('indeterminatePosition') == 'unknown'
        if begin is None or not (end or unknown_end):
            return identity, None, stamp, 'bad-values'
        if stamp < begin or end and stamp >= end:
            return identity, None, stamp, 'outside-lifetime'
    locations = part.findall(ns + 'location')
    if len(locations) != 1 or len(locations[0]) != 1 or locations[0][0].tag != ns + position_name or locations[0].get(XLINK + 'href') is not None:
        return identity, None, stamp, 'missing-position'
    point = locations[0][0]
    if point.get(XSI + 'nil', 'false') not in ('false', '0') or point.get(XLINK + 'href') is not None:
        return identity, None, stamp, 'missing-position'
    values = point.findall(GML + 'pos')
    if len(values) != 1:
        return identity, None, stamp, 'missing-position'
    if any(c.tag.startswith(GML) and c.tag != GML + 'pos' for c in point):
        return identity, None, stamp, 'bad-coordinate'
    pos = values[0]
    if pos.get(XLINK + 'href') is not None or any(e.get('axisLabels') not in (None, 'Lat Long', 'latitude longitude') or e.get('uomLabels') not in (None, 'deg deg') for e in (point, pos)):
        return identity, None, stamp, 'unsupported-crs'
    refs = {e.get('srsName') for e in (point, pos) if e.get('srsName') is not None}
    if not refs or not refs.issubset(CRS) or point.get('srsDimension', '2') != '2' or pos.get('srsDimension', '2') != '2':
        return identity, None, stamp, 'unsupported-crs'
    raw = _text(pos)
    numbers = raw.split() if raw else []
    if len(numbers) != 2 or any(not _NUMBER.fullmatch(v) for v in numbers):
        return identity, None, stamp, 'bad-coordinate'
    lat, lon = map(float, numbers)
    if not -90 <= lat <= 90 or not -180 <= lon <= 180 or not all(map(math.isfinite, (lat, lon))):
        return identity, None, stamp, 'bad-coordinate'
    name, name_ok = _optional(part, ns + 'name')
    point_type, kind_ok = _optional(part, ns + 'type')
    if not name_ok or not kind_ok:
        return identity, None, stamp, 'bad-values'
    return identity, {'feature': kind, 'id': ident, 'uuid': uuid, 'scope': scope, 'name': name, 'type': point_type,
                      'lat': round(lat, 6), 'lon': round(lon, 6), 'datum': 'WGS84', 'crs': point.get('srsName') or pos.get('srsName')}, stamp, None


def read(text):
    """Read an in-memory AIXMBasicMessage, not a path or a general XML package."""
    if not isinstance(text, str) or not text or len(text) > MAX_CHARS:
        raise ValueError('AIXM snapshot text bound or type')
    upper = text.upper()
    if '<!DOCTYPE' in upper or '<!ENTITY' in upper:
        raise ValueError('AIXM declarations unsupported')
    del upper
    parser = ET.XMLPullParser(events=('start', 'end'))
    stack = []
    ids = set()
    nodes = features = unsupported = 0
    candidates = []
    stamps = set()
    ns = member = None
    try:
        for start in range(0, len(text), 65536):
            parser.feed(text[start:start + 65536])
            for event, element in parser.read_events():
                if event == 'start':
                    nodes += 1
                    stack.append(element.tag)
                    if nodes > MAX_NODES or len(stack) > MAX_DEPTH:
                        raise ValueError('AIXM XML complexity bound')
                    if len(stack) == 1:
                        version = next((v for v in VERSIONS if element.tag == '{' + v + '/message}AIXMBasicMessage'), None)
                        if version is None:
                            raise ValueError('unsupported AIXM message')
                        ns, member = '{' + version + '}', '{' + version + '/message}hasMember'
                    if len(element.attrib) > 32 or any(len(k) > 256 or len(v) > 4000 for k, v in element.attrib.items()):
                        raise ValueError('AIXM attribute bound')
                    source_id = element.get(GML + 'id')
                    if source_id is not None:
                        if not _XML_ID.fullmatch(source_id) or source_id in ids:
                            raise ValueError('invalid or duplicate AIXM XML identity')
                        ids.add(source_id)
                else:
                    if len(element.text or '') > 4000 or len(element.tail or '') > 4000:
                        raise ValueError('AIXM node text bound')
                    if len(stack) == 2:
                        if element.tag == member:
                            features += 1
                            if features > MAX_FEATURES:
                                raise ValueError('AIXM feature bound')
                            if len(element) != 1:
                                raise ValueError('ambiguous AIXM member')
                            feature = element[0]
                            kind = next((name for name in KINDS if feature.tag == ns + name), None)
                            if kind is not None:
                                slice_name = KINDS[kind][0]
                                for time in feature.findall(ns + 'timeSlice/' + ns + slice_name + '/' + GML + 'validTime/' + GML + 'TimeInstant/' + GML + 'timePosition'):
                                    value = _instant(_text(time))
                                    if value:
                                        stamps.add(value)
                                        if len(stamps) > 1:
                                            raise ValueError('mixed AIXM snapshot dates')
                                identity, point, stamp, reason = _feature(feature, ns)
                                subtype = _one(feature, ns + 'timeSlice/' + ns + slice_name + '/' + ns + 'type')
                                candidates.append([identity, point, reason, kind, subtype])
                                if stamp:
                                    stamps.add(stamp)
                                    if len(stamps) > 1:
                                        raise ValueError('mixed AIXM snapshot dates')
                            else:
                                unsupported += 1
                        elif element.tag != ns + 'messageMetadata':
                            raise ValueError('unsupported AIXM root child')
                        element.clear()
                    stack.pop()
        parser.close()
    except (ET.ParseError, UnicodeError):
        raise ValueError('invalid AIXM XML') from None
    if not candidates:
        raise ValueError('no supported AIXM point feature')
    by_uuid, by_ident, nav_ids = {}, {}, {}
    for i, (identity, point, reason, kind, subtype) in enumerate(candidates):
        ident, uuid, scope = identity
        if uuid:
            by_uuid.setdefault(uuid, []).append(i)
        if ident:
            by_ident.setdefault((kind, subtype if kind == 'Navaid' else None, ident, scope['uuid'] if scope else None), []).append(i)
            if kind == 'Navaid':
                nav_ids.setdefault((ident, scope['uuid'] if scope else None), []).append(i)
    for indices in nav_ids.values():
        if len(indices) > 1 and any(candidates[i][4] is None for i in indices):
            for i in indices:
                candidates[i][1] = None
                candidates[i][2] = 'duplicate-identifier'
    for group, reason in ((by_ident, 'duplicate-identifier'), (by_uuid, 'duplicate-uuid')):
        for indices in group.values():
            if len(indices) > 1:
                for i in indices:
                    candidates[i][1] = None
                    candidates[i][2] = reason
    out = {'snapshot': next(iter(stamps), None), 'points': [], 'rejected': [],
           'stats': {'features': features, 'unsupported_features': unsupported,
                     'points': 0, 'rejected': 0}}
    used = len(dump(out))
    for identity, point, reason, kind, subtype in candidates:
        key = 'points' if point is not None else 'rejected'
        item = point if point is not None else {'feature': kind, 'type': subtype, 'id': identity[0], 'uuid': identity[1], 'scope': identity[2], 'reason': reason}
        used += len(dump(item)) + bool(out[key])
        if used > MAX_OUTPUT_CHARS:
            raise ValueError('AIXM point output bound')
        out[key].append(item)
    out['stats'].update(points=len(out['points']), rejected=len(out['rejected']))
    if len(dump(out)) > MAX_OUTPUT_CHARS:
        raise ValueError('AIXM point output bound')
    return out
