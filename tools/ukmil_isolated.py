"""La lecture de l'ENR 5.2 du Royaume-Uni (tools/ukmil_aip.py) faite par un ENFANT isolé et borné, jamais dans le lanceur (3e audit de Sécurisation, 23 déc. 2026, n° 1 :
un PDF de 97 octets faisait durer des jours une expression de ukmil_aip, dans le processus du lanceur, à chaque relance). L'isolement est à l'APPEL : aucun lecteur n'est retouché ;
l'enfant est celui de pdf_guard (`python -I`, dossier vide, environnement nettoyé, délai, mémoire, tout l'arbre arrêté), son script est tools/ukmil_child.py, et sa réponse,
qui est une entrée non fiable, est revalidée ici avant d'aller où que ce soit."""
import os
import re

import pdf_guard

TIMEOUT = 90                         # secondes : le délai de l'enfant (les lecteurs de cartes : 120) ; un PDF qui dure plus est abandonné
MEMORY = 1024 ** 3                   # octets : la mémoire de l'enfant
MAX_OUT = 40_000_000                 # octets : la réponse de l'enfant (le PDF de l'ENR 5.2 en donne quelques centaines de Ko)
MAX_ZONES = 100_000                  # zones ou axes au plus dans une réponse
MAX_XML = 20_000_000
_CHILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ukmil_child.py')
SENTENCES = {'timeout': 'lecture trop longue, abandonnée', 'output': 'réponse du lecteur refusée', 'path': 'fichier refusé', 'missing': 'bibliothèque absente', 'version': 'bibliothèque à mettre à jour'}


def _count(v):
    return type(v) is int and 0 <= v <= MAX_ZONES


def checked(res):
    """La réponse de l'enfant revalidée : exactement { geojson, xml, edition, n } aux types et aux bornes attendus, le nombre de zones égal à celui des objets ;
    (geojson, xml, édition, nombres) ou PdfError('output')."""
    g = res.get('geojson') if isinstance(res, dict) else None
    n = res.get('n') if isinstance(res, dict) else None
    ok = (isinstance(res, dict) and set(res) == {'geojson', 'xml', 'edition', 'n'} and isinstance(g, dict) and g.get('type') == 'FeatureCollection'
          and isinstance(g.get('features'), list) and len(g['features']) <= MAX_ZONES and isinstance(res['xml'], str) and len(res['xml']) <= MAX_XML
          and isinstance(res['edition'], str) and re.fullmatch(r'(\d{2}/\d{2})?', res['edition']) and isinstance(n, dict) and set(n) == {'zones', 'aara'}
          and _count(n['zones']) and _count(n['aara']) and n['zones'] == len(g['features']) and all(isinstance(f, dict) for f in g['features']))
    if not ok:
        raise pdf_guard.PdfError('output', 'la réponse du lecteur est refusée')
    return g, res['xml'], res['edition'], n


def convert(data, path, timeout=None, memory=MEMORY):
    """Comme `ukmil_aip.convert`, mais le PDF `path` (sous data/sia/zones/<zone>/ ou data/local/upload/) est lu par l'enfant : (geojson, xml des axes, édition, nombres), revalidés.
    PdfError : path | timeout | failed | output ; jamais le texte du PDF."""
    p = pdf_guard.safe_pdf(data, path)
    return checked(pdf_guard._run_child(lambda out: [p, out], timeout or TIMEOUT, memory, child=_CHILD, max_out=MAX_OUT))


def sentence(e):
    """La phrase FIXE de l'écran pour un échec de `convert` (le texte de l'exception, lui, ne sort pas du lanceur)."""
    return 'UK Mil AIP : PDF illisible (' + SENTENCES.get(getattr(e, 'reason', ''), 'lecture impossible') + ')'
