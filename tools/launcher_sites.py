"""The sites that the LAUNCHER itself reads, said by the view of the sites (`GET /__setup/sites`, group `launcher`; the ergonomist, 23 Dec 2026).

The screen says what the suite contacts; what a PAGE may contact is the policy of the page (the other groups of the view), what the LAUNCHER contacts for its own work is said here. Nothing is written
by hand: every row is DERIVED, when it is asked, from the closed tables of the launcher (tools/net_hosts.py, aip.sources.HOSTS, chart_cache.HOSTS, proc_sia.SIA_HOSTS, vatspy.HOSTS: the live
dicts, never a copy), so a host added to a table is in the view at once. The relay of the pages (`launch.NET_HOSTS`) is not here: it is the group `relay`, a read that a page asks for.

A row is `{ host, what, when, bound, page, steps }`, one per host and per reason (a host that serves two readings, the SIA, has two rows), sorted by host then reason; every value is a CODE of a closed list, never a
sentence (the words are the screen's, in four languages; the help says them from tools/help_sites.py):
  · `what` (WHAT): base (the aeronautical base of a country), nat (the tracks of the North Atlantic of the day: a zone, not a country), eaip (the sites of the publishers of an eAIP), procedures (the procedures of a field), charts (the charts that the map opens), aircraft (the types of
    aircraft), weather (the world forecast), bookings (the ATC bookings of VATSIM), ead (the EAD, with the account of the pilot), pypi (the optional libraries), rad (the restrictions of route of
    EUROCONTROL), sectors (the boundaries of the controllers of VATSIM), ground (the ground layer of a field: taxiways, stands, holding points);
  · `when` (WHEN), what STARTS the read, taken from the code and never from a column filled by hand:
      - `auto`: the launcher starts it by itself, with no need and no page (the keeper of the world weather, `weather_keep`, unless it is stopped); it always has a bound;
      - `need`: it starts because a need asks for it, never by itself: a flight (the RAD, the tracks of the North Atlantic of a route that crosses 30° W: the zone `nat` has TWO rows, this one and the `page-open` one), a field (its procedures, then its ground layer); the key of `regen_policy.AUTO_OK` is classed `need` in AUTO_KIND;
      - `page-open`: it starts when a screen opens, the screens being NAMED by the row (`page`): the zone `nat` of `base/update` (AUTO_KIND), opened by the screens of PAGE_OF;
      - `gesture`: only when the pilot asks (a button, a click on a chart, an import, a library to install): every other row, the ATC bookings (the button « Fetch VATSIM » of the planning of the orders) and the charts
        (the click on the title of a chart of « Cartes de vol ») included: the code of the pages says so (case K2943);
  · `bound` (BOUNDS), the limit that the code keeps, None when the code keeps none that it can state as one of these: every-6h (one run of the forecast every six hours, `weather_keep.RUN`), per-cycle (at most
    one request per AIRAC cycle for each field or archive: the procedures, `regen_auto`; the RAD, one archive per address and cycle), per-terrain-retry (the ground layer: a field held for the cycle is not
    asked again, `ground._held`; after a FAILURE a field is not asked again by itself before a wait that grows with its failures in a row, the steps `ground.RETRY_STEPS`, said in `steps`);
  · `steps`: None, except for `per-terrain-retry`: the list `[[failures, seconds], …]` of `regen.ground.RETRY_STEPS`, read from the code NOW (`const`) and never copied: the words of the bound are made from it;
  · `page`: the screens that open the read, a LIST of codes of `jobs_view.SCREEN`, on a `page-open` row (never empty) and None on every other; the list is PAGE_OF, derived from the code of the pages: the callers of the
    refresh of the zone nat (`AeroDB.natEnsure`, the one sender of `base/update` with `auto: true`) that run when a screen opens are the module `maps` (the button « Read the NAT tracks » of `fuel` is a gesture; the need of a flight is NEED_CALLERS); a case (K2943) reads the text of the pages and fails on a caller that the table
    does not name, or on a screen that the table names and that no longer calls.
Every key of `regen_policy.AUTO_OK` is CLASSED in AUTO_KIND (a case fails on a key that is added without its class); a key that is not classed is said `auto` (the most open word) until it is.
Standard library only; nothing here touches the network."""
import importlib
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import regen_auto  # noqa: E402  (the keys of the two verbs that it judges: the procedures of a field, the RAD)

WHAT = ('base', 'nat', 'eaip', 'procedures', 'charts', 'aircraft', 'weather', 'bookings', 'ead', 'pypi', 'rad', 'fra', 'sectors', 'ground')
WHEN = ('auto', 'need', 'page-open', 'gesture')
BOUNDS = ('every-6h', 'per-cycle', 'per-terrain-retry')
# the class of every key of regen_policy.AUTO_OK: what starts the read of this verb (`need`, `page-open`) or None when the verb contacts no host of the tables (base/charts-build reads the charts that are
# already on the disk, vfr/build compiles them: neither opens a connection, the downloads that feed them are vfr/fetch and the pilot's gestures)
AUTO_KIND = {('ground', 'fetch'): 'need', regen_auto.KEY: 'need', regen_auto.RAD_KEY: 'need', ('base', 'update'): 'page-open', ('base', 'charts-build'): None, ('vfr', 'build'): None}      # regen_auto.KEY: proc/eaip-fetch
# the screens that open a `page-open` read, by key of AUTO_OK: the modules whose code calls the refresh (frame/aerodb/aerodb.js `natEnsure`, called without `force` by modules/maps/data.js and, at its opening and when it
# comes back to the foreground, by modules/fuel/module.js); the order is the one of the sentence of the help (« la Carte ou Carburant »)
PAGE_OF = {('base', 'update'): ('maps',)}
# the files of the FRAME that ask the refresh of the zone nat because a FLIGHT needs it (frame/aerodb/base_absent.js: a line `{ layer: 'nat' }` of the needs of a route that crosses 30° W; `natEnsure({ why: 'flight-plan' })`): the second reason that the row of the nat says, `need` (case K2943 reads the pages and fails on a caller that is not named here, or on a name that no longer calls)
NEED_CALLERS = ('frame/aerodb/base_absent.js',)
RANK = {k: i for i, k in enumerate(WHEN)}      # the most open word wins when a host is read in two ways for the same reason (except when `add` says `alone`: the nat, read by a screen AND by a flight, says both)


