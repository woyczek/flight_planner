"""Pure direct point/outbound-leg rows, shared structural Annex adapter.
READS: supplied original HTML members and explicit declaration parameters.
WRITES: none; returns source facts for data/sia/<zone>/<filename>.geojson assembly.
Identity, GEN datum, points, physical spans, direction and budgets reuse public kernels.
"""
import json,re
from aip.common import Refusal,MAX_NM
from aip.html_tables import BlockTables,PointRegistry,grid,nm
from aip.scoped_annex import point
from aip import published_columns as common
import aip_directions as directions

MAX_ROWS=100000
MAX_WORK=16000000
MAX_CELLS=100000
MAX_POINTS=20000
MAX_SEGMENTS=60000
ROUTE=re.compile(r'([A-Z]{1,2}[0-9]{1,4}[A-Z]?)(?: *\( *(RNAV|RNP) *([1-9][0-9]?)\))?')
FIRST='ROUTEDESIGNATOR(RNP/RNAV)NAMEOFSIGNIFICANTPOINTSCOORDINATESRCP/RSPSPECIFICATION'
LAST='REMARKSCONTROLLINGUNITCHANNELLOGONADDRESSSATVOICENUMBERRCP/RSPSPECIFICATIONLIMITATIONS'
CONVENTIONAL=('ROUTEDESIGNATORNAMEOFSIGNIFICANTPOINTSCOORDINATESRCP/RSPSPECIFICATION','TRACKMAGGEODESICDIST(KM)','UPPERLIMITSLOWERLIMITSORMINIMUMALTITUDEAIRSPACECLASSIFICATION','LATERALLIMITS(KM)','DIRECTIONOFCRUISINGLEVELS',LAST)
HEAD_NM=(FIRST,'WAY-POINTIDENTOFVOR/DMEBRG&DSTELEVDMEANTENNA','TRACKMAG↓/↑GEODESICDISTNM','UPPERLIMITSLOWERLIMITSAIRSPACECLASSIFICATION','DIRECTIONOFCRUISINGLEVELS','NAVIGATIONACCURACYREQUIREMENT',LAST)
HEAD=(FIRST,'WAYPOINTVOR/DMEIDBRG&DISTELEVDMEANTENNA','TRACKMAGGEODESICDIST(KM)','UPPERLIMITSLOWERLIMITSAIRSPACECLASSIFICATION','DIRECTIONOFCRUISINGLEVELS','NAVIGATIONACCURACYREQUIREMENTS',LAST)
DELETED={'AmdtDeletedAIRAC','AmdtDeletedNonAIRAC'}

class SourceTables(BlockTables):
 def __init__(self,source,metric=False):
  self.metric=metric;self.captured_cells=0
  super().__init__(source)
 def handle_starttag(self,tag,attrs):
  # The source's closed amendment styles establish deletion, not a text replacement.
  if self.metric:
   from aip.presentation_attrs import cell_attributes
   attrs=cell_attributes(tag,attrs)
  if len(attrs)>24 or len({k for k,v in attrs})!=len(attrs):raise Refusal('bad-values','ambiguous direct source attributes')
  d=dict(attrs)
  if tag in ('td','th')and self.target and self.depth==self.target['depth']and self.row is not None:
   if len(self.row['cells'])>=64:raise Refusal('bad-values','direct row cell bound')
   self.captured_cells+=1
   if self.captured_cells>MAX_CELLS:raise Refusal('too-many-objects','direct captured cell bound')
  deleted=DELETED|{'AmdtDeletedNon-AIRAC'}if self.metric else DELETED
  if any(c.startswith('AmdtDeleted')and c not in deleted for c in d.get('class','').split()):raise Refusal('bad-values','unread amendment deletion style')
  marked=bool(deleted.intersection(d.get('class','').split()))
  metadata=tag=='span'and set(d.get('class','').split())=={'sdParams'}
  if self.metric and not metadata:marked=marked or tag in ('del','s','strike')or 'hidden'in d or bool({'deleted'}.intersection(d.get('class','').split()))or bool(re.search(r'(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden|text-decoration\s*:\s*line-through)\b',d.get('style')or'',re.I))
  if marked:attrs=[(k,v)for k,v in attrs if k!='class']+[('class',d.get('class','')+' deleted')]
  super().handle_starttag(tag,attrs)
  if self.metric and marked and self.cell is not None:self.cell['unqualified']=True
  if self.rows>MAX_ROWS:raise Refusal('too-many-objects','direct captured row bound')

