"""Published directional airway bounds and cruising series, independent of track.

F/B always refer to the source point order. This module reads no file. Metadata
uses the intake validator shared with the eAIP readers. Unread evidence is never
converted to a permission; absent legacy metadata retains legacy behaviour.
"""
import copy
import json
import math
from . import leg_alerts
from .directions import valid_metadata

FIELDS = ('levelDirections', 'directionFloors', 'directionBands')


def metadata(edge):
    if edge.get('levelDirections') is None and edge.get('directionFloors') is None and edge.get('directionBands') is None:
        return {}      # aucun des trois champs : valid_metadata dit vrai, et il n'y a rien à copier (la plupart des tronçons ; le même résultat, sans l'appel)
    try:
        valid = valid_metadata(edge)
    except (OverflowError, ValueError, TypeError, RecursionError):
        valid = False
    if not valid:
        return {'permission_error': True}
    return {key: copy.deepcopy(edge[key]) for key in FIELDS if edge.get(key) is not None}


_PLAIN = {d: json.dumps([d, {}], sort_keys=True) for d in ('F', 'B', 'FB', None)}      # la signature d'un tronçon sans permission publiée, par sens : le texte que json.dumps rendrait


def signature(edge):
    if edge.get('levelDirections') is None and edge.get('directionFloors') is None and edge.get('directionBands') is None:
        return _PLAIN[edge.get('dir') if edge.get('dir') in ('F', 'B', 'FB') else None]
    return json.dumps([edge.get('dir') if edge.get('dir') in ('F', 'B', 'FB') else None, metadata(edge)], sort_keys=True)


def number(value):
    return type(value) in (int, float) and -1000000 <= value <= 1000000 and math.isfinite(value)


def orient(edge, flow):
    if not any(edge.get(key) is not None for key in FIELDS) and not edge.get('permission_error'):
        return edge
    out = dict(edge, source_flow=flow)
    if edge.get('permission_error'):
        return out
    series = (edge.get('levelDirections') or {}).get(flow)
    if series:
        out['published_series'] = list(series)
    band = (edge.get('directionBands') or {}).get(flow) or {}
    lows = [v for v in (edge.get('lower'), (edge.get('directionFloors') or {}).get(flow),
                        band.get('lower')) if number(v)]
    highs = [v for v in (edge.get('upper'), band.get('upper')) if number(v)]
    # One-foot inward discretisation keeps exclusive published limits outside
    # the search's sub-foot comparison tolerance. It never opens the boundary.
    if 'lower' in band and band.get('lowerExclusive'):
        lows.append(band['lower'] + 1)
    if 'upper' in band and band.get('upperExclusive'):
        highs.append(band['upper'] - 1)
    if lows:
        out['lower'] = max(lows)
    if highs:
        out['upper'] = min(highs)
    # SOG-0779 : d'où vient la borne APPLIQUÉE : de la note du tronçon (plancher ou bande du sens) quand elle est plus serrée que la colonne, sinon de la colonne
    out['upper_from_note'] = bool(highs) and (not number(edge.get('upper')) or min(highs) < edge['upper'])
    out['lower_from_note'] = bool(lows) and (not number(edge.get('lower')) or max(lows) > edge['lower'])
    # SOG-0779 : l'UNITÉ PUBLIÉE de la borne appliquée : `ft` pour le plancher d'une note (une MEA, écrite en pieds), `fl` pour une borne de bande (un niveau), `col` pour la colonne du tableau (les lecteurs n'en gardent pas l'unité : la valeur est en pieds, rien n'est deviné)
    floor = (edge.get('directionFloors') or {}).get(flow)
    out['lower_kind'] = ('ft' if number(floor) and floor == max(lows) else 'fl') if out['lower_from_note'] else 'col'
    out['upper_kind'] = 'fl' if out['upper_from_note'] else 'col'
    return out


def series_ok(edge, feet):
    series = edge.get('published_series')
    if not series:
        return True
    if not number(feet) or feet > 41000:
        return None  # The source supplies labels, not the high-level sequence.
    if feet < 1000 or abs(feet / 1000 - round(feet / 1000)) > .000001:
        return False
    return ('odd' if round(feet / 1000) % 2 else 'even') in series


def cap(leg, cruise_ft):
    high, low = leg.get('upper'), leg.get('lower')
    if not number(high) or high >= cruise_ft:
        return None
    return max((ft for ft in range(1000, 41001, 1000) if (not number(low) or low <= ft) and ft <= high
                and series_ok(leg, ft) is True), default=None)


