"""Where the launcher keeps what it must not lose, and what may be evicted: ONE function per nature of state (SOG-0978, the ergonomist, 25 Dec 2026),
standard library only.

Two forms of the suite. The ZIP form (no marker file): everything stays next to the launcher, exactly as before: `<suite>/data`, `<suite>/secrets`,
`<suite>/.launcher`, `<suite>/tools/.<name>.json`. The INSTALLED form (the installer lays a marker file `installed.txt` in the suite folder, one word
of a closed list): the suite folder is read-only for the launcher, and every state goes to a folder of the user.

  keep  (what is kept: one folder, so a backup is one copy)   data/  secrets/  launcher/ (consent, libraries, relock, small settings files)
  cache (what may be evicted: the map cache)                  the cache folder of the system

  Windows  keep %LOCALAPPDATA%\\sog-suite                   cache %LOCALAPPDATA%\\sog-suite\\Cache
  macOS    keep ~/Library/Application Support/sog-suite     cache ~/Library/Caches/sog-suite
  Linux    keep $XDG_DATA_HOME or ~/.local/share/sog-suite  cache $XDG_CACHE_HOME or ~/.cache/sog-suite

The marker gives NO right and switches off no guard (hosts, tokens, relay): it only moves the roots. A marker that is present but unreadable, longer than 64
bytes, not UTF-8 or off the list stops the launcher (`StateRefused('mark')`): it never falls back to the ZIP form, which would write into a shared or
read-only installation folder. The folder of the user comes from the environment of the system; a missing, empty or relative variable is a refusal, never
a temporary folder. Nothing is moved, copied or deleted on an existing computer: the installed form starts empty."""
import hashlib
import os
import stat
import sys

MARKER = 'installed.txt'
FORMS = ('windows', 'deb', 'rpm', 'macos')
NAME = 'sog-suite'
MAX_MARK = 64
START_NAMES = ('lancer.cmd', 'lancer.sh', 'lancer.command')      # the scripts that start the suite, a closed list: each one puts its own name in SOG_START before it starts the launcher


def status_fields(root, env=None, device=False):
    """What `GET /__setup/status` says of the way the suite was installed and started (SOG-0984), for a device on the local network or the relay too: { form, script }, both None for a device (`device`: the request comes from the local network or the relay). `form`: None for the ZIP,
    else the word of the marker (one of FORMS; a marker the launcher refuses reads as None: the status never fails for it). `script`: the name of the script that started the launcher, one of
    START_NAMES, else None (a package menu entry, `python tools/launch.py`): taken from SOG_START and checked against the closed list, never a path or a command line."""
    if device:                      # a paired device of the local network or the relay: nothing of the workstation (same rule as `host` and `lnm`)
        return {'form': None, 'script': None}
    try:
        word = form(root)
    except StateRefused:
        word = None
    name = (os.environ if env is None else env).get('SOG_START')
    return {'form': word, 'script': name if name in START_NAMES else None}


