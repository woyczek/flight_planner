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


def read(rows):
    result={'kind':'APP','tables':[],'warnings':[]}
    try:rows=_rows(rows)
    except ValueError as e:result['warnings'].append(str(e));return result
    titles=[(n,m) for n,row in enumerate(rows) if (m:=_TITLE.fullmatch(row))]
    if not detect(rows):result['warnings'].append('unsupported named RNP coding layout');return result
    seen=set()
    for (start,title),end in zip(titles,[n for n,_ in titles[1:]]+[len(rows)]):
        key=(title[1].upper(),title[2].upper(),(title[3] or '').upper())
        if key in seen:result['warnings'].append('ambiguous repeated named RNP branch');result['tables']=[t for t in result['tables'] if (t['name'],t['transition'])!=(key[0]+' RWY '+key[1],key[2] or None)];continue
        seen.add(key)
        try:result['tables'].append(_table(rows[start+1:end],title))
        except (ValueError,TypeError,KeyError,OverflowError) as e:result['warnings'].append('RNP '+title[2]+': '+str(e))
    return result
