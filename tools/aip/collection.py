"""A national set made of the documents of its routes (SOG-0741, the delivery of the user: `layout.atomicCollection`, Finland): pure, bounded, nothing read from a file, no network.

A COLLECTION is one State source whose documents are the pieces of ONE set: one PDF per route. Each piece is read by its family as usual (`aip.common.convert`); this module decides WHICH pieces make the set and merges them:
- per route, the piece with the most recent date that is not after the day of the assembly (decision of the ergonomist, 30 Nov 2026: the UNION of the routes, each at its own date); the older pieces of the route are REPLACED and named; a piece dated after the day is not installed and is named; the same route, the same date and two hashes keep one piece if the legs read are equal, otherwise the route is dropped and named (as a point in conflict);
- a point that two pieces place differently is removed with every leg that ends on it, counted;
- the set takes `{amendment}` = the most recent printed date of the pieces kept (never after the day), `{deposit}` = the day of the assembly.
The freshness of a piece is NOT proved: a piece taken before a more recent amendment of ITS route does not show (said in DECISIONS)."""
import copy
import datetime
import hashlib
import json

MAX_PIECES = 120      # pieces of one collection (Finland: 28)
POINT_EPS = 0.0001      # degrees (about 10 m): two positions of the same identity that differ by more are in conflict
MAX_NOTES = 400
PHRASES = {      # the sentences of the assembly, in the four languages, with their tokens ({voie}: the route, {ancien} and {nouveau}: the dates of the two pieces, {date}: the date of the piece): the screen resolves them
    'replaced': ('{voie} : pièce du {ancien} remplacée par celle du {nouveau}.', '{voie}: piece of {ancien} replaced by the one of {nouveau}.',
                 '{voie}: Teil vom {ancien} durch das vom {nouveau} ersetzt.', '{voie}: pieza del {ancien} sustituida por la del {nouveau}.'),
    'future': ('{voie} : en vigueur le {date} seulement ; non installée.', '{voie}: in force on {date} only; not installed.',
               '{voie}: erst am {date} gültig; nicht installiert.', '{voie}: en vigor solo el {date}; no instalada.'),
    'conflict': ('{voie} : deux pièces du {date} qui ne se lisent pas pareil ; voie écartée.', '{voie}: two pieces of {date} that do not read the same; route left out.',
                 '{voie}: zwei Teile vom {date}, die sich nicht gleich lesen; Strecke ausgelassen.', '{voie}: dos piezas del {date} que no se leen igual; ruta descartada.'),
}


def day_of(value):
    return value if isinstance(value, datetime.date) else datetime.date.fromisoformat(str(value))


def select(pieces, today):
    """Which pieces make the set. `pieces`: [{ sha, route, date }] (date: the most recent printed date of the piece). Returns { chosen: { route: [pieces at the best date] }, replaced: [{ route, old, new, sha }], future: [{ route, date, sha }] }. The notes are bounded."""
    today = day_of(today)
    by_route = {}
    for piece in pieces:
        by_route.setdefault(piece['route'], []).append(piece)
    chosen, replaced, future = {}, [], []
    for route in sorted(by_route):
        eligible = [p for p in by_route[route] if day_of(p['date']) <= today]
        future += [{'route': route, 'date': day_of(p['date']).isoformat(), 'sha': p['sha']} for p in by_route[route] if day_of(p['date']) > today]
        if not eligible:
            continue
        best = max(day_of(p['date']) for p in eligible)
        chosen[route] = sorted((p for p in eligible if day_of(p['date']) == best), key=lambda p: p['sha'])
        replaced += [{'route': route, 'old': day_of(p['date']).isoformat(), 'new': best.isoformat(), 'sha': p['sha']} for p in eligible if day_of(p['date']) < best]
    return {'chosen': chosen, 'replaced': replaced[:MAX_NOTES], 'future': future[:MAX_NOTES]}


def _legs(geojson):
    return [f['properties'] for f in geojson['features'] if f['properties'].get('sog') == 'airway']


def _fingerprint(geojson):
    """The legs read, as a comparable value: two readings of the same route are equal when their legs are."""
    return sorted(json.dumps({k: v for k, v in p.items() if k != 'directionEvidence'}, sort_keys=True) for p in _legs(geojson))


