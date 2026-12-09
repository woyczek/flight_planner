"""Conservative automatic candidates for local SIA PDFs; no per-AD vector IDs."""
from __future__ import annotations
import copy,hashlib,itertools,json,math,re,unicodedata
from datetime import date
from pathlib import Path
from vac_parser import normalise,read,write,sha,stamp,make_vertex,sample_path,stitch_occlusions,sync_routes,inverse_xy

def rgb(color):
    if color is None:return None
    if isinstance(color,(int,float)):return (color,)*3
    # Named PDF colour spaces can contain names or nested tint operands. Their
    # channels are not RGB values; leave those inks unresolved instead of guessing.
    if not isinstance(color,(tuple,list))or len(color)not in(1,3,4)or not all(isinstance(v,(int,float))and math.isfinite(v)for v in color):return None
    if len(color)==1:return (color[0],)*3
    if len(color)==4:
        c,m,y,k=color;return((1-c)*(1-k),(1-m)*(1-k),(1-y)*(1-k))
    return tuple(color[:3]) if len(color)>=3 else None

def ink_kind(color):
    c=rgb(color)
    if c is None:return None
    r,g,b=c
    if max(c)<.08:return 'black'
    if r<.2 and g>.5 and b<.35:return 'green'
    if .15<r<.8 and g<.25 and b>.5:return 'purple'
    return None

def blue(color):
    c=rgb(color)
    return c is not None and c[0]<.3 and .2<c[1]<.8 and c[2]>.6

def text_records(pdf_page,height):
    records=[]
    def visitor(text,cm,tm,font,size):
        value=normalise(text).strip().replace('\x92',"'")
        if not value:return
        x=tm[4]*cm[0]+tm[5]*cm[2]+cm[4]
        y=height-(tm[4]*cm[1]+tm[5]*cm[3]+cm[5])
        upright=abs(tm[1]*cm[0]+tm[3]*cm[1])<.1 and abs(tm[0]*cm[2]+tm[2]*cm[3])<.1
        records.append({'text':value,'x':x,'y':y,'upright':upright,'size':abs(tm[0]*size)or size})
    text=normalise(pdf_page.extract_text(visitor_text=visitor)or'')
    unique={}
    for r in records:unique.setdefault((r['text'],round(r['x'],1),round(r['y'],1)),r)
    return text,list(unique.values())

def glyph_maps(resources,result=None,seen=None):
    result={}if result is None else result;seen=set()if seen is None else seen
    resources=resources.get_object()
    if id(resources)in seen:return result
    seen.add(id(resources))
    for font in resources.get('/Font',{}).values():
        font=font.get_object();name=str(font.get('/BaseFont','')).lstrip('/');encoding=font.get('/Encoding');mapping={}
        if encoding and isinstance(encoding.get_object(),dict):
            index=0
            for glyph in encoding.get_object().get('/Differences',[]):
                if isinstance(glyph,int):index=glyph;continue
                m=re.fullmatch(r'/MT(\d+)',str(glyph))
                if m and int(m[1])<=0x10ffff:mapping[index]=chr(int(m[1]))
                index+=1
        if mapping:result[name]=mapping
    for obj in resources.get('/XObject',{}).values():
        obj=obj.get_object()
        if obj.get('/Resources'):glyph_maps(obj['/Resources'],result,seen)
    return result

def coordinate_records(page,pdf_page):
    """Recover only graphic coordinate labels from legacy /MT glyph encodings."""
    original_words=page.dedupe_chars(tolerance=.25).extract_words(extra_attrs=['non_stroking_color'],x_tolerance=2,y_tolerance=2)
    maps=glyph_maps(pdf_page['/Resources'])
    for char in page.chars:
        text=char['text'];match=re.fullmatch(r'\(cid:(\d+)\)',text)
        value=int(match[1])if match else ord(text)if len(text)==1 else None
        if value in maps.get(char['fontname'],{}):char['text']=maps[char['fontname']][value]
    words=original_words+page.dedupe_chars(tolerance=.25).extract_words(extra_attrs=['non_stroking_color'],x_tolerance=2,y_tolerance=2)
    for w in words:w['text']=w['text'].replace('\x92',"'")
    words=[w for w in words if blue(w['non_stroking_color'])and w['bottom']-w['top']<13]
    records=[{'text':w['text'],'x':w['x0'],'y':w['bottom'],'upright':True,'size':w['bottom']-w['top']}for w in words]
    for w in words:
        if not re.fullmatch(r'\d{3}[°º]',w['text']):continue
        next_words=[q for q in words if MIN.fullmatch(q['text'])and abs(q['top']-w['top'])<1 and -.2<q['x0']-w['x1']<7]
        if next_words:
            q=min(next_words,key=lambda q:q['x0'])
            records.append({'text':w['text']+' '+q['text'],'x':w['x0'],'y':w['bottom'],'upright':True,'size':w['bottom']-w['top']})
    return records

def arp_position(text):
    lat=re.search(r'LAT\s*:?\s*(\d{2})\s+(\d{2})\s+(\d{2}(?:[.,]\d+)?)\s*([NS])',text,re.I)
    lon=re.search(r'LONG\s*:?\s*(\d{3})\s+(\d{2})\s+(\d{2}(?:[.,]\d+)?)\s*([EW])',text,re.I)
    if not(lat and lon):return None
    def value(m):return(sum(float(m[i].replace(',','.'))/d for i,d in [(1,1),(2,60),(3,3600)]))*(-1 if m[4].upper()in['S','W']else 1)
    return[value(lon),value(lat)]

def ticks(page):
    vertical=[];horizontal=[]
    for obj in [*page.lines,*page.curves]:
        if not obj.get('stroke')or not blue(obj.get('stroking_color')):continue
        if obj['width']<.4 and 8<=obj['height']<=14:vertical.append({'axis':obj['x0'],'lo':obj['top'],'hi':obj['bottom']})
        if obj['height']<.4 and 8<=obj['width']<=14:horizontal.append({'axis':obj['top'],'lo':obj['x0'],'hi':obj['x1']})
    def unique(rows):return list({(round(r['axis'],1),round(r['lo'],1)):r for r in rows}.values())
    return unique(vertical),unique(horizontal)

DEG=re.compile(r'^(\d{2,3})\s*[°º]\s*$')
MIN=re.compile(r"^(\d{2}(?:[.,]\d+)?)\s*['’′´?]\s*$")
FULL=re.compile(r"^(\d{2,3})\s*[°º]\s*(\d{2}(?:[.,]\d+)?)\s*['’′´?]\s*$")

def graticule_controls(records,vertical,horizontal,arp):
    lon=[];lat=[]
    for r in records:
        if not r['upright']:continue
        text=re.sub(r'\s+',' ',r['text']);m=FULL.fullmatch(text)
        if m:
            degree=int(m[1]);minute=float(m[2].replace(',','.'))
            if minute>=60:continue
            if len(m[1])==3:
                candidates=[t for t in vertical if 5<t['axis']-r['x']<26 and t['lo']-14<r['y']<t['hi']+6]
                if candidates:
                    t=min(candidates,key=lambda t:abs(t['axis']-r['x']-13.5))
                    absolute=degree+minute/60
                    signs=[-1,1]if absolute and abs(arp[0])<.2 else [-1 if arp[0]<0 else 1]
                    lon.append({'pixel':t['axis'],'values':[absolute*s for s in signs],'sourceText':text})
            else:
                candidates=[t for t in horizontal if t['lo']-3<r['x']<t['hi']+3 and abs(t['axis']-r['y'])<12]
                if candidates:
                    t=min(candidates,key=lambda t:abs(t['axis']-r['y']))
                    lat.append({'pixel':t['axis'],'values':[(degree+minute/60)*(-1 if arp[1]<0 else 1)],'sourceText':text})
        m=DEG.fullmatch(text)
        if not m or len(m[1])!=2:continue
        minute_rows=[]
        for q in records:
            minute=MIN.fullmatch(q['text'].strip())
            if q['upright']and minute and abs(q['x']-r['x'])<3 and 3<q['y']-r['y']<17:minute_rows.append((q,minute))
        if not minute_rows:continue
        q,minute=min(minute_rows,key=lambda row:row[0]['y']-r['y'])
        number=float(minute[1].replace(',','.'))
        if number>=60:continue
        candidates=[t for t in horizontal if t['lo']-3<r['x']<t['hi']+3 and r['y']-10<t['axis']<q['y']+3]
        if candidates:
            t=min(candidates,key=lambda t:abs(t['axis']-r['y']-1.5))
            lat.append({'pixel':t['axis'],'values':[(int(m[1])+number/60)*(-1 if arp[1]<0 else 1)],'sourceText':text+' '+q['text']})
    def dedupe(rows):return list({(round(r['pixel'],1),tuple(r['values'])):r for r in rows}.values())
    return dedupe(lon),dedupe(lat)

