"""Pure, bounded interpretation of supplied positioned ENR direction cells.

The caller must bind native evidence to the deposited original. Invalid evidence
is ignored, leaving directions unread. No extraction, files, cache or network is
performed here. A missing cell never grants reciprocal traffic permission.
"""
import math
import re
from aip.common import lines_of
import eaip_annexe15 as core

_ARROWS={'↓':'F','↑':'B','\uf0af':'F','\uf0ad':'B','\x19':'F','\x18':'B'}
_NUMBER=re.compile(r'(?:FL)?[0-9]{1,5}\Z',re.A)
_COORD=re.compile(r'[0-9]{6,7}(?:\.[0-9]{1,3})?[NSEW]\Z',re.A)
_NOTE=re.compile(r'From ([A-Z0-9]{2,5}) to ([A-Z0-9]{2,5}) [a-z-]{1,20}bound only available (below|above) FL([0-9]{2,3})\Z',re.A)


def _finite(value,low,high):
    """Accept only finite native numbers, excluding booleans."""
    return type(value) in (int,float) and math.isfinite(value) and low<=value<=high


def _validated(native,segments):
    """Ignore malformed caches and bound aggregate work before interpreting them."""
    if not isinstance(native,list) or len(native)>2000:return []
    pages={};total=0
    for page in native:
        if not isinstance(page,dict) or type(page.get('page')) is not int or not 1<=page['page']<=2000 or page['page'] in pages:return []
        width,height=page.get('width'),page.get('height')
        if not _finite(width,1,4000) or not _finite(height,1,4000):return []
        words,rules=page.get('words'),page.get('rules',[])
        if not isinstance(words,list) or len(words)>30000 or not isinstance(rules,list) or len(rules)>30000:return []
        total+=len(words)
        if total>1000000:return []
        for word in words:
            if not isinstance(word,dict) or not isinstance(word.get('text'),str) or len(word['text'])>400 or not isinstance(word.get('font'),str) or len(word['font'])>160:return []
            if not all(_finite(word.get(k),-2,width+2 if k in ('x0','x1') else height+2) for k in ('x0','x1','top','bottom')) or word['x1']<word['x0'] or word['bottom']<word['top']:return []
        for rule in rules:
            if not isinstance(rule,dict) or not all(_finite(rule.get(k),-2,height+2 if k=='top' else width+2) for k in ('x0','x1','top')):return []
        pages[page['page']]=page
    work=sum(len(pages.get(s.get('page'),{}).get('words',[]))+2*len(pages.get(s.get('page'),{}).get('rules',[])) for s in segments)      # the rules count too: `_cell` walks them for each column of each leg
    return native if work<=10000000 else []


def _columns(values,layout):
    """Read the declared series/flow vocabulary without inferring from bearings."""
    result={};mode=layout['mode']
    for label,index in layout['columns'].items():
        clean=' '.join(values[index].split())
        if clean in ('','-','NIL'):continue
        if mode=='arrows-by-series':
            signs={_ARROWS[c] for c in clean if c in _ARROWS}
            if not signs or ''.join(c for c in clean if c not in _ARROWS).strip():return {}
            for sign in signs:result.setdefault(sign,set()).add(label)
        else:
            tokens=clean.replace('/',' ').replace(',',' ').split()
            if not tokens or any(t.casefold() not in ('odd','even') for t in tokens):return {}
            result.setdefault(label,set()).update(t.casefold() for t in tokens)
    if not result:return {}
    return {'dir':'FB' if set(result)=={'F','B'} else next(iter(result)),'levelDirections':{k:sorted(v) for k,v in result.items()}}


def _apply(segment,facts):
    """Attach only positively read evidence, leaving every other field intact."""
    segment.update(facts)


def _coordinate_values(words):
    """Decode compact, symbolic or split DMS words using bounded token windows."""
    values=[]
    for i in range(len(words)):
        for count in range(1,min(7,len(words)-i)+1):
            value=''.join(w['text'] for w in words[i:i+count])
            if len(value)>80:break
            value=value.translate(str.maketrans('', '', " °º'’′\"″"))
            if not _COORD.fullmatch(value):continue
            number=core.dms(value)
            if number is not None:values.append((value[-1],number))
    return values


