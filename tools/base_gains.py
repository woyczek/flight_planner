"""La table des gains d'une relecture ou d'une mise à jour d'un pays (SOG-0568) — bibliothèque standard seulement.

Un pays « à jour » peut avoir été lu par un lecteur plus ancien que celui de la suite (`parserVersion` de son meta.json < la version courante) : ses
données SERVENT, il n'est jamais « périmé » pour autant. L'écran dit ce qu'une RELECTURE (le lecteur actuel relit les sources déjà sur le poste : aucun
téléchargement, aucun hôte) ou une MISE À JOUR (une pièce jamais lue : une page à télécharger) lui apporterait, en mots du pilote. Cette table est la
SEULE source de ces phrases.

LA RÈGLE DURABLE (décision de l'ergonome, 23 nov. 2026) — toute évolution du lecteur qui change les données compilées déclare son gain ICI :
  · une ligne par évolution : { id, since (la version du lecteur qui l'apporte : VERSION de shared/sia_base.js), kind, portée, label }
  · pas de montée de version du lecteur sans sa ligne (le cas K523 compare la dernière version de la table à VERSION et PARSER_VERSION) ;
  · une version sans effet pour le pilote a sa ligne marquée `nogain` (elle ne fait PAS passer un pays en « relecture possible ») ;
  · `kind` : 'absent' (une pièce qui manque aujourd'hui) ou 'better' (une lecture mieux faite) — jamais autre chose ;
  · la portée : `zones` (les pays nommés) ou `sources` (les pays dont le poste détient un fichier de l'une de ces sources) ; sans l'un ni l'autre, tous ;
  · `label` : UNE PHRASE ENTIÈRE par langue [fr, en, de, es], écrite ici, sans accord automatique ; elle ne redit ni le pays ni la source ;
  · UNE CONVERSION FAITE AU TÉLÉCHARGEMENT EST UNE LECTURE (l'ergonome, 2 déc. 2026, SOG-0777) : quand elle change les données compilées (le sens des voies d'Irlande, lu quand le fichier est écrit), elle déclare son gain comme une évolution du lecteur ;
    le fichier déjà sur le poste n'a pas été lu ainsi, et c'est une MISE À JOUR (une ligne `piece`), jamais une relecture : la relecture relit ce que le poste détient, et ce qu'il détient est l'ancienne lecture ;
  · une ligne `piece` (hors version) : un fichier que le code attend et que le pays n'a pas lu (route/levels_fr.json) ; son gain est une MISE À JOUR
    (une page à télécharger : `source` dit laquelle), jamais une relecture.
L'écran compare la version qui a lu le pays à la version courante et n'affiche que les gains qui manquent (frame/aerodb/INTEGRATION.md « The gains of a
country »).
"""

