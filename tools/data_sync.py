"""Synchronisation git du pool de données (docs/technique/INDEX_DONNEES.md § 9, étape 8), appelée par le lanceur
(tools/launch.py : GET /__setup/sync-status, POST /__setup/sync, bouton « Synchroniser » de l'en-tête, shared/sync.js).

Un passage de synchronisation (run) :
  1. les fichiers du pool modifiés sur ce poste (POOL, hors index régénérés et copies de conflits) sont commités, au nom
     du trigramme connecté (auteur du commit) ;
  2. la branche distante est récupérée (fetch) puis fusionnée (merge, pas de rebase : l'historique n'est jamais
     réécrit, une seule fusion à résoudre) ;
  3. fichier en conflit → fusion par le lanceur, fiche par fiche (resolve) : les données sont découpées à une fiche
     par fichier (semaine d'un pilote, utilisateur, mission) — la plus récente (updated_at) l'emporte, l'autre est
     gardée dans <dossier>/_conflits/ et signalée ; les deux fichiers qui regroupent plusieurs fiches sont fusionnés
     entrée par entrée (missions/affectations.json par mission, pilote et rôle ; missions/affectations_log.json, journal
     en ajout seul : réunion) ;
  4. le résultat est poussé (push).

Essai sans toucher au vrai dépôt : python tools/data_sync.py --essai (dépôt distant et deux copies dans un dossier
temporaire, modifications croisées, conflits, vérifications).
"""
import contextlib, datetime, functools, hashlib, json, os, re, shutil, subprocess, sys, tempfile, threading, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import console_log  # la console du lanceur : le détail d'un échec (journal_failure)
import data_guard  # .js du pool : format des fichiers de données seulement (jamais de code commité)
import sync_unsent  # les commits pas encore envoyés : jugés un à un (A1d), et le geste qui en retire la base sous licence
import publish_guard  # une zone construite avec une source sous licence personnelle ne part que si la coche la couvre

# chemins synchronisés (relatifs à data/) ; index régénérés et repère du lanceur exclus ; sia/base : base aéronautique
# publiée par zone par le poste qui la reconstruit (shared/sia_base.js, publish), lue par les téléphones (mode GitHub) —
# les fichiers du SIA eux-mêmes (sia/*.xml) restent hors du dépôt ; airline : réglages de la compagnie partagés avec
# l'appli V3 (airline/map_profiles.json écrit par le studio des cartes ; settings.json, fleet.json écrits par l'appli)
# registry : le registre français réduit à cinq colonnes (registry/fr_immat.json, SOG-0341, Q-0060), écrit par le lanceur à la reprise de l'export, jamais l'exploitant
POOL = ['disponibilites', 'utilisateurs', 'config', 'missions', 'cr', 'atc', 'odv', 'sia/base', 'airline', 'registry']
EXCLUDE = [':(exclude,glob)**/_index.json', ':(exclude,glob)**/_conflits/**', ':(exclude,glob)**/.defa_instance']
# index des dossiers : régénérés par le lanceur (et par l'appli en mode GitHub, depuis l'arbre), jamais suivis par git ;
# une copie suivie dans le dépôt (écrite par une version précédente de l'appli) est retirée du suivi, jamais fusionnée
INDEXES = [':(glob)**/_index.json']
# chemins du pool que seul un geste de l'utilisateur commite (« Synchroniser » : run(gesture=True)) ; un passage de fond
# (mise à jour au démarrage du lanceur, échange périodique du cadre) les laisse sur le poste : une zone de la base à
# moitié écrite par une reconstruction ne part jamais d'elle-même (le travail de construction, D5, commite la sienne)
# registry/ : un fichier de ~3 Mo qui ne part qu'à un geste (« Synchroniser »), jamais seul en fond
GESTURE_ONLY = ['sia/base/', 'registry/']
BUILD_GAP = 600  # s : une écriture de sia/base plus récente dit qu'une construction est en cours (building)
TIMEOUT = 120
CLONE_TIMEOUT = 1800      # le clone (le plus long des appels git d'un geste) : « Arrêter la suite » attend au plus cela une commande git en cours (tools/suite_stop_jobs.py)

try:
    import yaml  # PyYAML : updated_at des fichiers YAML (sinon : expression régulière)
except ImportError:  # pragma: no cover
    yaml = None


ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
# exécutables cherchés dans le PATH seulement, jamais dans le dossier courant (un git.exe déposé dans la suite)
os.environ['NoDefaultCurrentDirectoryInExePath'] = '1'
# options de chaque appel : rien de ce que contiendrait un .git/config reçu d'ailleurs ne lance de commande
# (core.fsmonitor), pas de transport « ext:: » (commande arbitraire), pas de sous-module suivi
# core.safecrlf=false : la suite écrit en LF ; sur Windows (core.autocrlf=true) chaque git add disait « LF will be replaced
# by CRLF the next time Git touches it », une ligne par fichier dans le journal du lanceur (31 oct. 2026) ; la conversion
# ne change pas (le dépôt garde LF), seul l'avertissement se tait
HARDEN = ['-c', 'core.fsmonitor=false', '-c', 'protocol.ext.allow=never', '-c', 'submodule.recurse=false', '-c', 'core.safecrlf=false']
_git = []


def git_exe():
    """Chemin absolu de git, pris dans le PATH hors du dossier de la suite ; '' s'il est absent."""
    if not _git:
        root = os.path.normcase(os.path.realpath(ROOT))
        dirs = [d for d in os.environ.get('PATH', '').split(os.pathsep)
                if d.strip() and os.path.isabs(d) and not (os.path.normcase(os.path.realpath(d)) + os.sep).startswith(root + os.sep)]
        _git.append(shutil.which('git', path=os.pathsep.join(dirs)) or '')
    return _git[0]


def git_cmd(*args):
    """git durci (HARDEN) avec ses arguments ; git absent : 'git' (l'appel échoue proprement)."""
    return [git_exe() or 'git', *HARDEN, *args]


def git_env():
    """Git sans question dans le terminal ni fenêtre d'identifiants ; SSH sans question non plus (clé ou rien ; hôte
    inconnu accepté à la première connexion, refusé s'il a changé)."""
    return dict(os.environ, GIT_TERMINAL_PROMPT='0', GCM_INTERACTIVE='never',
                GIT_SSH_COMMAND=os.environ.get('GIT_SSH_COMMAND', 'ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o ConnectTimeout=15'))


# ---- dépôt distant de synchronisation (premier lancement : adresse précisée, vérifiée, jamais bloquante)
# git@hôte:chemin, ssh://[utilisateur@]hôte[:port]/chemin, http(s)://hôte[:port]/chemin : jamais de mot de passe ni de
# jeton dans l'adresse (il finirait en clair dans data/.git/config) — en https, aucune partie identifiant du tout : le
# jeton seul en nom d'utilisateur (https://ghp_…@github.com/…) est la forme courante ; en ssh, l'utilisateur (git@) est
# normal ; jamais de « - » en tête
REMOTE_RE = re.compile(r'^(?:\w[\w.-]*@\w[\w.-]*:[\w./~-]+'
                       r'|ssh://(?:\w[\w.-]*@)?\w[\w.-]*(?::\d+)?/[\w./~-]+'
                       r'|https?://\w[\w.-]*(?::\d+)?(?:/[^\s@]*)?)$')
REMOTE_HELP = 'Adresse invalide : git@hôte:compte/dépôt.git ou https://hôte/compte/dépôt.git (sans mot de passe ni jeton dans l’adresse).'


def same_repo(a, b):
    """Même dépôt, quelle que soit la forme de l'adresse (https, ssh, git@hôte:…, .git final, utilisateur)."""
    def norm(u):
        u = re.sub(r'^(?:[a-z+]+://)?(?:[^@/]+@)?', '', (u or '').strip().lower())
        return re.sub(r'(?:\.git)?/*$', '', u.replace(':', '/', 1))
    return bool(a and b) and norm(a) == norm(b)


def gitlab_instance(value):
    """L'instance GitLab du dépôt des données : https://hôte[:port] sous sa forme normalisée (espaces et « / » final ôtés, minuscules,
    500 caractères au plus, ASCII seulement : pas de chemin, d'identifiants, de « @ », de requête ni de fragment), sinon None. La seule
    règle : secrets_save, gitlab_admin_save, gitlab_cfg et gitlab_where de tools/launch.py la lisent ici (audit de Sécurisation, 23 déc. 2026)."""
    v = str(value or '').strip().rstrip('/').lower()      # plus de 500 caractères : refusée, jamais coupée (un hôte coupé serait un autre hôte)
    return v if len(v) <= 500 and re.fullmatch(r'https://[A-Za-z0-9.-]+(?::\d+)?', v, re.ASCII) else None


def remote_info(data):
    """Dépôt distant de data/ : { repo, remote (nom), url, branch }."""
    if not is_repo(data):
        return {'repo': False, 'remote': '', 'url': '', 'branch': ''}
    br, _, remote = branch_info(data)
    # adresse rendue à la page : sans partie identifiant (un dépôt réglé à la main peut porter un jeton dans .git/config)
    url = clean_text(git(data, 'remote', 'get-url', remote)[1], data) if remote else ''
    return {'repo': True, 'remote': remote, 'url': url, 'branch': br}


def journal_failure(what, *reports, data=''):
    """Le détail d'un échec à la CONSOLE du lanceur, une ligne par compte rendu : « {what} ({reason}) : {message} » (le motif
    seulement s'il y en a un). La page ne montre plus le texte libre d'un échec (il peut porter la sortie de git ou le texte
    d'une exception) : la console est le seul endroit où il reste. Le texte passe par clean_text (ni identifiant d'adresse, ni
    chemin de ce poste), ses retours à la ligne sont ôtés (un message ne peut pas fabriquer une ligne de console) et seule sa
    fin est gardée (300 signes : git dit le pourquoi à la fin). Rien n'est dit pour une réussite (ok n'est pas faux), pour une question posée à
    l'utilisateur (ask) ni pour un changement de dépôt à confirmer (refused vrai) ; ne lève jamais ; la réponse n'est pas touchée."""
    for r in reports:
        try:
            if not isinstance(r, dict) or r.get('ok') is not False or r.get('ask') or r.get('refused') is True:
                continue
            why = ' '.join(clean_text(r.get('message') or r.get('cause') or '', data).split())[-300:]
            reason = ' '.join(clean_text(r.get('reason') or '', data).split())[:40]
            console_log.emit(f'  {what}{f" ({reason})" if reason else ""} : {why}')
        except Exception:
            pass


def journaled(what, data_first=True):
    """Décorateur : le compte rendu d'échec que la fonction rend va aussi à la console (journal_failure) ; il est rendu tel
    quel. data_first : le premier argument est le dossier des données (il est nettoyé du texte)."""
    def wrap(fn):
        @functools.wraps(fn)
        def inner(*a, **k):
            r = fn(*a, **k)
            journal_failure(what, r, data=a[0] if data_first and a and isinstance(a[0], str) else '')
            return r
        return inner
    return wrap


@journaled('Dépôt distant', data_first=False)
def check_remote(url):
    """Le dépôt répond-il ? git ls-remote, sans question (identifiants, clé SSH) ; rend { ok, message, branches }."""
    url = (url or '').strip()
    if not REMOTE_RE.match(url):
        return {'ok': False, 'message': REMOTE_HELP, 'branches': []}
    if not git_exe():
        return {'ok': False, 'message': 'Git n’est pas installé sur cet ordinateur.', 'branches': []}
    try:
        r = _run(git_cmd('ls-remote', '--heads', '--', url), capture_output=True, text=True, encoding='utf-8',
                           errors='replace', env=git_env(), timeout=30)
    except subprocess.TimeoutExpired:
        return {'ok': False, 'message': 'Pas de réponse en 30 s (réseau, adresse, pare-feu).', 'branches': []}
    except OSError as e:
        return {'ok': False, 'message': clean_text(str(e)), 'branches': []}
    out = (r.stdout + r.stderr).strip()
    if r.returncode:
        if re.search(r'Permission denied|publickey|Authentication failed|could not read Username|403|401|terminal prompts disabled', out, re.I):
            msg = 'Le dépôt existe peut-être, mais l’accès est refusé : clé SSH (adresse git@…) ou identifiants enregistrés dans Git (adresse https://…) à régler sur cet ordinateur.'
        elif re.search(r'not found|does not exist|Repository not found|404', out, re.I):
            msg = 'Dépôt introuvable à cette adresse.'
        elif re.search(r'Could not resolve|unable to access|Connection|timed out', out, re.I):
            msg = 'Hôte injoignable (réseau, nom d’hôte, pare-feu).'
        else:
            msg = clean_text(out)[-300:] or 'Échec de git ls-remote.'
        return {'ok': False, 'message': msg, 'branches': []}
    branches = [l.split('refs/heads/', 1)[1] for l in r.stdout.splitlines() if 'refs/heads/' in l]
    return {'ok': True, 'message': f'Le dépôt répond : {len(branches)} branche(s).', 'branches': branches}


@journaled('Dépôt distant')
def set_remote(data, url, allowed=()):
    """Adresse du dépôt distant de data/ (dépôt distant de la branche, sinon origin, créé au besoin). Seulement vers le
    dépôt actuel ou l'un des dépôts admis (allowed : celui de la configuration, ou celui que l'utilisateur vient de
    confirmer dans la fenêtre du lanceur) : une page piégée enverrait sinon toutes les données ailleurs au
    « Synchroniser » suivant. Refus : { ok: False, refused: True, current }."""
    url = (url or '').strip()
    if not REMOTE_RE.match(url):
        return {'ok': False, 'message': REMOTE_HELP}
    if not is_repo(data):
        return {'ok': False, 'message': 'data/ n’est pas encore un dépôt git : l’adresse servira à récupérer les données.'}
    info = remote_info(data)
    name = info['remote'] or 'origin'
    if not any(same_repo(url, u) for u in (info['url'], *allowed)):
        return {'ok': False, 'refused': True, 'current': info['url'],
                'message': 'Autre dépôt que celui des données : changement à confirmer dans la fenêtre du lanceur.'}
    code, out = git(data, 'remote', 'set-url', '--', name, url) if info['remote'] else git(data, 'remote', 'add', '--', name, url)
    return {'ok': code == 0, 'message': f'Dépôt distant « {name} » : {url}' if code == 0 else out}


def clean_text(text, data=''):
    """Texte de git rendu à la page ou journalisé : jamais d'identifiant dans une adresse (« https://compte:jeton@hôte » →
    « https://hôte » ; un mot de passe qui contient « @ » aussi : l'identifiant va jusqu'au DERNIER « @ » avant le premier
    « / »), jamais le chemin de ce poste (dossier des données → « data », dossier de la suite → « suite », dossier personnel
    et dossiers d'utilisateurs → « ~ ») (SOG-0911c)."""
    s = re.sub(r'://[^\s/]*@', '://', str(text or ''))
    for base, name in ((data, 'data'), (ROOT, 'suite'), (os.path.expanduser('~'), '~')):  # data/ d'abord : il est souvent sous la suite, la suite sous le dossier personnel
        if base and base != '~' and len(base) > 3:  # jamais « / » ni « C:\ » pris pour un dossier personnel
            # chemin donné et chemin réel (data/ atteint par une jonction dans les espaces de travail), « \\ », « / » et « \\\\ »
            # (le chemin dans le texte d'une erreur Python est celui de sa représentation : barres doublées)
            full = {os.path.abspath(base), os.path.realpath(base)}
            slashed = full | {f.replace('\\', '/') for f in full}
            for b in sorted(slashed | {f.replace('\\', '\\\\') for f in full}, key=len, reverse=True):
                s = re.sub(re.escape(b), name, s, flags=re.I)
    # tout autre dossier d'utilisateur (un chemin d'un autre poste ou d'un autre compte, dans un message d'ssh ou de git)
    # the name of the account, with a SPACE in it (« Jean Dupont ») when a separator follows it: the whole name goes, never a fragment of it (ALPHA 7)
    for pattern in (r"[A-Za-z]:[\\/]+Users[\\/]+(?:[^\\/'\"\r\n]+(?=[\\/])|[^\\/\s'\"]+)", r"(?<![\w.~-])/[A-Za-z]/Users/(?:[^/'\"\r\n]+(?=/)|[^/\s'\"]+)", r"(?<![\w.~-])/Users/(?:[^/'\"\r\n]+(?=/)|[^/\s'\"]+)", r"(?<![\w.~-])/home/(?:[^/'\"\r\n]+(?=/)|[^/\s'\"]+)"):  # pas au milieu d'une adresse (« https://hôte/home/page »)
        s = re.sub(pattern, '~', s, flags=re.I)
    return s


