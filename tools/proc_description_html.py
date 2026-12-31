"""Pure serial-coding and formal-description HTML SID/STAR adapter.
READS: supplied original AD, cover, menu, GEN and point/navaid HTML bytes and declarations.
WRITES: none; source facts for proc/<cycle>/<ICAO>.json assembly.
No IO, network, base, preceding output, clock, country, host or file-name dispatch.
"""
import hashlib,re
from datetime import date
from urllib.parse import unquote
from proc_stream_html import capture,MAX_BYTES
from proc_html_cells import lattice
from proc_rowspan_html import number,level as altitude_value,source_cell
from proc_native_grid import coordinate,geometry_check
from proc_reader_contract import Result
from aip.html_tables import PointRegistry
from aip.notice_text import visible_notice
from aip.indexed_inline import Links
from aip.indsub_sections import datum_contradiction
import eaip_annexe15 as common
READER={'name':'proc_description_html','version':1,'schema':1}
MAX_TOTAL=32000000
MAX_OUTPUT=8000000
MAX_ROUTES=128
MAX_LEGS=256
class Bound(ValueError):pass
ID=re.compile(r'[A-Z][A-Z0-9]{1,6}')
NAME=re.compile(r'([A-Z][A-Z0-9]{1,6}) ([1-9][A-Z])(?: \[([A-Z][A-Z0-9]{1,7})\])?')
RW=r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?'
SID=re.compile(r'[0-9]+(?:[.][0-9]+)* SIDs? RWY ('+RW+r'(?:/'+RW+r')*)')
STAR=re.compile(r'[0-9]+(?:[.][0-9]+)* STAR(?:s| descriptions)')
SERIAL=('SERIALNUMBER','PATHDESCRIPTOR','WPTIDENT','FLY-OVER','COURSE/TRACK°MAG/(°T)','RECOM.NAVAID','DIST.(NM)','TURN','ALTITUDE(FT/FL)','SPEED(KIAS)','VPA(°)/TCH(FT)','NAVSPECIFICATION')
SERIAL_HEADERS=(SERIAL,tuple('FLYOVER'if v=='FLY-OVER'else'COURSE/TRACKMAG°/(T°)'if v=='COURSE/TRACK°MAG/(°T)'else'DISTANCE(NM)'if v=='DIST.(NM)'else v for v in SERIAL),tuple('DIST(NM)'if v=='DIST.(NM)'else v for v in SERIAL))
FORMAL=('ARINCDESIGNATOR','FORMALDESCRIPTION','ABBREVIATEDDESCRIPTION','EXPECTEDPATHTERMINATOR','FLY-OVERREQUIRED')
TERMS=('IF','TF','CF','DF','CA','VA','FM','VM')
EMPTY=('', '-', '—', '–')
DATUM=('The published geographical co-ordinates indicating latitude and longitude are expressed in terms of the World Geodetic System of 1984 (WGS84) geodetic reference system.','Datum: WGS84')
def flat(s):return ''.join(s.upper().split())
def sha(b):return hashlib.sha256(b).hexdigest()
def visible(raw):return ' '.join(x['text']for key in ('headings','paragraphs')for x in raw[key]if tuple(x['at'])not in raw['unqualifiedText'])
def original_identity(body,reference,profile):
 roles={'cover','gen','datum','points','menu'}
 if not isinstance(reference,dict) or not roles<=set(reference)or set(reference)-roles-{'navaids'}:raise ValueError('description original roles')
 if any(not isinstance(b,bytes)or not 1<=len(b)<=MAX_BYTES for b in [body,*reference.values()])or sum(map(len,[body,*reference.values()]))>MAX_TOTAL:raise ValueError('description original byte bound')
 if not isinstance(profile,dict)or any(not isinstance(profile.get(k),str)or not 1<=len(profile[k])<=120 for k in ('country','publisher')):raise ValueError('description declaration')
 members=profile.get('members')
 if not isinstance(members,dict)or set(members)!={'body',*reference}or any(not isinstance(s,str)or not 1<=len(s)<=240 for s in members.values()):raise ValueError('description member declarations')
 menu=members['menu'];prefix=menu.rsplit('/',1)[0]+'/'if'/'in menu else''
 links={unquote(x)for x in Links(reference['menu'].decode('utf-8-sig')).links}
 for role in ('body','gen','datum','points',*(['navaids']if'navaids'in reference else [])):
  name=members[role]
  if not name.startswith(prefix)or name[len(prefix):]not in links:raise ValueError('description member not linked by original menu')
 cover=' '.join(visible_notice(reference['cover'].decode('utf-8-sig')).split())
 raw={k:capture(b)for k,b in {'body':body,**{k:v for k,v in reference.items()if k not in ('cover','menu')}}.items()}
 gen=visible(raw['gen']);datum=visible(raw['datum'])
 if profile['country'].casefold()not in cover.casefold()or profile['publisher'].casefold()not in cover.casefold()or profile['publisher'].casefold()not in gen.casefold()or not re.search(r'GEN 0[.]1',gen):raise ValueError('description authority not printed')
 dates=re.findall(r'Effective date *: *([0-9]{1,2}) ([A-Z]{3}) (20[0-9]{2})',cover);amdt=re.findall(r'\bAIRAC AMDT ([0-9]{1,3})/(20[0-9]{2})',cover)
 if len(dates)!=1 or len(amdt)!=1 or int(amdt[0][0])==0:raise ValueError('description cover edition')
 cycle=common.date_of(*dates[0])
 if not cycle or cycle[:4]!=amdt[0][1]:raise ValueError('description cover date')
 publication=re.findall(r'Publication date *: *([0-9]{1,2}) ([A-Z]{3}) (20[0-9]{2})',cover)
 if len(publication)!=1:raise ValueError('description publication date')
 published=common.date_of(*publication[0])
 if not published or published>cycle:raise ValueError('description publication follows effective date')
 for role,document in raw.items():
  dates=[m['content']for m in document['metadata']if m['name']=='EM.effectiveDateStart']
  if len(dates)>1:raise ValueError('description duplicate member date')
  if dates and (not isinstance(dates[0],str)or not re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}',dates[0])or date.fromisoformat(dates[0]).isoformat()>cycle):raise ValueError('description member date disagrees with cover')
 for role,document in raw.items():
  printed=visible(document)+' '+' '.join(c['text']for t in document['tables']if not t['nested']and not t.get('unqualified')for row in t['rows']for c in row)
  if re.search(r'\bDatum\s*[:=,]?\s*(?:ED50|OSGB36|Pulkovo|Potsdam|local datum)\b',printed,re.I):raise ValueError('description contradictory printed datum')
 if not re.search(r'GEN 2[.]1',datum)or datum_contradiction(datum)or not any(x['text']in DATUM and tuple(x['at'])not in raw['datum']['unqualifiedText']for x in raw['datum']['paragraphs']):raise ValueError('description datum unqualified')
 owners=set()
 for t in raw['body']['tables']:
  if t['nested']or t.get('unqualified'):continue
  for row in t['rows']:
   for c in row:
    m=re.fullmatch(r'([A-Z]{4}) AD 2[.]1 AERODROME LOCATION INDICATOR AND NAME',c['text'])
    if m:owners.add(m[1])
 if len(owners)!=1:raise ValueError('description AD identity')
 return raw,next(iter(owners)),cycle
