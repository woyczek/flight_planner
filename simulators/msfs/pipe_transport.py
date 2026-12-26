"""The SimConnect protocol over the local named pipe of Microsoft Flight Simulator: our OWN code, standard library only (no ctypes, no socket, no _winapi), Python 3.11 floor.

CAVEATS, read them before trusting a byte:
  * the field order of the Open payload comes from a MODEL SUMMARY of a TRUNCATED page: it is NOT proven before the user's real trial. The protocol version table
    (FSX_SP2 4, KittyHawk 5, SunRise 6 with their numbers and aliases) was read verbatim;
  * the MSFS 2024 documentation answered 404 everywhere: NOTHING about 2024 is verified;
  * SIMULATION TIME and SIMULATION RATE (unit `number`) are asked as OPTIONAL SimVars, each alone: neither was found in the 2020 documentation pages;
  * the pipe path, the packet ids and the layouts below are facts given to this prototype, checked only against our own fake server (fake_simconnect.py): encoder
    and decoder agree with each other, which proves nothing about the simulator.

Design. `PipeTransport.snapshot()` connects at the first call (opening the pipe: no pipe is `sim-absent`) and starts ONE daemon thread, `msfs-pipe-reader`, which writes ALL the
setup packets first and THEN only reads (a synchronous Windows pipe handle serialises reads and writes: nothing is ever written after the first read, and no other thread ever writes).
snapshot() never blocks on I/O: a simulator that does not read the pipe blocks the reader thread, not the caller; while the setup is not written or OPEN is not received snapshot() answers
`no-flight`, and after `open_timeout` without OPEN it is `transport-refused`. Every state change made by a reader thread is ignored unless that thread belongs to the CURRENT session (a
generation number compared under the lock), so a late thread of a dropped session cannot touch the next one. A new session is not started while the previous reader thread is still alive
(it is blocked in an I/O call that closing the stream did not end): snapshot() answers `no-flight` until that thread is gone. One core definition holds only
the SimVars of the 2020 documentation (indexed ones asked for engines 1..4); SIMULATION TIME, not documented, has its own definition and request: an EXCEPTION on one
of ITS packets marks it dead (sim_time None; the same for SIMULATION RATE, `sim_rate`, an OPTIONAL entry of its own: neither is verified in the documentation) and touches nothing else, an exception on any core packet is `transport-refused`. Everything read is bounded.

What snapshot() answers when it has nothing to give (a closed code, never a text): `no-flight` = connected but waiting (no OPEN yet within the timeout, no data yet, the
simulator said it is not in a flight, or the last data is older than 3 s while the simulator is not paused); a paused simulator keeps giving its last snapshot with
`paused` True (it sends no data while paused); `transport-refused` = no OPEN within 5 s or an exception on a core packet (sticky: the owner tries another protocol);
`sim-absent` = no pipe, QUIT, or end of stream (the next call connects again); `read-failed` = a malformed frame (the stream is closed, the next call connects again)."""
import struct
import threading
import time

from .simvars import SIMVARS
from .transport import Transport, TransportError

PIPE_PATH = '\\\\.\\pipe\\Microsoft Flight Simulator\\SimConnect'

# protocol -> (major, minor, build major, build minor, alias): read verbatim.
PROTOCOLS = {4: (10, 0, 61259, 0, 'XSF'), 5: (11, 0, 62651, 3, 'HK'), 6: (12, 2, 282174, 999, 'RS')}
DEFAULT_PROTOCOL = 5

# client packet ids (type = 0xF0000000 | id)
SEND_OPEN, SEND_ADD_DEFINITION, SEND_REQUEST, SEND_SUBSCRIBE = 0x01, 0x0C, 0x0E, 0x17
# received packet ids
RECV_EXCEPTION, RECV_OPEN, RECV_QUIT, RECV_EVENT, RECV_SIMOBJECT_DATA = 1, 2, 3, 4, 8
DATATYPE_INT32, DATATYPE_FLOAT64, DATATYPE_STRING256 = 1, 4, 9
PERIOD_SECOND = 4
DATUM_ID_UNUSED = 0xFFFFFFFF
HEADER_SIZE = 16
RECV_HEADER_SIZE = 12
MAX_FRAME = 1 << 20                     # a received size above 1 MiB is a malformed frame
MAX_ENGINES = 4                         # NUMBER OF ENGINES is at most 4 in the documentation
APP_NAME = 'SOG Suite'

