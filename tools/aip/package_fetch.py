"""The capture of the COMPLETE eAIP PACKAGE (a zip) of a State from the site of its publisher, by the GESTURE of the user (SOG-0746, lot E: the Netherlands and Estonia). Only the TRANSPORT is new: the zip is read, recognised and written exactly like a package that the user drops (`base_upload.receive` -> `recognise` -> `_profiled_package` -> `_write_pdf_enr`).

Decisions (the ergonomist and Sécurisation, 1 Dec 2026): never part of « Mettre à jour »; two gestures, `find` then `take`; opening the card makes NO request; `find` says the TRUE number of requests (the page, then one `Range` request: TWO; one when the edition in force is already installed); `take` takes only the edition IN FORCE (the next one is named with its date, nothing more) and repeats the controls of `find`; nothing is taken when that edition is already installed; the free room is verified and said by `find`; the deposit by hand stays the way out of every refusal.

The bounds: ONE request at a time; a weight that is a CONSTANT of the code (`CEILING`, 1 GiB) bounding each `max_bytes` of the table `aip.sites.PACKAGES`; no `Content-Length` (here: no total in the `Content-Range` of the 206) or a total over the bound = refused BEFORE any block is read; the stream stops at the bound + 1; free room >= the weight + a margin; 30 minutes at most for a capture and a timeout of the opener for each request, the global deadline checked BETWEEN blocks; NO resume (an interrupted capture starts again from zero); the `Range: bytes=0-0` of `find` is accepted only as a 206 with a `Content-Range` read by a bounded pattern: a 200 or anything else is closed with its body NEVER read; a block is accepted only as a 206 whose `Content-Range` is exactly the block asked and whose body has exactly its length.

Nothing here opens a socket: the caller gives an OPENER with `page(url, limit) -> (body, final_url)` and `range(url, first, last) -> (status, content_range, body)` (the launcher's hardened one, `outbound.UA` and nothing else; the cases give a made-up site). The addresses are derived HERE from the table and the page of the publisher, never given by the page of the launcher."""
import datetime
import html
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from aip import sets, sites, sources  # noqa: E402
from aip.site_fetch import SiteError, _HREF, _LINK, _get  # noqa: E402

CEILING = 1024 ** 3      # the weight of a package, a constant of the CODE: no row of the table may go over it
MARGIN = 1024 ** 3      # the free room that must stay on the disk once the package is taken (the previous package is removed only after the new set is written)
BLOCK = 8 * 1024 * 1024
DEADLINE = 30 * 60
MAX_PAGE = 2 * 1024 * 1024
_RANGE = re.compile(r'bytes ([0-9]{1,13})-([0-9]{1,13})/([0-9]{1,13})\Z', re.A)


def _site(profile):
    """The row of the table for the profile, or SiteError."""
    site = sites.package_of(profile.get('host'))
    need = {'fetch', 'deposit-package'}
    if site is None or site.get('source') != profile.get('id') or not need <= set(profile.get('intake', ())):
        raise SiteError('changed', 'this profile does not take its package from a site')
    return site


def _limit(site):
    """The weight beyond which nothing is taken: the row of the table, never over the constant of the code."""
    return min(int(site['max_bytes']), CEILING)


def _links(profile, site, page, here):
    """`{ISO day: (name, https address)}` of the packages that the page of the downloads links: only a link on the host of the files of the table (the same publisher), in https, with no credentials, no query, no fragment, no port, whose whole path is the one of a package of this site."""
    pattern = re.compile(site['link'], re.A)
    found = {}
    for attrs, _label in _LINK.findall(page):
        match = _HREF.search(attrs)
        if not match:
            continue
        try:      # an address that the page writes badly (a port that is not a number, a bracket) is not a package: it never makes `find` fail
            target = urllib.parse.urljoin(here, html.unescape(match[1]).strip().replace('\\', '/'))
            u = urllib.parse.urlsplit(target)
            m = pattern.fullmatch(urllib.parse.unquote(u.path))
            if u.scheme != 'https' or u.hostname != site['file_host'] or not sources.may_follow(profile, u.hostname) or u.port not in (None, 443) or u.username or u.password or u.query or u.fragment or not m:
                continue
            day = datetime.date(int(m['y']), int(m['m']), int(m['d']))
        except ValueError:
            continue
        found.setdefault(day.isoformat(), (m['name'], urllib.parse.urlunsplit(('https', site['file_host'], urllib.parse.quote(urllib.parse.unquote(u.path), safe='/'), '', ''))))
    return found


def _installed(data, profile, edition):
    """Is a set of THIS edition already installed? (the name of the files of the zone: nothing is opened)"""
    rule = sets.Rule(profile)
    folder = os.path.join(os.path.realpath(data), 'sia', 'zones', profile['zone'])
    try:
        names = os.listdir(folder)
    except OSError:
        return False
    for n in names:
        d = rule.dates_of(n)
        if d is not None and d[rule.start].isoformat() == edition and not os.path.islink(os.path.join(folder, n)):
            return True
    return False


def _ranged(op, url, first, last):
    """`(status, content_range, body)` of ONE ranged request, the errors of the site as SiteError (a 403 or a 429 is `refused`)."""
    try:
        status, crange, body = op.range(url, first, last)
    except urllib.error.HTTPError as e:
        raise SiteError('refused' if e.code in (403, 429) else 'network', f'the site answers {e.code}') from None
    except (OSError, ValueError):
        raise SiteError('network', 'the site does not answer') from None
    if not isinstance(body, (bytes, bytearray)) or len(body) > last - first + 1:
        raise SiteError('too-large', 'the site sent more than was asked')
    return status, crange, bytes(body)