def value(cell):
 return common.cells({'cells':[cell]})[0]if cell else ''

def title(row,metric=False):
 v=common.cells(row)
 if metric and len(v)==3 and [(c['attrs'].get('rowspan','1'),c['attrs'].get('colspan','1'))for c in row['cells']]==[('1','2'),('1','6'),('1','1')]:return re.fullmatch(r'([A-Z]{1,2}[0-9]{1,4}[A-Z]?)(?: *\( *(RNAV|RNP) *([1-9][0-9]?)? *\))?',v[0])
 return ROUTE.fullmatch(v[0])if len(v)in (7,8) and row['cells'][0]['attrs'].get('colspan','1')=='2'and row['cells'][0]['attrs'].get('rowspan','1')=='1' and all(c['attrs'].get('colspan','1')=='1'and (c is row['cells'][-1]or c['attrs'].get('rowspan','1')=='1')for c in row['cells'][1:])else None

def header(row,metric=False):
 v=tuple(common.flat(x)for x in common.cells(row))
 if metric:
  conventional=('ROUTEDESIGNATORNAMEOFSIGNIFICANTPOINTSCOORDINATESRCP/RSPSPECIFICATION','TRACKMAGVORRDL↓/↑DIST(COP)','UPPERLIMITSLOWERLIMITSMINIMUMALTITUDEAIRSPACECLASSIFICATION','LATERALLIMITSKM','DIRECTIONOFCRUISINGLEVELS','NAVIGATIONACCURACYREQUIREMENT',LAST)
  rnav=(FIRST,'WAY-POINTIDENTOFVOR/DMEBRG&DISTELEVDMEANTENNA','GEODESICDISTKM','UPPERLIMITSLOWERLIMITSAIRSPACECLASSIFICATION','DIRECTIONOFCRUISINGLEVELS','NAVIGATIONACCURACYREQUIREMENT',LAST)
  spans=[('2','2'),('2','1'),('2','1'),('2','1'),('1','2'),('2','1'),('2','1')]
  if v in (conventional,rnav)and [(c['attrs'].get('rowspan','1'),c['attrs'].get('colspan','1'))for c in row['cells']]==spans:return 9,'KM','combined'if v==conventional else'geodesic'
  return None
 if v not in (HEAD,CONVENTIONAL,HEAD_NM):return None
 count=8 if v==CONVENTIONAL else 9
 spans=[('2','2'),('2','1'),('2','1'),('2','1'),('1','2'),('2','1'),('2','1')]
 if count==8:spans=spans[:4]+[('1','2'),('2','1')]
 if [(c['attrs'].get('rowspan','1'),c['attrs'].get('colspan','1'))for c in row['cells']]!=spans:return None
 return count,'NM'if v==HEAD_NM else'KM'

def distance(text,unit):
 m=re.fullmatch(r'([0-9]{3}(?:[.][0-9]{1,2})? *°|-) */ *([0-9]{3}(?:[.][0-9]{1,2})? *°|-) +([0-9]{1,5}(?:[.][0-9]{1,2})?)',text)
 if not m:return None
 tracks={k:float(v.replace('°','').strip())for k,v in zip(('F','B'),m.groups()[:2])if v!='-'}
 if any(n>360 for n in tracks.values()):return None
 n=float(m[3])/1.852 if unit=='KM'else float(m[3])
 if not 0<n<=MAX_NM:return None
 return n,tracks

