"""Validate bounded native table grids; preserve physical cells and source scope.

Pure standard-library helpers. A missing cell is not an empty printed cell.
No external object, path or source-specific selection is accepted.
"""
import math
from bisect import bisect_left
import re


def number(v,lo=0,hi=100000):
    return type(v) in (int,float) and lo<=v<=hi and math.isfinite(v)


def text(v):return ' '.join((v or '').split())


def flat(v):return ''.join(text(v).upper().split())


def validate(page):
    if (not isinstance(page,dict) or type(page.get('schema')) is not int or page['schema']!=1
            or type(page.get('page')) is not int or not 1<=page['page']<=2000
            or not number(page.get('width'),20,4000) or not number(page.get('height'),20,4000)):
        raise ValueError('invalid native grid page')
    if set(page)!={'schema','page','width','height','tables','context'}:raise ValueError('unknown native page field')
    width,height=page['width'],page['height']
    def box(b,outer=None,allow_empty=False):
        if (not isinstance(b,(list,tuple)) or len(b)!=4 or not all(number(v,0,4000) for v in b)
                or not 0<=b[0]<=b[2]<=width or not 0<=b[1]<=b[3]<=height
                or (not allow_empty and (b[0]==b[2] or b[1]==b[3]))):raise ValueError('invalid native grid box')
        if outer and not (outer[0]-.01<=b[0]<b[2]<=outer[2]+.01 and outer[1]-.01<=b[1]<b[3]<=outer[3]+.01):
            raise ValueError('cell outside native table')
    tables=page.get('tables');context=page.get('context')
    if not isinstance(tables,list) or len(tables)>64 or not isinstance(context,list) or len(context)>10000:
        raise ValueError('native grid collection bound')
    characters=0;cells=0
    for w in context:
        if not isinstance(w,dict) or set(w)!={'text','box'} or not isinstance(w.get('text'),str) or len(w['text'])>4000:raise ValueError('invalid context word')
        characters+=len(w['text']);box(w.get('box'),allow_empty=True)
    for t in tables:
        if not isinstance(t,dict) or set(t)!={'bbox','rows','boxes'}:raise ValueError('invalid native table')
        box(t.get('bbox'));rows,boxes=t.get('rows'),t.get('boxes')
        if not isinstance(rows,list) or not 1<=len(rows)<=4000 or not isinstance(boxes,list) or len(boxes)!=len(rows):
            raise ValueError('native grid row bound')
        n=len(rows[0]) if isinstance(rows[0],list) else 0
        if not 1<=n<=32:raise ValueError('native grid column bound')
        prior=-1
        for row,bs in zip(rows,boxes):
            if not isinstance(row,list) or len(row)!=n or not isinstance(bs,list) or len(bs)!=n:raise ValueError('inconsistent native grid shape')
            y=[]
            for value,b in zip(row,bs):
                cells+=1
                if cells>100000 or characters>1000000:raise ValueError('native grid payload bound')
                if b is None:
                    if value is not None:raise ValueError('text without physical cell')
                else:
                    if not isinstance(value,str) or len(value)>4000:raise ValueError('unread physical cell')
                    characters+=len(value);box(b,t['bbox']);y.append(b[1])
            if not y or min(y)<prior-.01:raise ValueError('missing or reordered physical row')
            prior=min(y)
    if characters>1000000 or cells>100000:raise ValueError('native grid payload bound')
    for t in tables:lattice(t)
    return page


def coordinate(value):
    """Explicit compact DMS, suffix or prefix hemisphere, printed precision kept."""
    s=flat(value);points=[];precision=[]
    for axis,hem,digits in [('latitude','NS',2),('longitude','EW',3)]:
        p=r'([0-9]{'+str(digits)+r'})([0-9]{2})([0-9]{2}(?:[.,][0-9]{1,4})?)'
        suffix=re.match(p+'(['+hem+'])',s);prefix=re.match('(['+hem+'])'+p,s)
        if suffix:d,m,sec,h=suffix.groups();end=suffix.end()
        elif prefix:h,d,m,sec=prefix.groups();end=prefix.end()
        else:raise ValueError('unread '+axis+' DMS')
        d,m,seconds=int(d),int(m),float(sec.replace(',','.'));limit=90 if axis=='latitude' else 180
        if d>limit or m>=60 or seconds>=60 or (d==limit and (m or seconds)):raise ValueError('invalid DMS')
        points.append((d+m/60+seconds/3600)*(-1 if h in 'SW' else 1));precision.append(10**-len(sec.replace(',','.').partition('.')[2]) if '.' in sec or ',' in sec else 1);s=s[end:]
    if s:raise ValueError('extra coordinate text')
    return {'lat':points[0],'lon':points[1],'precisionSec':precision,'datum':None}


