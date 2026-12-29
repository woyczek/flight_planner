"""Les commits de ce poste PAS ENCORE ENVOYÉS et la base sous licence d'usage personnel (A1d, suite de C1 ; décision de l'ergonome du 29 déc. 2026).

`git push` envoie TOUT l'historique pas encore envoyé : un ancien commit qui porte des octets sous licence partirait après une reconstruction sans cette source, même si l'état net de l'arbre est « libre ».
1. `superseded` : les chemins de sia/base/ dont un commit pas encore envoyé porte des octets que HEAD n'a plus (écrasés par un commit plus récent, ou retirés). Ces octets-là, la garde de l'état net ne
   les voit pas : data_sync les juge par `publish_guard.doubt` (le catalogue, jamais l'enregistrement d'aujourd'hui) et bloque dans le doute (`guard-unpushed`), le premier envoi sans amont compris.
2. Le geste de SORTIE, un verbe du lanceur (`plan`, puis `apply` sur l'empreinte du plan que l'utilisateur a vu) : retirer des commits pas encore envoyés ce qui touche sia/base/, les fichiers restant en place
   sur le poste. Jamais d'office ; seuls les commits pas encore envoyés sont touchés ; AUCUN fichier du dossier n'est écrit (ni lu pour être réécrit) : la branche change de commit, l'index suit
   (`reset --mixed`), les fichiers de la base restent sur le disque, octet pour octet, et la garde les retient ensuite par son chemin normal. Ce qui n'était pas de la base (fiches, vols…) reste commité
   et repart au prochain envoi. L'ancien HEAD est gardé dans refs/sog/avant-retrait-<date> (jamais poussé : seule la branche part). Refusé sans rien changer pendant une fusion ou un rebase, ou si
   une autre synchronisation tient le verrou. Une panne au milieu remet la branche et l'index comme avant.
Bibliothèque standard seulement ; aucun réseau (aucun fetch : l'amont est celui que le dernier passage a lu)."""
import hashlib
import json
import os
import re
import sys
import time

import publish_guard

REF = 'refs/sog/avant-retrait-'
LISTED = 50      # chemins nommés dans le plan (le total est dit à part)


def _git():
    import data_sync      # à l'appel, jamais à l'import : data_sync importe ce module
    return data_sync


def pending(D, data, target):
    """Les arguments de plage des commits pas encore envoyés : `target..HEAD`, ou HEAD seul quand la branche distante n'existe pas encore (premier envoi)."""
    return [f'{target}..HEAD'] if target and D.git(data, 'rev-parse', '--verify', '--quiet', target)[0] == 0 else ['HEAD']


def touched(data, target):
    """({ chemin de sia/base/ : {blobs écrits par les commits pas encore envoyés} }, nombre de ces commits) ; une lecture git qui échoue lève (jamais un envoi sans jugement)."""
    D = _git()
    code, out = D.git(data, 'log', '-m', '--no-renames', '--format=%x01%H', '--raw', '--no-abbrev', '-z', *pending(D, data, target), '--', publish_guard.BASE)
    if code:
        raise RuntimeError('Lecture des commits de ce poste impossible : rien n\'a été envoyé.')
    seen, commits, toks, i = {}, set(), out.split('\0'), 0
    while i < len(toks):
        t = toks[i].lstrip('\n')
        if t.startswith('\x01'):
            commits.add(t[1:])
            i += 1
        elif t.startswith(':') and i + 1 < len(toks):
            f = t.split()
            if len(f) >= 5 and f[4][:1] != 'D':      # un fichier retiré n'écrit rien : ses octets sont ceux d'un commit plus ancien, lu à son tour
                seen.setdefault(toks[i + 1], set()).add(f[3])
            i += 2
        else:
            i += 1
    return seen, len(commits)


def head_blobs(data):
    """{ chemin de sia/base/ : blob } de HEAD."""
    D = _git()
    code, out = D.git(data, 'ls-tree', '-r', '-z', 'HEAD', '--', publish_guard.BASE)
    if code:
        raise RuntimeError('Lecture des commits de ce poste impossible : rien n\'a été envoyé.')
    head = {}
    for e in out.split('\0'):
        meta, _, path = e.partition('\t')
        if path and len(meta.split()) >= 3:
            head[path] = meta.split()[2]
    return head