def pool_of(raw,hashes):
 registry=PointRegistry();bad=set();observations=[]
 for role in ('body','points','navaids'):
  if role not in raw:continue
  for t in raw[role]['tables']:
   if t['nested']or t.get('unqualified')or t.get('layoutOnly'):continue
   for ri,row in enumerate(t['rows']):
    h=[flat(c['text'])for c in row];pair=None
    if len(h)in (2,4)and h[:2]==['NAME-CODEDESIGNATOR','COORDINATES']:pair=(0,1)
    elif h.count('IDENT')==1 and h.count('COORDINATES')==1:pair=(h.index('IDENT'),h.index('COORDINATES'))
    if pair is None:continue
    for n,r in enumerate(t['rows'][ri+1:],ri+1):
     if len(r)!=len(h)or any(c['rowspan']!=1 or c['colspan']!=1 for c in r):continue
     ident,cell=r[pair[0]]['text'],r[pair[1]]
     if not ID.fullmatch(ident):continue
     evidence={'sha256':hashes[role],'table':t['table'],'row':n+1,'column':pair[1]+1,'line':cell['at'][0],'offset':cell['at'][1],'text':cell['text']}
     try:pt=coordinate(cell['text'])
     except ValueError:bad.add(ident);observations.append({'id':ident,'position':None,'source':evidence});continue
     observations.append({'id':ident,'position':pt,'source':evidence})
     registry.remember({'id':ident,'lat':pt['lat'],'lon':pt['lon'],'precision':pt['precisionSec'],'position':pt,'source':evidence})
    break
 return {k:v for k,v in registry.points.items()if k not in bad|registry.conflicts},observations,sorted(bad|registry.conflicts),sorted(registry.reconciled)
