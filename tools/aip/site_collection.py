"""The capture of a COLLECTION of PDFs from the site of its publisher (SOG-0744, lot C: Finland, the decision of the ergonomist of 1 Dec 2026): ONE reader, ONE assembly.

The page of the editions gives the current issue (`aip.site_fetch.discover`), the menu of the base lists the routes (the INDEX of the publisher), and the PDF of each route is taken ONE AT A TIME and handed to the ordinary writer as a deposit would be (`base_upload.receive`: the same recognition, the same bounds, the same reserve under `local/collections/<source>/`); then the ordinary assembly (`base_upload.assemble`) installs the set — told what the index announced, so that the set says whether the collection is complete against the publisher or only declared complete (a deposit).

The same rules as every capture of a site: read only, the host in the closed list, a link on the SAME host only, a refusal (403, 429, a page of protection) stops the capture and is said, never worked around; the bounds of the collection are the ones of the reserve (120 pieces, 32 MB a piece, 512 MB a source). A PDF of the publisher that the family does not read is a refusal that stops the capture, said with its code: nothing is guessed. The caller gives `get(url, limit) -> (body, final_url)`; nothing here opens a socket.
"""
import datetime
import io
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import safe_json  # noqa: E402
from aip import sets, site_fetch, sites  # noqa: E402
from aip.site_fetch import SiteError, _get, discover  # noqa: E402

MAX_MENU = 16 * 1024 * 1024
MAX_CHECK = 2 * 1024 * 1024


def _held(data, profile, edition):
    """Is the set of THIS edition already installed and verified against the index? Then nothing more is asked of the site."""
    rule = sets.Rule(profile)
    folder = os.path.join(data, 'sia', 'zones', profile['zone'])
    try:
        names = sorted((n for n in os.listdir(folder) if rule.dates_of(n) is not None), reverse=True)
    except OSError:
        return False
    for name in names[:2]:
        path = os.path.join(folder, name)
        if os.path.islink(path):
            continue
        g, why = safe_json.read(path, 32 * 1024 * 1024)
        collection = g.get('collection') if isinstance(g, dict) and not why else None
        if isinstance(collection, dict) and collection.get('edition') == edition and (collection.get('index') or {}).get('verified'):
            return True
    return False


def take(profile, data, get, today=None):
    """`{ ok, edition, pieces, unchanged, result }` of the capture: the routes of the index, one PDF each, the assembly. SiteError stops it (the pieces already in reserve stay: they are the publisher's, each one recognised and bounded)."""
    import base_upload as U
    site = sites.site_of(profile.get('host'))
    if site is None or 'menu' not in site or 'fetch' not in profile.get('intake', ()) or not (profile.get('layout') or {}).get('atomicCollection'):
        raise SiteError('changed', 'this profile is not a collection read from a site')
    day = today or datetime.date.today()
    home, here = _get(get, site['home'], site_fetch.MAX_HOME, exact=False, full=True)
    edition, base = discover(profile, home.decode('utf-8', 'replace'), day, here)
    pin=getattr(get,'pin_edition',None)
    if callable(pin):
        try:pin(edition)
        except (OSError,ValueError):raise SiteError('changed','the source cache cannot retain the edition safely') from None
    if _held(data, profile, edition) and not getattr(get,'needs_revalidation',lambda day:False)(edition):
        return {'ok': True, 'edition': edition, 'pieces': 0, 'unchanged': True, 'result': None}
    try:
        menu = _get(get, base + site['menu'], MAX_MENU).decode('utf-8', 'strict')
    except UnicodeDecodeError:
        raise SiteError('changed', 'the menu of the publisher is not text') from None
    routes = sorted(set(re.findall(site['routes'], menu)))
    if not 1 <= len(routes) <= U.COLLECT_PIECES:
        raise SiteError('changed', 'the list of the routes of the publisher is absent or outside the bounds')
    for name, marker in site['checks']:
        if marker not in _get(get, base + name, MAX_CHECK):
            raise SiteError('changed', 'the publisher changed where its PDFs are')
    for route in routes:
        body = _get(get, base + urllib.parse.quote(site['piece'].format(route=route), safe='/'), U.COLLECT_PIECE)
        if not body.startswith(b'%PDF-'):
            raise SiteError('changed', 'a piece of the publisher is not a PDF')
        code, answer = U.receive(io.BytesIO(body), len(body), route + '.pdf', data)
        if code != 200 or not answer.get('staged'):
            raise SiteError('piece', f"{route}: {answer.get('code') or answer.get('reason') or code}")
    result = U.assemble(data, profile['id'], day, evidence={'routes': routes, 'edition': edition})
    return {'ok': True, 'edition': edition, 'pieces': len(routes), 'unchanged': False, 'result': result}