CORE_DEFINE_ID, CORE_REQUEST_ID = 1, 1
TIME_DEFINE_ID, TIME_REQUEST_ID = 2, 2          # SIMULATION TIME
RATE_DEFINE_ID, RATE_REQUEST_ID = 3, 3          # SIMULATION RATE
EVENT_PAUSE_ID, EVENT_SIM_ID = 1, 2


# ------------------------------------------------------------------------------------------------------------------------ encoding
def pack_string(text, width):
    """Latin1, zero padded to `width`; a string that does not leave room for its terminating zero, or that is not latin1, is refused (ValueError)."""
    raw = text.encode('latin-1')
    if len(raw) > width - 1:
        raise ValueError('string too long for its field')
    return raw + bytes(width - len(raw))


def _packet(protocol, type_id, send_id, payload):
    if protocol not in PROTOCOLS:
        raise ValueError('unknown protocol')
    return struct.pack('<IIII', HEADER_SIZE + len(payload), protocol, 0xF0000000 | type_id, send_id) + payload


def encode_open(protocol, send_id, app_name=APP_NAME):
    """Open (0x01): application name (256), uint32 0, uint8 0, alias (3 bytes zero padded), major, minor, build major, build minor."""
    if protocol not in PROTOCOLS:
        raise ValueError('unknown protocol')
    major, minor, build_major, build_minor, alias = PROTOCOLS[protocol]
    payload = pack_string(app_name, 256) + struct.pack('<IB', 0, 0) + alias.encode('latin-1').ljust(3, b'\x00') + struct.pack('<4I', major, minor, build_major, build_minor)
    return _packet(protocol, SEND_OPEN, send_id, payload)


def encode_add_definition(protocol, send_id, define_id, simvar, unit, datatype):
    """AddToDataDefinition (0x0C): define id, SimVar name (256), unit (256, empty for strings), data type, float32 epsilon 0, datum id 0xFFFFFFFF."""
    payload = struct.pack('<I', define_id) + pack_string(simvar, 256) + pack_string(unit, 256) + struct.pack('<IfI', datatype, 0.0, DATUM_ID_UNUSED)
    return _packet(protocol, SEND_ADD_DEFINITION, send_id, payload)


def encode_request(protocol, send_id, request_id, define_id):
    """RequestDataOnSimObject (0x0E): request id, define id, object id 0 (the user), period SECOND, flags, origin, interval, limit all 0."""
    return _packet(protocol, SEND_REQUEST, send_id, struct.pack('<8I', request_id, define_id, 0, PERIOD_SECOND, 0, 0, 0, 0))


def encode_subscribe(protocol, send_id, event_id, name):
    """SubscribeToSystemEvent (0x17): client event id, system event name (256)."""
    return _packet(protocol, SEND_SUBSCRIBE, send_id, struct.pack('<I', event_id) + pack_string(name, 256))


# ------------------------------------------------------------------------------------------------------------------------ definitions
def core_entries():
    """The core definition: [(snapshot key, SimVar name asked, unit asked, data type, engine index or None)], in definition order. Every SimVar of simvars.SIMVARS
    except sim_time, the indexed ones as NAME:1 .. NAME:4."""
    out = []
    for key, name, unit, indexed in SIMVARS:
        if key == 'sim_time':
            continue
        is_text = unit == 'string'
        datatype, asked = (DATATYPE_STRING256, '') if is_text else (DATATYPE_FLOAT64, unit)
        if indexed:
            out += [(key, f'{name}:{i + 1}', asked, datatype, i) for i in range(MAX_ENGINES)]
        else:
            out.append((key, name, asked, datatype, None))
    return out


