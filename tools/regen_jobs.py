"""Travaux longs du lanceur pour le module Données (V3, frame/INTEGRATION.md § 15) — bibliothèque standard seulement.

Socle commun à toutes les opérations de régénération (lot D0 ; les verbes des constructeurs arrivent avec eux, lot D2) :
  * un travail à la fois, dans un fil ; état { id, set, verb, state ('running' | 'done' | 'error' | 'cancelled' | 'interrupted'), step,
    done, total, unit, log (200 dernières lignes), result, started, ended } ; le dernier reste lisible (page rechargée) ;
  * les verbes viennent d'une liste fixe (REGISTRY : (jeu, verbe) → fonction, contrôle des arguments) : rien de la page
    n'est un chemin, une adresse ou une commande ;
  * annulation demandée (Job.cancelled) : la fonction la regarde entre ses étapes ;
  * l'état du poste (state()) : sorties locales (fichiers, octets, plus récent, cycles), caches des sources téléchargées,
    commits de sortie pas encore poussés, pypdf importable, place libre, identifiants EAD présents (oui / non, jamais les
    valeurs).
Routes (tools/launch.py, ce poste seulement : refusées à un appareil du réseau local) : GET /__setup/regen/state,
POST /__setup/regen/job { set, verb, args } → { job }, GET /__setup/regen/job[?id=], POST /__setup/regen/job/cancel { id }.
"""
import collections
import contextlib
import hmac
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

import regen_auto  # 20 déc. : la lecture d'office des procédures du SIA (ses limites, son refus)
import read_join  # 31 déc. : quelle lecture une demande identique rejoint, et la suivante d'une lecture périmée (une en cours, une suivante)
import regen_pair  # 23 déc. : la paire du clic sur un terrain (le sol à côté des procédures)
from regen_policy import (  # la politique de la reprise d'office, déplacée telle quelle (tools/regen_policy.py ; I65)
    ARRIVALS_MAX, AUTO_NAT, AUTO_OK, DOWNLOADS, FOLLOW_UP, PERSIST_QUEUE, RESUME_BOUNDS, RESUME_MAX, RESUME_QUIET_S, RESUME_TRIES, RESUME_TTL_S, auto_allowed)
import job_cause  # le mot d'un travail échoué (liste fermée), posé une fois à sa fin
import jobs_view  # SOG-0916 : les listes fermées des champs `why` et `screen` d'un travail, la classe d'arrêt de chaque verbe, la liste des travaux
import outbound  # le User-Agent du lanceur, chaque échec dit en console
import safe_json  # SOG-0468 : l'UN lecteur borné des fichiers JSON non fiables
import personal_use  # la coche « usage personnel » tenue par le lanceur (SOG-0238) : la garde de SOG-0772
from secrets import token_urlsafe  # jeton d'un travail (le paramètre « secrets » des fonctions est un dossier)

# sorties publiées (chemins de data/) et sorties locales jamais publiées ; caches des sources : data/sia/<source>/
OUTPUTS = ('sia/base/', 'proc/', 'sia/vfr/', 'AircraftDB/', 'sia/mora.csv', 'route/', 'pelicandromes/', 'hydro/', 'helistations/', 'scoop/')       # scoop/ : les zones d'écopage de l'ONO (SOG-0849, Q-0348) ; helistations/ : the hospital heliports of the SIA list (SOG-0844) ; hydro/ : les hydrosurfaces BASULM (SOG-0846) ; route/ : le RAD et les points FRA compilés d'EUROCONTROL (SOG-0081) ; pelicandromes/ : les positions de chargement (SOG-0083)
LOCAL = 'local/'
CACHE_ROOT = 'sia/'
NOT_CACHES = {'base', 'vfr'}  # sous sia/ : des sorties, pas des caches de sources
CYCLE = re.compile(r'^\d{4}(-\d{2}-\d{2})?$')
LOG_MAX = 200
TRIGRAM = re.compile(r'[A-Z0-9]{2,5}')  # règle commune du trigramme (users.js, secrets_view, flightPath) : 2 à 5 signes


def _walk(root, cancelled=None):
    """{ files, bytes, newest (s), cycles: [noms de dossiers en forme de cycle] } d'un dossier ou d'un fichier."""
    out = {'files': 0, 'bytes': 0, 'newest': 0, 'cycles': set()}
    if os.path.isfile(root):
        st = os.stat(root)
        return {'files': 1, 'bytes': st.st_size, 'newest': int(st.st_mtime), 'cycles': []}
    for d, dirs, files in os.walk(root):
        if cancelled and cancelled():
            break
        dirs[:] = [x for x in dirs if not x.startswith('.') and not os.path.islink(os.path.join(d, x))]
        out['cycles'].update(x for x in dirs if CYCLE.match(x))
        for f in files:
            if f.startswith('.'):
                continue
            try:
                st = os.stat(os.path.join(d, f))
            except OSError:
                continue
            out['files'] += 1
            out['bytes'] += st.st_size
            out['newest'] = max(out['newest'], int(st.st_mtime))
    out['cycles'] = sorted(out['cycles'])
    return out


def _unpushed(data, git_cmd, git_env):
    """Commits de data/ pas encore poussés qui touchent les sorties : { commits, files } ; None sans git ni amont."""
    if not git_cmd or not os.path.isdir(os.path.join(data, '.git')):
        return None
    try:
        p = subprocess.run(git_cmd('-C', data, 'log', '@{u}..HEAD', '--name-only', '--format=%x00%H', '--', *OUTPUTS),
                           capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=20, env=git_env())
    except (OSError, subprocess.TimeoutExpired):
        return None
    if p.returncode != 0:
        return None
    commits = [c for c in p.stdout.split('\x00') if c.strip()]
    files = {f.strip() for c in commits for f in c.strip().split('\n')[1:] if f.strip()}
    return {'commits': len(commits), 'files': len(files)}


def state(data, secrets, git_cmd=None, git_env=dict, step=None, cancelled=None):
    """État du poste pour l'écran Données (jamais une valeur secrète). step(text, done, total) au fil du relevé."""
    roots = [*OUTPUTS, LOCAL]
    caches = []
    try:
        caches = sorted(x for x in os.listdir(os.path.join(data, CACHE_ROOT))
                        if x not in NOT_CACHES and not x.startswith('.') and os.path.isdir(os.path.join(data, CACHE_ROOT, x)))
    except OSError:
        pass
    total = len(roots) + len(caches) + 1
    out = {'outputs': {}, 'local': None, 'caches': {}}
    n = 0
    for r in roots:
        if cancelled and cancelled():
            return None
        n += 1
        if step:
            step(r, n, total)
        p = os.path.join(data, *r.strip('/').split('/'))
        v = _walk(p, cancelled) if os.path.exists(p) else None
        if r == LOCAL:
            out['local'] = v
        else:
            out['outputs'][r] = v
    for c in caches:
        if cancelled and cancelled():
            return None
        n += 1
        if step:
            step(f'{CACHE_ROOT}{c}/', n, total)
        out['caches'][c] = _walk(os.path.join(data, CACHE_ROOT, c), cancelled)
    if step:
        step('git', total, total)
    out['unpushed'] = _unpushed(data, git_cmd, git_env)
    try:
        free = shutil.disk_usage(data).free
    except OSError:
        free = None
    out['tools'] = {'pypdf': importlib.util.find_spec('pypdf') is not None, 'freeBytes': free}
    out['ead'] = os.path.isfile(os.path.join(secrets, 'ead.json'))  # présence seulement, jamais le contenu
    out['at'] = int(time.time())
    return out


# sortie d'une zone rendue par la page sans fenêtre d'un travail (POST /__setup/regen/job/put) : noms de fichier, taille
PUT_NAME = re.compile(r'[a-z0-9_.-]{1,64}\.json')
PUT_ZONE = re.compile(r'[a-z0-9_-]{1,32}')
PUT_MAX = 64 * 1024 * 1024  # octets, tous les fichiers d'un envoi


class Cancelled(Exception):
    """Le travail cède (ou son attente est interrompue) AVANT d'écrire : le verbe rend { ok: False, reason: 'cancelled' } et n'a rien laissé."""


HELPER_KEEP_S = 120      # une réponse arrivée après le départ du travail est gardée en mémoire ce temps-là, pour la même demande (la reprise la reprend au lieu de redemander)
_HELPERS = {}      # verbe → { tag, done, result, error, at } : UN fil d'aide par verbe, jamais deux (Sécurisation : cinq cessions ne font pas cinq requêtes ni 5 × MAX_BYTES en mémoire)
_HELPERS_LOCK = threading.Lock()


def helper_call(job, key, tag, fn, step=0.1):
    """SOG-0841 (lot 2) : `fn` (la LECTURE réseau d'un verbe, en mémoire, sans écriture ni verrou) court dans un fil d'aide (daemon, borné par le délai de la lecture) pendant que le travail attend par pas de `step` en regardant l'arrêt ;
    une cession le rend aussitôt (`Cancelled`) et le fil, qui n'écrit rien, finit seul : sa réponse tardive reste en mémoire HELPER_KEEP_S pour la MÊME demande (même `tag`). Un fil encore vivant pour une AUTRE demande du verbe est attendu, pas doublé."""
    if job._cancel.is_set():      # Sécurisation : l'arrêt est déjà posé (une cession pendant la pause entre deux essais) : AUCUNE requête ne part, le délai du serveur n'est jamais sauté
        raise Cancelled('yielded before the request')
    while True:
        with _HELPERS_LOCK:
            h = _HELPERS.get(key)
            if h is not None and h['done'].is_set() and (h['tag'] != tag or time.monotonic() - h['at'] > HELPER_KEEP_S):
                _HELPERS.pop(key, None)      # finie, d'une autre demande ou trop vieille : oubliée
                h = None
            if h is None:
                h = {'tag': tag, 'done': threading.Event(), 'result': None, 'error': None, 'at': 0.0}

                def body(h=h):
                    try:
                        h['result'] = fn()
                    except BaseException as e:      # la lecture échoue : l'erreur est rendue à qui attend
                        h['error'] = e
                    finally:
                        h['at'] = time.monotonic()
                        h['done'].set()
                _HELPERS[key] = h
                threading.Thread(target=body, name=f'helper-{key}', daemon=True).start()
                break
            if h['tag'] == tag:      # la même demande : on prend ce fil (ou sa réponse déjà là)
                break
        if job._cancel.is_set():      # un autre fil du verbe vit encore : attendu, jamais doublé
            raise Cancelled('yielded while waiting for the previous request')
        h['done'].wait(step)
        job.beat()
    while not h['done'].wait(step):
        job.beat()
        if job._cancel.is_set():
            raise Cancelled('yielded during the request')
    with _HELPERS_LOCK:
        if _HELPERS.get(key) is h:
            _HELPERS.pop(key, None)      # la réponse est prise une seule fois
    if h['error'] is not None:
        raise h['error']
    return h['result']


def helper_purge():
    """Oublie les réponses gardées plus de HELPER_KEEP_S (une demande qui a renoncé ne les reprendra jamais) ; rend le nombre de fils ou de réponses encore tenus. Appelée par la boucle de reprise, qui tourne tant qu'il en reste."""
    now = time.monotonic()
    with _HELPERS_LOCK:
        for k, h in list(_HELPERS.items()):
            if h['done'].is_set() and now - h['at'] > HELPER_KEEP_S:
                _HELPERS.pop(k, None)
        return len(_HELPERS)


def shielded(job):
    """Le bouclier du travail (Job.shield), ou un bloc sans effet pour un travail qui n'en a pas (les essais, les verbes appelés hors du lanceur)."""
    f = getattr(job, 'shield', None)
    return f() if f else contextlib.nullcontext()


def _weight(value, cap):
    """Le poids approché (signes) du résultat qu'un travail gardé retient : les textes, et 8 pour toute autre valeur ; le compte s'arrête passé `cap`."""
    total, left = 0, [value]
    while left and total <= cap:
        x = left.pop()
        if isinstance(x, (str, bytes)):
            total += len(x)
        elif isinstance(x, dict):
            left.extend(x.keys())
            left.extend(x.values())
        elif isinstance(x, (list, tuple)):
            left.extend(x)
        else:
            total += 8
    return total


