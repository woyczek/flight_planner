"""SOG-0836 : le REGISTRE des lecteurs OFFICIELS des trois types « Sol », « VAC » et « VACH », pour le calque « Lecteurs » (la famille « ground » du modèle de la carte : `ground`, `vac`, `vach`).

Même règle que `tools/space_register.py` : par lecteur et par État, les SORTES que le lecteur est PROUVÉ lire — une sorte n'y est que si un cas du dépôt la prouve sur des données inventées (`proofs` : sorte → identifiant
du cas), jamais une mesure sur les fichiers ou le poste de l'utilisateur. Les lecteurs OFFICIELS seuls (la couche sol d'OpenStreetMap, K84, n'y est pas : une source ouverte, pas l'éditeur de l'État).

Un État n'a le type dans son entrée que s'il y figure : un lecteur avec au moins une sorte prouvée (« commencé » ou « fini »), ou une ENTRÉE DÉCLARÉE SANS PREUVE (`proofs` vide : une source officielle de ce type est
attestée par le dépôt et aucun lecteur n'est prouvé : « à écrire »). Un État qui n'y figure pas n'a pas le type dans son entrée : le dépôt ne dit pas qu'il ne le publie pas, il ne dit rien. Aucun « à écrire » sans
une source attestée. Pur : des données, aucune entrée-sortie. Le dérivé est `tools/aip/progress.py` › `derive_charts` ; le cas K1434 vérifie que chaque cas cité existe.

Les sortes (codes de la liste fermée de l'écran : 1 à 6 majuscules) :
  · Sol (`ground`) : DUES NAMES (les noms imprimés des voies de circulation, aires et points d'attente), POS (leurs positions publiées), GEOM (la géométrie : tracés et contours) ; COMPTÉE ANCHOR (les ancres
    géographiques des libellés d'une carte de sol, « distinctes de la géométrie opérationnelle » : comptée quand un cas la prouve, jamais manquante) ;
  · VAC et VACH : DUES POINTS (les points de compte rendu avec leurs coordonnées), SEQ (les séquences de circuit, avec leur sens), TRACES (les tracés dessinés d'après la carte) ; COMPTÉE INVENT (les cartes déposées sont INVENTORIÉES
    et servies : leurs noms, leur carte principale et ses chapitres ; ce n'est pas une lecture, comptée quand un cas la prouve, jamais manquante). VACH = les cartes d'hélistation du SIA.

Règle de « fini » (SOG-0836, 6 décembre 2026) : un État n'est « fini » (`up-to-date`) que lorsque CHAQUE section du type a son cas sur données inventées, les dues ET les comptées (Sol : NAMES, POS, GEOM et ANCHOR ; VAC et VACH : POINTS, SEQ, TRACES et INVENT) ; une comptée
n'est donc « manquante » qu'une fois toutes les dues prouvées. Le cas K1434 l'impose (dérivé et fichier commité).
"""

TYPES = ('ground', 'vac', 'vach')
OWED = {'ground': ('NAMES', 'POS', 'GEOM'), 'vac': ('POINTS', 'SEQ', 'TRACES'), 'vach': ('POINTS', 'SEQ', 'TRACES')}
COUNTED = {'ground': ('ANCHOR',), 'vac': ('INVENT',), 'vach': ('INVENT',)}

READERS = {
    # Sol. tools/aip_ground_names.py lit les noms des pages AD 2.8 de l'eAIP (K618 : UK ; K619 : Irlande ; K620 : propriété, ambiguïté, intégrité) ; tools/ground_positions.py les coordonnées imprimées des postes et des points
    # d'attente (K627, K628, K629 : UK) ; tools/ground_geo.py et ground_pdf.py les ancres d'un GeoPDF suédois (K623 : les contre-exemples, K624 : LFV). Aucun ne donne de géométrie de roulage : GEOM n'est prouvée nulle part.
    # La France : `aip_ground_names.build` parcourt aussi les pages FR-AD-2 du SIA ; K1435 les lit sur une page INVENTÉE au balisage sémantique de l'eAIP (TTWY/TAPRON), pas sur une page réelle du SIA : il prouve ce balisage, sous la forme qu'il porte.
    'ground': (
        {'id': 'aip_ground_names', 'zones': ('gb',), 'reader': 'aip_ground_names', 'publisher': 'NATS', 'proofs': {'NAMES': 'K618'}},
        {'id': 'ground_positions', 'zones': ('gb',), 'reader': 'ground_positions', 'publisher': 'NATS', 'proofs': {'POS': 'K627'}},
        {'id': 'aip_ground_names', 'zones': ('ie',), 'reader': 'aip_ground_names', 'publisher': 'AirNav Ireland', 'proofs': {'NAMES': 'K619'}},
        {'id': 'aip_ground_names', 'zones': ('fr',), 'reader': 'aip_ground_names', 'publisher': 'SIA', 'proofs': {'NAMES': 'K1435'}},
        {'id': 'ground_geo', 'zones': ('se',), 'reader': 'ground_geo', 'publisher': 'LFV', 'proofs': {'ANCHOR': 'K624'}},
    ),
    # VAC. Les points de compte rendu des cartes VAC du SIA (tools/report-vfr/vfr_core.py, `extract_document`) : K1433 les lit sur une page inventée. Les séquences passent par une lecture À LA MAIN (`apply_interpretation`,
    # statut « interpreted ») : leur transport est prouvé (K242), pas une lecture de la carte : SEQ et TRACES restent à lire.
    'vac': (
        {'id': 'sia', 'zones': ('fr',), 'reader': 'vfr_core', 'publisher': 'SIA', 'proofs': {'POINTS': 'K1433', 'INVENT': 'K1436'}},
    ),
    # VACH. tools/report-vfr/vac_parser.py lit les points de compte rendu et les points particuliers du TEXTE d'une carte d'hélistation (`extract_points(pages, icao, 'VACH')`, identifiants `<code>:VACH:<point>`, sans bibliothèque PDF) : K1437 le prouve sur une page
    # inventée, avec ses contre-exemples ; il INVENTORIE aussi les cartes `AD-3.<code>.pdf` et `FR-AD-3.<code>-fr-FR.pdf` et l'atelier les sert (K1436, les deux corps de tools/report-vfr qui tournent sur données inventées : leurs autres tests lisent data/). SEQ et TRACES ne sont
    # prouvées par aucun cas sur données inventées : les tracés viennent des vecteurs d'un PDF réel (`extract_one`, pypdf et pdfplumber), les séquences d'une lecture à la main ; `vfr/build` ne lit pas les VACH.
    'vach': (
        {'id': 'sia', 'zones': ('fr',), 'reader': 'vac_parser', 'publisher': 'SIA', 'proofs': {'POINTS': 'K1437', 'INVENT': 'K1436'}},
    ),
}
