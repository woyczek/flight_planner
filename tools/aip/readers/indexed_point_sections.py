"""Pure interleaved/split RNAV plus complete compact point documents."""

DECLARATION = {'contract': 'v1', 'note': 'indexed RNAV routes and compact points read together (a delivery of the user): no profile names it'}
import copy
from aip.common import Refusal,lines_of
from aip.readers import interleaved_rnav,split_rnav,compact_designators,table_sections
from aip.readers.rnav_point_sections import _remap
from aip import compact_designator_cells as cells
from aip.reading_json import segment_size
from aip_fact_encoding import encoded

FAMILY='indexed_point_sections'
MAX_PAGES=400
MAX_DOCUMENTS=120
MAX_DOCUMENT_CHARS=8000000
MAX_RETAINED_CHARS=24000000
MAX_CHARS=16000000
MAX_OUTPUT_CHARS=16000000
MAX_META_CHARS=500000
_READERS={'interleaved':interleaved_rnav,'split':split_rnav}


def fail(reason,message):raise Refusal(reason,message)


def _route_head(line,reader):
    if reader is interleaved_rnav:
        _,sep,tail=line.partition('ENR ')
        return reader._HEAD.fullmatch('ENR '+tail) if sep else None
    return reader._HEAD.fullmatch(line)


def _partition(texts,profile):
    if not isinstance(profile,dict) or not isinstance(profile.get('layout'),dict) or not isinstance(profile['layout'].get('routeStyle'),str) or profile['layout']['routeStyle'] not in _READERS:fail('bad-values','closed indexed route style required')
    if not isinstance(texts,(list,tuple)) or not texts or any(not isinstance(t,str) for t in texts):fail('not-enr','indexed text pages required')
    if len(texts)>MAX_PAGES or any(len(t)>200000 for t in texts) or sum(map(len,texts))>MAX_CHARS:fail('too-many-pages','indexed text bound')
    reader=_READERS[profile['layout']['routeStyle']];groups={'route':[],'point':[]};indices={'route':[],'point':[]}
    for number,text in enumerate(texts,1):
        if any(len(line)>400 for line in text.splitlines()):fail('bad-values','indexed raw line bound')
        top=lines_of(text)[:8];point=any(cells._HEAD.fullmatch(v) for v in top);route=any(_route_head(v,reader) for v in top)
        if point==route:fail('not-enr','exactly one indexed source part required')
        kind='point' if point else 'route';groups[kind].append(text);indices[kind].append(number)
    if not all(groups.values()):fail('not-enr','both indexed source documents required')
    for positions in indices.values():
        if positions!=list(range(positions[0],positions[-1]+1)):fail('not-enr','indexed document pages interrupted')
    return reader,groups,indices


def _documents(reader,routes,indices):
    if reader is interleaved_rnav:
        if sum(map(len,routes))>MAX_DOCUMENT_CHARS:fail('too-many-pages','indexed route document text bound')
        return [(routes,indices)]
    documents=[];seen=set();previous=None
    for text,index in zip(routes,indices):
        heads=[m for line in lines_of(text)[:8] if (m:=reader._HEAD.fullmatch(line))]
        if len(heads)!=1:fail('not-enr','indexed split heading ambiguous')
        name=heads[0][2]
        if name!=previous:
            if name in seen or int(heads[0][3])!=1:fail('not-enr','indexed split document repeats or lacks start')
            if len(documents)>=MAX_DOCUMENTS:fail('too-many-objects','indexed route document count')
            seen.add(name);documents.append(([],[]));previous=name
        documents[-1][0].append(text);documents[-1][1].append(index)
    if any(sum(map(len,pages))>MAX_DOCUMENT_CHARS for pages,_ in documents):fail('too-many-pages','indexed route document text bound')
    return documents