def optional_entries():
    """The OPTIONAL SimVars, each in its OWN definition and request, each killed alone by an exception on its packets: [(snapshot key, SimVar name, unit, data type,
    define id, request id)]. Neither is verified in the documentation: SIMULATION TIME was not found in the 2020 pages, SIMULATION RATE (unit `number`) neither."""
    unit = next(u for k, _n, u, _i in SIMVARS if k == 'sim_time')
    return [('sim_time', 'SIMULATION TIME', unit, DATATYPE_FLOAT64, TIME_DEFINE_ID, TIME_REQUEST_ID),
            ('sim_rate', 'SIMULATION RATE', 'number', DATATYPE_FLOAT64, RATE_DEFINE_ID, RATE_REQUEST_ID)]


def _layout_size(entries):
    return sum(256 if e[3] == DATATYPE_STRING256 else 8 for e in entries)


def _decode_values(entries, data):
    """The values of a SIMOBJECT_DATA body in definition order: FLOAT64 8 bytes, STRING256 256 bytes (latin1, up to the first zero)."""
    out, pos = [], 0
    for e in entries:
        if e[3] == DATATYPE_STRING256:
            out.append(data[pos:pos + 256].split(b'\x00', 1)[0].decode('latin-1'))
            pos += 256
        else:
            out.append(struct.unpack_from('<d', data, pos)[0])
            pos += 8
    return out


class _Malformed(Exception):
    pass


class _Stale(Exception):
    """The reader thread belongs to a session that was dropped."""


def _default_open():
    return open(PIPE_PATH, 'r+b', buffering=0)


