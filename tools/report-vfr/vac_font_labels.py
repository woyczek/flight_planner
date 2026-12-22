"""Bounded source font decoding for native VAC runway/heading observations.
READS: supplied PDF font resources and original native character dictionaries.
WRITES: none; returns source observations for data/sia/vac/<ICAO>.json assembly.
No file, network, base, prior product or clock is consulted.
"""
import math,re
MAX_RESOURCES=128
MAX_DEPTH=8
MAX_FONTS=64
MAX_DIFFERENCES=512
MAX_CHARS=12000
MAX_LABELS=256
_NAMES={name:str(i) for i,name in enumerate(('zero','one','two','three','four','five','six','seven','eight','nine'))}
_NAMES.update(degree='°',ordmasculine='º',space=' ',period='.',hyphen='-',slash='/',quotesingle="'",quotedbl='"')
_MT=re.compile(r'/MT([0-9]{1,3})')
_CID=re.compile(r'\(cid:([0-9]{1,5})\)')
_LABEL=re.compile(r'(?:RWY|QFU|(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?|(?:[0-2][0-9]{2}|3[0-5][0-9]|360)[°º])')

def _object(value):return value.get_object() if hasattr(value,'get_object') else value

def _glyph(value):
 m=_MT.fullmatch(value)
 if m:
  n=int(m[1])
  if not 32<=n<=255:return None
  try:return bytes([n]).decode('cp1252')
  except UnicodeDecodeError:return None
 name=value.removeprefix('/')
 return _NAMES.get(name,name if len(name)==1 and name.isascii() and name.isalpha() else None)

def font_maps(resources):
 """Only explicit Differences; conflicts poison the complete named font."""
 result={};seen=set();count=0
 def visit(raw,depth):
  nonlocal count
  if depth>MAX_DEPTH:raise ValueError('font resource depth bound')
  r=_object(raw)
  if not isinstance(r,dict):raise ValueError('font resources type')
  if id(r) in seen:return
  seen.add(id(r))
  if len(seen)>MAX_RESOURCES:raise ValueError('font resource count bound')
  fonts=_object(r.get('/Font',{}));objects=_object(r.get('/XObject',{}))
  if not isinstance(fonts,dict) or not isinstance(objects,dict) or len(fonts)>MAX_FONTS or len(objects)>MAX_RESOURCES:raise ValueError('font resource entries bound')
  for rawfont in fonts.values():
   count+=1
   if count>MAX_FONTS:raise ValueError('font count bound')
   f=_object(rawfont)
   if not isinstance(f,dict):raise ValueError('font type')
   name=str(f.get('/BaseFont','')).lstrip('/')
   if not name or len(name)>128:raise ValueError('font name bound')
   encoding=_object(f.get('/Encoding',{}))
   if not isinstance(encoding,dict):continue
   differences=_object(encoding.get('/Differences',[]))
   if not isinstance(differences,(list,tuple)) or len(differences)>MAX_DIFFERENCES:raise ValueError('font differences bound')
   mapping={};index=0;names=[]
   for item in differences:
    if isinstance(item,int) and not isinstance(item,bool):
     if not 0<=item<=255:raise ValueError('font character code bound')
     index=int(item);continue
    if not isinstance(item,str) or not item.startswith('/') or len(item)>64 or index>255:raise ValueError('font difference value')
    if index in mapping:raise ValueError('duplicate font character code')
    mapping[index]=_glyph(item);names.append(item);index+=1
   if not mapping:continue
   # PDFMiner already decodes ordinary Adobe glyph names. Only the closed
   # all-MT family without ToUnicode permits remapping its ASCII fallback.
   legacy=bool(names) and all(_MT.fullmatch(n) or n=='/.notdef' for n in names) and f.get('/ToUnicode') is None
   entry={'mapping':mapping,'legacy':legacy}
   if name in result and result[name]!=entry:result[name]=None
   elif name not in result:result[name]=entry
  for rawchild in objects.values():
   child=_object(rawchild)
   if not isinstance(child,dict):raise ValueError('font XObject type')
   if child.get('/Resources') is not None:visit(child['/Resources'],depth+1)
 visit(resources,0)
 return result

def decode(chars,maps):
 """Copy source characters; never alter the page shared with calibration."""
 if not isinstance(chars,list) or len(chars)>MAX_CHARS:raise ValueError('font character count bound')
 out=[];stats={'characters':len(chars),'decoded':0,'unread':0,'duplicates':0};seen=set()
 for c in chars:
  if not isinstance(c,dict):raise ValueError('font character type')
  text=c.get('text');font=c.get('fontname');box=[c.get(k) for k in ('x0','top','x1','bottom')]
  if not isinstance(text,str) or not 1<=len(text)<=32 or not isinstance(font,str) or len(font)>128 or not all(type(v) in (int,float) and abs(v)<=10000 and math.isfinite(v) for v in box):raise ValueError('font character values')
  if box[0]>box[2] or box[1]>box[3]:raise ValueError('font character box')
  entry=maps.get(font,'unmapped');match=_CID.fullmatch(text);value=text
  if entry is None:value='�';stats['unread']+=1
  elif isinstance(entry,dict):
   code=int(match[1]) if match else ord(text) if entry['legacy'] and len(text)==1 and ord(text)<=255 else None
   # StandardEncoding code 39 is exposed by PDFMiner as quoteright.
   # Recover it only when this original explicitly maps that slot to a degree.
   if code is None and entry['legacy'] and text=='’' and entry['mapping'].get(39)=='°':code=39
   if code is not None:
    decoded=entry['mapping'].get(code)
    if decoded is not None:value=decoded
    else:value='�';stats['unread']+=1
  elif match:stats['unread']+=1
  row=dict(c,text=value)
  row['_fontRecovered']=value!=text and value!='�'
  if row['_fontRecovered']:stats['decoded']+=1
  key=(font,value,*(round(v,1) for v in box),c.get('upright'))
  if key in seen:stats['duplicates']+=1;continue
  seen.add(key);out.append(row)
 return out,stats

