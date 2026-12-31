"""Pure cartographic break/box evidence, not flight geometry.
READS: same-original native paths, captured fragments/darts and positioned captions.
WRITES: none; JSON for data/sia/vac/<ICAO>.json assembly.
No IO, base, previous output, clock, airport or object-ID dispatch.
"""
import copy,json,math,re
from vac_track_geometry import Budget,point,unit,dot,cross,bbox,distance

MAX_OBJECTS=6000
MAX_COMMANDS=250000
MAX_CIRCLES=256
MAX_LABELS=4096
MAX_REFERENCES=64
MAX_OUTPUT=1000000
MAX_WORK=500000
LABEL=re.compile(r'[A-Z][A-Z0-9]{0,5}')


def _black(c):
    if type(c) in (float,int):return 0<=c<.1
    if not isinstance(c,(list,tuple)) or any(type(v) not in (int,float) or not 0<=v<=1 for v in c):return False
    return (len(c)==1 and c[0]<.1 or len(c)==3 and max(c)<.1 or len(c)==4 and c[3]>.9)


def _reference_ink(color):
    from vac_trace_geometry import rgb
    value=rgb(color)
    if value is None:return None
    r,g,b=value
    return 'black' if max(value)<.1 else 'green' if g>.2 and g>r*1.3 and g>b*1.2 else 'purple' if r>.25 and b>.2 and g<min(r,b)*.8 else None


def _circle(o):
    path=o.get('path') or []
    if len(path)==6 and path[-1][0]=='h':path=path[:-1]
    if len(path)!=5 or [c[0] for c in path]!=['m','c','c','c','c'] or not o.get('stroke') or _reference_ink(o.get('stroking_color')) is None:return None
    if any(len(c)!=(2 if i==0 else 4) or any(not point(p) for p in c[1:]) for i,c in enumerate(path)):return None
    ends=[path[0][1]]+[c[-1] for c in path[1:]]
    if math.dist(ends[0],ends[-1])>.05:return None
    center=[sum(p[k] for p in ends[:4])/4 for k in (0,1)];r=math.dist(center,ends[0])
    if not 4<=r<=12:return None
    for a,z,c in zip(ends,ends[1:],path[1:]):
        u=unit(center,a);v=unit(center,z)
        if u is None or v is None or abs(math.dist(center,z)-r)>.03*r or abs(dot(u,v))>.03:return None
        sign=1 if cross(u,v)>0 else -1
        ta=[-u[1]*sign,u[0]*sign];tz=[-v[1]*sign,v[0]*sign]
        if math.dist(c[1],[a[k]+ta[k]*r*.55228475 for k in (0,1)])>.04*r or math.dist(c[2],[z[k]-tz[k]*r*.55228475 for k in (0,1)])>.04*r:return None
    return {'objectRef':o['ref'],'centerPdf':center,'radiusPdfPt':r,'commands':copy.deepcopy(o['path'])}