def lit(env=None):
    """Environnement de git où chaque chemin est un nom de fichier, jamais un motif (« [ab].json » n'emporte pas a.json ni
    b.json) : pour toute commande qui reçoit des chemins de fichiers ; jamais pour POOL, EXCLUDE ou INDEXES (des motifs)."""
    return dict(env or git_env(), GIT_LITERAL_PATHSPECS='1')


_STATS = {'n': 0, 's': 0.0}      # les commandes git d'un passage de synchronisation : leur nombre et leur durée (res['timings'], SOG-0149)


STOPPING = threading.Event()      # « Arrêter la suite » : posé, un passage de synchronisation ne lance plus aucune commande git, sauf `merge --abort` (la commande en cours finit) ; seul le fil d'un passage (run) est arrêté
_PASS = threading.local()


ACTIVE = {}      # fil → l'heure (civile) où sa commande git en cours est coupée au plus tard (son délai) : « Arrêter la suite » dit combien de temps elle attend


@contextlib.contextmanager
def running(secs):
    """La commande git de ce fil tourne pour `secs` secondes au plus (son délai) ; retirée en sortant."""
    ACTIVE[threading.get_ident()] = time.time() + secs
    try:
        yield
    finally:
        ACTIVE.pop(threading.get_ident(), None)


def _run(cmd, timeout=TIMEOUT, **kw):
    """UN SEUL point de lancement de git dans ce module : la commande est déclarée (`running`) pour son délai, de sorte que « Arrêter la suite » sait ce qu'elle attend (left) ; tout subprocess git de ce
    fichier passe ici (un cas le vérifie)."""
    with running(timeout):
        return subprocess.run(cmd, timeout=timeout, **kw)


def left():
    """Secondes qui restent, au plus, à la commande git la plus lente en cours (0 s : aucune)."""
    return max([e - time.time() for e in list(ACTIVE.values())] + [0])


class Stopping(RuntimeError):
    """La suite s'arrête : le passage de synchronisation s'interrompt entre deux commandes git ; l'état laissé est celui d'une panne (settle le reprend au passage suivant)."""


def git(data, *args, env=None, check=False):
    """git -C data … ; rend (code, texte) : git réussi, sa sortie standard seule — ses avertissements (sortie d'erreur :
    « LF will be replaced by CRLF », …) vont au journal, jamais lus comme un chemin ou une valeur ; git en échec, sortie et
    erreurs (le message rendu à la page)."""
    if STOPPING.is_set() and getattr(_PASS, 'on', False) and args != ('merge', '--abort'):      # la seule commande qui part encore : l'annulation d'une fusion (data/ ne reste pas en fusion ni marqué de conflits), courte, dans un fil que l'arrêt attend
        raise Stopping('la suite s’arrête')
    t0 = time.monotonic()
    try:
        r = _run(git_cmd('-C', data, *args), capture_output=True, text=True, encoding='utf-8', errors='replace',
                           env=env or git_env(), timeout=TIMEOUT)
    except (OSError, subprocess.SubprocessError) as e:
        if check:
            raise RuntimeError(clean_text(str(e), data))
        return 1, clean_text(str(e), data)
    finally:
        _STATS['n'] += 1
        _STATS['s'] += time.monotonic() - t0
    if r.returncode == 0:
        _journal(args, r.stderr, data)
        return 0, r.stdout.strip()
    out = clean_text((r.stdout + r.stderr).strip(), data)
    if check:
        raise RuntimeError(out or f'git {" ".join(args)} : échec')
    return r.returncode, out


# longueur des chemins confiés à une seule commande git : Windows refuse une ligne de commande de plus de 32 767 caractères
# ([WinError 206] « The filename or extension is too long ») ; une reconstruction de base ou un dossier reçu change des
# milliers de fichiers d'un coup
PATHS_CHUNK = 20000


def git_paths(data, *head, paths, env=None, check=False):
    """`git -C data <head> -- <paths>` en autant de commandes que la ligne de commande de Windows l'exige (PATHS_CHUNK
    caractères de chemins au plus par commande) ; rend (code, texte) de la dernière, ou de la première en échec (hors check).
    Pour toute commande qui prend une liste de fichiers (add -A, reset, rm --cached) : un résultat ne dépend pas de la découpe."""
    res, chunk, size = (0, ''), [], 0
    for p in [*paths, None]:
        if p is None or (chunk and size + len(p) + 3 > PATHS_CHUNK):
            if chunk:
                res = git(data, *head, '--', *chunk, env=env, check=check)
                if res[0]:
                    return res
            chunk, size = [], 0
        if p is not None:
            chunk.append(p)
            size += len(p) + 3
    return res


def _journal(args, err, data=''):
    """Avertissements d'une commande git réussie (lignes « warning: ») : au journal du lanceur (sa console), pas dans ce
    que lit le code ; le reste de sa sortie d'erreur (avancement d'un push, …) est laissé."""
    lines = [x for x in err.splitlines() if x.startswith('warning:')]
    if lines and sys.stderr:
        try:
            sys.stderr.write(''.join(f'git {args[0] if args else ""} : {clean_text(x, data)[:300]}\n' for x in lines[:20]))
        except (OSError, ValueError):
            pass


def unmerged(data):
    """Fichiers en conflit, lus dans l'index (git ls-files -u -z) : des chemins de l'index, jamais une ligne d'un message
    de git ; sans guillemets ni échappement (-z)."""
    try:
        out = _run(git_cmd('-C', data, 'ls-files', '-u', '-z'), capture_output=True, env=git_env(), timeout=TIMEOUT)
    except (OSError, subprocess.SubprocessError):
        return []
    if out.returncode:
        return []
    return sorted({e.split('\t', 1)[1] for e in out.stdout.decode('utf-8', errors='replace').split('\0') if '\t' in e})


def merge_pending(data):
    """Une fusion attend dans data/ (MERGE_HEAD) : le message qui le dit ; '' sinon. Un commit du lanceur fait pendant
    une fusion en attente la conclurait avec tout l'index, ou git le refuse : chaque commit le vérifie d'abord, avant
    d'écrire quoi que ce soit dans data/."""
    if os.path.exists(os.path.join(data, '.git', 'MERGE_HEAD')):
        return ('Une fusion attend dans data/ (passage de synchronisation interrompu) : rien n’est écrit ni commité ; '
                '« Synchroniser » l’annule et refait la fusion.')
    return ''


def blob(data, stage, path):
    """Contenu d'une version d'un fichier en conflit (1 base, 2 la nôtre, 3 la leur) ; None si absente."""
    try:
        r = _run(git_cmd('-C', data, 'show', f':{stage}:{path}'), capture_output=True, env=git_env(), timeout=TIMEOUT)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def is_repo(data):
    """Vrai si data/ est un dépôt git et que git est disponible sur ce poste."""
    return os.path.isdir(os.path.join(data, '.git')) and bool(git_exe())


def branch_info(data):
    """Branche, branche suivie (amont), dépôt distant."""
    _, br = git(data, 'rev-parse', '--abbrev-ref', 'HEAD')
    code, up = git(data, 'rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{u}')
    up = up if code == 0 else ''
    remote = up.split('/', 1)[0] if up else ''
    if not remote:
        _, rs = git(data, 'remote')
        remote = (rs.split() or [''])[0]
    return br, up, remote


def pool_entries(data, spec=None):
    """Fichiers du pool (ou d'autres chemins : spec) modifiés, ajoutés ou supprimés sur ce poste (non commités) : des
    couples (code d'état sur deux caractères, chemin). Un renommage donne le nouveau chemin, puis l'ancien en « D »
    (l'ancien disparaît : c'est une suppression) ; une copie, l'ancien chemin tel quel."""
    try:  # sortie brute, -z : l'espace de tête du code d'état compte (pas de strip) ; chemins sans guillemets
        out = _run(git_cmd('-C', data, 'status', '--porcelain', '-z', '-uall', '--', *(spec or [*POOL, *EXCLUDE])),
                             capture_output=True, env=git_env(), timeout=TIMEOUT).stdout.decode('utf-8', errors='replace')
    except (OSError, subprocess.SubprocessError):
        return []
    items, files = out.split('\0'), []
    i = 0
    while i < len(items):
        e = items[i]
        if len(e) > 3:
            files.append((e[:2], e[3:]))
            if e[0] in 'RC':  # renommage ou copie : l'ancien chemin suit
                i += 1
                files.append(('D ' if e[0] == 'R' else '  ', items[i]))
        i += 1
    return files


def pool_changes(data, spec=None):
    """Fichiers du pool (ou d'autres chemins : spec) modifiés, ajoutés ou supprimés sur ce poste (non commités)."""
    return [p for _, p in pool_entries(data, spec)]


# SOG-0347 (Q-0058, 16 nov. 2026) : le lanceur n'envoie plus tout seul ce qui supprime ou ce qui est massif. Un passage qui
# porterait une SUPPRESSION de fichier suivi, ou plus de ASK_FILES fichiers changés à la main, s'arrête et demande ;
# les ajouts et les modifications partent seuls, comme avant. L'utilisateur répond « Envoyer » ou « Remettre comme dans le
# dépôt » (decision) ; sa réponse porte l'empreinte de la liste qu'il a vue : une liste qui a changé depuis redemande.
ASK_FILES = 20
ASK_LISTED = 200  # chemins rendus à la page (le nombre total les accompagne)


def stamp_of(data, p):
    """Taille et date de modification (ns) d'un fichier de data/, sans suivre un lien (lstat) ; « - » s'il n'existe pas (une
    suppression) : ce que l'empreinte d'une demande ajoute aux noms et aux états, pour qu'un fichier modifié de nouveau
    redemande (SOG-0347, audit : l'empreinte ne couvrait que les noms)."""
    try:
        s = os.lstat(os.path.join(data, *p.split('/')))
        return f'{s.st_size}:{s.st_mtime_ns}'
    except (OSError, ValueError):
        return '-'


def ask_of(entries, gesture=False, build=False, data=''):
    """La demande d'un passage : None quand tout part seul ; sinon { why (« delete » et/ou « many »), deleted, deletedTotal,
    changed, changedTotal, limit, fingerprint }. entries : les couples (code, chemin) que le passage commiterait. Sans geste
    de l'utilisateur, les chemins GESTURE_ONLY restent sur le poste (hors de la demande) ; build : le travail de construction
    de la base commite ses propres chemins GESTURE_ONLY (hors de la demande aussi) ; data : le dossier, dont la taille et
    la date de chaque fichier de la liste entrent dans l'empreinte (stamp_of)."""
    es = {p: xy for xy, p in entries if (gesture and not build) or not any(p.startswith(g) for g in GESTURE_ONLY)}
    names = sorted(es)
    deleted = [p for p in names if 'D' in es[p]]
    why = (['delete'] if deleted else []) + (['many'] if len(names) > ASK_FILES else [])
    if not why:
        return None
    fp = hashlib.sha1('\n'.join(f'{es[p]}\t{p}\t{stamp_of(data, p) if data else ""}' for p in names).encode('utf-8', errors='replace')).hexdigest()[:16]
    return {'why': why, 'deleted': deleted[:ASK_LISTED], 'deletedTotal': len(deleted), 'changed': names[:ASK_LISTED],
            'changedTotal': len(names), 'limit': ASK_FILES, 'fingerprint': fp}


# ---- écart entre data/ et sa sauvegarde git distante : seuils [à synchroniser, alerte] ; surchargeables dans
# data/config/suite.json, clé « sync » ({ "changes": [20, 100], … })
DIVERGENCE = {
    'changes': [20, 100],  # fichiers du pool modifiés sur ce poste, pas encore envoyés
    'age_h': [48, 168],  # âge (heures) de la plus ancienne modification non envoyée
    'behind': [10, 50],  # commits du dépôt distant pas encore reçus
    'ahead': [1, 20],  # commits locaux pas encore envoyés (envoi échoué)
    'outside': [1, 50],  # fichiers modifiés hors du pool : jamais envoyés par « Synchroniser »
}


def thresholds(data):
    """Seuils d'alerte de divergence (DIVERGENCE), surchargés par config/suite.json › sync s'ils sont bien formés."""
    t = {k: list(v) for k, v in DIVERGENCE.items()}
    try:
        with open(os.path.join(data, 'config', 'suite.json'), encoding='utf-8') as f:
            o = json.load(f).get('sync') or {}
        for k, v in o.items():
            if k in t and isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
                t[k] = v
    except (OSError, ValueError, AttributeError):
        pass
    return t


def is_trial(data):
    """Jeu d'essai (tools/jeu_essai.py : repère data_tree.js « jeu_essai: true ») : pas de sauvegarde attendue."""
    try:
        with open(os.path.join(data, 'data_tree.js'), encoding='utf-8') as f:
            return 'jeu_essai: true' in f.read(4000)
    except OSError:
        return False


def outside_changes(data):
    """Fichiers modifiés ou nouveaux de data/ hors du pool (références, SIA…) : ignorés par « Synchroniser »."""
    return pool_changes(data, ['.', *[f':(exclude){p}' for p in POOL], *EXCLUDE, ':(exclude)local/**'])


def oldest_age_h(data, files):
    """Âge en heures du plus ancien des fichiers donnés (modifications locales en attente) ; 0 sans fichier lisible."""
    now, ages = time.time(), []
    for p in files:
        try:
            ages.append((now - os.path.getmtime(os.path.join(data, p))) / 3600)
        except OSError:
            pass  # fichier supprimé
    return round(max(ages), 1) if ages else 0


def divergence(data, st):
    """Niveau d'écart : none (rien à sauvegarder), ok, warn (à synchroniser), alert ; raisons [{ code, n, seuil }]."""
    if not st.get('repo'):
        if is_trial(data):
            return {'level': 'none', 'reasons': [{'code': 'trial'}]}
        return {'level': 'alert', 'reasons': [{'code': 'no_repo' if git_exe() else 'no_git'}]}
    reasons, level = [], 'ok'
    rank = {'ok': 0, 'warn': 1, 'alert': 2}

    def bump(lv, r):
        nonlocal level
        reasons.append(r)
        if rank[lv] > rank[level]:
            level = lv
    if not st.get('remote'):
        bump('alert', {'code': 'no_remote'})
    if st.get('merging'):
        bump('alert', {'code': 'merging'})
    if st.get('rewritten'):
        bump('alert', {'code': 'rewritten'})
    t = thresholds(data)
    for code, n in (('changes', st.get('changes', 0)), ('age_h', st.get('oldest_h', 0) if st.get('changes') else 0),
                    ('behind', st.get('behind', 0)), ('ahead', st.get('ahead', 0)), ('outside', len(st.get('outside') or []))):
        warn, alert = t[code]
        if n >= alert:
            bump('alert', {'code': code, 'n': n, 'seuil': alert})
        elif n >= warn:
            bump('warn', {'code': code, 'n': n, 'seuil': warn})
    return {'level': level, 'reasons': reasons}