def _anchor(words,ident,layout,expected=None):
    """Require a unique named source point and matching nearby printed coordinates."""
    found=[]
    for word in words:
        if word['text'].strip('()\'"')!=ident or not layout['point_x'][0]<=word['x0']<=layout['point_x'][1]:continue
        before=layout.get('coordinate_before',16) if word['text'].startswith('(') else 2
        near=[w for w in words if layout['point_x'][0]-1<=w['x0']<=layout['point_x'][1] and word['top']-before<=w['top']<=word['bottom']+layout.get('coordinate_window',20)]
        if len(near)>80:continue
        values=_coordinate_values(near)
        if expected is not None and all(any(h in hemis and abs(value-expected[key])<.00015 for h,value in values) for key,hemis in (('lat','NS'),('lon','EW'))):found.append(word)
    return found[0] if len(found)==1 else None

def _cell(page,left,right,y,top,bottom):
    """Interpret one bounded part of the supplied native column evidence."""
    middle=(left+right)/2
    rules=[r['top'] for r in page.get('rules',[]) if r['x0']-.5<=middle<=r['x1']+.5]
    above=[v for v in rules if v<=y+.2];below=[v for v in rules if v>y+.2]
    # A merged direction cell has explicit top AND bottom rules. Otherwise only
    # the named point-to-point interval can supply evidence.
    if above and below:
        low,high=max(above),min(below)
        if high-low>3:top,bottom=low,high
    return [w for w in page['words'] if left<=((w['x0']+w['x1'])/2)<=right and top<=((w['top']+w['bottom'])/2)<=bottom]


def _page_offset(page,layout):
    """Interpret one bounded part of the supplied native column evidence."""
    header=layout.get('header_anchor');offset=0;words=[]
    if header:
        words=[w for w in page['words'] if w['text']==header['text'] and header['y'][0]<=w['top']<=header['y'][1]]
        if header.get('pick')=='leftmost' and words:words=[min(words,key=lambda w:w['x0'])]
        if len(words)!=1:return None
        offset=(words[0]['x0']+words[0]['x1'])/2-header['reference']
        if abs(offset)>80:return None
    return offset,words