class Job:
    """Un travail : son état lisible par la page, ses aides (étape, journal), l'annulation demandée, et la sortie des zones
    rendue par une page sans fenêtre (token, put, take)."""

    def __init__(self, set_, verb, args, clean=str, author='', why='', screen=''):
        self.clean = clean  # nettoyage des secrets (clean_error) : toute ligne et toute étape passent par lui
        self.author = author  # trigramme de la page qui a lancé le travail ('' sans lui) : l'auteur de commit_outputs
        self.id = uuid.uuid4().hex[:12]
        self.data = {'id': self.id, 'set': set_, 'verb': verb, 'args': args, 'author': author, 'state': 'running', 'step': '', 'step_code': '',
                     'done': 0, 'total': 0, 'unit': '', 'log': [], 'result': None, 'started': int(time.time()), 'ended': None,
                     'cause': '', 'why': why, 'screen': screen, 'cut_by': '', 'cut_why': '', 'cut_silent': 0, 'cut_author': ''}      # SOG-0916 : le motif et l'écran (listes fermées, jobs_view), et qui a coupé le travail : cut_by (pilot | yield | release | guard), cut_why (guard : silent | cancel-ignored | orphan), cut_silent (secondes de silence), cut_author (le trigramme de la page qui a coupé)
        self.net_was = None      # (départ d'avant, départ posé) du pas d'Overpass, pour ground/fetch (Jobs.start, _give_back_net)
        self._cancel, self.ran = threading.Event(), False      # ran : posé par le fil du travail à son premier pas (_run, _run_read) ; un fil créé mais pas encore parti n'est jamais « parti » (vitals)
        # jeton du travail : sa page sans fenêtre le réclame une seule fois (claim, après offer du verbe) ; jamais dans
        # view(), le fichier du dernier travail, un journal, une ligne de commande ni une adresse
        self.token = token_urlsafe(32)
        self._inbox, self._given, self._cv = {}, set(), threading.Condition()
        self._offer, self._claimed = None, False
        self.gap = None  # (verbe, départ d'avant, départ de ce travail) : voir Jobs._give_back
        self.seen = time.time()   # le dernier signe de vie du travail (une étape, une ligne de journal, un battement) : Jobs.vitals dit s'il est vivant, silencieux ou bloqué (SOG-0245)
        self.thread = None        # le fil qui exécute le verbe (Jobs.start)
        self.weight = None        # le poids de son résultat, compté une fois, fini (Jobs._keep_read)
        self.procs = []           # les processus que le verbe a lancés et déclarés (track) : un travail libéré les arrête
        self.epoch = 0            # le compteur des écritures du lanceur au départ de la lecture (tools/read_join.py epoch)
        self.waiting, self.after = False, None      # une lecture SUIVANTE : elle attend la fin de la périmée `after` (tools/read_join.py) ; les demandes qui arrivent la rejoignent
        self.joined = 0           # les demandes IDENTIQUES arrivées pendant que cette lecture tournait et qui l'ont rejointe (Jobs._start_read) : un arrêt d'une page ne la coupe qu'à la dernière
        self.lane = False         # la lecture d'UNE carte de la voie rapide (tools/regen_fast.py) : ses places à elle, jamais comptée dans MAX_READS
        self.released = False     # libéré par le lanceur (Jobs.release_job) : ce que le fil abandonné écrira ensuite est perdu
        self.cancel_at = None     # l'heure de la demande d'arrêt, si elle a été faite
        self.auto = False         # lancé par le lanceur lui-même (le gardien du synoptique) ou par une page SANS geste du pilote (AUTO_OK) : il cède la place (Jobs._yield_auto)
        self.resumable = False    # SOG-0841 (lot 2) : un travail de AUTO_OK : cédé à un geste, il est remis en file et repris seul (Jobs.resume_tick) ; le drapeau ne rend préemptible QUE ce travail
        self.yielded = False      # la place lui a été demandée par un geste (posé avec l'arrêt, sous _sl)
        self.tries, self.first = 0, None      # les cessions déjà subies par cette demande, et l'heure (horloge monotone) de la première : les bornes de la file
        self._shield = False      # vrai tant que le travail écrit (shield) : l'arrêt demandé par une cession n'est pas lu, la cession attend
        self._sl = threading.Lock()   # l'entrée du bouclier et la demande de cession se croisent sous ce verrou : l'une ou l'autre gagne, jamais les deux
        self.polled = time.time() # la dernière fois que la page a demandé où il en est (Jobs.view) : une lecture que plus personne ne suit est arrêtée (Jobs._sweep, SOG-0432)

    def offer(self, payload=None):
        """Le verbe ouvre la réclamation du jeton par sa page sans fenêtre (POST /__setup/regen/job/claim), avec ce qu'elle
        doit recevoir en plus (zones, cycle, entrées… : un objet JSON, sans les clés ok, job, token) ; une seule réclamation
        ensuite."""
        payload = dict(payload or {})
        if {'ok', 'job', 'token', 'status'} & set(payload):
            raise ValueError('offer: reserved key')
        json.dumps(payload)  # lisible en JSON, sinon ValueError / TypeError ici, pas à la réclamation
        self._offer = payload

    def put(self, zone, files):
        """Sortie d'une zone remise par la route (déjà contrôlée) : { nom: texte } ; une zone se rend une fois par travail
        (False si elle l'a déjà été : jamais deux fois 64 Mo gardés pour la même zone)."""
        with self._cv:
            if zone in self._given:
                return False
            self._given.add(zone)
            self._inbox[zone] = files
            self._cv.notify_all()
            return True

    def drop(self):
        """Fin du travail : les sorties pas reprises par le verbe sont oubliées (rien ne reste en mémoire)."""
        with self._cv:
            self._inbox.clear()
            self._cv.notify_all()

    def take(self, zone, timeout=None):
        """Attend la sortie de cette zone : { nom: texte }, ou None (délai passé, travail annulé)."""
        end = None if timeout is None else time.time() + timeout
        with self._cv:
            while zone not in self._inbox:
                if self.cancelled() or (end is not None and time.time() >= end):
                    return None
                self._cv.wait(0.5 if end is None else max(0.01, min(0.5, end - time.time())))
            return self._inbox.pop(zone)

    def beat(self):
        """Un signe de vie sans rien d'autre : un verbe qui attend longtemps (réseau, processus) le donne de temps en temps."""
        self.seen = time.time()

    def track(self, proc):
        """Déclare un processus lancé par le verbe (subprocess.Popen) : Jobs.release_job l'arrête si le travail est libéré ; rend le processus."""
        self.procs.append(proc)
        self.seen = time.time()
        return proc

    def step(self, text, done=None, total=None, unit=None, rank=None, ranks=None, failed=None, code=None):
        """`code` (ALPHA 7) : le CODE de l'étape, d'une liste fermée (jobs_view.STEP), gardé dans `step_code` à côté du texte ; sans code, ou hors liste, il est vide : jamais le code de l'étape d'avant à côté d'un texte neuf.
        `rank` / `ranks` (SOG-0929, lot 4) : le rang de la sorte de travail en cours et le nombre de sortes (« 2 sur 3 »), deux ENTIERS (pas des booléens) avec 1 ≤ rank ≤ ranks ≤ RANKS_MAX, sinon ignorés ; gardés dans la vue du travail."""
        self.seen = time.time()
        self.data['step'] = self.clean(str(text))[:200]
        self.data['step_code'] = jobs_view.code(code, jobs_view.STEP)
        if done is not None:
            self.data['done'] = done
        if total is not None:
            self.data['total'] = total
        if unit is not None:
            self.data['unit'] = unit
        if all(type(x) is int for x in (rank, ranks)) and 1 <= rank <= ranks <= RANKS_MAX:
            self.data['rank'], self.data['ranks'] = rank, ranks
        if type(failed) is int and 0 <= failed <= FAILED_MAX:      # SOG-0929 : « m non lues » : le compte des lectures essayées sans y arriver, dit par le verbe lui-même (base/charts-build : `failed` de son résultat), jamais déduit de total − done
            self.data['failed'] = failed

    def log(self, line):
        self.seen = time.time()
        lg = self.data['log']
        text = self.clean(str(line))[:500]  # un verbe ne peut pas y laisser un identifiant, même par mégarde
        m = RAW_ERROR.search(text)
        if m:      # ALPHA 7 (l'ergonome, 23 déc. 2026) : le journal du travail est SERVI (GET regen/job) : le texte d'une exception n'y entre pas, il va à la console du lanceur
            self.detail(text)
            text = (text[:m.start()].rstrip(' :(<[-') + ' : ' if text[:m.start()].strip(' :(<[-') else '') + RAW_CODE
        lg.append(text)
        del lg[:-LOG_MAX]

    def detail(self, line):
        """Le détail d'un échec (le texte de l'exception, nettoyé) : la CONSOLE du lanceur seulement, jamais la réponse du travail (ALPHA 7)."""
        try:
            import console_log
            console_log.emit(f"{self.data['set']}/{self.data['verb']} : {self.clean(str(line))[:500]}")
        except Exception:  # noqa: BLE001 — la console ne fait jamais échouer un travail
            pass

    def cancelled(self):
        """L'arrêt est demandé ET le travail n'écrit pas : dans un bouclier (shield) l'arrêt n'est pas lu, les écritures vont à leur terme."""
        return self._cancel.is_set() and not self._shield

    @property
    def shielded(self):
        return self._shield

    @contextlib.contextmanager
    def shield(self):
        """SOG-0841 (lot 2, Sécurisation) : les ÉCRITURES du verbe (les fichiers, l'index, le commit) tiennent dans ce bloc : une cession (Jobs._yield_auto) ne les coupe pas, elle attend leur fin (20 s au plus). Non imbriquable ; la sortie est dans
        un `finally` (jamais « tenu » après une exception). Entrée : un dernier test de la cession, et `Cancelled` SANS rien écrire si la place a déjà été demandée. Un arrêt du pilote ne refuse pas l'entrée (comme avant)."""
        with self._sl:
            if self._shield:
                raise RuntimeError('shield: not nestable')
            if self.yielded:
                raise Cancelled('yielded before the writes')
            self._shield = True
        try:
            yield
        finally:
            with self._sl:
                self._shield = False

    def pause(self, seconds):
        """Une attente (le délai d'un nouvel essai) que l'arrêt interrompt : elle rend la main dès qu'il est demandé."""
        self._cancel.wait(seconds)
        self.beat()

    def wait_for(self, fn, key, tag, step=0.1):
        """Le travail attend, par pas de 0,1 s, la réponse de `fn` (une LECTURE réseau, en mémoire : aucune écriture, aucun verrou) qui court dans un fil d'aide ; l'arrêt demandé (une cession) la rend aussitôt : `Cancelled`.
        Voir helper_call : au plus UN fil d'aide vivant par verbe."""
        return helper_call(self, key, tag, fn, step)

    def view(self):
        return {**self.data, 'log': list(self.data['log'])}


STORE_MAX = 4 * 1024 * 1024      # la taille au plus du fichier du dernier travail (tools/.regen_last.json : un travail, ses départs, la file reprise) ; au-delà il est lu comme illisible
FAILED_MAX = 100000      # SOG-0929 : la borne du compte de lectures échouées (celle de base/charts-build)
RANKS_MAX = 20      # SOG-0929 : « n sur m » d'un travail de plusieurs sortes (la lecture des cartes : eAIP, VAC, approches) : m au plus vingt
QUIET_S = 120    # secondes sans signe de vie avant qu'un travail soit dit silencieux (SOG-0245)
# SOG-0432 : une LECTURE (un verbe de PARALLEL, brève par nature) ne garde pas sa place indéfiniment. La page la suit en l'interrogeant (toutes les secondes) : sans question depuis READ_ORPHAN_S, la page est partie (onglet fermé,
# écran quitté) et la lecture est arrêtée (cancel) ; si elle ne s'arrête pas dans READ_GRACE_S, ou si elle ne donne plus signe de vie (« stuck », « gone »), le lanceur la libère et la place revient (comme release_job, de lui-même).
READ_ORPHAN_S = 120
READ_GRACE_S = 30
STALE_S = 300    # secondes sans signe de vie avant qu'il soit dit « ne répond plus » : le lanceur peut alors le libérer (Jobs.release_job)
# délai minimal entre deux départs d'un même verbe, en secondes : chaque jeu exporte le sien (tools/regen/<jeu>.py, MIN_GAP ; load_verbs les réunit ici) ; celui d'EAD Basic
# (30 s, tools/regen/proc.py) fait partie de ses conditions : un terrain par geste, jamais en masse (EAD_BASIC.md § 1)
MIN_GAP = {}
SOURCE_PART = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,120}$')     # un nom de dossier ou de fichier de data/local/sources/ : ni séparateur, ni « .. » (le premier signe n'est pas un point), ni espace
# la raison d'un refus d'arguments (400), dans ses mots : chaque jeu exporte EXPLAIN = { (jeu, verbe): fonction(args) → { reason, message, ...paramètres } | None } ; load_verbs les réunit ici (SOG-0144)
EXPLAIN = {}
# les verbes qui ne font que lire : leur travail ne remplace pas le dernier travail qui a écrit (Jobs.work, tools/.regen_last.json › work)
CODE_VERBS = frozenset({('base', 'build'), ('base', 'update'), ('base', 'charts-build'), ('base', 'ead'), ('base', 'ead-update')})      # SOG-0833 : les verbes de construction et de lecture que la garde du code (tools/code_stamp.py) refuse quand tools/ a changé depuis le démarrage ; jamais un état, un plan ni un téléchargement
PERSONAL_VERBS = frozenset({('base', 'status'), ('base', 'fetch'), ('base', 'update'), ('base', 'build')})  # SOG-0772 : les verbes dont `args.personal` est une DEMANDE de la page, gardée par la coche du lanceur (personal_use.guard)
READ_ONLY = {('base', 'ead-plan'), ('base', 'hosts'), ('base', 'status'), ('base', 'coverage'), ('base', 'scope'), ('base', 'cycle'), ('base', 'last'), ('aircraft', 'registry'), ('route', 'compute'), ('route', 'levels'), ('route', 'fra-points'), ('route', 'warm'), ('route', 'rad-state'), ('ground', 'state'), ('stats', 'output'), ('proc', 'lnm'), ('signalement', 'lister'), ('signalement', 'detail'),
             ('vfr', 'status'), ('aircraft', 'status'), ('proc', 'status'), ('pdf', 'status'), ('base', 'charts'), ('scoop', 'zones'), ('base', 'space'), ('engine', 'plan')}
# SOG-0929 (AeroDB, base/charts-verdict) : une NOTE du pilote (un verdict sur une carte : un geste bref qui n'écrit que son propre fichier) est un travail ORDINAIRE pour la place — il la prend, il est refusé 409 pendant une construction (l'écriture est refusée pendant une régénération,
# condition de Sécurisation) — mais il ne remplace pas « le dernier travail qui a écrit » (Jobs.work) ni l'entrée du journal des derniers résultats : l'écran Données dirait sinon que la dernière opération est un verdict. Liste FERMÉE, distincte de READ_ONLY (celle du client).
NOTES = {('base', 'charts-verdict'), ('stats', 'monitor')}      # + stats/monitor : un geste bref qui n'écrit que son script chez le pilote (hors de data/) ; son état se lit sans devenir « le dernier travail »
# SOG-0206 : la page lit seule, en fond, la couche sol d'un terrain (ground/fetch, ~30 s) dès qu'elle a lu ses procédures ; le contrôle de route que le pilote lance à ce moment-là
# était refusé (409 « a job is already running ») et l'écran disait « n'a pas répondu ». Un travail de SIDE (le calcul et le contrôle de route, qui ne font que lire la base et les
# procédures) part donc à côté d'un travail de BACKGROUND (qui n'écrit que proc/ground/, jamais ce que le calcul lit) : un seul à côté à la fois, jamais à côté d'un autre travail.
# SOG-0384 : les LECTURES PURES de l'état (rien n'est écrit, chacune est brève) ne tiennent PAS la place : un travail qui écrit tourne, elles partent à côté (et à côté l'une de l'autre) au lieu d'être refusées 409 « a job is already running » — l'écran Données demande base/status, base/cycle et pdf/status
# à l'ouverture ; la seconde était refusée et l'écran disait « l'état de votre base n'est pas connu ». Chacune est un travail à part (son identifiant, view, cancel), jamais écrit dans le fichier du dernier travail, jamais « le travail qui tient la place » (running()).
# SOG-0841 (lot 1) : cinq lectures de plus partent à côté d'un travail long, au lieu d'un 409 « occupé » : vfr/circuits (la Carte, à chaque montage ; RETIRÉ le 20 déc. 2026 : plus d'extracteur), vfr/status, aircraft/status et proc/status (Données, à l'ouverture), proc/lnm (une base
# de Little Navmap, ouverte en lecture seule). Règle : un verbe n'est PARALLEL que s'il n'écrit RIEN, pas même un cache, sur disque (route/warm remplit seulement le contexte en mémoire que garde déjà le calcul, sous SOLVER_LOCK, mêmes bornes) ; chaque verbe a été lu par Sécurisation, ligne à ligne ; et chaque verbe PARALLEL est READ_ONLY (le cas K1461 le lit par ast).
# weather/world reste à part : son `run` appelle _migrate (déplace et supprime des dossiers) AVANT la branche « status », et PARALLEL est une clé (jeu, verbe), pas une action. proc/lnm : durée non mesurée, il peut tenir une des MAX_READS places jusqu'à READ_ORPHAN_S + READ_GRACE_S.
PARALLEL = {('base', 'ead-plan'), ('base', 'hosts'), ('base', 'status'), ('base', 'cycle'), ('base', 'coverage'), ('base', 'scope'), ('base', 'last'), ('aircraft', 'registry'), ('route', 'fra-points'), ('route', 'warm'), ('route', 'rad-state'), ('ground', 'state'), ('pdf', 'status'), ('signalement', 'lister'), ('signalement', 'detail'),
            ('vfr', 'status'), ('aircraft', 'status'), ('proc', 'status'), ('proc', 'lnm'), ('base', 'charts'), ('scoop', 'zones'), ('base', 'space'), ('engine', 'plan')}
