"""Pure explicit-MEA reading for the nested ENR vertical-cell family.

Measured class roles, the column heading and the complete visible cell must agree.
MEA is retained independently from the airway's published lower limit.
"""
import copy
import re
import eaip_annexe15 as core
from aip.html_tables import cell_text
from aip_html_limits import _text as record_text, _unread as unknown_permission

_MARK=re.compile(r'(?<![A-Z])MEA(?=\b|[0-9=])',re.I)


def apply(value,expanded,layout):
    if not value.get('dir'):return value
    out=copy.deepcopy(value)
    try:
        found=[];used=set()
        for col,cell in enumerate(expanded):
            if cell is None or id(cell) in used:continue
            used.add(id(cell));fields=cell.get('verticalFields',[])
            if _MARK.search(cell_text(cell)) or any(f.get('role')=='MEA' for f in fields):found.append((col,cell,fields))
        if not found:return value
        if len(found)!=1 or found[0][0]!=layout.get('vertical_column'):raise ValueError('unsupported MEA column scope')
        col,cell,fields=found[0];parts={}
        for role in ('upper','lower','MEA'):
            records=[r for r in fields if r.get('role')==role]
            if len(records)!=1:raise ValueError('missing or duplicate vertical field')
            parts[role]=record_text(records[0])
        if len(fields)!=3:raise ValueError('ambiguous vertical roles')
        compact=lambda s:''.join(s.upper().split())
        if compact(cell_text(cell))!=compact(parts['upper']+parts['lower']+'MEA='+parts['MEA']):raise ValueError('unsupported vertical-cell text')
        match=re.fullmatch(r'([0-9]{1,6})\s*FT',parts['MEA'],re.I)
        if not match or not 1<=int(match[1])<=100000:raise ValueError('unread explicit MEA in feet')
        minimum=int(match[1]);lower,upper=core.level_ft(parts['lower']),core.level_ft(parts['upper'])
        if lower is None or upper is None or lower>upper or minimum>upper:raise ValueError('inconsistent vertical cell')
        for flow in value['dir']:
            cap=(value.get('directionBands',{}).get(flow) or {}).get('upper',upper)
            if minimum>min(upper,cap):raise ValueError('MEA above published maximum')
        out['directionFloors']={flow:minimum for flow in value['dir']}
        out['_verticalBounds']={'lower':lower,'upper':upper}
        out['directionEvidence'].setdefault('minima',[]).append({'type':'MEA','minimumFt':minimum,'column':col,'scope':'leg',
                                                               'cell':cell_text(cell),'unit':'FT'})
        return out
    except ValueError as e:
        return unknown_permission(out,'published-MEA: '+str(e))