def fit_axis(controls,increasing):
    if len(controls)<2:return None
    choices=[r['values']for r in controls]
    if math.prod(map(len,choices))>256:return None
    best=None
    for values in itertools.product(*choices):
        xs=[r['pixel']for r in controls];xbar=sum(xs)/len(xs);ybar=sum(values)/len(values)
        den=sum((x-xbar)**2 for x in xs)
        if den<100:continue
        slope=sum((x-xbar)*(y-ybar)for x,y in zip(xs,values))/den
        if (slope>0)!=increasing or abs(slope)<1e-9:continue
        intercept=ybar-slope*xbar;residual=max(abs((v-intercept)/slope-x)for x,v in zip(xs,values))
        if residual>2:continue
        if best is None or residual<best['residualPdfPt']:
            left=min(range(len(xs)),key=xs.__getitem__);right=max(range(len(xs)),key=xs.__getitem__)
            best={'axis':[xs[left],intercept+slope*xs[left],xs[right],intercept+slope*xs[right]],'residualPdfPt':residual,'controls':controls}
    return best

def automatic_calibration(page,records,arp):
    if arp is None:return None
    vertical,horizontal=ticks(page)
    lon,lat=graticule_controls(records,vertical,horizontal,arp)
    x=fit_axis(lon,True);y=fit_axis(lat,False)
    if not(x and y):return None
    sx=(x['axis'][3]-x['axis'][1])/(x['axis'][2]-x['axis'][0]);sy=(y['axis'][3]-y['axis'][1])/(y['axis'][2]-y['axis'][0])
    ratio=abs(sx*math.cos(math.radians(arp[1]))/sy)
    if not .5<ratio<2:return None
    bounds=[min(t['lo']for t in horizontal),min(t['lo']for t in vertical),max(t['hi']for t in horizontal),max(t['hi']for t in vertical)]
    if bounds[2]-bounds[0]<80 or bounds[3]-bounds[1]<80:return None
    return{'method':'automatic_graticule_fit','longitude':x['axis'],'latitude':y['axis'],'mapBoundsPdf':bounds,
        'coordinateUnits':'PDF points, origin top-left','accuracyM':None,'reviewRequired':True,
        'residualPdfPt':max(x['residualPdfPt'],y['residualPdfPt']),'controls':{'longitude':x['controls'],'latitude':y['controls']}}

def candidate_vectors(page,bounds=None):
    result=[]
    for prefix,objects in [('C',page.curves),('L',page.lines)]:
        for index,obj in enumerate(objects):
            ink=ink_kind(obj.get('stroking_color'))
            if not ink or not obj.get('stroke')or obj.get('fill')or not 1.3<=obj.get('linewidth',0)<=1.52:continue
            pts=obj['pts'];length=sum(math.dist(a,b)for a,b in zip(pts,pts[1:]))
            if length<6 or math.dist(pts[0],pts[-1])<.1:continue
            # The small zigzags printed at Nantes' outer points are point symbols, not tracks.
            commands=[part[0]for part in obj.get('path',[])]
            if len(pts)>=8 and max(obj['width'],obj['height'])<45 and set(commands)<={'m','l'}:
                turns=[]
                for a,b,c in zip(pts,pts[1:],pts[2:]):
                    cross=(b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])
                    if abs(cross)>.01:turns.append(1 if cross>0 else-1)
                if sum(a!=b for a,b in zip(turns,turns[1:]))>=4:continue
            if bounds and not(bounds[0]-.7<=obj['x0']and obj['x1']<=bounds[2]+.7 and bounds[1]-.7<=obj['top']and obj['bottom']<=bounds[3]+.7):continue
            if not bounds and not(page.height*.08<obj['top']<page.height*.88):continue
            result.append((prefix+str(index),ink,obj))
    return result

