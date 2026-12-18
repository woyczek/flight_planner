"""Banc du portage Rust des règles RAD : enregistre chaque appel de rad_flight.evaluate pendant les vols de référence.
argv : tools, data, dossier de sortie, [--variants], [vols…]. Le dépôt n'est pas modifié : la fonction est remplacée par une enveloppe, dans ce processus seulement.

Pour chaque appel : les entrées (règles candidates AVANT l'appel, tronçons, terrains, instant, identifiants connus, niveau, points de limite…),
les sorties (le dictionnaire rendu, l'appréciation de chaque règle APRÈS l'appel, ce que rad_diagnostics a enregistré), le temps Python de l'appel,
et chaque rappel vers le moteur (airway, locate, volume_lookup) avec ses arguments et sa réponse : le Rust les rejoue depuis cette table.

Deux passes après une chauffe : la première ne mesure que le temps (sans diagnostics, comme en service), la seconde enregistre tout
(diagnostics allumés : ils coûtent un peu de temps, d'où la première passe). Un fichier JSON par vol.

--variants : chaque appel réel est aussi rejugé (après lui, sur des copies des règles et des tronçons) à d'autres instants (été, jour du
changement d'heure, autres mois pour les périodes d'AIRAC, nuit), à d'autres niveaux demandés (sur des limites FL105, FL195, FL245…),
avec le profil « naturel » inversé et avec des altitudes arrondies au millier de pieds (sur les limites des niveaux) : les vols de
référence n'ont qu'une date et qu'un niveau, ces variantes font passer les branches que la donnée réelle ne touche pas.
Elles sont rangées à part (`variants`) et n'entrent pas dans les temps."""
import sys, time, json, os
sys.path.insert(0, sys.argv[1])
import copy, datetime as dt
from route_engine import plan, rad_flight, rad_diagnostics, rad_geometry
D, OUT = sys.argv[2], sys.argv[3]
VARIANTS = '--variants' in sys.argv[4:]
base = dict(fl=350, mode='calculate', alternatives=True, proposals=True, sections=True, use_procedures=True, enable_fra=True, date='2026-12-18T10:00:00Z')
FLIGHTS = [('LFPG', 'LIRF', {}), ('LFBO', 'EDDF', {}), ('LFMN', 'EGLL', {}), ('LFRS', 'LFBD', {'fl': 190}), ('EGLL', 'KJFK', {'fl': 370})]
want = set(x for x in sys.argv[4:] if not x.startswith('--'))
orig = rad_flight.evaluate
LEG_KEYS = ('kind', 'via', 'source_zone', 'fra_area', 'procedure_id', 'altitude_start_ft', 'altitude_end_ft', 'natural_start_ft', 'natural_end_ft', 'time_start_min', 'time_end_min')
REC = None      # la passe d'enregistrement en cours (None : passe de temps seul)
TIMES = None    # la passe de temps : [(nombre de tronçons, nombre de candidates, secondes)]


def point(p):
    """Un bout de tronçon : son identifiant, sa position (si elle y est) et son repr Python (la signature des diagnostics le hache)."""
    out = dict(repr=repr(p))
    if isinstance(p, dict):
        for k in ('id', 'lat', 'lon'):
            if k in p: out[k] = p[k]
    return out


def leg_of(l):
    out = {k: l[k] for k in LEG_KEYS if k in l}
    out['start'], out['end'] = point(l.get('start')), point(l.get('end'))
    return out


def rule_index(rule):
    """Les règles sont rangées une fois par vol (leurs valeurs ne changent pas d'un appel à l'autre) ; l'appel ne garde que leur rang et leur appréciation."""
    key = (rule['sheet'], rule['row'], id(rule['values']))
    if key not in REC['ridx']:
        sheet = rule['sheet']
        h = rule.get('headers')
        if sheet not in REC['headers']: REC['headers'][sheet] = list(h) if h is not None else None
        elif REC['headers'][sheet] != (list(h) if h is not None else None): raise SystemExit('en-têtes différents pour une même feuille : ' + sheet)
        REC['keep'].append(rule['values'])
        REC['ridx'][key] = len(REC['rules'])
        REC['rules'].append(dict(sheet=sheet, row=rule['row'], id=rule['id'], change=rule.get('change'), values=list(rule['values'])))
    i = REC['ridx'][key]
    r = REC['rules'][i]
    if r['id'] != rule['id'] or r['change'] != rule.get('change'): raise SystemExit('règle changée entre deux appels')
    return i


