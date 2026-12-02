"""Pure legend-matched graphic-glyph reader for visual holding diagrams.

The embedded legend supplies the ring and arrow templates. No State, font name,
Unicode character or glyph index defines the family. Matrix placement must agree
with independent native character boxes. PDF geometry is not a flown centerline.
"""
import copy
import hashlib
import json
import math

from vfr_circuit_vectors import _distance, _segments, _validate


def _rect(box):
    return (isinstance(box,list) and len(box)==4 and all(type(v) in (int,float) and math.isfinite(v) and abs(v)<100000 for v in box)
            and box[0]<box[2] and box[1]<box[3])


def _inside(box,frame):
    return frame[0]<=box[0] and frame[1]<=box[1] and box[2]<=frame[2] and box[3]<=frame[3]


def _black(g):
    c=g.get('fillRgba')
    return (isinstance(c,list) and len(c)==4 and all(type(v) is int and 0<=v<=255 for v in c)
            and max(c[:3])<=50 and c[3]==255 and type(g.get('embedded')) is int and g['embedded']==1
            and all(type(g.get(k)) is int and g[k]==0 for k in ('unicodeError','generated','renderMode')))


def select_metadata(meta,labels,viewports,size):
    """Select a legend from physical evidence; used before native glyph loading."""
    if (not isinstance(meta,list) or len(meta)>50000 or not isinstance(labels,list) or len(labels)>5000
            or not isinstance(viewports,list) or len(viewports)>16 or not isinstance(size,list) or len(size)!=2):
        raise ValueError('glyph metadata bound')
    if not all(type(v) in (int,float) and math.isfinite(v) and 20<=v<=4000 for v in size):raise ValueError('invalid page size')
    for g in meta:
        if (not isinstance(g,dict) or not _rect(g.get('bbox')) or type(g.get('index')) is not int or not 0<=g['index']<50000
                or not isinstance(g.get('fontToken'),str) or not 1<=len(g['fontToken'])<=40):raise ValueError('invalid glyph metadata')
    for label in labels:
        if not isinstance(label,dict) or not isinstance(label.get('text'),str) or len(label['text'])>500 or not _rect(label.get('bbox')):
            raise ValueError('invalid diagram label')
    captions=[l for l in labels if ' '.join(l['text'].upper().split())=='VISUAL HOLDING PATTERN']
    if len(captions)!=1:raise ValueError('missing or ambiguous visual-holding legend')
    caption=captions[0];cb=caption['bbox'];candidates=[]
    for g in meta:
        b=g['bbox'];w,h=b[2]-b[0],b[3]-b[1]
        if (_black(g) and w>30 and h>15 and w>=(cb[2]-cb[0])*.4
                and abs((b[0]+b[2]-cb[0]-cb[2])/2)<=(cb[2]-cb[0])*.25 and -2<=b[1]-cb[3]<=20):candidates.append(g)
    if len(candidates)!=1:raise ValueError('missing or ambiguous holding legend glyph')
    reference=candidates[0];b=reference['bbox']
    if not _inside(b,[0,0,*size]):raise ValueError('legend outside source page')
    margin=min(20,max(4,(b[3]-b[1])*.35));envelope=[b[0]-margin,b[1]-margin,b[2]+margin,b[3]+margin]
    seeds=[g for g in meta if _black(g) and _inside(g['bbox'],envelope) and max(g['bbox'][2]-g['bbox'][0],g['bbox'][3]-g['bbox'][1])>=(b[3]-b[1])*.22]
    fonts=sorted({g['fontToken'] for g in seeds})
    if not 1<=len(fonts)<=4 or len(seeds)>12:raise ValueError('ambiguous legend symbol cohort')
    frames=[]
    for vp in viewports:
        if not isinstance(vp,dict):raise ValueError('invalid viewport metadata')
        measure=vp.get('/Measure')
        if not isinstance(measure,dict) or measure.get('/Subtype')!='/GEO':continue
        raw=vp.get('/BBox')
        if not isinstance(raw,list) or len(raw)!=4 or not all(type(v) in (int,float) and math.isfinite(v) for v in raw):raise ValueError('invalid physical viewport')
        frame=[min(raw[0],raw[2]),min(raw[1],raw[3]),max(raw[0],raw[2]),max(raw[1],raw[3])]
        if not _rect(frame) or not _inside(frame,[0,0,*size]):raise ValueError('viewport outside page')
        if (frame[2]-frame[0])*(frame[3]-frame[1])>size[0]*size[1]*.2:frames.append(frame)
    frames=[list(f) for f in dict.fromkeys(tuple(f) for f in frames)]
    if len(frames)!=1 or _inside(b,frames[0]):raise ValueError('map/legend separation unread')
    return {'reference':reference['index'],'fonts':fonts,'envelope':envelope,'mapFrame':frames[0],'caption':copy.deepcopy(caption)}


