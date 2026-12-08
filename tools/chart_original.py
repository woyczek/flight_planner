"""The launcher's route GET /__setup/chart-original?sha256=<64 hex>&page=<n> (SOG-0843 lot 3, « Superposer »): the bytes of the original of ONE calibrated page of the file of chart pages, for
pdf.js in the page of this workstation. Mounted by `tools/launch.py` (Setup._get_chart_original); the key, the two places, the links and the bytes are judged by `aero_charts.original`.

- This workstation only: the address of the client is a loopback one (127.0.0.1, ::1), the request came neither through the local network server nor through the relay, `Setup._allowed` holds
  (Host of this workstation and its port, same origin by Sec-Fetch-Site, the X-SOG-Setup header) and Origin, when sent, is this workstation's own.
- The query is exactly { sha256, page }, one value each; nothing else comes from the client (no path, no name, no URL).
- A refusal is JSON { error: <closed code> } (aero_charts.ORIGINAL_CODES; 403 « refusé » for the guards), never a path or a message of the system. « busy » means « not now ».
- The answer: application/pdf, exact Content-Length, Content-Disposition attachment <sha256>.pdf, and through Setup.end_headers nosniff, no-store, X-Frame-Options DENY and the CSP
  « sandbox; default-src 'none' »; no Access-Control-Allow-Origin anywhere. Nothing is written and no byte is kept once the answer is sent.
"""
import urllib.parse

import aero_charts

LOOPBACK = ('127.0.0.1', '::1')
CSP = "sandbox; default-src 'none'"


def query(path):
    """{ 'sha256': str, 'page': str } from the query of the request, or None when it is not exactly these two keys, one value each."""
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query, keep_blank_values=True)
    if set(q) != {'sha256', 'page'} or any(len(v) != 1 for v in q.values()):
        return None
    return {k: v[0] for k, v in q.items()}


def workstation(h):
    """The request comes from the page of THIS workstation (see the docstring of the module)."""
    origin = h.headers.get('Origin')
    return (h._allowed() and not h._lan() and not h._relay() and h.client_address[0] in LOOPBACK
            and (origin is None or origin == f'http://{h.headers.get("Host") or ""}'))


def serve(h, data):
    """Answer the request of the handler `h` (a launch.Setup) from the data folder `data`."""
    q = query(h.path)
    if q is None or not workstation(h):
        return h._json({'error': 'refusé'}, 403)
    with aero_charts.original_read(data, q['sha256'], q['page']) as (code, body):      # the token of the two originals is held until the bytes are written
        if code:
            return h._json({'error': code}, aero_charts.ORIGINAL_CODES[code])
        h._strict_csp = CSP      # Setup.end_headers: this CSP, no-store, X-Frame-Options DENY, nosniff
        h.send_response(200)
        h.send_header('Content-Type', 'application/pdf')
        h.send_header('Content-Length', str(len(body)))
        h.send_header('Content-Disposition', f'attachment; filename={q["sha256"]}.pdf')
        h.end_headers()
        h.wfile.write(body)
    return None