PATHS_MAX = 200  # chemins rendus par status() (changed, toPush) : le nombre total les accompagne


def status(data, fetch=False):
    """État pour l'en-tête : dépôt, branche, modifications locales, commits à envoyer / à recevoir, écart avec la
    sauvegarde distante (divergence : niveau et raisons)."""
    if not is_repo(data):
        st = {'repo': False}
        st['divergence'] = divergence(data, st)
        return st
    br, up, remote = branch_info(data)
    fetchOk = None  # SOG-0911 : None = aucun fetch demandé ; faux = le dépôt distant n'a pas répondu, `behind` est celui du dernier fetch réussi
    if fetch and remote:
        fetchOk = git(data, 'fetch', '--quiet', remote)[0] == 0
    fetched = fetchOk is True
    ahead = behind = 0
    if up:
        code, out = git(data, 'rev-list', '--left-right', '--count', f'HEAD...{up}')
        if code == 0 and len(out.split()) == 2:
            ahead, behind = map(int, out.split())
    merging = os.path.exists(os.path.join(data, '.git', 'MERGE_HEAD'))
    entries = pool_entries(data)
    changes = [p for _, p in entries]
    # les chemins à envoyer, noms seuls (jamais le contenu), 200 au plus avec leur nombre : modifiés ici (pas encore
    # commités) et ceux des commits qui attendent l'envoi — pour la carte Synchronisation (1er nov. 2026)
    pushing = []
    if up and ahead:
        code, out = git(data, 'diff', '--name-only', '-z', f'{up}...HEAD')
        pushing = sorted({p for p in out.split('\0') if p}) if code == 0 else []
    names = sorted(set(changes))
    st = {'repo': True, 'branch': br, 'upstream': up, 'remote': remote, 'changes': len(changes),
          'changed': names[:PATHS_MAX], 'changedTotal': len(names), 'toPush': pushing[:PATHS_MAX], 'toPushTotal': len(pushing),
          'oldest_h': oldest_age_h(data, changes), 'outside': outside_changes(data)[:200],
          'ahead': ahead, 'behind': behind, 'merging': merging, 'fetched': fetched, 'fetchOk': fetchOk, 'last': last_sync(data),
          'lastPush': last_push(data, up),
          'rewritten': bool(up) and rewritten(data, up), 'ask': ask_of(entries, data=data)}  # SOG-0347 : ce qu'un passage de fond demanderait
    st['divergence'] = divergence(data, st)
    kept, st['guarded'] = publish_guard.split(data, changes)      # A1d : ce que la garde tient sur le poste, dit AVANT le geste (la carte Synchronisation)
    st['guardedHeld'] = len(changes) - len(kept) if st['guarded'] else 0
    return st


def last_sync(data):
    """Résultat du dernier passage de synchronisation de ce poste (data/local/sync.json) ; None s'il n'y en a pas."""
    return _read_local(data, 'sync.json', LOCAL_JSON_MAX)


LAST_PUSH = 'last_push.json'
LOCAL_JSON_MAX = 1 << 20  # sync.json : listes de fiches en conflit ou refusées comprises
LAST_PUSH_MAX = 4096
AT_RE = re.compile('[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z')


def _read_local(data, name, limit):
    """Un fichier de data/local/ lu comme NON FIABLE (une fusion peut en apporter un suivi et forgé : taille bornée, profondeur,
    lien, NaN : tools/safe_json.py) ; un objet, ou None quoi qu'il arrive (SOG-0911)."""
    try:
        import safe_json
        doc, why = safe_json.read(os.path.join(data, 'local', name), limit, encoding='utf-8')
    except Exception:
        return None
    return doc if not why and isinstance(doc, dict) else None


def _write_local(data, name, doc, **dump):
    """Un fichier de data/local/ écrit sans jamais suivre un lien : le temporaire voisin est retiré d'abord (un lien déposé à sa
    place), ouvert en création exclusive ('x'), puis posé par os.replace (qui remplace le lien lui-même, jamais sa cible)."""
    folder = os.path.join(data, 'local')
    os.makedirs(folder, exist_ok=True)  # local/ : propre au poste, ignoré par git
    path = os.path.join(folder, name)
    tmp = path + '.tmp'
    try:
        os.unlink(tmp)
    except OSError:
        pass
    try:
        with open(tmp, 'xb') as f:
            f.write(json.dumps(doc, ensure_ascii=False, **dump).encode('utf-8'))
        os.replace(tmp, path)
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _read_last_push(data):
    """last_push.json : { at (date UTC exacte ou None), ok (booléen ou None) } ; None sans fichier lisible. Un champ qui n'a pas
    la forme attendue est inconnu, jamais repris tel quel (SOG-0911)."""
    got = _read_local(data, LAST_PUSH, LAST_PUSH_MAX)
    if got is None:
        return None
    at, ok = got.get('at'), got.get('ok')
    return {'at': at if isinstance(at, str) and AT_RE.fullmatch(at) else None, 'ok': ok if isinstance(ok, bool) else None}


def _write_last_push(data, at, ok):
    _write_local(data, LAST_PUSH, {'at': at, 'ok': ok})


def _push_from_reflog(data, up):
    """Date (UTC, comme sync.json) du dernier envoi vu par la copie locale de la branche distante (son reflog : « update by
    push »), ou '' : un poste dont data/ ne garde pas encore le fichier last_push.json (SOG-0911)."""
    if not up:
        return ''
    code, out = git(data, 'reflog', 'show', '--date=iso-strict', '--format=%gd%x09%gs', f'refs/remotes/{up}')
    if code:
        return ''
    for line in out.splitlines():
        sel, _, subject = line.partition('\t')
        m = re.search(r'@\{(.+)\}$', sel)
        if m and subject.startswith('update by push'):
            try:
                when = datetime.datetime.fromisoformat(m.group(1))
            except ValueError:
                return ''
            return when.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') if when.tzinfo else ''
    return ''


def last_push(data, up=''):
    """Le dernier envoi RÉUSSI vers le dépôt distant, gardé à part de sync.json (celui-ci est réécrit à chaque passage, un
    échec y efface la dernière réussite) : { at (date UTC du dernier envoi réussi, None si inconnue), ok (le dernier passage
    s'est terminé sans erreur, None si aucun n'a eu lieu depuis) } ; None si ni l'un ni l'autre n'est connu. Sans fichier, la
    date est reprise une fois du reflog de la branche amont (SOG-0911)."""
    got = _read_last_push(data)
    if got is None:
        at = _push_from_reflog(data, up)
        got = {'at': at or None, 'ok': None}
        try:
            _write_last_push(data, got['at'], None)
        except OSError:
            pass
    at, ok = got['at'], got['ok']
    return None if at is None and ok is None else {'at': at, 'ok': ok}


def remember_push(data, result):
    """Un passage terminé : lastPush gardé à part — la date ne change que quand un envoi a réussi (result['pushed']), ok dit
    comment le passage s'est terminé ; rien n'est écrit si rien ne change (SOG-0911)."""
    prev = _read_last_push(data) or {}
    at = result.get('at') if result.get('pushed') else prev.get('at')
    at = at if isinstance(at, str) and AT_RE.fullmatch(at) else None
    ok = bool(result.get('ok'))
    if prev.get('at') != at or prev.get('ok') is not ok or not prev:
        _write_last_push(data, at, ok)


def remember(data, result):
    """Garde le résultat d'un passage de synchronisation dans data/local/sync.json (propre au poste, ignoré par git)."""
    _write_local(data, 'sync.json', {**{k: result.get(k) for k in ('at', 'author', 'committed', 'received', 'pushed', 'conflicts', 'refused', 'ok')}, **({'timings': result['timings']} if 'timings' in result else {}), **({k: result[k] for k in ('message', 'cause', 'step') if result.get(k)} if not result.get('ok') else {})},
                 indent=1)


# ---- fusion fiche par fiche
def parse(raw, path):
    if raw is None:
        return None
    text = raw.decode('utf-8', errors='replace')
    if path.endswith('.json'):
        try:
            return json.loads(text)
        except ValueError:
            return None
    if path.endswith(('.yaml', '.yml')) and yaml:
        try:
            return yaml.safe_load(text)
        except yaml.YAMLError:
            return None
    return None


def stamp(raw, path):
    """updated_at d'une version (fiche), '' sinon."""
    v = parse(raw, path)
    if isinstance(v, dict):
        return str(v.get('updated_at') or v.get('updatedAt') or '')
    m = re.search(rb'^updated_at:\s*[\'"]?([^\'"\r\n]+)', raw or b'', re.M)
    return m.group(1).decode() if m else ''


def keep_copy(data, path, raw, side):
    """Version perdante gardée dans <dossier>/_conflits/ (non synchronisé) ; chemin relatif rendu."""
    d, name = os.path.split(path)
    base, ext = os.path.splitext(name)
    rel = '/'.join(x for x in (d, '_conflits', f'{base}.{side}.{time.strftime("%Y%m%d-%H%M%S")}{ext}') if x)
    full = os.path.join(data, *rel.split('/'))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'wb') as f:
        f.write(raw)
    return rel


# horodatages d'une fiche : ils changent à chaque écriture, jamais le contenu (SOG-0043)
STAMP_KEYS = ('updated_at', 'updatedAt')


def same_content(a, b, path):
    """Vrai si deux versions d'un fichier (octets) disent la même chose : une fois analysées (indentation, ordre des clés, fins de
    ligne sans effet) et, pour une fiche, sans ses horodatages (STAMP_KEYS). Fichier illisible (ni JSON ni YAML) : faux, jamais
    présumé identique."""
    pa, pb = parse(a, path), parse(b, path)
    if pa is None or pb is None:
        return False
    if isinstance(pa, dict) and isinstance(pb, dict):
        pa, pb = ({k: v for k, v in d.items() if k not in STAMP_KEYS} for d in (pa, pb))
    return pa == pb


def merge_records(base, ours, theirs, key):
    """Fusion à trois de listes de fiches (dict) identifiées par key ; conflit (modifiée des deux côtés) : la plus
    récente (updated_at). Rend (liste, conflits)."""
    b = {key(x): x for x in base or []}
    o = {key(x): x for x in ours or []}
    t = {key(x): x for x in theirs or []}
    out, conflicts = [], []
    for k in list(dict.fromkeys([*o, *t])):
        x, y, z = b.get(k), o.get(k), t.get(k)
        if y is None or z is None:  # présente d'un seul côté
            other = z if y is None else y
            if x is not None and other == x:
                continue  # supprimée d'un côté, inchangée de l'autre : supprimée
            out.append(other)
        elif y == z or z == x:
            out.append(y)
        elif y == x:
            out.append(z)
        else:
            conflicts.append(k)
            out.append(y if str(y.get('updated_at') or '') >= str(z.get('updated_at') or '') else z)
    return out, conflicts


def merge_raw(path, raw):
    """Versions d'un fichier du pool fusionnées par les règles de la synchronisation ; raw : {1: base, 2: la nôtre,
    3: la leur} (octets, None si absente ; base absente : reprise d'un poste, tools/data_sync.adopt). Rend (contenu
    retenu, compte rendu { how, conflicts? }, version perdante ou None, côté de la perdante)."""
    base, ours, theirs = (parse(raw[s], path) for s in (1, 2, 3))
    text = lambda doc: (json.dumps(doc, ensure_ascii=False, indent=1) + '\n').encode('utf-8')
    if path.endswith('missions/affectations.json') and isinstance(ours, dict) and isinstance(theirs, dict):
        key = lambda a: f"{a.get('mission')}|{a.get('pilot')}|{a.get('role') or ''}"
        merged, conflicts = merge_records((base or {}).get('assignments'), ours.get('assignments'), theirs.get('assignments'), key)
        doc = {**theirs, **ours, 'assignments': merged,
               'updatedAt': max(str(ours.get('updatedAt') or ''), str(theirs.get('updatedAt') or ''))}
        return text(doc), {'how': 'fiches', 'conflicts': conflicts}, None, ''
    if path.endswith('missions/affectations_log.json') and isinstance(ours, dict) and isinstance(theirs, dict):
        seen, entries = set(), []
        for e in [*(ours.get('entries') or []), *(theirs.get('entries') or [])]:
            k = json.dumps(e, sort_keys=True, ensure_ascii=False)
            if k not in seen:
                seen.add(k)
                entries.append(e)
        entries.sort(key=lambda e: str(e.get('at') or ''))
        doc = {**theirs, **ours, 'entries': entries,
               'updatedAt': max(str(ours.get('updatedAt') or ''), str(theirs.get('updatedAt') or ''))}
        return text(doc), {'how': 'journal'}, None, ''
    # registre signé des utilisateurs (comptes signés, docs/technique/COMPTES_SIGNES.md § 5) : la version la plus haute
    # est gardée, l'autre va dans _conflits/ ; Python ne vérifie rien (les navigateurs vérifient signatures et chaîne)
    if path.endswith('utilisateurs/_registre.json') and isinstance(ours, dict) and isinstance(theirs, dict):
        version = lambda d: (d.get('contenu') or {}).get('version') if isinstance(d.get('contenu'), dict) else None
        vo, vt = version(ours), version(theirs)
        vo, vt = (v if isinstance(v, int) else -1 for v in (vo, vt))
        win, lose, side = (raw[2], raw[3], 'distante') if vo >= vt else (raw[3], raw[2], 'locale')
        return win, {'how': 'registre (version la plus haute)'}, lose, side
    # le registre réduit (SOG-0341, Sécurisation) : un fichier REMPLACÉ en entier à chaque export ; sur un conflit la version de CE POSTE gagne, aucun champ du fichier ne décide (une date, par exemple, serait écrite par le pilote qui veut gagner), pas de copie
    # dans _conflits/ (une table entière). Limite écrite : un fichier trafiqué poussé SANS conflit est repris par tous jusqu'au prochain export d'un poste honnête
    if path.endswith(('registry/fr_immat.json', 'registry/fr_models.json')):      # la table des modèles (lot 5a) suit le registre : même règle
        return (raw[2] if raw[2] is not None else raw[3]), {'how': 'registre réduit (la version de ce poste)'}, None, ''
    # une fiche par fichier : supprimée d'un côté, modifiée de l'autre → gardée ; sinon la plus récente
    if raw[2] is None or raw[3] is None:
        return raw[2] if raw[2] is not None else raw[3], {'how': 'gardée (supprimée d’un côté seulement)'}, None, ''
    mine_wins = stamp(raw[2], path) >= stamp(raw[3], path)
    win, lose, side = (raw[2], raw[3], 'distante') if mine_wins else (raw[3], raw[2], 'locale')
    # les deux versions disent la même chose (horodatage seul, mise en forme) : rien n'est perdu, donc ni copie ni conflit
    if same_content(raw[2], raw[3], path):
        return win, {'how': 'identique (horodatage ou mise en forme seuls)'}, None, ''
    return win, {'how': 'la plus récente'}, lose, side


