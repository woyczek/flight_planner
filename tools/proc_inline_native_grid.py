"""Pure merged eleven-column inline-position SID/STAR coding.
READS: supplied guarded native page grids, original sha256, source declaration and optional GEN bytes.
WRITES: none; returns source facts for proc/<cycle>/<ICAO>.json assembly.
Shared public grid/budget/value kernels; no country, host or filename dispatch, IO or base.
"""
import copy,hashlib,re
from datetime import date
from proc_native_grid import lattice,flat,text,coordinate,context_lines,geometry_check
from proc_reader_contract import Result
from proc_tabular_coding_grid import pages_of,cell,numeric,MAX_OUTPUT,MAX_LEGS,READER as KERNEL

READER={'name':'proc_inline_native_grid','version':1,'schema':1}
MAX_ROUTES=128
TOP=('PATHTERMINATOR','WAYPOINT',None,None,'COURSE/TRACK0M(0T)','DIST(NM)','TURNDIRECTION','CONSTRAINTS',None,'NAVIGATIONSPECIFICATION','REMARKS')
SUB=(None,'IDENTIFIER','FLYOVER','COORDINATES',None,None,None,'ALTITUDE(FT)','SPEED(KTIAS)',None,None)
NAME=re.compile(r'([A-Z]{2,6})([0-9][A-Z]) \([A-Z0-9 ,/-]{1,120}\)')
ID=re.compile(r'[A-Z][A-Z0-9]{1,6}')
MONTHS=('JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC')
EMPTY=('', '-', '—', '–')


