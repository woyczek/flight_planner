"""Pure native-character column reader for inline serial coding tables.

Input is one page of bounded character boxes supplied by the PDF child.
The English header labels establish thirteen ordered columns; no country,
aerodrome, filename, absolute page position or profile selects those columns.
Unknown glyphs remain in their physical cell for the coding reader to refuse.
"""
import math
import re
import statistics
LABELS=['Serial','Route','Path','Waypoint','Flyover','Course','Magnetic','Distance','Turn','Altitude','Speed','Remarks','NAV']
MAX_SERIAL_ROWS=200   # numbered rows of one page: the characters are assigned row by row below (characters x rows, in the caller's process); a 10 pt spacing leaves about 84 on A4, 119 on A3
def words(chars):
 lines=[]
 for c in sorted(chars,key=lambda c:(-(c['bbox'][1]+c['bbox'][3])/2,c['bbox'][0])):
  y=(c['bbox'][1]+c['bbox'][3])/2
  line=next((r for r in lines[-4:] if abs(r[0]-y)<4.5),None)
  if line is None:line=[y,[]];lines.append(line)
  line[1].append(c)
 result=[]
 for y,row in lines:
  word=[];end=None
  for c in sorted(row,key=lambda c:c['bbox'][0]):
   if c['text'].isspace():
    if word:result.append((''.join(x['text'] for x in word),word));word=[]
    end=None;continue
   if end is not None and c['bbox'][0]-end>1.8:
    result.append((''.join(x['text'] for x in word),word));word=[]
   word.append(c);end=c['bbox'][2]
  if word:result.append((''.join(x['text'] for x in word),word))
 return result

def cells(payload):
 """13 measured columns, unchanged raw cells; unsupported positions refuse."""
 if not isinstance(payload,dict) or (type(payload.get("schema")) is not int or payload["schema"] != 1) or not isinstance(payload.get("chars"),list) or len(payload["chars"])>50000:
  raise ValueError("invalid or oversized native page")
 for c in payload["chars"]:
  if not isinstance(c,dict) or not isinstance(c.get("text"),str) or not 1<=len(c["text"])<=4 or not isinstance(c.get("bbox"),list) or len(c["bbox"])!=4 or any(type(v) not in (int,float) or abs(v)>100000 or not math.isfinite(v) for v in c["bbox"]):
   raise ValueError("invalid native character")
  b=c["bbox"]
  if b[0]>b[2] or b[1]>b[3]:raise ValueError("inverted character box")
 chars=payload['chars'];base=words(chars);ws=list(base)
 for i in range(len(base)):
  for n in (2,3):
   chunk=base[i:i+n]
   if len(chunk)!=n:continue
   cs=[c for _,items in chunk for c in items]
   ys=[(c['bbox'][1]+c['bbox'][3])/2 for c in cs]
   if max(ys)-min(ys)<3.5:ws.append((''.join(w[0] for w in chunk),cs))
 serial_words=[w for w in ws if w[0]=='Serial']
 if len(serial_words)!=1:raise ValueError('missing or ambiguous Serial header')
 serial=serial_words[0];sy=statistics.mean((c['bbox'][1]+c['bbox'][3])/2 for c in serial[1]);anchors=[]
 for label in LABELS:
  options=[w for w in ws if w[0]==label and abs(statistics.mean((c['bbox'][1]+c['bbox'][3])/2 for c in w[1])-sy)<16]
  if len(options)!=1:raise ValueError((label,len(options)))
  b=options[0][1];anchors.append((min(c['bbox'][0] for c in b)+max(c['bbox'][2] for c in b))/2)
 if any(not 10<b-a<150 for a,b in zip(anchors,anchors[1:])):raise ValueError('unsupported column positions')
 edges=[(a+b)/2 for a,b in zip(anchors,anchors[1:])]
 serials=[];serial_chars=[c for c in chars if (c['bbox'][0]+c['bbox'][2])/2<edges[0] and (c['bbox'][1]+c['bbox'][3])/2<sy-10]
 serial_lines=[]
 for c in sorted(serial_chars,key=lambda c:-(c['bbox'][1]+c['bbox'][3])/2):
  y=(c['bbox'][1]+c['bbox'][3])/2
  line=next((r for r in serial_lines[-3:] if abs(r[0]-y)<4.5),None)
  if line is None:line=[y,[]];serial_lines.append(line)
  line[1].append(c)
 for y,cs in serial_lines:
  label=''.join(c['text'] for c in sorted(cs,key=lambda c:c['bbox'][0])).replace(' ','')
  if re.fullmatch(r'[0-9]{3}',label):
   h=max(c['bbox'][3] for c in cs)-min(c['bbox'][1] for c in cs);serials.append((y,label,h))
 if not serials or len(serials)>MAX_SERIAL_ROWS:raise ValueError('missing or oversized serial rows')
 serials.sort(reverse=True)
 if any(a[0]-b[0]<10 for a,b in zip(serials,serials[1:])):raise ValueError('ambiguous serial row spacing')
 groups=[[[] for _ in LABELS] for _ in serials]
 for c in chars:
  x=(c['bbox'][0]+c['bbox'][2])/2;y=(c['bbox'][1]+c['bbox'][3])/2
  for i,(ry,_,rh) in enumerate(serials):
   if y<=ry+rh/2+1.2 and (i+1==len(serials) or y>serials[i+1][0]+serials[i+1][2]/2+1.2):
    col=sum(x>e for e in edges);groups[i][col].append(c);break
 return [[' '.join(w[0] for w in words(col)) for col in row] for row in groups]


def native_character(value, hyphen, unicode_value, generated):
 """Decode only PDFium's measured non-generated hyphen control.

 Unknown glyphs have no fallback based on column or adjacent levels. The native
 API must independently identify the character as a hyphen; preserve its flags
 in the child output. All other missing Unicode remains unread.
 """
 if (value == '\ufffe' and type(hyphen) is int and hyphen == 1
     and type(unicode_value) is int and unicode_value == 2
     and type(generated) is int and generated == 0):
  return '-'
 return value
