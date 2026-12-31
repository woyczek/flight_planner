"""The CLOSED tables of the hosts that the suite's own scripts and workers may contact (V3, 21 Dec 2026; the ergonomist, Sécurisation).

Why: a site that refuses the honest client must be SAID, never worked round by a browser disguise, and what the suite contacts must be listed in ONE place that a
test launcher and the pilot can read. This module holds the tables of what a script is allowed to open, and the one door that checks them:

  · `BASE_FETCH`: the hosts that `base/fetch` (tools/aero_fetch.py and the fetchers it calls) contacts, with their usage in a few words;
  · `RAD_HOST`: the host of the RAD of EUROCONTROL, taken WITHOUT a gesture at the need of a flight (tools/aero_fetch.py `rad_archive`), apart from `BASE_FETCH` (not a source of base/fetch);
  · `FRA_HOST`: the host of the FRA points of EUROCONTROL (the publication page and the workbook it names), taken at the need of a flight (tools/fra_archive.py), apart from `BASE_FETCH` and from `RAD_HOST` (another host);
  · `AIRCRAFT_DB`: the hosts that AircraftDB/update_aircraft_db.py contacts (types, performance, aliases);
  · `WORLD_WEATHER`, `VATSIM_BOOKINGS`, `EAD_ACCOUNT`, `PYTHON_LIBS`: the hosts of the readers that are not base/fetch (host -> usage), one table each (decisions of 23 Dec 2026);
  · `GROUND_FETCH`: the host of the ground layer of a field (tools/regen/ground.py reads its host HERE and nowhere else: `ground/fetch` is in `regen_policy.AUTO_OK`, so it starts by itself);
  · `USAGE`: the usage of a host as the pilot reads it (« Base aéronautique du pays », « Cartes et procédures », « Météo »...), for the launcher's own tables too;
  · `allowed(tables, url)`: https, the EXACT host (lowercase, no trailing dot, parsed by urllib.parse, never cut by hand), no port (443 written is accepted), no credentials, no
    fragment, no backslash, no internationalised name; anything else is refused. Default: refuse. An empty or unknown table allows nothing;
  · `listing(tables)`: the sorted `(host, usage)` of the tables, computed when asked from the tables themselves (never a frozen copy), without any network access;
  · `publishers()`: the hosts of the publisher sites (eAIP), READ from `aip.sources.HOSTS` and never copied here: one line per host, `PUBLISHER` as their usage;
  · `redirects(tables)`: a redirection handler that follows a redirection only to a host of the same tables, in https, three hops at most (the guard `outbound.SameHost` stays
    in front of the others: this handler is what an opener built here uses in its place);
  · `opener(tables, what, quiet)`: an opener of the launcher (`outbound.opener`: the honest User-Agent, the failure journal; `quiet`: the codes of an expected absence) that cannot leave the tables.

A table only ever REFUSES: it never opens a host that the code did not already contact. A host is added here by a decision (frame/aerodb/DECISIONS.md) and, when it is a
new one, with the word of the user. Standard library only; nothing here touches the network.
"""
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

TOOLS = os.path.dirname(os.path.abspath(__file__))
MAX_HOPS = 3
PUBLISHER = 'Sites d’éditeur (eAIP)'

# the hosts that base/fetch contacts, KEYED BY THE SOURCE of tools/regen/base_sources.SOURCES that contacts them (a host is written ONCE, here); the sources that are only
# a publisher profile (lgs, avinor, navpt, eans, fintraffic...) are not here: their sites are READ from `aip.sources.HOSTS` (`publishers()`). `base/hosts` of the launcher reads this
# table to say, for the countries of the device, the sites that an update will contact; BASE_FETCH below is DERIVED from it.
BASE_SOURCES = {
    'openaip': ('s3.openaip.net',),
    'enaire': ('aip.enaire.es',),
    'airnav': ('www.airnav.ie',),
    'faa': ('services6.arcgis.com', 'nfdc.faa.gov', 'www.faa.gov', 'aeronav.faa.gov'),      # aeronav.faa.gov: the CIFP archive (tools/regen/proc.py CIFP_URL), decision F of 23 Dec 2026
    'faaclass': ('services6.arcgis.com',),
    'avians': ('eaip.avians.is', 'eaip.isavia.is'),
    'ukmil': ('www.aidu.mod.uk',),
    'enr51': ('www.sia.aviation-civile.gouv.fr',),
    'dfs': ('aip.dfs.de',),
    'navcan': ('www.navcanada.ca',),
    'nat': ('nms.aim.faa.gov',),
}
BASE_USAGE = 'Base aéronautique du pays'
# host -> usage, the union of the hosts of BASE_SOURCES (never written a second time); the SIA site serves the base of France AND the charts and procedures
BASE_FETCH = {h: BASE_USAGE for hosts in BASE_SOURCES.values() for h in hosts}
BASE_FETCH['www.sia.aviation-civile.gouv.fr'] = BASE_USAGE + ' ; cartes et procédures'

