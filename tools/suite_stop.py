"""« Arrêter la suite » : la route du poste qui arrête le lanceur sans terminal (formes installées, menu sans fenêtre de console).

Deux routes, UNE seule voie d'arrêt (décision de l'ergonome du 25 déc. 2026, relue par Sécurisation) :
  · GET  /__setup/stop : ce qui tourne, pour que la page le DISE avant de demander confirmation : le port, la forme (zip, deb, rpm,
    windows, macos), le travail en cours (son genre et son âge, jamais ses arguments), le réseau local ouvert, le relais ouvert ;
  · POST /__setup/stop, corps exactement { "confirm": true } : répond, ferme la connexion, puis arrête le serveur du lanceur.
Règles :
  · le POSTE seulement : la route est déclarée public='poste' (l'appareil appairé du réseau local, le relais : 403 avant le gestionnaire) ;
    le gestionnaire le redit lui-même (ceinture) : une requête arrivée par le réseau local ou par le relais n'arrête rien ;
  · aucun autre corps ne passe (pas de confirm vrai : 400, rien ne s'arrête) ; la page de confirmation dit « Arrêter la suite sur cet
    ordinateur ? Les pages ouvertes ne répondront plus. » ; le lanceur ne refuse jamais le geste (un travail en cours ne le bloque pas : il est DIT, comme
    quand on ferme la fenêtre de la console) ;
  · aucune commande, aucun processus lancé, aucun chemin dans la réponse ; la console du lanceur dit l'heure de la demande, jamais d'adresse ;
  · l'arrêt est celui de Ctrl+C : le serveur de l'interface cesse d'écouter (shutdown), main() rend la main, les sorties (atexit) s'exécutent ;
    si le processus vit encore GRACE_S secondes plus tard (un fil qui ne rend pas la main), il sort de force : on a dit « arrêtée », elle l'est.
Bibliothèque standard seulement."""
import os
import threading
import time

import safe_json
import state_roots

GRACE_S = 15      # secondes laissées à la sortie normale avant la sortie de force
DELAY_S = 0.5      # le temps que la réponse parte avant que le serveur cesse d'écouter
SERVER = {'main': None}      # le serveur de l'interface (celui dont main() attend serve_forever) : posé par bind() au démarrage


def bind(server):
    """Le lanceur dit quel serveur arrêter (celui de l'interface, jamais le serveur IPv6 qui sert aussi « localhost »)."""
    SERVER['main'] = server


def form(root):
    """Le mot de la forme installée (deb, rpm, windows, macos), 'zip' sans repère ; 'zip' aussi si le repère est refusé (la page dit ce qu'elle sait)."""
    try:
        return state_roots.form(root) or 'zip'
    except state_roots.StateRefused:
        return 'zip'


def job(running):
    """Le travail en cours, réduit à ce que la page doit dire : { set, verb, age } (jamais ses arguments), ou None."""
    if not isinstance(running, dict):
        return None
    return {k: running.get(k) for k in ('set', 'verb', 'age') if isinstance(running.get(k), (str, int, float))}


def info(port, root, running, lan, relay):
    """Ce qui tourne, tel que la route le dit."""
    return {'ok': True, 'port': int(port), 'form': form(root), 'job': job(running), 'lan': bool(lan), 'relay': bool(relay)}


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


def stop(h, body, say, hard_exit=None, delay=DELAY_S, grace=GRACE_S):
    """POST /__setup/stop : répond, puis arrête le serveur de l'interface en fil à part. `hard_exit` : la sortie de force (os._exit, lu à l'appel ; injectée par les cas)."""
    if not_here(h):
        return None
    if not confirmed(body):
        return h._json({'ok': False, 'code': 'confirm'}, 400)
    server = SERVER['main']
    if server is None:
        return h._json({'ok': False, 'code': 'unbound'}, 409)
    h.close_connection = True      # le corps de la réponse part avant l'arrêt ; la connexion ne sert pas deux fois
    h._json({'ok': True})
    say(f'  Arrêt demandé par la page ({time.strftime("%H:%M")}).')
    threading.Thread(target=_down, args=(server, delay, grace, hard_exit or os._exit), daemon=True, name='suite-stop').start()
    return None


def _down(server, delay, grace, hard_exit):
    """L'arrêt : la sortie de force est armée EN PREMIER (un minuteur, indépendant du reste : un shutdown qui ne rend pas la main ne l'empêche pas), puis le
    serveur cesse d'écouter (main() rend alors la main et le processus sort : le minuteur, en fil daemon, meurt avec lui)."""
    timer = threading.Timer(delay + grace, hard_exit, (0,))
    timer.daemon = True
    timer.start()
    time.sleep(delay)
    try:
        server.shutdown()
    except Exception:
        pass
