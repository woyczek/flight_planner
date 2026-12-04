"""Pure syntax facts of a printed connecting flight plan, never airway geometry."""
import re
from aip_fact_encoding import encoded

MAX_CHARS=400
MAX_ITEMS=65
MAX_OUTPUT_CHARS=8000
_POINT=re.compile(r'^[A-Z]{2,5}$',re.A)
_ROUTE=re.compile(r'^[A-Z]{1,2}[0-9]{1,4}[A-Z]?$',re.A)
_CHARS=re.compile(r'^[A-Za-z0-9 -]+$',re.A)
ERRORS=('plan-bound','plan-syntax')

def point(value):
    return isinstance(value,str) and bool(_POINT.fullmatch(value)) and value not in ('DCT','IFR','VFR')

def read(expression):
    if not isinstance(expression,str) or not expression or len(expression)>MAX_CHARS:
        raise ValueError('plan-bound')
    if not _CHARS.fullmatch(expression):raise ValueError('plan-syntax')
    text=' '.join(expression.split());leading=False;trailing=False
    for prefix in ('DCT to ','DCT ','DCT-'):
        if text.startswith(prefix):leading=True;text=text[len(prefix):];break
    text=re.sub(r' *- *','-',text)
    if text.endswith('-DCT'):trailing=True;text=text[:-4]
    tokens=text.split('-')
    if len(tokens)>MAX_ITEMS:raise ValueError('plan-bound')
    if not tokens or len(tokens)%2!=1:raise ValueError('plan-syntax')
    items=[]
    for i,token in enumerate(tokens):
        if i%2==0:
            if not point(token):raise ValueError('plan-syntax')
            kind='point'
        elif token=='DCT':kind='direct'
        elif _ROUTE.fullmatch(token):kind='airway'
        else:raise ValueError('plan-syntax')
        items.append({'kind':kind,'id':token})
    result={'items':items,'leadingDirect':leading,'trailingDirect':trailing}
    if len(encoded(result))>MAX_OUTPUT_CHARS:raise ValueError('plan-bound')
    return result
