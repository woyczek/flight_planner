"""READS: supplied compact ENR texts, optional bound PDF words/rules and parameters.
WRITES: none; returns JSON for data/sia/<zone>/<filename>.geojson assembly.
Canonical points with explicit datum, raw conditions and source conflicts.
"""

DECLARATION = {'contract': 'v1', 'note': 'compact ENR 4.4 points under an explicit datum (a delivery of the user): no profile names it'}
import re
from aip.common import Refusal
from aip import compact_designator_cells as cells
from aip import point_context
from aip_fact_budget import Budget

FAMILY='compact_designators'
READING=2
MAX_PAGES=cells.MAX_PAGES
MAX_OUTPUT_CHARS=16000000
_DMS=re.compile(r'^([0-9]{2,3})([0-9]{2})([0-9]{2}(?:[.,][0-9]{1,4})?)([NSEW])$',re.A)


def identify(texts,profile):return cells.identify(texts,profile)


def position(latitude,longitude,bounds):
    values=[]
    for raw,limit,digits in [(latitude,90,2),(longitude,180,3)]:
        m=_DMS.fullmatch(raw)
        if not m or len(m[1])!=digits or m[4] not in ('NS' if digits==2 else 'EW'):raise Refusal('bad-values','designator coordinate form')
        degrees,minutes,seconds=int(m[1]),int(m[2]),float(m[3].replace(',','.'))
        if degrees>limit or minutes>=60 or seconds>=60 or degrees==limit and (minutes or seconds):raise Refusal('bad-values','designator coordinate range')
        values.append((degrees+minutes/60+seconds/3600)*(-1 if m[4] in 'SW' else 1))
    if not bounds[0]<=values[0]<=bounds[1] or not bounds[2]<=values[1]<=bounds[3]:raise Refusal('bad-values','designator outside declared bounds')
    return tuple(values)


def read(texts,profile,*,native=None):
    box=point_context.bounds(profile);raw=cells.read(texts,profile);datum,ref=point_context.datum(profile,raw['printedDatum']);pool={};conflicts=set();duplicates=0
    layout=profile.get('layout') or {}
    marks=layout.get('amendmentMarks',None if layout.get('pageStyle')=='split-four' else 'none')
    if marks not in ('none','strike'):raise Refusal('bad-values','unknown point amendment grammar')
    evidence=None;kept=raw['rows']
    if marks=='strike':
        amendment_ref=layout.get('amendmentReference')
        if not isinstance(amendment_ref,str) or not amendment_ref.strip() or not point_context.REF.fullmatch(amendment_ref):raise Refusal('bad-values','published amendment reference required')
        from aip.point_amendments import mark
        evidence=mark(raw['rows'],native);kept=[raw['rows'][v['row']-1] for v in evidence['states'] if v['state']=='kept']
    for row in kept:
        loc=position(row['latitude'],row['longitude'],box);ident=row['id']
        if ident in pool:
            if pool[ident][0]!=loc:conflicts.add(ident)
            else:duplicates+=1;pool[ident][1].append(row)
        else:pool[ident]=[loc,[row]]
    for ident in conflicts:pool.pop(ident,None)
    stats={**raw['stats'],'conflicting_points':len(conflicts),'duplicates':duplicates,'unpositioned':0 if datum else len(pool),'points':len(pool) if datum else 0}
    if evidence is not None:
        stats.update(deleted_rows=evidence['stats']['deleted'],amendment_unread=evidence['stats']['unread'])
        stats['unread_rows']+=evidence['stats']['unread']
    try:
        budget=Budget(MAX_OUTPUT_CHARS);points=[]
        contexts={}
        for r in raw['context']:contexts.setdefault(r['page'],[]).append('ENR 4.4 p'+str(r['page'])+':'+str(r['line'])+' '+r['text'])
        if datum:
            for ident,(loc,occurrences) in pool.items():
                source='\n'.join('ENR 4.4 p'+str(r['page'])+':'+str(r['line'])+' '+r['text'] for occurrence in occurrences for r in occurrence['source'])
                pages=dict.fromkeys(occurrence['page'] for occurrence in occurrences)
                context='\n'.join(line for page in pages for line in contexts.get(page,[]))
                remarks='Datum '+datum+'; '+ref+'\n'+source+'\nENR 4.4 occurrence-page context\n'+context
                if evidence is not None:
                    remarks+='\nReader '+FAMILY+' '+str(READING)+' schema 1; cycle '+raw['identification']['latest']['date']+'; sha256 '+native['sha256']+'; amendment '+amendment_ref
                points.append(budget.object({'id':ident,'lat':round(loc[0],6),'lon':round(loc[1],6),'remarks':remarks}))
        return budget.finish(budget.object({'points':budget.array(points),'segments':[],'extra':[],'stats':stats}))
    except ValueError:raise Refusal('too-many-objects','designator canonical output bound') from None
