"""Pure arrow-qualified native VFR en-route chart facts.
READS: same-original native PDF commands, decoded words and an explicit source crop.
WRITES: none; returns source facts for AeroDB assembly, no installation.
No base, old output, network, clock, country/file dispatch or inferred georeference.
"""
import json,math,re,unicodedata
from datetime import date
from vfr_circuit_vectors import validate_native,native_segments
from vac_trace_geometry import native_dart
READER={'name':'enr_vfr_chart','version':1,'schema':1}
MAX_ROUTES=256
MAX_WORK=250000
MAX_OUTPUT=2000000
MONTHS=('JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC')

def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.upper()) if not unicodedata.combining(c))
def unit(a,b):
 d=math.dist(a,b)
 return [(b[i]-a[i])/d for i in (0,1)] if d else None

def dart(path):return native_dart(path['commands']) if path['fillRule'] else None

def read(native,words,*,sha256,page,map_box):
 if not isinstance(native,dict) or not isinstance(words,dict):raise ValueError('ENR capture type')
 if not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or type(page)is not int or not 1<=page<=2000:raise ValueError('ENR source identity')
 if native.get('sha256')!=sha256 or native.get('page')!=page or words.get('sha256')!=sha256 or words.get('page')!=page:raise ValueError('ENR foreign source capture')
 try:input_size=len(json.dumps([native,words],ensure_ascii=False,separators=(',',':'),allow_nan=False))
 except (ValueError,TypeError,RecursionError):raise ValueError('ENR source JSON values') from None
 if input_size>8000000:raise ValueError('ENR source JSON bound')
 size,paths,_=validate_native(native)
 if not isinstance(map_box,list) or len(map_box)!=4 or any(type(n)not in (int,float) or not math.isfinite(n) for n in map_box) or not 0<=map_box[0]<map_box[2]<=size[0] or not 0<=map_box[1]<map_box[3]<=size[1]:raise ValueError('ENR source crop')
 rows=words.get('words')
 if not isinstance(rows,list) or len(rows)>4096:raise ValueError('ENR word bound')
 text=[];lines={}
 for w in rows:
  b=w.get('box') if isinstance(w,dict) else None
  if not isinstance(w,dict) or not isinstance(w.get('text'),str) or len(w['text'])>500 or not isinstance(b,list) or len(b)!=4 or any(type(n)not in(int,float) or not math.isfinite(n) or abs(n)>10000 for n in b):raise ValueError('ENR source word')
  text.append(w['text']);lines.setdefault(round(b[3]),[]).append(w)
 joined=' '.join(norm(s)for s in text)
 if 'VFR'not in joined or not ('ITINERAIRES'in joined or 'ROUTES'in joined):raise ValueError('not a labelled VFR route diagram')
 cycle=None;dates=[]
 for row in lines.values():
  s=' '.join(w['text']for w in sorted(row,key=lambda w:w['box'][0]))
  for m in re.finditer(r'\b([0-9]{1,2}) ('+'|'.join(MONTHS)+r') (20[0-9]{2})\b',s):
   dates.append(date(int(m[3]),MONTHS.index(m[2])+1,int(m[1])).isoformat())
 if len(set(dates))==1:cycle=dates[0]
 def inside(p):return map_box[0]<=p[0]<=map_box[2] and map_box[1]<=p[1]<=map_box[3]
 def ink(c):return 'black' if c[3]==255 and max(c[:3])<=40 else 'green' if c[3]==255 and c[1]>80 and c[0]<.6*c[1] and c[2]<.6*c[1] else None
 arrows=[]
 for path in paths:
  observed=dart(path);color=ink(path['fill_rgba'])
  if observed and color and inside(observed[0]):arrows.append((path['object'],color,observed))
  if len(arrows)>256:raise ValueError('ENR arrow count bound')
 result={'reader':dict(READER),'sha256':sha256,'page':page,'cycle':None,'chartRevision':cycle,'mapBoxPdf':list(map_box),'routes':[],'unread':['georeferencing-unqualified','conditions-unread']+([] if cycle else ['cycle-unread']),'requiresReview':True,'stats':{'checks':0,'unanchored':0,'samples':0},'sourceWordsFrame':'PDF points, origin top-left','sourceWords':[{'text':w['text'],'box':list(w['box']),'source':{'sha256':sha256,'page':page,'word':i},'status':'uninterpreted'} for i,w in enumerate(rows)]}
 used=len(json.dumps(result,ensure_ascii=False,separators=(',',':')))
 if used>MAX_OUTPUT:raise ValueError('ENR retained source words bound')
 for path in paths:
  color=ink(path['stroke_rgba'])
  if not path['stroke'] or path['fillRule'] or not 1.2<=path['widthPt']<=1.6 or color is None:continue
  for part,points in enumerate(native_segments(path['commands'],.25)):
   result['stats']['samples']+=len(points)
   if result['stats']['samples']>20000:raise ValueError('ENR source sample bound')
   if len(points)<2 or any(not inside(p)for p in points):continue
   ends=[];evidence=[]
   for endpoint,neighbor,label in ((points[0],points[1],'B'),(points[-1],points[-2],'F')):
    outward=unit(neighbor,endpoint)
    if outward is None:continue
    for ident,c,(tip,base,axis)in arrows:
     result['stats']['checks']+=1
     if result['stats']['checks']>MAX_WORK:raise ValueError('ENR arrow work bound')
     if c==color and math.dist(tip,endpoint)<=math.dist(tip,base)+path['widthPt'] and sum(axis[k]*outward[k]for k in (0,1))>=math.cos(math.radians(15)):
      ends.append(label);evidence.append(ident)
   if not ends:result['stats']['unanchored']+=1;continue
   if len(result['routes'])>=MAX_ROUTES:raise ValueError('ENR route count bound')
   fact={'id':str(path['object'])+':'+str(part),'pointsPdf':points,'coordinateUnits':'PDF points, origin bottom-left','geometry':None,'direction':''.join(k for k in ('F','B')if k in ends),
    'aircraftTypes':['helicopter'] if color=='green' and ('HELICOPTERS'in joined or 'HELICOPTERES'in joined) else ['all'],
    'source':{'sha256':sha256,'page':page,'object':path['object'],'arrows':sorted(set(evidence))},'dashPt':list(path['dashPt']),'strokeRgba':list(path['stroke_rgba']),'strokeWidthPt':path['widthPt'],'conditions':None,'requiresReview':True}
   used+=len(json.dumps(fact,ensure_ascii=False,separators=(',',':')))+bool(result['routes'])
   if used>MAX_OUTPUT:raise ValueError('ENR retained result bound')
   result['routes'].append(fact)
 if len(json.dumps(result,ensure_ascii=False,separators=(',',':'),allow_nan=False))>MAX_OUTPUT:raise ValueError('ENR result bound')
 return result
