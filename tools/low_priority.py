"""La priorité des sous-processus LOURDS du lanceur (SOG-0437) — décidée ICI, en un seul endroit.

Règle (ergonomie et Sécurité, 17 nov. 2026) : un travail de fond du lanceur ne prend JAMAIS le pas sur le simulateur ni sur l'écran. Sur le poste de l'utilisateur, X-Plane et le navigateur partagent la machine ;
un sous-processus lourd (la lecture des PDF par pypdf, le navigateur sans fenêtre des constructions, la construction des données du monde, les scripts de la base d'aéronefs) qui tourne à la priorité NORMALE leur
dispute les cœurs, et une reconnaissance de caractères prend tous les cœurs pendant des minutes. Tout sous-processus lourd est donc lancé à la priorité BASSE :

  · Windows : IDLE_PRIORITY_CLASS (`creationflags`, posé à la création : le processus n'a jamais tourné à une autre priorité, ses fils héritent) ;
  · macOS, Linux : `nice` 19 (posé dans le fils avant l'exécution).
Une priorité basse ne rend pas le travail plus lent quand la machine est libre : il ne cède la place que lorsqu'une tâche à priorité normale veut le cœur. La reconnaissance de caractères (et toute bibliothèque
qui lance autant de fils qu'il y a de cœurs) est de plus BORNÉE à la moitié des cœurs : `cpu_budget()` et `threads_env()`.

DEUX régimes (l'ergonome, 22 déc. 2026 : « cliquée = lue et calée tout de suite ») :
  · BASSE (IDLE, nice 19) : tout travail de fond, par défaut : la lecture AUTO d'une fiche, la file du lanceur, une relance, un appareil appairé, l'OCR, tout ce qui ne vient pas d'un geste, et au moindre doute ;
  · UN GESTE du poste, la lecture de la carte que le pilote vient de cliquer, passe d'un cran au-dessus : BELOW_NORMAL (Windows) / nice 10 (ailleurs), seulement pour le PDF lu et le calage de CETTE carte. Un clic ne doit pas attendre derrière un processeur occupé par du
    fond ; il ne prend pourtant pas le pas sur le simulateur autant qu'une priorité normale (BELOW_NORMAL cède encore à tout ce qui est NORMAL).
  Le geste ne vient JAMAIS d'un champ de requête, d'un nom de fichier ni d'une variable d'environnement : seulement du chemin de code du lanceur (tools/regen_fast.py, la place d'un geste de rang 0, qui ouvre `with gesture():` autour de la lecture, dans le fil de cette lecture).
  UN SEUL à la fois (le verrou est ici, dans le lanceur, pas dans la page) : un second geste qui arrive pendant qu'un autre tient la priorité n'a pas BELOW_NORMAL, il garde la BASSE. `cpu_budget()` et `threads_env()` restent appliqués à tout enfant ; les plafonds de temps et de mémoire ne changent pas.

Qui l'appelle : tools/pdf_guard.py (_run_child), tools/regen/base.py (launch_browser), tools/regen/aircraft.py (_run), tools/regen/weather.py (le constructeur), tools/proc_ocr.py (la session Procédures, la borne).
Un cas (K437) refuse qu'un autre fichier de tools/ pose lui-même une priorité : une seule décision. Bibliothèque standard seulement."""
import os
import threading