def merge(chosen, converted, deposit, pieces_pages=None):
    """The set. `chosen`: { route: [pieces] } from `select`; `converted`: { sha: GeoJSON of the piece } (the pieces of `chosen` that were read). Returns { geojson, routes, left_out: [{ route, date }], points_in_conflict: [id], legs_removed, pieces: [sha], amendment: date } ; geojson None when nothing is left."""
    deposit = day_of(deposit)
    kept, left_out = {}, []
    for route in sorted(chosen):
        pieces = [p for p in chosen[route] if p['sha'] in converted]
        if not pieces:
            continue
        prints = {json.dumps(_fingerprint(converted[p['sha']])) for p in pieces}
        if len(prints) > 1:
            left_out.append({'route': route, 'date': day_of(pieces[0]['date']).isoformat()})
            continue
        kept[route] = pieces[0]      # equal readings: the smallest hash
    where, conflicts = {}, set()
    for route in sorted(kept):
        for f in converted[kept[route]['sha']]['features']:
            p = f['properties']
            if p.get('sog') != 'point':
                continue
            at = f['geometry']['coordinates']
            seen = where.setdefault(p['id'], at)
            if abs(seen[0] - at[0]) > POINT_EPS or abs(seen[1] - at[1]) > POINT_EPS:
                conflicts.add(p['id'])
    features, written, removed = [], set(), 0
    for route in sorted(kept):
        for f in converted[kept[route]['sha']]['features']:
            p = f['properties']
            if p.get('sog') == 'point':
                if p['id'] in conflicts or p['id'] in written:
                    continue
                written.add(p['id'])
            elif p.get('sog') == 'airway' and (p.get('a') in conflicts or p.get('b') in conflicts):
                removed += 1
                continue
            features.append(copy.deepcopy(f))
    if not kept or not any(f['properties'].get('sog') == 'airway' for f in features):
        return {'geojson': None, 'routes': [], 'left_out': left_out, 'points_in_conflict': sorted(conflicts), 'legs_removed': removed, 'pieces': [], 'amendment': None}
    newest = max(kept.values(), key=lambda p: (day_of(p['date']), p['sha']))
    first = converted[newest['sha']]
    g = {k: copy.deepcopy(v) for k, v in first.items() if k not in ('features', 'skipped', 'amendment', 'deposited', 'directionAudit', 'issue', 'routes', 'pdfSha256')}
    g['features'] = features
    g['issue'] = day_of(newest['date']).isoformat()
    g['deposited'] = deposit.isoformat()
    g['routes'] = sorted({f['properties']['route'] for f in features if f['properties'].get('sog') == 'airway'})
    pages = sum((pieces_pages or {}).get(p['sha'], 0) for p in kept.values())
    g['amendment'] = dict(first.get('amendment') or {}, date=day_of(newest['date']).isoformat(), pages=pages or sum((converted[p['sha']].get('amendment') or {}).get('pages', 0) for p in kept.values()))
    skipped = {}
    for p in kept.values():
        for k, v in (converted[p['sha']].get('skipped') or {}).items():
            if k != 'requires_collection' and isinstance(v, int) and not isinstance(v, bool):
                skipped[k] = skipped.get(k, 0) + v
    skipped.setdefault('unjoined', 0)
    skipped['conflicting_points'] = skipped.get('conflicting_points', 0) + len(conflicts)
    skipped['legs_removed'] = removed
    g['skipped'] = skipped
    audits = [converted[p['sha']].get('directionAudit') for p in kept.values() if converted[p['sha']].get('directionAudit')]
    if audits:
        legs = [f['properties'] for f in features if f['properties'].get('sog') == 'airway']
        known = sum(1 for p in legs if p.get('dir') in ('F', 'B', 'FB'))
        g['directionAudit'] = {'required': True, 'complete': known == len(legs), 'known': known, 'unknown': len(legs) - known,
                               'unread': [u for a in audits for u in (a.get('unread') or [])][:200]}
    digest = hashlib.sha256(''.join(sorted(p['sha'] for p in kept.values())).encode('ascii')).hexdigest()
    g['collection'] = {'pieces': len(kept), 'sha256': digest}
    return {'geojson': g, 'routes': g['routes'], 'left_out': left_out, 'points_in_conflict': sorted(conflicts), 'legs_removed': removed,
            'pieces': sorted(p['sha'] for p in kept.values()), 'amendment': day_of(newest['date'])}
