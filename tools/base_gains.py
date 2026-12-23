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
  · la portée : une ligne de gain est portée par ce qui APPORTE le gain, jamais par une liste de pays (SOG-0791) : la SOURCE (`sources` : les pays dont le poste détient un fichier de l'une d'elles ; une ligne `piece`
    se porte par sa `source`, la page à télécharger) et, quand la source a plusieurs fichiers dont un seul apporte le gain, CE fichier (`files` : { source: motifs du chemin sous data/sia, chacun à trouver parmi les
    fichiers du pays }) ; quand tout fichier de la source l'apporte, la ligne dit pourquoi (`whole` : { source: raison }). Pour chaque source d'une relecture, l'un des deux (K1282). `files`, comme `zones`, ne fait
    que RESTREINDRE : aucun des deux n'ouvre un gain. Avant, cinq lignes étaient offertes à un pays construit sur une autre source (openAIP seul, par exemple) ou sur le seul fichier de sa source qui n'apporte rien
    (des États-Unis avec les points et les voies du NASR) ;
  · `label` : UNE PHRASE ENTIÈRE par langue [fr, en, de, es], écrite ici, sans accord automatique ; elle ne redit ni le pays ni la source ;
  · UNE CONVERSION FAITE AU TÉLÉCHARGEMENT EST UNE LECTURE (l'ergonome, 2 déc. 2026, SOG-0777) : quand elle change les données compilées (le sens des voies d'Irlande, lu quand le fichier est écrit), elle déclare son gain comme une évolution du lecteur ;
    le fichier déjà sur le poste n'a pas été lu ainsi, et c'est une MISE À JOUR (une ligne `piece`), jamais une relecture : la relecture relit ce que le poste détient, et ce qu'il détient est l'ancienne lecture ;
  · une ligne `piece` (hors version) : un fichier que le code attend et que le pays n'a pas lu (route/levels_fr.json) ; son gain est une MISE À JOUR
    (une page à télécharger : `source` dit laquelle), jamais une relecture.