def cluster_vectors(rows):
    """Group only same-ink endpoints; do not infer a junction at a crossing."""
    parent=list(range(len(rows)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for i,(ref,ink,obj)in enumerate(rows):
        for j,(other,other_ink,other_obj)in enumerate(rows[:i]):
            if ink!=other_ink:continue
            ends=[obj['pts'][0],obj['pts'][-1]];other_ends=[other_obj['pts'][0],other_obj['pts'][-1]]
            connected=any(math.dist(a,b)<1.5 for a in ends for b in other_ends)
            if not connected:
                # Test masked straight continuations before grouping, with the same constraints as the reviewed parser.
                for ia,near_a in [(0,1),(-1,-2)]:
                    for ib,near_b in [(0,1),(-1,-2)]:
                        a,aa=obj['pts'][ia],obj['pts'][near_a];b,bb=other_obj['pts'][ib],other_obj['pts'][near_b]
                        gap=math.dist(a,b);la=math.dist(a,aa);lb=math.dist(b,bb)
                        if not(.2<gap<=35 and la>0 and lb>0):continue
                        da=sum((a[k]-aa[k])*(b[k]-a[k])for k in (0,1))/(la*gap)
                        db=sum((b[k]-bb[k])*(a[k]-b[k])for k in (0,1))/(lb*gap)
                        if da>math.cos(math.radians(12))and db>math.cos(math.radians(12)):connected=True
            if connected:parent[find(i)]=find(j)
    groups={}
    for i,row in enumerate(rows):groups.setdefault(find(i),[]).append(row)
    return list(groups.values())

def automatic_features(page,cal,code,kind,page_no):
    rows=candidate_vectors(page,cal['mapBoundsPdf']);features=[]
    if len(rows)>250:return features
    for group in cluster_vectors(rows):
        ink=group[0][1];key='auto-p'+str(page_no)+'-'+group[0][0]
        f={'key':key,'id':f'{code}:{kind}:{key}','label':('Départ violet candidat'if ink=='purple'else'Tracé candidat')+' · p.'+str(page_no)+' · '+group[0][0],
            'chartKind':kind,'kind':'automatic_track_candidate','pdfPage':page_no,'sourceSha256':None,'extractionMethod':'automatic_stroke_candidate',
            'status':'candidate','direction':'unknown','runways':None,'mandatory':None,'phase':'departure_candidate'if ink=='purple'else None,
            'accuracyM':None,'geometryPartial':True,'reviewRequired':['semantic_identity','runway_assignment','direction','restrictions','georeferencing'],
            'segments':[],'directionArrows':[],'displayColor':'#972e9d'if ink=='purple'else'#009c48'if kind=='VACH'or ink=='green'else'#181818'}
        for ref,ink,obj in group:
            try:paths=sample_path(obj.get('path')or[('m',obj['pts'][0]),('l',obj['pts'][1])])
            except ValueError:continue
            for index,path in enumerate(paths):
                f['segments'].append({'id':ref+':'+str(index),'vertices':[make_vertex(f'{code}:{kind}:p{page_no}:{ref}:s{index}:v{i}',xy,cal,'automatic_pdf_vector',sourceVector=ref)for i,xy in enumerate(path)],
                    'pdfStyle':{'stroke':obj.get('stroking_color'),'width':obj.get('linewidth'),'dash':obj.get('dash')}})
        if f['segments']:
            stitch_occlusions(f,cal)
            for s in f['segments']:
                if s.get('origin')=='cartographic_continuation':s['reason']='Continuité géométrique candidate sous annotation ; relecture requise.'
            features.append(f)
    return features


MAX_CIRCUIT_OBJECTS=6000
MAX_CIRCUIT_LABELS=4096
MAX_CIRCUIT_COMMANDS=32768
MAX_CIRCUIT_SAMPLES=4096
MAX_CIRCUIT_CHECKS=20000
MAX_CIRCUIT_ROWS=32
CIRCUIT_READING=3
CIRCUIT_RW=re.compile(r'(0[1-9]|[12][0-9]|3[0-6])([LRC]?)$')
CIRCUIT_QFU=re.compile(r'([0-3][0-9]{2})[°º]$')

def _black(color):
 if isinstance(color,(int,float)):color=[color]
 if not isinstance(color,(list,tuple)) or len(color) not in (1,3,4) or any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1 for v in color):return False
 if len(color)==4:
  c,m,y,k=color;color=[(1-c)*(1-k),(1-m)*(1-k),(1-y)*(1-k)]
 return max(color)<.08

def _point(p):return isinstance(p,(tuple,list)) and len(p)==2 and all(type(v) in (int,float) and math.isfinite(v) and abs(v)<=10000 for v in p)
def _v(a,b):return [b[0]-a[0],b[1]-a[1]]
def _dot(a,b):return a[0]*b[0]+a[1]*b[1]
def _cross(a,b):return a[0]*b[1]-a[1]*b[0]
def _unit(v):
 length=math.hypot(*v)
 return [x/length for x in v] if length>.01 else None

def circuit_rows(objects,labels,text,code,kind,page,sha256=None):
 """Return source circuit attributes only; never close or georeference a circuit."""
 if not isinstance(objects,list) or len(objects)>MAX_CIRCUIT_OBJECTS or not isinstance(labels,list) or len(labels)>MAX_CIRCUIT_LABELS:raise ValueError('circuit page object bound')
 if not isinstance(text,str) or len(text)>200000:raise ValueError('circuit page text bound')
 if not isinstance(code,str) or not re.fullmatch(r'[A-Z0-9]{4,5}',code) or kind not in ('VAC','VACH') or type(page)is not int or not 1<=page<=2000:raise ValueError('invalid circuit source')
 if sha256 is not None and (not isinstance(sha256,str) or not re.fullmatch(r'[a-f0-9]{64}',sha256)):raise ValueError('invalid circuit source digest')
 stats={'objects':len(objects),'commands':0,'samples':0,'checks':0,'arrows':0,'circuits':0}
 def check():
  stats['checks']+=1
  if stats['checks']>MAX_CIRCUIT_CHECKS:raise ValueError('circuit page matching bound')
 clean=[]
 for r in labels:
  if not isinstance(r,dict) or not isinstance(r.get('text'),str) or len(r['text'])>500:raise ValueError('invalid circuit label')
  if not _point([r.get('x'),r.get('y')]):raise ValueError('invalid circuit label position')
  clean.append(r)
 if not re.search(r'VISUAL\s+LANDING|ATTERRISSAGE\s+[AÀ]\s+VUE',text.upper()):return {'circuits':[],'unread':['unsupported-circuit-layout'],'stats':stats}
 lines=[];turns=[];arrows=[]
 for o in objects:
  if not isinstance(o,dict):raise ValueError('invalid circuit object')
  path=o.get('path') or []
  if not isinstance(path,(tuple,list)):raise ValueError('invalid circuit commands')
  stats['commands']+=len(path)
  if stats['commands']>MAX_CIRCUIT_COMMANDS:raise ValueError('circuit page command bound')
  if not 2<=len(path)<=8:continue
  ref=o.get('ref')
  if not isinstance(ref,str) or not re.fullmatch(r'[CL][0-9]{1,6}',ref):raise ValueError('invalid circuit vector reference')
  valid=True
  for cmd in path:
   if not isinstance(cmd,(tuple,list)) or not cmd or cmd[0] not in ('m','l','c','v','y','h') or len(cmd)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[cmd[0]] or any(not _point(p) for p in cmd[1:]):valid=False;break
  if not valid:continue
  if o.get('fill') and _black(o.get('non_stroking_color')):
   points=[list(c[1]) for c in path if c[0] in ('m','l')]
   if any(c[0] not in ('m','l','h') for c in path):continue
   if len(points)>1 and math.dist(points[0],points[-1])<.01:points.pop()
   if len(points)!=4:continue
   crosses=[_cross(_v(points[i-1],points[i]),_v(points[i],points[(i+1)%4])) for i in range(4)]
   signs=[1 if x>1e-6 else -1 if x< -1e-6 else 0 for x in crosses]
   if signs.count(1)==1 and signs.count(-1)==3:notch=signs.index(1)
   elif signs.count(-1)==1 and signs.count(1)==3:notch=signs.index(-1)
   else:continue
   tip=points[(notch+2)%4];base=[(points[(notch-1)%4][k]+points[(notch+1)%4][k])/2 for k in (0,1)];vector=_v(base,tip);length=math.hypot(*vector);unit=_unit(vector)
   width=math.dist(points[(notch-1)%4],points[(notch+1)%4])
   if unit and 4<=length<=16 and .2<=width/length<=1 and 0<_dot(_v(base,points[notch]),unit)<length*.5:arrows.append((ref,tip,unit,length))
  dash=o.get('dash');width=o.get('linewidth')
  if not o.get('stroke') or o.get('fill') or not _black(o.get('stroking_color')) or type(width) not in (int,float) or not 1.3<=width<=1.52:continue
  if dash and (not isinstance(dash,(list,tuple)) or dash[0]):continue
  if path[0][0]!='m' or any(c[0] in ('m','h') for c in path[1:]):continue
  previous=list(path[0][1]);points=[previous];curved=False
  for c in path[1:]:
   if c[0]=='l':lines.append((previous,list(c[1]),ref));points.append(list(c[1]));previous=list(c[1]);continue
   if c[0] not in ('c','v','y'):break
   curved=True
   controls=list(c[1:]) if c[0]=='c' else [previous,c[1],c[2]] if c[0]=='v' else [c[1],c[2],c[2]]
   a,b,d,e=previous,*controls
   for i in range(1,9):
    t=i/8;points.append([(1-t)**3*a[k]+3*(1-t)**2*t*b[k]+3*(1-t)*t*t*d[k]+t**3*e[k] for k in (0,1)])
   previous=list(c[-1])
  stats['samples']+=len(points)
  if stats['samples']>MAX_CIRCUIT_SAMPLES:raise ValueError('circuit page sample bound')
  if curved:turns.append((ref,points,path))
 if len(arrows)>64 or len(turns)>128 or len(lines)>2048:raise ValueError('circuit page candidate bound')
 stats['arrows']=len(arrows);rows=[];unread=[]
 runway_labels=[(r,m) for r in clean if (m:=CIRCUIT_RW.fullmatch(r['text'].strip()))]
 heading_labels=[(r,m) for r in clean if (m:=CIRCUIT_QFU.fullmatch(r['text'].strip()))]
 for arrow,tip,unit,length in arrows:
  associations=[]
  for r,rw in runway_labels:
   check();xy=[r['x'],r['y']];toward=_unit(_v(tip,xy))
   if not toward or not 2<=math.dist(tip,xy)<=30 or _dot(unit,toward)<math.cos(math.radians(50)):continue
   headings=[]
   for h,match in heading_labels:
    check();q=int(match[1]);delta=abs((q-int(rw[1])*10+180)%360-180)
    if q<=360 and delta<=5 and math.dist(xy,[h['x'],h['y']])<=25:headings.append(h)
   if len(headings)==1:associations.append((r,headings[0]))
  if len(associations)!=1:continue
  r,h=associations[0];intervals=[];primary=[]
  # The painted dart may be slightly asymmetric: its attached shaft supplies
  # the precise page direction, still oriented by the published arrowhead.
  for a,b,ref in lines:
   check();v=_unit(_v(a,b))
   if v and abs(_dot(v,unit))>=math.cos(math.radians(8)) and min(math.dist(tip,a),math.dist(tip,b))<=length*1.15 and abs(_cross(_v(a,tip),v))<=1.5:
    primary.append(v if _dot(v,unit)>0 else [-x for x in v])
  if len(primary)!=1:continue
  unit=primary[0]
  def projection(p):return _dot(_v(tip,p),unit)
  def offaxis(p):return abs(_cross(_v(tip,p),unit))
  for a,b,ref in lines:
   check();v=_unit(_v(a,b))
   if v and offaxis(a)<=1.5 and offaxis(b)<=1.5 and abs(_dot(v,unit))>=math.cos(math.radians(8)):
    lo,hi=sorted([projection(a),projection(b)]);intervals.append((lo,hi,{ref}))
  merged=[]
  for lo,hi,refs in sorted(intervals,key=lambda x:x[:2]):
   if merged and lo<=merged[-1][1]+1.5:old=merged[-1];merged[-1]=(old[0],max(hi,old[1]),old[2]|refs)
   else:merged.append((lo,hi,refs))
  shafts=[v for v in merged if -length*1.15<=v[1]<=.5 and v[1]-v[0]>=15]
  if len(shafts)!=1:continue
  lo,hi,refs=shafts[0]
  for ref,points,path in turns:
   check();oriented=[]
   for pts in (points,list(reversed(points))):
    tangent=_unit(_v(pts[-2],pts[-1]))
    if tangent and _dot(tangent,unit)>=math.cos(math.radians(15)) and offaxis(pts[-1])<=1.5 and lo-1.5<=projection(pts[-1])<=hi+1.5:oriented.append(pts)
   if len(oriented)!=1:continue
   pts=oriented[0]
   if not 4<=offaxis(pts[0])<=40:continue
   vectors=[_v(a,b) for a,b in zip(pts,pts[1:]) if math.dist(a,b)>.05]
   angles=[math.degrees(math.atan2(_cross(a,b),_dot(a,b))) for a,b in zip(vectors,vectors[1:])];signs={1 if a>0 else -1 for a in angles if abs(a)>.5};total=sum(angles)
   if len(signs)!=1 or not 55<=abs(total)<=125:continue
   runway=r['text'].strip();hand='MD' if total>0 else 'MG'
   rows.append({'id':f'{code}:{runway}:{hand}:auto-p{page}','runway':runway,'hand':hand,'altitudeFt':None,'heightFt':None,'altitudeReference':None,'heightReference':None,'chartKind':kind,'page':page,'sha256':sha256,'handMethod':'published_final_turn_glyph','status':'check','requiresReview':True,'unread':['altitude-unassigned','conditions-unread','circuit-geometry-unread'],'source':{'sha256':sha256,'page':page,'arrowRef':arrow,'shaftRefs':sorted(refs),'turnRef':ref,'arrowTipPdfXY':tip,'runwayPdfXY':[r['x'],r['y']],'runwayText':runway,'headingText':h['text'],'turnPath':[[c[0],*[list(p) for p in c[1:]]] for c in path]}})
   if len(rows)>MAX_CIRCUIT_ROWS:raise ValueError('circuit page output bound')
 keys={}
 for row in rows:keys[row['id']]=keys.get(row['id'],0)+1
 if any(n>1 for n in keys.values()):unread.append('ambiguous-turn-association')
 rows=[r for r in rows if keys[r['id']]==1];stats['circuits']=len(rows)
 if not rows:unread.append('circuit-unread')
 return {'circuits':rows,'unread':unread,'stats':stats}


# Closed lexical indicators. A match is evidence to review, never a permission.
CIRCUIT_TEXT_TERMS=(
 ('tour-de-piste',r"\btours?\s+de\s+piste\b"),
 ('tdp',r"\btdp\b"),
 ('circuit',r"\bcircuits?\b"),
 ('main',r"\bmains?\s+(?:a\s+)?(?:droites?|gauches?)\b"),
 ('hand',r"\b(?:left|right)[ -]+hand\b"),
 ('east-west-runway',r"\b(?:a\s+l[' ](?:est|ouest|nord|sud)|au\s+(?:nord|sud))\s+de\s+la\s+piste\b"),
 ('east-west-runway-en',r"\b(?:east|west|north|south)\s+of\s+(?:the\s+)?runway\b"),
 ('traffic-pattern',r"\btraffic\s+patterns?\b"),
)
CIRCUIT_TEXT_PATTERNS=tuple((name,re.compile(pattern)) for name,pattern in CIRCUIT_TEXT_TERMS)
MAX_CIRCUIT_ASSESSMENT_PAGES=2000
MAX_CIRCUIT_TEXT_TOTAL=2000000
MAX_CIRCUIT_TEXT_MATCHES=256

def circuit_assessment(pages,expected_pages,native_pages,source_sha,cycle=None):
    """Evidence for reviewing absence. No absence certificate is issued yet."""
    cycle_ok=False
    if isinstance(cycle,str) and re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}',cycle):
        try:date.fromisoformat(cycle);cycle_ok=True
        except ValueError:pass
    if not cycle_ok:cycle=None
    reasons=['vector-planche-unverified','runway-base-crosscheck-missing','detector-coverage-incomplete','family-reference-proofs-incomplete']
    if cycle is None:reasons.append('cycle-missing')
    complete=type(expected_pages)is int and type(native_pages)is int and 1<=expected_pages<=MAX_CIRCUIT_ASSESSMENT_PAGES and expected_pages==native_pages==len(pages) and [p.get('pdfPage') for p in pages]==list(range(1,expected_pages+1))
    if not complete:reasons.append('all-pages-not-read')
    mentions=[];scanned=[];total=0;scan_ok=True;evidence=[]
    if len(pages)>MAX_CIRCUIT_ASSESSMENT_PAGES:scan_ok=False
    for p in pages[:MAX_CIRCUIT_ASSESSMENT_PAGES]:
        n=p.get('pdfPage');text=p.get('text')
        evidence.append({'page':n,'nativePathCount':p.get('nativePathCount'),'rasterImageCount':p.get('rasterImageCount')})
        if not isinstance(text,str) or len(text)>200000 or total+len(text)>MAX_CIRCUIT_TEXT_TOTAL:scan_ok=False;continue
        total+=len(text);scanned.append(n)
        text=''.join(c for c in unicodedata.normalize('NFKD',text.casefold()) if not unicodedata.combining(c)).replace('’',"'")
        for term,pattern in CIRCUIT_TEXT_PATTERNS:
            for m in pattern.finditer(text):
                if len(mentions)>=MAX_CIRCUIT_TEXT_MATCHES:scan_ok=False;break
                mentions.append({'page':n,'term':term})
    if not scan_ok:reasons.append('text-scan-incomplete')
    indications=sum(len(p.get('circuits',[])) for p in pages)
    if mentions:reasons.append('text-mentions-uninterpreted')
    if mentions and not indications:reasons.append('text-without-read-drawing')
    return {'status':'check','cycle':cycle,'reader':{'name':'vac_auto','version':CIRCUIT_READING},'sha256':source_sha,
        'expectedPages':expected_pages,'readPages':len(pages),'allPagesRead':complete,'pageEvidence':evidence,
        'textScan':{'complete':scan_ok and complete,'pages':scanned,'mentions':mentions},'indicationsRead':indications,
        'families':{'drawn-loop':'not-implemented','final-fork':'indications' if indications else'no-indication','direction-arrows':'not-implemented','written-mention':'lexical-only'},'reasons':reasons}


