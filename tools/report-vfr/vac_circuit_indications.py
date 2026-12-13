"""Pure final-turn indications associated with the same source diagram axes.
READS: in-memory native path/arrow/axis observations of ONE supplied VAC page.
WRITES: none; returns source facts for data/sia/vac/<ICAO>.json assembly.
No external reader product, base, file, process, network or host clock.
"""
import json,re
from vac_runway_axes import associate
MAX_ROWS=32
MAX_BENDS=256
MAX_OUTPUT=128000

def read(traces,axes,*,icao,kind,existing=()):
 if not isinstance(icao,str) or not re.fullmatch('[A-Z]{4}',icao) or kind not in ('VAC','VACH'):raise ValueError('native indication identity')
 if not isinstance(traces,dict) or not isinstance(axes,dict) or any(traces.get(k)!=axes.get(k) for k in ('sha256','page')):raise ValueError('native indication foreign source')
 sha=traces.get('sha256');page=traces.get('page')
 if not isinstance(sha,str) or not re.fullmatch('[a-f0-9]{64}',sha) or type(page)is not int or not 1<=page<=2000:raise ValueError('native indication source')
 if not isinstance(existing,(list,tuple)) or len(existing)>MAX_ROWS:raise ValueError('native existing rows bound')
 for r in existing:
  if not isinstance(r,dict) or not isinstance(r.get('runway'),str) or not re.fullmatch(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?',r['runway']) or r.get('hand') not in ('MG','MD') or r.get('sha256')!=sha or r.get('page')!=page:raise ValueError('native existing foreign source')
 fragments=traces.get('fragments',[]);bends=traces.get('directedBends',[])
 if not isinstance(fragments,list) or len(fragments)>512 or not isinstance(bends,list) or len(bends)>MAX_BENDS:raise ValueError('native indication input bound')
 by_fragment={f['id']:f for f in fragments};associations=associate(traces.get('arrows',[]),axes);by_arrow={r['arrowRef']:r for r in associations};axis_indexes={id(a):i for i,a in enumerate(axes['axes'])}
 out={'schema':1,'sha256':sha,'page':page,'rows':[],'candidates':[],'rejected':[],'stats':{'bends':len(bends),'candidates':0,'rows':0,'rejected':0},'requiresReview':True};used=len(json.dumps(out,separators=(',',':')))
 def append(key,value):
  nonlocal used
  used+=len(json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':')))+bool(out[key])
  if used>MAX_OUTPUT:raise ValueError('native indication output bound')
  out[key].append(value)
 groups={};seen=set();old={(r['runway'],r['hand']) for r in existing}
 for bend in bends:
  if not isinstance(bend,dict) or bend.get('sha256')!=sha or bend.get('page')!=page or bend.get('fragment') not in by_fragment or bend.get('hand') not in ('MG','MD') or bend.get('family') not in ('final-turn','return-bend','loop-fragment'):raise ValueError('native bend values')
  key=(bend['arrowRef'],bend['fragment'],bend['hand'],bend['family'])
  if key in seen:raise ValueError('duplicate native bend')
  seen.add(key)
  matched=by_arrow.get(bend['arrowRef']);axis=matched['axis'] if matched else None;names=axis['runways'] if axis else []
  append('candidates',{'runways':list(names),'hand':bend['hand'],'family':bend['family'],'fragment':bend['fragment'],'viaFragments':bend['viaFragments'],'arrowRef':bend['arrowRef'],'axis':axis_indexes[id(axis)] if axis else None,'reason':matched['reason'] if matched else 'runway-arrow-unresolved','requiresReview':True,'unread':['conditions-unread','circuit-geometry-unread','runway-base-crosscheck-pending']})
  if bend['family']=='final-turn' and len(names)==1:groups.setdefault((names[0],bend['hand']),[]).append((bend,axis))
 for (runway,hand),group in sorted(groups.items()):
  if (runway,hand) in old:continue
  unique={b['fragment']:b for b,_ in group};b,axis=group[0];f=by_fragment[b['fragment']]
  if not any(r['runway']==runway and r['source'] is not None for r in axis.get('runwayEvidence',[])):
   append('rejected',{'runway':runway,'hand':hand,'reason':'runway-source-position-unread','fragmentCount':len(unique)});continue
  if len(unique)>32 or len(f['commands'])>32 or len(out['rows'])+len(existing)>=MAX_ROWS:
   append('rejected',{'runway':runway,'hand':hand,'reason':'native-indication-bound','fragmentCount':len(unique)});continue
  append('rows',{'id':f'{icao}:{runway}:{hand}:auto-native-p{page}','runway':runway,'hand':hand,'altitudeFt':None,'heightFt':None,'altitudeReference':None,'heightReference':None,'chartKind':kind,'page':page,'sha256':sha,'handMethod':'published_final_turn_glyph','status':'check','requiresReview':True,'unread':['altitude-unassigned','conditions-unread','circuit-geometry-unread','runway-base-crosscheck-pending'],
   'source':{'sha256':sha,'page':page,'arrowRef':b['arrowRef'],'turnRef':f['objectRef'],'turnRefs':sorted(unique),'shaftRefs':b['viaFragments'],'turnPath':f['commands'],'diagramAxisPdfXY':axis['diagramPdfXY'],'stripRefs':axis['stripRefs'],'headingEvidence':axis['headingEvidence'],'runwayAssociation':axis['association'],'runwayEvidence':axis['runwayEvidence']}})
 out['stats'].update(rows=len(out['rows']),candidates=len(out['candidates']),rejected=len(out['rejected']))
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('native indication output bound')
 return out