def const(module, name):
    """The value of a constant of another module, read NOW (never copied here): how the bound of a row takes its numbers from the code that keeps them (`const('weather_keep', 'RUN')`; a bound made of steps will read
    `const('regen.ground', 'RETRY_STEPS')` the same way). An absent module or constant raises: a bound never says a number that the code does not hold."""
    return getattr(importlib.import_module(module), name)


def rows(env=None):
    """The rows of the sites that the launcher reads, computed now from the live closed tables; `env`: the environment that stops the keeper of the world weather (the real one by default, `{}` for the
    help, which says the default)."""
    import chart_cache
    import net_hosts
    import proc_sia
    import regen_policy as policy
    import vatspy
    import weather_keep
    base_sources = importlib.import_module('regen.base_sources')
    out = {}

    def kind(key):
        """What starts the read of the verb `key`: its class when it is in AUTO_OK, `gesture` when the verb cannot start by itself."""
        return AUTO_KIND.get(key, 'auto') if key in policy.AUTO_OK else 'gesture'

    def add(hosts, what, when='gesture', bound=None, page=None, steps=None, alone=False):
        for host in hosts:
            key = (host, what, when if alone else '')      # `alone`: one row per class (a reason read in two ways that the pilot must see both)
            row = out.get(key)
            if row is None or RANK[when] < RANK[row['when']]:
                out[key] = {'host': host, 'what': what, 'when': when, 'bound': bound if when != 'gesture' else None, 'page': list(page) if when == 'page-open' else None,
                                  'steps': [list(s) for s in steps] if bound == 'per-terrain-retry' and when != 'gesture' else None}
    zone = {s for z in policy.AUTO_NAT['zones'] for s in base_sources.OWN.get(z, ())}      # the sources of the zone that the page takes by itself
    based = set()
    for source, hosts in net_hosts.BASE_SOURCES.items():
        add(hosts, 'nat' if source == 'nat' else 'base', kind(('base', 'update')) if source in zone else 'gesture', None, PAGE_OF.get(('base', 'update'), ()))
        if source == 'nat' and NEED_CALLERS:
            add(hosts, 'nat', 'need', None, (), None, True)      # the same zone, asked by a flight (`NEED_CALLERS`)
        based.update(hosts)
    add([h for h in net_hosts.publishers() if h not in based], 'eaip')      # a publisher that is also a source of the base is said once, as `base`
    add(proc_sia.SIA_HOSTS, 'procedures', kind(regen_auto.KEY), 'per-cycle')
    add(chart_cache.HOSTS, 'charts')      # a chart is opened by a click on its title (modules/maps/flight_charts.js openTap): a gesture
    add(net_hosts.AIRCRAFT_DB, 'aircraft')
    add(net_hosts.WORLD_WEATHER, 'weather', 'auto' if weather_keep.enabled(env) else 'gesture', f'every-{const("weather_keep", "RUN") // 3600}h')
    add(net_hosts.VATSIM_BOOKINGS, 'bookings')      # the button « Fetch VATSIM » of the planning of the orders: a gesture (the automatic import of the pages is IVAO's)
    add(net_hosts.EAD_ACCOUNT, 'ead')
    add(net_hosts.PYTHON_LIBS, 'pypi')
    add(net_hosts.RAD_HOST, 'rad', kind(regen_auto.RAD_KEY) if importlib.import_module('regen.rad').AUTO_TAKE is True else 'gesture', 'per-cycle')      # the take of the RAD without a gesture is SWITCHED OFF while `regen.rad.AUTO_TAKE` is False (a constant of the code): the row says `gesture` (on demand) then; the class is DEDUCED from the constant and from AUTO_OK, never written by hand (case K2841)
    add(net_hosts.FRA_HOST, 'fra', kind(regen_auto.RAD_KEY) if importlib.import_module('regen.rad').FRA_TAKE is True else 'gesture', 'per-cycle')      # the FRA points taken by the same verb, SWITCHED OFF (`regen.rad.FRA_TAKE`) until the user's word is a commit: off, the host is not contacted by anything and the row says what a pilot's gesture would do once it is on
    add(net_hosts.GROUND_FETCH, 'ground', kind(('ground', 'fetch')), 'per-terrain-retry', (), const('regen.ground', 'RETRY_STEPS'))
    add(vatspy.HOSTS, 'sectors')
    return [out[k] for k in sorted(out)]
