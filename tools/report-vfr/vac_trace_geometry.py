"""Pure native geometry extension of the automatic VAC reader.
READS: native commands/labels of an explicitly supplied original VAC/VACH PDF page.
WRITES: none; returns source-page JSON only.
PRODUCT FAMILY (assembler only): data/sia/vac/<ICAO>.json
No base, previous product, filesystem, network, clock or inferred closing edge.
"""
import json,math,re

TRACE_SCHEMA=1
TRACK_WIDTH_MIN=1.28
TRACK_WIDTH_MAX=1.52
MAX_OUTPUT_CHARS=4000000
MAX_SOURCE_OUTPUT_CHARS=8000000
MAX_OBJECTS=6000
MAX_SOURCE_COMMANDS=250000
MAX_COMMANDS=32768
MAX_PATH_COMMANDS=512
MAX_FRAGMENTS=512
MAX_SAMPLES=20000
MAX_ARROWS=64
MAX_CHECKS=50000
MAX_LABELS=4096
MAX_RECIPROCAL_LABEL_DISTANCE=45
TOLERANCE_PT=.25
FRAME='pdfplumber-mediabox-after-rotate-top-left'
_LAYOUT=re.compile(r'VISUAL\s+(?:LANDING|APPROACH|CIRCUIT)|ATTERRISSAGE\s+[AÀ]\s+VUE|APPROCHE\s+[AÀ]\s+VUE',re.I)
LANDING=re.compile(r'VISUAL\s+LANDING|ATTERRISSAGE\s+[AÀ]\s+VUE',re.I)
_REF=re.compile(r'[CL][0-9]{1,6}')
_RW=re.compile(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?')
_QFU=re.compile(r'([0-3][0-9]{2})[°º]')


def _point(p):return isinstance(p,(tuple,list)) and len(p)==2 and all(type(v) in (int,float) and abs(v)<=10000 and math.isfinite(v) for v in p)
def has_no_fill_area(obj):
    """An open move/line has zero fill area even with the PDF fill flag set."""
    if not obj.get('fill'):return True
    if obj.get('fill') is not True:return False
    path=obj.get('path')
    return (isinstance(path,(list,tuple)) and len(path)==2
            and all(isinstance(c,(list,tuple)) and len(c)==2 for c in path)
            and path[0][0]=='m' and path[1][0]=='l'
            and _point(path[0][1]) and _point(path[1][1])
            and math.dist(path[0][1],path[1][1])>1e-8)


def _v(a,b):return [b[0]-a[0],b[1]-a[1]]
def _dot(a,b):return a[0]*b[0]+a[1]*b[1]
def _cross(a,b):return a[0]*b[1]-a[1]*b[0]
def _unit(v):
    n=math.hypot(*v)
    return [x/n for x in v] if n>.000001 else None


def rgb(color):
    """Explicit finite PDF Gray/RGB/CMYK operands only; unknown stays unknown."""
    if type(color) in (int,float):color=[color]
    if not isinstance(color,(tuple,list)) or len(color) not in (1,3,4) or any(type(v) not in (int,float) or not 0<=v<=1 or not math.isfinite(v) for v in color):return None
    if len(color)==1:return [color[0]]*3
    if len(color)==4:
        c,m,y,k=color;return [(1-c)*(1-k),(1-m)*(1-k),(1-y)*(1-k)]
    return list(color)


def _paint(color,ink):
    value=rgb(color)
    return value is not None and (max(value)<.08 if ink=='black' else value[0]<.2 and value[1]>.5 and value[2]<.35 if ink=='green' else value[0]>.4 and value[1]<.35 and value[2]>.4)


def _distance(p,a,b):
    v=_v(a,b);n=_dot(v,v);t=min(1,max(0,_dot(_v(a,p),v)/n)) if n else 0
    return math.dist(p,[a[k]+v[k]*t for k in (0,1)]),t


def _mid(a,b):return [(a[0]+b[0])/2,(a[1]+b[1])/2]


def _dart(path):
    if not 3<=len(path)<=6 or any(c[0] not in ('m','l','h') for c in path):return None
    pts=[list(c[1]) for c in path if len(c)>1]
    if pts and pts[-1]==pts[0]:pts.pop()
    if len(pts)==3:
        lengths=[math.dist(pts[(i+1)%3],pts[(i+2)%3]) for i in range(3)];order=sorted(range(3),key=lengths.__getitem__)
        if lengths[order[1]]<1.3*lengths[order[0]]:return None
        tip=pts[order[0]];base=[sum(pts[i][k] for i in range(3) if i!=order[0])/2 for k in (0,1)]
    elif len(pts)==4:
        turns=[_cross(_v(pts[i-1],pts[i]),_v(pts[i],pts[(i+1)%4])) for i in range(4)];positive=[i for i,x in enumerate(turns) if x>1e-6];negative=[i for i,x in enumerate(turns) if x< -1e-6]
        if len(positive)==1 and len(negative)==3:notch=positive[0]
        elif len(negative)==1 and len(positive)==3:notch=negative[0]
        else:return None
        tip=pts[(notch+2)%4];base=[(pts[(notch-1)%4][k]+pts[(notch+1)%4][k])/2 for k in (0,1)]
    else:return None
    axis=_unit(_v(base,tip))
    return (tip,base,axis) if axis and 4<=math.dist(base,tip)<=20 else None


def arrow_shape(obj,ink):
    """Validated source dart geometry; no inference from a symbol's colour alone."""
    if not isinstance(obj,dict) or not obj.get('fill') or not _paint(obj.get('non_stroking_color'),ink):return None
    path=obj.get('path')
    if not isinstance(path,(list,tuple)) or not 3<=len(path)<=6:return None
    if any(not isinstance(c,(list,tuple)) or not c or c[0] not in ('m','l','h') or len(c)!={'m':2,'l':2,'h':1}[c[0]] or any(not _point(p) for p in c[1:]) for c in path):return None
    return _dart(path)


def read(objects,labels,text,*,sha256,page,size,kind,bounds=None,ink='black',styles='solid',stroke_family='standard'):
    if stroke_family not in ('standard','short-dash','thin-dash') or stroke_family in ('short-dash','thin-dash') and styles!='published':raise ValueError('native trace stroke family')
    if styles not in ('solid','published'):raise ValueError('native trace style selector')
    if ink not in ('black','green','purple'):raise ValueError('native trace ink')
    """Retain measured black tracks, native subpaths and exact endpoint topology.

    This is geometry evidence, never a complete/operational circuit verdict.
    Separate subpaths, masks, crossings and gaps never acquire a connecting edge.
    """
    if not isinstance(objects,list) or len(objects)>MAX_OBJECTS:raise ValueError('native trace object bound')
    if not isinstance(labels,list) or len(labels)>MAX_LABELS:raise ValueError('native trace label bound')
    if not isinstance(text,str) or len(text)>200000:raise ValueError('native trace text bound')
    if not isinstance(sha256,str) or not re.fullmatch(r'[a-f0-9]{64}',sha256) or type(page)is not int or not 1<=page<=2000 or kind not in ('VAC','VACH','procedure-plan'):raise ValueError('native trace source identity')
    if not isinstance(size,(tuple,list)) or len(size)!=2 or not all(type(v) in (int,float) and 20<=v<=4000 and math.isfinite(v) for v in size):raise ValueError('native trace page size')
    if bounds is not None and (not isinstance(bounds,(tuple,list)) or len(bounds)!=4 or not _point(bounds[:2]) or not _point(bounds[2:]) or bounds[0]>=bounds[2] or bounds[1]>=bounds[3]):raise ValueError('native trace map bounds')
    clean=[]
    for r in labels:
        if not isinstance(r,dict) or not isinstance(r.get('text'),str) or len(r['text'])>500 or not _point([r.get('x'),r.get('y')]):raise ValueError('native trace label')
        clean.append({'text':r['text'],'pdfXY':[r['x'],r['y']]})
    seen=set();commands=0
    for obj in objects:
        if not isinstance(obj,dict) or not isinstance(obj.get('ref'),str) or not _REF.fullmatch(obj['ref']) or obj['ref'] in seen:raise ValueError('native trace object identity')
        seen.add(obj['ref']);path=obj.get('path')
        if path is None:path=[]
        if not isinstance(path,(tuple,list)):raise ValueError('native trace commands')
        commands+=len(path)
        if commands>MAX_SOURCE_COMMANDS:raise ValueError('native trace source command bound')
    stats={'objects':len(objects),'sourceCommands':commands,'commands':0,'candidatePaths':0,'otherInk':0,'outsideScope':0,'fragments':0,'samples':0,'components':0,'arrows':0,'checks':0,'rejected':0}
    result={'schema':TRACE_SCHEMA,'sha256':sha256,'page':page,'chartKind':kind,'frame':FRAME,'sizePt':list(size),'boundsPdf':None if bounds is None else list(bounds),'verdict':'doute','reason':'detecteur-en-echec','complete':False,'nativeGeometryRead':False,'labels':[],'fragments':[],'components':[],'arrows':[],'runwayAxes':[],'directedTurns':[],'directedBends':[],'rejected':[],'stats':stats,'unread':['semantic-identity-unqualified','runway-assignment-unqualified','conditions-unread','georeferencing-unqualified']}
    if styles=='published':result['unread'].append('stroke-pattern-meaning-unread')
    if stroke_family=='short-dash':result['unread'].append('short-dash-family-unqualified')
    if kind!='procedure-plan' and not _LAYOUT.search(text):result['unread'].append('unsupported-native-trace-layout');return result
    fragments=[];darts=[]
    def push(points,p):
        stats['samples']+=1
        if stats['samples']>MAX_SAMPLES:raise ValueError('native trace sample bound')
        points.append(list(p))
    def cubic(points,a,b,c,d,depth=0):
        if max(_distance(b,a,d)[0],_distance(c,a,d)[0])<=TOLERANCE_PT:push(points,d);return
        if depth>=20:raise ValueError('native trace subdivision bound')
        ab,bc,cd=_mid(a,b),_mid(b,c),_mid(c,d);abc,bcd=_mid(ab,bc),_mid(bc,cd);middle=_mid(abc,bcd)
        cubic(points,a,ab,abc,middle,depth+1);cubic(points,middle,bcd,cd,d,depth+1)
    def checked():
        stats['checks']+=1
        if stats['checks']>MAX_CHECKS:raise ValueError('native trace comparison bound')
    # Classify each label once. Irrelevant labels also spend the work budget;
    # no arrow may rescan the entire page's text looking for a heading.
    runway_labels=[];heading_labels=[]
    for r in clean:
        checked();rw=_RW.fullmatch(r['text'].strip());q=_QFU.fullmatch(r['text'].strip())
        if rw:runway_labels.append(r)
        if q:heading_labels.append((r,int(q[1])))
        if rw or q or re.search(r'\b(?:CIRCUIT|TDP|DEP|ARR|FATO|HEL)\b|TOUR DE PISTE',r['text'],re.I):result['labels'].append(r)
        if len(result['labels'])>256:raise ValueError('native trace context label bound')
    # Reciprocal printed designators are another source-only axis proof. They
    # do not repair an unread degree glyph or import base threshold coordinates.
    reciprocal=[]
    if bounds is not None:
        in_map=[r for r in runway_labels if bounds[0]<=r['pdfXY'][0]<=bounds[2] and bounds[1]<=r['pdfXY'][1]<=bounds[3]]
        for r in in_map:
            rw=r['text'].strip();opposite=f'{(int(rw[:2])+17)%36+1:02d}'+{'L':'R','R':'L','C':'C'}.get(rw[2:],'')
            for other in in_map:
                checked()
                if other['text'].strip()!=opposite:continue
                length=math.dist(r['pdfXY'],other['pdfXY'])
                if 20<=length<=500:reciprocal.append((r,other,_unit(_v(r['pdfXY'],other['pdfXY']))))
        result['runwayAxes']=[{'runway':r['text'].strip(),'labelPdfXY':r['pdfXY'],'oppositeRunway':other['text'].strip(),'oppositePdfXY':other['pdfXY']} for r,other,_ in reciprocal]
    for obj in sorted(objects,key=lambda x:x['ref']):
        path=obj.get('path') or [];width=obj.get('linewidth');dash=obj.get('dash')
        dot_width=stroke_family=='short-dash' and type(width) in (int,float) and 2.1<=width<=2.4 and isinstance(dash,(list,tuple)) and len(dash)==2 and isinstance(dash[0],(list,tuple)) and len(dash[0])==2 and all(type(v) in (int,float) and 0<=v<=1000 for v in dash[0]) and 0<dash[0][0]<=.1*width and 1.5*width<=dash[0][1]<=3*width
        thin_width=(stroke_family=='thin-dash' and type(width) in (int,float) and .45<=width<=.65
                    and isinstance(dash,(list,tuple)) and len(dash)==2 and isinstance(dash[0],(list,tuple)) and len(dash[0])==2
                    and all(type(v) in (int,float) for v in dash[0]) and abs(dash[0][0]-4)<=.1 and abs(dash[0][1]-2)<=.1)
        stroke=bool(obj.get('stroke')) and has_no_fill_area(obj) and type(width) in (int,float) and ((TRACK_WIDTH_MIN<=width<=TRACK_WIDTH_MAX if stroke_family!='thin-dash' else False) or dot_width or thin_width)

        selected=stroke and _paint(obj.get('stroking_color'),ink)
        arrow=bool(obj.get('fill')) and _paint(obj.get('non_stroking_color'),ink) and 3<=len(path)<=6
        if stroke and not selected:stats['otherInk']+=1
        if not selected and not arrow:continue
        stats['commands']+=len(path)
        if stats['commands']>MAX_COMMANDS:raise ValueError('native trace command bound')
        if selected:stats['candidatePaths']+=1
        invalid=None
        if len(path)>MAX_PATH_COMMANDS:invalid='path-command-bound'
        elif any(not isinstance(c,(tuple,list)) or not c or c[0] not in ('m','l','c','v','y','h') or len(c)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[c[0]] or any(not _point(p) for p in c[1:]) for c in path):invalid='unsupported-command'
        elif not path or path[0][0]!='m':invalid='missing-move'
        if invalid is None:
            active=False
            for c in path:
                if c[0]=='m':active=True
                elif not active:invalid='command-after-close';break
                elif c[0]=='h':active=False
        if invalid:
            if selected:result['rejected'].append({'objectRef':obj['ref'],'reason':invalid})
            continue
        if arrow:
            dart=_dart(path)
            if dart:
                darts.append((obj['ref'],dart))
                if len(darts)>MAX_ARROWS:raise ValueError('native trace arrow bound')
        if not selected:continue
        dash=obj.get('dash');pattern={'array':[],'phase':0}
        if styles=='solid':
            if dash and (not isinstance(dash,(tuple,list)) or dash[0]):result['rejected'].append({'objectRef':obj['ref'],'reason':'dashed-track-unqualified'});continue
        elif dash is not None:
            if not isinstance(dash,(tuple,list)) or len(dash)!=2 or not isinstance(dash[0],(tuple,list)) or len(dash[0])>16 or any(type(v) not in (int,float) or not 0<=v<=1000 for v in dash[0]) or type(dash[1]) not in (int,float) or not 0<=dash[1]<=10000 or dash[0] and not any(dash[0]):
                result['rejected'].append({'objectRef':obj['ref'],'reason':'unsupported-stroke-pattern'});continue
            pattern={'array':list(dash[0]),'phase':dash[1]}
        points=[];source=[];subpath=0;closed=False;first_command=0
        def flush(last_command):
            nonlocal points,source,subpath,closed
            if len(points)>=2:
                if bounds is not None and any(not bounds[0]<=p[0]<=bounds[2] or not bounds[1]<=p[1]<=bounds[3] for p in points):stats['outsideScope']+=1
                else:
                    if len(fragments)>=MAX_FRAGMENTS:raise ValueError('native trace fragment bound')
                    fragments.append({**({'strokePattern':pattern,'strokeWidthPt':width} if styles=='published' else {}),'id':obj['ref']+':'+str(subpath),'objectRef':obj['ref'],'subpath':subpath,'commandRange':[first_command,last_command],'commands':source,'pdfXY':points,'closed':closed or points[0]==points[-1],'usage':'unclassified','runways':[],'arrows':[]})
            points=[];source=[];subpath+=1;closed=False
        for index,c in enumerate(path):
            op=c[0]
            if op=='m':
                if source:flush(index-1)
                first_command=index;push(points,c[1]);source=[[op,list(c[1])]]
            elif op=='h':
                if not points:raise ValueError('native trace close without move')
                source.append(['h']);push(points,points[0]);closed=True;flush(index)
            else:
                if not points:
                    result['rejected'].append({'objectRef':obj['ref'],'reason':'command-after-close'});break
                source.append([op,*[list(p) for p in c[1:]]])
                if op=='l':push(points,c[1])
                else:
                    controls=list(c[1:]) if op=='c' else [points[-1],c[1],c[2]] if op=='v' else [c[1],c[2],c[2]]
                    cubic(points,points[-1],*controls)
        if source:flush(len(path)-1)
    # Endpoint equality groups source fragments only. No edge is added and a
    # crossing/interior touch/nearby endpoint is never treated as a junction.
    parent=list(range(len(fragments)));endpoint={}
    def root(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for i,f in enumerate(fragments):
        for p in (f['pdfXY'][0],f['pdfXY'][-1]):
            point=tuple(p)
            if point in endpoint:parent[root(i)]=root(endpoint[point])
            else:endpoint[point]=i
    for ref,(tip,base,axis) in darts:
        supports=[]
        for f in fragments:
            pts=f['pdfXY'];box=[min(p[0] for p in pts),min(p[1] for p in pts),max(p[0] for p in pts),max(p[1] for p in pts)];checked()
            if not box[0]-2<=base[0]<=box[2]+2 or not box[1]-2<=base[1]<=box[3]+2:continue
            for a,b in zip(pts,pts[1:]):
                checked();direction=_unit(_v(a,b))
                if direction and min(_distance(tip,a,b)[0],_distance(base,a,b)[0])<=1.5 and abs(_dot(direction,axis))>=math.cos(math.radians(15)):
                    supports.append(f['id']);break
        if supports:
            associations=[]
            for r in runway_labels:
                rw=r['text'].strip()
                checked();toward=_unit(_v(tip,r['pdfXY']))
                if not toward or not 2<=math.dist(tip,r['pdfXY'])<=30 or _dot(axis,toward)<math.cos(math.radians(50)):continue
                headings=[]
                for h,q in heading_labels:
                    checked()
                    if q<=360 and abs((q-int(rw[:2])*10+180)%360-180)<=5 and math.dist(r['pdfXY'],h['pdfXY'])<=25:headings.append(h)
                if len(headings)==1:associations.append({'runway':rw,'labelPdfXY':r['pdfXY'],'headingText':headings[0]['text'],'headingPdfXY':headings[0]['pdfXY']})
            paired=[]
            for r,other,direction in reciprocal:
                checked()
                if math.dist(tip,r['pdfXY'])<=MAX_RECIPROCAL_LABEL_DISTANCE and _dot(axis,direction)>=math.cos(math.radians(25)):
                    paired.append({'runway':r['text'].strip(),'labelPdfXY':r['pdfXY'],'oppositeRunway':other['text'].strip(),'oppositePdfXY':other['pdfXY'],'method':'reciprocal-published-labels'})
            # Conflicting or duplicate positioned identities remain ambiguous.
            if paired and (not associations or {p['runway'] for p in paired}!={p['runway'] for p in associations}):associations.extend(paired)
            runways=[associations[0]['runway']] if len(associations)==1 else []
            result['arrows'].append({'objectRef':ref,'tipPdfXY':list(tip),'basePdfXY':list(base),'axisPdf':list(axis),'fragments':sorted(supports),'ambiguous':len(supports)!=1 or len(associations)>1,'runwayEvidence':associations,'runways':runways})
            for f in fragments:
                if f['id'] in supports:f['arrows'].append(ref);f['runways']=sorted(set(f['runways'])|set(runways))
    # Retain arrow-oriented source bends, including long return bends. Exact
    # shaft endpoints may carry a separate final bend; no gap is bridged.
    for arrow in result['arrows']:
        if not LANDING.search(text):continue
        shafts=[]
        for f in fragments:
            checked()
            if f['id'] not in arrow['fragments']:continue
            if f['closed']:
                signs=set()
                for a,b in zip(f['pdfXY'],f['pdfXY'][1:]):
                    checked();direction=_unit(_v(a,b))
                    if direction and min(_distance(arrow['tipPdfXY'],a,b)[0],_distance(arrow['basePdfXY'],a,b)[0])<=1.5 and abs(_dot(direction,arrow['axisPdf']))>=math.cos(math.radians(15)):signs.add(1 if _dot(direction,arrow['axisPdf'])>0 else -1)
                if len(signs)==1:shafts.append((f['id'],f['pdfXY'] if next(iter(signs))>0 else list(reversed(f['pdfXY'])),False))
                continue
            for pts in (f['pdfXY'],list(reversed(f['pdfXY']))):
                checked();tangent=_unit(_v(pts[-2],pts[-1]))
                if tangent and math.dist(arrow['tipPdfXY'],pts[-1])<=20 and _dot(tangent,arrow['axisPdf'])>=math.cos(math.radians(15)):
                    straight=True
                    for p in pts:
                        checked()
                        if abs(_cross(_v(pts[0],p),arrow['axisPdf']))>1.5:straight=False
                    shafts.append((f['id'],pts,straight))
        for f in fragments:
            checked();oriented=[]
            for pts in (f['pdfXY'],list(reversed(f['pdfXY']))):
                checked();tangent=_unit(_v(pts[-2],pts[-1]))
                for ref,shaft,straight in shafts:
                    checked()
                    if ref==f['id']:
                        if pts==shaft:oriented.append((pts,[]))
                        continue
                    if tangent is None:continue
                    incoming=_unit(_v(shaft[0],shaft[1]))
                    distance,station=_distance(pts[-1],shaft[0],shaft[-1])
                    if 0<=station<=1 and _dot(_v(pts[-1],arrow['basePdfXY']),arrow['axisPdf'])>0 and _dot(_v(shaft[0],pts[-1]),incoming or [0,0])>=0 and _dot(_v(pts[-1],shaft[-1]),incoming or [0,0])>=0 and distance<=1.5 and incoming and _dot(tangent,incoming)>=math.cos(math.radians(15)):
                        # Only a straight, arrow-supported shaft transfers the
                        # printed direction to an adjacent source bend.
                        if straight:oriented.append((pts,[ref]))
            if len(oriented)!=1:continue
            pts,via=oriented[0];vectors=[]
            for a,b in zip(pts,pts[1:]):
                checked()
                if math.dist(a,b)>.05:vectors.append(_v(a,b))
            angles=[]
            for a,b in zip(vectors,vectors[1:]):
                checked();angles.append(math.degrees(math.atan2(_cross(a,b),_dot(a,b))))
            if f['closed'] and len(vectors)>1:
                checked();angles.append(math.degrees(math.atan2(_cross(vectors[-1],vectors[0]),_dot(vectors[-1],vectors[0]))))
            total=sum(angles);signs={1 if x>0 else -1 for x in angles if abs(x)>.5}
            counter=sum(abs(x) for x in angles if x*total<0)
            short_dash=stroke_family=='short-dash' and 2.1<=f.get('strokeWidthPt',0)<=2.4
            bounded_inflection=short_dash and 55<=abs(total)<=125 and counter<=20+1e-8
            if short_dash:
                if not bounded_inflection:continue
            elif len(signs)!=1 or not 55<=abs(total)<=395:continue

            bend={'hand':'MD' if total>0 else 'MG','arrowRef':arrow['objectRef'],'fragment':f['id'],'viaFragments':via,'signedTurnDegrees':round(total,6),'sha256':sha256,'page':page,'requiresReview':True,'unread':['circuit-use-unqualified','conditions-unread','runway-base-crosscheck-pending']}
            if bounded_inflection:bend.update(curveRule='short-dash-bounded-inflection',counterTurnDegrees=round(counter,6))
            result['directedBends'].append(dict(bend,family='final-turn' if abs(total)<=125 else 'return-bend' if abs(total)<=210 else 'loop-fragment'))
            if len(arrow['runways'])==1 and abs(total)<=210:result['directedTurns'].append(dict(bend,runway=arrow['runways'][0]))
    groups={}
    for i,f in enumerate(fragments):groups.setdefault(root(i),[]).append(f)
    for group in groups.values():
        degree={}
        for f in group:
            for p in (f['pdfXY'][0],f['pdfXY'][-1]):degree[tuple(p)]=degree.get(tuple(p),0)+1
        topology='branched' if any(n>2 for n in degree.values()) else 'closed' if all(n==2 for n in degree.values()) else 'open'
        result['components'].append({'fragments':sorted(f['id'] for f in group),'topology':topology,'arrows':sorted({a for f in group for a in f['arrows']}),'runways':sorted({r for f in group for r in f['runways']}),'hand':None,'complete':False})
    result['components'].sort(key=lambda g:g['fragments'])
    result['fragments']=fragments;stats.update(fragments=len(fragments),components=len(groups),arrows=len(result['arrows']),rejected=len(result['rejected']));result['nativeGeometryRead']=not result['rejected']
    if len(groups)>1:result['unread'].append('disconnected-source-fragments')
    if not fragments:result['unread'].append('no-measured-native-track')
    if len(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT_CHARS:raise ValueError('native trace output bound')
    return result


# Source-only arrow kernel shared by native chart families.
native_dart = _dart
