"""Conventional significant-point STAR lines, without inferred coded terminators."""
import re

_ROUTE=re.compile(r'\b([A-Z]{3,5} [0-9][A-Z])\b')
_POINT=re.compile(r'^[▲∆] (?:(?:REP|DVOR/DME) )?([A-Z][A-Z0-9]{1,6})\s+(-|[0-9]{3})\s*(-|[0-9]{1,3}(?:[.][0-9]{1,2})?)\s+([+-]?)(FL[0-9]{2,3}|[0-9]{2,5} ft)(?:\s+(.*))?$',re.A)


def detect(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>10000 or any(not isinstance(r,str) for r in rows) or sum(map(len,rows))>1000000:return False
    s=' '.join(rows).upper()
    return 'STAR' in s and 'DESIGNATOR' in s and 'SIGNIFICANT' in s and any('▲' in r for r in rows)


def read(rows):
    result={'kind':'STAR','tables':[],'warnings':[]}
    if not detect(rows):result['warnings'].append('unsupported significant-point STAR layout');return result
    normalized=[' '.join(r.split()) for r in rows];starts=[i for i,r in enumerate(normalized) if '▲' in r]
    for start,end in zip(starts,starts[1:]+[len(rows)]):
        block=normalized[start:end];names=set(m[1] for r in block for m in _ROUTE.finditer(r))
        if len(names)!=1:result['warnings'].append('ambiguous conventional STAR designator');continue
        name=next(iter(names));legs=[];failed=False
        for row in block:
            cleaned=_ROUTE.sub('',row).strip();at=re.search('[▲∆]',cleaned)
            if not at:continue
            # Only a printed route designator may precede the point marker.
            if cleaned[:at.start()].strip():failed=True;break
            m=_POINT.fullmatch(cleaned)
            if not m:failed=True;break
            ident,track,nm,sign,level,remark=m.groups()
            if ident==name.split()[0] and not legs:
                if track!='-' or nm!='-':failed=True;break
            elif track=='-' or nm=='-':failed=True;break
            value=int(level[2:])*100 if level.startswith('FL') else int(level[:-3])
            if not 0<value<=100000 or (track!='-' and int(track)>360) or (nm!='-' and not 0<float(nm)<=500):failed=True;break
            # Unqualified levels keep their raw value only, never become AT.
            altitude={'type':{'+':'min','-':'max'}[sign],'ft':value} if sign else None
            legs.append({'seq':len(legs)+1,'id':ident,'leg':None,'lat':None,'lon':None,'alt':altitude,'kt':None,
                         'crs':None if track=='-' else int(track),'true':None,'nm':None if nm=='-' else float(nm),'over':None,'remark':remark or '',
                         'publishedLevel':level,'reportingSymbol':cleaned[0]})
        if failed or not legs or legs[0]['id']!=name.split()[0]:result['warnings'].append(name+': unread conventional STAR point row');continue
        result['tables'].append({'title':name,'name':name,'kind':'STAR','runways':[],'transition':None,'legs':legs,
                                 'chart_data':{'sourceRows':list(rows[start:end])},
                                 'partial':{'read':['point-sequence','published-track-distance-level'],'unread':['coded-path','runway-binding','positions','reporting-symbol-legend','availability-conditions']}})
    return result
