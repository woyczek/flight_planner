"""Pure bounded point-family layout facts; no inherited datum is guessed."""
import math,re
from aip.common import Refusal

LAT=re.compile(r'^([0-9]{2})([0-9]{2})([0-9]{2}(?:[.][0-9]{1,3})?)([NS])$')
LON=re.compile(r'^([0-9]{3})([0-9]{2})([0-9]{2}(?:[.][0-9]{1,3})?)([EW])$')
REF=re.compile(r"^[A-Za-z0-9 _.,:()'+-]{1,120}$")

def fail(reason,text):raise Refusal(reason,text)

def bounds(profile):
    if not isinstance(profile,dict) or not isinstance(profile.get('layout'),dict):fail('bad-values','point layout required')
    box=profile['layout'].get('bounds')
    if not isinstance(box,list) or len(box)!=4 or any(type(v) not in (int,float) or not (-90 if k<2 else -180)<=v<=(90 if k<2 else 180) or not math.isfinite(v) for k,v in enumerate(box)) or box[0]>=box[1] or box[2]>=box[3]:fail('bad-values','point bounds required')
    return box

def datum(profile,printed=None):
    """Consume explicit family layout facts, not an aerodrome/file-name default.

    The coordinator must verify the declared source fact and reference at intake.
    These keys do not build a general cross-document datum transport.
    """
    bounds(profile);layout=profile['layout'];value=layout.get('coordinateDatum');ref=layout.get('datumReference')
    if value not in (None,'WGS84','ED50') or printed not in (None,'WGS84','ED50'):fail('bad-values','unsupported datum fact')
    if value is not None and (not isinstance(ref,str) or not REF.fullmatch(ref) or not ref.strip()):fail('bad-values','referenced datum fact required')
    if value is None and ref is not None:fail('bad-values','datum reference without datum')
    if value and printed and value!=printed:fail('bad-values','printed datum conflicts with source fact')
    actual=printed or value
    if actual not in (None,'WGS84'):fail('bad-values','datum transformation unsupported')
    return (actual,ref or 'Printed ENR 4.4 datum') if actual else (None,None)

def position(lat,lon,box):
    values=[]
    for value,pattern,limit in [(lat,LAT,90),(lon,LON,180)]:
        m=pattern.fullmatch(value)
        if not m:fail('bad-values','unread point DMS')
        d,minute,second=int(m[1]),int(m[2]),float(m[3])
        if d>limit or minute>=60 or second>=60 or d==limit and (minute or second):fail('bad-values','invalid point DMS range')
        values.append((d+minute/60+second/3600)*(-1 if m[4] in 'SW' else 1))
    if not box[0]<=values[0]<=box[1] or not box[2]<=values[1]<=box[3]:fail('bad-values','point outside source bounds')
    return [round(v,6) for v in values]
