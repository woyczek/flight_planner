"""Pure compact ten-column departure coding with a same-original point appendix.
READS: guarded native PDF grids, original sha256 and optional GEN original bytes.
WRITES: none; returns source facts for proc/<cycle>/<ICAO>.json assembly.
No IO, country dispatch, prior result, base, network or host-clock dependency.
"""
import copy
import hashlib
import re
from datetime import date
from proc_native_grid import validate, flat, text, coordinate, context_lines, geometry_check
from proc_reader_contract import Result, dump

READER = {'name': 'proc_compact_departure_grid', 'version': 1, 'schema': 1}
MAX_PAGES = 8
MAX_TABLES = 64
MAX_ROWS = 4096
MAX_CELLS = 8192
MAX_INPUT = 1000000
MAX_OUTPUT = 8000000
MAX_ROUTES = 128
MAX_LEGS = 256
HEAD = ('SERIALNUMBER','P&T','WAYPOINTNAME','FO','TRACKM°','DISTANCE(NM)','TURNDIRECTION','MCA/MCL','SPEEDLIMIT(KT)','NAVIGATIONSPECIFICATION')
NAME = re.compile(r'([A-Z][A-Z0-9]{1,6}) +([1-9][A-Z])')
ID = re.compile(r'[A-Z][A-Z0-9]{1,6}')
EMPTY = ('', '-', '—', '–')
MONTHS = ('JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC')


def _pages(pages):
    if not isinstance(pages, list) or not 1 <= len(pages) <= MAX_PAGES:
        raise ValueError('compact departure input bound')
    total_rows = total_cells = total_tables = 0
    seen = set()
    for page in pages:
        if not isinstance(page,dict) or not isinstance(page.get('tables'),list): raise ValueError('compact departure page shape')
        if type(page.get('page')) is not int: raise ValueError('compact departure page number')
        if page['page'] in seen:
            raise ValueError('duplicate compact departure page')
        seen.add(page['page']); total_tables += len(page['tables'])
        if total_tables>MAX_TABLES: raise ValueError('compact departure grid bound')
        for table in page['tables']:
            if not isinstance(table,dict) or not isinstance(table.get('rows'),list): raise ValueError('compact departure table shape')
            total_rows += len(table['rows'])
            if total_rows>MAX_ROWS: raise ValueError('compact departure grid bound')
            for row in table['rows']:
                if not isinstance(row,list): raise ValueError('compact departure row shape')
                total_cells += len(row)
                if total_cells>MAX_CELLS: raise ValueError('compact departure grid bound')
        validate(page)
    if len(dump(pages))>MAX_INPUT: raise ValueError('compact departure input bound')
    return sorted(pages, key=lambda p:p['page'])


def _identity(page):
    lines = [v['text'] for v in context_lines(page)]
    joined = ' '.join(lines)
    owners = set(re.findall(r'\b([A-Z]{4}) AD 2[.]24\b', joined))
    runways = set(re.findall(r'\bRNAV SID RWY ((?:0[1-9]|[12][0-9]|3[0-6])[LRC]?)(?![A-Z0-9])', joined))
    publishers = {m[1] for line in lines if (m := re.search(r'© ([A-Za-z][A-Za-z0-9 .&-]{0,79})$', line))}
    dates = set()
    if 'AIRAC AMDT' in joined:
        for day,month,year in re.findall(r'\b([0-9]{2}) (JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC) (20[0-9]{2})\b', joined):
            try: dates.add(date(int(year), MONTHS.index(month)+1, int(day)).isoformat())
            except ValueError: raise ValueError('compact departure source date') from None
    if len(owners) != 1 or len(runways) != 1 or len(publishers) != 1 or len(dates) > 1:
        raise ValueError('compact departure source identity')
    if re.search(r'\b(?:ED50|Pulkovo|Potsdam)\b',joined): raise ValueError('compact departure foreign datum')
    datums = set()
    for line in lines:
        if re.match(r'^Datum\b', line, re.I):
            if line not in ('Datum: WGS84', 'Datum: ED50'): raise ValueError('compact departure datum')
            datums.add(line[7:])
    if len(datums)>1: raise ValueError('compact departure datum conflict')
    return {'icao':next(iter(owners)), 'runway':next(iter(runways)), 'publisher':next(iter(publishers)), 'cycle':next(iter(dates),None), 'datum':next(iter(datums),None)}


