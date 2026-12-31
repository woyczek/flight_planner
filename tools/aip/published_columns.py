"""Shared, source-qualified Annex HTML column layouts, subordinate to annex_package.
READS: supplied original package texts and closed structural declarations.
WRITES: none; canonical route facts for data/sia/<zone>/<filename>.geojson assembly.
No IO, network, base, previous output, clock, publisher or country dispatch.
"""
import json,math,re
from datetime import date
from aip.common import Refusal,MAX_NM
from aip.html_tables import BlockTables,PointRegistry,cover_edition,is_id,nm
from aip.scoped_annex import Head,point as source_point
from aip.paired_cover import datum,authority_statement
import aip_directions as directions
import eaip_annexe15 as core
MAX_MEMBERS=64
MAX_MEMBER=8000000
MAX_TOTAL=64000000
MAX_OUTPUT=16000000
MAX_NOTES=64
MAX_CONTEXT=16000
ROUTE=re.compile(r'([A-Z]{1,2}[0-9]{1,4}[A-Z]?)(?: *\((?:RNAV|RNP) *[0-9]{1,2}\))?$')
COORD=re.compile(r'([0-9]{6}(?:[.][0-9]+)?[NS]) +([0-9]{7}(?:[.][0-9]+)?[EW])(.*)$')
SERIES=re.compile(r'(odd|even)(?: +FL *([0-9]{2,3}) +FL *([0-9]{2,3}))?$',re.I)
def cells(row):
 values=[]
 for cell in row['cells']:
  if len(cell['parts'])>=2000:raise Refusal('bad-values','published cell parts bound')
  value=' '.join(''.join(cell['parts']).split())
  if len(value)>8192:raise Refusal('bad-values','published cell text bound')
  values.append(value)
 return values

def publisher_head(source):
 return Head(source,blank_coverage=True)

def authority_head(source):
 return Head(source,blank_publisher=True)

class RetainedBudget:
 def __init__(self):self.used=0
 def add(self,value):
  n=len(json.dumps(value,ensure_ascii=False,separators=(',',':')))
  if self.used+n>MAX_OUTPUT:raise Refusal('too-many-objects','HTML retained facts bound')
  self.used+=n

EXTRA=('nm','navSpec','trueTracks','incomplete','remarks','htmlSource')

def flat(s):return ''.join(s.upper().split())

def layout(profile):
 box=profile.get('layout',{});bounds=box.get('bounds');columns=box.get('publishedColumns')
 if (box.get('routeLayout')!='published-columns' or box.get('datumOwner') not in ('dc-coverage','authority','publisher') or type(box.get('headingRow'))is not int or box.get('headingRow') not in (1,4) or box.get('coordinateFormat','compact') not in ('compact','symbol-dms') or box.get('coverStyle','full-year') not in ('full-year','section-amendment','visible-short-year','amendment-register','publication-effective','airac-full-year','airac-short','bare-airac','effective-issue-table')
     or not isinstance(columns,list) or not columns or len(columns)>3 or len(set(columns))!=len(columns) or any(type(v)is not int or v not in ((8,9)if box.get('tableStyle')=='direct-rows'else(7,8,9,10)if box.get('pointReference')=='untyped-reference'else(7,9,10)) for v in columns)
     or (box.get('tableStyle')!='direct-rows' and (not isinstance(box.get('pointSpans'),list) or len(box['pointSpans'])!=5 or any(type(n)is not int or not 1<=n<=32 for n in box['pointSpans']))) or (box.get('tableStyle')=='direct-rows' and ('pointSpans'in box ))
     or not isinstance(bounds,list) or len(bounds)!=4 or any(type(v) not in (int,float) or not math.isfinite(v) for v in bounds)
     or not -90<=bounds[0]<bounds[1]<=90 or not -180<=bounds[2]<bounds[3]<=180):raise Refusal('bad-values','closed published HTML column layout required')
 if 'sourcePublisher'in box and (box['datumOwner']!='publisher' or not isinstance(box['sourcePublisher'],str) or not 1<=len(box['sourcePublisher'])<=120):raise Refusal('bad-values','bounded publisher metadata label required')
 if box['datumOwner']=='publisher' and (any(not isinstance(profile.get(k),str) or not 1<=len(profile[k])<=120 for k in ('country','publisher')) or authority_statement(box)is None):raise Refusal('bad-values','printed authority statement required')
 if box['datumOwner']=='authority' and (not isinstance(box.get('sourceAuthority'),str) or not re.fullmatch(r'[A-Z]{2}',box['sourceAuthority'])):raise Refusal('bad-values','declared source authority required')
 if 'sourceCoverage'in box and (box['datumOwner']!='dc-coverage' or not isinstance(box['sourceCoverage'],str)or not 1<=len(box['sourceCoverage'])<=120 or not isinstance(profile.get('country'),str)or not 1<=len(profile['country'])<=120 or profile['country'].casefold()not in box['sourceCoverage'].casefold()):raise Refusal('bad-values','bounded source coverage label required')
 if 'datumArea'in box and (not isinstance(box['datumArea'],str) or not re.fullmatch(r'[A-Za-z][A-Za-z -]{0,79}',box['datumArea'])):raise Refusal('bad-values','bounded datum scope required')
 if 8 in columns and box.get('tableStyle')!='direct-rows'and box.get('tableStyle','row-types')!='row-types':raise Refusal('bad-values','eight-column row-type grammar required')
 if box.get('navSpecSource')not in (None,'route-title'):raise Refusal('bad-values','closed navigation source required')
 if box.get('sourceUse')not in (None,'reference-only'):raise Refusal('bad-values','closed restrictive source use required')
 if box.get('pointReference')not in (None,'inline-vor-dme','untyped-reference'):raise Refusal('bad-values','closed point reference grammar required')
 if box.get('headerStyle','standard')not in ('standard','icao-nm') or box.get('pointLayout','declared')not in ('declared','by-header'):raise Refusal('bad-values','closed physical header grammar required')
 if box.get('verticalStyle','plain')not in ('plain','fl-std','grouped-feet'):raise Refusal('bad-values','closed vertical syntax required')
 if box.get('tableStyle','row-types')not in ('row-types','choice-rows','direct-rows'):raise Refusal('bad-values','closed row grammar required')
 if box.get('directVariant')not in (None,'metric-columns')or box.get('directVariant')and box.get('tableStyle')!='direct-rows':raise Refusal('bad-values','closed direct source variant required')
 if box.get('datumCapture')not in (None,'cell-alignment'):raise Refusal('bad-values','closed datum capture required')
 parts=box.get('parts')
 if not isinstance(parts,list) or not 1<=len(parts)<=3 or len(set(parts))!=len(parts) or any(v not in ('3.1','3.2','3.3') for v in parts):raise Refusal('not-enr','declared HTML sections required')
 return box

