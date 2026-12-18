"""Pure source-positioned graticule caption extension.
READS: same-original native source words with sha256 and physical page.
WRITES: none; calibration evidence for data/sia/vac/<ICAO>.json assembly.
No IO, other reader product, coordinate interpolation, digit repair or clock.
"""
import json,math,re
MAX_WORDS=4096
MAX_RECORDS=512
MAX_CHECKS=100000
MAX_UNREAD=512
MAX_OUTPUT=400000
DEG=re.compile(r'^[0-9]{2,3}[°º]$')
MIN=re.compile(r"^[0-5][0-9](?:[.,][0-9]{1,4})?['’′´]$")
FULL=re.compile(r"^([0-9]{2,3})[°º] *([0-5][0-9](?:[.,][0-9]{1,4})?)['’′´]$")

def native_words(source,resources,*,sha256,page):
    """Only actual upright positive-axis glyphs can label source graduations."""
    from types import SimpleNamespace
    from vac_font_labels import MAX_CHARS
    from vac_track_words import read as words_read
    chars=getattr(source,'chars',None)
    if not isinstance(chars,list) or len(chars)>MAX_CHARS:raise ValueError('graticule source character bound')
    kept=[]
    for c in chars:
        if not isinstance(c,dict):raise ValueError('graticule source character')
        matrix=c.get('matrix')
        if matrix is not None and (not isinstance(matrix,(tuple,list)) or len(matrix)!=6 or any(type(v) not in (int,float) or not -10000<=v<=10000 or not math.isfinite(v) for v in matrix)):raise ValueError('graticule source matrix')
        if c.get('upright') is not True:continue
        if matrix is not None and (abs(matrix[1])>1e-5 or abs(matrix[2])>1e-5 or matrix[0]<=0 or matrix[3]<=0):continue
        kept.append(c)
    view=SimpleNamespace(chars=kept,height=getattr(source,'height',None))
    report=words_read(view,resources,sha256=sha256,number=page)
    report['uprightOnly']=True;report['stats'].update(sourceCharacters=len(chars),notUpright=len(chars)-len(kept))
    return report


def read(report,*,sha256,page):
 if not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or type(page)is not int or not 1<=page<=2000:raise ValueError('graticule identity')
 if not isinstance(report,dict) or report.get('sha256')!=sha256 or report.get('page')!=page or report.get('uprightOnly') is not True or not isinstance(report.get('words'),list) or len(report['words'])>MAX_WORDS:raise ValueError('graticule word bound or foreign source')
 records=[];evidence=[];unread=[];checks=0;words=[];seen=set();buckets={}
 def checked():
  nonlocal checks
  checks+=1
  if checks>MAX_CHECKS:raise ValueError('graticule label work bound')
 def emit(text,w,ids):
  if len(records)>=MAX_RECORDS:raise ValueError('graticule label record bound')
  b=w['box'];records.append({'text':text,'x':b[0],'y':b[3],'upright':True,'size':b[3]-b[1]})
  source_words=[{'text':report['words'][i]['text'],'box':list(report['words'][i]['box'])} for i in ids]
  combined=[min(v['box'][0] for v in source_words),min(v['box'][1] for v in source_words),max(v['box'][2] for v in source_words),max(v['box'][3] for v in source_words)]
  evidence.append({'text':text,'box':combined,'wordIds':ids,'words':source_words,'sha256':sha256,'page':page})
 for i,w in enumerate(report['words']):
  checked();b=w.get('box') if isinstance(w,dict) else None
  if not isinstance(w,dict) or not isinstance(w.get('text'),str) or len(w['text'])>500 or not isinstance(b,(list,tuple)) or len(b)!=4 or any(type(v) not in (int,float) or not -10000<=v<=10000 or not math.isfinite(v) for v in b) or b[0]>b[2] or b[1]>=b[3]:raise ValueError('graticule source word')
  # Coordinate cartouches are upright small words, not rotated road captions.
  if not 3<=b[3]-b[1]<=13:continue
  text=' '.join(w['text'].split());key=(text,tuple(round(v,2) for v in b))
  if key in seen:continue
  seen.add(key);words.append((i,{'text':text,'box':list(b)}))
  if MIN.fullmatch(text):buckets.setdefault(math.floor(b[3]/2),[]).append((i,w))
 for i,w in words:
  text=w['text'];checked();full=FULL.fullmatch(text)
  if full:
   limit=180 if len(full[1])==3 else 90;degree=int(full[1]);minute=float(full[2].replace(',','.'))
   if degree<=limit and minute<60 and not(degree==limit and minute):emit(text,w,[i])
   continue
  if not DEG.fullmatch(text) or int(text[:-1])>(180 if len(text[:-1])==3 else 90):continue
  candidates=[];b=w['box'];bin=math.floor(b[3]/2)
  for key in (bin-1,bin,bin+1):
   for j,q in buckets.get(key,[]):
    checked();qb=q['box']
    if abs(qb[3]-b[3])<=1.5 and 0<=qb[0]-b[2]<=10:candidates.append((j,q))
  # Equal overprints are one reading; competing printed minutes remain unread.
  values={q['text'] for _,q in candidates}
  if len(values)>1:
   if len(unread)>=MAX_UNREAD:raise ValueError('graticule unread bound')
   unread.append({'reason':'minute-association-ambiguous','word':i,'sha256':sha256,'page':page});continue
  if candidates:
   j,q=min(candidates,key=lambda row:(row[1]['box'][0],row[0]));limit=180 if len(text[:-1])==3 else 90
   if int(text[:-1])<limit or float(q['text'][:-1].replace(',','.'))==0:emit(text+' '+q['text'],w,[i,j])
 result={'schema':1,'sha256':sha256,'page':page,'records':records,'evidence':evidence,'unread':unread,'stats':{'words':len(report['words']),'records':len(records),'checks':checks,'unread':len(unread)}}

 if len(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('graticule output bound')
 return result
