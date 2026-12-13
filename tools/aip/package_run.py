"""The complete eAIP package inside « Mettre à jour » (SOG-0746 lot E, amended on the word of the user, 11 Dec 2026: « zip: yes, you may download automatically… there is no added value in making the user take it »).

It is the way of the EAD in « Mettre à jour » (tools/aip/ead_run.py), for the sources whose profile takes the complete package from the site of the publisher (`intake` holds `fetch` and `deposit-package`, `host` in
the table `aip.sites.PACKAGES`: the Netherlands, Estonia):

  · `plan(...)` is the FIRST step, made by the page when the user presses « Mettre à jour », BEFORE anything is taken: for each such source of the zones asked, the `find` of tools/aip/package_fetch.py (the page of
    the downloads, then one `Range` request: TWO requests, ONE when the edition in force is already installed), and what it says — the edition, the weight, whether it is already installed, too heavy, without room, not
    announced, or unavailable — so that the update can announce, BEFORE leaving, what it will take and its weight, and the true number of requests. Nothing is taken, nothing is written.
  · The TAKE is not here: the page takes each package of the plan with the ordinary verb `base/package { source, action: 'take', edition }` (tools/regen/base_package.py), one at a time, with the edition that the plan
    announced (`package_fetch.take` refuses another one: `changed`) and the controls of `find` REDONE (the weight ceiling of the code, the room on the disk, one request at a time, the wall deadline, the closed table, the address
    derived from the table). A package that fails stops nobody. ONE way in: `base/update` takes no package argument and has no package phase.

What it takes is written exactly like a package that the user drops (`base_upload.receive`): the update then builds the zone as for any new file. Nothing here opens a socket: the caller gives the opener (the
launcher's hardened one; the cases give a made-up site). Never part of the start of the launcher: only by the gesture of the user, inside « Mettre à jour »."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from aip import package_fetch, sites, sources  # noqa: E402
from aip.site_fetch import SiteError  # noqa: E402

MAX_PACKAGES = 4      # the packages TAKEN by ONE update: above, the others wait for the next one (a request that names more is refused by the caller)
MAX_FINDS = 8      # the sources LOOKED AT by one plan (two requests each at most, so 16 requests at most): the cap of the requests of a plan, whatever the number of sources


def candidates(zones):
    """The profiles of the zones asked that take their complete package from a site: `[profile]`, by source identifier, filtered FIRST (the zones), cut AFTER (at MAX_FINDS: the number of sources that a plan looks at)."""
    out = []
    for sid, p in sorted(sources.load().items()):
        site = sites.package_of(p.get('host'))
        if p['zone'] in zones and site is not None and site.get('source') == sid and {'fetch', 'deposit-package'} <= set(p['intake']):
            out.append(p)
    return out[:MAX_FINDS]


def _state(found):
    """The state that the plan gives to the answer of a `find`: to-take | installed | too-large | no-space | unannounced."""
    cur = found['current']
    if cur['installed']:
        return 'installed'
    if cur['size'] is None:
        return 'unannounced'
    if cur['over']:
        return 'too-large'
    if not found['space']:
        return 'no-space'
    return 'to-take'


def plan(data, zones, opener, today=None, cancelled=None):
    """What an update would take, WITHOUT taking anything: `{ sources: [{ source, zone, host, state, edition, name, size, free, max, requests }], requests, bytes }`. `state` is one of the states of `_state`, or `unavailable` (with `reason`, a reason of
    `package_fetch.SiteError`) when the site could not be read: the others go on. `requests` is the TRUE number made here (the page and the one `Range` of each source); `bytes` the weight of what would be taken. `free` (the room of the disk) and `max`
    (the ceiling of the row) are there so that a package that is not taken can say why with the figures. The sources are looked at in the order of their identifiers and the plan stops when MAX_PACKAGES are to be taken: the others, and those
    that were installed meanwhile, come at the next update (an installed source costs one request and takes no place among the four)."""
    out, requests, total, taking = [], 0, 0, 0
    for p in candidates(set(zones)):
        if cancelled is not None and cancelled() or taking >= MAX_PACKAGES:
            break
        row = {'source': p['id'], 'zone': p['zone'], 'host': p['host']}
        try:
            found = package_fetch.find(p, opener, data, today)
        except SiteError as e:
            out.append({**row, 'state': 'unavailable', 'reason': str(e.reason)[:40], 'requests': 0})
            continue
        cur, state = found['current'], _state(found)
        requests += found['requests']
        total += cur['size'] if state == 'to-take' else 0
        taking += state == 'to-take'
        out.append({**row, 'state': state, 'edition': cur['edition'], 'name': cur['name'], 'size': cur['size'], 'free': found.get('free'), 'max': found.get('max'), 'requests': found['requests']})
    return {'sources': out, 'requests': requests, 'bytes': total}


__all__ = ['MAX_PACKAGES', 'MAX_FINDS', 'candidates', 'plan']