def identify(members,profile):
 box=layout(profile);routes=members.get('routes');routes=[routes] if isinstance(routes,str) else routes
 if not isinstance(routes,list) or not 1<=len(routes)<=MAX_MEMBERS:raise Refusal('too-many-pages','HTML route member bound')
 texts=[members.get(k) for k in ('cover','gen','datum','points')]+routes
 if box.get('sourceUse')=='reference-only':texts.append(members.get('notice'))
 if any(not isinstance(s,str) or len(s)>MAX_MEMBER for s in texts):raise Refusal('bad-values','HTML member bound')
 try:sizes=[len(s.encode('utf-8')) for s in texts]
 except UnicodeError:raise Refusal('bad-values','invalid HTML text') from None
 if max(sizes)>MAX_MEMBER or sum(sizes)>MAX_TOTAL:raise Refusal('too-many-objects','HTML source byte bound')
 # Publication identity is source-read through the explicitly declared cover grammar.
 first=box['parts'][0]
 if box.get('coverStyle')=='publication-effective':
  from aip.publication_identity import publication_issue
  info={'latest':publication_issue(members,profile)}
 elif box.get('coverStyle')in ('visible-short-year','amendment-register','airac-full-year','airac-short','bare-airac','effective-issue-table'):
  from aip.publication_identity import issue
  info={'latest':issue(members,profile)}
 elif box.get('coverStyle')=='section-amendment':
  from aip.package import text_of
  shown=' '.join(text_of(members['cover']).split());meta=authority_head(routes[0])
  dates=re.findall(r'Effective date *: *([0-9]{1,2}) ([A-Za-z]{3}) (20[0-9]{2})(?=$|[ .,;])',shown)
  if len(dates)!=1 or profile['country'].casefold() not in shown.casefold():raise Refusal('no-amendment','dated visible source cover required')
  issue=core.date_of(dates[0][0],dates[0][1].upper(),dates[0][2]);n=meta.amendment['EM.number'];y=meta.amendment['EM.year']
  if not issue or meta.values!=[issue] or len(n)!=1 or not re.fullmatch(r'[0-9]{1,3}',n[0] or '') or not 1<=int(n[0])<=999 or y!=[issue[2:4]]:raise Refusal('no-amendment','source section amendment disagrees with cover')
  info={'latest':{'date':issue,'amdt':n[0]+'/'+issue[:4]}}
 else:
  from aip.package import text_of
  shown=' '.join(text_of(members['cover']).split())
  amendments=re.findall(r'\bAIP AMDT ([0-9]{1,3})/(20[0-9]{2})\b',shown)
  if len(re.findall(r'Effective date *: *[0-9]{1,2} [A-Z]{3} 20[0-9]{2}',shown))!=1 or not 1<=len(amendments)<=8 or len(set(amendments))!=1 or int(amendments[0][0])==0:
   raise Refusal('no-amendment','unambiguous full-year source cover required')
  info=cover_edition({**members,'routes':[routes[0]]},{**profile,'layout':{**box,'parts':[first]}})
 from aip.paired_cover import Metadata
 identity=Head if box['datumOwner']=='dc-coverage' else publisher_head if box['datumOwner']=='publisher' else authority_head
 own=identity(members['gen']);seen=set()
 from aip.package import text_of
 if box['datumOwner']=='authority' and profile.get('publisher','').casefold() not in text_of(members['gen']).casefold():raise Refusal('not-enr','declared publisher not printed')
 if box['datumOwner']=='dc-coverage':
  if own.fields['DC.coverage']!=[box.get('sourceCoverage',profile.get('country'))] or len(own.fields['DC.publisher'])!=1:raise Refusal('not-enr','source identity metadata missing')
 elif box['datumOwner']=='publisher':
  if own.fields!={'DC.coverage':[''],'DC.publisher':[box.get('sourcePublisher',profile['publisher'])]}:raise Refusal('not-enr','publisher metadata disagrees with declaration')
 else:
  if own.authority!=[box['sourceAuthority']] or len(own.fields['DC.coverage'])!=1 or own.fields['DC.coverage'][0].casefold()!=profile['country'].casefold() or len(own.fields['DC.publisher'])!=1:
   raise Refusal('not-enr','source authority metadata missing')
  if own.fields['DC.publisher'][0] and own.fields['DC.publisher']!=[profile['publisher']]:raise Refusal('not-enr','publisher metadata disagrees with declaration')
 for expected,source in [('GEN 0.1',members['gen']),('GEN 2.1',members['datum']),('ENR 4.4',members['points'])]+[(None,s) for s in routes]:
  h=identity(source)
  try:valid_date=len(h.values)==1 and date.fromisoformat(h.values[0])<=date.fromisoformat(info['latest']['date'])
  except (TypeError,ValueError):valid_date=False
  if (h.fields!=own.fields or box['datumOwner']=='authority' and h.authority!=own.authority) or not valid_date:raise Refusal('not-enr','member identity/date mismatch')
  # The source document's heading, not its filename, establishes the section.
  from aip.common import lines_of
  from aip.package import text_of
  visible=text_of(source)
  if expected in ('ENR 4.4',None):
   if re.search(r'\b(?:ED50|OSGB36|Pulkovo|Potsdam|local datum)\b',visible,re.I):raise Refusal('bad-values','contradictory coordinate datum')
   for field in re.finditer(r'(?im)^ *Datum(?: *[:=,] *| +)([^\n]{1,120})',visible):
    if field[1].strip() not in ('WGS84','WGS-84'):raise Refusal('bad-values','unsupported coordinate datum override')
  heads=[m[1]+' '+m[2] for line in lines_of(text_of(source))[:40] if (m:=re.match(r'(GEN|ENR)[ -](0[.]1|2[.]1|4[.]4|3[.][123])(?:[.][0-9]{1,2})?(?=$| +[A-Z])',line))]
  heads={heads[0]} if heads else set()
  if len(heads)!=1 or expected is not None and heads!={expected}:raise Refusal('not-enr','ambiguous HTML member section')
  if expected is None:
   part=next(iter(heads))[4:]
   if part not in box['parts']:raise Refusal('not-enr','undeclared route section')
   seen.add(part)
 if seen!=set(box['parts']):raise Refusal('not-enr','declared route section missing')
 datum(members,profile,info['latest']['date'])
 result={'latest':info['latest'],'pages':len(routes)+1}
 if box.get('sourceUse')=='reference-only':
  from aip.notice_text import visible_notice
  notice=' '.join(lines_of(visible_notice(members['notice'])))
  clause='The HTML portion of the eAIP is provided solely as a convenience to users and does not relieve users of their responsibility to consult the official PDF of the Aeronautical Information Publication as published by the regulatory authority.'
  if clause not in notice or profile['country'].casefold()not in notice.casefold():raise Refusal('bad-values','published reference-only notice required')
  result['sourceUse']='reference-only'
 return result

