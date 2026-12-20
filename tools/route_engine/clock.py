"""L'horloge d'un calcul de route : la seule porte vers l'instant du vol, et ce que le calcul a appris du temps.

Pourquoi : le cache des résultats (results_cache.py) gardait la minute de la demande dans sa clé ; une minute plus tard, la même demande
était recalculée. Le résultat ne change pourtant qu'au prochain changement d'état d'une règle à condition horaire CONSULTÉE (appliquée ou
non), du cycle ou des routes NAT. Chaque site qui juge le temps le dit ici ; le calcul en tire sa fenêtre [instant, borne[.

Trois façons de le dire :
- slack(écart) : le départ peut glisser de cet écart sans que ce jugement change (un horaire jugé sur les instants de passage) ;
- until(instant) : ce jugement change à cet instant absolu (une date de validité, un cycle, la fin du jour) ;
- unknown(raison) : ce jugement ne sait pas dire sa borne ; la fenêtre du résultat entier est inconnue, la clé garde la minute.

Un cache en mémoire sur le chemin du calcul garde, avec ce qu'il garde, l'horizon de sa construction (record) et le rejoue à chaque
service (replay) : sans cela, le second calcul ne verrait pas les règles que le premier a consultées.

Hors d'un calcul, lire l'instant (now) lève OutsideComputation ; une borne dite hors calcul ne va qu'aux horizons ouverts (record).
Bibliothèque standard seule."""
import contextlib
import contextvars
import datetime as dt
import re

DAY = dt.timedelta(days=1)

_CLOCK = contextvars.ContextVar('route_engine_clock', default=None)

_FRAMES = contextvars.ContextVar('route_engine_horizons', default=())      # les horizons ouverts : le calcul, puis chaque cache qui se construit

PAIR = re.compile(r'(\d\d):(\d\d)-(\d\d):(\d\d)')


class OutsideComputation(RuntimeError):
    """L'instant du vol est lu hors d'un calcul (aucune horloge posée) : jamais une valeur par défaut silencieuse."""


class Horizon:
    """Ce qu'un travail a appris du temps : `slack` (timedelta ou None), `limit` (datetime naïf UTC ou None), `unknown` (raison ou None)."""

    __slots__ = ('slack', 'limit', 'unknown')

    def __init__(self):
        self.slack = None
        self.limit = None
        self.unknown = None

    def note_slack(self, d):
        if self.slack is None or d < self.slack:
            self.slack = d

    def note_limit(self, t):
        if self.limit is None or t < self.limit:
            self.limit = t

    def note_unknown(self, why):
        if self.unknown is None:
            self.unknown = str(why)

    def absorb(self, other):
        if other.slack is not None:
            self.note_slack(other.slack)
        if other.limit is not None:
            self.note_limit(other.limit)
        if other.unknown is not None:
            self.note_unknown(other.unknown)


class Clock:
    """L'horloge d'UN calcul : `instant` (le départ, datetime naïf UTC) et `horizon`, ce que le calcul entier a appris du temps."""

    def __init__(self, instant):
        if not isinstance(instant, dt.datetime) or instant.tzinfo is not None:
            raise ValueError('instant : un datetime naïf (UTC)')
        self.instant = instant
        self.horizon = Horizon()

    def until(self):
        """La borne du résultat (datetime naïf UTC), ou None si la fenêtre est inconnue ou si rien n'a été consulté."""
        h = self.horizon
        if h.unknown is not None:
            return None
        ends = [x for x in (h.limit, self.instant + h.slack if h.slack is not None else None) if x is not None]
        return min(ends) if ends else None


@contextlib.contextmanager
def computing(instant):
    """Pose l'horloge le temps d'un calcul (plan.compute) ; un calcul imbriqué garde l'horloge déjà posée."""
    if _CLOCK.get() is not None:
        yield _CLOCK.get()
        return
    c = Clock(instant)
    token = _CLOCK.set(c)
    frames = _FRAMES.set(_FRAMES.get() + (c.horizon,))
    try:
        yield c
    finally:
        _FRAMES.reset(frames)
        _CLOCK.reset(token)


