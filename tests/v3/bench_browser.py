"""The ONE way a Chromium is launched by the bench and by every script that takes pages of the suite (captures, probes, replays): the network wall of the browser.

Three locks, kept TOGETHER (Sécurisation and the ergonomist, 23 Dec 2026):
  * a dead PROXY (`--proxy-server=http://127.0.0.1:9`, bypass `localhost;127.0.0.1;[::1]` only, never `<-loopback>`): everything else, a name, an address written in digits,
    ws:// and wss://, the fetches of a service worker, goes to a proxy that nobody listens to and fails; WebRTC (UDP, which the proxy does not carry) is held to the proxy
    by `--webrtc-ip-handling-policy=disable_non_proxied_udp`;
  * the RESOLVER (`--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost`): no name resolves but the local ones;
  * the ROUTE of Playwright, decided on `urllib.parse.urlsplit(url)` and never on a text pattern: scheme http, https, ws or wss, host exactly localhost, 127.0.0.1 or ::1, NO
    user name nor password (`http://localhost@evil.example/` has the host evil.example); and `service_workers='block'` in every context.
The route is the FIRST line only: a `page.route` of a case that calls `continue_()` sends the request on WITHOUT asking this route (only `fallback()` does); the dead proxy and the
resolver are then the whole wall.  A web socket is not seen by a route at all (and a route_web_socket that refuses blocks the sync API, measured 23 Dec 2026): proxy and resolver.
The caller cannot undo the wall: an argument or an option that changes the proxy, the resolver, the WebRTC policy or the service workers raises ValueError (`undoes`: by the name of the switch, any case, one or two dashes).
A Chromium launched anywhere else is not covered (only a firewall of the workstation would be, the user's decision): the static case I121 looks for it in every .py, .cmd, .bat, .ps1,
.sh and .command of the repository (`unwalled_launches`, by `ast`), and a worker of the bench REFUSES it at run time (`refuse_outside`: BrowserType.launch and the like, a process
that is a Chrome, an Edge or a Chromium).  What the hook and the refusal stop is the ACCIDENT, not a malicious case (a second `sync_playwright()` gets round them): the layer that holds is the ast of I121 over the whole repository,
which also refuses the names of this module that open the door (`_Inside`, `_INSIDE`).

Use from a script outside the bench:  `sys.path.insert(0, '<repo>/tests/v3'); import bench_browser as BB`, then
    browser = BB.launch(pw, executable_path=..., args=[...])          # contexts and pages made from it are walled
    ctx = BB.launch_persistent(pw, user_data_dir, executable_path=..., args=[...], viewport=...)
and `BB.wall(ctx)` for a context that came from somewhere else (idempotent: the route only; the proxy and the resolver cannot be added afterwards).
A script that starts a Chrome by itself (a subprocess with the debugging port) puts `BB.WALL_ARGS` in its arguments: `[chrome, '--headless=new', *BB.WALL_ARGS, ...]`.
"""
import re
import sys
import threading
import urllib.parse
from pathlib import Path

LOOPBACK = ('localhost', '127.0.0.1', '::1')
NETWORK_SCHEMES = ('http', 'https', 'ws', 'wss')
LOCAL_SCHEMES = ('data', 'blob', 'about')       # no connection of their own
PROXY = 'http://127.0.0.1:9'
WALL_ARGS = ('--proxy-server=' + PROXY, '--proxy-bypass-list=localhost;127.0.0.1;[::1]',
             '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost',
             '--webrtc-ip-handling-policy=disable_non_proxied_udp')
UNDOING_ARGS = ('--proxy-server', '--no-proxy-server', '--proxy-bypass-list', '--proxy-pac-url', '--proxy-auto-detect', '--host-resolver-rules', '--host-rules',
                '--force-webrtc-ip-handling-policy', '--webrtc-ip-handling-policy')
_UNDOING_NAMES = frozenset(a.lstrip('-') for a in UNDOING_ARGS)      # the names without their dashes: Chromium reads a switch WITHOUT regard to case and with one dash (measured 23 Dec 2026)
_INSIDE = threading.local()


def undoes(arg):
    """True for a command-line argument that would change the proxy, the resolver or the WebRTC policy: judged on the NAME, without the leading dashes or slashes and without regard to case
    (MEASURED, Chromium of the bench, 23 Dec 2026: `--proxy-server=`, `--Proxy-Server=` and `-proxy-server=` all send the page through that proxy, 7 connections each; `/proxy-server=` is
    refused by Playwright itself, « Arguments can not specify page to be opened »).  A script that starts a Chrome by hand tests its own extra arguments with this function too."""
    return str(arg).lstrip('-/').split('=', 1)[0].strip().lower() in _UNDOING_NAMES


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
    """The route of the wall on a context (once: a second call does nothing).  See the head of this file for what the route does not see."""
    if getattr(ctx, '_sog_wall', False):
        return ctx
    ctx._sog_wall = True
    ctx.route(re.compile(r'.*'), _route)
    return ctx


