"""The index of the VAC atlas of a cycle, asked ONE time per cycle (SOG-0948; the ergonomist's choice (a) of 18 December 2026, on the user's words: « l'index est connu à partir d'un simple get vers l'AIP »).

`ensure(data, cycle)` answers « is the VAC index of this cycle here? » and, if it is not, asks the SIA for it once. The index is `data/local/eaip/<cycle>/vac-index.json`, the file that `proc_sia.vac_local` reads
(`{ schema: 1, cycle, icaos: [codes] }`: aerodrome codes only, nothing of a chart). It lets the procedures build write `charts.vac` for an aerodrome whose VAC is NOT on the workstation, so that its sheet has a
VAC line. This lifts the rule « never a request » of 30 October 2026 for THIS file only; no PDF is asked, no page of an aerodrome either.

  · One function, one GET per cycle, never per aerodrome. The address is computed from the cycle (`proc_sia.eaip_url`), like the other addresses of the eAIP: nothing that a page contains becomes an address.
  · The answer is untrusted data and bounded: at most MAX_BYTES read, at most MAX_ICAOS codes kept. It is never parsed as HTML: a linear scan for the names `AD-2.<CODE>.pdf` over the bytes (no tree, no script,
    no nested pattern), the codes sorted and written. Nothing else of the answer is kept.
  · A failure NEVER fails the work that calls it: no exception leaves this module, the answer says `warning: { code: 'vac-index-unread' }` and the work goes on. The sentence is the caller's (four languages, SOG-0948).
  · An index already on the disk for this cycle (taken from the package of a disc, `eaip_fr_package.take_vac_index`, or asked before) is kept: no request.

Standard library only. `get` and `base` are for the cases (a fake server): they are never taken from a request of the page."""
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import outbound  # noqa: E402
import proc_sia  # noqa: E402

INDEX_PATH = 'Atlas-VAC/PDF_AIPparSSection/VAC/AD/'      # under the disc of the eAIP: the folder of the VAC of the atlas, the same one `proc_sia.vac_url` names the PDFs of
MAX_BYTES = 2 * 1024 * 1024      # what one answer may weigh: a listing of some thousand names is far under; over it, the answer is not an index and nothing is kept
MAX_ICAOS = 3000      # the codes kept: with the 8 bytes of a code in vac-index.json, far under VAC_INDEX_MAX (64 KiB) that the reader of the file allows
TIMEOUT = 30      # seconds for one operation of the socket: a server that sends a byte every 29 s is not stopped by it
DEADLINE = 60      # seconds for the WHOLE answer, read in pieces (a slow server is not waited for beyond it)
CHUNK = 64 * 1024
WARNING = 'vac-index-unread'
CODE = re.compile(rb'AD-2\.([A-Z0-9]{4})\.pdf')      # a fixed prefix and suffix around four characters: linear on any input


def index_url(cycle):
    """The address of the VAC folder of the atlas of `cycle` (« AAAA-MM-JJ »), on the disc of the eAIP of that cycle; ValueError for a cycle that is not one."""
    m = re.match(r'^(.*?/eAIP_[^/]+)/', proc_sia.eaip_url(cycle) + '/')
    if not m:
        raise ValueError('no disc')
    return f'{m.group(1)}/{INDEX_PATH}'


def codes_of(body):
    """The sorted aerodrome codes named `AD-2.<CODE>.pdf` in `body` (bytes); [] for an answer that is not an index (over the bounds, or no such name)."""
    if not isinstance(body, (bytes, bytearray)) or len(body) > MAX_BYTES:
        return []
    found = sorted({m.decode('ascii') for m in CODE.findall(body)})
    return found if len(found) <= MAX_ICAOS else []


def _cache(data, cycle):
    return os.path.join(data, 'local', 'eaip', cycle)


def have(data, cycle):
    """The number of codes of `data/local/eaip/<cycle>/vac-index.json` when it is a valid index OF THIS CYCLE (the shape that `vac_local` reads, within its size bound), else 0."""
    path = os.path.join(_cache(data, cycle), proc_sia.VAC_INDEX)
    try:
        if os.path.getsize(path) > proc_sia.VAC_INDEX_MAX:
            return 0
        with open(path, encoding='utf-8') as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return 0
    return len(doc['icaos']) if isinstance(doc, dict) and doc.get('schema') == 1 and doc.get('cycle') == cycle and isinstance(doc.get('icaos'), list) else 0


def _get(url):
    end = time.monotonic() + DEADLINE
    body = b''
    with outbound.urlopen(urllib.request.Request(url), timeout=TIMEOUT, absent_ok=True) as r:
        while len(body) <= MAX_BYTES:
            if time.monotonic() > end:
                raise TimeoutError('the answer is too slow')
            piece = r.read1(min(CHUNK, MAX_BYTES + 1 - len(body)))      # read1: what has arrived, not a wait for CHUNK bytes (a server that drips would hold `read` past the deadline)
            if not piece:
                break
            body += piece
    return body


def ensure(data, cycle, get=None, base=None):
    """`{ ok, fetched, icaos }` (the number of codes) when the index of `cycle` is on the disk (already, or just asked and written: `fetched`), `{ ok: False, fetched: False, icaos: 0, warning: { code: 'vac-index-unread' } }` otherwise
    (no network, an answer that is not an index, a disk that refuses the file, a cycle that is not one): never an exception. `get(url)` returns bytes (the request by default), `base` replaces the address of the
    folder (the cases only)."""
    failed = {'ok': False, 'fetched': False, 'icaos': 0, 'warning': {'code': WARNING}}
    try:
        if not isinstance(data, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', str(cycle)):
            return failed
        held = have(data, cycle)
        if held:
            return {'ok': True, 'fetched': False, 'icaos': held}
        url = base if base is not None else index_url(cycle)
        proc_sia.held_answer(url)      # LFPO (23 déc. 2026) : la mémoire des réponses PAR ADRESSE de proc_sia — un 4xx est tenu (une autre adresse à chaque cycle), une panne pas avant 10 minutes ; le code HTTP seul est gardé, jamais le texte du site
        try:
            raw = (get or _get)(url)
        except BaseException as e:      # noqa: BLE001 — noté puis relevé : ensure() ne lève jamais (ci-dessous)
            proc_sia.note_answer(url, e)
            raise
        proc_sia.note_answer(url)
        codes = codes_of(raw)
        if not codes:
            return failed
        import eaip_fr_package
        cache = _cache(data, cycle)
        os.makedirs(cache, exist_ok=True)
        eaip_fr_package._write_vac_index(Path(cache), {'cycle': cycle}, codes)
        return {'ok': True, 'fetched': True, 'icaos': len(codes)}
    except Exception:  # noqa: BLE001 — the contract: this never makes the work that calls it fail
        return failed
