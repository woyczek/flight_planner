"""Pure subsection NIL and FRA-reference evidence; never a whole-network NIL."""
import re
import unicodedata
from aip.common import Refusal
from aip import pdf_tables as dates
from aip_fact_budget import Budget
from aip_fact_encoding import encoded

MAX_PAGES=32
MAX_PAGE_CHARS=200000
MAX_CHARS=2000000
MAX_LINES=6000
MAX_LINE=400
MAX_CLAUSES=128
MAX_CLAUSE_LINES=128
MAX_REFERENCES=1024
MAX_OUTPUT_CHARS=8000000
_HEAD=re.compile(r'^ENR 3[.]3 *- *([1-9][0-9]{0,2})$',re.A)
_AMDT=re.compile(r'^(?:AIRAC )?AMDT ([1-9][0-9]{0,3})$',re.A)
_CLAUSE=re.compile(r'^2[.]([1-9][0-9]{0,2})[.] (.*)$',re.A)
_REF=re.compile(r'^[1-9][0-9]?(?:[.][0-9]{1,2}){1,3}$',re.A)
_FIRST=('1. OTHER SPECIFICALLY DESIGNATED ROUTES','1. SONSTIGE SPEZIFISCH BEZEICHNETE STRECKEN 1. OTHER SPECIFICALLY DESIGNATED ROUTES')
_SECOND=('2. DESCRIPTION OF FREE ROUTE AIRSPACE (FRA)',)
_PREFIX=('2. BESCHREIBUNG DES LUFTRAUMS MIT FREIER','STRECKENFÜHRUNG (FRA)')
_TITLES=('ENR 3.3 OTHER ROUTES','ENR 3.3 SONSTIGE STRECKEN ENR 3.3 OTHER ROUTES')


def fail(reason,message):raise Refusal(reason,message)


def _pages(texts,profile):
    if not isinstance(profile,dict) or any(not isinstance(profile.get(k),str) or not 1<=len(profile[k])<=128 or any(unicodedata.category(c) in ('Cc','Cf','Cs') for c in profile[k]) for k in ('country','publisher')):fail('bad-values','mixed-section owner values')
    if not isinstance(texts,(list,tuple)) or not texts or any(not isinstance(t,str) for t in texts):fail('not-enr','mixed-section texts required')
    if len(texts)>MAX_PAGES or any(len(t)>MAX_PAGE_CHARS for t in texts) or sum(map(len,texts))>MAX_CHARS:fail('too-many-pages','mixed-section text bound')
    if any(unicodedata.category(c) in ('Cc','Cf','Cs','Zl','Zp') and c not in '\n\r\t' for t in texts for c in t):fail('bad-values','mixed-section controls')
    raw=[t.splitlines() for t in texts]
    if sum(map(len,raw))>MAX_LINES:fail('too-many-objects','mixed-section line count')
    if any(len(line)>MAX_LINE or any(unicodedata.category(c) in ('Cc','Cf','Cs') and c!='\t' for c in line) for p in raw for line in p):fail('bad-values','mixed-section line bound or controls')
    body=[];context=[];amendments=[]
    for number,page in enumerate(raw,1):
        rows=[{'page':number,'line':i,'text':' '.join(line.split())} for i,line in enumerate(page,1) if line.strip()]
        if len(rows)<6:fail('not-enr','mixed-section page missing identity')
        owner=[r['text'].removeprefix('©').strip().casefold() for r in rows[:3]]
        if 'aip '+profile['country'].casefold() not in owner or profile['publisher'].casefold() not in owner:fail('not-enr','mixed-section printed owner differs')
        head=_HEAD.fullmatch(rows[-3]['text']);date=dates.DATE.fullmatch(rows[-2]['text']);amdt=_AMDT.fullmatch(rows[-1]['text'])
        if not head or int(head[1])!=number:fail('not-enr','mixed-section page sequence')
        if not date or not amdt:fail('no-amendment','mixed-section amendment absent')
        year=int(date[3]);year+=2000 if year<100 else 0;iso=dates.core.date_of(date[1],date[2],year)
        if not iso:fail('no-amendment','mixed-section amendment invalid')
        amendments.append({'page':number,'date':iso,'amdt':amdt[1]})
        split=next((i for i,r in enumerate(rows[:-3]) if r['text'] in _TITLES),None)
        if split is None or split>3:fail('not-routes','mixed-section title absent')
        context.extend(rows[:split+1]+rows[-3:]);body.extend(rows[split+1:-3])
    latest=max(amendments,key=lambda a:(a['date'],int(a['amdt'])))
    return {'part':'3.3','pages':len(texts),'amendments':amendments,'latest':{k:latest[k] for k in ('date','amdt')}},body,context


def identify(texts,profile):return _pages(texts,profile)[0]


_LITERAL_UNITS={'nm','km','m','ft','feet','foot','fl','kt','kts','mhz','khz','hz','s','sec','min','hr','utc','hour','hours','minute','minutes','day','days','percent','%','degree','degrees','amsl','aircraft','kg','lb','lbs'}
_MONTH_NAMES={'january','february','march','april','may','june','july','august','september','october','november','december'}|{name.casefold() for name in dates.core.MONTHS}
_DECIMAL=re.compile(r'^[0-9]+[.][0-9]+[.]?$',re.A)
_ROMAN_HEADING=re.compile(r'^[IVXLCDM]+[.): -](?:.*)$',re.A)


