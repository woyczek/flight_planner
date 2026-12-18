"""Bounded source-volume resolution for RAD targets, without invented precision.

Exact published codes only. Profile-node samples locate candidates, not an
entire segment: absence of a hit never proves that the flight missed a volume.
No input currently certifies boundary accuracy, so resolution alone cannot
decide applicability or authorize a route. Missing clocks are not H24.
"""
import hashlib
from pathlib import Path
import re

import safe_json
from . import spaces as S

TYPES = frozenset(('FIR', 'UIR', 'FRA'))
MAX_CODES = 256
MAX_MATCHES = 16
MAX_LEGS = 400
MAX_NODE_SAMPLES = 8
MAX_VERTICES = 100000
MAX_POINT_WORK = 1000000
MAX_SHAPE_WORK = 1500000
MAX_SOURCE_BYTES = 128 * 1024 * 1024
MAX_SOURCE_FILES = 32
CODE = re.compile(r'[A-Z0-9]{2,12}')


def finite(value, low, high):
    # Bounds before float conversion also reject NaN, infinity and huge ints.
    return type(value) in (int, float) and low <= value <= high


def activity(row):
    hours, act, rem = row.get('hours'), row.get('act'), row.get('rem')
    if not isinstance(hours, list) or not 1 <= len(hours) <= 16 or any(not isinstance(s, str) or len(s) > 400 for s in hours):
        return 'unread', []
    if not isinstance(act, str) or len(act) > 400:
        return 'unread', list(hours)
    if isinstance(rem,list):
        if len(rem)>12 or any(not isinstance(s,str) or len(s)>400 for s in rem):return 'unread',list(hours)
        notes=any(s.strip() for s in rem)
    elif isinstance(rem,str) and len(rem)<=4000:notes=bool(rem.strip())
    else:return 'unread',list(hours)
    return ('h24' if hours == ['H24'] and not act.strip() and not notes else 'unread'), list(hours)


def shape(row, work):
    """Reject partial contours; distinguish malformed input from work limits."""
    rings=row.get('rings')
    if not isinstance(rings,list) or not 1<=len(rings)<=S.MAX_RINGS:
        return None,'incomplete-contour'
    if any(not isinstance(r,list) or not 3<=len(r)<=S.MAX_RING_POINTS for r in rings):
        return None,'incomplete-contour'
    count=sum(len(r) for r in rings)
    if count>MAX_VERTICES:
        return None,'contour-size-limit'
    if count>work[0]:
        return None,'geometry-work-budget'
    work[0]-=count
    for ring in rings:
        if any(not isinstance(p,(list,tuple)) or len(p)!=2 or not finite(p[0],-90,90) or not finite(p[1],-180,180) for p in ring):
            return None,'incomplete-contour'
    parsed=S.parse([row],TYPES)
    if len(parsed)!=1:return None,'incomplete-contour'
    datum_unknown=False
    for key in ('lower','upper'):
        value=row.get(key)
        if isinstance(value,str) and re.search(r'\b(?:AGL|ASFC|SFC|GND|GROUND)\b',value,re.I):
            parsed[0][key+'_ft']=None;datum_unknown=True
    return parsed[0],'vertical-datum-unread' if datum_unknown else ''


def node_samples(space,ctx,work):
    out=[];unread=0
    altitude=ctx.get('alt_nodes') or []
    legs=ctx.get('legs') or []
    limited=len(legs)>MAX_LEGS
    cost=sum(len(r) for r in space['rings'])
    for index,leg in enumerate(legs[:MAX_LEGS]):
        for offset,key in ((0,'start'),(1,'end')):
            node=leg.get(key) or {}
            lat,lon=node.get('lat'),node.get('lon')
            ft=altitude[index+offset] if index+offset<len(altitude) else None
            if not (finite(lat,-90,90) and finite(lon,-180,180) and finite(ft,-2000,100000)):
                unread+=1;continue
            if space['lower_ft'] is None or space['upper_ft'] is None:
                unread+=1;continue
            if cost>work[0]:return out,True,unread
            work[0]-=cost
            if S.covers(space,lat,lon,ft):
                out.append({'leg':index,'node':key,'id':node.get('id','')[:20] if isinstance(node.get('id'),str) else '','altitude_ft':ft})
                if len(out)>=MAX_NODE_SAMPLES:return out,True,unread
    return out,limited,unread


