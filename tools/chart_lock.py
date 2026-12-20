"""The lock of the state of the charts (20 Dec 2026, AeroDB; the design of the single writer, conditions D3, D4, D5 of the security session): ONE lock for everything that is written in the folder of the charts (`FOLDER`)
(the file of the pages, the manifest of the local sources, the verdicts), taken by `hold(data)`.

    with chart_lock.hold(data):          # raises LockRefused('busy' | 'disk'), nothing else
        ... read the current state, merge, replace the files, read the output ...

- Two layers. The process: a `threading.RLock` (our threads). The system: a lock of the OPERATING SYSTEM on the lock file `.charts.lock` of the folder of the charts (`msvcrt.locking` on Windows, `fcntl.flock` elsewhere), never
  « the file exists »: the system lets it go when the process dies, so there is no orphan lock to break and no age to reason about (D5).
- It is re-entrant (D3): a depth counter of the owner thread; the system lock is taken at depth 0 and let go at depth 0, in a `finally`. A writer called under the lock of another (a verdict called
  inside the section of a batch) takes nothing again and waits for nothing.
- It never waits for ever: it tries again every `POLL_S` up to `LOCK_WAIT_S`, then `LockRefused('busy')` and NOTHING is written by the caller. Any other error of the system (opening, locking) is
  `LockRefused('disk')`: never a fall back on the process lock alone, which would hide a second process.
- The lock file (D4): in the folder of the pages; BEFORE opening it the folders from `data/` are real folders (no link, no Windows reparse point) and the file itself is absent or an ordinary file (never a
  link, nor a folder); it is opened without truncation and never written; it is not served (`launch.hidden`: `data/local/`, a name that starts with a dot), not in the archive, not in the data repository.
- Never held during the reading of a PDF nor a child process: the sections that hold it only read, merge, write, read again (the order of the second). The READERS of the files never take it: they read
  a file that is replaced atomically.
- The small lock of the registry of the readings (`chart_commit`) is never taken while this one is held, nor this one while that one is: ONE order, written in `chart_commit`.

Standard library only. Imports no reader (the closure of the readers stops at `aero_charts`)."""
import errno
import os
import stat
import threading
import time

FOLDER = ('local', 'charts')            # the folder of the pages, as in aero_charts.FOLDER
NAME = '.charts.lock'
LOCK_WAIT_S = 10.0                       # the longest wait: the sections that hold the lock last about a second (measured by the case of the section), so ten seconds is a lock held by something else, not a slow write
POLL_S = 0.05                            # between two tries: short enough that a free lock is taken at once, long enough for twenty tries a second at most
REPARSE = 0x400                          # Windows: a link, a junction, a mount point (the same test as aero_charts.REPARSE)
REASONS = ('busy', 'disk')               # the CLOSED list of what a refusal says

_RLOCK = threading.RLock()
_WAITING = {'n': 0}      # the writers that wait for the lock right now (the checkpoints of a long pass give way to them)
_COUNT = threading.Lock()
_HELD = {'depth': 0, 'fd': None, 'path': None}      # touched only by the thread that holds _RLOCK


class LockRefused(OSError):
    """The lock was not taken: `reason` is one of REASONS; the text carries no path."""

    def __init__(self, reason):
        super().__init__(f'the lock of the charts is not taken ({reason})')
        self.reason = reason


def _real_dir(path):
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return stat.S_ISDIR(st.st_mode) and not getattr(st, 'st_file_attributes', 0) & REPARSE


def chain_ok(data, parts=FOLDER):
    """Every folder from data/ to the last part is a real folder (the rule of aero_charts._chain_ok: a folder that is not there yet is allowed)."""
    cur = os.path.realpath(data)
    for p in parts:
        cur = os.path.join(cur, p)
        if os.path.lexists(cur) and not _real_dir(cur):
            return False
    return True


def _ordinary_or_absent(path):
    """True when `path` is not there or is an ordinary file: never a link, a reparse point or a folder."""
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return stat.S_ISREG(st.st_mode) and not getattr(st, 'st_file_attributes', 0) & REPARSE


