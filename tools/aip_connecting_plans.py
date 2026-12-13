"""Pure supplemental ENR connecting-plan facts, outside the canonical leg lane.

No coordinates, printed NM, permissions or inferred table-column/rowspan roles.
All text not read as a plan stays in bounded source context or unread records.
"""
import re
import unicodedata
from aip.common import Refusal
from aip import pdf_tables as dates
from aip_fact_budget import Budget
from aip_fact_encoding import encoded
import aip_connecting_path as path

MAX_PAGES=200
MAX_PAGE_CHARS=200000
MAX_CHARS=8000000
MAX_LINE=400
MAX_LINES=24000
MAX_TABLES=1024
MAX_TABLES_PER_PAGE=8
MAX_PLANS=4096
MAX_UNREAD=4096
MAX_CONTEXT=10000
MAX_OUTPUT_CHARS=8000000
MAX_FACT_CHARS=8000000
MAX_META_CHARS=500000
_CANDIDATE=re.compile(r'^[A-Z0-9]{2,12}(?:[ (\-\uFFFD]|$)',re.A)
_SCOPE=re.compile(r'^[A-Z]{4} (?:SID|Departure|Arrival|STAR|Initial|FRA)(?: |$)',re.A)
_HEAD=re.compile(r'^ENR 3[.]3 - ([1-9][0-9]{0,3})$',re.A)
_HEADER_FORMS=(
    ('departure',re.compile(r'^([A-Z]{4})(?:SIDFinalWaypoint|DepartureRouteFinalWaypoint)\1FRADepartureConnectingPointFlightPlan$',re.A)),
    ('arrival',re.compile(r'^([A-Z]{4})ArrivalConnectingPoint\1(?:STARInitialWaypoint|InitialArrivalWaypoint)FlightPlan$',re.A)),
    ('arrival-direct',re.compile(r'^([A-Z]{4})ArrivalConnectingPointFlightPlan$',re.A)))
REVIEW_NEEDS=('column-roles','merged-condition-scope','context-applicability','geographic-qualification','operational-availability')
UNREAD_REASONS=('plan-bound','plan-syntax','row-labels','row-conditions','plan-missing','unsupported-glyph')


_ASCII_PAGE_CONTROL=re.compile(r'[^\x09\x0a\x0d\x20-\x7e]',re.A)
_ASCII_LINE_CONTROL=re.compile(r'[^\x09\x20-\x7e]',re.A)

def _controls(value,line=False):
    # The common ASCII source pages need no per-character Unicode categories.
    if value.isascii():return bool((_ASCII_LINE_CONTROL if line else _ASCII_PAGE_CONTROL).search(value))
    return any((ord(c)<32 and c!='\t' or ord(c)==127 or unicodedata.category(c) in ('Cf','Cs')) if line else (unicodedata.category(c) in ('Cc','Cf','Cs','Zl','Zp') and c not in '\n\r\t') for c in value)


def fail(reason,message):raise Refusal(reason,message)


def _pages(texts,profile):
    if not isinstance(profile,dict) or any(not isinstance(profile.get(k),str) or not 1<=len(profile[k])<=128 or any(unicodedata.category(c) in ('Cc','Cf','Cs') for c in profile[k]) for k in ('country','publisher')):
        fail('bad-values','bounded printed owner required')
    if not isinstance(texts,(list,tuple)) or not texts or any(not isinstance(t,str) for t in texts):fail('not-enr','missing connecting-plan pages')
    if len(texts)>MAX_PAGES or any(len(t)>MAX_PAGE_CHARS for t in texts) or sum(map(len,texts))>MAX_CHARS:fail('too-many-pages','connecting-plan text bound')
    if any(_controls(t) for t in texts):fail('bad-values','connecting-plan control character')
    raw_pages=[t.splitlines() for t in texts]
    if sum(map(len,raw_pages))>MAX_LINES:fail('too-many-objects','connecting-plan line bound')
    if any(len(line)>MAX_LINE or _controls(line,line=True) for page in raw_pages for line in page):fail('bad-values','connecting-plan line value bound')
    pages=[];amendments=[]
    for page,raw in enumerate(raw_pages,1):
        lines=[(i,' '.join(line.split())) for i,line in enumerate(raw,1) if line.strip()]
        if len(lines)<6 or lines[0][1].casefold()!=('AIP '+profile['country']).casefold() or lines[1][1].casefold()!=profile['publisher'].casefold():fail('not-enr','printed connecting-plan owner differs')
        head=_HEAD.fullmatch(lines[2][1])
        if not head or int(head[1])!=page:fail('not-enr','connecting-plan page sequence differs')
        excluded={i for i,_ in lines[:3]};found_dates=[];found_amendments=[]
        for i,line in lines[3:]:
            dm=dates.DATE.fullmatch(line);am=dates.AMDT_SLASH.fullmatch(line)
            if dm:
                year=int(dm[3]);year=year+2000 if year<100 else year
                iso=dates.core.date_of(dm[1],dm[2],year)
                if iso is None:fail('no-amendment','invalid connecting-plan date')
                found_dates.append(iso);excluded.add(i)
            elif am:
                year=int(am[2]);year=year+2000 if year<100 else year
                found_amendments.append(am[1].zfill(3)+'/'+str(year));excluded.add(i)
        if len(found_dates)!=1 or len(found_amendments)!=1:fail('no-amendment','one connecting-plan date and amendment required')
        body=[(i,line) for i,line in lines if i not in excluded]
        if page==1:
            title=[line.replace(' ','').upper() for _,line in body[:2]]
            if title!=['ENR3.3OTHERROUTES','ENR3.3.1FRACONNECTINGROUTES']:fail('not-routes','connecting-plan section heading required')
        amendments.append({'page':page,'date':found_dates[0],'amdt':found_amendments[0]});pages.append(body)
    latest=max(amendments,key=lambda a:(a['date'],int(a['amdt'].split('/')[0])))
    meta={'part':'3.3','pages':len(pages),'amendments':amendments,'latest':{k:latest[k] for k in ('date','amdt')}}
    if len(encoded(meta))>MAX_META_CHARS:fail('too-many-objects','connecting-plan identification bound')
    return meta,pages


