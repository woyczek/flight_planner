"""TWO heavy jobs at a time on this computer (decision of the ergonomist, 24 Nov 2026, SOG-0594; the second place: the user, 20 Dec 2026, « 2 files possibles en parallèle »).

Heavy is every script that starts a headless browser: a pass of tests/v3/run.py (a full pass, a targeted one, a single case), a
capture of a mock-up or of a tutorial, a diagnostic.  Ten workers of each of two passes crashed a browser driver (30 Oct), and a replay measured on a
loaded computer is not a measure.  So they take THIS lock, the one entry point of the sessions' scripts, and when both places are held the
script WAITS: it does not run beside the others, and it never runs « anyway ».  A train and the cases of a session can run together.

The places: two lock files in the computer's temp folder, `sog-heavy.lock` and `sog-heavy-2.lock` (SLOTS = 2, and `-3` to `-6` while the user's grant of 22-23 Dec 2026 lasts, see GRANT; SOG_HEAVY_SLOTS=1 can only LOWER it, back to one
place).  A job takes the first free one.  Three conditions of the ergonomist (20 Dec 2026), kept here:
  A. A MEASURE OF TIME does not share the computer.  A job that gives figures of time (the perf loop, a case that compares durations) takes BOTH places
     (`exclusive=True`, `--measure` on the command line and on run.py): nobody takes a place beside it, and it waits until nobody holds one.  A job that
     cannot wait for the two places says, in its result, that it ran beside another: `beside()` gives the labels, and the journal line carries them.
  B. THE WAIT DOES NOT KEEP QUIET.  When both places are held the sentence names the two holders (who, the process, since when, the worktree).
  C. Two heavy jobs share neither a port nor a browser profile: each pass of run.py asks the system for a free port of its own (free_port) and starts its own
     browser with a throw-away profile (lib.py, profile_guard.isolate).  What the lock keeps for itself is the one thing it can: two jobs of the SAME worktree
     write the same tests/v3/report.json and report.md, so the second one WAITS for the first even if a place is free (it says so).

The rules (the ergonomist's):
  1. The lock of a LIVE process is never freed, however long it has held it: a pass on a loaded computer is long.  Past two hours
     the one that waits SAYS who holds it and since when, and goes on waiting.  Nobody stops another one's process.
  2. A process is DEAD (its lock is an orphan, said and freed) when its number is gone OR when the number lives with another start
     time than the one written in the lock (Windows reuses the numbers: the old process is dead).
  3. The wait has an END, said: the one that waits tells every minute who holds the places, and at its `timeout` (an ARGUMENT, not a
     hidden constant) it gives up with the sentence and a failure code; it never runs anyway.
  4. A lock holds only: what for, the process number, the process start time, the worktree (and `exclusive` for a measure).  It is a file in the computer's
     temp folder, never in the repository (the sessions' worktrees must see each other's).
  5. The counter (the ergonomist, 11 Dec 2026): at its end every heavy job writes ONE line in a journal, so that the cost of the
     trials is told in facts: who launched it (the worktree, and `SOG_SESSION` when the session names itself), where (the head), how many
     cases it played (`heavy_lock.note(cases=n)`, which run.py calls; None for a capture), how long it held the lock and how long it waited, whether it was a
     measure (`exclusive`) and who ran beside it when it started (`beside`).
     The journal is `organisation/heavy_journal.jsonl` of the main checkout (`SOG_HEAVY_JOURNAL` for another file), NEVER under data/.

In a script:                       from heavy_lock import heavy
                                   with heavy('capture of the mock-up', timeout=4 * 3600):
                                       ...                      # the browser starts here
                                   with heavy('perf loop', exclusive=True): ...     # a measure of time: both places
From the command line:             python tests/v3/heavy_lock.py --label "capture" --timeout 14400 -- python my_capture.py
                                   python tests/v3/heavy_lock.py --measure --label "perf loop" -- python my_measure.py
"""
import argparse
import atexit
import contextlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_HELD = {}                  # what this process knows of the lock it holds: { label, taken (when it got it), waited (seconds), cases }
# the name changed with the format (an older run.py reads another file, and the old format said `at`: it would have taken ours for a stale one)
LOCK = Path(tempfile.gettempdir()) / 'sog-heavy.lock'
_REAL_LOCK = LOCK          # the real lock of this computer (a case that points LOCK elsewhere, or takes another file, leaves no line in the journal)
BASE_SLOTS = 2              # the heavy places of this computer: two (the ergonomist 24 Nov, the user 20 Dec 2026)
# A GRANT of the user, written here WITH HIS WORDS AND ITS END, never read from the environment nor a file of the temp folder (anyone could write that): more places for a time.
# 22 Dec 2026, the user: « on double les sessions d'essais lourds pendant 24h » (typed in the chat of Essais, 17:57 local): four places until 23 Dec 2026 18:00 local; after that, two again, by itself.
# 23 Dec 2026, the user: « il y a de la ram, tu peux ajouter 2 files. », then « On monte à 6, jusqu'au 28/12. » (typed in the chat of Essais, about 16:15 and 16:20 local): SIX places until 28 Dec 2026 included (the end is the start of 29 Dec, local).
GRANT = {'slots': 6, 'until': 1798498800, 'words': "the user, 22 Dec 2026: « on double les sessions d'essais lourds pendant 24h »; 23 Dec 2026: « il y a de la ram, tu peux ajouter 2 files », « On monte à 6, jusqu'au 28/12. »"}


