"""La garde réseau du lanceur d'essai (Sécurisation, 14 déc. 2026).

RÈGLE (l'ergonome, après une lecture des routes NAT partie d'un essai « sans réseau ») : un lanceur d'essai démarre réseau COUPÉ ; le
réseau ne s'ouvre que pour l'étape que l'utilisateur a autorisée, et pour elle seule. Le lanceur d'essai est celui lancé avec --no-sim
(SOG-0757 ; cas I74 : tous ceux du banc). L'ouverture : --net <hôte exact>, répétable, sans joker ni « tout », sur un lancement propre à
l'étape, arrêté après elle. Aucune route du lanceur n'ouvre le réseau.

Deux couches :
  1. l'environnement, hérité par tout enfant (git, git lfs, travaux, scripts) : un mandataire sur un port du poste où rien n'écoute, les
     seuls hôtes ouverts et la boucle locale hors mandataire ; git sans ssh ;
  2. dans ce processus : ni résolution de nom, ni connexion TCP, ni requête par un mandataire vers autre chose que la boucle locale ou un
     hôte ouvert. Elle tient les ouvreurs urllib bâtis avant cut() et le mandataire du système (registre de Windows).

LIMITES : un outil lancé à la main (hors lanceur) et un lanceur d'essai démarré sans --no-sim ne sont pas couverts ; UDP n'est pas tenu
(le lanceur n'en envoie pas hors du poste) ; dans un enfant, seul l'environnement tient, et un hôte ouvert y ouvre aussi ses
sous-domaines (sens de no_proxy). Bibliothèque standard seulement."""
import http.client
import ipaddress
import os
import re
import socket
import threading
import urllib.error
import urllib.parse

# le port « discard » : rien n'y écoute ; un mandataire posé là ferme la porte
DOOR_HOST, DOOR_PORT = '127.0.0.1', 9
DOOR = f'http://{DOOR_HOST}:{DOOR_PORT}'
LOCAL_NAMES = ('localhost', '127.0.0.1', '::1')
# un nom d'hôte exact : au moins un point, ni joker, ni port, ni schéma, ni point en tête ou en fin
HOST = re.compile(r'(?=.{3,253}$)[a-z0-9]([a-z0-9-]{0,62})?(\.[a-z0-9]([a-z0-9-]{0,62})?)+')

_cut = None      # l'ensemble des hôtes ouverts une fois la garde posée ; None avant
ATTEMPTS = []    # les hôtes que la garde a refusés depuis la dernière remise à zéro (l'hôte seul, jamais une adresse complète) : le banc la lit après chaque cas
_attempts_lock = threading.Lock()
MAX_ATTEMPTS = 64
_names = set()   # les variables d'environnement que la garde a posées (les travaux du lanceur les gardent : inherited)


def attempts(clear=False):
    """Les hôtes refusés par la garde (une fois chacun, 64 au plus) : un tuple, COPIE de la liste ; `clear` la remet à zéro après l'avoir lue. Le banc l'appelle avant (clear) et après chaque cas : une liste non vide rend le cas rouge, même si l'appelant a avalé l'erreur. Vide tant que cut() n'a pas été appelé."""
    with _attempts_lock:
        got = tuple(ATTEMPTS)
        if clear:
            del ATTEMPTS[:]
    return got


def hosts_of(values):
    """Les hôtes de --net, en minuscules, triés ; ValueError au premier qui n'est pas un nom d'hôte exact."""
    out = set()
    for v in values or ():
        h = str(v).strip().lower()
        if not HOST.fullmatch(h):
            raise ValueError(f'--net : « {str(v)[:80]} » n’est pas un nom d’hôte exact (ni joker, ni adresse web, ni port)')
        out.add(h)
    return sorted(out)


def _local(host):
    """Vrai pour la boucle locale et l'adresse « toutes les interfaces » (un serveur qui écoute), et pour le nom de ce poste."""
    h = str(host).strip().lower().rstrip('.').split('%')[0]
    if h in ('', 'localhost') or h == socket.gethostname().lower():
        return True
    try:
        a = ipaddress.ip_address(h)
    except ValueError:
        return False
    a = getattr(a, 'ipv4_mapped', None) or a
    return a.is_loopback or a.is_unspecified