def _open(data):
    """The descriptor of the lock file, created empty if it is not there, or a refusal `disk`."""
    if not chain_ok(data):
        raise LockRefused('disk')
    folder = os.path.join(os.path.realpath(data), *FOLDER)
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        raise LockRefused('disk') from None
    path = os.path.join(folder, NAME)
    if not chain_ok(data) or not _ordinary_or_absent(path):
        raise LockRefused('disk')
    flags = os.O_RDONLY | os.O_CREAT | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_CLOEXEC', 0)
    try:
        fd = os.open(path, flags, 0o600)        # no truncation, never written
    except OSError:
        raise LockRefused('disk') from None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise LockRefused('disk')
    except OSError:
        os.close(fd)
        raise LockRefused('disk') from None
    except LockRefused:
        os.close(fd)
        raise
    return fd, path


def _try_system(fd):
    """One try at the lock of the system: True taken, False held by another, `LockRefused('disk')` for any other error."""
    try:
        if os.name == 'nt':
            import msvcrt
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError as e:
        if e.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK, getattr(errno, 'EWOULDBLOCK', errno.EAGAIN)):
            return False
        raise LockRefused('disk') from None


def _let_go(fd):
    try:
        if os.name == 'nt':
            import msvcrt
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_UN)
    except OSError:
        pass                                    # closing the descriptor lets it go anyway
    finally:
        os.close(fd)


class hold:
    """`with hold(data, wait=LOCK_WAIT_S):` the lock of the charts of the folder `data`; `LockRefused` when it is not taken in `wait` seconds (`busy`) or the system refuses (`disk`)."""

    def __init__(self, data, wait=None):
        self.data = data
        self.wait = LOCK_WAIT_S if wait is None else wait
        self.taken = False

    def __enter__(self):
        with _COUNT:
            _WAITING['n'] += 1
        try:
            return self._take()
        finally:
            with _COUNT:
                _WAITING['n'] -= 1

    def _take(self):
        end = time.monotonic() + self.wait
        if not _RLOCK.acquire(timeout=max(0.0, self.wait)):
            raise LockRefused('busy')
        before = _HELD['depth']
        try:
            key = os.path.normcase(os.path.realpath(self.data))
            if _HELD['depth'] == 0:
                fd, path = _open(self.data)
                try:
                    while not _try_system(fd):
                        if time.monotonic() >= end:
                            raise LockRefused('busy')
                        time.sleep(POLL_S)
                except BaseException:
                    os.close(fd)
                    raise
                _HELD.update(fd=fd, path=key, depth=1)      # ONE statement: the descriptor, its folder and the depth go together (an interruption never leaves a locked descriptor without a depth)
            elif _HELD['path'] != key:
                raise LockRefused('disk')       # a second folder inside the section of the first: nothing here does that
            else:
                _HELD['depth'] += 1
            self.taken = True
        except BaseException:
            if _HELD['depth'] > before:         # interrupted after the lock was ours (the depth went up): give it back as `__exit__` would
                self.taken = True
                self.__exit__()
            else:
                _RLOCK.release()
            raise
        return self

    def __exit__(self, *exc):
        if not self.taken:
            return False
        try:
            _HELD['depth'] -= 1
            if _HELD['depth'] == 0:
                fd, _HELD['fd'], _HELD['path'] = _HELD['fd'], None, None
                _let_go(fd)
        finally:
            self.taken = False
            _RLOCK.release()
        return False


def waiting():
    """True when a writer waits for the lock right now (one that is taking it this very moment counts): the work that can wait (a checkpoint) gives way."""
    with _COUNT:
        return _WAITING['n'] > 0


def depth():
    """The depth of the lock held by THIS thread (0 when it holds nothing): for the cases and the writers that must know they are inside a section."""
    if not _RLOCK.acquire(blocking=False):
        return 0                                # held by another thread: not ours
    try:
        return _HELD['depth'] if _HELD['depth'] else 0
    finally:
        _RLOCK.release()
