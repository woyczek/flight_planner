"""Pure positioned source captions and masks for VAC/VACH drawn tracks.
READS: same-original source words, native glyphs and original text.
WRITES: none; metadata for data/sia/vac/<ICAO>.json assembly.
No IO, prior product/base, inferred unit, operating permission or host clock.
"""
import math,re,unicodedata
from vac_track_geometry import box,point,bbox,distance,inside,unit,dot,cross

MAX_WORDS=4096
MAX_CAPTIONS=8192
MAX_MASKS=512
MAX_METADATA=128
MAX_CAPTION_CHARS=500
TYPES=(('ultralight',r'\b(?:ULM|ULTRALIGHTS?|MICROLIGHTS?)\b'),('glider',r'\b(?:PLANEURS?|GLIDERS?|GLD)\b'),('towing',r'\b(?:REMORQUEURS?|TRACTEURS?|TOWING|CABLE TOW)\b'),('helicopter',r'\b(?:HELICOPTERES?|HELICOPTERS?|ROTORCRAFT)\b'),('powered-aircraft',r'\b(?:AVIONS?(?: MOTEUR)?|POWERED ACFT)\b'),('jet',r'\bJETS?\b'),('turboprop',r'\bTURBOPROPS?\b'))
TYPE_PATTERNS=[(kind,re.compile(pattern)) for kind,pattern in TYPES]
NEGATION=re.compile(r'\b(?:NO|NOT|EXCEPT|UNLESS|SAUF|INTERDIT(?:E|S|ES)?|PROHIBITED|FORBIDDEN)\b')
PAIR=re.compile(r'^(?:(?:DEP|DEPART|DEPARTURE|ARR|ARRIVEE|ARRIVAL|TDP) +)?([0-9]{2,5}) *\( *([0-9]{2,5}) *\)(?: +(?:DEP|DEPART|ARR|TDP))?$')
NUM=re.compile(r'^[0-9]{2,5}$')
PAREN=re.compile(r'^\( *([0-9]{2,5}) *\)$')
FL=re.compile(r'^FL *([0-9]{2,3})$')
ALT=re.compile(r'^(?:(ALT|HGT|DEP|ARR|TDP) +)?([0-9]{2,5}) *(FT|AMSL|ASFC|AGL|AAL)$')
CONDITIONS=re.compile(r'\b(?:RADIO|MAX|MIN|SEULEMENT|OBLIGATOIRE|AVOID|ONLY|CAUTION|NOTAM|VENT|WIND|TREUIL|CABLE|NIGHT|NUIT|HJ|H24)\b|RESERV|INTERDIT|VOIR TXT|SEE TXT')


def normalized(value):return ''.join(c for c in unicodedata.normalize('NFKD',value.upper()) if not unicodedata.combining(c))

def _caption(words,indexes,sha,page,ident):
    return {'id':ident,'wordIds':list(indexes),'text':' '.join(words[i]['text'] for i in indexes),'box':[min(words[i]['box'][0] for i in indexes),min(words[i]['box'][1] for i in indexes),max(words[i]['box'][2] for i in indexes),max(words[i]['box'][3] for i in indexes)],'source':{'sha256':sha,'page':page}}

