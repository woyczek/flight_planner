"""Pure indexed LFN grids; published applicability is never a route permission."""

DECLARATION = {'contract': 'v1', 'note': 'indexed restricted-route grids (a delivery of the user): no profile names it; a published usage is never a route permission'}
import json,math,re
from aip.common import Refusal,lines_of
from aip import pdf_tables as fields,point_context as context
from aip.reading_json import segment_size
from proc_native_grid import validate

FAMILY='restricted_grid'
MAX_PAGES=200
MAX_ROUTES=128
MAX_POINTS=8192
MAX_LEGS=4096
MAX_NATIVE_CHARS=16000000
MAX_OUTPUT_CHARS=8000000
MAX_TEXT_CHARS=8000000
MAX_USAGE_CHARS=16000
MAX_META_CHARS=200000
_ROUTE=re.compile(r'^[A-Z]{1,2}[0-9]{1,4}[A-Z]?$')
_ID=re.compile(r'^[A-Z][A-Z0-9]{1,6}$')
_POS=re.compile(r'^([0-9]{2}) ([0-9]{2}) ([0-9]{2}(?:[.][0-9]{1,3})?) ([NS]) ([0-9]{3}) ([0-9]{2}) ([0-9]{2}(?:[.][0-9]{1,3})?) ([EW])$')
_TRACK=re.compile(r'^([0-9]{3})°(?: ([0-9]{3})°)?$')
_DIST=re.compile(r'^([0-9]{1,4}(?:[.][0-9]{1,2})?) NM$')
_LEVEL=re.compile(r'^(?:FL[0-9]{2,3}|[0-9]{3,5} ft|SFC|UNL)$')
_PAGE=re.compile(r'^ENR 3[.]3 - ([1-9][0-9]{0,2})$')
_HEADERS=[['Route Designator',None,'Route Remarks (Optional)',None,None,None,None,None,None,None],
['Name of significant points',None,'Significant point geographical coordinates',None,None,None,'',None,None,'Significant Point Remarks'],
['Route Segment Navigation, RCP/RSP specification',None,'Track MAG','Geodesic Dist (COP)','Upper and Lower limits MEA','Lateral limits MOCA','Direction of cruising levels',None,'Navigation accuracy requirement','Remarks Controlling unit, operating channel, and logon address Navigation, RCP/RSP specification(s) limitations {Airspace Classification}'],
[None,None,'↓ — ↑',None,None,None,'F','B',None,None]]

def clean(v):return ' '.join(v.split()) if isinstance(v,str) else v

def fail(reason,text):raise Refusal(reason,text)