def read(page,resources,*,sha256,number):
 """Native source adapter, called inside the existing bounded PDF child."""
 if not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or type(number)is not int or not 1<=number<=2000:raise ValueError('font label identity')
 chars,stats=decode(page.chars,font_maps(resources))
 from pdfplumber.utils import extract_words
 # Word grouping happens in the source text's local frame. PDF coordinates
 # are retained separately; the rotation never supplies a geographic bearing.
 frames={};rotated=0
 for c in chars:
  matrix=c.get('matrix');key='flat';local=c
  if matrix is not None:
   if not isinstance(matrix,(tuple,list)) or len(matrix)!=6 or not all(type(v) in (int,float) and abs(v)<=10000 and math.isfinite(v) for v in matrix):raise ValueError('font character matrix')
   if abs(matrix[1])>1e-5 or abs(matrix[2])>1e-5:
    height=getattr(page,'height',None);advance=c.get('adv');size=c.get('size')
    if not all(type(v) in (int,float) and abs(v)<=10000 and math.isfinite(v) for v in (height,advance,size)) or not 20<=height<=4000 or not 0<=advance<=200 or not 0<size<=100 or math.hypot(matrix[0],matrix[1])<1e-6:raise ValueError('font rotated character values')
    angle=round(math.degrees(math.atan2(-matrix[1],matrix[0])),1);key=(c['fontname'],angle);radians=math.radians(angle);u=(math.cos(radians),math.sin(radians));v=(-u[1],u[0]);origin=(matrix[4],height-matrix[5]);x=sum(a*b for a,b in zip(origin,u));y=sum(a*b for a,b in zip(origin,v));local=dict(c,x0=x,x1=x+advance*math.hypot(matrix[0],matrix[1]),top=y-1,bottom=y,doctop=y-1,upright=True,_native=c);rotated+=1
  if key not in frames and len(frames)>=128:raise ValueError('font text frame bound')
  frames.setdefault(key,[]).append(local)
 stats['rotated']=rotated;labels=[]
 for frame in frames.values():
  words=extract_words(frame,extra_attrs=['fontname'],x_tolerance=2,y_tolerance=.25 if '_native' in frame[0] else 2,return_chars=True)
  for w in words:
   if not _LABEL.fullmatch(w['text']) or not any(c['_fontRecovered'] for c in w['chars']):continue
   if len(labels)>=MAX_LABELS:raise ValueError('font label output bound')
   native=[c.get('_native',c) for c in w['chars']];box=[min(c['x0'] for c in native),min(c['top'] for c in native),max(c['x1'] for c in native),max(c['bottom'] for c in native)];first=native[0];matrix=first.get('matrix');origin=[matrix[4],page.height-matrix[5]] if '_native' in w['chars'][0] else [box[0],box[3]]
   labels.append({'text':w['text'],'x':origin[0],'y':origin[1],'font':w['fontname'],'box':box,'sha256':sha256,'page':number,'method':'explicit-font-differences'})
 labels.sort(key=lambda r:(r['y'],r['x'],r['text'],r['font']))
 return {'schema':1,'sha256':sha256,'page':number,'labels':labels,'stats':stats,'requiresReview':True}


def merge(records,evidence):
 """Merge only recovered labels; nearby existing labels keep their positions."""
 if not isinstance(records,list) or len(records)>4096:raise ValueError('font source label bound')
 merged=list(records);buckets={};checks=0
 for r in records:
  if isinstance(r.get('text'),str) and _LABEL.fullmatch(r['text'].strip()):
   x,y=r['x'],r['y']
   if not all(type(v) in (int,float) and abs(v)<=10000 and math.isfinite(v) for v in (x,y)):raise ValueError('font source label position')
   buckets.setdefault((r['text'].strip(),math.floor(x/3),math.floor(y/3)),[]).append(r)
 for r in evidence['labels']:
  bx,by=math.floor(r['x']/3),math.floor(r['y']/3);found=False
  for dx in (-1,0,1):
   for dy in (-1,0,1):
    for old in buckets.get((r['text'],bx+dx,by+dy),[]):
     checks+=1
     if checks>50000:raise ValueError('font label merge work bound')
     if math.dist((r['x'],r['y']),(old['x'],old['y']))<=3:found=True
  if not found:
   if len(merged)>=4096:raise ValueError('font merged label bound')
   merged.append(r);buckets.setdefault((r['text'],bx,by),[]).append(r)
 return merged
