"""Where the folder of the data is: ONE function (B7, the ergonomist, 20 Dec 2026), standard library only.

The default is `<suite>/data`; the only override is the option `--data` of the launcher (a copy of the data for an essay, a throw-away
folder of the bench), given to `resolve` once, in `main()` of tools/launch.py. A page, a route or a verb never moves it: the launcher
decides, the page does not. Every other module of the launcher side receives the folder (`DATA`, `ctx['data']`, a `data` argument)
or asks here; none composes `<suite>/data` itself (case K2570)."""
import os

import state_roots


def in_suite(root):
    """`<root>/data`, the folder data/ inside the suite at `root` itself, whatever `default` says: a copy left there is served as a sandbox too
    (tools/launch.py, Setup._data_file)."""
    return os.path.join(root, 'data')


def default(root):
    """`<root>/data`, the folder of the data of the suite at `root`: beside the launcher in the ZIP form, in the folder of the user when installed (state_roots)."""
    return state_roots.data(root)


def resolve(root, override=None):
    """The folder of the data: the override (made absolute) when one is given, else `<root>/data`."""
    return os.path.abspath(override) if override else default(root)


def is_in_suite(root, data):
    """True when `data` is the data/ folder INSIDE the suite at `root` (what the server finds under `<suite>/data/` by itself); false for any other folder: an override, a copy, the folder of the user of an installed suite, which the server maps to `/data/` itself."""
    return os.path.normcase(os.path.normpath(data)) == os.path.normcase(os.path.normpath(in_suite(root)))


def is_default(root, data):
    """True when `data` is the folder of the data of the suite at `root` itself (not an override, a copy, another folder)."""
    return os.path.normcase(os.path.normpath(data)) == os.path.normcase(os.path.normpath(default(root)))
