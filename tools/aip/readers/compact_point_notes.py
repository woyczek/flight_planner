"""Pure ENR 4.4 compact IFR point rows with wrapped route/usage remarks."""

DECLARATION = {'contract': 'v1', 'note': 'compact ENR 4.4 rows with wrapped notes (a delivery of the user): no profile names it'}
import json,re
from aip.common import Refusal,lines_of
from aip import pdf_tables as fields
from aip import point_context as context

FAMILY='compact_point_notes'
MAX_PAGES=200
MAX_CHARS=8000000
MAX_ROWS=10000
MAX_NOTE_CHARS=16000
MAX_OUTPUT_CHARS=4000000
MAX_META_CHARS=200000
_HEAD=re.compile(r'^ENR 4[.]4 - ([1-9][0-9]{0,3})$')
_ROW=re.compile(r'^([A-Z]{5}) ([0-9]{6}(?:[.][0-9]{1,3})?[NS]) ([0-9]{7}(?:[.][0-9]{1,3})?[EW])(?: (.*))?$')
_CANDIDATE=re.compile(r'^(?:[A-Z]{5}(?: |$|[0-9])|[A-Z0-9]{2,8} [0-9]{6}|[0-9]{6}[NS])')
_COLUMNS=('NAMECODE','DESIGNATOR','COORDINATESATSROUTEOROTHER','ROUTE','FRARELEVANCE','E=HORIZONTALENTRY','POINT','X=HORIZONTALEXITPOINT','A=ARRIVALCONNECTING','POINT','D=DEPARTURECONNECTING','POINT','I=INTERMEDIATEPOINT','REMARKS/USAGE')
_TITLE='ENR4.4NAME-CODEDESIGNATORSFORSIGNIFICANTPOINTS'
_IFR='1.IFRSIGNIFICANTPOINTS'
_VFR='2.VFRREPORTINGPOINTSNEARAERODROMES'

def dump(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def compact(s):return ''.join(s.upper().split())
def fail(reason,text):raise Refusal(reason,text)

def _pages(texts,profile):
    context.bounds(profile)
    if not isinstance(texts,(list,tuple)) or not texts or any(not isinstance(t,str) for t in texts):fail('not-enr','missing point pages')
    if len(texts)>MAX_PAGES or any(len(t)>200000 for t in texts) or sum(map(len,texts))>MAX_CHARS:fail('too-many-pages','point text bounds')
    if any(not isinstance(profile.get(k),str) or not 1<=len(profile[k])<=128 for k in ('country','publisher')):fail('bad-values','point owner required')
    records=[];pages=[];declared=set();vfr=False
    for number,text in enumerate(texts,1):
        if any(len(line)>400 for line in text.splitlines()):fail('bad-values','overlong point line')
        lines=lines_of(text)
        if len(lines)<6 or lines[0].casefold()!=('AIP '+profile['country']).casefold() or lines[1].casefold()!=profile['publisher'].casefold():fail('not-enr','printed point ownership differs')
        head=_HEAD.fullmatch(lines[2])
        if not head or int(head[1])!=number:fail('not-enr','point page sequence differs')
        dates=[];amdts=[];body=[]
        for line in lines[-2:]:
            dm=fields.DATE.fullmatch(line);am=fields.AMDT_SLASH.fullmatch(line)
            if dm:
                year=int(dm[3]);year+=2000 if year<100 else 0;day=fields.core.date_of(dm[1],dm[2],year)
                if day is None:fail('no-amendment','invalid point date')
                dates.append(day)
            elif am:amdts.append(am[1].zfill(3)+'/'+str(int(am[2])+2000 if int(am[2])<100 else int(am[2])))
            else:fail('no-amendment','unread point footer')
        if len(dates)!=1 or len(amdts)!=1:fail('no-amendment','one point date and amendment required')
        body=lines[3:-2]
        if any(fields.DATE.fullmatch(line) or fields.AMDT_SLASH.fullmatch(line) for line in body):fail('no-amendment','ambiguous date or amendment inside point table')
        records.append({'page':number,'date':dates[0],'amdt':amdts[0]})
        if number==1:
            if list(map(compact,body[:2]))!=[_TITLE,_IFR]:fail('not-enr','first IFR point title required')
            body=body[2:]
        if body and compact(body[0])==_VFR:
            if number==1 or len(body)<2 or compact(body[1])!='ADREPPSN':fail('not-enr','unsupported VFR subsection heading')
            vfr=True;pages.append(None);continue
        if vfr:fail('not-enr','IFR content after VFR subsection')
        # Datum declarations are metadata only before the table on page one.
        if number==1 and body and body[0] in ('Datum WGS84','Datum ED50'):
            declared.add(body.pop(0).split()[1])
        blocks=[i for i in range(len(body)-len(_COLUMNS)+1) if tuple(map(compact,body[i:i+len(_COLUMNS)]))==_COLUMNS]
        if len(blocks)!=1:fail('not-enr','one complete point header required')
        at=blocks[0]
        if number==1 and at!=0:fail('bad-values','unread text before point table')
        body=body[:at]+body[at+len(_COLUMNS):];pages.append(body)
    return pages,records,next(iter(declared),None)

def identify(texts,profile):
    pages,records,printed=_pages(texts,profile);latest=max(records,key=lambda a:(a['date'],a['amdt']))
    v={'part':'4.4','pages':len(texts),'amendments':records,'latest':{k:latest[k] for k in ('date','amdt')}}
    if len(dump(v))>MAX_META_CHARS:fail('too-many-objects','point metadata bound')
    return v

def read(texts,profile):
    pages,records,printed=_pages(texts,profile);box=context.bounds(profile);datum,ref=context.datum(profile,printed)
    stats={'points':0,'unjoined':0,'notes':0,'unpositioned':0,'unread_vfr_pages':0};out={'points':[],'segments':[],'extra':[],'stats':stats};used=len(dump(out));seen=set();rows=0
    for page,body in enumerate(pages,1):
        if body is None:stats['unread_vfr_pages']+=1;continue
        point=None;notes=[];size=0
        def flush():
            nonlocal point,notes,size,rows,used
            if point is None:return
            if rows>=MAX_ROWS:fail('too-many-objects','point count bound')
            rows+=1
            if point['id'] in seen:fail('bad-values','duplicate point identifier')
            seen.add(point['id'])
            stats['notes']+=bool(notes)
            if datum is None:stats['unpositioned']+=1
            else:
                obj={**point,'remarks':'\n'.join(notes),'page':page};stats['points']+=1;cost=len(dump(obj))+bool(out['points'])
                if used+cost>MAX_OUTPUT_CHARS:fail('too-many-objects','point output bound')
                used+=cost;out['points'].append(obj)
            point=None;notes=[];size=0
        for line in body:
            m=_ROW.fullmatch(line)
            if m:
                flush();lat,lon=context.position(m[2],m[3],box);point={'id':m[1],'lat':lat,'lon':lon}
                if m[4]:notes=[m[4]];size=len(m[4])
            else:
                if point is None or _CANDIDATE.match(line):fail('bad-values','unread point row or orphan note')
                size+=len(line)+bool(notes)
                if size>MAX_NOTE_CHARS:fail('too-many-objects','point note bound')
                notes.append(line)
        flush()
    if not rows:fail('no-points','no IFR point rows read')
    # Account for counter digit growth and pages counted without emitted rows.
    if len(dump(out))>MAX_OUTPUT_CHARS:fail('too-many-objects','point output bound')
    return out
