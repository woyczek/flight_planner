"""Des verrous du lanceur qui disent qui les tient et qui attend (SOG-0916, « Travaux du lanceur »).

SYNC_LOCK (une synchronisation git à la fois) et AERO_LOCK (un téléchargement de données aéronautiques à la fois) BLOQUENT : une seconde demande attend dans son fil,
sans rien montrer. `Watched` est un verrou ordinaire (même interface : `with`, `acquire(blocking, timeout)`, `release`, `locked`) qui, en plus, compte son détenteur et ses
attentes, pour la liste des travaux (tools/jobs_view.py). Il ne change ni l'ordre ni le délai de rien. Ce que la liste en lit : l'âge du détenteur et l'âge de chaque
attente, jamais qui (ni chemin, ni auteur, ni adresse). Bibliothèque standard seulement."""
import threading
import time

_ALL = {}            # nom → Watched, dans l'ordre de création
_SOURCES = {}        # nom → fonction() → { state, age, queued? } | None : un état qui n'est pas un verrou (la passe des types d'aéronefs)


class Watched:
    def __init__(self, name):
        self.name = name
        self._lock = threading.Lock()
        self._guard = threading.Lock()      # protège les deux champs suivants (jamais tenu en attendant le verrou)
        self._since = None                  # heure (monotone) à laquelle le détenteur actuel l'a pris
        self._holder = None                 # ce qu'on sait de celui qui le tient (tag), ou None
        self._waiting = []                  # (heure monotone du début de l'attente, tag) de chaque attente
        _ALL[name] = self

    def acquire(self, blocking=True, timeout=-1, tag=None):
        """tag : { author, screen, paired } validé par l'appelant (jobs_view.who) : ce que la liste dit de celui qui tient ou attend ; jamais un nom d'appareil."""
        if not blocking:
            got = self._lock.acquire(False)
        else:
            w = (time.monotonic(), tag)
            with self._guard:
                self._waiting.append(w)
            try:
                got = self._lock.acquire(True, timeout)
            finally:
                with self._guard:
                    self._waiting.remove(w)
        if got:
            with self._guard:
                self._since, self._holder = time.monotonic(), tag
        return got

    def by(self, tag):
        """`with lock.by(tag):` comme `with lock:`, en disant qui tient et qui attend."""
        return _Tagged(self, tag)

    def release(self):
        with self._guard:
            self._since = self._holder = None
        self._lock.release()

    def locked(self):
        return self._lock.locked()

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *exc):
        self.release()

    def view(self, now=None):
        """{ running: âge du détenteur en secondes | None, who: son tag | None, waiting: [(âge, tag)] de chaque attente, la plus ancienne d'abord } : des nombres et des codes, rien d'autre."""
        now = now if now is not None else time.monotonic()
        with self._guard:
            return {'running': None if self._since is None else max(0, int(now - self._since)), 'who': self._holder,
                    'waiting': sorted(((max(0, int(now - t)), tag) for t, tag in self._waiting), key=lambda x: -x[0])}


class _Tagged:
    def __init__(self, lock, tag):
        self.lock, self.tag = lock, tag

    def __enter__(self):
        self.lock.acquire(tag=self.tag)
        return self.lock

    def __exit__(self, *exc):
        self.lock.release()


def source(name, fn):
    """Déclare un état qui n'est pas un verrou mais qui occupe le lanceur (la passe des types d'aéronefs) : fn() rend { running: âge en secondes | None, queued: nombre } ou None."""
    _SOURCES[name] = fn


def states(now=None):
    """[(nom, { running, waiting, queued? })] des verrous déclarés et des sources déclarées, dans l'ordre de création."""
    out = [(n, w.view(now)) for n, w in _ALL.items()]
    for n, fn in _SOURCES.items():
        try:
            v = fn()
        except Exception:      # une source qui échoue ne fait jamais échouer la liste
            v = None
        if isinstance(v, dict):
            out.append((n, v))
    return out