CIRCUIT_VERDICTS=('main-gauche','main-droite','deux-mains','absence','doute')
CIRCUIT_DOUBTS=('page-image','piste-non-trouvee','texte-et-dessin-en-conflit','plusieurs-candidats','detecteur-en-echec','page-illisible')
CIRCUIT_FAMILIES=('boucle','fourche-finale','fleches','mention-ecrite')
MAX_CIRCUIT_RUNWAYS=32
# This identifies the measured-family test protocol, not an AD whitelist.
CIRCUIT_REFERENCE_PROTOCOL='vac-circuit-four-families-1'

def _circuit_flat(path):
    points=[];previous=None
    for c in path:
        if c[0]=='m':
            if points:raise ValueError('multiple circuit subpaths')
            previous=list(c[1]);points=[previous]
        elif c[0]=='l' and previous is not None:previous=list(c[1]);points.append(previous)
        elif c[0] in ('c','v','y') and previous is not None:
            controls=list(c[1:]) if c[0]=='c' else [previous,c[1],c[2]] if c[0]=='v' else [c[1],c[2],c[2]]
            a,b,d,e=previous,*controls
            for i in range(1,9):
                t=i/8;points.append([(1-t)**3*a[k]+3*(1-t)**2*t*b[k]+3*(1-t)*t*t*d[k]+t**3*e[k] for k in (0,1)])
            previous=list(c[-1])
        elif c[0]=='h' and points:points.append(points[0][:]);previous=points[-1]
        else:raise ValueError('unread circuit command')
    return points

