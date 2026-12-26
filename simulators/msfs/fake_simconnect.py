"""A fake SimConnect SERVER speaking the same bytes as pipe_transport, on an in-memory duplex stream. It never touches a pipe, a socket or a simulator.

It parses the client's packets (sizes, type nibble, protocol, consecutive send ids), answers OPEN, records the definitions, requests and event subscriptions it
receives, and on `tick(values)` builds SIMOBJECT_DATA FROM those definitions (so the encoder and the decoder of pipe_transport are proven against each other, not
against a copy of themselves). On demand: an EVENT for a subscribed system event, an EXCEPTION for a SimVar name it is told to refuse (with the send id of the offending
packet) or for a given send id, QUIT, end of stream, an unknown frame, and malformed frames. `order` records the client's calls in order ('write', type id) / ('read',),
to prove that nothing is written after the client started reading. `hold_writes` / `hold_reads` (released by `release()`) make the client's write / read block, to prove that the caller of snapshot() never waits on I/O. Standard library only."""
import struct
import threading

from .simvars import SIMVARS

OPEN_ANSWER_NAME = 'FakeSimConnect'


class _Stream:
    """The client's end: read(n) blocks until at least one byte is there (or the stream is over: b''), write(b) feeds the server, close() ends it."""

    def __init__(self, server):
        self._server = server

    def read(self, n):
        return self._server._client_read(n)

    def write(self, data):
        return self._server._client_write(bytes(data))

    def close(self):
        self._server._client_close()