def resolve(data, path):
    """Fichier en conflit résolu et ajouté ; rend {'path', 'how', 'copy'?}. path : un fichier en conflit de l'index
    (unmerged), jamais un chemin hors de data/."""
    full = data_path(data, path)
    if not full:
        raise RuntimeError(f'chemin en conflit refusé : {path[:200]}')
    if is_index(path):  # index régénéré : retiré du suivi, jamais fusionné (le lanceur le refait)
        git(data, 'rm', '--cached', '-q', '--ignore-unmatch', '--', path, env=lit())
        if os.path.isfile(full):
            os.remove(full)
        return {'path': path, 'how': 'index retiré (régénéré)'}
    out, info, lose, side = merge_raw(path, {s: blob(data, s, path) for s in (1, 2, 3)})
    open(full, 'wb').write(out)
    copy = keep_copy(data, path, lose, side) if lose is not None else ''
    git(data, 'add', '--', path, env=lit())
    return {'path': path, **info, **({'copy': copy} if copy else {})}


WIN_RESERVED = re.compile(r'(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]|conin\$|conout\$)(\..*)?', re.I)


def data_path(data, rel):
    """Chemin relatif à data/ (séparateur « / ») → son chemin complet, ou '' (refusé) : la règle de data_file du lanceur —
    ni « \\ », ni « : » (lecteur, flux NTFS), ni caractère de contrôle, ni chemin absolu, ni composant vide, « . » ou
    « .. », ni composant finissant par un point ou une espace, ni nom de périphérique de Windows, ni nom court 8.3 (« ~chiffre » : GIT~1 est .git), ni « .git » en aucune casse ; le chemin réel reste
    sous data/."""
    if not isinstance(rel, str) or not rel or len(rel) > 400 or rel.startswith('/') or any(c in rel for c in '\\:') or any(
            ord(c) < 32 for c in rel):
        return ''
    parts = rel.split('/')
    if any(x in ('', '.', '..') or x != x.rstrip('. ') or WIN_RESERVED.fullmatch(x) or re.search(r'~\d', x) or x.lower() == '.git' for x in parts):
        return ''
    full = os.path.join(data, *parts)
    base = os.path.normcase(os.path.realpath(data))
    return full if os.path.normcase(os.path.realpath(full)).startswith(base + os.sep) else ''


def is_index(path):
    """Vrai pour un index de dossier régénéré (…/_index.json)."""
    return path == '_index.json' or path.endswith('/_index.json')


def untrack_indexes(data, who, env):
    """Index de dossier suivis par git : retirés du suivi (le fichier reste, le lanceur le refait) et commit. Rend la liste."""
    _, out = git(data, 'ls-files', '--', *INDEXES)
    tracked = [x for x in out.splitlines() if x.strip()]
    if tracked:
        git_paths(data, 'rm', '--cached', '-q', paths=tracked, env=lit(), check=True)
        git(data, *who, 'commit', '-m', 'Index des dossiers retirés du dépôt (régénérés)', env=env, check=True)
    return tracked


def refused_note(res):
    """Fichiers .js refusés à l'envoi (format des données, tools/data_guard.py), et fichiers gardés sur le poste faute de
    geste (GESTURE_ONLY), pour le compte rendu."""
    r = res.get('refused') or []
    note = f" {len(r)} fichier(s) .js refusé(s), pas au format des données : {', '.join(x['path'] for x in r)}." if r else ''
    return note


def _at(data, rev, path, env=None):
    """Les octets du fichier path à la révision rev (« HEAD », une référence) ; None s'il n'y est pas. Les deux reprises de
    data/ (adopt, rewritten_resume) le lisent ainsi (R-C5)."""
    if git(data, 'cat-file', '-e', f'{rev}:{path}')[0]:
        return None
    r = _run(git_cmd('-C', data, 'cat-file', 'blob', f'{rev}:{path}'), capture_output=True, env=env or git_env(), timeout=TIMEOUT)
    return r.stdout if r.returncode == 0 else None


def _identity(author, name=''):
    """Options et environnement git d'un commit au nom du trigramme."""
    who = ['-c', f'user.name={author}', '-c', f'user.email={author.lower()}@defa.local']
    env = dict(git_env(), GIT_AUTHOR_NAME=f'{author}{" " + name if name else ""}', GIT_AUTHOR_EMAIL=f'{author.lower()}@defa.local')
    return who, env


def _busy(data):
    """Vrai si un rebase est en cours dans data/ (la fusion en attente, elle, est réglée par settle)."""
    return any(os.path.isdir(os.path.join(data, '.git', d)) for d in ('rebase-merge', 'rebase-apply'))


def _own_staged(data):
    """Fichiers indexés pendant une fusion en attente qui ne viennent pas d'elle (un « git add » du poste après
    l'interruption) : ni apportés par l'autre branche, ni identiques à sa version ; un fichier changé des deux côtés est
    tenu pour le résultat de la fusion ; les fichiers en conflit n'en sont jamais."""
    staged = set(_files(data, 'diff', '--cached', '--name-only', '-z', 'HEAD')) - set(unmerged(data))
    code, base = git(data, 'merge-base', 'HEAD', 'MERGE_HEAD')
    if not staged or code:
        return sorted(staged)

    def blobs(args, col):
        out = {}
        for e in _files(data, *args):
            meta, _, p = e.partition('\t')
            if p and len(meta.split()) > col:
                out[p] = meta.split()[col]
        return out
    merged = set(_files(data, 'diff', '--name-only', '-z', base, 'MERGE_HEAD'))
    ours = set(_files(data, 'diff', '--name-only', '-z', base, 'HEAD'))
    index, theirs = blobs(('ls-files', '-s', '-z'), 1), blobs(('ls-tree', '-r', '-z', 'MERGE_HEAD'), 2)
    return sorted(p for p in staged if p not in merged or (p not in ours and index.get(p) != theirs.get(p)))


def settle(data):
    """Fusion laissée en attente dans data/ (MERGE_HEAD : passage interrompu, poste éteint en pleine fusion), jamais
    laissée à l'utilisateur ni conclue : un commit de fusion emporterait tout l'index (des fichiers indexés avant
    l'interruption, hors du pool, sans le contrôle des .js) ; annulée (merge --abort : les modifications du poste, indexées
    ou non, restent dans le dossier), le passage refait la fusion proprement. Rend 'annulée' ou '' (rien en attente) ;
    RuntimeError si git refuse de l'annuler."""
    if not os.path.exists(os.path.join(data, '.git', 'MERGE_HEAD')):
        return ''
    # fichiers indexés par ce poste depuis l'interruption : retirés de l'index d'abord (le dossier n'y perd rien), sinon
    # merge --abort (git reset --merge) les ramènerait à la branche — un fichier nouveau serait effacé
    own = _own_staged(data)
    if own:
        git_paths(data, 'reset', '-q', paths=own, env=lit(), check=True)
    code, out = git(data, 'merge', '--abort')
    if code:
        # git refuse : un fichier apporté par la fusion a été modifié depuis dans le dossier ; la page dit lequel mettre de côté
        touched = sorted(set(_files(data, 'diff', '--name-only', '-z')) & set(_files(data, 'diff', '--cached', '--name-only', '-z', 'HEAD')))
        if touched:
            raise RuntimeError('Fusion en attente dans data/ impossible à annuler : fichier(s) modifiés depuis la fusion — '
                               + ', '.join(touched[:20]) + ' ; à copier ailleurs (puis à retirer de data/), puis relancer.')
        raise RuntimeError('Fusion en attente dans data/ impossible à annuler : ' + out[-300:])
    return 'annulée'


def _abort(data):
    """Passage en échec : la fusion commencée est annulée (jamais de dépôt laissé à moitié fusionné) ; rend '' ou ce qui
    reste à dire."""
    if not os.path.exists(os.path.join(data, '.git', 'MERGE_HEAD')):
        return ''
    code, out = git(data, 'merge', '--abort')
    return '' if code == 0 else f' Fusion impossible à annuler : {out[-200:]}'


def _why(e, data=''):
    """Texte d'une erreur pour la page : le message de git, sinon le type d'erreur et son texte (erreur du lanceur) ;
    nettoyé (clean_text : ni identifiant d'adresse, ni chemin du poste)."""
    return clean_text(str(e) if isinstance(e, RuntimeError) else f'Erreur du lanceur pendant la synchronisation ({type(e).__name__} : {e}).',
                      data)


# SOG-0155 : la CAUSE d'un échec de publication, en un code que la page sait dire (le texte de git reste dans `message`, nettoyé)
CAUSES = (
    ('lfs-hook', r'git[- ]lfs|pre-push hook|lfs\.|smudge|filter-process|batch response|LFS'),
    ('remote-refused', r'pre-receive hook declined|remote rejected|hook declined|protected branch|not allowed|forbidden|403|push declined|GH0\d\d|too large|file size'),
    ('auth', r'permission denied|authentication failed|could not read from remote repository.*(publickey|permission)|invalid credentials|access denied|401'),
    ('push-rejected', r'non-fast-forward|\[rejected\]|fetch first|updates were rejected|failed to push some refs'),
    ('conflict', r'conflict|CONFLICT|unmerged|merge failed|would be overwritten'),
    ('network', r'could not resolve|unable to access|connection (timed out|refused|reset|closed)|network is unreachable|does not appear to be a git repository|timed out|early eof|ssh: connect|temporary failure'),
    ('busy', r'rebase (est )?en cours|index\.lock|another git process|Unable to create .*lock'),
)


def cause_of(text):
    """Le code de la cause d'un échec d'après le texte de git ou du lanceur : lfs-hook, remote-refused, auth, push-rejected, conflict, network, busy ; 'other' sinon."""
    t = str(text or '')
    for code, pattern in CAUSES:
        if re.search(pattern, t, re.I):
            return code
    return 'other'


def _settled_note(how):
    return ' Fusion laissée en attente par un passage précédent : annulée, puis refaite.' if how == 'annulée' else ''


def gesture(a, regen, data):
    """Geste « Synchroniser » d'une demande de passage (POST /__setup/sync) : le drapeau gesture de la page est une
    intention, pas une autorisation (un appareil appairé peut l'envoyer) ; tant qu'une construction de la base est en
    cours, sia/base reste sur le poste quel que soit le drapeau : un travail du module Données tourne sur ce lanceur
    (`regen` : ses travaux, None s'il n'en a jamais lancé), ou un fichier de sia/base non commité a été écrit il y a moins
    de 10 min (building : la page V2 écrit la base par son dossier autorisé, sans passer par le lanceur)."""
    if not isinstance(a, dict) or a.get('gesture') is not True:
        return False
    job = ((regen.view() or {}).get('job') or {}) if regen is not None else {}
    return job.get('state') != 'running' and not building(data)


def building(data, gap=BUILD_GAP):
    """Vrai si un fichier de sia/base modifié sur ce poste, pas encore commité, l'a été il y a moins de gap secondes : une
    construction de la base écrit là (page V2 par son dossier autorisé, travail du lanceur), zone par zone ; vue par
    l'heure des fichiers, quel que soit l'écrivain."""
    now = time.time()
    for p in pool_changes(data, [g.rstrip('/') for g in GESTURE_ONLY]):
        try:
            if now - os.path.getmtime(os.path.join(data, *p.split('/'))) < gap:
                return True
        except OSError:
            continue
    return False


def _commit_local(data, who, env, res, label, gesture=False, decision=None, build=False):
    """Fichiers du pool modifiés sur ce poste : un commit « <label> : n fichier(s) » (res['committed']) ; .js hors du format
    des fichiers de données jamais commités (res['refused']) ; sans geste de l'utilisateur, les chemins GESTURE_ONLY
    restent sur le poste (res['held'] : leur nombre). SOG-0347 : un passage qui porterait une suppression ou plus de
    ASK_FILES fichiers changés ne commite rien et demande (res['ask'], ask_of) ; decision { choice: 'send' | 'restore', ask:
    l'empreinte vue } : « send » commite tout, « restore » remet les fichiers suivis comme dans le dépôt (jamais un fichier
    non suivi supprimé, ni commité) ; une empreinte qui ne correspond plus redemande (res['ask']['stale'])."""
    entries = pool_entries(data)
    changes = [p for _, p in entries]
    if not gesture:
        held = [c for c in changes if any(c.startswith(g) for g in GESTURE_ONLY)]
        changes = [c for c in changes if c not in held]
        res['held'] = len(held)
    before = len(changes)
    changes, guarded = publish_guard.split(data, changes)      # la coche du lanceur est relue ici, à chaque envoi (A1d)
    if guarded:
        res['guarded'] = guarded
        res['held'] = res.get('held', 0) + before - len(changes)      # les fichiers gardés par la garde, le manifeste et cities_major compris, s'ajoutent à ceux que seul le geste commite
    # .js hors du format des fichiers de données (tools/data_guard.py) : jamais commités, jamais envoyés — un script
    # glissé dans data/ (page piégée, dossier autorisé) ne se propage pas aux autres postes
    for p in [c for c in changes if c.lower().endswith('.js') and os.path.isfile(os.path.join(data, *c.split('/')))]:
        ok, why = data_guard.check_file(os.path.join(data, *p.split('/')))
        if not ok:
            changes.remove(p)
            res['refused'].append({'path': p, 'why': why})
    ask = ask_of([(xy, p) for xy, p in entries if p in set(changes)], gesture, build, data)
    if ask:
        d = decision if isinstance(decision, dict) else {}
        if d.get('ask') != ask['fingerprint'] or d.get('choice') not in ('send', 'restore'):
            res['ask'] = {**ask, 'stale': bool(d.get('ask'))}
            return
        if d['choice'] == 'restore':
            _put_back(data, changes, env, res)
            return
        res['sentAfterAsk'] = len(changes)
    staged = _stage_index(data, res['guarded'], env) if res.get('guarded') else 0      # A1d : le manifeste publié est celui du poste moins les zones gardées
    if changes or staged:
        if changes:
            git_paths(data, 'add', '-A', paths=changes, env=lit(env), check=True)  # fichiers modifiés seuls (dossier du pool absent : pas d'erreur)
        code, _ = git(data, 'diff', '--cached', '--quiet')
        if code:
            git(data, *who, 'commit', '-m', f'{label} : {len(changes) + staged} fichier(s)', env=env, check=True)
            res['committed'] = len(changes) + staged


def _stage_index(data, guarded, env):
    """A1d (P3) : le manifeste de la base qui part au dépôt n'annonce aucune zone gardée : celui du poste moins elles, mis dans l'INDEX git (hash-object -w --stdin, puis update-index --cacheinfo : arguments fixes,
    jamais de shell) SANS toucher le fichier du poste, qui reste complet. Une zone gardée déjà publiée garde l'entrée du dépôt. Rend 1 si l'index git a changé, 0 sinon (rien à publier, ou identique à HEAD)."""
    try:
        with open(os.path.join(data, *publish_guard.INDEX.split('/')), 'rb') as f:
            local = f.read()
    except OSError:
        return 0
    head = _at(data, 'HEAD', publish_guard.INDEX, env)
    body = publish_guard.published_index(local, head, publish_guard.held_entries(data, local))      # l'entrée d'une zone se juge par son cycle : `guarded` dit seulement qu'il y a quelque chose à filtrer
    if body is None or body == head:
        return 0
    r = _run(git_cmd('-C', data, 'hash-object', '-w', '--stdin'), input=body, capture_output=True, env=env or git_env(), timeout=TIMEOUT)      # par _run, comme tout git de ce fichier : « Arrêter la suite » attend ce processus (K3213)
    sha = r.stdout.decode('ascii', errors='replace').strip()
    if r.returncode or not re.fullmatch(r'[0-9a-f]{40,64}', sha):
        raise RuntimeError('git hash-object : index de la base non écrit')
    git(data, 'update-index', '--add', '--cacheinfo', f'100644,{sha},{publish_guard.INDEX}', env=lit(env), check=True)
    return 1


