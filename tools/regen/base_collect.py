"""Le verbe « base/collect » : la COLLECTION d'une source dont l'ENR 3.2 tient en plusieurs PDF (la Finlande) — jeu « base » du lanceur, chargé par regen_jobs.load_verbs() (SOG-0741, 1er déc. 2026).

`base/collect` { source, action } — rien d'autre ; `source` : l'identifiant d'une source (le motif du schéma des profils), `action` :
  · 'status'   : ce que la réserve de la source tient — { ok, source, collection, pieces, bytes, routes: [les NOMS des voies lues], items: [{ sha256, route, date }], known: [les voies que le poste a aujourd'hui],
                 installed: { deposited, amendment, routes, verified } | null (le jeu installé, lu de son fichier : de quoi dire l'état après un rechargement ; `verified` : l'index de l'éditeur l'a confirmé) } ; `collection` faux : cette source n'en est pas une (rien d'autre) ;
  · 'assemble' : l'assemblage (base_upload.assemble) : les pièces choisies par voie, chacune à sa date, lues, fusionnées et posées par l'écrivain ordinaire ; rend le résultat de l'écrivain avec `collection`, `pieces`,
                 `routes`, `replaced`, `future` (une pièce en vigueur plus tard : non installée, NOMMÉE), `left_out`, `discarded`, `known_missing`… ; ou { ok: false, cancelled: true } ; ou un refus
                 { ok: false, reason, code, message } (unread-direction, empty-collection, no-routes, not-a-collection, pdf-timeout, disk…) ;
  · 'drop'     : vide la réserve de CETTE source (les pièces, leurs notes, les parties : rien d'autre).
C'est un travail d'ÉCRITURE : ni READ_ONLY ni PARALLEL (regen_jobs : il passe seul, comme une construction), et, comme l'envoi d'un fichier, il refuse tant qu'une fusion interrompue attend dans data/. L'assemblage vaut 20 minutes
au plus et s'arrête entre deux pièces à la demande de la page (job.cancelled). La complétude de la collection est DÉCLARÉE par l'utilisateur (le geste « Installer cette collection ») : rien ici ne la prouve.
Aucun chemin ne vient de la page : la réserve est data/local/collections/<source>/ (base_upload)."""
import os
import re
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import base_upload  # noqa: E402
import regen_jobs  # noqa: E402
from aero_cycles import SOURCE_ID  # noqa: E402  (la borne de l'identifiant d'une source : celle du schéma des profils)

ACTIONS = ('status', 'assemble', 'drop')


def check(a):
    """{ source, action } et rien d'autre (→ 400 si None)."""
    if not isinstance(a, dict) or set(a) != {'source', 'action'} or a['action'] not in ACTIONS or not isinstance(a['source'], str) or not re.fullmatch(SOURCE_ID, a['source']):
        return None
    return {'source': a['source'], 'action': a['action']}


def is_collection(source):
    """La source a-t-elle un profil à `layout.atomicCollection` ? (le profil, jamais un nom écrit ici)"""
    from aip import sources
    p = sources.load().get(source)
    return bool(p and (p.get('layout') or {}).get('atomicCollection'))


def refusal(r):
    """Un refus de la liste fermée de base_upload, dit dans la réponse du travail (borné, jamais une trace)."""
    return {'ok': False, 'reason': str(r.reason)[:40], **({'code': str(r.code)[:40]} if r.code else {}), 'message': str(r.message or r.reason)[:240]}


def installed_of(data, source, today=None):
    """Le jeu de la collection installé (data/sia/zones/<zone>/, le fichier en vigueur de la règle du profil) : { deposited, amendment, routes } (jours ISO, nombre de voies distinctes), ou None sans jeu ; le fichier est lu borné (80 Mo), le nombre est None s'il ne se lit pas."""
    import datetime
    import safe_json
    from aip import sets, sources
    p = sources.load().get(source)
    zone = p['zone']
    folder = os.path.join(os.path.realpath(data), 'sia', 'zones', zone)
    rule = sets.Rule(p)
    try:
        rels = [f'zones/{zone}/{n}' for n in os.listdir(folder) if rule.dates_of(n) is not None]
    except OSError:
        return None
    found = rule.sets_of(rels, today or datetime.date.today())
    cur = (found.get('inForce') or found.get('next')) if found else None
    if not cur:
        return None
    path = os.path.join(folder, os.path.basename(cur['name']))
    doc, why = safe_json.read(path, 80 * 1024 * 1024, encoding='utf-8') if os.path.isfile(path) and not os.path.islink(path) else (None, 'missing')
    feats = doc.get('features') if not why and isinstance(doc, dict) else None
    routes = len({f['properties'].get('route') for f in feats if isinstance(f, dict) and isinstance(f.get('properties'), dict) and f['properties'].get('sog') == 'airway' and isinstance(f['properties'].get('route'), str)}) if isinstance(feats, list) else None
    index = ((doc.get('collection') or {}).get('index') if isinstance(doc, dict) and isinstance(doc.get('collection'), dict) else None) or {}      # what the capture of the publisher's site wrote (AeroDB, lot C): a deposit has none
    return {'deposited': cur['deposited'], 'amendment': cur['effective'], 'routes': routes, 'verified': isinstance(index, dict) and index.get('verified') is True}


def run(job, args, ctx):
    data, source, action = ctx['data'], args['source'], args['action']
    if not is_collection(source):
        if action == 'status':
            return {'ok': True, 'source': source, 'collection': False}
        return {'ok': False, 'reason': 'unrecognised', 'code': 'not-a-collection', 'message': 'cette source n’est pas une collection'}
    if action == 'status':
        from aip import sources
        known = base_upload._known_routes(os.path.realpath(data), sources.load()[source]['zone'])
        return {'ok': True, 'source': source, 'collection': True, **base_upload.collection_status(data, source), 'known': known, 'installed': installed_of(data, source, ctx.get('today'))}
    if regen_jobs.merge_pending(ctx):  # rien n'est écrit dans data/ tant qu'une fusion y attend
        return {'ok': False, 'reason': 'merge-pending', 'message': 'une fusion interrompue attend dans data/'}
    if action == 'drop':
        return base_upload.collection_drop(data, source)
    job.step('assemblage de la collection', 0, 1, 'étapes')
    try:
        return base_upload.assemble(data, source, today=ctx.get('today'), cancelled=job.cancelled)
    except base_upload.Refused as r:
        return refusal(r)


VERBS = {('base', 'collect'): (run, check)}
