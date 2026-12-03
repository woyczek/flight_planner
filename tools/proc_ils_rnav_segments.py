"""Pure RNAV-to-ILS and RNAV missed segments, retaining the uncoded final gap."""
import re
from proc_serial_coding import _rows, _header, _table

_TITLE=re.compile(r'^RNAV TO (ILS|LOC) APPROACH RWY\s*((?:0[1-9]|[12][0-9]|3[0-6])[LRC]?) TRANSITION$',re.I)
_MISSED='TRANSITIONTORNAVMISSEDAPPROACH'


def _sections(rows):
    initial=[(n,m) for n,row in enumerate(rows) if (m:=_TITLE.fullmatch(row))]
    missed=[n for n,row in enumerate(rows) if ''.join(row.upper().split())==_MISSED]
    if len(initial)!=1 or len(missed)!=1 or initial[0][0]>=missed[0]:raise ValueError('missing or ambiguous RNAV/ILS segment captions')
    n,title=initial[0];return n,title,missed[0]


def detect(rows):
    try:
        rows=_rows(rows);start,title,missed=_sections(rows)
        return _header(rows[start+1:missed]) and _header(rows[missed+1:])
    except ValueError:return False


def read(rows):
    result={'kind':'APP','tables':[],'warnings':[]}
    try:
        rows=_rows(rows);start,title,missed=_sections(rows)
        # _table shares only bounded typing and serial/column accounting.
        # No State-specific selection, acquisition or geometry is performed.
        nav,rw=title[1].upper(),title[2].upper()
        identity=[title[0],nav,rw,None]
        initial=_table(rows[start+1:missed],identity,navigation='RNAV 1')
        interrupted=_table(rows[missed+1:],identity,navigation='RNAV 1',first_terms=('CF','DF','TF','CA','VA'))
        if any((p['id'] or '').startswith('RW') for t in (initial,interrupted) for p in t['legs']):raise ValueError('runway point inside unsupported transition-only family')
        points=initial['legs']+interrupted['legs']
        for n,p in enumerate(points,1):
            p['seq']=n
            if n>len(initial['legs']):p['phase']='missed'
            if n==len(initial['legs'])+1:p['gap']=True
        table={'title':title[0],'kind':'APP','name':nav+' RWY '+rw,'runways':[rw],'transition':None,'legs':points,
               'chart_data':{'initialCoding':initial['chart_data'],'missedCoding':interrupted['chart_data'],'sourceRows':list(rows),
                             'uncodedFinal':{'betweenSegments':True,'geometryRead':False}},
               'partial':{'read':['RNAV-to-final-segment','RNAV-missed-segment','printed-course-distance-constraints'],
                          'unread':list(dict.fromkeys(['final-path']+initial['partial']['unread']+interrupted['partial']['unread']))}}
        result['tables'].append(table)
    except (ValueError,TypeError,KeyError,OverflowError) as e:result['warnings'].append(str(e))
    return result
