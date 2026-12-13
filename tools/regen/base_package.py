"""Le verbe « base/package » : le paquet complet de l'eAIP d'un État (les Pays-Bas, l'Estonie) pris sur le site de son éditeur, au GESTE de l'utilisateur seulement — jeu « base » du lanceur, chargé par regen_jobs.load_verbs() (SOG-0746, lot E, 1er déc. 2026).

`base/package` { source, action } — rien d'autre ; `source` : l'identifiant d'une source dont le profil prend le paquet sur un site (`intake` : fetch et deposit-package, `host` dans la table de aip/sites.py) ; `action` :
  · 'find' : le premier geste. DEUX requêtes à l'éditeur, dites telles quelles (la page des téléchargements, puis une requête `Range: bytes=0-0` ; UNE seule si l'édition en vigueur est déjà installée) ; rend { ok, source, zone, host, requests, max, free, space, current: { edition, name, size (null : non annoncée), installed, over, ok }, next: { edition, name } | null } : de quoi dire « {édition} du {date} : {taille} Mo seront pris sur {hôte} », l'édition suivante (nommée, sans bouton), « déjà installée », « au-delà du plafond », la place libre. Rien n'est écrit. Ouvrir la fiche ne fait AUCUNE requête : seul ce geste en fait ;
  · 'take' : le second geste. Les contrôles de `find` sont REFAITS, puis le paquet de l'édition EN VIGUEUR est pris par blocs (UNE requête à la fois, sans reprise, 30 minutes au plus, annulable entre deux blocs) et posé comme un dépôt (`base_upload.receive`) ; rend le résultat de l'écrivain avec `via: 'fetch'`, `host`, `edition` ; ou { ok: false, cancelled: true } ; ou un refus { ok: false, reason, code, message } (refused : l'éditeur refuse, changed, too-large, network, space, deadline, merge-pending, not-a-package…).
C'est un travail d'ÉCRITURE : ni READ_ONLY ni PARALLEL, jamais appelé par une route de lecture ; il refuse tant qu'une fusion interrompue attend dans data/. L'adresse est dérivée du profil et de la page de l'éditeur CÔTÉ lanceur : la page ne dit que la source. Un refus de l'éditeur n'est jamais contourné ; le dépôt à la main reste la sortie de tous les refus."""
import os
import re
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import regen_jobs  # noqa: E402
from aero_cycles import SOURCE_ID  # noqa: E402  (la borne de l'identifiant d'une source : celle du schéma des profils)

ACTIONS = ('find', 'take')
MAX_ZONES = 60


def check(a):
    """{ source, action } et, pour `take` seulement, `edition` (la date de l'édition que le plan a annoncée : la prise refuse, `changed`, si l'éditeur en a publié une autre) ; rien d'autre (→ 400 si None)."""
    if not isinstance(a, dict) or not {'source', 'action'} <= set(a) <= {'source', 'action', 'edition'} or a['action'] not in ACTIONS or not isinstance(a['source'], str) or not re.fullmatch(SOURCE_ID, a['source']):
        return None
    if 'edition' in a and (a['action'] != 'take' or not isinstance(a['edition'], str) or not re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}', a['edition'])):
        return None
    return {'source': a['source'], 'action': a['action'], **({'edition': a['edition']} if 'edition' in a else {})}


def refusal(reason, code, message):
    """Un refus dit dans la réponse du travail (borné, jamais une trace)."""
    return {'ok': False, 'reason': str(reason)[:40], **({'code': str(code)[:60]} if code else {}), 'message': str(message)[:300]}


