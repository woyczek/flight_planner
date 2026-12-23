"""La PORTE par hôte du lanceur (l'ergonome, 23 déc. 2026 : « jamais deux demandes au SIA en même temps » ; accord écrit de BUGS pour
l'accrocher à outbound.opener) : UNE requête à la fois vers un hôte de SERIAL, toutes sources confondues — les pages et les documents de
l'eAIP (proc/eaip-fetch), l'index de l'atlas VAC, la demande HEAD d'une VAC, vfr/fetch, et la carte que la Carte ouvre (chart_cache).

RÈGLE :
· SERIAL vient de la table fermée des hôtes (tools/net_hosts.py), jamais d'un hôte reçu : l'hôte du SIA (www.sia.aviation-civile.gouv.fr).
  Tout autre hôte passe sans porte.
· Une requête TIENT la porte de son départ jusqu'à la fin de sa réponse : le dernier octet lu, la réponse fermée ou oubliée (le ramasse-miettes),
  ou une exception. Une demande HEAD la rend dès sa réponse. Une borne de durée (HOLD_S) la rend de toute façon : un appelant qui ne
  ferme pas sa réponse ne bloque jamais la porte.
· L'ATTENTE est bornée (WAIT_S) : au-delà, `Busy` (une OSError : « occupé », comme aujourd'hui ; ce n'est pas une réponse du site, la
  mémoire par adresse de proc_sia ne la retient pas). Jamais une attente sans borne.
· Le GESTE passe devant : une carte que le pilote ouvre (l'ouvreur de chart_cache, `what='cartes'`, la VAC du terrain cliqué) prend la
  porte avant les documents en attente. Pas de famine : après FIRST_MAX gestes servis de suite, le plus ancien document en attente passe.
· Aucune ré-entrance qui s'attend : un fil qui tient la porte et redemande le même hôte passe sans attendre (il ne lit qu'une réponse à la
  fois) et rend la porte avec la dernière.
· Transparente pour tout le reste : outbound garde l'User-Agent, les lignes de console, les erreurs et les redirections ; net_guard (le réseau
  coupé du lanceur d'essai) agit plus bas, au niveau de la connexion, inchangé.
· LIMITES (Sécurisation) : la porte est celle de l'hôte de DÉPART (urlsplit) ; une requête vers un autre hôte, redirigée vers le SIA, n'est pas
  comptée (les redirections sont bornées par la table de net_hosts). Ce n'est pas un contrôle de sécurité : un hôte voisin n'a pas de porte.
  La ré-entrance va par l'identifiant du fil ; un fil neuf qui reprend l'identifiant d'un fil mort, dont la réponse n'est pas fermée, passe
  sans attendre jusqu'à HOLD_S : borné, bénin.

Bibliothèque standard seulement ; rien ici ne touche le réseau."""
import threading
import time
import urllib.parse
import weakref

WAIT_S = 60.0       # l'attente la plus longue d'une requête avant « occupé » (une page ou un document de l'eAIP : quelques secondes chacun)
HOLD_S = 130.0      # la porte est rendue au plus tard après ce temps (proc_sia.RECEIVE_FILE_SECONDS, 120 s, borne déjà UN fichier)
FIRST_MAX = 3       # gestes servis de suite avant que le plus ancien document en attente passe
STEP_S = 0.25       # le pas où une attente regarde si la porte a été rendue par sa borne de durée


class Busy(OSError):
    """La porte de l'hôte n'a pas été obtenue dans WAIT_S secondes : occupé (rien n'est parti)."""


def _serial():
    import net_hosts      # la table fermée ; lu à la demande (net_hosts n'importe pas outbound au chargement, mais l'ordre des imports ne compte plus)
    return frozenset(net_hosts.BASE_SOURCES.get('enr51', ()))      # le SIA : l'hôte que la table écrit pour lui, une seule fois