def slots_at(now=None, env=None):
    """The heavy places at this moment: BASE_SLOTS, or the GRANT's while it lasts.  The environment (SOG_HEAVY_SLOTS) can only LOWER the number, never raise it."""
    now = time.time() if now is None else now
    top = GRANT['slots'] if now < GRANT['until'] else BASE_SLOTS
    env = os.environ.get('SOG_HEAVY_SLOTS', '') if env is None else env
    return max(1, min(top, int(env))) if str(env).isdigit() else top


SLOTS = slots_at()         # fixed when the module is loaded (a job that lasts past the end of the grant keeps the places it took)
POLL = 10                   # seconds between two looks at a held lock
SAY_EVERY = 60              # the one that waits tells who holds the lock this often
LONG = 2 * 3600             # past this, a live holder is said to be long (never freed)
FRESH = 10                  # a lock file that cannot be read yet is the one of a job that is taking it (os.open done, json.dump not yet)
SAME_START = 2.0            # seconds: two readings of the same process start time agree within this
DEFAULT_TIMEOUT = 4 * 3600  # of the command line and of run.py, as an ARGUMENT (--timeout, --lock-timeout)


def pid_alive(pid):
    """True while a process of this number runs.  On Windows os.kill(pid, 0) would end it: the process is asked through the API."""
    if not isinstance(pid, int) or pid <= 0:
        return False
    if os.name == 'nt':
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def start_time(pid):
    """The start time of the process (seconds since 1970), or None when it cannot be read."""
    try:
        if os.name == 'nt':
            import ctypes
            from ctypes import wintypes
            k = ctypes.windll.kernel32
            h = k.OpenProcess(0x1000, False, pid)
            if not h:
                return None
            c, e, s, u = (wintypes.FILETIME() for _ in range(4))
            ok = k.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(s), ctypes.byref(u))
            k.CloseHandle(h)
            if not ok:
                return None
            return ((c.dwHighDateTime << 32) | c.dwLowDateTime) / 1e7 - 11644473600
        stat = Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()
        ticks = int(stat[19])
        boot = next(float(l.split()[1]) for l in Path('/proc/stat').read_text().splitlines() if l.startswith('btime'))
        return boot + ticks / os.sysconf('SC_CLK_TCK')
    except (OSError, ValueError, IndexError, StopIteration, AttributeError):
        return None


def _read(path):
    try:
        h = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return h if isinstance(h, dict) else None


def _age(path):
    """Seconds since the lock file was last written (it says since when a lock is held); a large number when it cannot be read."""
    try:
        return time.time() - path.stat().st_mtime
    except OSError:
        return 1e9


def alive(h):
    """True when the process of this lock still runs: its number lives AND (when the lock says it) with the same start time."""
    if not isinstance(h, dict) or not pid_alive(h.get('pid')):
        return False
    want, now = h.get('start'), start_time(h['pid'])
    return not (isinstance(want, (int, float)) and now is not None and abs(now - want) > SAME_START)


def holder(path=None):
    """The running job that holds the lock ({ label, pid, start, cwd }), or None (no lock, or an orphan: its process is dead)."""
    path = path or LOCK
    h = _read(path)
    return h if alive(h) else None


def _since(path):
    return time.strftime('%H:%M', time.localtime(time.time() - _age(path)))


def journal_path():
    """The journal of the heavy jobs: SOG_HEAVY_JOURNAL, else organisation/heavy_journal.jsonl of the MAIN checkout (outside any worktree, shared); the
    temporary folder when there is no such folder.  Never a path that has a `data` folder in it (the data of the pilots are not read nor written by the tools)."""
    env = os.environ.get('SOG_HEAVY_JOURNAL')
    if env:
        return Path(env)
    try:
        p = subprocess.run(['git', 'rev-parse', '--path-format=absolute', '--git-common-dir'], cwd=str(ROOT), capture_output=True, text=True, encoding='utf-8')
        main = Path(p.stdout.strip()).parent if p.returncode == 0 and p.stdout.strip() else None
    except OSError:
        main = None
    org = main / 'organisation' if main else None
    return (org if org and org.is_dir() else Path(tempfile.gettempdir())) / 'heavy_journal.jsonl'


