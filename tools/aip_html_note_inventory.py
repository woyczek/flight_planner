"""Pure referenced-note inventory for the measured nested ENR HTML family.

This standalone reader exposes every physical leg and its note scope, including
conditional availability. It does not change installed direction permissions,
resolve military activity, follow continuation links or certify an open route.
"""
import copy
import re
from aip.html_tables import grid,cell_text
from aip_html_series import _Tables,read as directions
from aip_html_limits import _text


MAX_TEXT=1000000
MAX_NOTES=20000

class _Limit(ValueError):pass

class _Budget:
    def __init__(self):self.characters=0;self.notes=0
    def retain(self,value):
        stack=[value]
        while stack:
            item=stack.pop()
            if isinstance(item,str):
                self.characters+=len(item)
                if self.characters>MAX_TEXT:raise _Limit('note inventory returned text bound')
            elif isinstance(item,dict):stack.extend(item.values())
            elif isinstance(item,(list,tuple)):stack.extend(item)
    def note(self,value):
        self.notes+=1
        if self.notes>MAX_NOTES:raise _Limit('note inventory returned note bound')
        self.retain(value)


def classify(value):
    s=' '.join(value.split());out={'text':s,'kind':'uninterpreted-note','reviewRequired':True}
    m=re.fullmatch(r'Highest usable level FL\s*([0-9]{2,3})[.]?',s,re.I)
    if m and 0<int(m[1])<=999:return dict(out,kind='highest-usable-level',upperFt=int(m[1])*100,reviewRequired=False)
    m=re.fullmatch(r'([A-Za-z -]{1,60} Control) ([0-9]{3}[.][0-9]{3})(?: (MHz))?',s)
    if m:return dict(out,kind='controlling-unit',unitName=m[1],publishedChannel=m[2],printedUnit=m[3],reviewRequired=False)
    if s=='Route availability:NONFUA':return dict(out,kind='availability-framework',value='NONFUA',reviewRequired=False)
    m=re.fullmatch(r'(West|East|North|South)bound Only',s)
    if m:return dict(out,kind='compass-qualification',publishedDirection=m[1].lower()+'bound',only=True)
    if s=='Route Available Subject to MILITARY ACTIVITY':return dict(out,kind='conditional-availability',condition='military-activity',available=None)
    m=re.fullmatch(r'For CDR conditions for that portion of the ([A-Z]{1,2}[0-9]{1,4}[A-Z]?) contained within the ([A-Z ]{2,60}) FIR[.] Please see ([A-Z]{2,3}) AIP for information ENR 3[.]2',s)
    if m:return dict(out,kind='conditional-availability-reference',route=m[1],publishedAirspace=m[2]+' FIR',sourceReference=m[3]+' AIP ENR 3.2',available=None)
    m=re.fullmatch(r'For continuation, see ([A-Z]{2,3}) AIP for information ENR 3[.]2',s)
    if m:return dict(out,kind='continuation-reference',sourceReference=m[1]+' AIP ENR 3.2',reviewRequired=False)
    m=re.fullmatch(r'([A-Z ]{2,40}) to ([A-Z ]{2,40}) (East|West|North|South)bound',s)
    if m:return dict(out,kind='named-portion-direction',publishedFrom=m[1],publishedTo=m[2],publishedDirection=m[3].lower()+'bound')
    m=re.fullmatch(r'Segment ([A-Z ]{2,40})/([A-Z ]{2,40}) available for (East|West|North|South)bound traffic Only',s)
    if m:return dict(out,kind='named-portion-direction',publishedFrom=m[1],publishedTo=m[2],publishedDirection=m[3].lower()+'bound',only=True)
    return out


def _definitions(table,budget):
    defs={};raw=[]
    for record in table.get('footerNotes',[]):
        value=_text(record);budget.retain(value);raw.append(value);m=re.fullmatch(r'\(([0-9]{1,3})\)\s*(.+)',value)
        if m:defs.setdefault(m[1],[]).append(m[2])
    return defs,raw


def _notes(expanded,defs,budget):
    row_titles={};notes=[];unread=[];inline={}
    for col,cell in enumerate(expanded):
        for record in cell.get('inlineNotes',[]):
            value=_text(record);m=re.fullmatch(r'\(([0-9]{1,3})\)',value)
            if not m:
                item={'column':col,'reason':'unidentified inline reference','text':value};budget.retain(item);unread.append(item);continue
            title=' '.join(record.get('title','').split())
            if title:row_titles.setdefault(m[1],[]).append(title);inline.setdefault((col,m[1]),[]).append(title)
    for col,cell in enumerate(expanded):
        refs=set(re.findall(r'\(([0-9]{1,3})\)',cell_text(cell)))
        for ref in sorted(refs):
            local=inline.get((col,ref),[]);footer=defs.get(ref,[]);shared=row_titles.get(ref,[]) if not local and not footer else []
            values=local+footer+shared;unique=list(dict.fromkeys(' '.join(t.split()) for t in values))
            item={'reference':ref,'column':col,'scope':'physical-cell','sourceCell':cell_text(cell),'texts':unique,
                  'source':'inline-and-footer' if local and footer else 'inline-title' if local else 'footer' if footer else 'same-row-inline-legend'}
            if len(unique)!=1:
                item.update(kind='ambiguous-or-unresolved-reference',reviewRequired=True)
                error={'column':col,'reference':ref,'reason':item['kind']};budget.retain(error);unread.append(error)
            else:item.update(classify(unique[0]))
            budget.note(item);notes.append(item)
    return notes,unread


def read(page,identify):
    budget=_Budget()
    result={'routes':[],'warnings':[],'complete':False,'installed':False}
    try:
        facts=directions(page,identify)
        for number,table in enumerate(_Tables(page,{'ENR-table'}).tables):
            route=table['attrs'].get('id','')
            if not re.fullmatch(r'[A-Z]{1,2}[0-9]{1,4}[A-Z]?',route):continue
            defs,raw=_definitions(table,budget);segments=[]
            for row in table['rows']:
                if 'Table-row-type-3' not in row['attrs'].get('class','').split() or row['deleted']:continue
                expanded=next(grid([row]))[1]
                if len(expanded)!=9 or cell_text(expanded[0]) or cell_text(expanded[1]):continue
                value=facts.get((route,row['sourceTag']),{});notes,unread=_notes(expanded,defs,budget)
                segment={'sourceTag':row['sourceTag'],'sourceCells':[cell_text(c) for c in expanded],
                                 'endpoints':copy.deepcopy(value.get('_endpoints')),'notes':notes,'unreadReferences':unread,
                                 'reviewRequired':bool(unread) or not value.get('_endpoints') or any(n['reviewRequired'] for n in notes),
                                 'nominalDirectionFields':{k:copy.deepcopy(value[k]) for k in ('dir','levelDirections','directionBands','directionFloors','directionUnread') if k in value}}
                budget.retain({k:v for k,v in segment.items() if k not in ('notes','unreadReferences')});segments.append(segment)
            budget.retain(route)
            result['routes'].append({'route':route,'sourceTable':number,'footerDefinitions':raw,'segments':segments})
        result['counts']={'physicalLegRows':sum(len(t['segments']) for t in result['routes']),
                          'endpointBoundLegs':sum(bool(s['endpoints']) for t in result['routes'] for s in t['segments']),
                          'references':sum(len(s['notes']) for t in result['routes'] for s in t['segments'])}
    except _Limit:raise
    except (ValueError,TypeError,KeyError,OverflowError):result['routes']=[];result['warnings'].append('unread note inventory')
    return result
