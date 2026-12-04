"""Pure OCR coordinate-label blocks of an arrival/departure route chart.

Two typed readings must not conflict. No digit repair, chart georeferencing,
reporting obligation, route connection or installed data is inferred.
"""
import copy
import json
import re
from proc_narrative_star import _validate,_options,_one,_flat,_cx,_cy

class _CoordinateLimit(ValueError):pass

MAX_COORDINATE_WORDS=500
MAX_OUTPUT_CHARS=4000000

_DMS={axis:re.compile(r'([0-9]{'+str(width)+r'})°([0-9]{2})[\'’′]([0-9]{2}(?:[.,][0-9]{1,4})?)["”″](['+hem+r'])')
      for axis,width,hem in [('lat',2,'NS'),('lon',3,'EW')]}


def _position(s,axis):
    m=_DMS[axis].fullmatch(_flat(s))
    if not m:raise ValueError('unread explicit coordinate glyphs')
    d,n,seconds,h=m.groups();d,n,sec=int(d),int(n),float(seconds.replace(',','.'));limit=90 if axis=='lat' else 180
    if d>limit or n>=60 or sec>=60 or (d==limit and (n or sec)):raise ValueError('invalid coordinate range')
    precision=10**-len(seconds.replace(',','.').partition('.')[2]) if '.' in seconds or ',' in seconds else 1
    return (d+n/60+sec/3600)*(-1 if h in 'SW' else 1),precision


def _name(value):
    s=_flat(value)
    if not re.fullmatch(r'[A-Z][A-Z0-9]{1,5}',s):raise ValueError('unread point label')
    return s


def _near(a,b,vertical):
    height=max(a['bottom']-a['top'],b['bottom']-b['top'])
    return abs(_cx(a)-_cx(b))<=height and 0<_cy(b)-_cy(a)<=vertical*height


def _identity(words):
    refs=set()
    for w in words:
        for value in _options(w):
            m=re.fullmatch(r'([A-Z]{4})AD2[.]24[.][0-9]{1,2}-[0-9]{1,3}',_flat(value))
            if m:refs.add(m[1])
    if len(refs)!=1:raise ValueError('printed chart identity absent or conflicting')
    headers=[]
    for name in ('ARRIVALAND','DEPARTURE','ROUTECHART'):
        found=[w for w in words if any(_flat(t)==name for t in _options(w))]
        if len(found)!=1:raise ValueError('unread route-chart title')
        headers.append(found[0])
    if not all(_near(a,b,2.5) for a,b in zip(headers,headers[1:])):raise ValueError('ambiguous title placement')
    return next(iter(refs)),copy.deepcopy(headers)


def _join_advice(words):
    headers=[w for w in words if any(_flat(t)=='NOTES:' for t in _options(w))]
    if len(headers)!=1:return None,[]
    header=headers[0];body=sorted([w for w in words if w['top']>header['bottom'] and w['x0']>=header['x0']-2],key=lambda w:(w['top'],w['x0']))
    starts=[i for i,w in enumerate(body) if any(re.match(r'^1[.]\s*Arriving\b',t) for t in _options(w))]
    if len(starts)!=1:return None,body
    selected=[]
    for w in body[starts[0]:]:
        if selected and any(re.match(r'^[2-9][.]\s',t) for t in _options(w)):break
        selected.append(w)
    def parse(value):
        s=' '.join(value.split());m=re.fullmatch(r'1[.] Arriving traffic should use overhead join at ([0-9]{2,5}) FT MSL or higher[.] Avoid overflying the village ([A-Za-z-]{1,40}) (NW|NE|SW|SE|N|S|W|E) of the AD ([A-Z -]{1,60})[.]',s)
        if not m or not 0<int(m[1])<=20000:raise ValueError('unread full join-advice note')
        return int(m[1]),m[2],m[3],m[4]
    try:
        value,reading=_one(selected,parse)
        return {'minimumAltitude':{'value':value[0],'unit':'FT','reference':'MSL'},'modality':'should',
                'avoid':{'featureType':'village','name':value[1],'relativePosition':value[2],'ofAerodrome':value[3]},
                'sourceWords':copy.deepcopy(selected),'reading':reading,'status':'ocr-unverified'},body
    except (ValueError,TypeError,KeyError,OverflowError):return None,body


def read(page):
    result={'points':[],'warnings':[],'unreadCoordinateBlocks':[],'complete':False,'verificationRequired':True,'status':'ocr-unverified',
            'unread':['coordinate-datum','reporting-obligations','route-and-circuit-geometry','circuit-altitudes','other-operational-notes','OCR-verification']}
    try:
        _validate([page]);words=page['words']
        candidates=sum(any(_DMS[axis].fullmatch(_flat(t)) for axis in ('lat','lon') for t in _options(w)) for w in words)
        if candidates>MAX_COORDINATE_WORDS:raise _CoordinateLimit('coordinate word bound before pairing')
        icao,headers=_identity(words);result.update(icao=icao,titleEvidence=headers)
        lats=[w for w in words if any(_DMS['lat'].fullmatch(_flat(t)) for t in _options(w))]
        lons=[w for w in words if any(_DMS['lon'].fullmatch(_flat(t)) for t in _options(w))]
        used_lon=set();used_name=set()
        for latword in lats:
            evidence={'latitude':copy.deepcopy(latword)}
            try:
                lonwords=[w for w in lons if _near(latword,w,2)]
                if len(lonwords)!=1:raise ValueError('absent or ambiguous longitude block')
                lonword=lonwords[0];evidence['longitude']=copy.deepcopy(lonword)
                names=[w for w in words if _near(w,latword,2) and any(re.fullmatch(r'[A-Z][A-Z0-9]{1,5}',_flat(t)) for t in _options(w))]
                if len(names)!=1:raise ValueError('absent or ambiguous point-name block')
                nameword=names[0];evidence['label']=copy.deepcopy(nameword)
                if id(lonword) in used_lon or id(nameword) in used_name:raise ValueError('shared coordinate/name block')
                pid,name=_one([nameword],_name);lat,lat_reading=_one([latword],lambda s:_position(s,'lat'));lon,lon_reading=_one([lonword],lambda s:_position(s,'lon'))
                result['points'].append({'id':pid,'role':'named-chart-point','lat':lat[0],'lon':lon[0],'precisionSec':[lat[1],lon[1]],'datum':None,
                                         'readings':{'name':name,'latitude':lat_reading,'longitude':lon_reading},'sourceWords':evidence,
                                         'page':page['page'],'status':'ocr-unverified','verificationRequired':True})
                used_lon.add(id(lonword));used_name.add(id(nameword))
            except (ValueError,TypeError,KeyError,OverflowError) as e:
                evidence['reason']=str(e);result['unreadCoordinateBlocks'].append(evidence)
        identities=[p['id'] for p in result['points']]
        if len(identities)!=len(set(identities)):raise ValueError('duplicate chart point identities')
        advice,notes=_join_advice(words);result['noteWords']=copy.deepcopy(notes)
        if advice is not None:result['joinAdvice']=advice
        else:result['unread'].append('overhead-join-advice')
        result['counts']={'coordinateBlocks':len(lats),'accepted':len(result['points']),'refused':len(result['unreadCoordinateBlocks'])}
    except _CoordinateLimit:raise
    except (ValueError,TypeError,KeyError,OverflowError) as e:
        result['points']=[];result['warnings'].append(str(e))
    if len(json.dumps(result,ensure_ascii=False,separators=(',',':'),allow_nan=False))>MAX_OUTPUT_CHARS:raise ValueError('coordinate block output bound')
    return result
