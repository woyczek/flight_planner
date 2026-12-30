"""O3 (l'ergonome, 23 déc. 2026) : « sous les voies ». Un calcul qui échoue parce que le niveau demandé est SOUS le plancher (la limite basse) des voies qu'il emprunterait
rend le code FERMÉ `below-airways` (avec un tiret, comme `no-airways`), jamais le `no_route_at_level` générique ni un texte sans code.

Quand le dit-on : seulement si un niveau qui franchit les planchers relie bel et bien les deux terrains (ou, pour l'échec « aucun point du réseau près du terrain », seulement
si des voies à moins du rayon du terrain commencent au-dessus du niveau demandé). Un niveau au-dessus du plafond des voies, ou un réseau coupé à tout niveau, garde son code
d'avant. Le code porte ses valeurs (`fl` : le niveau demandé, `floor_fl` : le plus bas niveau essayé qui franchit les planchers ; `ad`, le code du terrain, seulement quand le test du rayon conclut : « les voies proches de {ad} commencent au FL… »). Python : bibliothèque standard."""
import math
import re
MAX_TRIED = 1      # le plancher essayé : le plus bas au-dessus du niveau demandé ; chacun coûte la construction d'un graphe (Sécurisation r1 : un échec ne coûte pas plus de deux calculs)


class NoRouteBelowAirways(ValueError):
    """Le niveau demandé est sous les voies : le code `below-airways`, ses valeurs (`fl`, `floor_fl`) ; `level_free` faux : un autre niveau change la réponse."""
    code = 'below-airways'
    level_free = False

    def __init__(self, fl, floor_fl, ad=None):
        near = f' près de {ad}' if ad else ''
        super().__init__(f'Niveau FL{fl:03d} sous les voies{near} : le plancher de celles qu’il faudrait suivre est au FL{floor_fl:03d}. Essayer un niveau plus haut. Aucun DCT intermédiaire n’a été inventé.')
        self.values = {'fl': fl, 'floor_fl': floor_fl, **({'ad': ad} if ad else {})}


AD_CODE = re.compile(r'[A-Z0-9]{3,8}\Z', re.A)      # le code d'un terrain dit à l'écran : lettres capitales et chiffres, 3 à 8 (une donnée de data/ : jamais un texte libre)


def ad_of(nav, node):
    """Le code du terrain du nœud `node` (son `id`), s'il en a la forme (AD_CODE), sinon None : la phrase générale reste."""
    code = (nav.nodes.get(node) or {}).get('id')
    return code if isinstance(code, str) and AD_CODE.match(code) else None


def floors(nav, fl, near=None, radius=None, dist=None):
    """Les niveaux (FL, entiers) des planchers des voies AU-DESSUS du niveau `fl`, du plus bas au plus haut, au plus MAX_TRIED ; `near` (un nœud) et `radius` (NM) ne gardent que les voies dont
    un bout est à ce rayon (`dist(nœud, nœud)` en NM). Une voie dont une borne n'est pas un nombre FINI, ou fermée par ses permissions, n'ouvre rien."""
    top = fl * 100
    found = set()
    for e in nav.edges:
        lo, hi = e.get('lower'), e.get('upper')
        if e.get('permission_error') or not isinstance(lo, (int, float)) or not isinstance(hi, (int, float)) or not (math.isfinite(lo) and math.isfinite(hi)) or lo <= top or hi < lo:
            continue
        if near is None or any(dist(nav.nodes[near], nav.nodes[k]) <= radius for k in (e['a'], e['b'])):
            found.add(-(-int(lo) // 100))
    return sorted(found)[:MAX_TRIED]


def raise_if_below(nav, fl, build=None, near=None, radius=None, dist=None):
    """Lève NoRouteBelowAirways quand un plancher d'au-dessus de `fl` rend la route possible : `build(niveau)` → (graphe, départ, arrivée) refait le graphe de la demande à ce niveau (None :
    le test du rayon seul, `near` : les valeurs portent alors `ad`, le code du terrain dont les voies proches commencent plus haut). Rien ne se lève sinon : l'appelant dit son échec d'avant."""
    for f in floors(nav, fl, near, radius, dist):
        if build is None:
            raise NoRouteBelowAirways(fl, f, ad_of(nav, near))
        try:
            g, a, b = build(f)
        except ValueError:
            continue
        if nav.connected(g, a, b):
            raise NoRouteBelowAirways(fl, f)
