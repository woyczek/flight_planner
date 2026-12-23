"""La PAIRE du clic sur un terrain (l'ergonome, 23 déc. 2026 : « le sol part en même temps que la VAC et n'attend rien ») : la couche sol
(`ground/fetch`, Overpass) et la lecture des procédures (`proc/eaip-fetch`, le SIA) courent l'une À CÔTÉ de l'autre, au lieu que la
seconde reçoive 409 « occupé » tant que la première tient la place du lanceur.

RÈGLE (accord écrit de BUGS, 23 déc. 2026) :
· SEULEMENT cette paire : deux hôtes différents (Overpass, le SIA), deux dossiers différents (celui du sol, celui du cycle). Jamais deux
  travaux du même verbe ensemble (deux lectures du SIA à la fois, ou deux requêtes Overpass), jamais un troisième travail.
· Un seul à côté à la fois : l'autre place est `Jobs.side`, celle du calcul de route à côté d'une lecture de fond (SOG-0206).
· Tout le reste de la place est inchangé : une AUTRE opération reçoit le 409 d'aujourd'hui, et `running` nomme ce qui tourne, même quand
  le travail de la paire qui reste court sur la place d'à côté. Chaque travail garde sa cadence (MIN_GAP, le départ rendu) et s'annule seul.
· Un geste de la paire ne fait pas céder la lecture d'office de l'autre (elle ne gêne plus).

Hors de tools/regen_jobs.py, qui est à son plafond (cas I65) : ce fichier ne lit de Jobs que `cur` et `side`, sous son verrou."""

import regen_auto  # la clé de la lecture des procédures d'un terrain, écrite une fois

PAIR = frozenset({('ground', 'fetch'), regen_auto.KEY})


def _key(job):
    return (job.data.get('set'), job.data.get('verb'))


def _live(job):
    return job is not None and job.data.get('state') == 'running'


def slot(jobs, key):
    """Sous jobs.lock : la place où ce travail de la paire part À CÔTÉ de l'autre — 'side' (l'autre tient `cur`) ou 'cur' (l'autre court seul
    sur `side`) — ou None quand la paire ne s'applique pas (rien ne tourne, autre verbe, même verbe, ou les deux places tenues)."""
    if key not in PAIR:
        return None
    live = [j for j in (jobs.cur, jobs.side) if _live(j)]
    if len(live) != 1 or _key(live[0]) not in PAIR or _key(live[0]) == key:
        return None
    return 'side' if live[0] is jobs.cur else 'cur'


def holder(jobs):
    """Sous jobs.lock : le travail de la paire qui court SEUL sur la place d'à côté (celui de `cur` a fini), ou None. Il tient la place
    pour toute autre opération, comme s'il était sur `cur`."""
    if _live(jobs.cur):
        return None
    side = jobs.side
    return side if _live(side) and _key(side) in PAIR else None


def blocker(jobs, key):
    """Sous jobs.lock : le travail qui empêche `key` de partir (celui qu'un geste ferait céder, Jobs._yield_auto), ou None. Pour un verbe de la
    paire : le travail du MÊME verbe, où qu'il coure (une lecture d'office des procédures sur la place d'à côté cède au geste comme sur `cur`) ;
    rien quand la paire le laisse partir à côté. Pour tout autre : celui de `cur`, ou le travail de la paire resté seul à côté."""
    if key in PAIR:
        same = [j for j in (jobs.cur, jobs.side) if _live(j) and _key(j) == key]
        if same:
            return same[0]
        if slot(jobs, key) is not None:
            return None
    return jobs.cur if _live(jobs.cur) else holder(jobs)
