"""Public pure source-structure and closed schedule rules for navaid status facts.

No dependency on the component reader; no schedule or availability evaluation.
"""
import datetime
import re
import unicodedata
from aip_aixm_snapshot import scalar, GML, XLINK
from aip_aixm_cells import UUID, reference

KINDS = ('Navaid','VOR','DME','NDB','TACAN','Localizer','Glidepath','MarkerBeacon')
TIME = re.compile(r'^20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z?$')


class Rejection(ValueError):
    pass

def check_shape(element, children, attrs=()):
    if set(element.attrib) - ({GML+'id'} | set(attrs)) or any(c.tag not in children for c in element):
        raise Rejection('unsupported-field')
    if (element.text or '').strip() or any((c.tail or '').strip() for c in element):
        raise Rejection('bad-values')

def one(parent, tag, reason='bad-values'):
    found = parent.findall(tag)
    if len(found) != 1:
        raise Rejection(reason)
    return found[0]

def timestamp(value):
    if not isinstance(value, str) or not TIME.fullmatch(value) or int(value[11:13]) > 23:
        raise Rejection('bad-snapshot')
    try:
        datetime.datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        raise Rejection('bad-snapshot') from None
    return {'value': value, 'timezone': 'Z' if value.endswith('Z') else None}

def snapshot(part, ns):
    valid = one(part, GML+'validTime', 'bad-snapshot')
    check_shape(valid, {GML+'TimeInstant'})
    instant = one(valid, GML+'TimeInstant', 'bad-snapshot')
    check_shape(instant, {GML+'timePosition'})
    position = one(instant, GML+'timePosition', 'bad-snapshot')
    if position.attrib:
        raise Rejection('bad-snapshot')
    interpretation = one(part, ns+'interpretation', 'bad-snapshot')
    if interpretation.attrib or scalar(interpretation) != 'SNAPSHOT':
        raise Rejection('bad-snapshot')
    return timestamp(scalar(position))

def lifetime_values(part, ns):
    items = part.findall(ns+'featureLifetime')
    if not items:
        return None
    if len(items) != 1:
        raise Rejection('bad-lifetime')
    check_shape(items[0], {GML+'TimePeriod'})
    period = one(items[0], GML+'TimePeriod', 'bad-lifetime')
    check_shape(period, {GML+'beginPosition', GML+'endPosition'})
    result = {}
    for key in ('beginPosition', 'endPosition'):
        entry = one(period, GML+key, 'bad-lifetime')
        qualifier = entry.get('indeterminatePosition')
        if list(entry) or set(entry.attrib)-{'indeterminatePosition'} or qualifier not in (None, 'unknown', 'before', 'after', 'now'):
            raise Rejection('bad-lifetime')
        text = (entry.text or '').strip()
        if bool(text) == (qualifier is not None):
            raise Rejection('bad-lifetime')
        if text:
            timestamp(text)
        result[key] = {'value': text or None, 'indeterminate': qualifier}
    return result

def lifetime(part, ns):
    try:
        return lifetime_values(part, ns)
    except Rejection:
        raise Rejection('bad-lifetime') from None

def select_snapshot(feature, ns, kind):
    wrappers = feature.findall(ns+'timeSlice')
    selected = []
    for wrapper in wrappers:
        check_shape(wrapper, {ns+kind+'TimeSlice'})
        part = one(wrapper, ns+kind+'TimeSlice', 'bad-snapshot')
        interpretation = one(part, ns+'interpretation', 'bad-snapshot')
        if interpretation.attrib or scalar(interpretation) not in ('SNAPSHOT', 'BASELINE', 'PERMDELTA', 'TEMPDELTA'):
            raise Rejection('bad-snapshot')
        if scalar(interpretation) == 'SNAPSHOT':
            selected.append(part)
    if len(selected) != 1:
        raise Rejection('bad-snapshot')
    return selected[0], len(wrappers)-1

def local_reference(element):
    uuid = reference(element)
    title = element.get(XLINK+'title')
    if uuid is None or title is not None and (len(title) > 256 or any(unicodedata.category(c) in ('Cc', 'Cf', 'Cs') for c in title)):
        raise Rejection('bad-reference')
    return {'uuid': uuid, 'title': title}

STATUS_CODES = frozenset(('OPERATIONAL','UNSERVICEABLE','ONTEST','INTERRUPT','PARTIAL','CONDITIONAL','FALSE_INDICATION','FALSE_POSSIBLE','DISPLACED','IN_CONSTRUCTION','OTHER'))
DAY_CODES = frozenset(('MON','TUE','WED','THU','FRI','SAT','SUN','WORK_DAY','BEF_WORK_DAY','AFT_WORK_DAY','HOL','BEF_HOL','AFT_HOL','ANY','BUSY_FRI','OTHER'))
REFERENCE_CODES = frozenset(('UTC','OTHER')+tuple('UTC-'+str(i) for i in range(1,13))+tuple('UTC+'+str(i) for i in range(1,15)))
CODE_FIELDS = {'operationalStatus': STATUS_CODES,'timeReference':REFERENCE_CODES,'day':DAY_CODES,'dayTil':DAY_CODES,
               'startEvent':frozenset(('SR','SS','OTHER')),'endEvent':frozenset(('SR','SS','OTHER')),
               'startEventInterpretation':frozenset(('EARLIEST','LATEST','OTHER')),'endEventInterpretation':frozenset(('EARLIEST','LATEST','OTHER')),
               'daylightSavingAdjust':frozenset(('YES','NO','OTHER')),'excluded':frozenset(('YES','NO','OTHER'))}
CLOCK = re.compile(r'^(?:(?:[01][0-9]|2[0-3]):[0-5][0-9]|24:00)$')
MONTH_DAY = re.compile(r'^[0-9]{2}-[0-9]{2}$')
DURATION = re.compile(r'^[+-]?[0-9]{1,8}(?:[.][0-9]{1,15})?$')

def validate_source_cell(field, source):
    value = source['value']
    if field not in CODE_FIELDS and field not in ('startTime','endTime','startDate','endDate','startTimeRelativeEvent','endTimeRelativeEvent'):
        return source
    duration = field in ('startTimeRelativeEvent','endTimeRelativeEvent')
    if source['uom'] is not None and (not duration or source['uom'] not in ('HR','MIN','SEC','OTHER')):
        raise Rejection('bad-values')
    if value is None:
        return source
    if field in CODE_FIELDS:
        valid = value in CODE_FIELDS[field]
    elif field in ('startTime','endTime'):
        valid = bool(CLOCK.fullmatch(value))
    elif field in ('startDate','endDate'):
        valid = value in ('SDLST','EDLST')
        if MONTH_DAY.fullmatch(value):
            try:
                datetime.date(2000,int(value[3:]),int(value[:2]));valid=True
            except ValueError:
                valid=False
    else:
        valid = bool(DURATION.fullmatch(value)) and source['uom'] in ('HR','MIN','SEC','OTHER')
    if not valid:
        raise Rejection('bad-values')
    return source
