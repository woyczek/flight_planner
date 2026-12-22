"""Pure resolution of cartographic references in the SAME original VAC/VACH.
READS: supplied original page texts, symbolic source facts and source graticules.
WRITES: none; candidate facts for data/sia/vac/<ICAO>.json assembly.
No AeroDB, prior output, filesystem, network, clock or implicit datum.
"""
import copy,json,math,re
from vac_track_geometry import point,unit,dot

MAX_PAGES=2000
MAX_TEXT=200000
MAX_TOTAL=4000000
MAX_POINTS=4096
MAX_REFERENCES=64
MAX_OUTPUT=2000000
DMS=re.compile(r'(?<![0-9])([0-9]{2})° *([0-9]{2})[\x27’′] *([0-9]{2}(?:[.,][0-9]{1,3})?)["”″\x27’′]{1,2} *([NS]) *[-–] *([0-9]{3})° *([0-9]{2})[\x27’′] *([0-9]{2}(?:[.,][0-9]{1,3})?)["”″\x27’′]{1,2} *([EW])')
CODE=re.compile(r'[A-Z][A-Z0-9]{0,5}')


def row_code(before,after):
    """Published column glue and amendment arrows are not part of a designator."""
    if not isinstance(before,str) or not isinstance(after,str) or len(before)+len(after)>1000:return None
    tail=re.sub(r'[ \t]*[←→↑↓↔]{1,4}[ \t]*$','',after).strip()
    prefix=re.match(r'^([A-Z][A-Z0-9]{0,5})(?: +|$)',before.strip())
    # Closed DME bearing/distance, beacon, printed altitude constraints, code.
    glued=re.fullmatch(r'[0-9]{3}°/[0-9]{1,3}(?:[.,][0-9]{1,2})? NM [A-Z]{2,3}[0-9]{1,5}(?: MIN / [0-9]{1,5} MAX| MAX| MIN)?([A-Z][A-Z0-9]{0,5})',tail)
    suffix=glued or re.search(r'(?<![A-Z0-9])([A-Z][A-Z0-9]{0,5})$',tail)
    if not suffix:suffix=re.search(r'\bNM([A-Z][A-Z0-9]{0,3})$',tail)
    ids={(m[1][2:] if m[1].startswith('NM') and len(m[1])>2 else m[1]) for m in (prefix,suffix) if m and m[1] not in ('NM','BMC','MIN','MAX')}
    return next(iter(ids)) if len(ids)==1 else None


