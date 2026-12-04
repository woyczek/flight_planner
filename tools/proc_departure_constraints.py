"""Pure enrichment of conventional departure prose; never manufactures a path."""
import copy
import re
from proc_it_es import parse_es_prose
from proc_reader_contract import Result,dump
MAX_ROWS=10000
MAX_CHARS=1000000
MAX_OUTPUT_CHARS=1000000
MAX_TABLES=128
_HEADER=re.compile(r'^SALIDA\s+[A-ZÁÉÍÓÚÑ ]+\s+\(([A-Z]{3,5})(\d[A-Z])\)')
_RUNWAY=re.compile(r'\bPISTA\s+(\d{2}[LRC]?)\b')


def _level(unit,value):
    number=int(value)*(100 if unit=='FL' else 1)
    if not 0<number<=100000:return None
    return {'value':number,'unit':'FT','publishedUnit':unit}


def read(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>MAX_ROWS or any(not isinstance(r,str) for r in rows) or sum(map(len,rows))>MAX_CHARS:
        raise ValueError('departure input bound or type')
    has_runway=False;headers=0
    for raw in rows:
        row=' '.join(raw.split())
        if _RUNWAY.search(row):has_runway=True
        if has_runway and _HEADER.match(row):
            headers+=1
            if headers>MAX_TABLES:raise ValueError('departure table bound')
    parsed=parse_es_prose(rows);budget=Result('SID',MAX_OUTPUT_CHARS)
    if len(parsed['tables'])>MAX_TABLES:raise ValueError('departure table bound')
    for warning in parsed['warnings']:budget.warn(warning)
    for original in parsed['tables']:
        table=copy.deepcopy(original)
        for leg in table['legs']:leg.pop('seq',None)
        excerpt=table['chart_data']['bilingual_excerpt']
        facts={'climbGradients':[],'initialClearances':[],'pointLevels':[]};fact_size=0
        def add_fact(key,value):
            nonlocal fact_size
            fact_size+=len(dump(value))+bool(facts[key])
            if fact_size>MAX_OUTPUT_CHARS:raise ValueError('departure fact output bound')
            facts[key].append(value)
        # Match complete published Spanish clauses. English columns, approximate
        # token repairs and truncated/conditional clauses never supply values.
        patterns=[(r'Pendiente mínima de ascenso ([0-9](?:\.[0-9]{1,2})?)% hasta (FL)?([0-9]{2,5})(?: ft)?\.', 'to-level'),
                  (r'Pendiente mínima de ascenso ([0-9](?:\.[0-9]{1,2})?)% desde ([0-9]{3,5}) ft hasta ([A-Z]{3,5})\.', 'level-to-point')]
        for pattern,kind in patterns:
            for m in re.finditer(pattern,excerpt):
                if kind=='to-level' and not m[2] and ' ft' not in m[0]:continue
                pct=float(m[1])
                if not 0<pct<=20:continue
                fact={'percent':pct,'scope':kind,'published':m[0]}
                if kind=='to-level':fact['toLevel']=_level('FL' if m[2] else 'FT',m[3])
                else:fact.update(fromLevel=_level('FT',m[2]),toPoint=m[3])
                if any(v is None for v in fact.values()):continue
                fact_value=fact
                add_fact('climbGradients',fact_value)
        for m in re.finditer(r'(?:Autorización inicial ATC a|AUTORIZACIÓN INICIAL ATC: Subir a) (FL)?([0-9]{2,5})(?: ft)?(?=[ .])',excerpt):
            if not m[1] and ' ft' not in m[0]:continue
            if _level('FL' if m[1] else 'FT',m[2]) is None:continue
            add_fact('initialClearances',{'level':_level('FL' if m[1] else 'FT',m[2]),'published':m[0],'scope':'initial-atc-clearance'})
        for m in re.finditer(r'\b([A-Z]{3,5})(?: \(IAF [A-Z]{4}\))? a (FL)?([0-9]{2,5})(?: ft)? o (superior|inferior)\b',excerpt):
            if not m[2] and ' ft' not in m[0]:continue
            if _level('FL' if m[2] else 'FT',m[3]) is None:continue
            add_fact('pointLevels',{'id':m[1],'constraint':{**_level('FL' if m[2] else 'FT',m[3]),'type':'min' if m[4]=='superior' else 'max'},'published':m[0]})
        table['chart_data']['departureConstraints']=facts
        table['partial']['unread']=list(dict.fromkeys(table['partial']['unread']+['unmatched-prose','general-conditional-speed-rule','obstacles','contingency-departure']))
        table['partial']['read']+=['published-climb-gradient-clauses','published-initial-clearance-clauses','published-intermediate-level-clauses']
        budget.warn(table['name']+': prose retained; unmatched and conditional constraints remain unread')
        budget.append('tables',table)
    return budget.finish()
