"""Pure marked-RNAV pages plus explicit NIL supplements; no source acquisition.

The existing RNAV parser owns leg and directional interpretation. This family
keeps document-page provenance when a collated set includes non-route pages.
"""

DECLARATION = {'contract': 'v1', 'note': 'the marked RNAV pages with explicit NIL supplements (a delivery of the user): no profile names it; its wiring waits for the capture of several documents'}
import json,math,re
from aip.common import Refusal,lines_of
from aip.readers import marked_rnav as base
from aip.native_columns import _validated
from aip.reading_json import segment_size

FAMILY='marked_sections'
MAX_PAGES=220
MAX_CHARS=8000000
MAX_NATIVE_CHARS=4000000
MAX_OUTPUT_CHARS=4000000
MAX_META_CHARS=200000
_NIL_HEAD=re.compile(r'ENR (3\.[13]) *- *([1-9][0-9]{0,3})$')
_TITLES={
 '3.1':{'ENR3.1CONVENTIONALNAVIGATIONROUTES','ENR3.1KONVENTIONELLENAVIGATIONSSTRECKENENR3.1CONVENTIONALNAVIGATIONROUTES'},
 '3.3':{'ENR3.3OTHERROUTES','ENR3.3SONSTIGESTRECKENENR3.3OTHERROUTES'}}

def dump(value):return json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def _error(reason,text):raise Refusal(reason,text)

def _partition(texts,profile):
    if not isinstance(texts,(list,tuple)) or not texts or any(not isinstance(t,str) for t in texts):_error('not-enr','missing text pages')
    if len(texts)>MAX_PAGES or any(len(t)>200000 for t in texts) or sum(map(len,texts))>MAX_CHARS:_error('too-many-pages','collated text bounds')
    if not isinstance(profile,dict) or not isinstance(profile.get('layout'),dict):_error('bad-values','profile layout required')
    layout=profile['layout'];parts=layout.get('nilParts')
    if not isinstance(parts,list) or not 1<=len(parts)<=2 or any(not isinstance(p,str) or p not in _TITLES for p in parts) or len(set(parts))!=len(parts):_error('bad-values','closed NIL part list required')
    route_parts=layout.get('parts',['3.2'])
    if not isinstance(route_parts,list) or not 1<=len(route_parts)<=3 or any(p not in ('3.1','3.2','3.3') for p in route_parts) or set(parts)&set(route_parts):_error('bad-values','route and NIL parts must be closed and disjoint')
    route_texts=[];indices=[];nil={p:[] for p in parts}
    for number,text in enumerate(texts,1):
        if any(len(line)>400 for line in text.splitlines()):_error('bad-values','oversize collated line')
        lines=lines_of(text)
        route_heads=[m for line in lines[-8:] if (m:=base._HEAD.fullmatch(line))]
        if route_heads:
            if len(route_heads)!=1:_error('not-enr','ambiguous route page')
            route_texts.append(text);indices.append(number);continue
        if len(lines)<6:_error('not-enr','unrecognised supplement page')
        head=_NIL_HEAD.fullmatch(lines[-3]);date=base.fields.DATE.fullmatch(lines[-2]);amendment=base._AMDT.fullmatch(lines[-1])
        if not head or head[1] not in nil:_error('not-enr','unexpected supplement section')
        if not date or not amendment:_error('no-amendment','supplement date or amendment absent')
        year=int(date[3]);year+=2000 if year<100 else 0;day=base.fields.core.date_of(date[1],date[2],year)
        if day is None:_error('no-amendment','invalid supplement date')
        part,sequence=head[1],int(head[2])
        if sequence!=len(nil[part])+1:_error('not-enr','supplement pages missing or repeated')
        owner=' '.join(lines[:4]).casefold()
        if 'aip' not in owner or any(not isinstance(profile.get(k),str) or profile[k].casefold() not in owner for k in ('country','publisher')):_error('not-enr','supplement country or publisher absent')
        body=[]
        for i,line in enumerate(lines[:-3]):
            compact=''.join(line.upper().split())
            local_title=re.fullmatch(r'LUFTFAHRTHANDBUCH [A-ZÀ-ÖØ-Þ -]{1,100}',line)
            if i<4 and (local_title or line.casefold()=='aip '+profile['country'].casefold() or line.removeprefix('©').strip().casefold()==profile['publisher'].casefold()):continue
            body.append(compact)
        if len(body)!=2 or body[0] not in _TITLES[part] or body[1]!='NIL':_error('not-routes','supplement is not wholly and explicitly NIL')
        nil[part].append({'page':sequence,'documentPage':number,'date':day,'amdt':amendment[1]})
    if not route_texts or any(not pages for pages in nil.values()):_error('not-enr','route pages and every declared NIL section required')
    info=base.identify(route_texts,profile)
    if info['part'] not in route_parts or info['part'] in nil:_error('not-routes','printed route part conflicts with NIL/profile scope')
    for previous,current,a,b in zip(info['amendments'],info['amendments'][1:],indices,indices[1:]):
        if current['sequence']>1 and b!=a+1:_error('not-enr','non-route page interrupts a route continuation')
    return route_texts,indices,nil,info

