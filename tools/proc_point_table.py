"""Pure explicit-coordinate tables for procedure appendices and VFR points.

Every coordinate-bearing row is accounted for. A point described by a bearing
and distance retains that published label and its printed coordinates; it does
not acquire an invented ICAO identifier. Unknown rows refuse the whole table.
"""
import re

MAX_ROWS = 10000
MAX_CHARS = 1000000
_TWO = r'[0-9]\s*[0-9]'
_THREE = r'[0-9]\s*[0-9]\s*[0-9]'
_SEP_D = r'(?:\s*[°º]\s*|\s*)'
_SEP_M = r"(?:\s*['’′]\s*|\s*)"
_SEC = _TWO + r'(?:[.,][0-9]{1,4})?'
_QUOTE = r'(?:\s*["”″])?\s*'
_PAIR = re.compile(r'(?P<latd>'+_TWO+r')'+_SEP_D+r'(?P<latm>'+_TWO+r')'+_SEP_M+r'(?P<lats>'+_SEC+r')'+_QUOTE+r'(?P<lath>[NS])\s*/?\s*'
                   r'(?P<lond>'+_THREE+r')'+_SEP_D+r'(?P<lonm>'+_TWO+r')'+_SEP_M+r'(?P<lons>'+_SEC+r')'+_QUOTE+r'(?P<lonh>[EW])', re.A)
_HEADER = re.compile(r'(?:Fix/Point Coordinates|Waypoint coordinates|(?:VFR )?Reporting points)', re.I)
_COLUMNS = re.compile(r'(?:Waypoint name WGS-84 latitude WGS-84 longitude|(?:Name|Code|Point|Identification) (?:Latitude Longitude|Coordinates))', re.I)
_STOP = re.compile(r'(?:T\s*EMPORARY RESERVED AREAS\b|RNAV HOLDING\b|AIRAC (?:AIP )?AMDT\b|THIS PAGE (?:IS )?INTENTIONALLY LEFT BLANK\b)', re.I)


def _position(match, axis):
    n = lambda part: float(''.join(match[axis+part].split()).replace(',', '.'))
    d, m, s = n('d'), n('m'), n('s')
    limit = 90 if axis == 'lat' else 180
    if not 0 <= m < 60 or not 0 <= s < 60 or not 0 <= d <= limit or (d == limit and (m or s)):
        raise ValueError('invalid published coordinate')
    value = d + m/60 + s/3600
    if match[axis+'h'] in ('S','W'):
        value = -value
    seconds = match[axis+'s'].replace(',', '.')
    precision = 10 ** -len(seconds.partition('.')[2]) if '.' in seconds else 1
    return value, precision


def _point(row, number):
    found = list(_PAIR.finditer(row))
    if len(found) != 1:
        raise ValueError('absent or ambiguous coordinate pair')
    m = found[0]
    if m.start() and row[m.start()-1] in '+-0123456789.':
        raise ValueError('coordinate starts inside an invalid token')
    label = row[:m.start()].strip()
    if not label or len(label) > 160:
        raise ValueError('missing or oversized point label')
    lat, lat_precision = _position(m,'lat')
    lon, lon_precision = _position(m,'lon')
    named = re.match(r'^([A-Z][A-Z0-9]{0,5})(?:$|\s+(?:VOR(?:DME)?|DME|NDB)\b|\s+[-–])',label)
    role = ('bearing-distance-point' if re.match(r'^BRG\b',label) else
            'runway-departure-end' if re.match(r'^DER\s',label) else
            'navaid' if re.search(r'\b(?:VOR(?:DME)?|DME|NDB)\b',label) else 'point')
    return {'id': named[1] if named else None, 'label': label, 'role':role,
            'lat':lat,'lon':lon,'precisionSec':[lat_precision,lon_precision],
            'remarks':row[m.end():].strip(), 'sourceRow':row,'row':number}


def read(rows):
    if (not isinstance(rows,(list,tuple)) or len(rows)>MAX_ROWS
            or any(not isinstance(r,str) for r in rows) or sum(map(len,rows))>MAX_CHARS):
        return {'points':[],'warnings':['invalid or oversized coordinate page'],'complete':False}
    blocks, current = [], None
    for number,raw in enumerate(rows,1):
        row=' '.join(raw.split())
        if _HEADER.fullmatch(row):
            current={'points':[],'bad':[],'heading':row,'datum':None,'reporting':bool(re.search(r'reporting points',row,re.I))};blocks.append(current)
            continue
        if current is None or not row:
            continue
        if _STOP.match(row):
            current=None
            continue
        if _COLUMNS.fullmatch(row) and not current['points']:
            if 'WGS-84' in row:
                current['datum']='WGS84'
            continue
        try:
            current['points'].append(_point(row,number))
        except ValueError:
            current['bad'].append(number)
    points,warnings=[],[]
    for block in blocks:
        if block['bad'] or not block['points']:
            warnings.append(block['heading']+': table NOT retained; unread rows '+','.join(map(str,block['bad'])))
        else:
            for point in block['points']:
                point['datum']=block['datum']
                if block['reporting']:
                    point['reportingPoint']=True
            points.extend(block['points'])
    seen={}
    for point in points:
        if point['id'] is not None:
            position=(point['lat'],point['lon'])
            if point['id'] in seen and seen[point['id']] != position:
                warnings.append('conflicting published identifier '+point['id'])
            seen[point['id']]=position
    if not blocks:
        warnings.append('no explicit coordinate table')
    return {'points':points,'warnings':warnings,'complete':bool(blocks) and not warnings}
