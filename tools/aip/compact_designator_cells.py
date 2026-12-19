"""Pure compact ENR 4.4 occurrences, four/five-column headings and raw context."""
import re,unicodedata
from aip.common import Refusal
from aip import pdf_tables as dates
from aip.readers.interleaved_rnav import folded
from aip_fact_budget import Budget
from aip_fact_encoding import encoded

MAX_PAGES=200
MAX_CHARS=8000000
MAX_ROWS=10000
MAX_LINES=30000
MAX_NOTE_CHARS=16000
MAX_OUTPUT_CHARS=8000000
_HEAD=re.compile(r'^(?:AIP .{1,120} )?ENR 4[.]4 *- *([1-9][0-9]{0,3})(?: AIP .{1,120})?$',re.A)
_DATE=re.compile(r'^([0-9]{1,2}) ([A-Z]{3}) ([0-9]{2}|20[0-9]{2})$',re.A)
_AMDT=re.compile(r'^(?:AIRAC )?(?:AIP )?AMDT ([0-9]{1,4})/([0-9]{2}|20[0-9]{2})$',re.A)
_WEF=re.compile(r'^WEF ([0-9]{1,2} [A-Z]{3} (?:20[0-9]{2}|[0-9]{2}))(?: AIP .{1,120})?$',re.A)
_EDITION=re.compile(r'^[0-9]{3}/20[0-9]{2}$',re.A)
_START=re.compile(r'^([A-Z]{5})(?: (\*[A-Z]{2}))?(?: (.{0,400}))?$',re.A)
_LAT=r'[0-9]{6}(?:[.,][0-9]{1,4})?[NS]'
_LON=r'[0-9]{7}(?:[.,][0-9]{1,4})?[EW]'
_PAIR=re.compile(r'^('+_LAT+') ('+_LON+')(?: (.{0,1200}))?$',re.A)
# Closed datum-label grammar; unknown values are never descriptive defaults.
_DATUM=re.compile(r'^(?:(?:GEODETIC )?(?:REFERENCE )?DATUM|HORIZONTAL DATUM|MAP DATUM|GEODETIC)(?: *[,:;=–—-] *| +)(.{0,400})$',re.I|re.A)
_COORD_DECL=re.compile(r'^COORDINATES *(?:[(]([^)]{0,120})[)] *:?| +(.{1,120}))$',re.I|re.A)
_COORD_TEXT=re.compile(_LAT+'|'+_LON,re.A)
_COORD_FRAGMENT=re.compile(r'(?:[0-9][0-9 °′’″\x27\x22.,-]{2,30}[NSWE]\b|[NSWE] *[0-9]{5,7})',re.A)
_HEMISPHERE_DEGREE=re.compile(r'''\b[NSWE] *[0-9]{1,3} *[°′’″\x27\x22]''',re.A)
_DATUM_CODE=re.compile(r'\b(?:ED|NAD|EUROPEAN|WGS|ETRS|ETRF)[ -]*[0-9]{2,4}\b',re.I|re.A)
_QUOTE=re.compile(r'^(?:note|remarks?|example|see +note)(?:[ :]|$)',re.I|re.A)
_METADATA_LABELS={'Remarks','Name','Legend','Note','Coordinates','POINTS'}
_CONDITION_LEADS={'below','above','before','after','until','route','while','under'}
_TEMPLATES=(
 'kodoveoznaceniname-codedesignatorsouradnicecoordinatesatstratneboj inatratatsrouteorotherroutefrarelevantnifrarelevancepoznamky/vyuzitiremarks/usage12345'.replace(' ',''),
 'kodoveoznaceniename-codedesignatorzemepisnesuradnicecoordinatestrateatsaleboinetrateatsrouteorotherroutepoznamkyremarks1234',
 'repcoordrefatsrtefrarelevancermk12345')


def fail(reason,message):raise Refusal(reason,message)

