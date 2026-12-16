"""Essai du mode relais du lanceur (R1a ; noreg I13) : un lanceur --relay sur un port libre et un dépôt des données de
essai, requêtes du « proxy inverse » (127.0.0.1, Host public, X-Forwarded-*) ; tools/.devices.json (et les anciens .lan.json,
.relay.json) du dépôt rendus tels quels. Aucun nom ne sort du poste (bench_env) ; avec --without-guard, la garde est ôtée
et la ligne « the start check of the relay goes to the closed door » doit rougir (rien ne sort non plus : le témoin refuse tout autre nom).
Usage : python tests/v3/relay_trial.py <racine du dépôt> [--without-guard]"""
import http.client
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.parse

HOST = 'sog.relay.test'
ORIGIN = 'https://' + HOST
PROXY_NAMES = ('http_proxy', 'https_proxy', 'all_proxy', 'no_proxy')
DOOR = 9   # le port du mandataire de la garde, sur le poste : rien n'y écoute
# le témoin, chargé par le lanceur d'essai à son démarrage (sitecustomize) : il note chaque nom demandé au résolveur et refuse tout autre que le poste
# (127.0.0.1, localhost et le nom du poste, que le lanceur demande pour dire ses adresses)
WITNESS = """import os
import socket
_resolve = socket.getaddrinfo


def _asked(host, *a, **k):
    with open(os.environ['SOG_TRIAL_ASKED'], 'a', encoding='utf-8') as f:
        f.write(str(host) + ' ' + str(a[0] if a else k.get('port')) + chr(10))
    if host not in ('127.0.0.1', 'localhost', socket.gethostname(), None):
        raise socket.gaierror(socket.EAI_NONAME, 'relay trial: no name leaves the workstation')
    return _resolve(host, *a, **k)


socket.getaddrinfo = _asked
"""


def bench_env(folder, guard=True):
    """L'environnement du lanceur d'essai : au démarrage en relais il vérifie son hôte public (tools/launch.py, relay_probe) et HOST est
    inventé : sans garde, son nom part au résolveur du poste. La garde (Sécurisation, 4 déc. 2026) : un mandataire sur un port du poste où
    rien n'écoute ; le témoin note ce qui est demandé."""
    env = {k: v for k, v in os.environ.items() if k.lower() not in PROXY_NAMES}
    if guard:
        env.update(https_proxy=f'http://127.0.0.1:{DOOR}', no_proxy='127.0.0.1,localhost')
    with open(os.path.join(folder, 'sitecustomize.py'), 'w', encoding='utf-8') as f:
        f.write(WITNESS)
    env['PYTHONPATH'] = os.pathsep.join(x for x in (folder, env.get('PYTHONPATH')) if x)
    env['SOG_TRIAL_ASKED'] = os.path.join(folder, 'asked.txt')
    return env


def asked_names(env, wait=20.0):
    """Les « nom:port » que le lanceur d'essai a demandés au résolveur, une fois la vérification du démarrage partie (attendue `wait`
    secondes) ; le nom du poste est écrit « (this workstation) » : il ne va dans aucun journal."""
    end = time.time() + wait
    while True:
        try:
            with open(env['SOG_TRIAL_ASKED'], encoding='utf-8') as f:
                lines = [x.rsplit(' ', 1) for x in f.read().splitlines() if ' ' in x]
        except OSError:
            lines = []
        names = sorted({('(this workstation)' if h == socket.gethostname() else h) + ':' + port for h, port in lines})
        if f'127.0.0.1:{DOOR}' in names or any(h == HOST for h, _ in lines) or time.time() > end:
            return names
        time.sleep(0.25)


def free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


def req(port, method, path, host, body=None, headers=None):
    c = http.client.HTTPConnection('127.0.0.1', port, timeout=20)
    h = {'Host': host, **(headers or {})}
    data = body.encode() if isinstance(body, str) else (json.dumps(body).encode() if body is not None else None)
    if data is not None and 'Content-Type' not in h:
        h['Content-Type'] = 'application/json'
    c.request(method, path, body=data, headers=h)
    r = c.getresponse()
    out = r.read()
    hdrs = dict(r.getheaders())
    c.close()
    return r.status, hdrs, out


