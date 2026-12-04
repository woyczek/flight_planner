"""Pure inline-course RNP coding with explicitly degree VPA / metre TCH columns."""
import re
import proc_appendix_positions as annex
from proc_named_rnp import _TITLE
MAX_ROWS=2000
MAX_CHARS=200000
MAX_TABLES=16
MAX_LEGS=99
MAX_OUTPUT_CHARS=400000
_NUM=r'[0-9]{1,3}(?:[.][0-9]{1,3})?'
_LEG=re.compile(r'^([0-9]{3}) (IF|TF|CF|DF|CA|VA|FM|VM) ([A-Z][A-Z0-9]{1,6}|-) (Y|N|-) (-|'+_NUM+r'\s*\('+_NUM+r'\)) (-|[0-9]{1,2}) (-|/|'+_NUM+r') (-|/|L|R) ([+@-]?(?:FL[0-9]{2,3}|[0-9]{2,5})|-) (-|[+@-]?[0-9]{2,3}) (-|[+-]?[0-9](?:[.][0-9]{1,3})?/ [0-9]{1,3}(?:[.][0-9]{1,3})?) RNP APCH$')
def _rows(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>MAX_ROWS or any(not isinstance(r,str) for r in rows) or sum(map(len,rows))>MAX_CHARS:raise ValueError('metric RNP input bound or type')
    return [' '.join(r.split()) for r in rows]
def _header(rows):
    compact=[''.join(r.upper().split()) for r in rows]
    return ('SERIALPATHWAYPOINTFLYCOURSEMAGNETICDISTANCETURNALTITUDEVPA(°)/NAVIGATION' in compact
            and 'NUMBERTERMINATORIDENTIFIEROVER°M(°T)VARIATION(NM)DIRECTION(FT)TCH(M)SPECIFICATION' in compact
            and ('SPEEDLIMIT(KT)' in compact or all(x in compact for x in ('SPEED','LIMIT','(KT)'))))
def detect(rows):
    try:rows=_rows(rows)
    except ValueError:return False
    return any(_TITLE.fullmatch(r) for r in rows) and _header(rows) and sum(''.join(r.upper().split()) in annex.MARKERS for r in rows)==1
def read(rows):
    from proc_reader_contract import Result
    rows=_rows(rows);budget=Result('APP',MAX_OUTPUT_CHARS);out=budget.value;append=budget.append;warn=budget.warn
    def refuse(title,reason):
        warn(title[0]+': '+reason);budget.refuse(title[1].upper()+' RWY '+title[2].upper()+((' via '+title[3].upper()) if title[3] else ''))
    if not detect(rows):
        warn('unsupported metric-TCH RNP coding layout')
        for row in rows:
            if (title:=_TITLE.fullmatch(row)):refuse(title,'unread metric coding layout')
        return budget.finish()
    listed=annex.read(rows)
    for warning in listed['warnings']:warn(warning)
    at=next(i for i,r in enumerate(rows) if ''.join(r.upper().split()) in annex.MARKERS)
    titles=[(i,m) for i,r in enumerate(rows[:at]) if (m:=_TITLE.fullmatch(r))]
    if len(titles)>MAX_TABLES:raise ValueError('metric RNP table bound')
    keys=[(m[1].upper(),m[2].upper(),(m[3] or '').upper()) for _,m in titles]
    if len(keys)!=len(set(keys)):raise ValueError('metric RNP duplicate identity')
    ends=[i-1 if rows[i-1]=='TABULAR DESCRIPTION' else i for i,_ in titles[1:]]+[at]
    for (start,title),end in zip(titles,ends):
        body=rows[start+1:end];stop=next((i for i,r in enumerate(body) if ''.join(r.upper().split()).startswith(('WAYPOINTHOLDING','REMARK'))),len(body));coding=body[:stop]
        if any(re.match(r'^[0-9]{3} [A-Z]{2}(?: |$)',r) for r in body[stop+1:]):refuse(title,'coding resumes after terminating section');continue
        if sum(bool(re.match(r'^[0-9]{3,4}\s',r)) for r in coding)>MAX_LEGS:raise ValueError('metric RNP leg bound')
        first=next((i for i,r in enumerate(coding) if re.match(r'^[0-9]',r)),len(coding))
        if not _header(coding[:first]):refuse(title,'missing metric column units');continue
        legs=[];details=[];bad=False;vertical=False;cells=False
        for row in coding[first:]:
            if not row:continue
            m=_LEG.fullmatch(row)
            if not m:bad=True;break
            serial,term,ident,fly,course,variation,nm,turn,alt,speed,vpa=m.groups()
            if int(serial)!=(len(legs)+1)*10 or not legs and term!='IF' or legs and term=='IF':bad=True;break
            if ident=='-' and term in ('IF','TF','CF','DF'):bad=True;break
            if ident.startswith('RW') and ident!='RW'+title[2].upper():bad=True;break
            crs=true=None
            if course!='-':
                values=re.findall(_NUM,course);crs,true=map(float,values)
                if max(crs,true)>360:bad=True;break
            distance=None if nm in ('-','/') else float(nm)
            if distance is not None and not 0<distance<=300:bad=True;break
            scope=title[0]+': '+ident
            if nm=='/':cells=True;warn(scope+' unread distance cell: /')
            if turn=='/':cells=True;warn(scope+' unread turn cell: /')
            if variation!='-':cells=True;warn(scope+' uninterpreted magnetic variation cell: '+variation)
            altitude=None
            if alt!='-':
                a=re.fullmatch(r'([+@-]?)(FL)?([0-9]{2,5})',alt);value=int(a[3])*(100 if a[2] else 1)
                if not 0<value<=100000:bad=True;break
                if a[1]:altitude={'type':{'+':'min','-':'max','@':'at'}[a[1]],'ft':value}
                else:cells=True;warn(scope+' unread altitude cell: '+alt)
            kt=None
            if speed!='-':
                value=int(speed.lstrip('+@-'))
                if not 30<=value<=600:bad=True;break
                if speed[0] not in '+@':kt=value
                else:cells=True;warn(scope+' unread speed cell: '+speed)
            published_vertical=None
            if vpa!='-':
                angle,height=map(float,vpa.split('/'))
                if not -10<=angle<=10 or not 0<height<=200:bad=True;break
                published_vertical={'angle':angle,'tch':height,'tchUnit':'M','published':vpa,'signedVpaInterpreted':False};vertical=True;warn(scope+' signed VPA interpretation unread')
            ident=None if ident=='-' else ident;position=listed['positions'].get(ident)
            if ident and position is None:warn(scope+' position unread')
            legs.append({'id':ident,'leg':term,'lat':position[0] if position else None,'lon':position[1] if position else None,'alt':altitude,'kt':kt,'crs':crs,'true':true,'nm':distance,'turn':turn if turn in ('L','R') else None,'over':True if fly=='Y' else False if fly=='N' else None,'remark':''})
            details.append({'seq':len(legs),'publishedAltitude':alt,'publishedSpeed':speed,'publishedVariation':variation,'vpaTch':published_vertical,'sourceRow':row})
        if bad or len(legs)<2:refuse(title,'unread metric RNP branch; no path retained');continue
        unread=['procedure-minima']+(['holding-interpretation'] if stop<len(body) else [])+(['signed-vertical-path-angle'] if vertical else [])
        if cells:unread.append('cells')
        for code in unread:warn(title[0]+': interpretation incomplete: '+code)
        table={'title':title[0],'kind':'APP','name':title[1].upper()+' RWY '+title[2].upper(),'runways':[title[2].upper()],'transition':title[3].upper() if title[3] else None,'legs':legs,'chart_data':{'codingCells':details,'sourceRows':body},'partial':{'read':['coded-legs','printed-course-distance-constraints','coordinate-appendix'],'unread':unread}}
        append('tables',table)
    return budget.finish()
