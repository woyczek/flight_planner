"""La base aéronautique construite sur le poste, SANS FENÊTRE (jeu « base » du lanceur ; lot D5, DECISIONS de frame/aerodb du 30 octobre 2026 ;
frame/aerodb/INTEGRATION.md « Building on the workstation ») — chargé par regen_jobs.load_verbs(). Bibliothèque standard seulement.

Verbe `base/build`, arguments `{ zones: [identifiants], personal?: [sources] }`. Les constructeurs sont ceux de la page (shared/sia_base.js,
aero_sources.js, aero_zones.js) : ils tournent dans le navigateur du poste (Edge, sinon Chrome) sans fenêtre (frame/aerodb/build/headless.html).
Rien n'est porté en Python ; ce module orchestre :
  * le navigateur est cherché par CHEMIN ABSOLU seulement (find_browser) ; introuvable → { ok: False, reason: 'no-browser' } ;
  * UNE SEULE INSTANCE construit toutes les zones demandées avec les fonctions de la page (SiaBase.buildZones : la sortie est celle de la page,
    octet pour octet) et remet chaque zone dès qu'elle est prête ; le travail commite chaque zone SEULE à mesure (commit_outputs) ;
  * l'instance : profil temporaire (supprimé ensuite, même en échec ou annulation ; les restes d'un lanceur arrêté sont purgés au chargement),
    pas de réseau hors de l'adresse du lanceur (proxy mort + « <-loopback>;adresse », WebRTC limité), délai limité, processus tué avec ses enfants ;
  * la sortie d'une zone (13 fichiers JSON) est contrôlée, écrite sous data/sia/base/<zone>/<cycle>/ par la règle de chemin du lanceur, puis VALIDÉE
    SEULE par regen_jobs.commit_outputs : une zone en échec ne publie rien et n'arrête pas les autres.

Transport (route B, 30 octobre) : UNE seule adresse, celle du LANCEUR. AVANT de lancer le navigateur, le verbe dépose ce que la page doit savoir par
job.offer({ zones, cycle, personal, inputs }) ; le navigateur reçoit l'adresse du lanceur et RIEN D'AUTRE (`…/frame/aerodb/build/headless.html#job=<id>` :
ni jeton, ni paramètre, ni fichier de départ). La page fait UN seul POST /__setup/regen/job/claim { job } (même origine) qui lui rend l'offre et le jeton
(job.token) — le claim vaut « démarré » —, puis charge ses scripts (/frame/…, /shared/…) et ses entrées (/data/sia/…) du lanceur, et remet chaque zone
par POST /__setup/regen/job/put { job, token, zone, files } (regen_jobs.Jobs.put : 409 / 403 / 400 / 413, la route n'écrit rien) ; le verbe la reçoit par
job.take(zone, timeout). L'adresse du lanceur : launcher_origin().

État lisible par la page (GET regen/job?id=) : job.data['zones'] = { zone: { state ('waiting' | 'building' | 'built' | 'failed' | 'stopped' | 'cancelled'), done?, total?
(sources lues / à lire de CETTE zone, seulement quand le constructeur en donne un compte propre), error (code), message?, commit?, warning?, files?, seconds? } },
job.data['inputs'] = { done, total } (les sources de toute la construction, une fois), step « N zones sur M », done / total en zones.
Résultat : { ok, builtWith: { sia | nats | enaire | airnav: cycle | null }, previous: [{ source, cycle, current }], siaFrom: { new: [noms], legacy: [noms] }, cycle, cycles: { <zone construite>: cycle | null }, folders: { <zone>: cycle écrit }, current, stale, blocking: [{ zone, source, cycle }],
sources: { sia | nats | enaire: { cycle, current, stale } }, builtOn, built: [zones], failed: [{ zone, error }], commits: [{ zone, commit }], zones, instances,
seconds, reason? } ; cycles : le cycle de la source datée de la zone (fr : SIA, gb : NATS, es : ENAIRE ; tools/aero_cycles.py), null pour une zone sans source
datée (jamais « dépassée », construite le builtOn) ; folders : le cycle sous lequel elle est écrite (le sien, sinon le cycle en vigueur) ; cycle : celui des
fichiers du SIA, que la page vérifie ; current : le cycle AIRAC en vigueur ; blocking : les zones construites d'une source d'un cycle passé (construites quand
même, dit) ; stale : il y en a ; reason : 'partial', 'failed', 'stopped',
'cancelled' ; stopped? : { why, zones } (SOG-0837 : ce qui a arrêté TOUTE la construction — 'page-error', 'browser-failed', 'browser-exited', 'timeout' — et les zones qu'elle n'a pas traitées : état 'stopped', ni
« failed » ni gardées « en échec » au poste, elles restent à reconstruire ; `failed` ne porte que les zones dont CETTE zone a échoué ; le texte de l'erreur de la page n'est que dans le journal du travail) ; refus du travail (ok: False) : 'no-browser', 'no-input' ; `excluded: [{ source, why: 'local-only', message }]` (SOG-0162 refusé : « ça empêche de reconstruire ») : xplane et eurocontrol dans personal sont ÉCARTÉS et dits (ils ne sont jamais construits dans la base commitée), la construction des autres sources a lieu ; avant, refus 'xplane-in-page' (le dossier d'X-Plane est une poignée gardée
par la page, ce travail reste dans la page), 'failed' (adresse du lanceur inconnue, ou lanceur sans job.offer). Codes d'une zone : 'browser-failed', 'browser-exited',
'timeout', 'page-error', 'invalid-output', 'write-failed', 'cancelled'.
Crochets des essais (ctx, jamais posés par le lanceur) : 'browser' (chemin absolu, ou liste de chemins absolus : un faux navigateur et son script), 'origin',
'zone_timeout', 'start_timeout' (secondes), 'debug'.
"""
import ctypes
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import regen_jobs  # noqa: E402  (le socle : commit_outputs, Job)
import low_priority  # noqa: E402  (la priorité BASSE des sous-processus lourds, décidée en un seul endroit : SOG-0437)
import aero_cycles  # noqa: E402  (le cycle AIRAC de chaque source datée, et d'une zone par sa source)
import publish_guard  # noqa: E402  (A1d : ce que la coche du lanceur ne couvre pas reste sur le poste)
import upload_cleanup  # noqa: E402  (les dépôts à la main devenus inutiles, retirés à la fin d'une construction réussie de leur zone : SOG-0239)

PAGE = 'frame/aerodb/build/headless.html'
INSTALL_WAITS = (0.05, 0.2, 0.5, 1.0, 2.0)      # secondes avant chaque nouvel essai d'un renommage refusé « occupé » (sous charge l'antivirus tient les fichiers qu'on vient d'écrire plus d'une seconde) : près de quatre secondes au plus, puis write-failed
# fichiers du code que la page lit (le même ensemble que la page V2 : constructeurs, lecteurs, contours des zones, villes) ; rien d'autre
ZONES_GEO = 'shared/carto/aero_zones_geo.js'

# les 13 fichiers d'une zone (frame/aerodb/SPEC.md : une sorte par fichier), son entrée du manifeste, et les grandes villes du monde
KINDS = {'airspaces': list, 'aerodromes': list, 'navaids': list, 'points': list, 'vrp': list, 'airways': list, 'obstacles': list,
         'aeroindex': dict, 'mora': list, 'magvar': list, 'obstaclemax': dict, 'cities': list, 'meta': dict}
MANIFEST = 'manifest.json'
MAJOR = 'cities_major.json'
ZONE_ID = re.compile(r'^[a-z0-9_-]{2,12}$')
CYCLE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
SAFE_NAME = re.compile(r'^[\w .()+-]{1,150}$')          # nom de fichier d'entrée admis (jamais « | », « # », « % », « : », séparateur)
INPUT_EXT = re.compile(r'\.(xml|geojson|json|txt|air)$', re.I)
SUB_DIRS = ('openaip', 'aixm5', 'geojson')               # sous-dossiers des sources dans data/sia/ (sia_base.js : SOURCE_DIRS) ; zones/<zone>/ en plus