def read(texts,*,sha256,kind):
    if not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or kind not in ('VAC','VACH'):raise ValueError('reference point source identity')
    if not isinstance(texts,list) or not 1<=len(texts)<=MAX_PAGES or any(not isinstance(t,str) or len(t)>MAX_TEXT for t in texts) or sum(map(len,texts))>MAX_TOTAL:raise ValueError('reference point text bound')
    ads={m[1] for t in texts for m in re.finditer(r'AD *[23][ .-]*([A-Z]{4})(?![A-Z])',t[:500])}
    result={'ad':next(iter(ads)) if len(ads)==1 else None,'schema':1,'sha256':sha256,'chartKind':kind,'points':[],'unread':[]}
    for page,text in enumerate(texts,1):
        if not re.search(r'points? +de +(?:compte|report)|reporting +points?|specific +points',text,re.I):continue
        for m in DMS.finditer(text):
            if len(result['points'])+len(result['unread'])>=MAX_POINTS:raise ValueError('reference point count bound')
            left=text.rfind('\n',0,m.start())+1;right=text.find('\n',m.end());right=right if right>=0 else len(text)
            before=text[left:m.start()].strip();after=text[m.end():right].strip();code=row_code(before,after)
            numbers=[float(m[i].replace(',','.')) for i in (1,2,3,5,6,7)];a,b,c,d,e,f=numbers
            if code is None or right-left>1000 or not 0<=a<=90 or not 0<=d<=180 or max(b,c,e,f)>=60 or a==90 and (b or c) or d==180 and (e or f):
                result['unread'].append({'page':page,'textSpan':[m.start(),m.end()],'reason':'unread-point-identity-or-position'});continue
            if not CODE.fullmatch(code):result['unread'].append({'page':page,'textSpan':[m.start(),m.end()],'reason':'unread-point-code'});continue
            position=[(d+e/60+f/3600)*(-1 if m[8]=='W' else 1),(a+b/60+c/3600)*(-1 if m[4]=='S' else 1)]
            result['points'].append({'id':code,'position':position,'datum':None,'source':{'sha256':sha256,'page':page,'textSpan':[m.start(),m.end()],'rowText':text[left:right]}})
    if len(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('reference point output bound')
    return result


def resolve(references,points,cal,*,sha256,page,kind):
    if not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or type(page)is not int or not 1<=page<=2000 or kind not in ('VAC','VACH'):raise ValueError('reference resolution identity')
    if not isinstance(references,list) or len(references)>MAX_REFERENCES or not isinstance(points,dict) or points.get('sha256')!=sha256 or points.get('chartKind')!=kind or points.get('schema')!=1 or not isinstance(points.get('points'),list) or len(points['points'])>MAX_POINTS:raise ValueError('reference resolution input')
    by_id={}
    for p in points['points']:
        if not isinstance(p,dict) or not CODE.fullmatch(p.get('id','')) or not point(p.get('position')) or not -180<=p['position'][0]<=180 or not -90<=p['position'][1]<=90 or p.get('source',{}).get('sha256')!=sha256 or type(p['source'].get('page'))is not int or not 1<=p['source']['page']<=2000:raise ValueError('reference resolution point')
        by_id.setdefault(p['id'],[]).append(p)
    out=[]
    for original in references:
        if not isinstance(original,dict) or original.get('source',{}).get('sha256')!=sha256 or original.get('source',{}).get('page')!=page or original.get('chartKind')!=kind:raise ValueError('reference resolution source')
        r=copy.deepcopy(original);r['link']=None
        if not isinstance(points.get('ad'),str) or not re.fullmatch('[A-Z]{4}',points['ad']):r['unread'].append('aerodrome-scope-unresolved');out.append(r);continue
        target=r.get('target');matches=by_id.get(target['id'],[]) if target else []
        distinct={tuple(p['position']) for p in matches}
        if len(distinct)!=1 or len(matches)>32:
            r['unread'].append('target-coordinate-conflict' if len(distinct)>1 else 'target-coordinate-unresolved');out.append(r);continue
        r['target']['publishedPosition']=copy.deepcopy(matches[0]['position']);r['target']['positionSources']=[copy.deepcopy(p['source']) for p in matches];r['target']['datum']=None
        r['unread']=[v for v in r['unread'] if v!='target-coordinate-unresolved']
        axes=[cal.get(k) for k in ('longitude','latitude')] if isinstance(cal,dict) else []
        if len(axes)!=2 or any(not isinstance(v,(list,tuple)) or len(v)!=4 or any(type(n) not in (int,float) or not math.isfinite(n) for n in v) or not 0<=v[0]<=4000 or not 0<=v[2]<=4000 or v[0]==v[2] or abs(v[1]-v[3])<1e-9 for v in axes) or any(not -limit<=value<=limit for values,limit in zip(axes,(180,90)) for value in (values[1],values[3])):r['unread'].append('reference-graticule-unresolved');out.append(r);continue
        anchor=r['stem']['startPdf'];axis=r['stem']['axisPdf']
        if not point(anchor) or not point(axis) or not .99<=math.hypot(*axis)<=1.01:raise ValueError('reference stem position')
        start=[v[1]+(anchor[i]-v[0])*(v[3]-v[1])/(v[2]-v[0]) for i,v in enumerate(axes)];target_pdf=[v[0]+(matches[0]['position'][i]-v[1])*(v[2]-v[0])/(v[3]-v[1]) for i,v in enumerate(axes)]
        direction=unit(anchor,target_pdf)
        if not -180<=start[0]<=180 or not -90<=start[1]<=90 or direction is None or dot(axis,direction)<math.cos(math.radians(15)):
            r['unread'].append('source-axis-target-conflict');out.append(r);continue
        r['link']={'positions':[start,copy.deepcopy(matches[0]['position'])],'coordinateUnits':'published-degrees','datum':None,'status':'source-candidate','source':{'sha256':sha256,'page':page,'fragment':r['source']['fragment']},'targetSources':[copy.deepcopy(p['source']) for p in matches],'requiresReview':True}
        r['unread'].append('reference-georeferencing-review');out.append(r)
    if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('reference resolution output bound')
    return out
