"""Pure named RNP approach coding rows, shared by every matching publication.

Return the proc_layouts table contract only. No acquisition, persistence,
coordinates from another source, selector decoding or geometry implementation.
"""
import re

from proc_serial_coding import MAX_ROWS, MAX_CHARS, _rows, _header, _table

_TITLE=re.compile(r'^(RNP(?: [A-Z])?) RWY\s*((?:0[1-9]|[12][0-9]|3[0-6])[LRC]?)\s*[-–]\s*Instrument Approach Procedure(?: via ([A-Z][A-Z0-9]{1,6}))?$',re.I)

def detect(rows):
    try:rows=_rows(rows)
    except ValueError:return False
    return any(_TITLE.fullmatch(r) for r in rows) and _header(rows)


MAX_OUTPUT_CHARS=1000000
MAX_TABLES=128

def read(rows):
    from proc_reader_contract import Result
    rows=_rows(rows);budget=Result('APP',MAX_OUTPUT_CHARS);result=budget.value
    titles=[(n,m) for n,row in enumerate(rows) if (m:=_TITLE.fullmatch(row))]
    if len(titles)>MAX_TABLES:raise ValueError('named RNP table bound')
    def name(title):return title[1].upper()+' RWY '+title[2].upper()+((' via '+title[3].upper()) if title[3] else '')
    if not detect(rows):
        budget.warn('unsupported named RNP coding layout')
        for start,title in titles:budget.refuse(name(title))
        return budget.finish()
    seen=set()
    for (start,title),end in zip(titles,[n for n,_ in titles[1:]]+[len(rows)]):
        key=(title[1].upper(),title[2].upper(),(title[3] or '').upper())
        if key in seen:
            result['tables']=[t for t in result['tables'] if (t['name'],t['transition'])!=(key[0]+' RWY '+key[1],key[2] or None)];budget.sync();budget.warn('ambiguous repeated named RNP branch');budget.refuse(name(title));continue
        seen.add(key)
        try:table=_table(rows[start+1:end],title,warning=budget.warn)
        except (ValueError,TypeError,KeyError,OverflowError):budget.warn(name(title)+': unread coding branch; no path retained');budget.refuse(name(title));continue
        budget.append('tables',table)
    return budget.finish()