def superseded(data, target):
    """Les chemins de sia/base/ dont un commit pas encore envoyé porte des octets que HEAD n'a plus (un autre blob, ou le fichier retiré depuis) : triés."""
    seen, _n = touched(data, target)
    if not seen:
        return []
    head = head_blobs(data)
    return sorted(p for p, blobs in seen.items() if blobs - {head.get(p)})


# ---------------------------------------------------------------------------------------------------------------- le geste de sortie
def _state(data):
    """(plan, target, head) : ce que le geste ferait, sans rien changer. plan { ok, code, commits, files, filesTotal, zones, kept, target, fingerprint, message } ; `code` : '' si le geste est possible, sinon
    no-repo, rebasing, merging, no-upstream, nothing."""
    D = _git()
    plan = {'ok': False, 'code': '', 'commits': 0, 'files': [], 'filesTotal': 0, 'zones': [], 'kept': 0, 'target': '', 'fingerprint': '', 'message': ''}

    def no(code, message):
        return {**plan, 'code': code, 'message': message}, '', ''
    if not D.is_repo(data):
        return no('no-repo', 'data/ n’est pas un dépôt git (ou git est absent).')
    if D._busy(data):
        return no('rebasing', 'Un rebase est en cours dans data/ : à terminer ou annuler à la main. Rien n’est changé.')
    if os.path.exists(os.path.join(data, '.git', 'MERGE_HEAD')):
        return no('merging', 'Une fusion attend dans data/ : à régler d’abord (un passage de synchronisation la termine). Rien n’est changé.')
    target, _remote = D._target(data)
    seen, n = touched(data, target)
    if not seen:
        return no('nothing', 'Aucun commit de ce poste, pas encore envoyé, ne touche la base : rien à retirer.')
    _, head = D.git(data, 'rev-parse', 'HEAD')
    _, tsha = D.git(data, 'rev-parse', '--verify', '--quiet', target) if target else (1, '')
    names = sorted(seen)
    code, others = D.git(data, 'diff', '--name-only', '-z', f'{tsha}..HEAD' if tsha else 'HEAD', '--', ':(exclude)' + publish_guard.BASE) if tsha else (0, '')
    kept = len([x for x in others.split('\0') if x]) if code == 0 else 0
    zones = sorted({k[0] for p in names if (k := publish_guard._key(p))})
    fp = hashlib.sha1('\n'.join([head, tsha, *(f'{p}\t{",".join(sorted(seen[p]))}' for p in names)]).encode('utf-8', errors='replace')).hexdigest()[:16]
    return {**plan, 'ok': True, 'commits': n, 'files': names[:LISTED], 'filesTotal': len(names), 'zones': zones, 'kept': kept, 'target': tsha, 'fingerprint': fp,
            'message': ''}, tsha, head


def plan(data):
    """Le plan du geste (lecture seule, aucun réseau) : voir _state."""
    return _state(data)[0]


