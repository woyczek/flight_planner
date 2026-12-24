"""The reader of the MSFS reading: one pass a second feeds the position cache and the recorder from a transport; `position()` and `status()` are what the owner
(the launcher, one day: a proposal) asks. No thread here: the owner calls `tick()` once a second. Standard library only; Python 3.11 floor."""
import time

from .simvars import to_position, to_raw
from .transport import TransportError

POSITION_MAX_AGE = 3.0      # seconds: an older position is not given (a position that is not fresh is worse than none)
# How a transport code shows in the status.
_OFF = ('not-enabled', 'no-sim-flag')
_WAITING = ('no-flight', 'paused', 'replay')
_ERROR = ('write-failed', 'clock-missing')


class MsfsReader:
    """`transport`: a transport.Transport; `recorder`: an fpm_recorder.FpmRecorder or None (position only); `clock`: monotonic seconds (age of the position);
    `wall`: epoch seconds (stamped on the raw samples)."""

    def __init__(self, transport, recorder=None, clock=time.monotonic, wall=time.time):
        self.transport, self.recorder, self._clock, self._wall = transport, recorder, clock, wall
        self._position = None        # (position dict, clock when read)
        self._snap = None            # the last snapshot, for paused / replay
        self._error = None           # the code of the last TransportError, None when the last pass read

    def tick(self):
        """One pass: a snapshot, kept as the last position and fed to the recorder. A failed read gives no position and a status code, and feeds nothing."""
        try:
            snap = self.transport.snapshot()
        except TransportError as e:
            self._error = e.code
        except (OSError, ValueError):
            self._error = 'read-failed'
        else:
            self._error = None
            self._snap = snap
            pos = to_position(snap)
            self._position = (pos, self._clock()) if pos is not None else None
            if self.recorder is not None:
                self.recorder.feed(to_raw(snap, self._wall()))
            return
        self._position = None
        self._snap = None

    def position(self):
        """The last position (the contract of tools/sim_position.py, without `at`: the caller stamps it) if it was read less than 3 s ago, else None."""
        if self._position is None:
            return None
        pos, at = self._position
        return dict(pos) if self._clock() - at < POSITION_MAX_AGE else None

    def status(self):
        """{ 'state', 'cause' } from the closed lists of transport.py; never a path, never a free text."""
        if self._error is not None:
            code = self._error
            state = 'off' if code in _OFF else 'waiting' if code in _WAITING else 'error' if code in _ERROR else 'unreachable'
            return {'state': state, 'cause': code}
        rec = self.recorder.status() if self.recorder is not None else None
        if rec is not None and rec['state'] == 'error':
            return rec
        if self._snap is not None and self._snap.get('replay'):
            return {'state': 'waiting', 'cause': 'replay'}
        if self._snap is not None and self._snap.get('paused'):
            return {'state': 'waiting', 'cause': 'paused'}
        return rec if rec is not None else {'state': 'waiting', 'cause': 'no-flight'}