# SOG-0410 : la liste « Mes signalements » et la fiche d'un signalement (signalement/lister, /detail) sont des LECTURES brèves ; elles partent à côté d'un travail qui écrit (une reconstruction de la base ne rend pas la liste muette : 409). noter et commenter ÉCRIVENT : ils restent seuls.
CHARTS_KEY = ('base', 'charts-build')      # la lecture des cartes (la voie de fond) : la file la reconnaît par sa clé
BACKGROUND = {('ground', 'fetch'), ('base', 'charts-build'), ('route', 'rad-take')}      # SOG-0929 : un calcul de route part à côté de la lecture des cartes (elle n'écrit que son propre dossier de cartes : ni la base ni les procédures que le calcul lit)
OVERPASS_GAP_S = 10.0          # jamais deux requêtes d'Overpass parties à moins de 10 s l'une de l'autre, même cédées et reprises à la chaîne : le plancher de 30 s (MIN_GAP) ne s'applique pas à une reprise, c'est la seule borne de débit
YIELD_WAIT_S, YIELD_SHIELD_WAIT_S = 8, 20      # l'attente d'une cession (le geste reçoit « occupé » au-delà, comme avant) ; 20 s tant que le travail écrit (bouclier)
CEDED_KEPT = 32                # les cessions dont la page peut encore demander des nouvelles (view)
SIDE = {('route', 'compute'), ('route', 'levels')}      # SOG-0529 : route/levels lit comme route/compute (relecture de Sécurisation : ni « dernier travail qui a écrit », ni 409 à côté de ground/fetch)


def _gap_free(key, a):
    """SOG-0666 : ce départ ne compte pas dans l'attente minimale (MIN_GAP) et n'y est pas soumis : la lecture de l'état de la publication du synoptique monde (`weather/world`, `action: status`, jamais d'appel réseau). Elle comptait comme un départ : ouvrir l'écran Données armait dix minutes d'attente, et le « Construire » d'après était refusé (« possible dans 585 s »)."""
    return key == ('weather', 'world') and isinstance(a, dict) and a.get('action') == 'status'


SCRUB_DEPTH = 12
RAW_ERROR = re.compile(r'urlopen error|WinError \d+|\[Errno -?\d+\]|Traceback \(most recent call last\)|\bgetaddrinfo\b|\[SSL: |_ssl\.c|OSError\(|\bsocket\.\w+|\bFile "[^"]+", line \d+|Connection (?:reset|refused|aborted)|\btimed out\b', re.I)      # the text of an EXCEPTION (ALPHA 7, the ergonomist 22 Dec 2026): it never leaves the launcher to a screen or an answer; it goes to the Journal of the job (job.log), the screen has a code
RAW_CODE = 'error'


def scrub(value, data=''):
    """The result of a job, cleaned AT THE EXIT (ALPHA 7, Sécurisation 22 Dec 2026): every string of it that can hold a path (a slash, a bar, an « @ ») goes through data_sync.clean_text — the data folder → « data », the suite → « suite », any user folder
    → « ~ », no identifier in an address — so that a verb that returns `str(e)` of an OSError (a file name, the account of the workstation) never sends it to the page or to the file of the last job, whatever the verb. A new structure (dict, list, tuple), the
    other values as they are; deeper than SCRUB_DEPTH the branch is dropped (None): a path never passes by being deep. Never raises."""
    try:
        import data_sync
        return _scrub(value, data, 0, data_sync.clean_text)
    except Exception:  # noqa: BLE001 — a cleaner that fails must not lose the result, but nothing is said that it did not clean: the plain text is kept only without a slash
        return _scrub(value, data, 0, lambda t, d: t if not re.search(r'[\\/@]', t) else '')


def _scrub(value, data, depth, clean):
    if isinstance(value, str):
        if RAW_ERROR.search(value):
            return RAW_CODE
        return clean(value, data) if len(value) > 2 and re.search(r'[\\/@]', value) else value
    if isinstance(value, (dict, list, tuple)) and depth >= SCRUB_DEPTH:
        return None
    if isinstance(value, dict):
        return {_scrub(k, data, depth + 1, clean) if isinstance(k, str) else k: _scrub(v, data, depth + 1, clean) for k, v in value.items()}      # the KEYS too: a dict indexed by a path or a file name keeps no path
    if isinstance(value, list):
        return [_scrub(v, data, depth + 1, clean) for v in value]
    if isinstance(value, tuple):
        return tuple(_scrub(v, data, depth + 1, clean) for v in value)
    return value


def clean_error(text, ctx=None):
    """Texte d'une erreur sans secret, avant le journal du travail et la page : les identifiants d'EAD Basic du poste (s'il y en a),
    les jetons, identifiants de session et adresses de courriel (proc_ead.sanitize), puis les « utilisateur:mot de passe@ » et les
    paramètres de session ou de jeton d'une adresse. Ne lève jamais."""
    out = str(text)
    try:
        tools = os.path.dirname(os.path.abspath(__file__))
        if tools not in sys.path:
            sys.path.insert(0, tools)
        import proc_ead
        secrets = _ead_credentials(ctx['secrets']) if ctx and ctx.get('secrets') else ()
        out = proc_ead.sanitize(out, [s for s in secrets if s])
    except Exception:  # le filtre ci-dessous s'applique quand même
        pass
    out = re.sub(r'(?i)(\b[a-z][a-z0-9+.-]*://)[^/\s:@]+:[^/\s@]*@', r'\1<secret>@', out)
    try:      # ALPHA 7 : jamais le chemin de ce poste (le nom du compte Windows) dans une réponse : le dossier des données → « data », la suite → « suite », tout dossier d'utilisateur → « ~ » (data_sync.clean_text, la seule fonction)
        import data_sync
        out = data_sync.clean_text(out, (ctx or {}).get('data') or '')
    except Exception:  # noqa: BLE001 — le filtre des secrets a déjà passé
        pass
    out = re.sub(r'(?i)([?&;](?:jsessionid|session|sid|token|access_token|key|apikey|password|pwd|pass)=)[^&#\s]*', r'\1<secret>', out)
    return out


def deposited(jobs, out, code):
    """Rend `code` tel quel ; un fichier DÉPOSÉ (POST /__setup/base/upload, réponse `ok`) compte comme une écriture hors travaux (Jobs.touch) : la lecture de l'état qui tournait déjà ne sera pas rejointe, elle rendrait l'état d'avant le dépôt."""
    if jobs is not None and isinstance(out, dict) and out.get('ok') is True:
        jobs.touch()
    return code


