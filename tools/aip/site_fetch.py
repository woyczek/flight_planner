"""The capture of an eAIP from the site of its publisher, through a PROFILE (SOG-0744, lot C): the pages that the profile names as `members` are read ONE AT A TIME from the base of the CURRENT edition, and handed to the reader of the family like the pages of a deposited package.

Decision of the ergonomist (1 Dec 2026): read only; a closed list of hosts (`aip.sources.HOSTS`) and a closed table of sites (`aip.sites`); a link is followed only on the SAME host, in https, with no credentials and no query; ONE request at a time, never in parallel; a refusal (403, 429, a page of protection) STOPS the capture and is said — never worked around, never retried under another name of client; the originals are bounded (8 MB a page, 2 MB the page of the editions, 64 MB all together).

Nothing here opens a socket: the caller gives `get(url, limit) -> (body, final_url)` (the launcher's hardened opener, the one that sends `outbound.UA`; the cases give a made-up site). `acquire(profile, get, today)` gives what `common.convert_package` gives, with the proof of the capture (`provenance`: the edition, the address and the hash of each page read).
"""
import datetime
import hashlib
import html
import os
import re
import sys
import urllib.error
import urllib.parse
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import eaip_annexe15 as core  # noqa: E402
from aip import common, readers, sets, sites  # noqa: E402
from aip.common import Refusal  # noqa: E402

MAX_HOME = 2 * 1024 * 1024
MAX_PAGE = 8 * 1024 * 1024
MAX_ALL = 64 * 1024 * 1024
MAX_MEMBERS = 64
_PROTECTION = re.compile(r'just a moment|attention required|captcha|access denied|enable javascript and cookies|request blocked|too many requests', re.I)
_LINK = re.compile(r'<a\b([^<>]*)>([^<]*)</a>', re.I)      # linear: `[^<>]` stops at the next tag (a `<a ` with no `>` never makes the scan start again from each tag)
_HREF = re.compile(r'''href\s*=\s*['"]([^'"]+)['"]''', re.I)
MAX_LIST = 200000      # the part of the page that is searched for the links of the current issue
_LABEL = re.compile(r'(\d{1,2}) ([A-Z]{3}) (20\d{2})\Z', re.A)


class SiteError(Exception):
    """A capture that stops, and why: `reason` is `refused` (403, 429, a page of protection), `changed` (the site is not what the profile expects), `too-large` or `network`; `message` is said to the user."""

    def __init__(self, reason, message):
        super().__init__(message)
        self.reason, self.message = reason, message


def _get(get, url, limit, exact=True, full=False):
    """The body of ONE page, or SiteError: a 403 or a 429 or a page of protection is `refused`; a redirect to another path (any, for a page that was not asked by its exact path) or another host is `changed`; more than `limit` signs is `too-large`."""
    try:
        body, final = get(url, limit)
    except urllib.error.HTTPError as e:
        raise SiteError('refused' if e.code in (403, 429) else 'network', f'the site answers {e.code}') from None
    except (OSError, ValueError):
        raise SiteError('network', 'the site does not answer') from None
    if not isinstance(body, (bytes, bytearray)) or len(body) > limit:
        raise SiteError('too-large', 'a page of the site is larger than the bound')
    try:
        asked, got = urllib.parse.urlsplit(url), urllib.parse.urlsplit(str(final))
        asked.port;got.port
    except ValueError:raise SiteError('changed','invalid publisher address') from None
    if got.scheme != 'https' or got.hostname != asked.hostname or got.port != asked.port or got.username or got.password or (exact and got.path != asked.path):
        raise SiteError('changed', 'the site sent the page from another address than the one asked')
    text = bytes(body[:8192]).decode('utf-8', 'ignore')
    if _PROTECTION.search(text):
        raise SiteError('refused', 'the site answers with a page of protection: nothing more is asked of it')
    retain=getattr(get,'record_validated',None)
    if callable(retain):
        try:retain(url,bytes(body),str(final))
        except (OSError,ValueError):raise SiteError('changed','the original cannot be retained safely') from None
    return (bytes(body), str(final)) if full else bytes(body)


