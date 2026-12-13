"""Pure collated RNAV/NIL/point reading; no acquisition or AeroDB wiring."""

DECLARATION = {'contract': 'v1', 'note': 'RNAV routes, NIL sections and designated points read together (a delivery of the user): no profile names it'}
import copy,json,re
from aip.common import Refusal,lines_of
from aip.reading_json import segment_size
from aip import pdf_tables
from aip.readers import marked_rnav,marked_sections,table_sections
from aip.readers import compact_point_notes,spaced_designators

FAMILY='rnav_point_sections'
MAX_PAGES=420
MAX_CHARS=16000000
MAX_OUTPUT_CHARS=8000000
MAX_META_CHARS=500000
_NIL_HEAD=re.compile(r'^ENR 3[.][13] *- *[1-9][0-9]{0,3}$')
_POINT_HEAD=re.compile(r'^ENR 4[.]4 *- *([1-9][0-9]{0,3})$')

def dump(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def fail(reason,text):raise Refusal(reason,text)

def _partition(texts,profile):
    if not isinstance(texts,(list,tuple)) or not texts or any(not isinstance(t,str) for t in texts):fail('not-enr','missing collated ENR texts')
    if len(texts)>MAX_PAGES or any(len(t)>200000 for t in texts) or sum(map(len,texts))>MAX_CHARS:fail('too-many-pages','collated text bounds')
    if not isinstance(profile,dict) or not isinstance(profile.get('layout'),dict):fail('bad-values','collated layout required')
    style=profile['layout'].get('routeStyle')
    if style not in ('compact','marked'):fail('bad-values','closed route style required')
    route_reader,point_reader=(table_sections,compact_point_notes) if style=='compact' else (marked_sections,spaced_designators)
    routes=[];points=[];ri=[];pi=[]
    for number,text in enumerate(texts,1):
        if any(len(line)>400 for line in text.splitlines()):fail('bad-values','overlong collated line')
        lines=lines_of(text);kinds=set()
        for line in lines[:8]+lines[-8:]:
            if _POINT_HEAD.fullmatch(line):kinds.add('point')
            if marked_rnav._HEAD.fullmatch(line) or pdf_tables.HEAD.fullmatch(line) or _NIL_HEAD.fullmatch(line):kinds.add('route')
        if len(kinds)!=1:fail('not-enr','one supported section per supplied page required')
        if 'point' in kinds:points.append(text);pi.append(number)
        else:routes.append(text);ri.append(number)
    if not points or not routes:fail('not-enr','routes and designated-point document both required')
    rp={**profile,'layout':{**profile['layout'],'tableStyle':'compact'}} if style=='compact' else profile
    return route_reader,point_reader,rp,routes,points,ri,pi

def identify(texts,profile):
    rr,pr,rp,routes,points,ri,pi=_partition(texts,profile);a=rr.identify(routes,rp);b=pr.identify(points,profile)
    records=[{**m,'page':indices[m['page']-1]} for info,indices in [(a,ri),(b,pi)] for m in info['amendments']];records.sort(key=lambda m:m['page']);latest=max(records,key=table_sections._order)
    out={'part':a['part'],'pages':len(texts),'amendments':records,'latest':{k:latest[k] for k in ('date','amdt')},'routeSections':a['routeSections']}
    if len(dump(out))>MAX_META_CHARS:fail('too-many-objects','collated identification bound')
    return out

def _remap(segment,indices):
    start,end=segment.get('page'),segment.get('_endPage')
    if type(start) is not int or not 1<=start<=len(indices):fail('bad-values','unbound route page')
    if end is not None:
        if type(end) is not int or not start<=end<=len(indices):fail('bad-values','unbound route end page')
        if indices[end-1]-indices[start-1]!=end-start:fail('not-enr','point pages interrupt a route continuation')
    for field in ('page','_endPage'):
        if segment.get(field) is not None:segment[field]=marked_sections._page(segment[field],indices)
    evidence=segment.get('directionEvidence')
    if isinstance(evidence,dict):
        evidence=copy.deepcopy(evidence);segment['directionEvidence']=evidence
        for field in ('page','endPage'):
            if field in evidence:evidence[field]=marked_sections._page(evidence[field],indices)
        for c in evidence.get('columns',[]):c['page']=marked_sections._page(c['page'],indices)
        for origin in evidence.get('minimumOrigins',{}).values():origin['page']=marked_sections._page(origin['page'],indices)
    return segment

def _route_conflicts(texts,profile,style,expected):
    """Recover identities only when the inherited reader already reports them.

    Reuse its exact point decoders and registry; do not choose a replacement
    position from the point document. A discrepancy in accounting refuses.
    """
    if not expected:return set()
    pool={};conflicts=set();box=profile['layout']['bounds']
    for text in texts:
        lines=lines_of(text)
        if style=='compact':
            starts=pdf_tables.route_starts(lines)
            for i,start in enumerate(starts):
                block=lines[start:starts[i+1] if i+1<len(starts) else len(lines)]
                for n,line in enumerate(block):
                    if pdf_tables.COMPACT.fullmatch(line):pdf_tables.remember(pool,conflicts,pdf_tables.compact_point(block,n,box))
        else:
            marks={chr(v) for v in profile['layout']['pointMarkers']};starts=[i for i,line in enumerate(lines) if line[0] in marks]
            for i,start in enumerate(starts):
                stop=starts[i+1] if i+1<len(starts) else len(lines);block=[lines[start][1:].strip(),*lines[start+1:stop]];point,consumed=marked_rnav.point([v for v in block if v],box);pdf_tables.remember(pool,conflicts,point)
    if len(conflicts)!=expected:fail('bad-values','inherited conflict identities could not be accounted for')
    return conflicts

def read(texts,profile,*,native=None):
    rr,pr,rp,routes,points,ri,pi=_partition(texts,profile)
    pts=pr.read(points,profile)
    if pts['stats'].get('unpositioned'):fail('bad-values','qualified datum required before merging source positions')
    got=rr.read(routes,rp,native=table_sections._native(native,ri,len(texts)))
    # Keep the original refusal decision of every inherited conflicting ID.
    inherited=_route_conflicts(routes,profile,profile['layout']['routeStyle'],got['stats'].get('conflicting_points',0))
    pool={};conflicts=set(inherited);cross=set()
    for point in got['points']:
        pool[point['id']]=dict(point)
    for point in pts['points']:
        point={**point,'page':marked_sections._page(point['page'],pi)}
        if point['id'] in inherited:continue
        old=pool.get(point['id'])
        if old and (old['lat'],old['lon'])!=(point['lat'],point['lon']):conflicts.add(point['id']);cross.add(point['id']);continue
        if old and old.get('remarks') and old['remarks']!=point.get('remarks'):point['remarks']=old['remarks']+'\n'+point.get('remarks','')
        pool[point['id']]=point
    for ident in conflicts:pool.pop(ident,None)
    stats={**got['stats'],**{'point_'+k:v for k,v in pts['stats'].items()},'cross_document_conflicts':len(cross),'inherited_point_conflicts':len(inherited),'conflict_segments':0}
    out={'points':[],'segments':[],'extra':got['extra'],'stats':stats};used=len(dump(out))
    for point in pool.values():
        cost=len(dump(point))+bool(out['points'])
        if used+cost>MAX_OUTPUT_CHARS:fail('too-many-objects','collated reading bound')
        used+=cost;out['points'].append(point)
    for s in got['segments']:
        if s['a']['id'] in conflicts or s['b']['id'] in conflicts:stats['conflict_segments']+=1;stats['unjoined']+=1;continue
        s=_remap(s,ri);cost=segment_size(s)+bool(out['segments'])
        if used+cost>MAX_OUTPUT_CHARS:fail('too-many-objects','collated reading bound')
        used+=cost;out['segments'].append(s)
    # Include counter growth after conflict filtering, without allocating an
    # additional full reading just to measure it.
    used+=len(dump(stats))-len(dump({**stats,'conflict_segments':0,'unjoined':got['stats']['unjoined']}))
    if used>MAX_OUTPUT_CHARS:fail('too-many-objects','collated reading bound')
    return out