class Jobs:
    """Un travail à la fois ; REGISTRY : (jeu, verbe) → (fonction(job, args, ctx) → résultat, contrôle(args) → args | None) ;
    MIN_GAP : délai minimal entre deux départs d'un verbe (refus 'too-soon', 429, avec `wait` en secondes)."""

    def __init__(self, registry, ctx=None, min_gap=None, store=None, quiet_s=None, stale_s=None, read_orphan_s=None, read_grace_s=None, clock=None, resume_quiet_s=None, auto_resume=True, yield_wait_s=None, shield_wait_s=None):
        self.quiet_s = QUIET_S if quiet_s is None else quiet_s      # sans signe de vie depuis tant de secondes : « silencieux »
        self.stale_s = STALE_S if stale_s is None else stale_s      # depuis tant de secondes : « ne répond plus » (libérable)
        self.read_orphan_s = READ_ORPHAN_S if read_orphan_s is None else read_orphan_s    # une lecture que la page n'interroge plus depuis tant de secondes : arrêtée
        self.read_grace_s = READ_GRACE_S if read_grace_s is None else read_grace_s        # arrêt demandé et pas obéi depuis tant de secondes : libérée
        self.registry = dict(registry)
        self.ctx = ctx if ctx is not None else {}
        self.ctx['running'] = self.running      # SOG-0929 : un verbe de lecture (base/charts, action `local`) demande si une lecture de fond (la lecture des cartes) tient la place
        self.ctx['failed_reading'] = self.failed_reading      # la ligne « Cartes du poste » (base/charts, action `local`) demande si la relecture de fond de ce lancement est tombée en panne
        self.ctx['gap_started'] = self.gap_started      # SOG-0666 : un verbe (weather/world status) dit l'heure du dernier départ compté pour l'attente minimale
        self.lock = threading.Lock()
        self.journal_lock = threading.Lock()  # le journal des derniers résultats (last_results.json) : deux travaux qui finissent ensemble ne l'écrivent pas en même temps (lecture, ajout, écriture : une entrée perdue sinon)
        self.cur = None
        self.side = None  # le travail de SIDE qui court à côté d'une lecture de fond (SOG-0206), ou le dernier : view(id) et cancel(id) le trouvent
        self.min_gap = dict(MIN_GAP if min_gap is None else min_gap)
        self.last = {}  # (jeu, verbe) → heure (time.time) du dernier départ
        self.store = store  # tools/.regen_last.json : le dernier travail et les derniers départs, gardés d'un lancement à l'autre
        self.kept = None  # dernier travail d'un lancement précédent (« interrupted » s'il courait encore)
        self.work = None  # la vue du dernier travail qui n'est pas une simple lecture (une construction, une reprise…) : un base/status juste après ne l'écrase pas
        self.held = ''  # raison d'une suspension des départs (la mise à jour de la suite) ; vide : les travaux partent
        self.chart_writes = 0      # le compteur des lectures de CARTE (la voie rapide, tools/regen_fast.py) : à part, une carte lue ne périme que les questions qui en dépendent (tools/read_join.py)
        self.writes = 0      # le compteur des ÉCRITURES : +1 au départ et à la fin de chaque travail qui n'est pas une lecture, et à `touch()` (une écriture hors travaux) ; une lecture ne rejoint que celle partie au même compteur (_start_read)
        self.reads = collections.OrderedDict()  # SOG-0384 : les lectures parallèles (PARALLEL) et les travaux remplacés à leur place, par identifiant : view et cancel les trouvent ; au plus READS_KEPT
        self.clock = clock or time.monotonic      # SOG-0841 (lot 2) : horloge MONOTONE des bornes de la file de reprise (les essais en passent une simulée)
        self.resume_quiet = dict(RESUME_QUIET_S if resume_quiet_s is None else resume_quiet_s)
        self.auto_resume = auto_resume      # faux : les essais appellent resume_tick à la main
        self.yield_wait_s = YIELD_WAIT_S if yield_wait_s is None else yield_wait_s
        self.shield_wait_s = YIELD_SHIELD_WAIT_S if shield_wait_s is None else shield_wait_s
        self.queue = []      # les demandes cédées à un geste, à reprendre : { key, args, author, tries, born, origin } ; au plus RESUME_MAX, une par (verbe, arguments) ; perdue à l'arrêt du lanceur
        self.failed_reread = None      # la dernière relecture des cartes EN PANNE (le travail fini) tant qu'aucune relecture n'a réussi depuis : la liste des travaux la garde (listing, `failed`) ; en mémoire, un nouveau lancement la remet en file
        self.ceded = collections.OrderedDict()      # identifiant du travail cédé → { queued, resumedAs?, gaveUp? } : ce que la page qui le suivait lit (view) pour aller au travail repris
        self.activity = self.clock()      # le dernier départ ou la dernière fin d'un travail (la fenêtre de silence de la reprise)
        self.net_last = {}      # verbe → heure (horloge monotone) du dernier départ d'un travail qui demande au réseau d'Overpass (OVERPASS_GAP_S)
        self.last_author = ''      # SOG-0953 : le dernier trigramme d'un travail lancé par un geste : l'auteur du commit des points VFR construits après l'arrivée d'une carte (aucun trigramme : rien n'est construit)
        self.vfr_skip = {}      # SOG-0953 : { (cycle, OACI) : (taille, date) du PDF } les terrains déjà essayés par ce lanceur : sautés tant que leur carte n'a pas changé
        self._resumer = None
        self._load()
        self._queue_stale_charts()      # SOG-0929 : la lecture des cartes que la mise à jour a invalidée est mise en file, en fond
        self._kick()      # SOG-0929 : une lecture de fond gardée du lancement d'avant (PERSIST_QUEUE) repart seule, quand la place est libre

    def _load(self):
        """Relit le dernier travail et les derniers départs : un travail qui courait quand le lanceur s'est arrêté devient
        « interrupted » ; les délais (MIN_GAP) valent par-delà un redémarrage. Fichier absent ou illisible : rien."""
        if not self.store:
            return
        v, why = safe_json.read(self.store, STORE_MAX)      # SOG-0468 : le lecteur borné des fichiers non fiables (jamais d'exception : absent, trop gros, trop profond, illisible → rien), sans garde à soi autour d'un json.load
        if why:
            return
        w = v.get('work') if isinstance(v, dict) else None
        if isinstance(w, dict) and isinstance(w.get('id'), str):
            self.work = w
        j = v.get('job') if isinstance(v, dict) else None
        if isinstance(j, dict) and isinstance(j.get('id'), str):
            if j.get('state') == 'running':
                j.update(state='interrupted', ended=j.get('ended') or int(time.time()))
            self.kept = j
        # le fichier est lu comme HOSTILE (Sécurisation, 15 Dec 2026) : « last » est un dictionnaire ou rien ; une valeur est un entier ou un flottant (pas un booléen), FINI (ni NaN, ni infini, ni un entier de 400 chiffres : float() lève OverflowError), et une heure
        # plausible (de 0 à maintenant + un jour) ; sinon elle est ignorée, jamais une exception : le lanceur démarre
        last = v.get('last') if isinstance(v, dict) and isinstance(v.get('last'), dict) else {}
        for k, t in last.items():
            if not (isinstance(k, str) and '/' in k and type(t) in (int, float)):
                continue
            try:
                t = float(t)
            except OverflowError:
                continue
            if math.isfinite(t) and 0 <= t <= time.time() + 86400:
                self.last[tuple(k.split('/', 1))] = t
        # SOG-0929 : la lecture des cartes que le lanceur faisait (ou attendait de faire) quand il s'est arrêté repart seule à cette relance : une liste FERMÉE (PERSIST_QUEUE), jamais d'argument ni de chemin lu du fichier
        for e in (v.get('pending') if isinstance(v, dict) and isinstance(v.get('pending'), list) else [])[:RESUME_MAX]:
            # le fichier est lu comme HOSTILE : la clé n'est prise que si c'est une liste de DEUX chaînes (un élément liste ou dictionnaire rendrait le test d'appartenance impossible : TypeError, le lanceur ne démarrerait plus)
            raw = e.get('key') if isinstance(e, dict) else None
            k = (raw[0], raw[1]) if isinstance(raw, list) and len(raw) == 2 and all(type(x) is str for x in raw) else ()
            tries = e['tries'] if isinstance(e, dict) and type(e.get('tries')) is int and 0 <= e['tries'] <= 10 ** 6 else 0
            if k in PERSIST_QUEUE and k in self.registry and auto_allowed(k, {}) and not any(q['key'] == k for q in self.queue):
                author = e['author'] if type(e.get('author')) is str and TRIGRAM.fullmatch(e['author']) else ''
                left = charts_left(self.ctx) if e.get('why') == 'downloaded' else 0      # SOG-0941 (2) : la cause est gardée d'un lancement à l'autre ; le compte est RECOMPTÉ, jamais lu du fichier
                said = {'why': 'downloaded', 'n': left} if left else {'why': 'keep-fresh'}
                self.queue.append({'key': k, 'args': {}, 'author': author, 'tries': tries + 1, 'born': self.clock(), 'origin': '', **said, 'screen': ''})      # +1 : un lancement de plus l'a coupée

    def _queue_stale_charts(self):
        """SOG-0929 : une lecture invalidée par une mise à jour est une lecture à reprendre. À ce lancement, si les cartes locales ont été lues avec d'autres lecteurs, ou si le fichier des pages en lit moins que le code, la lecture des
        cartes (base/charts-build, sans argument) est mise en file EN FOND, comme celle d'un lancement coupé : marquée `auto`, elle cède à tout geste et reprend seule. Jamais deux fois, jamais pendant une fusion en attente, jamais sans
        cartes déjà lues ni sans dossier de données. Ne lève jamais."""
        k = ('base', 'charts-build')
        if k not in self.registry or not auto_allowed(k, {}) or merge_pending(self.ctx) or not stale_charts(self.ctx.get('data')):
            return
        with self.lock:      # au lancement personne d'autre ; plus tard (_requeue_stale) la reprise et les gestes passent ici aussi
            queued = next((q for q in self.queue if q['key'] == k), None)      # une lecture coupée et reprise de la file du dernier lancement : la même cause est à dire si les lecteurs ont changé entre-temps
            if queued:
                queued['why'] = 'readers-changed'
                return
            self.queue.append({'key': k, 'args': {}, 'author': '', 'tries': 0, 'born': self.clock(), 'origin': '', 'why': 'readers-changed', 'screen': ''})      # la cause à elle (« les lecteurs ont été mis à jour »), le texte est au cadre

    def _requeue_stale(self):
        """L'ergonome (20 déc. 2026) : une lecture `auto` n'est jamais abandonnée tant que sa cause dure. À sa borne (soixante cessions ou douze heures) la lecture des lecteurs changés sort de la file, puis REVIENT par la même fonction qu'au
        lancement (_queue_stale_charts : elle ne revient que si les cartes sont encore lues par d'autres lecteurs, jamais une fois la lecture finie). Le délai de retour est le silence que la reprise exige déjà avant tout départ (RESUME_QUIET_S :
        cinq secondes pour cette lecture) : elle repart au premier moment sans geste, jamais au milieu d'une série de gestes ; l'entrée est neuve, ses bornes repartent de zéro (sinon elle serait abandonnée à nouveau aussitôt). Pas de boucle
        sans avancement : une carte qui échoue ne remet rien en file (la lecture finit et écrit les lecteurs d'aujourd'hui, ses échecs comptés), et ce qui était lu est gardé (points de reprise du manifeste). Hors du verrou : lit le disque."""
        self._queue_stale_charts()
        self._kick()

    def _pending(self):
        """SOG-0929 : ce que le lanceur reprendra à sa relance : les entrées de la file de PERSIST_QUEUE et le travail de ce genre qui court (cédé ou non), { key, author, tries } ; la fin d'un tel travail (fini, arrêté par le pilote, en erreur) le retire d'ici."""
        said = lambda d: {'why': 'downloaded'} if d.get('why') == 'downloaded' else {}      # SOG-0941 (2) : la seule cause gardée (le compte se refait à la relance)
        out = [{'key': list(e['key']), 'author': e['author'], 'tries': e['tries'], **said(e)} for e in self.queue if e['key'] in PERSIST_QUEUE]
        c = self.cur
        if c is not None and c.resumable and c.data['state'] == 'running' and (c.data.get('set'), c.data.get('verb')) in PERSIST_QUEUE and not any(o['key'] == [c.data['set'], c.data['verb']] for o in out):
            out.append({'key': [c.data['set'], c.data['verb']], 'author': c.author, 'tries': c.tries, **said(c.data)})
        return out

    def _save(self):
        """Écrit le dernier travail (sans secret : son journal est déjà nettoyé) et les derniers départs ; jamais d'erreur."""
        if not self.store:
            return
        def kept(v):      # une clé du résultat qui commence par « _ » est pour la page seule (le texte d'un journal de vol, stats/output) : jamais écrite ici, ni dans « job » ni dans « work »
            if isinstance(v, dict) and isinstance(v.get('result'), dict):
                return {**v, 'result': {k: x for k, x in v['result'].items() if not str(k).startswith('_')}}
            return v
        if self.cur and (self.cur.data.get('set'), self.cur.data.get('verb')) not in READ_ONLY | NOTES:
            self.work = kept(self.cur.view())
        j = kept(self.cur.view() if self.cur else self.kept)
        pending = self._pending()
        try:
            tmp = self.store + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump({'job': j, **({'work': self.work} if self.work else {}), 'last': {f'{a}/{b}': t for (a, b), t in self.last.items()}, **({'pending': pending} if pending else {})}, f, ensure_ascii=False)
            os.replace(tmp, self.store)
        except (OSError, TypeError, ValueError):
            pass

    READS_KEPT = 32
    READS_WEIGHT = 16 * 1024 * 1024      # le POIDS des résultats gardés, pas seulement leur nombre (le texte d'un journal de vol : 64 Mo au plus, stats/output)
    MAX_READS = 6      # SOG-0384 (Sécurisation) : au plus six lectures parallèles EN COURS à la fois (l'écran en lance trois à l'ouverture), comptées sous le verrou : une page ne peut pas en lancer cent (READS_KEPT ne borne que ce qui est GARDÉ) ; la septième : le refus « occupé » (409)

    def _start_read(self, key, fn, a, author, why='', screen=''):
        """SOG-0384 : une lecture pure part à côté du travail en cours (et des autres lectures), sans tenir la place : un fil à elle, son identifiant, ni le fichier du dernier travail, ni le journal persistant, ni le délai minimal."""
        if key in READ_ONLY and why in ('', 'screen-open'):      # une QUESTION n'écrit rien, donc ne signe rien : l'auteur ne sert qu'aux commits ; sans cela la liste des travaux dit « Vous » d'une lecture que l'écran a lancée seul
            author = ''
        job = Job(*key, a, clean=lambda t: clean_error(t, self.ctx), author=author, why=why, screen=screen)
        with self.lock:
            job.epoch = read_join.epoch(self, key)
            if key in READ_ONLY:      # la MÊME question (même verbe, mêmes arguments) déjà en cours se REJOINT : un seul travail rendu à tous, sans place de plus (cinq blocs « base absente » demandaient cinq fois le même relevé)
                same = read_join.same(self, key, a)      # aucune écriture qui la concerne n'a commencé ni fini depuis son départ (ou elle attend son tour : elle partira après), sinon elle rendrait l'état d'AVANT
                if same is not None:
                    same.joined += 1
                    return {'ok': True, 'job': same.id, 'joined': True}
                job.after = read_join.stale(self, key, a)      # une lecture périmée de cette question tourne : UNE suivante attend sa fin (au plus une en cours, une suivante)
                job.waiting = job.after is not None
            running = sum(1 for r in self.reads.values() if r.data['state'] == 'running' and not r.lane)      # les lectures de carte de la voie rapide ont leurs places (regen_fast) : elles ne comptent pas contre celles des questions
            if running >= self.MAX_READS:
                oldest = min((r for r in self.reads.values() if r.data['state'] == 'running' and not r.lane), key=lambda r: r.data['started'])      # SOG-0432 : la plus ancienne des lectures qui tiennent les places : son âge, ses signes de vie (la page dit « la plus ancienne tourne depuis n s »)
                return {'ok': False, 'status': 409, 'reason': 'busy', 'message': 'a job is already running', **({'job': self.cur.id, 'running': self._summary(self.cur)} if self.cur and self.cur.data['state'] == 'running' else {}), 'reads': running, 'max_reads': self.MAX_READS, 'oldest_read': self._summary(oldest)}      # le refus habituel « occupé », avec le travail qui tient la place
            self._keep_read(job)
        job.thread = threading.Thread(target=read_join.run, args=(self, job, fn, a), daemon=True)
        job.thread.start()
        return {'ok': True, 'job': job.id}

    def touch(self):
        """Une écriture HORS travaux (un fichier déposé, un réglage) vient d'avoir lieu : les lectures en cours ne seront plus rejointes (elles rendraient l'état d'avant). Le lanceur ne date pas seul ces écritures : à l'appelant de le dire."""
        with self.lock:
            self.writes += 1

    def _keep_read(self, job):
        """Sous le verrou : la lecture (ou le travail fini dont la place est reprise) est gardée par son identifiant (view, cancel) ; au plus READS_KEPT, le plus ancien FINI part le premier."""
        self.reads[job.id] = job
        while len(self.reads) > self.READS_KEPT:
            old = next(iter(self.reads))
            if self.reads[old].data['state'] == 'running':
                break
            self.reads.pop(old)
        done = [(i, r) for i, r in self.reads.items() if r.data['state'] != 'running' and r.data['ended']]
        for _, r in done:
            if r.weight is None:
                r.weight = _weight(r.data['result'], self.READS_WEIGHT)
        heavy = sum(r.weight for _, r in done)
        for i, r in done[:-1]:      # le dernier gardé reste, si lourd soit-il : sa page ne l'a peut-être pas encore pris
            if heavy <= self.READS_WEIGHT:
                break
            heavy -= r.weight
            del self.reads[i]

    def _run_read(self, job, fn, a):
        job.ran, exc = True, None
        try:
            try:
                res = fn(job, a, self.ctx)
                if job.released:       # SOG-0432 : libérée (Jobs._sweep) pendant qu'elle tournait : ce qu'elle rend maintenant est perdu
                    return
                ended = 'cancelled' if job.cancelled() else 'done'
                job.data['result'] = scrub(res, (self.ctx or {}).get('data') or '')      # le résultat D'ABORD, l'état ensuite (K3239)
                job.data['state'] = ended
            except Exception as e:      # la lecture échoue : l'erreur est dite à la page, nettoyée ; le lanceur continue
                if job.released:
                    return
                exc = e
                msg = clean_error(e, self.ctx)
                job.log(f'error: {msg}')
                job.data['result'] = scrub({'message': msg[:300]}, (self.ctx or {}).get('data') or '')      # le résultat D'ABORD, l'état ensuite (K3239)
                job.data['state'] = 'error'
            job.data['ended'] = int(time.time())
            job.data['cause'] = job_cause.of(job.data['state'], job.data['result'], exc)      # le mot d'un échec (liste fermée), posé ici une fois
        finally:
            job.drop()
            if job.data['state'] == 'running':
                job.data['state'], job.data['cause'] = 'error', 'internal'
                job.data['ended'] = job.data['ended'] or int(time.time())

    def start(self, set_, verb, args, author='', auto=False, page_auto=False, _resume=None, why='', screen=''):
        """auto : le travail est lancé par le lanceur LUI-MÊME (le gardien du synoptique, tools/weather_keep.py) : il cède la place à tout geste qui n'est pas une lecture à côté (SOG-0525 (3)).
        page_auto : la page a posé `auto: true` (le booléen, POST de regen/job) : pris en compte SEULEMENT pour AUTO_OK sur ses arguments normalisés (auto_allowed), sinon ignoré en silence ; le travail cède alors la place ET est repris seul
        (SOG-0841, lot 2). _resume : une entrée de la file (jamais un champ du POST) : la même demande relancée par resume_tick, par CE chemin (contrôle, garde, voies) ; seul le plancher MIN_GAP n'est pas opposé."""
        key = (str(set_ or ''), str(verb or ''))
        author = author if isinstance(author, str) and TRIGRAM.fullmatch(author) else ''
        self.last_author = author or self.last_author
        screen = jobs_view.code(screen, jobs_view.SCREEN)      # SOG-0916 : une liste fermée ; hors liste : ignoré, jamais refusé
        why = jobs_view.code(why, jobs_view.WHY) or ('keep-fresh' if auto is True and not page_auto else '')      # un travail lancé par le lanceur lui-même garde à jour
        if key not in self.registry:
            return {'ok': False, 'status': 400, 'message': f'unknown operation {key[0]}/{key[1]}'}
        fn, check = self.registry[key]
        a = check(args if isinstance(args, dict) else {})
        if a is None:
            why = None
            try:
                why = EXPLAIN[key](args if isinstance(args, dict) else {}) if key in EXPLAIN else None
            except Exception:       # la raison est un plus : un refus reste un refus
                why = None
            return {'ok': False, 'status': 400, **(why if isinstance(why, dict) and why.get('message') else {'message': 'invalid arguments'})}
        if key in CODE_VERBS and (guard := self.ctx.get('code_guard')) is not None and guard.changed():
            # SOG-0833 : le Python que ce lanceur a chargé n'est plus celui du disque (une mise à jour de la suite a remplacé tools/ sans le relancer) : une construction ou une lecture mélangerait
            # l'ancien et le nouveau. Refusé AVANT tout : rien n'est lancé ni écrit ; la page dit la cause (relancer le lanceur).
            return {'ok': False, 'status': 409, 'reason': 'code-changed', 'message': 'the launcher runs older code than the files on disk: restart the launcher, then start again'}
        if key in PERSONAL_VERBS:      # SOG-0772 (la garde, la forme de Sécurisation) : UN seul point, à l'ENTRÉE des quatre verbes qui reçoivent `personal` ; sans la coche du lanceur la liste de la page n'est qu'une demande, jamais lue
            a = personal_use.guard(a, self.ctx.get('data'))
        with self.lock:
            procs = self._sweep()      # SOG-0432 : les lectures que plus personne ne suit ou qui ne répondent plus rendent leur place avant que celle-ci soit comptée
        self._kill(procs)
        import regen_fast
        if regen_fast.takes(key, a):      # la lecture d'UNE carte (base/charts-build { kept }) : sa voie, ses places, jamais celle du lanceur
            return regen_fast.submit(self, key, fn, a, author, why, screen, auto)
        if key in PARALLEL:
            # Une lecture ne prend JAMAIS la place, seule ou non : elle n'écrit rien, un geste qui arrive pendant qu'elle court n'a donc rien à
            # attendre (seule sur la place, elle faisait refuser route/compute en 409 « occupé » tant qu'un écran lisait). La borne est MAX_READS.
            with self.lock:
                held = self.held
            if held:
                return {'ok': False, 'status': 409, 'reason': held, 'message': f'no job starts now ({held})'}
            return self._start_read(key, fn, a, author, why, screen)
        resumable = bool(page_auto is True or _resume) and auto_allowed(key, a)      # jugé sur les arguments normalisés, après la garde
        if (said := regen_auto.claim_early(self, key, a, page_auto, _resume)) is not None:      # route/rad-take `auto` : rien à prendre = un mot fermé, aucun travail (jugé avant « occupé »)
            return said
        if key != ('weather', 'world') and not (auto or resumable):      # un travail lancé sans geste ne fait jamais céder un autre : il reçoit « occupé » (la page le prend pour « pas maintenant »)
            self._yield_auto(key)
        with self.lock:
            if self.held:
                return {'ok': False, 'status': 409, 'reason': self.held, 'message': f'no job starts now ({self.held})'}
            side, pair = False, regen_pair.slot(self, key)      # la paire du clic (le sol et les procédures, tools/regen_pair.py) : l'un part à côté de l'autre
            alone = None if pair else regen_pair.holder(self)
            if pair:
                side = pair == 'side'
            elif self.cur and self.cur.data['state'] == 'running':
                if key in SIDE and (self.cur.data.get('set'), self.cur.data.get('verb')) in BACKGROUND and not (self.side and self.side.data['state'] == 'running'):
                    side = True       # à côté de la lecture de fond, jamais à côté d'un autre travail
                else:
                    if (queued := regen_auto.queue_busy(self, key, a, author, why, screen, page_auto, _resume)) is not None:      # route/rad-take `auto` : la file de reprise, jamais un 409
                        return queued
                    return {'ok': False, 'status': 409, 'reason': 'busy', 'message': 'a job is already running', 'job': self.cur.id, 'running': self._summary(self.cur)}
            elif alone is not None:      # le travail de la paire qui reste court sur la place d'à côté : il tient la place pour toute autre opération
                if (queued := regen_auto.queue_busy(self, key, a, author, why, screen, page_auto, _resume)) is not None:      # route/rad-take `auto` : la file de reprise, comme derrière `cur`
                    return queued
                return {'ok': False, 'status': 409, 'reason': 'busy', 'message': 'a job is already running', 'job': alone.id, 'running': self._summary(alone)}
            free = _gap_free(key, a)      # SOG-0666 : la lecture de l'état (sans réseau) ne compte pas dans l'attente et n'y est pas soumise
            gap, now = None if free else self.min_gap.get(key), time.time()
            if gap and key in self.last and now - self.last[key] < gap and not (_resume and resumable):
                wait = max(1, int(gap - (now - self.last[key]) + 0.999))
                return {'ok': False, 'status': 429, 'reason': 'too-soon', 'wait': wait, 'message': f'too soon: wait {wait} s'}
            refused = regen_auto.claim(self, key, a, page_auto, _resume)      # `auto` sur proc/eaip-fetch : jugé et marqué ICI, jamais rétrogradé en geste
            if refused is not None:
                return refused
            prev = self.last.get(key)
            if not free:
                self.last[key] = now
            job = Job(*key, a, clean=lambda t: clean_error(t, self.ctx), author=author, why=why, screen=screen)
            if why == 'downloaded' and isinstance(_resume, dict):
                job.data['n'] = _resume.get('n') or 0      # SOG-0941 (2) : « Lire {n} cartes » : le compte pris à la mise en file
            job.auto = bool(auto) or resumable
            job.resumable = resumable
            if resumable or key in BACKGROUND:
                job.data['background'] = True      # SOG-0929 : un travail DE FOND (il cède à un geste) : l'écran ne le compte pas comme « l'opération en cours » ; jamais un champ posé par la page
            if _resume and resumable:
                job.tries, job.first = _resume['tries'], _resume['born']
                if _resume['origin']:      # une mise en file de fond (SOG-0929) n'a pas de travail d'origine : la page n'en suit aucun
                    job.data['resumedFrom'] = _resume['origin']
                    self._settle(_resume['origin'], queued=False, resumedAs=job.id)
            else:
                self._absorb(key, a, job.id)      # la même demande attendait en file (cédée à un geste) : ce travail, d'office ou geste, la remplit — jamais deux lectures pour une reprise
            self.writes += 1      # une écriture a commencé : les lectures déjà en cours ne seront plus rejointes (_start_read)
            self.activity = self.clock()
            if key == ('ground', 'fetch'):
                job.net_was = (self.net_last.get(key), self.clock())      # le départ d'avant, rendu (_give_back_net) si ce travail n'a envoyé aucune demande
                self.net_last[key] = job.net_was[1]
            job.gap = None if free else (key, prev, now)      # le départ rendu si le travail dit qu'il n'a pas atteint le réseau (_run)
            old = self.side if side else self.cur
            if old:
                self._keep_read(old)      # fini (sinon pas de départ à sa place) : sa réponse reste lisible par son identifiant, sinon « no such job » à la page qui ne l'a pas encore prise
            if side:
                self.side = job
            else:
                self.cur = job
            self._save()
        job.thread = threading.Thread(target=self._run, args=(job, fn, a), daemon=True)
        job.thread.start()
        return {'ok': True, 'job': job.id}

    def _yield_auto(self, key=None):
        """SOG-0525 (3) : le travail courant a été lancé par le lanceur lui-même (le synoptique monde, jusqu'à deux minutes) : un geste de la page ne reçoit JAMAIS « occupé » à cause de lui. Il est arrêté (ses échéances déjà lues sont gardées et reprises, SOG-0429) et la place revient ; au plus huit secondes d'attente, au-delà le refus habituel. Les lectures pures (PARALLEL) ne passent pas par ici : elles partent à côté sans l'arrêter."""
        with self.lock:
            cur = regen_pair.blocker(self, key)      # celui de la place, ou (la paire du clic) le travail du même verbe sur la place d'à côté ; None quand la demande part à côté
        if cur is None or not getattr(cur, 'auto', False) or cur.data['state'] != 'running':
            return
        if key in SIDE and (cur.data.get('set'), cur.data.get('verb')) in BACKGROUND:
            return      # SOG-0841 : un calcul de route court à côté d'une lecture du sol (SOG-0206) : il ne la fait pas céder
        with cur._sl:      # la demande de cession et l'entrée du bouclier se croisent ici : l'une ou l'autre gagne
            cur.yielded = True
            cur.data['cut_by'] = cur.data.get('cut_by') or 'yield'
            cur._cancel.set()
        cur.cancel_at = cur.cancel_at or time.time()
        t0 = time.time()
        end = t0 + self.yield_wait_s
        while cur.data['state'] == 'running':
            if cur.shielded:      # le travail écrit : on attend la fin de ses écritures, plus longtemps, jamais sans borne
                end = max(end, t0 + self.shield_wait_s)
            if time.time() >= end:
                break
            time.sleep(0.05)

    def _run(self, job, fn, a):
        job.ran, exc = True, None
        try:
            try:
                try:
                    res = fn(job, a, self.ctx)
                except Cancelled:      # SOG-0841 : cédé avant la première écriture
                    res = {'ok': False, 'reason': 'cancelled'}
                if job.released:       # libéré (Jobs.release_job) pendant qu'il tournait : ce qu'il rend maintenant est perdu
                    return
                gave_way = job.yielded and job.resumable
                if gave_way and not (isinstance(res, dict) and res.get('ok') is True):
                    # cédé à un geste : ni un échec, ni un arrêt du pilote, ni une entrée du journal ; la demande est remise en file (_queue_yielded)
                    job.data['state'], job.data['yielded'] = 'cancelled', True
                    job.data['result'] = {'ok': False, 'reason': 'yielded'}
                else:      # un travail qui a fini ses écritures finit « done », même si la place lui était demandée
                    ended = 'done' if gave_way else 'cancelled' if job.cancelled() else 'done'
                    job.data['result'] = scrub(res, (self.ctx or {}).get('data') or '')      # le résultat D'ABORD, l'état ensuite : le nettoyage prend un instant (8 Mo), et une page qui interroge entre les deux lisait « done » sans résultat (K2529, K3239)
                    job.data['state'] = ended
            except Exception as e:  # le travail s'arrête, le lanceur continue : l'erreur est dite à la page, nettoyée
                if job.released:
                    return
                exc = e
                msg = clean_error(e, self.ctx)
                job.log(f'error: {msg}')
                job.data['result'] = scrub({'message': msg[:300]}, (self.ctx or {}).get('data') or '')      # le résultat D'ABORD, l'état ensuite (K3239)
                job.data['state'] = 'error'
            job.data['ended'] = int(time.time())
            job.data['cause'] = job_cause.of(job.data['state'], job.data['result'], exc)      # le mot d'un échec (liste fermée), posé ici une fois
            res = job.data['result']
            if isinstance(res, dict) and res.get('reached') is False and job.gap:
                self._give_back(job)
            if isinstance(res, dict) and res.get('reached') is False and job.net_was:
                self._give_back_net(job)
        finally:
            job.drop()  # sorties de zones non reprises : oubliées avec le travail, quoi qu'il arrive (même une BaseException)
            if job.data['state'] == 'running':  # BaseException (arrêt du fil) : jamais un travail qui « tourne » pour toujours
                job.data['state'], job.data['cause'] = 'error', 'internal'
                job.data['ended'] = job.data['ended'] or int(time.time())
        with self.lock:
            self.writes += 1      # une écriture a fini : les lectures déjà en cours ne seront plus rejointes (_start_read)
            self.activity = self.clock()
            self._save()
        if job.data.get('yielded'):
            self._queue_yielded(job)
        else:
            self._remember(job)
            self._note_reread(job)
            self._follow_up(job)
        self._kick()

    def failed_reading(self):
        """La relecture des cartes en panne que ce lancement garde (voir _note_reread), { why, reason } (des codes, jobs_view.broken), ou None : ce que la ligne « Cartes du poste » dit de la panne."""
        with self.lock:
            j = self.failed_reread
        return jobs_view.broken(j) if j is not None else None

    def _note_reread(self, job):
        """L'ergonome (20 déc. 2026) : une relecture des cartes qui tombe en panne ne revient pas seule avant le prochain lancement, mais sa ligne ne disparaît pas (un abandon muet est refusé) : elle reste dans la liste des travaux
        (listing, `failed`) avec sa cause et le résultat qu'elle a rendu, jusqu'à ce qu'une relecture des cartes réussisse (le geste « Lire les cartes » ou la reprise du prochain lancement). Une panne : un travail `auto` fini en erreur ou
        sans `ok: True` ; un arrêt du pilote n'en est pas une, une cession non plus (elle ne passe jamais ici)."""
        if (job.data.get('set'), job.data.get('verb')) != CHARTS_KEY or job.data.get('state') not in ('error', 'done'):
            return
        res = job.data.get('result')
        good = isinstance(res, dict) and res.get('ok') is True
        with self.lock:
            if good:
                self.failed_reread = None
            elif getattr(job, 'auto', False):
                self.failed_reread = job

    # ------------------------------------------------------------------------------------------------------------------- SOG-0841 (lot 2) : la file de reprise
    def _settle(self, origin, **kw):
        """Sous le verrou : ce que la page qui suivait le travail `origin` lit ensuite (view) : { queued, resumedAs?, gaveUp? }."""
        e = self.ceded.pop(origin, {})
        e.update(kw)
        self.ceded[origin] = e
        while len(self.ceded) > CEDED_KEPT:
            self.ceded.popitem(last=False)

    def _absorb(self, key, a, new_id):
        """Sous le verrou : un travail de la même demande part (la page a redemandé, ou le pilote a relancé) : l'entrée de la file, s'il y en a une, est remplie par lui ; qui la suivait suit le nouveau travail."""
        for e in [e for e in self.queue if e['key'] == key and e['args'] == a]:
            self.queue.remove(e)
            self._settle(e['origin'], queued=False, resumedAs=new_id)

    def _queue_yielded(self, job):
        """Un travail cédé à un geste est remis en file (bornes : RESUME_MAX entrées, RESUME_TRIES cessions, RESUME_TTL_S) ; au-delà, abandon dit (`gaveUp`) : la page reçoit « occupé », jamais un échec."""
        key, a, now = (job.data['set'], job.data['verb']), job.data['args'], self.clock()
        left = {'n': charts_left(self.ctx)} if job.data.get('why') == 'downloaded' else {}      # SOG-0941 (2) : « Lire {n} cartes » : ce qui reste après ce qui vient d'être lu (des noms et des tailles, hors du verrou)
        with self.lock:
            tries, born = job.tries + 1, job.first if job.first is not None else now
            for e in [e for e in self.queue if e['key'] == key and e['args'] == a]:      # une entrée par (verbe, arguments) : rafraîchie, jamais doublée
                self.queue.remove(e)
                tries, born = max(tries, e['tries']), min(born, e['born'])
                self._settle(e['origin'], queued=False, resumedAs=job.id)
            max_tries, ttl = RESUME_BOUNDS.get(key, (RESUME_TRIES, RESUME_TTL_S))
            again = False
            if tries > max_tries or now - born >= ttl:
                self._settle(job.id, queued=False, gaveUp=True)
                self._save()
                again = key == CHARTS_KEY and job.data.get('why') == 'readers-changed'      # sa cause dure : elle revient (_requeue_stale)
            else:
                self.queue.append({'key': key, 'args': a, 'author': job.author, 'tries': tries, 'born': born, 'origin': job.id, 'why': job.data.get('why', ''), 'screen': job.data.get('screen', ''),
                                   'last': {k: job.data[k] for k in ('done', 'total', 'step', 'step_code', 'unit', 'rank', 'ranks', 'failed') if k in job.data}, **left})      # SOG-0929 : où le travail en était, pour la liste des travaux (la pastille dit « n sur m · en pause » d'UNE seule lecture)
                self._settle(job.id, queued=True)
                while len(self.queue) > RESUME_MAX:
                    self._settle(self.queue.pop(0)['origin'], queued=False, gaveUp=True)
                self._save()      # SOG-0929 : l'entrée d'une lecture de fond est gardée d'un lancement à l'autre
        if again:
            self._requeue_stale()

    def _follow_up(self, job):
        """SOG-0929 : un travail qui finit DONE avec `chartsNext: true` dans son résultat met en file le travail de fond de FOLLOW_UP (la lecture des cartes après les procédures) : une entrée par (verbe, arguments), sans argument,
        auteur du travail qui la met en file ; jamais sur un arrêt, un échec ni une cession, et jamais d'après autre chose que ce booléen du résultat. Elle part seule (resume_tick), cède aux gestes, est reprise."""
        key = (job.data.get('set'), job.data.get('verb'))
        try:
            importlib.import_module('regen.vfr').after_job(self, job)      # SOG-0953 : l'arrivée d'une VAC met en file la construction des points VFR de son terrain (tools/regen/vfr.py)
        except Exception:  # noqa: BLE001  (une commodité de fond : « Construire » reste)
            pass
        nxt, res = FOLLOW_UP.get(key), job.data.get('result')
        if nxt is None or job.data.get('state') != 'done' or not isinstance(res, dict) or res.get('chartsNext') is not True or nxt not in self.registry or not auto_allowed(nxt, {}):
            return
        n = charts_left(self.ctx) if key in DOWNLOADS else 0      # SOG-0941 (2), les mots de l'ergonome (17 déc. 2026) : « Lire {n} cartes » compte tout ce qui sera lu
        if key in DOWNLOADS and not n:
            return
        with self.lock:
            if any(j and j.data['state'] == 'running' and (j.data.get('set'), j.data.get('verb')) == nxt for j in (self.cur, self.side)):
                return      # la même demande court déjà : rien de plus
            waiting = next((e for e in self.queue if e['key'] == nxt and e['args'] == {}), None)
            if waiting is not None:      # elle attend déjà (le plus souvent : la lecture de fond qui vient de céder à ce téléchargement) : elle dit sa nouvelle cause, jamais deux entrées
                if key in DOWNLOADS and waiting.get('why') != 'readers-changed':
                    waiting['why'], waiting['n'] = 'downloaded', n
                    self._save()      # la cause nouvelle est gardée aussi
                return
            # `origin` vide : la page qui suivait la construction la voit FINIE (jamais « cédée » ni « reprise comme tel travail »), la lecture est un autre travail
            self.queue.append({'key': nxt, 'args': {}, 'author': job.author, 'tries': 0, 'born': self.clock(), 'origin': '',
                               **({'why': 'downloaded', 'n': n} if key in DOWNLOADS else {'why': 'keep-fresh'}), 'screen': ''})
            self._save()

    def resume_tick(self):
        """Une passe de la reprise : rend l'identifiant du travail repris, ou None. Les entrées expirées partent (gaveUp). Rien ne part tant que la place est prise, qu'une suspension est posée, ou que le silence exigé (resume_quiet, par verbe) depuis le dernier
        départ ou la dernière fin n'est pas passé ; ground/fetch attend de plus OVERPASS_GAP_S depuis la dernière requête. La demande repart par start() : contrôle des arguments, garde de l'usage personnel, voies ; une entrée dont le contrôle échoue est jetée SANS être lancée."""
        now = self.clock()
        with self.lock:
            expired = [e for e in self.queue if now - e['born'] >= RESUME_BOUNDS.get(e['key'], (RESUME_TRIES, RESUME_TTL_S))[1]]
            for e in expired:
                self.queue.remove(e)
                self._settle(e['origin'], queued=False, gaveUp=True)
                self._save()
            again = any(e['key'] == CHARTS_KEY and e.get('why') == 'readers-changed' for e in expired)
        if again:      # la lecture des lecteurs changés a atteint sa borne : elle revient (_requeue_stale) et part dès ce passage si le silence est passé
            self._requeue_stale()
        with self.lock:
            if not self.queue or self.held or any(j and j.data['state'] == 'running' for j in (self.cur, self.side)):
                return None
            e = next((c for c in self.queue if now - self.activity >= self.resume_quiet.get(c['key'], 3.0)
                      and (c['key'] != ('ground', 'fetch') or now - self.net_last.get(c['key'], -1e9) >= OVERPASS_GAP_S)), None)
            if e is None:
                return None
            self.queue.remove(e)
        r = self.start(e['key'][0], e['key'][1], e['args'], author=e['author'], auto=True, page_auto=True, _resume=e, why=e.get('why', ''), screen=e.get('screen', ''))
        with self.lock:
            if r.get('ok'):
                return r['job']
            if r.get('status') in (409, 429) and r.get('reason') not in regen_auto.CLOSED:      # la place est reprise ou la suspension posée entre-temps : l'entrée reste, en tête (un refus d'office n'est pas passager : jetée, ci-dessous)
                self.queue.insert(0, e)
            else:      # le contrôle des arguments échoue (400) : jetée sans être lancée
                self._settle(e['origin'], queued=False, gaveUp=True)
        return None

    def _kick(self):
        """Un seul fil de reprise, vivant tant que la file n'est pas vide (il se retire sous le verrou, une entrée qui arrive ensuite en relance un)."""
        with self.lock:
            if not self.auto_resume or not self.queue or (self._resumer and self._resumer.is_alive()):
                return
            self._resumer = threading.Thread(target=self._resume_loop, name='launcher-resume', daemon=True)
            self._resumer.start()

    def _resume_loop(self):
        while True:
            time.sleep(0.5)
            try:
                self.resume_tick()
            except Exception:      # la reprise ne fait jamais tomber le lanceur
                pass
            kept = helper_purge()      # une réponse gardée pour une demande qui a renoncé est libérée au bout de HELPER_KEEP_S, pas au prochain appel du verbe
            with self.lock:
                if not self.queue and not kept:
                    self._resumer = None
                    return

    LAST_VERBS = {('base', 'pickup'), ('base', 'fetch'), ('base', 'build'), ('base', 'update'), ('base', 'ead-update'), ('weather', 'world')}
    LAST_LIST, LAST_TEXT, LAST_DEPTH = 50, 300, 6
    LAST_MAX = 80     # SOG-0525 : au plus quatre-vingts verbes dans le journal ; au-delà, les plus anciens des verbes sans fil à raconter s'en vont

    def _trim(self, v, depth=0):
        """Un résultat borné pour le journal persistant : listes à LAST_LIST éléments, textes nettoyés (secrets, chemins) et courts, clés privées (_…) retirées, profondeur bornée."""
        if depth > self.LAST_DEPTH:
            return None
        if isinstance(v, dict):
            return {str(k)[:60]: self._trim(x, depth + 1) for k, x in list(v.items())[:200] if not str(k).startswith('_')}
        if isinstance(v, (list, tuple)):
            return [self._trim(x, depth + 1) for x in v[:self.LAST_LIST]] + ([{'more': len(v) - self.LAST_LIST}] if len(v) > self.LAST_LIST else [])
        if isinstance(v, str):
            t = clean_error(v, self.ctx)
            data = str(self.ctx.get('data') or '')
            if data:
                t = t.replace(data, 'data').replace(data.replace('/', chr(92)), 'data')
            return t[:self.LAST_TEXT]
        return v if isinstance(v, (int, float, bool)) or v is None else str(v)[:60]

    def _remember(self, job):
        with self.journal_lock:
            self._remember_locked(job)

    def _remember_locked(self, job):
        """SOG-0265 / journal persistant : le DERNIER résultat de pickup, fetch, build, update et ead-update (SOG-0824) (et du synoptique monde), gardé dans data/local/last_results.json (jamais commité), pour que l'écran dise le fil de la dernière opération
        même après une autre opération ou un redémarrage. SOG-0525 : et de CHAQUE travail qui n'est pas une pure lecture, par verbe, en court ({ state, ended, ok, reason, message }) : la cause d'un échec ne se perd plus dès qu'un autre travail passe.
        Une action « status » (une lecture) ne remplace jamais le résultat d'une construction. Ne lève jamais : un journal qui ne s'écrit pas ne gêne pas le travail."""
        try:
            key = (job.data.get('set'), job.data.get('verb'))
            data = self.ctx.get('data')
            args = job.data.get('args')
            if not data or job.released or key in NOTES or (key not in self.LAST_VERBS and key in READ_ONLY) or (isinstance(args, dict) and args.get('action') == 'status'):
                return
            folder = os.path.join(str(data), 'local')
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, 'last_results.json')
            try:
                with open(path, encoding='utf-8') as f:
                    doc = json.load(f)
                if not isinstance(doc, dict):
                    doc = {}
            except (OSError, ValueError):
                doc = {}
            res = job.data.get('result')
            rec = {'job': job.id, 'state': job.data.get('state'), 'ended': job.data.get('ended'), 'cause': job_cause.known(job.data.get('cause')),
                   'ok': res.get('ok') if isinstance(res, dict) and isinstance(res.get('ok'), bool) else None,
                   'reason': self._trim(res.get('reason')) if isinstance(res, dict) and isinstance(res.get('reason'), str) else None,
                   'message': self._trim(res.get('message')) if isinstance(res, dict) and isinstance(res.get('message'), str) else None}
            if isinstance(res, dict):      # ALPHA 7 : le code HTTP (un nombre) et l'hôte (une constante de la suite, jamais un mot reçu) d'un échec de lecture, que l'écran dit à la place de la phrase de l'outil
                if isinstance(res.get('http'), int) and not isinstance(res.get('http'), bool) and 100 <= res['http'] <= 599:
                    rec['http'] = res['http']
                if isinstance(res.get('host'), str) and re.fullmatch(r'[a-z0-9.-]{1,80}', res['host']):
                    rec['host'] = res['host']
            if key in self.LAST_VERBS:
                rec.update({'args': self._trim(job.data.get('args')), 'result': self._trim(res)})
            doc[f'{key[0]}/{key[1]}'] = rec
            if len(doc) > self.LAST_MAX:
                old = sorted((k for k in doc if tuple(str(k).split('/', 1)) not in self.LAST_VERBS), key=lambda k: (doc[k].get('ended') or 0) if isinstance(doc[k], dict) else 0)
                for k in old[:len(doc) - self.LAST_MAX]:
                    del doc[k]
            tmp = path + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(doc, f, ensure_ascii=False, indent=1)
            os.replace(tmp, path)
        except Exception:
            pass

    def _give_back(self, job):
        """Le délai minimal (MIN_GAP) ne compte que les travaux qui ont atteint le réseau : un verbe qui a échoué avant de l'avoir fait rend { reached: False }, et le départ qu'il avait posé est retiré (SOG-0138 : « prochain essai dans 578 s » après un échec immédiat). Jamais un départ plus récent."""
        key, prev, at = job.gap
        with self.lock:
            if self.last.get(key) == at:
                if prev is None:
                    self.last.pop(key, None)
                else:
                    self.last[key] = prev
                self._save()

    def _give_back_net(self, job):
        """Le pas d'Overpass (OVERPASS_GAP_S) ne compte que les demandes parties : un ground/fetch qui n'a rien envoyé (rien touché, ou tenu sans demande) rend le départ qu'il avait posé."""
        prev, at = job.net_was
        with self.lock:
            if self.net_last.get(('ground', 'fetch')) == at:
                if prev is None:
                    self.net_last.pop(('ground', 'fetch'), None)
                else:
                    self.net_last[('ground', 'fetch')] = prev

    def gap_started(self, key):
        """SOG-0666 : l'heure (time.time) du dernier départ de ce verbe compté pour l'attente minimale (MIN_GAP), ou None : la page dit l'heure d'une nouvelle demande SANS tenter un départ que le lanceur refuserait (« too-soon »)."""
        t = self.last.get(tuple(key))
        return t if isinstance(t, (int, float)) and not isinstance(t, bool) else None

    def hold(self, why):
        """Suspend les départs (start refusé avec reason why) si aucun travail ne tourne ; False sinon. view, cancel, claim et
        put répondent pendant la suspension : le verrou n'est tenu que le temps de poser le drapeau. « Mettre à jour » est un geste du pilote : un travail du lanceur lui-même (la lecture de fond) lui cède d'abord (_yield_auto), un autre
        travail le refuse comme avant."""
        self._yield_auto()
        with self.lock:
            if self.held or self.cur and self.cur.data['state'] == 'running' or self.side and self.side.data['state'] == 'running':
                return False
            self.held = str(why or 'held')
            return True

    def release(self):
        """Les départs reprennent."""
        with self.lock:
            self.held = ''

    @staticmethod
    def _auto(j):
        """`auto: True` pour la page qui suit ce travail, seulement s'il a été lancé sans geste (l'attribut vivant du travail) ; absent sinon, jamais `false`. Posé à la RÉPONSE, jamais dans `job.data` ni dans
        `Job.view()` : `_save` écrit la vue du travail dans tools/.regen_last.json que `_load` relit comme un fichier hostile, le drapeau ne doit pas y entrer pour en ressortir comme une affirmation."""
        return {'auto': True} if getattr(j, 'auto', False) is True else {}

    def view(self, id_=None):
        """Le travail id_ ({ ok: False, status: 410 } s'il n'est plus là) ; sans id_, le courant ou le dernier."""
        with self.lock:
            j, s = self.cur, self.side
        if j and id_ and j.id == id_:
            j.polled = time.time()      # SOG-0432 : la page suit encore ce travail (une lecture ne tient plus la place seule depuis K2157 : ce chemin ne sert plus qu'à un travail d'un autre genre)
        v = j.view() if j else self.kept  # sans travail dans ce lancement : celui du précédent (« interrupted » s'il courait)
        if j and v and v.get('state') == 'running':
            v = {**v, **self.vitals(j)}      # SOG-0245 : le travail en cours dit s'il est vivant (seen, silent, alive, cancelling)
        if j and v and v.get('id') == j.id:
            v = {**v, **self._auto(j)}
        if id_:
            with self.lock:
                r = self.reads.get(id_)
            if r is not None:      # SOG-0384 : une lecture parallèle
                r.polled = time.time()      # SOG-0432 : la page la suit encore
                with self.lock:
                    c = self.ceded.get(id_)      # un travail cédé dont la place est reprise : sa vue ET où en est sa demande
                return {**r.view(), **(self.vitals(r) if r.data['state'] == 'running' else {}), **(c or {}), **self._auto(r)}
            if s and s.id == id_ and not (v and v.get('id') == id_):
                return {**s.view(), **(self.vitals(s) if s.data['state'] == 'running' else {}), **self._auto(s)}
            with self.lock:
                c = self.ceded.get(id_)
            if c is not None:      # SOG-0841 (lot 2) : un travail cédé à un geste : la page qui le suivait lit où en est sa demande (en file, reprise comme tel travail, abandonnée), même quand d'autres travaux ont pris la place
                return {**(v if v and v.get('id') == id_ else {'id': id_, 'state': 'cancelled', 'yielded': True, 'cut_by': 'yield', 'result': {'ok': False, 'reason': 'yielded'}}), **c}
            return v if v and v.get('id') == id_ else {'ok': False, 'status': 410, 'message': 'no such job'}
        return {'job': v}

    def cancel(self, id_, by='pilot', author='', leaving=False):
        with self.lock:
            queued = next((e for e in self.queue if e['origin'] == id_), None)
            if queued is not None:      # SOG-0841 : le pilote (ou la page qui part) retire sa demande cédée de la file ; seulement l'entrée dont CET identifiant est l'origine, jamais un autre travail
                self.queue.remove(queued)
                self._settle(id_, queued=False, gaveUp=True)
                return {'ok': True, 'job': id_, 'dropped': True}
            j = self.cur
            if self.side and self.side.id == id_:
                j = self.side
            if id_ in self.reads:
                j = self.reads[id_]
        if not j or j.id != id_:
            return {'ok': False, 'status': 410, 'message': 'no such job'}
        with self.lock:
            if leaving and j.id in self.reads and j.joined > 0 and j.data['state'] == 'running':      # une PAGE qui s'en va (`leaving`) alors que d'autres suivent la même lecture (_start_read) : elle retire sa part, la dernière coupe ; un arrêt demandé (la liste des travaux, « Tout annuler », le lanceur) coupe tout de suite, pour tout le monde
                j.joined -= 1
                return {'ok': True, 'job': j.id, 'joined': j.joined, 'kept': True}
        if j.data['state'] == 'running' and not j.data.get('cut_by'):
            j.data.update(cut_by=by, cut_author=author)      # SOG-0916 : qui a coupé (la page qui suit son travail le lit)
        j._cancel.set()
        j.cancel_at = j.cancel_at or time.time()
        return {'ok': True, 'job': j.id}

    def vitals(self, j, now=None):
        """Les signes de vie d'un travail : { seen (dernier signe, s), silent (secondes depuis), alive : 'alive' | 'quiet' | 'stuck' | 'gone' (le fil n'est plus là), cancelling (l'arrêt est demandé) } (SOG-0245)."""
        now = now or time.time()
        age = max(0.0, now - j.seen)
        silent = int(age)
        gone = j.thread is not None and j.ran and not j.thread.is_alive() and j.data['state'] == 'running'      # le fil a tourné et n'est plus là ; un fil pas encore parti (créé hors du verrou, après que le travail est visible) n'est pas « parti » : la rafale de six lectures d'une fiche en libérait une à 0 s
        alive = 'gone' if gone else 'stuck' if age >= self.stale_s else 'quiet' if age >= self.quiet_s else 'alive'
        return {'seen': int(j.seen), 'silent': silent, 'alive': alive, 'cancelling': j.cancel_at is not None and not j.released}

    def _summary(self, j):
        """Ce que dit un refus « occupé » du travail qui tient la place : son identité, ses arguments utiles (zones, terrain), son départ, son étape et son avancement, ses signes de vie."""
        args = j.data.get('args') if isinstance(j.data.get('args'), dict) else {}
        keep = {k: (v[:12] if isinstance(v, list) else v) for k, v in args.items() if k in ('zones', 'icao', 'action') and isinstance(v, (list, str, bool))}
        d = j.data
        return {'id': j.id, 'set': d['set'], 'verb': d['verb'], 'args': keep, 'started': d['started'], 'age': max(0, int(time.time() - d['started'])), 'step': d['step'], 'step_code': d.get('step_code', ''), 'done': d['done'], 'total': d['total'], 'unit': d['unit'],
                **({'phase': d['phase']} if d.get('phase') == 'charts' else {}), **({'rank': d['rank'], 'ranks': d['ranks']} if 'rank' in d else {}), **({'background': True} if d.get('background') else {}), **({'failed': d['failed']} if 'failed' in d else {}), **self.vitals(j)}

    def running(self, give_way=False):
        """Le travail qui tient la place (voir _summary), ou None. `give_way` : le geste qui demande (le dépôt d'un fichier par la page Données) passe avant un travail du lanceur lui-même, comme tout geste (_yield_auto) : la lecture de fond
        cède et reprend seule ; un travail qui n'a pas fini de céder dans le délai garde la place, et le refus « occupé » reste, dit."""
        if give_way:
            self._yield_auto()
        with self.lock:
            j = self.cur if self.cur and self.cur.data['state'] == 'running' else regen_pair.holder(self)      # le travail de la paire qui reste à côté tient aussi la place
            return self._summary(j) if j else None

    def release_job(self, id_, author=''):
        """Libère la place d'un travail qui ne répond plus (SOG-0245) : seulement s'il est « stuck » ou si son fil n'est plus là ; le lanceur arrête les processus que le travail a déclarés (Job.track), le travail se termine
        « cancelled » avec la raison `released`, et ce que son fil abandonné écrira plus tard est perdu. Un travail qui a donné signe de vie : 409 `alive` (l'annuler d'abord : cancel)."""
        with self.lock:
            j = self.cur
            if self.side and self.side.id == id_:
                j = self.side
            if id_ in self.reads:      # SOG-0432 : une lecture parallèle qui ne répond plus se libère comme un travail (le lanceur le fait de lui-même au prochain départ)
                j = self.reads[id_]
            if not j or j.id != id_:
                return {'ok': False, 'status': 410, 'message': 'no such job'}
            if j.data['state'] != 'running':
                return {'ok': False, 'status': 409, 'reason': 'not-running', 'message': 'the job is not running'}
            v = self.vitals(j)
            if v['alive'] not in ('stuck', 'gone'):
                return {'ok': False, 'status': 409, 'reason': 'alive', 'message': 'the job gave a sign of life: cancel it first', 'silent': v['silent']}
            procs = self._mark_released(j, v['silent'], author=author)
            self._save()
        self._kill(procs)
        return {'ok': True, 'job': j.id, 'released': True}

    def _mark_released(self, j, silent, why=None, author=''):
        """Sous le verrou : le travail est libéré (état « cancelled », raison `released`) ; ce que son fil abandonné écrira plus tard est perdu. Rend les processus qu'il a déclarés, à arrêter HORS du verrou (_kill)."""
        j.released = True
        if not j.data.get('cut_by'):      # SOG-0916 : `why` dit que c'est le garde du lanceur (silence, arrêt non obéi) ; sans lui c'est le geste « Libérer » d'une page
            j.data.update(cut_by='guard' if why else 'release', cut_why=why or '', cut_silent=int(silent), cut_author='' if why else author)
        j._cancel.set()
        procs = list(j.procs)
        j.data['state'] = 'cancelled'
        j.data['result'] = {'ok': False, 'reason': 'released', 'silent': silent, **({'why': why} if why else {})}
        j.data['ended'] = int(time.time())
        return procs

    @staticmethod
    def _kill(procs):
        for p in procs:        # hors verrou : un processus de plus que le travail a lancé et que le lanceur arrête
            try:
                if p.poll() is None:
                    p.kill()
            except (OSError, ValueError, AttributeError):
                pass

    def _sweep(self, now=None):
        """SOG-0432, sous le verrou : une LECTURE (un verbe de PARALLEL : elle ne tient jamais la place, K2157) ne garde pas sa place indéfiniment. Sans signe de vie (« stuck », « gone ») ou, un arrêt demandé, sans obéir depuis
        read_grace_s : libérée, de la même manière que release_job. Que la page n'interroge plus depuis read_orphan_s (elle est partie) : arrêt demandé (cancel), journal compris. Un travail qui écrit n'est jamais touché ici
        (release_job, à la demande de la page). Rend les processus à arrêter hors du verrou."""
        now = now or time.time()
        procs = []
        for j in list(self.reads.values()) + ([self.cur] if self.cur and (self.cur.data.get('set'), self.cur.data.get('verb')) in PARALLEL else []):
            if j.data['state'] != 'running' or j.released:
                continue
            v = self.vitals(j, now)
            if v['alive'] in ('stuck', 'gone'):
                procs += self._mark_released(j, v['silent'], 'silent')
            elif j.cancel_at is not None and now - j.cancel_at >= self.read_grace_s:
                procs += self._mark_released(j, v['silent'], 'cancel-ignored')
            elif j.cancel_at is None and now - j.polled >= self.read_orphan_s:
                j.log('cancelled: the page no longer asks')
                j.data.update(cut_by='guard', cut_why='orphan', cut_silent=int(v['silent'])) if not j.data.get('cut_by') else None
                j._cancel.set()
                j.cancel_at = now
        return procs

    def claim(self, id_):
        """Le jeton du travail en cours et ce que son verbe a offert, remis UNE fois : 409 si ce n'est pas le travail qui
        tourne, si son verbe n'a rien offert (job.offer) ou si le jeton a déjà été réclamé."""
        with self.lock:
            j = self.cur
            if not j or j.id != str(id_ or '') or j.data['state'] != 'running':
                return {'ok': False, 'status': 409, 'message': 'not the running job'}
            if j._offer is None or j._claimed:
                return {'ok': False, 'status': 409, 'message': 'nothing to claim (not offered, or already claimed)'}
            j._claimed = True
            return {**j._offer, 'ok': True, 'job': j.id, 'token': j.token}

    def input_file(self, id_, token, source, cycle, name):
        """Un fichier d'entrée DÉPLACÉ que le travail en cours a offert (data/local/sources/<source>/<cycle>/<nom>, que le lanceur ne sert pas comme fichier de data/ : SOG-0144, décision de la session ergonomie) : lu par la page sans fenêtre du travail
        sur présentation du JETON de sa réclamation. 409 (pas le travail qui tourne), 403 (jeton faux), 400 (ce n'est pas l'un des fichiers que le travail a offerts, nom hors de la règle, chemin qui sort du dossier), 404 (absent) ; sinon
        { ok, path, size } : la route sert le fichier en flux. Rien d'autre de data/local/ n'est jamais lisible par là : la liste des fichiers est celle de l'offre du travail, jamais un nom de la page."""
        with self.lock:
            j = self.cur
        if not j or j.id != str(id_ or '') or j.data['state'] != 'running':
            return {'ok': False, 'status': 409, 'message': 'not the running job'}
        if not isinstance(token, str) or not token or not hmac.compare_digest(token.encode(), j.token.encode()):
            return {'ok': False, 'status': 403, 'message': 'wrong token'}
        offered = ((j._offer or {}).get('sources') if isinstance(j._offer, dict) else None) or []
        if not any(isinstance(s, dict) and (s.get('source'), s.get('cycle'), s.get('name')) == (source, cycle, name) for s in offered) or not all(isinstance(x, str) for x in (source, cycle, name)):
            return {'ok': False, 'status': 400, 'message': 'not an input of the job'}
        data = (self.ctx or {}).get('data')
        if not data or not SOURCE_PART.fullmatch(source) or not SOURCE_PART.fullmatch(cycle) or not SOURCE_PART.fullmatch(name):
            return {'ok': False, 'status': 400, 'message': 'refused name'}
        root = os.path.realpath(os.path.join(data, 'local', 'sources'))
        path = os.path.join(root, source, cycle, name)
        real = os.path.realpath(path)
        if not inside(real, root) or os.path.islink(path) or not os.path.isfile(real):
            return {'ok': False, 'status': 404, 'message': 'no such file'}
        return {'ok': True, 'path': real, 'size': os.path.getsize(real)}

    def put(self, id_, token, zone, files):
        """Sortie d'une zone rendue par la page sans fenêtre du travail en cours : 409 (pas celui qui tourne), 403 (jeton
        faux), 400 (zone hors des arguments du travail, nom de fichier refusé), 413 (plus de PUT_MAX octets) ; rien n'est
        écrit ici, le verbe la reçoit par job.take(zone) et l'écrit lui-même."""
        with self.lock:
            j = self.cur
        if not j or j.id != str(id_ or '') or j.data['state'] != 'running':
            return {'ok': False, 'status': 409, 'message': 'not the running job'}
        if not isinstance(token, str) or not hmac.compare_digest(token.encode(), j.token.encode()):
            return {'ok': False, 'status': 403, 'message': 'wrong token'}
        args = j.data.get('args') or {}
        zones = [args.get('zone')] + list(args.get('zones') or []) if isinstance(args, dict) else []
        if not isinstance(zone, str) or not PUT_ZONE.fullmatch(zone) or zone not in zones:
            return {'ok': False, 'status': 400, 'message': 'zone not in the job'}
        if not isinstance(files, dict) or not files or not all(isinstance(k, str) and PUT_NAME.fullmatch(k) and isinstance(v, str)
                                                                for k, v in files.items()):
            return {'ok': False, 'status': 400, 'message': 'refused file name'}
        if sum(len(v.encode('utf-8')) for v in files.values()) > PUT_MAX:
            return {'ok': False, 'status': 413, 'message': 'too large'}
        if not j.put(zone, dict(files)):
            return {'ok': False, 'status': 409, 'message': 'zone already delivered'}
        return {'ok': True, 'job': j.id, 'zone': zone, 'files': len(files)}


