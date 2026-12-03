"""Pure enrichment of conventional departure prose; never manufactures a path."""
import copy
import re
from proc_it_es import parse_es_prose


def _level(unit,value):
    number=int(value)*(100 if unit=='FL' else 1)
    if not 0<number<=100000:return None
    return {'value':number,'unit':'FT','publishedUnit':unit}


def read(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>10000 or any(not isinstance(r,str) for r in rows) or sum(map(len,rows))>1000000:
        return {'tables':[],'warnings':['invalid departure page'],'complete':False}
    parsed=parse_es_prose(rows);result=copy.deepcopy(parsed);result['complete']=False;result['sourceRows']=list(rows)
    codes=set(re.findall(r'\bAD 2[- .]([A-Z]{4})\b',' '.join(rows)));icao=next(iter(codes)) if len(codes)==1 else None
    for table in result['tables']:
        excerpt=table['chart_data']['bilingual_excerpt'];table['icao']=icao;table['complete']=False;table['status']='doubt';table['doubt']=['unresolved']
        facts={'climbGradients':[],'initialClearances':[],'pointLevels':[],'sourceExcerpt':excerpt}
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
                facts['climbGradients'].append(fact)
        for m in re.finditer(r'(?:Autorización inicial ATC a|AUTORIZACIÓN INICIAL ATC: Subir a) (FL)?([0-9]{2,5})(?: ft)?(?=[ .])',excerpt):
            if not m[1] and ' ft' not in m[0]:continue
            if _level('FL' if m[1] else 'FT',m[2]) is None:continue
            facts['initialClearances'].append({'level':_level('FL' if m[1] else 'FT',m[2]),'published':m[0],'scope':'initial-atc-clearance'})
        for m in re.finditer(r'\b([A-Z]{3,5})(?: \(IAF [A-Z]{4}\))? a (FL)?([0-9]{2,5})(?: ft)? o (superior|inferior)\b',excerpt):
            if not m[2] and ' ft' not in m[0]:continue
            if _level('FL' if m[2] else 'FT',m[3]) is None:continue
            facts['pointLevels'].append({'id':m[1],'constraint':{**_level('FL' if m[2] else 'FT',m[3]),'type':'min' if m[4]=='superior' else 'max'},'published':m[0]})
        table['chart_data']['departureConstraints']=facts
        table['partial']['unread']=list(dict.fromkeys(table['partial']['unread']+['unmatched-prose','general-conditional-speed-rule','obstacles','contingency-departure']))
        table['partial']['read']+=['published-climb-gradient-clauses','published-initial-clearance-clauses','published-intermediate-level-clauses']
    return result