def dump(v):
    try:return json.dumps(v,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    except (ValueError,TypeError,OverflowError,RecursionError):fail('bad-values','invalid restricted-grid JSON')

def _meta(texts,profile):
    context.bounds(profile)
    if any(not isinstance(profile.get(k),str) or not 1<=len(profile[k])<=100 for k in ('country','publisher')):fail('bad-values','printed owner required')
    if not isinstance(texts,(list,tuple)) or not texts or any(not isinstance(t,str) for t in texts):fail('not-enr','missing route pages')
    if len(texts)>MAX_PAGES or sum(map(len,texts))>MAX_TEXT_CHARS:fail('too-many-pages','restricted text bound')
    if any(len(line)>400 for text in texts for line in text.splitlines()):fail('bad-values','overlong source line')
    raw=fields.identify(texts,profile,'spaced',MAX_PAGES)
    if raw['part']!='3.3':fail('not-routes','not an other-routes source')
    first=lines_of(texts[0])
    title='1. Low Flight Network (LFN) ATS Routes';index='2. Index of ENR 3.3 Route Tables - Low Flight Network (LFN) ATS Routes'
    if first.count(title)!=1 or first.count(index)!=1 or first.index(title)>=first.index(index):fail('not-routes','missing scoped LFN overview')
    usage=first[first.index(title):first.index(index)]
    if not 2<=len(usage)<=64 or len('\n'.join(usage))>MAX_USAGE_CHARS:fail('too-many-objects','document conditions bound')
    records=[{k:a[k] for k in ('page','date','amdt')} for a in raw['amendments']]
    info={'part':'3.3','pages':len(texts),'amendments':records,'latest':raw['latest']}
    if len(dump(info))>MAX_META_CHARS:fail('too-many-objects','restricted metadata bound')
    overview='\n'.join(first)
    if len(overview)>MAX_USAGE_CHARS:fail('too-many-objects','source overview bound')
    return info,overview

def identify(texts,profile):return _meta(texts,profile)[0]

def _printed_datum(texts):
    lines=lines_of(texts[0]);stop=lines.index('1. Low Flight Network (LFN) ATS Routes');values={line.split()[1] for line in lines[:stop] if line in ('Datum WGS84','Datum ED50')}
    if len(values)>1:fail('bad-values','conflicting printed datum')
    return next(iter(values),None)

def _native(native,texts):
    if len(dump(native))>MAX_NATIVE_CHARS or not isinstance(native,list) or len(native)!=len(texts):fail('bad-values','one bounded native grid per source page required')
    for number,page in enumerate(native,1):
        try:validate(page)
        except (ValueError,TypeError,KeyError,OverflowError):fail('bad-values','invalid native physical grid')
        source=''.join(texts[number-1].split())
        if any(''.join(w['text'].split()) not in source for w in page['context']):fail('bad-values','native context differs from source text')
        for table in page['tables']:
            for row in table['rows']:
                if len(row)==10 and row[0] in ('R','C'):
                    if not all(isinstance(row[c],str) and ''.join(row[c].split()) in source for c in (1,2)):fail('bad-values','native point differs from supplied page text')
                elif len(row)==10 and row[0]=='':
                    if any(isinstance(v,str) and v and ''.join(v.split()) not in source for v in row[2:]):fail('bad-values','native leg differs from supplied page text')
        if page['page']!=number or len(page['tables'])>1:fail('bad-values','native page sequence or table count differs')
    return native

def _position(row,box):
    if row[0] not in ('R','C') or not isinstance(row[1],str) or not _ID.fullmatch(row[1]) or not isinstance(row[2],str):return None
    m=_POS.fullmatch(clean(row[2]))
    if not m:return None
    lat=''.join(m[i] for i in (1,2,3,4));lon=''.join(m[i] for i in (5,6,7,8))
    try:p=context.position(lat,lon,box)
    except Refusal:return None
    return {'id':row[1],'lat':p[0],'lon':p[1],'remarks':clean(row[9]) or ''}

def _limit(s):
    if not _LEVEL.fullmatch(s):return None
    return fields.core.level_ft(s)

def _leg(row):
    t=_TRACK.fullmatch(clean(row[2]) or '');d=_DIST.fullmatch(clean(row[3]) or '')
    if not t or not d or max(int(v) for v in t.groups() if v)>360 or not 0<float(d[1])<=2000:return None
    limits=row[4].splitlines() if isinstance(row[4],str) else []
    upper=_limit(clean(limits[0])) if limits else None;lower=_limit(clean(limits[1])) if len(limits)>1 else None
    if lower is None or upper is None or not math.isfinite(lower) or lower>upper:return None
    mea=None;moca=None
    if len(limits)>3:return None
    if len(limits)==3:
        m=re.fullmatch(r'MEA = ([0-9]{3,5} ft)',clean(limits[2]));mea=_limit(m[1]) if m else None
        if mea is None:return None
    if row[5]:
        m=re.fullmatch(r'MOCA = ([0-9]{3,5} ft)',clean(row[5]));moca=_limit(m[1]) if m else None
        if moca is None:return None
    dirs=[];known=True
    for col,direction,prefix in ((6,'F','Forwards'),(7,'B','Backwards')):
        s=clean(row[col]);allowed=('Odd','Even',prefix+' Odd',prefix+' Even')
        if s in allowed:dirs.append(direction)
        elif s!='':known=False
    return {'trk':int(t[1]),'nm':float(d[1]),'lower':lower,'upper':upper,'mea':mea,'moca':moca,'dir':''.join(dirs) if known and dirs else None}

def _blank(texts,profile,number):
    owner=profile['country'];pub=profile['publisher'];first=lines_of(texts[0]);publishers={v.casefold() for v in first[:8] if v.casefold().startswith(pub.casefold())}
    markers=0
    for line in lines_of(texts[number-1]):
        if line=='THIS PAGE INTENTIONALLY LEFT BLANK':markers+=1;continue
        if line.casefold() in {('AIP '+owner).casefold(),('ENR 3.3 - '+str(number)).casefold(),('ENR 3.3 - '+str(number)+' AIP '+owner).casefold()}:continue
        if fields.DATE.fullmatch(line) or fields.AMDT_SPACE.fullmatch(line):continue
        plain,sep,tail=line.partition('AIRAC AMDT ')
        if line.casefold() in publishers or sep and plain.strip().casefold() in publishers and fields.AMDT_SPACE.fullmatch('AIRAC AMDT '+tail):continue
        fail('not-routes','final source page is not blank')
    if markers!=1:fail('not-routes','one final blank-page declaration required')


def _page_context(page):
    return [{'text':word['text'],'box':list(word['box'])} for word in page['context']]


def _decode(texts,profile,native):
    """Source numbers only: the public read gate supplies datum qualification."""
    info,usage=_meta(texts,profile);pages=_native(native,texts);first=pages[0]['tables']
    if len(first)!=1 or [clean(v) for v in first[0]['rows'][0]]!=['Route Designator','Page']:fail('bad-values','route index required')
    index={};prior=1
    for row in first[0]['rows'][1:]:
        if len(row)!=2 or not isinstance(row[0],str) or not _ROUTE.fullmatch(row[0]) or not isinstance(row[1],str):fail('bad-values','unread route index row')
        m=_PAGE.fullmatch(clean(row[1]));number=int(m[1]) if m else 0
        if row[0] in index or not prior<number<=len(pages):fail('bad-values','route index order differs')
        index[row[0]]=number;prior=number
        if len(index)>MAX_ROUTES:fail('too-many-objects','route count bound')
    if not index or next(iter(index.values()))!=2:fail('bad-values','first route page missing')
    starts={number:route for route,number in index.items()};points={};conflicts=set();segments=[];route=None;route_note='';previous=None;previous_marker=None;previous_page=None;pending=None;unjoined=0;bad=0;seen_routes=set();used=0
    for page in pages[1:]:
        number=page['page'];tables=page['tables']
        if not tables:
            if number!=len(pages) or 'THIS PAGE INTENTIONALLY LEFT BLANK' not in lines_of(texts[number-1]) or pending or number in starts:fail('bad-values','missing route table or nonfinal blank page')
            _blank(texts,profile,number)
            continue
        table=tables[0];rows=table['rows']
        if len(rows)<5 or [[clean(v) for v in row] for row in rows[:4]]!=_HEADERS:fail('not-routes','unsupported physical route headings')
        body=rows[4:]
        page_context=_page_context(page)
        if number in starts:
            if pending:unjoined+=1
            route=starts[number];previous=None;pending=None
            heading=body.pop(0)
            if heading[0]!=route or any(heading[c] is not None for c in (1,3,4,5,6,7,8,9)) or not isinstance(heading[2],str):fail('bad-values','route caption differs from index')
            route_note=heading[2];seen_routes.add(route)
        elif route is None:fail('bad-values','continuation without indexed route')
        for row in body:
            if len(row)!=10:fail('bad-values','route column count differs')
            if row[0] in ('R','C'):
                if any(row[c] is not None for c in (3,4,5,7,8)) or row[6]!='' or not isinstance(row[9],str):fail('bad-values','unexpected physical point cells')
                point=_position(row,context.bounds(profile))
                if point is None:bad+=1
                else:
                    if point['id'] in points and any(points[point['id']][k]!=point[k] for k in ('lat','lon')):conflicts.add(point['id'])
                    stored=points.setdefault(point['id'],dict(point))
                    for note in point['remarks'].split('\n'):
                        if note and note not in stored['remarks'].split('\n'):stored['remarks']='\n'.join(filter(None,[stored['remarks'],note]))
                    if len(stored['remarks'])>MAX_USAGE_CHARS:fail('too-many-objects','point remarks bound')
                    if len(points)>MAX_POINTS:fail('too-many-objects','point count bound')
                if pending:
                    leg,source,origin_page,origin_context=pending
                    if previous is None or point is None or leg is None or not fields.valid_leg(previous,point,leg):unjoined+=1
                    else:
                        if len(segments)>=MAX_LEGS:fail('too-many-objects','leg count bound')
                        item={**leg,'route':route,'a':previous,'b':point,'page':origin_page,'publishedUsage':{'requiresReview':True,'document':usage,'route':route_note,'segmentCells':source,'fromPointRemarks':previous['remarks'],'toPointRemarks':point['remarks'],'legPageContext':origin_context,'startPage':previous_page,'pageContext':page_context,'fromPointMarker':previous_marker,'toPointMarker':row[0],'endPage':number}}
                        used+=segment_size(item)
                        if used>MAX_OUTPUT_CHARS:fail('too-many-objects','restricted output bound')
                        segments.append(item)
                previous=point;previous_marker=row[0];previous_page=number;pending=None
            elif row[0]=='' and row[1] is None:
                if pending:fail('bad-values','two segment cells without a point')
                if any(not isinstance(row[c],str) for c in range(2,10)):fail('bad-values','missing physical segment cell')
                pending=(_leg(row),list(row[2:]),number,page_context)
            else:fail('bad-values','unclassified printed route row')
    if pending:unjoined+=1
    unjoined+=sum(not any(e['route']==r for e in segments) for r in index)
    if seen_routes!=set(index):fail('bad-values','indexed route not read')
    for ident in conflicts:points.pop(ident,None)
    kept=[e for e in segments if e['a']['id'] not in conflicts and e['b']['id'] not in conflicts]
    return {'points':list(points.values()),'segments':kept,'extra':['nm','trk','page','mea','moca','dir','publishedUsage'],'stats':{'unjoined':unjoined+len(segments)-len(kept),'invalid_points':bad,'conflicting_points':len(conflicts),'routes':len(index),'restricted_segments':len(kept),'direction_unknown':sum(e['dir'] is None for e in kept)}}

def read(texts,profile,*,native=None):
    _meta(texts,profile);datum,ref=context.datum(profile,_printed_datum(texts))
    if datum!='WGS84':fail('bad-values','referenced WGS84 datum required for restricted route positions')
    got=_decode(texts,profile,native)
    reference=profile['layout'].get('datumReference') or 'Printed ENR 3.3 datum'
    for e in got['segments']:e['publishedUsage']['coordinateReference']={'datum':datum,'reference':reference}
    used=len(dump({'points':got['points'],'segments':[],'extra':got['extra'],'stats':got['stats']}))
    used+=sum(segment_size(s)+bool(i) for i,s in enumerate(got['segments']))
    if used>MAX_OUTPUT_CHARS:fail('too-many-objects','restricted result output bound')
    return got