def _scan(job, args, ctx):
    """Verbe state/scan : le relevé de state() comme travail (gros caches), avec son avancement."""
    return state(ctx['data'], ctx['secrets'], ctx.get('git_cmd'), ctx.get('git_env', dict),
                 step=lambda t, d, n: job.step(t, d, n, 'parts'), cancelled=job.cancelled)


def _ead_credentials(secrets):
    """(identifiant, mot de passe) d'EAD Basic : <secrets>/ead.json { user, password }, sinon les variables EAD_USER et
    EAD_PASSWORD ; ('', '') sans rien. Les valeurs ne sont ni journalisées ni rendues."""
    try:
        with open(os.path.join(secrets, 'ead.json'), encoding='utf-8') as f:
            j = json.load(f)
        if isinstance(j, dict):
            user, password = str(j.get('user') or '').strip(), str(j.get('password') or '')
            if user and password:
                return user, password
    except (OSError, ValueError):
        pass
    return os.environ.get('EAD_USER', '').strip(), os.environ.get('EAD_PASSWORD', '')


def ead_configured(secrets):
    """SOG-0772 : l'accès EAD est-il déclaré ? UN BOOLÉEN, rien d'autre (jamais l'identifiant, jamais le mot de passe) : il passe par `_ead_credentials`, la seule fonction qui lit le secret. Sans dossier de secrets : faux."""
    if not secrets:
        return False
    user, password = _ead_credentials(str(secrets))
    return bool(user and password)