# A-bis (23 déc. 2026, decisions_hotes) : l'hôte des deux archives du RAD d'EUROCONTROL (/RAD/assets/AIRAC-RAD_DATA/), pris SANS geste, au besoin d'un vol (tools/aero_fetch.py rad_archive : une requête par adresse et par cycle).
# Une table À PART : ce n'est pas une source de base/fetch (base/hosts ne le nomme pas, BASE_FETCH ne le porte pas : son usage n'est pas « Base aéronautique du pays »), et c'est une lecture AUTOMATIQUE (aucun geste) : la liste des sites contactés le dit.
RAD_HOST = {'www.nm.eurocontrol.int': 'RAD EUROCONTROL (automatique, au besoin d’un vol)'}
# 31 Dec 2026 (the user's word, reported by the relay; Sécurisation's design): the host of the FRA points of EUROCONTROL, ONE host, https, a page and the workbook it names (tools/fra_archive.py: no redirection followed, two requests per cycle at most)
FRA_HOST = {'www.eurocontrol.int': 'Points FRA EUROCONTROL (au besoin d’un vol)'}

# the hosts that AircraftDB/update_aircraft_db.py contacts (the base of the aircraft types), host -> usage
AIRCRAFT_DB = {
    'doc8643.icao.int': 'Types d’aéronefs (OACI)',
    'cfapps.icao.int': 'Types d’aéronefs (OACI)',
    'learningzone.eurocontrol.int': 'Types d’aéronefs (EUROCONTROL)',
    'www.wikidata.org': 'Types d’aéronefs (Wikidata)',
    'en.wikipedia.org': 'Types d’aéronefs (Wikipédia)',
    'www.simbrief.com': 'SimBrief',
    'airframedb.com': 'Types d’aéronefs (Airframe DB)',
    'www.aviationfanatic.com': 'Types d’aéronefs (Aviation Fanatic)',
}

# the hosts that the suite's scripts contact outside base/fetch, one closed table each, host -> usage (decisions D to H of the ergonomist, 23 Dec 2026): what an opener of the table may open, and the list of the contacted sites
WORLD_WEATHER = {'nomads.ncep.noaa.gov': 'Météo'}      # the world forecast (NOAA GFS) read by tools/build_world_weather.py
VATSIM_BOOKINGS = {'atc-bookings.vatsim.net': 'Réseaux de vol (VATSIM)'}      # the ATC bookings of VATSIM, by the route /__setup/vatsim-bookings of the launcher (never by a page: it is not in launch.NET_HOSTS)
EAD_ACCOUNT = {'www.ead.eurocontrol.int': 'Base aéronautique (EAD, avec votre compte)'}      # the EAD Basic of EUROCONTROL, with the account of the pilot (tools/proc_ead.py HOST, which keeps its own door)
PYTHON_LIBS = {'pypi.org': 'Bibliothèques Python', 'files.pythonhosted.org': 'Bibliothèques Python'}      # the registry of the optional libraries, by pip in a child (tools/install_libs.py)
GROUND_FETCH = {'overpass-api.de': 'Sol des terrains (OpenStreetMap)'}      # the ground layer of a field (taxiways, stands, holding points), read by `ground/fetch` (tools/regen/ground.py HOST), a verb that the page may start without a gesture (regen_policy.AUTO_OK); decision of 23 Dec 2026

