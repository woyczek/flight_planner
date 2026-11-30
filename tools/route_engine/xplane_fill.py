"""SOG-0748 : ce que le réseau de repli X-Plane (personnel, local) donne à un État qui A un réseau officiel mais sans SENS, et le fait « sens des voies » en trois listes. Fonctions pures, sans E/S, bibliothèque standard seulement (engine.py est au plafond I65 : la règle vit ici).

Règle (décision de l'ergonome, 30 nov. 2026) : le repli n'ajoute des tronçons qu'à une zone SANS réseau officiel (engine._xplane_overlay, inchangé) ; à une zone officielle il ne donne que le sens (`dir`) et les limites verticales (`lower`, `upper`) des tronçons officiels qui n'en ont pas, champ par champ, par ÉGALITÉ STRICTE (mêmes extrémités, même voie) : une valeur officielle n'est jamais remplacée, rien n'est déduit le long d'une voie découpée autrement, chaque valeur reprise dit sa source sur le tronçon (`dir_src`, `limits_src` = 'xplane')."""

NEAR = 0.1      # degrés : un identifiant de point n'est pas unique (homonymes) : les extrémités égales sont aussi voisines (6 NM) ; sinon ce n'est pas le même tronçon
FLIP = {'F': 'B', 'B': 'F', 'FB': 'FB'}
SENSES = ('F', 'B', 'FB')


def _near(p, q):
    return abs(p['lat'] - q['lat']) <= NEAR and abs(p['lon'] - q['lon']) <= NEAR


def _index(airways):
    """{ (identifiants des deux extrémités, voie) : [tronçons X-Plane] } ; un tronçon mal formé n'y est pas."""
    out = {}
    for w in airways if isinstance(airways, list) else []:
        try:
            a, b = w['a'], w['b']
            if isinstance(w['route'], str) and a['id'] != b['id'] and all(isinstance(x, (int, float)) for x in (a['lat'], a['lon'], b['lat'], b['lon'])):
                out.setdefault((frozenset((a['id'], b['id'])), w['route']), []).append(w)
        except (KeyError, TypeError):
            continue
    return out


def _alone(values):
    """La valeur si les tronçons égaux n'en donnent qu'une (et seulement des valeurs possibles) ; None s'ils se contredisent ou n'en donnent pas."""
    values = set(values)
    return values.pop() if len(values) == 1 else None


def fill(edges, nodes, airways):
    """Donne aux tronçons officiels `edges` (dicts du moteur : a, b, route, dir, lower, upper ; modifiés en place) le sens et les limites que les tronçons égaux de `airways` (le repli) portent, là où ils manquent. Rend { 'dir': n, 'limits': n, 'total': len(edges) } : les tronçons qui ont reçu un sens, ceux qui ont reçu une limite."""
    index = _index(airways)
    got = {'dir': 0, 'limits': 0, 'total': len(edges)}
    for e in edges:
        if e.get('src') == 'xplane' or (e.get('dir') in SENSES and e.get('lower') is not None and e.get('upper') is not None):
            continue
        a, b = nodes[e['a']], nodes[e['b']]
        senses, lowers, uppers = [], [], []
        for w in index.get((frozenset((a['id'], b['id'])), e.get('route')), []):
            if w['a']['id'] == a['id'] and _near(w['a'], a) and _near(w['b'], b):
                flip = False
            elif w['a']['id'] == b['id'] and _near(w['a'], b) and _near(w['b'], a):
                flip = True      # le même tronçon écrit dans l'autre sens : « F » du repli est « B » ici
            else:
                continue
            if w.get('dir') in SENSES:
                senses.append(FLIP[w['dir']] if flip else w['dir'])
            for field, bucket in (('lower', lowers), ('upper', uppers)):
                if isinstance(w.get(field), (int, float)) and 0 <= w[field] <= 99900:
                    bucket.append(w[field])
        if e.get('dir') not in SENSES and _alone(senses):
            e['dir'] = _alone(senses)
            e['dir_src'] = 'xplane'
            got['dir'] += 1
        took = False
        for field, bucket in (('lower', lowers), ('upper', uppers)):
            if e.get(field) is None and _alone(bucket) is not None:
                e[field] = _alone(bucket)
                took = True
        if took:
            e['limits_src'] = 'xplane'
            got['limits'] += 1
    return got


def direction_of(edges):
    """{ (zone, voie) : 'official' | 'fallback' | False } : le SENS de chaque voie, État par État ; « official » : au moins un tronçon de la voie porte un sens lu dans la base ; « fallback » : aucun, mais l'un d'eux en tient un du repli X-Plane (tronçon ajouté ou sens repris) ; False : aucun sens."""
    known = {}
    for e in edges:
        if e.get('zone') and e.get('route') and e.get('dir') in SENSES:
            k = (e['zone'], e['route'])
            known[k] = 'fallback' if (e.get('src') == 'xplane' or e.get('dir_src') == 'xplane') and known.get(k) != 'official' else 'official'
        elif e.get('zone') and e.get('route'):
            known.setdefault((e['zone'], e['route']), False)
    return known


def direction_fact(flown, known, state_of):
    """Le fait « sens des voies » de la route, STRUCTURÉ, sans phrase : [{ code: 'direction', known, fallback, unknown }] (États par leur préfixe OACI, triés) ; [] si la route ne prend aucune voie. `flown` : { zone : [voies prises] } ; `known` : direction_of. Par ÉTAT, le pire état de ses zones l'emporte : unknown, puis fallback, puis known."""
    worst = {}
    for zone, names in flown.items():
        values = [known.get((zone, n)) for n in names]
        rank = 2 if not all(values) else 1 if 'fallback' in values else 0
        s = state_of(zone)
        worst[s] = max(worst.get(s, 0), rank)
    pick = lambda r: sorted(s for s, v in worst.items() if v == r)
    return [{'code': 'direction', 'known': pick(0), 'fallback': pick(1), 'unknown': pick(2)}] if flown else []


def fill_zone(nav, zone, airways):
    """Appelée par engine.Nav._xplane_overlay pour chaque zone du réseau X-Plane : donne le sens et les limites aux tronçons OFFICIELS de la zone (voir `fill`) et dit les comptes dans l'entrée de couverture de la zone : `dir_from_xplane` (les tronçons officiels qui ont reçu un sens ; `segments` en est le total), `limits_from_xplane`. Rend ces comptes."""
    got = fill([e for e in nav.edges if e.get('zone') == zone and e.get('src') != 'xplane'], nav.nodes, airways)
    if got['dir'] or got['limits']:
        for c in nav.coverage:
            if c.get('zone') == zone and c.get('sources') != ['xplane']:
                c['dir_from_xplane'], c['limits_from_xplane'] = got['dir'], got['limits']
    return got