def _reference(reference, identity):
    if reference is None: return {'datum':None,'feet':False,'sources':[]}
    if not isinstance(reference,dict) or set(reference)!={'gen','datum'} or any(not isinstance(b,bytes) or not 1<=len(b)<=2000000 for b in reference.values()):
        raise ValueError('compact departure reference bound')
    from aip.paired_cover import Metadata, datum
    from aip.common import Refusal
    from aip.html_tables import text_of
    from proc_html_cells import capture
    try:
        members={k:b.decode('utf-8-sig',errors='strict') for k,b in reference.items()}
        effective=Metadata(members['gen']).values
        if len(effective)!=1: raise ValueError('reference edition')
        issue=date.fromisoformat(effective[0]).isoformat()
        if identity['cycle'] is None or identity['cycle']>issue: raise ValueError('reference predates chart')
        words=' '.join(text_of(members['gen']).split())
        # Whole source words; a publisher name is never a regex or a substring alias.
        words=' '+' '.join(w.strip('.,:;()') for w in words.split())+' '
        if ' '+identity['publisher']+' ' not in words: raise ValueError('reference publisher mismatch')
        raw=capture(reference['gen'])
        if not any(re.search(r'\bGEN 0[.]1\b',h['text']) for h in raw['headings']): raise ValueError('reference not GEN 0.1')
        datum(members,{'layout':{'datum':'WGS84','datumRef':'GEN 2.1'}},issue)
        raw=capture(reference['datum']);feet=False
        for table in raw['tables']:
            for row in table['rows']:
                if len(row)==2 and all(c['rowspan']==c['colspan']==1 for c in row) and tuple(c['text'] for c in row) in (('Altitudes, elevations and heights','Feet (ft)'),('Altitudes, elevations and heights','Feet and Flight Levels')): feet=True
        return {'datum':'WGS84','feet':feet,'sources':[{'sha256':hashlib.sha256(reference[k]).hexdigest(),'role':k,'cycle':issue} for k in ('gen','datum')]}
    except (Refusal, UnicodeError, TypeError, ValueError):
        raise ValueError('compact departure reference unread or mismatched') from None


def _cell(page,ti,ri,ci,sha):
    table=page['tables'][ti]
    return {'sha256':sha,'page':page['page'],'table':ti,'row':ri,'column':ci,'text':table['rows'][ri][ci],'box':copy.deepcopy(table['boxes'][ri][ci])}


def _number(value,lo,hi):
    if not re.fullmatch(r'[0-9]{1,3}(?:[.][0-9]{1,3})?',value) or not lo<=float(value)<=hi: raise ValueError('compact departure numeric cell')
    return float(value)


def _level(value,feet):
    m=re.fullmatch(r'([+-])(FL)?([0-9]{1,5})',value)
    if not m or not m[2] and not feet: raise ValueError('compact departure level unit')
    n=int(m[3])*(100 if m[2] else 1)
    if not 0<n<=100000: raise ValueError('compact departure level')
    return {'type':'min' if m[1]=='+' else 'max','ft':n}