def lattice(table):
    """Account for every physical rectangle, including explicit merged cells."""
    def edges(values):
        out=[]
        for v in sorted(values):
            if not out or v-out[-1]>.005:out.append(v)
        return out
    boxes=[b for row in table['boxes'] for b in row if b is not None]
    xs=edges([v for b in boxes for v in (b[0],b[2])]);ys=edges([v for b in boxes for v in (b[1],b[3])])
    rows=table['rows'];nr,nc=len(rows),len(rows[0])
    if len(xs)!=nc+1 or len(ys)!=nr+1:raise ValueError('inconsistent native grid edges')
    def index(values,v):
        start=bisect_left(values,v-.005)
        found=[i for i in range(start,min(start+3,len(values))) if abs(values[i]-v)<=.005]
        if len(found)!=1:raise ValueError('ambiguous grid edge')
        return found[0]
    owners=[[None for _ in range(nc)] for _ in range(nr)]
    for r,bs in enumerate(table['boxes']):
        for c,b in enumerate(bs):
            if b is None:continue
            x0,x1,y0,y1=index(xs,b[0]),index(xs,b[2]),index(ys,b[1]),index(ys,b[3])
            if x0!=c or y0!=r or x1<=x0 or y1<=y0:raise ValueError('misplaced physical cell')
            for i in range(y0,y1):
                for j in range(x0,x1):
                    if owners[i][j] is not None:raise ValueError('overlapping physical cells')
                    owners[i][j]=(r,c)
    if any(v is None for row in owners for v in row):raise ValueError('native table has unowned cells')
    return owners


def physical_group(table,first,last,owners=None):
    """Unique owning cells per column in a logical row, retaining merged scope."""
    owners=lattice(table) if owners is None else owners;rows=table['rows'];n=len(rows[0]);columns=[];refs=[]
    for col in range(n):
        found=list(dict.fromkeys(owners[r][col] for r in range(first,last)))
        columns.append([rows[r][c] for r,c in found]);refs.append([list(v) for v in found])
    result=[[None]*n for _ in range(max(map(len,columns)))]
    for col,values in enumerate(columns):
        for row,value in enumerate(values):result[row][col]=value
    return result,refs


def visible_context(page):
    """Zero-area native template tokens remain evidence, never visible labels."""
    return [w for w in page['context'] if w['box'][0]<w['box'][2] and w['box'][1]<w['box'][3]]


def context_lines(page):
    lines=[]
    for w in sorted(visible_context(page),key=lambda w:(w['box'][1],w['box'][0])):
        b=w['box'];center=(b[1]+b[3])/2;height=b[3]-b[1]
        if lines and abs(center-lines[-1]['center'])<=min(height,lines[-1]['height'])*.4:
            line=lines[-1];line['words'].append(w);line['height']=min(line['height'],height)
        else:lines.append({'center':center,'height':height,'words':[w]})
    result=[]
    for line in lines:
        words=sorted(line['words'],key=lambda w:w['box'][0]);bs=[w['box'] for w in words]
        result.append({'text':' '.join(w['text'] for w in words),'box':[min(b[0] for b in bs),min(b[1] for b in bs),max(b[2] for b in bs),max(b[3] for b in bs)]})
    return result



def geometry_check(legs):
    """Independent printed TF checks using the suite's existing tolerances."""
    from proc_geometry import bearing_nm,TOLERANCES
    checks=[]
    for a,b in zip(legs,legs[1:]):
        if b.get('leg')!='TF' or b.get('gapBefore') or b.get('true') is None or b.get('nm') is None:continue
        if any(p.get(k) is None for p in (a,b) for k in ('lat','lon')):continue
        bearing,nm=bearing_nm((a['lat'],a['lon']),(b['lat'],b['lon']))
        course_delta=abs((bearing-b['true']+180)%360-180);distance_delta=abs(nm-b['nm'])
        checks.append({'from':a['id'],'to':b['id'],'courseDeltaDeg':course_delta,'distanceDeltaNm':distance_delta,
                       'pass':course_delta<=TOLERANCES['true'][0] and distance_delta<=TOLERANCES['true'][1]})
    failed=sum(not c['pass'] for c in checks)
    return {'status':'doubt' if failed else 'consistent-for-checked-legs' if checks else 'uncheckable',
            'checks':checks,'failed':failed,'tolerance':{'courseDeg':TOLERANCES['true'][0],'distanceNm':TOLERANCES['true'][1]},
            'scope':'printed TF course/distance consistency only; no operational validation'}