def _check_options(o):
    """The caller does not undo the wall: no proxy of its own, no service worker allowed."""
    if o.get('proxy') is not None:
        raise ValueError('bench_browser: `proxy=` would undo the network wall')
    if o.get('service_workers', 'block') != 'block':
        raise ValueError("bench_browser: service_workers must stay 'block' (the wall)")


def _args(args):
    for a in args:
        if undoes(a):
            raise ValueError(f'bench_browser: the argument {a} would undo the network wall')
    return [*args, *WALL_ARGS]


class _Inside:
    def __enter__(self):
        _INSIDE.n = getattr(_INSIDE, 'n', 0) + 1

    def __exit__(self, *a):
        _INSIDE.n -= 1


def launch(pw, executable_path=None, args=(), **kw):
    """A walled Chromium: the three locks. The browser it returns makes walled contexts (`new_context`, `new_page`): no service worker and the route."""
    _check_options(kw)
    if executable_path:
        kw['executable_path'] = executable_path
    with _Inside():
        browser = pw.chromium.launch(args=_args(args), **kw)
    browser._sog_walled = True
    new_context, new_page = browser.new_context, browser.new_page

    def walled_context(**o):
        _check_options(o)
        o.setdefault('service_workers', 'block')
        return wall(new_context(**o))

    def walled_page(**o):
        _check_options(o)
        o.setdefault('service_workers', 'block')
        page = new_page(**o)
        wall(page.context)
        return page
    browser.new_context, browser.new_page = walled_context, walled_page
    return browser


def launch_persistent(pw, user_data_dir, executable_path=None, args=(), **kw):
    """A walled persistent context (a browser closed and opened again with its storage kept)."""
    _check_options(kw)
    if executable_path:
        kw['executable_path'] = executable_path
    kw.setdefault('service_workers', 'block')
    with _Inside():
        return wall(pw.chromium.launch_persistent_context(user_data_dir, args=_args(args), **kw))


# ------------------------------------------------------------------------------------------------ the refusal at run time (a worker of the bench)
_LAUNCH_NAMES = ('launch', 'launch_persistent_context', 'connect_over_cdp', 'connect')
_PROGRAM = re.compile(r'(?:^|[\\/])(?:chrome|chromium|msedge|headless_shell|chrome-headless-shell)(?:\.exe)?$|\b(?:chrome|msedge|chromium)(?:\.exe)?\b.*--(?:headless|remote-debugging)|\bstart\s+(?:""\s+)?(?:chrome|msedge)\b', re.I)
_HOOKED = []


def refuse_outside(pw, processes=True):
    """From now on, in THIS process, BrowserType.launch, launch_persistent_context, connect_over_cdp and connect of this playwright raise unless it is `launch` / `launch_persistent` of this module that
    calls them; and a process that is a Chrome, an Edge or a Chromium (Popen, os.system, startfile) raises PermissionError (the audit hook, once).  A case cannot start a browser without the wall."""
    def guard(orig, what):
        def refused(*a, **k):
            if getattr(_INSIDE, 'n', 0) <= 0:
                raise RuntimeError(f'bench_browser: {what} outside bench_browser.launch is refused (a browser without the network wall)')
            return orig(*a, **k)
        return refused
    for bt in (pw.chromium, pw.firefox, pw.webkit):
        for name in _LAUNCH_NAMES:
            orig = getattr(bt, name, None)
            if orig is not None:
                setattr(bt, name, guard(orig, f'{type(bt).__name__}.{name}'))
    if processes:
        refuse_processes()


def refuse_processes():
    if _HOOKED:
        return
    _HOOKED.append(1)

    def hook(event, args):
        if getattr(_INSIDE, 'n', 0) > 0:
            return
        text = None
        if event == 'subprocess.Popen':
            argv = args[1] if len(args) > 1 else ()
            if isinstance(argv, (list, tuple)):
                items = [str(a) for a in argv]
            else:                                   # on Windows the arguments reach the hook already joined in ONE command line
                import shlex
                try:
                    items = [t.strip('"') for t in shlex.split(str(argv), posix=False)]
                except ValueError:
                    items = [str(argv)]
            first = str(args[0] or (items[0] if items else ''))
            shell = re.search(r'(?:^|[\\/])(?:cmd|sh|bash|zsh|powershell|pwsh)(?:\.exe)?$', first, re.I)
            if _PROGRAM.search(first) or (shell and _PROGRAM.search(' '.join(items))):     # the PROGRAM that starts, or the command that a shell is given
                raise PermissionError(f'bench_browser: starting a browser outside bench_browser.launch is refused ({first})')
        elif event in ('os.system', 'os.startfile', 'os.exec', 'os.spawn'):
            text = ' '.join(str(a) for a in args[:2])
            if _PROGRAM.search(text):
                raise PermissionError('bench_browser: starting a browser outside bench_browser.launch is refused')
    sys.addaudithook(hook)