def compact(value):return ''.join(folded(value).split())

def _start(text,following):
    match=_START.fullmatch(text)
    if not match:return None
    if match[2] or match[3] and re.match(r'[0-9]{6}',match[3],re.A):return match
    if not match[3] and following and re.match(r'[0-9]{6}',following[0]['text'],re.A):return match
    return None


def _possible(text):
    value=text.lstrip('•*-–— ').strip();token,_,tail=value.partition(' ')
    if _QUOTE.match(text):return None
    # Whole identifiers with unsupported symbolic DMS are retained as unread,
    # never as a position; damaged names and compact coordinates still refuse.
    if re.match(r'^[A-Z]{5} +[0-9]{1,3} *[°º]',text,re.A) and not _COORD_TEXT.search(text):return 'point'
    if _COORD_TEXT.search(text) or _HEMISPHERE_DEGREE.search(text):return 'damaged'
    # Explicit source-note productions do not become point identities.
    if token.casefold() in _CONDITION_LEADS and not _COORD_FRAGMENT.search(tail):
        if token.casefold() in ('after','until') and (not tail or tail.casefold()=='see below'):return 'point'
        return None
    if token.rstrip(':').casefold() in ('datum','geodetic','reference','note','remark','remarks','see','for','at','enr','aip'):return None
    if re.fullmatch(r'[A-Z]{5}',token,re.A):return 'point' if value==text else 'damaged'
    if _COORD_FRAGMENT.search(value):return 'damaged'
    if re.match(r'[0-9]{5,7}(?:[.,][0-9]{1,8})?[NSWE](?:$|[ )])',value,re.A):return 'damaged'
    return None


def _wrapped_condition(rows,index):
    if rows[index]['text'] not in ('AFTER','UNTIL') or index+1>=len(rows):return False
    operand=rows[index+1]['text']
    # Retain a wrapped prose operand only; no time interpretation or coordinate
    # repair. A bare lead, point, damaged position or uppercase label stays unread.
    return bool(re.match(r'^[a-z][a-z -]{1,39}(?: |$)',operand,re.A)) and not (_COORD_TEXT.search(operand) or _COORD_FRAGMENT.search(operand) or _HEMISPHERE_DEGREE.search(operand))


def _declaration(text):
    match=_DATUM.fullmatch(text);coordinate=_COORD_DECL.fullmatch(text)
    if not match and not coordinate:return None
    value=(match[1] if match else coordinate[1] if coordinate[1] is not None else coordinate[2]).strip()
    if any(re.sub(r'[ -]','',code).upper()!='WGS84' for code in _DATUM_CODE.findall(value)):fail('bad-values','unsupported printed designator datum')
    if re.fullmatch(r'(?:used +is +)?WGS[ -]?84[.]?',value,re.I|re.A):return 'WGS84'
    if coordinate:fail('bad-values','unsupported coordinate datum')
    if not value:return None
    # Descriptive metadata is a distinct, closed production, not a predicate exemption.
    if ':' not in text and re.fullmatch(r'of +(?:a|the) +(?:[A-Za-z]+ +){0,4}(?:coordinate|reference) +table|information|details +are +[A-Za-z0-9 ,.()_-]{1,340}',value,re.A):return None
    fail('bad-values','unsupported or unresolved printed designator datum')


_ENGLISH_FOUR='name-codedesignatorcoordinatesatsrouteorotherrouteremarks1234'
_ENGLISH_LEGEND='Legend for FRA relevance: (E)=Horizontal Entry point, (X)=Horizontal Exit point, (I)=Intermediate point, (A)=Arrival Connecting point, (D)=Departure Connection point'
_SPLIT_AMDT=re.compile(r'^((?:AIRAC )?(?:AIP )?AMDT [0-9]{1,4}/(?:[0-9]{2}|20[0-9]{2})) (.{1,128})$',re.A)