def _break(f,long=False):
    p=f['points'];w=f['strokeWidthPt']
    if len(p) in (9,11):
        redundant=[i for i in range(1,len(p)-1) if distance(p[i],p[i-1],p[i+1])<=.05*w]
        if len(redundant)!=1:return None
        p=[v for i,v in enumerate(p) if i!=redundant[0]]
    if f['ink'] not in ('black','green','purple') or f['closed'] or len(p) not in (8,10) or f['strokePattern'].get('array') or not 1.2<=w<=1.7:return None
    n=len(p);four=n==8;candidates=[]
    for reverse in (False,True):
        q=list(reversed(p)) if reverse else p;u=unit(q[0],q[-1]);v=unit(q[-2],q[-1]);first=unit(q[0],q[1])
        if u is None or v is None or first is None or min(dot(u,v),dot(u,first))<math.cos(math.radians(5)):continue
        ts=[dot([z[k]-q[0][k] for k in (0,1)],u) for z in q];ns=[cross(u,[z[k]-q[0][k] for k in (0,1)]) for z in q]
        if not 15<=ts[-1]<=(5000 if long else 65) or long and not((6 if four else 10)<=ts[n-2]-ts[1]<=(45 if four else 65)) or any(b-a<.25*w for a,b in zip(ts,ts[1:])):continue
        if max(abs(ns[i]) for i in (0,1,n-2,n-1))>.75*w:continue
        if any(not (1 if four else 1.5)*w<=abs(value)<=(3 if four else 4)*w for value in ns[2:n-2]) or any(a*b>=0 for a,b in zip(ns[2:n-3],ns[3:n-2])):continue
        if min(ts[i+1]-ts[i] for i in range(2,n-3))<.5*w or max(ts[i+1]-ts[i] for i in range(2,n-3))>3*w:continue
        candidates.append({'startPdf':copy.deepcopy(q[0]),'endPdf':copy.deepcopy(q[-1]),'axisPdf':u,'reversed':reverse})
    return candidates


def _triangle(o):
    from vac_trace_geometry import rgb
    path=o.get('path') or []
    if path and path[-1][0]=='h':path=path[:-1]
    if len(path)!=4 or [c[0] for c in path]!=['m','l','l','l'] or any(len(c)!=2 or not point(c[1]) for c in path):return None
    pts=[c[1] for c in path]
    if math.dist(pts[0],pts[-1])>.05 or not o.get('stroke') or o.get('fill') and (rgb(o.get('non_stroking_color')) is None or min(rgb(o.get('non_stroking_color')))<.99) or not .3<=o.get('linewidth',0)<=.8:return None
    lengths=[math.dist(a,b) for a,b in zip(pts,pts[1:])]
    if not 4<=min(lengths)<=max(lengths)<=9 or max(lengths)/min(lengths)>1.15:return None
    color=rgb(o.get('stroking_color'))
    if color is None:return None
    r,g,b=color;ink='black' if max(color)<.1 else 'green' if g>.2 and g>r*1.3 and g>b*1.2 else 'purple' if r>.25 and b>.2 and g<min(r,b)*.8 else None
    if ink not in ('black','green','purple'):return None
    return {'objectRef':o['ref'],'ink':ink,'centerPdf':[sum(p[k] for p in pts[:3])/3 for k in (0,1)],'commands':copy.deepcopy(o['path'])}


def _rectangle(f,arrows,cs,charge):
    p=[]
    for z in f['points']:
        if not p or math.dist(z,p[-1])>.000001:p.append(z)
    dash=f['strokePattern'].get('array') or []
    if f['ink']!='black' or not f['closed'] or len(p)!=5 or math.dist(p[0],p[-1])>.02 or not .4<=f['strokeWidthPt']<=.65 or len(dash)!=2 or not 3.8<=dash[0]<=4.2 or not 1.8<=dash[1]<=2.2:return None
    if any(f['id'] in a['fragments'] for a in arrows.values()):return None
    lengths=[math.dist(a,b) for a,b in zip(p,p[1:])];small,big=min(lengths),max(lengths)
    if not 4<=small<=12 or not 10<=big<=25 or not 1<=big/small<=4:return None
    directions=[unit(a,b) for a,b in zip(p,p[1:])]
    if any(v is None for v in directions) or any(abs(dot(directions[i],directions[(i+1)%4]))>.035 for i in range(4)) or abs(lengths[0]-lengths[2])>.1 or abs(lengths[1]-lengths[3])>.1:return None
    i=lengths.index(big);u=directions[i];center=[sum(z[k] for z in p[:4])/4 for k in (0,1)];marks=[]
    for c in cs:
        charge()
        if c['text'] not in ('x','X'):continue
        b=c['box'];q=[(b[k]+b[k+2])/2-center[k] for k in (0,1)];along=dot(q,u);aside=cross(u,q)
        if abs(along)<=big/2+12 and abs(aside)<=small*2:marks.append((along,aside,c))
    qualified=len(marks)>=2 and max(x[0] for x in marks)-min(x[0] for x in marks)>=big*.4 and not any(m[1]*marks[0][1]<0 for m in marks)
    # A tiny dashed rectangle without a flight arrow is unqualified cartography.
    # Keep its source geometry in the audit, never promote it to a flown loop.
    if not qualified:return {'role':'cartographic-box-unqualified','reason':'small-dashed-box-without-flight-evidence','drawable':False,'fragment':f['id'],'pointsPdf':copy.deepcopy(p),'marks':[]}
    return {'role':'cartographic-box-unqualified','reason':'small-dashed-box-with-cross-marks','drawable':False,'fragment':f['id'],'pointsPdf':copy.deepcopy(p),'marks':[copy.deepcopy(m[2]) for m in marks]}


