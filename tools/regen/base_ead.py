"""Le verbe « base/ead » : les documents d'une source lus par le compte EAD de l'utilisateur, à son GESTE (la Lituanie : l'ENR 3.1, 3.2, 3.3 et 4.4 de l'EAD Basic AIP Library) — jeu « base » du lanceur, chargé par regen_jobs.load_verbs() (SOG-0745, lot D, 1er déc. 2026).

`base/ead` { source, action } — rien d'autre ; `source` : l'identifiant d'une source dont le profil prend l'EAD (`intake` : ead) ; `action` :
  · 'status' : ce que le geste fera, connu AVANT le geste et SANS rien demander à l'EAD : { ok, source, zone, n, documents: [les noms] } — de quoi dire « {n} documents seront lus avec votre accès EAD » ; un refus { ok: false, reason, code: 'not-ead', message } pour une autre source ;
  · 'take'   : le geste : la session EAD, les documents du profil (un par son nom exact), leurs pages lues par l'enfant borné, le jeu posé par l'écrivain ordinaire (base_upload.ead_install) ; rend le résultat de l'écrivain avec `via: 'ead'` et `documents` ; ou un refus
               { ok: false, reason, code, message } : no-credentials, library-unavailable, country-or-section-unavailable, missing-or-ambiguous-documents, document-unavailable-or-invalid, failed (l'état de la prise) ou le refus du lecteur (no-points, unread-direction, bad-values…).
C'est un travail d'ÉCRITURE : ni READ_ONLY ni PARALLEL (il passe seul, comme `base/collect`), et il refuse tant qu'une fusion interrompue attend dans data/. Le secret est lu par UNE fonction (regen_jobs._ead_credentials, appelée par aip.ead_take) et ne passe dans aucun résultat,
aucune ligne du journal, aucun argument ni message d'erreur. Aucun chemin ne vient de la page ; la page ne dit que la source."""
import os
import re
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import base_upload  # noqa: E402
import regen_jobs  # noqa: E402
from aero_cycles import SOURCE_ID  # noqa: E402  (la borne de l'identifiant d'une source : celle du schéma des profils)

ACTIONS = ('status', 'take')      # « status » : comme les autres verbes, le geste de LECTURE d'un verbe d'écriture (regen_jobs ne le prend pas pour le dernier travail qui a écrit)


def check(a):
    """{ source, action } et rien d'autre (→ 400 si None)."""
    if not isinstance(a, dict) or set(a) != {'source', 'action'} or a['action'] not in ACTIONS or not isinstance(a['source'], str) or not re.fullmatch(SOURCE_ID, a['source']):
        return None
    return {'source': a['source'], 'action': a['action']}


def refusal(r):
    """Un refus de base_upload, dit dans la réponse du travail (borné, jamais une trace : le message est déjà débarrassé du secret par aip.ead_take)."""
    return {'ok': False, 'reason': str(r.reason)[:40], **({'code': str(r.code)[:60]} if r.code else {}), 'message': str(r.message or r.reason)[:300]}


def run(job, args, ctx):
    source, action = args['source'], args['action']
    if action == 'status':
        try:
            return {'ok': True, **base_upload.ead_plan(source)}
        except base_upload.Refused as r:
            return refusal(r)
    if regen_jobs.merge_pending(ctx):  # rien n'est écrit dans data/ tant qu'une fusion y attend
        return {'ok': False, 'reason': 'merge-pending', 'message': 'une fusion interrompue attend dans data/'}
    if not ctx.get('secrets'):      # jamais un dossier relatif au dossier de travail du lanceur
        return {'ok': False, 'reason': 'unrecognised', 'code': 'no-credentials', 'message': 'aucun accès à l’EAD n’est déclaré'}
    job.step('lecture des documents par l’EAD', 0, 1, 'étapes')
    try:
        return base_upload.ead_install(ctx['data'], source, ctx['secrets'], today=ctx.get('today'))
    except base_upload.Refused as r:
        return refusal(r)


VERBS = {('base', 'ead'): (run, check)}
