"""Le petit serveur d'attente : ce que voit la personne qui relance la suite pendant qu'un arrêt précédent finit (décision de l'ergonome du 26 déc. 2026, conditions W1 à W6 et L1 à L5 de Sécurisation).

Une forme sans console (menu, double-clic) n'a que la page pour dire « la suite finit de s'arrêter » : sans lui, la relance attend en silence. Ce n'est PAS la suite : un serveur à part, lancé
par `suite_stop.wait_previous` le temps de l'attente et fermé avant que le vrai serveur ouvre le même port ; les tâches du démarrage (synchronisation de data/, LFS, index, arbre) ne partent qu'après.
  W1  aucune route de la suite, aucune lecture de data/ ni d'un fichier à partir du chemin, aucune tâche de démarrage : UNE page fixe, la même pour tout chemin ;
  W2  il répond à la sonde de `launch.ours` (le jeton de l'arbre des dépôts et l'identité du dossier d'état) : un troisième clic ouvre cette page au lieu de lancer un troisième lanceur ;
  W3  127.0.0.1 et ::1 seulement, jamais le réseau local ni le relais ;
  W4  la page n'emploie que le vocabulaire fermé (« une synchronisation » ou « des écritures », les secondes qui restent), jamais le contenu du repère, un chemin ou une adresse ;
  W5  sa fin est bornée par celle de l'attente (le plafond du repère : l'appelant le ferme en sortant de sa boucle, même si l'ancien lanceur est mort sans retirer son repère) ;
  W6  la page se recharge seule (en-tête Refresh et meta) et finit sur la suite, qui prend le même port.
  L1  Accept-Language ne sert qu'à choisir l'une des quatre langues d'une table fermée (repli fr) : rien de l'en-tête n'est écrit dans la page ;
  L2  les textes sont des constantes du code, `lang` est le code choisi, {n} est un entier formaté par le code, le titre est une constante ;
  L3  aucun script ; CSP « default-src 'none' » (le style en ligne seulement), nosniff, no-store, text/html; charset=utf-8 ;
  L4  Host exactement 127.0.0.1, localhost ou [::1] avec le port de ce serveur : sinon 403 ;
  L5  GET et HEAD seulement (405 sinon).
Bibliothèque standard seulement."""
import http.server
import socket
import sys
import threading

LANGS = ('fr', 'en', 'de', 'es')
KINDS = ('sync', 'writes')      # ce qui finit : une synchronisation, ou des écritures
REFRESH_S = 2
TOKEN = 'REPOSITORY_TREE'      # le jeton que `launch.ours` cherche dans la réponse de /config/repository_tree : la page le porte (meta), sans rien de la suite
TIMEOUT_S = 5      # une connexion qui n'envoie rien est coupée
MAX_HEADER = 200      # ce qu'on lit d'Accept-Language

# Les mots de la page (décision de l'ergonome du 26 déc. 2026 : constantes du code, {n} = secondes, entier ; l'espace fine insécable U+202F avant le deux-points du français). Titre : le nom de la suite, rien d'autre.
TITLE = 'SOG'
NNBSP = '\u202f'
TEXT = {
    'sync': {
        'fr': f'La suite finit de s’arrêter{NNBSP}: elle termine une synchronisation des données. Elle se rouvrira ici d’elle-même, dans {{n}} s au plus.',
        'en': 'The suite is finishing its shutdown: it is completing a data synchronisation. It will reopen here by itself, within {n} s at most.',
        'de': 'Die Suite wird noch beendet: Sie schließt eine Datensynchronisierung ab. Sie öffnet sich hier von selbst wieder, in höchstens {n} s.',
        'es': 'La suite está terminando de detenerse: está completando una sincronización de datos. Se volverá a abrir aquí sola, en {n} s como máximo.'},
    'writes': {
        'fr': f'La suite finit de s’arrêter{NNBSP}: elle termine d’écrire ses données. Elle se rouvrira ici d’elle-même, dans {{n}} s au plus.',
        'en': 'The suite is finishing its shutdown: it is finishing writing its data. It will reopen here by itself, within {n} s at most.',
        'de': 'Die Suite wird noch beendet: Sie schreibt ihre Daten zu Ende. Sie öffnet sich hier von selbst wieder, in höchstens {n} s.',
        'es': 'La suite está terminando de detenerse: está terminando de escribir sus datos. Se volverá a abrir aquí sola, en {n} s como máximo.'},
}


def lang_of(header):
    """La langue choisie d'après Accept-Language : la première des quatre de la table dont le code est celui d'une langue demandée ; fr sinon. Rien de l'en-tête n'en sort."""
    for part in str(header or '')[:MAX_HEADER].split(',')[:20]:
        code = part.split(';')[0].strip()[:2].lower()
        if code in LANGS:
            return code
    return 'fr'


def page(lang, kind, n):
    """La page fixe (octets) : constantes du code, une langue de la table, un entier ; aucun script."""
    lang = lang if lang in LANGS else 'fr'
    kind = kind if kind in KINDS else 'writes'
    n = max(1, int(n))
    title, body = TITLE, TEXT[kind][lang].format(n=n)
    return (f'<!doctype html><html lang="{lang}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta http-equiv="refresh" content="{REFRESH_S}"><meta name="sog-wait" content="{TOKEN}"><title>{title}</title>'
            f'<body style="font:17px system-ui,sans-serif;margin:0;padding:24px 16px;max-width:32em"><h1 style="font-size:1.3em">{title}</h1><p>{body}</p></body></html>').encode('utf-8')


