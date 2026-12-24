"""Transport interface of the MSFS reading: what a source of snapshots must give, and the closed lists the status is made of.

No real transport exists yet (no ctypes, no pipe, no socket): the protocol with the simulator is not written from memory. `Unavailable` stands in
and always answers `transport-missing`. Standard library only; Python 3.11 floor."""

# The reasons a transport (or the recorder) gives for « nothing to record right now »; the words on screen belong to the ergonomics session.
CAUSES = ('sim-absent', 'transport-missing', 'transport-refused', 'read-failed', 'not-enabled', 'no-sim-flag', 'no-flight', 'paused', 'replay',
          'clock-missing', 'write-failed')
# The states of reader.status(); a status is { 'state': one of these, 'cause': None or one of CAUSES }.
STATES = ('recording', 'waiting', 'off', 'unreachable', 'error')


class TransportError(Exception):
    """A snapshot could not be given; `code` is one of CAUSES (a closed list, never a free text, never a path)."""

    def __init__(self, code):
        if code not in CAUSES:
            raise ValueError('unknown transport code')
        super().__init__(code)
        self.code = code


class Transport:
    """A source of snapshots. `snapshot()` returns a dict keyed by the keys of simvars.SIMVARS (plus `paused` and `replay`, booleans given by the
    transport itself) or raises TransportError."""
    name = 'abstract'

    def snapshot(self):
        raise NotImplementedError


class Unavailable(Transport):
    """No real transport yet: every snapshot is refused with `transport-missing`."""
    name = 'unavailable'

    def snapshot(self):
        raise TransportError('transport-missing')