SHARED = None      # les fichiers d'espaces lus pendant UNE demande du moteur (plan.compute le pose, puis le retire) : { (chemin, taille, date, borne) : (taille lue, sha256, doc, raison) }.
SHARED_MAX_BYTES = 64 * 1024 * 1024      # revue de Sécurisation (R1) : au plus cette somme d'octets lus gardée par demande ; au-delà, un fichier est lu comme avant, sans être gardé
# Une demande juge la route principale, ses variantes et ses reprises : chaque jugement relisait et redécodait les mêmes airspaces.json (des centaines de
# fois). Jamais une mémoire du processus : rien ne survit à la demande ; les documents lus ne sont jamais modifiés (seulement lus par index et shape).


class VolumeLookup:
    """One lazy index per flight evaluation; never a process-wide data cache."""
    def __init__(self, nav):
        self.nav = nav
        self.prefixes = {}
        self.looked_up = 0
        self.point_work = [MAX_POINT_WORK]
        self.shape_work = [MAX_SHAPE_WORK]
        self.source_bytes = MAX_SOURCE_BYTES
        self.source_files = MAX_SOURCE_FILES
        self.limited_prefixes = set()

    def index(self, prefix):
        if prefix in self.prefixes:
            return self.prefixes[prefix]
        found = {}
        nav = self.nav
        shared = SHARED      # revue de Sécurisation (R2) : une seule lecture de la globale (plan.compute peut la remettre à None pendant ce temps)
        zones = sorted(z for z, p in (getattr(nav, 'zone_prefix', None) or {}).items()
                       if isinstance(z, str) and re.fullmatch(r'[a-z0-9_-]{1,24}', z) and p == prefix)
        for zone in zones[:16]:
            cycle = (getattr(nav, 'cycles', None) or {}).get(zone)
            if not isinstance(cycle, str) or not re.fullmatch(r'\d{4}-\d\d-\d\d', cycle):
                continue
            path = Path(nav.data_dir) / 'sia/base' / zone / cycle / 'airspaces.json'
            try:
                if not path.is_file() or path.stat().st_size > S.MAX_FILE_BYTES:
                    continue
                if self.source_files <= 0 or path.stat().st_size > self.source_bytes:
                    self.limited_prefixes.add(prefix);continue
                limit=min(S.MAX_FILE_BYTES,self.source_bytes)
                st = path.stat()
                key = (str(path), st.st_size, st.st_mtime_ns, limit)
                held = shared.get(key) if shared is not None else None
                if held is None:
                    with path.open('rb') as stream:
                        raw = stream.read(limit + 1)
                    held = (len(raw), None, None, None) if len(raw) > limit else (len(raw), hashlib.sha256(raw).hexdigest(), *safe_json.loads(raw.decode('utf-8-sig')))
                    if shared is not None and held[0] + sum(v[0] for v in shared.values()) <= SHARED_MAX_BYTES:
                        shared[key] = held
                size, digest, doc, why = held
                self.source_files -= 1      # les budgets de CETTE évaluation sont comptés comme si le fichier était relu (SHARED ne change que le coût)
                if size>limit:
                    self.source_bytes=0;self.limited_prefixes.add(prefix);continue
                self.source_bytes -= size
            except (OSError, UnicodeError, MemoryError):
                continue
            if why or not isinstance(doc, dict) or doc.get('kind') != 'airspaces' or doc.get('cycle') != cycle or doc.get('zone') != zone:
                continue
            rows = doc.get('data')
            if not isinstance(rows, list) or len(rows) > S.MAX_SPACES:
                continue
            source = {'zone': zone, 'cycle': cycle, 'sha256': digest}
            for row in rows:
                if not isinstance(row, dict) or not isinstance(row.get('type'), str) or row['type'] not in TYPES:
                    continue
                code = row.get('code')
                if not isinstance(code, str) or not CODE.fullmatch(code) or not code.startswith(prefix):
                    continue
                if code not in found and len(found) >= S.MAX_SPACES:
                    continue
                bucket = found.setdefault(code, [])
                if len(bucket) <= MAX_MATCHES:
                    bucket.append((row, source))
        self.prefixes[prefix] = found
        return found

    def codes(self, legs, dep, arr):
        """Select volume-only rules too, for the states of the flown data."""
        from .rad_flight import crossed_states
        out=set()
        for prefix in sorted(crossed_states(legs,dep,arr))[:16]:
            out.update(self.index(prefix))
        return out

    def __call__(self, code, ctx):
        self.looked_up += 1
        if self.looked_up > MAX_CODES or not isinstance(code, str) or not CODE.fullmatch(code):
            return {'code': code[:12] if isinstance(code,str) else '', 'status': 'unverifiable', 'reason': 'lookup-budget', 'matches': []}
        records = self.index(code[:2]).get(code, [])
        if not records:
            return {'code': code, 'status': 'unverifiable' if code[:2] in self.limited_prefixes else 'missing', 'reason': 'source-read-budget' if code[:2] in self.limited_prefixes else 'no-exact-published-code', 'matches': []}
        if len(records) > MAX_MATCHES:
            return {'code': code, 'status': 'unverifiable', 'reason': 'match-budget', 'matches': []}
        matches = []
        for row, source in records:
            sp, shape_reason = shape(row,self.shape_work)
            clock, hours = activity(row)
            reasons = ['boundary-accuracy-unqualified']
            if shape_reason:
                reasons.append(shape_reason)
            if sp is None or sp['lower_ft'] is None or sp['upper_ft'] is None or sp['lower_ft'] >= sp['upper_ft']:
                reasons.append('vertical-limits-unread')
            if clock != 'h24':
                reasons.append('activation-unread')
            samples,limited,unread=node_samples(sp,ctx,self.point_work) if sp else ([],True,0)
            matches.append({'source': source, 'name': row.get('name','')[:120] if isinstance(row.get('name'),str) else '', 'type': row['type'],
                            'hours': hours, 'activity': clock, 'reasons': reasons,
                            'vertices': sum(len(r) for r in sp['rings']) if sp else 0,
                            'lower_ft': sp['lower_ft'] if sp else None, 'upper_ft': sp['upper_ft'] if sp else None,
                            'profile_node_candidates': samples,
                            'profile_scan_limited': limited, 'unread_profile_nodes': unread,
                            'act': row.get('act')[:400] if isinstance(row.get('act'),str) else None,
                            'rem': row.get('rem')[:4000] if isinstance(row.get('rem'),str) else row.get('rem')[:12] if isinstance(row.get('rem'),list) and all(isinstance(s,str) and len(s)<=400 for s in row['rem']) else None})
        return {'code': code, 'status': 'unverifiable', 'reason': 'volume-found-not-qualified', 'matches': matches}


def candidates(rad, nav, legs, dep, arr, known_ids, used_routes):
    """The rules to judge for a flight and the lookup of the published volumes (moved out of engine.py: the volume codes of the crossed States join the known identifiers, the aliases of the routes flown join the routes). -> (lookup, candidates)"""
    from .rad_flight import aliases
    lookup = VolumeLookup(nav)
    return lookup, rad.candidates(dep, arr, known_ids | lookup.codes(legs, dep, arr), used_routes | {alias for name in used_routes for alias in aliases(name)})