def _circuit_dart(obj):
    path=obj.get('path') or []
    if not obj.get('fill') or not _black(obj.get('non_stroking_color')) or not 3<=len(path)<=6:return None
    if any(c[0] not in ('m','l','h') for c in path):return None
    points=[list(c[1]) for c in path if len(c)>1]
    if points and points[0]==points[-1]:points.pop()
    if len(points)==3:
        lengths=[math.dist(points[(i+1)%3],points[(i+2)%3]) for i in range(3)];order=sorted(range(3),key=lambda i:lengths[i])
        if lengths[order[1]]<lengths[order[0]]*1.3:return None
        tip=points[order[0]];base=[sum(points[i][k] for i in range(3) if i!=order[0])/2 for k in (0,1)]
    elif len(points)==4:
        signs=[_cross(_v(points[i-1],points[i]),_v(points[i],points[(i+1)%4])) for i in range(4)]
        positive=[i for i,v in enumerate(signs) if v>1e-6];negative=[i for i,v in enumerate(signs) if v< -1e-6]
        if len(positive)==1 and len(negative)==3:notch=positive[0]
        elif len(negative)==1 and len(positive)==3:notch=negative[0]
        else:return None
        tip=points[(notch+2)%4];base=[(points[(notch-1)%4][k]+points[(notch+1)%4][k])/2 for k in (0,1)]
    else:return None
    axis=_unit(_v(base,tip));length=math.dist(base,tip)
    return (tip,base,axis) if axis and 4<=length<=20 else None

def circuit_family_detectors(objects,labels,text,fork,page):
    """One bounded native-page pass, four independent measured-family reports."""
    result={name:{'state':'rien','hands':[],'evidence':[]} for name in CIRCUIT_FAMILIES}
    if not isinstance(objects,list) or not isinstance(labels,list) or len(labels)>MAX_CIRCUIT_LABELS:raise ValueError('circuit family input bound')
    if any(not isinstance(o,dict) or not isinstance(o.get('path',[]),(tuple,list)) for o in objects):raise ValueError('invalid circuit family object')
    if len(objects)>MAX_CIRCUIT_OBJECTS or sum(len(o.get('path') or []) for o in objects)>MAX_CIRCUIT_COMMANDS:raise ValueError('circuit family page bound')
    strokes=[];arrows=[];loops=[];samples=fork.get('stats',{}).get('samples',0)
    for o in objects:
        path=o.get('path') or []
        if not path:continue
        if len(path)>128:raise ValueError('circuit family path bound')
        if any(not isinstance(c,(list,tuple)) or not c or c[0] not in ('m','l','c','v','y','h') or len(c)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[c[0]] or any(not _point(p) for p in c[1:]) for c in path):raise ValueError('unread family command')
        dart=_circuit_dart(o)
        if dart:arrows.append((o['ref'],dart))
        width=o.get('linewidth')
        if not o.get('stroke') or o.get('fill') or not _black(o.get('stroking_color')) or type(width) not in (int,float) or not 1.3<=width<=1.52:continue
        if o.get('dash') and o['dash'][0]:continue
        points=_circuit_flat(path);samples+=len(points)
        if samples>MAX_CIRCUIT_SAMPLES:raise ValueError('circuit family sample bound')
        if len(points)<2:continue
        strokes.append((o['ref'],points))
        box=[min(p[0] for p in points),min(p[1] for p in points),max(p[0] for p in points),max(p[1] for p in points)]
        length=sum(math.dist(a,b) for a,b in zip(points,points[1:]));diagonal=math.hypot(box[2]-box[0],box[3]-box[1])
        if box[2]-box[0]>=20 and box[3]-box[1]>=20 and diagonal>0 and length>=1.5*diagonal and (any(c[0] in ('c','v','y','h') for c in path) or math.dist(points[0],points[-1])<=1.5):loops.append((o['ref'],points,box))
    if len(arrows)>64 or len(loops)>32 or len(strokes)>2048:raise ValueError('circuit family candidate bound')
    checks=fork.get('stats',{}).get('checks',0);attached=[]
    for ref,(tip,base,axis) in arrows:
        support=[]
        for sid,points in strokes:
            for a,b in zip(points,points[1:]):
                checks+=1
                if checks>MAX_CIRCUIT_CHECKS:raise ValueError('circuit family comparison bound')
                v=_unit(_v(a,b))
                if not v:continue
                t=_dot(_v(a,tip),v);length=math.dist(a,b)
                if -12<=t<=length+12 and abs(_cross(_v(a,tip),v))<=1.5 and abs(_dot(v,axis))>=math.cos(math.radians(15)):support.append((sid,v))
        if support:attached.append((ref,tip,axis,support))
    for ref,points,box in loops:
        hands=[]
        for arrow,tip,axis,support in attached:
            directions=[_dot(v,axis) for sid,v in support if sid==ref]
            if not directions:continue
            orientation=1 if directions[0]>=0 else -1
            vectors=[_v(a,b) for a,b in zip(points,points[1:]) if math.dist(a,b)>.05]
            turn=sum(math.degrees(math.atan2(_cross(a,b),_dot(a,b))) for a,b in zip(vectors,vectors[1:]))*orientation
            if abs(turn)>=135:hands.append('MD' if turn>0 else 'MG')
        result['boucle']['evidence'].append({'page':page,'vectorRef':ref,'boundsPdf':box,'hands':sorted(set(hands))})
    if loops:result['boucle'].update(state='signe',hands=sorted({h for e in result['boucle']['evidence'] for h in e['hands']}))
    for ref,tip,axis,support in attached:
        hands={c['hand'] for c in fork.get('circuits',[]) if c['source']['arrowRef']==ref}
        hands.update(result['boucle']['hands'] if any(sid in {x[0] for x in loops} for sid,v in support) else [])
        result['fleches']['evidence'].append({'page':page,'vectorRef':ref,'tipPdfXY':tip,'runways':sorted({c['runway'] for c in fork.get('circuits',[]) if c['source']['arrowRef']==ref}),'hands':sorted(hands)})
    if attached:result['fleches'].update(state='signe',hands=sorted({h for e in result['fleches']['evidence'] for h in e['hands']}))
    if not fork.get('stats'):result['fourche-finale']['state']='echec'
    elif fork.get('circuits'):result['fourche-finale'].update(state='signe',hands=sorted({c['hand'] for c in fork['circuits']}),evidence=[{'page':page,'runway':c['runway'],'hand':c['hand'],'vectorRef':c['source']['turnRef']} for c in fork['circuits']])
    if not isinstance(text,str) or len(text)>200000:raise ValueError('written circuit text bound')
    normalized=''.join(c for c in unicodedata.normalize('NFKD',text.casefold()) if not unicodedata.combining(c)).replace('’',"'")
    for line in normalized.splitlines():
        if len(line)>500:raise ValueError('written circuit line bound')
        mentions=[term for term,pattern in CIRCUIT_TEXT_PATTERNS if pattern.search(line)]
        if not mentions:continue
        match=re.fullmatch(r"(?:circuit(?: de piste)?|tdp|tour de piste)\s+(?:rwy|piste)\s+((?:0[1-9]|[12][0-9]|3[0-6])[lrc]?(?:/(?:0[1-9]|[12][0-9]|3[0-6])[lrc]?)?)\s*[:\-]?\s*(?:main\s+)?(gauche|droite|left hand|right hand|deux mains)",line.strip())
        hands=[] if not match else ['MG','MD'] if match[2]=='deux mains' else ['MG'] if match[2] in ('gauche','left hand') else ['MD']
        result['mention-ecrite']['evidence'].append({'page':page,'terms':mentions,'runways':match[1].upper().split('/') if match else [],'hands':hands})
        if len(result['mention-ecrite']['evidence'])>MAX_CIRCUIT_TEXT_MATCHES:raise ValueError('written circuit evidence bound')
    if result['mention-ecrite']['evidence']:result['mention-ecrite'].update(state='signe',hands=sorted({h for e in result['mention-ecrite']['evidence'] for h in e['hands']}))
    return result