GAINS = (
    {'id': 'v29-fr-usual-names', 'since': 29, 'kind': 'absent', 'zones': ('fr',),
     'label': ['noms usuels des zones R, D et P (absents aujourd’hui)',
               'usual names of the R, D and P areas (not there today)',
               'Gebrauchsnamen der R-, D- und P-Gebiete (heute nicht vorhanden)',
               'nombres de uso de las zonas R, D y P (hoy ausentes)']},
    # SOG-0783 : les remarques ne sont plus promises (elles n'arrivaient pas) ; une base d'avant la version 29 montrait déjà le texte des horaires dans la fenêtre de la carte : « mieux lus », aux mots de la ligne d'openAIP
    {'id': 'v29-us-ca-hours', 'since': 29, 'kind': 'better', 'zones': ('us', 'ca'),
     'label': ['horaires des zones mieux lus',
               'hours of the areas better read',
               'Zeiten der Gebiete besser gelesen',
               'horarios de las zonas mejor leídos']},
    {'id': 'v29-openaip-hours', 'since': 29, 'kind': 'better', 'sources': ('openaip',),
     'label': ['horaires des zones mieux lus',
               'hours of the areas better read',
               'Zeiten der Gebiete besser gelesen',
               'horarios de las zonas mejor leídos']},
    {'id': 'v30-de-airspaces', 'since': 30, 'kind': 'better', 'zones': ('de',),
     'label': ['espaces contrôlés et zones (CTR, TMA, R, D, RMZ, TMZ, ATZ) mieux lus',
               'controlled airspaces and areas (CTR, TMA, R, D, RMZ, TMZ, ATZ) better read',
               'Kontrollräume und Gebiete (CTR, TMA, R, D, RMZ, TMZ, ATZ) besser gelesen',
               'espacios controlados y zonas (CTR, TMA, R, D, RMZ, TMZ, ATZ) mejor leídos']},
    {'id': 'v31-gb-uir-fra', 'since': 31, 'kind': 'absent', 'zones': ('gb',),
     'label': ['UIR de Londres et zones de route libre (absentes aujourd’hui)',
               'London UIR and free-route areas (not there today)',
               'UIR London und Gebiete mit freier Streckenführung (heute nicht vorhanden)',
               'UIR de Londres y zonas de ruta libre (hoy ausentes)']},
    {'id': 'v32-airway-level-series', 'since': 32, 'kind': 'absent', 'sources': ('anscr', 'austrocontrol', 'avinor', 'eans', 'enav', 'fintraffic', 'lgs', 'lps', 'lvnl', 'naviair', 'skyguide', 'sloveniacontrol'),
     'label': ['niveaux des voies publiés par sens (absents aujourd’hui)',
               'airway levels published by direction (not there today)',
               'Flugflächen der Strecken je Richtung veröffentlicht (heute nicht vorhanden)',
               'niveles de las aerovías publicados por sentido (hoy ausentes)']},
    {'id': 'v33-fr-volume-limits', 'since': 33, 'kind': 'absent', 'zones': ('fr',),
     'label': ['limites verticales et horaires des FIR, UIR et zones de route libre (absents aujourd’hui)',
               'vertical limits and hours of the FIRs, UIRs and free-route areas (not there today)',
               'Höhengrenzen und Zeiten der FIR, UIR und Gebiete mit freier Streckenführung (heute nicht vorhanden)',
               'límites verticales y horarios de las FIR, UIR y zonas de ruta libre (hoy ausentes)']},
    # les identifiants officiels des volumes (nats, enaire, dfs : le `designator` AIXM 5.1 ; sia : le codeId) : lus par le contrôle de route du RAD seulement, aucune fiche ne les montre ; la version a sa ligne, aucun pays n'est offert
    {'id': 'v33-airspace-codes', 'since': 33, 'kind': 'absent', 'nogain': True},
    # SOG-0783 : les remarques des espaces lus en GeoJSON (la version 29 les annonçait pour us et ca avec les horaires : elles n'arrivaient pas) ; la portée est la SOURCE du fichier, jamais une liste de pays
    {'id': 'v34-navcan-remarks', 'since': 34, 'kind': 'absent', 'sources': ('navcan',),
     'label': ['remarques des zones (absentes aujourd’hui)',
               'remarks of the areas (not there today)',
               'Hinweise der Gebiete (heute nicht vorhanden)',
               'observaciones de las zonas (hoy ausentes)']},
    {'id': 'v34-ukmil-remarks', 'since': 34, 'kind': 'absent', 'sources': ('ukmil',),
     'label': ['remarques des espaces militaires (absentes aujourd’hui)',
               'remarks of the military airspaces (not there today)',
               'Hinweise der militärischen Lufträume (heute nicht vorhanden)',
               'observaciones de los espacios militares (hoy ausentes)']},
    # hors version : une pièce que le code attend, dont la présence est un fichier de la SOURCE qui porte une clé (`piece: {key}`) : la portée (le pays) se lit du PROFIL de la source, jamais d'une liste recopiée ici (SOG-0777)
    {'id': 'ie-airway-direction', 'piece': {'key': 'directionAudit'}, 'source': 'airnav', 'kind': 'absent',
     'label': ['sens des voies (absent aujourd’hui)',
               'direction of the airways (not there today)',
               'Richtung der Strecken (heute nicht vorhanden)',
               'sentido de las aerovías (hoy ausente)']},
    {'id': 'ie-airway-ceilings', 'piece': {'key': 'levelNotes'}, 'source': 'airnav', 'kind': 'absent',
     'label': ['plafonds et altitudes minimales des voies publiés par tronçon (absents aujourd’hui)',
               'airway ceilings and minimum altitudes published by leg (not there today)',
               'Obergrenzen und Mindesthöhen der Strecken je Teilstück veröffentlicht (heute nicht vorhanden)',
               'techos y altitudes mínimas de las aerovías publicados por tramo (hoy ausentes)']},
    # hors version : une pièce que le code attend (SOG-0530 : la table des niveaux de croisière de l'ENR 1.7, lue pour la règle semi-circulaire)
    {'id': 'fr-levels-table', 'piece': ('route', 'levels_fr.json'), 'source': 'enr51', 'kind': 'absent', 'zones': ('fr',),
     'label': ['règle semi-circulaire (absente aujourd’hui)',
               'semicircular rule (not there today)',
               'Halbkreisregel (heute nicht vorhanden)',
               'regla semicircular (hoy ausente)']},
)

