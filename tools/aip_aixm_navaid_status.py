"""Pure bounded source status/schedule/annotation facts for AIXM navaids.

This component supplies no position, serviceability decision, schedule evaluation,
network access or storage. Every part revalidates the whole retained message.
"""
import re
import unicodedata
from collections import Counter
from aip_aixm_snapshot import scan, scalar, GML, XSI
from aip_aixm_cells import UUID, cell
from aip_aixm_status_rules import KINDS, Rejection as _Reject, check_shape as _shape, one as _one, select_snapshot as _slice, snapshot as _stamp, lifetime as _lifetime, local_reference as _link, validate_source_cell
from aip_fact_budget import Budget, encoded

MAX_CHARS, MAX_NODES, MAX_DEPTH, MAX_FEATURES = 32000000, 400000, 40, 20000
MAX_PART_MEMBERS = 128
MAX_FACT_CHARS = MAX_OUTPUT_CHARS = 16000000
MAX_STATUSES, MAX_SHEETS, MAX_NOTES, MAX_TRANSLATIONS, MAX_SCALARS = 2048, 4096, 2048, 4096, 65536
MAX_STATUS_PER_OWNER, MAX_SHEETS_PER_STATUS, MAX_AUTHORITIES_PER_OWNER = 32, 32, 32
MAX_NOTES_PER_OWNER, MAX_TRANSLATIONS_PER_NOTE = 64, 16
SHEET_FIELDS = ('timeReference', 'startDate', 'endDate', 'day', 'dayTil', 'startTime', 'endTime',
                'startEvent', 'startTimeRelativeEvent', 'startEventInterpretation', 'endEvent',
                'endTimeRelativeEvent', 'endEventInterpretation', 'daylightSavingAdjust', 'excluded')
XML_LANG = '{http://www.w3.org/XML/1998/namespace}lang'
LANG = re.compile(r'^[A-Za-z]{3}$')
REASONS = ('bad-identity', 'bad-snapshot', 'bad-lifetime', 'bad-values', 'bad-reference',
           'unsupported-field', 'resource-limit', 'duplicate-uuid', 'bad-note')


