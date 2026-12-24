"""Les TRANCHES de prise d'un pays (le lot « ce dont le vol a besoin », 24 déc. 2026 ; décision de l'ergonome, relue par Sécurisation).

L'unité d'une prise d'office est (pays, TRANCHE, cycle), jamais le pays entier : un Oslo–Paris prend les espaces de chaque pays traversé, pas tout l'AIP de chacun. La liste est FERMÉE et écrite ICI, jamais
venue d'une page : `SLICES` (la clé de la mémoire des arrêts d'office et du compte de requêtes) ; `TAKEN` (celles que base/fetch et base/update savent prendre : l'argument `slices`) ; `pelicandromes` et `fra-rad`
ont leur propre verbe (un fichier déposé, pelican/import ; la prise du RAD, route/rad-take) et ne passent jamais par ici. « Haut » et « bas » ne sont PAS des tranches de prise : aucune source ne sépare le haut du
bas, c'est une tranche de LECTURE de la base construite.

Ce que chaque source donne est une TABLE FERMÉE (LAYERS, WHOLE), écrite à la main d'après ce que les lecteurs savent prendre : une source qui n'y est pas n'est JAMAIS prise sous `slices` (jamais « le pays entier en
attendant »). Un pays dont une source est un PAQUET POSÉ À LA MAIN (SIA, NATS, AIM Belgique, Skyguide, Austrocontrol…) ne part jamais d'office : motif fermé `manual`, il reste proposé au geste qui existe. Les sources
à compte ou à licence ne partent jamais d'office non plus (personal:[]). Aucune entrée-sortie ici : des fonctions pures, que les cas jouent sur un catalogue inventé.

Le PLAFOND (Sécurisation P1 : il existe avant tout appelant) se compte en REQUÊTES PRÉVUES, par SITE et par TRANCHE : REQUEST_LIMIT, dans une session du lanceur."""

SLICES = ('terrains', 'espaces', 'voies', 'vfr-militaire', 'pelicandromes', 'fra-rad')
TAKEN = ('terrains', 'espaces', 'voies', 'vfr-militaire')
# Dimensionné sur un vrai vol long : un trajet de douze pays traversés coûte UNE requête par pays à un site pour une tranche (une couche d'openAIP donne une tranche), soit douze ; la mémoire des arrêts (un pays
# publié n'est plus redemandé) fait que les mêmes pays ne coûtent rien la fois suivante. Quarante laissent trois vols longs de pays tous neufs dans une session, et arrêtent net un appelant qui boucle sur les soixante
# identifiants connus : `auto-limit`.
REQUEST_LIMIT = 40

# ce que donne chaque couche d'une source par couches : (source, couche) -> tranches. openAIP : asp = espaces aériens, apt = terrains, nav = aides radio (les « voies » : il ne donne AUCUNE voie aérienne), rpp = points
# de report VFR. FAA : sua = espaces à usage spécial (espaces ET zones militaires), mtr = routes d'entraînement militaires, nasr = points et voies ; faaclass = classes de l'espace (espaces).
LAYERS = {
    ('openaip', 'asp'): ('espaces',), ('openaip', 'apt'): ('terrains',), ('openaip', 'nav'): ('voies',), ('openaip', 'rpp'): ('vfr-militaire',),
    ('faa', 'sua'): ('espaces', 'vfr-militaire'), ('faa', 'mtr'): ('vfr-militaire',), ('faa', 'nasr'): ('voies',), ('faaclass', 'class'): ('espaces',)}
# les sources prises en un seul morceau : enr51 (zones interdites, réglementées et dangereuses de la France, ENR 5.1)
WHOLE = {'enr51': ('vfr-militaire',)}


def normalize(v):
    """La liste `slices` d'un argument : 1 à len(TAKEN) noms de TAKEN sans doublon, dans l'ordre de TAKEN ; None si refusée (jamais une tranche libre)."""
    if not isinstance(v, list) or not 1 <= len(v) <= len(TAKEN) or any(not isinstance(s, str) or s not in TAKEN for s in v) or len(set(v)) != len(v):
        return None
    return [s for s in TAKEN if s in v]


def manual(ids, cat):
    """Vrai si une des sources `ids` (celles d'une zone) est un paquet posé à la main : le pays ne part pas d'office (motif `manual`)."""
    return any(cat[s]['kind'] == 'manual' for s in ids)


def plan(ids, cat, slices):
    """Ce qu'il faut prendre pour ces tranches parmi les sources `ids` d'une zone (`cat` : le catalogue, sources → { kind, personal }) : { source: couches à prendre | None (la source entière) }, dans l'ordre de `ids`.
    Seules les sources qui se téléchargent SANS compte ni licence ; une source absente des tables, ou qui ne donne aucune de ces tranches, n'y est pas."""
    want, out = set(slices), {}
    for s in ids:
        if cat[s]['kind'] != 'download' or cat[s]['personal']:
            continue
        layers = tuple(l for (src, l), got in LAYERS.items() if src == s and want & set(got))
        if layers:
            out[s] = layers
        elif s in WHOLE and want & set(WHOLE[s]):
            out[s] = None
    return out


def takeable(ids, cat, slices):
    """Les tranches de `slices` que ces sources donnent, dans l'ordre de TAKEN."""
    got = set()
    for s, layers in plan(ids, cat, slices).items():
        for l in layers or ():
            got.update(LAYERS[(s, l)])
        got.update(WHOLE.get(s, ()) if layers is None else ())
    return [t for t in TAKEN if t in got and t in slices]


def requests(ids, cat, hosts, slices):
    """Les requêtes PRÉVUES pour ces tranches : { (site, tranche): nombre } (une par couche d'une source par couches, une par source entière ; chaque site d'une source est compté, c'est un majorant) ;
    `hosts` : source → sites (net_hosts.BASE_SOURCES)."""
    out = {}
    for s, layers in plan(ids, cat, slices).items():
        for l in layers or (None,):
            for t in (LAYERS[(s, l)] if l else WHOLE[s]):
                if t in slices:
                    for h in hosts.get(s, ()):
                        out[(h, t)] = out.get((h, t), 0) + 1
    return out


def sources_for(ids, cat, slice_):
    """Les sources parmi `ids` qui donnent cette tranche (pour dire quelle tranche un échec de source atteint)."""
    return set(plan(ids, cat, [slice_]))