def run(job, args, ctx, opener=None):
    from aip import package_fetch, sources
    source, action = args['source'], args['action']
    profile = sources.load().get(source)
    if profile is None or 'fetch' not in profile['intake'] or 'deposit-package' not in profile['intake']:
        return refusal('unrecognised', 'not-a-package', 'cette source ne prend pas son paquet sur un site')
    if opener is None:
        import aero_fetch
        opener = aero_fetch.PackageOpener
    data, today = ctx['data'], ctx.get('today')
    try:
        if action == 'find':
            found = package_fetch.find(profile, opener, data, today)
            return {k: v for k, v in found.items() if not k.startswith('_')}
        if regen_jobs.merge_pending(ctx):  # rien n'est écrit dans data/ tant qu'une fusion y attend
            return refusal('merge-pending', None, 'une fusion interrompue attend dans data/')
        job.step('prise du paquet', 0, 1, 'octets')
        code, answer, found = package_fetch.take(profile, opener, data, today, edition=args.get('edition'), cancelled=job.cancelled, step=lambda done, total: job.step('prise du paquet', done, total, 'octets'), merge_pending=lambda: regen_jobs.merge_pending(ctx))
    except package_fetch.SiteError as e:
        if e.reason == 'cancelled':
            return {'ok': False, 'cancelled': True, 'message': 'prise annulée : rien n’est installé'}
        return refusal(e.reason, None, e.message)
    if code != 200 or not isinstance(answer, dict) or not answer.get('ok'):
        return refusal((answer or {}).get('reason', 'unrecognised') if isinstance(answer, dict) else 'unrecognised', (answer or {}).get('code') if isinstance(answer, dict) else None, (answer or {}).get('message', 'le paquet n’est pas reconnu') if isinstance(answer, dict) else 'le paquet n’est pas reconnu')
    return {**answer, 'via': 'fetch', 'host': profile['host'], 'edition': found['current']['edition']}


def check_plan(a):
    """`base/package-plan` { zones } et rien d'autre (→ 400 si None)."""
    if not isinstance(a, dict) or set(a) != {'zones'} or not isinstance(a['zones'], list) or not 1 <= len(a['zones']) <= MAX_ZONES or not all(isinstance(z, str) and re.fullmatch(r'[a-z]{2,4}', z) for z in a['zones']):
        return None
    return {'zones': sorted(set(a['zones']))}


def _opener(ctx):
    if ctx.get('package_opener') is not None:      # crochet des essais (jamais posé par le lanceur) : un faux site
        return ctx['package_opener']
    import aero_fetch
    return aero_fetch.PackageOpener


def plan_run(job, args, ctx):
    """SOG-0746 (amendé, 11 déc. 2026) : ce que « Mettre à jour » prendrait, dit AVANT le lancement, avec le poids et le VRAI nombre de requêtes (la page des téléchargements puis une requête `Range` par paquet, au plus quatre
    paquets) : rien n'est pris, rien n'est écrit. C'est le premier pas de « Mettre à jour » du côté de la page, sous le geste de l'utilisateur ; un travail passant seul comme `find` (il parle à l'éditeur)."""
    from aip import package_run
    try:
        return {'ok': True, **package_run.plan(ctx['data'], set(args['zones']), _opener(ctx), ctx.get('today'), cancelled=job.cancelled)}
    except Exception as e:
        return {'ok': False, 'reason': 'failed', 'message': regen_jobs.clean_error(f'{type(e).__name__}: {e}', ctx)[:200]}


def phase(job, args, ctx):
    """La sous-phase « paquet complet » de « Mettre à jour » : ne prend QUE les sources de `args['packages']` (celles que la page a montrées à l'utilisateur) ; une mise à jour sans `packages` ne prend rien ; ne lève jamais."""
    from aip import package_run
    try:
        wanted = {x['source']: x['edition'] for x in args.get('packages') or []}
        if not wanted:
            return {'results': [], 'stopped': None}
        if regen_jobs.merge_pending(ctx):  # rien n'est écrit dans data/ tant qu'une fusion y attend
            return {'results': [], 'stopped': 'merge-pending'}
        return package_run.run(ctx['data'], set(args['zones']), wanted, _opener(ctx), ctx.get('today'), say=job.log, cancelled=job.cancelled,
                               step=lambda done, total: job.step('prise du paquet', done, total, 'octets'), merge_pending=lambda: regen_jobs.merge_pending(ctx))
    except Exception as e:
        return {'results': [], 'stopped': 'failed', 'message': regen_jobs.clean_error(f'{type(e).__name__}: {e}', ctx)[:200]}


VERBS = {('base', 'package'): (run, check), ('base', 'package-plan'): (plan_run, check_plan)}
