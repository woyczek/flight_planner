"""Why a job of the launcher ended badly: ONE word of a closed list, set once at the end of the job (`Job.data['cause']`), standard library only.

The frame says « {job}: failed. Report it. » for every failure, the same for a publisher site that is down, a 429 and a defect of ours. The word lets it
tell them apart. Words only: never the text of an error, an address, a path or a status number (the status stays in the result, per source).

  internal    ours, or unknown: any doubt stays here (the site is never accused wrongly)   — the frame invites to report it
  unreadable  the file received can no longer be read (a format that changed: a job for us)  — the frame invites to report it too
  refused     the site answers and refuses (401, 403, 404, 429…)
  unreachable the site does not answer (timeout, connection refused or reset, HTTP 5xx or 408, TLS failure)
  offline     OUR network is missing (name not resolved, network or host unreachable)
  input       what the pilot gave cannot be taken (a name the page cannot give back, nothing useful in the zip, a path refused, a zip too big): neither the site nor us
  ''          not a failure (done, cancelled, given way to a gesture, nothing to fetch, a synchronisation under way)

A job with several causes (a download of several sources) has ONE: the first of CAUSES, which is in this order of priority (the ergonomist, 29 Dec 2026):
internal > unreadable > refused > unreachable > offline > input. The cause of each source stays in the result, as before (`failed[].error`)."""
import errno
import json
import urllib.error
import xml.etree.ElementTree as ET
import zipfile

CAUSES = ('internal', 'unreadable', 'refused', 'unreachable', 'offline', 'input')      # the closed list, in order of priority
QUIET = ('cancelled', 'yielded', 'nothing-to-fetch', 'syncing')      # reasons of a result that is not ok but is not a failure
# what the pilot gave: the codes of base/pickup (`failed[].error`) and the reasons of the verbs that read a file the pilot chose
INPUT = ('nothing-to-take', 'unsafe-path', 'rename-file', 'BadZipFile', 'no-file', 'too-large', 'too-big', 'too-many', 'changed')
OFFLINE_ERRNO = (errno.ENETUNREACH, errno.EHOSTUNREACH, errno.ENETDOWN, 10051, 10065)      # 10051 / 10065 : WSAENETUNREACH / WSAEHOSTUNREACH
UNREADABLE = (zipfile.BadZipFile, json.JSONDecodeError, UnicodeDecodeError, ET.ParseError)


def known(value):
    """The word when it is of the closed list, else '' (what a file of the journal says is never trusted)."""
    return value if isinstance(value, str) and value in CAUSES else ''


def worst(causes):
    """The cause of a job from the causes of its parts: the first of CAUSES that occurs, '' when none."""
    return next((c for c in CAUSES if c in causes), '')


def of_status(status):
    """An HTTP answer: 5xx and 408 are a site that does not answer well (unreachable); every other error answer is a refusal."""
    return 'unreachable' if isinstance(status, int) and (status >= 500 or status == 408) else 'refused'


def of_item(item):
    """One failure of a source or of a file (`failed[]` of a result: { error, status?, offline? }): its word; a code not known here is internal."""
    err = item.get('error') if isinstance(item, dict) else None
    if err == 'network':
        return 'offline' if item.get('offline') is True else 'unreachable'
    if err == 'http':
        return of_status(item.get('status'))
    if err == 'parse':
        return 'unreadable'
    if isinstance(err, str) and (err in INPUT or err.startswith('zip over ')):
        return 'input'
    return 'internal'


def of_exception(exc):
    """The word of an exception that stopped a job: from its TYPE, never its text. A local file error (disk, rights) is internal, not a network one."""
    if isinstance(exc, urllib.error.HTTPError):
        return of_status(exc.code)
    if isinstance(exc, urllib.error.URLError):
        return of_exception(exc.reason) if isinstance(exc.reason, BaseException) else 'unreachable'
    names = {k.__name__ for k in type(exc).__mro__}      # by name: this module opens no network and imports no network module (K2414), `socket.gaierror` and `ssl.SSLError` are known by their names
    if 'gaierror' in names or getattr(exc, 'errno', None) in OFFLINE_ERRNO or getattr(exc, 'winerror', None) in OFFLINE_ERRNO:
        return 'offline'
    if isinstance(exc, (TimeoutError, ConnectionError)) or 'SSLError' in names:
        return 'unreachable'
    return 'unreadable' if isinstance(exc, UNREADABLE) else 'internal'


def of_result(res):
    """The word of a result that FAILED (`ok` is False, nothing else: a read of a state has no `ok` and is a success): the worst cause of its `failed` items,
    else of its `reason`; '' for a reason that is no failure."""
    if not isinstance(res, dict) or res.get('ok') is not False or res.get('reason') in QUIET:
        return ''
    items = [of_item(x) for x in res.get('failed') or () if isinstance(x, dict)] if isinstance(res.get('failed'), list) else []
    if items:
        return worst(items)
    reason = res.get('reason')
    return 'input' if reason in INPUT else 'unreadable' if reason == 'unreadable' else 'internal'


def of(state, result, exc=None):
    """The cause of a job that ended: `exc` (the exception that stopped it) when there is one, else its result; '' unless it failed."""
    if state == 'cancelled':
        return ''
    if exc is not None:
        return of_exception(exc)
    return of_result(result) if state == 'done' else 'internal' if state == 'error' else ''