def shape(row,count):
 if len(row['cells'])!=count:return False
 return all(c['attrs'].get('rowspan','1')=='1' and c['attrs'].get('colspan','1')==('2' if i==0 else '1') for i,c in enumerate(row['cells']))

def header(v,extended=False,inline_reference=False,rcp_navigation=False):
 a=[flat(s) for s in v]
 if extended and rcp_navigation and a==['ROUTESEGMENTRCP/RSPSPECIFICATION','TRACKMAG↓↑','GEODESICDIST(COP)','UPPERANDLOWERLIMITSMEA','DIRECTIONOFCRUISINGLEVELS','NAVIGATIONACCURACYREQUIREMENT','REMARKSCONTROLLINGUNIT,OPERATINGCHANNEL,ANDLOGONADDRESSNAVIGATION,RCP/RSPSPECIFICATION(S)LIMITATIONS{AIRSPACECLASSIFICATION}']:return (8,'own-cell-navigation')
 if extended and a==['{RNPTYPE}','MAGBEARING','DISTNM','UPPERLIMITLOWERLIMIT','FLSERIES','CONTROLLINGUNIT{AIRSPACECLASS}REMARKS']:return (7,'split-header-nm')
 if extended and a==['','TRACKMAG','DIST(NM)','(COP)','UPPERLIMITLOWERLIMIT','MINIMUMFLIGHTALTITUDE','LATERALLIMITS(NM)','FLSERIES','CONTROLLINGUNIT{AIRSPACECLASS}REMARKS']:return (10,'split-header-nm')
 if extended and a==['{RNAVTYPE}','TRUETRACK','GREATCIRCLE(NM)','UPPERLIMITLOWERLIMIT','FLSERIES','CONTROLLINGUNIT{AIRSPACECLASS}REMARKS']:return (7,'true-header-nm')
 if extended and a==['{RNPTYPE}','TRACKMAG','DIST','(COP)','UPPERLIMITSLOWERLIMITS','MINIMUMFLTALT','LATERALLIMITS(NM)','DIRECTIONOFCRUISINGLEVELS','REMARKSCONTROLLINGUNITFREQUENCY{AIRSPACECLASS}']:return (10,'split-track-nm')
 if extended and a==['{RNPTYPE}','INITIALTRACKMAG','GREATCIRCLEDIST','UPPERLIMITSLOWERLIMITS','DIRECTIONOFCRUISINGLEVELS','REMARKSCONTROLLINGUNITFREQUENCY{AIRSPACECLASS}']:return (7,'split-track-nm')
 if extended and a==['NAVIGATIONACCURACYREQUIREMENT{RNAV/RNPTYPE}','MAGBEARING↓/↑','GEODESICDISTANCE','UPPERLIMITLOWERLIMIT','DIRECTIONOFCRUISINGLEVELS','REMARKSCONTROLLINGUNIT,OPERATINGCHANNEL,ANDLOGONADDRESSNAVIGATIONSPECIFICATION(S)LIMITATIONS.{AIRSPACECLASSIFICATION}']:return (7,'series')
 if extended and inline_reference and a==['NAVIGATIONACCURACYREQUIREMENT{RNAV/RNPTYPE}','MAGBEARING↓/↑','GEODESICDISTANCE','UPPERLIMITLOWERLIMIT','DIRECTIONOFCRUISINGLEVELS','REMARKSCONTROLLINGUNIT,OPERATINGCHANNEL,ANDLOGONADDRESS{AIRSPACECLASSIFICATION}NAVIGATIONSPECIFICATION(S)LIMITATIONS']:return (7,'series')
 if extended and a==['{RNAV/RNPTYPE}','TRACKMAG','DIST(NM)','(COP)','UPPERLIMITLOWERLIMIT','LATERALLIMITS(NM)','DIRECTIONOFCRUISINGLEVELS','CONTROLLINGUNIT{AIRSPACECLASS}REMARKS']:return (9,'header-nm')
 if extended and a==['{RNPTYPE}','TRACKMAG↓↑','DISTNM','(COP)','UPPERLIMITLOWERLIMIT','MNMFLTALT','LATERALLIMITSNM','DIRECTIONOFCRUISINGLEVELS','CONTROLLINGUNITFREQUENCY{AIRSPACECLASS}REMARKS']:return (10,'attached-nm')
 if extended and a==['{RNPTYPE}','TRACKMAG↓↑','DISTNM','UPPERLIMITLOWERLIMIT','DIRECTIONOFCRUISINGLEVELS','CONTROLLINGUNITFREQUENCY{AIRSPACECLASS}REMARKS']:return (7,'attached-nm')
 if extended and a==['{RNPTYPE}','TRACKMAG↓↑','DIST(NM)','(COP)','UPPERLIMITLOWERLIMIT','MINIMUMFLIGHTALTITUDE','LATERALLIMITS(NM)','FLSERIES','CONTROLLINGUNIT{AIRSPACECLASS}REMARKS']:return (10,'header-nm')
 if extended and a==['{RNPTYPE}','INITIALTRACKMAG↓↑','GREATCIRCLEDIST(NM)','UPPERLIMITLOWERLIMIT','FLSERIES','CONTROLLINGUNIT{AIRSPACECLASS}REMARKS']:return (7,'header-nm')
 if a==['{RNP}','ROUTEMAG⇓⇑','DIST(NM)','(COP)','SUPÉRIEUREINFÉRIEURE','MOCA','LIMITESLATERALES(KM)','SÉRIEFL',"ORGANISMEDECONTRÔLE{CLASSED'ESPACEAÉRIEN}REMARQUES"]:return (10,'header-nm')
 if len(a)==6 and a[1] in ('MAGTRACK','TRACKMAG↓↑','INITIALTRACKMAG') and a[2] in ('DIST','DIST(NM)','GEODESICDISTANCE','GREATCIRCLEDIST(NM)') and a[3] in ('UPPERLIMITLOWERLIMIT','UPPERLIMITSLOWERLIMITS') and a[4] in ('FLSERIES','IFRCRUISINGLEVELSMAXMIN'):return (7,'bands' if a[4]=='IFRCRUISINGLEVELSMAXMIN' else 'series')
 if len(a)==9 and a[1] in ('MAGTRACK','TRACKMAG↓↑') and a[2] in ('DIST','DIST(NM)') and a[4]=='UPPERLIMITLOWERLIMIT' and a[7]=='FLSERIES':return (10,'series')
 return None

