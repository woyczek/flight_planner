"""Conventional significant-point STAR lines, without inferred coded terminators."""
import re

_ROUTE=re.compile(r'\b([A-Z]{3,5} [0-9][A-Z])\b')
_POINT=re.compile(r'^[▲∆] (?:(?:REP|DVOR/DME) )?([A-Z][A-Z0-9]{1,6})\s+(-|[0-9]{3})\s*(-|[0-9]{1,3}(?:[.][0-9]{1,2})?)\s+([+-]?)(FL[0-9]{2,3}|[0-9]{2,5} ft)(?:\s+(.*))?$',re.A)


MAX_ROWS=10000
MAX_CHARS=1000000
MAX_OUTPUT_CHARS=1000000
MAX_ROUTES=128
MAX_LEGS=256

def _rows(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>MAX_ROWS or any(not isinstance(r,str) for r in rows) or sum(map(len,rows))>MAX_CHARS:raise ValueError('significant STAR input bound or type')
    return [' '.join(r.split()) for r in rows]

def detect(rows):
    try:rows=_rows(rows)
    except ValueError:return False
    text=''.join(' '.join(rows).upper().split())
    return all(x in text for x in ('STAR','DESIGNATOR','SIGNIFICANT','ALTITUDERESTRICTION')) and any(_POINT.fullmatch(_ROUTE.sub('',r).strip()) for r in rows)

def read(rows):
    from proc_reader_contract import Result
    normalized=_rows(rows);budget=Result('STAR',MAX_OUTPUT_CHARS);result=budget.value
    if not detect(normalized):budget.warn('unsupported significant-point STAR layout');return budget.finish()
    starts=[i for i,r in enumerate(normalized) if '▲' in r]
    if len(starts)>MAX_ROUTES:raise ValueError('significant STAR route bound')
    for start,end in zip(starts,starts[1:]+[len(rows)]):
        block=normalized[start:end];names=set(m[1] for r in block for m in _ROUTE.finditer(r))
        if len(names)!=1:
            budget.warn('ambiguous conventional STAR designator')
            for name in sorted(names):budget.refuse(name)
            continue
        name=next(iter(names));legs=[];details=[];failed=False;cells=False
        for row in block:
            cleaned=_ROUTE.sub('',row).strip();at=re.search('[▲∆]',cleaned)
            if not at:continue
            if cleaned[:at.start()].strip():failed=True;break
            m=_POINT.fullmatch(cleaned)
            if not m:failed=True;break
            ident,track,nm,sign,level,remark=m.groups()
            if ident==name.split()[0] and not legs:
                if track!='-' or nm!='-':failed=True;break
            elif track=='-' or nm=='-':failed=True;break
            value=int(level[2:])*100 if level.startswith('FL') else int(level[:-3])
            if not 0<value<=100000 or (track!='-' and int(track)>360) or (nm!='-' and not 0<float(nm)<=500):failed=True;break
            altitude={'type':{'+':'min','-':'max'}[sign],'ft':value} if sign else None
            if not sign:cells=True;budget.warn(name+': '+ident+' unread altitude cell: '+level)
            if len(legs)>=MAX_LEGS:raise ValueError('significant STAR leg bound')
            legs.append({'id':ident,'leg':None,'lat':None,'lon':None,'alt':altitude,'kt':None,'crs':None if track=='-' else int(track),'true':None,'nm':None if nm=='-' else float(nm),'over':None,'remark':remark or ''})
            details.append({'id':ident,'publishedLevel':level,'reportingSymbol':cleaned[0]})
        if failed or not legs or legs[0]['id']!=name.split()[0]:budget.warn(name+': unread conventional STAR point row');budget.refuse(name);continue
        unread=['coded-path','runway-binding','positions','reporting-symbol-legend','availability-conditions']+(['cells'] if cells else [])
        budget.append('tables',{'title':name,'name':name,'kind':'STAR','runways':[],'transition':None,'legs':legs,'chart_data':{'sourceRows':list(rows[start:end]),'pointCells':details},'partial':{'read':['point-sequence','published-track-distance-level'],'unread':unread}})
    return budget.finish()