EXEMPT = ('tests/v3/bench_browser.py', 'tests/v3/bench_browser_selftest.py', 'tests/v3/net_wall_probe.py')   # by FULL relative path, never by file name
SKIP_DIRS = ('_archives', 'data', 'node_modules')                       # the archives are not run; data/ is the data of the workstation (never read by the bench)
_BROWSER_WORDS = re.compile(r'chromium|msedge|chrome|headless_shell|webkit|firefox', re.I)
_LAUNCH_ATTRS = ('launch', 'launch_persistent_context', 'connect_over_cdp', 'connect')
_PROCESS_CALLS = ('Popen', 'run', 'call', 'check_call', 'check_output', 'system', 'startfile', 'spawn', 'spawnl', 'spawnv', 'execv', 'execl')
_CHEAP = re.compile(r'chromium|firefox|webkit|msedge|chrome|headless_shell|browser_?type|--headless|--remote-debugging|_inside', re.I)
_TEXT_LINE = re.compile(r'(?<![\w.-])(?:chromium|msedge|chrome|headless_shell)(?:\.exe)?(?![\w-])|--remote-debugging|--headless', re.I)


def _files(root):
    """The .py, .cmd, .bat, .ps1, .sh and .command files of the repository (tracked and not ignored, by git; else a walk), without the archives, data/ and node_modules."""
    import subprocess
    root = Path(root)
    try:
        out = subprocess.run(['git', '-C', str(root), 'ls-files', '--cached', '--others', '--exclude-standard'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
        names = [n for n in out.stdout.splitlines() if n] if out.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        names = None
    if not names:
        names = [p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()]
    return sorted(n for n in names if n.rsplit('.', 1)[-1].lower() in ('py', 'cmd', 'bat', 'ps1', 'sh', 'command') and n.split('/')[0] not in SKIP_DIRS and (root / n).is_file())


def _first_word(call):
    """The text of what a process call runs: the first item of a list, or the string/name itself."""
    import ast
    if not call.args:
        return ''
    a = call.args[0]
    if isinstance(a, (ast.List, ast.Tuple)):
        a = a.elts[0] if a.elts else None
    return ast.unparse(a) if a is not None else ''


def _py_findings(text):
    """[line numbers] of the code that starts or reaches a browser outside bench_browser, by the SYNTAX (ast): a `launch` whatever the line breaks, an alias (`f = pw.chromium.launch`), connect_over_cdp,
    getattr(pw, 'chromium'), the browser type itself (`pw.chromium`, but not `.executable_path` of it), and every process call (Popen, run, call, system, startfile ...) whose program is a Chrome, an Edge or a Chromium."""
    import ast
    tree = ast.parse(text)
    lines, path_only = set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr == 'executable_path':
            path_only.add(id(node.value))           # `p.chromium.executable_path`: reads where the browser is, starts nothing
    for node in ast.walk(tree):
        if (isinstance(node, ast.Attribute) and node.attr in ('_Inside', '_INSIDE')) or (isinstance(node, ast.Name) and node.id in ('_Inside', '_INSIDE')):
            lines.add(node.lineno)                  # the counter that opens the door of `refuse_outside`: only this module may use it
        if isinstance(node, ast.Attribute):
            if node.attr in _LAUNCH_ATTRS and re.search(r'chromium|firefox|webkit|browser_?type', ast.unparse(node.value), re.I):
                lines.add(node.lineno)
            elif node.attr in ('chromium', 'firefox', 'webkit') and id(node) not in path_only and not isinstance(node.ctx, ast.Store):
                lines.add(node.lineno)              # reaching the browser type at all: the launch can be made far from here
        elif isinstance(node, ast.Call):
            fn = node.func
            name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, 'id', '')
            if name in _PROCESS_CALLS and _BROWSER_WORDS.search(_first_word(node)):
                lines.add(node.lineno)
            if name == 'getattr' and len(node.args) >= 2 and isinstance(node.args[1], ast.Constant) and node.args[1].value in ('chromium', 'firefox', 'webkit', 'launch', 'launch_persistent_context'):
                lines.add(node.lineno)
    return sorted(lines)


def unwalled_launches(root, exempt=EXEMPT):
    """['path:line', ...] of the browser launches of the repository (tests/, tools/, frame/, modules/, docs/, the launchers .cmd/.sh ...) that do not go through this module.  .py files by `ast` (a text
    pattern per line misses a call cut over two lines or an alias); .cmd/.bat/.ps1/.sh/.command by the line (a name of browser or --headless outside a comment); a .py file that does not parse is read by the
    line too.  Exempt: the three files of the wall (the module, its stand-ins, the probe), by FULL relative path."""
    found = []
    for rel in _files(root):
        if rel in exempt:
            continue
        try:
            text = (Path(root) / rel).read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        hits = []
        if not _CHEAP.search(text):
            continue                                   # no word of a browser at all: nothing to parse
        if rel.endswith('.py'):
            try:
                hits = _py_findings(text)
            except (SyntaxError, ValueError):
                hits = [i for i, ln in enumerate(text.splitlines(), 1) if _TEXT_LINE.search(ln) and not ln.lstrip().startswith('#')]
        else:
            hits = [i for i, ln in enumerate(text.splitlines(), 1) if _TEXT_LINE.search(ln) and not re.match(r'\s*(#|rem\b|::|//)', ln, re.I)]
        found += [f'{rel}:{i}' for i in hits]
    return found