SYMBOL=re.compile(r"([0-9]{2})°([0-9]{2})['′’]([0-9]{1,2}(?:[.][0-9]{1,6})?)[\"″”]([NS]) +([0-9]{3})°([0-9]{2})['′’]([0-9]{1,2}(?:[.][0-9]{1,6})?)[\"″”]([EW])$")
def coordinate_cell(value,style):
 if style=='compact':return value
 match=SYMBOL.fullmatch(value)
 if not match:return ''
 g=list(match.groups())
 for i in (2,6):
  a,dot,b=g[i].partition('.');g[i]=a.zfill(2)+(dot+b if dot else '')
 return ''.join(g[:4])+' '+''.join(g[4:])

def header_shape(row,count,mode):
 expected=[2,1,1,1,2,1] if count==7 else [2,1,1,1,2,1,1]if count==8 else [2,1,1,1,1,1,2,1]if count==9 else [2,1,1,1,1,1,1,2,1]
 if len(row['cells'])!=len(expected):return False
 for i,(cell,span) in enumerate(zip(row['cells'],expected)):
  if cell['attrs'].get('colspan','1')!=str(span):return False
  down=cell['attrs'].get('rowspan','1')
  if span==2 and i!=0:
   if down!='1':return False
  elif i==1 and (mode in ('bands','split-track-nm','split-header-nm','true-header-nm') or count==9):
   if down!='1':return False
  elif down not in (('2','3') if i==len(expected)-1 else ('2',)):return False
 return True

