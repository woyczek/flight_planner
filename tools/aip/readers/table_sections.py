"""Pure compact/symbol/spaced RNAV tables with strictly explicit NIL sections."""

DECLARATION = {'contract': 'v1', 'note': 'the compact, symbol and spaced tables with explicit NIL supplements (a delivery of the user): no profile names it; its wiring waits for the capture of several documents'}
import json,re,copy,math
from aip.common import Refusal,lines_of
from aip import pdf_tables as base
from aip.readers.marked_sections import _page
from aip.native_columns import _validated
from aip.reading_json import segment_size

FAMILY='table_sections'
MAX_PAGES=604
MAX_NATIVE_CHARS=24000000
_ROUTE_PAGES={'compact':200,'symbol':600,'spaced':200}
MAX_CHARS=12000000
MAX_OUTPUT_CHARS=16000000
MAX_META_CHARS=500000
_STYLES=('compact','symbol','spaced')
_COLUMN='Route designation Significant points Name and PSN Track MAG and/or VOR RDL Geodesic distance NM Upper limit Lower limit Airspace classifica- tion Lateral limits Minimum obstacle clearance altitudes Direction of cruising levels Remarks Odd Even 12 3 4 5 6'

def dump(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def compact(s):return ''.join(s.upper().split())
def fail(reason,text):raise Refusal(reason,text)

def _order(a):
    amdt=a['amdt'];digits=re.findall(r'[0-9]{1,4}',amdt)
    return a['date'],int(digits[0])

def _content(lines,profile,meta,style,part):
    country=profile['country'];publisher=profile['publisher'];head='ENR '+part+' - '+str(meta['sequence']);out=[];own=False;pub=False
    date=meta['date'];yyyy,mm,dd=date.split('-');mon=('JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC')[int(mm)-1]
    dates={dd+mon+yyyy,dd+mon+yyyy[-2:]};amdt=meta['amdt']
    for i,line in enumerate(lines):
        c=compact(line)
        owners=('AIP '+country,'AIP - '+country,'AIP '+country+' '+head,head+' AIP '+country)
        if line.casefold() in tuple(x.casefold() for x in owners):own=True;continue
        if line==head:continue
        # Publication lines are accepted only in the page's heading, never as
        # arbitrary prose after NIL. Publisher addresses are bounded text.
        sep=line[:len(publisher)].casefold()==publisher.casefold();tail=line[len(publisher):]
        if i<4 and sep and (not tail or tail.startswith((' - ',','))):
            if style=='symbol' and not (base.AMDT_SYMBOL.fullmatch(line) or base.AMDT_SYMBOL_REVERSE.fullmatch(line)):fail('no-amendment','publisher amendment unreadable')
            pub=True;continue
        if style=='symbol' and i<4 and base.AMDT_SYMBOL_REVERSE.fullmatch(line):
            # Reverse publication line: the same publisher must follow the
            # amendment, at the beginning of its remaining printed text.
            after=line.partition(') ')[2]
            if after.casefold()==publisher.casefold() or after.casefold().startswith((publisher.casefold()+' - ',publisher.casefold()+',')):pub=True;continue
        plain,owner_sep,owner=line.partition(' AIP - ')
        if owner_sep and compact(plain) in dates:
            if owner.casefold()!=country.casefold():fail('not-enr','date owner differs')
            own=True;continue
        if c in dates or c in {'AIRAC'+d for d in dates}:continue
        if style=='symbol' and line.startswith('AIRAC effective date '):
            rest=line[len('AIRAC effective date '):];plain,sep,owner=rest.partition(' AIP - ')
            if compact(plain) not in dates:fail('no-amendment','unexpected effective date')
            if sep:
                if owner.casefold()!=country.casefold():fail('not-enr','effective-date owner differs')
                own=True
            continue
        m=base.AMDT_SLASH.fullmatch(line) or base.AMDT_SPACE.fullmatch(line)
        if m:
            printed=m[1].zfill(3)+'/'+str(int(m[2])+2000 if int(m[2])<100 else int(m[2]))
            if printed!=amdt:fail('no-amendment','conflicting supplement amendments')
            continue
        out.append(c)
    if not own or not pub:fail('not-enr','exact supplement ownership required')
    return out

def _nil(texts,profile,style,part):
    if len(texts)>2:fail('not-enr','NIL layout has at most a final blank page')
    info=base.identify(texts,profile,style,2)
    if info['part']!=part or any(m['route'] is not None or m['sequence']!=i for i,m in enumerate(info['amendments'],1)):fail('not-enr','NIL sequence or part differs')
    for i,(text,meta) in enumerate(zip(texts,info['amendments'])):
        body=_content(lines_of(text),profile,meta,style,part)
        if i:
            if style=='symbol':expected=[]
            elif style=='spaced':expected=['THISPAGEINTENTIONALLYLEFTBLANK']
            else:fail('not-enr','compact NIL has no blank continuation')
            if body!=expected:fail('not-routes','NIL continuation is not blank')
        else:
            if style=='compact':expected=['ENR3ATSROUTES','ENR'+part+'CONVENTIONALNAVIGATIONROUTES',compact(_COLUMN),'NIL']
            elif style=='symbol':expected=['ENR'+part+('ROTTECONVENZIONALIENR'+part+'CONVENTIONALNAVIGATIONROUTES' if part=='3.1' else 'ALTREROTTEENR'+part+'OTHERROUTES'),'NILNIL']
            else:expected=['ENR3ATSROUTES','ENR'+part,'NIL']
            if ''.join(body)!=''.join(expected):fail('not-routes','whole section is not explicit supported NIL')
    return info

def _partition(texts,profile):
    if not isinstance(texts,(list,tuple)) or not texts or any(not isinstance(t,str) for t in texts):fail('not-enr','missing collated pages')
    if len(texts)>MAX_PAGES or any(len(t)>200000 for t in texts) or sum(map(len,texts))>MAX_CHARS:fail('too-many-pages','collated text bounds')
    if any(len(line)>400 for t in texts for line in t.splitlines()):fail('bad-values','overlong collated line')
    if not isinstance(profile,dict) or not isinstance(profile.get('layout'),dict):fail('bad-values','profile layout required')
    l=profile['layout'];style=l.get('tableStyle');parts=l.get('nilParts');routes=l.get('parts')
    if style not in _STYLES or not isinstance(parts,list) or not 1<=len(parts)<=2 or any(p not in ('3.1','3.3') for p in parts) or len(set(parts))!=len(parts) or routes!=['3.2']:fail('bad-values','closed table style, NIL parts and route part required')
    if style!='symbol' and parts!=['3.1']:fail('bad-values','this NIL layout supports only section 3.1')
    if any(not isinstance(profile.get(k),str) or not 1<=len(profile[k])<=128 for k in ('country','publisher')):fail('bad-values','bounded owner required')
    grouped={p:[] for p in parts};indices=[];route_texts=[];nil_indices={p:[] for p in parts}
    for number,text in enumerate(texts,1):
        lines=lines_of(text);heads=[]
        for line in lines[:8]:
            before,sep,tail=line.partition('ENR ')
            m=base.HEAD.fullmatch(('ENR '+tail).partition(' AIP ')[0]) if sep else None
            if m:heads.append(m)
        if len(heads)!=1:fail('not-enr','one printed part/page required')
        part=heads[0][1]
        if part=='3.2':route_texts.append(text);indices.append(number)
        elif part in grouped:grouped[part].append(text);nil_indices[part].append(number)
        else:fail('not-routes','unexpected section')
    if not route_texts or any(not a for a in grouped.values()):fail('not-enr','all declared sections required')
    if len(route_texts)>_ROUTE_PAGES[style]:fail('too-many-pages','inherited route-page limit')
    info=base.identify(route_texts,profile,style,_ROUTE_PAGES[style])
    # Compact/spaced use global sequential route pages; symbol continuation
    # additionally depends on its printed route identity and sequence.
    for a,b,meta in zip(indices,indices[1:],info['amendments'][1:]):
        if b!=a+1 and (style!='symbol' or meta['sequence']>1):fail('not-enr','supplement interrupts route continuation')
    nil={p:_nil(grouped[p],profile,style,p) for p in parts}
    return style,route_texts,indices,nil,nil_indices,info

def identify(texts,profile):
    style,routes,indices,nil,ni,info=_partition(texts,profile)
    records=[{**a,'page':indices[a['page']-1]} for a in info['amendments']];sections=[]
    for part,v in nil.items():
        sections.append({'state':'published-NIL','part':part,'pages':v['pages'],'publishedNil':True,'pageAmendments':[{k:a[k] for k in ('page','date','amdt')} for a in v['amendments']],'latest':v['latest']})
        records.extend({'part':part,'page':ni[part][a['page']-1],'date':a['date'],'amdt':a['amdt']} for a in v['amendments'])
    records.sort(key=lambda a:a['page']);latest=max(records,key=_order)
    out={'part':'3.2','pages':len(texts),'amendments':records,'latest':{k:latest[k] for k in ('date','amdt')},'routeSections':sections}
    if len(dump(out))>MAX_META_CHARS:fail('too-many-objects','metadata output bound')
    return out

def _native(native,indices,page_count):
    if native is None or native==[]:return None
    if not isinstance(native,list) or len(native)>MAX_PAGES:fail('bad-values','invalid native page collection')
    try:size=len(dump(native))
    except (ValueError,TypeError,RecursionError):fail('bad-values','invalid native JSON')
    if size>MAX_NATIVE_CHARS:fail('too-many-objects','native input bound')
    # Protect the inherited finite-number check from oversized JSON integers.
    for page in native:
        if not isinstance(page,dict):fail('bad-values','invalid native page')
        for key in ('width','height'):
            v=page.get(key)
            if type(v) not in (int,float) or not 1<=v<=4000 or not math.isfinite(v):fail('bad-values','invalid native dimensions')
        for group,keys in [('words',('x0','x1','top','bottom')),('rules',('x0','x1','top'))]:
            items=page.get(group,[])
            if not isinstance(items,list) or len(items)>30000:fail('bad-values','native object bound')
            for item in items:
                if not isinstance(item,dict):fail('bad-values','invalid native item')
                for key in keys:
                    v=item.get(key)
                    if type(v) not in (int,float) or not -100000<=v<=100000 or not math.isfinite(v):fail('bad-values','invalid native number')
    valid=_validated(native,[])
    if not valid or any(not 1<=p['page']<=page_count for p in valid):fail('bad-values','native pages do not belong to collated document')
    remap={page:i for i,page in enumerate(indices,1)}
    return [{**p,'page':remap[p['page']]} for p in valid if p['page'] in remap]

def read(texts,profile,*,native=None):
    style,routes,indices,nil,ni,info=_partition(texts,profile)
    got=base.read(routes,profile,style,_ROUTE_PAGES[style],_native(native,indices,len(texts)))
    got['stats'].update(nil_sections=len(nil),nil_pages=sum(v['pages'] for v in nil.values()))
    used=len(dump({'points':[],'segments':[],'extra':got['extra'],'stats':got['stats']}))
    for key in ('points','segments'):
        for i,v in enumerate(got[key]):
            if key=='segments':
                for field in ('page','_endPage'):
                    if v.get(field) is not None:v[field]=_page(v[field],indices)
                e=v.get('directionEvidence')
                if isinstance(e,dict):
                    e=copy.deepcopy(e);v['directionEvidence']=e
                    for field in ('page','endPage'):
                        if field in e:e[field]=_page(e[field],indices)
                    for cell in e.get('columns',[]):cell['page']=_page(cell['page'],indices)
                    for origin in e.get('minimumOrigins',{}).values():origin['page']=_page(origin['page'],indices)
            used+=(segment_size(v) if key=='segments' else len(dump(v)))+bool(i)
            if used>MAX_OUTPUT_CHARS:fail('too-many-objects','reading output bound')
    if used>MAX_OUTPUT_CHARS:fail('too-many-objects','reading output bound')
    return got
