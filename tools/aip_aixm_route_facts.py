"""Pure AIXM route availability, vertical-layer and explicit level-column facts.

No route geometry, schedule/permission evaluation, inferred parity or base
installation. Every returned fact requires its owner's operational review.
"""
import datetime
import re
import unicodedata
from aip_aixm_snapshot import scan, scalar, single, GML, XLINK, XSI
from aip_aixm_cells import UUID, reference, cell, number, measure
from aip_fact_budget import Budget, encoded

NS = '{http://www.aixm.aero/schema/5.1.1}'
MAX_CHARS, MAX_NODES, MAX_DEPTH, MAX_FEATURES = 32000000, 400000, 40, 5000
MAX_FACT_CHARS = 16000000
MAX_OUTPUT_CHARS = 16000000
MAX_AVAILABILITIES = 20000
MAX_LAYERS = 10000
MAX_TIMESHEETS = 10000
MAX_NOTES = 10000
MAX_COLUMNS = 64
MAX_TABLES = 64
MAX_LEVEL_VALUES = 16384
MAX_LEVELS_PER_COLUMN = 256
MAX_AVAILABILITIES_PER_SEGMENT = 64
MAX_LAYERS_PER_AVAILABILITY = 64
MAX_TIMESHEETS_PER_AVAILABILITY = 32
MAX_NOTES_PER_OWNER = 64
MAX_TRANSLATIONS_PER_NOTE = 16
KINDS = ('RouteSegment', 'StandardLevelColumn', 'StandardLevelTable')
CHOICES = {'pointChoice_fixDesignatedPoint': 'DesignatedPoint', 'pointChoice_navaidSystem': 'Navaid'}
TIME = re.compile(r'^20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z?$')
META = {GML + 'validTime', NS + 'interpretation', NS + 'featureLifetime'}
SEGMENT_FIELDS = ('level', 'pathType', 'trueTrack', 'magneticTrack', 'reverseTrueTrack', 'reverseMagneticTrack', 'length', 'minimumObstacleClearanceAltitude', 'widthLeft', 'widthRight', 'turnDirection', 'signalGap', 'minimumEnrouteAltitude', 'minimumCrossingAtEnd', 'minimumCrossingAtEndReference', 'maximumCrossingAtEnd', 'maximumCrossingAtEndReference', 'navigationType', 'requiredNavigationPerformance', 'designatorSuffix')
SHEET_FIELDS = ('timeReference', 'startDate', 'endDate', 'day', 'dayTil', 'startTime', 'endTime', 'startEvent', 'startTimeRelativeEvent', 'startEventInterpretation', 'endEvent', 'endTimeRelativeEvent', 'endEventInterpretation', 'daylightSavingAdjust', 'excluded')
REASONS = ('bad-identity', 'ambiguous-snapshot', 'bad-snapshot', 'bad-reference', 'bad-endpoint', 'unsupported-field', 'bad-values', 'duplicate-uuid')


class _Bad(ValueError):
    pass


def _time(value):
    if not isinstance(value, str) or not TIME.fullmatch(value):
        return None
    try:
        datetime.datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return None
    return {'value': value, 'timezone': 'Z' if value.endswith('Z') else None}


def _bounded(value, limit=128, multiline=False):
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > limit or any(unicodedata.category(c) in ('Cf', 'Cs') or unicodedata.category(c) == 'Cc' and not (multiline and c in '\r\n\t') for c in value):
        raise _Bad('bad-values')
    return value


def _cell(part, field):
    try:
        return cell(part, NS, field)
    except ValueError:
        raise _Bad('bad-values') from None


def _structure(part):
    if part.get(XSI + 'nil', 'false') not in ('false', '0') or part.get(XSI + 'type') is not None or part.get('nilReason') is not None:
        raise _Bad('bad-values')


def _allowed(part, fields):
    _structure(part)
    if any(c.tag not in fields for c in part):
        raise _Bad('unsupported-field')