def prefer(graph, level):
    """For a typed route, prefer a published band admitting its filed level.

If no record admits it, keep the records so the profile can report the breach.
Only competing metadata-bearing records are selected; legacy graphs are intact.
"""
    if level is None:
        return graph
    for origin, edges in graph.items():
        groups = {}
        for target, edge in edges:
            groups.setdefault((target, edge.get('route')), []).append(edge)
        keep = {}
        for key, records in groups.items():
            if len(records) > 1 and any(any(r.get(f) is not None for f in FIELDS) for r in records):
                allowed = [r for r in records if not r.get('permission_error') and number(r.get('lower')) and number(r.get('upper'))
                           and r['lower'] <= level * 100 <= r['upper'] and series_ok(r, level * 100) is not False]
                if allowed:
                    keep[key] = {id(r) for r in allowed}
        if keep:
            graph[origin] = [(target, edge) for target, edge in edges if (target, edge.get('route')) not in keep
                             or id(edge) in keep[(target, edge.get('route'))]]
    return graph


def findings(legs, profile=None):
    if not any(l.get('published_series') or l.get('permission_error') for l in legs):
        return []
    points = (profile or {}).get('points') or []
    plateaus = [(a['distance_nm'], b['distance_nm'], a['altitude_ft']) for a, b in zip(points, points[1:])
                if abs(a['altitude_ft'] - b['altitude_ft']) < .1 and b['distance_nm'] - a['distance_nm'] > .001]
    out = []
    for leg in legs:
        values = {'via': leg.get('via'), 'from': (leg.get('start') or {}).get('id'), 'to': (leg.get('end') or {}).get('id')}
        if leg.get('permission_error'):
            out.append({'level': 'REVUE', 'code': 'airway_direction_metadata', 'unverifiable': True, 'values': values,
                        'text': f"Restrictions directionnelles illisibles : {values['via']} {values['from']}–{values['to']}."})
            continue
        a, b = leg.get('altitude_start_ft'), leg.get('altitude_end_ft')
        if not leg.get('published_series') or not number(a) or not number(b):
            continue
        levels = {ft for start, end, ft in plateaus if min(end, leg.get('distance_end_nm', 0)) - max(start, leg.get('distance_start_nm', 0)) > .001}
        if abs(a - b) < 1:
            levels.add(a)
        for feet in sorted(levels):
            allowed = series_ok(leg, feet)
            facts = dict(values, fl=feet / 100, series=', '.join(leg['published_series']))
            if allowed is True:
                continue
            if allowed is None:
                out.append({'level': 'REVUE', 'code': 'airway_series_unread', 'unverifiable': True, 'values': facts,
                            'text': f"Série de niveaux publiée non interprétée au FL{feet / 100:03g} : {values['via']} {values['from']}–{values['to']}."})
            else:
                text = f"Niveau FL{feet / 100:03g} hors de la série publiée ({facts['series']}) : {values['via']} {values['from']}–{values['to']}."
                leg['permission_errors'] = True
                leg['compatible'] = False
                out.append({'level': 'ERREUR', 'code': 'airway_published_series', 'unverifiable': False, 'values': facts, 'text': text})
                leg_alerts.add(leg, text, out[-1])
    return out


def record(w, a, b, nm, zone, cycle):
    """The edge of a source airway `w` between the nodes `a` and `b`: its bounds, its `dir` (SOG-0078), its length, its zone and cycle, and the published permissions that the record carries (`metadata`)."""
    meta = metadata(w)
    if any(w.get(k) is not None and not number(w.get(k)) for k in ('lower', 'upper')):      # SOG-0779 (Security) : une borne de la colonne qui n'est pas un nombre fini (1e400, un entier de 400 chiffres, un texte) n'ouvre rien : la même règle que pour les notes (K1031), la recherche est fermée et le contrôle d'une route écrite non vérifiable
        meta = {'permission_error': True}
    bound = lambda k: w.get(k) if number(w.get(k)) else None      # une borne qui n'est pas un nombre fini n'entre jamais dans un calcul du moteur (un entier de 400 chiffres fait lever OverflowError dans la recherche)
    return dict(a=a, b=b, route=w['route'], lower=bound('lower'), upper=bound('upper'), dir=w.get('dir'), nm=nm, zone=zone, source_cycle=cycle, **meta)


def directed(e, directed, admits):
    """`(from, to, edge)` for each direction in which the edge `e` is taken: a one-way segment (`dir` F or B, read in the source) only in its direction, both with no `dir` (a source that says nothing: a hypothesis of the simulation), each direction oriented by its own published permissions (`orient`) and kept when `admits(edge)` (the level of the search)."""
    out = []
    if not directed or e.get('dir') != 'B':
        f = orient(e, 'F')
        if f and admits(f):
            out.append((e['a'], e['b'], f))
    if not directed or e.get('dir') != 'F':
        b = orient(e, 'B')
        if b and admits(b):
            out.append((e['b'], e['a'], b))
    return out