def _imprint(value,publisher):
    """An amendment and its adjacent printed publisher, in either order."""
    found=_SPLIT_AMDT.fullmatch(value)
    if found and folded(found[2])==publisher:return _AMDT.fullmatch(found[1])
    for marker in (' AIRAC AIP AMDT ',' AIP AMDT ',' AIRAC AMDT ',' AMDT '):
        before,separator,after=value.partition(marker)
        if separator and folded(before)==publisher:return _AMDT.fullmatch(marker.strip()+' '+after)
    return None


def _pages(texts,profile):
    if not isinstance(profile,dict) or any(not isinstance(profile.get(k),str) or not 1<=len(profile[k])<=128 or any(unicodedata.category(c) in ('Cc','Cf','Cs') for c in profile[k]) for k in ('country','publisher')):fail('bad-values','bounded designator ownership required')
    if not isinstance(texts,(list,tuple)) or not texts or any(not isinstance(t,str) for t in texts):fail('not-enr','designator texts required')
    if len(texts)>MAX_PAGES or any(len(t)>200000 for t in texts) or sum(map(len,texts))>MAX_CHARS:fail('too-many-pages','designator text bound')
    if any(unicodedata.category(c) in ('Cc','Cf','Cs','Zl','Zp') and c not in '\n\r\t' for t in texts for c in t):fail('bad-values','designator controls')
    layout=profile.get('layout') or {}
    if not isinstance(layout,dict) or layout.get('pageStyle','bilingual') not in ('bilingual','split-four'):fail('bad-values','unknown compact page grammar')
    english=layout.get('pageStyle')=='split-four'
    qualified_header=False
    raw=[t.splitlines() for t in texts]
    if sum(map(len,raw))>MAX_LINES:fail('too-many-objects','designator line bound')
    if any(len(line)>400 or any(unicodedata.category(c) in ('Cc','Cf','Cs') and c!='\t' for c in line) for p in raw for line in p):fail('bad-values','designator raw line bound')
    pages=[];records=[];context=[];datums=set();empty=0
    for number,p in enumerate(raw,1):
        rows=[{'page':number,'line':i,'text':' '.join(line.split())} for i,line in enumerate(p,1) if line.strip()]
        if len(rows)<3:fail('not-enr','designator identity absent')
        owner=folded(' '.join(r['text'] for r in rows[:8]));pub=folded(profile['publisher']);country=folded(profile['country'])
        country_ok=any(folded(r['text']).partition('aip ')[2].split(' / ')[-1]==country for r in rows[:5] if folded(r['text']).startswith(('aip ','wef ')) or _HEAD.fullmatch(r['text']))
        split_owner=[i for i in range(min(5,len(rows)-1)) if rows[i]['text']=='AIP' and folded(rows[i+1]['text'])==country]
        publisher_ok=pub in owner
        if english:
            country_ok=len(split_owner)==1
            publisher_ok=any(folded(r['text'])==pub or _imprint(r['text'],pub) is not None for r in rows[:8])
        if not country_ok or not publisher_ok:fail('not-enr','designator printed owner differs')
        heads=[(i,_HEAD.fullmatch(r['text'])) for i,r in enumerate(rows[:8]) if _HEAD.fullmatch(r['text'])]
        if len(heads)!=1 or int(heads[0][1][1])!=number:fail('not-enr','designator page sequence')
        excluded={heads[0][0]};found_dates=[];amdts=[]
        if english:
            for i in split_owner:excluded.update((i,i+1))
        for i,r in enumerate(rows):
            value=r['text'];dm=_DATE.fullmatch(value);wef=_WEF.fullmatch(value);am=_AMDT.fullmatch(value)
            if english and am is None:am=_imprint(value,pub)
            if wef:dm=_DATE.fullmatch(wef[1])
            if dm:
                year=int(dm[3]);year+=2000 if year<100 else 0;day=dates.core.date_of(dm[1],dm[2],year)
                if not day:fail('no-amendment','designator invalid date')
                found_dates.append(day);excluded.add(i)
            elif am:
                year=int(am[2]);year+=2000 if year<100 else 0;amdts.append((int(am[1]),year));excluded.add(i)
            elif '©' in value:
                tokens=value.replace('©','').split();editions=[(j,t) for j,t in enumerate(tokens) if _EDITION.fullmatch(t)]
                if len(editions)==1:
                    j,edition=editions[0]
                    if folded(' '.join(tokens[:j]+tokens[j+1:]))==pub:
                        a,y=edition.split('/');amdts.append((int(a),int(y)));excluded.add(i)
        if len(found_dates)!=1 or len(amdts)!=1:fail('no-amendment','one designator date and amendment required')
        records.append({'page':number,'date':found_dates[0],'amdt':str(amdts[0][0]).zfill(3)+'/'+str(amdts[0][1])})
        # Match the supplied literal proper name across at most eight lines.
        for start in range(min(8,len(rows))):
            for end in range(start+1,min(8,len(rows))+1):
                value=folded(' '.join(r['text'].removeprefix('©').strip() for r in rows[start:end]))
                if value==pub or end==start+1 and value.startswith(pub+','):excluded.update(range(start,end))
        for i,r in enumerate(rows[:8]):
            if folded(r['text']).startswith('aip ') or _WEF.fullmatch(r['text']):excluded.add(i)
        for i,r in enumerate(rows):
            source=r['text'];value=_declaration(source)
            if re.fullmatch(r'(?:GEODETIC )?(?:REFERENCE )?DATUM *[:,;=–—-]?',source,re.I|re.A) and i+1<len(rows):
                following=rows[i+1]['text']
                structured=i+1 in excluded or following in _METADATA_LABELS or _start(following,rows[i+2:i+3])
                if not structured:
                    value=_declaration('Datum: '+following);excluded.add(i+1)
            if value:
                datums.add(value)
                if not _COORD_DECL.fullmatch(source):excluded.add(i)
        markers=[i for i,r in enumerate(rows) if r['text'] in ('1 2 3 4','1 2 3 4 5')]
        if not markers:
            if number==1:fail('no-points','first designator page needs its table')
            if any(i not in excluded for i in range(len(rows))):fail('not-enr','designator table header absent')
            empty+=1;pages.append([]);context.extend(rows);continue
        if len(markers)!=1:fail('not-enr','designator header ambiguous')
        stop=markers[0];starts=[]
        for start in range(max(0,stop-19),stop):
            title=''.join(compact(r['text']) for r in rows[start:stop+1]);title=title.replace('coordinates(wgs84)','coordinates').replace('coordinates(ed50)','coordinates')
            if title in ((_ENGLISH_FOUR,) if english else _TEMPLATES):starts.append(start)
        if english and not starts and number>1 and qualified_header and rows[stop]['text']=='1 2 3 4':
            if any(i not in excluded for i in range(stop)):fail('not-enr','unknown continuation heading')
            starts=[stop]
        if len(starts)!=1:fail('not-enr','unsupported designator columns')
        qualified_header=True
        start=starts[0];excluded.update(range(start,stop+1))
        header=''.join(compact(r['text']) for r in rows[start:stop+1])
        for datum in ('WGS84','ED50'):
            if 'coordinates('+datum.lower()+')' in header:datums.add(datum)
        if number==1:
            prefix=''.join(compact(r['text']) for r in rows[:start])
            if 'name-codedesignatorsforsignificantpoints' not in prefix:fail('not-enr','designator title absent')
            for i,r in enumerate(rows[:start]):
                if r['text'] in ('Datum WGS84','Datum ED50'):datums.add(r['text'].split()[1]);excluded.add(i)
        if english:
            for i,r in enumerate(rows):
                if r['text'].startswith('Legend for FRA relevance:') and len(rows)-i<=3 and ' '.join(v['text'] for v in rows[i:])==_ENGLISH_LEGEND:
                    excluded.update(range(i,len(rows)))
        remaining=[(i,r) for i,r in enumerate(rows) if i not in excluded]
        first=next((k for k,(_,r) in enumerate(remaining) if _start(r['text'],[v for _,v in remaining[k+1:k+2]]) or _possible(r['text'])),None)
        if first is None:fail('no-points','designator rows absent')
        if first and any(r['line']>=rows[start]['line'] for _,r in remaining[:first]):fail('bad-values','orphan continuation notes before designator rows')
        context.extend([r for i,r in enumerate(rows) if i in excluded]);context.extend(r for _,r in remaining[:first]);pages.append([r for _,r in remaining[first:]])
    if datums and datums!={'WGS84'}:fail('bad-values','designator datum contradiction or unsupported datum')
    context.sort(key=lambda r:(r['page'],r['line']))
    latest=max(records,key=lambda a:(a['date'],int(a['amdt'].split('/')[0])))
    return {'part':'4.4','pages':len(texts),'amendments':records,'latest':{k:latest[k] for k in ('date','amdt')}},pages,context,next(iter(datums),None),empty


