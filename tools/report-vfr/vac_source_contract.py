"""Pure VAC source-identity and parameter helpers.
READS: explicitly supplied original PDF bytes for hashing; parameters and page text.
WRITES: none; returns JSON metadata only.
PRODUCT FAMILY (assembler only): data/sia/vac/<ICAO>.json
No product data, previous reading, network or host-clock input.
"""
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

# One definition for the source-stamp schema and original-file byte ceiling.
SOURCE_STAMP_SCHEMA=1
MAX_SOURCE_BYTES=32*1024*1024
CYCLE_LINE=re.compile(r'^[ \t]*AIRAC(?:[ \t]+(?:EFFECTIVE|EFFECTIF|CYCLE))?[ \t]*:?[ \t]*(20[0-9]{2}-[0-9]{2}-[0-9]{2})[ \t]*$',re.I)


def source_digest(path):
    import hashlib
    digest=hashlib.sha256();size=0
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(65536),b''):
            size+=len(block)
            if size>MAX_SOURCE_BYTES:raise ValueError('automatic VAC source byte bound')
            digest.update(block)
    return digest.hexdigest()


def source_cycle(texts):
    from datetime import date
    found=set();size=0
    if not isinstance(texts,list) or len(texts)>2000:return None,'unread'
    for text in texts:
        if not isinstance(text,str) or len(text)>200000:return None,'unread'
        size+=len(text)
        if size>2000000:return None,'unread'
        for line in text.splitlines():
            if len(line)>500:continue
            match=CYCLE_LINE.fullmatch(line)
            if not match:continue
            try:
                if date.fromisoformat(match[1]).isoformat()!=match[1]:return None,'unread'
            except ValueError:return None,'unread'
            found.add(match[1])
    if len(found)>1:return None,'conflict'
    return (next(iter(found)),'read') if found else (None,'unread')


def source_metadata(source,texts=None):
    metadata=canonical(source);metadata.pop('supplements',None);digest=source_digest(source['file'])
    if source.get('sha256') not in (None,digest):raise ValueError('VAC source digest changed')
    cycle,status=source_cycle(texts or [])
    metadata.update(sha256=digest,cycle=cycle,cycleStatus=status)
    return metadata


def reader_stamp(name,version,sources):
    documents={}
    for source in sources:
        sha=source['sha256'];item={'sha256':sha,'cycle':source.get('cycle'),'cycleStatus':source.get('cycleStatus','unread')}
        if sha not in documents:documents[sha]=item
        elif documents[sha]['cycleStatus']=='unread' and item['cycleStatus']=='read':documents[sha]=item
        elif item['cycleStatus']=='conflict' or documents[sha]['cycle'] and item['cycle'] and documents[sha]['cycle']!=item['cycle']:documents[sha]={'sha256':sha,'cycle':None,'cycleStatus':'conflict'}
    return {'schema':SOURCE_STAMP_SCHEMA,'reader':{'name':name,'version':version},'sources':[documents[k] for k in sorted(documents)]}



def reader_cache_key(entry,name,version,parameters=None):
    import hashlib
    entry=reader_parameters(entry);originals=[]
    for kind,source in entry['sources'].items():
        for item in [source,*source.get('supplements',[])]:
            metadata=source_metadata(item);originals.append({'file':item['file'],'sha256':metadata['sha256']})
    payload={'schema':SOURCE_STAMP_SCHEMA,'reader':{'name':name,'version':version},'entry':entry,'parameters':parameters or {},'originals':originals}
    return hashlib.sha256(json.dumps(canonical(payload),ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(',',':')).encode('utf-8')).hexdigest()