def _signature(g):
    return hashlib.sha256(json.dumps(g['commands'],separators=(',',':'),allow_nan=False).encode()).hexdigest()


def _placed(g,size):
    if (not _black(g) or not isinstance(g.get('matrix'),list) or len(g['matrix'])!=6
            or not isinstance(g.get('origin'),list) or len(g['origin'])!=2
            or any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>100000 for v in g['matrix']+g['origin'])
            or type(g.get('fontSize')) not in (int,float) or g['fontSize']!=1):raise ValueError('unqualified native glyph placement')
    a,b,c,d,_,_=g['matrix'];ox,oy=g['origin'];scale=g['fontSize']
    if abs(a*d-b*c)<1e-8:raise ValueError('singular glyph placement')
    def point(p):return [ox+scale*(a*p[0]+c*p[1]),oy+scale*(b*p[0]+d*p[1])]
    raw=g['commands'];ps=[p for cmd in raw for p in cmd[1:]]
    if not ps:raise ValueError('missing embedded glyph outline')
    rb=[min(p[0] for p in ps),min(p[1] for p in ps),max(p[0] for p in ps),max(p[1] for p in ps)]
    corners=[point(p) for p in ([rb[0],rb[1]],[rb[0],rb[3]],[rb[2],rb[1]],[rb[2],rb[3]])]
    expected=[min(p[0] for p in corners),min(p[1] for p in corners),max(p[0] for p in corners),max(p[1] for p in corners)]
    error=max(abs(x-y) for x,y in zip(expected,g['bbox']))
    if error>.15:raise ValueError('glyph matrix disagrees with native character box')
    commands=[[cmd[0],*[point(p) for p in cmd[1:]]] for cmd in raw]
    return {'glyph':g['index'],'commandsPdf':commands,'contoursPdf':_segments(commands,.1),'nativeBoxErrorPt':error,
            'sourceGlyphSignature':_signature(g),'fillRgba':g['fillRgba'][:],
            'coordinateUnits':'PDF points, origin bottom-left','sampleErrorPt':.1}


def _area(points):
    return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(points,points[1:]))/2


def _outer(placed):
    contours=placed['contoursPdf']
    if len(contours)!=2 or any(len(c)<6 or c[0]!=c[-1] for c in contours):raise ValueError('unread ring contours')
    if _area(contours[0])*_area(contours[1])>=0:raise ValueError('ring hole winding unread')
    areas=sorted((abs(_area(c)),i) for i,c in enumerate(contours))
    if not areas[1][0]>20 or not .7<areas[0][0]/areas[1][0]<.99:raise ValueError('unread ring/hole geometry')
    return contours[areas[1][1]]


def _triangle(g):
    commands=g['commands']
    if (not commands or commands[-1]!=['h'] or sum(c[0]=='m' for c in commands)!=1
            or sum(c[0]=='h' for c in commands)!=1):return None
    points=[]
    for cmd in g['commands']:
        if cmd[0]=='c':return None
        if cmd[0] in ('m','l') and cmd[1] not in points:points.append(cmd[1])
    return points if len(points)==3 and abs(_area(points+[points[0]]))>1e-8 else None


def _arrow(g,index,size):
    raw=_triangle(g)
    if raw is None:raise ValueError('unread arrow triangle')
    posed=_placed(g,size);matrix=g['matrix'];scale=g['fontSize'];origin=g['origin']
    def point(p):return [origin[0]+scale*(matrix[0]*p[0]+matrix[2]*p[1]),origin[1]+scale*(matrix[1]*p[0]+matrix[3]*p[1])]
    tip=point(raw[index]);others=[point(p) for j,p in enumerate(raw) if j!=index];base=[(others[0][k]+others[1][k])/2 for k in (0,1)]
    return {'glyph':g['index'],'tipPdf':tip,'basePdf':base,'nativeBoxErrorPt':posed['nativeBoxErrorPt']}


def _alignment(arrow,contour):
    tip,base=arrow['tipPdf'],arrow['basePdf'];v=[tip[i]-base[i] for i in (0,1)];length=math.hypot(*v)
    if length==0:raise ValueError('degenerate arrow')
    matches=[]
    for a,b in zip(contour,contour[1:]):
        dist=_distance(tip,a,b);seg=math.dist(a,b)
        if seg:matches.append((dist,(v[0]*(b[0]-a[0])+v[1]*(b[1]-a[1]))/(length*seg)))
    return min(matches,key=lambda m:m[0])