def _enrich(segments,pages,layout):
    """Interpret one bounded part of the supplied native column evidence."""
    by_page={p['page']:p for p in pages};updated=0
    route_names={s['route'] for s in segments}
    previous=None;inherited={}
    for segment in segments:
        if not previous or previous['route']!=segment['route'] or previous['b']!=segment['a'] or segment['page']-previous['page'] not in (0,1):inherited={}
        previous=segment
        page=by_page.get(segment.get('page'))
        if not page:
            inherited={};continue
        position=_page_offset(page,layout)
        if position is None:
            inherited={};continue
        offset,header_words=position
        shifted=dict(layout,point_x=[x+offset for x in layout['point_x']])
        route_x=[x+offset for x in layout.get('route_x',layout['point_x'])]
        heads=[w for w in page['words'] if w['text'] in route_names and route_x[0]<=w['x0']<=route_x[1]]
        own=[w for w in heads if w['text']==segment['route']]
        words=page['words']
        if len(own)>1:
            inherited={};continue
        if len(own)==1:
            top=own[0]['top'];bottom=min((w['top'] for w in heads if w['top']>top+1),default=page['height'])
            words=[w for w in words if top<=w['top']<bottom]
        a=_anchor(words,segment['a']['id'],shifted,segment['a']);b=_anchor(words,segment['b']['id'],shifted,segment['b'])
        continuation=False;next_page=None;next_anchor=None
        if a and not b and layout.get('cross_page') and segment.get('_endPage')==page['page']+1:
            next_page=by_page.get(segment['_endPage']);next_offset=_page_offset(next_page,layout) if next_page else None
            if next_offset is not None:
                next_layout=dict(layout,point_x=[x+next_offset[0] for x in layout['point_x']])
                next_anchor=_anchor(next_page['words'],segment['b']['id'],next_layout,segment['b'])
                if next_anchor:
                    b={'top':page['height']-layout.get('footer_height',30)};continuation=True
        if not a or not b or a['top']>=b['top']:
            inherited={};continue
        y=a['bottom']+layout.get('leg_inset',25) if continuation else (a['bottom']+b['top'])/2
        values=[];evidence=[];minimums={};unsupported=[]
        for label,bounds in layout['columns'].items():
            bounds=[x+offset for x in bounds]
            cell_page=page;cell_bounds=bounds
            words=_cell(page,*bounds,y,a['bottom'],b['top'])
            if layout['mode']=='minimum-by-direction':
                arrow_words=[w for w in page['words'] if w['text'] in ('↑','↓') and bounds[0]<=(w['x0']+w['x1'])/2<=bounds[1] and a['bottom']<w['top']<b['top']]
                if not arrow_words and continuation:
                    cell_page=next_page;cell_bounds=[x+next_offset[0] for x in layout['columns'][label]]
                    arrow_words=[w for w in next_page['words'] if w['text'] in ('↑','↓') and cell_bounds[0]<=(w['x0']+w['x1'])/2<=cell_bounds[1] and layout['body_top']<w['top']<next_anchor['top']]
                if len(arrow_words)==1:
                    arrow=arrow_words[0]
                    words=_cell(cell_page,*cell_bounds,(arrow['top']+arrow['bottom'])/2,arrow['top']-5,arrow['bottom']+5)
                elif arrow_words:unsupported.extend(arrow_words)
            words=sorted(words,key=lambda w:(round(w['top']/2),w['x0']))
            tokens=[]
            if layout['mode']=='arrows-by-series':
                for w in words:
                    text=w['text']
                    for glyph in layout.get('glyphs',[]):
                        if text==glyph['text'] and glyph['font'] in w['font']:text=glyph['arrow']
                    if text in ('\uf0ad','\uf0af') and not any(font in w['font'] for font in layout.get('native_arrow_fonts',['Symbol'])):
                        unsupported.append(w);continue
                    if text in ('↑','↓','\uf0ad','\uf0af'):tokens.append(text)
                    elif text not in ('','-','NIL'):unsupported.append(w)
            elif layout['mode']=='series-by-direction':
                # Some source fonts split O d d into three positioned words.
                joined=''.join(w['text'] for w in words if w['bottom']-w['top']>=layout.get('series_min_height',5))
                token=joined.casefold()
                if token in ('odd','even'):tokens=[token]
                elif token in ('oddeven','evenodd'):tokens=['odd','even']
                elif token not in ('','-','NIL'):unsupported.extend(words)
            elif layout['mode']=='minimum-by-direction':
                arrows=[w for w in words if w['text'] in ('↑','↓')]
                numbers=[w for w in words if _NUMBER.fullmatch(w['text'])]
                if any(w['text'] not in ('↑','↓') and not _NUMBER.fullmatch(w['text']) for w in words):unsupported.extend(words)
                if numbers:
                    values_ft={int(w['text'].removeprefix('FL'))*(100 if w['text'].startswith('FL') or int(w['text'])<1000 else 1) for w in numbers}
                    if len(values_ft)==1 and 0<next(iter(values_ft))<=66000:
                        inherited[label]={'minimum':next(iter(values_ft)),'page':page['page'],'words':numbers}
                    else:inherited.pop(label,None)
                elif any(w['text'] not in ('↑','↓') for w in words):inherited.pop(label,None)
                if arrows and any(w['text']!=('↓' if label=='F' else '↑') for w in arrows):unsupported.extend(arrows)
                if arrows and (numbers or layout.get('inherit_minimum')) and label in inherited:
                    minimum=inherited[label]['minimum'];minimums[label]=minimum
                    # This layout prints the minimum of its directional
                    # cruising series, instead of the words ODD/EVEN.
                    if minimum%1000==0:tokens=['Odd' if minimum%2000 else 'Even']
                    else:unsupported.extend(words or arrows)
                if arrows and not tokens:unsupported.extend(arrows)
            values.append(' '.join(tokens))
            evidence.append({'column':label,'page':cell_page['page'],'boundsPdf':cell_bounds,'words':words})
        mode='series-by-direction' if layout['mode']=='minimum-by-direction' else layout['mode']
        facts=_columns(values,{'mode':mode,'columns':{k:i for i,k in enumerate(layout['columns'])}})
        if unsupported:
            segment['directionUnread']=['unsupported-published-arrow-glyph'];segment.pop('dir',None);segment.pop('levelDirections',None)
            inherited={}
            continue
        if facts.get('dir'):
            facts['directionEvidence']={'method':'published-ruled-PDF-columns','page':page['page'],
                'reference':'printed-route-point-order','columns':evidence,'header':header_words}
            if continuation:facts['directionEvidence']['endPage']=segment['_endPage']
            if minimums:facts['directionFloors']=minimums
            if layout.get('inherit_minimum') and minimums:
                facts['directionEvidence']['minimumOrigins']={k:inherited[k] for k in minimums}
            _apply(segment,facts);updated+=1
    return updated


