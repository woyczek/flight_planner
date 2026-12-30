"""SOG-0748 : ce que le réseau de repli X-Plane (personnel, local) donne à un État qui A un réseau officiel mais sans SENS, et le fait « sens des voies » en trois listes. Fonctions pures, sans E/S, bibliothèque standard seulement (engine.py est au plafond I65 : la règle vit ici).

Règle (décision de l'ergonome, 30 nov. 2026) : le repli n'ajoute des tronçons qu'à une zone SANS réseau officiel (engine._xplane_overlay, inchangé) ; à une zone officielle il ne donne que le sens (`dir`) et les limites verticales (`lower`, `upper`) des tronçons officiels qui n'en ont pas, champ par champ, par ÉGALITÉ STRICTE (mêmes extrémités, même voie) : une valeur officielle n'est jamais remplacée, rien n'est déduit le long d'une voie découpée autrement, chaque valeur reprise dit sa source sur le tronçon (`dir_src`, `limits_src` = 'xplane')."""

NEAR = 0.1      # degrés : un identifiant de point n'est pas unique (homonymes) : les extrémités égales sont aussi voisines (6 NM) ; sinon ce n'est pas le même tronçon
FLIP = {'F': 'B', 'B': 'F', 'FB': 'FB'}
SENSES = ('F', 'B', 'FB')


def _coords(*values):
    """Vrai si chaque valeur est un nombre qui peut être une latitude ou une longitude (le fichier vient de data/ : ni booléen, ni NaN, ni entier géant qui ferait déborder la soustraction)."""
    return all(isinstance(x, (int, float)) and not isinstance(x, bool) and -360 <= x <= 360 for x in values)


def _near(p, q):
    return abs(p['lat'] - q['lat']) <= NEAR and abs(p['lon'] - q['lon']) <= NEAR


def _index(airways):
    """{ (identifiants des deux extrémités, voie) : [tronçons X-Plane] } ; un tronçon mal formé n'y est pas."""
    out = {}
    for w in airways if isinstance(airways, list) else []:
        try:
            a, b = w['a'], w['b']
            if isinstance(w['route'], str) and isinstance(a['id'], str) and isinstance(b['id'], str) and a['id'] != b['id'] and _coords(a['lat'], a['lon'], b['lat'], b['lon']):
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


GENERIC_UPPER = 99900      # le plafond que le fichier d'X-Plane peut dire (FL999) : une borne « générique », jamais une contradiction ; le plancher générique est 0
TOLERANCE = 100            # pieds : un niveau de vol, l'arrondi d'une conversion de mètres (les deux côtés sont en pieds)
MAX_LINES = 200000


def _bound(w, field):
    """La borne `field` d'un tronçon en pieds, ou None si elle n'est pas un nombre possible."""
    v = w.get(field)
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= GENERIC_UPPER else None


def _shown(v):
    return '-' if v is None else str(int(v)) if float(v).is_integer() else str(round(v, 1))


def _limits_text(lower, upper):
    return 'lower=' + _shown(lower) + ' upper=' + _shown(upper)


def differential(official, xplane, limit=MAX_LINES):
    """Le DIFFÉRENTIEL des voies (30 déc. 2026, l'ergonome) : de deux listes de tronçons de la forme de airways.json (`route`, `a`, `b` avec `id`/`lat`/`lon`, `dir`, `lower`, `upper`), ce que le lecteur de l'AIP n'a pas donné et qu'X-Plane a, et ce où les deux se contredisent. Rend { total, noDirection, matched, lines, counts, truncated } ; `lines` : [voie, de, à, code, officiel, X-Plane] triées, au plus `limit` ; `counts` : le compte de chaque code, entier même quand la liste est coupée.
    Codes : direction-missing (l'officiel n'a pas de sens ET X-Plane en donne UN, F ou B : un tronçon X-Plane « les deux » ne fait pas de ligne, une voie à double sens n'a pas de flèche) ; direction-conflict (X-Plane donne un seul sens et l'officiel un autre, « les deux » compris) ; limits-missing (une borne absente de l'officiel et donnée par X-Plane) ; limits-conflict (une borne que les deux donnent, à plus de TOLERANCE près). Une borne générique d'X-Plane (plancher 0, plafond GENERIC_UPPER) ne dit rien : ni manque ni contradiction. Les tronçons d'un seul côté sont hors de ce différentiel. Le sens d'X-Plane est lu dans le sens du tronçon officiel (F↔B retourné si besoin) ; des tronçons X-Plane égaux qui se contredisent entre eux ne donnent pas de valeur. Pure : aucune E/S."""
    out = {'total': 0, 'noDirection': 0, 'matched': 0, 'lines': [], 'counts': {}, 'truncated': False}
    if not isinstance(official, list):
        return out
    index = _index(xplane)
    lines = []

    def line(e, code, mine, theirs):
        lines.append([e['route'], e['a']['id'], e['b']['id'], code, mine, theirs])
        out['counts'][code] = out['counts'].get(code, 0) + 1
    for e in official:
        try:
            a, b = e['a'], e['b']
            if not (isinstance(e['route'], str) and isinstance(a['id'], str) and isinstance(b['id'], str) and a['id'] != b['id'] and _coords(a['lat'], a['lon'], b['lat'], b['lon'])):
                continue
        except (KeyError, TypeError):
            continue
        out['total'] += 1
        mine = e.get('dir') if e.get('dir') in SENSES else None
        out['noDirection'] += mine is None
        senses, lowers, uppers = [], [], []
        found = False
        for w in index.get((frozenset((a['id'], b['id'])), e['route']), []):
            if w['a']['id'] == a['id'] and _near(w['a'], a) and _near(w['b'], b):
                flip = False
            elif w['a']['id'] == b['id'] and _near(w['a'], b) and _near(w['b'], a):
                flip = True
            else:
                continue
            found = True
            if w.get('dir') in SENSES:
                senses.append(FLIP[w['dir']] if flip else w['dir'])
            for field, bucket in (('lower', lowers), ('upper', uppers)):
                if _bound(w, field) is not None:
                    bucket.append(w[field])
        if not found:
            continue
        out['matched'] += 1
        theirs = _alone(senses)
        if mine is None and theirs in ('F', 'B'):
            line(e, 'direction-missing', 'dir=-', 'dir=' + theirs)
        elif mine is not None and theirs in ('F', 'B') and theirs != mine:
            line(e, 'direction-conflict', 'dir=' + mine, 'dir=' + theirs)
        lo, up = _alone(lowers), _alone(uppers)
        lo = lo if lo not in (None, 0) else None      # le plancher générique ne dit rien
        up = up if up not in (None, GENERIC_UPPER) else None
        mine_lo, mine_up = _bound(e, 'lower'), _bound(e, 'upper')
        shown = (_limits_text(mine_lo, mine_up), _limits_text(_alone(lowers), _alone(uppers)))
        if (mine_lo is None and lo is not None) or (mine_up is None and up is not None):
            line(e, 'limits-missing', *shown)
        if any(m is not None and x is not None and abs(m - x) > TOLERANCE for m, x in ((mine_lo, lo), (mine_up, up))):
            line(e, 'limits-conflict', *shown)
    lines.sort(key=lambda r: (r[0], r[1], r[2], r[3]))
    out['truncated'] = len(lines) > limit
    out['lines'] = lines[:limit]
    return out
