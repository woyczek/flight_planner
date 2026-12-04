"""Pure positioned OCR reader: a two-point narrative STAR and prefix-DMS table.

No filename, State, font or absolute page position selects the family. All output
remains OCR-unverified. Numeric alternatives must agree; no O/0 substitution.
"""
import copy
import itertools
import math
import re
from datetime import date

_RW=r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?'
_REF=re.compile(r'AD2-([A-Z]{4})-STAR-((?:'+_RW+r'){1,2})-([0-9]{1,3})')
_PROSE=re.compile(r'FROM([A-Z][A-Z0-9]{1,5})ATORABOVE([0-9]{1,5})[.,]?TO([A-Z][A-Z0-9]{1,5})ATORABOVE([0-9]{1,5})[.,]?MAXIMUMSPEED([0-9]{1,3})KIAS[.]?')


def _flat(s):return ''.join(s.upper().split())

def _number(v):return type(v) in (int,float) and math.isfinite(v)

def _options(w):
    return list(dict.fromkeys(x['text'] for x in [w,*w.get('alternatives',[])] if x['confidence']>=.5))

def _has(w,s):return any(_flat(t)==s for t in _options(w))

def _cx(w):return (w['x0']+w['x1'])/2

def _cy(w):return (w['top']+w['bottom'])/2


def _validate(pages):
    if not isinstance(pages,list) or not 1<=len(pages)<=4:raise ValueError('OCR page bound')
    seen=set()
    for p in pages:
        if (not isinstance(p,dict) or type(p.get('schema')) is not int or p['schema']!=1
                or type(p.get('page')) is not int or not 1<=p['page']<=2000 or p['page'] in seen
                or p.get('status')!='ocr-unverified'):raise ValueError('invalid OCR page identity')
        seen.add(p['page']);size=p.get('sizePt')
        if not isinstance(size,list) or len(size)!=2 or not all(_number(v) and 20<=v<=4000 for v in size):raise ValueError('OCR dimensions')
        words=p.get('words')
        if not isinstance(words,list) or len(words)>5000:raise ValueError('OCR word bound')
        for w in words:
            if not isinstance(w,dict):raise ValueError('invalid OCR word')
            box=[w.get(k) for k in ('x0','top','x1','bottom')]
            if not all(_number(v) for v in box) or not (0<=box[0]<box[2]<=size[0] and 0<=box[1]<box[3]<=size[1]):raise ValueError('OCR word position')
            alts=w.get('alternatives',[])
            if not isinstance(alts,list) or len(alts)>2:raise ValueError('OCR alternative bound')
            for x in [w,*alts]:
                if (not isinstance(x,dict) or not isinstance(x.get('text'),str) or len(x['text'])>400
                        or not _number(x.get('confidence')) or not 0<=x['confidence']<=1):raise ValueError('OCR reading bound')


def _variants(words):
    opts=[_options(w) for w in words]
    if not opts or any(not v for v in opts):raise ValueError('unread low-confidence cell')
    if math.prod(map(len,opts))>64:raise ValueError('OCR combination bound')
    return [' '.join(x) for x in itertools.product(*opts)]


def _one(words,parse):
    valid={}
    for text in _variants(words):
        try:value=parse(text)
        except ValueError:continue
        valid[value]=text
    if len(valid)!=1:raise ValueError('absent or conflicting typed OCR reading')
    value=next(iter(valid));return value,valid[value]


def _identity(p):
    refs=set();dates=set()
    months='JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split()
    for w in p['words']:
        for t in _options(w):
            text=_flat(t);m=_REF.fullmatch(text)
            if m:refs.add((m[1],tuple(re.findall(_RW,m[2]))))
            m=re.fullmatch(r'([0-9]{2})([A-Z]{3})(20[0-9]{2})',text)
            if m and m[2] in months:
                try:dates.add(date(int(m[3]),months.index(m[2])+1,int(m[1])).isoformat())
                except ValueError:pass
    if len(refs)!=1 or len(dates)!=1:raise ValueError('printed chart identity/date unread')
    return next(iter(refs)),next(iter(dates))


def _header(words,label):
    found=[w for w in words if _has(w,label)]
    if len(found)!=1:raise ValueError('missing or ambiguous '+label+' heading')
    return found[0]