def set_index(table, s):
    if s is None: return None
    f = frozenset(s)
    for i, x in enumerate(table):
        if x == f: return i
    table.append(f)
    return len(table) - 1


def record(rad, legs, dep, arr, when, candidates, known_ids, fl, airway, natural, locate, volume_lookup, border):
    """Un appel enregistré : ses entrées, ses rappels, ses sorties, son temps."""
    call = dict(dep=dep, arr=arr, when=when.isoformat(), when_naive=when.tzinfo is None, fl=fl, natural=natural,
                legs=[leg_of(l) for l in legs], cand=[[rule_index(c), c.get('assessment')] for c in candidates],
                has_airway=airway is not None, has_locate=locate is not None, has_lookup=volume_lookup is not None)
    if known_ids is None: call['known'] = None
    else:
        if REC['known_base'] is None: REC['known_base'] = frozenset(known_ids)
        kb = REC['known_base']
        call['known'] = dict(add=sorted(known_ids - kb), drop=sorted(kb - known_ids))
    call['border'] = set_index(REC['borders'], border)
    cb = dict(airway=[], locate={}, lookup=[], s=0.0)

    def air(name, p, q):
        t = time.perf_counter(); r = airway(name, p, q); cb['s'] += time.perf_counter() - t
        cb['airway'].append([name, p, q, None if r is None else [sorted(map(list, r[0])), sorted(map(list, r[1]))]])
        return r

    def loc(name):
        t = time.perf_counter(); r = locate(name); cb['s'] += time.perf_counter() - t
        cb['locate'][name] = [[x.get('lat'), x.get('lon')] for x in (r or [])] if r is not None else None
        return r

    def look(code, ctx):
        t = time.perf_counter(); r = volume_lookup(code, ctx); cb['s'] += time.perf_counter() - t
        cb['lookup'].append([code, json.loads(json.dumps(r, allow_nan=False))])
        return r
    with rad_diagnostics.capture() as state:
        t = time.perf_counter()
        try:
            r = orig(rad, legs, dep, arr, when, candidates, known_ids, fl, air if airway is not None else None, natural,
                     loc if locate is not None else None, look if volume_lookup is not None else None, border)
        except Exception as x:
            call.update(py_s=time.perf_counter() - t, cb_s=cb.pop('s'), cb=cb, out=dict(kind='raise', type=type(x).__name__, text=str(x)))
            return call, None, x
        call['py_s'] = time.perf_counter() - t
        diag = dict(signature=state.get('signature'), dropped=state.get('dropped'), rules=[[list(k), v] for k, v in (state.get('rules') or {}).items()]) if state else None
    call['cb_s'] = cb.pop('s')
    call['cb'] = cb
    call['out'] = dict(kind='ok', value=json.loads(json.dumps(r, allow_nan=False)), phases_order=list(r['phases']))
    call['after'] = [c.get('assessment') for c in candidates]
    call['diag'] = json.loads(json.dumps(diag, allow_nan=False))
    return call, r, None


def rounded(legs):
    """Les tronçons copiés, altitudes arrondies au millier de pieds : le profil tombe sur les limites des niveaux (FL250 = 25 000 ft)."""
    out = []
    for l in legs:
        l = dict(l)
        for k in ('altitude_start_ft', 'altitude_end_ft', 'natural_start_ft', 'natural_end_ft'):
            if isinstance(l.get(k), (int, float)) and not isinstance(l.get(k), bool): l[k] = round(l[k] / 1000) * 1000
        out.append(l)
    return out


def variants(when, fl, natural):
    """(nom, instant, niveau, naturel, arrondi) : d'autres instants et d'autres niveaux pour la même route."""
    d = lambda s: dt.datetime.fromisoformat(s)
    return [('été', d('2026-07-15T10:00:00'), fl, natural, False), ('changement d\'heure', d('2026-03-29T00:30:00'), fl, natural, False),
            ('octobre, FL195', d('2026-10-24T12:00:00'), 195, natural, False), ('avril de nuit, FL245', d('2026-04-12T23:30:00'), 245, not natural, False),
            ('février, FL105', d('2026-02-10T05:45:00'), 105, natural, False), ('novembre, FL285, naturel inversé', d('2026-11-20T21:10:00'), 285, not natural, False),
            ('altitudes arrondies', when, fl, natural, True), ('altitudes arrondies, été, FL250', d('2026-06-01T14:00:00'), 250, natural, True)]


