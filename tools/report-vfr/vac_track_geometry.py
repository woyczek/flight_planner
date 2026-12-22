"""Pure bounded source topology and characteristic points for VAC/VACH drawings.
READS: same-original native polyline samples and positioned source masks.
WRITES: none; JSON geometry for data/sia/vac/<ICAO>.json assembly.
No IO, prior product/base, clock or implicit near-path continuation.
"""
import math

MAX_WORK=3000000
MAX_POINTS=20000
MAX_CHARACTERISTIC=15
MAX_GAP_PT=80
MASK_PAD_PT=2
JOIN_EPS_PT=.02
ANGLE_DEG=12
SIMPLIFY_TOLERANCE_PT=.35

class Budget:
    def __init__(self,limit=MAX_WORK):self.work=0;self.limit=limit
    def charge(self,n=1):
        self.work+=n
        if self.work>self.limit:raise ValueError('VAC track work bound')

def point(value):
    return isinstance(value,(list,tuple)) and len(value)==2 and all(type(v) in (int,float) and -10000<=v<=10000 and math.isfinite(v) for v in value)

def box(value):
    return isinstance(value,(list,tuple)) and len(value)==4 and point(value[:2]) and point(value[2:]) and value[0]<value[2] and value[1]<value[3]

def bbox(points):return [min(p[0] for p in points),min(p[1] for p in points),max(p[0] for p in points),max(p[1] for p in points)]
def unit(a,b):
    d=math.dist(a,b)
    return [(b[k]-a[k])/d for k in (0,1)] if d>1e-8 else None

def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def cross(a,b):return a[0]*b[1]-a[1]*b[0]

def distance(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];den=dx*dx+dy*dy
    t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/den)) if den else 0
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)

def inside(p,b,pad=0):return b[0]-pad<=p[0]<=b[2]+pad and b[1]-pad<=p[1]<=b[3]+pad

def simplify(points,budget=None):
    budget=budget or Budget()
    if not isinstance(points,list) or not 2<=len(points)<=MAX_POINTS or any(not point(p) for p in points):raise ValueError('VAC characteristic source points')
    keep={0,len(points)-1}
    while len(keep)<min(MAX_CHARACTERISTIC,len(points)):
        best=(-1,None)
        indexes=sorted(keep)
        for a,b in zip(indexes,indexes[1:]):
            for i in range(a+1,b):
                budget.charge();d=distance(points[i],points[a],points[b])
                if d>best[0]:best=(d,i)
        if best[1] is None or best[0]<=SIMPLIFY_TOLERANCE_PT:break
        keep.add(best[1])
    maximum=0
    indexes=sorted(keep)
    for a,b in zip(indexes,indexes[1:]):
        for i in range(a+1,b):budget.charge();maximum=max(maximum,distance(points[i],points[a],points[b]))
    return {'points':[list(points[i]) for i in indexes],'sourceIndices':indexes,'sourcePointCount':len(points),'maxDeviationPdfPt':maximum,'withinTolerance':maximum<=SIMPLIFY_TOLERANCE_PT,'tolerancePdfPt':SIMPLIFY_TOLERANCE_PT}

def simplify_sections(sections,budget=None):
    """One 15-position budget for the complete multi-section reviewed trace."""
    budget=budget or Budget()
    if not isinstance(sections,list) or not sections or len(sections)>512:raise ValueError('VAC characteristic section count')
    total=0
    for pts in sections:
        if not isinstance(pts,list) or not 2<=len(pts)<=MAX_POINTS or any(not point(p) for p in pts):raise ValueError('VAC characteristic section points')
        total+=len(pts)
        if total>60000:raise ValueError('VAC characteristic section sample bound')
    if 2*len(sections)>MAX_CHARACTERISTIC:return {'drawable':False,'reason':'characteristic-disconnected-budget','sections':[],'maxDeviationPdfPt':None,'withinTolerance':False,'sourcePointCount':total}
    keep=[{0,len(p)-1} for p in sections];count=sum(map(len,keep));maximum=0
    while True:
        best=(-1,None,None)
        for si,(pts,indices) in enumerate(zip(sections,keep)):
            indexes=sorted(indices)
            for a,b in zip(indexes,indexes[1:]):
                for i in range(a+1,b):
                    budget.charge();d=distance(pts[i],pts[a],pts[b])
                    if d>best[0]:best=(d,si,i)
        maximum=max(0,best[0])
        if maximum<=SIMPLIFY_TOLERANCE_PT or count>=MAX_CHARACTERISTIC or best[1] is None:break
        keep[best[1]].add(best[2]);count+=1
    return {'drawable':True,'reason':None,'sections':[[list(pts[i]) for i in sorted(indices)] for pts,indices in zip(sections,keep)],'maxDeviationPdfPt':maximum,'withinTolerance':maximum<=SIMPLIFY_TOLERANCE_PT,'sourcePointCount':total}


def path_turn(points,budget):
    vectors=[];length=0
    for a,b in zip(points,points[1:]):
        budget.charge();d=math.dist(a,b);u=unit(a,b)
        if u is not None:vectors.append(u);length+=d
    angles=[]
    for a,b in zip(vectors,vectors[1:]):budget.charge();angles.append(math.degrees(math.atan2(cross(a,b),dot(a,b))))
    total=sum(angles);counter=sum(abs(a) for a in angles if a*total<0)
    return total,counter,length

