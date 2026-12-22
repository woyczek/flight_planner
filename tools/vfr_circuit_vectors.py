"""Pure reader of the blue recommended-base-leg circuit diagram family.

The header, paint, width and curved geometry select the measured layout, never
a country, filename or vector ID. Native moves and open ends are retained. The
PDF painting order is not flight direction; no runway assignment or geographic
position is inferred. Acquisition belongs to the bounded PDF child.
"""
import copy
import math
import re

MAX_PATHS = 5000
MAX_COMMANDS = 250000
MAX_SAMPLES = 20000
_RW = r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?'
_TITLE = re.compile(r'VISUAL CIRCUIT RWY (?P<r>'+_RW+r'(?:/'+_RW+r')?) - RECOMMENDED TURNS TO BASE LEG')


def _number(v, lo, hi):
    return type(v) in (int,float) and math.isfinite(v) and lo<=v<=hi


def _point(p):
    return isinstance(p,list) and len(p)==2 and all(_number(v,-100000,100000) for v in p)


def _color(c):
    return isinstance(c,list) and len(c)==4 and all(type(v) is int and 0<=v<=255 for v in c)


def _validate(native):
    if not isinstance(native,dict) or type(native.get('schema')) is not int or native['schema']!=1:
        raise ValueError('invalid native diagram')
    size=native.get('sizePt')
    if not isinstance(size,list) or len(size)!=2 or not all(_number(v,20,4000) for v in size):
        raise ValueError('invalid page dimensions')
    paths,labels=native.get('paths'),native.get('labels')
    if not isinstance(paths,list) or len(paths)>MAX_PATHS or not isinstance(labels,list) or len(labels)>5000:
        raise ValueError('native object bound')
    for label in labels:
        if not isinstance(label,dict) or not isinstance(label.get('text'),str) or len(label['text'])>500:
            raise ValueError('invalid native label')
    commands,ids=0,set()
    for path in paths:
        if (not isinstance(path,dict) or type(path.get('object')) is not int or path['object']<0 or path['object'] in ids
                or type(path.get('stroke')) is not bool or type(path.get('fillRule')) is not int or path['fillRule'] not in (0,1,2)
                or not _color(path.get('stroke_rgba')) or not _color(path.get('fill_rgba'))
                or not _number(path.get('widthPt'),0,100)):
            raise ValueError('invalid native path paint or identity')
        ids.add(path['object'])
        dash=path.get('dashPt')
        if not isinstance(dash,list) or len(dash)>32 or not all(_number(v,0,1000) for v in dash):
            raise ValueError('invalid native dash')
        items=path.get('commands')
        if not isinstance(items,list):raise ValueError('invalid commands')
        commands+=len(items)
        if commands>MAX_COMMANDS:raise ValueError('native command bound')
        active=False
        for cmd in items:
            if not isinstance(cmd,list) or not cmd or not isinstance(cmd[0],str):raise ValueError('invalid command')
            op=cmd[0]
            if op not in ('m','l','c','h') or len(cmd)!={'m':2,'l':2,'c':4,'h':1}[op] or any(not _point(p) for p in cmd[1:]):
                raise ValueError('unsupported native command')
            if op=='m':active=True
            elif not active:raise ValueError('command without a move')
    return size,paths,labels


def _distance(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    den=dx*dx+dy*dy
    t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/den)) if den else 0
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)


def _mid(a,b):
    return [(a[0]+b[0])/2,(a[1]+b[1])/2]


def _curve(a,b,c,d,tol,output,room,depth=0):
    # The control hull lies within this distance of the chord segment. This
    # bounds curve approximation in source PDF points, not geographic accuracy.
    if max(_distance(b,a,d),_distance(c,a,d))<=tol:
        if len(output)>=room:raise ValueError('curve sample bound')
        output.append(d[:]);return
    if depth>=20:raise ValueError('curve subdivision bound')
    ab,bc,cd=_mid(a,b),_mid(b,c),_mid(c,d)
    abc,bcd=_mid(ab,bc),_mid(bc,cd)
    center=_mid(abc,bcd)
    _curve(a,ab,abc,center,tol,output,room,depth+1)
    _curve(center,bcd,cd,d,tol,output,room,depth+1)


def _segments(commands,tol):
    # MAX_SAMPLES bounds the WORK of a call, not only its answer: the samples of the subpaths already closed are counted while the others are built
    result,current,done=[],[],0
    def flush():
        nonlocal done
        if current:result.append(current[:]);done+=len(current);current.clear()
    for cmd in commands:
        if cmd[0]=='m':flush();current.append(cmd[1][:])
        elif cmd[0]=='l':current.append(cmd[1][:])
        elif cmd[0]=='c':_curve(current[-1],*cmd[1:],tol,current,MAX_SAMPLES-done)
        elif cmd[0]=='h':
            if current[-1]!=current[0]:current.append(current[0][:])
        if done+len(current)>MAX_SAMPLES:raise ValueError('path sample bound')
    flush()
    return result


def read(native):
    """Native source traces, with unresolved operational/geographic semantics."""
    unread=['georeferencing','direction','runway-assignment','altitudes-and-conditions','clipping-and-occlusion']
    empty={'traces':[],'warnings':[],'complete':False,'unread':unread}
    try:
        size,paths,labels=_validate(native)
        titles=[m for label in labels if (m:=_TITLE.fullmatch(' '.join(label['text'].upper().split())))]
        if len(titles)!=1:raise ValueError('missing or ambiguous circuit diagram header')
        traces,skipped=[],[]
        for path in paths:
            r,g,b,a=path['stroke_rgba']
            style=(path['stroke'] and path['fillRule']==0 and a==255 and 80<=b<=200
                   and max(r,g)<.6*b and 1.8<=path['widthPt']<=2.2)
            if not style:continue
            cmds=path['commands'];ps=[p for cmd in cmds for p in cmd[1:]]
            curved=any(cmd[0]=='c' for cmd in cmds)
            box=[min(p[0] for p in ps),min(p[1] for p in ps),max(p[0] for p in ps),max(p[1] for p in ps)] if ps else None
            if path['dashPt'] or not curved or not box or box[2]-box[0]<size[0]*.12 or box[3]-box[1]<size[1]*.12:
                skipped.append({'object':path['object'],'reason':'unsupported circuit-style object'});continue
            if not(0<=box[0]<box[2]<=size[0] and 0<=box[1]<box[3]<=size[1]):
                raise ValueError('trace outside source page; clipping not qualified')
            traces.append({'sourceObject':path['object'],'commandsPdf':copy.deepcopy(cmds),
                           'segmentsPdf':_segments(cmds,.25),'strokeWidthPt':path['widthPt'],
                           'strokeRgba':path['stroke_rgba'][:],'sampleErrorPt':.25,
                           'coordinateUnits':'PDF points, origin bottom-left',
                           'geographicGeometry':None,'direction':'unknown','runwayAssignment':None,
                           'altitudes':None,'status':'source-geometry-only'})
            if len(traces)>32:raise ValueError('diagram trace bound')
        if not traces:raise ValueError('no supported curved circuit trace')
        return {'traces':traces,'warnings':skipped,'runwaysMentioned':titles[0]['r'].split('/'),
                'complete':False,'unread':unread,'sourcePathCount':len(paths)}
    except (ValueError,TypeError,KeyError,OverflowError) as e:
        empty['warnings']=[str(e)];return empty


# Public source-capture kernels shared by diagram families; the legacy names stay compatible.
validate_native = _validate
native_segments = _segments