def _dms(text,axis):
    m=re.fullmatch(r'([NS])([0-9]{2})([0-9]{2})([0-9]{2}(?:[.][0-9]{1,4})?)' if axis==0 else r'([EW])([0-9]{3})([0-9]{2})([0-9]{2}(?:[.][0-9]{1,4})?)',_flat(text))
    if not m:raise ValueError('unread prefix DMS')
    d,n,s=int(m[2]),int(m[3]),float(m[4]);limit=90 if axis==0 else 180
    if n>=60 or s>=60 or d>limit or (d==limit and (n or s)):raise ValueError('invalid DMS')
    value=(d+n/60+s/3600)*(-1 if m[1] in 'SW' else 1)
    precision=10**-len(m[4].partition('.')[2]) if '.' in m[4] else 1
    return value,precision


def _id(text):
    value=_flat(text)
    if not re.fullmatch(r'[A-Z][A-Z0-9]{1,5}',value):raise ValueError('unread point ID')
    return value


def _coordinates(p,datum):
    words=p['words'];title=_header(words,'WAYPOINTCOORDINATES');heads=[_header(words,x) for x in ('WPID','LATITUDE','LONGITUDE')]
    centers=list(map(_cx,heads));height=max(w['bottom']-w['top'] for w in heads)
    if not (centers[0]+5<centers[1]<centers[2]-5) or max(map(_cy,heads))-min(map(_cy,heads))>height/2 or title['bottom']>=min(w['top'] for w in heads):raise ValueError('unread coordinate layout')
    bounds=[centers[0]-(centers[1]-centers[0])/2,(centers[0]+centers[1])/2,(centers[1]+centers[2])/2,centers[2]+(centers[2]-centers[1])/2]
    stop=min([w['top'] for w in words if any(_flat(t).startswith('AIRACAMDT') for t in _options(w))]+[p['sizePt'][1]])
    body=[w for w in words if bounds[0]<=_cx(w)<=bounds[-1] and max(h['bottom'] for h in heads)<_cy(w)<stop]
    rows=[]
    for w in sorted(body,key=lambda w:(_cy(w),_cx(w))):
        if not rows or abs(_cy(w)-rows[-1][0])>max(2,height*.45):rows.append([_cy(w),[]])
        rows[-1][1].append(w)
    points=[];seen=set()
    for _,row in rows:
        cells=[[w for w in row if bounds[i]<=_cx(w)<bounds[i+1]] for i in range(3)]
        for c in cells:c.sort(key=_cx)
        pid,_=_one(cells[0],_id);lat,_=_one(cells[1],lambda t:_dms(t,0));lon,_=_one(cells[2],lambda t:_dms(t,1))
        if pid in seen:raise ValueError('duplicate coordinate identifier')
        seen.add(pid);points.append({'id':pid,'lat':lat[0],'lon':lon[0],'precisionSec':[lat[1],lon[1]],'datum':datum,'page':p['page'],'sourceWords':copy.deepcopy(row),'status':'ocr-unverified'})
    if not points:raise ValueError('empty coordinate table')
    return points,title


def _procedure(p,points,title,unit):
    words=p['words'];left=_header(words,'STARNAME');right=_header(words,'PROCEDURE')
    if abs(_cy(left)-_cy(right))>max(left['bottom']-left['top'],right['bottom']-right['top'])/2 or _cx(left)>=_cx(right):raise ValueError('unread narrative layout')
    middle=(_cx(left)+_cx(right))/2;top=max(left['bottom'],right['bottom'])
    area=[w for w in words if top<_cy(w)<title['top']]
    names={_flat(t) for w in area if _cx(w)<middle for t in _options(w) if re.fullmatch(r'[A-Z]{2,5}[0-9][A-Z]',_flat(t))}
    if len(names)!=1:raise ValueError('multiple or absent narrative designators')
    prose=sorted([w for w in area if _cx(w)>middle],key=lambda w:(w['top'],w['x0']))
    def parse(text):
        m=_PROSE.fullmatch(_flat(text))
        if not m:raise ValueError('unsupported narrative')
        ids={x['id'] for x in points};a,b,sp=int(m[2]),int(m[4]),int(m[5])
        if m[1] not in ids or m[3] not in ids or m[1]==m[3] or max(a,b)>60000 or not 30<=sp<=600:raise ValueError('invalid narrative references or numbers')
        return m[1],a,m[3],b,sp
    value,text=_one(prose,parse);a,low,b,high,speed=value
    return {'name':next(iter(names)),'kind':'STAR','from':a,'to':b,
            'fromAltitude':{'op':'>=','value':low,'unit':unit},'toAltitude':{'op':'>=','value':high,'unit':unit},
            'maximumSpeed':{'op':'<=','value':speed,'unit':'KIAS','at':b},'sourceText':text,'sourceWords':copy.deepcopy(prose),
            'nameWords':copy.deepcopy([w for w in area if _cx(w)<middle]),'page':p['page'],'pathTerminator':None,'status':'ocr-unverified','complete':False}


