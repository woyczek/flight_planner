"""« Arrêter la suite » : la route du poste qui arrête le lanceur sans terminal (formes installées, menu sans fenêtre de console).

Deux routes, UNE seule voie d'arrêt (décision de l'ergonome du 25 déc. 2026, relue par Sécurisation ; l'arrêt des travaux, décision du 26 déc.) :
  · GET  /__setup/stop : ce qui tourne, pour que la page le DISE avant de demander confirmation : le port, la forme (zip, deb, rpm, windows, macos), les travaux en cours
    (genre, âge, classe d'arrêt et conséquence, en CODES de la liste fermée de jobs_view : jamais leurs arguments), les verrous qui tournent, le réseau local ouvert, le relais ouvert ;
  · POST /__setup/stop, corps exactement { "confirm": true } : répond, ferme la connexion, puis arrête (voir _down).
Règles :
  · le POSTE seulement : la route est déclarée public='poste' (l'appareil appairé du réseau local, le relais : 403 avant le gestionnaire) ; le gestionnaire le redit lui-même ;
  · aucun autre corps ne passe (pas de confirm vrai : 400, rien ne s'arrête) ; le lanceur ne refuse jamais le geste (un travail en cours ne le bloque pas : il est DIT, puis coupé) ;
  · le POST ne lit JAMAIS l'état des travaux avant d'arrêter (le GET le lit, par un appelable : un verrou tenu ne doit pas empêcher « arrêtée ») ;
  · aucune commande lancée, aucun chemin dans la réponse ; la console dit l'heure de la demande, jamais d'adresse ;
  · l'ordre de l'arrêt : (1) la sortie de force est armée EN PREMIER (un minuteur : un shutdown ou une attente qui ne rend pas la main ne l'empêche pas), (2) le serveur de l'interface
    cesse d'écouter tout de suite, (3) les travaux sont coupés et attendus, bornés (tools/suite_stop_jobs.py), (4) main() sort (finish) ; la sortie de force vient après la borne.
  · une relance PENDANT l'attente ne donne jamais deux écrivains : l'arrêt pose un repère daté (tools/.stopping.json, échéance de la borne) que le lanceur suivant attend ou dit (wait_previous).
Bibliothèque standard seulement."""
import os
import threading
import time

import safe_json
import state_roots
import suite_stop_jobs

GRACE_S = 15      # secondes laissées, après la borne des travaux, avant la sortie de force
DELAY_S = 0.5      # le temps que la réponse parte avant que le serveur cesse d'écouter
BOUND_S = suite_stop_jobs.BOUND_S
MARK = '.stopping.json'      # le repère de l'arrêt en cours, dans le dossier des petits fichiers du lanceur (state_roots.small_file)
SERVER = {'main': None, 'root': '', 'jobs': lambda: None}      # le serveur de l'interface, la racine de la suite et le fournisseur des travaux : posés par bind() au démarrage
DONE = threading.Event()      # posé quand aucun arrêt n'est en cours ou quand il est fini : main() ne sort qu'une fois posé (finish)
DONE.set()


def bind(server, root, jobs):
    """Le lanceur dit quel serveur arrêter (celui de l'interface, jamais le serveur IPv6 qui sert aussi « localhost »), sa racine et un appelable qui rend les travaux (None tant qu'aucun n'a démarré)."""
    SERVER.update(main=server, root=root, jobs=jobs)


def form(root):
    """Le mot de la forme installée (deb, rpm, windows, macos), 'zip' sans repère ; 'zip' aussi si le repère est refusé (la page dit ce qu'elle sait)."""
    try:
        return state_roots.form(root) or 'zip'
    except state_roots.StateRefused:
        return 'zip'


def info(port, root, jobs, lan, relay):
    """Ce qui tourne, tel que la route le dit (le GET seul l'appelle)."""
    return {'ok': True, 'port': int(port), 'form': form(root), **suite_stop_jobs.view(jobs), 'lan': bool(lan), 'relay': bool(relay)}


def not_here(h):
    """Vrai si la requête n'est pas celle du poste (réseau local ou relais) ; la réponse 403 est alors donnée."""
    if h._relay() or h._lan():
        h._json({'ok': False, 'code': 'poste'}, 403)
        return True
    return False


def route(h, body, say, now):
    """Le gestionnaire des deux verbes (le lanceur n'en écrit qu'un) : GET dit ce que rend `now()` (un appelable : lui seul lit l'état des travaux),
    POST arrête sans jamais l'appeler (l'arrêt ne dépend pas de l'état des travaux : relecture Sécurisation, C1)."""
    return status(h, now) if h.command == 'GET' else stop(h, body, say)


