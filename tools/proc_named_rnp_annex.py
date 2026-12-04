"""Pure named-RNP coding plus its explicit same-page coordinate appendix.

No profile datum is guessed; no IO, registration, status or geometry policy.
"""
import json
import re
import proc_named_rnp as coding
from proc_rnp_star_rows import _coordinate

MAX_ROWS=2000
MAX_CHARS=200000
MAX_TABLES=32
MAX_LEGS=128
MAX_COORDINATES=2000
MAX_OUTPUT_CHARS=400000
_MARKERS=('WAYPOINTLIST','WAYPOINTSLIST')
_COORD=re.compile(r"^([A-Z][A-Z0-9]{1,6}) ([0-9]{2})\s*°\s*([0-9]{2})\s*[’'′]\s*([0-9]{2}(?:[.][0-9]{1,4})?)\s*[”\"″]\s*([NS])\s*[-–]?\s*([0-9]{3})\s*°\s*([0-9]{2})\s*[’'′]\s*([0-9]{2}(?:[.][0-9]{1,4})?)\s*[”\"″]\s*([EW])$")
_TABLE_DATUM={'Coordinates (WGS84)':'WGS84','Coordinates (ED50)':'ED50'}
_DOCUMENT_DATUM={'Datum WGS84':'WGS84','Datum ED50':'ED50'}

def _rows(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>MAX_ROWS or any(not isinstance(r,str) for r in rows) or sum(map(len,rows))>MAX_CHARS:raise ValueError('RNP annex input bound or type')
    return [' '.join(row.split()) for row in rows]

def _dump(value):return json.dumps(value,ensure_ascii=False,separators=(',',':'))

def detect(rows):
    try:rows=_rows(rows)
    except ValueError:return False
    return coding.detect(rows) and sum(''.join(r.upper().split()) in _MARKERS for r in rows)==1

def read(rows):
    from proc_reader_contract import Result
    rows=_rows(rows);budget=Result('APP',MAX_OUTPUT_CHARS);result=budget.value;append=budget.append;warn=budget.warn
    if not detect(rows):
        warn('unsupported named RNP with coordinate appendix')
        for row in rows:
            if (title:=coding._TITLE.fullmatch(row)):budget.refuse(title[1].upper()+' RWY '+title[2].upper()+((' via '+title[3].upper()) if title[3] else ''))
        return budget.finish()
    annex=next(i for i,row in enumerate(rows) if ''.join(row.upper().split()) in _MARKERS)
    titles=[(i,m) for i,row in enumerate(rows[:annex]) if (m:=coding._TITLE.fullmatch(row))]
    if len(titles)>MAX_TABLES:raise ValueError('RNP annex table bound')
    identities=[(m[1].upper(),m[2].upper(),(m[3] or '').upper()) for _,m in titles]
    if len(set(identities))!=len(identities):raise ValueError('RNP annex duplicate identity')
    annex_end=next((i for i in range(annex+1,len(rows)) if re.match(r'^(?:AIP\b|AIRAC\b|AD 2\b)',rows[i])),len(rows))
    table_datums={_TABLE_DATUM[r] for r in rows[annex+1:annex_end] if r in _TABLE_DATUM}
    document_datums={_DOCUMENT_DATUM[r] for r in rows[:annex] if r in _DOCUMENT_DATUM}
    if len(table_datums|document_datums)>1:raise ValueError('RNP annex conflicting datum')
    datum=next(iter(table_datums or document_datums),None)
    points={};invalid=set();count=0
    for row in rows[annex+1:annex_end]:
        if re.match(r'^(?:AIP\b|AIRAC\b|AD 2\b)',row):break
        if not row or row in ('Waypoint Coordinates','Waypoint','Identifier','Coordinates') or row in _TABLE_DATUM:continue
        count+=1
        if count>MAX_COORDINATES:raise ValueError('RNP annex coordinate bound')
        match=_COORD.fullmatch(row)
        ident=match[1] if match else (m[1] if (m:=re.match(r'^([A-Z][A-Z0-9]{1,6})\b',row)) else None)
        try:
            if not match:raise ValueError('unread coordinate')
            position=_coordinate(match)
            if ident in points and points[ident]!=position:raise ValueError('conflicting coordinate')
            points[ident]=position
        except ValueError:
            if ident:invalid.add(ident)
            warn('unread coordinate row: '+row)
    for ident in invalid:points.pop(ident,None)
    if datum!='WGS84':warn('coordinate datum not established as WGS84; positions left unknown')
    ends=[i-1 if rows[i-1]=='TABULAR DESCRIPTION' else i for i,_ in titles[1:]]+[len(rows)]
    for (start,title),end in zip(titles,ends):
        part=rows[start:end]
        if sum(bool(re.match(r'^[0-9]{3}\s',r)) for r in part)>MAX_LEGS:raise ValueError('RNP annex leg bound')
        parsed=coding.read(part)
        for warning in parsed['warnings']:warn(warning)
        for name in parsed.get('refused',[]):budget.refuse(name)
        for table in parsed['tables']:
            if len(table['legs'])>MAX_LEGS:raise ValueError('RNP annex leg bound')
            for leg,detail in zip(table['legs'],table['chart_data']['codingCells']):
                ident=leg['id'];position=points.get(ident) if datum=='WGS84' else None
                leg['lat'],leg['lon']=position if position else (None,None)
                if ident and position is None:warn(table['name']+': '+ident+' position unread')
                for field,target in [('publishedAltitude','alt'),('publishedSpeed','kt')]:
                    cell=detail[field]
                    if cell not in ('-','--') and leg[target] is None:warn(table['name']+': '+str(ident)+' unread '+target+' cell: '+cell)
                if detail['vpaTch']:warn(table['name']+': signed VPA interpretation unread')
            unread=table['partial']['unread']
            if datum=='WGS84':unread.remove('coordinate-datum')
            # This module consumes positions, not holding or minima printed nearby.
            for code in unread:warn(table['name']+': interpretation incomplete: '+code)
            append('tables',table)
    return budget.finish()