def read(native):
    """Read ring footprints and source arrow direction; no world transform."""
    empty={'holds':[],'warnings':[],'complete':False,'unread':['georeferencing','named-point-association','flight-centerline','operational-altitude-assignment','clipping-and-occlusion']}
    try:
        if not isinstance(native,dict) or type(native.get('schema')) is not int or native['schema']!=1:raise ValueError('invalid native glyph diagram')
        glyphs=native['glyphs'];size=native['sizePt']
        if not isinstance(glyphs,list) or len(glyphs)>500:raise ValueError('glyph outline bound')
        paths=[{'object':g['index'],'commands':g['commands'],'stroke':False,'fillRule':2,'widthPt':0,'dashPt':[],
                'stroke_rgba':[0,0,0,255],'fill_rgba':g['fillRgba']} for g in glyphs]
        if sum(len(p['commands']) for p in paths)>50000:raise ValueError('glyph command bound')
        _validate({'schema':1,'sizePt':size,'paths':paths,'labels':[]})
        selection=select_metadata(glyphs,native['labels'],native['viewports'],size)
        reference=next(g for g in glyphs if g['index']==selection['reference']);refsig=_signature(reference)
        refplaced=_placed(reference,size);reference_outer=_outer(refplaced)
        candidates=[g for g in glyphs if _black(g) and _inside(g['bbox'],selection['envelope']) and _triangle(g)]
        tips=set();legend_evidence=[]
        for g in candidates:
            possible=[]
            for i in range(3):
                a=_arrow(g,i,size);distance,cosine=_alignment(a,reference_outer)
                if distance<=2.5 and abs(cosine)>.9:possible.append((i,1 if cosine>0 else -1,a))
            if len(possible)!=1:raise ValueError('legend arrow tip is ambiguous')
            i,sign,a=possible[0];sig=_signature(g)
            tips.add(sig);legend_evidence.append({**a,'tipVertex':i,'alongOuter':sign})
        if len(legend_evidence)<2 or len({a['alongOuter'] for a in legend_evidence})!=1:raise ValueError('legend arrow semantics incomplete')
        holds=[]
        for g in glyphs:
            if _black(g) and _signature(g)==refsig and _inside(g['bbox'],selection['mapFrame']):
                placed=_placed(g,size);outer=_outer(placed)
                holds.append({**placed,'outerContourPdf':outer,'arrows':[],'diagramDirection':'unknown',
                              'geographicGeometry':None,'flightCenterline':None,'status':'source-glyph-geometry-only'})
        if not holds:raise ValueError('no legend-matched map holding glyph')
        if len(holds)>32 or sum(len(c) for h in holds for c in h['contoursPdf'])>50000:raise ValueError('holding sample bound')
        warnings=[]
        for g in glyphs:
            sig=_signature(g)
            if not _black(g) or sig not in tips or not _inside(g['bbox'],selection['mapFrame']):continue
            near=[]
            for vertex in range(3):
                arrow=_arrow(g,vertex,size)
                for i,h in enumerate(holds):
                    dist,cosine=_alignment(arrow,h['outerContourPdf'])
                    if dist<=2.5 and abs(cosine)>.9:near.append((i,vertex,dist,cosine,arrow))
            if len(near)!=1:warnings.append('unassigned or ambiguous map arrow '+str(g['index']));continue
            i,vertex,dist,cosine,arrow=near[0];holds[i]['arrows'].append({**arrow,'tipVertex':vertex,'distancePdfPt':dist,'tangentCosine':cosine,'alongOuter':1 if cosine>0 else -1})
        for h in holds:
            signs={a['alongOuter'] for a in h['arrows']}
            if len(h['arrows'])>=2 and len(signs)==1:
                h['diagramDirection']='counterclockwise' if _area(h['outerContourPdf'])*next(iter(signs))>0 else 'clockwise'
            else:warnings.append('holding arrow direction unresolved '+str(h['glyph']))
        return {**empty,'holds':holds,'warnings':warnings,'legend':{'glyph':reference['index'],'caption':selection['caption'],'arrowEvidence':legend_evidence},
                'physicalMapFrame':selection['mapFrame'],'georeferencingApplied':False}
    except (ValueError,TypeError,KeyError,StopIteration,OverflowError) as e:
        empty['warnings']=[str(e)];return empty
