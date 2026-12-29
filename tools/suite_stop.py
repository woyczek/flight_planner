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
  · l'ordre de l'arrêt : (1) la sortie de force est armée EN PREMIER (un minuteur : un shutdown ou une attente qui ne rend pas la main ne l'empêche pas), (2) plus aucun départ (travaux, passages de
    synchronisation), (3) TOUS les serveurs cessent d'écouter tout de suite (l'interface, ::1, le réseau local, le relais), (4) les travaux sont coupés et attendus, bornés (tools/suite_stop_jobs.py) ;
    une synchronisation en cours est attendue jusqu'à sa propre borne (sync_bound : jamais un git orphelin) et la sortie de force vient alors après CELLE-là, (5) main() sort (finish).
  · une relance PENDANT l'attente ne donne jamais deux écrivains : l'arrêt pose un repère daté (tools/.stopping.json, échéance de la borne, `lock` : 'sync' quand c'est une synchronisation) que le lanceur
    suivant attend ou dit (wait_previous) ; un repère trop lointain pour être vrai (plus que la plus longue attente permise) est ignoré, retiré et dit.
Bibliothèque standard seulement."""
import os
import threading
import time

import safe_json
import state_roots
import suite_stop_jobs
import suite_stop_wait

GRACE_S = 15      # secondes laissées, après la borne des travaux, avant la sortie de force
DELAY_S = 0.5      # le temps que la réponse parte avant que le serveur cesse d'écouter
BOUND_S = suite_stop_jobs.BOUND_S
MARK = '.stopping.json'      # le repère de l'arrêt en cours, dans le dossier des petits fichiers du lanceur (state_roots.small_file)
SERVER = {'main': None, 'root': '', 'jobs': lambda: None, 'others': lambda: [], 'more': []}      # le serveur de l'interface, la racine, le fournisseur des travaux, celui des autres serveurs (réseau local, relais) : posés par bind() ; 'more' : ceux que also() ajoute (::1)
SHORT_WAIT_S = DELAY_S + suite_stop_jobs.BOUND_S + GRACE_S + 5      # la plus longue attente d'un arrêt SANS synchronisation, marge comprise
MAX_WAIT_S = DELAY_S + suite_stop_jobs.SYNC_BOUND_S + GRACE_S + 5      # la plus longue attente d'un arrêt, sortie de force et marge comprises : un repère plus lointain n'est pas un vrai repère
ARMED = []      # TOUS les minuteurs de sortie de force d'un arrêt (le premier, le long d'une synchronisation, ceux que _forced_sync réarme) : en production ils restent armés jusqu'à la sortie réelle du processus (c'est le filet de main(), réglage fini ou non) ; seul un cas les annule, par disarm()
DONE = threading.Event()      # posé quand aucun arrêt n'est en cours ou quand il est fini : main() ne sort qu'une fois posé (finish)
DONE.set()


def bind(server, root, jobs, others=lambda: []):
    """Le lanceur dit quel serveur arrête main() (celui de l'interface), sa racine, un appelable qui rend les travaux (None tant qu'aucun n'a démarré) et un appelable qui rend les
    autres serveurs à fermer (réseau local, relais : ils changent pendant la vie du lanceur)."""
    SERVER.update(main=server, root=root, jobs=jobs, others=others, more=[])


def also(server):
    """Un serveur de plus à fermer avec les autres (le serveur ::1 : « localhost » y mène d'abord sous Windows et il sert les mêmes routes du poste)."""
    SERVER['more'].append(server)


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
    if not mark(SERVER['root'], time.time() + delay + bound + grace):      # avant la réponse : une relance qui suit la réponse trouve déjà le repère
        say('  Repère d’arrêt non écrit : une relance trop tôt peut précéder la fin de l’arrêt.')      # jamais un refus du geste : la limite est dite
    h._json({'ok': True})
    say(f'  Arrêt demandé par la page ({time.strftime("%H:%M")}).')
    threading.Thread(target=_down, args=(server, SERVER['jobs'], delay, bound, grace, hard_exit or os._exit, settle or suite_stop_jobs.settle, say),
                     daemon=True, name='suite-stop').start()
    return None


def _stop_all(server, jobs):
    """Tous les serveurs cessent d'écouter (chacun dans son fil, borné : un shutdown qui ne rend pas la main n'arrête pas les autres) ; une exception ne sort pas."""
    try:
        servers = [server, *SERVER['more'], *SERVER['others']()]
    except Exception:
        servers = [server, *SERVER['more']]
    for srv in servers:
        if srv is not None:
            suite_stop_jobs.bounded(srv.shutdown, 2)


def _down(server, jobs, delay, bound, grace, hard_exit, settle, say=lambda text: None):
    """L'arrêt : la sortie de force est armée EN PREMIER, puis plus aucun départ, puis tous les serveurs cessent d'écouter, puis les travaux sont réglés (une synchronisation en cours est attendue
    jusqu'à sa propre borne, et la sortie de force, le repère et l'attente de main() la suivent) ; main() (finish) sort ensuite. Rien de ce qui précède ne peut empêcher la sortie de force, ni main() de sortir."""
    def forced(code):
        unmark(SERVER['root'])
        hard_exit(code)
    timer = threading.Timer(delay + bound + grace, forced, (0,))
    timer.daemon = True
    ARMED.append(timer)
    timer.start()
    try:
        try:
            suite_stop_jobs.hold(jobs())      # avant tout délai : un départ ne passe pas pendant la demi-seconde où la réponse part
        except Exception:
            pass
        time.sleep(delay)
        _stop_all(server, jobs)
        long = suite_stop_jobs.sync_running()
        wait = suite_stop_jobs.sync_bound() if long else 0      # ce qui reste à la commande git en cours, plus une commande de plus : 120 s ordinaire, 1800 s un clone seulement
        ceiling = time.monotonic() + suite_stop_jobs.SYNC_BOUND_S + grace      # jamais plus, quoi qu'enchaîne le porteur du verrou
        if long:      # une synchronisation : sa commande en cours finit, la sortie de force et le repère portent SA borne ; le nouveau minuteur est armé AVANT que l'ancien soit retiré
            longer = _arm(delay + wait + grace, hard_exit, say, grace, ceiling)
            timer.cancel()
            if not mark(SERVER['root'], time.time() + wait + grace, 'sync'):      # le premier repère (court) reste : dire la limite, jamais un refus
                say('  Repère d’arrêt non réécrit : une relance trop tôt peut précéder la fin de la synchronisation.')
        try:
            settle(jobs(), time.monotonic() + bound, time.monotonic() + wait if long else None, ceiling=ceiling)
        except Exception:
            pass
    finally:
        unmark(SERVER['root'])
        DONE.set()


def _arm(delay, hard_exit, say, grace, ceiling):
    """Arme une sortie de force qui attend une synchronisation (_forced_sync) et la range dans ARMED pour que l'arrêt réglé puisse l'annuler."""
    timer = threading.Timer(delay, _forced_sync, (hard_exit, say, grace, ceiling))
    timer.daemon = True
    ARMED.append(timer)
    timer.start()
    return timer


def disarm():
    """Annule tous les minuteurs de ARMED et vide la liste. JAMAIS appelée par l'arrêt lui-même : sa sortie de force reste armée jusqu'à la mort du processus (main() peut ne pas sortir : un fil non démon). Seul un cas l'appelle, à la fin d'une scène qui a laissé des minuteurs (K3213, K3214, K3230)."""
    while ARMED:
        ARMED.pop().cancel()


def _forced_sync(hard_exit, say, grace, ceiling):
    """La sortie de force d'un arrêt qui attend une synchronisation, à l'échéance estimée (« left + une commande » est une estimation honnête, pas une promesse) : tant que le verrou tient ET qu'une
    commande git déclarée vit (data_sync.left), un porteur qui enchaîne plusieurs commandes n'est pas coupé au milieu : on rearme jusqu'à sa fin, repère réécrit à la nouvelle date, jamais au-delà du
    plafond (SYNC_BOUND_S) ; au plafond, avec une commande encore vivante, la sortie vient quand même et le dit."""
    left, now = suite_stop_jobs.alive(), time.monotonic()
    if left > 0 and now < ceiling and suite_stop_jobs.sync_running():
        again = min(left + grace, ceiling - now)
        _arm(again, hard_exit, say, grace, ceiling)
        mark(SERVER['root'], time.time() + again, 'sync')
        return
    if left > 0 and suite_stop_jobs.sync_running():
        say('  Plafond de l’attente atteint avec une commande git encore en cours : sortie de force.')
    unmark(SERVER['root'])
    hard_exit(0)


def finish():
    """main() la rend à la sortie du serveur : si un arrêt est en cours, attend qu'il soit réglé (la sortie de force le borne) ; rend le code de sortie 0."""
    DONE.wait(MAX_WAIT_S)
    return 0


def mark_path(root):
    return state_roots.small_file(root, MARK)


def mark(root, until, lock=''):
    """Le repère de l'arrêt en cours : { until : l'échéance (secondes de l'horloge civile), lock : 'sync' si c'est une synchronisation qu'on attend } ; rend faux si l'écriture échoue (l'arrêt a lieu quand même) ; sans racine (aucun arrêt lié à une suite), rien n'est écrit : le chemin relatif irait dans le dossier courant."""
    if not root:
        return False
    try:
        state_roots.write_secret_json(mark_path(root), {'until': int(until), **({'lock': lock} if lock else {})})
        return True
    except Exception:
        return False


def unmark(root):
    """Le repère est retiré (l'arrêt est réglé ou forcé) ; sans racine, rien n'est retiré."""
    if not root:
        return
    try:
        os.remove(mark_path(root))
    except OSError:
        pass


def wait_previous(root, say, clock=time.time, sleep=time.sleep, port=0, state='', probe=None):
    """Au démarrage du lanceur : un arrêt en cours (repère daté) est attendu jusqu'à son échéance, DIT à la console (« une synchronisation » quand le repère le dit) ; un repère d'une forme
    inconnue, périmé, ou DONT L'ÉCHÉANCE EST PLUS LOINTAINE QUE LA PLUS LONGUE ATTENTE PERMISE (MAX_WAIT_S : planté ou corrompu, il bloquerait le démarrage pour des années) est ignoré, retiré
    et, s'il est trop lointain, dit. Rend le nombre de secondes attendues (une relance ne donne jamais deux écrivains)."""
    path = mark_path(root)
    value, why = safe_json.read(path, 256)
    keys = sorted(value) if not why and isinstance(value, dict) else []
    until = value.get('until') if keys in (['until'], ['lock', 'until']) and value.get('lock', 'sync') == 'sync' else None
    if not isinstance(until, int) or isinstance(until, bool):
        if why != 'missing':
            unmark(root)
        return 0
    if until - clock() > (MAX_WAIT_S if value.get('lock') == 'sync' else SHORT_WAIT_S):      # sans « sync », un repère ne promet jamais plus que la sortie de force des travaux (Sécurisation C3)
        say('  Repère d’arrêt ignoré (échéance trop lointaine) : retiré.')
        unmark(root)
        return 0
    if port and probe is not None and probe(port):      # le petit serveur d'attente d'un autre lanceur répond déjà (W2) : main() ouvre sa page et sort, sans un troisième lanceur
        return 0
    kind = 'sync' if value.get('lock') == 'sync' else 'writes'
    waiting = suite_stop_wait.start(port, state, lambda: max(1, int(until - clock())), lambda: kind) if port and probe is not None else []      # la page d'attente (W1-W6) : fermée avant que le vrai serveur prenne le port
    waited, said = 0, False
    try:
        while clock() < until and os.path.exists(path):
            if not said:
                what = 'une synchronisation' if kind == 'sync' else 'des écritures'
                say('  La suite précédente finit de s\'arrêter ({0} en cours) : attente de {1} s au plus.'.format(what, max(1, int(until - clock()))))
                said = True
            sleep(1)
            waited += 1
    finally:
        suite_stop_wait.stop(waiting)
    unmark(root)
    return waited