def find(profile, op, data, today=None):
    """What the gesture « find the package » says, with the TRUE number of requests: `{ ok, source, zone, host, requests, max, free, space, current: { edition, name, size (None: not announced), installed, over, ok }, next: { edition, name } | None }`; SiteError when the site refuses or is not what the table expects. Nothing is written."""
    site = _site(profile)
    day = (today or datetime.date.today()).isoformat()
    body, here = _get(op.page, site['page'], MAX_PAGE, exact=False, full=True)
    found = _links(profile, site, body.decode('utf-8', 'replace'), here)
    in_force = [d for d in found if d <= day]
    ahead = sorted(d for d in found if d > day)
    if not in_force:
        raise SiteError('changed', 'no package of the edition in force is linked on the page of the downloads')
    edition = max(in_force)
    name, url = found[edition]
    maximum = _limit(site)
    installed = _installed(data, profile, edition)
    requests, size = 1, None
    if not installed:
        status, crange, _ = _ranged(op, url, 0, 0)
        requests = 2
        m = _RANGE.fullmatch(crange or '') if status == 206 else None      # a 200 or anything else: the body is not read (the opener closes it) and the size stays unannounced
        if m and (m[1], m[2]) == ('0', '0') and int(m[3]) > 0:
            size = int(m[3])
    free = shutil.disk_usage(os.path.realpath(data)).free if os.path.isdir(data) else shutil.disk_usage(os.path.dirname(os.path.realpath(data))).free
    over = size is not None and size > maximum
    space = size is not None and free >= size + MARGIN
    return {'ok': True, 'source': profile['id'], 'zone': profile['zone'], 'host': profile['host'], 'requests': requests, 'max': maximum, 'free': free, 'space': space,
            'current': {'edition': edition, 'name': name, 'size': size, 'installed': installed, 'over': over, 'ok': not installed and size is not None and not over and space},
            'next': {'edition': ahead[0], 'name': found[ahead[0]][0]} if ahead else None, '_url': url}


class Stream:
    """The package as a file-like object for `base_upload.receive`: it asks the site for the next block ONLY when the writer reads (so one request at a time and no second copy on the disk), accepts only a 206 whose `Content-Range` is exactly the block asked, stops at the end, at the deadline, at a request of cancellation, and says why in `error` (the writer then sees a short file and refuses it)."""

    def __init__(self, op, url, total, deadline, cancelled=None, step=None, clock=time.monotonic):
        self.op, self.url, self.total, self.pos = op, url, total, 0
        self.deadline, self.cancelled, self.step, self.clock = deadline, cancelled, step, clock
        self.buffer, self.error = b'', None

    def read(self, n):
        while not self.buffer and self.pos < self.total and self.error is None:
            self._block()
        out, self.buffer = self.buffer[:n], self.buffer[n:]
        return out

    def _block(self):
        if self.cancelled and self.cancelled():
            self.error = SiteError('cancelled', 'the capture was cancelled')
            return
        if self.clock() > self.deadline:
            self.error = SiteError('deadline', 'the capture takes more than the time allowed')
            return
        first, last = self.pos, min(self.pos + BLOCK, self.total) - 1
        try:
            status, crange, body = _ranged(self.op, self.url, first, last)
        except SiteError as e:
            self.error = e
            return
        m = _RANGE.fullmatch(crange or '') if status == 206 else None
        if not m or (int(m[1]), int(m[2]), int(m[3])) != (first, last, self.total) or len(body) != last - first + 1:
            self.error = SiteError('changed', 'the site sent a block that is not the one asked, or the package changed while it was taken')
            return
        self.buffer, self.pos = body, last + 1
        if self.step:
            self.step(self.pos, self.total)


def take(profile, op, data, today=None, cancelled=None, step=None, merge_pending=None, clock=time.monotonic, edition=None):
    """`(answer of the writer, found)` of the capture of the package of the edition IN FORCE: the controls of `find` again (the edition, the size, the room, nothing taken if it is installed), then the blocks, one request at a time, handed to the ordinary writer as a deposit (`receive`). SiteError stops it (nothing is installed, the partial file is removed by the writer); the answer of the writer is `(status, body)` as for a deposit."""
    import base_upload as U
    found = find(profile, op, data, today)
    cur = found['current']
    if edition is not None and cur['edition'] != edition:      # the take is the edition that the plan announced (its weight, its room): the publisher published another one in between
        raise SiteError('changed', 'the publisher has published another edition since the plan: nothing is taken')
    if cur['installed']:
        raise SiteError('changed', 'the edition in force is already installed: nothing to take')
    if cur['size'] is None:
        raise SiteError('too-large', 'the publisher does not announce the weight of the package: it is not taken')
    if cur['over']:
        raise SiteError('too-large', 'the package is heavier than the bound')
    if not found['space']:
        raise SiteError('space', 'there is not enough free room on the disk')
    stream = Stream(op, found['_url'], cur['size'], clock() + DEADLINE, cancelled, step, clock)
    code, answer = U.receive(stream, cur['size'], cur['name'], data, busy=None, merge_pending=merge_pending)
    if stream.error is not None:
        raise stream.error
    return code, answer, found


__all__ = ['CEILING', 'MARGIN', 'BLOCK', 'DEADLINE', 'SiteError', 'Stream', 'find', 'take']
