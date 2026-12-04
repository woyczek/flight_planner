"""Pure source cells of ENR 4.4 five-letter points: raw DMS and wrapped notes.

Raw reading infers no datum or role. Referenced WGS84 qualification is explicit.
"""
import json,math,re
from aip.common import Refusal,lines_of
from aip import pdf_tables as fields
from aip.readers.marked_rnav import _AMDT

MAX_PAGES=200
MAX_CHARS=8000000
MAX_ROWS=10000
MAX_NOTE_CHARS=16000
MAX_OUTPUT_CHARS=4000000
MAX_CELL_INPUT_CHARS=4000000
MAX_META_CHARS=200000
_HEAD=re.compile(r'ENR 4\.4 *- *([1-9][0-9]{0,3})$')
_ROW=re.compile(r'^([A-Z]{5}) ([0-9]{2}) ([0-9]{2}) ([0-9]{2}(?:[.][0-9](?: ?[0-9]){0,2})?) ?([NS]) ([0-9]{3}) ([0-9]{2}) ([0-9]{2}(?:[.][0-9](?: ?[0-9]){0,2})?) ?([EW])(?: (.*))?$')
_CANDIDATE=re.compile(r'^(?:[A-Z]{5}(?: |$)|[A-Z0-9]{2,8} [0-9]{2} [0-9]{2}|[0-9]{2} [0-9]{2} [0-9]{2})')
_COLUMNS=('NAME-CODE','DESIGNATORCOORDINATESATSROUTEOROTHERROUTE','REMARKS','INCLUDINGSUPPLEMENTARY','DEFINITIONOFPOSITIONS','1234')