def point_row(v,row,bounds,spelling,style,qualifiers=False,reference=None):
 if len(v)!=5 or any(c['attrs'].get('rowspan','1')!='1' for c in row['cells']):return None
 try:spans=[int(c['attrs'].get('colspan','1')or'1')if reference=='untyped-reference'else int(c['attrs'].get('colspan','1'))for c in row['cells']]
 except ValueError:return None
 if spans!=spelling:return None
 m=COORD.fullmatch(coordinate_cell(v[2],style))
 if not m:return None
 suffix=m[3].strip()
 inline_reference=reference=='inline-vor-dme'and not v[3].strip()and re.fullmatch(r'[A-Z0-9]{2,3} ([0-9]{3}(?:[.][0-9]{1,2})?)° ([0-9]{1,4}(?:[.][0-9]{1,2})?) NM \(([0-9]{1,5}) FT\)',suffix)
 if inline_reference and not (float(inline_reference[1])<=360 and 0<float(inline_reference[2])<=MAX_NM):inline_reference=False
 untyped_reference=reference=='untyped-reference'and not v[3].strip()and re.fullmatch(r'[A-Z0-9]{2,3} ([0-9]{3}(?:[.][0-9]{1,2})?)° ([0-9]{1,4}(?:[.][0-9]{1,2})?) \(([0-9]{1,5})\)',suffix)
 if untyped_reference and float(untyped_reference[1])>360:untyped_reference=False
 if suffix and not inline_reference and not untyped_reference and (suffix!=v[3].strip() or COORD.search(suffix)):return None
 name=v[1]
 boundary=re.fullmatch(r'([A-Z]{5}) \(([A-Za-z][A-Za-z ]{0,39})/([A-Za-z][A-Za-z ]{0,39}) FIR BDRY\)',name)if qualifiers else None
 if boundary:name=boundary[1]
 qualifier=re.fullmatch(r"([A-Z]{5}) +(?:[0-9]{3}(?:/[0-9]{3})? +[A-Z]{2,3}(?: +NDB *[0-9]{3})?|SIV +[A-Z /]{1,60} +BDRY|Point d[’']entrée/sortie RVSM EUR)",name)
 if qualifier:name=qualifier[1]
 result=source_point(name+' '+m[1]+' '+m[2],bounds)
 if result and (qualifier or boundary or inline_reference or untyped_reference):result['remarks']='; '.join(x for x in (v[1]if qualifier or boundary else'',suffix if inline_reference or untyped_reference else'')if x)
 return result