def identity(page,profile):
 lines=context_lines(page);top=' '.join(v['text']for v in lines if v['box'][1]<120);alltext=' '.join(v['text']for v in lines)
 if re.search(r'\b(?:ED50|Pulkovo|Potsdam)\b',alltext,re.I)or any(m[1]is None for m in re.finditer(r'\bDatum\b[ :=]*(WGS[ -]*84)?',alltext,re.I)):raise ValueError('inline chart datum unread or contradictory')
 owners=re.findall(r'AD 2 ([A-Z]{4}) [0-9]{1,2}-[0-9]{1,2}-[0-9]{1,3} AIP ([A-Z ]{1,80}?)(?= STANDARD|$)',top)
 # The two source header blocks may appear on separate horizontal lines.
 if not owners:
  codes=re.findall(r'AD 2 ([A-Z]{4}) [0-9]{1,2}-[0-9]{1,2}-[0-9]{1,3}',top);labels=[v['text'].partition('AIP ')[2]for v in lines if v['box'][1]<60 and 'AIP 'in v['text']]
  owners=list(zip(codes,labels))if len(codes)==len(labels)==1 else[]
 kinds=set(re.findall(r'INSTRUMENT *\((SID|STAR)\)',top));dates=set()
 for d,m,y in re.findall(r'\b([0-9]{2}) (JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC) (20[0-9]{2})\b',alltext):
  try:dates.add(date(int(y),MONTHS.index(m)+1,int(d)).isoformat())
  except ValueError:raise ValueError('inline chart date')from None
 if len(owners)!=1 or owners[0][1].strip()!=profile['chartCountry']or len(kinds)!=1 or len(dates)!=1:raise ValueError('inline chart identity')
 icao=owners[0][0];title_codes=set(re.findall(r'\(([A-Z]{4})\)',re.sub(r'INSTRUMENT *\((?:SID|STAR)\)','',top)));runways=sorted(set(re.findall(r'\bRWY ('+r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?)'+r'(?![A-Z0-9])',top)))
 if title_codes!={icao}or not runways:raise ValueError('inline chart AD/runway')
 return {'icao':icao,'kind':next(iter(kinds)),'runways':runways,'cycle':next(iter(dates))}


def reference_of(reference,profile,identities):
 if reference is None:return None
 if not isinstance(reference,dict)or set(reference)!={'gen','datum'}or any(not isinstance(v,bytes)or not 1<=len(v)<=2000000 for v in reference.values()):raise ValueError('inline GEN reference bound')
 from aip.paired_cover import Metadata,datum
 from aip.common import Refusal
 from aip.html_tables import text_of
 try:
  m={k:v.decode('utf-8-sig',errors='strict')for k,v in reference.items()};h=Metadata(m['gen']);issue=date.fromisoformat(h.values[0]).isoformat()if len(h.values)==1 else None
  if not issue or any(v['cycle']>issue for v in identities.values())or any(profile[k].casefold()not in ' '.join(text_of(m['gen']).split()).casefold()for k in ('country','publisher')):raise ValueError('reference identity')
  datum(m,profile,issue)
 except(Refusal,UnicodeError,TypeError,ValueError):raise ValueError('inline GEN reference unread or mismatched')from None
 return {'datum':'WGS84','sources':[{'role':k,'sha256':hashlib.sha256(v).hexdigest(),'cycle':Metadata(m[k]).values[0]}for k,v in sorted(reference.items())]}


def level(v):
 m=re.fullmatch(r'([+@-])(FL)?([0-9]{2,5})(FT)?',v)
 if not m or m[2]and m[4]:raise ValueError('inline altitude')
 n=int(m[3])*(100 if m[2]else 1)
 if not 0<n<=100000:raise ValueError('inline altitude bound')
 return {'type':{'+':'min','-':'max','@':'at'}[m[1]],'ft':n}


def read(pages,*,sha256,profile,reference=None):
 if not isinstance(sha256,str)or not re.fullmatch(r'[a-f0-9]{64}',sha256):raise ValueError('inline original sha256')
 if not isinstance(profile,dict)or any(not isinstance(profile.get(k),str)or not 1<=len(profile[k])<=120 for k in ('country','publisher','chartCountry')):raise ValueError('inline declaration')
 pages=pages_of(pages);groups=[];identities={};unread=[]
 for p in pages:
  for ti,t in enumerate(p['tables']):
   rows=t['rows']
   if len(rows[0])!=11 or rows[0]!=['Procedure Coding Table']+[None]*10:
    unread.append({'page':p['page'],'table':ti,'rows':copy.deepcopy(rows),'reason':'other-grid'});continue
   if len(rows)<4 or tuple(flat(x)if x is not None else None for x in rows[1])!=TOP or tuple(flat(x)if x is not None else None for x in rows[2])!=SUB:raise ValueError('inline physical header')
   owners=lattice(t);identities[p['page']]=identity(p,profile);starts=[]
   for ri,row in enumerate(rows[3:],3):
    if row[0]is not None and all(x is None for x in row[1:]):
     match=NAME.fullmatch(text(row[0]));starts.append((ri,match[1]+' '+match[2]if match else None))
   if not starts or starts[0][0]!=3:raise ValueError('inline orphan coding rows')
   for i,(start,name)in enumerate(starts):
    end=starts[i+1][0]if i+1<len(starts)else len(rows)
    if name is None:unread.append({'page':p['page'],'table':ti,'row':start,'rows':copy.deepcopy(rows[start:end]),'reason':'unknown-title'});continue
    groups.append((p,ti,start+1,end,name,owners,i+1<len(starts)and starts[i+1][1]is None))
    if len(groups)>MAX_ROUTES:raise ValueError('inline route bound')
 kinds={v['kind']for v in identities.values()};codes={v['icao']for v in identities.values()}
 if len(kinds)!=1 or len(codes)!=1:raise ValueError('inline kind/owner')
 refs=reference_of(reference,profile,identities);result=Result(next(iter(kinds)),MAX_OUTPUT);result.value['source']={'sha256':sha256,'reader':dict(READER),'kernel':dict(KERNEL),'pages':[{'page':n,**v}for n,v in sorted(identities.items())],'references':refs,'unreadTables':unread};result.sync()
 if result.used>MAX_OUTPUT:raise ValueError('inline output bound')
 names=[v[4]for v in groups];positions={};invalid=set()
 for p,ti,first,end,name,owners,blocked in groups:
  legs=[];bad=blocked or names.count(name)>1;missing={'operational-applicability','initial-path','route-runway-applicability'}
  for ri in range(first,end):
   if len(legs)>=MAX_LEGS:raise ValueError('inline leg bound')
   coordinates=[owners[ri][c]for c in range(11)]
   if any(rc!=(ri,c)for c,rc in enumerate(coordinates[:9]))or any(not first<=rc[0]<end for rc in coordinates[9:]):bad=True;break
   values=[text(p['tables'][ti]['rows'][rr][cc])for rr,cc in coordinates];term,point,fly,coord,course,distance,turn,alt,speed,nav,remark=values
   if term not in ('IF','CF','TF','DF')or not ID.fullmatch(point)or not legs and term not in ('IF','CF')or legs and term=='IF':bad=True;break
   leg={'id':point,'leg':term,'lat':None,'lon':None,'alt':None,'kt':None,'crs':None,'true':None,'nm':None,'over':None,'turn':None,'navigationSpecification':None,'remarks':remark,'gapBefore':term=='DF','sourceCells':[cell(p,ti,rr,cc,sha256)for rr,cc in coordinates],'coordinateEvidence':None}
   def field(value,parse,assign,label):
    if value in EMPTY:return
    try:assign(parse(value))
    except ValueError:missing.add('cells');result.warn(name+': '+point+' unread-'+label+': '+value)
   try:
    pos=coordinate(coord);leg['coordinateEvidence']=pos
    if point in positions and positions[point]!=pos:invalid.add(point)
    positions.setdefault(point,pos)
    if refs:leg.update(lat=pos['lat'],lon=pos['lon'])
   except ValueError:invalid.add(point);missing.add('positions');result.warn(name+': '+point+' coordinate-unread')
   def course_value(v):
    m=re.fullmatch(r'([0-9]{3}(?:[.][0-9]{1,3})?) *\(([0-9]{3}(?:[.][0-9]{1,3})?)\)',v)
    if not m:raise ValueError('course pair')
    return numeric(m[1],0,360),numeric(m[2],0,360)
   field(course,course_value,lambda v:leg.update(crs=v[0],true=v[1]),'course');field(distance,lambda v:numeric(v,.001,500),lambda v:leg.update(nm=v),'distance');field(alt,level,lambda v:leg.update(alt=v),'altitude')
   def speed_value(v):
    m=re.fullmatch(r'-([0-9]{2,3})',v)
    if not m or not 30<=int(m[1])<=600:raise ValueError('speed relation')
    return int(m[1])
   field(speed,speed_value,lambda v:leg.update(kt=v),'speed')
   if fly in ('Y','N'):leg['over']=fly=='Y'
   elif fly not in EMPTY:missing.add('cells');result.warn(name+': '+point+' unread-flyover')
   if turn in ('L','R'):leg['turn']=turn
   elif turn not in EMPTY:missing.add('cells');result.warn(name+': '+point+' unread-turn')
   if nav in ('RNAV 1','RNP 1'):leg['navigationSpecification']=nav
   else:missing.add('cells');result.warn(name+': '+point+' unread-navigation')
   if term=='IF'and(course not in EMPTY or distance not in EMPTY):bad=True;break
   if term in ('TF','CF')and any(leg[k]is None for k in ('crs','true','nm')):missing.add('cells')
   if term=='DF':missing.add('path-geometry')
   if not refs:missing.add('coordinate-datum')
   legs.append(leg)
  if bad or not legs:result.refuse(name);result.warn(name+': coding-row-unread');continue
  ident=identities[p['page']];result.append('tables',{'name':name,'title':name,'kind':ident['kind'],'icao':ident['icao'],'runways':ident['runways'],'transition':None,'legs':legs,'reader':dict(READER),'source':{'sha256':sha256,'page':p['page'],'cycle':ident['cycle'],'table':ti,'titleRow':first-1},'status':'doubt','doubt':'unread','partial':{'read':['coded-legs','inline-position-observations'],'unread':sorted(missing)},'chart_data':{}})
 for table in result.value['tables']:
  for leg in table['legs']:
   if leg['id']in invalid:leg['lat']=leg['lon']=None;table['partial']['unread']=sorted(set(table['partial']['unread'])|{'positions'});result.warn(table['name']+': '+leg['id']+' conflicting-or-invalid-position')
  g=geometry_check(table['legs']);table['chart_data']={'geometry':g,'coordinateDatum':'WGS84'if refs else None};table['doubt']='geometry'if g['failed']else'unread'
 result.sync();return result.finish()