def ask_what(ask):
    """Ce qui retient un passage, en une proposition : « 2 fichier(s) supprimé(s) à la main et 31 fichiers changés (plus de 20) »."""
    parts = []
    if 'delete' in ask['why']:
        parts.append(f'{ask["deletedTotal"]} fichier(s) supprimé(s) à la main')
    if 'many' in ask['why']:
        parts.append(f'{ask["changedTotal"]} fichiers changés à la main (plus de {ask["limit"]})')
    return ' et '.join(parts)


def ask_message(ask):
    """La phrase d'une demande (res['message'], notification du lanceur) : ce qui retient le passage et ce qu'il attend."""
    return 'Rien n’est envoyé : ' + ask_what(ask) + '. « Envoyer » ou « Remettre comme dans le dépôt » : le lanceur attend votre réponse.'


def ask_note(res):
    """Ce que la réponse à une demande a fait (« Envoyer » : res['sentAfterAsk'] ; « Remettre » : restored, left)."""
    if 'restored' in res:
        return (f' Remis comme dans le dépôt : {res["restored"]} fichier(s)'
                + (f' ; {res["left"]} fichier(s) nouveau(x) laissé(s) sur ce poste, pas envoyé(s) par ce passage' if res['left'] else '')
                + '.' + (f' Vos modifications sont gardées dans {res["ref"]}.' if res.get('ref') else ''))
    return f' Envoyé sur votre accord : {res["sentAfterAsk"]} fichier(s).' if res.get('sentAfterAsk') else ''


def _put_back(data, changes, env, res):
    """« Remettre comme dans le dépôt » : les fichiers de la demande qui sont dans le dernier commit (HEAD) y sont remis,
    dans le dossier et dans l'index (un fichier supprimé revient, un fichier changé redevient ce qu'il était) ; ceux qui n'y
    sont pas (nouveaux, jamais suivis) restent TELS QUELS sur le poste, jamais supprimés, désindexés pour ne pas partir
    (res['restored'], res['left'] : leurs nombres). Chaque chemin est un nom de fichier, jamais un motif."""
    _, tracked = git(data, 'ls-tree', '-r', '-z', '--name-only', 'HEAD')
    have = {x for x in tracked.split('\0') if x}
    back = [p for p in changes if p in have]
    left = [p for p in changes if p not in have]
    lenv = lit(env)
    if back:
        # le filet : les modifications faites à la main (suivies, dans le dossier et l'index) gardées dans une référence avant d'être
        # remises (git stash create : un commit, la pile des remisages partagée n'est pas touchée) ; les nouveaux fichiers ne sont pas touchés
        _, snap = git(data, 'stash', 'create')
        if snap.strip():
            res['ref'] = f'refs/sog/avant-remise-{time.strftime("%Y%m%d-%H%M%S")}'
            git(data, 'update-ref', res['ref'], snap.strip(), check=True)
        git_paths(data, 'checkout', 'HEAD', paths=back, env=lenv, check=True)
    if left:
        git_paths(data, 'reset', '-q', paths=left, env=lenv)  # indexés pendant l'attente : ne partent pas ; le fichier reste
    res['restored'], res['left'] = len(back), len(left)


def _in_the_way(data, x):
    """Vrai si un fichier de ce poste, non suivi, serait écrasé par l'arrivée du chemin x (que le dépôt apporte) : le chemin
    lui-même existe, ou UN DE SES PRÉFIXES existe et n'est pas un dossier (un fichier « cr/a » là où le dépôt veut « cr/a/b.json » :
    git le remplacerait par un dossier) ; un lien est un fichier. Un chemin que data_path refuse (« : », « \\ », nom de
    périphérique…) compte aussi : il peut exister sous un autre système. Les index régénérés, que le lanceur refait, ne comptent pas."""
    if not data_path(data, x):
        return True
    parts = x.split('/')
    base = os.path.realpath(data)
    for i in range(1, len(parts) + 1):
        f = os.path.join(data, *parts[:i])
        if not os.path.lexists(f):
            return False  # le reste n'existe pas non plus : rien n'est en travers
        # un préfixe qui n'est pas un dossier, ou dont le vrai chemin n'est pas celui qu'on attend (lien, et jonction Windows :
        # avant Python 3.12 islink ne la voit pas)
        if i < len(parts) and (os.path.islink(f) or not os.path.isdir(f)
                               or os.path.normcase(os.path.realpath(f)) != os.path.normcase(os.path.join(base, *parts[:i]))):
            return True
    return not is_index(x)


def _discard_state(data, env=None):
    """Ce que « Tout jeter et reprendre le dépôt » ferait, sans rien changer : (plan, cible). plan { ok, lost (chemins
    SUIVIS changés sur ce poste, non commités ou commités et pas encore envoyés), lostTotal, commits (non envoyés), kept
    (fichiers non suivis : jamais touchés), blocked (fichiers non suivis que le dépôt apporterait : le geste est refusé),
    target (sha repris), fingerprint, message }. Le dépôt distant est lu d'abord (fetch)."""
    plan = {'ok': False, 'lost': [], 'lostTotal': 0, 'commits': 0, 'kept': 0, 'blocked': [], 'target': '', 'fingerprint': '', 'message': ''}
    if not is_repo(data):
        return {**plan, 'message': 'data/ n’est pas un dépôt git (ou git est absent).'}, ''
    if _busy(data):
        return {**plan, 'message': 'Un rebase est en cours dans data/ : à terminer ou annuler à la main.'}, ''
    target, remote = _target(data)
    if not target:
        return {**plan, 'message': 'Pas de dépôt distant : rien à reprendre.'}, ''
    code, out = git(data, 'fetch', '--quiet', remote, env=env)
    if code:
        return {**plan, 'message': f'Dépôt distant injoignable : {out[-300:]}'}, ''
    if git(data, 'rev-parse', '--verify', '--quiet', target)[0]:
        return {**plan, 'message': 'Le dépôt distant n’a pas encore cette branche : rien à reprendre.'}, ''
    if rewritten(data, target):
        return {**plan, 'message': 'L’historique du dépôt a été réécrit : « Reprendre le nouvel historique » (Administration › Dépôt distant).'}, ''
    _, head = git(data, 'rev-parse', 'HEAD')
    _, sha = git(data, 'rev-parse', target)
    raw = _run(git_cmd('-C', data, 'status', '--porcelain', '-z', '-uno'), capture_output=True, env=git_env(),
                         timeout=TIMEOUT).stdout.decode('utf-8', errors='replace')
    lines = [(e[:2], e[3:]) for e in raw.split('\0') if len(e) > 3]
    lost = {p for _, p in lines}
    _, unsent = git(data, 'diff', '--name-only', '-z', f'{target}...HEAD')
    lost |= {x for x in unsent.split('\0') if x}
    _, n = git(data, 'rev-list', '--count', f'{target}..HEAD')
    # fichiers que le dépôt apporterait et que ce poste a déjà sans les suivre : jamais écrasés (les index régénérés, que
    # le lanceur refait, ne comptent pas : même règle que _receive)
    _, added = git(data, 'diff', '--name-only', '-z', '--no-renames', '--diff-filter=A', 'HEAD', target)
    blocked = sorted(x for x in added.split('\0') if x and _in_the_way(data, x))
    _, others = git(data, 'ls-files', '--others', '--exclude-standard', '-z')
    names = sorted(lost)
    fp = hashlib.sha1('\n'.join([head, sha, *(f'{xy}\t{p}' for xy, p in sorted(lines)), *(f'{p}\t{stamp_of(data, p)}' for p in names)]).encode('utf-8', errors='replace')).hexdigest()[:16]
    return {**plan, 'ok': not blocked, 'lost': names[:ASK_LISTED], 'lostTotal': len(names), 'commits': int(n or 0),
            'kept': len([x for x in others.split('\0') if x]), 'blocked': blocked[:ASK_LISTED], 'target': sha, 'fingerprint': fp,
            'message': ('' if not blocked else f'{len(blocked)} fichier(s) de ce poste, non suivis, seraient écrasés par le dépôt : le geste est refusé, rien n’est changé.')}, target


def discard_plan(data, env=None):
    """Le plan de « Tout jeter et reprendre le dépôt » (lecture seule, hors le fetch) : voir _discard_state."""
    return _discard_state(data, env)[0]


def discard_apply(data, confirm, env=None):
    """« Tout jeter et reprendre le dépôt » (SOG-0347, geste de l'utilisateur sur ce poste, confirmé sur la liste qu'il a vue :
    confirm est l'empreinte du plan) : les fichiers SUIVIS et les commits pas encore envoyés sont jetés, la branche reprend
    l'état du dépôt distant. Jamais un fichier non suivi supprimé ou écrasé. Rien n'est perdu pour de bon : l'état d'avant
    est gardé dans refs/sog/avant-reprise-<date> (un commit des fichiers suivis, commande git stash create : la pile des
    remisages n'est pas touchée). Rend le plan, plus { discarded, ref }."""
    plan, target = _discard_state(data, env)
    if not plan['ok'] or not target:
        return plan
    if not isinstance(confirm, str) or confirm != plan['fingerprint']:
        return {**plan, 'ok': False, 'stale': True, 'message': 'La liste a changé depuis que vous l’avez vue : rien n’est jeté, relisez-la.'}
    ref = f'refs/sog/avant-reprise-{time.strftime("%Y%m%d-%H%M%S")}'
    _, snap = git(data, 'stash', 'create')  # les fichiers suivis changés, sans toucher ni au dossier ni à la pile des remisages
    git(data, 'update-ref', ref, snap.strip() or 'HEAD', check=True)
    code, out = git(data, 'reset', '--hard', target)
    if code:
        return {**plan, 'ok': False, 'ref': ref, 'message': f'Reprise refusée par git ({out[-200:]}) ; état d’avant gardé dans {ref}.'}
    return {**plan, 'ok': True, 'discarded': plan['lostTotal'], 'ref': ref,
            'message': f'{plan["lostTotal"]} fichier(s) suivis remis comme dans le dépôt'
                       + (f', {plan["commits"]} commit(s) pas encore envoyé(s) jeté(s)' if plan['commits'] else '')
                       + f'. {plan["kept"]} fichier(s) non suivis laissés tels quels ; état d’avant gardé dans {ref}.'}


# historique du dépôt réécrit (sources purgées puis poussé en forcé, 30 oct. 2026) : aucun ancêtre commun avec la branche
# distante ; jamais fusionné, repris par un geste (rewritten_resume)
REWRITTEN_MSG = ('L’historique du dépôt des données a été réécrit : rien n’est fusionné, les écritures de ce poste restent '
                 'dans data/. Réglages › Administration › Dépôt distant : « Reprendre le nouvel historique ».')


def _target(data):
    """(branche distante suivie ou <distant>/<branche>, distant) ; ('', '') sans dépôt distant."""
    br, up, remote = branch_info(data)
    return (up or (f'{remote}/{br}' if remote and br else '')), remote


def rewritten(data, target=''):
    """Vrai si la branche distante déjà récupérée n'a aucun ancêtre commun avec HEAD : son historique a été réécrit."""
    target = target or _target(data)[0]
    if not target or git(data, 'rev-parse', '--verify', '--quiet', target)[0] or git(data, 'rev-parse', '--verify', '--quiet', 'HEAD')[0]:
        return False
    return git(data, 'merge-base', 'HEAD', target)[0] == 1  # 1 : aucun ancêtre commun (sans erreur)


def _tree_match(data, target):
    """Le dernier commit de HEAD dont l'arbre est aussi celui d'un commit du nouvel historique : (ancien, nouveau) ; None
    sinon. La réécriture garde les arbres (mêmes fichiers) : cet état commun sert de base à la reprise."""
    _, theirs = git(data, 'log', '--format=%H %T', target)
    trees = {}
    for line in theirs.splitlines():
        h, _, t = line.partition(' ')
        trees.setdefault(t, h)  # le plus récent d'abord
    _, ours = git(data, 'log', '--format=%H %T', 'HEAD')
    for line in ours.splitlines():
        h, _, t = line.partition(' ')
        if t in trees:
            return h, trees[t]
    return None


def _changed_names(data, a, b):
    """Chemins changés entre deux commits, tels quels (-z : ni guillemets ni octets échappés pour un nom accentué)."""
    _, out = git(data, 'diff', '-z', '--name-only', a, b)
    return [x for x in out.split('\0') if x.strip()]


@journaled('Reprise après réécriture en échec')
def rewritten_plan(data, fetch=True, env=None):
    """Ce que ferait la reprise du nouvel historique, sans rien changer : { ok, rewritten, commits (de ce poste depuis
    l'état commun), files (du pool, reportés), kept (hors du pool : jamais repoussés, gardés dans la référence de
    sauvegarde puis recopiés dans data/ tels que sur ce poste), pending (fichiers du pool pas encore commités, commités
    d'abord), message }."""
    res = {'ok': False, 'rewritten': False, 'commits': 0, 'files': [], 'kept': [], 'pending': 0}
    if not is_repo(data):
        return {**res, 'message': 'data/ n’est pas un dépôt git (ou git est absent).'}
    if _busy(data) or os.path.exists(os.path.join(data, '.git', 'MERGE_HEAD')):
        return {**res, 'message': 'Une fusion ou un rebase est en cours dans data/ : synchroniser d’abord.'}
    target, remote = _target(data)
    if not target:
        return {**res, 'message': 'Pas de dépôt distant : rien à reprendre.'}
    if fetch:
        code, out = git(data, 'fetch', '--quiet', remote, env=env)
        if code:
            return {**res, 'message': f'Dépôt distant injoignable : {out[-300:]}'}
    if not rewritten(data, target):
        return {**res, 'ok': True, 'message': 'L’historique du dépôt n’a pas été réécrit : rien à reprendre.'}
    m = _tree_match(data, target)
    if not m:
        return {**res, 'rewritten': True, 'message': 'Aucun état commun entre ce poste et le nouvel historique : reprise impossible '
                'ici (les fichiers de data/ sont intacts).'}
    old, _new = m
    files = _changed_names(data, old, 'HEAD')
    _, n = git(data, 'rev-list', '--count', '--no-merges', f'{old}..HEAD')
    return {**res, 'ok': True, 'rewritten': True, 'commits': int(n or 0), 'files': [x for x in files if in_pool(x)],
            'kept': [x for x in files if not in_pool(x)], 'pending': len(pool_changes(data)), 'message': ''}