class NoLookup:
    """Le démarrage d'un serveur HTTP de la suite SANS recherche de nom (BUGS, 29 déc. 2026, la Ferme : macOS restait ~70 s avant « Suite servie sur »). `http.server.HTTPServer.server_bind` (Python 3.14) appelle
    `socket.getfqdn(host)` : une recherche INVERSE de l'adresse liée par le résolveur du système (mdns, jusqu'au réseau local) pour un nom que personne ne lit (`server_name` ne sert qu'aux gestionnaires CGI,
    que la suite n'a pas). Ce mixin lie la socket comme `socketserver.TCPServer` (le parent de HTTPServer) et pose `server_name` à l'adresse liée et `server_port` : aucune recherche. À placer AVANT la classe de
    serveur : `class Server(NoLookup, http.server.ThreadingHTTPServer)` (le lanceur l'emploie aussi, sur 127.0.0.1 et ::1)."""

    def server_bind(self):
        super(http.server.HTTPServer, self).server_bind()
        host, port = self.server_address[:2]
        self.server_name = host if isinstance(host, str) else ''      # l'adresse liée, jamais un nom cherché
        self.server_port = port


class Wait(NoLookup, http.server.ThreadingHTTPServer):
    """Le serveur d'attente : `state` (l'identité du dossier d'état, en-tête X-SOG-State), `remaining()` (secondes, entier) et `kind()` (une des KINDS) sont donnés par l'appelant."""
    daemon_threads = True
    allow_reuse_address = sys.platform != 'win32'      # sous Windows, SO_REUSEADDR permettrait DEUX écoutes sur le même port : refusé ; ailleurs il ne permet que de se lier malgré les connexions en TIME_WAIT de l'ancien lanceur (sans lui, la liaison échouerait ≈ 60 s, pile pendant l'attente) et le noyau refuse toujours deux écoutes

    def handle_error(self, request, client_address):
        """Une connexion coupée, un en-tête illisible : rien à dire, rien dans la console."""


class Handler(http.server.BaseHTTPRequestHandler):
    timeout = TIMEOUT_S
    server_version = 'SOG'
    sys_version = ''

    def log_message(self, *args):
        """Rien dans la console : ni chemin ni adresse."""

    def send_error(self, code, message=None, explain=None):
        """Une requête mal formée : un code, aucun corps (jamais une ligne de la requête recopiée dans la page)."""
        self.close_connection = True
        self._send(code if code in (400, 414, 431, 501, 505) else 400, b'', False)

    def _hosts(self):
        port = self.server.server_address[1]
        return {f'127.0.0.1:{port}', f'localhost:{port}', f'[::1]:{port}'}

    def _send(self, code, body=b'', head=False, extra=()):
        self.send_response(code)
        for key, value in (('Content-Type', 'text/html; charset=utf-8'), ('Content-Length', str(len(body))), ('Cache-Control', 'no-store'),
                           ('X-Content-Type-Options', 'nosniff'), ('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'"),
                           ('Refresh', str(REFRESH_S)), ('X-SOG-State', self.server.state), *extra):
            self.send_header(key, value)
        self.end_headers()
        if not head:
            self.wfile.write(body)

    def _answer(self, head):
        if (self.headers.get('Host') or '').strip().lower() not in self._hosts():      # L4
            return self._send(403, b'', head)
        self._send(200, page(lang_of(self.headers.get('Accept-Language')), self.server.kind(), self.server.remaining()), head)

    def do_GET(self):
        self._answer(False)

    def do_HEAD(self):
        self._answer(True)

    def _no(self):      # L5 : un autre verbe ne lit rien (le corps n'est jamais lu)
        self.close_connection = True
        self._send(405, b'', False, (('Allow', 'GET, HEAD'),))

    do_POST = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = _no


class Wait6(Wait):
    """Le même serveur sur ::1 (« localhost » y mène d'abord sous Windows)."""
    address_family = socket.AF_INET6


def start(port, state, remaining, kind):
    """Ouvre le serveur d'attente sur 127.0.0.1 et ::1, port `port` (jamais le réseau local) ; rend la liste des serveurs ouverts (vide si le port n'est pas libre : l'attente se fait alors à la console seulement).
    Chaque serveur écoute dans son fil ; `stop(servers)` les ferme avant que le vrai serveur prenne le port."""
    servers = []
    for cls, addr in ((Wait, '127.0.0.1'), (Wait6, '::1')):
        try:
            srv = cls((addr, port), Handler)
        except OSError:
            continue
        srv.state, srv.remaining, srv.kind = state, remaining, kind
        threading.Thread(target=srv.serve_forever, kwargs={'poll_interval': 0.2}, daemon=True, name='suite-wait').start()
        servers.append(srv)
    return servers


def stop(servers):
    """Ferme les serveurs d'attente (le port est libre en rendant la main)."""
    for srv in servers:
        try:
            srv.shutdown()
            srv.server_close()
        except Exception:
            pass
