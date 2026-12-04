"""Pure non-serial RNP STAR rows and their explicit coordinate appendix.

Input <= 10000 rows / 1000000 characters; <=128 routes and <=256 legs/route.
Returned JSON <=1000000 characters, charged before each table is retained.
No IO, State dispatch, status setting or independent geometry policy.
A printed constraint that cannot be typed stays None with a scoped warning;
its missing operator is never guessed from the column heading.
"""
import json
import re

MAX_ROWS=10000
MAX_CHARS=1000000
MAX_ROUTES=128
MAX_LEGS=256
MAX_OUTPUT_CHARS=1000000
_TITLE=re.compile(r'^STAR RNP\s*1 RWY\s*((?:0[1-9]|[12][0-9]|3[0-6])[LRC]?)\s*[-–]\s*[^\r\n]{1,120}$')
_NAME=re.compile(r'^([A-Z][A-Z0-9]{1,5}) ([0-9][A-Z])(?: \((ATC Discretion)\))?$')
_NUM=r'[0-9]{1,3}(?:[.][0-9]{1,3})?'
_LEG=re.compile(r'^(IF|TF|CF|DF) ([A-Z][A-Z0-9]{1,6}) (?:(Y|N|-) )?(-|'+_NUM+r'\s*\('+_NUM+r'\)) (-) (-|'+_NUM+r') (L|R|-) ([+@-]?(?:FL\s*[0-9]{2,3}|[0-9]{2,5})|-) (-|[+@-]?[0-9]{2,3}) RNP 1$')
_PAIR=re.compile(r'^([A-Z][A-Z0-9]{1,6}) ([0-9]{2})°\s*([0-9]{2})[’\'′]([0-9]{2}(?:[.][0-9]{1,4})?)[”"″]([NS])\s*[-–]?\s*([0-9]{3})°\s*([0-9]{2})[’\'′]([0-9]{2}(?:[.][0-9]{1,4})?)[”"″]([EW])$')


