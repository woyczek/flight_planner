"""Pure physical connecting-table cells; no metric legs or route permission."""
from collections import Counter
from bisect import bisect_right
import re
from aip.common import Refusal
from aip_fact_budget import Budget
from aip_fact_encoding import encoded
import aip_connecting_plans as text_reader
import aip_connecting_path as path
import aip_word_rows as words

MAX_PAGES=200
MAX_TABLES=1024
MAX_TABLES_PER_PAGE=8
MAX_ROWS=4096
MAX_CELLS=12288
MAX_CONTEXT_WORDS=100000
MAX_INPUT_CHARS=16000000
MAX_OUTPUT_CHARS=16000000
MAX_CELL_CHARS=4000
MAX_RULES=512
_TOLERANCE=1
_AIRPORT=re.compile(r'^[A-Z]{4}$',re.A)
_ROLES={
 'departure':('departure-final','fra-departure','flight-plan'),
 'arrival':('fra-arrival','arrival-initial','flight-plan'),
 'arrival-direct':('fra-arrival','flight-plan')}
LABEL_REASONS=('label-missing','label-syntax','row-conditions')
REVIEW_NEEDS=('context-applicability','condition-interpretation','geographic-qualification','operational-availability')


def _fail(message):raise Refusal('bad-values',message)


def _header(rows,index):
    row=rows[index];items=row['words'];flights=[w for w in items if w['text']=='Flight']
    if len(flights)!=1 or row['text'].split()[-2:]!=['Flight','Plan']:return None
    airports=[w for w in items if _AIRPORT.fullmatch(w['text']) and w['text']!='STAR']
    tokens=row['text'].split()
    bare=bool(airports) and all(t in ('Flight','Plan') or _AIRPORT.fullmatch(t) for t in tokens)
    if not bare and not text_reader._heading_like(row['text']):return None
    if not airports:_fail('unsupported connecting header without airport')
    if len(airports) not in (1,2) or len({w['text'] for w in airports})!=1:_fail('connecting header airport')
    icao=airports[0]['text'];anchors=[w['box'][0] for w in airports]+[flights[0]['box'][0]]
    if anchors!=sorted(set(anchors)):_fail('connecting header columns')
    variants=[('arrival-direct',[icao+' Arrival Connecting Point','Flight Plan'])] if len(airports)==1 else [
        ('departure',[icao+' SID Final Waypoint',icao+' FRA Departure Connecting Point','Flight Plan']),
        ('departure',[icao+' Departure Route Final Waypoint',icao+' FRA Departure Connecting Point','Flight Plan']),
        ('arrival',[icao+' Arrival Connecting Point',icao+' STAR Initial Waypoint','Flight Plan']),
        ('arrival',[icao+' Arrival Connecting Point',icao+' Initial Arrival Waypoint','Flight Plan'])]
    labels=[[] for _ in anchors]
    for end in range(index,min(len(rows),index+4)):
        line=rows[end]
        if line['ambiguous'] or line['box'][3]-row['box'][1]>48:_fail('connecting header overlap or height')
        for w in line['words']:
            col=sum(w['box'][0]>=x-_TOLERANCE for x in anchors)-1
            if col<0 or col<len(anchors)-1 and w['box'][2]>anchors[col+1]-_TOLERANCE:_fail('connecting header crossing')
            labels[col].append(w['text'])
        found=[' '.join(v) for v in labels]
        for shape,expected in variants:
            if found==expected:return {'icao':icao,'layout':shape,'anchors':anchors,'labels':found,'first':index,'last':end}
    _fail('connecting header unread')


def _label(source):
    if not source:return {'id':None,'clauses':[],'unread':'label-missing'}
    try:
        value,clauses=text_reader._clauses(source)
    except ValueError:
        return {'id':None,'clauses':[],'unread':'row-conditions'}
    if not path.point(value):return {'id':None,'clauses':clauses,'unread':'label-syntax'}
    return {'id':value,'clauses':clauses,'unread':None}


def _cover(rule,x):return rule['x0']<=x<=rule['x1']


def _orphan(row,anchors):
    plan=' '.join(w['text'] for w in row['words'] if w['box'][0]>=anchors[-1]-_TOLERANCE)
    if not plan:return False
    at_plan=any(abs(w['box'][0]-anchors[-1])<=_TOLERANCE for w in row['words'])
    explicit=bool(re.search(r'[A-Z]{2,5} *- *(?:DCT|[A-Z]{1,2}[0-9]{1,4}) *-',row['text'],re.A))
    if not at_plan and not explicit:return False
    try:
        plain,_=text_reader._clauses(plan);path.read(plain);return True
    except ValueError:pass
    if text_reader._plan_like(plan):return True
    if text_reader._prose(row['text']) or text_reader._prose(plan):return False
    if re.fullmatch(r'[(][0-9]{1,6}[)](?:[ .].*)?',plan,re.A) or plan.isdecimal():return False
    if plan.startswith('('):return True
    labels=[w for w in row['words'] if w['box'][0]<anchors[-1]-_TOLERANCE]
    if labels and any(abs(w['box'][0]-anchor)<=_TOLERANCE for w in labels for anchor in anchors[:-1]):return True
    return bool(re.match(r'^[A-Z]{2,8}[-–—(]',plan,re.A))