@journaled('Reprise après réécriture en échec')
def rewritten_resume(data, author, name=''):
    """Geste « Reprendre le nouvel historique » : les fichiers du pool de ce poste commités d'abord ; l'ancienne branche
    gardée dans refs/sog/avant-reecriture-<date> (rien n'est supprimé) ; la branche posée sur l'état commun du nouvel
    historique (reset --keep : fichiers du poste hors du pool intacts) ; les fichiers du pool que ce poste avait changés
    depuis cet état y sont reportés en un commit ; un fichier hors du pool n'est jamais repoussé : celui que ce poste avait
    commité depuis l'état commun est recopié dans data/ tel quel, hors suivi ou modifié, jamais commité (le pilote ne tape
    pas de git). Chaque chemin est un nom de fichier, jamais un motif (GIT_LITERAL_PATHSPECS). La synchronisation suivante
    reçoit le reste du nouvel historique (fusion fiche par fiche) et envoie. Rend le plan, plus { ref, moved, copied }."""
    if not re.fullmatch(r'[A-Z0-9]{2,5}', author or ''):
        return {'ok': False, 'message': 'Trigramme de l’auteur manquant ou invalide.'}
    who, env = _identity(author, name)
    plan = rewritten_plan.__wrapped__(data, env=env)      # le plan sans sa ligne de console : celle de la reprise dit le même échec une fois
    if not plan.get('ok') or not plan.get('rewritten'):
        return plan
    res = {**plan, 'committed': 0, 'refused': [], 'ref': '', 'moved': 0, 'copied': 0}
    _commit_local(data, who, env, res, f'Synchronisation {author}')
    lenv = lit(env)  # « [ab].json » est un nom, jamais un motif
    target = _target(data)[0]
    old, new = _tree_match(data, target)
    ref = f'refs/sog/avant-reecriture-{time.strftime("%Y%m%d-%H%M%S")}'
    git(data, 'update-ref', ref, 'HEAD', check=True)
    res['ref'] = ref
    names = _changed_names(data, old, ref)
    pool = [x for x in names if in_pool(x)]
    res['kept'] = [x for x in names if not in_pool(x)]
    code, out = git(data, 'reset', '--keep', new)
    if code:
        return {**res, 'ok': False, 'message': 'Reprise refusée : des fichiers de ce poste seraient écrasés '
                f'({out[-200:]}). Rien n’a changé ; ancien état gardé dans {ref}.'}
    try:
        for p in pool:
            if git(data, 'cat-file', '-e', f'{ref}:{p}')[0] == 0:
                git(data, 'checkout', ref, '--', p, env=lenv, check=True)
            else:
                git(data, 'rm', '-q', '--ignore-unmatch', '--', p, env=lenv, check=True)
        if git(data, 'diff', '--cached', '--quiet')[0]:
            git(data, *who, 'commit', '-m', f'Reprise après réécriture de l’historique ({author}) : {len(pool)} fichier(s)', env=env, check=True)
            res['moved'] = len(pool)
        # fichiers hors du pool commités par ce poste depuis l'état commun : recopiés tels quels (octets), jamais commités
        for p in res['kept']:  # jamais écarté en silence, et AVANT la première écriture : la reprise s'arrête (data/ remis comme avant) et dit le chemin, comme resolve()
            if not data_path(data, p):
                raise RuntimeError(f'chemin refusé : {p[:200]}')
        for p in res['kept']:
            full = data_path(data, p)
            raw = _at(data, ref, p, env)
            if raw is not None:
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, 'wb') as f:
                    f.write(raw)
                res['copied'] += 1
    except RuntimeError as e:
        git(data, 'reset', '--keep', ref)  # remis comme avant le geste
        return {**res, 'ok': False, 'message': f'Reprise interrompue ({_why(e, data)[-200:]}) : data/ remis comme avant.'}
    res.update(ok=True, rewritten=False, message=f'Nouvel historique repris : {res["moved"]} fichier(s) de ce poste reportés ; ancien '
               f'état gardé dans {ref}.' + (f' {res["copied"]} fichier(s) hors des données synchronisées recopiés dans data/ tels '
                                            'quels, jamais envoyés.' if res['copied'] else ''))
    return res


def _receive(data, who, env, res, remote, up, br):
    """Branche distante récupérée et fusionnée, conflits du pool résolus fiche par fiche (res['received'], res['conflicts']).
    Fusion refusée parce qu'elle écraserait des fichiers du poste hors du pool : res['blocked'] (chemins), rien de changé."""
    git(data, 'fetch', remote, env=env, check=True)
    target = up or f'{remote}/{br}'
    code, _ = git(data, 'rev-parse', '--verify', '--quiet', target)
    if code:
        return
    if rewritten(data, target):  # aucun ancêtre commun : jamais fusionné (git refuserait, et sans base la fusion écraserait)
        res['code'] = 'rewritten'
        raise RuntimeError(REWRITTEN_MSG)
    _, before = git(data, 'rev-parse', 'HEAD')
    # fichiers du poste, modifiés ou non suivis (hors du pool : jamais commités), que la fusion écraserait : rien n'est
    # fusionné, le compte rendu les nomme (calculé, pas lu dans le message de git, qui dépend de sa langue)
    _, upstream = git(data, 'diff', '--name-only', f'HEAD...{target}')
    blocked = sorted({x for x in upstream.splitlines() if x.strip()} & set(pool_changes(data, ['.', *EXCLUDE])))
    # A1d : le manifeste complet et cities_major.json, que la garde tient sur le poste, ne font pas refuser la fusion : rangés à part (liste FERMÉE, publish_guard.SHELVABLE), remis comme dans le dépôt le temps de la
    # fusion, puis REMIS quoi qu'il arrive (_restore_shelf) ; les autres fichiers bloqués (une zone gardée que le dépôt a aussi) font refuser comme avant
    guarded = res.get('guarded') or {}
    shelf = [p for p in blocked if guarded and (p in publish_guard.SHELVABLE or publish_guard.zone_file(p, guarded))]
    blocked = [p for p in blocked if p not in shelf]
    if blocked:
        res['blocked'] = blocked
        return
    if shelf:
        try:
            done = publish_guard.shelve(data, shelf, before.strip(), guarded)      # copies relues avant que le fichier du poste soit touché
        except (OSError, ValueError):
            res['code'] = 'shelf-failed'
            _restore_shelf(data)
            raise RuntimeError('Copie de sauvegarde des fichiers de la base tenus sur ce poste impossible : rien n\'a été fusionné, rien n\'est modifié.')
    try:
        for p in (done if shelf else ()):      # seulement ce qui est rangé ET relu ; DANS le try qui annule : un échec ici remet les fichiers rangés comme un échec de la fusion (Sécurisation, A1d)
            if git(data, 'ls-files', '--error-unmatch', '--', p, env=lit(env))[0] == 0:
                git(data, 'checkout', 'HEAD', '--', p, env=lit(env), check=True)
            else:
                os.remove(os.path.join(data, *p.split('/')))
        _merge(data, who, env, res, target, before)
    except BaseException:
        if shelf:
            try:
                _abort(data)      # la fusion commencée est annulée AVANT de remettre les fichiers (git refuserait d'annuler sur des fichiers modifiés)
            finally:
                _restore_shelf(data, res)
        raise
    if shelf:
        _restore_shelf(data, res)
        zones = sorted({k[0] for p in shelf if (k := publish_guard._key(p)) and p not in publish_guard.SHELVABLE})
        if zones:      # les fichiers de ces zones sont aussi au dépôt : la fusion les a laissés au poste, le passage continue sans eux et le dit
            res['code'], res['zones'] = 'guard-held', zones


def _restore_shelf(data, res=None):
    """Remet les fichiers rangés par une fusion (publish_guard.put_back) : fusion faite quand HEAD n'est plus celui d'avant. Appelé après la fusion, après son échec, et au début du passage suivant pour un arrêt au milieu."""
    before, paths = publish_guard.shelved(data)
    if not paths:
        return
    _, head = git(data, 'rev-parse', 'HEAD')
    merged = bool(before) and head.strip() != before
    _, kept = publish_guard.put_back(data, merged, _at(data, before, publish_guard.INDEX) if before else None)
    if kept and res is not None:
        res['shelf'] = 'unreadable'      # un manifeste du poste illisible : la copie est gardée dans data/local/held/, le manifeste reçu reste


def _merge(data, who, env, res, target, before):
    """La fusion de la branche distante et des conflits fiche par fiche (res['received'], res['conflicts'])."""
    # index suivis dans le dépôt distant : la copie locale non suivie (régénérée) bloquerait la fusion — retirée,
    # le lanceur la refait
    _, theirs = git(data, 'ls-tree', '-r', '--name-only', target)  # (ls-tree ne lit pas « :(glob) »)
    _, ours_idx = git(data, 'ls-files', '--', *INDEXES)
    for p in {x for x in theirs.splitlines() if is_index(x)} - set(ours_idx.split()):
        f = os.path.join(data, *p.split('/'))
        if os.path.isfile(f):
            os.remove(f)
    code, out = git(data, *who, 'merge', '--no-edit', target, env=env)
    if code:
        # fichiers en conflit lus dans l'index (jamais dans la sortie de git, où se glissent ses avertissements)
        paths = unmerged(data)
        if not paths:
            raise RuntimeError(out)
        # conflits : fusion fiche par fiche
        for path in paths:
            r = resolve(data, path)
            if r.get('copy') or r.get('conflicts'):
                res['conflicts'].append(r)
        git(data, *who, 'commit', '--no-edit', env=env, check=True)
    _, n = git(data, 'diff', '--name-only', f'{before}..HEAD')
    res['received'] = len([x for x in n.splitlines() if x.strip()])


# motifs ignorés par chaque poste (.git/info/exclude, jamais commité) : un dépôt des données d'avant le modèle
# tools/data_template/.gitignore ne les ignore pas encore
LOCAL_EXCLUDE = ['**/_index.json', '**/_conflits/', '.defa_instance']


def ensure_excludes(data):
    """Index régénérés, copies de conflits et repère du lanceur ignorés par git sur ce poste (.git/info/exclude) ; rend
    les motifs ajoutés."""
    path = os.path.join(data, '.git', 'info', 'exclude')
    try:
        have = open(path, encoding='utf-8').read().splitlines() if os.path.isfile(path) else []
        add = [x for x in LOCAL_EXCLUDE if x not in have]
        if add:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'a', encoding='utf-8', newline='\n') as f:
                f.write(('\n' if have and have[-1].strip() else '') + '# index régénérés, conflits, repère du lanceur (tools/data_sync.py)\n' + '\n'.join(add) + '\n')
        return add
    except OSError:
        return []


@journaled('Synchronisation en échec')
def run(data, author, name='', gesture=False, decision=None, build=False):
    """Un passage de synchronisation ; rend le compte rendu (ok, committed, received, pushed, conflicts, message). gesture :
    l'utilisateur l'a demandé (bouton « Synchroniser ») — seul ce passage commite aussi les chemins GESTURE_ONLY."""
    res = {'ok': False, 'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'author': author, 'committed': 0,
           'received': 0, 'pushed': False, 'conflicts': [], 'refused': []}
    if not is_repo(data):
        res['message'] = 'data/ n’est pas un dépôt git (ou git est absent).'
        return res
    if not re.fullmatch(r'[A-Z0-9]{2,5}', author or ''):
        res['message'] = 'Trigramme de l’auteur manquant ou invalide.'
        return res
    if _busy(data):
        res['message'] = 'Un rebase est en cours dans data/ : à terminer ou annuler à la main.'
        return res
    who, env = _identity(author, name)
    # SOG-0149 : la durée de chaque étape et ce que les commandes git ont coûté, dites dans le compte rendu (data/local/sync.json) : une synchronisation « trop longue » se lit par étape
    begun, marks, last = time.monotonic(), {}, [time.monotonic()]
    _STATS['n'], _STATS['s'] = 0, 0.0
    _PASS.on = True      # ce fil est un passage : « Arrêter la suite » l'arrête entre deux commandes git (STOPPING)

    def mark(step):
        now = time.monotonic()
        marks[step] = round((now - last[0]) * 1000)
        last[0] = now
    try:
        # 0. fusion laissée en attente par un passage interrompu : conclue ou annulée
        res['settled'] = settle(data)
        _restore_shelf(data)      # A1d : des fichiers rangés par une fusion interrompue (arrêt du lanceur au milieu) sont remis avant tout
        mark('settle')
        # 1. modifications de ce poste
        _commit_local(data, who, env, res, f'Synchronisation {author}', gesture, decision, build)
        mark('commit')
        if res.get('ask'):  # SOG-0347 : rien n'est commité, reçu ni envoyé tant que l'utilisateur n'a pas répondu
            res.update(code='ask', message=ask_message(res['ask']) + refused_note(res))
            return res
        # index suivis sur ce poste (reçus d'une version précédente, puis refaits par le lanceur) : retirés du suivi
        # d'abord, sinon la fusion refuserait d'écraser la copie refaite
        res['untracked'] = untrack_indexes(data, who, env)
        br, up, remote = branch_info(data)
        mark('prepare')
        if not remote:
            res.update(ok=True, message='Commit local seulement : pas de dépôt distant.' + refused_note(res))
            return res
        # 2. branche distante, 3. conflits fiche par fiche
        _receive(data, who, env, res, remote, up, br)
        mark('receive')
        if res.get('blocked'):
            raise RuntimeError('Réception refusée par git : fichiers modifiés sur ce poste, hors des données synchronisées, '
                               'que la fusion écraserait : ' + ', '.join(res['blocked']) + '.')
        # index des dossiers reçus suivis : retirés du suivi avant l'envoi
        res['untracked'] += untrack_indexes(data, who, env)
        mark('untrack')
        # 3b. (A1d, C1) ce qui est DÉJÀ commité sur ce poste et pas encore envoyé : la garde juge aussi les commits en avance, la coche relue maintenant ; une zone gardée : rien n'est envoyé, rien n'est défait
        stuck = _guarded_unpushed(data, up or f'{remote}/{br}')
        if stuck:
            res.update(ok=False, pushed=False, code='guard-unpushed', zones=sorted(stuck), guarded=stuck)
            res['message'] = 'Rien n\'a été envoyé : un commit de ce poste, pas encore envoyé, contient des fichiers de la zone ' + ', '.join(sorted(stuck)) + ' construite avec une source sous licence d\'usage personnel que la coche du lanceur ne couvre pas ; rien n\'est défait.' + refused_note(res)
            return res
        # 4. envoi
        res['timings_bytes'] = _unsent_bytes(data, remote, br)
        git(data, 'push', *([] if up else ['-u']), remote, f'HEAD:{br}', env=env, check=True)
        mark('push')
        res['pushed'] = True
        res['ok'] = True
        res['message'] = 'Synchronisé.' + _settled_note(res['settled']) + ask_note(res) + refused_note(res)
    except Exception as e:  # toute erreur, git ou du lanceur : fusion annulée, message à la page (jamais au serveur)
        res['ok'] = res['pushed'] = False
        res['message'] = _why(e, data)[-800:] + _abort(data)
        res['cause'] = 'timeout' if isinstance(e, subprocess.TimeoutExpired) else cause_of(res['message'])
        res['step'] = next((s for s in ('settle', 'commit', 'prepare', 'receive', 'untrack', 'push') if s not in marks), '')      # l'étape où ça s'est arrêté
    finally:
        _PASS.on = False
        res['timings'] = {'steps': marks, 'totalMs': round((time.monotonic() - begun) * 1000), 'gitCalls': _STATS['n'], 'gitMs': round(_STATS['s'] * 1000), 'sentBytes': res.pop('timings_bytes', None)}
        try:
            remember(data, res)
        except Exception:
            pass  # fichier d'appoint (un répertoire apporté par une fusion à sa place) : jamais la perte du résultat d'un passage
        try:
            remember_push(data, res)
        except Exception:
            pass  # fichier d'appoint : jamais la perte du résultat d'un passage ; lastPush se refera au passage suivant
    return res


