"""Le RAD d'EUROCONTROL pris SANS geste, au besoin d'un vol (décision d'hôte A-bis, 23 déc. 2026) — chargé par regen_jobs.load_verbs().

  · `route/rad-take` { dep, arr, fl, rules, date } (arguments FERMÉS) : le lanceur juge les faits du vol AVANT tout réseau, DANS CET ORDRE : rules != 'V' (pas un vol à vue) ; fl >= 195 ; le départ ou l'arrivée dans les États du RAD (les préfixes de
    `route_engine.rad_flight.ZONE_PREFIXES`, lus là, jamais recopiés) ; la date dans le cycle en vigueur ou le suivant ; puis les classeurs : un fichier `data/local/rad/rad_<cycle>.json.gz` du cycle de la date (lu au NOM, un début de cycle) = ZÉRO requête.
    Sinon UNE archive (tools/aero_fetch.py rad_archive : mémoire du cycle, jamais plus d'une requête par adresse et par cycle), puis sa lecture par le lecteur (`reader`, plus bas : `read_book`, qui appelle tools/rad_archive.py ; faute de lecteur : le code `reader`).
    Le transfert tient sous `job.shield()` : une cession (un geste du pilote) ne jette pas les octets en vol, elle attend la fin de l'écriture.
    Le résultat ne porte que des CODES FERMÉS (aucune phrase : les mots sont ceux de l'écran) : { ok: True, state, reason, status, slot?, cycle? } avec
    state ∈ held | read | unchanged | queued | running | refused | failed | not-needed | out-of-range ;
    reason ∈ http (et alors `status`, un entier de 100 à 599) | network | too-large | too-slow | format | archive | no-book | cycle | shape | write | child | reader (ou None).
    Un texte d'exception ou un chemin n'arrive jamais à la page : le détail va au journal du travail (nettoyé).
  · `route/rad-state` { } (LECTURE, PARALLEL : ni réseau, ni enfant, rien d'écrit) : ce que le poste sait : { ok, cycle (la date AAAA-MM-JJ du plus récent classeur `rad_*.json.gz`, jamais un chemin ni un nom de fichier ; None sans classeur), current (le cycle en vigueur), held: [dates des classeurs tenus], archive: { current, next }, slots: { current | next: { state, reason, status } }, state }.
    `state` : running quand `route/rad-take` tient la place, sinon le code de l'emplacement du cycle en vigueur d'après la mémoire de la prise (None : rien demandé ce cycle).

Le lecteur (tools/rad_archive.py, à AeroDB) n'est PAS importé au chargement de ce fichier : `reader` est un point d'injection, branché sur `read_book`, qui l'importe À LA DEMANDE (le lanceur n'importe jamais un lecteur au démarrage) ; un cas ou l'appelant le remplace par une fonction
`reader(data, slot) -> { ok: bool, reason?: code, read?: bool }` (None : le code `reader`). `read_book` lit l'archive gardée de l'emplacement (`aero_fetch.RAD_RELS`) pour le cycle DE L'EMPLACEMENT (le cycle en vigueur pour `current`, le suivant pour `next`), `rad_archive.read_archive(archive, cycle, data)`, et traduit sa réponse :
    read → ok, read ; unchanged → ok, pas read ; failed + une raison de REASONS → cette raison (celles du lecteur y sont toutes) ; toute autre réponse → `reader`.
Python : bibliothèque standard.
"""
import datetime
import os
import re
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import regen_jobs  # noqa: E402  (le bouclier du travail, la garde de la file)

STATES = ('held', 'read', 'unchanged', 'queued', 'running', 'refused', 'failed', 'not-needed', 'out-of-range')
REASONS = ('http', 'network', 'too-large', 'too-slow', 'format', 'archive', 'no-book', 'cycle', 'shape', 'write', 'child', 'reader')
FL_MIN = 195      # le seuil du lanceur : en dessous, le RAD ne s'applique pas à ce vol
BOOKS = ('local', 'rad')      # le dossier des classeurs du poste (data/local/rad/) : UN fichier par cycle, `rad_<AAAA-MM-JJ du cycle>.json.gz`, lu au NOM (rien n'est ouvert, aucun index n'est lu) ; même règle que le lot route (route.py `_cycle_files`)
BOOK_FILE = re.compile(r'rad_([0-9]{4}-[0-9]{2}-[0-9]{2})\.json\.gz')
MAX_BOOK_FILES = 256      # le dossier est celui d'un poste : jamais parcouru au-delà de ce nombre d'entrées
ISO = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')      # chiffres ASCII seulement (« \d » accepte aussi les chiffres d'autres écritures)
CODE = re.compile(r'[A-Z]{1,4}')


