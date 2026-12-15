"""Pure family-scoped source hand summaries; no global hand from mixed categories.
READS: current original's page hand/style/category observations only.
WRITES: none. PRODUCT FAMILY (assembler only): data/sia/vac/<ICAO>.json
No IO, product/base/previous output, clock, airport dispatch or inferred category.
"""
import json,re
SCHEMA=1
MAX_PAGES=400
MAX_ROWS=512
MAX_ROLES=8192
MAX_CHECKS=20000
MAX_OUTPUT=1500000
FAMILIES={'powered-aircraft','glider','helicopter','towing','unknown'}

def read(pages,*,sha256,kind):
 if not isinstance(pages,list) or len(pages)>MAX_PAGES or not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or kind not in ('VAC','VACH'):raise ValueError('family direction source')
 out={'schema':SCHEMA,'sha256':sha256,'chartKind':kind,'runways':[],'stats':{'pages':len(pages),'indications':0,'roles':0,'checks':0},'requiresReview':True,'unread':['complete-family-coverage-unread','operational-use-unqualified','runway-base-crosscheck-pending']}
 def check():
  out['stats']['checks']+=1
  if out['stats']['checks']>MAX_CHECKS:raise ValueError('family direction work bound')
 groups={};seen=set()
 for p in pages:
  check();number=p.get('pdfPage') if isinstance(p,dict) else None
  if type(number)is not int or not 1<=number<=2000 or number in seen or not isinstance(p.get('circuits'),list) or len(p['circuits'])>32:raise ValueError('family direction page')
  seen.add(number);report=p.get('traceRoleEvidence',{});roles=report.get('rows',[])
  if not isinstance(roles,list) or len(roles)>1536 or roles and (report.get('sha256')!=sha256 or report.get('page')!=number or report.get('chartKind')!=kind):raise ValueError('family direction role source')
  byref={}
  for r in roles:
   check();out['stats']['roles']+=1
   if out['stats']['roles']>MAX_ROLES:raise ValueError('family direction role bound')
   if not isinstance(r,dict) or not isinstance(r.get('fragment'),str) or not re.fullmatch('[CL][0-9]{1,6}:[0-9]{1,4}',r['fragment']) or not isinstance(r.get('family'),str) or r.get('family') not in FAMILIES or r.get('style') not in ('solid','dashed','dash-dot','unread') or r.get('role') not in ('circuit','alternative-circuit','departure','category-specific','unknown'):raise ValueError('family direction role')
   if r['fragment'] in byref:raise ValueError('family direction duplicate fragment')
   byref[r['fragment']]=r
  bindings={};forward=p.get('forwardCategoryEvidence')
  if forward is not None:
   if not isinstance(forward,dict) or any(forward.get(k)!=v for k,v in (('sha256',sha256),('page',number),('chartKind',kind))) or not isinstance(forward.get('rows'),list) or len(forward['rows'])>64:raise ValueError('family direction forward source')
   for bound in forward['rows']:
    check()
    if not isinstance(bound,dict) or not isinstance(bound.get('runway'),str) or not re.fullmatch(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?',bound['runway']) or bound.get('hand') not in ('MG','MD') or not isinstance(bound.get('family'),str) or bound.get('family') not in FAMILIES-{'unknown'} or not isinstance(bound.get('fragment'),str) or bound.get('fragment') not in byref or not isinstance(bound.get('source'),dict) or any(bound['source'].get(k)!=v for k,v in (('sha256',sha256),('page',number),('chartKind',kind))):raise ValueError('family direction forward binding')
    bindings.setdefault((bound['runway'],bound['hand'],bound['fragment']),set()).add(bound['family'])
  conventions={};report=p.get('drawingConventionEvidence')
  if report is not None:
   if not isinstance(report,dict) or any(report.get(k)!=v for k,v in (('sha256',sha256),('page',number),('chartKind',kind))) or report.get('convention') not in (None,'circuit-strokes-v1') or not isinstance(report.get('rows'),list) or len(report['rows'])>128:raise ValueError('family direction convention source')
   if report['rows'] and report['convention'] is None:raise ValueError('family direction undeclared convention')
   for bound in report['rows']:
    check()
    if not isinstance(bound,dict) or not isinstance(bound.get('runway'),str) or not re.fullmatch(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?',bound['runway']) or bound.get('hand') not in ('MG','MD') or bound.get('family') not in ('powered-aircraft','glider') or not isinstance(bound.get('fragment'),str) or bound['fragment'] not in byref or not isinstance(bound.get('source'),dict) or any(bound['source'].get(k)!=v for k,v in (('sha256',sha256),('page',number),('chartKind',kind),('convention',report['convention']))):raise ValueError('family direction convention binding')
    conventions.setdefault((bound['runway'],bound['hand'],bound['fragment']),set()).add(bound['family'])
  for row in p['circuits']:
   check();out['stats']['indications']+=1
   if out['stats']['indications']>MAX_ROWS:raise ValueError('family direction indication bound')
   if not isinstance(row,dict) or row.get('sha256')!=sha256 or row.get('page')!=number or row.get('chartKind')!=kind or not isinstance(row.get('runway'),str) or not re.fullmatch(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?',row['runway']) or row.get('hand') not in ('MG','MD'):raise ValueError('family direction hand source')
   s=row.get('source',{})
   if not isinstance(s,dict) or row.get('id') is not None and (not isinstance(row['id'],str) or len(row['id'])>128):raise ValueError('family direction source row')
   turns=s.get('turnRefs',[]) or [s.get('turnRef')];paths=s.get('paths',[])
   if not isinstance(s,dict) or not isinstance(turns,list) or len(turns)>512 or not isinstance(paths,list) or len(paths)>512:raise ValueError('family direction paths')
   refs=set();turnrefs=set()
   for ref in turns:
    check()
    if ref is None:continue
    if not isinstance(ref,str) or not re.fullmatch('[CL][0-9]{1,6}(?::[0-9]{1,4})?',ref):raise ValueError('family direction turn')
    turnrefs.add(ref)
   for path in paths:
    check()
    if isinstance(path,dict) and isinstance(path.get('fragment'),str):refs.add(path['fragment'])
   matched=[];turnstyles=set();families=set()
   for ref,r in byref.items():
    check();is_turn=ref in turnrefs or ref.split(':')[0] in turnrefs
    if is_turn or ref in refs:
     matched.append(ref)
     if r['family']!='unknown' and r['role']!='departure':families.add(r['family'])
     if is_turn:
      turnstyles.add(r['style']);families.update(bindings.get((row['runway'],row['hand'],ref),()))
   if not families:
    for ref in matched:
     check()
     if ref in turnrefs or ref.split(':')[0] in turnrefs:families.update(conventions.get((row['runway'],row['hand'],ref),()))
   family=next(iter(families)) if len(families)==1 else 'unknown';style=next(iter(turnstyles)) if len(turnstyles)==1 else 'unread'
   evidence={'sha256':sha256,'page':number,'runway':row['runway'],'observedHand':row['hand'],'family':family,'turnStyle':style,'fragments':sorted(matched),'sourceRowId':row.get('id'),'sourceOnly':True}
   groups.setdefault(row['runway'],[]).append(evidence)
  typed=p.get('pictogramDirectionEvidence')
  if typed is not None:
   if not isinstance(typed,dict) or typed.get('sha256')!=sha256 or typed.get('page')!=number or not isinstance(typed.get('observations'),list) or len(typed['observations'])>32:raise ValueError('family direction pictogram source')
   symbol_ids=set()
   for row in typed['observations']:
    check();out['stats']['indications']+=1
    if out['stats']['indications']>MAX_ROWS:raise ValueError('family direction indication bound')
    if not isinstance(row,dict) or row.get('aircraftKind') not in ('fixed-wing','rotorcraft') or row.get('hand') not in ('MG','MD') or not isinstance(row.get('runway'),str) or not re.fullmatch(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?',row['runway']) or row.get('handMethod')!='published_aircraft_pictogram' or row.get('ink')!=('black' if row['aircraftKind']=='fixed-wing' else 'green') or not isinstance(row.get('symbolId'),str) or not re.fullmatch('[CL][0-9]{1,6}',row['symbolId']) or row['symbolId'] in symbol_ids or not isinstance(row.get('paths'),list) or len(row['paths'])!=2 or not isinstance(row.get('sourceAxis'),dict) or row['sourceAxis'].get('runways')!=[row['runway']]:raise ValueError('family direction pictogram observation')
    symbol_ids.add(row['symbolId']);refs=[]
    for path in row['paths']:
     check()
     if not isinstance(path,dict) or not isinstance(path.get('fragment'),str) or not re.fullmatch('[CL][0-9]{1,6}:[0-9]{1,4}',path['fragment']):raise ValueError('family direction pictogram path')
     refs.append(path['fragment'])
    if refs[0]==refs[1]:raise ValueError('family direction pictogram duplicate path')
    family='powered-aircraft' if row['aircraftKind']=='fixed-wing' else 'helicopter';role=byref.get(refs[-1]);style=role['style'] if role is not None else 'unread'
    groups.setdefault(row['runway'],[]).append({'sha256':sha256,'page':number,'runway':row['runway'],'observedHand':row['hand'],'family':family,'turnStyle':style,'fragments':refs,'sourceRowId':'pictogram:'+row['symbolId'],'sourceOnly':True})
 for runway,evidence in sorted(groups.items()):
  check();families=[]
  for family in sorted({e['family'] for e in evidence}):
   es=[e for e in evidence if e['family']==family];hands=sorted({e['observedHand'] for e in es});solid={e['observedHand'] for e in es if e['turnStyle']=='solid'};dashed={e['observedHand'] for e in es if e['turnStyle']=='dashed'};preferred=None
   if family in ('powered-aircraft','helicopter') and len(solid)==len(dashed)==1 and solid!=dashed and len({e['page'] for e in es})==1:preferred=next(iter(solid))
   families.append({'family':family,'reason':'detecteur-en-echec' if family=='unknown' else None,'observedHands':hands,'sourceVerdict':'doute' if family=='unknown' else 'deux-mains' if len(hands)==2 else 'main-gauche' if hands==['MG'] else 'main-droite','preferredHand':preferred,'preferenceBasis':'same-family-main-and-alternative' if preferred else None,'evidence':es,'requiresReview':True})
  hands=sorted({e['observedHand'] for e in evidence});primary=[e for e in evidence if e['turnStyle']=='solid' and e['family']!='unknown'];other=[e for e in evidence if e['turnStyle']=='dashed'];candidate=None
  if len({e['observedHand'] for e in primary})==1 and other and len({e['page'] for e in primary+other})==1 and all(e['observedHand']!=primary[0]['observedHand'] for e in other):candidate={'hand':primary[0]['observedHand'],'status':'conditional','missing':['alternate-family-binding']} if any(e['family']=='unknown' for e in other) else None
  out['runways'].append({'runway':runway,'verdict':'doute','reason':'detecteur-en-echec','unread':['aircraft-family-unread' if any(e['family']=='unknown' for e in evidence) else 'complete-circuit-unqualified'],'observedHands':hands,'preferredHand':None,'families':families,'candidatePreference':candidate,'requiresReview':True})
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('family direction output bound')
 return out