def _context(pages,label,parse):
    values=[];evidence=[]
    headers=[(p,w) for p in pages for w in p['words'] if _has(w,label)]
    if len(headers)>8:raise ValueError('OCR context heading bound')
    for p,header in headers:
        height=header['bottom']-header['top']
        body=sorted([w for w in p['words'] if header['bottom']<_cy(w)<header['bottom']+3*height
                     and header['x0']<_cx(w)<header['x1']],key=lambda w:(w['top'],w['x0']))
        value,_=_one(body,parse);values.append(value)
        evidence.append({'page':p['page'],'header':copy.deepcopy(header),'words':copy.deepcopy(body)})
    if not values:return None,[]
    if len(set(values))!=1:raise ValueError('conflicting '+label+' context')
    return values[0],evidence


def _transition(text):
    if not re.fullmatch(r'[0-9]{1,5}',_flat(text)):raise ValueError('unread transition altitude')
    value=int(_flat(text))
    if not 0<value<=60000:raise ValueError('transition altitude bound')
    return value


def _pbn(text):
    m=re.fullmatch(r'RNAV([0-9](?:[.][0-9])?)GNSSREQUIRED[.]?',_flat(text))
    if not m or float(m[1])==0:raise ValueError('unread published PBN statement')
    return 'RNAV '+m[1]


def read(pages):
    result={'points':[],'procedures':[],'warnings':[],'complete':False,'verificationRequired':True,
            'unread':['chart-route-geometry','ARINC-path-terminators','OCR-verification','transition-altitude','PBN-requirements','MSA-and-chart-operational-notes']}
    try:
        _validate(pages);identities=[_identity(p) for p in pages]
        if len(set(identities))!=1:raise ValueError('mixed chart identities or dates')
        (icao,runways),printed=identities[0]
        datum='WGS84' if any(_has(w,'WGS84DATUM') for p in pages for w in p['words']) else None
        unit='FT' if any(_has(w,'ALTITUDES(ELEVATIONANDHEIGHT)AREINFEET') for p in pages for w in p['words']) else None
        extra_context=[]
        for label,parse,field,unread in [('TRANSITIONALTITUDE',_transition,'transitionAltitude','transition-altitude'),
                                         ('PBNINFO',_pbn,'navigationRequirement','PBN-requirements')]:
            try:
                value,evidence=_context(pages,label,parse)
                if value is not None:
                    result[field]=({'value':value,'unit':unit} if field=='transitionAltitude' else
                                   {'specification':value,'sensor':'GNSS','required':True})
                    result['unread'].remove(unread);extra_context.extend(evidence)
            except ValueError as e:result['warnings'].append(label+': '+str(e))
        for p in pages:
            if not any(_has(w,'WAYPOINTCOORDINATES') for w in p['words']):continue
            points,title=_coordinates(p,datum);result['points'].extend(points)
            try:result['procedures'].append(_procedure(p,points,title,unit))
            except ValueError as e:result['warnings'].append(str(e))
        if not result['points']:raise ValueError('no coordinate appendix read')
        if datum is None:result['unread'].append('coordinate-datum')
        if unit is None:result['unread'].append('altitude-unit')
        result.update(icao=icao,runways=list(runways),printedDate=printed,
                      contextEvidence=[{'page':p['page'],'word':copy.deepcopy(w)} for p in pages for w in p['words']
                                       if _has(w,'WGS84DATUM') or _has(w,'ALTITUDES(ELEVATIONANDHEIGHT)AREINFEET')]+extra_context,
                      counts={'ocrWords':sum(len(p['words']) for p in pages),'coordinateRows':len(result['points']),'narrativeProcedures':len(result['procedures'])})
    except (ValueError,TypeError,KeyError,OverflowError) as e:
        result['warnings'].append(str(e))
    return result