def apply(data, confirm, author='POSTE'):
    """Le geste, sur l'empreinte du plan que l'utilisateur a vu : la branche reprend un seul commit au-dessus de l'amont (`target`, ou aucun parent au premier envoi) dont l'arbre est celui de HEAD SANS sia/base/
    (celui de l'amont pour ce dossier) ; les fichiers du dossier ne sont ni écrits ni lus. Rend le plan plus { retired, ref } ; refusé ou en échec : { ok: False, code, message } et RIEN n'est changé."""
    D = _git()
    p, target, head = _state(data)
    if not p['ok']:
        return p
    if not isinstance(confirm, str) or confirm != p['fingerprint']:
        return {**p, 'ok': False, 'code': 'stale', 'message': 'La liste a changé depuis que vous l’avez vue : rien n’est retiré, relisez-la.'}
    who, env = D._identity(author if isinstance(author, str) and author else 'POSTE')
    ref, idx = f'{REF}{time.strftime("%Y%m%d-%H%M%S")}', os.path.join(data, '.git', 'sog-unsent.index')
    moved = False
    try:
        _, old_tree = D.git(data, 'rev-parse', f'{head}^{{tree}}', check=True)
        ienv = dict(env, GIT_INDEX_FILE=idx)
        D.git(data, 'read-tree', head, env=ienv, check=True)
        if D.git(data, 'ls-files', '--', publish_guard.BASE.rstrip('/'), env=ienv)[1]:
            D.git(data, 'rm', '-r', '--cached', '-q', '--', publish_guard.BASE.rstrip('/'), env=ienv, check=True)
        if target and D.git(data, 'rev-parse', '--verify', '--quiet', f'{target}:{publish_guard.BASE.rstrip("/")}')[0] == 0:
            D.git(data, 'read-tree', f'--prefix={publish_guard.BASE}', f'{target}:{publish_guard.BASE.rstrip("/")}', env=ienv, check=True)
        _, new_tree = D.git(data, 'write-tree', env=ienv, check=True)
        _, target_tree = D.git(data, 'rev-parse', f'{target}^{{tree}}') if target else (1, '')
        if target and new_tree == target_tree:
            new = target      # rien d'autre que la base n'attendait : la branche reprend l'amont
        else:
            msg = f'Retrait de la base des commits pas encore envoyés ({p["filesTotal"]} fichier(s), {p["commits"]} commit(s)) : {author}'
            _, new = D.git(data, *who, 'commit-tree', new_tree, *(('-p', target) if target else ()), '-m', msg, env=env, check=True)
        D.git(data, 'update-ref', ref, head, check=True)      # l'état d'avant, gardé (jamais poussé : seule la branche part)
        D.git(data, 'update-ref', '-m', 'retrait de la base non envoyée', 'HEAD', new, head, check=True)      # compare-and-swap : un HEAD qui a bougé échoue
        moved = True
        D.git(data, 'reset', '-q', '--mixed', 'HEAD', check=True)      # l'index suit la branche ; le dossier n'est pas touché
    except Exception as e:      # jamais le texte de git à l'écran (un chemin, un nom d'utilisateur) : une phrase constante, le détail au journal
        if sys.stderr:
            sys.stderr.write(f'  Retrait de la base non envoyée en échec : {D.clean_text(str(e), data)[:300]}\n')
        for undo in ((('update-ref', 'HEAD', head, new), ('reset', '-q', '--mixed', 'HEAD')) if moved else ()) + (('update-ref', '-d', ref),):      # la branche a bougé, l'index non : tout remis comme avant ; chaque pas est tenté
            try:
                D.git(data, *undo)
            except Exception:
                pass
        return {**p, 'ok': False, 'code': 'failed', 'message': 'Le retrait a échoué : rien n’est changé dans data/ (le détail est dans le journal du lanceur).'}
    finally:
        try:
            os.remove(idx)
        except OSError:
            pass
    return {**p, 'ok': True, 'code': '', 'retired': p['filesTotal'], 'ref': ref,
            'message': f'{p["filesTotal"]} fichier(s) de la base retiré(s) de {p["commits"]} commit(s) pas encore envoyé(s) ; les fichiers restent sur ce poste. État d’avant gardé dans {ref}.'}


def _safe(fn, *args):
    """Une lecture git qui échoue (lève) : une phrase constante, jamais le texte de git."""
    try:
        return fn(*args)
    except Exception:
        return {'ok': False, 'code': 'failed', 'message': 'La lecture des commits de ce poste a échoué : rien n’est changé dans data/.'}


def route(data, lock, body=None):
    """Les deux routes du lanceur (GET : le plan ; POST { confirm, author } : le geste). `lock` : le verrou des synchronisations : tenu par une autre, le geste est refusé sans rien changer."""
    if not lock.acquire(blocking=False):
        return {'ok': False, 'code': 'busy', 'message': 'Une synchronisation tourne : rien n’est changé. Réessayez à sa fin.'}
    try:
        if body is None:
            return _safe(plan, data)
        try:
            a = json.loads(body or b'{}')
        except ValueError:
            a = {}
        a = a if isinstance(a, dict) else {}
        author = str(a.get('author') or '').upper()
        author = author if re.fullmatch(r'[A-Z0-9]{2,5}', author) else 'POSTE'
        return _safe(apply, data, a.get('confirm'), author)
    finally:
        lock.release()