def captions(report,sha,page,budget):
    if not isinstance(report,dict) or report.get('sha256')!=sha or report.get('page')!=page or not isinstance(report.get('words'),list) or len(report['words'])>MAX_WORDS:raise ValueError('VAC caption source identity or count')
    words=[];seen=set();rejected=[]
    for i,w in enumerate(report['words']):
        budget.charge()
        if not isinstance(w,dict) or set(w) not in ({'text','box'},{'text','box','layout'}) or not isinstance(w['text'],str) or len(w['text'])>MAX_CAPTION_CHARS:raise ValueError('VAC caption word')
        b=w['box']
        if not isinstance(b,(list,tuple)) or len(b)!=4 or not point(b[:2]) or not point(b[2:]) or b[0]>b[2] or b[1]>b[3]:raise ValueError('VAC caption position')
        if b[0]==b[2] or b[1]==b[3] or not w['text'].strip():rejected.append({'word':i,'reason':'zero-area-or-empty-word'});continue
        key=(w['text'],tuple(b))
        if key in seen:continue
        layout=w.get('layout',{'angle':0,'size':b[3]-b[1],'box':list(b)})
        if not isinstance(layout,dict) or set(layout)!={'angle','size','box'} or type(layout['angle']) not in (int,float) or not math.isfinite(layout['angle']) or abs(layout['angle'])>180 or type(layout['size']) not in (int,float) or not math.isfinite(layout['size']) or not 0<layout['size']<=200 or not box(layout['box']):raise ValueError('VAC caption layout')
        seen.add(key);words.append({'text':w['text'],'box':list(b),'layout':layout})
    out=[_caption(words,[i],sha,page,'word-'+str(i)) for i in range(len(words))]
    def add(c):
        if len(out)>=MAX_CAPTIONS or len(c['text'])>MAX_CAPTION_CHARS:raise ValueError('VAC caption count or text bound')
        out.append(c)
    lines={}
    for i,w in enumerate(words):lines.setdefault(round((w['box'][1]+w['box'][3])/4),[]).append(i)
    for line in lines.values():
        line=sorted(line,key=lambda i:(words[i]['box'][0],i));chunk=[]
        for index in line:
            budget.charge()
            if chunk and (words[index]['box'][0]-words[chunk[-1]]['box'][2]>8 or len(chunk)>=8):
                if len(chunk)>1:add(_caption(words,chunk,sha,page,'line-'+str(len(out))))
                chunk=[]
            chunk.append(index)
        if len(chunk)>1:add(_caption(words,chunk,sha,page,'line-'+str(len(out))))
    out=[c for c in out if len(c['wordIds'])==1 or not PAIR.fullmatch(' '.join(normalized(c['text']).split()))]
    # Printed pairs must share a source text frame and align within that frame.
    # A spot elevation at another angle is never a partner merely because near.
    nums=[i for i,w in enumerate(words) if NUM.fullmatch(w['text'])];parens=[i for i,w in enumerate(words) if PAREN.fullmatch(w['text'])]
    candidates=[]
    for a in nums:
        for b in parens:
            budget.charge();la,lb=words[a]['layout'],words[b]['layout'];aa,bb=la['box'],lb['box'];em=min(la['size'],lb['size'])
            if abs(la['angle']-lb['angle'])>.2 or max(la['size'],lb['size'])>1.3*em:continue
            horizontal=abs(aa[3]-bb[3])<=.25*em and -.15*em<=bb[0]-aa[2]<=em
            stacked=.5*em<=bb[3]-aa[3]<=2*em+.05 and abs((aa[0]+aa[2]-bb[0]-bb[2])/2)<=.6*em
            if horizontal or stacked:candidates.append((a,b))
    counts={}
    for a,b in candidates:counts[('a',a)]=counts.get(('a',a),0)+1;counts[('b',b)]=counts.get(('b',b),0)+1
    for a,b in candidates:
        if counts[('a',a)]!=1 or counts[('b',b)]!=1:continue
        c=_caption(words,[a,b],sha,page,'pair-'+str(len(out)))
        add(c)
    if len(out)>MAX_CAPTIONS or any(len(c['text'])>MAX_CAPTION_CHARS for c in out):raise ValueError('VAC caption count or text bound')
    return out,rejected