def band(text):
 m=re.fullmatch(r'([0-9]{1,5}) M MSL ([0-9]{1,5}) M MSL Class: ([A-G])',text)
 if not m:
  feet=re.fullmatch(r'FL *([0-9]{2,3}) ([0-9]{3,5}) FT(?: MSL| ALT)?(?: NIL| Class: [A-G])?',text)
  if feet and 0<=int(feet[2])<=int(feet[1])*100<=100000:return int(feet[2]),int(feet[1])*100
  return None,None
 upper,lower=int(m[1])/0.3048,int(m[2])/0.3048
 return (lower,upper)if 0<=lower<=upper<=100000 else(None,None)

def metric_distance(text,variant):
 if variant=='geodesic':
  m=re.fullmatch(r'([0-9]{1,5}(?:[.][0-9]{1,2})?)',text);tracks=[]
 else:
  m=re.fullmatch(r'([0-9]{3}) *° T */ *([0-9]{3}) *° T +([0-9]{1,5}(?:[.][0-9]{1,2})?) KM',text)
  tracks=[int(m[1]),int(m[2])]if m else[]
 if not m:return None
 n=float(m[1]if variant=='geodesic'else m[3])/1.852
 return (n,tracks)if 0<n<=MAX_NM and all(v<=360 for v in tracks)else None

def metric_band(text):
 m=re.fullmatch(r'FL *([0-9]{2,3}) FL *([0-9]{2,3})(?: [0-9]{1,5} M)? Class: [A-G]',text)
 if m and int(m[2])<=int(m[1]):return int(m[2])*100,int(m[1])*100
 return None,None