def _unit(word):
    value=word.rstrip('.,;')
    return value.casefold() in _LITERAL_UNITS and (value==value.lower() or value==value.upper())


def _literal_quantity(text):
    words=text.split();i=0
    while i<len(words) and words[i].isdigit():i+=1
    if i==0 or i==len(words):return False
    unit=words[i].rstrip('.,;').casefold()
    if unit in _MONTH_NAMES:return i==1 and i+1<len(words) and len(words[i+1])==4 and words[i+1].isdigit()
    return _unit(words[i]) and not (i+1<len(words) and words[i+1].casefold()=='of')


def _unknown_heading(text):
    if _CLAUSE.fullmatch(text):return False
    token,_,rest=text.partition(' ')
    if re.match(r'^(?:section +[0-9]|[(][0-9]+[)])',text,re.I|re.A):return True
    if token in ('CIV','MIL'):return False
    if re.fullmatch(r'[IVXLCDM]{2,}[.):]?',token,re.A):return True
    if re.match(r'^[IVXLCDM]+[.):]',token,re.A):return True
    if re.fullmatch(r'[0-9]+:[0-9]+',token,re.A):return False
    if re.fullmatch(r'[0-9]+-[0-9]+',token,re.A) and rest and _unit(rest.split()[0]):return False
    if re.fullmatch(r'[0-9]+-(?:hour|hours|minute|minutes|day|days)',token,re.A):return False
    if token in ('1.','2.','1)','2)','1.)','2.)') and not rest:return False
    if token.startswith('2.'):
        if token.count('.')!=1 or not _DECIMAL.fullmatch(token):return True
        return not rest or not _unit(rest.split()[0])
    if _DECIMAL.fullmatch(token):return token.startswith('3.') and token.endswith('.') and bool(rest)
    i=0
    while i<len(text) and text[i] in '0123456789':i+=1
    if not i:return False
    return not _literal_quantity(text)


def read(texts,profile):
    meta,body,context=_pages(texts,profile);section=None;parts={1:[],2:[]};clause=None;clauses=[];refs=0;prefix=[]
    for row in body:
        text=row['text']
        if text in _FIRST:
            if section is not None:fail('not-routes','mixed-section first heading repeated or misplaced')
            section=1;parts[1].append(row);continue
        if text in _PREFIX:
            if section!=1 or len(prefix)>=2 or text!=_PREFIX[len(prefix)]:fail('not-routes','mixed-section split heading')
            prefix.append(row);continue
        if text in _SECOND:
            if section!=1 or prefix and [r['text'] for r in prefix]!=list(_PREFIX):fail('not-routes','mixed-section second heading order')
            section=2;parts[2].extend(prefix+[row]);prefix=[];continue
        if prefix:fail('not-routes','mixed-section unfinished heading')
        if section is None:fail('not-routes','mixed-section unscoped content')
        if _unknown_heading(text):fail('not-routes','mixed-section unknown heading')
        parts[section].append(row)
        if section==1:continue
        match=_CLAUSE.fullmatch(text)
        token=text.split()[0]
        if not match and token.startswith('2.') and token.endswith('.') and token!='2.':fail('bad-values','mixed-section malformed clause number')
        if match:
            number=int(match[1])
            if clause is None or number!=clause['number']:
                if clause is not None and number<=clause['number']:fail('bad-values','mixed-section clause order')
                if len(clauses)>=MAX_CLAUSES:fail('too-many-objects','mixed-section clause count')
                clause={'section':'2','number':number,'source':[],'references':[],'unreadReferences':[],'requiresReview':True};clauses.append(clause)
        if clause is None:fail('not-routes','mixed-section unnumbered requirement')
        if len(clause['source'])>=MAX_CLAUSE_LINES:fail('too-many-objects','mixed-section clause lines')
        clause['source'].append(row)
        tokens=text.split()
        for i,token in enumerate(tokens):
            if token!='ENR':continue
            target=tokens[i+1].rstrip('.,;') if i+1<len(tokens) else None
            refs+=1
            if refs>MAX_REFERENCES:fail('too-many-objects','mixed-section reference count')
            if target and _REF.fullmatch(target):
                clause['references'].append({'part':target,'page':row['page'],'line':row['line'],'token':i+1})
            else:clause['unreadReferences'].append({'page':row['page'],'line':row['line'],'token':i+1,'value':target,'reason':'reference-syntax'})
    if prefix or section!=2 or not clauses:fail('not-routes','mixed-section scope incomplete')
    nil=len(parts[1])==2 and parts[1][1]['text']=='NIL'
    sections=[{'part':'3.3','scope':'subsection','number':'1','publishedNil':nil,'state':'published-NIL' if nil else 'unread','source':parts[1],'requiresReview':True},
              {'part':'3.3','scope':'subsection','number':'2','publishedNil':False,'state':'reference-prose','source':parts[2],'requiresReview':True}]
    stats={'pages':len(texts),'sections':2,'clauses':len(clauses),'references':sum(len(c['references']) for c in clauses),'unread_references':sum(len(c['unreadReferences']) for c in clauses),'unread_sections':int(not nil),'source_lines':len(body)+len(context)}
    try:
        budget=Budget(MAX_OUTPUT_CHARS)
        result=budget.object({'identification':meta,'sections':sections,'clauses':clauses,'context':context,'stats':stats})
        return budget.finish(result)
    except ValueError:fail('too-many-objects','mixed-section output bound')