def resolve_runway_verdict(runway,proof):
    """Closed reducer over reader-generated, per-runway evidence (no default hand)."""
    failures=[];families=proof.get('detectors',{})
    if proof.get('allPagesRead') is not True or proof.get('textComplete') is not True:failures.append('page-illisible')
    if proof.get('pageImage'):failures.append('page-image')
    if proof.get('runwayMatched') is not True:failures.append('piste-non-trouvee')
    valid_cycle=False
    try:valid_cycle=isinstance(proof.get('cycle'),str) and date.fromisoformat(proof['cycle']).isoformat()==proof['cycle']
    except ValueError:pass
    if not valid_cycle or proof.get('vectorPlanche') is not True:failures.append('detecteur-en-echec')
    if not isinstance(proof.get('sha256'),str) or not re.fullmatch(r'[a-f0-9]{64}',proof['sha256']) or not CIRCUIT_RW.fullmatch(runway):raise ValueError('invalid runway verdict identity')
    if set(families)!=set(CIRCUIT_FAMILIES) or any(v.get('state') not in ('rien','signe') for v in families.values()):failures.append('detecteur-en-echec')
    graphic=set();written=set();unknown=False
    for family,result in families.items():
        if result.get('state')!='signe':continue
        hands=set(result.get('hands',[]))
        if not hands or not hands<={'MG','MD'}:unknown=True
        if family=='mention-ecrite':written.update(hands)
        else:graphic.update(hands)
        if result.get('multipleCandidates'):failures.append('plusieurs-candidats')
    if proof.get('textMentions') and not graphic:failures.append('texte-et-dessin-en-conflit')
    if graphic and written and graphic!=written:failures.append('texte-et-dessin-en-conflit')
    if unknown:failures.append('detecteur-en-echec')
    if not graphic and not written and proof.get('referenceProtocol')!=CIRCUIT_REFERENCE_PROTOCOL:failures.append('detecteur-en-echec')
    if failures:verdict='doute';reason=next(x for x in CIRCUIT_DOUBTS if x in failures)
    else:
        hands=graphic|written;verdict='deux-mains' if hands=={'MG','MD'} else'main-gauche' if hands=={'MG'} else'main-droite' if hands=={'MD'} else'absence';reason=None
    return {'runway':runway,'verdict':verdict,'reason':reason,'sha256':proof.get('sha256'),'cycle':proof.get('cycle'),'reader':{'name':'vac_auto','version':CIRCUIT_READING},'proof':{**proof,'failures':sorted(set(failures))}}


def circuit_runway_labels(records):
    """Only a positioned runway/QFU pair establishes a direction label."""
    if len(records)>MAX_CIRCUIT_LABELS:raise ValueError('runway label bound')
    found=[];checks=0
    headings=[h for h in records if isinstance(h.get('text'),str) and CIRCUIT_QFU.fullmatch(h['text'].strip())]
    for r in records:
        text=r.get('text','').strip().upper()
        if not CIRCUIT_RW.fullmatch(text):continue
        checks+=len(headings)
        if checks>MAX_CIRCUIT_CHECKS:raise ValueError('runway label comparison bound')
        q=[h for h in headings if CIRCUIT_QFU.fullmatch(h.get('text','').strip()) and math.dist([r['x'],r['y']],[h['x'],h['y']])<=25 and abs((int(CIRCUIT_QFU.fullmatch(h['text'].strip())[1])-int(text[:2])*10+180)%360-180)<=5]
        if len(q)==1:found.append({'runway':text,'pdfXY':[r['x'],r['y']]})
    if len(found)>MAX_CIRCUIT_RUNWAYS*4:raise ValueError('runway label candidate bound')
    return found


def procedure_thresholds(body,icao):
    """Normalize exact proc-cycle runway records, binding their actual bytes."""
    if not isinstance(icao,str) or not re.fullmatch(r'[A-Z0-9]{4}',icao) or not isinstance(body,bytes) or not 1<=len(body)<=4000000:raise ValueError('procedure runway input bound')
    def unique(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise ValueError('duplicate procedure JSON key')
            result[key]=value
        return result
    try:document=json.loads(body,object_pairs_hook=unique)
    except (ValueError,UnicodeError,RecursionError):raise ValueError('procedure runway JSON') from None
    if not isinstance(document,dict) or type(document.get('schema'))is not int or document.get('schema')!=1 or document.get('icao')!=icao:raise ValueError('procedure runway identity')
    cycle=document.get('cycle')
    try:
        if not isinstance(cycle,str) or not re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}',cycle) or date.fromisoformat(cycle).isoformat()!=cycle:raise ValueError()
    except ValueError:raise ValueError('procedure runway cycle') from None
    runways=document.get('runways',[])
    if not isinstance(runways,list) or len(runways)>MAX_CIRCUIT_RUNWAYS:raise ValueError('procedure runway bound')
    rows=[];rejected=[];seen=set()
    for r in runways:
        if not isinstance(r,dict) or not isinstance(r.get('id'),str) or not CIRCUIT_RW.fullmatch(r['id']):raise ValueError('procedure runway designator')
        ident=r['id']
        if ident in seen:raise ValueError('duplicate procedure runway')
        seen.add(ident)
        position=[r.get('lon'),r.get('lat')]
        if r.get('approx',False) is not False or any(type(v) not in (int,float) or not math.isfinite(v) for v in position) or abs(position[0])>180 or abs(position[1])>90:
            rejected.append({'runway':ident,'reason':'approximate-or-missing-threshold'});continue
        opposite=f'{(int(ident[:2])+17)%36+1:02}'+({'L':'R','R':'L','C':'C'}.get(ident[2:],'') )
        source=r.get('source')
        if source is not None and (not isinstance(source,str) or len(source)>256):raise ValueError('procedure runway source')
        displaced=r.get('displaced');dthr=r.get('dthr')
        if displaced is not None and (type(displaced) not in (int,float) or not math.isfinite(displaced) or not 0<=displaced<=100000):raise ValueError('procedure runway displacement')
        if dthr is not None:
            if not isinstance(dthr,dict) or set(dthr)-{'lat','lon','elev'} or any(type(dthr.get(k)) not in (int,float) or not math.isfinite(dthr[k]) for k in ('lat','lon')) or abs(dthr['lat'])>90 or abs(dthr['lon'])>180:raise ValueError('procedure displaced threshold')
            if dthr.get('elev') is not None and (type(dthr['elev']) not in (int,float) or not math.isfinite(dthr['elev'])):raise ValueError('procedure displaced elevation')
        rows.append({'runway':ident,'runwayId':'/'.join(sorted((ident,opposite))),'coordinates':position,'datum':'WGS84','source':r.get('source'),'displaced':r.get('displaced'),'dthr':r.get('dthr')})
    return {'schema':1,'kind':'vac-runway-thresholds','icao':icao,'sha256':hashlib.sha256(body).hexdigest(),'cycle':cycle,'effective':None,'thresholds':rows,'rejected':rejected}


