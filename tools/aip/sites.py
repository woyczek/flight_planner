"""The CLOSED table of the sites that the launcher reads for an eAIP (SOG-0744, lot C): for each host of `aip.sources.HOSTS` that a profile `fetch`es, WHERE the page of the editions is, how the CURRENT issue is marked on it, and what the path of the base of an edition looks like.

The decision of the ergonomist (1 Dec 2026), host by host: read only, the host is in the closed list, a link is followed only on the SAME host, one request at a time, a refusal (403, 429, a page of protection) stops the capture and is said, never worked around. The patterns are CODE here, not a field of the profile: a profile carries no free pattern (the schema forbids it), the address of a site is decided once, here, and read by the one function that follows it (`aip.site_fetch`).

`SITES[host]`: `home` (the page of the editions, https, on the host), `current` (the text that opens the list of the current issue on that page) and `after` (what closes it: the next or the expired issues), `base` (the path of the base of an edition, with the three groups year, month, day: the DAY the edition is named by), `cut` (the tail of the path of the link that is NOT the base: the index file; the base of the edition is the address without it); for a COLLECTION of PDFs (one document a route, `aip.site_collection`): `menu` (the page of the base that lists the routes), `routes` (the pattern of a route in it), `piece` (the path of the PDF of a route, `{route}`), `checks` (pages of the base that must still say where the PDFs are: a change there stops the capture); optional: `history` (the path of the page of the editions once the site has sent us to it) and `label` (true: the text of the link is a date that must be the one of the path).
"""
import re

SITES = {
    'eaip.eans.ee': {
        'home': 'https://eaip.eans.ee/',
        'current': r'\A',
        'after': r'(?!)',
        'base': r'/(20\d{2})-(\d{2})-(\d{2})/',
        'cut': 'html/index-en-GB.html',
        'redirect': 'html/',
    },
    'ais.lgs.lv': {
        'home': 'https://ais.lgs.lv/aiseaip',
        'current': r'CURRENT ISSUE:',
        'after': r'Next Issues|NEXT ISSUES:|Expired Issues',
        'base': r'/eAIPfiles/20\d{2}_\d{3}_\d{2}-[A-Z]{3}-20\d{2}(?:-Non-AIRAC)?/data/(20\d{2})-(\d{2})-(\d{2})/html/',
        'cut': 'index.html',
    },
    'www.ais.fi': {
        'home': 'https://www.ais.fi/eaip/default.html',
        'current': r'Currently Effective Issue',
        'after': r'Next Issues|NEXT ISSUES:|Expired Issues',
        'base': r'/eaip/\d{3}-20\d{2}_(20\d{2})_(\d{2})_(\d{2})/',
        'cut': 'index.html',
        'menu': 'eAIP/menu.html',
        'routes': r'EF-ENR 3\.2 ([A-Z]{1,2}\d{1,4}[A-Z]?)-en-GB\.html',
        'piece': 'documents/PDF/EF-ENR 3.2 {route}.pdf',
        'checks': (('commands.js', b'readFileAsPdf'), ('navigationCommand.js', b'/documents/PDF')),
    },
    'aim-prod.avinor.no': {
        'home': 'https://aim-prod.avinor.no/no/AIP/',
        'current': r'<h2[^<>]*>\s*(?:Gjeldende utgave|Current issue)\s*</h2>',
        'after': r'<h2',
        'base': r'/no/AIP/View/Index/\d+/(20\d{2})-(\d{2})-(\d{2})-AIRAC/',
        'cut': 'html/index-no-NO.html',
        'history': r'/no/AIP/View/Index/\d+/history-(?:no-NO|en-GB)\.html',
        'label': True,
    },
}


def site_of(host):
    """The row of the table for a host, or None: a host that is not here is read by nobody."""
    return SITES.get(host) if isinstance(host, str) else None


def compiled(site):
    """The two patterns of a row, compiled: `(current .*? after)` and the whole path of the index page of a base."""
    return (re.compile(site['current'] + r'(.*?)(?:' + site['after'] + r'|\Z)', re.S | re.I), re.compile(site['base'] + re.escape(site['cut']), re.A))


PACKAGES = {      # SOG-0746 (lot E): the sites whose COMPLETE eAIP package (a zip) the launcher takes, by the gesture of the user only. Keyed by the host of the PAGE of the downloads (the host of the profile); `source` is the profile; `file_host` the host of the files (the same publisher, registered in `aip.sources.HOSTS`); `link` the whole path of the link of a package, with the named groups y, m, d (a link of another shape is not one); `max_bytes` the weight beyond which nothing is taken (bounded by `aip.package_fetch.CEILING`).
    'www.lvnl.nl': {
        'source': 'lvnl',
        'page': 'https://www.lvnl.nl/diensten/aip/downloads',
        'file_host': 'eaip.lvnl.nl',
        'link': r'/download/(?P<name>AIRAC AMDT \d{2}-(?P<y>20\d{2})_(?P=y)_(?P<m>\d{2})_(?P<d>\d{2})\.zip)',
        'max_bytes': 1024 ** 3,
    },
    'aim.eans.ee': {
        'source': 'eans',
        'page': 'https://aim.eans.ee/en/eaip',
        'file_host': 'aim.eans.ee',
        'link': r'/sites/default/files/forms/aim_published_aip/(?P<name>eAIP (?P<y>20\d{2})-(?P<m>\d{2})-(?P<d>\d{2})\.zip)',
        'max_bytes': 1024 ** 3,
    },
}


def package_of(host):
    """The row of the table of the packages for a host, or None."""
    return PACKAGES.get('aim.eans.ee' if host == 'eaip.eans.ee' else host) if isinstance(host, str) else None