class StateRefused(RuntimeError):
    """The state cannot be placed. `.code` is closed: 'mark' (marker unreadable or off the list), 'env' (a variable of the system is missing or relative),
    'link' (a link where a folder is expected), 'io' (the folder cannot be made). The text never carries a path."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def form(root):
    """None for the ZIP form (no marker); else the word of the marker (one of FORMS). A marker that is not exactly one word of FORMS: StateRefused('mark')."""
    path = os.path.join(root, MARKER)
    if not os.path.lexists(path):
        return None
    try:
        if os.path.islink(path) or not os.path.isfile(path):
            raise StateRefused('mark')
        with open(path, 'rb') as f:
            raw = f.read(MAX_MARK + 1)
        word = raw.decode('utf-8').rstrip('\r\n')
    except (OSError, UnicodeDecodeError):
        raise StateRefused('mark') from None
    if len(raw) > MAX_MARK or word not in FORMS:
        raise StateRefused('mark')
    return word


def _absolute(value):
    """The value of a variable when it is a non-empty absolute path, else None."""
    return value if isinstance(value, str) and value and os.path.isabs(value) else None


def _home(env, platform):
    """The home folder from the environment (never `~`, which a test or a service may bend)."""
    key = 'USERPROFILE' if platform == 'win32' else 'HOME'
    return _absolute(env.get(key))


def keep(root, env=None, platform=None):
    """The folder of what is kept; None for the ZIP form. StateRefused('mark') or ('env') when it cannot be placed."""
    if form(root) is None:
        return None
    env = os.environ if env is None else env
    platform = sys.platform if platform is None else platform
    if platform == 'win32':
        base = _absolute(env.get('LOCALAPPDATA'))
    elif platform == 'darwin':
        home = _home(env, platform)
        base = home and os.path.join(home, 'Library', 'Application Support')
    else:
        home = _home(env, platform)
        base = _absolute(env.get('XDG_DATA_HOME')) or (home and os.path.join(home, '.local', 'share'))
    if not base:
        raise StateRefused('env')
    return os.path.join(base, NAME)


def cache(root, env=None, platform=None):
    """The folder of what may be evicted. ZIP form: `<suite>/.launcher` (the map cache lives in its `chartcache`, as before)."""
    kept = keep(root, env, platform)
    if kept is None:
        return os.path.join(root, '.launcher')
    env = os.environ if env is None else env
    platform = sys.platform if platform is None else platform
    if platform == 'win32':
        return os.path.join(kept, 'Cache')
    home = _home(env, platform)
    if platform == 'darwin':
        base = home and os.path.join(home, 'Library', 'Caches')
    else:
        base = _absolute(env.get('XDG_CACHE_HOME')) or (home and os.path.join(home, '.cache'))
    if not base:
        raise StateRefused('env')
    return os.path.join(base, NAME)


def data(root, env=None, platform=None):
    """The folder of the data by default: `<suite>/data` (ZIP form) or `<keep>/data`."""
    return os.path.join(keep(root, env, platform) or root, 'data')


def secrets(root, env=None, platform=None):
    """The folder of the secrets: `<suite>/secrets` (ZIP form) or `<keep>/secrets`."""
    return os.path.join(keep(root, env, platform) or root, 'secrets')


def identity(root, env=None, platform=None):
    """A STABLE name of the folder of the state a launcher serves (Sécurisation, 25 Dec 2026): the first 16 hexadecimals of sha256("defa-etat:" + the real path of the
    keep folder when installed, of the suite folder otherwise). Published by the server (header X-SOG-State), never the path itself. Two launchers with the same folder of state have
    the same identity; two users of one computer (two keep folders) have two."""
    base = os.path.realpath(keep(root, env, platform) or root)
    return hashlib.sha256(('defa-etat:' + os.path.normcase(base)).encode('utf-8', 'surrogatepass')).hexdigest()[:16]


def launcher(root, env=None, platform=None):
    """The folder of the launcher's own data (consent, libraries, relock): `<suite>/.launcher` (ZIP form) or `<keep>/launcher`."""
    kept = keep(root, env, platform)
    return os.path.join(root, '.launcher') if kept is None else os.path.join(kept, 'launcher')


def route_core(root, env=None, platform=None):
    """Where a delivered module of the route engine lives: `<suite>/tools/route_core/shipped` (ZIP form), `<keep>/route_core` when installed (the
    installation folder is read-only: a gesture of the user cannot write there)."""
    kept = keep(root, env, platform)
    return os.path.join(root, 'tools', 'route_core', 'shipped') if kept is None else os.path.join(kept, 'route_core')


def small_file(root, name, env=None, platform=None):
    """A small settings file of the launcher that sat in `<suite>/tools/` (`.devices.json`, `.sim.json`…): there in the ZIP form, in the launcher folder
    of the keep folder when installed. `name` is a plain file name."""
    if not name or name != os.path.basename(name) or name in ('.', '..'):
        raise ValueError('a plain file name')
    kept = keep(root, env, platform)
    return os.path.join(root, 'tools', name) if kept is None else os.path.join(kept, 'launcher', name)


def _chain(path):
    """`path` and its parents up to the folder named `sog-suite` (included); only `path` itself when no parent has that name."""
    out, here = [path], path
    while os.path.basename(here) != NAME and os.path.dirname(here) != here:
        here = os.path.dirname(here)
        out.append(here)
    return out if os.path.basename(here) == NAME else [path]


def ensure(path, private=True):
    """Make `path` (and its parents) when it is not there. Refused (StateRefused('link')): a link where a folder is expected, at the leaf or at any
    folder from `sog-suite` down. The folders made are 0700 on POSIX (`private=False`: the usual rights, for the ZIP form's own tree)."""
    path = os.path.abspath(path)
    if any(os.path.islink(p) for p in _chain(path)):
        raise StateRefused('link')
    missing, here = [], path
    while not os.path.lexists(here):
        missing.append(here)
        here = os.path.dirname(here)
    for p in reversed(missing):
        try:
            os.mkdir(p, 0o700) if private else os.mkdir(p)
        except FileExistsError:
            pass
        except OSError:
            raise StateRefused('io') from None
    if any(os.path.islink(p) for p in _chain(path)) or not os.path.isdir(path):
        raise StateRefused('link' if any(os.path.islink(p) for p in _chain(path)) else 'io')
    if private and os.name == 'posix':
        try:
            os.chmod(path, stat.S_IRWXU)
        except OSError:
            raise StateRefused('io') from None
    return path


