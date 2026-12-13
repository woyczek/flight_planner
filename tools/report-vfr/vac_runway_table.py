"""Pure positioned RWY/QFU source-table observations for VAC pages.
READS: positioned text records of the explicitly supplied original page.
WRITES: none; returns source observations for data/sia/vac/<ICAO>.json assembly.
No base, threshold, map projection, previous product, filesystem or clock.
"""
import math,re
MAX_RECORDS=4096
MAX_HEADERS=32
MAX_ROWS=16
MAX_WORDS_PER_CELL=8
MAX_WORK=50000
MAX_OUTPUT_CHARS=64000
_RW=re.compile(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?')
_QFU=re.compile(r'(?:[0-2][0-9]{2}|3[0-5][0-9]|360)[°º]?')
REASONS=('table-header-unread','table-header-ambiguous','row-unread','row-missing-qfu','row-ambiguous','runway-map-unresolved','qfu-reference-unqualified')

def read(records,*,sha256,page):
 if not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or type(page)is not int or not 1<=page<=2000:raise ValueError('runway table identity')
 if not isinstance(records,list) or len(records)>MAX_RECORDS:raise ValueError('runway table record bound')
 clean=[];stats={'records':len(records),'headers':0,'rows':0,'rejected':0,'checks':0}
 for r in records:
  if not isinstance(r,dict) or not isinstance(r.get('text'),str) or not 1<=len(r['text'])<=500 or not all(type(r.get(k)) in (int,float) and abs(r[k])<=10000 and math.isfinite(r[k]) for k in ('x','y')):raise ValueError('runway table record')
  clean.append({'text':' '.join(r['text'].split()),'pdfXY':[r['x'],r['y']],'sha256':sha256,'page':page})
 result={'schema':1,'sha256':sha256,'page':page,'header':None,'rows':[],'rejected':[],'unread':['runway-map-unresolved','qfu-reference-unqualified'],'stats':stats,'requiresReview':True}
 def check():
  stats['checks']+=1
  if stats['checks']>MAX_WORK:raise ValueError('runway table work bound')
 heads={key:[r for r in clean if r['text']==key] for key in ('RWY','QFU')}
 if any(len(v)>MAX_HEADERS for v in heads.values()):raise ValueError('runway table header bound')
 candidates=[]
 for r in heads['RWY']:
  for q in heads['QFU']:
   check()
   if abs(r['pdfXY'][1]-q['pdfXY'][1])<=3 and 10<=q['pdfXY'][0]-r['pdfXY'][0]<=100:candidates.append((r,q))
 stats['headers']=len(candidates)
 if len(candidates)!=1:
  result['unread'].append('table-header-unread' if not candidates else 'table-header-ambiguous');return result
 r,q=candidates[0];rx,ry=r['pdfXY'];qx,qy=q['pdfXY'];result['header']=[r,q];groups=[]
 # Only these two physical source columns are read. Other chart fields are
 # never candidates for an airport/runway identity.
 for word in sorted(clean,key=lambda r:(r['pdfXY'][1],r['pdfXY'][0],r['text'])):
  check();x,y=word['pdfXY']
  if not max(ry,qy)+5<=y<=max(ry,qy)+220:continue
  column=0 if rx-8<=x<qx-4 else 1 if qx-3<=x<=qx+8 else None
  if column is None:continue
  if not groups or y-groups[-1]['y']>2:groups.append({'y':y,'cells':[[],[]]})
  group=groups[-1];group['cells'][column].append(word)
  if len(group['cells'][column])>MAX_WORDS_PER_CELL:raise ValueError('runway table cell word bound')
 last_y=max(ry,qy);seen=set()
 for group in groups:
  check()
  if group['y']-last_y>28:break
  last_y=group['y'];a,b=group['cells'];name=''.join(w['text'] for w in a);value=''.join(w['text'] for w in b)
  # Footer notes cannot extend the table merely by occurring in these columns.
  # Non-row text ends it, while a point-like damaged row is explicitly rejected.
  if not (_RW.fullmatch(name) or _QFU.fullmatch(value) or re.match(r'^[0-9]',name)):break
  reason='row-missing-qfu' if _RW.fullmatch(name) and not b else 'row-ambiguous' if name in seen else 'row-unread'
  if not _RW.fullmatch(name) or not _QFU.fullmatch(value) or name in seen:
   result['rejected'].append({'reason':reason,'source':a+b});stats['rejected']+=1;continue
  if stats['rows']>=MAX_ROWS:raise ValueError('runway table row bound')
  seen.add(name);stats['rows']+=1
  result['rows'].append({'runway':name,'qfuText':value,'qfuValue':int(value.rstrip('°º')),'source':{'runway':a,'qfu':b},'requiresReview':True,'unread':['runway-map-unresolved','qfu-reference-unqualified']})
 if not result['rows']:result['unread'].append('row-unread')
 from json import dumps
 if len(dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT_CHARS:raise ValueError('runway table output bound')
 return result
