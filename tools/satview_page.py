"""The satellite view of the suite (frame/satview/): ONE document, assembled when asked from a CLOSED list of files of this repository, served with its own
policy (frame/SPEC.md, « Satellite view »). No path is ever received. Its scripts are inline and allowed by their hash: a sandboxed frame (opaque origin) cannot
load a script of this suite, the origin guard of the launcher and Cross-Origin-Resource-Policy refuse it (measured, 14 Dec 2026). Standard library only."""
import base64
import hashlib
import os

PATH = '/__setup/satview'      # a route of the launcher, for this workstation only
SCOPE = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/'
STYLES = ('modules/maps/lib/maplibre-gl.css', 'frame/satview/view.css')
SCRIPTS = ('modules/maps/lib/maplibre-gl.js', 'frame/satview/protocol.js', 'frame/satview/view.js')


def _read(root, rel, forbidden):
    """A file of the closed list, as the browser's parser will hash it (line ends: LF); refused if it could close its own element."""
    with open(os.path.join(root, *rel.split('/')), encoding='utf-8-sig') as f:
        text = f.read()
    low = text.lower()
    for mark in forbidden:
        if mark in low:
            raise ValueError(f'{rel}: « {mark} » cannot be written inside the page')
    return text


def policy(scripts):
    hashes = ' '.join("'sha256-%s'" % base64.b64encode(hashlib.sha256(s.encode('utf-8')).digest()).decode('ascii') for s in scripts)
    return ("sandbox allow-scripts; default-src 'none'; script-src " + hashes + "; style-src 'unsafe-inline'; connect-src " + SCOPE +
            "; img-src data: blob: " + SCOPE + "; worker-src blob:; base-uri 'none'; form-action 'none'; frame-ancestors 'self'")


def build(root):
    """(body, headers) of the document."""
    css = ''.join(_read(root, f, ('</style',)) for f in STYLES)
    scripts = [_read(root, f, ('</script', '<!--')) for f in SCRIPTS]
    html = ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SOG</title>'
            '<style>' + css + '</style></head><body><div id="map"></div>' + ''.join('<script>' + s + '</script>' for s in scripts) + '</body></html>')
    return html.encode('utf-8'), {'Content-Type': 'text/html; charset=utf-8', 'Content-Security-Policy': policy(scripts),
                                  'Referrer-Policy': 'no-referrer', 'Cache-Control': 'no-store'}


def serve(h, root):
    """Answer the request of the handler `h` (a launch.Setup): this workstation only. The gates of the local network and of the relay already refuse a route « poste »;
    said again here, with the loopback address and an address without any parameter: nothing of the request enters the document."""
    if h._lan() or h._relay() or h.client_address[0] not in ('127.0.0.1', '::1') or h.path != PATH:
        return h._json({'error': 'introuvable'}, 404)
    try:
        body, headers = build(root)
    except (OSError, ValueError):
        return h._json({'error': 'vue satellite illisible'}, 500)
    h._framed_csp = headers.pop('Content-Security-Policy')      # Setup.end_headers: this policy, no-store, framed by the suite only
    del headers['Cache-Control']
    h.send_response(200)
    for name, value in headers.items():
        h.send_header(name, value)
    h.send_header('Content-Length', str(len(body)))
    h.end_headers()
    h.wfile.write(body)
    return None
