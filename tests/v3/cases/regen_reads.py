"""Area K - the reads of the launcher that run beside a long job (SOG-0841, lot 1) and the bounds of the files of data/ they open.

Rules covered
  * K1460 (SOG-0841, commit 1) the three reads of files of data/ that any pilot can write are bounded in size and fail closed: `aircraft.fleet_codes` (airline/fleet.json, 1 MiB),
    `vfr.base_icaos` (sia/base/fr/<cycle>/aerodromes.json, 20 MB) and `vfr.read_state` (the `_state.json` of a cache, 1 MiB); at the bound the file is read, one byte more it is not.
"""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

from lib import ROOT, case


def _verbs(name):
    """A module of tools/regen/ loaded by its file, as `regen_jobs.load_verbs` does, without registering its verbs."""
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    spec = importlib.util.spec_from_file_location(f'regen_reads_{name}', ROOT / 'tools' / 'regen' / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _padded(path, doc, size):
    """A JSON file of exactly `size` bytes: the document, then spaces (valid JSON, so only the size can refuse it)."""
    body = json.dumps(doc).encode('utf-8')
    assert len(body) <= size
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(body + b' ' * (size - len(body)))


@case('K1460', 'Three reads of files of data/ are bounded in size and fail closed: the fleet (1 MiB), the base of the French aerodromes (20 MB), the state of a cache (1 MiB) — the file at the bound is read, one byte more is not',
      'K', static=True, tags=('launcher',),
      rule='SOG-0841 (Sécurisation C, 7 Dec 2026): files of data/ that any pilot can write are not read without a bound, and six parallel reads make an unbounded one worse')
def k1460(c):
    A, V = _verbs('aircraft'), _verbs('vfr')
    with tempfile.TemporaryDirectory() as td:
        data = Path(td) / 'data'
        fleet, base, state = data / 'airline' / 'fleet.json', data / 'sia' / 'base' / 'fr' / '2026-12-03' / 'aerodromes.json', data / 'local' / 'vac' / '2026-12-03' / '_state.json'
        c.eq([A.MAX_FLEET_BYTES, V.MAX_BASE_BYTES, V.MAX_STATE_BYTES], [1_048_576, 20_000_000, 1_048_576], 'the bounds: 1 MiB, 20 MB, 1 MiB', what='bounds')
        _padded(fleet, {'aircraft': [{'type': 'A320'}, {'type': 'b738'}]}, A.MAX_FLEET_BYTES)
        c.eq(A.fleet_codes(str(data)), ['A320', 'B738'], 'the fleet file of exactly 1 MiB is read', what='fleet at the bound')
        _padded(fleet, {'aircraft': [{'type': 'A320'}]}, A.MAX_FLEET_BYTES + 1)
        c.eq(A.fleet_codes(str(data)), [], 'one byte more: no fleet (closed failure)', what='fleet over')
        _padded(base, {'data': [{'icao': 'LFPG'}, {'icao': 'LFBD'}]}, V.MAX_BASE_BYTES)
        c.eq(V.base_icaos(str(data), '2026-12-03'), ['LFBD', 'LFPG'], 'the base file of exactly 20 MB is read', what='base at the bound')
        _padded(base, {'data': [{'icao': 'LFPG'}]}, V.MAX_BASE_BYTES + 1)
        c.eq(V.base_icaos(str(data), '2026-12-03'), [], 'one byte more: no base (vfr/status then says « no-base »)', what='base over')
        _padded(state, {'cycle': '2026-12-03', 'absent': ['LFAA']}, V.MAX_STATE_BYTES)
        c.eq(V.read_state(str(data), '2026-12-03'), ['LFAA'], 'the state of exactly 1 MiB is read', what='state at the bound')
        _padded(state, {'cycle': '2026-12-03', 'absent': ['LFAA']}, V.MAX_STATE_BYTES + 1)
        c.eq(V.read_state(str(data), '2026-12-03'), [], 'one byte more: no absent aerodrome known (closed failure)', what='state over')