def masks(captions,glyphs,fragments,budget,native=(),sha256=None,page=None):
    ends=[p for f in fragments if not f['closed'] for p in (f['points'][0],f['points'][-1])]
    out=[]
    def add(mask):
        if len(out)>=MAX_MASKS:raise ValueError('VAC mask count bound')
        out.append(mask)
    def hit(b):
        for p in ends:
            budget.charge()
            if inside(p,b,2):return True
        return False
    for c in captions:
        budget.charge()
        if hit(c['box']):add({**c,'kind':'text-mask'})
    for report in glyphs:
        for symbol in report.get('symbols',[]):
            budget.charge();b=symbol.get('footprintPdf')
            if b is None:
                a,z=symbol['tailPdf'],symbol['nosePdf'];b=[min(a[0],z[0])-2,min(a[1],z[1])-2,max(a[0],z[0])+2,max(a[1],z[1])+2]
            if not box(b):raise ValueError('VAC symbol mask position')
            # Native glyph boxes enclose centre-lines; the published stroke has
            # a half-width too. Use its measured width, never an extra gap guess.
            widths=[s['linewidth'] for s in symbol.get('sourceShapes',[]) if isinstance(s,dict) and type(s.get('linewidth')) in (int,float) and math.isfinite(s['linewidth']) and 0<=s['linewidth']<=20]
            pad=max(widths,default=0)/2
            b=[b[0]-pad,b[1]-pad,b[2]+pad,b[3]+pad]
            if hit(b):add({'id':'symbol-'+symbol['id'],'kind':'aircraft-symbol-mask','box':list(b),'wordIds':[],'text':symbol['aircraftKind'],'source':{'sha256':report['sha256'],'page':report['page'],'objectRef':symbol['id'],'strokePadPdfPt':pad,'terminalsPdf':[symbol['tailPdf'],symbol['nosePdf']]}})
    for obj in native:
        budget.charge();path=obj.get('path',[])
        if not obj.get('fill') or not isinstance(obj.get('ref'),str) or not re.fullmatch(r'[CL][0-9]{1,6}',obj['ref']) or not 3<=len(path)<=6 or any(not c or c[0] not in ('m','l','h') for c in path):continue
        pts=[list(c[1]) for c in path if len(c)>1]
        if pts and pts[-1]==pts[0]:pts.pop()
        if len(pts)!=3 or any(not point(p) for p in pts) or min(math.dist(pts[i],pts[(i+1)%3]) for i in range(3))<2 or max(math.dist(pts[i],pts[(i+1)%3]) for i in range(3))>20:continue
        if abs(cross([pts[1][k]-pts[0][k] for k in (0,1)],[pts[2][k]-pts[0][k] for k in (0,1)]))<2:continue
        from vac_trace_geometry import _paint
        ink=next((v for v in ('black','green','purple') if _paint(obj.get('non_stroking_color'),v)),None)
        b=bbox(pts)
        if ink is None and obj.get('stroke'):
            ink=next((v for v in ('black','green','purple') if _paint(obj.get('stroking_color'),v)),None)
        if ink and hit(b):add({'id':'triangle-'+obj['ref'],'kind':'source-triangle-mask','ink':ink,'box':b,'wordIds':[],'text':'','source':{'sha256':sha256,'page':page,'objectRef':obj['ref'],'pointsPdf':pts}})
    from vac_cartographic_symbols import _circle
    for obj in native:
        budget.charge();circle=_circle(obj)
        if not circle:continue
        x,y=circle['centerPdf'];r=circle['radiusPdfPt'];b=[x-r,y-r,x+r,y+r]
        if not hit(b):continue
        labels=[]
        for c in captions:
            budget.charge()
            if re.fullmatch('[A-Z][A-Z0-9]{0,5}',c['text']) and all(math.dist(p,[x,y])<=r+1 for p in ([c['box'][0],c['box'][1]],[c['box'][2],c['box'][3]])):labels.append(c)
        if len(labels)==1:add({'id':'point-circle-'+obj['ref'],'kind':'source-reporting-point-mask','ink':'black','box':b,'wordIds':labels[0]['wordIds'],'text':labels[0]['text'],'source':{'sha256':sha256,'page':page,'objectRef':obj['ref']}})
    if len(out)>MAX_MASKS:raise ValueError('VAC mask count bound')
    return out

def pair_values(altitude,height,feet):
    """Unknown/unitless or unreconciled order stays source evidence, never a cote.
    A below-sea-level site is possible: this is unqualified, not proof of error.
    No terrain or previous output is consulted to repair the pair.
    """
    if type(altitude)is not int or type(height)is not int or not 0<altitude<=100000 or not 0<height<=50000:return None,None,['altitude-value-unread']
    if feet is not True:return None,None,['altitude-unit-unread']
    if height>altitude:return None,None,['altitude-height-order-unqualified']
    return altitude,height,[]


