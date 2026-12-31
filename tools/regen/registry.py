"""aircraft/registry (SOG-0270, lecture seule) : le registre français des immatriculations, lu sur ce poste (tools/registry_fr.py, dérivé à cinq colonnes sous data/local/registry/).
  Arguments : { reg?: « F-BHHH » | « FBHHH » (une immatriculation), type?: « cessna 172 » (des mots du constructeur et du modèle), limit?: 1 à 200 (50 par défaut), prefix?: true } ; au moins reg ou type, et rien d'autre.
  `prefix: true` (la complétion de la saisie, 31 déc. 2026) : les immatriculations qui COMMENCENT par `reg` normalisé (au moins 3 signes une fois le tiret et les espaces ôtés), jamais avec `type`, 5 lignes au plus (`limit` 1 à 5, 5 par défaut), les cinq colonnes et rien d'autre (pas de `codes`) ; lecture seule, aucun réseau ; sans `prefix`, rien ne change.
  Sans export sur ce poste, le registre PUBLIÉ dans le dépôt des données (registry/fr_immat.json, SOG-0341) est lu à sa place, comme une entrée non fiable (registry_fr.load_published : reconstruit) ; `origin` dit lequel : « local » | « published ».
  Réponse : { ok, origin, source (« Registre français des immatriculations, DGAC »), date (celle du fichier pris), rows: [{ reg, maker, model, serial, base, codes? }], count, truncated } ; `codes` (1 à 7 codes OACI, tools/registry_models.py : la table « modèle du registre → codes candidats », de la même origine que le registre) n'est là que si la règle donne au moins un candidat ; { ok: true, rows: [], absent: true } sans registre sur le poste.
  Pas de registre : { ok, rows: [], count: 0, absent: true } quand AUCUN fichier n'existe ; { ok, rows: [], count: 0, unreadable: « pointer » | « link » | « too-big » | « damaged » } quand un fichier est là mais ne peut pas être lu (un pointeur git-lfs à la place du fichier, un lien, plus de 40 Mo, un JSON qui ne se reconstruit pas) : une raison FERMÉE, jamais un chemin ni un nom de dossier.
  Le type du registre est un libellé (constructeur + modèle), une SUGGESTION : l'appelant le rapproche de nos types par la base locale des types, un type non reconnu se montre tel quel. Aucun nom, aucune adresse de propriétaire n'existe ici."""
import os
import re
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import registry_fr  # noqa: E402
import registry_models  # noqa: E402

MAX_LIMIT = 200


def check(a):
    """Contrôle d'arguments (→ 400 si None)."""
    if not isinstance(a, dict) or not set(a) <= {'reg', 'type', 'limit', 'prefix'}:
        return None
    prefix = 'prefix' in a
    reg, typ, limit = a.get('reg'), a.get('type'), a.get('limit', registry_fr.PREFIX_MAX_ROWS if prefix else 50)
    if reg is None and typ is None:
        return None
    if reg is not None and not (isinstance(reg, str) and re.fullmatch(r'[A-Za-z0-9 -]{2,12}', reg)):
        return None
    if typ is not None and not (isinstance(typ, str) and 2 <= len(typ.strip()) <= 60 and re.fullmatch(r'[\w .+/-]+', typ)):
        return None
    if prefix and (a['prefix'] is not True or reg is None or typ is not None or len(re.sub(r'[^A-Za-z0-9]', '', reg)) < registry_fr.PREFIX_MIN):      # la complétion : exactement true, une immatriculation de 3 signes au moins, jamais un type
        return None
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= (registry_fr.PREFIX_MAX_ROWS if prefix else MAX_LIMIT):
        return None
    return {**({'reg': reg.strip()} if reg is not None else {}), **({'type': typ.strip()} if typ is not None else {}), 'limit': limit, **({'prefix': True} if prefix else {})}


def _local_why(path):
    """Pourquoi le dérivé local n'a pas pu être lu, s'il est là : 'too-big' | 'damaged' ; None s'il n'y a aucun fichier (jamais un chemin)."""
    try:
        if not os.path.lexists(path):
            return None
        return 'too-big' if os.path.getsize(path) > registry_fr.MAX_BYTES else 'damaged'
    except OSError:
        return 'damaged'


def run(job, args, ctx):
    local_dir = os.path.join(str(ctx['data']), 'local', 'registry')
    doc = registry_fr.load(local_dir)
    origin = 'local'
    why = None
    if doc is None:      # SOG-0341 : un poste sans son propre export lit le registre PUBLIÉ dans le dépôt des données, comme une entrée non fiable (reconstruit, jamais pris tel quel)
        doc, why = registry_fr.published_state(str(ctx['data']))
        origin = 'published'
    if doc is None:
        if why == 'absent':      # « pas pu lire » n'est pas « absent » (31 déc. 2026) : un dérivé local qui existe mais ne se lit pas le dit
            why = _local_why(os.path.join(local_dir, registry_fr.OUT_NAME)) or 'absent'
        if why == 'absent':
            return {'ok': True, 'rows': [], 'count': 0, 'absent': True}
        return {'ok': True, 'rows': [], 'count': 0, 'unreadable': why}      # une raison FERMÉE : 'pointer' | 'link' | 'too-big' | 'damaged'
    rows = registry_fr.lookup(doc, args.get('reg'), args.get('type'), args['limit'] + 1, prefix=bool(args.get('prefix')))
    if not args.get('prefix'):      # la complétion rend les cinq colonnes et rien d'autre
        table = (registry_models.load if origin == 'local' else registry_models.load_published)(str(ctx['data'])) or {}
        for r in rows:
            if (r['maker'], r['model']) in table:
                r['codes'] = table[(r['maker'], r['model'])]
    return {'ok': True, 'origin': origin, 'source': doc.get('source'), 'date': doc.get('date'), 'rows': rows[:args['limit']], 'count': min(len(rows), args['limit']), 'truncated': len(rows) > args['limit']}


VERBS = {('aircraft', 'registry'): (run, check)}
