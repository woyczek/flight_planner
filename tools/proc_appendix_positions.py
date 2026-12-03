"""Pure bounded same-page DMS appendix helper; no profile or datum inference."""
import json
import re
from proc_named_rnp_annex import _COORD, _TABLE_DATUM, _DOCUMENT_DATUM
from proc_rnp_star_rows import _coordinate
MAX_ROWS=2000
MAX_CHARS=200000
MAX_OUTPUT_CHARS=400000
MARKERS=('WAYPOINTLIST','WAYPOINTSLIST')
def normalize(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>MAX_ROWS or any(not isinstance(r,str) for r in rows) or sum(map(len,rows))>MAX_CHARS:raise ValueError('appendix input bound or type')
    return [' '.join(r.split()) for r in rows]
def dump(value):return json.dumps(value,ensure_ascii=False,separators=(',',':'))
def read(rows):
    rows=normalize(rows);out={'positions':{},'warnings':[]};used=len(dump(out))
    def warn(value):
        nonlocal used
        used+=len(dump(value))+bool(out['warnings'])
        if used>MAX_OUTPUT_CHARS:raise ValueError('appendix output bound')
        out['warnings'].append(value)
    indices=[i for i,r in enumerate(rows) if ''.join(r.upper().split()) in MARKERS]
    if len(indices)!=1:warn('missing or ambiguous coordinate appendix');return out
    start=indices[0];end=next((i for i in range(start+1,len(rows)) if re.match(r'^(?:AIP\b|AIRAC\b|AD 2\b)',rows[i])),len(rows))
    table={_TABLE_DATUM[r] for r in rows[start+1:end] if r in _TABLE_DATUM};document={_DOCUMENT_DATUM[r] for r in rows[:start] if r in _DOCUMENT_DATUM}
    if len(table)>1 or len(document)>1:raise ValueError('conflicting coordinate datum')
    datum=next(iter(table or document),None);candidates={};invalid=set()
    for row in rows[start+1:end]:
        if not row or row in ('Waypoint Coordinates','Waypoint','Coordinates','Identifier') or row in _TABLE_DATUM:continue
        match=_COORD.fullmatch(row);ident=match[1] if match else (m[1] if (m:=re.match(r'^([A-Z][A-Z0-9]{1,6})\b',row)) else None)
        try:
            if not match:raise ValueError('unread coordinate')
            position=_coordinate(match)
            if ident in candidates and candidates[ident]!=position:raise ValueError('conflicting coordinate')
            candidates[ident]=position
        except ValueError:
            if ident:invalid.add(ident)
            warn('unread coordinate row: '+row)
    if datum!='WGS84':warn('coordinate datum not established as WGS84; positions left unknown');return out
    for ident,position in candidates.items():
        if ident in invalid:continue
        used+=len(dump(ident))+1+len(dump(position))+bool(out['positions'])
        if used>MAX_OUTPUT_CHARS:raise ValueError('appendix output bound')
        out['positions'][ident]=position
    return out
