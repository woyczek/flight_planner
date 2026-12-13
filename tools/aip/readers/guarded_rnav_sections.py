"""Pure collated ordinary RNAV/NIL and indexed restricted-route reading."""

DECLARATION = {'contract': 'v1', 'note': 'ordinary and restricted routes collated (a delivery of the user): no profile names it'}
import copy,re
from aip.common import Refusal,lines_of
from aip.reading_json import segment_size
from aip.readers import restricted_grid as restricted,table_sections as ordinary
from aip.readers.rnav_point_sections import _remap

FAMILY='guarded_rnav_sections'
MAX_PAGES=402
MAX_TEXT_CHARS=16000000
MAX_NATIVE_CHARS=32000000
MAX_OUTPUT_CHARS=16000000
MAX_META_CHARS=500000
_HEAD=re.compile(r'^ENR (3[.][123]) - [1-9][0-9]{0,2}(?: AIP [A-Z ]{1,80})?$')

def fail(reason,text):raise Refusal(reason,text)

def _partition(texts,profile):
    if not isinstance(texts,(list,tuple)) or not texts or any(not isinstance(t,str) for t in texts):fail('not-enr','missing collated route texts')
    if len(texts)>MAX_PAGES or any(len(t)>200000 for t in texts) or sum(map(len,texts))>MAX_TEXT_CHARS:fail('too-many-pages','collated route text bound')
    if not isinstance(profile,dict) or not isinstance(profile.get('layout'),dict):fail('bad-values','collated route layout required')
    layout=profile['layout']
    if not isinstance(layout.get('parts'),list) or any(not isinstance(point,str) for point in layout['parts']) or set(layout['parts'])-{'3.1','3.2','3.3'} or layout.get('tableStyle')!='spaced' or layout.get('nilParts')!=['3.1'] or not all(point in layout.get('parts',[]) for point in ('3.2','3.3')):fail('bad-values','spaced RNAV/NIL and restricted parts required')
    groups={'ordinary':[],'restricted':[]};indices={'ordinary':[],'restricted':[]};seen=set();last=None
    for number,text in enumerate(texts,1):
        if any(len(line)>400 for line in text.splitlines()):fail('bad-values','overlong collated route line')
        kinds={m[1] for line in lines_of(text)[:8] if 'ENR ' in line and (m:=_HEAD.fullmatch('ENR '+line.partition('ENR ')[2]))}
        if len(kinds)!=1:fail('not-enr','one ENR part per source page required')
        part=next(iter(kinds));kind='restricted' if part=='3.3' else 'ordinary'
        if kind!=last:
            if kind in seen:fail('not-enr','source component interrupted')
            seen.add(kind);last=kind
        groups[kind].append(text);indices[kind].append(number)
    if not all(groups.values()):fail('not-enr','ordinary and restricted documents both required')
    restricted._meta(groups['restricted'],profile)
    op={**profile,'layout':{**layout,'parts':['3.2'],'nilParts':['3.1']}}
    return groups,indices,op

def identify(texts,profile):
    groups,indices,op=_partition(texts,profile);a=ordinary.identify(groups['ordinary'],op);b=restricted.identify(groups['restricted'],profile)
    records=[{k:(indices[kind][m['page']-1] if k=='page' else m[k]) for k in ('page','date','amdt')} for kind,info in [('ordinary',a),('restricted',b)] for m in info['amendments']];records.sort(key=lambda m:m['page']);latest=max(records,key=ordinary._order)
    sections=copy.deepcopy(a['routeSections'])
    for section in sections:
        section['pages']=[indices['ordinary'][point-1] for point in section['pages']] if isinstance(section['pages'],list) else section['pages']
        for m in section.get('pageAmendments',[]):m['page']=indices['ordinary'][m['page']-1]
    out={'part':'3.2','pages':len(texts),'amendments':records,'latest':{k:latest[k] for k in ('date','amdt')},'routeSections':sections}
    if len(restricted.dump(out))>MAX_META_CHARS:fail('too-many-objects','collated metadata bound')
    return out

def _native(native,indices):
    if not isinstance(native,dict) or set(native)!=set(indices) or len(restricted.dump(native))>MAX_NATIVE_CHARS:fail('bad-values','two bounded native components required')
    mapped={}
    for kind,values in native.items():
        if values is None and kind=='ordinary':mapped[kind]=None;continue
        if not isinstance(values,list) or len(values)>len(indices[kind]):fail('bad-values','native component page bound')
        lookup={page:i+1 for i,page in enumerate(indices[kind])};seen=set();out=[]
        for value in values:
            if not isinstance(value,dict) or type(value.get('page')) is not int or value['page'] not in lookup or value['page'] in seen:fail('bad-values','unbound component native page')
            seen.add(value['page']);point=copy.deepcopy(value);point['page']=lookup[value['page']];out.append(point)
        mapped[kind]=out
    return mapped

def read(texts,profile,*,native=None):
    groups,indices,op=_partition(texts,profile);n=_native(native,indices)
    b=restricted.read(groups['restricted'],profile,native=n['restricted']);a=ordinary.read(groups['ordinary'],op,native=n['ordinary'])
    if any(v['stats'].get('conflicting_points',0) for v in (a,b)):fail('bad-values','inherited coordinate conflicts cannot be repaired by another source')
    points={};conflicts=set()
    for kind,value in [('ordinary',a),('restricted',b)]:
        for point in value['points']:
            point=copy.deepcopy(point)
            if 'page' in point:point['page']=indices[kind][point['page']-1]
            old=points.get(point['id'])
            if old and (old['lat'],old['lon'])!=(point['lat'],point['lon']):conflicts.add(point['id'])
            elif old:
                for note in point.get('remarks','').split('\n'):
                    if note and note not in old.get('remarks','').split('\n'):old['remarks']='\n'.join(filter(None,[old.get('remarks',''),note]))
            else:points[point['id']]=point
    segments=[];extra=list(dict.fromkeys(list(a['extra'])+list(b['extra'])))
    for kind,value in [('ordinary',a),('restricted',b)]:
        for e in value['segments']:
            if e['a']['id'] in conflicts or e['b']['id'] in conflicts:continue
            e=_remap(copy.deepcopy(e),indices[kind])
            if kind=='restricted':
                for field in ('startPage','endPage'):e['publishedUsage'][field]=indices[kind][e['publishedUsage'][field]-1]
            for k in extra:e.setdefault(k,None)
            segments.append(e)
    for ident in conflicts:points.pop(ident,None)
    stats={kind+'_'+key:number for kind,value in [('ordinary',a),('restricted',b)] for key,number in value['stats'].items()};stats['cross_source_conflicts']=len(conflicts)
    out={'points':list(points.values()),'segments':segments,'extra':extra,'stats':stats}
    used=len(restricted.dump({**out,'segments':[]}))+sum(segment_size(e)+bool(i) for i,e in enumerate(segments))
    if used>MAX_OUTPUT_CHARS:fail('too-many-objects','collated route output bound')
    return out