def read(text, *, offset=0, limit=MAX_PART_MEMBERS):
    """One explicit physical-member part, with no operational interpretation."""
    if type(offset) is not int or not 0 <= offset <= MAX_FEATURES or type(limit) is not int or not 1 <= limit <= MAX_PART_MEMBERS:
        raise ValueError('invalid navaid status window')
    budget = Budget(MAX_FACT_CHARS)
    stats = {k: 0 for k in ('features', 'supported_features', 'unsupported_features', 'selected_features',
                           'records', 'rejected', 'statuses_examined', 'sheets_examined',
                           'notes_examined', 'translations_examined', 'scalar_slots_examined')}
    seen, candidates = Counter(), []
    index = 0

    def tick(key, maximum):
        stats[key] += 1
        if stats[key] > maximum:
            raise _Reject('resource-limit')

    def source(owner, ns, name):
        tick('scalar_slots_examined', MAX_SCALARS)
        try:
            result = cell(owner, ns, name)
        except ValueError:
            raise _Reject('bad-values') from None
        nodes = owner.findall(ns+name)
        return validate_source_cell(name, {'present': bool(nodes), 'nil': nodes[0].get(XSI+'nil', 'false') in ('true', '1') if nodes else None, **result})

    def bounded_items(owner, tag, maximum):
        result = owner.findall(tag)
        if len(result) > maximum:
            raise _Reject('resource-limit')
        return result

    def notes(owner, ns):
        result = []
        for holder in bounded_items(owner, ns+'annotation', MAX_NOTES_PER_OWNER):
            tick('notes_examined', MAX_NOTES)
            _shape(holder, {ns+'Note'})
            note = _one(holder, ns+'Note')
            _shape(note, {ns+k for k in ('propertyName', 'purpose', 'translatedNote')})
            texts = []
            for wrapper in bounded_items(note, ns+'translatedNote', MAX_TRANSLATIONS_PER_NOTE):
                tick('translations_examined', MAX_TRANSLATIONS)
                _shape(wrapper, {ns+'LinguisticNote'})
                entry = _one(wrapper, ns+'LinguisticNote')
                _shape(entry, {ns+'lang', ns+'note'}, ('lang', XML_LANG))
                wording = _one(entry, ns+'note')
                if list(wording) or set(wording.attrib)-{'lang', XML_LANG}:
                    raise _Reject('bad-note')
                language_values = [wording.get('lang'), wording.get(XML_LANG), entry.get('lang'), entry.get(XML_LANG), source(entry, ns, 'lang')['value']]
                if any(not LANG.fullmatch(v) for v in language_values if v is not None):
                    raise _Reject('bad-note')
                languages = {v.lower() for v in language_values if v is not None}
                content = wording.text or ''
                if len(languages) > 1 or len(content) > 4000 or any(unicodedata.category(c) in ('Cf', 'Cs') or unicodedata.category(c) == 'Cc' and c not in '\r\n\t' for c in content):
                    raise _Reject('bad-note')
                texts.append(budget.object({'id': entry.get(GML+'id'), 'lang': next(iter(languages), None), 'text': content}))
            result.append(budget.object({'id': note.get(GML+'id'), 'propertyName': source(note, ns, 'propertyName'),
                                         'purpose': source(note, ns, 'purpose'), 'texts': budget.array(texts)}))
        return budget.array(result)

    def statuses(owner, ns):
        result = []
        for holder in bounded_items(owner, ns+'availability', MAX_STATUS_PER_OWNER):
            tick('statuses_examined', MAX_STATUSES)
            _shape(holder, {ns+'NavaidOperationalStatus'})
            status = _one(holder, ns+'NavaidOperationalStatus')
            _shape(status, {ns+k for k in ('operationalStatus', 'timeInterval', 'annotation')})
            sheets = []
            for wrapper in bounded_items(status, ns+'timeInterval', MAX_SHEETS_PER_STATUS):
                tick('sheets_examined', MAX_SHEETS)
                _shape(wrapper, {ns+'Timesheet'})
                sheet = _one(wrapper, ns+'Timesheet')
                _shape(sheet, {ns+k for k in SHEET_FIELDS})
                sheets.append(budget.object({'id': sheet.get(GML+'id'), 'sourceValues': {key: source(sheet, ns, key) for key in SHEET_FIELDS}}))
            result.append(budget.object({'id': status.get(GML+'id'), 'operationalStatus': source(status, ns, 'operationalStatus'),
                                         'timesheets': budget.array(sheets), 'notes': notes(status, ns)}))
        return budget.array(result)

    def authorities(owner, ns):
        result = []
        for holder in bounded_items(owner, ns+'authority', MAX_AUTHORITIES_PER_OWNER):
            _shape(holder, {ns+'AuthorityForNavaidEquipment'})
            entry = _one(holder, ns+'AuthorityForNavaidEquipment')
            _shape(entry, {ns+'theOrganisationAuthority'})
            result.append(budget.object({'id': entry.get(GML+'id'), 'organisation': _link(_one(entry, ns+'theOrganisationAuthority'))}))
        return budget.array(result)

    def consume(ns, feature):
        nonlocal index
        current = index
        index += 1
        identifiers = feature.findall(GML+'identifier')
        uuids = [scalar(e).lower() for e in identifiers if scalar(e) and UUID.fullmatch(scalar(e))]
        for uuid in uuids:
            seen[uuid] += 1
        kind = feature.tag[len(ns):] if feature.tag.startswith(ns) else ''
        if kind not in KINDS:
            stats['unsupported_features'] += 1
            return
        stats['supported_features'] += 1
        if not offset <= current < offset+limit:
            return
        stats['selected_features'] += 1
        uuid = uuids[0] if len(identifiers) == len(uuids) == 1 else None
        fact = reason = None
        try:
            if uuid is None or identifiers[0].attrib != {'codeSpace': 'urn:uuid:'}:
                raise _Reject('bad-identity')
            _shape(feature, {GML+'identifier', ns+'timeSlice'})
            part, skipped = _slice(feature, ns, kind)
            handled = {'interpretation','featureLifetime','availability','annotation','authority'}
            _shape(part, {GML+'validTime'}|{child.tag for child in part if child.tag.startswith(ns)})
            counts=Counter(child.tag[len(ns):] for child in part if child.tag.startswith(ns) and child.tag[len(ns):] not in handled)
            if any(len(name)>128 for name in counts):raise _Reject('unsupported-field')
            unread=[{'field':name,'count':count} for name,count in counts.items()]
            if skipped:
                unread.append({'field': 'timeSlice', 'count': skipped})
            fact = budget.object({'feature': kind, 'uuid': uuid, 'snapshot': _stamp(part, ns), 'lifetime': _lifetime(part, ns),
                                  'publishedStatuses': statuses(part, ns), 'authorities': authorities(part, ns),
                                  'notes': notes(part, ns), 'unread': unread, 'requiresReview': True})
        except _Reject as error:
            reason = str(error)
            if reason not in REASONS:
                raise
        candidates.append((kind, uuid, uuids, fact, reason))

    stats['features'] = scan(text, consume, max_chars=MAX_CHARS, max_nodes=MAX_NODES, max_depth=MAX_DEPTH, max_features=MAX_FEATURES)
    if not stats['supported_features']:
        raise ValueError('no supported AIXM navaid status')
    if offset > stats['features']:
        raise ValueError('navaid status offset beyond message')
    records, rejected = [], []
    for kind, uuid, uuids, fact, reason in candidates:
        if any(seen[u] > 1 for u in uuids):
            fact, reason = None, 'duplicate-uuid'
        if fact is None:
            rejected.append(budget.object({'feature': kind, 'uuid': uuid, 'reason': reason}))
            stats['rejected'] += 1
        else:
            records.append(fact)
            stats['records'] += 1
    next_offset = offset+limit
    result = budget.finish(budget.object({'records': budget.array(records), 'rejected': budget.array(rejected), 'stats': stats,
        'part': {'offset': offset, 'limit': limit, 'totalMembers': stats['features'], 'nextOffset': next_offset if next_offset < stats['features'] else None}}))
    if len(encoded(result)) > MAX_OUTPUT_CHARS:
        raise ValueError('navaid status output bound')
    return result