ZONE_TIMEOUT = 900                # secondes pour toute la construction
START_TIMEOUT = 45                # secondes pour que la page dise « started » (son claim : sinon page introuvable, offre refusée…)
STALE = 3600                      # secondes : un profil sog-base-* plus vieux que cela est un reste (un travail dure 15 minutes au plus)
LINE_MAX = 4000
MIN_GAP = {}                      # pas de délai minimal entre deux départs


# ----------------------------------------------------------------------------------------------------------------------- le navigateur
def _abs_file(path):
    """Chemin absolu d'un fichier qui existe (pas un dossier, pas un lien) ; '' sinon."""
    try:
        if isinstance(path, str) and os.path.isabs(path) and os.path.isfile(path) and not os.path.islink(path):
            return os.path.normpath(path)
    except (OSError, ValueError):
        pass
    return ''


def browser_candidates(environ=None, platform=None):
    """Emplacements connus d'Edge puis de Chrome : des chemins ABSOLUS, jamais un nom nu résolu par PATH ou par le dossier courant
    (l'esprit de NoDefaultCurrentDirectoryInExePath). Windows : Program Files, Program Files (x86) et %LOCALAPPDATA% (Chrome par utilisateur),
    dont la variable doit elle-même être un chemin absolu ; macOS et Linux : les emplacements habituels."""
    env = os.environ if environ is None else environ
    plat = platform or sys.platform
    out = []
    if plat.startswith('win'):
        def under(var, *parts):
            root = env.get(var, '')
            if root and os.path.isabs(root):
                out.append(os.path.join(root, *parts))
        edge, chrome = ('Microsoft', 'Edge', 'Application', 'msedge.exe'), ('Google', 'Chrome', 'Application', 'chrome.exe')
        for var in ('ProgramFiles(x86)', 'ProgramFiles'):
            under(var, *edge)
        for var in ('ProgramFiles', 'ProgramFiles(x86)', 'LOCALAPPDATA'):
            under(var, *chrome)
    elif plat == 'darwin':
        out += ['/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']
    else:
        out += ['/usr/bin/microsoft-edge', '/usr/bin/microsoft-edge-stable', '/opt/microsoft/msedge/msedge', '/usr/bin/google-chrome',
                '/usr/bin/google-chrome-stable', '/opt/google/chrome/chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/snap/bin/chromium']
    return out


def find_browser(ctx=None):
    """Commande de base du navigateur (liste de chemins absolus) ou None. Le crochet d'essai ctx['browser'] (un chemin absolu, ou une liste :
    un interpréteur et son script) remplace la recherche, avec les mêmes contrôles ; il n'y a aucun autre repli, en particulier aucun nom
    résolu par PATH ni par le dossier courant."""
    hook = (ctx or {}).get('browser')
    if hook:
        parts = [hook] if isinstance(hook, str) else list(hook)
        checked = [_abs_file(p) for p in parts]
        return checked if parts and all(checked) else None
    for p in browser_candidates():
        if _abs_file(p):
            return [os.path.normpath(p)]
    return None


# les options : sans fenêtre, profil temporaire à usage unique, rien d'installé ni de synchronisé, et AUCUN réseau hors de l'adresse du
# travail : le proxy mort refuse tout, « <-loopback> » retire le contournement implicite des adresses locales (sinon les autres ports de
# cette machine, dont le lanceur, resteraient joignables), et seule l'adresse du travail est contournée ; les noms d'hôte ne se résolvent plus
def browser_args(profile, netloc, url):
    return ['--headless=new', f'--user-data-dir={profile}', '--no-first-run', '--no-default-browser-check', '--disable-extensions',
            '--disable-sync', '--disable-background-networking', '--disable-component-update', '--disable-default-apps',
            '--metrics-recording-only', '--mute-audio', '--disable-gpu', '--disable-breakpad', '--disable-crash-reporter', '--no-pings',
            '--proxy-server=127.0.0.1:9', f'--proxy-bypass-list=<-loopback>;{netloc}', '--force-webrtc-ip-handling-policy=disable_non_proxied_udp',
            '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1',
            '--enable-logging=stderr', '--v=0', url]


def system_directory():
    """Le dossier système de Windows (GetSystemDirectoryW) : taskkill.exe y est cherché, pas par une variable d'environnement (elle se change)."""
    buf = ctypes.create_unicode_buffer(260)
    if not ctypes.windll.kernel32.GetSystemDirectoryW(buf, 260):
        raise OSError('GetSystemDirectoryW failed')
    return buf.value


