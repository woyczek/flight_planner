"""Pure embedded drawing scope from one original page's native rules and captions.
READS: supplied native page objects, decoded source characters and frame.
WRITES: none; source facts for data/sia/vac/<ICAO>.json assembly.
No IO, network, base, preceding output, clock, airport or file-name dispatch.
Version is the sole owning vac_auto.CIRCUIT_READING; changes require its bump.
"""
import re
from vac_track_geometry import point

def embedded_drawings(page,bounds,chars):
    """Closed L-divider plus a local hospital-service legend; no guessed scale."""
    if len(page.curves)+len(page.lines)>6000 or len(chars)>200000:return []
    from vac_auto import ink_kind,lines_of,EDGE_PT
    candidates=[];commands=0;examined=0
    for o in [*page.curves,*page.lines]:
        path=o.get('path') or [];commands+=len(path)
        if commands>250000:return []
        if not o.get('stroke') or ink_kind(o.get('stroking_color'))!='black' or not .7<=o.get('linewidth',0)<=1.3:continue
        if len(path)!=3 or [c[0] for c in path]!=['m','l','l'] or any(len(c)!=2 or not point(c[1]) for c in path):continue
        a,b,c=[x[1] for x in path]
        if abs(a[1]-b[1])>1 or abs(b[0]-c[0])>1:continue
        # This source family uses the top/left main border and an explicit bottom/right L.
        if abs(a[0]-bounds[0])>1 or abs(c[1]-bounds[1])>1 or not 80<=b[0]-a[0]<=bounds[2]-bounds[0]-20 or not 80<=a[1]-c[1]<=bounds[3]-bounds[1]-20:continue
        examined+=1
        if examined>16:return []
        box=[bounds[0]+EDGE_PT,bounds[1]+EDGE_PT,b[0]-EDGE_PT,a[1]-EDGE_PT]
        text=' '.join(' '.join(w[0] for w in line) for line in lines_of(chars,box)).upper()
        if not re.search(r'HOSPITALS[ /]*HELISTOPS[ /]*SERVICE',text):continue
        if any(all(abs(x-y)<=1 for x,y in zip(box,z))for z in candidates):continue
        if len(candidates)>=4:return []
        candidates.append(box)
    if any(a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3] for i,a in enumerate(candidates) for b in candidates[i+1:]):return []
    return candidates


def crosses_blank(points,boxes):
    """Closed segment/rectangle intersection; retain ambiguous geometry only as source facts."""
    for box in boxes:
        x0,y0,x1,y1=box
        for a,b in zip(points,points[1:]):
            lo,hi=0.,1.
            for k,low,high in ((0,x0,x1),(1,y0,y1)):
                delta=b[k]-a[k]
                if abs(delta)<1e-12:
                    if not low<=a[k]<=high:lo,hi=1.,0.;break
                else:
                    t,z=sorted(((low-a[k])/delta,(high-a[k])/delta));lo=max(lo,t);hi=min(hi,z)
            if lo<=hi:return True
    return False