def _table(page,header,limit,table_id,budget,totals,next_heading=None):
    rows=page['rows'];start,end=header['first'],header['last'];anchors=header['anchors'];probe=anchors[-1]
    tops=[r for r in page['rules'] if _cover(r,anchors[0]) and _cover(r,probe) and 0<=rows[start]['box'][1]-r['top']<=12]
    if not tops:_fail('connecting table top absent')
    top=max(tops,key=lambda r:r['top']);left,right=top['x0'],top['x1'];y0=top['top']
    rules=[r for r in page['rules'] if y0<=r['top']<limit and left<=r['x0']<r['x1']<=right]
    if len(rules)>MAX_RULES:raise Refusal('too-many-objects','connecting table rule count')
    levels=sorted({r['top'] for r in rules if _cover(r,probe)})
    if not levels:_fail('connecting table headings overlap')
    chain=[levels[0]]
    for level in levels[1:]:
        if level-chain[-1]>60:break
        chain.append(level)
    header_bottoms=[y for y in chain if rows[end]['box'][3]<=y<=rows[end]['box'][3]+12]
    if not header_bottoms:_fail('connecting header bottom absent')
    header_bottom=min(header_bottoms);body=[y for y in chain if y>=header_bottom]
    if len(body)<2:_fail('connecting body closure absent')
    bottom=body[-1];selected=[]
    for row in rows:
        if bottom<=row['box'][1]<min(next_heading if next_heading is not None else page['height'],bottom+60):
            if _orphan(row,anchors):_fail('connecting unclosed or orphan table row')
    for row in rows:
        if row['box'][3]<=header_bottom or row['box'][1]>=bottom:continue
        # Any glyph intersecting the physical table must belong wholly to one cell.
        for w in row['words']:
            a,b,c,d=w['box']
            if c<=left or a>=right:continue
            if not header_bottom<=b<d<=bottom or a<anchors[0]-_TOLERANCE or c>right:_fail('connecting body edge crossing')
            col=sum(a>=x-_TOLERANCE for x in anchors)-1
            if col<0 or col<len(anchors)-1 and c>anchors[col+1]-_TOLERANCE:_fail('connecting column crossing')
            if row['ambiguous']:_fail('connecting body overlap')
            selected.append((col,w))
    if not selected:_fail('connecting empty body')
    cells=[];cell_sources=[];cell_spans=[];refs={};used=set();body_index={y:i for i,y in enumerate(body)}
    column_bounds=[];bins=[]
    for anchor in anchors:
        boundaries=sorted({r['top'] for r in rules if header_bottom<=r['top']<=bottom and _cover(r,anchor)})
        if not boundaries or boundaries[0]!=header_bottom or boundaries[-1]!=bottom or any(y not in body_index for y in boundaries):_fail('connecting column closure absent')
        column_bounds.append(boundaries);bins.append([{'words':[],'chars':0} for _ in range(len(boundaries)-1)])
    for column,w in selected:
        bounds=column_bounds[column];slot=bisect_right(bounds,w['box'][1])-1
        if not 0<=slot<len(bounds)-1 or w['box'][3]>bounds[slot+1]:_fail('connecting cell rule crossing')
        cell=bins[column][slot];cell['chars']+=len(w['text'])+bool(cell['words'])
        if cell['chars']>MAX_CELL_CHARS:raise Refusal('too-many-objects','connecting cell text bound')
        cell['words'].append(w);used.add(id(w))
    for column,boundaries in enumerate(column_bounds):
        for slot,(low,high) in enumerate(zip(boundaries,boundaries[1:])):
            members=bins[column][slot]['words'];members.sort(key=lambda w:(w['box'][1],w['box'][0]));source=' '.join(w['text'] for w in members)
            totals['cells']+=1
            if totals['cells']>MAX_CELLS:raise Refusal('too-many-objects','connecting cell count')
            first=body_index[low]+1;last=body_index[high];ident=len(cells)+1
            label=_label(source) if column<len(anchors)-1 else None
            totals['unread_labels']+=bool(label and label['unread'])
            value={'label':label,'id':ident,'column':column,'rowStart':first,'rowEnd':last,'span':[low,high],'text':source,'words':members}
            cell_sources.append(source);cell_spans.append((first,last));cells.append(budget.object(value))
            for index in range(first,last+1):refs[(index,column)]=ident
    if len(used)!=len(selected):_fail('connecting unassigned words')
    facts=[]
    for index,(low,high) in enumerate(zip(body,body[1:]),1):
        totals['rows']+=1
        if totals['rows']>MAX_ROWS:raise Refusal('too-many-objects','connecting row count')
        cell_refs=[refs[(index,c)] for c in range(len(anchors))];expression=cell_sources[cell_refs[-1]-1]
        if cell_spans[cell_refs[-1]-1][0]!=cell_spans[cell_refs[-1]-1][1]:_fail('connecting merged plan cell')
        parsed=None;clauses=[];reason=None
        try:
            expression,clauses=text_reader._clauses(expression);parsed=path.read(expression)
        except ValueError as error:
            reason=str(error)
            if reason not in (*path.ERRORS,'row-conditions'):raise
            totals['unread']+=1
        facts.append(budget.object({'index':index,'cells':cell_refs,'expression':expression,'path':parsed,'rowClauses':clauses,'unread':reason}))
    retained_rules=[r for r in rules if y0<=r['top']<=bottom]
    header_words=[w for row in rows[start:end+1] for w in row['words']]
    return budget.object({'headerWords':header_words,'rules':retained_rules,'id':table_id,'page':page['page'],'icao':header['icao'],'layout':header['layout'],'columns':[{'role':role,'label':label,'anchor':anchor} for role,label,anchor in zip(_ROLES[header['layout']],header['labels'],anchors)],'box':[left,y0,right,bottom],'cells':budget.array(cells),'rows':budget.array(facts),'reviewNeeds':list(REVIEW_NEEDS),'requiresReview':True}),used,{id(w) for w in header_words},{id(r) for r in retained_rules}