def run(check, ROOT, guard=True):
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import launch
    bad = ['//evil.example', '/\t/evil.example', '/%09/evil.example'.replace('%09', chr(9)), '/\\evil.example', '/__setup/x',
           '/ /x', 'https://evil.example', '/x' + chr(10) + 'y', '/x' + chr(127)]
    check('the return after pairing stays on this server (tab, //, backslash, controls, /__)',
          all(launch.safe_next(x) == '/frame/' for x in bad) and launch.safe_next('/frame/index.html#maps') == '/frame/index.html#maps',
          [x for x in bad if launch.safe_next(x) != '/frame/'])
    # serveur du relais sans hôte public posé : 503, jamais le poste ; l'hôte est posé avant d'écouter (sans course)
    h = launch.Setup.__new__(launch.Setup)
    h.server, h.command, h.path, h.headers, h.client_address = type('Srv', (), {'relay': True})(), 'GET', '/__setup/secrets', {}, ('127.0.0.1', 1)
    got, kept_relay = [], (launch.RELAY.host, launch.RELAY.port, launch.RELAY.server)
    h._json = lambda body, code=200: got.append(code)
    launch.RELAY.host = ''
    try:
        check('a relay server without its public host answers 503, never as the workstation', h._relay() and h._relay_gate() is True and got == [503], got)
    finally:
        launch.RELAY.host, launch.RELAY.port, launch.RELAY.server = kept_relay
    src = open(os.path.join(ROOT, 'tools', 'launch.py'), encoding='utf-8').read()
    start = src[src.index('    def start(self, host, port, handler):'):src.index('RELAY = Relay()')]
    check('the public host is set before the relay listens (one Relay, R-C1)', 0 < start.find('self.host, self.port = host.lower(), port') < start.find('serve_forever')
          and src.count('srv.relay = True') == 1 and 'RELAY[' not in src
          and 'PROXY_HEADERS = (' in src[src.index('class Relay:'):src.index('RELAY = Relay()')])
    port, rport = free_port(), free_port()
    data = tempfile.mkdtemp(prefix='sog-relay-data-')
    files = [os.path.join(ROOT, 'tools', n) for n in ('.devices.json', '.lan.json', '.relay.json')]  # la liste des appareils de ce dépôt
    kept = {f: open(f, 'rb').read() if os.path.exists(f) else None for f in files}
    for args in (['init', '-q', '-b', 'main'], ['config', 'user.name', 'essai'], ['config', 'user.email', 'essai@example.invalid']):
        subprocess.run(['git', '-C', data, *args], capture_output=True)
    open(os.path.join(data, 'data_tree.js'), 'w').write('window.DATA_TREE = {}' + chr(10))
    subprocess.run(['git', '-C', data, 'add', '-A'], capture_output=True)
    subprocess.run(['git', '-C', data, 'commit', '-qm', 'init'], capture_output=True)
    watch = tempfile.mkdtemp(prefix='sog-relay-witness-')
    env = bench_env(watch, guard)
    p = subprocess.Popen([sys.executable, os.path.join(ROOT, 'tools', 'launch.py'), '--port', str(port), '--no-browser', '--no-sim', '--data', data,
                          '--relay', HOST, '--relay-port', str(rport)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=ROOT, env=env)
    try:
        for _ in range(60):
            try:
                if req(port, 'GET', '/__setup/status', f'127.0.0.1:{port}', headers={'X-SOG-Setup': '1'})[0] == 200:
                    break
            except OSError:
                pass
            time.sleep(0.5)
        local = f'127.0.0.1:{port}'
        both = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'launch.py'), '--port', str(free_port()), '--no-browser', '--no-sim',
                               '--data', data, '--relay', HOST, '--lan'], capture_output=True, text=True, cwd=ROOT, timeout=60, env=env)
        check('--relay with --lan: refused at start', both.returncode == 2 and '--relay' in both.stderr, (both.returncode, both.stderr[-120:]))
        same = free_port()
        same = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'launch.py'), '--port', str(same), '--no-browser', '--no-sim', '--data', data,
                               '--relay', HOST, '--relay-port', str(same)], capture_output=True, text=True, cwd=ROOT, timeout=60, env=env)
        check('--relay-port equal to the interface\'s port: refused at start', same.returncode == 2, (same.returncode, same.stdout[-160:]))
        prox = {'X-Forwarded-Proto': 'https', 'X-Forwarded-For': '203.0.113.7'}
        api = {**prox, 'X-SOG-Setup': '1', 'Sec-Fetch-Site': 'same-origin'}
        st, h, b = req(rport, 'GET', '/frame/', HOST, headers={**prox, 'Accept': 'text/html'})
        check('unpaired page: pairing page 401', st == 401 and b'/__relay/pair' in b, st)
        csp = h.get('Content-Security-Policy', '')
        check('pairing page: never framed, no script, form to itself only',
              h.get('X-Frame-Options') == 'DENY' and "frame-ancestors 'none'" in csp and "default-src 'none'" in csp
              and "form-action 'self'" in csp and 'script-src' not in csp and h.get('Cache-Control') == 'no-store',
              (h.get('X-Frame-Options'), csp, h.get('Cache-Control')))
        check('the workstation cannot open the local network in relay mode',
              req(port, 'POST', '/__setup/lan', local, {'open': True}, headers={'X-SOG-Setup': '1'})[0] == 409)
        check('unpaired API: 401', req(rport, 'GET', '/__setup/status', HOST, headers=api)[0] == 401)
        check('no https from the proxy: 403', req(rport, 'GET', '/__setup/status', HOST, headers={**api, 'X-Forwarded-Proto': 'http'})[0] == 403)
        check('a proxy request on the workstation\'s port is refused (public host or another)',
              [req(port, 'GET', '/frame/', h, headers=prox)[0] for h in (HOST, 'evil.example')] == [403, 403])
        # port du relais : tout y est relais, même sans en-tête de mandataire et avec l'hôte du poste
        check('on the relay port without any proxy header: relay (https required), never the workstation',
              [req(rport, m, p, f'127.0.0.1:{port}', headers={'X-SOG-Setup': '1'})[0]
               for m, p in (('GET', '/__setup/secrets'), ('GET', '/__setup/devices'), ('GET', '/__relay/whoami'))] == [403] * 3)
        check('on the relay port with the workstation\'s host, unpaired: 401, never the workstation',
              [req(rport, 'GET', p, f'127.0.0.1:{port}', headers={'X-SOG-Setup': '1', 'X-Forwarded-Proto': 'https'})[0]
               for p in ('/__setup/secrets', '/__setup/devices', '/__setup/status')] == [401] * 3)
        # proxy qui réécrit Host en 127.0.0.1:port : jamais pris pour le poste (échec fermé)
        check('a proxy that rewrites Host is refused, never taken for the workstation',
              [req(port, m, p, local, headers={**api, 'Sec-Fetch-Site': 'same-origin', **xh})[0]
               for m, p in (('GET', '/__setup/secrets'), ('GET', '/__setup/devices'), ('POST', '/__relay/pair'))
               for xh in ({'X-Forwarded-For': '203.0.113.7'}, {'Forwarded': 'for=203.0.113.7'}, {'X-Real-IP': '203.0.113.7'})] == [403] * 9)
        st, h, b = req(rport, 'GET', '/__relay/whoami', HOST, headers=prox)
        check('the start check: a request on the public host comes back as the relay', st == 200 and json.loads(b).get('relay') is True, (st, b[:80]))
        check('the workstation itself is not a relay request', req(port, 'GET', '/__relay/whoami', local)[0] == 404)
        st, h, b = req(rport, 'POST', '/__relay/pair', HOST, 'code=00000000&next=/frame/',
                       {**prox, 'Sec-Fetch-Site': 'cross-site', 'Origin': 'https://evil.example', 'Content-Type': 'application/x-www-form-urlencoded'})
        check('pairing from another site refused (login CSRF)', st == 403, st)
        st, h, b = req(rport, 'POST', '/__relay/pair', HOST, 'code=00000000&next=/frame/',
                       {**prox, 'Content-Type': 'application/x-www-form-urlencoded'})
        check('pairing without an origin refused', st == 403, st)
        st, h, b = req(port, 'POST', '/__setup/devices', local, {'trigram': 'abc'}, headers={'X-SOG-Setup': '1'})
        code = json.loads(b).get('code', '')
        check('the workstation issues an 8-digit code for a trigram', st == 200 and len(code) == 8 and code.isdigit(), b[:120])
        check('the relay cannot issue codes', req(rport, 'POST', '/__setup/devices', HOST, {'trigram': 'ABC'}, headers=api)[0] == 401)
        for _ in range(5):
            req(rport, 'POST', '/__relay/pair', HOST, 'code=00000000&next=/frame/', {**prox, 'Content-Type': 'application/x-www-form-urlencoded', 'Origin': ORIGIN})
        st, h, b = req(rport, 'POST', '/__relay/pair', HOST, f'code={code}&next=/frame/', {**prox, 'Content-Type': 'application/x-www-form-urlencoded', 'Origin': ORIGIN})
        check('five wrong codes from an address: wait', st == 429, st)
        # une adresse inventée par le client en tête de X-Forwarded-For : le proxy ajoute la vraie à la fin, seule lue
        st, h, b = req(rport, 'POST', '/__relay/pair', HOST, f'code={code}&next=/frame/',
                       {**prox, 'X-Forwarded-For': '198.51.100.50, 203.0.113.7', 'Content-Type': 'application/x-www-form-urlencoded', 'Origin': ORIGIN})
        check('a forged X-Forwarded-For head does not lift the wait (last address only)', st == 429, st)
        st, h, b = req(rport, 'POST', '/__relay/pair', HOST, f'code={code}&next=/frame/',
                       {**prox, 'X-Forwarded-For': '203.0.113.8', 'Content-Type': 'application/x-www-form-urlencoded', 'Origin': ORIGIN})
        cookie = h.get('Set-Cookie', '')
        check('the right code from another address: 303 and a Secure HttpOnly SameSite=Lax cookie',
              st == 303 and 'HttpOnly' in cookie and 'Secure' in cookie and 'SameSite=Lax' in cookie, (st, cookie[:40]))
        tok = cookie.split(';')[0]
        st, h, b = req(rport, 'POST', '/__relay/pair', HOST, f'code={code}&next=/frame/',
                       {**prox, 'X-Forwarded-For': '203.0.113.9', 'Content-Type': 'application/x-www-form-urlencoded', 'Origin': ORIGIN})
        check('a code works once', st == 401, st)
        auth = {**api, 'Cookie': tok}
        check('paired: status 200', req(rport, 'GET', '/__setup/status', HOST, headers=auth)[0] == 200)
        check('paired: a page is served', req(rport, 'GET', '/frame/', HOST, headers={**prox, 'Cookie': tok, 'Accept': 'text/html'})[0] == 200)
        check('paired: workstation routes refused', [req(rport, 'GET', p, HOST, headers=auth)[0] for p in ('/__setup/workstation', '/__setup/devices',
                                                                                                              '/__setup/secrets', '/__setup/sim/position')] == [403] * 4)
        st, h, b = req(rport, 'POST', '/__setup/net', HOST, {'url': 'https://example.com/x'}, headers=auth)
        check('paired: net outside the whitelist refused', st == 403, st)
        check('paired: PUT refused', req(rport, 'PUT', '/__setup/lnmperf', HOST, {}, headers=auth)[0] == 405)
        # l'auteur d'un lot vient du jeton, jamais de la page
        head = json.loads(req(rport, 'GET', '/__setup/changes', HOST, headers=auth)[2] or b'{}').get('head', '')
        st, h, b = req(rport, 'POST', '/__setup/batch', HOST, {'parent': head, 'author': 'XYZ', 'message': 'essai',
                                                              'changes': [{'path': 'pilot/ABC/relay.json', 'text': '{}' + chr(10)}]}, headers=auth)
        who = subprocess.run(['git', '-C', data, 'log', '-1', '--format=%an'], capture_output=True, text=True).stdout.strip()
        check('a batch through the relay is signed with the device trigram, never the page author', st == 200 and who == 'ABC', (st, b[:120], who))
        st, h, b = req(port, 'GET', '/__setup/devices', local, headers={'X-SOG-Setup': '1'})
        lst = json.loads(b)
        check('the workstation lists the device with its channel, never a hash', lst['relay']['on'] and lst['devices'][0]['trigram'] == 'ABC'
              and lst['devices'][0]['channel'] == 'relay' and 'hash' not in json.dumps(lst), b[:200])
        req(port, 'POST', '/__setup/devices/revoke', local, {'trigram': 'ABC'}, headers={'X-SOG-Setup': '1'})
        check('revoked: 401 again', req(rport, 'GET', '/__setup/status', HOST, headers=auth)[0] == 401)
        names = asked_names(env)
        check('the start check of the relay goes to the closed door of the guard, and nothing but the workstation is asked of the resolver '
              '(127.0.0.1, its own name), never the public host',
              f'127.0.0.1:{DOOR}' in names and {n.rsplit(':', 1)[0] for n in names} <= {'127.0.0.1', 'localhost', '(this workstation)'}, names)
    finally:
        p.terminate()
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            p.kill()
        shutil.rmtree(data, ignore_errors=True)
        shutil.rmtree(watch, ignore_errors=True)
        for f, v in kept.items():
            if v is None:
                if os.path.exists(f):
                    os.remove(f)
            else:
                open(f, 'wb').write(v)


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import profile_guard
    profile_guard.isolate()   # run by hand, outside run.py: the trial launcher must not see the profile of the machine either
    bad = []

    def check(name, ok, info=''):
        print(('ok  ' if ok else 'KO  ') + name + ('' if ok else f'  :: {info}'))
        if not ok:
            bad.append(name)
    run(check, sys.argv[1], guard='--without-guard' not in sys.argv[2:])
    print(len(bad), 'KO')
