"""Pure bounded physical rows from the existing positioned-word capture."""
import math
import unicodedata
from aip_fact_encoding import encoded

MAX_WORDS=10000
MAX_RULES=10000
MAX_ROWS=2000
MAX_TEXT=400
MAX_INPUT_CHARS=4000000
MAX_OUTPUT_CHARS=8000000
TOLERANCE=1


def number(value,ceiling):
    return type(value) in (int,float) and 0<=value<=ceiling and math.isfinite(value)


def wording(value,limit):
    return isinstance(value,str) and 0<len(value)<=limit and not any(unicodedata.category(c) in ('Cc','Cf','Cs') for c in value)


def read(native):
    if not isinstance(native,dict) or set(native)!={'page','width','height','words','rules'}:raise ValueError('word-page shape')
    if type(native['page']) is not int or not 1<=native['page']<=2000:raise ValueError('word-page number')
    width,height=native['width'],native['height']
    if not number(width,4000) or not number(height,4000) or min(width,height)<20:raise ValueError('word-page size')
    words,rules=native['words'],native['rules']
    if not isinstance(words,list) or len(words)>MAX_WORDS or not isinstance(rules,list) or len(rules)>MAX_RULES:raise ValueError('word-page objects')
    for w in words:
        if not isinstance(w,dict) or set(w)!={'text','x0','x1','top','bottom','font'} or not wording(w['text'],MAX_TEXT) or any(c.isspace() for c in w['text']) or not wording(w['font'],128):raise ValueError('word value')
        if not all(number(w[k],width if k.startswith('x') else height) for k in ('x0','x1','top','bottom')) or w['x0']>=w['x1'] or w['top']>=w['bottom']:raise ValueError('word box')
    for r in rules:
        if not isinstance(r,dict) or set(r)!={'x0','x1','top'} or not all(number(r[k],height if k=='top' else width) for k in r) or r['x0']>=r['x1']:raise ValueError('word rule')
    if len(encoded(native))>MAX_INPUT_CHARS:raise ValueError('word input bound')
    groups=[]
    for w in sorted(words,key=lambda w:(w['top'],w['x0'])):
        if groups and w['top']-groups[-1][0]['top']<=TOLERANCE:groups[-1].append(w)
        else:
            if len(groups)>=MAX_ROWS:raise ValueError('word row bound')
            groups.append([w])
    rows=[];max_bottom=0;deepest=None
    for group in groups:
        group.sort(key=lambda w:w['x0'])
        ambiguous=any(a['x1']>b['x0'] for a,b in zip(group,group[1:]))
        if group[0]['top']<max_bottom:
            rows[deepest]['ambiguous']=True;ambiguous=True
        bottom=max(w['bottom'] for w in group)
        if bottom>max_bottom:max_bottom=bottom;deepest=len(rows)
        items=[{'text':w['text'],'box':[w['x0'],w['top'],w['x1'],w['bottom']],'font':w['font']} for w in group]
        rows.append({'box':[group[0]['x0'],min(w['top'] for w in group),group[-1]['x1'],max(w['bottom'] for w in group)],'words':items,'text':' '.join(w['text'] for w in group),'ambiguous':ambiguous})
    result={'page':native['page'],'width':width,'height':height,'rows':rows,'rules':[dict(r) for r in rules]}
    if len(encoded(result))>MAX_OUTPUT_CHARS:raise ValueError('word output bound')
    return result