def read(pages, *, sha256, reference=None):
    if not isinstance(sha256,str) or not re.fullmatch(r'[a-f0-9]{64}',sha256): raise ValueError('compact departure source sha256')
    pages=_pages(pages);identities={p['page']:_identity(p) for p in pages}
    owners={(v['icao'],v['publisher']) for v in identities.values()}
    if len(owners)!=1: raise ValueError('compact departure mixed source owners')
    result=Result('SID',MAX_OUTPUT);groups=[];points={};invalid=set();observations=[];unread=[];references={}
    for page in pages:
        ident=identities[page['page']];ref=_reference(reference,ident);references[page['page']]=ref
        if ident['datum'] and ref['datum'] and ident['datum']!=ref['datum']: raise ValueError('compact departure datum conflict')
        for ti,table in enumerate(page['tables']):
            rows=table['rows'];cols=len(rows[0])
            if cols==2 and tuple(map(flat,rows[0]))==('WAYPOINTNAME','COORDINATES'):
                for ri,row in enumerate(rows[1:],1):
                    if row==['','']: continue
                    name=text(row[0]);record={'id':name,'position':None,'source':[_cell(page,ti,ri,c,sha256) for c in range(2)],'cycle':ident['cycle']}
                    try:
                        if not ID.fullmatch(name) or row[1] is None: raise ValueError('point identity')
                        pos=coordinate(row[1]);record['position']=pos
                        key=(page['page'],name)
                        if key in points and points[key]['position']!=pos: invalid.add(key)
                        points.setdefault(key,record)
                    except ValueError:
                        invalid.add((page['page'],name));result.warn('coordinate-unread: '+name)
                    observations.append(record)
            elif cols==10 and tuple(map(flat,rows[0]))==HEAD:
                starts=[]
                for ri,row in enumerate(rows[1:],1):
                    if row[0] is not None and all(v is None for v in row[1:]):
                        m=NAME.fullmatch(text(row[0]));starts.append((ri,m[1]+' '+m[2] if m else None))
                if starts and starts[0][0]>1: unread.append({'page':page['page'],'table':ti,'row':1,'reason':'orphan-rows'})
                if not starts: unread.append({'page':page['page'],'table':ti,'row':1,'reason':'unrecognized-routes'})
                for n,(first,name) in enumerate(starts):
                    end=starts[n+1][0] if n+1<len(starts) else len(rows)
                    if name is None:
                        unread.append({'page':page['page'],'table':ti,'row':first,'reason':'unknown-title'});continue
                    groups.append((page,ti,first+1,end,name,n+1<len(starts) and starts[n+1][1] is None))
                    if len(groups)>MAX_ROUTES: raise ValueError('compact departure route bound')
            else: unread.append({'page':page['page'],'table':ti,'row':0,'reason':'unsupported-grid'})
    result.value['source']={'sha256':sha256,'reader':dict(READER),'pages':[{'page':p['page'],'cycle':identities[p['page']]['cycle']} for p in pages],'coordinateRows':observations,'unreadTables':unread,'references':references};result.sync()
    names=[g[4] for g in groups]
    for page,ti,first,end,name,blocked in groups:
        ident=identities[page['page']];ref=references[page['page']];datum=ident['datum'] or ref['datum'];legs=[];missing={'prose-applicability','true-track'};bad=blocked or names.count(name)>1
        if ident['cycle'] is None: missing.add('source-cycle')
        for ri in range(first,end):
            row=page['tables'][ti]['rows'][ri]
            if all(v=='' for v in row): continue
            if len(legs)>=MAX_LEGS: raise ValueError('compact departure leg bound')
            if any(v is None for v in row): bad=True;break
            serial,term,point,fly,course,distance,turn,level,speed,nav=map(text,row)
            if (not re.fullmatch(r'[0-9]{3,4}',serial) or int(serial)!=10*(len(legs)+1) or term not in ('IF','CF','TF','DF','CA')
                    or not legs and term not in ('IF','CF','CA') or legs and term=='IF'
                    or term=='CA' and point!='-' or term!='CA' and not ID.fullmatch(point)):
                bad=True;break
            leg={'id':None if term=='CA' else point,'leg':term,'lat':None,'lon':None,'alt':None,'kt':None,'crs':None,'true':None,'nm':None,'over':None,'turn':None,'navigationSpecification':None,'gapBefore':term in ('CA','DF'),'sourceCells':[_cell(page,ti,ri,c,sha256) for c in range(10)],'coordinateEvidence':None}
            def field(value,parse,key):
                if value in EMPTY: return
                try: leg[key]=parse(value)
                except ValueError: missing.add('cells');result.warn(name+': unread-'+key+':'+serial)
            field(course,lambda v:_number(v,0,360),'crs');field(distance,lambda v:_number(v,.001,500),'nm');field(level,lambda v:_level(v,ref['feet']),'alt');field(speed,lambda v:_number(v,30,600),'kt')
            if fly in ('Y','N'): leg['over']=fly=='Y'
            elif fly not in EMPTY: missing.add('cells');result.warn(name+': unread-flyover:'+serial)
            if turn in ('L','R'): leg['turn']=turn
            elif turn not in EMPTY: missing.add('cells');result.warn(name+': unread-turn:'+serial)
            if nav in ('RNAV 1','RNP 1'): leg['navigationSpecification']=nav
            else: missing.add('cells');result.warn(name+': unread-navspec:'+serial)
            if term in ('CA','DF'): missing.add('path-geometry')
            if term=='IF' and any(v not in EMPTY for v in (course,distance)): bad=True;break
            if term in ('CF','TF') and any(leg[k] is None for k in ('crs','nm')): missing.add('cells')
            key=(page['page'],point);observation=points.get(key)
            if observation and key not in invalid:
                leg['coordinateEvidence']=copy.deepcopy(observation)
                if datum=='WGS84': leg.update(lat=observation['position']['lat'],lon=observation['position']['lon'])
            if term!='CA' and leg['lat'] is None:
                missing.add('positions');result.warn(name+': position-unread:'+serial)
            if datum!='WGS84': missing.add('coordinate-datum')
            legs.append(leg)
        if bad or not legs:
            result.refuse(name);result.warn(name+': coding-row-unread');continue
        geometry=geometry_check(legs)
        result.append('tables',{'title':name,'name':name,'kind':'SID','icao':ident['icao'],'runways':[ident['runway']],'transition':None,'legs':legs,'status':'doubt','doubt':'geometry' if geometry['failed'] else 'unread','reader':dict(READER),'source':{'sha256':sha256,'page':page['page'],'cycle':ident['cycle']},'partial':{'read':['coded-legs','coordinate-observations'],'unread':sorted(missing)},'chart_data':{'geometry':geometry,'coordinateDatum':datum}})
    if not groups: result.warn('compact-departure-grids-unread')
    return result.finish()