class _Gate:
    """La porte d'UN hôte."""

    def __init__(self):
        self.cv = threading.Condition()
        self.owner = None        # (fil, jeton, échéance) de la requête qui tient la porte
        self.depth = 0           # les requêtes du même fil en cours (ré-entrance)
        self.waiting = []        # [(rang, numéro, jeton)] : 0 un geste, 1 le reste
        self.seq = 0
        self.firsts = 0          # gestes servis de suite pendant qu'un document attendait

    def _expired(self):
        return self.owner is not None and time.monotonic() >= self.owner[2]

    def _next(self):
        """Le jeton qui passe : le geste le plus ancien, sauf après FIRST_MAX gestes de suite quand un document attend."""
        if not self.waiting:
            return None
        docs = [w for w in self.waiting if w[0] > 0]
        if docs and self.firsts >= FIRST_MAX:
            return min(docs, key=lambda w: w[1])[2]
        return min(self.waiting)[2]

    def take(self, first):
        """Prend la porte ; rend le jeton à donner à release. `Busy` après WAIT_S."""
        me = threading.get_ident()
        with self.cv:
            if self.owner is not None and self.owner[0] == me and not self._expired():
                self.depth += 1
                return self.owner[1]
            self.seq += 1
            token = object()
            entry = (0 if first else 1, self.seq, token)
            self.waiting.append(entry)
            end = time.monotonic() + WAIT_S
            try:
                while True:
                    if self._expired():
                        self.owner, self.depth = None, 0      # la borne de durée : la porte revient, quoi que fasse celui qui la tenait
                    if self.owner is None and self._next() is token:
                        break
                    left = end - time.monotonic()
                    if left <= 0:
                        raise Busy(f'busy: one request at a time to this host, none free in {int(WAIT_S)} s')
                    self.cv.wait(min(left, STEP_S))
            finally:
                self.waiting.remove(entry)
                self.cv.notify_all()
            docs_wait = any(w[0] > 0 for w in self.waiting)
            self.firsts = self.firsts + 1 if first and docs_wait else 0
            self.owner, self.depth = (me, token, time.monotonic() + HOLD_S), 1
            return token

    def release(self, token):
        """Rend la porte (une fois par prise ; un jeton qui n'est plus celui de la porte — rendue par sa borne de durée — ne fait rien)."""
        with self.cv:
            if self.owner is None or self.owner[1] is not token:
                return
            self.depth -= 1
            if self.depth <= 0:
                self.owner, self.depth = None, 0
                self.cv.notify_all()


_GATES = {}
_MADE = threading.Lock()


def gate_of(url):
    """La porte de l'hôte de cette adresse, ou None (un hôte hors de SERIAL, une adresse illisible)."""
    try:
        host = (urllib.parse.urlsplit(str(url)).hostname or '').lower()
    except ValueError:
        return None
    if host not in _serial():
        return None
    with _MADE:
        return _GATES.setdefault(host, _Gate())


class _Held:
    """Une réponse qui rend la porte à sa fin : le dernier octet lu (read, read1, readline, readlines, readinto, l'itération), close(), la sortie
    d'un `with`, ou son oubli (le ramasse-miettes). Tout le reste est celui de la réponse d'urllib. Sans fin ni fermeture, la porte expire après HOLD_S."""

    def __init__(self, resp, gate, token):
        self._resp, self._gate, self._token, self._done = resp, gate, token, False
        weakref.finalize(self, gate.release, token)      # oubliée sans être fermée : rendue quand même

    def _release(self):
        if not self._done:
            self._done = True
            self._gate.release(self._token)

    def read(self, *a, **k):
        size = a[0] if a else k.get('amt')
        try:
            data = self._resp.read(*a, **k)
        except BaseException:
            self._release()
            raise
        if not data or size is None or size < 0:      # la fin de la réponse, ou toute la réponse d'un coup
            self._release()
        return data

    def _call(self, name, *a, **k):
        """Une lecture de la réponse ; la porte est rendue sur une erreur et à la fin (rien de lu : b'', 0 ou [])."""
        try:
            data = getattr(self._resp, name)(*a, **k)
        except BaseException:
            self._release()
            raise
        if not data:
            self._release()
        return data

    def read1(self, *a, **k):
        return self._call('read1', *a, **k)

    def readline(self, *a, **k):
        return self._call('readline', *a, **k)

    def readinto(self, *a, **k):
        return self._call('readinto', *a, **k)

    def readlines(self, *a, **k):
        try:
            return self._resp.readlines(*a, **k)      # jusqu'à la fin, sauf une borne `hint` : rendue dans les deux cas, la suite se lit sans porte
        finally:
            self._release()

    def close(self):
        try:
            self._resp.close()
        finally:
            self._release()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    def __iter__(self):
        return iter(self.readline, b'')      # ligne à ligne, la porte rendue à la dernière

    def __getattr__(self, name):
        return getattr(self._resp, name)


def open_through(url, method, first, call):
    """`call()` (l'ouverture d'urllib) derrière la porte de l'hôte de `url` : la porte est prise avant, rendue sur exception, à la fin de la
    réponse, ou dès la réponse d'une HEAD. Sans porte pour cet hôte : `call()` tel quel."""
    gate = gate_of(url)
    if gate is None:
        return call()
    token = gate.take(first)
    try:
        resp = call()
    except BaseException:
        gate.release(token)
        raise
    if str(method or '').upper() == 'HEAD':
        gate.release(token)
        return resp
    return _Held(resp, gate, token)