def leg_base(term,ident,cells):
 if term not in TERMS or (ident is None and term not in ('CA','VA','VM','FM'))or ident is not None and not ID.fullmatch(ident):raise ValueError('path or waypoint')
 return {'id':ident,'leg':term,'lat':None,'lon':None,'alt':None,'kt':None,'crs':None,'true':None,'nm':None,'over':None,'turn':None,'navigationSpecification':None,'sourceCells':cells,'coordinateEvidence':None,'gapBefore':term in ('DF','CA','VA','VM','FM')}
def serial_leg(v,evidence,index,unread):
 if v[0]!=f'{index+1:03d}':raise ValueError('serial row order')
 _,term,ident,fly,course,navaid,nm,turn,level,speed,vertical,nav=v
 leg=leg_base(term,None if ident in EMPTY else ident,evidence)
 if fly not in ('Y','N',*EMPTY)or turn not in ('L','R',*EMPTY):raise ValueError('flyover/turn')
 leg.update(over=fly=='Y'if fly in ('Y','N')else None,turn=turn if turn in ('L','R')else None)
 if course not in EMPTY:
  m=re.fullmatch(r'([0-9]{1,3}(?:[.][0-9]{1,3})?) / \(([0-9]{1,3}(?:[.][0-9]{1,3})?)\)',course)
  if m:leg.update(crs=number(m[1],0,360),true=number(m[2],0,360))
  else:unread.add('course')
 if nm not in EMPTY:
  try:leg['nm']=number(nm,.001,500)
  except ValueError:unread.add('distance')
 if level not in EMPTY:
  try:
   compact=level.replace(' ','')
   if not compact.startswith(('+','-')):raise ValueError('unsigned altitude')
   leg['alt']=altitude_value(compact,True)
  except ValueError:unread.add('altitude')
 if speed not in EMPTY:
  m=re.fullmatch(r'- *([0-9]{2,3})',speed)
  if m:leg['kt']=number(m[1],30,600)
  else:unread.add('speed-relation')
 if re.fullmatch(r'(?:RNAV [1-9][0-9]?|RNP [1-9](?:[.][0-9])?)',nav):leg['navigationSpecification']=nav
 elif nav not in EMPTY:unread.add('navigation')
 if vertical not in EMPTY:unread.add('vertical-path')
 if navaid not in EMPTY:unread.add('recommended-navaid-semantics')
 return leg
def formal_leg(v,evidence,index,unread):
 arinc,formal,short,term,fly=v
 m=re.fullmatch(r'([A-Z][A-Z0-9]{1,6})(?: \[([^\]]{1,100})\])?',short)
 if not m or not re.fullmatch(r'(?:To )?'+m[1]+r'(?:, .{1,400})?',formal):raise ValueError('formal/abbreviated point mismatch')
 leg=leg_base(term,m[1],evidence)
 if fly not in ('Y','N',*EMPTY):raise ValueError('formal flyover')
 leg['over']=fly=='Y'if fly in ('Y','N')else None
 code=m[2]
 if code:
  a=re.fullmatch(r'F([0-9]{3})([+-])?',code)
  proof=re.fullmatch(r'(?:To )?'+m[1]+r', at( or above| or below)? FL ([0-9]{3})',formal)
  if a and proof and a[1]==proof[2]and (a[2]or'')=={' or above':'+',' or below':'-',None:''}[proof[1]]:leg['alt']={'type':{'+':'min','-':'max',None:'at'}[a[2]],'ft':int(a[1])*100}
  else:unread.add('formal-constraint')
 elif formal not in (m[1],'To '+m[1]):unread.add('formal-instruction')
 return leg