class FakeSimConnect:
    """`refuse`: SimVar names (core or optional: SIMULATION TIME, SIMULATION RATE) the server answers with an EXCEPTION as soon as their AddToDataDefinition arrives. `answer_open`: False = never answers OPEN."""

    def __init__(self, refuse=(), answer_open=True):
        self.refuse = set(refuse)
        self.answer_open = answer_open
        self.sessions = 0
        self.hold_writes = False       # True: the client's write() blocks until release() (a simulator that never reads the pipe)
        self.hold_reads = False        # True: the client's read() blocks until release(), even at end of stream (a reader stuck in a system call)
        self._cond = threading.Condition()
        self._new_session()

    def _new_session(self):
        with self._cond:
            self._out = bytearray()
            self._eof = False
            self._inbuf = bytearray()
            self.closed_by_client = False
            self.packets = []          # {'type', 'send_id', 'protocol'} per client packet, in order
            self.errors = []           # what was wrong with the client's bytes
            self.definitions = {}      # define id -> [{'name', 'unit', 'datatype'}]
            self.requests = {}         # request id -> define id
            self.events = {}           # client event id -> system event name
            self.order = []
            self.setup_done = False
            self._dead_defines = set()
            self._protocol = None
            self._cond.notify_all()

    # -------------------------------------------------------------------------------------------------------------------- the client's end
    def client_stream(self):
        """The opener given to PipeTransport(open_stream=...): each call is a NEW session (a reconnection)."""
        self.sessions += 1
        if self.sessions > 1:
            self._new_session()
        return _Stream(self)

    def _client_read(self, n):
        with self._cond:
            self.order.append(('read',))
            while self.hold_reads or (not self._out and not self._eof):
                self._cond.wait(0.05)
            if not self._out:
                return b''
            data = bytes(self._out[:n])
            del self._out[:n]
            return data

    def _client_close(self):
        with self._cond:
            self.closed_by_client = True
            self._eof = True
            self._cond.notify_all()

    def release(self):
        """Ends every hold: blocked writes go through, blocked reads go on (and return what is there, or end of stream)."""
        with self._cond:
            self.hold_writes = self.hold_reads = False
            self._cond.notify_all()

    def _client_write(self, data):
        with self._cond:
            while self.hold_writes:
                self._cond.wait(0.05)
            self._inbuf += data
            while len(self._inbuf) >= 4:
                size = struct.unpack_from('<I', self._inbuf)[0]
                if size < 16 or size > 1 << 20:
                    self.errors.append('bad size')
                    self._inbuf.clear()
                    break
                if len(self._inbuf) < size:
                    break
                frame = bytes(self._inbuf[:size])
                del self._inbuf[:size]
                self._packet(frame)
            self._cond.notify_all()
        return len(data)

    # -------------------------------------------------------------------------------------------------------------------- parsing the client
    @staticmethod
    def _text(raw):
        return raw.split(b'\x00', 1)[0].decode('latin-1')

    def _packet(self, frame):
        size, protocol, typ, send_id = struct.unpack_from('<IIII', frame)
        payload = frame[16:]
        if typ >> 28 != 0xF:
            self.errors.append('type nibble')
        type_id = typ & 0x0FFFFFFF
        if protocol not in (4, 5, 6) or (self._protocol is not None and protocol != self._protocol):
            self.errors.append('protocol')
        self._protocol = protocol
        if send_id != len(self.packets) + 1:
            self.errors.append('send id')
        self.packets.append({'type': type_id, 'send_id': send_id, 'protocol': protocol})
        self.order.append(('write', type_id))
        if type_id == 0x01:
            if len(payload) != 280:
                self.errors.append('open size')
            elif self.answer_open:
                self._emit(2, self._pad(OPEN_ANSWER_NAME) + struct.pack('<10I', 1, 0, 11, 0, 62651, 3, 11, 0, 62651, 3))
        elif type_id == 0x0C:
            if len(payload) != 528:
                self.errors.append('add size')
                return
            define = struct.unpack_from('<I', payload)[0]
            name, unit = self._text(payload[4:260]), self._text(payload[260:516])
            datatype = struct.unpack_from('<I', payload, 516)[0]
            self.definitions.setdefault(define, []).append({'name': name, 'unit': unit, 'datatype': datatype})
            if name in self.refuse:
                self._dead_defines.add(define)
                self._emit(1, struct.pack('<III', 7, send_id, 0))
        elif type_id == 0x0E:
            if len(payload) != 32:
                self.errors.append('request size')
                return
            request, define = struct.unpack_from('<II', payload)
            self.requests[request] = define
            if define in self._dead_defines:
                self._emit(1, struct.pack('<III', 7, send_id, 0))
        elif type_id == 0x17:
            if len(payload) != 260:
                self.errors.append('subscribe size')
                return
            self.events[struct.unpack_from('<I', payload)[0]] = self._text(payload[4:260])
            if len(self.events) == 2:
                self.setup_done = True
        else:
            self.errors.append('unknown packet type')

    @staticmethod
    def _pad(text, width=256):
        raw = text.encode('latin-1')
        return raw + bytes(width - len(raw))

    # -------------------------------------------------------------------------------------------------------------------- what the server says
    def _emit(self, recv_id, body, size=None):
        self._out += struct.pack('<III', len(body) + 12 if size is None else size, 4, recv_id) + body
        self._cond.notify_all()

    def values_from_snapshot(self, snap):
        """SimVar name -> value for tick(), from a snapshot dict (the keys of simvars.SIMVARS); engines beyond the snapshot's lists read 0."""
        out = {}
        for key, name, unit, indexed in SIMVARS:
            v = snap.get(key)
            if indexed:
                for i in range(4):
                    out[f'{name}:{i + 1}'] = (v[i] if isinstance(v, (list, tuple)) and i < len(v) else 0.0)
            else:
                out[name] = v
        out['SIMULATION RATE'] = snap.get('sim_rate', 1.0)       # an optional SimVar of the transport, not one of simvars.SIMVARS
        return out

    def tick(self, values):
        """One SIMOBJECT_DATA per request whose definition was not refused, built from the definition the client sent; a name missing from `values` reads 0 / ''."""
        with self._cond:
            for request, define in sorted(self.requests.items()):
                if define in self._dead_defines or define not in self.definitions:
                    continue
                body = struct.pack('<7I', request, 0, define, 0, 1, 1, len(self.definitions[define]))
                for d in self.definitions[define]:
                    v = values.get(d['name'])
                    if d['datatype'] == 9:
                        body += self._pad('' if v is None else str(v))
                    else:
                        body += struct.pack('<d', 0.0 if v is None else float(v))
                self._emit(8, body)

    def event(self, name, data):
        """An EVENT for a system event the client subscribed to (by name)."""
        with self._cond:
            ids = [i for i, n in self.events.items() if n == name]
            if not ids:
                raise ValueError('not subscribed: ' + name)
            self._emit(4, struct.pack('<III', 0, ids[0], data))

    def exception(self, send_id, code=1):
        with self._cond:
            self._emit(1, struct.pack('<III', code, send_id, 0))

    def quit(self):
        with self._cond:
            self._emit(3, b'')

    def eof(self):
        with self._cond:
            self._eof = True
            self._cond.notify_all()

    def unknown_frame(self):
        """A frame with an id the client does not know: it must be skipped by its size."""
        with self._cond:
            self._emit(99, b'\x01\x02\x03\x04\x05\x06\x07\x08')

    def malformed(self, kind):
        """'short': a size under 12; 'oversize': a size of 2 MiB, header only; 'truncated_data': a SIMOBJECT_DATA with fewer value bytes than its definition."""
        with self._cond:
            if kind == 'short':
                self._out += struct.pack('<III', 4, 4, 1)
            elif kind == 'oversize':
                self._out += struct.pack('<III', 2 << 20, 4, 8)
            elif kind == 'truncated_data':
                request = sorted(self.requests)[0] if self.requests else 1
                define = self.requests.get(request, 1)
                self._emit(8, struct.pack('<7I', request, 0, define, 0, 1, 1, 1) + b'\x00' * 8)
            else:
                raise ValueError('unknown kind')
            self._cond.notify_all()
