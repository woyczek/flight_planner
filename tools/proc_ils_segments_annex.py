"""Pure RNAV/ILS segments and their same-page DMS appendix; final remains a gap."""
import re
import proc_ils_rnav_segments as coding
import proc_appendix_positions as annex
MAX_ROWS=2000
MAX_CHARS=200000
MAX_LEGS=128
MAX_OUTPUT_CHARS=400000
def _rows(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>MAX_ROWS or any(not isinstance(r,str) for r in rows) or sum(map(len,rows))>MAX_CHARS:raise ValueError('ILS annex input bound or type')
    return [' '.join(r.split()) for r in rows]
def detect(rows):
    try:rows=_rows(rows)
    except ValueError:return False
    return coding.detect(rows) and sum(''.join(r.upper().split()) in annex.MARKERS for r in rows)==1
def read(rows):
    from proc_reader_contract import Result
    rows=_rows(rows);budget=Result('APP',MAX_OUTPUT_CHARS);out=budget.value;append=budget.append;warn=budget.warn
    if not detect(rows):
        warn('unsupported RNAV/ILS segments with coordinate appendix')
        for row in rows:
            if coding._TITLE.fullmatch(row):budget.refuse(row)
        return budget.finish()
    if sum(bool(re.match(r'^[0-9]{3}\s',r)) for r in rows)>MAX_LEGS:raise ValueError('ILS annex leg bound')
    coordinates=annex.read(rows)
    for warning in coordinates['warnings']:warn(warning)
    at=next(i for i,r in enumerate(rows) if ''.join(r.upper().split()) in annex.MARKERS)
    end=next((i for i in range(at+1,len(rows)) if re.match(r'^(?:AIP\b|AIRAC\b|AD 2\b)',rows[i])),len(rows))
    parsed=coding.read(rows[:end])
    for warning in parsed['warnings']:warn(warning)
    for name in parsed.get('refused',[]):budget.refuse(name)
    for table in parsed['tables']:
        details=table['chart_data']['initialCoding']['codingCells']+table['chart_data']['missedCoding']['codingCells']
        if len(details)!=len(table['legs']):raise ValueError('ILS annex leg accounting')
        for leg,detail in zip(table['legs'],details):
            ident=leg['id'];position=coordinates['positions'].get(ident)
            leg['lat'],leg['lon']=position if position else (None,None)
            if ident and position is None:warn(table['name']+': '+ident+' position unread')
            for field,target in [('publishedAltitude','alt'),('publishedSpeed','kt')]:
                cell=detail[field]
                if cell not in ('-','--') and leg[target] is None:warn(table['name']+': '+str(ident)+' unread '+target+' cell: '+cell)
            if detail['vpaTch']:warn(table['name']+': signed VPA interpretation unread')
        if coordinates['positions']:
            table['partial']['unread']=[c for c in table['partial']['unread'] if c!='coordinate-datum']
        for code in table['partial']['unread']:warn(table['name']+': interpretation incomplete: '+code)
        append('tables',table)
    return budget.finish()