def dump(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def compact(v):return ''.join(v.upper().split())
def fail(reason,text):raise Refusal(reason,text)

def _pages(texts,profile):
    if not isinstance(texts,(list,tuple)) or not texts or any(not isinstance(t,str) for t in texts):fail('not-enr','missing point pages')
    if len(texts)>MAX_PAGES or any(len(t)>200000 for t in texts) or sum(map(len,texts))>MAX_CHARS:fail('too-many-pages','point text bounds')
    if not isinstance(profile,dict) or any(not isinstance(profile.get(k),str) or not 1<=len(profile[k])<=128 for k in ('country','publisher')):fail('bad-values','point profile ownership required')
    parsed=[];records=[];table_datums=set();document_datums=set()
    for number,text in enumerate(texts,1):
        if any(len(line)>400 for line in text.splitlines()):fail('bad-values','overlong point line')
        lines=lines_of(text)
        if len(lines)<6:fail('not-enr','point page incomplete')
        head=_HEAD.fullmatch(lines[-3]);date=fields.DATE.fullmatch(lines[-2]);amendment=_AMDT.fullmatch(lines[-1])
        if not head or int(head[1])!=number:fail('not-enr','point section/page sequence differs')
        if not date or not amendment:fail('no-amendment','point date or amendment absent')
        year=int(date[3]);year+=2000 if year<100 else 0;day=fields.core.date_of(date[1],date[2],year)
        if day is None:fail('no-amendment','invalid point date')
        ownership=lines[:4]
        if not any(r.casefold()=='aip '+profile['country'].casefold() for r in ownership) or not any(r.removeprefix('©').strip().casefold()==profile['publisher'].casefold() for r in ownership):fail('not-enr','point owner differs')
        prefix=0
        for line in lines[:4]:
            if line.casefold()=='aip '+profile['country'].casefold() or line.removeprefix('©').strip().casefold()==profile['publisher'].casefold() or re.fullmatch(r'LUFTFAHRTHANDBUCH [A-ZÀ-ÖØ-Þ -]{1,100}',line):prefix+=1
            else:break
        body=lines[prefix:-3];blocks=[i for i in range(len(body)-5) if tuple(re.sub(r'COORDINATES\((?:WGS84|ED50)\)','COORDINATES',compact(v)) for v in body[i:i+6])==_COLUMNS]
        if len(blocks)!=1:fail('not-enr','missing or ambiguous point column headings')
        at=blocks[0]
        header=compact(body[at+1])
        for datum in ('WGS84','ED50'):
            if 'COORDINATES('+datum+')' in header:table_datums.add(datum)
        if number==1:
            document_datums.update(r.replace('Datum ','') for r in body[:at] if r in ('Datum WGS84','Datum ED50'))
        if number==1:
            if 'ENR4.4NAME-CODEDESIGNATORSFORSIGNIFICANTPOINTS' not in ''.join(map(compact,body[:at])):fail('not-enr','point title absent')
            if any(_CANDIDATE.match(r) for r in body[:at]):fail('bad-values','point data before physical table heading')
            body=body[at+6:]
        else:body=body[:at]+body[at+6:]
        parsed.append(body);records.append({'page':number,'date':day,'amdt':amendment[1]})
    if len(table_datums)>1 or len(document_datums)>1:fail('bad-values','conflicting printed point datum')
    return parsed,records,next(iter(table_datums or document_datums),None)

def identify(texts,profile):
    pages,records,datum=_pages(texts,profile);latest=max(records,key=lambda a:(a['date'],int(a['amdt'])))
    v={'part':'4.4','pages':len(texts),'amendments':records,'latest':{k:latest[k] for k in ('date','amdt')}}
    if len(dump(v))>MAX_META_CHARS:fail('too-many-objects','point metadata bound')
    return v

def _bounds(profile):
    if not isinstance(profile.get('layout'),dict):fail('bad-values','point layout required')
    b=profile['layout'].get('bounds')
    if not isinstance(b,list) or len(b)!=4 or any(type(v) not in (int,float) or not (-90 if k<2 else -180)<=v<=(90 if k<2 else 180) or not math.isfinite(v) for k,v in enumerate(b)) or b[0]>=b[1] or b[2]>=b[3]:fail('bad-values','point coordinate bounds required')
    return b

def _position(m,bounds):
    values=[]
    for d,minutes,seconds,hem,limit in [(m[2],m[3],m[4],m[5],90),(m[6],m[7],m[8],m[9],180)]:
        d,minutes,seconds=int(d),int(minutes),float(seconds.replace(' ',''))
        if d>limit or minutes>=60 or seconds>=60 or d==limit and (minutes or seconds):fail('bad-values','invalid point DMS')
        values.append((d+minutes/60+seconds/3600)*(-1 if hem in 'SW' else 1))
    if not bounds[0]<=values[0]<=bounds[1] or not bounds[2]<=values[1]<=bounds[3]:fail('bad-values','point outside profile bounds')
    return {'id':m[1],'latitudeDms':''.join(m.group(i).replace(' ','') for i in (2,3,4,5)),'longitudeDms':''.join(m.group(i).replace(' ','') for i in (6,7,8,9))}

def read(texts,profile):
    pages,records,datum=_pages(texts,profile);bounds=_bounds(profile);out={'rows':[],'declaredDatum':datum,'stats':{'rows':0,'notes':0}};used=len(dump(out));seen=set()
    for number,body in enumerate(pages,1):
        pending=None;notes=[];note_size=0
        def flush():
            nonlocal pending,notes,note_size,used
            if pending is None:return
            if note_size>MAX_NOTE_CHARS:fail('too-many-objects','point note bound')
            if len(out['rows'])>=MAX_ROWS:fail('too-many-objects','point count bound')
            p={**pending,'notes':'\n'.join(notes),'page':number};stats={**out['stats'],'rows':out['stats']['rows']+1,'notes':out['stats']['notes']+bool(notes)}
            cost=len(dump(p))+bool(out['rows'])+len(dump(stats))-len(dump(out['stats']))
            if used+cost>MAX_OUTPUT_CHARS:fail('too-many-objects','point reading output bound')
            used+=cost;out['rows'].append(p);out['stats']=stats;seen.add(p['id']);pending=None;notes=[];note_size=0
        for line in body:
            m=_ROW.fullmatch(line)
            if m:
                flush()
                if m[1] in seen:fail('bad-values','duplicate or conflicting point identifier')
                pending=_position(m,bounds);tail=m[10] or ''
                if tail:notes=[tail];note_size=len(tail)
            else:
                if _CANDIDATE.match(line) or pending is None:fail('bad-values','unread point row or orphan note')
                note_size+=len(line)+bool(notes)
                if note_size>MAX_NOTE_CHARS:fail('too-many-objects','point note bound')
                notes.append(line)
        flush()
    if not out['rows']:fail('no-points','no point row read')
    return out


_COMPACT_LAT=re.compile(r'^([0-9]{2})([0-9]{2})([0-9]{2}(?:[.][0-9]{1,3})?)([NS])$')
_COMPACT_LON=re.compile(r'^([0-9]{3})([0-9]{2})([0-9]{2}(?:[.][0-9]{1,3})?)([EW])$')

def to_reading(cells,profile,*,datum=None,datum_reference=None):
    """ENR JSON from source cells ONLY after the caller qualifies the datum.

    This is no profile inheritance interface or source verification shortcut.
    The common caller must verify/persist the source reference before publication.
    """
    if datum!='WGS84' or not isinstance(datum_reference,str) or not 1<=len(datum_reference.strip())<=200 or any(ord(c)<32 or ord(c)==127 for c in datum_reference):fail('bad-values','qualified referenced WGS84 context required')
    if not isinstance(profile,dict):fail('bad-values','point profile required')
    bounds=_bounds(profile)
    if not isinstance(cells,dict) or set(cells)!={'rows','declaredDatum','stats'} or cells['declaredDatum'] not in (None,'WGS84','ED50'):fail('bad-values','invalid source-cell shape')
    if cells['declaredDatum'] not in (None,datum):fail('bad-values','printed point datum conflicts with qualified context')
    rows=cells['rows'];stats=cells['stats']
    if not isinstance(rows,list) or not 1<=len(rows)<=MAX_ROWS or not isinstance(stats,dict) or set(stats)!={'rows','notes'} or any(type(v) is not int or not 0<=v<=MAX_ROWS for v in stats.values()) or stats['rows']!=len(rows):fail('bad-values','invalid source-cell counts')
    input_size=len(dump({'rows':[],'declaredDatum':cells['declaredDatum'],'stats':stats}));out={'points':[],'segments':[],'extra':[],'stats':{'points':0,'unjoined':0,'notes':0}};used=len(dump(out));seen=set()
    for row in rows:
        if not isinstance(row,dict) or set(row)!={'id','latitudeDms','longitudeDms','notes','page'}:fail('bad-values','invalid source row')
        ident=row['id'];note=row['notes'];page=row['page']
        if not isinstance(ident,str) or not re.fullmatch(r'[A-Z]{5}',ident) or ident in seen or not isinstance(note,str) or len(note)>MAX_NOTE_CHARS or type(page) is not int or not 1<=page<=MAX_PAGES:fail('bad-values','invalid source-cell values')
        values=[]
        for key,pattern,limit in [('latitudeDms',_COMPACT_LAT,90),('longitudeDms',_COMPACT_LON,180)]:
            value=row[key];m=pattern.fullmatch(value) if isinstance(value,str) else None
            if not m:fail('bad-values','invalid canonical DMS')
            degree,minute,second=int(m[1]),int(m[2]),float(m[3])
            if degree>limit or minute>=60 or second>=60 or degree==limit and (minute or second):fail('bad-values','invalid canonical DMS range')
            values.append((degree+minute/60+second/3600)*(-1 if m[4] in 'SW' else 1))
        if not bounds[0]<=values[0]<=bounds[1] or not bounds[2]<=values[1]<=bounds[3]:fail('bad-values','canonical point outside source bounds')
        input_size+=len(dump(row))+bool(out['points'])
        if input_size>MAX_CELL_INPUT_CHARS:fail('too-many-objects','source-cell input bound')
        point={'id':ident,'lat':values[0],'lon':values[1],'remarks':note,'page':page};new_stats={**out['stats'],'points':out['stats']['points']+1,'notes':out['stats']['notes']+bool(note)}
        cost=len(dump(point))+bool(out['points'])+len(dump(new_stats))-len(dump(out['stats']))
        if used+cost>MAX_OUTPUT_CHARS:fail('too-many-objects','qualified point output bound')
        used+=cost;out['points'].append(point);out['stats']=new_stats;seen.add(ident)
    if out['stats']['notes']!=stats['notes']:fail('bad-values','source note counts differ')
    return out