WIN_CLASS = 0x00000040      # IDLE_PRIORITY_CLASS : seulement quand la machine est libre (BELOW_NORMAL 0x00004000 aurait encore disputé les cœurs au simulateur)
NICE = 19                   # le plus bas (macOS, Linux)
WIN_CLASS_GESTURE = 0x00004000      # BELOW_NORMAL_PRIORITY_CLASS : l'enfant d'un GESTURE du poste (voir `gesture`), jamais un autre
NICE_GESTURE = 10                   # idem (macOS, Linux)
_HELD = threading.Lock()            # UN geste à la fois : la priorité relevée n'est tenue que par le fil qui tient ce verrou
_HERE = threading.local()           # vrai dans le fil qui tient le verrou ; un fil lancé de là, ou un autre fil, ne l'a pas (au doute : basse)
THREAD_VARS = ('OMP_THREAD_LIMIT', 'OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'ORT_NUM_THREADS')


class gesture:
    """`with low_priority.gesture():` autour de la lecture d'UN geste du poste (appelé par tools/regen_fast.py seulement, pour une demande de rang 0) : les enfants lancés DANS CE FIL pendant le bloc ont BELOW_NORMAL / nice 10 (`popen_args`) ; si un
    autre geste tient déjà la priorité, ce bloc ne la relève pas (reste BASSE : jamais deux enfants relevés en parallèle) ; rend vrai quand elle est tenue ici. Un fil lancé depuis le bloc ne l'hérite pas."""

    def __enter__(self):
        self.before = raised()      # a `with gesture()` inside a gesture of the same thread: it keeps the flag and gives it back as it found it
        self.mine = _HELD.acquire(blocking=False)
        _HERE.on = self.before or self.mine
        return self.before or self.mine

    def __exit__(self, *exc):
        _HERE.on = self.before
        if self.mine:
            _HELD.release()
        return False


_SLOT = threading.Lock()            # UN seul enfant relevé à la fois parmi les fils d'un pool lancé par un geste (pdf_pool.collect)


def carry():
    """Ce que le fil d'un geste donne aux fils d'un pool qu'il lance (tools/pdf_pool.py, appelé DANS le fil du geste) : vrai quand il tient la priorité relevée ; `adopt(carry())` dans un fil du pool."""
    return raised()


class adopt:
    """`with low_priority.adopt(flag):` dans un fil d'un pool lancé par un geste : relève ce fil, UN SEUL à la fois (verrou non bloquant : les autres gardent la BASSE), le temps du bloc ; sans `flag` (le pool n'est pas celui d'un geste) : rien."""

    def __init__(self, flag):
        self.flag = flag is True

    def __enter__(self):
        self.mine = self.flag and _SLOT.acquire(blocking=False)
        if self.mine:
            _HERE.on = True
        return self.mine

    def __exit__(self, *exc):
        if self.mine:
            _HERE.on = False
            _SLOT.release()
        return False


def raised():
    """Vrai dans le fil d'un geste qui tient la priorité relevée."""
    return getattr(_HERE, 'on', False) is True


def popen_args(kw=None, up=False):
    """Les arguments de subprocess.Popen d'un sous-processus lourd, ceux donnés (`kw`, copiés) complétés de la priorité basse : Windows `creationflags |= IDLE_PRIORITY_CLASS`, ailleurs un `preexec_fn` qui règle `nice`
    (celui qui y est déjà est gardé et appelé d'abord). Se passe en `subprocess.Popen(cmd, **low_priority.popen_args({...}))`. BELOW_NORMAL / nice 10 seulement quand l'appelant le DEMANDE (`up=True`) ET que le fil tient un geste (`gesture`) : OPT-IN (Sécurisation, C6) ; seul pdf_guard._run_child le demande, pour les
    enfants qui lisent le PDF ou calent la carte cliquée ; le navigateur sans fenêtre, les scripts d'aéronefs, la météo, l'OCR… restent BAS dans le fil d'un geste, sans rien changer chez eux."""
    kw = dict(kw or {})
    up = up is True and raised()
    if os.name == 'nt':
        kw['creationflags'] = int(kw.get('creationflags') or 0) | (WIN_CLASS_GESTURE if up else WIN_CLASS)
    else:
        before = kw.get('preexec_fn')

        def lower():
            if before:
                before()
            try:
                os.nice(NICE_GESTURE if up else NICE)
            except OSError:      # pas le droit, ou déjà au plus bas : le sous-processus tourne comme il est
                pass
        kw['preexec_fn'] = lower
    return kw


def lower_self():
    """Abaisse le processus COURANT à la priorité basse (un outil autonome qui tourne longtemps, ou une reconnaissance de caractères lancée dans le processus d'un constructeur) : Windows SetPriorityClass(IDLE_PRIORITY_CLASS),
    ailleurs nice. Rend vrai si c'est fait ; jamais d'exception."""
    try:
        if os.name == 'nt':
            import ctypes
            k = ctypes.windll.kernel32
            k.GetCurrentProcess.restype = ctypes.c_void_p
            k.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint]
            return bool(k.SetPriorityClass(k.GetCurrentProcess(), WIN_CLASS))
        os.nice(NICE)
        return True
    except (OSError, AttributeError, ValueError):
        return False


def cpu_budget():
    """Le nombre de cœurs qu'un travail lourd peut prendre : la MOITIÉ des cœurs (au moins un)."""
    return max(1, (os.cpu_count() or 2) // 2)


def threads_env(env=None):
    """L'environnement (une copie de `env`, ou de celui du lanceur) où les bibliothèques de calcul (OpenMP, OpenBLAS, MKL, ONNX Runtime… : Tesseract, RapidOCR) ne lancent pas plus de fils que `cpu_budget()`."""
    out = dict(os.environ if env is None else env)
    for k in THREAD_VARS:
        out[k] = str(cpu_budget())
    return out
