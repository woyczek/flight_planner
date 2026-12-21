"""Pure proof of repeated procedure-title ink at one source baseline.
READS: supplied PDF text fragments and deduplicated words of the SAME page.
WRITES: none; source text for proc/<cycle>/<ICAO>.json assembly.
No IO, country dispatch, base, old product, network or clock.
"""
import math,re
READING=1
MAX_FRAGMENTS=20000
MAX_WORDS=8192
MAX_CHARS=4000000
MAX_TITLES=128
MAX_CHECKS=200000
MAX_SOURCE_CHARS=200000
EPS=.01
TITLE=re.compile(r'[A-Z]{3,6} [0-9]{1,2}[A-Z]')

def _position(v):return type(v) in (int,float) and -20000<=v<=20000 and math.isfinite(v)
def _norm(v):return ' '.join(v.split())
def anchors(fragments):
    if not isinstance(fragments,list) or len(fragments)>MAX_FRAGMENTS:raise ValueError('title fragment bound')
    groups={};chars=0;orders=set()
    for f in fragments:
        if not isinstance(f,(list,tuple)) or len(f)!=4 or not _position(f[0]) or not _position(f[1]) or type(f[2])is not int or f[2]<0 or not isinstance(f[3],str):raise ValueError('title fragment value')
        if f[2] in orders:raise ValueError('duplicate title fragment identity')
        orders.add(f[2])
        chars+=len(f[3])
        if chars>MAX_CHARS:raise ValueError('title text bound')
        title=_norm(f[3])
        if TITLE.fullmatch(title):groups.setdefault((f[0],f[1],title),[]).append(f[2])
    found=[{'row':r,'column':c,'text':t,'orders':ids} for (r,c,t),ids in groups.items() if len(ids)>1]
    if len(found)>MAX_TITLES:raise ValueError('title count bound')
    return found

def read(fragments,words):
    found=anchors(fragments)
    if not isinstance(words,list) or len(words)>MAX_WORDS:raise ValueError('title word bound')
    chars=0;buckets={};checks=0
    for w in words:
        if not isinstance(w,dict) or set(w)!={'row','column','text'} or not _position(w['row']) or not _position(w['column']) or not isinstance(w['text'],str):raise ValueError('title word value')
        chars+=len(w['text'])
        if chars>MAX_CHARS:raise ValueError('title word text bound')
        buckets.setdefault(math.floor(w['row']/EPS),[]).append(w)
    removed=set();replacements={};proofs=[]
    for a in found:
        near=[];key=math.floor(a['row']/EPS)
        for k in (key-1,key,key+1):
            for w in buckets.get(k,[]):
                checks+=1
                if checks>MAX_CHECKS:raise ValueError('title check bound')
                if abs(w['row']-a['row'])<=EPS and w['text'].strip():near.append(w)
        if len(near)!=1 or _norm(near[0]['text'])!=a['text'] or abs(near[0]['column']-a['column'])>EPS:raise ValueError('unproved overprinted title')
        own=[];canonical=a['text'].replace(' ','')
        for f in fragments:
            checks+=1
            if checks>MAX_CHECKS:raise ValueError('title check bound')
            if abs(f[0]-a['row'])>EPS:continue
            part=''.join(f[3].split())
            if part and part not in canonical:raise ValueError('conflicting overprinted title')
            own.append(f[2])
        keep=min(a['orders'])
        if any(i in removed or i in replacements for i in own):raise ValueError('overlapping title proofs')
        removed.update(i for i in own if i!=keep);replacements[keep]=(a['row'],a['column'],keep,a['text'])
        proofs.append({'text':a['text'],'row':a['row'],'column':a['column'],'fullCopies':len(a['orders']),'removedFragments':len(own)-1})
    out=[replacements.get(f[2],f) for f in fragments if f[2] not in removed]
    return {'fragments':out,'proofs':proofs,'stats':{'titles':len(proofs),'removedFragments':len(removed),'checks':checks}}