def slot_cycle(slot, today=None):
    """Le cycle (AAAA-MM-JJ) de l'archive d'un emplacement : le cycle en vigueur pour `current`, le suivant pour `next` (ce n'est pas le `cycle` que rend aero_fetch.rad_archive : celui-là est le cycle en vigueur dans les deux cas)."""
    import aero_cycles
    cur = aero_cycles.airac_start(today)
    return cur if slot == 'current' else aero_cycles.airac_start(datetime.date.fromisoformat(cur) + datetime.timedelta(days=28))


def read_book(data, slot):
    """Le lecteur par défaut : tools/rad_archive.py, importé ICI, à la demande. Rend { ok, read } ou { ok: False, reason } (des codes de REASONS)."""
    try:
        import aero_fetch
        import rad_archive
    except ImportError:
        return {'ok': False, 'reason': 'reader'}      # le paquet ne porte pas le lecteur : l'archive est gardée
    got = rad_archive.read_archive(os.path.join(data, *aero_fetch.RAD_RELS[aero_fetch.RAD_SLOTS.index(slot)].split('/')), slot_cycle(slot), data)
    st = got.get('state') if isinstance(got, dict) else None
    if st in ('read', 'unchanged'):
        return {'ok': True, 'read': st == 'read'}
    return {'ok': False, 'reason': got.get('reason') if st == 'failed' and got.get('reason') in REASONS else 'reader'}


reader = read_book      # le point d'injection du lecteur : reader(data, slot) -> { ok: bool, read?: bool, reason?: un code de REASONS } ; None : pas de lecteur


def answer(state, reason=None, status=None, **more):
    """La réponse, des codes seulement : un état ou une raison hors des listes fermées est une erreur de programmation (jamais rendue à la page)."""
    if state not in STATES or (reason is not None and reason not in REASONS) or (status is not None and (reason != 'http' or type(status) is not int or not 100 <= status <= 599)):
        raise ValueError('code hors des listes fermées')
    return {'ok': True, 'state': state, 'reason': reason, 'status': status, **more}


def _day(v):
    if not isinstance(v, str) or not ISO.fullmatch(v):
        return None
    try:
        return datetime.date.fromisoformat(v)
    except ValueError:
        return None


def check_take(a):
    """Contrôle d'arguments (→ 400 si None) : EXACTEMENT { dep, arr, fl, rules, date } ; dep et arr : un code OACI en majuscules, 4 lettres au plus ; fl : un entier de 0 à 600 ; rules : « V » ou « I » ; date : AAAA-MM-JJ."""
    if not isinstance(a, dict) or set(a) != {'dep', 'arr', 'fl', 'rules', 'date'}:
        return None
    if not all(isinstance(a[k], str) and CODE.fullmatch(a[k]) for k in ('dep', 'arr')) or type(a['fl']) is not int or not 0 <= a['fl'] <= 600 or a['rules'] not in ('V', 'I') or _day(a['date']) is None:
        return None
    return {k: a[k] for k in ('dep', 'arr', 'fl', 'rules', 'date')}


def check_state(a):
    return {} if a == {} else None


def zone_prefixes():
    """Les préfixes OACI des États du RAD : les valeurs de `ZONE_PREFIXES` du moteur (route_engine/rad_flight.py), lues au moment du jugement."""
    from route_engine import rad_flight
    return {p for v in rad_flight.ZONE_PREFIXES.values() for p in v}


def held_cycles(data):
    """Les cycles dont un classeur est TENU, lus aux NOMS des fichiers de data/local/rad/ (balayage borné à MAX_BOOK_FILES entrées) : un fichier ordinaire (ni lien ni dossier) nommé `rad_<AAAA-MM-JJ>.json.gz` dont la date est bien le début d'un cycle AIRAC et dont la taille n'est pas nulle (une taille, rien d'ouvert : un fichier vide est une écriture interrompue) ;
    un nom qui ment (une date qui n'est pas un début de cycle, des chiffres d'une autre écriture), un autre sorte (`fra_…`), un autre suffixe : ignorés. Aucun index n'est lu, aucun fichier ouvert (l'ancien data/route/rad.json.gz non plus : il faudrait l'ouvrir pour savoir ce qu'il couvre, c'est la lecture du lot route)."""
    import aero_cycles
    out = set()
    try:
        with os.scandir(os.path.join(data, *BOOKS)) as it:
            for n, e in enumerate(it):
                if n >= MAX_BOOK_FILES:
                    break
                m = BOOK_FILE.fullmatch(e.name)
                if m and _day(m.group(1)) is not None and aero_cycles.airac_start(m.group(1)) == m.group(1) and e.is_file(follow_symlinks=False) and not e.is_symlink() and regen_jobs.entry_size(e) > 0:      # une taille nulle : une écriture interrompue, pas un classeur
                    out.add(m.group(1))
    except OSError:
        pass
    return out


