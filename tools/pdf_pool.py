"""A small bounded pool for the reading of many PDFs (SOG-0903 lot 4: the charts of a workstation read in the background, several at a time).

WHO RUNS WHAT. Each PDF is read by its OWN bounded child process (tools/pdf_guard.py: `python -I`, empty current folder, cleaned environment, memory and time limits, the whole tree stopped, and the
LOW system priority that tools/low_priority.py decides for every heavy child). This module only decides HOW MANY children run at once and in which thread the answers are taken:
  · the children are processes (reading a PDF is processor work and Python has a GIL); the threads of the pool only wait for them (one thread per running child, never more than the size);
  · the answers are handed to `merge` in the CALLING thread, one at a time: nothing is ever written by two threads, the caller writes (the files of the build stay under the shield of SOG-0841);
  · the size is `size()`: min(MAX_WORKERS, cores - 1), and never more than a quarter of the physical memory divided by the memory limit of a child (every child may use its whole limit);
  · a stop (`cancelled()` true, or `merge` answering False) stops what is not started and tells the running children to stop (`cancel`, polled by pdf_guard every quarter of a second): the pool is
    paused within a fraction of a second, what was read is kept by the caller, the PDFs left are read again next time;
  · there is no setting: the size is written here, in the code, and nothing reads a simulator, a menu or an environment variable.
Standard library only."""
import concurrent.futures
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import low_priority  # noqa: E402

MAX_WORKERS = 4                      # never more children at once, whatever the machine: the children are at low priority, this bounds the memory and the disk
CHILD_MEMORY = 2 * 1024 ** 3         # tools/pdf_guard.py MEMORY_LIMIT: what ONE child may use at most
POLL_S = 0.2                         # the caller looks at the stop this often while it waits for an answer
CHECKPOINT_EVERY = 25                # a point of resume is asked for after this many answers, or CHECKPOINT_S seconds after the last one, whichever comes first (SOG-0929 lot 4)
CHECKPOINT_S = 60.0


def total_memory():
    """The physical memory of the machine in bytes, or None when it cannot be told (never an exception)."""
    try:
        if os.name == 'nt':
            import ctypes

            class Status(ctypes.Structure):
                _fields_ = [('length', ctypes.c_uint32), ('load', ctypes.c_uint32), ('total', ctypes.c_uint64), ('avail', ctypes.c_uint64), ('totalPage', ctypes.c_uint64),
                            ('availPage', ctypes.c_uint64), ('totalVirt', ctypes.c_uint64), ('availVirt', ctypes.c_uint64), ('availExt', ctypes.c_uint64)]
            s = Status()
            s.length = ctypes.sizeof(s)
            return int(s.total) if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)) else None
        return int(os.sysconf('SC_PAGE_SIZE')) * int(os.sysconf('SC_PHYS_PAGES'))
    except (OSError, ValueError, AttributeError):
        return None


def size(cores=None, memory=-1):
    """How many children at once: min(MAX_WORKERS, cores - 1) and at most a quarter of the memory divided by the limit of a child; one at least. `cores` and `memory` (None = unknown) are for the cases."""
    cores = cores if cores is not None else (os.cpu_count() or 1)
    n = max(1, min(MAX_WORKERS, int(cores) - 1))
    mem = total_memory() if memory == -1 else memory
    if mem:
        n = max(1, min(n, int(mem) // (4 * CHILD_MEMORY)))
    return n


def collect(keys, one, merge, cancelled=None, progress=None, workers=None, allow=None, checkpoint=None, clock=None):
    """Read `keys` with up to `workers` (default `size()`) at once. `one(key, cancel)` runs in a thread of the pool and returns its answer, or None when it was stopped (such an answer is dropped, its key is
    left for the next time); `cancel()` is true once the pool is stopped (hand it to pdf_guard). `merge(key, answer)` runs in the CALLING thread, in the order the answers come; False stops the pool.
    `allow()` (optional) is asked before each start: false stops the pool (a limit of time that a caller asks for; none is imposed by default).
    `checkpoint()` (optional) is called in the calling thread, after an answer, every CHECKPOINT_EVERY answers or CHECKPOINT_S seconds (`clock`, monotonic by default): the caller keeps what was read, so that a closed launcher
    loses a minute of reading, not the whole; a failure of it is never the pool's: any `Exception` of it is dropped (the next point is asked for later), only a `Cancelled` of the caller goes up.
    `progress(done, total)` is told, in the calling thread, before the first start and after each answer: `done` only goes up. Returns True when every key was handled, False when the pool stopped first
    (a stop of `cancelled`, or `merge` said False). An exception of `one` is raised here after the running children are stopped."""
    keys = list(keys)
    total = len(keys)
    stop = threading.Event()
    n = max(1, min(int(workers) if workers else size(), total or 1))
    done = 0
    failure = None
    clock = clock or time.monotonic
    since, last = 0, clock()
    if progress is not None:
        progress(0, total)
    if not total:
        return True
    pending, nxt = {}, 0
    gesture = low_priority.carry()      # true when THIS thread is the read of a gesture (the click): ONE child of the pool at a time is read one notch above the background (tools/low_priority.py)

    def run(key, cancel):
        with low_priority.adopt(gesture):
            return one(key, cancel)
    ex = concurrent.futures.ThreadPoolExecutor(max_workers=n, thread_name_prefix='pdf-pool')
    try:
        while True:
            while not stop.is_set() and nxt < total and len(pending) < n:
                if (cancelled is not None and cancelled()) or (allow is not None and not allow()):
                    stop.set()
                    break
                pending[ex.submit(run, keys[nxt], stop.is_set)] = keys[nxt]
                nxt += 1
            if not pending:
                break
            finished, _ = concurrent.futures.wait(list(pending), timeout=POLL_S, return_when=concurrent.futures.FIRST_COMPLETED)
            if not finished and cancelled is not None and cancelled():
                stop.set()
            for f in finished:
                key = pending.pop(f)
                try:
                    answer = f.result()
                except BaseException as e:          # a bug of the reader: the others are stopped, the exception goes up
                    failure = failure or e
                    stop.set()
                    continue
                if answer is None:
                    continue
                if merge(key, answer) is False:
                    stop.set()
                done += 1
                since += 1
                if progress is not None:
                    progress(done, total)
                if checkpoint is not None and not stop.is_set() and (since >= CHECKPOINT_EVERY or clock() - last >= CHECKPOINT_S):
                    since, last = 0, clock()
                    try:
                        checkpoint()
                    except Exception as e:      # a point of resume is a best effort: whatever it fails with (a form of the partial that was not expected, a memory error) is not the reading's; only a stop of the caller goes up
                        if type(e).__name__ == 'Cancelled':
                            raise
            if stop.is_set() and not pending:
                break
    finally:
        stop.set()
        ex.shutdown(wait=True)
    if failure is not None:
        raise failure
    return done == total and nxt == total