def identify(texts,profile):return _pages(texts,profile)[0]


def read(texts,profile):
    meta,pages,context,datum,empty=_pages(texts,profile);out=[];stats={'pages':len(pages),'rows':0,'wrapped_coordinates':0,'foreign_marked':0,'note_lines':0,'context_lines':len(context),'metadata_only_pages':empty,'unread_rows':0}
    for page in pages:
        i=0
        while i<len(page):
            first=page[i];match=_start(first['text'],page[i+1:i+2])
            if not match:
                if _possible(first['text'])!='point':fail('bad-values','orphan or unread designator row')
                stats['unread_rows']+=1
                if stats['rows']+stats['unread_rows']>MAX_ROWS:fail('too-many-objects','designator row bound')
                context.append(first);i+=1;continue
            ident,marker,tail=match.groups();source=[first];coordinate=tail or '';pair=_PAIR.fullmatch(coordinate);i+=1
            while not pair and len(source)<3 and i<len(page) and not _start(page[i]['text'],page[i+1:i+2]):
                source.append(page[i]);coordinate+=' '+page[i]['text'];coordinate=coordinate.strip();i+=1;pair=_PAIR.fullmatch(coordinate)
            if not pair:fail('bad-values','unread designator coordinates')
            coordinate_lines=len(source);notes=[pair[3]] if pair[3] else [];note_size=len(pair[3] or '')
            if note_size>MAX_NOTE_CHARS:fail('too-many-objects','designator note bound')
            while i<len(page) and not _start(page[i]['text'],page[i+1:i+2]):
                if _possible(page[i]['text']) and not _wrapped_condition(page,i):break
                note_size+=len(page[i]['text'])+bool(notes);notes.append(page[i]['text']);source.append(page[i]);i+=1
                if note_size>MAX_NOTE_CHARS:fail('too-many-objects','designator note bound')
            stats['rows']+=1;stats['wrapped_coordinates']+=coordinate_lines>1;stats['foreign_marked']+=bool(marker);stats['note_lines']+=len(notes)
            if stats['rows']+stats['unread_rows']>MAX_ROWS:fail('too-many-objects','designator row bound')
            out.append({'id':ident,'latitude':pair[1],'longitude':pair[2],'marker':marker,'notes':notes,'source':source,'page':first['page']})
    context.sort(key=lambda r:(r['page'],r['line']));stats['context_lines']=len(context)
    try:
        budget=Budget(MAX_OUTPUT_CHARS);return budget.finish(budget.object({'identification':meta,'rows':out,'context':context,'printedDatum':datum,'stats':stats}))
    except ValueError:fail('too-many-objects','designator raw output bound')