def judge(a, data, today=None):
    """Le jugement des faits d'un vol, AVANT tout réseau : la réponse (des codes) quand il n'y a rien à demander, None quand l'archive du cycle de la date doit être prise. Pur : il ne lit que les noms du dossier des classeurs, n'écrit rien."""
    import aero_cycles
    if a['rules'] == 'V' or a['fl'] < FL_MIN:
        return answer('not-needed')
    prefixes = zone_prefixes()
    if not any(a[k][:2] in prefixes for k in ('dep', 'arr')):
        return answer('not-needed')
    cycle = aero_cycles.airac_start(today)
    want = aero_cycles.airac_start(a['date'])
    if want not in (cycle, aero_cycles.airac_start(datetime.date.fromisoformat(cycle) + datetime.timedelta(days=28))):
        return answer('out-of-range')
    if want in held_cycles(data):
        return answer('held', cycle=want)
    return None


def take(job, a, ctx):
    """route/rad-take : voir l'en-tête. Le jugement d'abord (aucun réseau), puis UNE archive sous le bouclier, puis le lecteur."""
    import aero_fetch
    data = ctx['data']
    said = judge(a, data)
    if said is not None:
        return said
    job.step('rad', 0, 2, 'steps')
    with regen_jobs.shielded(job):      # une cession n'interrompt pas le transfert ni l'écriture : elle attend leur fin
        got = aero_fetch.rad_archive(data, a['date'])
    where = {'slot': got['slot'], 'cycle': got['cycle']}
    job.log(f"rad : {got['state']} {got['reason'] or ''} {got['status'] or ''} ({got['requests']} requête)")      # des codes seulement
    if got['state'] in ('refused', 'failed'):
        return answer(got['state'], got['reason'] if got['reason'] in REASONS else 'format', got['status'] if got['reason'] == 'http' else None, **where)
    if job.cancelled():      # cédé après le transfert : les octets sont là, la mémoire dit qu'ils sont pris ; la reprise lit sans redemander
        return {'ok': False, 'reason': 'cancelled'}
    fn = reader
    if fn is None:
        return answer('failed', 'reader', **where)      # faute de lecteur : l'archive est gardée, rien n'est jeté
    job.step('rad', 1, 2, 'steps')
    try:
        res = fn(data, got['slot'])
    except Exception as e:  # noqa: BLE001  (le lecteur est un code d'un autre : son échec est un code, jamais une exception du lanceur)
        job.log(f'rad : lecteur : {type(e).__name__}')
        return answer('failed', 'child', **where)
    if not isinstance(res, dict):
        return answer('failed', 'reader', **where)
    if res.get('ok') is True:
        read = res.get('read')      # `read: True` : le lecteur dit qu'il a lu l'archive (une reprise après une cession : les octets étaient déjà là) ; `False` : il n'avait rien à lire ; absent : les octets pris ce coup-ci sont lus
        return answer('read' if read is True or (read is None and got['state'] == 'taken') else 'unchanged', **where)
    return answer('failed', res.get('reason') if res.get('reason') in REASONS else 'reader', **where)


def state(job, a, ctx):
    """route/rad-state : ce que le poste sait, par la mémoire de la prise et les noms des classeurs ; aucune requête, aucun enfant, rien d'écrit."""
    import aero_cycles
    import aero_fetch
    data = ctx['data']
    current = aero_cycles.airac_start()
    held = sorted(held_cycles(data))
    slots = aero_fetch.rad_remembered(data)
    running = ctx.get('running')
    busy = running() if callable(running) else None
    here = {s: os.path.isfile(os.path.join(data, *rel.split('/'))) for s, rel in zip(aero_fetch.RAD_SLOTS, aero_fetch.RAD_RELS)}
    now = slots.get('current')
    return {'ok': True, 'cycle': held[-1] if held else None, 'current': current, 'held': held, 'archive': here, 'slots': slots,
            'state': 'running' if isinstance(busy, dict) and (busy.get('set'), busy.get('verb')) == ('route', 'rad-take') else (now or {}).get('state')}


VERBS = {('route', 'rad-take'): (take, check_take), ('route', 'rad-state'): (state, check_state)}