def observation(c,feet,keep_unknown=False):
    n=' '.join(normalized(c['text']).split());result={'text':c['text'],'source':{**c['source'],'box':c['box'],'wordIds':c['wordIds']},'aircraftTypes':[],'phase':None,'preferred':None,'altitudeFt':None,'heightFt':None,'altitudeReference':None,'heightReference':None,'unread':[]}
    neg=bool(NEGATION.search(n))
    if not neg:result['aircraftTypes']=[kind for kind,pattern in TYPE_PATTERNS if pattern.search(n)]
    if re.search(r'\b(?:DEP|DEPART|DEPARTURE)\b',n):result['phase']='departure'
    if re.search(r'\b(?:ARR|ARRIVEE|ARRIVAL)\b',n):result['phase']='arrival' if result['phase'] is None else 'mixed'
    if re.search(r'NON[- ]+PREFER|NOT PREFER|NON[- ]+PREF|NOT RECOMMENDED',n):result['preferred']=False
    elif 'PREFER' in n:result['preferred']=True
    pair=PAIR.fullmatch(n);fl=FL.fullmatch(n);alt=ALT.fullmatch(n)
    if pair:
        altitude,height,unread=pair_values(int(pair[1]),int(pair[2]),feet)
        result.update(altitudeFt=altitude,heightFt=height);result['unread'].extend(unread)
    elif fl:result.update(altitudeFt=int(fl[1])*100,altitudeReference='STD')
    elif alt and 0<int(alt[2])<=100000:
        unit=feet or alt[3]=='FT';height=alt[1]=='HGT' or alt[3] in ('ASFC','AGL','AAL')
        if unit:result['heightFt' if height else 'altitudeFt']=int(alt[2])
        else:result['unread'].append('altitude-unit-unread')
        if alt[3]!='FT':result['heightReference' if height else 'altitudeReference']=alt[3]
    if neg:result['unread'].append('condition-not-interpreted')
    known=bool(pair or fl or alt or result['aircraftTypes'] or result['phase'] or result['preferred'] is not None or CONDITIONS.search(n) or neg)
    if not known and (NUM.fullmatch(n) or PAREN.fullmatch(n)):result['unread'].append('numeric-label-role-unqualified');known=True
    if not known and keep_unknown:result['unread'].append('caption-role-unqualified')
    return result if known or keep_unknown else None