L'écran compare la version qui a lu le pays à la version courante et n'affiche que les gains qui manquent (frame/aerodb/INTEGRATION.md « The gains of a
country »).
"""

import re

_XML_SIA, _AIXM_SIA, _SIA_CONTOURS = r'^XML_SIA_', r'^AIXM4\.5_all_FR_OM_', r'^(?:XML_SIA_|sia-airspaces-)'      # les fichiers du SIA, à la racine de data/sia
_NAVCAN, _UKMIL = r'^zones/ca/navcan_dah\.geojson\Z', r'^zones/gb/ukmil_enr52\.geojson\Z'      # les fichiers d'espaces de NAV CANADA et de l'UK Military AIP
# les sources dont le profil dit `directionMode` mais dont le lecteur est né avec la série par sens (profil écrit après la version 32) : aucune construction de la version 31 n'existe pour elles, donc rien à relire (K1051)
BORN_WITH_SERIES = ('albcontrol', 'kazaeronavigatsia')
_ENR3 = ('anscr', 'austrocontrol', 'avinor', 'eans', 'enav', 'fintraffic', 'lgs', 'lps', 'lvnl', 'naviair', 'skyguide', 'sloveniacontrol')

GAINS = (
    {'id': 'v29-fr-usual-names', 'since': 29, 'kind': 'absent', 'sources': ('sia',),
     'files': {'sia': (_XML_SIA,)},      # NomUsuel n'est que dans le XML_SIA
     'label': ['noms usuels des zones R, D et P (absents aujourd’hui)',
               'usual names of the R, D and P areas (not there today)',
               'Gebrauchsnamen der R-, D- und P-Gebiete (heute nicht vorhanden)',
               'nombres de uso de las zonas R, D y P (hoy ausentes)']},
    # SOG-0783 : les remarques ne sont plus promises (elles n'arrivaient pas) ; une base d'avant la version 29 montrait déjà le texte des horaires dans la fenêtre de la carte : « mieux lus », aux mots de la ligne d'openAIP
    {'id': 'v29-us-ca-hours', 'since': 29, 'kind': 'better', 'sources': ('faa', 'navcan'),
     'files': {'faa': (r'^geojson/faa_sua',), 'navcan': (_NAVCAN,)},      # les horaires sont dans les espaces à statut spécial ; ni les routes MTR ni le NASR n'en portent
     'label': ['horaires des zones mieux lus',
               'hours of the areas better read',
               'Zeiten der Gebiete besser gelesen',
               'horarios de las zonas mejor leídos']},
    {'id': 'v29-openaip-hours', 'since': 29, 'kind': 'better', 'sources': ('openaip',),
     'files': {'openaip': (r'^openaip/[a-z]{2}_asp',)},      # la couche des espaces
     'label': ['horaires des zones mieux lus',
               'hours of the areas better read',
               'Zeiten der Gebiete besser gelesen',
               'horarios de las zonas mejor leídos']},
    {'id': 'v30-de-airspaces', 'since': 30, 'kind': 'better', 'sources': ('dfs',),
     'files': {'dfs': (r'^zones/de/dfs_ED_Airspace',)},      # le jeu des espaces
     'label': ['espaces contrôlés et zones (CTR, TMA, R, D, RMZ, TMZ, ATZ) mieux lus',
               'controlled airspaces and areas (CTR, TMA, R, D, RMZ, TMZ, ATZ) better read',
               'Kontrollräume und Gebiete (CTR, TMA, R, D, RMZ, TMZ, ATZ) besser gelesen',
               'espacios controlados y zonas (CTR, TMA, R, D, RMZ, TMZ, ATZ) mejor leídos']},
    {'id': 'v31-gb-uir-fra', 'since': 31, 'kind': 'absent', 'sources': ('nats',),
     'files': {'nats': (r'^zones/gb/EG_AIP_',)},      # le jeu AIP (ni celui des obstacles ni celui des zones de drones)
     'label': ['UIR de Londres et zones de route libre (absentes aujourd’hui)',
               'London UIR and free-route areas (not there today)',
               'UIR London und Gebiete mit freier Streckenführung (heute nicht vorhanden)',
               'UIR de Londres y zonas de ruta libre (hoy ausentes)']},
    {'id': 'v32-airway-level-series', 'since': 32, 'kind': 'absent', 'sources': _ENR3,
     'whole': dict.fromkeys(_ENR3, 'every file of the source is a set of its airways of ENR 3'),
     'label': ['niveaux des voies publiés par sens (absents aujourd’hui)',
               'airway levels published by direction (not there today)',
               'Flugflächen der Strecken je Richtung veröffentlicht (heute nicht vorhanden)',
               'niveles de las aerovías publicados por sentido (hoy ausentes)']},
    {'id': 'v33-fr-volume-limits', 'since': 33, 'kind': 'absent', 'sources': ('sia',),
     'files': {'sia': (_AIXM_SIA, _SIA_CONTOURS)},      # LES DEUX : les limites et les horaires sont dans l'AIXM, les FIR, UIR et zones qui les reçoivent dans les contours (SiaBase joinCodes)
     'label': ['limites verticales et horaires des FIR, UIR et zones de route libre (absents aujourd’hui)',
               'vertical limits and hours of the FIRs, UIRs and free-route areas (not there today)',
               'Höhengrenzen und Zeiten der FIR, UIR und Gebiete mit freier Streckenführung (heute nicht vorhanden)',
               'límites verticales y horarios de las FIR, UIR y zonas de ruta libre (hoy ausentes)']},
    # les identifiants officiels des volumes (nats, enaire, dfs : le `designator` AIXM 5.1 ; sia : le codeId) : lus par le contrôle de route du RAD seulement, aucune fiche ne les montre ; la version a sa ligne, aucun pays n'est offert
    {'id': 'v33-airspace-codes', 'since': 33, 'kind': 'absent', 'nogain': True},
    # SOG-0783 : les remarques des espaces lus en GeoJSON (la version 29 les annonçait pour us et ca avec les horaires : elles n'arrivaient pas) ; la portée est la SOURCE du fichier, jamais une liste de pays
    {'id': 'v34-navcan-remarks', 'since': 34, 'kind': 'absent', 'sources': ('navcan',),
     'files': {'navcan': (_NAVCAN,)},
     'label': ['remarques des zones (absentes aujourd’hui)',
               'remarks of the areas (not there today)',
               'Hinweise der Gebiete (heute nicht vorhanden)',
               'observaciones de las zonas (hoy ausentes)']},
    {'id': 'v34-ukmil-remarks', 'since': 34, 'kind': 'absent', 'sources': ('ukmil',),
     'files': {'ukmil': (_UKMIL,)},      # les espaces de l'ENR 5.2 ; les tracks AARA n'ont pas de remarques d'espace
     'label': ['remarques des espaces militaires (absentes aujourd’hui)',
               'remarks of the military airspaces (not there today)',
               'Hinweise der militärischen Lufträume (heute nicht vorhanden)',
               'observaciones de los espacios militares (hoy ausentes)']},
    # SOG-0789 : l'éditeur d'un espace (`publisher`), écrit quand le nom du fichier le désigne : il arrive au cycle suivant, aucun pays n'est offert à la relecture pour lui
    {'id': 'v35-airspace-publisher', 'since': 35, 'kind': 'absent', 'nogain': True},
    {'id': 'v36-openaip-untyped', 'since': 36, 'kind': 'absent', 'sources': ('openaip',),
     'files': {'openaip': (r'^openaip/[a-z]{2}_asp',)},      # la couche des espaces
     'label': ['espaces de classe A à E publiés sans type (absents aujourd’hui ; classe E : couche « Autres espaces » de la Carte)',
               'class A to E airspaces published without a type (not there today; class E: “Other airspaces” layer of the Map)',
               'Lufträume der Klassen A bis E ohne veröffentlichten Typ (heute nicht vorhanden; Klasse E: Ebene „Andere Lufträume“ der Karte)',
               'espacios de clase A a E publicados sin tipo (hoy ausentes; clase E: capa «Otros espacios» del Mapa)']},
    # SOG-0928 : la grille de la déclinaison magnétique (magvar.json), calculée à la construction depuis la déclinaison PUBLIÉE avec chaque terrain : le fichier AIXM 4.5 du SIA (valMagVar, dateMagVar, valMagVarChg) et la couche des terrains
    # d'openAIP (magneticDeclination) ; sans elle, la Carte n'a pas le cap magnétique d'un point hors d'un terrain (l'utilisateur, 13 déc. 2026 : « Calcul en amont, via grid »)
    {'id': 'v37-magnetic-declination', 'since': 37, 'kind': 'absent', 'sources': ('openaip', 'sia'),
     'files': {'sia': (_AIXM_SIA,), 'openaip': (r'^openaip/[a-z]{2}_apt',)},      # la déclinaison est publiée avec le terrain : le fichier AIXM du SIA, la couche des terrains d'openAIP
     'label': ['cap magnétique sur la Carte (déclinaison ; absente aujourd’hui)',
               'magnetic heading on the Map (declination; not there today)',
               'magnetischer Kurs auf der Karte (Missweisung; heute nicht vorhanden)',
               'rumbo magnético en el Mapa (declinación; hoy ausente)']},
    # 23 déc. 2026 (l'ergonome) : la nature d'un terrain d'openAIP (fermé, ULM, planeur, hydro, piste, altiport), lue de la couche des terrains ; le SIA n'en donne aucune et fait autorité pour les terrains qu'il publie. Une RELECTURE : le lecteur relit les fichiers déjà sur le poste, aucune demande aux sites d'origine (K2802)
    {'id': 'v38-openaip-nature', 'since': 38, 'kind': 'absent', 'sources': ('openaip',),
     'files': {'openaip': (r'^openaip/[a-z]{2}_apt',)},      # la couche des terrains (ni celle des espaces ni le SIA : K2803)
     'label': ['les terrains fermés ne sont plus proposés ; les plates-formes ULM, les terrains de planeurs et les altiports sont reconnus',
               'closed aerodromes are no longer offered; microlight sites, glider fields and altiports are recognised',
               'geschlossene Flugplätze werden nicht mehr angeboten; Ultraleichtplätze, Segelfluggelände und Bergflugplätze (Altiports) werden erkannt',
               'los aeródromos cerrados ya no se proponen; las plataformas ULM, los campos de planeadores y los altipuertos se reconocen']},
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
    # 4 déc. 2026 : les points de route nommés par une balise seule sont lus de l'ENR 4.1 et un tronçon ne saute plus un point non lu : le fichier lu sans l'ENR 4.1 n'a pas la marque `navaidJoin`
    {'id': 'ie-airway-navaids', 'piece': {'key': 'navaidJoin'}, 'source': 'airnav', 'kind': 'better',
     'label': ['voies mieux lues (tronçons faux retirés, points de balise positionnés)',
               'airways better read (false legs removed, navaid points positioned)',
               'Strecken besser gelesen (falsche Teilstücke entfernt, Funkfeuerpunkte positioniert)',
               'aerovías mejor leídas (tramos falsos retirados, puntos de radioayuda situados)']},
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


def brings(g, source, files):
    """Les fichiers du pays portent-ils ce qui, de `source`, apporte le gain `g` ? Sans `files` pour cette source, tout fichier d'elle l'apporte."""
    return all(any(re.search(pattern, rel, re.I | re.A) for rel in files) for pattern in (g.get('files') or {}).get(source, ()))


def in_scope(g, zone, sources, files=()):
    """Le gain `g` concerne-t-il ce pays ? `sources` : les sources dont le poste détient un fichier pour lui ; `files` : les chemins de ces fichiers sous data/sia (« / »). `zones` et `files` de la ligne, s'il y en a,
    restreignent ; aucun n'ouvre un gain à lui seul."""
    if 'zones' in g and zone not in g['zones']:
        return False
    if 'piece' in g and isinstance(g['piece'], dict):      # SOG-0777 : le pays de la source, lu de son profil (frame/aerodb/sources/<source>.json)
        return zone == source_zone(g['source'])
    if 'sources' in g:
        return any(s in (sources or ()) and brings(g, s, files) for s in g['sources'])
    return True


