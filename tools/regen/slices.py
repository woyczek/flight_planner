"""Les TRANCHES de prise d'un pays (le lot « ce dont le vol a besoin », 24 déc. 2026 ; décisions de l'ergonome, relues par Sécurisation).

L'unité d'une prise d'office est (pays, TRANCHE, cycle), jamais le pays entier : un Oslo–Paris prend les espaces et les voies de chaque pays traversé, pas tout l'AIP de chacun. Les noms sont ceux de l'état par couche que
Données affiche déjà (tools/scope_rows.py LAYERS) : `spaces` (les espaces, y compris les zones militaires et réglementées) et `airways` (les voies : routes ET points, UN seul nom) ; `procedures` et `ground_vfr` ne se prennent
PAS ici (leurs verbes : proc/*-fetch par terrain, ground/fetch). SLICES est la liste fermée de la clé de la mémoire et du compte ; TAKEN, celles que base/fetch et base/update savent prendre (l'argument `slices`) ;
`pelicandromes` (un fichier déposé, pelican/import : jamais d'office) et `fra-rad` (route/rad-take) ont leur propre verbe. « Haut » et « bas » ne sont PAS des tranches de prise : aucune source ne sépare le haut du bas.

Une couche ne part d'office que si la SOURCE la sert à part (ce que la table d'AeroDB du 24 déc. dit, source par source) : LAYERS (une couche ou un jeu à la fois : openAIP, la FAA, DFS) ; WHOLE (une source servie en bloc :
prise seulement quand TOUT ce qu'elle porte est voulu). Une source absente des tables n'est JAMAIS prise sous `slices`, jamais « le pays entier en attendant » ; elle reste proposée au geste. Un pays dont une source est un
PAQUET POSÉ À LA MAIN (SIA, NATS, AIM Belgique, Skyguide, Austrocontrol…) ne prend que ses sources propres (jamais la couche générique d'openAIP) ; une tranche sans source sans compte : motif fermé `manual` ; une tranche
qui n'a qu'une source SOUS LICENCE (PERSONAL), que la coche d'usage personnel ouvre : `not-personal` (jamais d'office : `personal` est refusé à l'office). Aucune entrée-sortie : des fonctions pures.

Le PLAFOND (Sécurisation P1 : il existe avant tout appelant) se compte en REQUÊTES PRÉVUES, par SITE et par TRANCHE : REQUEST_LIMIT, dans une session du lanceur."""

SLICES = ('spaces', 'airways', 'pelicandromes', 'fra-rad')
TAKEN = ('spaces', 'airways')
# SANS MESURE (l'ergonome, 24 déc. 2026 : le nombre vient après la table d'AeroDB, et il s'écrit « sans mesure ») : un trajet de douze pays traversés coûte au plus une requête par pays à un site pour une tranche (une couche
# d'openAIP donne une tranche) ; la mémoire des arrêts (une tranche prise n'est plus redemandée) fait que les mêmes pays ne coûtent rien la fois suivante. Quarante laissent trois vols longs de pays tous neufs dans une session et
# arrêtent net un appelant qui boucle sur les soixante identifiants connus : `auto-limit`. À corriger sur la première mesure d'un vrai vol long.
REQUEST_LIMIT = 40

# ce que donne chaque couche d'une source servie PAR COUCHES : (source, couche) -> tranches. openAIP : asp = espaces aériens ; nav = balises (les « voies » : aucune route, elle ne fait pas la couche à elle seule) ; apt et rpp
# ne sont PAS prises ici (aucune des deux tranches). FAA : sua et mtr = espaces à usage spécial et routes d'entraînement militaire, class (source faaclass) = classes de l'espace, nasr = points et voies. DFS (un fichier par jeu,
# chacun vérifié par sa somme) : Airspace = espaces ; Routes, Waypoints, Navaids = voies (les jeux AirportHeliport et Runway : aucune tranche).
LAYERS = {
    ('openaip', 'asp'): ('spaces',), ('openaip', 'nav'): ('airways',),
    ('faa', 'sua'): ('spaces',), ('faa', 'mtr'): ('spaces',), ('faa', 'nasr'): ('airways',), ('faaclass', 'class'): ('spaces',),
    ('dfs', 'Airspace'): ('spaces',), ('dfs', 'Routes'): ('airways',), ('dfs', 'Waypoints'): ('airways',), ('dfs', 'Navaids'): ('airways',)}