def circuit_runway_matches(objects,records,cal,base,icao,cycle,text):
    """Recoup two exact source thresholds with a unique convex runway strip."""
    if not isinstance(base,dict) or base.get('kind')!='vac-runway-thresholds' or base.get('schema')!=1 or base.get('icao')!=icao:return []
    rows=base.get('thresholds',[])
    if not isinstance(rows,list) or len(rows)>MAX_CIRCUIT_RUNWAYS:raise ValueError('runway threshold bound')
    if not cal or base.get('cycle')!=cycle or not isinstance(cycle,str) or not re.search(r'WGS[ -]?84',text,re.I):return []
    if not isinstance(base.get('sha256'),str) or not re.fullmatch(r'[a-f0-9]{64}',base['sha256']):return []
    strips=[]
    for obj in objects:
        if not isinstance(obj,dict):raise ValueError('runway object')
        path=obj.get('path') or []
        if not isinstance(path,(tuple,list)) or any(not isinstance(c,(tuple,list)) or not c or c[0] not in ('m','l','c','v','y','h') or len(c)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[c[0]] or any(not _point(p) for p in c[1:]) for c in path):raise ValueError('runway command')
        if not obj.get('fill') or not _black(obj.get('non_stroking_color')) or not 4<=len(path)<=6 or any(c[0] not in ('m','l','h') for c in path):continue
        pts=[list(c[1]) for c in path if len(c)>1]
        if pts and pts[0]==pts[-1]:pts.pop()
        if len(pts)!=4:continue
        edges=[_v(pts[i],pts[(i+1)%4]) for i in range(4)];lengths=[math.hypot(*v) for v in edges];i=max(range(4),key=lengths.__getitem__);axis=_unit(edges[i])
        if not axis or min(lengths)<.5 or max(lengths)<12 or max(lengths)<4*min(lengths):continue
        signs=[_cross(edges[j],edges[(j+1)%4]) for j in range(4)]
        if not(all(x>0 for x in signs) or all(x<0 for x in signs)):continue
        strips.append((obj['ref'],pts,axis))
    labels=circuit_runway_labels(records);result=[]
    for row in rows:
        runway=row.get('runway');position=row.get('coordinates');pair=[r for r in rows if r.get('runwayId')==row.get('runwayId') and r.get('runway')!=runway]
        if not isinstance(runway,str) or not CIRCUIT_RW.fullmatch(runway):raise ValueError('runway threshold designator')
        evidence={'runway':runway,'matched':False,'source':{'sha256':base['sha256'],'cycle':base['cycle']},'candidates':[]}
        if len(pair)!=1 or row.get('datum')!='WGS84' or pair[0].get('datum')!='WGS84':result.append(evidence);continue
        positions=[position,pair[0].get('coordinates')]
        if any(not isinstance(ll,list) or len(ll)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in ll) or abs(ll[0])>180 or abs(ll[1])>90 for ll in positions):raise ValueError('runway threshold coordinates')
        try:ends=[inverse_xy(cal,ll) for ll in positions]
        except (ValueError,TypeError,KeyError,ZeroDivisionError):result.append(evidence);continue
        if not all(_point(x) for x in ends):result.append(evidence);continue
        named=[r for r in labels if r['runway']==runway and math.dist(r['pdfXY'],ends[0])<=25]
        if len(named)!=1:result.append(evidence);continue
        for ref,pts,axis in strips:
            # Both source thresholds must lie on the same printed strip, not a
            # nearest-runway guess. Drawing tolerance is recorded, never metres.
            xs=[_dot(_v(pts[0],x),axis) for x in pts];ys=[_cross(axis,_v(pts[0],x)) for x in pts]
            if all(all(_cross(_v(pts[j],pts[(j+1)%4]),_v(pts[j],x))*(1 if _cross(_v(pts[0],pts[1]),_v(pts[1],pts[2]))>0 else -1)>=-2*math.dist(pts[j],pts[(j+1)%4]) for j in range(4)) for x in ends) and all(min(xs)-2<=_dot(_v(pts[0],x),axis)<=max(xs)+2 and min(ys)-2<=_cross(axis,_v(pts[0],x))<=max(ys)+2 for x in ends) and math.dist(*ends)>=.5*(max(xs)-min(xs)):
                evidence['candidates'].append({'vectorRef':ref,'thresholdsPdfXY':ends,'drawingTolerancePt':2,'labelPdfXY':named[0]['pdfXY']})
        evidence['matched']=len(evidence['candidates'])==1
        result.append(evidence)
    return result


def circuit_runway_verdicts(pages,assessment,thresholds=None,icao=None):
    """Compile complete per-direction evidence; no guessed map/base alignment."""
    labels={r['runway'] for p in pages for r in p.get('circuits',[])}
    base=[];rejected=[]
    if isinstance(thresholds,dict) and thresholds.get('kind')=='vac-runway-thresholds' and thresholds.get('schema')==1 and (icao is None or thresholds.get('icao')==icao):
        rejected=thresholds.get('rejected',[])
        if not isinstance(rejected,list) or len(rejected)>MAX_CIRCUIT_RUNWAYS:raise ValueError('runway rejection bound')
        base=thresholds.get('thresholds',[])
        if not isinstance(base,list) or len(base)>MAX_CIRCUIT_RUNWAYS:raise ValueError('runway base bound')
    if base or rejected:labels=set()
    labels.update(r['runway'] for r in rejected if isinstance(r,dict) and isinstance(r.get('runway'),str) and CIRCUIT_RW.fullmatch(r['runway']))
    labels.update(r['runway'] for r in base if isinstance(r,dict) and isinstance(r.get('runway'),str) and CIRCUIT_RW.fullmatch(r['runway']))
    if len(labels)>MAX_CIRCUIT_RUNWAYS:raise ValueError('runway verdict bound')
    rows=[]
    for runway in sorted(labels):
        detectors={name:{'state':'rien','hands':[],'evidence':[]} for name in CIRCUIT_FAMILIES}
        for p in pages:
            for name in CIRCUIT_FAMILIES:
                part=p.get('circuitDetectors',{}).get(name,{'state':'echec','hands':[],'evidence':[]})
                evidence=[e for e in part['evidence'] if (e.get('runway')==runway or runway in e.get('runways',[]))]
                unassigned=[e for e in part['evidence'] if not e.get('runway') and not e.get('runways')]
                # Unassigned signs are a doubt on all runways, never a borrowed hand.
                if part['state']=='echec':detectors[name]['state']='echec'
                elif evidence or unassigned:
                    if detectors[name]['state']!='echec':detectors[name]['state']='signe'
                    detectors[name]['evidence'].extend(evidence+unassigned)
                    detectors[name]['hands']=sorted(set(detectors[name]['hands'])|{h for e in evidence for h in (e.get('hands') or ([e['hand']] if 'hand' in e else []))})
                    if unassigned:detectors[name]['multipleCandidates']=True
                if len(detectors[name]['evidence'])>MAX_CIRCUIT_TEXT_MATCHES:
                    detectors[name]['evidenceOverflow']=detectors[name].get('evidenceOverflow',0)+len(detectors[name]['evidence'])-MAX_CIRCUIT_TEXT_MATCHES
                    detectors[name]['evidence']=detectors[name]['evidence'][:MAX_CIRCUIT_TEXT_MATCHES];detectors[name]['state']='echec'
        for part in detectors.values():part['hands']=sorted(set(part['hands']))
        proof={'sha256':assessment['sha256'],'cycle':assessment['cycle'],'allPagesRead':assessment['allPagesRead'],'textComplete':assessment['textScan']['complete'],
            'pageImage':any(p.get('rasterImageCount',0)>0 for p in pages),'vectorPlanche':any(p.get('runwayLabels') and p.get('nativePathCount',0)>0 for p in pages),
            'runwayMatched':any(m.get('matched') is True for p in pages for m in p.get('runwayMatches',[]) if m['runway']==runway),'runwayMatchEvidence':[m for p in pages for m in p.get('runwayMatches',[]) if m['runway']==runway],'thresholdSource':None if not thresholds else {k:thresholds.get(k) for k in ('sha256','cycle','effective')},
            'thresholds':[r for r in base if r.get('runway')==runway],'thresholdRejected':[r for r in rejected if r.get('runway')==runway],
            'referenceProtocol':None,'detectors':detectors,'textMentions':bool(assessment['textScan']['mentions']),
            'unread':['family-reference-qualification-incomplete'],'pages':assessment['pageEvidence']}
        rows.append(resolve_runway_verdict(runway,proof))
    return rows


def circuit_source_sha(path):
    digest=hashlib.sha256();size=0
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(65536),b''):
            size+=len(block)
            if size>32*1024*1024:raise ValueError('automatic VAC source byte bound')
            digest.update(block)
    return digest.hexdigest()


