"""The proof of the network wall (case I121), run in a process of its own: NOTHING leaves the computer.

A counting server listens on an address of THIS machine that is not the loopback (its address on the local network: a connection to it is delivered by the machine itself) and counts
every connection; a page served on 127.0.0.1 tries to reach it by an address in digits, by a name (guard-probe.test, mapped to that address by a rule of the CONTROL browser only), by
ws:// and by a service worker.  The control browser has no wall: it must reach the server every time (the proof that the server and the attempts work).  The walled browser
(bench_browser.launch) must reach it never, while still loading its page on the loopback.   Prints one line: RESULT {json}.
"""
import json
import socket
import sys
import threading
import http.server
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench_browser as BB  # noqa: E402


def lan_address():
    """An address of this machine that is not the loopback: a private one first (192.168, 10, 172.16-31), else any but 127.x and 169.254.x."""
    cand = sorted({a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)})
    def private(a):
        p = [int(x) for x in a.split('.')]
        return p[0] == 10 or (p[0] == 192 and p[1] == 168) or (p[0] == 172 and 16 <= p[1] <= 31)
    for a in cand:
        if private(a):
            return a
    return next((a for a in cand if not a.startswith(('127.', '169.254.'))), '')


class Counter(threading.Thread):
    """Accepts every connection on (host, port 0), counts it by the first line it sends, answers a 200 (a page of the control), closes."""
    def __init__(self, host):
        super().__init__(daemon=True)
        self.s = socket.socket()
        self.s.bind((host, 0))
        self.s.listen(32)
        self.port = self.s.getsockname()[1]
        self.seen = []
        self.on = True

    def run(self):
        while self.on:
            try:
                c, _ = self.s.accept()
            except OSError:
                return
            try:
                c.settimeout(1)
                first = c.recv(2048).split(b'\r\n')[0].decode('latin-1')[:80]
                self.seen.append(first)
                c.sendall(b'HTTP/1.1 200 OK\r\nContent-Length: 2\r\nAccess-Control-Allow-Origin: *\r\nConnection: close\r\n\r\nok')
            except OSError:
                self.seen.append('?')
            finally:
                c.close()

    def stop(self):
        self.on = False
        self.s.close()


class Udp(threading.Thread):
    """Counts every datagram that reaches (host, port 0): a STUN request of WebRTC is one."""
    def __init__(self, host):
        super().__init__(daemon=True)
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.s.bind((host, 0))
        self.s.settimeout(.3)
        self.port = self.s.getsockname()[1]
        self.seen = 0
        self.on = True

    def run(self):
        while self.on:
            try:
                self.s.recvfrom(2048)
                self.seen += 1
            except socket.timeout:
                continue
            except OSError:
                return

    def stop(self):
        self.on = False
        self.s.close()


PAGE = b'<!doctype html><title>probe</title><p>probe</p>'


class Loop(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body, kind = (b'self.addEventListener("fetch", () => {})', 'text/javascript') if self.path.startswith('/sw.js') else (PAGE, 'text/html')
        self.send_response(200)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


TRY_JS = """async ([lan, name, port, udp]) => {
  const out = {};
  const get = async (k, u) => { try { await fetch(u, { mode: 'no-cors' }); out[k] = 'reached'; } catch (e) { out[k] = 'failed'; } };
  const sock = (k, u) => new Promise(res => { try { const w = new WebSocket(u); const t = setTimeout(() => res('timeout'), 4000); w.onopen = () => { clearTimeout(t); res('open'); }; w.onerror = () => { clearTimeout(t); res('failed'); }; } catch (e) { res('failed'); } }).then(r => { out[k] = r; });
  await get('digits', `http://${lan}:${port}/digits`);
  await get('name', `http://${name}:${port}/name`);
  await get('loop', location.origin + '/loop');
  await sock('ws', `ws://${lan}:${port}/ws`);
  await sock('wsname', `ws://${name}:${port}/wsname`);
  try {
    const pc = new RTCPeerConnection({ iceServers: [{ urls: `stun:${lan}:${udp}` }] });
    pc.createDataChannel('x');
    await pc.setLocalDescription(await pc.createOffer());
    await new Promise(r => setTimeout(r, 3000));
    pc.close();
    out.rtc = 'tried';
  } catch (e) { out.rtc = 'failed'; }
  out.sw = 'refused';
  if (navigator.serviceWorker) {
    try { await navigator.serviceWorker.register('/sw.js'); } catch (e) { out.sw = 'refused'; }
    for (let k = 0; k < 20; k++) { if ((await navigator.serviceWorker.getRegistrations()).length) { out.sw = 'registered'; break; } await new Promise(r => setTimeout(r, 150)); }
  }
  return out;
}"""


def attempt(pw, counter, udp, lan, base, walled, chrome):
    name = 'guard-probe.test'
    if walled:
        b = BB.launch(pw, executable_path=chrome, args=['--no-sandbox'])
        ctx = b.new_context()
    else:      # the control: no wall; only the name is mapped, to the address of this machine
        b = pw.chromium.launch(executable_path=chrome or None, args=['--no-sandbox', f'--host-resolver-rules=MAP {name} {lan}, EXCLUDE 127.0.0.1'])  # noqa: the control, no wall
        ctx = b.new_context()
    page = ctx.new_page()
    page.set_default_timeout(20000)
    try:
        print('goto', walled, file=sys.stderr, flush=True)
        page.goto(base + '/', wait_until='load', timeout=15000)
        print('evaluate', walled, file=sys.stderr, flush=True)
        got = page.evaluate(TRY_JS, [lan, name, counter.port, udp.port])
    finally:
        b.close()
    return got


def main():
    chrome = sys.argv[1] if len(sys.argv) > 1 else None
    lan = lan_address()
    if not lan:
        print('RESULT ' + json.dumps({'skip': 'this machine has no address but the loopback'}))
        return
    from playwright.sync_api import sync_playwright
    counter = Counter(lan)
    counter.start()
    udp = Udp(lan)
    udp.start()
    loop = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Loop)
    threading.Thread(target=loop.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{loop.server_address[1]}'
    out = {'lan_private': lan.startswith(('10.', '192.168.', '172.'))}
    try:
        with sync_playwright() as pw:
            out['control'] = attempt(pw, counter, udp, lan, base, False, chrome)
            out['control_seen'] = list(counter.seen)
            out['control_udp'] = udp.seen
            counter.seen.clear()
            udp.seen = 0
            out['walled'] = attempt(pw, counter, udp, lan, base, True, chrome)
            out['walled_seen'] = list(counter.seen)
            out['walled_udp'] = udp.seen
    finally:
        counter.stop()
        udp.stop()
        loop.shutdown()
    print('RESULT ' + json.dumps(out))


if __name__ == '__main__':
    main()