def classify(fragments,arrows,captions,native,*,sha256,page,kind,budget):
    own=Budget(MAX_WORK)
    def charge(n=1):own.charge(n);budget.charge(n)
    if len(fragments)>512 or len(arrows)>448 or len(captions)>8192 or native is not None and (not isinstance(native,list) or len(native)>MAX_OBJECTS):raise ValueError('cartographic symbol input bound')
    circles=[];triangles=[];commands=0;by_ref={}
    for o in native or []:
        charge()
        if not isinstance(o,dict) or not isinstance(o.get('ref'),str) or not re.fullmatch(r'[CL][0-9]{1,6}',o['ref']):raise ValueError('cartographic native identity')
        if o['ref'] in by_ref:raise ValueError('duplicate cartographic native identity')
        by_ref[o['ref']]=o
        path=o.get('path') or []
        if not isinstance(path,(list,tuple)):raise ValueError('cartographic native commands')
        commands+=len(path);charge(len(path))
        if commands>MAX_COMMANDS:raise ValueError('cartographic command bound')
        triangle=_triangle(o)
        if triangle:
            if len(triangles)>=MAX_CIRCLES:raise ValueError('cartographic triangle bound')
            triangles.append(triangle)
        circle=_circle(o)
        if circle:
            if len(circles)>=MAX_CIRCLES:raise ValueError('cartographic circle bound')
            circles.append(circle)
    labels={}
    for c in captions:
        charge()
        if LABEL.fullmatch(c['text']):
            key=(c['text'],tuple(c['box']))
            if key not in labels:
                if len(labels)>=MAX_LABELS:raise ValueError('cartographic label bound')
                labels[key]=c
    targets=[]
    for circle in circles:
        for c in labels.values():
            charge();b=c['box'];corners=[[b[i],b[j]] for i in (0,2) for j in (1,3)]
            if all(math.dist(p,circle['centerPdf'])<=circle['radiusPdfPt']+1 for p in corners):targets.append({'id':c['text'],'label':copy.deepcopy(c),'circle':circle})
    excluded=[];references=[];straightened=[]
    for f in fragments:
        charge();original=by_ref.get(f['id'].split(':')[0]);path=(original or {}).get('path') or []
        straight=bool(path) and all(c and c[0] in ('m','l','h') for c in path) and sum(c[0]=='m' for c in path)==1
        box=_rectangle(f,arrows,captions,charge) if straight else None
        if box:
            box['source']={'sha256':sha256,'page':page,'fragment':f['id']};excluded.append(box);continue
        shape=(_break(f) or _break(f,True)) if straight and len(path) in (8,9,10,11) and [c[0] for c in path]==['m']+['l']*(len(path)-1) else None
        if not shape:continue
        matches=[]
        for s in shape:
            for (ink,_),a in arrows.items():
                charge()
                if ink!=f['ink'] or f['id'] not in a['fragments'] or dot(s['axisPdf'],a['axisPdf'])<math.cos(math.radians(5)):continue
                gap=[a['tipPdfXY'][k]-s['endPdf'][k] for k in (0,1)]
                if not 0<=dot(gap,s['axisPdf'])<=12 or abs(cross(s['axisPdf'],gap))>1.5:continue
                matches.append((s,a))
        reference=None;found={}
        if len(matches)==1:
            s,a=matches[0];found={}
            for t in targets:
                charge()
                if math.dist(t['circle']['centerPdf'],a['tipPdfXY'])<=2*t['circle']['radiusPdfPt']:
                    key=(t['id'],tuple(t['label']['box']));found.setdefault(key,[]).append(t)
            target=None
            if len(found)==1:
                group=next(iter(found.values()));target={'id':group[0]['id'],'label':group[0]['label'],'enclosures':[t['circle'] for t in group]}
            reference={'id':'point-reference-p'+str(page)+'-'+str(len(references)),'kind':'point-reference','drawable':False,'chartKind':kind,'target':target,'stem':s,'source':{'sha256':sha256,'page':page,'fragment':f['id'],'symbolPointsPdf':copy.deepcopy(f['points']),'arrow':copy.deepcopy(a)},'requiresReview':True,'unread':['target-coordinate-unresolved']+([] if target else ['target-label-unresolved' if not found else 'ambiguous-target-label'])}
            if found:
                if len(references)+len(straightened)>=MAX_REFERENCES:raise ValueError('cartographic reference bound')
                references.append(reference);continue
        marker_matches={}
        for stem in shape:
            hits=[]
            for triangle in triangles:
                charge();delta=[triangle['centerPdf'][k]-stem['endPdf'][k] for k in (0,1)]
                # Native marker placement can overlap the terminal stroke. Its
                # colour does not supply the track's category or phase.
                if -2*f['strokeWidthPt']<=dot(delta,stem['axisPdf'])<=15 and abs(cross(stem['axisPdf'],delta))<=2*f['strokeWidthPt']:hits.append(triangle)
            if hits:marker_matches[stem['reversed']]=(stem,hits)
        if marker_matches:
            if len(straightened)+len(references)>=MAX_REFERENCES:raise ValueError('cartographic reference bound')
            if any(len(hits)!=1 for stem,hits in marker_matches.values()) or len({hits[0]['objectRef'] for stem,hits in marker_matches.values()})!=len(marker_matches):
                excluded.append({'role':'point-reference-unresolved','reason':'ambiguous-triangle-target','drawable':False,'fragment':f['id'],'pointsPdf':copy.deepcopy(f['points']),'source':{'sha256':sha256,'page':page}});continue
            stem,hits=marker_matches.get(False,next(iter(marker_matches.values())));triangle=hits[0];origin=marker_matches.get(not stem['reversed'])
            proof={'fragment':f['id'],'startPdf':origin[1][0]['centerPdf'] if origin else stem['startPdf'],'endPdf':triangle['centerPdf'],'axisPdf':stem['axisPdf'],'symbolPointsPdf':copy.deepcopy(f['points']),'target':triangle,'sha256':sha256,'page':page,'requiresReview':True}
            if origin:proof['startTarget']=origin[1][0]
            straightened.append(proof);continue
        if reference is not None and _break(f):
            if len(references)+len(straightened)>=MAX_REFERENCES:raise ValueError('cartographic reference bound')
            references.append(reference);continue
        excluded.append({'role':'point-reference-unresolved','reason':'reference-direction-or-target-unread','drawable':False,'fragment':f['id'],'pointsPdf':copy.deepcopy(f['points']),'source':{'sha256':sha256,'page':page}})
    result={'schema':1,'sha256':sha256,'page':page,'chartKind':kind,'references':references,'straightened':straightened,'excluded':excluded,'stats':{'commands':commands,'circles':len(circles),'labels':len(labels),'references':len(references),'excluded':len(excluded),'work':own.work}}
    if len(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('cartographic symbol output bound')
    return result