# environnement d'un sous-processus d'un travail (script d'un jeu, git) : ce qu'il faut pour tourner et passer un proxy, jamais
# le reste du lanceur (EAD_USER, EAD_PASSWORD, jetons… : un script tiers n'a pas à les voir)
CHILD_KEEP = {k.upper() for k in ('PATH', 'PATHEXT', 'SYSTEMROOT', 'SYSTEMDRIVE', 'WINDIR', 'COMSPEC', 'TEMP', 'TMP', 'TMPDIR', 'HOME', 'USERPROFILE',
                                  'APPDATA', 'LOCALAPPDATA', 'HOMEDRIVE', 'HOMEPATH', 'LANG', 'LC_ALL', 'HTTP_PROXY', 'HTTPS_PROXY', 'NO_PROXY',
                                  # dossiers et description du système, sans secret : un navigateur sans fenêtre (base/build) en a besoin
                                  'PROGRAMFILES', 'PROGRAMFILES(X86)', 'PROGRAMW6432', 'COMMONPROGRAMFILES', 'COMMONPROGRAMFILES(X86)',
                                  'PROGRAMDATA', 'ALLUSERSPROFILE', 'PUBLIC', 'NUMBER_OF_PROCESSORS', 'PROCESSOR_ARCHITECTURE', 'OS',
                                  'USERNAME', 'USERDOMAIN', 'COMPUTERNAME', 'XDG_RUNTIME_DIR', 'DISPLAY')}