def chains(fragments,masks,budget):
    """Unique endpoint links only; every non-native link has an actual source mask."""
    ends=[]
    for i,f in enumerate(fragments):
        pts=f['points']
        if f['closed']:continue
        for side,near in ((0,1),(-1,-2)):
            u=unit(pts[near],pts[side])
            if u is not None:ends.append({'fragment':i,'side':0 if side==0 else 1,'point':pts[side],'outward':u})
    choices={i:[] for i in range(len(ends))};candidates={};unresolved=[]
    def unresolved_row(value):
        if len(unresolved)>=512:raise ValueError('VAC track unresolved count bound')
        unresolved.append(value)
    for i,a in enumerate(ends):
        for j in range(i+1,len(ends)):
            budget.charge();b=ends[j]
            if a['fragment']==b['fragment'] or fragments[a['fragment']]['styleKey']!=fragments[b['fragment']]['styleKey']:continue
            gap=math.dist(a['point'],b['point'])
            if gap<=JOIN_EPS_PT:
                proof={'kind':'native-endpoint','gapPdfPt':gap,'sourceEndpoints':[a['point'],b['point']],'reconstructed':False}
            else:
                if not 1<=gap<=MAX_GAP_PT:continue
                u=unit(a['point'],b['point']);ca,cb=dot(a['outward'],u),-dot(b['outward'],u)
                found=[]
                for mask in masks:
                    budget.charge()
                    if mask.get('ink',fragments[a['fragment']]['ink'])!=fragments[a['fragment']]['ink']:continue
                    # A published reporting triangle can hide a small bend,
                    # not a crossing: both ends must still lie in its real mask.
                    gate=20 if mask['kind']=='source-triangle-mask' else ANGLE_DEG
                    if min(ca,cb)<math.cos(math.radians(gate)):
                        terminals=mask.get('source',{}).get('terminalsPdf')
                        if mask['kind']!='aircraft-symbol-mask' or not isinstance(terminals,list) or len(terminals)!=2 or not all(point(v) for v in terminals):continue
                        tail,nose=terminals;axis=unit(tail,nose);length=math.dist(tail,nose)
                        if axis is None:continue
                        def terminal_hit(p,tip,sign):
                            delta=[p[k]-tip[k] for k in (0,1)]
                            return 0<=sign*dot(delta,axis)<=.3*length and abs(cross(axis,delta))<=.75
                        if not ((terminal_hit(a['point'],tail,-1) and terminal_hit(b['point'],nose,1)) or (terminal_hit(b['point'],tail,-1) and terminal_hit(a['point'],nose,1))):continue
                        gate=25
                        if min(ca,cb)<math.cos(math.radians(gate)):continue
                    if inside(a['point'],mask['box'],MASK_PAD_PT) and inside(b['point'],mask['box'],MASK_PAD_PT):found.append(mask)
                if any(m['kind']!='source-triangle-mask' for m in found):found=[m for m in found if m['kind']!='source-triangle-mask']
                if not found:continue
                # Nested word/phrase boxes are one mask, not competing hypotheses.
                found.sort(key=lambda m:((m['box'][2]-m['box'][0])*(m['box'][3]-m['box'][1]),m['id']))
                chosen=found[0];ids=set(chosen.get('wordIds',[]))
                if any(m['id']!=chosen['id'] and not (ids and ids<=set(m.get('wordIds',[]))) for m in found[1:]):
                    unresolved_row({'reason':'mask-ambiguous','fragments':[fragments[a['fragment']]['id'],fragments[b['fragment']]['id']]});continue
                proof={'kind':chosen['kind'],'mask':chosen,'sourceEndpoints':[list(a['point']),list(b['point'])],'gapPdfPt':gap,'angularDeviationDeg':max(math.degrees(math.acos(max(-1,min(1,v)))) for v in (ca,cb)),'reconstructed':True}
            choices[i].append(j);choices[j].append(i);candidates[(i,j)]=proof
    links={};proofs={}
    for (i,j),proof in candidates.items():
        if len(choices[i])!=1 or len(choices[j])!=1:
            unresolved_row({'reason':'endpoint-link-ambiguous','fragments':[fragments[ends[i]['fragment']]['id'],fragments[ends[j]['fragment']]['id']]});continue
        a,b=ends[i],ends[j];ka,kb=(a['fragment'],a['side']),(b['fragment'],b['side']);links[ka]=kb;links[kb]=ka;proofs[(ka,kb)]=proof;proofs[(kb,ka)]=proof
    used=set();out=[]
    for index,f in enumerate(fragments):
        if index in used:continue
        if f['closed']:
            used.add(index);out.append({'parts':[(index,False)],'points':f['points'],'joins':[],'closed':True});continue
        # First walk to an unlinked end, or choose a stable native cycle end.
        start=(index,0);visited=set()
        while start in links and start not in visited:
            visited.add(start);other=links[start];start=(other[0],1-other[1])
        if start in visited:start=min(visited)
        current=start;parts=[];points=[];joins=[];closed=False
        while current[0] not in used:
            budget.charge();fi,side=current;used.add(fi);pts=fragments[fi]['points'];pts=list(reversed(pts)) if side else pts
            points.extend([list(p) for p in (pts[1:] if points and points[-1]==pts[0] else pts)]);parts.append((fi,bool(side)))
            exit=(fi,1-side)
            if exit not in links:break
            nxt=links[exit];joins.append(proofs[(exit,nxt)])
            if nxt==start:
                closed=True
                if points[-1]!=points[0]:points.append(list(points[0]))
                break
            current=nxt
        out.append({'parts':parts,'points':points,'joins':joins,'closed':closed})
    return out,unresolved