def bands(text,style='plain'):
 if style=='grouped-feet':
  token=r'(?:FL *[0-9]{2,3}|(?:[0-9]{1,3}(?: [0-9]{3}){1,2}|[0-9]{3,5}) FT(?: AMSL| ALT)?|UNL|SFC|GND)'
  m=re.fullmatch('('+token+') ('+token+')',text,re.I)
  if not m or m[1].upper()=='UNL':return None,None
  text=' '.join(re.sub(r'(?<=[0-9]) (?=[0-9])','',v).upper()for v in m.groups())
 if style=='fl-std':
  m=re.fullmatch(r'(FL *[0-9]{2,3}) STD (FL *[0-9]{2,3}) STD',text,re.I)
  if m:text=m[1]+' '+m[2]
 m=re.fullmatch(r'(FL *[0-9]{2,3}|[0-9]{3,5} FT(?: AMSL| ALT)?|UNL) +(FL *[0-9]{2,3}|[0-9]{3,5} FT(?: AMSL| ALT)?|SFC|GND)',text,re.I)
 if not m:return None,None
 upper,lower=core.level_ft(m[1].upper()),core.level_ft(m[2].upper())
 return (lower,upper) if lower is not None and upper is not None and 0<=lower<=upper else (None,None)

def flow_facts(v,count,mode,labels):
 indices=(4,5) if count in (7,8) else (6,7)if count==9 else (7,8);raw=[v[i] for i in indices];series=[];ranges={}
 for label,s in zip(labels,raw):
  s=re.sub(r'\([0-9]{1,3}\)','',s).strip()
  if s in ('','-','- -'):series.append('');continue
  m=SERIES.fullmatch(s)
  if not m or mode!='bands' and m[2] is not None:return {'directionUnread':['unsupported-published-series'],'directionEvidence':{'columns':raw}}
  series.append(m[1].lower())
  if m[2] is not None:
   upper,lower=int(m[2])*100,int(m[3])*100
   if not 0<lower<=upper<=99900:return {'directionUnread':['invalid-direction-band']}
   ranges[label]={'lower':lower,'upper':upper,'lowerExclusive':False,'upperExclusive':False}
 facts=directions.columns(series,{'mode':'series-by-direction','columns':dict(zip(labels,(0,1)))})
 if facts.get('dir'):
  if ranges:facts['directionBands']=ranges
  facts['directionEvidence'].update(method='published-series-columns',rawCells=raw,physicalColumns=list(indices),headerMode=mode)
 return facts