# the usage of the hosts of the launcher's other tables (launch.NET_HOSTS, chart_cache.HOSTS, proc_sia.SIA_HOSTS, vatspy.HOSTS), host -> usage: one place for the words
USAGE = {
    **BASE_FETCH,
    **WORLD_WEATHER,
    **VATSIM_BOOKINGS,
    **EAD_ACCOUNT,
    **PYTHON_LIBS,
    **GROUND_FETCH,
    **RAD_HOST,
    **FRA_HOST,
    'www.aurora.nats.co.uk': 'Cartes et procédures',
    'api.open-meteo.com': 'Météo',
    'nomads.ncep.noaa.gov': 'Météo',      # le synoptique monde (GFS), à la demande seulement (tools/weather_keep.py ; l'utilisateur, 24 déc. 2026)
    'aviationweather.gov': 'Météo',
    'metar.vatsim.net': 'Météo',
    'api.ivao.aero': 'Réseaux de vol (IVAO, VATSIM)',
    'api.vatsim.net': 'Réseaux de vol (IVAO, VATSIM)',
    'data.vatsim.net': 'Réseaux de vol (IVAO, VATSIM)',
    'my.vatsim.net': 'Réseaux de vol (IVAO, VATSIM)',
    'api.github.com': 'Secteurs des contrôleurs',
    'raw.githubusercontent.com': 'Secteurs des contrôleurs',
    'www.simbrief.com': 'SimBrief',
}


def host_of(url, idn=False):
    """The host of an address that may be asked, or None: https, an exact lowercase ASCII name, no port (443 written is accepted), no credentials, no fragment, no backslash. `idn`: an
    internationalised name is accepted in its ASCII form (`xn--…`, a valid one), never in Unicode (the tables never ask for it; the site of the company, set by the pilot, may)."""
    s = str(url)
    if '\\' in s or any(ord(ch) <= 32 or ord(ch) >= 127 for ch in s):
        return None
    try:
        u = urllib.parse.urlsplit(s)
        port = u.port
        host = u.hostname
    except ValueError:
        return None
    if u.scheme != 'https' or not host or host != host.lower() or host.endswith('.') or ('xn--' in host and not (idn and _idna(host))) or u.username is not None or u.password is not None or u.fragment:
        return None
    if port not in (None, 443) or u.netloc != host + (':443' if port == 443 else ''):
        return None
    return host


def ivao_endpoint(url):
    """True for a point of IVAO's own sign-in (authorization, token, revocation): `host_of` accepts it and its host is `ivao.aero` or ends in `.ivao.aero`."""
    host = host_of(url)
    return host is not None and (host == 'ivao.aero' or host.endswith('.ivao.aero'))


def _idna(host):
    """True for an ASCII name whose `xn--` labels decode (IDNA): a punycode that does not decode is not a name."""
    try:
        host.encode('ascii').decode('idna')
        return True
    except UnicodeError:
        return False


def _hosts(tables):
    """The set of the hosts of the tables (dicts, tuples or sets of exact hosts)."""
    out = set()
    for t in tables:
        out |= set(t)
    return out


def allowed(tables, url, idn=False):
    """True only for an address that `host_of` accepts and whose host is in one of the tables. A single table is also accepted."""
    host = host_of(url, idn)
    return host is not None and host in _hosts((tables,) if isinstance(tables, dict) else tables)


def publishers():
    """`{ host: PUBLISHER }` of the publisher sites, READ from `aip.sources.HOSTS` (the closed list derived from the profiles; never copied here)."""
    if TOOLS not in sys.path:
        sys.path.insert(0, TOOLS)
    from aip import sources
    return {h: PUBLISHER for h in sources.HOSTS}


def listing(tables, usage=None):
    """The sorted `(host, usage)` of the tables, computed now from the tables: the usage of a table that is a dict is its value, else the entry of `usage` (USAGE by default)."""
    usage = USAGE if usage is None else usage
    rows = {}
    for t in tables:
        for h in t:
            rows.setdefault(h, (t.get(h) if isinstance(t, dict) else None) or usage.get(h) or '')
    return sorted(rows.items())


class Redirects(urllib.request.HTTPRedirectHandler):
    """A redirection is followed only to a host of the tables, in https, three hops at most; any other is an HTTPError (the request stops, nothing is followed)."""
    max_redirections = MAX_HOPS
    tables = ()
    idn = False

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urljoin(req.full_url, newurl)
        if not allowed(self.tables, target, self.idn):
            raise urllib.error.HTTPError(newurl, code, 'redirect refused: not a host of the table, or not https', headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, target)


def redirects(tables, idn=False):
    """The handler class of `Redirects` for these tables."""
    return type('Redirects', (Redirects,), {'tables': tuple(tables), 'idn': idn})


def opener(tables, what='', quiet=(), idn=False):
    """An opener of the launcher that cannot leave the tables: the honest User-Agent and the failure journal of `outbound`, the redirections of `redirects`; `quiet`: the HTTP codes
    of an expected absence, not written in the journal (`outbound.opener`)."""
    if TOOLS not in sys.path:
        sys.path.insert(0, TOOLS)
    import outbound
    return outbound.opener(redirects(tables, idn), what=what, quiet=quiet)
