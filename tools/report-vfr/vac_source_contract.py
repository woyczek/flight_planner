"""Pure normalization of explicit VAC reader source parameters."""
import json,re
from pathlib import Path


def canonical(value):
    try:return json.loads(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False))
    except (ValueError,TypeError,RecursionError):raise ValueError('invalid VAC reader parameters') from None


def reader_parameters(entry):
    if not isinstance(entry,dict) or any(k in entry for k in ('procedureFile','runwayThresholds')):raise ValueError('VAC reader accepts published sources only; base crosscheck belongs to the assembler')
    if not isinstance(entry.get('icao'),str) or not re.fullmatch(r'[A-Z0-9]{4,5}',entry['icao']):raise ValueError('invalid VAC aerodrome parameter')
    sources=entry.get('sources')
    if not isinstance(sources,dict) or not 1<=len(sources)<=2 or set(sources)-{'VAC','VACH'}:raise ValueError('invalid VAC source family')
    normalized={}
    for kind in sorted(sources):
        source=sources[kind]
        if not isinstance(source,dict):raise ValueError('invalid VAC source parameter')
        source=dict(source)
        if isinstance(source.get('file'),Path):source['file']=str(source['file'])
        if not isinstance(source.get('file'),str) or not source['file']:raise ValueError('missing VAC source file')
        supplements=source.get('supplements',[])
        if not isinstance(supplements,list) or len(supplements)>16:raise ValueError('VAC supplementary source bound')
        extras=[]
        for extra in supplements:
            if not isinstance(extra,dict):raise ValueError('invalid supplementary source')
            extra=dict(extra)
            if isinstance(extra.get('file'),Path):extra['file']=str(extra['file'])
            if not isinstance(extra.get('file'),str) or not extra['file']:raise ValueError('missing supplementary source file')
            extras.append(canonical(extra))
        if 'supplements' in source:source['supplements']=sorted(extras,key=lambda x:json.dumps(x,sort_keys=True,ensure_ascii=False))
        normalized[kind]=canonical(source)
    result=canonical({'icao':entry['icao'],'sources':normalized})
    if len(json.dumps(result,ensure_ascii=False))>200000:raise ValueError('VAC parameter byte bound')
    return result