def status(h, now):
    """GET /__setup/stop : ce qui tourne ; `now` : l'appelable qui rend le dict de info(), appelé après le contrôle de provenance."""
    if not_here(h):
        return None
    return h._json(now())


def confirmed(body):
    """Vrai si le corps est exactement { "confirm": true } (lecteur strict : aucun autre champ, aucune autre forme)."""
    value, why = safe_json.loads_strict(body or b'', max(len(body or b''), 1))
    return not why and isinstance(value, dict) and list(value) == ['confirm'] and value['confirm'] is True      # `is True` : 1 == True en Python, et « confirm: 1 » n'est pas une confirmation


def stop(h, body, say, hard_exit=None, delay=DELAY_S, grace=GRACE_S, bound=BOUND_S, settle=None):
    """POST /__setup/stop : répond, puis arrête en fil à part. `hard_exit` : la sortie de force (os._exit, lu à l'appel) ; `settle` : le règlement des travaux (injectés par les cas)."""
    if not_here(h):
        return None
    if not confirmed(body):
        return h._json({'ok': False, 'code': 'confirm'}, 400)
    server = SERVER['main']
    if server is None:
        return h._json({'ok': False, 'code': 'unbound'}, 409)
    h.close_connection = True      # le corps de la réponse part avant l'arrêt ; la connexion ne sert pas deux fois
    DONE.clear()
    mark(SERVER['root'], time.time() + delay + bound + grace)      # avant la réponse : une relance qui suit la réponse trouve déjà le repère
    h._json({'ok': True})
    say(f'  Arrêt demandé par la page ({time.strftime("%H:%M")}).')
    threading.Thread(target=_down, args=(server, SERVER['jobs'], delay, bound, grace, hard_exit or os._exit, settle or suite_stop_jobs.settle),
                     daemon=True, name='suite-stop').start()
    return None


def _down(server, jobs, delay, bound, grace, hard_exit, settle):
    """L'arrêt : la sortie de force est armée EN PREMIER, puis le serveur cesse d'écouter, puis les travaux sont réglés ; main() (finish) sort ensuite.
    Rien de ce qui précède ne peut empêcher la sortie de force, ni main() de sortir (finally)."""
    def forced(code):
        unmark(SERVER['root'])
        hard_exit(code)
    timer = threading.Timer(delay + bound + grace, forced, (0,))
    timer.daemon = True
    timer.start()
    try:
        time.sleep(delay)
        try:
            server.shutdown()
        except Exception:
            pass
        try:
            settle(jobs(), time.monotonic() + bound)
        except Exception:
            pass
    finally:
        unmark(SERVER['root'])
        DONE.set()


def finish():
    """main() la rend à la sortie du serveur : si un arrêt est en cours, attend qu'il soit réglé (la sortie de force le borne) ; rend le code de sortie 0."""
    DONE.wait(DELAY_S + BOUND_S + GRACE_S + 5)
    return 0


def mark_path(root):
    return state_roots.small_file(root, MARK)


def mark(root, until):
    """Le repère de l'arrêt en cours : { until : l'échéance, en secondes de l'horloge civile } ; un échec d'écriture n'empêche pas l'arrêt."""
    try:
        state_roots.write_secret_json(mark_path(root), {'until': int(until)})
    except Exception:
        pass


def unmark(root):
    """Le repère est retiré (l'arrêt est réglé ou forcé)."""
    try:
        os.remove(mark_path(root))
    except OSError:
        pass


def wait_previous(root, say, clock=time.time, sleep=time.sleep):
    """Au démarrage du lanceur : un arrêt en cours (repère daté) est attendu jusqu'à son échéance, DIT à la console ; un repère périmé, illisible ou d'une forme inconnue est ignoré
    et retiré. Rend le nombre de secondes attendues (le cas dit : une relance ne donne jamais deux écrivains)."""
    path = mark_path(root)
    value, why = safe_json.read(path, 256)
    until = value.get('until') if not why and isinstance(value, dict) and list(value) == ['until'] else None
    if not isinstance(until, int) or isinstance(until, bool):
        if why != 'missing':
            unmark(root)
        return 0
    waited, said = 0, False
    while clock() < until and os.path.exists(path):
        if not said:
            say('  La suite précédente finit de s\'arrêter (écritures en cours) : attente de {0} s au plus.'.format(max(1, int(until - clock()))))
            said = True
        sleep(1)
        waited += 1
    unmark(root)
    return waited
