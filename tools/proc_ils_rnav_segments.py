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


MAX_OUTPUT_CHARS=1000000

def read(rows):
    from proc_reader_contract import Result
    rows=_rows(rows);budget=Result('APP',MAX_OUTPUT_CHARS);result=budget.value
    try:start,title,missed=_sections(rows)
    except ValueError:
        budget.warn('unsupported RNAV/ILS segment captions')
        for row in rows:
            if _TITLE.fullmatch(row):budget.refuse(row)
        return budget.finish()
    try:
        nav,rw=title[1].upper(),title[2].upper();identity=[title[0],nav,rw,None]
        initial=_table(rows[start+1:missed],identity,navigation='RNAV 1',warning=budget.warn)
        interrupted=_table(rows[missed+1:],identity,navigation='RNAV 1',first_terms=('CF','DF','TF','CA','VA'),warning=budget.warn)
        if any((p['id'] or '').startswith('RW') for t in (initial,interrupted) for p in t['legs']):raise ValueError('unsupported runway point')
        points=initial['legs']+interrupted['legs']
        for n,p in enumerate(points,1):
            if n>len(initial['legs']):p['phase']='missed'
            if n==len(initial['legs'])+1:p['gap']=True
        table={'title':title[0],'kind':'APP','name':nav+' RWY '+rw,'runways':[rw],'transition':None,'legs':points,
               'chart_data':{'initialCoding':initial['chart_data'],'missedCoding':interrupted['chart_data'],'sourceRows':list(rows),
                             'uncodedFinal':{'betweenSegments':True,'geometryRead':False}},
               'partial':{'read':['RNAV-to-final-segment','RNAV-missed-segment','printed-course-distance-constraints'],
                          'unread':list(dict.fromkeys(['final-path']+initial['partial']['unread']+interrupted['partial']['unread']))}}
    except (ValueError,TypeError,KeyError,OverflowError):
        budget.warn('RNAV/ILS coding branch unread; no path retained');budget.refuse(title[0]);return budget.finish()
    budget.append('tables',table);return budget.finish()