def public(g):
    """Ce que le lanceur dit d'un gain à la page : { id, kind, label[4] } (+ `source` d'une pièce : la page à télécharger ; + `pages` : le nombre de documents repris, pour une pièce d'une source dont le profil le dit)."""
    out = {'id': g['id'], 'kind': g['kind'], 'label': list(g['label'])}
    if 'piece' in g:
        out['source'] = g['source']
        if isinstance(g['piece'], dict) and pages_of(g['source']):      # SOG-0777 : « Avec téléchargement de {n} pages » : n compté sur le profil
            out['pages'] = pages_of(g['source'])
    return out


def pending(zone, built, sources, piece_ok, has_inputs=True, files=()):
    """Les gains qui manquent à un pays construit : { redo: [..], update: [..] }.
    `built` : la version du lecteur qui l'a lu (entier) ; `sources` : les sources dont le poste détient un fichier pour lui ; `piece_ok(g)` : la pièce
    du gain est-elle lue ? ; `has_inputs` : le poste détient-il de quoi relire (sans fichier, une relecture n'a rien à lire : le gain devient une
    mise à jour) ; `files` : les chemins sous data/sia des fichiers du pays que la construction lirait (une ligne restreinte à un fichier n'est offerte qu'avec lui). Une ligne `nogain` n'apporte rien."""
    redo, update = [], []
    for g in GAINS:
        if g.get('nogain') or not in_scope(g, zone, sources, files):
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