def read(body,*,kind,reference,profile):
 if kind not in ('SID','STAR'):raise ValueError('description requested kind')
 raw,icao,cycle=original_identity(body,reference,profile);hashes={k:sha(v)for k,v in {'body':body,**reference}.items()};pool,coordinates,conflicts,reconciled=pool_of(raw,hashes)
 result=Result(kind,MAX_OUTPUT);source={'sha256':hashes['body'],'cycle':cycle,'reader':dict(READER),'references':[{'role':k,'sha256':hashes[k]}for k in sorted(reference)],'editionBasis':'supplied-cover-and-menu-only','memberEditionVerified':False,'coordinateRows':coordinates,'coordinateConflicts':conflicts,'coordinateReconciled':reconciled,'unreadTables':[],'unreadText':raw['body']['unreadText'],'unreadTextEvidence':raw['body']['unreadTextEvidence'],'layoutCells':raw['body']['layoutCells']};result.value['source']=source;result.sync();candidates=[]
 for t in raw['body']['tables']:
  if not t['rows']:continue
  title=t['rows'][0][0]['text']if t['rows'][0]else'';name=NAME.fullmatch(title);h=SID.fullmatch(t['heading'])if kind=='SID'else STAR.fullmatch(t['heading'])
  if not name or not h or t['nested']or t.get('layoutOnly'):
   source['unreadTables'].append({'table':t['table'],'reason':'outside-requested-coding','heading':t['heading']});continue
  candidates.append((t,name,h))
 if len(candidates)>MAX_ROUTES:raise ValueError('description route bound')
 keys=[(n[3]or n[1]+n[2],tuple(h[1].split('/'))if kind=='SID'else())for t,n,h in candidates]
 for t,name,heading in candidates:
  identity=name[1]+' '+name[2];tail=[];ended=False;unread={'member-edition-unverified','operational-applicability','other-published-text'};legs=[]
  try:
   if keys.count((name[3]or name[1]+name[2],tuple(heading[1].split('/'))if kind=='SID'else()))!=1 or t.get('unqualified'):raise ValueError('duplicate or unqualified route')
   grid=lattice(t);head=tuple(flat(c['text'])for c in t['rows'][1]);serial=head in SERIAL_HEADERS;formal=head==FORMAL
   if not(serial or formal):raise ValueError('unsupported coding header')
   width=12 if serial else 5
   if any(len(r)!=width for r in grid):raise ValueError('coding grid width')
   title_nav={m[1]for c in t['rows'][0][1:]if(m:=re.fullmatch(r'((?:RNAV|RNP) [1-9](?:[.][0-9])?) required[.]?',c['text']))}
   formal_owner=grid[2][0]['cell']['text']if formal and len(grid)>2 else None
   if formal and not re.fullmatch(r'\[[A-Z][A-Z0-9]{1,7}\]',formal_owner or''):raise ValueError('formal ARINC owner')
   for index,row in enumerate(grid[2:]):
    v=[c['cell']['text']for c in row];evidence=[source_cell(t,c,hashes['body'])for c in row]
    if serial and (ended or v[0]=='Conventional description'):
     if not ended and v[0]=='Conventional description':ended=True
     elif not t['rows'][index+2]or not t['rows'][index+2][0]['text'].startswith(('Vertical:','Lateral:')):raise ValueError('coding resumes or unread appendix row')
     tail.append({'sourceCells':evidence});unread.add('conventional-description');continue
    if len(legs)>=MAX_LEGS:raise Bound('description leg bound')
    if formal and v[0]!=formal_owner:raise ValueError('formal ARINC owner changed')
    leg=serial_leg(v,evidence,len(legs),unread)if serial else formal_leg(v,evidence,len(legs),unread)
    if len(title_nav)==1:
     required=next(iter(title_nav))
     if leg['navigationSpecification']in (None,required):leg['navigationSpecification']=required
     else:leg['navigationSpecification']=None;unread.add('navigation')
    elif len(title_nav)>1:leg['navigationSpecification']=None;unread.add('navigation')
    if index==0 and leg['leg']not in ('IF','CA','VA','CF')or index and leg['leg']=='IF':raise ValueError('initial path')
    if leg['id']in pool:
     p=pool[leg['id']];leg.update(lat=p['position']['lat'],lon=p['position']['lon'],coordinateEvidence=p['source'])
    elif leg['id']is not None:unread.add('positions')
    legs.append(leg)
   if not legs:raise ValueError('empty coding route')
   geometry=geometry_check(legs)
  except Bound:raise
  except ValueError as e:
   result.refuse(name[3]or identity);result.warn(identity+': '+str(e));source['unreadTables'].append({'table':t['table'],'reason':'coding-grid-unread','name':identity,'arincDesignator':name[3]});continue
  for field in sorted(unread&{'altitude','course','distance','speed-relation','navigation','formal-constraint','formal-instruction'}):result.warn((name[3]or identity)+': unread-'+field)
  result.sync();result.append('tables',{'title':t['rows'][0][0]['text'],'name':name[3]or identity,'kind':kind,'icao':icao,'runways':heading[1].split('/')if kind=='SID'else[],'transition':None,'legs':legs,'status':'doubt','doubt':'geometry'if geometry['failed']else'unread','reader':dict(READER),'source':{'sha256':hashes['body'],'table':t['table'],'cycle':cycle},'partial':{'read':['source-coding-cells','published-point-references'],'unread':sorted(unread)},'chart_data':{'appendix':tail,'publishedName':identity,'arincDesignator':name[3],'header':[c['text']for c in t['rows'][1]],'sourceNotes':[c['text']for c in t['rows'][0][1:]],'geometry':geometry}})
 if not result.value['tables']:result.warn('coding-tables-unread')
 result.sync();return result.finish()