def _guarded_unpushed(data, target):
    """A1d (C1, Sécurisation) : { zone: [sources non couvertes] } des zones sous licence d'usage personnel dont un fichier de sia/base/ est dans un commit de ce poste que `target` n'a pas (`target..HEAD`, ou tout HEAD si `target`
    n'existe pas encore) ; {} s'il n'y en a pas. Jugé par publish_guard.split, la coche relue ICI : la garde de l'arbre de travail ne voit pas ce qui est déjà commité (une ancienne construction non envoyée, un envoi échoué
    puis la coche retirée). cities_major.json commité tant qu'une zone est gardée compte aussi (il peut porter ce qu'elle a lu) ; le manifeste, publié filtré, jamais. Une lecture git qui échoue lève : jamais un envoi sans jugement."""
    if git(data, 'rev-parse', '--verify', '--quiet', target)[0] == 0:
        code, out = git(data, 'diff', '--name-only', '--diff-filter=d', '-z', f'{target}..HEAD', '--', publish_guard.BASE)      # sans les fichiers retirés : une suppression n'envoie aucun octet
    else:
        code, out = git(data, 'ls-tree', '-r', '--name-only', '-z', 'HEAD', '--', publish_guard.BASE)
    if code:
        raise RuntimeError('Lecture des commits de ce poste impossible : rien n\'a été envoyé.')
    paths = [x for x in out.split('\0') if x]
    found = {}
    if paths:
        kept, held = publish_guard.split(data, paths)
        stay = [x for x in paths if x not in kept and x != publish_guard.INDEX]
        zones = {k[0] for x in stay if (k := publish_guard._key(x))}
        if publish_guard.MAJOR in stay:
            zones |= set(held)
        found = {z: held[z] for z in sorted(zones) if z in held}
    for z, miss in publish_guard.doubt(data, sync_unsent.superseded(data, target)).items():      # l'HISTOIRE : chaque commit pas encore envoyé, pas seulement l'état net (git push envoie tout) ; dans le doute, bloqué
        found[z] = sorted({*found.get(z, ()), *miss})
    return dict(sorted(found.items()))


def _unsent_bytes(data, remote, br):
    """Ce que l'envoi va porter, en octets sur disque (la taille des objets compressés que la branche distante n'a pas) ; None si on ne sait pas ou si c'est trop long à compter (plus de 20 000 objets)."""
    try:
        code, out = git(data, 'rev-list', '--objects', 'HEAD', '--not', f'--remotes={remote}')       # ce que les branches de ce dépôt distant n'ont pas (la première fois : tout)
        names = [l.split(' ', 1)[0] for l in out.splitlines() if l.strip()] if code == 0 else []
        if not names or len(names) > 20000:
            return 0 if code == 0 and not names else None
        r = _run(git_cmd('-C', data, 'cat-file', '--batch-check=%(objectsize:disk)'), input=('\n').join(names) + '\n', capture_output=True, text=True, encoding='utf-8', errors='replace', env=git_env(), timeout=TIMEOUT)
        return sum(int(x) for x in r.stdout.split() if x.isdigit()) if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def update(data, author=''):
    """Mise à jour de data/ au démarrage du lanceur, sans rien envoyer et sans jamais s'arrêter sur des modifications du
    poste : fichiers du pool modifiés commités (« Modifications du poste <TRI> », mêmes règles que run ; trigramme du
    dernier passage, sinon POSTE), index retirés du suivi, branche distante fusionnée fiche par fiche (comme run, jamais de
    rebase : le réglage pull.rebase de l'utilisateur ne compte pas). Fichier hors du pool modifié : laissé tel quel ; si
    la fusion devait l'écraser, elle n'a pas lieu (res['blocked']) et le message le dit. Rend { ok, committed, received,
    conflicts, refused, untracked, blocked, excluded, message }."""
    res = {'ok': False, 'committed': 0, 'received': 0, 'conflicts': [], 'refused': [], 'untracked': [], 'blocked': [],
           'excluded': []}
    if not is_repo(data):
        return {**res, 'message': 'data/ n’est pas un dépôt git (ou git est absent) : pas de mise à jour.'}
    if _busy(data):
        return {**res, 'message': 'Un rebase est en cours dans data/ : à terminer ou annuler à la main ; données actuelles gardées.'}
    author = author if re.fullmatch(r'[A-Z0-9]{2,5}', author or '') else str((last_sync(data) or {}).get('author') or '')
    author = author if re.fullmatch(r'[A-Z0-9]{2,5}', author) else 'POSTE'
    who, env = _identity(author)
    res['excluded'] = ensure_excludes(data)
    try:
        res['settled'] = settle(data)
        _commit_local(data, who, env, res, f'Modifications du poste {author}')
        res['untracked'] = untrack_indexes(data, who, env)
        br, up, remote = branch_info(data)
        if not remote:
            return {**res, 'ok': True, 'message': f'{res["committed"]} fichier(s) du poste commités ; pas de dépôt distant : rien à recevoir.'}
        _receive(data, who, env, res, remote, up, br)
        res['untracked'] += untrack_indexes(data, who, env)
    except Exception as e:  # toute erreur, git ou du lanceur : fusion annulée, données actuelles gardées
        out = _why(e, data) + _abort(data)
        why = ('réseau ou accès au dépôt refusé' if re.search(r'Could not resolve|unable to access|timed out|Authentication|denied|'
                                                             r'could not read|403|401', out, re.I) else out[-300:])
        return {**res, 'message': f'{res["committed"]} fichier(s) du poste commités ; réception impossible pour l’instant ({why}) : '
                                  'données actuelles gardées.'}
    parts = [f'{res["committed"]} fichier(s) du poste commités'] if res['committed'] else []
    if res.get('ask'):
        parts.append('non commités, le lanceur demande avant d’envoyer : ' + ask_what(res['ask'])
                     + ' (Réglages › Synchronisation : « Envoyer » ou « Remettre comme dans le dépôt »)')
    if res['blocked']:
        parts.append('réception reportée : fichiers modifiés sur ce poste, hors des données synchronisées, que la mise à jour '
                     'écraserait (' + ', '.join(res['blocked']) + ') — à garder ailleurs ou à annuler (git -C data checkout -- '
                     '<fichier>), puis relancer')
    else:
        parts.append(f'{res["received"]} fichier(s) reçus' if res['received'] else 'déjà à jour')
    if res['conflicts']:
        parts.append(f'{len(res["conflicts"])} fiche(s) modifiées des deux côtés : la plus récente gardée, l’autre dans _conflits/')
    res['ok'] = not res['blocked']
    res['message'] = ' ; '.join(parts) + '.' + _settled_note(res.get('settled')) + (' Rien n’est envoyé : « Synchroniser » le fera.' if res['committed'] else '') + refused_note(res)
    return res


def data_state(data):
    """État du dossier des données : 'absent' (pas de dossier, ou vide), 'repo' (dépôt git), 'plain' (des fichiers, pas de
    dépôt : exemples, archive, données saisies)."""
    if not os.path.isdir(data) or not os.listdir(data):
        return 'absent'
    return 'repo' if os.path.isdir(os.path.join(data, '.git')) else 'plain'


def _files(data, *args):
    """Chemins (relatifs, « / ») rendus par git ls-files / diff -z … ; [] en cas d'échec."""
    try:
        out = _run(git_cmd('-C', data, *args), capture_output=True, env=git_env(), timeout=TIMEOUT).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [x for x in out.decode('utf-8', errors='replace').split('\0') if x]


def in_pool(path):
    """Vrai pour un fichier synchronisé (POOL), hors index régénérés, copies de conflits et repère du lanceur."""
    return (any(path == d or path.startswith(d + '/') for d in POOL) and not is_index(path) and '/_conflits/' not in
            f'/{path}' and path.rsplit('/', 1)[-1] != '.defa_instance')


def _walk(data):
    """Chemins relatifs (« / ») des fichiers de data/, hors .git."""
    for root, dirs, files in os.walk(data):
        dirs[:] = [d for d in dirs if d != '.git']
        for f in files:
            yield os.path.relpath(os.path.join(root, f), data).replace(os.sep, '/')


# Motif FERMÉ d'un échec de clone ou de reprise (champ `reason` de la réponse, en plus de `message`) : jamais une phrase libre. Chaque motif se lit
# dans une phrase du lanceur (début du message) ou dans le texte de git (n'importe où, sauf dans l'erreur locale d'une reprise : « not found »
# d'un fichier n'est pas un dépôt introuvable) ; un échec qui n'entre dans aucun n'a pas de motif (l'écran renvoie à la console du lanceur)
FAULT_REASONS = (      # (motif, phrase du lanceur, texte de git)
    ('no-git', r'Git n’est pas installé', ''),
    ('not-empty', r'Le dossier data/ existe déjà', ''),
    ('url', r'Adresse (?:invalide|du dépôt de données à préciser)', ''),
    ('access', r'Accès refusé', r'Authentication failed|could not read Username|\b40[13]\b|terminal prompts disabled|Permission denied|publickey'),
    ('not-found', r'Dépôt introuvable', r'not found|does not exist|\b404\b'),
)
LOCAL_FAULT = r'Reprise interrompue|data/ ne peut pas|Clone impossible'


def with_reason(r):
    """La réponse r d'un clone ou d'une reprise, avec `reason` (FAULT_REASONS) ajouté à l'échec dont le motif est connu ; rien d'ajouté à une réussite ni à un échec
    inconnu ; `message` et le reste ne sont pas touchés."""
    text = str(r.get('message') or '')
    if r.get('ok') is False and 'reason' not in r:
        for code, phrase, git_text in FAULT_REASONS:
            if re.match(phrase, text) or (git_text and not re.match(LOCAL_FAULT, text) and re.search(git_text, text, re.I)):
                return {**r, 'reason': code}
    return r


def _clone_message(log, data=''):
    """Cause lisible d'un clone refusé ; le texte de git, nettoyé, va aussi à la console du lanceur (la page ne le montre plus)."""
    journal_failure('Clone refusé par git', {'ok': False, 'message': log}, data=data)
    if re.search(r'Authentication failed|could not read Username|403|401|terminal prompts disabled|Permission denied|publickey', log, re.I):
        return 'Accès refusé : identifiant, mot de passe ou jeton, clé SSH, ou accès au dépôt pas encore donné.'
    if re.search(r'not found|does not exist|Repository not found|404', log, re.I):
        return 'Dépôt introuvable à cette adresse.'
    return clean_text(log)[-400:] or 'Échec du clone.'


def _fresh(data, url, env, auth, backup, res):
    """data/ sans rien à reprendre (jeu d'essai, exemples) : mis de côté dans backup, puis clone du dépôt ; remis en place
    si le clone échoue."""
    try:
        os.rename(data, backup)
    except OSError as e:
        return {**res, 'message': f'data/ ne peut pas être mis de côté (fichier ouvert ailleurs ?) : {clean_text(e, data)}. data/ est inchangé.'}
    try:
        r = _run(git_cmd(*auth, 'clone', '--', url, data), capture_output=True, text=True, encoding='utf-8', errors='replace',
                           env=env, timeout=CLONE_TIMEOUT)
        ok, log = r.returncode == 0 and os.path.isdir(os.path.join(data, '.git')), (r.stdout + r.stderr).strip()
    except (OSError, subprocess.SubprocessError) as e:
        ok, log = False, clean_text(str(e), data)
    if not ok:
        shutil.rmtree(data, ignore_errors=True)
        os.rename(backup, data)
        return {**res, 'message': _clone_message(log, data) + ' data/ est inchangé.'}
    res['branch'] = git(data, 'rev-parse', '--abbrev-ref', 'HEAD')[1]
    name = os.path.basename(backup)
    return {**res, 'ok': True, 'fresh': True, 'backup': name,
            'message': f'Rien à reprendre dans data/ (jeu d’essai ou exemples) : mis de côté dans {name}/, puis dépôt cloné '
                       f'(branche {res["branch"]}).'}


@journaled('Reprise de data/ en échec')
def adopt(data, url, author, env=None, name='', auth=()):
    """data/ existant, pas encore un dépôt (exemples, archive, données saisies), devenu un clone du dépôt url, sans rien
    envoyer : clone sans extraction à côté, son .git posé dans data/, index sur la branche distante (fichiers du poste
    intacts) ; fichier du dépôt absent du poste : extrait ; présent des deux côtés et différent : fichier du pool fusionné
    par les règles de la synchronisation (merge_raw, sans base commune : la plus récente gagne, l'autre dans _conflits/ ;
    affectations réunies fiche par fiche ; registre : la version la plus haute), autre fichier : celui du dépôt ;
    fichiers du poste absents du dépôt : gardés. Puis un commit « Reprise du poste <TRI> » des fichiers du pool (même
    contrôle des .js que run). Chaque fichier du poste remplacé est d'abord copié dans data_avant_<date>/, à côté de
    data/ ; un échec remet tout en place (data/ intact, .git retiré). env, auth (options -c de git) : identifiants le
    temps du clone, rien d'écrit dans .git/config. Rend
    { ok, message, committed, replaced, conflicts, refused, backup, branch, fresh }. Jeu d'essai, ou aucun fichier du pool
    (seulement data_tree.js des exemples) : rien à reprendre — data/ mis de côté dans data_avant_<date>/, puis simple
    clone (data/ remis en place si le clone échoue)."""
    res = {'ok': False, 'fresh': False, 'committed': 0, 'replaced': 0, 'conflicts': [], 'refused': [], 'backup': '', 'branch': ''}
    url = (url or '').strip()
    if not REMOTE_RE.match(url):
        return {**res, 'message': REMOTE_HELP}
    if not git_exe():
        return {**res, 'message': 'Git n’est pas installé sur cet ordinateur (https://git-scm.com).'}
    if not re.fullmatch(r'[A-Z0-9]{2,5}', author or ''):
        return {**res, 'message': 'Trigramme de l’auteur manquant ou invalide.'}
    state = data_state(data)
    if state != 'plain':
        return {**res, 'message': 'data/ est déjà un dépôt git : régler son dépôt distant (« Enregistrer »).' if state == 'repo' else
                'data/ est absent ou vide : récupérer les données depuis le dépôt (clone).'}
    env = env or git_env()
    parent, when = os.path.dirname(os.path.abspath(data)), time.strftime('%Y-%m-%d_%H%M%S')
    tmp, backup = os.path.join(parent, f'.data_reprise_{when}'), os.path.join(parent, f'data_avant_{when}')
    if is_trial(data) or not any(in_pool(p) for p in _walk(data)):
        return _fresh(data, url, env, auth, backup, res)
    dot = os.path.join(data, '.git')
    try:
        r = _run(git_cmd(*auth, 'clone', '--no-checkout', '--', url, tmp), capture_output=True, text=True, encoding='utf-8',
                           errors='replace', env=env, timeout=CLONE_TIMEOUT)
    except (OSError, subprocess.SubprocessError) as e:
        shutil.rmtree(tmp, ignore_errors=True)
        return {**res, 'message': f'Clone impossible : {clean_text(e, data)}'}
    log = (r.stdout + r.stderr).strip()
    if r.returncode or not os.path.isdir(os.path.join(tmp, '.git')):
        shutil.rmtree(tmp, ignore_errors=True)
        return {**res, 'message': _clone_message(log, data) + ' data/ est inchangé.'}
    saved, created = [], []  # fichiers du poste copiés avant d'être remplacés ; fichiers ajoutés depuis le dépôt

    def keep_original(p):
        src, dst = os.path.join(data, *p.split('/')), os.path.join(backup, *p.split('/'))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        saved.append(p)

    who, cenv = _identity(author, name)
    try:
        os.rename(os.path.join(tmp, '.git'), dot)  # le dépôt reçu devient celui de data/
        shutil.rmtree(tmp, ignore_errors=True)
        res['branch'] = git(data, 'rev-parse', '--abbrev-ref', 'HEAD')[1]
        if git(data, 'rev-parse', '--verify', '--quiet', 'HEAD')[0] == 0:  # dépôt vide : rien à comparer
            git(data, 'reset', '-q', check=True)  # index = branche distante ; fichiers du poste intacts
            for p in _files(data, 'diff', '--name-only', '-z'):  # absents du poste ou différents
                full = os.path.join(data, *p.split('/'))
                if not os.path.isfile(full):
                    created.append(p)
                    git(data, 'checkout', '--', p, env=lit(), check=True)
                    continue
                if is_index(p):  # index suivi dans le dépôt : régénéré, retiré du suivi plus bas
                    continue
                if not in_pool(p):  # fichier de la suite (références, arbre) : celui du dépôt
                    keep_original(p)
                    git(data, 'checkout', '--', p, env=lit(), check=True)
                    res['replaced'] += 1
                    continue
                ours = open(full, 'rb').read()
                theirs = _at(data, 'HEAD', p)
                if theirs is None:
                    raise RuntimeError(f'{p} : illisible dans le dépôt reçu')
                out, info, lose, side = merge_raw(p, {1: None, 2: ours, 3: theirs})
                if info['how'] == 'la plus récente' and stamp(ours, p) == stamp(theirs, p):
                    # sans updated_at qui les départage : la plus récente par date (fichier du poste, dernier commit du
                    # dépôt) — un fichier d'exemple ne remplace pas celui de la compagnie
                    at = git(data, 'log', '-1', '--format=%ct', 'HEAD', '--', p, env=lit())[1]
                    if at.isdigit() and int(at) > os.path.getmtime(full):
                        out, lose, side = theirs, ours, 'locale'
                if out != ours:
                    keep_original(p)
                    open(full, 'wb').write(out)
                copy = keep_copy(data, p, lose, side) if lose is not None else ''
                if copy:
                    created.append(copy)
                if copy or info.get('conflicts'):
                    res['conflicts'].append({'path': p, **info, **({'copy': copy} if copy else {})})
        # fichiers du pool du poste : un commit, rien d'envoyé — le même que celui d'une synchronisation (_commit_local :
        # contrôle des .js, chemins littéraux), tous les fichiers du pool (un geste)
        _commit_local(data, who, cenv, res, f'Reprise du poste {author}', gesture=True)
        untrack_indexes(data, who, cenv)
    except (OSError, RuntimeError, subprocess.SubprocessError) as e:
        # retour en arrière : fichiers du poste remis, fichiers ajoutés retirés, .git retiré — data/ comme avant
        for p in saved:
            shutil.copy2(os.path.join(backup, *p.split('/')), os.path.join(data, *p.split('/')))
        for p in created:
            try:
                os.remove(os.path.join(data, *p.split('/')))
            except OSError:
                pass
        shutil.rmtree(dot, ignore_errors=True)
        shutil.rmtree(tmp, ignore_errors=True)
        if not saved:
            shutil.rmtree(backup, ignore_errors=True)
        return {**res, 'message': f'Reprise interrompue, data/ remis comme avant : {clean_text(str(e), data)[-400:]}'}
    res['backup'] = os.path.basename(backup) if saved else ''
    res['ok'] = True
    res['message'] = (f'data/ est un clone du dépôt (branche {res["branch"]}) : {res["committed"]} fichier(s) du poste repris '
                      'dans un commit local, rien n’est envoyé — « Synchroniser » les partagera.'
                      + (f' {res["replaced"]} fichier(s) de la suite remplacés par ceux du dépôt.' if res['replaced'] else '')
                      + (f' {len(res["conflicts"])} fiche(s) présentes des deux côtés : la plus récente gardée, l’autre dans _conflits/.'
                         if res['conflicts'] else '')
                      + (f' Originaux remplacés copiés dans {res["backup"]}/.' if res['backup'] else '') + refused_note(res))
    return res