def identify(texts,profile):
    reader,groups,indices=_partition(texts,profile);documents=_documents(reader,groups['route'],indices['route']);amendments=[];part=None
    for pages,positions in documents:
        info=reader.identify(pages,profile)
        if part and info['part']!=part:fail('not-enr','indexed mixed route parts')
        part=info['part'];amendments.extend({**m,'page':positions[m['page']-1]} for m in info['amendments'])
    point_info=compact_designators.identify(groups['point'],profile);amendments.extend({**m,'page':indices['point'][m['page']-1]} for m in point_info['amendments']);amendments.sort(key=lambda m:m['page']);latest=max(amendments,key=table_sections._order)
    result={'part':part,'pages':len(texts),'amendments':amendments,'latest':{k:latest[k] for k in ('date','amdt')}}
    if len(encoded(result))>MAX_META_CHARS:fail('too-many-objects','indexed identity bound')
    return result


def read(texts,profile,*,native=None):
    reader,groups,indices=_partition(texts,profile);points=compact_designators.read(groups['point'],profile)
    if points['stats']['unpositioned'] or points['stats']['conflicting_points'] or points['stats']['unread_rows']:fail('bad-values','indexed point qualification or conflict unresolved')
    documents=_documents(reader,groups['route'],indices['route']);valid=table_sections._native(native,list(range(1,len(texts)+1)),len(texts)) or []
    retained=len(encoded(points))
    if retained>MAX_RETAINED_CHARS:fail('too-many-objects','indexed retained facts bound')
    pool={};conflicts=set();segments=[];extra=[];stats={'route_documents':len(documents),'cross_document_conflicts':0,'conflict_segments':0,'route_unjoined':0,**{'point_'+k:v for k,v in points['stats'].items()}}
    def remember(point):
        previous=pool.get(point['id'])
        if previous and (previous['lat'],previous['lon'])!=(point['lat'],point['lon']):conflicts.add(point['id']);return
        value=dict(point)
        if previous and previous.get('remarks') and previous['remarks']!=value.get('remarks'):value['remarks']=previous['remarks']+'\n'+value.get('remarks','')
        pool[point['id']]=value
    part=None
    for pages,positions in documents:
        info=reader.identify(pages,profile)
        if part and info['part']!=part:fail('not-enr','indexed mixed route parts')
        part=info['part'];mapping={p:i for i,p in enumerate(positions,1)};evidence=[{**p,'page':mapping[p['page']]} for p in valid if p['page'] in mapping]
        routes=reader.read(pages,profile,native=evidence or None)
        retained+=len(encoded({**routes,'segments':[]}))+sum(segment_size(v)+bool(i) for i,v in enumerate(routes['segments']))
        if retained>MAX_RETAINED_CHARS:fail('too-many-objects','indexed retained facts bound')
        if routes['stats'].get('conflicting_points',0):fail('bad-values','indexed inherited point conflict unresolved')
        for k,v in routes['stats'].items():stats['route_'+k]=stats.get('route_'+k,0)+v
        for point in routes['points']:remember(point)
        segments.extend((s,positions) for s in routes['segments'])
        extra.extend(k for k in routes['extra'] if k not in extra)
    for point in points['points']:remember(point)
    for ident in conflicts:pool.pop(ident,None)
    stats['cross_document_conflicts']=len(conflicts)
    out={'points':list(pool.values()),'segments':[],'extra':extra,'stats':stats}
    used=len(encoded(out));original_stats=len(encoded(stats))
    if used>MAX_OUTPUT_CHARS:fail('too-many-objects','indexed output bound')
    for segment,positions in segments:
        if segment['a']['id'] in conflicts or segment['b']['id'] in conflicts:stats['conflict_segments']+=1;stats['route_unjoined']+=1;continue
        value=_remap(copy.deepcopy(segment),positions);used+=segment_size(value)+bool(out['segments'])
        if used>MAX_OUTPUT_CHARS:fail('too-many-objects','indexed segment bound')
        out['segments'].append(value)
    used+=len(encoded(stats))-original_stats
    if used>MAX_OUTPUT_CHARS:fail('too-many-objects','indexed counter bound')
    return out