def write_secret(path, data, replace=os.replace):
    """THE writer of the folder of the secrets (Sécurisation, 25 Dec 2026): `data` (bytes) written to `path` through a temporary file made in the SAME folder with the rights 0600 FROM
    THE START (os.open with O_CREAT | O_EXCL, never written then chmod-ed: no instant at 0644), flushed to the disk, then put in place by `replace` (os.replace; the launcher gives its
    retry for a busy file). The old content is never lost before the new one is complete; the temporary file is removed when anything fails. A link at `path`, or a folder, is refused
    (StateRefused('link' or 'io')); the folder is made 0700 when it does not exist. Windows has no mode: the profile of the user decides. No content, no path in any message."""
    path = os.path.abspath(path)
    if os.path.islink(path) or os.path.isdir(path):
        raise StateRefused('link' if os.path.islink(path) else 'io')
    ensure(os.path.dirname(path))
    tmp = f'{path}.{os.getpid()}.tmp'
    fd = -1
    try:
        fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_BINARY', 0), 0o600)
        with os.fdopen(fd, 'wb') as f:
            fd = -1
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        replace(tmp, path)
    except OSError:
        raise
    finally:
        if fd != -1:
            os.close(fd)
        if os.path.lexists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def write_secret_json(path, value, replace=os.replace):
    """`write_secret` of a JSON value (UTF-8, indented); a refusal (a link or a folder in place of the file) comes out as OSError, which the callers of a write already say."""
    import json
    try:
        write_secret(path, json.dumps(value, ensure_ascii=False, indent=1).encode('utf-8'), replace)
    except StateRefused as refused:
        raise OSError(f'écriture refusée ({refused.code})') from None


def same_state(theirs, root, mine):
    """Le serveur qui répond sert-il le MÊME dossier d'état que ce lanceur ? `theirs` : son en-tête X-SOG-State, `mine` : l'identité de ce lanceur. None (un serveur plus ancien, qui ne la publie pas) : accepté comme avant
    en forme ZIP, étranger en forme installée (sur un poste à plusieurs comptes, la suite d'un autre compte n'est pas la sienne)."""
    return form(root) is None if theirs is None else theirs.strip() == mine


SAID = {
    'mark': 'Le fichier installed.txt de ce dossier est illisible ou n’est pas un des mots attendus : le lanceur ne démarre pas (réinstallez la suite).',
    'env': 'Le dossier de l’utilisateur n’est pas défini par le système (variable d’environnement absente ou vide) : le lanceur ne démarre pas.',
    'link': 'Un dossier d’état est un lien : le lanceur ne démarre pas (il n’écrit jamais à travers un lien).',
    'io': 'Un dossier d’état ne peut pas être créé : le lanceur ne démarre pas.',
}


def prepare(root):
    """The installed form: make the folders of the state (private) before any module reads them; the ZIP form: nothing is made, nothing changes.
    StateRefused when a folder cannot be placed. Called once, first, by the launcher."""
    if form(root) is None:
        return None
    for path in (keep(root), secrets(root), launcher(root), cache(root)):
        ensure(path)
    return keep(root)


def bytecode_home(root):
    """Where the compiled code (`.pyc`) of the suite goes, ONE rule for every entry point (the launcher, the optional-libraries question the three start
    scripts run first): the INSTALLED form writes it under `<cache>/bytecode` (private, in the cache folder of the account), never beside the code, which
    must stay as the installer laid it (the folder of a package is read-only on Linux: without this no cache is kept and every start compiles again, and
    on Windows the files would survive the removal). The ZIP form (a clone or an archive): nothing changes, `__pycache__` beside the code as before.
    The entry point sets `sys.dont_write_bytecode` BEFORE it imports this module (so that the two first modules, which come before the home is known,
    leave nothing behind) and calls this once, first: it gives the flag back (`-B` or PYTHONDONTWRITEBYTECODE stay obeyed) and points `sys.pycache_prefix` at
    the home; the children (without -I) get it through PYTHONPYCACHEPREFIX. A state that cannot be placed: nothing is written at all (no exception, no
    sentence: the gate of the launcher says it). The path is never printed or logged."""
    quiet = bool(sys.flags.dont_write_bytecode)
    try:
        if form(root) is not None:
            home = ensure(os.path.join(cache(root), 'bytecode'))
            sys.pycache_prefix = home
            os.environ['PYTHONPYCACHEPREFIX'] = home
        sys.dont_write_bytecode = quiet
    except StateRefused:
        sys.dont_write_bytecode = True


def child_flags():
    """The interpreter options that give a child Python the same bytecode rule as this process: `-X pycache_prefix=<home>` when `bytecode_home` set one,
    else `-B` when this process writes none. A child started with `-I` does not read PYTHON* variables (PYTHONPYCACHEPREFIX would do nothing for it),
    `-X` is NOT ignored by `-I`: every `-I` child that imports a module of the suite (the world weather, the aircraft database) puts it before the script.
    Empty in the ZIP form (nothing changes). The path is a command-line argument of the child, never printed or logged."""
    if sys.pycache_prefix:
        return ['-X', 'pycache_prefix=' + sys.pycache_prefix]
    return ['-B'] if sys.dont_write_bytecode else []


def gate(root):
    """`prepare` then `bytecode_home`, and when the state cannot be placed: the sentence (no path) on the error output and exit 1 (closed: never the ZIP form)."""
    try:
        kept = prepare(root)
    except StateRefused as refused:
        print(SAID.get(refused.code, SAID['io']), file=sys.stderr)
        sys.exit(1)
    bytecode_home(root)
    return kept