# ---- essai sur des copies (aucun accès au vrai dépôt)
def _essai():  # pragma: no cover
    tmp = tempfile.mkdtemp(prefix='defa-sync-')
    remote, a, b = (os.path.join(tmp, x) for x in ('distant.git', 'A', 'B'))
    sh = lambda *args, cwd=tmp: subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True)
    sh('init', '--bare', '-b', 'main', remote)
    sh('clone', remote, a)
    for x in ('user.name', 'user.email'):
        sh('config', x, 'essai', cwd=a)

    def put(root, rel, obj):
        p = os.path.join(root, *rel.split('/'))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump(obj, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    get = lambda root, rel: json.load(open(os.path.join(root, *rel.split('/')), encoding='utf-8'))
    week = 'disponibilites/AAA/2026-W41.json'
    aff = 'missions/affectations.json'
    log = 'missions/affectations_log.json'
    reg = 'utilisateurs/_registre.json'
    put(a, reg, {'sog': 'signe/1', 'contenu': {'type': 'registre', 'version': 1}, 'signatures': []})
    put(a, week, {'updated_at': '2026-10-05T10:00:00Z', 'dispos': {'lun': 1}})
    put(a, aff, {'updatedAt': 'x', 'assignments': [{'mission': 'M1', 'pilot': 'AAA', 'role': 'mission', 'updated_at': '1'}]})
    put(a, log, {'updatedAt': 'x', 'entries': [{'at': '1', 'mission': 'M1'}]})
    put(a, 'disponibilites/_index.json', {'pilots': {}})
    r = run(a, 'AAA')
    assert r['ok'] and r['committed'] == 4, r  # _index.json exclu
    sh('clone', remote, b)
    # modifications croisées : même semaine des deux côtés (B plus récent), affectations différentes, journal
    put(a, week, {'updated_at': '2026-10-05T11:00:00Z', 'dispos': {'lun': 'A'}})
    put(b, week, {'updated_at': '2026-10-05T12:00:00Z', 'dispos': {'lun': 'B'}})
    da, db = get(a, aff), get(b, aff)
    da['assignments'].append({'mission': 'M2', 'pilot': 'AAA', 'role': 'mission', 'updated_at': '2'})
    db['assignments'].append({'mission': 'M3', 'pilot': 'BBB', 'role': 'mission', 'updated_at': '2'})
    put(a, aff, da)
    put(b, aff, db)
    la, lb = get(a, log), get(b, log)
    la['entries'].append({'at': '2', 'mission': 'M2'})
    lb['entries'].append({'at': '3', 'mission': 'M3'})
    put(a, log, la)
    put(b, log, lb)
    # registre : version 3 en A (plus haute, mais plus ancienne en date que B), version 2 en B
    put(a, reg, {'sog': 'signe/1', 'contenu': {'type': 'registre', 'version': 3, 'updated_at': '1'}, 'signatures': []})
    put(b, reg, {'sog': 'signe/1', 'contenu': {'type': 'registre', 'version': 2, 'updated_at': '9'}, 'signatures': []})
    rb = run(b, 'BBB')
    assert rb['ok'], rb
    r = run(a, 'AAA')
    assert r['ok'], r
    assert get(a, week)['dispos'] == {'lun': 'B'}, 'la plus récente gagne'
    assert any(c.get('copy') for c in r['conflicts']), 'copie gardée'
    assert sorted(x['mission'] for x in get(a, aff)['assignments']) == ['M1', 'M2', 'M3'], 'affectations réunies'
    assert [e['mission'] for e in get(a, log)['entries']] == ['M1', 'M2', 'M3'], 'journal réuni'
    assert get(a, reg)['contenu']['version'] == 3, 'registre : la version la plus haute gagne'
    assert any(str(c.get('copy') or '').startswith('utilisateurs/_conflits/') for c in r['conflicts']), 'registre perdant gardé'
    assert run(b, 'BBB')['ok'] and get(b, aff) == get(a, aff), 'B reçoit la fusion'
    assert get(b, reg)['contenu']['version'] == 3, 'B reçoit le registre le plus haut'
    _, author = git(a, 'log', '-1', '--format=%an', '--', week)
    # index suivi dans le dépôt (version précédente de l'appli) : ne bloque pas la fusion d'un poste qui a sa copie
    # régénérée, puis est retiré du suivi partout
    idx = 'disponibilites/_index.json'
    put(b, idx, {'pilots': {'BBB': {}}})
    sh('add', '-f', idx, cwd=b)
    sh('commit', '-m', 'index suivi', cwd=b)
    sh('push', 'origin', 'HEAD', cwd=b)
    put(a, idx, {'pilots': {'AAA': {}}})  # copie régénérée, non suivie
    ra = run(a, 'AAA')
    assert ra['ok'] and ra['untracked'] == [idx], ra
    assert not git(a, 'ls-files', '--', idx)[1].strip(), 'index plus suivi chez A'
    # C suivait l'index et l'a refait (lanceur) pendant qu'A le retirait : la fusion passe, plus suivi
    c = os.path.join(tmp, 'C')
    put(b, idx, {'pilots': {'BBB': {}, 'CCC': {}}})  # B suit encore l'index et l'a refait localement
    rb = run(b, 'BBB')
    assert rb['ok'] and rb['untracked'] == [idx] and not git(b, 'ls-files', '--', idx)[1].strip(), rb
    sh('clone', remote, c)
    assert not os.path.exists(os.path.join(c, *idx.split('/'))), 'index absent du dépôt'
    # mise à jour au démarrage (update) : modifications du poste (pool et hors pool), index non suivi, pull.rebase réglé
    g = os.path.join(tmp, 'G')
    assert run(a, 'AAA')['ok']  # A à jour avant de pousser à la main
    mora = os.path.join('sia', 'mora.csv')
    os.makedirs(os.path.join(a, 'sia'), exist_ok=True)
    open(os.path.join(a, mora), 'w').write('cell,ft\n1,1000\n')
    sh('add', 'sia/mora.csv', cwd=a)
    sh('commit', '-m', 'mora', cwd=a)
    sh('push', 'origin', 'HEAD', cwd=a)
    sh('clone', remote, g)
    sh('config', 'pull.rebase', 'true', cwd=g)
    put(g, week, {'updated_at': '2026-10-06T09:00:00Z', 'dispos': {'lun': 'G'}})  # fiche du pool modifiée
    open(os.path.join(g, mora), 'w').write('cell,ft\n1,1200\n')  # hors du pool, modifié sur ce poste
    put(g, 'disponibilites/_index.json', {'pilots': {}})  # index régénéré, non suivi
    put(g, 'pilot/ANON/x.json', {})  # hors du pool, non suivi
    put(a, 'disponibilites/AAA/2026-W43.json', {'updated_at': '2026-10-19T08:00:00Z', 'dispos': {}})
    assert run(a, 'AAA')['ok']
    h0 = subprocess.run(['git', 'ls-remote', remote, 'HEAD'], capture_output=True, text=True).stdout.split()[0]
    ru = update(g, 'GGG')
    assert ru['ok'] and ru['committed'] == 1 and ru['received'] >= 1 and not ru['blocked'], ru
    assert os.path.isfile(os.path.join(g, 'disponibilites', 'AAA', '2026-W43.json')), 'semaine reçue'
    assert get(g, week)['dispos'] == {'lun': 'G'}, 'fiche du poste gardée'
    assert open(os.path.join(g, mora)).read().endswith('1200\n'), 'fichier hors pool laissé tel quel'
    assert subprocess.run(['git', 'ls-remote', remote, 'HEAD'], capture_output=True, text=True).stdout.split()[0] == h0, 'rien envoyé'
    assert '**/_index.json' in open(os.path.join(g, '.git', 'info', 'exclude')).read(), 'index ignorés sur ce poste'
    assert 'commités' in ru['message'] and 'reçus' in ru['message'], ru['message']
    # le dépôt change aussi le fichier hors pool : réception reportée, rien d'écrasé, pas de fusion laissée en cours
    open(os.path.join(a, mora), 'w').write('cell,ft\n1,1500\n')
    sh('commit', '-am', 'mora 2', cwd=a)
    sh('push', 'origin', 'HEAD', cwd=a)
    rb2 = update(g, 'GGG')
    assert not rb2['ok'] and rb2['blocked'] == ['sia/mora.csv'], rb2
    assert open(os.path.join(g, mora)).read().endswith('1200\n') and not os.path.exists(os.path.join(g, '.git', 'MERGE_HEAD'))
    assert 'sia/mora.csv' in rb2['message'], rb2['message']
    # reprise d'un poste (adopt) : data/ sans dépôt, avec ses fiches — adresse locale admise le temps de l'essai
    global REMOTE_RE
    saved_re, REMOTE_RE = REMOTE_RE, re.compile(r'.')
    try:
        put(a, 'config/suite.json', {'va': 'compagnie'})
        assert run(a, 'AAA')['ok']
        head = lambda: subprocess.run(['git', 'ls-remote', remote, 'HEAD'], capture_output=True, text=True).stdout.split()[0]
        h0 = head()
        d = os.path.join(tmp, 'D')
        os.makedirs(d)
        open(os.path.join(d, 'data_tree.js'), 'w').write('window.DATA_TREE = {}\n')
        put(d, week, {'updated_at': '2026-10-05T13:00:00Z', 'dispos': {'lun': 'D'}})  # plus récente que celle du dépôt
        put(d, 'disponibilites/DDD/2026-W42.json', {'updated_at': '2026-10-12T08:00:00Z', 'dispos': {}})  # du poste seul
        dd = get(a, aff)
        dd['assignments'].append({'mission': 'M4', 'pilot': 'DDD', 'role': 'mission', 'updated_at': '3'})
        put(d, aff, dd)
        put(d, 'config/suite.json', {'va': 'exemples'})  # sans updated_at, plus ancien que le commit du dépôt
        os.utime(os.path.join(d, 'config', 'suite.json'), (946684800, 946684800))
        rd = adopt(d, remote, 'DDD')
        assert rd['ok'] and not rd['fresh'] and rd['committed'] >= 3, rd
        assert get(d, week)['dispos'] == {'lun': 'D'}, 'fiche du poste plus récente gardée'
        assert any(c.get('copy') for c in rd['conflicts']), 'version du dépôt gardée dans _conflits/'
        assert sorted(x['mission'] for x in get(d, aff)['assignments']) == ['M1', 'M2', 'M3', 'M4'], 'affectations réunies'
        assert get(d, 'config/suite.json') == {'va': 'compagnie'}, 'fichier sans date : le plus récent (dépôt)'
        assert rd['backup'] and os.path.isfile(os.path.join(tmp, rd['backup'], 'config', 'suite.json')), 'original copié'
        assert os.path.isfile(os.path.join(d, 'data_tree.js')), 'fichier du poste hors du dépôt gardé'
        assert head() == h0, 'rien envoyé'
        assert not pool_changes(d), 'fiches du poste commitées'
        assert branch_info(d)[1], 'branche distante suivie'
        assert run(d, 'DDD')['ok'] and head() != h0, 'Synchroniser envoie la reprise'
        # échec (dépôt absent) : dossier intact
        e = os.path.join(tmp, 'E')
        put(e, week, {'updated_at': '1', 'dispos': {}})
        before = sorted(_walk(e))
        re_ = adopt(e, os.path.join(tmp, 'absent.git'), 'EEE')
        assert not re_['ok'] and sorted(_walk(e)) == before and not os.path.isdir(os.path.join(e, '.git')), re_
        # jeu d'essai : mis de côté, simple clone
        f = os.path.join(tmp, 'F')
        os.makedirs(f)
        open(os.path.join(f, 'data_tree.js'), 'w').write('window.DATA_TREE = { jeu_essai: true }\n')
        put(f, 'disponibilites/ZZZ/2026-W41.json', {'updated_at': '9', 'dispos': {}})
        rf = adopt(f, remote, 'FFF')
        assert rf['ok'] and rf['fresh'] and os.path.isdir(os.path.join(f, '.git')), rf
        assert not os.path.exists(os.path.join(f, 'disponibilites', 'ZZZ')), 'fiches du jeu d’essai pas reprises'
        assert os.path.isfile(os.path.join(tmp, rf['backup'], 'disponibilites', 'ZZZ', '2026-W41.json')), 'jeu d’essai mis de côté'
    finally:
        REMOTE_RE = saved_re
    print('essai réussi :', tmp, '— conflits :', r['conflicts'])
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    if '--essai' in sys.argv:
        _essai()
    else:
        print(__doc__)