def wrapped(rad, legs, dep, arr, when, candidates, known_ids=None, fl=None, airway=None, natural=False, locate=None, volume_lookup=None, border=None):
    if REC is None:
        t = time.perf_counter()
        r = orig(rad, legs, dep, arr, when, candidates, known_ids, fl, airway, natural, locate, volume_lookup, border)
        TIMES.append((len(legs), len(candidates), time.perf_counter() - t))
        return r
    if REC['rad'] is None:
        REC['rad'] = rad
        REC['groups'] = dict(rad.groups)
    elif REC['rad'] is not rad: raise SystemExit('deux classeurs RAD dans un même vol')
    before = [dict(c) for c in candidates] if VARIANTS else None
    call, r, x = record(rad, legs, dep, arr, when, candidates, known_ids, fl, airway, natural, locate, volume_lookup, border)
    REC['calls'].append(call)
    if x is not None: raise x
    for name, w, f, nat, rnd in variants(when, fl, natural) if VARIANTS else ():
        lookup = rad_geometry.VolumeLookup(volume_lookup.nav) if isinstance(volume_lookup, rad_geometry.VolumeLookup) else volume_lookup      # un chercheur neuf : celui de l'appel réel garde son budget
        v, _, _ = record(rad, rounded(legs) if rnd else [dict(l) for l in legs], dep, arr, w, [dict(c) for c in before], known_ids, f, airway, nat, locate, lookup, border)
        v['variant'] = name
        REC['variants'].append(v)
    return r


rad_flight.evaluate = wrapped
run = lambda dep, arr, more: plan.compute(dict(base, dep=dep, arr=arr, **more), D, D + '/route/rad.json.gz', D + '/route/fra.json.gz')
TIMES = []
run('LFPG', 'LIRF', {'fl': 330})      # la chauffe : le contexte (réseau, classeur RAD) est lu une fois
timing = {}
for dep, arr, more in FLIGHTS:      # passe 1 : le temps seul, sans diagnostics
    name = f'{dep}-{arr}'
    if want and name not in want: continue
    TIMES = []
    run(dep, arr, more)
    timing[name] = TIMES
for dep, arr, more in FLIGHTS:      # passe 2 : tout est enregistré
    name = f'{dep}-{arr}'
    if want and name not in want: continue
    REC = dict(rad=None, groups=None, ridx={}, rules=[], headers={}, keep=[], known_base=None, borders=[], calls=[], variants=[])
    t = time.perf_counter()
    run(dep, arr, more)
    total = time.perf_counter() - t
    t1 = timing[name]
    same = len(t1) == len(REC['calls']) and all(a == len(c['legs']) and b == len(c['cand']) for (a, b, _), c in zip(t1, REC['calls']))
    for (a, b, s), c in zip(t1, REC['calls']):
        c['py_plain_s'] = s if same else None
    json.dump(dict(flight=name, groups=REC['groups'], headers=REC['headers'], rules=REC['rules'], known_base=sorted(REC['known_base'] or ()),
                   borders=[sorted(b) for b in REC['borders']], calls=REC['calls'], variants=REC['variants'], plain_calls=len(t1), plain_s=sum(x[2] for x in t1), plain_paired=same),
              open(os.path.join(OUT, name + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, allow_nan=False)
    py = sum(c['py_s'] for c in REC['calls']); cbs = sum(c['cb_s'] for c in REC['calls'])
    print(name, 'calcul', round(total, 2), 's ; évaluations RAD', len(REC['calls']), 'en', round(py, 3), 's (dont rappels', round(cbs, 3), 's) ; sans diagnostics',
          round(sum(x[2] for x in t1), 3), 's', 'appariées' if same else 'NON appariées', '; variantes', len(REC['variants']), '; règles', len(REC['rules']), '; identifiants connus', len(REC['known_base'] or ()), flush=True)