def _layout(values):
    """Translate flat profile fields to the internal ruled-cell parameters."""
    mode=values.get('directionMode');labels=values.get('directionLabels');bounds=values.get('directionColumns');anchor=values.get('directionAnchor')
    if mode not in ('arrows-by-series','series-by-direction','minimum-by-direction') or not isinstance(labels,list) or len(labels)!=2 or not isinstance(bounds,list) or len(bounds)!=4 or not isinstance(anchor,list) or len(anchor)!=3:return None
    if set(labels)!=({'odd','even'} if mode=='arrows-by-series' else {'F','B'}):return None
    point_window=values.get('pointWindow');route_window=values.get('routeWindow',point_window)
    if not isinstance(point_window,list) or len(point_window)!=2 or not isinstance(route_window,list) or len(route_window)!=2:return None
    numeric=(*bounds,*anchor,*point_window,*route_window)
    if any(type(n) is not int or not 0<=n<=100000 for n in numeric):return None
    if bounds[0]>=bounds[1] or bounds[2]>=bounds[3] or anchor[1]>=anchor[2]:return None
    header=values.get('directionHeader')
    if not isinstance(header,str) or not 1<=len(header)<=30:return None
    point_window=values.get('pointWindow');route_window=values.get('routeWindow',point_window)
    if not isinstance(point_window,list) or len(point_window)!=2 or not isinstance(route_window,list) or len(route_window)!=2:return None
    result={'mode':mode,'columns':{label:bounds[2*i:2*i+2] for i,label in enumerate(labels)},'point_x':point_window,'route_x':route_window,
            'header_anchor':{'text':header,'reference':anchor[0]/100,'y':anchor[1:]},'native_arrow_fonts':[values.get('directionFont','Symbol')]}
    if values.get('leftmostHeader'):result['header_anchor']['pick']='leftmost'
    if values.get('minimumInheritance'):result['inherit_minimum']=True
    if values.get('crossPage'):
        continuation=values.get('continuation',[132,30,25])
        if not isinstance(continuation,list) or len(continuation)!=3 or any(type(n) is not int or not 0<=n<=1000 for n in continuation):return None
        result.update(cross_page=True,body_top=continuation[0],footer_height=continuation[1],leg_inset=continuation[2])
    for key,arrow in [('downGlyph','↓'),('upGlyph','↑')]:
        codes=values.get(key)
        if codes is not None:
            if not isinstance(codes,list) or not 1<=len(codes)<=4 or any(type(c) is not int or not 0<=c<=100000 for c in codes):return None
            result.setdefault('glyphs',[]).append({'font':values.get('directionFont','Symbol'),'text':''.join(chr(c) for c in codes),'arrow':arrow})
    return result


def _notes(segments,texts):
    """Bind explicit named directional level restrictions to one source chain."""
    for page,text in enumerate(texts,1):
        for line in lines_of(text):
            if 'bound' not in line or 'only available' not in line:continue
            match=_NOTE.fullmatch(line);scope=[s for s in segments if s['page']==page];candidates=[]
            if match:
                origin,target,kind,level=match.groups()
                for route in {s['route'] for s in scope}:
                    route_rows=[s for s in scope if s['route']==route]
                    for flow,first,last in [('F','a','b'),('B','b','a')]:
                        chain=[];current=origin
                        while current!=target and len(chain)<=len(route_rows):
                            following=[s for s in route_rows if s[first]['id']==current and s not in chain]
                            if len(following)!=1:break
                            edge=following[0];chain.append(edge);current=edge[last]['id']
                        if current==target and chain:candidates.append((flow,chain))
            if len(candidates)!=1:
                for segment in scope:segment.pop('dir',None);segment.pop('levelDirections',None)
                continue
            flow,chain=candidates[0];limit='upper' if kind=='below' else 'lower'
            for segment in chain:segment.setdefault('directionBands',{}).setdefault(flow,{}).update({limit:int(level)*100,limit+'Exclusive':True})


def enrich(segments,native,values,texts=None):
    """Read only validated native cells; missing/ambiguous evidence stays unknown."""
    for segment in segments:
        for key in ('dir','levelDirections','directionEvidence','directionFloors','directionBands'):segment.pop(key,None)
    pages=_validated(native,segments);layout=_layout(values)
    if not pages or layout is None:return 0
    _enrich(segments,pages,layout)
    if values.get('namedBandNotes') and texts is not None:_notes(segments,texts)
    return sum(s.get('dir') in ('F','B','FB') for s in segments)