def child_env(**extra):
    """Environnement réduit d'un sous-processus de travail (CHILD_KEEP), sortie en UTF-8, plus `extra`."""
    env = {k: v for k, v in os.environ.items() if k.upper() in CHILD_KEEP}
    env['PYTHONIOENCODING'] = 'utf-8'
    env.update(extra)
    return env


def git_child_env():
    """child_env() pour git : sans question, chaque chemin un nom de fichier."""
    return child_env(GIT_TERMINAL_PROMPT='0', GCM_INTERACTIVE='never', GIT_LITERAL_PATHSPECS='1')


def inside(path, base):
    """Vrai si `path` n'est pas un lien et se résout (liens et jonctions compris) sous `base` (déjà résolu). Le dernier garde-fou avant
    un retrait, pour toutes les purges."""
    try:
        if os.path.islink(path):
            return False
        real = os.path.normcase(os.path.realpath(path))
        base = os.path.normcase(base)
        return os.path.commonpath([real, base]) == base and real != base
    except (OSError, ValueError):
        return False


def entry_size(entry):
    """La taille d'une entrée de dossier (os.scandir), lue sans rien ouvrir ni suivre de lien ; 0 si elle ne se lit pas. Une taille nulle sur un nom de classeur (`rad_…`, `fra_…`) : une écriture interrompue, pas un classeur (la règle de rad_archive.held_cycles, reprise pour les classeurs FRA par route._cycle_files)."""
    try:
        return entry.stat(follow_symlinks=False).st_size
    except OSError:
        return 0