def read(members,profile):
 if (profile.get('layout')or{}).get('tableStyle')=='direct-rows':
  from aip.direct_route_rows import read as direct
  return direct(members,profile)
 identify(members,profile);box=layout(profile);registry=PointRegistry();segments=[];routes=set();stats={'headers':0,'unread':0,'distance_rejected':0,'rows':0,'published_gaps':0};budget=0;retained=RetainedBudget();remembered={}
 def remember(point):
  if point:
   size=len(json.dumps(point,ensure_ascii=False,separators=(',',':')));old=remembered.get(point['id'],0)
   if size>old:
    if retained.used+size-old>MAX_OUTPUT:raise Refusal('too-many-objects','HTML point facts bound')
    retained.used+=size-old;remembered[point['id']]=size
  registry.remember(point)
 table_classes={'ICAOH1C3B1withrows'}if box.get('tableStyle')=='choice-rows'else{'ENR-table'}
 for table in BlockTables(members['points'],table_classes).tables:
  for row in table['rows']:
   if row['deleted']:continue
   v=cells(row)
   if len(v)>=2 and (is_id(v[0]) or COORD.fullmatch(coordinate_cell(v[1],box.get('coordinateFormat','compact'))) or re.match(r'^[A-Z]{5}[,;:.)(*\[\] ]',v[0])):
    p=source_point(v[0]+' '+coordinate_cell(v[1],box.get('coordinateFormat','compact')),box['bounds'])
    if p:p['remarks']='; '.join(v[2:]);remember(p)
    else:stats['unread']+=1
 pages=members['routes'];pages=[pages] if isinstance(pages,str) else pages
 for member,page in enumerate(pages):
  for ti,table in enumerate(BlockTables(page,table_classes).tables):
   parsed=[(ri,row,cells(row)) for ri,row in enumerate(table['rows']) if not row['deleted']];notes=[v[0] for ri,row,v in parsed if len(v)==1 and v[0].startswith((('Route availability:',)if 9 in box['publishedColumns']else())+('Route Remarks:','Point/Segment Remarks:','Remarques sur Points/Segments:')+(('Route remarks:',)if box.get('tableStyle')=='choice-rows'else()))]
   if len(notes)>MAX_NOTES or sum(map(len,notes))>MAX_CONTEXT:raise Refusal('too-many-objects','HTML table note bound')
   mode=None;labels=None;header_evidence=None;arrow_evidence=None;route=prev=pending=None;point_location=None;route_title=None
   for ri,row,v in parsed:
    budget+=1;stats['rows']+=1
    if budget>100000:raise Refusal('too-many-objects','HTML row bound')
    classes=row['attrs'].get('class','').split();kinds=[int(t[-1]) for t in classes if re.fullmatch(r'Table-row-type-[1-4]',t)];kind=kinds[0] if len(kinds)==1 else None
    if box.get('tableStyle')=='choice-rows':
     if 'ChoiceRouteRow'in classes:kind=1
     elif 'ChoiceSegmentPointRow'in classes:kind=2
     elif header(v,box.get('headerStyle')=='icao-nm',box.get('pointReference')=='inline-vor-dme',box.get('pointReference')=='untyped-reference') or v in (['↓','↑'],['↑','↓']) or mode and shape(row,mode[0]) and v and (not v[0] or re.fullmatch(r'\((?:[0-9]{1,3})\)',v[0]) or re.fullmatch(r'\(?((?:RNAV|RNP) [1-9][0-9]?)\)?',v[0])):kind=3
     else:kind=None
    if kind==3 and (h:=header(v,box.get('headerStyle')=='icao-nm',box.get('pointReference')=='inline-vor-dme',box.get('pointReference')=='untyped-reference')):
     if pending is not None:stats['unread']+=1
     route=prev=pending=None;point_location=None
     mode=h if h[0] in box['publishedColumns'] and header_shape(row,h[0],h[1]) else None;labels=None;arrow_evidence=None
     header_evidence={'rowIndex':ri,'rawCells':list(v),'colspans':[c['attrs'].get('colspan','1') for c in row['cells']],'rowspans':[c['attrs'].get('rowspan','1') for c in row['cells']]} if mode else None
     stats['headers']+=1;continue
    if mode and kind==3 and route is None and all(c['attrs'].get('rowspan','1')=='1' and c['attrs'].get('colspan','1')=='1' for c in row['cells']) and (v in (['↓','↑'],['↓ ↑','↓','↑'],['↑','↓'],['↓ ↑','↑','↓'],['⇓','⇑'],['⇑','⇓'])or mode[1]=='true-header-nm'and v in (['↑ ↓','↓','↑'],['↑ ↓','↑','↓'])):labels=['F' if a in ('↓','⇓') else 'B' for a in v[-2:]];arrow_evidence={'rowIndex':ri,'rawCells':list(v)};stats['headers']+=1;continue
    heading=ROUTE.fullmatch(v[0]) if v else None
    if kind==box['headingRow']:
     if pending is not None:stats['unread']+=1
     route=prev=pending=None;point_location=None
     if heading and mode and labels and len(v)==2:route=heading[1];route_title=list(v);routes.add(route)
     elif v and flat(v[0]) not in ('ROUTEDESIGNATOR','ROUTEDESIGNATOR{RNPTYPE}','DÉSIGNATIONDELAROUTE{RNP}'):stats['unread']+=1
     else:stats['headers']+=1
     continue
    if route and kind==2:
     spelling=([1,1,3,5,1]if mode[0]==10 else[1,1,3,4,1]if mode[0]==9 else[1,1,2,3,1])if box.get('pointLayout')=='by-header'else box['pointSpans']
     pt=point_row(v,row,box['bounds'],spelling,box.get('coordinateFormat','compact'),box.get('headerStyle')=='icao-nm',box.get('pointReference'));remember(pt)
     if prev and pt and pending:
      if prev['id']!=pt['id'] and abs(nm(prev,pt)-pending['nm'])<=max(.25,pending['nm']*.02):
       if len(segments)>=core.MAX_SEGMENTS:raise Refusal('too-many-objects','HTML segment bound')
       source={**pending.pop('htmlSource'),'pointRows':[point_location,ri],'routeHeading':route_title,'tableRemarks':notes}
       segment={'route':route,'a':prev,'b':pt,'page':None,**pending,'htmlSource':source}
       retained.add(segment);segments.append(segment)
      else:stats['distance_rejected']+=1
     elif prev or pt is None:stats['unread']+=1
     prev,pending,point_location=pt,None,ri
     continue
    if route and kind==3:
     if pending is not None:stats['unread']+=1;prev=None
     pending=None
     if prev is None:stats['unread']+=1;continue
     if not shape(row,mode[0]):stats['unread']+=1;prev=None;continue
     m=re.fullmatch(r'((?:[0-9]{1,4}(?:[.][0-9]{1,2})?|[.][0-9]{1,2}))'+((r'(?: *NM)?'if box.get('headerStyle')=='icao-nm'else'') if mode[1]in ('header-nm','split-header-nm','true-header-nm') else r' *NM' if mode[1]in ('attached-nm','split-track-nm') else ' NM'),v[2])
     if not m or not 0<float(m[1])<=MAX_NM:stats['published_gaps']+=1;prev=None;continue
     lower,upper=bands(v[3 if mode[0]in (7,8)else 4],box.get('verticalStyle','plain'));facts=flow_facts(v,mode[0],mode[1],labels)
     nav=re.fullmatch(r'(?:((?:RNAV|RNP) [1-9][0-9]?)|\(((?:RNAV|RNP) [1-9][0-9]?)\))',v[6]if mode[0]==8 else v[0])
     number=re.fullmatch(r'\(([1-9][0-9]?)\)',v[0])if mode[1]=='split-track-nm'else None
     spec=(nav[1]or nav[2])if nav else 'RNP '+number[1]if number else None
     if box.get('navSpecSource')=='route-title':
      title_spec=re.fullmatch(r'[A-Z]{1,2}[0-9]{1,4}[A-Z]? \(((?:RNAV|RNP) [1-9][0-9]?)\)',route_title[0])
      spec=title_spec[1]if title_spec and (spec is None or spec==title_spec[1])else None
     true_pair=re.fullmatch(r'([0-9]{3})° ([0-9]{3})°',v[1])if mode[1]=='true-header-nm'and arrow_evidence and len(arrow_evidence['rawCells'])==3 and arrow_evidence['rawCells'][0]in ('↓ ↑','↑ ↓')else None
     true_tracks=[int(x)for x in true_pair.groups()]if true_pair and all(int(x)<=360 for x in true_pair.groups())else []
     if true_tracks and arrow_evidence['rawCells'][0]=='↑ ↓':true_tracks.reverse()
     pending={'navSpec':spec,'nm':float(m[1]),'lower':lower,'upper':upper,'trueTracks':true_tracks,'remarks':v[-1],'incomplete':([]if true_tracks else['track'])+['availability','aircraft-eligibility','other-published-constraints']+(['reference-only-source']if box.get('sourceUse')=='reference-only'else[])+(['point-reference-units']if box.get('pointReference')=='untyped-reference'else[])+(['horizontal-accuracy-unverified']if box.get('datumStatement')in ('airspace-wgs84','survey-wgs84')else[])+(['navigation-specification']if box.get('headerStyle')=='icao-nm'and spec is None else[])+(['vertical-limits'] if lower is None else [])+([] if facts.get('dir') else ['direction']),**facts,'htmlSource':{'memberIndex':member,'tableIndex':ti,'rowIndex':ri,'rawCells':list(v),'verticalReference':'published-text-only','header':header_evidence,'directionHeader':arrow_evidence,'distanceUnit':{'unit':'NM','basis':'same-table-header' if mode[1]in ('header-nm','split-header-nm','true-header-nm') else 'own-cell','column':2,'raw':v[2]}}}
     continue
    if len(v)==1 and v[0] in notes:continue
    if route and any(v):stats['unread']+=1;prev=pending=None
    elif any(v):stats['headers']+=1
   if pending is not None:stats['unread']+=1
 points,kept=registry.settle(segments);points=[{k:p[k] for k in ('id','lat','lon','remarks')} for p in points];by={p['id']:p for p in points}
 for s in kept:s['a'],s['b']=by[s['a']['id']],by[s['b']['id']]
 stats.update(routes=len(routes),conflicting_points=len(registry.conflicts),precision_reconciled=len(registry.reconciled),unjoined=stats['unread']+stats['distance_rejected']+stats['published_gaps']+len(segments)-len(kept))
 result={'points':points,'segments':kept,'extra':EXTRA,'stats':stats}
 if len(json.dumps(result,ensure_ascii=False,separators=(',',':')))>MAX_OUTPUT:raise Refusal('too-many-objects','HTML result JSON bound')
 return result