def current():
    return _CLOCK.get()


def now():
    """L'instant du vol (datetime naïf UTC) ; hors d'un calcul : OutsideComputation."""
    c = _CLOCK.get()
    if c is None:
        raise OutsideComputation("l'instant du vol est lu hors d'un calcul de route")
    return c.instant


def slack(d):
    """Le jugement en cours tient tant que le départ glisse de moins que `d` (timedelta, ≥ 0). None : une borne qu'on ne sait pas
    dire (un horaire que window_slack ne lit pas) rend la fenêtre inconnue ; jamais une erreur du calcul."""
    if d is None:
        unknown('un horaire jugé dont la borne ne se lit pas')
        return
    if d < dt.timedelta(0):
        d = dt.timedelta(0)
    for f in _FRAMES.get():
        f.note_slack(d)


def until(t):
    """Le jugement en cours change à l'instant `t` (datetime ou date ; naïf UTC)."""
    if not isinstance(t, dt.datetime):
        t = dt.datetime.combine(t, dt.time())
    if t.tzinfo is not None:
        t = t.astimezone(dt.timezone.utc).replace(tzinfo=None)
    for f in _FRAMES.get():
        f.note_limit(t)


def unknown(why):
    """Le jugement en cours ne sait pas dire sa borne : la fenêtre du résultat entier est inconnue."""
    for f in _FRAMES.get():
        f.note_unknown(why)


@contextlib.contextmanager
def record():
    """Ouvre un horizon de plus (la construction d'une entrée de cache) : il reçoit tout ce qui est appris dedans, et les horizons
    déjà ouverts aussi. Il s'ouvre aussi hors d'un calcul : une entrée faite hors calcul et servie dans un calcul rejoue ce qu'elle a vu."""
    h = Horizon()
    token = _FRAMES.set(_FRAMES.get() + (h,))
    try:
        yield h
    finally:
        _FRAMES.reset(token)


def open_horizon():
    """Ouvre un horizon sans bloc `with` (une construction longue qui garde plusieurs entrées) ; le fermer par close_horizon, et
    l'appelant remet la pile par mark / restore si une exception passe."""
    h = Horizon()
    _FRAMES.set(_FRAMES.get() + (h,))
    return h


def close_horizon(h):
    _FRAMES.set(tuple(f for f in _FRAMES.get() if f is not h))


def mark():
    return _FRAMES.get()


def restore(m):
    _FRAMES.set(m)


def replay(h):
    """Rejoue sur l'horloge courante l'horizon gardé avec une entrée de cache servie."""
    if h is None:
        unknown('entrée de cache sans horizon')
        return
    if h.slack is not None:
        slack(h.slack)
    if h.limit is not None:
        until(h.limit)
    if h.unknown is not None:
        unknown(h.unknown)


def window_slack(text, instants):
    """L'écart (timedelta) dont les `instants` (datetime naïfs) peuvent glisser avant qu'un horaire « HH:MM-HH:MM » change d'état pour
    l'un d'eux, ou None si l'horaire n'est pas de cette forme. Une borne qui tombe pile sur un instant est déjà franchie : les deux juges
    (rad_flight.active_during : début < fin de fenêtre, fin ≥ début de fenêtre ; fra.time_ok : a ≤ t < b) y donnent déjà l'état d'après ;
    elle revient un jour plus tard."""
    m = PAIR.fullmatch(re.sub(r'\s', '', str(text)))      # tout blanc retiré (tabulation, espace insécable, U+202F) : les juges les lisent
    if not m:
        return None
    marks = (int(m[1]) * 60 + int(m[2]), int(m[3]) * 60 + int(m[4]))
    best = None
    for t in instants:
        minute = t.hour * 60 + t.minute + (t.second + t.microsecond / 1e6) / 60
        for b in marks:
            d = (b - minute) % 1440 or 1440
            if best is None or d < best:
                best = d
    return dt.timedelta(minutes=best)