def identify(texts,profile):return _pages(texts,profile)[0]


_PROSE_WORDS={'is','are','was','were','be','may','must','shall','should','can','cannot','will','would','uses','use','used','require','requires','required','described','mentioned','provide','provides','apply','applies','refer','refers'}
_PROSE_START={'note','remark','remarks','this','that','these','those','when','where','with','from','each','also','only','model','some','see','use','read'}
_SCOPE_WORDS={'sid','star','departure','arrival','initial','final','connecting','fra','other','dep','arr','fpl'}


def _prose(source):
    tokens=re.findall(r"[A-Za-z]+",source);words=[t.casefold() for t in tokens]
    return bool(words) and (words[0] in _PROSE_START or bool(set(words)&_PROSE_WORDS))


def _heading_like(source):
    source=source.lstrip('•*-–— ').strip()
    if not source or _prose(source) or _LIST.match(source) or _plan_like(source):return False
    tokens=source.split();first=tokens[0].strip('.,:;()').casefold()
    airport=bool(re.fullmatch(r'[a-z]{4}(?:/[a-z]{4})?',first,re.A))
    return airport or first in _SCOPE_WORDS


def _headers(lines):
    found=[]
    for end,(_,line) in enumerate(lines):
        if not line.endswith('Flight Plan'):continue
        options=[]
        for start in range(max(0,end-7),end+1):
            compact=''.join(v.replace(' ','') for _,v in lines[start:end+1])
            for shape,pattern in _HEADER_FORMS:
                m=pattern.fullmatch(compact)
                if m:options.append((start,end,shape,m[1]))
        if len(options)>1:fail('bad-values','ambiguous connecting-plan heading')
        if options:
            if found and options[0][0]<=found[-1][1]:fail('bad-values','overlapping connecting-plan headings')
            found.append(options[0])
            if len(found)>MAX_TABLES_PER_PAGE:fail('too-many-objects','connecting-plan page table bound')
    if not found:fail('not-routes','connecting-plan table heading unread')
    covered={i for start,end,_,_ in found for i in range(start,end+1)}
    depth=0
    for i,(_,line) in enumerate(lines):
        if i in covered:
            if depth:fail('bad-values','unclosed connecting-plan context note')
            continue
        balanced,_=_note_line(line,depth);after=_balance(balanced,depth)
        context=depth or line.startswith('(') or after and not _plan_like(line)
        if not context and _heading_like(line):fail('not-routes','unsupported connecting-plan scope heading')
        depth=after
    return found


def _clauses(source):
    plain=[];clauses=[];current=None
    for c in source:
        if c=='(':
            if current is not None:raise ValueError('row-conditions')
            current=[];plain.append(' ')
        elif c==')':
            if current is None:raise ValueError('row-conditions')
            wording=''.join(current).strip()
            if not wording or len(wording)>128 or len(clauses)>=8:raise ValueError('row-conditions')
            clauses.append(wording);current=None
        elif current is None:plain.append(c)
        else:current.append(c)
    if current is not None:raise ValueError('row-conditions')
    return ' '.join(''.join(plain).split()),clauses


def _row(source,shape):
    if '\ufffd' in source:raise ValueError('unsupported-glyph')
    clean,clauses=_clauses(source);words=clean.split();start=None
    candidates=[]
    for i,word in enumerate(words):
        if word=='DCT':candidates.append(i)
        if '-' in word:candidates.append(i-1 if word.startswith('-') else i)
    if candidates:start=min(candidates)
    if start is None:
        if len(words)==3 and len(set(words))==1 and path.point(words[0]):start=2
        else:raise ValueError('plan-missing')
    if start<0 or start==0 and not re.search(r'(?:^|[ -])DCT(?:[ -]|$)',clean,re.A):raise ValueError('row-labels')
    labels=words[:start]
    if len(labels)>(1 if shape=='arrival-direct' else 2) or not all(path.point(v) for v in labels):raise ValueError('row-labels')
    expression=' '.join(words[start:]);parsed=path.read(expression)
    return {'printedLabels':labels,'expression':expression,'path':parsed,'rowClauses':clauses}