def note(cases=None):
    """Says how many cases the job that holds the lock played (run.py calls it at the end of a pass); the journal line carries it."""
    if _HELD:
        _HELD['cases'] = cases


def _head():
    try:
        p = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=str(ROOT), capture_output=True, text=True, encoding='utf-8')
        return p.stdout.strip() if p.returncode == 0 else ''
    except OSError:
        return ''


def journal(entry, path=None):
    """Appends ONE line to the journal; never raises (a counter must not stop a job) and never writes under a `data` folder."""
    try:
        p = Path(path) if path else journal_path()
        if 'data' in [x.lower() for x in p.resolve().parts]:
            return False
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, 'a', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps(entry, ensure_ascii=False) + '\n')
        return True
    except (OSError, ValueError):
        return False


def places(path=None, slots=None):
    """The lock files that make the heavy places.  By default the two of this computer (LOCK and its sibling `-2`); a caller that names its own `path` (the cases of
    this lock) has ONE place unless it says `slots`."""
    base = Path(path) if path else LOCK
    n = slots if slots is not None else (SLOTS if path is None else 1)
    return [base] + [base.with_name(f'{base.stem}-{k}{base.suffix}') for k in range(2, n + 1)]


def _holders(paths):
    """[(path, holder)] of the live jobs on these places (an orphan is not one; a file that cannot be read yet is not one either)."""
    return [(p, h) for p in paths for h in [holder(p)] if h is not None]


def beside(path=None, slots=None):
    """The labels of the OTHER live heavy jobs now: a job that cannot wait for an empty computer says in its result that it ran beside them."""
    mine = [Path(q) for q in _HELD.get('paths', [])]
    return [h.get('label') or h.get('cwd') or '?' for p, h in _holders(places(path, slots)) if p not in mine]


def beside_report():
    """For the report of a pass: whether it took both places (a measure) and who ran beside it (at its start and now); None when it holds no place (static)."""
    if not _HELD:
        return None
    now = beside()
    return {'exclusive': bool(_HELD.get('exclusive')), 'beside': sorted(set(_HELD.get('beside', [])) | set(now))}


def _who(held):
    """The sentence that names the holders: who (the process, what for, since when, the worktree), one by one."""
    return '; '.join(f"pid {h.get('pid')}, {h.get('label') or 'a pass'}, since {_since(p)}, {h.get('cwd', '?')}" for p, h in held)


def _claim(path, content, say):
    """Tries to take ONE place.  'taken'; 'starting' (a file that says nothing yet: its owner is between os.open and json.dump); or 'held' (a live job).
    The lock of a dead job is said and freed on the way (an orphan)."""
    while True:
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            h = holder(path)
            if h is not None:
                return 'held'
            if _read(path) is None and _age(path) < FRESH:
                return 'starting'
            old = _read(path) or {}
            if old:
                say(f"heavy lock of pid {old.get('pid')} ({old.get('label') or old.get('cwd') or '?'}) freed: its process is dead (orphan)")
            try:
                path.unlink()
            except OSError:
                pass
            continue
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(content, f)
        return 'taken'


def _let_go(paths):
    for p in paths:
        try:
            if json.loads(p.read_text(encoding='utf-8')).get('pid') == os.getpid():
                p.unlink()
        except (OSError, ValueError, AttributeError):
            pass


