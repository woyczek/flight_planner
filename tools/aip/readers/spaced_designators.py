"""Pure ENR reading of spaced point tables; raw cells never escape read()."""

DECLARATION = {'contract': 'v1', 'note': 'spaced designated-point tables (a delivery of the user): no profile names it'}
import json
from aip import spaced_point_cells as cells
from aip import point_context as context
from aip.common import Refusal

FAMILY='spaced_designators'
MAX_PAGES=cells.MAX_PAGES
MAX_OUTPUT_CHARS=4000000

def identify(texts,profile):return cells.identify(texts,profile)

def read(texts,profile):
    raw=cells.read(texts,profile);datum,reference=context.datum(profile,raw['declaredDatum'])
    if datum is None:
        out={'points':[],'segments':[],'extra':[],'stats':{'points':0,'unjoined':0,'notes':raw['stats']['notes'],'unpositioned':raw['stats']['rows']}}
    else:
        out=cells.to_reading(raw,profile,datum=datum,datum_reference=reference);out['stats']['unpositioned']=0
        for p in out['points']:
            p['lat']=round(p['lat'],6);p['lon']=round(p['lon'],6)
    if len(json.dumps(out,ensure_ascii=False,separators=(',',':'),allow_nan=False))>MAX_OUTPUT_CHARS:raise Refusal('too-many-objects','spaced point reading bound')
    return out