def associate(points,captions,glyphs,ink,kind,text,budget,competitors=()):
    feet=bool(re.search(r'ALT\s*/\s*HGT\s*[:=]\s*(?:FT|FEET)\b',text,re.I));observations=[];used=set()
    b=bbox(points)
    for c in captions:
        budget.charge();cb=c['box'];center=[(cb[0]+cb[2])/2,(cb[1]+cb[3])/2]
        if not b[0]-12<=center[0]<=b[2]+12 or not b[1]-12<=center[1]<=b[3]+12:continue
        own=math.inf
        for a,z in zip(points,points[1:]):
            budget.charge();own=min(own,distance(center,a,z))
        if own>10:continue
        o=observation(c,feet,keep_unknown=True)
        if o is not None:
            # A cote is owned by a unique nearby path, never copied to two TDPs.
            if o['altitudeFt'] is not None or o['heightFt'] is not None:
                ambiguous=False;other_nearer=False
                for other in competitors:
                    if other is points:continue
                    ob=bbox(other)
                    if not inside(center,ob,12):continue
                    nearest=math.inf
                    for a,z in zip(other,other[1:]):
                        budget.charge();nearest=min(nearest,distance(center,a,z))
                    if nearest<=10:
                        if nearest+2<own:other_nearer=True;break
                        if nearest<=own+2:ambiguous=True
                if other_nearer:continue
                if ambiguous:o.update(altitudeFt=None,heightFt=None);o['unread'].append('altitude-trace-association-unqualified')
            signature=(o['text'],tuple(cb))
            if signature not in used:
                if len(observations)>=MAX_METADATA:raise ValueError('VAC trace metadata bound')
                observations.append(o);used.add(signature)
    # Prefer the combined altitude/height reading over its standalone numbers.
    pairs=[set(o['source']['wordIds']) for o in observations if PAIR.fullmatch(' '.join(normalized(o['text']).split()))]
    observations=[o for o in observations if not ('numeric-label-role-unqualified' in o['unread'] and any(set(o['source']['wordIds'])<=p for p in pairs))]
    if len(observations)>MAX_METADATA:raise ValueError('VAC trace metadata bound')
    types=set();type_evidence=[]
    for o in observations:
        if o['aircraftTypes']:types.update(o['aircraftTypes']);type_evidence.append({'kind':'caption','observation':o})
    for report in glyphs:
        for s in report.get('symbols',[]):
            budget.charge();tail,nose=s['tailPdf'],s['nosePdf'];u=unit(tail,nose);length=math.dist(tail,nose)
            if u is None:continue
            hit=False
            for a,z in zip(points,points[1:]):
                budget.charge();v=unit(a,z)
                if v is None or abs(dot(u,v))<math.cos(math.radians(25)):continue
                if min(distance(p,a,z) for p in (tail,nose))<=3:hit=True
                for p,sign in ((tail,-1),(nose,1)):
                    for endpoint in (a,z):
                        delta=[endpoint[k]-p[k] for k in (0,1)];along=sign*dot(delta,u)
                        if 0<=along<=.3*length and abs(cross(u,delta))<=.75:hit=True
                if hit:break
            if hit:
                typ={'fixed-wing':'powered-aircraft','rotorcraft':'helicopter','glider':'glider'}[s['aircraftKind']];types.add(typ);type_evidence.append({'kind':'pictogram','type':typ,'symbol':s['id'],'source':{'sha256':report['sha256'],'page':report['page']}})
    basis='trace' if types else 'none'
    unread=sorted({reason for o in observations for reason in o['unread']})
    alts={o['altitudeFt'] for o in observations if o['altitudeFt'] is not None};heights={o['heightFt'] for o in observations if o['heightFt'] is not None}
    if len(alts)==len(heights)==1 and next(iter(heights))>next(iter(alts)):unread.append('altitude-height-order-unqualified')
    if ink=='green':
        if types-{'helicopter'}:unread.append('aircraft-category-conflict')
        types={'helicopter'};basis='trace';type_evidence.append({'kind':'source-green-stroke'})
    elif kind=='VACH' and not types:
        for c in captions:
            budget.charge()
            if c['box'][1]<150 and re.search(r'\b(?:HELIPORT|HELISTATION|HELICOPTERS?)\b',normalized(c['text'])):
                types={'helicopter'};basis='heading';type_evidence.append({'kind':'published-vach-heading','source':c['source'],'box':c['box'],'text':c['text']});break
    explicit=bool(types);phases={o['phase'] for o in observations if o['phase']};phase='departure' if ink=='purple' else next(iter(phases)) if len(phases)==1 else 'mixed' if phases else None
    if ink=='purple' and phases-{'departure'}:unread.append('phase-source-conflict')
    preferred={o['preferred'] for o in observations if o['preferred'] is not None}
    if len(preferred)>1:unread.append('preference-conflict')
    return {'aircraftTypes':sorted(types) if types else ['all'],'aircraftScope':'explicit' if explicit else 'default-all','aircraftBasis':basis,'aircraftEvidence':type_evidence,'phase':phase,'preferred':next(iter(preferred)) if len(preferred)==1 else None,'altitudes':[o for o in observations if o['altitudeFt'] is not None or o['heightFt'] is not None or any(r in o['unread'] for r in ('altitude-unit-unread','altitude-height-order-unqualified','altitude-value-unread','altitude-trace-association-unqualified'))],'additionalIndications':observations,'unread':unread}