def _rows(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>MAX_ROWS or any(not isinstance(r,str) for r in rows) or sum(map(len,rows))>MAX_CHARS:raise ValueError('STAR input bound or type')
    return [' '.join(r.split()) for r in rows]


def _header(rows):
    compact=[''.join(r.upper().split()) for r in rows]
    return ('PATHWAYPOINTFLYCOURSEMAGNETICDISTANCETURNALTITUDENAVIGATION' in compact
            and 'TERMINATORIDENTIFIEROVER°M(°T)VARIATION(NM)DIRECTION(FT)SPECIFICATION' in compact
            and ('SPEED' in compact and 'LIMIT' in compact and '(KT)' in compact))


def detect(rows):
    try:rows=_rows(rows)
    except ValueError:return False
    return sum(bool(_TITLE.fullmatch(r)) for r in rows)==1 and _header(rows)


def _coordinate(m):
    values=[]
    for d,minutes,seconds,h,limit in [(m[2],m[3],m[4],m[5],90),(m[6],m[7],m[8],m[9],180)]:
        d,minutes,seconds=int(d),int(minutes),float(seconds)
        if d>limit or minutes>=60 or seconds>=60 or d==limit and (minutes or seconds):raise ValueError('invalid appendix DMS')
        values.append((d+minutes/60+seconds/3600)*(-1 if h in 'SW' else 1))
    return tuple(values)


def read(rows):
    rows=_rows(rows);result={'kind':'STAR','tables':[],'warnings':[]}
    encode=lambda v:json.dumps(v,ensure_ascii=False,separators=(',',':'))
    used=len(encode(result))
    def append(key,value):
        nonlocal used
        if key not in result:used+=len(encode(key))+4;result[key]=[]
        used+=len(encode(value))+bool(result[key])
        if used>MAX_OUTPUT_CHARS:raise ValueError('STAR output bound')
        result[key].append(value)
    def warn(message):append('warnings',message)
    def refuse(name):
        if len(result.get('refused',[]))>=128 or len(name)>64 or any(ord(c)<32 or ord(c)==127 for c in name):raise ValueError('STAR refused name bound')
        append('refused',name)
    if not detect(rows):
        warn('unsupported non-serial STAR layout')
        titles=[i for i,r in enumerate(rows) if _TITLE.fullmatch(r)]
        if len(titles)==1:
            end=next((i for i in range(titles[0]+1,len(rows)) if ''.join(rows[i].upper().split()) in ('WAYPOINTHOLDING','WAYPOINTSLIST','WAYPOINTLIST')),len(rows))
            for row in rows[titles[0]+1:end]:
                if _NAME.fullmatch(row):refuse(row)
        return result
    titles=[(i,_TITLE.fullmatch(r)) for i,r in enumerate(rows) if _TITLE.fullmatch(r)];start,title=titles[0]
    stops=[i for i,r in enumerate(rows) if ''.join(r.upper().split())=='WAYPOINTHOLDING'];end=min(stops) if stops else len(rows)
    annex=next((i for i,r in enumerate(rows) if ''.join(r.upper().split()) in ('WAYPOINTSLIST','WAYPOINTLIST')),len(rows));end=min(end,annex)
    names=[(i,m) for i in range(start+1,end) if (m:=_NAME.fullmatch(rows[i]))]
    if len(names)>MAX_ROUTES:raise ValueError('STAR route bound')
    if len({(m[1],m[2]) for _,m in names})!=len(names):raise ValueError('duplicate STAR identity')
    points={};invalid=set();rawcoords={};datum=None
    table_datums={r for r in rows[annex+1:] if r in ('Coordinates (WGS84)','Coordinates (ED50)')}
    document_datums={r for r in rows[:end] if r in ('Datum WGS84','Datum ED50')}
    if len({r.replace('Coordinates (','').rstrip(')') for r in table_datums}|{r.replace('Datum ','') for r in document_datums})>1:raise ValueError('conflicting coordinate datum')
    if table_datums:datum='WGS84' if next(iter(table_datums))=='Coordinates (WGS84)' else 'ED50'
    elif document_datums:datum='WGS84' if next(iter(document_datums))=='Datum WGS84' else 'ED50'
    for row in rows[annex+1:]:
        if re.match(r'^(?:AIP\b|AIRAC\b|AD 2\b)',row):break
        if not row or row in ('Waypoint','Coordinates','Identifier','Coordinates (WGS84)','Coordinates (ED50)'):continue
        m=_PAIR.fullmatch(row)
        if not m:
            ident=re.match(r'^([A-Z][A-Z0-9]{1,6})\b',row)
            if ident:invalid.add(ident[1])
            warn('unread coordinate row: '+row);continue
        ident=m[1];rawcoords.setdefault(ident,[]).append(row)
        try:position=_coordinate(m)
        except ValueError:invalid.add(ident);warn('invalid coordinate row: '+row);continue
        if ident in points and points[ident]!=position:invalid.add(ident)
        points[ident]=position
    if rawcoords and datum!='WGS84':warn('coordinate datum not established as WGS84; positions left unknown')
    for ident in invalid:points.pop(ident,None)
    for (n,name),stop in zip(names,[i for i,_ in names[1:]]+[end]):
        body=rows[n+1:stop];first=next((i for i,r in enumerate(body) if re.match(r'^(?:IF|TF|CF|DF)\b',r)),len(body));legs=[];bad=False;unread_cells=False
        if not _header(body[:first]):warn(name[0]+': missing heading units');refuse(name[0]);continue
        for row in body[first:]:
            if not row:continue
            m=_LEG.fullmatch(row)
            if not m:bad=True;break
            term,ident,fly,course,var,nm,turn,alt,speed=m.groups()
            if (not legs and (term!='IF' or ident!=name[1])) or legs and term=='IF':bad=True;break
            crs=true=None
            if course!='-':
                values=re.fullmatch(r'('+_NUM+r')\s*\(('+_NUM+r')\)',course);crs,true=map(float,values.groups())
                if max(crs,true)>360:bad=True;break
            distance=None if nm=='-' else float(nm)
            if distance is not None and not 0<distance<=300:bad=True;break
            altitude=None
            if alt!='-':
                a=re.fullmatch(r'([+@-]?)(FL)?\s*([0-9]{2,5})',alt);value=int(a[3])*(100 if a[2] else 1)
                if not 0<value<=100000:bad=True;break
                if a[1]:altitude={'type':{'+':'min','-':'max','@':'at'}[a[1]],'ft':value}
                else:unread_cells=True;warn(name[0]+': '+ident+' unread altitude cell: '+alt)
            kt=None
            if speed!='-':
                value=int(speed.lstrip('+@-'))
                if not 30<=value<=600:bad=True;break
                if speed.startswith('-'):kt=value
                else:unread_cells=True;warn(name[0]+': '+ident+' unread speed cell: '+speed)
            pos=points.get(ident) if datum=='WGS84' else None
            legs.append({'id':ident,'leg':term,'lat':pos[0] if pos else None,'lon':pos[1] if pos else None,
                         'alt':altitude,'kt':kt,'crs':crs,'true':true,'nm':distance,'turn':turn if turn!='-' else None,'over':True if fly=='Y' else None,'remark':name[3] or ''})
            if len(legs)>MAX_LEGS:raise ValueError('STAR leg bound')
        if bad or len(legs)<2:warn(name[0]+': unread STAR row or counts');refuse(name[0]);continue
        table={'title':name[0],'kind':'STAR','name':name[1]+' '+name[2],'runways':[title[1]],'transition':None,'legs':legs}
        if unread_cells:table['partial']={'read':['coded-legs','printed-fields'],'unread':['cells']}
        append('tables',table)
        if name[3]:warn(name[0]+': ATC discretion condition retained, applicability unread')
    if invalid:warn('conflicting or unread coordinate identifiers: '+','.join(sorted(invalid)))
    if len(json.dumps(result,ensure_ascii=False,separators=(',',':')))>MAX_OUTPUT_CHARS:raise ValueError('STAR output bound')
    return result