def _literal(host):
    """Vrai pour une adresse écrite en chiffres : la « résoudre » n'envoie rien (la connexion, elle, est tenue)."""
    try:
        ipaddress.ip_address(str(host).split('%')[0])
        return True
    except ValueError:
        return False


def _environment(allowed, env):
    """Couche 1 : ce que tout enfant hérite."""
    # un mandataire déjà posé est remplacé même s'il est sur le poste : il peut relayer vers l'extérieur
    for name in ('http_proxy', 'https_proxy', 'all_proxy'):
        env[name] = env[name.upper()] = DOOR
    env['no_proxy'] = env['NO_PROXY'] = ','.join([*LOCAL_NAMES, *allowed])
    _names.update(('HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'NO_PROXY', 'GIT_ALLOW_PROTOCOL', 'GIT_SSH_COMMAND', 'GIT_CONFIG_COUNT'))
    # ssh et git:// ignorent un mandataire : fermés ; http et https passent par lui (la boucle locale en est dispensée)
    env['GIT_ALLOW_PROTOCOL'] = 'file:http:https'
    # git lfs appelle ssh lui-même : la commande échoue avant toute connexion
    env['GIT_SSH_COMMAND'] = 'ssh -o BatchMode=yes -o ProxyCommand=false'
    # un http.proxy de la configuration de git passe AVANT l'environnement : le nôtre, au rang de la ligne de commande
    n = env.get('GIT_CONFIG_COUNT', '')
    n = int(n) if n.isdigit() else 0
    env['GIT_CONFIG_KEY_%d' % n], env['GIT_CONFIG_VALUE_%d' % n] = 'http.proxy', env['https_proxy']
    env['GIT_CONFIG_COUNT'] = str(n + 1)
    _names.update('GIT_CONFIG_%s_%d' % (kind, i) for i in range(n + 1) for kind in ('KEY', 'VALUE'))
    # le gardien de la météo du monde partirait à vide et noterait un échec dans data/, que le lanceur du pilote relirait
    if 'nomads.ncep.noaa.gov' not in allowed:
        env['SOG_NO_WEATHER_AUTO'] = '1'
        _names.add('SOG_NO_WEATHER_AUTO')


class NetCut(OSError):
    """Ce que la garde lève pour un hôte refusé : sa classe, jamais les mots de son message, dit « refusé par la garde, aucun paquet parti » (tools/regen/ground.py)."""


def _process(allowed):
    """Couche 2 : ce processus. Les fonctions déjà posées (le témoin d'un essai) sont appelées par-dessous."""
    resolve, connect, connect_ex = socket.getaddrinfo, socket.socket.connect, socket.socket.connect_ex
    tunnel, putrequest = http.client.HTTPConnection.set_tunnel, http.client.HTTPConnection.putrequest
    seen = set()      # les adresses des hôtes ouverts, rendues par la résolution : les seules autres connexions permises

    def name_of(host):
        return host.decode('ascii', 'replace') if isinstance(host, bytes) else str(host)

    def opened(host):
        return name_of(host).strip().lower().rstrip('.') in allowed

    def refused(host):
        name = name_of(host).strip().lower().split('/')[0].split('?')[0][:100]      # le nom ou l'adresse seuls : jamais un chemin, une requête ni un jeton
        with _attempts_lock:
            if name not in ATTEMPTS and len(ATTEMPTS) < MAX_ATTEMPTS:
                ATTEMPTS.append(name)
        return NetCut(f'réseau coupé (lanceur d’essai) : {name_of(host)[:100]}')

    def getaddrinfo(host, port, *a, **k):
        if host is None or _local(name_of(host)) or _literal(name_of(host)):
            return resolve(host, port, *a, **k)
        if opened(host):
            found = resolve(host, port, *a, **k)
            seen.update(r[4][0] for r in found)
            return found
        raise socket.gaierror(socket.EAI_NONAME, str(refused(host)))

    def check(sock, address):
        if sock.family in (socket.AF_INET, socket.AF_INET6) and sock.type & socket.SOCK_STREAM:
            host = address[0]
            if not (_local(name_of(host)) or opened(host) or host in seen):
                raise refused(host)

    def guarded_connect(self, address):
        check(self, address)
        return connect(self, address)

    def guarded_connect_ex(self, address):
        check(self, address)
        return connect_ex(self, address)

    def through_proxy(conn, target):
        # par un mandataire, la connexion va au mandataire (souvent sur le poste) : c'est la CIBLE qui est jugée. La porte fermée
        # passe : rien n'y écoute, et le témoin d'un essai voit la demande
        try:
            name = urllib.parse.urlsplit(target).hostname or ''
        except ValueError:      # une adresse mal formée : jamais jugée « locale » ; la porte fermée la laisse passer comme avant, ailleurs elle est refusée
            name = None
        if (conn.host, conn.port) == (DOOR_HOST, DOOR_PORT):
            if name is not None and not (_local(name) or opened(name)):
                refused(name)      # seulement NOTÉ (le banc le voit) : la porte fermée passe comme avant, rien n'y écoute
            return
        if name is None or not (_local(name) or opened(name)):
            # URLError (un OSError) : urllib pose le tunnel hors de son propre try, l'appelant attend cette erreur-là
            raise urllib.error.URLError(str(refused(name if name is not None else '?')))

    def set_tunnel(self, host, port=None, headers=None):
        through_proxy(self, '//' + host)
        return tunnel(self, host, port, headers)

    def guarded_putrequest(self, method, url, *a, **k):
        if str(url).lower().startswith(('http://', 'https://')):
            through_proxy(self, str(url))
        return putrequest(self, method, url, *a, **k)

    def by_name(call):
        def guarded(host):
            if not (_local(name_of(host)) or _literal(name_of(host)) or opened(host)):
                raise socket.gaierror(socket.EAI_NONAME, str(refused(host)))
            return call(host)
        return guarded

    socket.gethostbyname, socket.gethostbyname_ex = by_name(socket.gethostbyname), by_name(socket.gethostbyname_ex)
    socket.getaddrinfo = getaddrinfo
    socket.socket.connect, socket.socket.connect_ex = guarded_connect, guarded_connect_ex
    http.client.HTTPConnection.set_tunnel, http.client.HTTPConnection.putrequest = set_tunnel, guarded_putrequest


def cut(net=()):
    """Couper le réseau de ce processus et de ses enfants, sauf les hôtes exacts `net`. Rend la liste des hôtes ouverts. Une seule
    fois par processus ; ValueError si un hôte est mal écrit (rien n'est alors posé)."""
    global _cut
    allowed = hosts_of(net)
    if _cut is None:
        _cut = frozenset(allowed)
        _environment(allowed, os.environ)
        _process(_cut)
    return sorted(_cut)


def inherited():
    """Les noms (en majuscules) des variables posées par cut(), à laisser passer aux enfants dont l'environnement est réduit."""
    return set(_names)


def arguments(ap):
    """--no-sim (le lanceur d'essai, SOG-0757) et --net, sur l'analyseur d'options du lanceur."""
    ap.add_argument('--no-sim', action='store_true', help='jamais d’interrogation du simulateur : /__setup/sim/position répond 204 (SOG-0757) ; réseau coupé (voir --net)')
    ap.add_argument('--net', action='append', default=[], metavar='HÔTE',
                    help='avec --no-sim seulement : ouvrir cet hôte exact, pour l’étape que l’utilisateur a autorisée (répétable)')


def start(ap, a, keep, say):
    """Juste après l'analyse des options, avant toute lecture : refuse --net seul ; avec --no-sim, coupe le réseau, ajoute à `keep` les
    variables que les travaux doivent garder et le dit en console. Rend a.no_sim (le simulateur est alors coupé aussi)."""
    if a.net and not a.no_sim:
        ap.error('--net ne vaut qu’avec --no-sim (lanceur d’essai)')
    if a.no_sim:
        try:
            opened = cut(a.net)
        except ValueError as e:
            ap.error(str(e))
        keep.update(inherited())
        say(said(opened))
    return a.no_sim


def said(net):
    """La ligne de console du démarrage."""
    if not net:
        return 'Réseau coupé (lanceur d’essai, --no-sim) : rien ne sort du poste.'
    return 'Réseau OUVERT pour cette étape seulement : ' + ', '.join(net) + ' (--net). Arrêter ce lanceur après elle.'