# les sources servies EN BLOC : (ce qu'elles portent parmi TAKEN, requêtes prévues, sans mesure). enr51 : les cinq pages de routes (airways) et l'ENR 5.1 (spaces), plus l'ENR 1.7 et les hélistations, en une seule fonction ;
# navcan : le DAH, partie 5 (spaces), un seul PDF. UK Mil (ukmil) n'y est PAS : rien d'office.
WHOLE = {'enr51': (('spaces', 'airways'), 8), 'navcan': (('spaces',), 2)}
POINTS_ONLY = {('openaip', 'nav')}      # ces couches ne donnent que des POINTS : la tranche est prise, mais une source de routes sous licence reste à ouvrir (`not-personal`)
EXTRA_REQUESTS = {'dfs': 1}      # une requête de plus par tranche : les métadonnées des jeux
# les sources SOUS LICENCE (la coche d'usage personnel les ouvre ; jamais d'office) et ce qu'elles donnent : eAIP « points et routes » (airways seulement) ; ENAIRE : deux fichiers (Airspace, EnRoute)
PERSONAL = {'avinor': ('airways',), 'airnav': ('airways',), 'lgs': ('airways',), 'navpt': ('airways',), 'avians': ('airways',), 'fintraffic': ('airways',), 'eans': ('airways',), 'enaire': ('spaces', 'airways')}


def normalize(v):
    """La liste `slices` d'un argument : 1 à len(TAKEN) noms de TAKEN sans doublon, dans l'ordre de TAKEN ; None si refusée (jamais une tranche libre)."""
    if not isinstance(v, list) or not 1 <= len(v) <= len(TAKEN) or any(not isinstance(s, str) or s not in TAKEN for s in v) or len(set(v)) != len(v):
        return None
    return [s for s in TAKEN if s in v]


def manual(ids, cat):
    """Vrai si une des sources `ids` (celles d'une zone) est un paquet posé à la main : le pays ne prend alors que ses sources propres, jamais la couche générique d'openAIP."""
    return any(cat[s]['kind'] == 'manual' for s in ids)


def plan(ids, cat, slices):
    """Ce qu'il faut prendre pour ces tranches parmi les sources `ids` d'une zone (`cat` : le catalogue, sources → { kind, personal }) : { source: couches à prendre | None (la source entière, en bloc) }, dans l'ordre de `ids`.
    Seules les sources qui se téléchargent SANS compte ni licence ; une source en bloc n'est prise que si tout ce qu'elle porte est voulu ; une source absente des tables n'y est pas."""
    want, hand, out = set(slices), manual(ids, cat), {}
    for s in ids:
        if cat[s]['kind'] != 'download' or cat[s]['personal'] or hand and s == 'openaip':
            continue
        layers = tuple(l for (src, l), got in LAYERS.items() if src == s and want & set(got))
        if layers:
            out[s] = layers
        elif s in WHOLE and set(WHOLE[s][0]) <= want:
            out[s] = None
    return out


def takeable(ids, cat, slices):
    """Les tranches de `slices` que ces sources donnent d'office, dans l'ordre de TAKEN."""
    got = set()
    for s, layers in plan(ids, cat, slices).items():
        for l in layers or ():
            got.update(LAYERS[(s, l)])
        if layers is None:
            got.update(WHOLE[s][0])
    return [t for t in TAKEN if t in got and t in slices]


def left(ids, cat, slices):
    """Ce qui reste à proposer au geste parmi `slices` : { tranche: motif fermé } : `not-personal` (une source sous licence la donne, la coche manque : y compris quand openAIP ne donne que ses balises) ou `manual` (rien d office ne la donne)."""
    got, full = set(takeable(ids, cat, slices)), set()
    for s, layers in plan(ids, cat, slices).items():
        for l in layers or ():
            if (s, l) not in POINTS_ONLY:
                full.update(LAYERS[(s, l)])
        if layers is None:
            full.update(WHOLE[s][0])
    return {t: 'not-personal' if any(t in PERSONAL.get(s, ()) for s in ids if cat[s]['personal'] and cat[s]['kind'] == 'download') else 'manual' for t in slices
            if t not in full and (t not in got or any(t in PERSONAL.get(s, ()) for s in ids if cat[s]['personal'] and cat[s]['kind'] == 'download'))}


def requests(ids, cat, hosts, slices):
    """Les requêtes PRÉVUES pour ces tranches : { (site, tranche): nombre } (une par couche ou par jeu d'une source par couches, WHOLE[source][1] pour une source en bloc, EXTRA_REQUESTS en plus ; chaque site de la source est
    compté : un majorant) ; `hosts` : source → sites (net_hosts.BASE_SOURCES)."""
    out = {}

    def add(s, t, n):
        for h in hosts.get(s, ()):
            out[(h, t)] = out.get((h, t), 0) + n
    for s, layers in plan(ids, cat, slices).items():
        if layers is None:
            for t in WHOLE[s][0]:
                add(s, t, WHOLE[s][1])
            continue
        for t in {t for l in layers for t in LAYERS[(s, l)] if t in slices}:
            add(s, t, sum(1 for l in layers if t in LAYERS[(s, l)]) + EXTRA_REQUESTS.get(s, 0))
    return out


def sources_for(ids, cat, slice_):
    """Les sources parmi `ids` qui donnent cette tranche (pour dire quelle tranche un échec de source atteint)."""
    return set(plan(ids, cat, [slice_]))