def read(members,profile):
 if not isinstance(members,dict)or not isinstance(profile,dict)or not isinstance(profile.get('layout'),dict):raise Refusal('bad-values','direct supplied members and declaration required')
 common.identify(members,profile);box=common.layout(profile)
 if box.get('tableStyle')!='direct-rows' or box['headingRow']!=1 or any(n not in (8,9)for n in box['publishedColumns']):raise Refusal('bad-values','closed direct-row declaration required')
 metric=box.get('directVariant')=='metric-columns'
 registry=PointRegistry();segments=[];routes=set();budget=common.RetainedBudget();remembered={};stats={'rows':0,'unread':0,'distance_rejected':0,'published_gaps':0,'headers':0,'cells':0,'expanded_characters':0}
 def tables(source):
  for table in SourceTables(source,metric).tables:
   stats['rows']+=len(table['rows']);stats['cells']+=sum(len(r['cells'])for r in table['rows'])
   if stats['cells']>MAX_CELLS:raise Refusal('too-many-objects','direct cumulative cell bound')
   if stats['rows']>MAX_ROWS:raise Refusal('too-many-objects','direct-row count bound')
   yield table
 def remember(p):
  if not p:return
  if p['id']not in registry.points and len(registry.points)>=MAX_POINTS:raise Refusal('too-many-objects','direct point bound')
  size=len(json.dumps(p,ensure_ascii=False,separators=(',',':')));old=remembered.get(p['id'],0)
  if size>old:
   if budget.used+size-old>common.MAX_OUTPUT:raise Refusal('too-many-objects','direct retained point bound')
   budget.used+=size-old;remembered[p['id']]=size
  registry.remember(p)
 for table in tables(members['points']):
  rows=[r for r in table['rows']if not r['deleted']]
  if not rows or common.cells(rows[0])not in (['Name-code designator','Co-ordinates','ATS route or other route'],['Name-code designator','Co-ordinates','ATS route or other route','Remarks, including supplementary definition of positions where required']):
   if 'ENR-table'in table['attrs'].get('class','').split():stats['unread']+=sum(bool(common.cells(r))for r in rows)
   continue
  for row in rows[1:]:
   v=common.cells(row)
   if metric and any(c.get('unqualified')for c in row['cells'][:2]):stats['unread']+=1;continue
   if v in (['1','2','3'],['1','2','3','4']):stats['headers']+=1;continue
   p=point(v[0]+' '+v[1],box['bounds'])if len(v)in (3,4)and not re.search(r'\b(?:1909|spheroid|datum)\b',' '.join(v),re.I)else None
   if not p:stats['unread']+=1
   else:p['remarks']='; '.join(v[2:]);remember(p)
 pages=members['routes'];pages=[pages]if isinstance(pages,str)else pages
 for mi,page in enumerate(pages):
  preceding=None
  for ti,table in enumerate(tables(page)):
   if table['attrs'].get('fmname')!='ENR.TABLE':continue
   rows=[r for r in table['rows']if not r['deleted']]
   candidate=header(rows[0],metric)if rows else None
   if metric and any(c.get('unqualified')for row in rows[:3]for c in row['cells']):candidate=None
   if candidate and len(rows)>=4 and common.cells(rows[1])==['Odd','Even']and common.cells(rows[2])==[str(i)for i in range(1,candidate[0]-1)]:
    mode=candidate;start=3;preceding={'mode':mode,'tableIndex':ti,'header':common.cells(rows[0])}
   elif rows and preceding and title(rows[0],metric)and len(rows[0]['cells'])==preceding['mode'][0]-1:
    mode=preceding['mode'];start=0
   else:
    stats['unread']+=sum(bool(common.cells(r))for r in rows);preceding=None;continue
   count,unit=mode[:2];variant=mode[2]if len(mode)>2 else None
   if count not in box['publishedColumns']:stats['unread']+=len(rows);continue
   row_numbers={id(r):ri for ri,r in enumerate(table['rows'])}
   owners={id(c):{'rowIndex':ri,'columnIndex':ci}for ri,r in enumerate(table['rows'])for ci,c in enumerate(r['cells'])};route=nav=previous=pending=None;route_remarks=''
   normalized={id(c):value(c)for source_row in table['rows']for c in source_row['cells']}
   deleted_prefix=[0]
   for source_row in table['rows']:deleted_prefix.append(deleted_prefix[-1]+bool(source_row['deleted']))
   ambiguous_owners=set()
   for source_row in table['rows']:
    for c in source_row['cells']:
     try:down=int(c['attrs'].get('rowspan','1'))
     except ValueError:raise Refusal('bad-values','direct span syntax')from None
     if not 1<=down<=10000:raise Refusal('bad-values','direct span bound')
     begin=owners[id(c)]['rowIndex'];end=begin+down
     if c.get('unqualified')or end>len(table['rows'])or deleted_prefix[end]!=deleted_prefix[begin]:ambiguous_owners.add(id(c))
   try:
    for row,expanded in grid(rows[start:],reset=lambda r:title(r,metric)is not None):
     match=title(row,metric)
     if match and metric and row['cells'][0].get('unqualified'):stats['unread']+=1;route=previous=pending=None;continue
     if match:
      if pending:stats['unread']+=1
      route,nav,previous,pending=match[1],match[2]+' '+match[3]if match[2]and match[3]else None,None,None;routes.add(route);route_remarks='; '.join(common.cells(row)[1:])if metric else common.cells(row)[-1];stats['headers']+=1;continue
     if route is None or len(expanded)!=count or any(c is None for c in expanded):stats['unread']+=1;previous=pending=None;continue
     physical=[normalized[id(c)]for c in expanded]
     stats['expanded_characters']+=sum(map(len,physical))
     if stats['expanded_characters']>MAX_WORK:raise Refusal('too-many-objects','direct expanded text work bound')
     v=physical if count==9 else physical[:2]+['']+physical[2:4]+physical[5:7]+['']+physical[7:]
     if variant=='combined':v=physical[:2]+['',physical[2],physical[3]]+physical[5:]
     own=(0,1,2)if variant=='combined'else(0,1,3)if count==9 else(0,1,2)
     if expanded[0]is expanded[1]or metric and any(id(expanded[c])in ambiguous_owners for c in own)or any(expanded[c]['attrs'].get('colspan','1')!='1'or expanded[c]['attrs'].get('rowspan','1')!='1'or owners[id(expanded[c])]['rowIndex']!=row_numbers[id(row)]for c in own):stats['unread']+=1;previous=pending=None;route=None;continue
     p=point(v[1],box['bounds'])if not re.search(r'\b(?:1909|spheroid|datum)\b',' '.join(v),re.I)else None;remember(p)
     if previous and p and pending:
      if previous['id']!=p['id']and abs(nm(previous,p)-pending['nm'])<=max(.25,pending['nm']*.02):
       if len(segments)>=MAX_SEGMENTS:raise Refusal('too-many-objects','direct segment bound')
       s={'route':route,'a':previous,'b':p,'page':None,**pending};s['htmlSource']['pointRows'].append(owners[id(expanded[1])]['rowIndex']);budget.add(s);segments.append(s)
      else:stats['distance_rejected']+=1
     elif p is None:stats['unread']+=1
     previous,pending=p,None
     if not v[3]:continue
     measured=metric_distance(v[3],variant)if variant else distance(v[3],unit)
     if p is None or measured is None:stats['published_gaps']+=1;previous=None;continue
     ambiguous=[c for c in range(count)if id(expanded[c])in ambiguous_owners]
     lower,upper=(metric_band(v[4])if variant else band(v[4]))if (3 if variant=='combined'else 4 if count==9 else 3)not in ambiguous else(None,None)
     flow=directions.columns((['UNREAD','UNREAD']if metric and {5,6}.intersection(ambiguous)else[v[5]if 5 not in ambiguous else'',v[6]if 6 not in ambiguous else'']),{'mode':'arrows-by-series','columns':{'odd':0,'even':1}})
     if 'levelDirections'in flow:flow['levelDirections']={k:flow['levelDirections'][k]for k in sorted(flow['levelDirections'])}
     pending={'nm':measured[0],'trk':None,'lower':lower,'upper':upper,'navSpec':nav,'magneticTracksByDirection':measured[1],'remarks':v[8],'incomplete':['track-reference','availability','aircraft-eligibility','other-published-constraints']+(['horizontal-datum-exceptions']if box.get('datumStatement')=='conditional-wgs84'else[])+([]if ' M MSL 'in v[4]or ' FT MSL'in v[4]else['vertical-reference'])+(['vertical-limits']if lower is None else[])+([]if flow.get('dir')else['direction'])+([]if nav else['navigation-specification']),**flow,'htmlSource':{'memberIndex':mi,'tableIndex':ti,'pointRows':[owners[id(expanded[1])]['rowIndex']],'rawCells':physical,'physicalOwners':[owners[id(c)]for c in expanded],'ambiguousDeletedRowSpans':ambiguous,'distanceUnit':{'unit':unit,'basis':'same-table-header','column':2 if variant=='combined'else 3 if count==9 else 2,'raw':v[3]},'header':list(preceding['header']),'headerTableIndex':preceding['tableIndex'],'routeRemarks':route_remarks,'navigationAccuracy':v[7],'beaconReference':v[2],'lateralLimits':physical[4]if count==8 else None}}
     if variant:pending['trueTracks']=measured[1];pending['magneticTracksByDirection']={}
   except ValueError:raise Refusal('bad-values','invalid direct-row physical span')from None
   if pending:stats['unread']+=1
 points,kept=registry.settle(segments);points=[{k:p[k]for k in ('id','lat','lon','remarks')}for p in points];by={p['id']:p for p in points}
 for s in kept:s['a'],s['b']=by[s['a']['id']],by[s['b']['id']]
 stats.update(routes=len(routes),conflicting_points=len(registry.conflicts),precision_reconciled=len(registry.reconciled),unjoined=stats['unread']+stats['distance_rejected']+stats['published_gaps']+len(segments)-len(kept));result={'points':points,'segments':kept,'extra':(('nm','navSpec','trueTracks','magneticTracksByDirection','incomplete','remarks','htmlSource')if metric else('nm','navSpec','magneticTracksByDirection','incomplete','remarks','htmlSource')),'stats':stats}
 if len(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':')))>common.MAX_OUTPUT:raise Refusal('too-many-objects','direct result bound')
 return result
