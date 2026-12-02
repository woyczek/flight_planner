"""Pure referenced highest-usable-level notes for the nested ENR table family.

Footer definitions stay inside their table. Inline titles and visible references
stay inside their cell. Unconditional maxima are inclusive; no compass-word or
conditional-note interpretation is attempted.
"""
import copy
import re
from aip.html_tables import cell_text


def _text(record):
    if not record.get('closed') or record.get('oversized'):raise ValueError('unread note content')
    return ' '.join(''.join(record['parts']).split())


def definitions(table):
    out={}
    for record in table.get('footerNotes',[]):
        text=_text(record)
        m=re.fullmatch(r'\(([0-9]{1,3})\)\s*(.+)',text)
        if m:out.setdefault(m[1],[]).append(m[2])
        elif _mentions(text):raise ValueError('unidentified level-note definition')
    return out


def _mentions(text):
    return 'HIGHESTUSABLELEVEL' in ''.join(text.upper().split()) or bool(re.search(r'\bFL\s*[0-9]',text,re.I))


def _level(text):
    m=re.fullmatch(r'Highest\s+usable\s+level\s+FL\s*([0-9]{2,3})[.]?',text,re.I)
    if not m or not 1<=int(m[1])<=999:raise ValueError('unsupported highest-usable-level note')
    return int(m[1])*100


def _unread(value,reason):
    out=copy.deepcopy(value)
    for field in ('dir','levelDirections','directionBands','directionFloors'):out.pop(field,None)
    out['directionUnread']=list(dict.fromkeys([*out.get('directionUnread',[]),reason]))
    return out


def apply(value,expanded,layout,defs):
    if not value.get('dir'):return value
    out=copy.deepcopy(value);caps={};evidence=[]
    try:
        if defs.get('_error'):raise ValueError(defs['_error'])
        used=set()
        for col,cell in enumerate(expanded):
            if cell is None or id(cell) in used:continue
            used.add(id(cell));titles={}
            for record in cell.get('inlineNotes',[]):
                marker=_text(record);title=' '.join((record.get('title') or '').split())
                m=re.fullmatch(r'\(([0-9]{1,3})\)',marker)
                if not m:
                    if _mentions(title):raise ValueError('unidentified inline level note')
                    continue
                if not title and m[1] not in defs:raise ValueError('unresolved remark reference')
                titles.setdefault(m[1],[]).append(title)
            refs=set(re.findall(r'\(([0-9]{1,3})\)',cell_text(cell)))|set(titles)
            for ref in sorted(refs):
                foot=defs.get(ref,[]);inline=[t for t in titles.get(ref,[]) if t]
                texts=foot+inline
                if not any(_mentions(t) for t in texts):continue
                if len(foot)>1 or len(inline)>1:raise ValueError('ambiguous level-note definition/reference')
                values={_level(t) for t in texts}
                if len(values)!=1:raise ValueError('conflicting inline/footer level note')
                upper=next(iter(values))
                if col==8:flows=list(value['dir']);scope='leg'
                else:
                    flows=[flow for flow,index in layout['columns'].items() if index==col]
                    scope=flows[0] if len(flows)==1 else None
                    if len(flows)!=1:raise ValueError('unsupported level-note column')
                if any(flow not in value['dir'] for flow in flows):raise ValueError('level note without published cruising series')
                for flow in flows:caps.setdefault(flow,set()).add(upper)
                evidence.append({'reference':ref,'text':texts[0],'column':col,'scope':scope,'upperFt':upper,
                                 'source':'inline-and-footer' if foot and inline else 'inline-title' if inline else 'footer'})
        if any(len(v)!=1 for v in caps.values()):raise ValueError('conflicting highest levels in one direction')
        if caps:
            out['directionBands']={flow:{'upper':next(iter(values)),'upperExclusive':False} for flow,values in caps.items()}
            out['directionEvidence'].setdefault('notes',[]).extend(evidence)
        return out
    except ValueError as e:
        return _unread(out,'published-level-note: '+str(e))