class PipeTransport(Transport):
    """`open_stream`: a function returning a duplex binary stream (read(n), write(b), close()); default: the real pipe. `protocol`: 4, 5 or 6. `clock`: monotonic seconds
    (injected by the cases). `open_timeout`: seconds to wait for OPEN. `stale_after`: age (seconds) after which the last data no longer counts."""
    name = 'simconnect-pipe'

    def __init__(self, open_stream=None, protocol=DEFAULT_PROTOCOL, clock=time.monotonic, open_timeout=5.0, stale_after=3.0, app_name=APP_NAME):
        if protocol not in PROTOCOLS:
            raise ValueError('unknown protocol')
        self._open_stream = open_stream or _default_open
        self.protocol, self._clock, self._open_timeout, self._stale_after, self._app_name = protocol, clock, open_timeout, stale_after, app_name
        self._core = core_entries()
        self._optional = optional_entries()
        self._core_size, self._opt_size = _layout_size(self._core), 8
        self._lock = threading.Lock()
        self._refused = False
        self._stream = None
        self._thread = None
        self._zombie = None              # the reader thread of a dropped session that did not end yet
        self._gen = 0
        self._reset()

    def _reset(self):
        """A new session: the generation changes under the lock, so every reader thread of an earlier session is ignored from now on."""
        with self._lock:
            self._gen += 1
            self._reset_locked()

    def _reset_locked(self):
        self._error = None               # a code set by the reader thread (sim-absent, read-failed, transport-refused)
        self._opened = False
        self._core_values = None
        self._core_at = None
        self._opt_value = {}             # optional key -> last value
        self._opt_dead = set()           # optional keys the simulator refused
        self._opt_seen = set()           # optional keys read at least once
        self._paused = False
        self._sim_on = True
        self._t0 = None

    # -------------------------------------------------------------------------------------------------------------------- public
    def optional_alive(self, key):
        """For an optional SimVar ('sim_time', 'sim_rate'): None while unknown, True once it was read, False when the simulator refused it."""
        with self._lock:
            return False if key in self._opt_dead else True if key in self._opt_seen else None

    @property
    def time_alive(self):
        """Kept for the first cases: optional_alive('sim_time')."""
        return self.optional_alive('sim_time')

    def snapshot(self):
        if self._refused:
            raise TransportError('transport-refused')
        if self._stream is None:
            self._connect()
        with self._lock:
            err, opened, core, core_at, paused, sim_on, t0 = self._error, self._opened, self._core_values, self._core_at, self._paused, self._sim_on, self._t0
        if err is not None:
            if err == 'transport-refused':
                self._refused = True
            self._drop()
            raise TransportError(err)
        if t0 is None:
            raise TransportError('no-flight')
        now = self._clock()
        if not opened:
            if now - t0 > self._open_timeout:
                self._refused = True
                self._drop()
                raise TransportError('transport-refused')
            raise TransportError('no-flight')
        if core is None or not sim_on:
            raise TransportError('no-flight')
        if now - core_at > self._stale_after and not paused:
            raise TransportError('no-flight')
        return self._assemble(core)

    def close(self):
        """Closes the stream and ends the reader thread; the transport may be used again (a new connection at the next snapshot)."""
        self._drop(1.0)
        self._refused = False

    # -------------------------------------------------------------------------------------------------------------------- connection
    def _connect(self):
        if self._zombie is not None:
            if self._zombie.is_alive():
                raise TransportError('no-flight')        # the previous reader is still blocked in an I/O call: no second session yet
            self._zombie = None
        try:
            stream = self._open_stream()
        except OSError:
            raise TransportError('sim-absent')
        self._reset()
        self._stream = stream
        self._t0 = self._clock()
        thread = threading.Thread(target=self._run, args=(stream, self._gen), name='msfs-pipe-reader', daemon=True)
        self._thread = thread
        thread.start()

    def _send_setup(self, stream, gen, sends):
        """ALL the packets, in one go, written by the reader thread before its first read. `sends` (send id -> role) is private to the thread until the setup is over."""
        sid = [0]

        def send(role, build):
            sid[0] += 1
            sends[sid[0]] = role
            data = build(sid[0])
            view = memoryview(data)
            while len(view):
                with self._lock:
                    if self._gen != gen:
                        raise _Stale()
                n = stream.write(view)
                if n is None:
                    break
                view = view[n:]
        p = self.protocol
        send('open', lambda s: encode_open(p, s, self._app_name))
        for _key, name, unit, datatype, _i in self._core:
            send('core', lambda s, name=name, unit=unit, datatype=datatype: encode_add_definition(p, s, CORE_DEFINE_ID, name, unit, datatype))
        send('core', lambda s: encode_request(p, s, CORE_REQUEST_ID, CORE_DEFINE_ID))
        for key, name, unit, datatype, define_id, request_id in self._optional:
            send('opt:' + key, lambda s, name=name, unit=unit, datatype=datatype, d=define_id: encode_add_definition(p, s, d, name, unit, datatype))
            send('opt:' + key, lambda s, d=define_id, r=request_id: encode_request(p, s, r, d))
        send('aux', lambda s: encode_subscribe(p, s, EVENT_PAUSE_ID, 'Pause'))
        send('aux', lambda s: encode_subscribe(p, s, EVENT_SIM_ID, 'Sim'))

    def _drop(self, join=0.05):
        """Closes the stream, forgets the session, waits at most `join` seconds for the thread (a daemon: one that does not end is remembered in `_zombie`, and its effects are ignored)."""
        stream, thread = self._stream, self._thread
        self._stream, self._thread = None, None
        self._reset()                       # new generation first: nothing the old thread does from now on counts
        if stream is not None:
            try:
                stream.close()
            except OSError:
                pass
        if thread is not None and thread is not threading.current_thread():
            thread.join(join)
            if thread.is_alive():
                self._zombie = thread

    # -------------------------------------------------------------------------------------------------------------------- reader thread
    def _read_exact(self, stream, n):
        buf = b''
        while len(buf) < n:
            chunk = stream.read(n - len(buf))
            if not chunk:
                return None
            buf += chunk
        return buf

    def _fail(self, code, gen, stream, close_stream=False):
        with self._lock:
            if self._gen != gen:
                return
            self._error = code
        if close_stream:
            try:
                stream.close()
            except OSError:
                pass

    def _run(self, stream, gen):
        sends = {}
        try:
            self._send_setup(stream, gen, sends)
            while True:
                head = self._read_exact(stream, RECV_HEADER_SIZE)
                with self._lock:
                    if self._gen != gen:
                        return
                if head is None:
                    self._fail('sim-absent', gen, stream)
                    return
                size, _proto, recv_id = struct.unpack('<III', head)
                if size < RECV_HEADER_SIZE or size > MAX_FRAME:
                    raise _Malformed()
                body = self._read_exact(stream, size - RECV_HEADER_SIZE) if size > RECV_HEADER_SIZE else b''
                if body is None:
                    self._fail('sim-absent', gen, stream)
                    return
                if not self._handle(gen, stream, sends, recv_id, body):
                    return
        except _Stale:
            return
        except _Malformed:
            self._fail('read-failed', gen, stream, close_stream=True)
        except ValueError:
            self._fail('read-failed', gen, stream, close_stream=True)
        except OSError:
            self._fail('sim-absent', gen, stream)

    def _handle(self, gen, stream, sends, recv_id, body):
        """One frame, applied only if `gen` is still the current session; False stops the reader."""
        if recv_id == RECV_EXCEPTION:
            if len(body) < 12:
                raise _Malformed()
            _exc, send_id, _index = struct.unpack('<III', body[:12])
            role = sends.get(send_id)
            if isinstance(role, str) and role.startswith('opt:'):
                with self._lock:
                    if self._gen == gen:
                        self._opt_dead.add(role[4:])
                        self._opt_value.pop(role[4:], None)
            elif role != 'aux':
                self._fail('transport-refused', gen, stream)
                return False
        elif recv_id == RECV_OPEN:
            with self._lock:
                if self._gen == gen:
                    self._opened = True
        elif recv_id == RECV_QUIT:
            self._fail('sim-absent', gen, stream)
            return False
        elif recv_id == RECV_EVENT:
            if len(body) < 12:
                raise _Malformed()
            _group, event_id, data = struct.unpack('<III', body[:12])
            with self._lock:
                if self._gen == gen:
                    if event_id == EVENT_PAUSE_ID:
                        self._paused = data != 0
                    elif event_id == EVENT_SIM_ID:
                        self._sim_on = data != 0
        elif recv_id == RECV_SIMOBJECT_DATA:
            if len(body) < 28:
                raise _Malformed()
            request = struct.unpack('<I', body[:4])[0]
            data = body[28:]
            if request == CORE_REQUEST_ID:
                if len(data) != self._core_size:
                    raise _Malformed()
                values = _decode_values(self._core, data)
                with self._lock:
                    if self._gen == gen:
                        self._core_values, self._core_at = values, self._clock()
            else:
                for key, _name, _unit, _datatype, _define, request_id in self._optional:
                    if request == request_id:
                        if len(data) != self._opt_size:
                            raise _Malformed()
                        value = struct.unpack('<d', data)[0]
                        with self._lock:
                            if self._gen == gen and key not in self._opt_dead:
                                self._opt_value[key] = value
                                self._opt_seen.add(key)
        return True                         # an unknown id is skipped by its size

    # -------------------------------------------------------------------------------------------------------------------- snapshot
    def _assemble(self, values):
        """The snapshot dict (the keys of the README), engines trimmed to NUMBER OF ENGINES."""
        snap, lists = {}, {}
        for (key, _name, _unit, _datatype, index), value in zip(self._core, values):
            if index is None:
                snap[key] = value
            else:
                lists.setdefault(key, []).append(value)
        count = snap.get('engine_count')
        n = int(count) if isinstance(count, float) and count == count and 0 <= count <= MAX_ENGINES else 0
        for key, lst in lists.items():
            snap[key] = lst[:n]
        with self._lock:
            for key, *_rest in self._optional:
                snap[key] = None if key in self._opt_dead else self._opt_value.get(key)
            snap['paused'] = self._paused
        snap['replay'] = None
        return snap