def take(label='', wait=True, path=None, say=print, timeout=None, exclusive=False, slots=None):
    """Takes a heavy place; True when taken.  Both places held by LIVE jobs: it WAITS (default), naming the holders every minute, until `timeout`
    seconds (None: no end; 0 gives up at once, as wait=False does; at the end it gives up, says so and returns False: it never runs anyway), or
    (wait=False) returns False at once.  The command line and run.py turn their « 0: no end » into None before calling.  An orphan (its process dead, by number and
    start time) is said and freed, then the place is taken.
    `exclusive=True` is a MEASURE OF TIME: it takes every place (they are taken in order, so two measures cannot lock each other) and nobody takes one beside it.
    A job of the SAME worktree as a live holder waits even when a place is free: both write the same report."""
    paths = places(path, slots)
    t0, last_say = time.time(), 0.0
    cwd = str(ROOT)
    mine = []                                   # the places of this attempt (a measure keeps the ones it got while it waits for the others)
    content = {'label': label, 'pid': os.getpid(), 'start': start_time(os.getpid()), 'cwd': cwd}
    if exclusive:
        content['exclusive'] = True
    while True:
        starting, same_tree = False, False
        for p in paths:
            if p in mine:
                continue
            if not exclusive:
                same = [h for q, h in _holders(paths) if h.get('cwd') == cwd and q not in mine]
                if same:
                    same_tree = True
                    break
            got = _claim(p, content, say)
            if got == 'taken':
                mine.append(p)
                if not exclusive:
                    break
                continue
            starting = starting or got == 'starting'
            if exclusive:
                break
        if mine and (not exclusive or len(mine) == len(paths)):
            _HELD.clear()
            _HELD.update({'label': label, 'taken': time.time(), 'waited': int(time.time() - t0), 'cases': None, 'paths': list(mine), 'exclusive': exclusive,
                          'beside': [h.get('label') or h.get('cwd') or '?' for q, h in _holders(paths) if q not in mine]})     # who holds the other place the moment this job starts
            atexit.register(drop, None)
            return True
        held = _holders(paths)
        who = _who(held)
        if starting and not held:
            if not wait:
                _let_go(mine)
                say('another heavy job is starting (its lock is being written)')
                return False
            time.sleep(1)
            continue
        if same_tree:
            who = 'a job of the same worktree, which writes the same report, holds a place: ' + who
        if not wait:
            _let_go(mine)
            say(f'another heavy job is running ({who})')
            return False
        now = time.time()
        if timeout is not None and now - t0 >= timeout:
            _let_go(mine)
            say(f'gave up after {int(now - t0)} s waiting for the heavy job ({who}): this job did NOT run')
            return False
        if now - last_say >= SAY_EVERY or last_say == 0.0:
            long = ' — for over two hours: a long job, still alive, it is waited for' if any(_age(p) > LONG for p, h in held) else ''
            say(f'waiting for a heavy place ({who}) to end{long}…')
            last_say = now
        time.sleep(max(.05, min(POLL, timeout - (time.time() - t0))) if timeout is not None else POLL)   # never past its own end


def _is_real(p):
    return Path(p) in places(_REAL_LOCK, SLOTS)


def drop(path=None):
    """Gives back the places that this process holds (the ones it took; else the lock `path`, else the first of the computer)."""
    paths = [Path(p) for p in _HELD['paths']] if _HELD.get('paths') else [Path(path or LOCK)]
    mine = []
    for p in paths:
        try:
            if json.loads(p.read_text(encoding='utf-8')).get('pid') == os.getpid():
                mine.append(p)
        except (OSError, ValueError, AttributeError):
            pass
    _let_go(mine)
    # the counter: one line per heavy job (the real lock, or a journal asked for: the cases of the lock itself leave no line), written once (drop is called by the job and again at exit)
    if mine and _HELD and (any(_is_real(p) for p in mine) or os.environ.get('SOG_HEAVY_JOURNAL')):
        h = dict(_HELD)
        _HELD.clear()
        journal({'at': time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(h['taken'])), 'who': ROOT.name, 'session': os.environ.get('SOG_SESSION', ''), 'cwd': str(ROOT),
                 'head': _head(), 'label': h['label'], 'cases': h['cases'], 'secs': int(time.time() - h['taken']), 'waited': h['waited'],
                 'exclusive': bool(h.get('exclusive')), 'beside': h.get('beside', [])})
    elif mine:
        _HELD.clear()


@contextlib.contextmanager
def heavy(label='', wait=True, path=None, say=print, timeout=None, exclusive=False, slots=None):
    """`with heavy('what for', timeout=4 * 3600):` a heavy place held around a heavy job; it waits for a place (timeout None: without end, 0: gives up
    at once); at the end of its timeout (or at once with wait=False) it raises RuntimeError and the job does not run.  `exclusive=True`: a measure of time."""
    if not take(label, wait, path, say=say, timeout=timeout, exclusive=exclusive, slots=slots):
        raise RuntimeError('another heavy job is running: this one did not run')
    try:
        yield
    finally:
        drop(path)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Runs a command (a script that starts a headless browser) with a heavy place held: it waits for its turn.')
    ap.add_argument('--label', default='', help='what the job is, said to the ones that wait')
    ap.add_argument('--timeout', type=int, default=DEFAULT_TIMEOUT, metavar='SECONDS',
                    help=f'how long to wait for a place before giving up with a failure code (default {DEFAULT_TIMEOUT}; 0: no end)')
    ap.add_argument('--no-wait', action='store_true', help='refuse (exit 3) instead of waiting when both places are held')
    ap.add_argument('--measure', action='store_true', help='the job gives figures of time: it takes BOTH places and nobody runs beside it')
    ap.add_argument('command', nargs=argparse.REMAINDER, help='after --')
    args = ap.parse_args(argv)
    cmd = args.command[1:] if args.command and args.command[0] == '--' else args.command
    if not cmd:
        ap.error('give the command after --')
    if not take(args.label or ' '.join(cmd)[:60], wait=not args.no_wait, timeout=args.timeout or None, exclusive=args.measure):
        return 3
    try:
        return subprocess.call(cmd)
    finally:
        drop()


if __name__ == '__main__':
    sys.exit(main())
