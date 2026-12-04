"""Bound a reader leg using the common writer's JSON notation for UNL."""
import json,math
from aip.common import Refusal

def segment_size(segment):
    value=dict(segment)
    for key in ('lower','upper'):
        if type(value.get(key)) is float and value[key]==math.inf:value[key]='UNL'
    try:return len(json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False))
    except (ValueError,TypeError,RecursionError):raise Refusal('bad-values','leg contains a value outside finite JSON and published UNL') from None