def read(texts,profile,*,native):
    meta=text_reader.identify(texts,profile)
    if not isinstance(native,(list,tuple)) or len(native)!=meta['pages'] or len(native)>MAX_PAGES:_fail('connecting native page set')
    try:
        native_chars=0
        budget=Budget(MAX_OUTPUT_CHARS);tables=[];context=[];totals={'pages':len(native),'tables':0,'rows':0,'cells':0,'unread':0,'unread_labels':0,'context_words':0}
        for number,raw in enumerate(native,1):
            page=words.read(raw);native_chars+=len(encoded(raw))
            if native_chars>MAX_INPUT_CHARS:raise Refusal('too-many-objects','connecting native input bound')
            if page['page']!=number:_fail('connecting native page sequence')
            if Counter(texts[number-1].split())!=Counter(w['text'] for row in page['rows'] for w in row['words']):_fail('connecting native text mismatch')
            heads=[]
            for i,row in enumerate(page['rows']):
                if row['text'].split()[-2:]==['Flight','Plan']:
                    header=_header(page['rows'],i)
                    if header:
                        heads.append(header)
                        if len(heads)>MAX_TABLES_PER_PAGE:raise Refusal('too-many-objects','connecting page table count')
            if not heads:_fail('connecting native headings absent')
            header_starts={h['first'] for h in heads};context_depth=0
            for i,row in enumerate(page['rows']):
                source=row['text'];covered=any(h['first']<=i<=h['last'] for h in heads)
                if covered:
                    if context_depth:_fail('unclosed connecting physical context note')
                    continue
                # Cell-local clauses remain cell facts; only prose wrappers open this context.
                if context_depth or source.startswith('(') and not text_reader._plan_like(source):
                    if context_depth and text_reader._plan_like(source):_fail('plan inside unresolved physical context')
                    value,_=text_reader._note_line(source,context_depth)
                    context_depth=text_reader._balance(value,context_depth);continue
                if text_reader._heading_like(source):_fail('connecting unsupported scope header')
            if context_depth:_fail('unclosed connecting physical context note')
            consumed=set();consumed_rules=set()
            for k,header in enumerate(heads):
                totals['tables']+=1
                if totals['tables']>MAX_TABLES:raise Refusal('too-many-objects','connecting table count')
                next_heading=page['rows'][heads[k+1]['first']]['box'][1] if k+1<len(heads) else None
                limit=next_heading-12 if next_heading is not None else page['height']
                value,used,headwords,rule_ids=_table(page,header,limit,totals['tables'],budget,totals,next_heading);tables.append(value);consumed.update(used|headwords);consumed_rules.update(rule_ids)
            leftovers=[w for row in page['rows'] for w in row['words'] if id(w) not in consumed];totals['context_words']+=len(leftovers)
            if totals['context_words']>MAX_CONTEXT_WORDS:raise Refusal('too-many-objects','connecting context word count')
            context.append(budget.object({'page':number,'words':leftovers,'rules':[r for r in page['rules'] if id(r) not in consumed_rules]}))
        return budget.finish(budget.object({'identification':meta,'tables':budget.array(tables),'context':budget.array(context),'stats':totals}))
    except Refusal:raise
    except ValueError as error:raise Refusal('bad-values','connecting native values: '+str(error)) from None
