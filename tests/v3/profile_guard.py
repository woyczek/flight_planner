"""A throw-away user profile for every pass of run.py (16 Dec 2026, asked by the security session as a second barrier): a test launcher
started with --no-sim read the REAL Downloads folder of the user.  Nothing of the machine's profile is to be seen by a case.

`isolate()` is called by run.py before any case is imported.  It moves USERPROFILE, HOME, APPDATA, LOCALAPPDATA and XDG_* to a folder of
the temporary directory that is removed at the end of the pass; the environment is inherited by every process of the pass (workers,
static server, launchers).  What must stay the real one is resolved BEFORE the move and passed on by variables:

  the browser           SOG_CHROME, PLAYWRIGHT_BROWSERS_PATH (both live under the profile on Windows)
  the train register    SOG_TRAIN_LEDGER_DIR (the gate of SOG-0922 counts across passes and across worktrees)
  Python's user site    a .pth in the throw-away profile: the packages (pypdf, pdfplumber…) live in the real user site and every Python of
                        the pass finds it, the jobs of the launcher included.  NOT PYTHONUSERBASE: no PYTHON* variable is added (case K284:
                        none reaches pip), and an install made by a test with --user lands in the throw-away profile
  git                   GIT_CONFIG_GLOBAL, a test identity; the LFS filters of the real configuration are copied (the repository uses LFS)

What the machine would still give is closed too (Sécurisation, 16 Dec 2026): the SYSTEM configuration of git names a credential helper (the
Windows credential store), emptied by the test configuration, and git never prompts (GIT_TERMINAL_PROMPT=0); the OneDrive variables, which
name the real folders of the user, are removed.

Not a sandbox: a program that asks Windows for a known folder (not the variables) still finds the real one.
"""
import atexit
import os
import shutil
import site
import subprocess
import tempfile
from pathlib import Path

MARK = 'SOG_TEST_PROFILE'   # set in the environment of an isolated pass: its processes (and a run.py they start) do not move twice
LFS_KEYS = ('clean', 'smudge', 'process', 'required')
EMAIL = 'essais@example.invalid'
DROPPED = ('OneDrive', 'OneDriveConsumer', 'OneDriveCommercial')   # they name real folders of the user: no pass keeps them
# a Python whose command names pip (« -m pip », « -mpip », pip.exe): the real user site is NOT shown to it at all
PIP_COMMAND = r'(?mi)^(-m)?pip[0-9.]*([.]exe|-script[.]py)?$'


def _browsers_dir():
    """The folder of Playwright's own browsers in the REAL profile, or None."""
    local = os.environ.get('LOCALAPPDATA', '')
    for d in ([os.path.join(local, 'ms-playwright')] if local else []) + [os.path.expanduser(p) for p in ('~/.cache/ms-playwright', '~/Library/Caches/ms-playwright')]:
        if os.path.isdir(d):
            return d
    return None


def _git_global(key):
    """One value of the REAL global git configuration, or ''."""
    try:
        p = subprocess.run(['git', 'config', '--global', '--get', key], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return ''
    return p.stdout.strip() if p.returncode == 0 else ''


def _git_config():
    """The text of the test git configuration."""
    out = f'[user]\n\tname = Essais\n\temail = {EMAIL}\n'
    out += '[credential]\n\thelper =\n'   # an EMPTY helper resets the list: the one of the system configuration is not asked
    lfs = [(k, _git_global(f'filter.lfs.{k}')) for k in LFS_KEYS]
    if any(v for _, v in lfs):
        out += '[filter "lfs"]\n' + ''.join(f'\t{k} = {v}\n' for k, v in lfs if v)
    return out


def isolate(chrome=None, ledger_dir=None):
    """Moves the profile of this process (and of every process it starts) to a throw-away folder; returns that folder.  `chrome` is the
    browser already resolved (lib.CHROME), `ledger_dir` the folder of the train register (train_gate.ledger_path().parent)."""
    if os.environ.get(MARK):
        return Path(os.environ[MARK])

    # ---- what stays real, read BEFORE anything moves
    userbase = site.getuserbase()
    usersite = site.getusersitepackages()
    for key, value in (('SOG_REAL_USER_SITE', usersite), ('SOG_CHROME', chrome), ('PLAYWRIGHT_BROWSERS_PATH', _browsers_dir()),
                       ('SOG_TRAIN_LEDGER_DIR', str(ledger_dir) if ledger_dir else None)):
        if value and not os.environ.get(key):
            os.environ[key] = str(value)
    gitconfig = _git_config()

    # ---- the throw-away profile
    base = Path(tempfile.mkdtemp(prefix='sog-profile-')).resolve()
    home = base / 'home'
    roaming, local = home / 'AppData' / 'Roaming', home / 'AppData' / 'Local'
    xdg = {k: home / v for k, v in (('XDG_CONFIG_HOME', '.config'), ('XDG_DATA_HOME', '.local/share'), ('XDG_STATE_HOME', '.local/state'),
                                    ('XDG_CACHE_HOME', '.cache'), ('XDG_DOWNLOAD_DIR', 'Downloads'))}
    for d in (home / 'Downloads', roaming, local, *xdg.values()):
        d.mkdir(parents=True, exist_ok=True)
    (home / '.gitconfig').write_text(gitconfig, encoding='utf-8', newline='\n')

    # the user site of a child is computed from the moved profile: a .pth there brings the real one back, on sys.path AND as the answer of
    # site.getusersitepackages() (tools/pdf_guard.py gives that folder to its `python -I` child, which would otherwise read an older pypdf).
    # Never to pip (Sécurisation and pip itself, 16 Dec 2026): a package it can see there it may UNINSTALL from the user's real site, with
    # --user (the package counts as the user's) as without it (a global install removes the copy that shadows it).
    if os.path.isdir(usersite):
        fake_userbase = roaming / 'Python' if os.name == 'nt' else home / '.local'
        fake_site = fake_userbase / os.path.relpath(usersite, userbase)
        fake_site.mkdir(parents=True, exist_ok=True)
        (fake_site / 'sog_real_user_site.pth').write_text(f'import os, re, site, sys; re.search({PIP_COMMAND!r}, chr(10).join(map(os.path.basename, sys.orig_argv))) or '
                                                      f'(site.addsitedir({usersite!r}), setattr(site, "USER_SITE", {usersite!r}))\n', encoding='utf-8')

    moved = {'USERPROFILE': home, 'HOME': home, 'APPDATA': roaming, 'LOCALAPPDATA': local, **xdg, 'GIT_CONFIG_GLOBAL': home / '.gitconfig', MARK: base}
    if os.name == 'nt':   # the fallback of expanduser() and of cmd.exe
        moved['HOMEDRIVE'], moved['HOMEPATH'] = os.path.splitdrive(str(home))
    moved['GIT_TERMINAL_PROMPT'] = '0'
    os.environ.update({k: str(v) for k, v in moved.items()})
    for name in DROPPED:
        os.environ.pop(name, None)

    owner = os.getpid()
    atexit.register(lambda: os.getpid() == owner and shutil.rmtree(base, ignore_errors=True))
    return base
