"""Where the launcher's own folder is on this computer: the ONE place of that calculation, standard library only, and small on purpose (SOG-0978, split on 29 Dec 2026).

`tools/state_roots.py` (the roots of every state, the writers, the gate) imports it and re-exports these names; the readers of PDF (`tools/optional_libs.py`, which
gives the folder of the libraries) import THIS file and not `state_roots.py`, because everything a reader of PDF loads is in the print of the readers
(`aero_chart_local.TOOL_FILES`, case K1583): a change of the plumbing of the launcher must not read every chart again, a change of this calculation must.
ZIP form (no marker `installed.txt`): `<suite>/.launcher`. INSTALLED form (marker, one word of FORMS): `<keep>/launcher`, `keep` being the folder of the account
(Windows %LOCALAPPDATA%\\sog-suite, macOS ~/Library/Application Support/sog-suite, Linux $XDG_DATA_HOME or ~/.local/share/sog-suite). A marker that is present but
unreadable, longer than 64 bytes, not UTF-8 or off the list, a missing, empty or relative variable of the system: `StateRefused`, never a temporary folder.

NOTHING ELSE ENTERS THIS FILE, EVER: no bytecode, no secrets, no status, no writer, no other root. It is in the print of the readers of PDF, so every byte of it reads
every chart again on every computer; the rest of the state of the launcher goes to `tools/state_roots.py`, which is out of that print on purpose (case K3238)."""
import os
import sys

MARKER = 'installed.txt'
FORMS = ('windows', 'deb', 'rpm', 'macos')
NAME = 'sog-suite'
MAX_MARK = 64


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


def launcher(root, env=None, platform=None):
    """The folder of the launcher's own data (consent, libraries, relock): `<suite>/.launcher` (ZIP form) or `<keep>/launcher`."""
    kept = keep(root, env, platform)
    return os.path.join(root, '.launcher') if kept is None else os.path.join(kept, 'launcher')