def automatic_seed(entry):
    """Return transient selections, based on graphics and graticules only. Never mark these as reviewed."""
    import pdfplumber
    from pypdf import PdfReader
    result={};audit={'sources':{},'candidateCount':0};reference_arp=None
    thresholds=entry.get('runwayThresholds')
    if entry.get('procedureFile') is not None:
        with Path(entry['procedureFile']).open('rb') as stream:body=stream.read(4000001)
        thresholds=procedure_thresholds(body,entry['icao'])
    for kind,source in entry['sources'].items():
        digest=circuit_source_sha(source['file'])
        if source.get('sha256') not in (None,digest):raise ValueError('automatic VAC source digest changed')
        reader=PdfReader(source['file']);pages=[];texts=[];arp=None;expected_pages=len(reader.pages)
        with pdfplumber.open(source['file'])as pdf:
            native_pages=len(pdf.pages)
            for n,(raw,p)in enumerate(zip(reader.pages,pdf.pages),1):
                text,records=text_records(raw,p.height);texts.append(text)
                if arp is None:arp=arp_position(text)or reference_arp
                if arp is not None:reference_arp=arp
                # Only map pages carry a usable calibrated graticule; tables and profiles are not map geometry.
                vertical,horizontal=ticks(p)
                if len(vertical)>=2 and len(horizontal)>=2:records.extend(coordinate_records(p,raw))
                cal=automatic_calibration(p,records,arp)if len(vertical)>=2 and len(horizontal)>=2 else None
                candidates=candidate_vectors(p,cal['mapBoundsPdf']if cal else None)
                native=[]
                families={name:{'state':'echec','hands':[],'evidence':[]} for name in CIRCUIT_FAMILIES}
                circuit_read={'circuits':[],'unread':['circuit-unread'],'stats':{}}
                try:
                    if len(p.curves)+len(p.lines)+len(p.rects)>MAX_CIRCUIT_OBJECTS:raise ValueError('circuit page object bound')
                    native=[dict(o,ref=prefix+str(i)) for prefix,items in [('C',p.curves),('L',p.lines)] for i,o in enumerate(items)]
                    circuit_read=circuit_rows(native,records,text,entry['icao'],kind,n,digest)
                    families=circuit_family_detectors(native,records,text,circuit_read,n)
                except ValueError as error:
                    circuit_read['unread']=[str(error)]

                if circuit_read['circuits'] and families['fourche-finale']['state']=='echec':families['fourche-finale']={'state':'signe','hands':sorted({c['hand'] for c in circuit_read['circuits']}),'evidence':[{'page':n,'runway':c['runway'],'hand':c['hand'],'vectorRef':c['source']['turnRef']} for c in circuit_read['circuits']]}
                runway_labels=[];runway_matches=[]
                try:
                    runway_labels=circuit_runway_labels(records)
                    if len(p.curves)+len(p.lines)+len(p.rects)>MAX_CIRCUIT_OBJECTS:raise ValueError('runway page object bound')
                    rectangles=[dict(o,ref='R'+str(i),path=[['m',[o['x0'],o['top']]],['l',[o['x1'],o['top']]],['l',[o['x1'],o['bottom']]],['l',[o['x0'],o['bottom']]],['h']]) for i,o in enumerate(p.rects)]
                    runway_matches=circuit_runway_matches(native+rectangles,records,cal,thresholds,entry['icao'],source.get('cycle'),text)
                except ValueError as error:circuit_read['unread'].append(str(error))
                pages.append({'pdfPage':n,'widthPt':p.width,'heightPt':p.height,'text':text,'calibration':cal,'vectors':[(r,ink)for r,ink,obj in candidates],
                    'features':automatic_features(p,cal,entry['icao'],kind,n)if cal else [],
                    'calibrationStatus':'candidate'if cal else'not_resolved','circuits':circuit_read['circuits'],'circuitUnread':circuit_read['unread'],'circuitStats':circuit_read['stats'],'circuitDetectors':families,'runwayLabels':runway_labels,'runwayMatches':runway_matches,'nativePathCount':len(p.curves)+len(p.lines)+len(p.rects),'rasterImageCount':len(p.images)})
        audit['sources'][kind]={'pages':pages,'arp':arp,'terrainElevationFt':None,'fatoElevationFt':None,'sha256':digest,'circuits':[row for page in pages for row in page['circuits']]}
        first='\n'.join(texts[:2]);alt=re.search(r'ALT\s+AD\s*:\s*(\d+)',first);fato=re.search(r'ALT\s+FATO\s*:\s*(\d+)',first)
        if alt:audit['sources'][kind]['terrainElevationFt']=int(alt[1])
        if fato:audit['sources'][kind]['fatoElevationFt']=int(fato[1])
        audit['sources'][kind]['circuitAssessment']=circuit_assessment(pages,expected_pages,native_pages,digest,source.get('cycle'))
        audit['sources'][kind]['runwayVerdicts']=circuit_runway_verdicts(pages,audit['sources'][kind]['circuitAssessment'],thresholds,entry['icao'])
        audit['candidateCount']+=sum(len(p['features'])for p in pages)
    audit['vac']={'runwayVerdicts':{kind:chart['runwayVerdicts'] for kind,chart in audit['sources'].items()},'circuitAssessments':{kind:chart['circuitAssessment'] for kind,chart in audit['sources'].items()},'circuitReading':CIRCUIT_READING,'circuits':[row for chart in audit['sources'].values() for row in chart['circuits']]}
    return audit

def extract_automatic(entry):
    from vac_parser import extract_points
    audit=automatic_seed(entry);code=entry['icao'];a={'schema':2,'ad':code,'status':'candidate','label':'Extraction automatique, à relire',
        'analysis':{'status':'calculé','scope':'none','notes':['Sélections automatiques candidates ; pistes, sens et conditions non validés.']},
        'source':entry['sources'].get('VAC')or next(iter(entry['sources'].values())),'generatedAt':stamp(),'points':[],'routes':[],'notes':[],
        'vac':{'schemaVersion':'1.0','sources':entry['sources'],'charts':{},'circuits':[],'circuitCandidates':[],'terrainElevationFt':None,'fatoElevationFt':None,
            'extractionMode':'automatic_candidates','circuitReading':CIRCUIT_READING,'circuitAssessments':copy.deepcopy(audit['vac']['circuitAssessments']),'runwayVerdicts':copy.deepcopy(audit['vac']['runwayVerdicts']),'corrections':{'applied':0,'stale':[]},'quality':{'reviewRequired':True,'unresolvedMapPages':[]}}}
    for kind,chart in audit['sources'].items():
        source=entry['sources'][kind];pages=[]
        a['vac']['circuits'].extend(copy.deepcopy(chart['circuits']))
        # Some heliports have an AIP data chapter alongside their graphic VAC.
        # Its page numbers belong to that supplemental file, never to the map.
        if source.get('supplements'):
            from pypdf import PdfReader
            for extra in source['supplements']:
                for number,raw in enumerate(PdfReader(extra['file']).pages,1):
                    a['notes'].append({'chartKind':kind,'page':number,'title':extra['name']+' · p.'+str(number),
                        'sourceSupplement':True,'sourceFile':extra['file'],'sourceSha256':extra['sha256'],'text':normalise(raw.extract_text()or'')})
        texts=[p['text']for p in chart['pages']];a['points'].extend(extract_points(texts,code,kind))
        if chart['terrainElevationFt']is not None:a['vac']['terrainElevationFt']=chart['terrainElevationFt']
        if chart['fatoElevationFt']is not None:a['vac']['fatoElevationFt']=chart['fatoElevationFt']
        if chart['arp']:a['vac'].setdefault('referencePoints',{})[kind]=chart['arp']
        for p in chart['pages']:
            a['notes'].append({'chartKind':kind,'page':p['pdfPage'],'title':kind+' · p.'+str(p['pdfPage']),'text':p['text']})
            for m in re.finditer(r'(?<!\d)(\d{3,5})\s*\(\s*(\d{2,5})\s*\)',p['text']):
                alt,hgt=map(int,m.groups())
                if 100<=alt<=20000 and 50<=hgt<=10000:a['vac']['circuitCandidates'].append({'chartKind':kind,'pdfPage':p['pdfPage'],'altitudeFt':alt,'heightFt':hgt,'runways':None,'hand':None,'sourceText':m[0],'status':'unassigned_candidate'})
            if p['calibration']:
                for f in p['features']:f['sourceSha256']=source['sha256']
                pages.append({'pdfPage':p['pdfPage'],'widthPt':p['widthPt'],'heightPt':p['heightPt'],'calibration':p['calibration'],
                    'image':f'{kind}-{code}-{p["pdfPage"]}.png','features':p['features']})
            elif p['vectors']:a['vac']['quality']['unresolvedMapPages'].append({'chartKind':kind,'pdfPage':p['pdfPage'],'rawVectorCount':len(p['vectors']),'reason':'Graticule non résolu ; géométrie non positionnée.'})
        a['vac']['quality'].setdefault('circuitUnread',[]).extend({'chartKind':kind,'page':p['pdfPage'],'reasons':p['circuitUnread']} for p in chart['pages'] if p['circuitUnread'])
        a['vac']['charts'][kind]={'status':'automatic_candidate','source':source,'pages':pages,'notes':['Tracés détectés par couleur et épaisseur ; identité et restrictions à contrôler.'],'displayColor':'#181818'if kind=='VAC'else'#009c48'}
    sync_routes(a)
    return a