def files_under(top, base):
    """(fichiers, refusés) sous `top` sans suivre de lien : un dossier qui est un lien ou se résout hors de `base` (une jonction de
    Windows n'est pas un lien pour os.walk) n'est pas descendu ; un fichier lien ou hors de `base` est compté parmi les refusés."""
    files, bad = [], 0
    for d, subs, names in os.walk(top):
        bad += sum(1 for x in subs if not inside(os.path.join(d, x), base))
        subs[:] = [x for x in subs if inside(os.path.join(d, x), base)]
        for n in names:
            full = os.path.join(d, n)
            if inside(full, base):
                files.append(full)
            else:
                bad += 1
    return files, bad


def prune_empty(top, base):
    """Retire les dossiers vidés sous `top` (lui compris), du plus profond au plus haut, sans descendre un lien ni une jonction
    (regen_jobs.inside) ; un dossier non vide reste."""
    dirs = []
    for d, subs, _names in os.walk(top):
        dirs.append(d)
        subs[:] = [x for x in subs if inside(os.path.join(d, x), base)]
    for d in sorted(dirs, key=len, reverse=True):
        try:
            os.rmdir(d)
        except OSError:
            pass


def stale_charts(data):
    """Vrai quand la lecture des cartes de ce poste est à refaire à cause de la mise à jour : des cartes locales ont été lues avec une autre empreinte de lecteurs (le manifeste), ou le fichier des pages en lit moins que le code
    (aero_charts.reads_fewer). Faux sans dossier de données ni carte déjà lue. Ne lève jamais, n'écrit rien."""
    if not data or not os.path.isdir(data):
        return False
    try:
        import aero_chart_local as L
        import aero_charts as A
        man = L.read_manifest(data)
        return bool(man['files']) and (man['tool'] != L.tool_print() or A.reads_fewer(data))
    except Exception:  # noqa: BLE001  (un fichier illisible n'empêche jamais le lanceur de démarrer)
        return False


def _charts_day(ctx):
    t = ctx.get('today')
    return t.strftime('%Y-%m-%d') if hasattr(t, 'strftime') else time.strftime('%Y-%m-%d', time.gmtime())


def chart_names(ctx):
    """SOG-0941 (2) : les cartes de ce poste que la lecture listerait (noms seuls, aucun PDF ouvert), ou None si elles ne se disent pas. Ne lève jamais."""
    try:
        import aero_chart_local as L
        import aero_charts as A
        return frozenset(rel for rel, *_ in L.listing(ctx['data'], _charts_day(ctx), A.Counts()))
    except Exception:  # noqa: BLE001  (compter les cartes n'arrête jamais un téléchargement)
        return None


def new_charts(ctx, before):
    """SOG-0941 (2) : vrai quand une carte que `before` (chart_names, pris avant le téléchargement) n'avait pas est là : la lecture a de quoi faire. Un menu, une page ou un zip CIFP n'en est pas une."""
    after = chart_names(ctx)
    return before is not None and after is not None and bool(after - before)


def charts_left(ctx):
    """SOG-0941 (2) : ce que la lecture des cartes aurait à lire maintenant (toutes les cartes du poste pas lues, ou lues par d'autres lecteurs), 0 si cela ne se dit pas. Ne lève jamais."""
    try:
        import chart_keep      # son état, pas celui de aero_chart_local : il retire les cartes que deux lectures n'ont pas prises (elles ne seront pas lues)
        got = chart_keep.state(ctx['data'], _charts_day(ctx))
        return max(0, got['onDisk'] - got['read'])
    except Exception:  # noqa: BLE001
        return 0


def merge_pending(ctx):
    """Une fusion attend dans data/ (passage de synchronisation interrompu) : aucun verbe n'y écrit avant qu'elle soit réglée (un
    commit la conclurait, ou git le refuse après coup sur des fichiers déjà écrits)."""
    data = ctx.get('data') or ''
    return bool(data) and os.path.exists(os.path.join(data, '.git', 'MERGE_HEAD'))


MAX_DOWNLOAD = 200 * 1024 * 1024  # plafond d'une réponse (comme aero_fetch : un CIFP fait quelques dizaines de Mo)


class TooLarge(Exception):
    """Réponse au-delà de MAX_DOWNLOAD, ou zip au-delà de MAX_UNZIP : arrêté."""


MAX_UNZIP = 2 * 1024 ** 3  # plafond de la taille décompressée d'un zip lu par le lanceur (CIFP, archive des données)


def zip_check(zf, max_bytes=None, depth=None):
    """Les entrées d'un zip lu par le lanceur, contrôlé avant toute lecture : la somme des tailles décompressées annoncées
    (ZipInfo.file_size) au plus max_bytes (MAX_UNZIP par défaut ; zipfile ne rend jamais plus que la taille annoncée d'une
    entrée, une taille fausse finit en erreur de CRC), sinon TooLarge ; depth : une entrée sous plus de depth dossiers, ValueError."""
    infos = zf.infolist()
    cap = MAX_UNZIP if max_bytes is None else max_bytes
    total = sum(i.file_size for i in infos)
    if total > cap:
        raise TooLarge(f'zip of {total // 1048576} MB once unpacked, over {cap // 1048576} MB')
    if depth is not None and any(i.filename.replace('\\', '/').strip('/').count('/') > depth for i in infos):
        raise ValueError(f'zip-too-deep: entries under more than {depth} folder(s)')
    return infos


_OPENER = outbound.opener(what='travail', quiet=(404, 410))  # même hôte (outbound.SameHost) ; une absence (404, 410) : le travail la dit


def download(url, timeout=120, max_bytes=None):
    """(statut, octets) d'une adresse calculée par un verbe : réponse lue par morceaux et arrêtée au plafond (TooLarge), redirection
    vers un autre hôte refusée ; une erreur HTTP rend son statut et b''."""
    cap = MAX_DOWNLOAD if max_bytes is None else max_bytes
    try:
        with _OPENER.open(urllib.request.Request(url), timeout=timeout) as r:
            size = r.headers.get('Content-Length')
            if size and size.isdigit() and int(size) > cap:
                raise TooLarge(f'response of {int(size) // 1048576} MB, over {cap // 1048576} MB')
            parts, n = [], 0
            while True:
                part = r.read(1 << 16)
                if not part:
                    return r.status, b''.join(parts)
                n += len(part)
                if n > cap:
                    raise TooLarge(f'response over {cap // 1048576} MB')
                parts.append(part)
    except urllib.error.HTTPError as e:
        return e.code, b''


REPLACE_WAITS = (0.05, 0.2, 0.5)  # secondes avant chaque nouvel essai d'un renommage refusé par Windows (SOG-0339) ; un appelant qui peut attendre plus longtemps en donne d'autres (waits=)


def replace_busy(e):
    """Le remplacement est-il refusé parce que le fichier ou le dossier est tenu un instant (antivirus, indexeur, autre lecteur : WinError 5, 32, 33) ?"""
    return isinstance(e, PermissionError) or getattr(e, 'winerror', 0) in (5, 32, 33)


def replace_retry(src, dst, waits=None, sleep=None, keep_src=False):
    """L'UN réessai des renommages du lanceur : os.replace(src, dst) (un fichier ou un dossier), répété après chaque attente de `waits` (REPLACE_WAITS par défaut) tant que Windows dit « occupé » ;
    jamais d'attente sans fin : la dernière erreur est levée telle quelle (OSError). `src` est retiré à l'échec (un fichier temporaire), sauf keep_src : l'appelant le garde (un dossier de pays qu'il remet en place)."""
    waits = REPLACE_WAITS if waits is None else waits
    sleep = sleep or time.sleep
    for i in range(len(waits) + 1):
        try:
            os.replace(src, dst)
            return
        except OSError as e:
            if not replace_busy(e) or i == len(waits):
                if not keep_src:
                    try:
                        os.remove(src)
                    except OSError:
                        pass
                raise
            sleep(waits[i])


def commit_outputs(ctx, author, paths, message):
    """Le seul commit des sorties dans data/, pour tous les verbes : `git add` puis `git commit -m … -- <chemins>` (avec chemins :
    HEAD plus ces fichiers tels qu'ils sont sur le disque, jamais l'index ni un autre chemin ; ce que l'utilisateur a mis en
    attente ailleurs reste où il est), auteur = le trigramme de la page (jamais un auteur de poste), pas de push. Chemins
    relatifs à data/, sous les sorties (OUTPUTS) seulement. Rend { commit: SHA | None, warning: texte | None } : pas de dépôt,
    pas de trigramme, chemin refusé, rien de changé ou git en échec → commit None et la raison."""
    data, git_cmd, git_env = ctx.get('data'), ctx.get('git_cmd'), ctx.get('git_env', dict)
    paths = [str(p).replace('\\', '/') for p in paths or []]
    bad = [p for p in paths if not p or p.startswith('/') or '..' in p.split('/') or re.search(r'[:*?\[\]\\]', p)
           or not any(p == o or (o.endswith('/') and p.startswith(o)) for o in OUTPUTS)]
    if bad or not paths:
        return {'commit': None, 'warning': f'refused path: {bad[0] if bad else "(none)"}'}
    if not (isinstance(author, str) and TRIGRAM.fullmatch(author)):
        return {'commit': None, 'warning': 'no trigram: nothing committed'}
    if not git_cmd or not data or not os.path.isdir(os.path.join(data, '.git')):
        return {'commit': None, 'warning': "data/ is not a git repository: nothing committed"}
    if os.path.exists(os.path.join(data, '.git', 'MERGE_HEAD')):  # un commit la conclurait, ou git le refuse
        return {'commit': None, 'warning': 'a merge is pending in data/ (interrupted synchronisation): nothing committed; '
                                           '"Synchronise" cancels it and merges again'}
    env = dict(git_env(), GIT_LITERAL_PATHSPECS='1')  # chaque chemin est un nom de fichier, jamais un motif

    def run(*args):
        return subprocess.run(git_cmd('-C', data, *args), capture_output=True, text=True, encoding='utf-8', errors='replace',
                              timeout=60, env=env)
    with _COMMIT:      # un commit à la fois : deux travaux qui finissent ensemble (la paire du clic) se heurteraient sur .git/index.lock
        return _commit(run, paths, author, message, ctx)


_COMMIT = threading.Lock()


def _commit(run, paths, author, message, ctx):
    """add, puis commit de CES chemins, puis le SHA (commit_outputs, sous son verrou)."""
    try:
        a = run('add', '--', *paths)
        if a.returncode != 0:
            return {'commit': None, 'warning': clean_error('git add: ' + (a.stderr or a.stdout).strip(), ctx)[:200]}
        if run('diff', '--cached', '--quiet', '--', *paths).returncode == 0:
            return {'commit': None, 'warning': 'nothing changed: no commit'}
        c = run('-c', f'user.name={author}', '-c', f'user.email={author.lower()}@defa.local', 'commit', '-m', str(message)[:500], '--', *paths)
        if c.returncode != 0:
            return {'commit': None, 'warning': clean_error('git commit: ' + (c.stderr or c.stdout).strip(), ctx)[:200]}
        h = run('rev-parse', 'HEAD')
        sha = h.stdout.strip()
        return {'commit': sha if h.returncode == 0 and re.fullmatch(r'[0-9a-f]{40}', sha) else None, 'warning': None}
    except (OSError, subprocess.TimeoutExpired) as e:
        return {'commit': None, 'warning': f'git: {str(e)[:200]}'}


def load_verbs(folder=None):
    """Les verbes des jeux : chaque tools/regen/<jeu>.py (dans l'ordre des noms, sauf « _… ») exporte VERBS = { (jeu, verbe):
    (fonction, contrôle) } et, s'il veut, MIN_GAP = { (jeu, verbe): secondes } ; fusionnés dans REGISTRY et MIN_GAP. Appelé
    par le lanceur à la création des travaux (pas à l'import : un jeu peut importer ce module). Un fichier en échec est
    laissé de côté, sa raison rendue ; le lanceur continue. Rend [(fichier, message)]."""
    home = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'regen')
    folder = folder or home
    errors = []
    try:
        names = sorted(n for n in os.listdir(folder) if n.endswith('.py') and not n.startswith('_'))
    except OSError:
        return errors
    for n in names:
        try:
            if os.path.normcase(os.path.abspath(folder)) == os.path.normcase(home):      # UNE copie de chaque jeu pour tout le lanceur : celle que regen_auto, base_cycle et _follow_up importent (regen.<jeu>)
                mod = importlib.import_module(f'regen.{n[:-3]}')
                if os.path.normcase(os.path.abspath(getattr(mod, '__file__', '') or '')) != os.path.normcase(os.path.join(home, n)):
                    raise ImportError(f'regen.{n[:-3]} is not tools/regen/{n}')      # un autre « regen » sur le chemin : dit, jamais un second nom
            else:      # un dossier de jeux d'essai (les cas) : chargé à part, jamais sous le nom d'un jeu du lanceur
                spec = importlib.util.spec_from_file_location(f'regen_{n[:-3]}', os.path.join(folder, n))
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
            verbs, gaps = getattr(mod, 'VERBS', {}) or {}, getattr(mod, 'MIN_GAP', {}) or {}
            for k, v in verbs.items():
                if not (isinstance(k, tuple) and len(k) == 2 and isinstance(v, tuple) and len(v) == 2 and callable(v[0]) and callable(v[1])):
                    raise ValueError(f'bad VERBS entry {k!r}')
            # un verbe déjà défini (par le socle ou un autre jeu) n'est jamais écrasé : ce fichier est refusé, et dit
            taken = [k for k in verbs if k in REGISTRY and REGISTRY[k] is not verbs[k]]      # le même verbe du même module (un second appel) n'est pas un doublon
            if taken:
                raise ValueError(f'verb already defined: {taken[0][0]}/{taken[0][1]}')
            REGISTRY.update(verbs)
            for k, v in (getattr(mod, 'EXPLAIN', None) or {}).items():
                if isinstance(k, tuple) and callable(v):
                    EXPLAIN[k] = v
            # un délai n'est jamais abaissé par un jeu (celui d'EAD Basic fait partie de ses conditions) : le plus long gagne
            for k, v in gaps.items():
                if isinstance(k, tuple) and isinstance(v, (int, float)):
                    MIN_GAP[k] = max(float(v), float(MIN_GAP.get(k, 0)))
        except Exception as e:  # un jeu en échec ne fait pas tomber le lanceur
            errors.append((n, str(e)[:200]))
    return errors


REGISTRY = {
    ('state', 'scan'): (_scan, lambda a: {} if not a else None),
}
