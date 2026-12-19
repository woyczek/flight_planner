"""READS: supplied compact point occurrences and bound original PDF words/rules.
WRITES: none; returns source amendment evidence for the same reader's assembly.
No IO, base, prior products, date, extraction, country or host dispatch.
"""
import re
from aip.common import Refusal
from aip.native_columns import _validated
from aip_fact_budget import Budget

MAX_ROWS=10000
MAX_WORDS=100000
MAX_RULES=100000
MAX_WORK=2000000
MAX_OUTPUT=2000000
_PAIR=re.compile(r'[0-9]{6}(?:[.,][0-9]{1,4})?[NS][0-9]{7}(?:[.,][0-9]{1,4})?[EW]',re.A)


def mark(rows,native):
    if (not isinstance(rows,list) or len(rows)>MAX_ROWS or not isinstance(native,dict)
            or set(native)!={'sha256','complete','pages'} or native['complete'] is not True
            or not isinstance(native['sha256'],str) or not re.fullmatch(r'[0-9a-f]{64}',native['sha256'])):
        raise Refusal('bad-values','complete original-bound amendment capture required')
    if any(not isinstance(r,dict) or not isinstance(r.get('id'),str) or not re.fullmatch(r'[A-Z]{5}',r['id'])
           or any(not isinstance(r.get(k),str) or len(r[k])>40 for k in ('latitude','longitude'))
           or type(r.get('page')) is not int or not 1<=r['page']<=200 for r in rows):
        raise Refusal('bad-values','invalid amendment point occurrences')
    try:
        pages=_validated(native['pages'],[{'page':r['page']} for r in rows])
    except (TypeError,ValueError,OverflowError):
        pages=[]
    if not pages or len(pages)>200 or len(pages)!=len({p['page'] for p in pages}):
        raise Refusal('bad-values','amendment capture shape or work bound')
    if any(r['x1']<=r['x0'] for p in pages for r in p['rules']):
        raise Refusal('bad-values','reversed or empty amendment rule')
    by_page={p['page']:p for p in pages}
    words=sum(len(p['words']) for p in pages);rules=sum(len(p['rules']) for p in pages)
    work=sum(len(by_page.get(r['page'],{}).get('words',[]))+2*len(by_page.get(r['page'],{}).get('rules',[])) for r in rows)
    if words>MAX_WORDS or rules>MAX_RULES or work>MAX_WORK:
        raise Refusal('too-many-objects','amendment comparison budget')
    indices={}
    for number,page in by_page.items():
        index={}
        for word in page['words']:
            if re.fullmatch(r'[A-Z]{5}',word['text']):index.setdefault(word['text'],[]).append(word)
        indices[number]=index
    stats={'kept':0,'deleted':0,'unread':0};facts=[]
    try:
        budget=Budget(MAX_OUTPUT)
        for number,row in enumerate(rows,1):
            page=by_page.get(row['page']);anchors=indices.get(row['page'],{}).get(row['id'],[])
            state,reason='unread','missing-or-ambiguous-anchor';proof={'sha256':native['sha256'],'page':row['page']}
            if page and len(anchors)==1:
                anchor=anchors[0];height=anchor['bottom']-anchor['top'];width=anchor['x1']-anchor['x0']
                near=[w for w in page['words'] if w['bottom']>w['top'] and w['x1']>w['x0'] and anchor['x1']<=w['x0']<=anchor['x0']+180 and min(w['bottom'],anchor['bottom'])-max(w['top'],anchor['top'])>=.5*min(height,w['bottom']-w['top'])]
                text=''.join(w['text'] for w in sorted(near,key=lambda w:w['x0'])).replace(',','.') if len(near)<=80 else ''
                expected=(row['latitude']+row['longitude']).replace(',','.')
                proof['box']=[anchor[k] for k in ('x0','top','x1','bottom')]
                if height>0 and width>0 and len(near)<=80 and _PAIR.findall(text)==[expected]:
                    crossings=[r for r in page['rules'] if anchor['top']+.2*height<=r['top']<=anchor['bottom']-.2*height and min(r['x1'],anchor['x1'])>max(r['x0'],anchor['x0'])]
                    full=[r for r in crossings if min(r['x1'],anchor['x1'])-max(r['x0'],anchor['x0'])>=.8*width and r['x0']>=anchor['x0']-.15*width and r['x1']<=anchor['x1']+.15*width]
                    if len(crossings)>8:
                        reason='ambiguous-rules'
                    elif full:
                        state,reason='deleted','struck-designator';proof['rules']=crossings
                    elif crossings:
                        reason='partial-crossing';proof['rules']=crossings
                    else:
                        state,reason='kept','no-strike-in-complete-capture'
                else:
                    reason='position-or-baseline-unmatched'
            stats[state]+=1
            facts.append(budget.object({'row':number,'id':row['id'],'state':state,'reason':reason,'source':proof}))
        return budget.finish(budget.object({'states':budget.array(facts),'stats':stats}))
    except ValueError:
        raise Refusal('too-many-objects','amendment proof output bound') from None