def _one(parent, field, tag):
    values = parent.findall(NS + field)
    if len(values) != 1 or len(values[0]) != 1 or values[0][0].tag != NS + tag:
        raise _Bad('bad-values')
    _structure(values[0])
    _structure(values[0][0])
    return values[0][0]


def _link(parent, field, optional=False):
    nodes = parent.findall(NS + field)
    if not nodes and optional:
        return None
    if len(nodes) == 1:
        node = nodes[0]
        if optional and node.get(XSI + 'nil') in ('true', '1') and not list(node) and not (node.text or '').strip() and node.get(XLINK + 'href') is None:
            return None
        value = reference(node)
        if value is not None:
            return value
    raise _Bad('bad-reference')


def _endpoint(part, field):
    try:
        point = _one(part, field, 'EnRouteSegmentPoint')
    except _Bad:
        raise _Bad('bad-endpoint') from None
    if len(point) != 1 or point[0].tag not in {NS + c for c in CHOICES}:
        raise _Bad('bad-endpoint')
    target = reference(point[0])
    if target is None:
        raise _Bad('bad-endpoint')
    return {'feature': CHOICES[point[0].tag[len(NS):]], 'uuid': target,
            'title': _bounded(point[0].get(XLINK + 'title'), 4000)}


def _context(feature, kind):
    uuid = single(feature, GML + 'identifier')
    if uuid is None or not UUID.fullmatch(uuid) or feature.find(GML + 'identifier').get('codeSpace') != 'urn:uuid:':
        raise _Bad('bad-identity')
    _allowed(feature, {GML + 'identifier', NS + 'timeSlice'})
    if feature.get(XSI + 'nil', 'false') not in ('false', '0') or feature.get(XSI + 'type') is not None:
        raise _Bad('bad-values')
    parts = feature.findall(NS + 'timeSlice')
    if len(parts) != 1 or len(parts[0]) != 1 or parts[0][0].tag != NS + kind + 'TimeSlice':
        raise _Bad('ambiguous-snapshot')
    _structure(parts[0])
    part = parts[0][0]
    validity = part.findall(GML + 'validTime')
    if len(validity) != 1 or len(validity[0]) != 1 or validity[0][0].tag != GML + 'TimeInstant' or single(part, NS + 'interpretation') != 'SNAPSHOT':
        raise _Bad('bad-snapshot')
    _structure(validity[0])
    _allowed(validity[0][0], {GML + 'timePosition'})
    stamp = _time(single(part, GML + 'validTime/' + GML + 'TimeInstant/' + GML + 'timePosition'))
    if stamp is None:
        raise _Bad('bad-snapshot')
    if part.get(XSI + 'nil', 'false') not in ('false', '0') or part.get(XSI + 'type') is not None:
        raise _Bad('bad-values')
    periods = part.findall(NS + 'featureLifetime')
    lifetime = None
    if periods:
        if len(periods) != 1 or len(periods[0]) != 1 or periods[0][0].tag != GML + 'TimePeriod':
            raise _Bad('bad-values')
        _structure(periods[0])
        period = periods[0][0]
        _allowed(period, {GML + 'beginPosition', GML + 'endPosition'})
        lifetime = {}
        for name in ('beginPosition', 'endPosition'):
            entries = period.findall(GML + name)
            if len(entries) != 1:
                raise _Bad('bad-values')
            text = scalar(entries[0])
            qualifier = _bounded(entries[0].get('indeterminatePosition'))
            if text and _time(text) is None or not text and qualifier is None:
                raise _Bad('bad-values')
            lifetime[name] = {'value': text or None, 'indeterminate': qualifier}
    return uuid.lower(), part, stamp, lifetime