_LIST=re.compile(r'^(?:[-*•–—] *)?(?:[A-Za-zΑ-ω]|[0-9]{1,6}|[ivxlcdmIVXLCDM]{1,8}|[A-Za-z][0-9]{1,3})[.]?[)](?: |$)',re.A)


def _note_line(source,initial):
    if initial and re.fullmatch(r'[0-9]{4}[)][.;,:]?',source,re.A):return source,False
    match=_LIST.match(source)
    return (source[match.end():],True) if match else (source,False)


def _plan_like(source):
    prefix=source.split('(',1)[0].strip()
    try:_row(prefix,'departure');return True
    except ValueError:pass
    # Malformed plans remain facts to account for even when their tail is prose.
    # This is a candidate guard only: it never validates or installs a route.
    if re.match(r'^[A-Z]{2,5}(?: +[A-Z]{2,5}){0,2} +(?:DCT|[A-Z]{1,2}[0-9]{1,4})(?: |$)',prefix,re.A):return True
    return '(' in source and bool(re.fullmatch(r'[A-Z]{2,5}(?: +[A-Z]{2,5})?',prefix,re.A)) and all(w not in ('ATC','FRA','IFR','VFR','ICAO','FPL') for w in prefix.split())


def _balance(source,initial):
    depth=initial
    for index,c in enumerate(source):
        if c=='(':depth+=1
        elif c==')':
            if not depth:fail('bad-values','unmatched connecting-plan parenthesis')
            depth-=1
    return depth


def read(texts,profile):
    _,pages=_pages(texts,profile)
    budget=Budget(MAX_FACT_CHARS);tables=[];plans=[];unread=[];context=[]
    counts={'pages':len(pages),'tables':0,'plans':0,'unread_rows':0,'context_lines':0,'conditional_rows':0,'unknown_glyph_rows':0,'single_point_plans':0,'path_items':0}
    try:
        for page,lines in enumerate(pages,1):
            headers=_headers(lines);starts={start:(end,shape,icao) for start,end,shape,icao in headers};hidden={j for start,end,_,_ in headers for j in range(start,end+1)};table=None;shape=None;note_depth=0
            for i,(line,source) in enumerate(lines):
                if i in starts:
                    if note_depth:fail('bad-values','unclosed connecting-plan context note')
                    end,shape,icao=starts[i];counts['tables']+=1
                    if counts['tables']>MAX_TABLES:fail('too-many-objects','connecting-plan table count bound')
                    table=counts['tables'];note_depth=0
                    tables.append(budget.object({'id':table,'icao':icao,'traffic':'departure' if shape=='departure' else 'arrival','layout':shape,'page':page,'lineStart':line,'lineEnd':lines[end][0],'headerSource':[v for _,v in lines[i:end+1]],'reviewNeeds':list(REVIEW_NEEDS),'requiresReview':True}))
                counts['unknown_glyph_rows']+='\ufffd' in source
                if i in hidden:continue
                common={'table':table,'page':page,'line':line,'source':source}
                candidate=table is not None and (bool(_CANDIDATE.match(source)) or source.startswith('DCT '))
                if _prose(source) and not _plan_like(source):candidate=False
                balanced,list_item=_note_line(source,note_depth)
                depth=_balance(balanced,note_depth)
                if note_depth and _plan_like(source) and not list_item:fail('bad-values','plan-shaped row inside unresolved note')
                if depth and not note_depth and not source.startswith('(') and _plan_like(source):fail('bad-values','unclosed inline connecting-plan condition')
                if source.startswith('(') or note_depth or depth or list_item:
                    note_depth=depth;candidate=False
                if not candidate:
                    counts['context_lines']+=1
                    if counts['context_lines']>MAX_CONTEXT:fail('too-many-objects','connecting-plan context bound')
                    context.append(budget.object(common));continue
                try:value=_row(source,shape)
                except ValueError as error:
                    reason=str(error)
                    if reason not in UNREAD_REASONS:raise
                    counts['unread_rows']+=1
                    if counts['unread_rows']>MAX_UNREAD:fail('too-many-objects','connecting-plan unread count bound')
                    unread.append(budget.object({**common,'reason':reason}));continue
                counts['plans']+=1;counts['path_items']+=len(value['path']['items']);counts['conditional_rows']+=bool(value['rowClauses']);counts['single_point_plans']+=len(value['path']['items'])==1
                if counts['plans']>MAX_PLANS:fail('too-many-objects','connecting-plan count bound')
                plans.append(budget.object({**common,**value,'requiresReview':True}))
            if note_depth:fail('bad-values','unclosed connecting-plan context note')
        result=budget.finish(budget.object({'tables':budget.array(tables),'plans':budget.array(plans),'unread':budget.array(unread),'context':budget.array(context),'stats':counts}))
    except Refusal:raise
    except ValueError:fail('too-many-objects','connecting-plan finite JSON budget')
    if len(encoded(result))>MAX_OUTPUT_CHARS:fail('too-many-objects','connecting-plan output bound')
    return result