class _IssueLinks(HTMLParser):
    """Bounded anchor labels, including nested spans and icon-only links."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links=[];self.href=None;self.parts=[];self.size=0
    def handle_starttag(self, tag, attrs):
        if tag!='a':return
        if self.href is not None or len(attrs)>32 or len(self.links)>=1024:
            raise SiteError('changed','invalid or excessive issue links')
        values=[v for k,v in attrs if k=='href']
        if len(values)!=1 or not values[0] or len(values[0])>1600:
            raise SiteError('changed','invalid issue link')
        self.href=values[0];self.parts=[];self.size=0
    def handle_data(self, data):
        if self.href is not None:
            self.size+=len(data)
            if self.size>4000:raise SiteError('changed','issue link label exceeds bound')
            self.parts.append(data)
    def handle_endtag(self, tag):
        if tag=='a' and self.href is not None:
            self.links.append((self.href,' '.join(''.join(self.parts).split())));self.href=None


def discover(profile, page, today=None, url=None):
    """`(day, base)` of the CURRENT issue, read on the page of the editions: only a link of the list of the current issue, on the host of the profile, in https, with no credentials and no query, whose path is the one of a base of this site; a day after `today` is not current. SiteError `changed` otherwise."""
    site = sites.site_of(profile.get('host'))
    if site is None:
        raise SiteError('changed', 'the host of the profile has no site in the table')
    current, index = sites.compiled(site)
    found = current.search(page)
    here = url or site['home']
    fragment=found[1] if found else ''
    fragment=fragment[:MAX_LIST]
    # Only complete bounded tags reach HTMLParser; junk after a good link is irrelevant.
    start=0
    while True:
        left=fragment.find('<',start)
        if left<0:break
        right=fragment.find('>',left+1);nested=fragment.find('<',left+1)
        if right<0 or right-left>4096 or 0<=nested<right:
            fragment=fragment[:left];break
        start=right+1
    parser=_IssueLinks();parser.feed(fragment);parser.close()
    if parser.href is not None:raise SiteError('changed','unfinished issue link')
    redirect_day=None
    if site.get('redirect'):
        match=re.fullmatch(site['base']+re.escape(site['redirect']),urllib.parse.urlsplit(here).path)
        if not match:raise SiteError('changed','publisher did not select a dated issue')
        redirect_day=match.groups()
    for href, label in parser.links:
        try:
            target = urllib.parse.urljoin(here, html.unescape(href).strip().replace('\\', '/'))
            u = urllib.parse.urlsplit(target);port=u.port
        except ValueError:continue
        m = index.fullmatch(u.path)
        if u.scheme != 'https' or u.hostname != profile['host'] or u.username or u.password or u.query or u.fragment or port not in (None,443) or not m:
            continue
        try:
            day = datetime.date(*map(int, m.groups()))
        except ValueError:
            continue
        if redirect_day is not None and m.groups()!=redirect_day:
            continue
        if day > (today or datetime.date.today()):
            continue
        if site.get('label') and core_date(label) != day.isoformat():
            continue      # the text of the link names another day than its path
        return day.isoformat(), target[:len(target) - len(site['cut'])]
    raise SiteError('changed', 'the current issue is not on the page of the editions, or its link is not the one of this site')


def core_date(label):
    """The ISO day written « 26 NOV 2026 » in the text of a link, or None."""
    m = _LABEL.fullmatch(label.strip())
    return core.date_of(*m.groups()) if m else None


def _names(profile):
    """The members of the profile as an ordered list of `(role, index or None, name)`; at most MAX_MEMBERS."""
    out = []
    for role, value in (profile.get('members') or {}).items():
        for i, name in enumerate([value] if isinstance(value, str) else value):
            out.append((role, None if isinstance(value, str) else i, name))
    if not out or len(out) > MAX_MEMBERS:
        raise SiteError('changed', 'the profile names no member, or too many')
    return out


def acquire(profile, get, today=None, held=None):
    """`(GeoJSON, points, legs, identity, (effective day, deposit day), provenance)` of the current edition of the site of `profile`: the page of the editions, then each member of the profile, one request at a time, then the reading of the family (`common.convert_package`). Raises SiteError (the capture stops, nothing is written) or Refusal (the pages are not what the reader takes). The edition of the cover must be the one of the link. `held(edition)` true (the set of that edition is already here): None, nothing more is asked of the site."""
    day = today or datetime.date.today()
    site = sites.site_of(profile.get('host'))
    if site is None or 'fetch' not in profile.get('intake', ()) or readers.contract_of(profile['reader']) != 'v1-package':
        raise SiteError('changed', 'this profile is not read from a site')
    home, here = _get(get, site['home'], MAX_HOME, exact=False, full=True)
    if site.get('history') and not re.fullmatch(site['history'], urllib.parse.urlsplit(here).path):
        raise SiteError('changed', 'the site did not send us to the page of the editions')
    edition, base = discover(profile, home.decode('utf-8', 'replace'), day, here)
    pin=getattr(get,'pin_edition',None)
    if callable(pin):
        try:pin(edition)
        except (OSError,ValueError):raise SiteError('changed','the source cache cannot retain the edition safely') from None
    if held is not None and held(edition):
        return None
    members, files, total = {}, [{'key': 'history', 'url': site['home'], 'sha256': hashlib.sha256(home).hexdigest(), 'bytes': len(home)}], 0
    for role, i, name in _names(profile):
        url = base + urllib.parse.quote(name, safe='/')
        body = _get(get, url, MAX_PAGE)
        total += len(body)
        if total > MAX_ALL:
            raise SiteError('too-large', 'the pages of the site are larger than the bound together')
        try:
            text = body.decode('utf-8', 'strict')
        except UnicodeDecodeError:
            raise SiteError('changed', 'a page of the site is not text') from None
        files.append({'key': role if i is None else f'{role}_{i}', 'url': url, 'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)})
        if i is None:
            members[role] = text
        else:
            members.setdefault(role, []).append(text)
    rule, reader = sets.Rule(profile), readers.load(profile['reader'])
    g, n_points, n_legs, info, dates = common.convert_package(reader, profile, rule, members, day)
    if info['latest']['date'] != edition:
        raise SiteError('changed', 'the edition printed on the cover is not the one of the link of the current issue')
    signature = hashlib.sha256(''.join(f['key'] + f['sha256'] for f in files[1:]).encode()).hexdigest()      # the pages of the discovery carry session tokens: the fingerprint is the one of the PAGES of the AIP
    g['captureSha256'] = signature
    g['packageEditionVerified'] = True
    g.setdefault('editionVerified', False)
    return g, n_points, n_legs, info, dates, {'edition': edition, 'base': base, 'files': files, 'signature': signature}


__all__ = ['SiteError', 'Refusal', 'acquire', 'discover']
