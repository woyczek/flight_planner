"""Pure STAR route descriptions from physical six-column grid cells.

No source IO, state dispatch, registration, status or geometry policy.
The caller supplies the agreed schema-1 grid; text alone is never reparsed as cells.
"""
import json
import math
import re
from proc_appendix_positions import read as appendix

MAX_ROWS=2000
MAX_TEXT_CHARS=200000
MAX_INPUT_CHARS=4000000
MAX_OUTPUT_CHARS=1000000
MAX_TABLES=32
MAX_GRID_ROWS=2000
MAX_ROUTES=128
MAX_LEGS=256
MAX_CELL=16000
_NAME=re.compile(r'^([A-Z][A-Z0-9]{1,5}) ([1-9][A-Z])$')
_POINT=re.compile(r'^[A-Z][A-Z0-9]{1,6}$')
_ENCODED_MARKER=re.compile(r'^\(cid:[0-9]{1,5}\)$')
_DIGITS=('ZERO','ONE','TWO','THREE','FOUR','FIVE','SIX','SEVEN','EIGHT','NINE')
_LETTERS=dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ','ALPHA BRAVO CHARLIE DELTA ECHO FOXTROT GOLF HOTEL INDIA JULIETT KILO LIMA MIKE NOVEMBER OSCAR PAPA QUEBEC ROMEO SIERRA TANGO UNIFORM VICTOR WHISKEY XRAY YANKEE ZULU'.split()))
_COURSE=re.compile(r'^([0-9]{3}(?:[.][0-9]{1,2})?)°?(?: *\(([0-9]{3}(?:[.][0-9]{1,2})?)°?T?\))?$')
_NUMBER=re.compile(r'^[0-9]{1,3}(?:[.][0-9]{1,3})?$')
_ALT=re.compile(r'^([+@-]?)(FL *)?([0-9]{2,5})([+-]?)(?: *(FT))?$',re.I)
_RUNWAY=re.compile(r'^RWY +((?:0[1-9]|[12][0-9]|3[0-6])[LRC]?(?: */ *(?:(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?|[LRC]))*(?:, *(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?(?: */ *[LRC])*)*)$')

