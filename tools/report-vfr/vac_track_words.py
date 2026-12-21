"""Pure native-word adapter for VAC/VACH trace metadata, including rotated text.
READS: one explicitly supplied original PDF page and its font resources.
WRITES: none; source evidence for data/sia/vac/<ICAO>.json assembly.
"""
import math,re
from vac_font_labels import decode,font_maps
MAX_WORDS=4096
MAX_FRAMES=512
MAX_DUPLICATE_CHECKS=500000

def read(page,resources,*,sha256,number):
 if not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or type(number)is not int or not 1<=number<=2000:raise ValueError('track word source identity')
 from pdfplumber.utils import extract_words
 chars,stats=decode(page.chars,font_maps(resources))
 frames={};rotated=0;seen={};checks=0
 for c in chars:
  matrix=c.get('matrix')
  if matrix is not None:
   if not isinstance(matrix,(tuple,list)) or len(matrix)!=6 or not all(type(v) in (int,float) and abs(v)<=10000 and math.isfinite(v) for v in matrix):raise ValueError('font character matrix')
  # The same glyph may be painted twice with sub-pixel offsets. Compare nearby
  # cells before word grouping, including across rounding-cell boundaries.
  cell=(math.floor(c['x0']/.05),math.floor(c['top']/.05));duplicate=False
  for dx in (-1,0,1):
   for dy in (-1,0,1):
    for old in seen.get((c['fontname'],c['text'],cell[0]+dx,cell[1]+dy),[]):
     checks+=1
     if checks>MAX_DUPLICATE_CHECKS:raise ValueError('track word comparison bound')
     if all(abs(c[k]-old[k])<=.05 for k in ('x0','x1','top','bottom')) and (c.get('matrix') or ())[:4]==(old.get('matrix') or ())[:4]:duplicate=True;break
    if duplicate:break
   if duplicate:break
  if duplicate:stats['duplicates']+=1;continue
  seen.setdefault((c['fontname'],c['text'],*cell),[]).append(c)
  matrix=c.get('matrix');key='flat';local=c
  if matrix is not None:
   if abs(matrix[1])>1e-5 or abs(matrix[2])>1e-5:
    height=getattr(page,'height',None);advance=c.get('adv');size=c.get('size')
    if not all(type(v) in (int,float) and abs(v)<=10000 and math.isfinite(v) for v in (height,advance,size)) or not 20<=height<=4000 or not 0<=advance<=200 or not 0<size<=100 or math.hypot(matrix[0],matrix[1])<1e-6:raise ValueError('font rotated character values')
    angle=round(math.degrees(math.atan2(-matrix[1],matrix[0])),1);key=(c['fontname'],angle);radians=math.radians(angle);u=(math.cos(radians),math.sin(radians));v=(-u[1],u[0]);origin=(matrix[4],height-matrix[5]);x=sum(a*b for a,b in zip(origin,u));y=sum(a*b for a,b in zip(origin,v));local=dict(c,x0=x,x1=x+advance*math.hypot(matrix[0],matrix[1]),top=y-1,bottom=y,doctop=y-1,upright=True,_native=c);rotated+=1
  if key not in frames and len(frames)>=MAX_FRAMES:raise ValueError('font text frame bound')
  frames.setdefault(key,[]).append(local)

 stats['rotated']=rotated;stats['duplicateComparisons']=checks;result=[]
 for frame in frames.values():
  for w in extract_words(frame,extra_attrs=['fontname'],x_tolerance=2,y_tolerance=.25 if '_native' in frame[0] else 2,return_chars=True):
   if len(result)>=MAX_WORDS or not isinstance(w.get('text'),str) or len(w['text'])>500:raise ValueError('track word bound')
   native=[c.get('_native',c) for c in w['chars']]
   b=[min(c['x0'] for c in native),min(c['top'] for c in native),max(c['x1'] for c in native),max(c['bottom'] for c in native)]
   first=native[0];matrix=first.get('matrix');angle=round(math.degrees(math.atan2(-matrix[1],matrix[0])),1) if matrix else 0
   em=math.hypot(matrix[2],matrix[3]) if matrix else first['bottom']-first['top']
   radians=math.radians(angle);u=(math.cos(radians),math.sin(radians));v=(-u[1],u[0])
   if matrix and all(type(c.get('adv')) in (int,float) for c in native):
    origins=[(c['matrix'][4],page.height-c['matrix'][5]) for c in native]
    xs=[sum(a*b for a,b in zip(o,u)) for o in origins];ys=[sum(a*b for a,b in zip(o,v)) for o in origins]
    advances=[c['adv']*math.hypot(c['matrix'][0],c['matrix'][1]) for c in native]
    layout={'angle':angle,'size':em,'box':[min(xs),min(ys)-em,max(x+a for x,a in zip(xs,advances)),max(ys)]}
   else:layout={'angle':0,'size':em,'box':list(b)}
   result.append({'text':w['text'],'box':b,'layout':layout})
 result.sort(key=lambda w:(w['box'][1],w['box'][0],w['text']))
 return {'sha256':sha256,'page':number,'words':result,'stats':stats}
