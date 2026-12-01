"""Published route permissions: the validation of the direction metadata of a segment (`dir`, `levelDirections`, `directionFloors`, `directionBands`), used by the deposit (`base_upload`) and the ENR readers.
The control of the cruising-level series, floors and bands by the route ENGINE is `airway_permissions.py` (SOG-0770: it orients each record by its source order, applies the floors and bands, checks the series on the plateaus of the profile); this module only validates the fields."""
import math
def valid_metadata(edge):
    """Reject malformed restrictions instead of dropping them and opening a leg."""
    def number(value):return type(value) in (int,float) and math.isfinite(value) and 0<=value<=100000
    for field in ('levelDirections','directionFloors','directionBands'):
        value=edge.get(field)
        if value is None:continue
        if edge.get('dir') not in ('F','B','FB') or not isinstance(value,dict) or not value:return False
        for direction,item in value.items():
            if direction not in ('F','B') or direction not in edge['dir']:return False
            if field=='levelDirections':
                if not isinstance(item,list) or not item or len(item)>2 or any(x not in ('odd','even') for x in item):return False
            elif field=='directionFloors':
                if not number(item):return False
            else:
                if not isinstance(item,dict) or not set(item)&{'lower','upper'} or set(item)-{'lower','upper','lowerExclusive','upperExclusive'}:return False
                if any(k in item and not number(item[k]) for k in ('lower','upper')):return False
                if any(k in item and type(item[k]) is not bool for k in ('lowerExclusive','upperExclusive')):return False
                if item.get('lower',0)>item.get('upper',100000):return False
        if field=='levelDirections' and any(d not in value for d in edge['dir']):return False
    return True
