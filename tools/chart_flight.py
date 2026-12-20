"""One analysis of the file of pages serves every reader that arrives while it runs (the ergonomist, 19 Dec 2026: « une question qui arrive pendant une analyse l'ATTEND et en partage le résultat »).

The Map asks the file several times at once (three `pages` at the opening of a flight: departure, arrival, alternate; then tracks, circuits, found), each analysis takes a tenth of a
second and the lock lets one run at a time. A reader that does not get the lock WAITS for it, a bounded time, and if the analysis that it waited for read the very file it was
about to read (same path, size, modification time and file number, taken when it ARRIVED), it takes that result instead of reading the file again. Nothing else is shared: a reader that
arrives after the end of an analysis reads the file again (no memory, no lifetime), a failed analysis is never shared, and the result is dropped as soon as nobody waits for it.
Pure standard library; no file, no path of its own."""
import threading
import time


class Flight:
    BUSY = object()           # the lock stayed taken for the whole wait: the caller says « busy » (closed code), nothing was read

    def __init__(self):
        self._mutex = threading.Lock()
        self._waiting = 0
        self._done = None     # (key, time it ended, result) of the last analysis, kept only while a reader waits

    def run(self, lock, wait, key, analyse):
        """`lock`: the one-analysis lock; `wait`: seconds a reader waits for it; `key`: what the reader saw of the file when it arrived; `analyse`: reads and analyses the file (may raise: the
        caller sees it, nobody else does). Returns the result of `analyse` (its own or the shared one) or `Flight.BUSY`."""
        arrival = time.monotonic()
        with self._mutex:
            self._waiting += 1
        got = False
        try:
            got = lock.acquire(timeout=wait)
        finally:
            with self._mutex:
                self._waiting -= 1
        if not got:
            return self.BUSY
        try:
            done = self._done
            if done and done[0] == key and done[1] >= arrival:
                with self._mutex:
                    if not self._waiting:      # the last reader that waited takes the result: nothing keeps the document any more
                        self._done = None
                return done[2]
            self._done = None
            result = analyse()
            with self._mutex:
                self._done = (key, time.monotonic(), result) if self._waiting else None
            return result
        finally:
            lock.release()