def dump(value):return json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def clean(value):return ' '.join(value.split())
def finite(v,lo,hi):return type(v) in (int,float) and lo<=v<=hi and math.isfinite(v)
def text_rows(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>MAX_ROWS or any(not isinstance(r,str) for r in rows) or sum(map(len,rows))>MAX_TEXT_CHARS:raise ValueError('STAR text input bound or type')
    return [clean(r) for r in rows]
def detect(rows):
    try:rows=text_rows(rows)
    except ValueError:return False
    text=' '.join(rows).upper()
    return ('STANDARD ARRIVAL' in text or 'STANDARD INSTRUMENT ARRIVAL' in text) and '(STAR)' in text and all(s in text for s in ('DESIGNATOR','IDENTIFICATION','SIGNIFICANT','POINTS','TRACK','DIST','NM','MNM IFR')) and ('LEVEL' in text or 'ALTITUDE' in text)

def _grid(native):
    from proc_grid_cells import validate
    return validate(native,columns=6,max_chars=MAX_INPUT_CHARS,max_tables=MAX_TABLES,max_rows=MAX_GRID_ROWS,max_cell=MAX_CELL)

def _headers(row):
    compact=[''.join((x or '').upper().split()) for x in row]
    return (compact[0]=='DESIGNATOR' and compact[1]=='IDENTIFICATIONSIGNIFICANTPOINTS' and compact[2] in ('MAG(TRUE)TRACK','MAGNETIC(TRUE)TRACK') and compact[3]=='DISTNM' and compact[4] in ('MNMIFRCRUSINGLEVEL','MNMIFRCRUISINGLEVEL','MNMIFRALTITUDE(FT)') and compact[5]=='REMARKS')

def _runways(rows):
    found=[]
    for r in rows:
        if not r.startswith('RWY '):continue
        match=_RUNWAY.fullmatch(r)
        if not match:raise ValueError('unread STAR runway heading')
        last=None;values=[]
        for token in re.split(r'[/,]',match[1]):
            token=token.strip()
            if token in ('L','R','C'):
                if last is None:raise ValueError('ambiguous abbreviated runway')
                token=last+token
            last=token[:2];values.append(token)
        if found and found!=values:raise ValueError('conflicting STAR runway headings')
        found=values
    return found

def _point(label):
    label=clean(label).lstrip('▲△∆Δ ')
    if _POINT.fullmatch(label):return label
    match=re.fullmatch(r'([A-Z][A-Z -]{1,100}) (?:VOR/DME|DVOR/DME|VOR|NDB|DME) \(([A-Z0-9]{2,5})\)',label)
    return match[2] if match else None

def _altitude(value,*,feet=True):
    m=_ALT.fullmatch(value)
    if not m or m[1] and m[4]:return None
    if m[2] and m[5] or not (m[2] or m[5] or feet):return None
    amount=int(m[3])*(100 if m[2] else 1)
    if not 0<amount<=100000:return None
    return {'type':{'+':'min','-':'max','@':'at','':'min'}[m[1] or m[4]],'ft':amount}

def read(rows,*,native=None):
    rows=text_rows(rows);out={'kind':'STAR','tables':[],'warnings':[]};used=len(dump(out));identities=set()
    def append(key,value):
        nonlocal used
        if key not in out:
            used+=len(dump(key))+4;out[key]=[]
        used+=len(dump(value))+bool(out[key])
        if used>MAX_OUTPUT_CHARS:raise ValueError('STAR grid output bound')
        out[key].append(value)
    def warn(value):append('warnings',value)
    def refuse(name,reason):
        if len(out.get('refused',[]))>=MAX_ROUTES or len(name)>64 or any(ord(c)<32 or ord(c)==127 for c in name):raise ValueError('STAR refused name bound')
        warn(name+': '+reason);append('refused',name)
    if not detect(rows):warn('unsupported STAR grid identity or units');return out
    if native is None:raise ValueError('STAR physical grid required; text fallback forbidden')
    grids=_grid(native);runways=_runways(rows);positions=appendix(rows)
    for warning in positions['warnings']:warn(warning)
    def finish(name,columns):
        if name in identities:raise ValueError('duplicate STAR grid identity')
        identities.add(name)
        if len(identities)>MAX_ROUTES:raise ValueError('STAR grid route bound')
        base=_NAME.fullmatch(name)[1]
        points=[clean(x) for value in columns[1] for x in value.splitlines() if clean(x)]
        code=_NAME.fullmatch(name)[2];suffix=_DIGITS[int(code[0])]+' '+_LETTERS[code[1]]
        if points and re.fullmatch(r'[A-Z]+(?: [A-Z]+){0,5} '+re.escape(suffix),points[0]):points.pop(0)
        labels=[];markers=[];pending=None
        for label in points:
            if _ENCODED_MARKER.fullmatch(label):
                if pending is not None:refuse(name,'ambiguous consecutive point symbols');return
                pending=label;continue
            if pending is not None:markers.append({'point':len(labels),'text':pending});pending=None
            labels.append(label)
        if pending is not None:refuse(name,'orphan point symbol');return
        if markers and (len(markers)!=len(labels) or len({m['text'] for m in markers})!=1):refuse(name,'inconsistent point symbol pattern');return
        points=labels;symbols={m['point']:m['text'] for m in markers}
        values=[[clean(x) for value in columns[k] for x in value.splitlines() if clean(x)] for k in (2,3,4)]
        for k,col in zip((2,3,4),values):
            if not col and columns[k] and all(not clean(value) for value in columns[k]):col.extend(['-']*(len(points)-1))
        if not 2<=len(points)<=MAX_LEGS or any(len(col)!=len(points)-1 for col in values):refuse(name,'unread STAR point/leg cell counts');return
        legs=[];cells=False;unknown=[]
        def unread(label,field,value):
            nonlocal cells
            cells=True;warn(name+': '+label+' unread '+field+' cell: '+value)
        for i,label in enumerate(points):
            ident=_point(label);pos=positions['positions'].get(ident);alt=crs=true=nm=None
            if i in symbols:unread(label,'reporting symbol',symbols[i])
            if ident is None:unread(label,'point identifier',label)
            if pos is None:unknown.append(ident or label)
            if i:
                course,distance,altitude=(v[i-1] for v in values);m=_COURSE.fullmatch(course)
                if m and max(float(x) for x in m.groups() if x is not None)<=360:crs=float(m[1]);true=float(m[2]) if m[2] else None
                elif course!='-':unread(label,'course',course)
                if _NUMBER.fullmatch(distance) and 0<float(distance)<=1000:nm=float(distance)
                elif distance!='-':unread(label,'distance',distance)
                if altitude!='-':
                    alt=_altitude(altitude,feet=feet)
                    if alt is None:unread(label,'altitude',altitude)
            legs.append({'id':ident,'leg':'IF' if i==0 else 'TF','lat':pos[0] if pos else None,'lon':pos[1] if pos else None,'alt':alt,'kt':None,'crs':crs,'true':true,'nm':nm,'over':None,'remark':label if ident is None else ''})
        unread_labels=['positions'] if unknown else []
        if cells:unread_labels.append('cells')
        remarks='\n'.join(columns[5])
        if remarks:unread_labels.append('availability');warn(name+': route remarks retained; operational applicability not interpreted')
        if unknown:warn(name+': unresolved printed points: '+', '.join(unknown))
        table={'title':name,'kind':'STAR','name':name,'runways':runways[:],'transition':None,'legs':legs,'partial':{'read':['route-legs','printed-course-distance-minimum-level'],'unread':unread_labels},'chart_data':{'routeRemark':remarks}}
        if markers:table['chart_data']['pointMarkers']=markers
        append('tables',table)
    found=False
    for table in grids:
        on=False;name=None;cols=None;feet=False
        for row in table['rows']:
            if _headers(row):
                if name is not None:finish(name,cols);name=None
                feet=''.join((row[4] or '').upper().split())=='MNMIFRALTITUDE(FT)'
                on=True;found=True;continue
            if not on:continue
            if [clean(x or '') for x in row]==list('123456'):continue
            first=clean(row[0] or '')
            if first:
                if name is not None:finish(name,cols);name=None
                if not _NAME.fullmatch(first):raise ValueError('unread STAR route identity')
                name=first;cols=[[] for _ in range(6)]
            if name is None:
                if any(clean(x or '') for x in row):raise ValueError('orphan STAR grid row')
                continue
            for i,value in enumerate(row):
                if i and value is not None:cols[i].append(value)
        if name is not None:finish(name,cols)
    if not found:warn('STAR physical heading columns or units not recognised')
    elif not identities:warn('STAR grid contains no route identity')
    return out