def read(text):
    b = Budget(MAX_FACT_CHARS)
    counts = {k: 0 for k in ('availability_objects_examined', 'layers_examined', 'timesheets_examined', 'notes_examined', 'level_values_examined', 'columns_examined', 'tables_examined', 'geometry_parts_unread')}
    candidates, stamps = [], set()
    unsupported = 0

    def tick(name, limit):
        counts[name] += 1
        if counts[name] > limit:
            raise ValueError('route fact cumulative collection bound')

    def vertical(part, field, ref_field=None):
        src = _cell(part, field)
        ref = _cell(part, ref_field) if ref_field else None
        unread = []
        unlimited = field == 'upperLimit' and src['value'] == 'UNL'
        feet = None if unlimited else measure(src, field, {'FT': 1, 'M': 1250 / 381, 'FL': 100}, -2000, 100000, unread)
        basis = ref['value'] if ref else None
        if basis not in (None, 'MSL', 'STD', 'SFC') or src['uom'] == 'FL' and basis not in (None, 'STD'):
            feet = None
            unread.append(field + '-reference')
        return b.object({'source': src, 'reference': ref, 'feet': feet, 'unlimited': unlimited, 'unread': unread})

    def notes(owner):
        annotations = owner.findall(NS + 'annotation')
        if len(annotations) > MAX_NOTES_PER_OWNER:
            raise ValueError('route annotation owner bound')
        out = []
        for annotation in annotations:
            tick('notes_examined', MAX_NOTES)
            if len(annotation) != 1 or annotation[0].tag != NS + 'Note':
                raise _Bad('bad-values')
            _structure(annotation)
            note = annotation[0]
            _allowed(note, {NS + c for c in ('propertyName', 'purpose', 'translatedNote')})
            translations = note.findall(NS + 'translatedNote')
            if len(translations) > MAX_TRANSLATIONS_PER_NOTE:
                raise ValueError('route note translation bound')
            texts = []
            for translation in translations:
                if len(translation) != 1 or translation[0].tag != NS + 'LinguisticNote':
                    raise _Bad('bad-values')
                _structure(translation)
                entry = translation[0]
                _allowed(entry, {NS + 'note', NS + 'lang'})
                nodes = entry.findall(NS + 'note')
                if len(nodes) != 1 or list(nodes[0]):
                    raise _Bad('bad-values')
                _structure(nodes[0])
                wording = _bounded((nodes[0].text or '').strip(), 4000, multiline=True)
                languages = {s for s in (entry.get('{http://www.w3.org/XML/1998/namespace}lang'), entry.get('lang'), _cell(entry, 'lang')['value']) if s is not None}
                if len(languages) > 1:
                    raise _Bad('bad-values')
                texts.append(b.object({'lang': _bounded(next(iter(languages), None)), 'text': wording}))
            out.append(b.object({'id': note.get(GML + 'id'), 'propertyName': _cell(note, 'propertyName'), 'purpose': _cell(note, 'purpose'), 'texts': b.array(texts)}))
        return b.array(out)

    def layer(part):
        tick('layers_examined', MAX_LAYERS)
        fields = ('upperLimit', 'upperLimitReference', 'lowerLimit', 'lowerLimitReference', 'altitudeInterpretation', 'discreteLevelSeries')
        _allowed(part, {NS + f for f in fields})
        return b.object({'id': part.get(GML + 'id'), 'lower': vertical(part, 'lowerLimit', 'lowerLimitReference'), 'upper': vertical(part, 'upperLimit', 'upperLimitReference'), 'altitudeInterpretation': _cell(part, 'altitudeInterpretation'), 'levelSeriesUuid': _link(part, 'discreteLevelSeries', optional=True)})

    def availability(part):
        tick('availability_objects_examined', MAX_AVAILABILITIES)
        _allowed(part, {NS + f for f in ('direction', 'cardinalDirection', 'status', 'levels', 'timeInterval', 'annotation')})
        levels, sheets = part.findall(NS + 'levels'), part.findall(NS + 'timeInterval')
        if len(levels) > MAX_LAYERS_PER_AVAILABILITY or len(sheets) > MAX_TIMESHEETS_PER_AVAILABILITY:
            raise ValueError('route availability child bound')
        ls, ts = [], []
        for item in levels:
            if len(item) != 1 or item[0].tag != NS + 'AirspaceLayer':
                raise _Bad('bad-values')
            _structure(item)
            ls.append(layer(item[0]))
        for item in sheets:
            tick('timesheets_examined', MAX_TIMESHEETS)
            if len(item) != 1 or item[0].tag != NS + 'Timesheet':
                raise _Bad('bad-values')
            _structure(item)
            sheet = item[0]
            _allowed(sheet, {NS + f for f in SHEET_FIELDS})
            ts.append(b.object({'id': sheet.get(GML + 'id'), **{f: _cell(sheet, f) for f in SHEET_FIELDS}}))
        cells = {f: _cell(part, f) for f in ('direction', 'cardinalDirection', 'status')}
        direction, unread = cells['direction']['value'], []
        if direction not in (None, 'FORWARD', 'BACKWARD', 'BOTH', 'OTHER'):
            direction = None
            unread.append('direction')
        return b.object({'id': part.get(GML + 'id'), 'direction': direction, 'status': cells['status']['value'], 'sourceValues': cells, 'layers': b.array(ls), 'timesheets': b.array(ts), 'notes': notes(part), 'unread': unread, 'requiresReview': True})

    def record(feature, kind):
        uuid, part, stamp, lifetime = _context(feature, kind)
        base = {'uuid': uuid, 'lifetime': lifetime, 'requiresReview': True}
        if kind == 'RouteSegment':
            structural = ('start', 'end', 'routeFormed', 'curveExtent', 'availability', 'annotation', 'upperLimit', 'lowerLimit', 'upperLimitReference', 'lowerLimitReference')
            _allowed(part, META | {NS + f for f in SEGMENT_FIELDS + structural})
            start, end, route = _endpoint(part, 'start'), _endpoint(part, 'end'), _link(part, 'routeFormed')
            values = part.findall(NS + 'availability')
            if len(values) > MAX_AVAILABILITIES_PER_SEGMENT:
                raise ValueError('route segment availability bound')
            avs = []
            for item in values:
                if len(item) != 1 or item[0].tag != NS + 'RouteAvailability':
                    raise _Bad('bad-values')
                _structure(item)
                avs.append(availability(item[0]))
            counts['geometry_parts_unread'] += len(part.findall(NS + 'curveExtent'))
            cells = {field: _cell(part, field) for field in SEGMENT_FIELDS}
            unread = []
            length = measure(cells['length'], 'length', {'NM': 1, 'M': 1 / 1852, 'KM': 1000 / 1852}, 0, 20000, unread)
            tracks = {}
            for field in ('trueTrack', 'magneticTrack', 'reverseTrueTrack', 'reverseMagneticTrack'):
                c = cells[field]
                value = number(c)
                if c['value'] is not None and (value is None or not 0 <= value <= 360 or c['uom'] not in (None, 'DEG')):
                    unread.append(field)
                    value = None
                tracks[field] = value
            return b.object({**base, 'routeUuid': route, 'start': start, 'end': end, 'publishedLengthNm': length, 'publishedTracksDeg': tracks, 'lower': vertical(part, 'lowerLimit', 'lowerLimitReference'), 'upper': vertical(part, 'upperLimit', 'upperLimitReference'), 'sourceValues': cells, 'availability': b.array(avs), 'notes': notes(part), 'unread': unread})
        if kind == 'StandardLevelColumn':
            tick('columns_examined', MAX_COLUMNS)
            _allowed(part, META | {NS + f for f in ('series', 'unitOfMeasurement', 'separation', 'level', 'levelTable')})
            values = part.findall(NS + 'level')
            if len(values) > MAX_LEVELS_PER_COLUMN:
                raise ValueError('route standard-column level bound')
            levels = []
            for value in values:
                tick('level_values_examined', MAX_LEVEL_VALUES)
                if len(value) != 1 or value[0].tag != NS + 'StandardLevel':
                    raise _Bad('bad-values')
                _allowed(value[0], {NS + 'verticalDistance'})
                _structure(value)
                levels.append(vertical(value[0], 'verticalDistance'))
            return b.object({**base, 'series': _cell(part, 'series'), 'separation': _cell(part, 'separation'), 'unitOfMeasurement': _cell(part, 'unitOfMeasurement'), 'tableUuid': _link(part, 'levelTable'), 'levels': b.array(levels)})
        tick('tables_examined', MAX_TABLES)
        _allowed(part, META | {NS + f for f in ('name', 'standardICAO')})
        return b.object({**base, 'name': _cell(part, 'name'), 'standardICAO': _cell(part, 'standardICAO')})

    def consume(ns, feature):
        nonlocal unsupported
        if ns != NS:
            raise ValueError('unsupported route-fact schema')
        kind = next((name for name in KINDS if feature.tag == NS + name), None)
        if kind is None:
            unsupported += 1
            return
        for time in feature.findall(NS + 'timeSlice/' + NS + kind + 'TimeSlice/' + GML + 'validTime/' + GML + 'TimeInstant/' + GML + 'timePosition'):
            value = _time(scalar(time))
            if value:
                stamps.add((value['value'], value['timezone']))
                if len(stamps) > 1:
                    raise ValueError('mixed route-fact snapshots')
        raw = single(feature, GML + 'identifier')
        uuid = raw.lower() if raw and UUID.fullmatch(raw) else None
        aliases = {v.lower() for item in feature.findall(GML + 'identifier') if (v := scalar(item)) and UUID.fullmatch(v)}
        try:
            fact, reason = record(feature, kind), None
        except _Bad as error:
            fact, reason = None, str(error)
        candidates.append([kind, uuid, fact, reason, aliases])

    total = scan(text, consume, max_chars=MAX_CHARS, max_nodes=MAX_NODES,
                 max_depth=MAX_DEPTH, max_features=MAX_FEATURES)
    if not candidates:
        raise ValueError('no supported AIXM route fact')
    identities = {}
    for i, candidate in enumerate(candidates):
        for uuid in candidate[4]:
            identities.setdefault(uuid, []).append(i)
    for indices in identities.values():
        if len(indices) > 1:
            for i in indices:
                candidates[i][2], candidates[i][3] = None, 'duplicate-uuid'
    arrays = {name: [] for name in ('segments', 'columns', 'tables', 'rejected')}
    categories = dict(zip(KINDS, ('segments', 'columns', 'tables')))
    for kind, uuid, fact, reason, aliases in candidates:
        if fact is None:
            arrays['rejected'].append(b.object({'feature': kind, 'uuid': uuid, 'reason': reason}))
        else:
            arrays[categories[kind]].append(fact)
    snapshot = None
    if stamps:
        value, zone = next(iter(stamps))
        snapshot = {'value': value, 'timezone': zone}
    stats = {'features': total, 'unsupported_features': unsupported, **{k: len(v) for k, v in arrays.items()}, **counts}
    root = b.object({'snapshot': snapshot, **{k: b.array(v) for k, v in arrays.items()}, 'stats': stats})
    out = b.finish(root)
    def unreads(value):
        if isinstance(value, dict):
            return len(value.get('unread', [])) + sum(unreads(v) for k, v in value.items() if k != 'unread')
        return sum(unreads(v) for v in value) if isinstance(value, list) else 0
    out['stats']['unread_fields'] = unreads(out)
    columns = {v['uuid'] for v in out['columns']}
    tables = {v['uuid'] for v in out['tables']}
    out['stats']['unresolved_series_refs'] = sum(bool(layer['levelSeriesUuid']) and layer['levelSeriesUuid'] not in columns for segment in out['segments'] for av in segment['availability'] for layer in av['layers'])
    out['stats']['unresolved_table_refs'] = sum(v['tableUuid'] not in tables for v in out['columns'])
    if len(encoded(out)) > MAX_OUTPUT_CHARS:
        raise ValueError('route fact output bound')
    return out
