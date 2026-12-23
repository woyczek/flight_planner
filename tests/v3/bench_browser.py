"""The ONE way a Chromium is launched by the bench and by every script that takes pages of the suite (captures, probes, replays): the network wall of the browser.

Three locks, kept TOGETHER (Sécurisation and the ergonomist, 23 Dec 2026):
  * a dead PROXY (`--proxy-server=http://127.0.0.1:9`, bypass `localhost;127.0.0.1;[::1]` only, never `<-loopback>`): everything else, a name, an address written in digits,
    ws:// and wss://, the fetches of a service worker, goes to a proxy that nobody listens to and fails;
  * the RESOLVER (`--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost`): no name resolves but the local ones;
  * the ROUTE of Playwright, decided on `urllib.parse.urlsplit(url)` and never on a text pattern: scheme http, https, ws or wss, host exactly localhost, 127.0.0.1 or ::1, NO
    user name nor password (`http://localhost@evil.example/` has the host evil.example); and `service_workers='block'` in every context.
A Chromium launched anywhere else is not covered (only a firewall of the workstation would be, the user's decision): the static case I121 looks for it in tests/ and tools/.

Use from a script outside the bench:  `sys.path.insert(0, '<repo>/tests/v3'); import bench_browser as BB`, then
    browser = BB.launch(pw, executable_path=..., args=[...])          # contexts and pages made from it are walled
    ctx = BB.launch_persistent(pw, user_data_dir, executable_path=..., args=[...], viewport=...)
and `BB.wall(ctx)` for a context that came from somewhere else (idempotent: the route only; the proxy and the resolver cannot be added afterwards).
"""
import re
import urllib.parse
from pathlib import Path

LOOPBACK = ('localhost', '127.0.0.1', '::1')
NETWORK_SCHEMES = ('http', 'https', 'ws', 'wss')
LOCAL_SCHEMES = ('data', 'blob', 'about')       # no connection of their own
PROXY = 'http://127.0.0.1:9'
WALL_ARGS = ('--proxy-server=' + PROXY, '--proxy-bypass-list=localhost;127.0.0.1;[::1]',
             '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost')


def allowed(url):
    """True for an address the wall lets through: a local scheme, or a network scheme to localhost / 127.0.0.1 / ::1 with no user name nor password."""
    try:
        u = urllib.parse.urlsplit(str(url))
        scheme, host = u.scheme.lower(), u.hostname
        if scheme in LOCAL_SCHEMES:
            return True
        if scheme not in NETWORK_SCHEMES or host not in LOOPBACK or u.username is not None or u.password is not None or '@' in u.netloc:
            return False
        u.port                                   # a port that is not a number raises: refused
        return True
    except ValueError:
        return False


def _route(route):
    if allowed(route.request.url):
        route.continue_()                        # the last of the chain: the routes registered after this one (a stub, a fake launcher) are asked first
    else:
        route.abort('blockedbyclient')


def wall(ctx):
    """The route of the wall on a context (once: a second call does nothing).  A web socket is not seen by the route of Playwright (and a route_web_socket that refuses blocks the sync API, measured 23 Dec 2026): ws:// and wss:// are refused by the proxy and the resolver, case I121 proves it."""
    if getattr(ctx, '_sog_wall', False):
        return ctx
    ctx._sog_wall = True
    ctx.route(re.compile(r'.*'), _route)
    return ctx


def _args(args):
    return [*args, *WALL_ARGS]


def launch(pw, executable_path=None, args=(), **kw):
    """A walled Chromium: the three locks. The browser it returns makes walled contexts (`new_context`, `new_page`): no service worker and the route."""
    if executable_path:
        kw['executable_path'] = executable_path
    browser = pw.chromium.launch(args=_args(args), **kw)
    new_context, new_page = browser.new_context, browser.new_page

    def walled_context(**o):
        o.setdefault('service_workers', 'block')
        return wall(new_context(**o))

    def walled_page(**o):
        o.setdefault('service_workers', 'block')
        page = new_page(**o)
        wall(page.context)
        return page
    browser.new_context, browser.new_page = walled_context, walled_page
    return browser


def launch_persistent(pw, user_data_dir, executable_path=None, args=(), **kw):
    """A walled persistent context (a browser closed and opened again with its storage kept)."""
    if executable_path:
        kw['executable_path'] = executable_path
    kw.setdefault('service_workers', 'block')
    return wall(pw.chromium.launch_persistent_context(user_data_dir, args=_args(args), **kw))


_LAUNCH = re.compile(r'\b(?:chromium|firefox|webkit)\.launch(?:_persistent_context)?\s*\(')
EXEMPT = ('bench_browser.py', 'net_wall_probe.py')


def unwalled_launches(root):
    """['path:line', …] of the browser launches of tests/ and tools/ that do not go through this module (the two files of the wall itself are exempt)."""
    found = []
    for folder in ('tests', 'tools'):
        for p in sorted((Path(root) / folder).rglob('*.py')):
            if p.name in EXEMPT:
                continue
            try:
                lines = p.read_text(encoding='utf-8', errors='replace').splitlines()
            except OSError:
                continue
            found += [f'{p.relative_to(root).as_posix()}:{i}' for i, ln in enumerate(lines, 1) if _LAUNCH.search(ln)]
    return found