# ----------------------------------------------------------------------------------------------------------------------- le navigateur lié au lanceur (SOG-0038)
# Le navigateur d'une construction ne doit JAMAIS survivre à ce qui l'a lancé. Le `finally` de build() le termine à la fin, en échec, à l'arrêt demandé ; mais si le lanceur lui-même est
# tué (TerminateProcess : un essai qui l'arrête en plein travail, l'arrêt brutal d'un poste, le gestionnaire des tâches), aucun `finally` ne tourne et le navigateur reste, avec son profil
# (06/11/2026 : 108 processus et 54 profils trouvés le matin, les restes de 54 constructions des passes de noreg de la veille). Sous Windows le navigateur est donc mis dans un objet de
# travail (Job) « KILL_ON_JOB_CLOSE » : le système ferme la poignée à la mort du lanceur, quelle qu'elle soit, et tue tout le groupe. Ailleurs, le groupe de processus (start_new_session)
# reste tué par kill_tree ; les restes d'un lanceur tué sont balayés au chargement suivant (purge_stale).
def _job_api():
    """Les fonctions Windows de l'objet de travail, typées (poignées sur 64 bits) ; None hors Windows."""
    if not sys.platform.startswith('win'):
        return None
    from ctypes import wintypes
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateJobObjectW.restype, k.CreateJobObjectW.argtypes = wintypes.HANDLE, [ctypes.c_void_p, wintypes.LPCWSTR]
    k.SetInformationJobObject.restype, k.SetInformationJobObject.argtypes = wintypes.BOOL, [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k.AssignProcessToJobObject.restype, k.AssignProcessToJobObject.argtypes = wintypes.BOOL, [wintypes.HANDLE, wintypes.HANDLE]
    k.CloseHandle.restype, k.CloseHandle.argtypes = wintypes.BOOL, [wintypes.HANDLE]
    nt = ctypes.WinDLL('ntdll')
    nt.NtResumeProcess.restype, nt.NtResumeProcess.argtypes = ctypes.c_long, [wintypes.HANDLE]
    return k, nt


def _bind_to_launcher(proc):
    """Met le processus (créé SUSPENDU) dans un objet de travail qui le tue, lui et ses enfants, quand sa dernière poignée se ferme, c'est-à-dire à la mort du lanceur ; puis le reprend. Toujours
    repris, même si la liaison échoue (le lanceur fonctionne alors comme avant). Rend la poignée de l'objet (0 si aucune), que kill_tree ferme."""
    from ctypes import wintypes
    k, nt = _job_api()
    job = 0
    try:
        class Basic(ctypes.Structure):
            _fields_ = [('PerProcessUserTimeLimit', ctypes.c_int64), ('PerJobUserTimeLimit', ctypes.c_int64), ('LimitFlags', wintypes.DWORD), ('MinimumWorkingSetSize', ctypes.c_size_t),
                        ('MaximumWorkingSetSize', ctypes.c_size_t), ('ActiveProcessLimit', wintypes.DWORD), ('Affinity', ctypes.c_size_t), ('PriorityClass', wintypes.DWORD),
                        ('SchedulingClass', wintypes.DWORD)]

        class Counters(ctypes.Structure):
            _fields_ = [(n, ctypes.c_uint64) for n in ('ReadOps', 'WriteOps', 'OtherOps', 'ReadBytes', 'WriteBytes', 'OtherBytes')]

        class Extended(ctypes.Structure):
            _fields_ = [('Basic', Basic), ('Io', Counters), ('ProcessMemoryLimit', ctypes.c_size_t), ('JobMemoryLimit', ctypes.c_size_t), ('PeakProcessMemoryUsed', ctypes.c_size_t),
                        ('PeakJobMemoryUsed', ctypes.c_size_t)]
        h = k.CreateJobObjectW(None, None)
        if h:
            info = Extended()
            info.Basic.LimitFlags = 0x2000                    # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if k.SetInformationJobObject(h, 9, ctypes.byref(info), ctypes.sizeof(info)) and k.AssignProcessToJobObject(h, int(proc._handle)):
                job = h
            else:
                k.CloseHandle(h)
    except (OSError, AttributeError, ValueError, TypeError):
        job = 0
    finally:
        nt.NtResumeProcess(int(proc._handle))
    return job


def launch_browser(cmd, **kw):
    """Lance le navigateur sans tête de la façon unique de la tâche (et des essais) : sans fenêtre de console, l'environnement réduit, et lié au lanceur (voir plus haut) pour qu'il ne lui survive
    pas. Rend le Popen ; `proc.job` est la poignée de l'objet de travail (Windows, 0 sinon)."""
    kw.setdefault('stdin', subprocess.DEVNULL)
    kw.setdefault('env', regen_jobs.child_env())
    if sys.platform.startswith('win'):
        proc = subprocess.Popen(cmd, **low_priority.popen_args({**kw, 'creationflags': 0x08000000 | 0x00000004}))       # CREATE_NO_WINDOW | CREATE_SUSPENDED, et la priorité BASSE (SOG-0437)
        proc.job = _bind_to_launcher(proc)
    else:
        proc = subprocess.Popen(cmd, **low_priority.popen_args({**kw, 'start_new_session': True}))
        proc.job = 0
    return proc


def kill_tree(proc):
    """Arrête le processus et tous ses enfants (Windows : taskkill /T /F par numéro, liste d'arguments, jamais d'interpréteur de commandes ;
    ailleurs : le groupe de processus) puis attend sa fin. Ne lève jamais."""
    if proc is None:
        return
    try:
        if proc.poll() is None:
            if sys.platform.startswith('win'):
                tk = os.path.join(system_directory(), 'taskkill.exe')
                subprocess.run([tk, '/PID', str(proc.pid), '/T', '/F'], capture_output=True, timeout=30)
            else:
                os.killpg(proc.pid, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError, ProcessLookupError):
        pass
    try:
        proc.kill()
    except OSError:
        pass
    try:
        proc.wait(timeout=15)
    except (OSError, subprocess.SubprocessError):
        pass
    job, proc.job = getattr(proc, 'job', 0), 0
    if job:                                  # fermer l'objet de travail tue ce qui resterait du groupe (un enfant qui s'est détaché de l'arbre)
        try:
            _job_api()[0].CloseHandle(job)
        except (OSError, AttributeError):
            pass


def remove_tree(path):
    """Supprime le profil temporaire (Windows garde un instant les fichiers d'un processus qui vient de finir : jusqu'à 15 s d'essais).
    L'effacement n'est tenu pour fait que si le dossier reste absent à deux relevés à 0,5 s d'écart : un processus du navigateur qui
    survit un instant à son arbre (rapport d'incident) peut le recréer juste après (K49 intermittent, 30 octobre 2026)."""
    gone = 0
    for _ in range(60):
        shutil.rmtree(path, ignore_errors=True)
        if os.path.exists(path):
            gone = 0
            time.sleep(0.25)
            continue
        gone += 1
        if gone >= 2:
            return True
        time.sleep(0.5)
    return not os.path.exists(path)


# ----------------------------------------------------------------------------------------------------------------------- mémoire et cœurs
def _orphan_pids(leaves):
    """Les numéros des processus de navigateur sans tête dont la ligne de commande porte `--user-data-dir=…<un des dossiers>` (leaves : noms `sog-base-*`) ; [] si la liste des processus
    ne se lit pas. Windows : Get-CimInstance par PowerShell (chemin absolu du dossier système) ; ailleurs : ps."""
    try:
        if sys.platform.startswith('win'):
            ps = os.path.join(system_directory(), 'WindowsPowerShell', 'v1.0', 'powershell.exe')
            out = subprocess.run([ps, '-NoProfile', '-NonInteractive', '-Command', "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*sog-base-*' } | "
                                  "ForEach-Object { '{0} {1}' -f $_.ProcessId, $_.CommandLine }"], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60,
                                 stdin=subprocess.DEVNULL).stdout
        else:
            out = subprocess.run(['ps', '-eo', 'pid=,args='], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30, stdin=subprocess.DEVNULL).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    pids = []
    for line in out.splitlines():
        m = re.match(r'\s*(\d+)\s+(.*)$', line)
        d = re.search(r'--user-data-dir=("?)(?:[^"]*[\\/])?(sog-base-[\w-]+)\1(?:\s|$)', m.group(2)) if m else None
        if d and d.group(2) in leaves and '--headless' in m.group(2) and int(m.group(1)) != os.getpid():
            pids.append(int(m.group(1)))
    return pids


def _kill_pids(pids):
    for pid in pids:
        try:
            if sys.platform.startswith('win'):
                subprocess.run([os.path.join(system_directory(), 'taskkill.exe'), '/PID', str(pid), '/T', '/F'], capture_output=True, timeout=30, stdin=subprocess.DEVNULL)
            else:
                os.kill(pid, signal.SIGKILL)
        except (OSError, subprocess.SubprocessError):
            pass


def purge_stale(folder=None, older=STALE, now=None, say=None):
    """Supprime les restes d'un lanceur arrêté en pleine construction : les dossiers `sog-base-*` du dossier temporaire, plus vieux que `older` secondes
    (donc jamais le profil d'un travail en cours), ET les navigateurs sans tête qui les tiennent encore (SOG-0038 : sans eux le dossier ne part pas, et ils tournent des heures).
    Seulement ce préfixe, seulement des dossiers : un lien (ou une jonction) n'est jamais suivi ni supprimé ; seulement des processus dont la ligne de commande porte `--headless`
    et le profil d'un dossier périmé. Dit ce qu'il fait (`say`, par défaut une ligne du journal du lanceur quand le dossier est le dossier temporaire du poste).
    Rend la liste des noms supprimés. Ne lève jamais."""
    if say is None and folder is None:
        say = lambda msg: print(msg, flush=True)
    folder, now, gone, stale = folder or tempfile.gettempdir(), now or time.time(), [], []
    try:
        with os.scandir(folder) as it:
            for e in it:
                try:
                    link = e.is_symlink() or (hasattr(os.path, 'isjunction') and os.path.isjunction(e.path))
                    if not e.name.startswith('sog-base-') or link or not e.is_dir(follow_symlinks=False) or now - e.stat(follow_symlinks=False).st_mtime < older:
                        continue
                    stale.append(e)
                except OSError:
                    continue
    except OSError:
        pass
    killed = _orphan_pids({e.name for e in stale}) if stale else []
    _kill_pids(killed)
    for e in stale:
        try:
            if remove_tree(e.path):
                gone.append(e.name)
        except OSError:
            continue
    if say and (gone or killed):
        say(f'[base] restes de constructions interrompues : {len(gone)} profil(s) sog-base-* retiré(s), {len(killed)} processus de navigateur arrêté(s)')
    return gone


def launcher_origin(ctx):
    """L'adresse du lanceur (http://127.0.0.1:<port>), la SEULE que la page de construction charge : ses scripts (/frame/…, /shared/…), les entrées
    (/data/sia/…) et la route de sortie POST /__setup/regen/job/put (regen_jobs.Jobs.put, qui contrôle le travail, le jeton, la zone, les noms et la
    taille ; elle n'écrit rien, le verbe reçoit la sortie par job.take). ctx['origin'] si le lanceur la donne, sinon le port du lanceur en cours (la
    classe Setup de tools/launch.py, lue sans l'importer). '' si elle est inconnue."""
    origin = (ctx.get('origin') or '').rstrip('/')
    if not origin:
        main = sys.modules.get('__main__')
        port = getattr(getattr(main, 'Setup', None), 'port', 0)
        origin = f'http://127.0.0.1:{port}' if isinstance(port, int) and 0 < port < 65536 else ''
    return origin if re.fullmatch(r'http://127[.]0[.]0[.]1:[0-9]{1,5}', origin) else ''


# ----------------------------------------------------------------------------------------------------------------------- les entrées
def zone_ids(root=None):
    """Identifiants des zones (clés de window.AERO_ZONES_GEO, shared/carto/aero_zones_geo.js) ; vide si le fichier ne se lit pas."""
    try:
        with open(os.path.join(root or ROOT, *ZONES_GEO.split('/')), encoding='utf-8') as f:
            text = f.read()
        obj = json.loads(text[text.index('{', text.index('AERO_ZONES_GEO')):text.rindex('}') + 1])
        return [k for k in obj if ZONE_ID.match(k)]
    except (OSError, ValueError):
        return []


_IDS = []


def check(a):
    """Contrôle des arguments (→ 400 si None) : { zones: [identifiants de la liste des zones, 1 à 60, sans doublon], personal?: [sources] } et rien d'autre. Aucun chemin,
    aucune adresse, aucune commande ne vient de la page."""
    if not isinstance(a, dict) or not set(a) <= {'zones', 'personal'} or not isinstance(a.get('zones'), list):
        return None
    zones = [z.strip().lower() if isinstance(z, str) else z for z in a['zones']]
    if not _IDS:
        _IDS.extend(zone_ids())
    if not 1 <= len(zones) <= 60 or any(not isinstance(z, str) or z not in _IDS for z in zones) or len(set(zones)) != len(zones):
        return None
    personal = a.get('personal', [])
    if not isinstance(personal, list) or len(personal) > aero_cycles.MAX_PERSONAL or any(not isinstance(p, str) or not re.fullmatch(aero_cycles.SOURCE_ID, p) for p in personal):
        return None
    return {'zones': zones, 'personal': sorted(set(personal))}


sia_name = aero_cycles.sia_name  # les XML bruts du SIA (la racine de data/sia/ avant le déplacement ; leur nouvel emplacement : tools/aero_cycles.py)


def list_inputs(data, today=None):
    """Fichiers que la construction peut lire : { chemin relatif (avec « / »): chemin absolu }. Dans data/sia/ : à la racine les XML (SIA, AIXM, axes ENR 5.7) et mora.csv ; openaip/, aixm5/,
    geojson/ et zones/<zone>/ : les fichiers .xml .geojson .json .txt .air. Les XML bruts du SIA se lisent d'abord dans data/local/sources/sia/<cycle>/ (l'emplacement nouveau) et, à défaut,
    à l'ancien, la racine de data/sia/ (repli le temps du déplacement) : un même nom aux deux endroits se lit à data/sia/ (SOG-0144 : cette copie-là la page la lit sans route du travail ; avant, l'emplacement nouveau l'emportait). Ni lien, ni nom hors de SAFE_NAME, ni fichier caché. Le tri
    par zone et par source est fait par la page (AeroZones.fileWanted) : une seule règle."""
    root = os.path.join(data, 'sia')
    out = {}

    def scan(folder, prefix, ok):
        try:
            with os.scandir(folder) as it:
                for e in it:
                    if e.name.startswith('.') or not SAFE_NAME.match(e.name) or e.is_symlink() or not e.is_file(follow_symlinks=False):
                        continue
                    if ok(e.name):
                        out[prefix + e.name] = e.path
        except OSError:
            pass
    scan(root, '', lambda n: n.lower().endswith('.xml') or n.lower() == 'mora.csv')
    for d in SUB_DIRS:
        scan(os.path.join(root, d), d + '/', lambda n: bool(INPUT_EXT.search(n)))
    try:
        with os.scandir(os.path.join(root, 'zones')) as it:
            zdirs = [e.name for e in it if e.is_dir(follow_symlinks=False) and ZONE_ID.match(e.name)]
    except OSError:
        zdirs = []
    for z in zdirs:
        scan(os.path.join(root, 'zones', z), f'zones/{z}/', lambda n: bool(INPUT_EXT.search(n)))
    keep = set(aero_cycles.profile_filter(out, today))      # SOG-0740 : de NATS, le fichier du cycle bâti pour chaque jeu (AIP, obstacles, zones de drones : trois fichiers complets de trois cycles écrivaient chaque voie trois fois) ; SOG-0541 : de l'ENR 3.2 de Belgique, seul le jeu en vigueur est lu (un jeu publié à l'avance dort dans zones/be/, deux jeux ne se fusionnent pas)
    out = {rel: path for rel, path in out.items() if rel in keep}
    for name, (_, path) in aero_cycles.moved_sources(data).items():
        out.setdefault(name, path)      # SOG-0144 : un même nom aux deux endroits se lit à data/sia/ (la copie que la page lit sur /data/sia/, sans la route du travail : un lanceur plus ancien, un dossier d'entrées copié à la main)
    return out


def split_inputs(data, inputs):
    """(entrées de data/sia/, XML du SIA de l'emplacement nouveau) d'après list_inputs : la première liste est celle de chemins relatifs de data/sia/, la seconde [{ source: 'sia', cycle, name }] que
    la page lit sous data/local/sources/. Un nom pris au nouvel emplacement n'est pas dans la première."""
    moved = aero_cycles.moved_sources(data)
    legacy = sorted(rel for rel in inputs if not (rel in moved and inputs[rel] == moved[rel][1]))
    return legacy, [{'source': 'sia', 'cycle': cy, 'name': n} for n, (cy, p) in sorted(moved.items()) if inputs.get(n) == p]


def airac_in_force(today=None):
    """Début (AAAA-MM-JJ) du cycle AIRAC en vigueur : aero_cycles.airac_start, la seule fonction du cycle (SOG-0863, D13)."""
    return aero_cycles.airac_start(today)


def cycle_of(inputs, today=None):
    """Cycle de la construction : la date la plus récente des fichiers du SIA datés (la règle de sia_base.js › build), sinon le cycle AIRAC en
    vigueur."""
    dates = sorted({d for rel in inputs for d in [aero_cycles.sia_date(rel)] if d})
    return dates[-1] if dates else airac_in_force(today)


def _without_date(obj):
    return {k: v for k, v in obj.items() if k != 'updated_at'} if isinstance(obj, dict) else obj


# ---- l'alerte de taille (SOG-0358, audit 214) : le cadre PLAFONNE toute lecture d'un fichier du dépôt ; un fichier publié qui dépasse la MOITIÉ de ce plafond est dit dans le compte rendu de la construction (« à découper »)
READ_CAP_FILE = os.path.join(ROOT, 'frame', 'store', 'transport_git.js')       # LÀ où le cadre déclare le plafond (MAX_READ) : la valeur n'est jamais recopiée ici
_CAP_DECL = re.compile(r'const\s+MAX_READ\s*=\s*((?:\d+\s*\*\s*)*\d+)\s*;')
KIND_LABEL = {'airspaces': 'espaces', 'aerodromes': 'terrains', 'aeroindex': 'index des terrains', 'navaids': 'balises', 'points': 'points', 'vrp': 'points VFR', 'airways': 'voies', 'obstacles': 'obstacles',
              'obstaclemax': 'obstacles (maximum)', 'mora': 'MORA', 'magvar': 'déclinaison', 'cities': 'villes', 'meta': 'méta', 'cities_major': 'grandes villes'}


def frame_read_cap(path=None):
    """Le plafond d'octets d'une lecture de fichier du cadre, lu où le cadre le déclare (`const MAX_READ = 32 * 1024 * 1024;` de frame/store/transport_git.js), ou None s'il ne se lit pas (jamais une valeur devinée)."""
    try:
        with open(path or READ_CAP_FILE, encoding='utf-8') as f:
            m = _CAP_DECL.search(f.read(400000))
    except OSError:
        return None
    if not m:
        return None
    n = 1
    for x in m.group(1).split('*'):
        n *= int(x)
    return n if 0 < n < 1 << 40 else None


def size_report(zone, texts, cap):
    """Les fichiers d'une zone qui dépassent la moitié du plafond de lecture du cadre : [{ file, bytes, cap, message }] (le texte du compte rendu : « zone us, espaces : 14,5 Mo — plus de la moitié du plafond de lecture du cadre ; à découper »). Sans plafond lisible : rien."""
    if not cap:
        return []
    out = []
    for name, text in sorted(texts.items()):
        n = len(text.encode('utf-8'))
        if n * 2 > cap:
            kind = name[:-5] if name.endswith('.json') else name
            out.append({'file': name, 'bytes': n, 'cap': cap, 'message': f"zone {zone}, {KIND_LABEL.get(kind, kind)} : {n / 1048576:.1f} Mo".replace('.', ',') + f" — plus de la moitié du plafond de lecture du cadre ({cap // 1048576} Mo) ; à découper"})
    return out


def validate(zone, cycle, files):
    """Contrôle le rendu d'une zone avant toute écriture : les noms exacts (13 sortes, l'entrée du manifeste, les grandes villes en
    plus), du JSON, et pour chaque sorte son en-tête (schéma 2, zone, cycle, sorte) et le type de ses données. Rend (textes, entrée du
    manifeste) ou lève ValueError (le rendu entier est refusé, rien n'est écrit)."""
    want = {f'{k}.json' for k in KINDS} | {MANIFEST}
    names = set(files)
    if not want <= names or not names <= want | {MAJOR}:
        raise ValueError(f'unexpected file names: {sorted(names ^ want)[:4]}')
    parsed = {}
    for name, text in files.items():
        try:
            parsed[name] = json.loads(text)
        except ValueError as e:
            raise ValueError(f'{name}: not JSON ({str(e)[:60]})')
    for kind, typ in KINDS.items():
        body = parsed[f'{kind}.json']
        if not (isinstance(body, dict) and body.get('schema') == 2 and body.get('zone') == zone and body.get('cycle') == cycle
                and body.get('kind') == kind and isinstance(body.get('parserVersion'), int) and isinstance(body.get('data'), typ)):
            raise ValueError(f'{kind}.json: wrong header or data type')
    entry = parsed[MANIFEST]
    if not (isinstance(entry, dict) and entry.get('cycle') == cycle and isinstance(entry.get('prefixes'), list)
            and isinstance(entry.get('kb'), dict) and isinstance(entry.get('cells'), dict)):
        raise ValueError('manifest entry: wrong shape')
    if MAJOR in parsed:
        major = parsed[MAJOR]
        if not (isinstance(major, dict) and major.get('schema') == 2 and major.get('kind') == 'cities_major' and isinstance(major.get('data'), list)):
            raise ValueError('cities_major.json: wrong shape')
    return {n: files[n] for n in names if n != MANIFEST}, entry


def write_if_changed(path, text, parsed=None):
    """Écrit le texte (d'un coup : fichier temporaire puis remplacement) si le contenu change, la date updated_at mise à part ; rend vrai
    si le fichier a été écrit, faux s'il est inchangé."""
    try:
        with open(path, encoding='utf-8') as f:
            old = json.load(f)
        if _without_date(old) == _without_date(parsed if parsed is not None else json.loads(text)):
            return False
    except (OSError, ValueError):
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f'{path}.{os.getpid()}.{threading.get_ident()}.tmp'
    try:
        with open(tmp, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
        regen_jobs.replace_retry(tmp, path, INSTALL_WAITS, keep_src=True)      # Windows refuse un instant le renommage tant qu'un autre processus tient le fichier (antivirus, indexeur)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    return True


def target_of(data, rel, zone):
    """Chemin complet d'un fichier de sortie (relatif à data/) par la règle de chemin du lanceur (data_sync.data_path : ni « .. », ni « : », ni nom
    de périphérique, ni lien qui sorte de data/) ; de plus il reste sous data/sia/base/<zone>/ (ou est sia/base/index.json ou cities_major.json)."""
    import data_sync
    full = data_sync.data_path(data, rel)
    if not full:
        raise ValueError(f'path refused: {rel}')
    base = os.path.realpath(os.path.join(data, 'sia', 'base'))
    real = os.path.realpath(full)
    zdir = os.path.join(base, zone) + os.sep
    if not (real.startswith(zdir) or real in (os.path.join(base, 'index.json'), os.path.join(base, MAJOR))):
        raise ValueError(f'path outside sia/base/{zone}/: {rel}')
    return full


def _same(path, text):
    """Le fichier est-il déjà là avec ce contenu (la date updated_at mise à part) ?"""
    try:
        with open(path, encoding='utf-8') as f:
            old = json.load(f)
        return _without_date(old) == _without_date(json.loads(text))
    except (OSError, ValueError):
        return False


def recover_swaps(zdir):
    """SOG-0568 : les restes d'un remplacement interrompu dans data/sia/base/<zone>/ — un dossier `<cycle>.new-…` jamais installé est retiré ; un `<cycle>.old-…` dont le `<cycle>` manque est REMIS en place
    (le pays retrouve sa lecture d'avant) ; sinon il est retiré. Jamais d'exception."""
    try:
        names = os.listdir(zdir)
    except OSError:
        return
    for n in names:
        m = re.fullmatch(r'(\d{4}-\d{2}-\d{2})\.(new|old)-[\w.-]+', n)
        if not m:
            continue
        path, cyc = os.path.join(zdir, n), os.path.join(zdir, m.group(1))
        if os.path.islink(path) or getattr(os.path, 'isjunction', lambda q: False)(path):      # jamais un lien (une jonction Windows) remis en place d'un dossier de cycle (Sécurisation)
            continue
        try:
            if m.group(2) == 'old' and not os.path.exists(cyc):
                os.replace(path, cyc)
            else:
                shutil.rmtree(path, ignore_errors=True)
        except OSError:
            pass


def install(data, zone, cycle, texts, entry):
    """Écrit la zone dans data/sia/base/<zone>/<cycle>/ (zone, cycle et noms contrôlés, chaque chemin par target_of : aucun chemin ne vient du
    navigateur), les grandes villes si elles changent, et l'entrée de la zone dans le manifeste sia/base/index.json (les autres zones gardées,
    écrit comme la page l'écrit : JSON compact). Rend (chemins relatifs à data/ écrits ou inchangés pour le commit, nombre de fichiers écrits).
    TOUT OU RIEN PAR PAYS (SOG-0568) : les fichiers du pays sont d'abord écrits TOUS dans un dossier voisin `<cycle>.new-…`, puis ce dossier remplace celui du cycle d'un coup (deux renommages) ;
    un échec ou un arrêt avant la fin laisse le pays entièrement dans sa lecture d'avant, jamais un mélange de deux versions du lecteur. Rien n'est remplacé quand tout est identique."""
    if not (ZONE_ID.match(zone) and CYCLE.match(cycle)):
        raise ValueError('bad zone or cycle')
    paths, written = [], 0
    final = target_of(data, f'sia/base/{zone}/{cycle}/meta.json', zone)
    folder = os.path.dirname(final)
    recover_swaps(os.path.dirname(folder))
    for name in sorted(texts):
        if name == MAJOR:
            rel = f'sia/base/{MAJOR}'
            written += write_if_changed(target_of(data, rel, zone), texts[name])      # les grandes villes : un fichier à part, pas du pays
            paths.append(rel)
    mine = sorted(n for n in texts if n != MAJOR)
    for n in mine:
        target_of(data, f'sia/base/{zone}/{cycle}/{n}', zone)      # chaque nom est contrôlé avant toute écriture
        paths.append(f'sia/base/{zone}/{cycle}/{n}')
    changed = sum(1 for n in mine if not _same(os.path.join(folder, n), texts[n]))
    extra = sorted(set(os.listdir(folder)) - set(mine)) if os.path.isdir(folder) else []      # un fichier d'une ancienne lecture qui n'existe plus : le remplacement le retire
    if changed or extra:
        stage = f'{folder}.new-{os.getpid()}-{threading.get_ident()}'
        old = f'{folder}.old-{os.getpid()}-{threading.get_ident()}'
        shutil.rmtree(stage, ignore_errors=True)
        try:
            os.makedirs(stage)
            for n in mine:      # tout est écrit ICI d'abord ; un échec lève, le pays n'a rien perdu
                with open(os.path.join(stage, n), 'w', encoding='utf-8', newline='') as f:
                    f.write(texts[n])
            had = os.path.isdir(folder)
            if had:
                regen_jobs.replace_retry(folder, old, INSTALL_WAITS, keep_src=True)
            try:
                regen_jobs.replace_retry(stage, folder, INSTALL_WAITS, keep_src=True)      # un dossier qu'on vient d'écrire : l'antivirus le lit, le renommage est refusé un instant
            except OSError:
                if had:
                    regen_jobs.replace_retry(old, folder, INSTALL_WAITS, keep_src=True)      # le remplacement n'a pas pu avoir lieu : la lecture d'avant revient
                raise
            shutil.rmtree(old, ignore_errors=True)
        finally:
            shutil.rmtree(stage, ignore_errors=True)
        written += changed + len(extra)
    # SOG-0143 : l'index ne déclare JAMAIS un cycle dont un fichier manque sur le disque (un fichier écrit puis perdu, ou jamais écrit) : contrôlé juste avant de l'écrire, la zone n'est pas publiée sinon
    gone = [n for n in sorted(texts) if n != MAJOR and not os.path.isfile(target_of(data, f'sia/base/{zone}/{cycle}/{n}', zone))]
    if gone:
        raise ValueError(f'incomplete zone folder, index not written: {gone[0]} absent')
    index = target_of(data, 'sia/base/index.json', zone)
    try:
        with open(index, encoding='utf-8') as f:
            prev = json.load(f)
        zones = dict(prev.get('zones') or {}) if isinstance(prev, dict) else {}
    except (OSError, ValueError):
        zones = {}
    zones[zone] = entry
    body = {'schema': 2, 'kind': 'index', 'zones': zones}
    at = time.strftime('%Y-%m-%dT%H:%M:%S.000Z', time.gmtime())
    written += write_if_changed(index, json.dumps({**body, 'updated_at': at}, ensure_ascii=False, separators=(',', ':')), body)
    paths.append('sia/base/index.json')
    return paths, written


# ----------------------------------------------------------------------------------------------------------------------- le travail
def _sogb(line):
    """L'objet JSON d'une ligne de console « … SOGB {json} … » du navigateur, ou None."""
    i = line.find('SOGB ')
    if i < 0:
        return None
    try:
        obj, _ = json.JSONDecoder().raw_decode(line[i + 5:i + 5 + LINE_MAX])
    except ValueError:
        return None
    return obj if isinstance(obj, dict) else None


def commit_zone(ctx, author, data, zone, cycle, paths, personal, state):
    """Le commit d'une zone construite, ou son maintien sur le poste (A1d) : rend (sources sous licence que la construction a lues, résultat de commit_outputs). Une zone construite avec une source sous licence
    d'usage personnel n'est PAS commitée par la construction : elle part au dépôt par le geste « Synchroniser » seulement, si la coche du lanceur la couvre à cet instant (tools/publish_guard.py) ; sans catalogue
    (state absent), toute source déclarée compte. Une zone libre ne commite NI le manifeste du poste (il nomme une AUTRE zone gardée) NI cities_major.json (il peut porter ce qu'elle a lu) tant qu'une autre est gardée ;
    « Synchroniser » publie le manifeste filtré."""
    lic = state.licensed_feed(zone, personal) if state else sorted(set(personal or ()))
    if lic:
        return lic, {'commit': None, 'warning': None}
    if publish_guard.guarded(data, paths, exclude=(zone,)):
        paths = [p for p in paths if p not in (publish_guard.INDEX, publish_guard.MAJOR)]
    return lic, regen_jobs.commit_outputs(ctx, author, paths, f':card_file_box: Base aéronautique {zone} {cycle} construite sur le poste')


def _state():
    """Les noms du jeu base_state (l'état par zone), chargé par le lanceur avec les autres jeux ; None s'il n'est pas chargé (un banc qui ne charge que ce fichier)."""
    import types
    entry = regen_jobs.REGISTRY.get(('base', 'status'))
    return types.SimpleNamespace(**entry[0].__globals__) if entry else None


LOCAL_ONLY = ('xplane', 'eurocontrol', 'eurocontrol_rad')      # les sources « lues sur ce poste seulement » (Navigraph / Jeppesen, EUROCONTROL) : jamais construites dans la base commitée ni publiée


def split_personal(personal):
    """(sources à lire, écartées) : une source « lue sur ce poste seulement » reçue dans `personal` n'est pas un refus du travail (SOG-0162 refusé : « ça empêche de reconstruire »), elle est écartée et dite : [{ source, why: 'local-only', message }]."""
    keep = [p for p in (personal or []) if p not in LOCAL_ONLY]
    out = [{'source': p, 'why': 'local-only', 'message': f'{p} : lu sur ce poste seulement'} for p in dict.fromkeys(personal or []) if p in LOCAL_ONLY]
    return keep, out


def build(job, args, ctx):
    t0 = time.time()
    if regen_jobs.merge_pending(ctx):  # rien n'est écrit dans data/ tant qu'une fusion y attend
        return {'ok': False, 'reason': 'merge-pending', 'message': 'a merge is pending in data/ (interrupted synchronisation): nothing written; "Synchronise" settles it'}
    cmd = find_browser(ctx)
    if not cmd:
        return {'ok': False, 'reason': 'no-browser', 'message': 'no Edge or Chrome found at a known absolute location'}
    personal, excluded = split_personal(args.get('personal'))      # X-Plane (le dossier est une poignée de la page), EUROCONTROL : lus sur ce poste seulement, jamais dans la base commitée : écartés et dits, pas un refus
    for x in excluded:
        job.log(x['message'])
    data = ctx['data']
    zones = ['fr'] * ('fr' in args['zones']) + sorted(z for z in args['zones'] if z != 'fr')    # l'ordre du découpage : la France, puis l'alphabet
    inputs = list_inputs(data)
    state = _state()        # l'état par zone (base/status) : ce que cette construction lit est gardé à part, pour dire plus tard « entrées changées » (data/local/build/<zone>.json)
    # SOG-0834 : une zone dont les SEULS fichiers sont ceux d'une source sous licence personnelle que la coche du lanceur ne déclare pas n'a rien à lire : elle n'est pas envoyée à la page de construction (qui n'aurait aucun fichier pour elle
    # et lèverait « Aucun fichier pour les zones actives », message fatal recopié sur toutes les zones restantes), ni écrite « en échec » : elle attend la coche, dite
    waits = {z: w for z in zones if state and (w := state.awaiting_tick(data, z, personal, inputs))}
    if waits:
        for z, w in waits.items():
            job.log(f"{z}: attend la coche « usage personnel » du lanceur (fichiers {', '.join(w)} seuls sur le poste) : non construite")
        zones = [z for z in zones if z not in waits]
        if not zones:
            return {'ok': False, 'reason': 'awaits-tick', 'message': 'every zone asked has only files of personal-licence sources and the tick of the launcher is missing: nothing was sent to the build page', 'awaitsTick': [{'zone': z, 'sources': w} for z, w in waits.items()], 'excluded': excluded}
    if not inputs:
        return {'ok': False, 'reason': 'no-input', 'message': 'no input file in data/sia/', 'excluded': excluded}
    cycle = cycle_of(inputs)  # celui des fichiers du SIA (la page le vérifie contre eux), sinon le cycle en vigueur
    # le cycle de chaque zone est celui de SA source datée (fr : SIA, gb : NATS, es : ENAIRE) ; une zone sans source datée n'a pas de
    # cycle (None : jamais « dépassée ») et s'écrit sous le cycle en vigueur ; jamais celui du SIA pour toutes (1er nov. 2026)
    legacy, moved = split_inputs(data, inputs)
    sources = aero_cycles.report(inputs, root=os.path.join(data, 'sia'))
    current = aero_cycles.airac_start()
    used = aero_cycles.used_sources(sources, personal)      # SOG-0077 : seules les sources LUES datent une zone (NATS, ENAIRE, AirNav : si la case « personnel » les déclare)
    own = {z: aero_cycles.zone_cycle(z, used) for z in zones}
    unread = [{'zone': z, 'source': aero_cycles.ZONE_SOURCE[z], 'cycle': sources[aero_cycles.ZONE_SOURCE[z]]['cycle'], 'why': 'personal'} for z in zones
              if z in aero_cycles.ZONE_SOURCE and aero_cycles.ZONE_SOURCE[z] not in used and sources[aero_cycles.ZONE_SOURCE[z]]['cycle']]    # des fichiers sont là, la licence n'est pas déclarée : non lus, dits
    folder = {z: own[z] or current for z in zones}
    sigs = {}
    for z in zones:
        if state:
            before = (state.read_record(data, z) or {}).get('inputs')
            sigs[z] = state.signature(state.inputs_of(data, z, personal), before)
    origin = launcher_origin(ctx)
    if not origin:
        return {'ok': False, 'reason': 'failed', 'message': 'the launcher address is unknown: the build page cannot be loaded', 'excluded': excluded}
    if not hasattr(job, 'offer'):
        return {'ok': False, 'reason': 'failed', 'message': 'this launcher has no job.offer: the build page cannot be given its parameters', 'excluded': excluded}
    # ce que la page doit savoir, déposé AVANT de lancer le navigateur : elle le réclame (POST regen/job/claim) ; l'adresse du navigateur n'en porte rien
    job.offer({'zones': zones, 'cycle': cycle, 'cycles': folder, 'personal': personal, 'inputs': legacy, 'sources': moved})
    netloc = urllib.parse.urlsplit(origin).netloc
    timeout = ctx.get('zone_timeout', ZONE_TIMEOUT)

    lock = threading.Lock()        # l'état partagé (le journal lit job.view() pendant que les fils écrivent)
    # une zone n'a de compte de sources (done / total) que si le constructeur en donne un pour ELLE ; le compte de toute la construction
    # (zone « * ») va une fois dans job.data['inputs'] = { done, total } (1er nov. 2026 : il était recopié sur chaque zone, « 90 / 90 » partout)
    st = {z: {'state': 'waiting'} for z in zones}
    cap = frame_read_cap()
    if not cap:
        job.log('plafond de lecture du cadre illisible (frame/store/transport_git.js) : alerte de taille des fichiers publiés non faite')

    def publish_progress():
        done = sum(1 for s in st.values() if s['state'] in ('built', 'failed', 'stopped', 'cancelled'))
        job.data['zones'] = {z: dict(st[z]) for z in zones}     # une copie
        job.step(f'{done} zones sur {len(zones)}', done, len(zones), 'zones')

    def update(zone, **kw):
        with lock:
            st[zone].update(kw)
            publish_progress()

    def finish(zone, got, z0):
        """La zone est là : contrôle, écriture, commit (une zone à la fois)."""
        try:
            texts, entry = validate(zone, folder[zone], got)
        except ValueError as e:
            return update(zone, state='failed', error='invalid-output', message=str(e)[:200], seconds=round(time.time() - z0, 1))
        try:
            if state and not state.unlicense(data, zone):      # A1d : le `licensed` de la zone est retiré AVANT d'installer ses fichiers (la garde présume alors), réécrit plus bas
                raise OSError('enregistrement de construction non invalidé')
            paths, written = install(data, zone, folder[zone], texts, entry)
            lic, done = commit_zone(ctx, job.author, data, zone, folder[zone], paths, personal, state)
        except (OSError, ValueError) as e:
            return update(zone, state='failed', error='write-failed', message=str(e)[:200], seconds=round(time.time() - z0, 1))
        job.log(f'{zone}: construite, {written} fichier(s) écrit(s), ' + (f'gardée sur ce poste (sources réservées à l\'usage personnel : {", ".join(lic)})' if lic else f'commit {(done.get("commit") or "aucun")[:10]}'))
        big = size_report(zone, texts, cap)         # SOG-0358 : un fichier au-delà de la moitié du plafond de lecture du cadre est dit (il sera illisible le jour où il le dépasse)
        for b in big:
            job.log(b['message'])
        if state:
            try:
                version = json.loads(texts['meta.json']).get('parserVersion')
            except (KeyError, ValueError, AttributeError):
                version = None
            state.write_record(data, zone, cycle=folder[zone], builtAt=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), parserVersion=version, personal=personal, licensed=lic, inputs=sigs.get(zone, {}))
        try:
            cleaned = upload_cleanup.clean(data, zone, folder[zone], current, say=job.log)     # la zone est construite : ses dépôts à la main devenus inutiles partent (jamais celui que cette construction a lu)
        except Exception as e:  # un nettoyage qui échoue ne défait pas une construction réussie
            cleaned = []
            job.log(f'{zone}: nettoyage de data/local/upload/ non fait ({type(e).__name__})')
        update(zone, state='built', commit=done.get('commit'), warning=done.get('warning'), **({'kept': lic} if lic else {}), files=written, seconds=round(time.time() - z0, 1), **({'cleaned': cleaned} if cleaned else {}), **({'big': big} if big else {}))

    z0 = time.time()
    profile = tempfile.mkdtemp(prefix='sog-base-')
    proc, errs, fatal, up = None, {}, [], threading.Event()
    halt = ''      # SOG-0837 : ce qui a arrêté TOUTE la construction ('' : rien) ; les zones non traitées sont « stopped », jamais « failed »
    with lock:
        publish_progress()    # la liste, toutes les zones « en attente »
    try:
        try:
            # environnement réduit (regen_jobs.child_env) : le navigateur ne reçoit pas les identifiants du lanceur ; lié au lanceur : il ne lui survit pas (launch_browser, SOG-0038)
            proc = launch_browser(cmd + browser_args(profile, netloc, f'{origin}/{PAGE}#job={job.id}'), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace')
            if hasattr(job, 'track'):
                job.track(proc)      # déclaré : un travail libéré (SOG-0245) arrête le navigateur
        except (OSError, ValueError) as e:
            for z in zones:
                update(z, state='stopped', error='browser-failed')
            halt = 'browser-failed'
            job.log(f'construction arrêtée (browser-failed) : {str(e)[:200]}')
            proc = None
        if proc:
            def read():
                for line in proc.stderr:
                    o = _sogb(line)
                    if not o and ctx.get('debug') and 'CONSOLE' in line:   # essais : les autres messages de la console de la page (sans fragment d'adresse)
                        job.log(f'console: {line.split("#")[0].strip()[:260]}')
                    if not o or o.get('zone') not in (*zones, '*'):
                        continue
                    if o.get('started'):
                        up.set()
                    elif 'error' in o:
                        if o['zone'] == '*':
                            fatal.append(str(o['error'])[:300])
                            job.log('page : ' + str(o['error'])[:300])
                        else:
                            errs[o['zone']] = str(o['error'])[:300]
                    elif isinstance(o.get('sources'), int) or isinstance(o.get('n'), int):
                        k, v = ('total', o['sources']) if isinstance(o.get('sources'), int) else ('done', o['n'])
                        if o['zone'] == '*':
                            with lock:
                                job.data['inputs'] = {**(job.data.get('inputs') or {'done': 0, 'total': 0}), k: max(0, v)}
                                publish_progress()
                        elif st[o['zone']]['state'] == 'building':
                            update(o['zone'], **{k: max(0, v)})
            threading.Thread(target=read, daemon=True).start()
            for z in zones:
                update(z, state='building')
            job.log(f'{" ".join(zones)}: construction lancée')
            remaining, end = list(zones), z0 + timeout
            while remaining:
                zone = remaining[0]
                got = job.take(zone, 0.3)
                if got is None:
                    why = ''
                    if zone in errs:                      # la page dit que CETTE zone a échoué : les autres continuent
                        remaining.pop(0)
                        update(zone, state='failed', error='page-error', message=errs[zone], seconds=round(time.time() - z0, 1))
                        continue
                    if fatal:
                        why = 'page-error'
                    elif job.cancelled():
                        why = 'cancelled'
                    elif time.time() > end:
                        why = 'timeout'
                    elif not up.is_set() and time.time() > z0 + ctx.get('start_timeout', START_TIMEOUT):
                        why, fatal = 'browser-failed', ['the build page did not start (not loaded from the launcher, or the offer was refused)']
                    elif proc.poll() is not None:
                        got = job.take(zone, 1.0)         # la remise a pu arriver juste avant la sortie
                        if got is None:
                            why = 'browser-exited'
                    if got is None:
                        if why:
                            # SOG-0837 : un arrêt qui touche toute la construction (la page, le navigateur, le délai) ne fait pas échouer les pays que la construction n'a pas atteints : « stopped »,
                            # sans le texte de l'erreur (il est dans le journal du travail) ; seul le pays dont CETTE zone a échoué (errs, plus haut) est « failed »
                            for r in remaining:
                                update(r, state='cancelled' if why == 'cancelled' else 'stopped', error=why, seconds=round(time.time() - z0, 1))
                            if why != 'cancelled':
                                halt = why
                                job.log(f'construction arrêtée ({why}) : {len(remaining)} zone(s) non traitée(s), à reconstruire' + (f' ; {fatal[0]}' if fatal and why != 'page-error' else ''))
                            remaining = []
                        continue
                remaining.pop(0)
                if not remaining:                         # la dernière zone est là : le navigateur n'a plus rien à faire
                    kill_tree(proc)
                try:
                    with regen_jobs.shielded(job):      # SOG-0841 (lot 2) : l'installation de la zone (fichiers, commit, état) n'est pas coupée par une cession ; refusée à l'entrée, rien n'est écrit
                        finish(zone, got, z0)
                except regen_jobs.Cancelled:
                    for r in [zone, *remaining]:
                        update(r, state='cancelled', error='cancelled', message='', seconds=round(time.time() - z0, 1))
                    remaining = []
    finally:
        kill_tree(proc)
        if not remove_tree(profile):
            job.log(f'profil temporaire non retiré ({os.path.basename(profile)}) : retiré au prochain démarrage du lanceur')
        job.data['zones'] = {z: dict(st[z]) for z in zones}
    built = [z for z in zones if st[z]['state'] == 'built']
    failed = [{'zone': z, 'error': st[z].get('error') or st[z]['state']} for z in zones if st[z]['state'] == 'failed']
    if state:
        for f in failed:     # un échec est gardé avec la dernière construction réussie (ses entrées) : la zone est dite « en échec » jusqu'à la prochaine réussie
            state.mark_failed(data, f['zone'], f['error'], message=st[f['zone']].get('message', ''))      # le TEXTE de l'échec (celui de la page : « fichier : HTTP 404 ») est gardé avec lui, il se perdait avec le dernier travail
    # par zone construite : le cycle de sa source datée (None : sans AIRAC, « du <date> »), le dossier écrit, et les zones bloquantes (source
    # d'un cycle passé : construit quand même, sans refus, mais dit)
    blocking = [{'zone': z, 'source': aero_cycles.ZONE_SOURCE[z], 'cycle': own[z]} for z in built if own[z] and own[z] < current]
    for u in unread:
        if u['zone'] in built:
            job.log(f"{u['zone']}: fichiers {u['source']} du cycle {u['cycle']} présents, NON lus : la source est sous licence d'usage personnel, la case « personnel » ne la déclare pas ; construite sans elle, au cycle en vigueur")
    for b in blocking:
        job.log(f"{b['zone']}: sources {b['source']} du cycle {b['cycle']}, cycle en vigueur {current} : construite pour le cycle précédent")
    res = {'ok': len(built) == len(zones), 'cycle': cycle, 'cycles': {z: own[z] for z in built}, 'folders': {z: folder[z] for z in built},
           'current': current, 'stale': bool(blocking), 'blocking': blocking, 'sources': sources, 'builtOn': time.strftime('%Y-%m-%d'),
           # construit avec quoi (DATA_MAP § 4, règle « le plus récent, complété par les précédents ») : le cycle lu par source datée (null : aucun fichier), les sources dont le cycle en vigueur manque
           # et qui gardent le précédent (dites, jamais en silence), et d'où viennent les XML du SIA (l'emplacement nouveau, ou l'ancien en repli)
           'builtWith': {s: v['cycle'] for s, v in sources.items()},
           'previous': [{'source': s, 'cycle': v['cycle'], 'current': v['current']} for s, v in sources.items() if v['cycle'] and v['stale']],
           'siaFrom': {'new': [m['name'] for m in moved], 'legacy': sorted(rel for rel in legacy if sia_name(rel))},
           'built': built, 'failed': failed, 'awaitsTick': [{'zone': z, 'sources': w} for z, w in waits.items()], 'unread': [u for u in unread if u['zone'] in built], 'excluded': excluded,
           'big': [b for z in built for b in st[z].get('big', [])], 'readCap': cap,
           'commits': [{'zone': z, 'commit': st[z].get('commit')} for z in built], 'zones': {z: dict(st[z]) for z in zones},
           'instances': 1, 'seconds': round(time.time() - t0, 1)}
    if halt:
        res['stopped'] = {'why': halt, 'zones': [z for z in zones if st[z]['state'] == 'stopped']}
    if job.cancelled():
        res['reason'] = 'cancelled'
    elif halt:
        res['reason'] = 'stopped'
    elif not res['ok']:
        res['reason'] = 'failed' if not built else 'partial'
    return res


VERBS = {('base', 'build'): (build, check)}
purge_stale()    # au chargement par le lanceur : les restes d'une construction interrompue (profils temporaires de plus d'une heure)