KINDS = ('absent', 'better')


def source_zone(source):
    """SOG-0777 : le pays (la zone) qu'une source nourrit, lu de son PROFIL (frame/aerodb/sources/<source>.json) ; None si le profil ne se lit pas (jamais d'exception)."""
    try:
        from aip import sources
        return sources.load()[source]['zone']
    except Exception:      # noqa: BLE001 — un profil illisible ne fait pas échouer l'état d'un pays : la ligne ne s'applique à aucun pays
        return None


def pages_of(source):
    """SOG-0777 : le NOMBRE de documents de l'AIP (ENR 3.3, ENR 4.4…) que le geste de la mise à jour reprend pour cette source, COMPTÉ sur son profil (`layout.parts`), jamais écrit en dur ; None s'il ne se lit pas."""
    try:
        from aip import sources
        parts = (sources.load()[source].get('layout') or {}).get('parts')
        return len(parts) if isinstance(parts, list) and 1 <= len(parts) <= 20 else None
    except Exception:      # noqa: BLE001 — un profil illisible ne fait pas échouer l'état d'un pays
        return None


def in_scope(g, zone, sources):
    """Le gain `g` concerne-t-il ce pays ? `sources` : les sources dont le poste détient un fichier pour lui."""
    if 'zones' in g:
        return zone in g['zones']
    if 'piece' in g and isinstance(g['piece'], dict):      # SOG-0777 : le pays de la source, lu de son profil (frame/aerodb/sources/<source>.json)
        return zone == source_zone(g['source'])
    if 'sources' in g:
        return bool(set(g['sources']) & set(sources or ()))
    return True


def public(g):
    """Ce que le lanceur dit d'un gain à la page : { id, kind, label[4] } (+ `source` d'une pièce : la page à télécharger ; + `pages` : le nombre de documents repris, pour une pièce d'une source dont le profil le dit)."""
    out = {'id': g['id'], 'kind': g['kind'], 'label': list(g['label'])}
    if 'piece' in g:
        out['source'] = g['source']
        if isinstance(g['piece'], dict) and pages_of(g['source']):      # SOG-0777 : « Avec téléchargement de {n} pages » : n compté sur le profil
            out['pages'] = pages_of(g['source'])
    return out


def pending(zone, built, sources, piece_ok, has_inputs=True):
    """Les gains qui manquent à un pays construit : { redo: [..], update: [..] }.
    `built` : la version du lecteur qui l'a lu (entier) ; `sources` : les sources dont le poste détient un fichier pour lui ; `piece_ok(g)` : la pièce
    du gain est-elle lue ? ; `has_inputs` : le poste détient-il de quoi relire (sans fichier, une relecture n'a rien à lire : le gain devient une
    mise à jour). Une ligne `nogain` n'apporte rien."""
    redo, update = [], []
    for g in GAINS:
        if g.get('nogain') or not in_scope(g, zone, sources):
            continue
        if 'piece' in g:
            if not piece_ok(g):
                update.append(public(g))
        elif isinstance(built, int) and built < g['since']:
            (redo if has_inputs else update).append(public(g))
    return {'redo': redo, 'update': update}


def latest_version():
    """La plus haute version déclarée par la table (gain ou `nogain`)."""
    return max((g['since'] for g in GAINS if 'since' in g), default=0)