def identify(texts,profile):
    route_texts,indices,nil,info=_partition(texts,profile)
    records=[{**a,'page':indices[a['page']-1]} for a in info['amendments']]
    sections=[]
    for part,pages in nil.items():
        latest=max(pages,key=lambda a:(a['date'],int(a['amdt'])));sections.append({'state':'published-NIL','part':part,'pages':len(pages),'publishedNil':True,'pageAmendments':[{k:p[k] for k in ('page','date','amdt')} for p in pages],'latest':{k:latest[k] for k in ('date','amdt')}})
        records.extend({'part':part,'page':p['documentPage'],'date':p['date'],'amdt':p['amdt']} for p in pages)
    records.sort(key=lambda a:a['page']);latest=max(records,key=lambda a:(a['date'],int(a['amdt'])))
    result={'part':info['part'],'pages':len(texts),'amendments':records,'latest':{k:latest[k] for k in ('date','amdt')},'routeSections':sections}
    if len(dump(result))>MAX_META_CHARS:_error('too-many-objects','collated metadata bound')
    return result

def _native(native,indices,page_count):
    if native is None or native==[]:return None
    if not isinstance(native,list) or len(native)>MAX_PAGES:_error('bad-values','invalid native page collection')
    try:size=len(dump(native))
    except (ValueError,TypeError,RecursionError):_error('bad-values','invalid native JSON')
    if size>MAX_NATIVE_CHARS:_error('too-many-objects','native input bound')
    # Protect the inherited finite-number check from oversized JSON integers.
    for page in native:
        if not isinstance(page,dict):_error('bad-values','invalid native page')
        for key in ('width','height'):
            v=page.get(key)
            if type(v) not in (int,float) or not 1<=v<=4000 or not math.isfinite(v):_error('bad-values','invalid native dimensions')
        for group,keys in [('words',('x0','x1','top','bottom')),('rules',('x0','x1','top'))]:
            items=page.get(group,[])
            if not isinstance(items,list) or len(items)>30000:_error('bad-values','native object bound')
            for item in items:
                if not isinstance(item,dict):_error('bad-values','invalid native item')
                for key in keys:
                    v=item.get(key)
                    if type(v) not in (int,float) or not -100000<=v<=100000 or not math.isfinite(v):_error('bad-values','invalid native number')
    valid=_validated(native,[])
    if not valid or any(not 1<=p['page']<=page_count for p in valid):_error('bad-values','native pages do not belong to collated document')
    remap={page:i for i,page in enumerate(indices,1)}
    return [{**p,'page':remap[p['page']]} for p in valid if p['page'] in remap]

def _page(value,indices):
    if type(value) is not int or not 1<=value<=len(indices):_error('bad-values','unbound inherited page provenance')
    return indices[value-1]

def read(texts,profile,*,native=None):
    route_texts,indices,nil,info=_partition(texts,profile)
    got=base.read(route_texts,profile,native=_native(native,indices,len(texts)))
    for segment in got['segments']:
        for key in ('page','_endPage'):
            if key in segment:segment[key]=_page(segment[key],indices)
        evidence=segment.get('directionEvidence')
        if isinstance(evidence,dict):
            for key in ('page','endPage'):
                if key in evidence:evidence[key]=_page(evidence[key],indices)
            for cell in evidence.get('columns',[]):cell['page']=_page(cell['page'],indices)
            if evidence.get('minimumOrigins'):
                # Inherited minima can share one source origin between legs.
                # Copy origin records before assigning global page aliases.
                evidence['minimumOrigins']={label:{**origin,'page':_page(origin['page'],indices)} for label,origin in evidence['minimumOrigins'].items()}
    got['stats'].update(nil_sections=len(nil),nil_pages=sum(map(len,nil.values())))
    used=len(dump({'points':[],'segments':[],'extra':got['extra'],'stats':got['stats']}))
    for key in ('points','segments'):
        for i,item in enumerate(got[key]):
            used+=(segment_size(item) if key=='segments' else len(dump(item)))+bool(i)
            if used>MAX_OUTPUT_CHARS:_error('too-many-objects','collated reader output bound')
    if used>MAX_OUTPUT_CHARS:_error('too-many-objects','collated reader output bound')
    return got
