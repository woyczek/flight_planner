"""The child process that runs the automatic calage of a VAC on ONE owned copy (SOG-0843, the relay's GO of 9 Dec 2026): `automatic_seed` of `tools/report-vfr/vac_auto.py` (the
suite's own reader since 14 December 2026). Launched by `tools/pdf_guard.py` only (`python -I`, an empty temporary folder, a cleaned environment, time and memory bounded by its parent), never by a page and never on a path
that comes from a page. The same two forms as `pdf_child.py` (one PDF: path, output, first page, last page (excluded), characters per page, package folders; several PDFs: `--many`, output, characters
per page, pages per PDF, characters for the pack, package folders, then the paths), each writing ONE JSON file.

A PDF of more than AUTO_PAGES pages is not read (a VAC has a few pages; the longest heliport book published has 15). For each page, the text of the page is the JSON of
`{ 'size': [widthPt, heightPt], 'cal': { 'longitude': [x0, lon0, x1, lon1], 'latitude': [y0, lat0, y1, lat1], 'residualPdfPt': r } | null }`: only what the calage needs (the author's tool also
finds vectors, features and texts: dropped here). `cal` also has 'mapFrameBoundsPdf' and 'blankBoundsPdf', together, only when a second drawing was found under the map. The answer of this process is an UNTRUSTED input: the parent revalidates it field by field (`tools/aero_chart_local.py`). It opens no network and no
file other than the PDF and its output."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pdf_child import _setup  # noqa: E402

AUTO_PAGES = 20
KEEP = ('longitude', 'latitude', 'residualPdfPt')
# SOG-0855 (a): the attributes of the published final turns that `automatic_seed` reads per page (bdd6cd9ba, `circuitReading`): ONLY the runway and the hand of each row and the reason
# the page was left unread, in closed forms; the source coordinates, the identifiers and the paths of the tool are dropped here, the parent revalidates the rest
RUNWAY = re.compile(r'(0[1-9]|[12][0-9]|3[0-6])[LRC]?')
HANDS = ('MG', 'MD')
MAX_ROWS = 32
METHOD = 'published_final_turn_glyph'
SHA = re.compile(r'[0-9a-f]{64}')
UNREAD = ('unsupported-circuit-layout', 'circuit-unread', 'ambiguous-turn-association')


def circuits_of(p, reading):
    """{ reading, rows: [{ id, runway, hand, page, sha256, handMethod, status }], unread: [reason] } of one page of the tool, in closed forms; None when the tool has no circuit reading (an older one).
    The source of a row (PDF coordinates, references, paths) is dropped here."""
    if type(reading) is not int or not isinstance(p, dict):
        return None
    rows, seen = [], set()
    for r in (p.get('circuits') or [])[:MAX_ROWS]:
        if not isinstance(r, dict):
            continue
        runway, hand, key = r.get('runway'), r.get('hand'), (r.get('runway'), r.get('hand'))
        if isinstance(runway, str) and RUNWAY.fullmatch(runway) and hand in HANDS and key not in seen and r.get('handMethod') == METHOD and r.get('status') == 'check'                 and type(r.get('page')) is int and isinstance(r.get('sha256'), str) and SHA.fullmatch(r['sha256']) and isinstance(r.get('id'), str) and len(r['id']) <= 40:
            seen.add(key)
            rows.append({'id': r['id'], 'runway': runway, 'hand': hand, 'page': r['page'], 'sha256': r['sha256'], 'handMethod': METHOD, 'status': 'check'})
    why = [x if x in UNREAD else ('page-bound' if 'bound' in str(x) else 'failed') for x in (p.get('circuitUnread') or [])[:4] if isinstance(x, str)]
    return {'reading': reading, 'rows': rows, 'unread': sorted(set(why))}


def classing_apart(tool):
    """The author's family classification (`circuit_family_detectors`) runs after the hands are read and only sorts them into families, which this child drops. When it gives up (one of its bounds),
    `vac_auto` would replace the reasons of the reader of the hands by that bound, and a read hand would be shown « not read »: the page keeps what the reader of the hands said (rows and reasons)."""
    detect = tool.circuit_family_detectors
    if getattr(detect, 'apart', False):
        return

    def apart(*args):
        try:
            return detect(*args)
        except ValueError:
            return {name: {'state': 'echec', 'hands': [], 'evidence': []} for name in tool.CIRCUIT_FAMILIES}
    apart.apart = True
    tool.circuit_family_detectors = apart


def scales_of(path, count):
    """The scale PRINTED on each of the first `count` pages (`iac_graticule.printed_scale`), None where there is none or where the page cannot be read: a printed number, the starting size of a hand calage."""
    out = [None] * count
    try:
        import pdfplumber
        from pdfminer.glyphlist import glyphname2unicode
        import iac_graticule
        glyphname2unicode.update({f'MT{n}': chr(n) for n in range(32, 8500)})
        with pdfplumber.open(path) as pdf:
            for i, page in enumerate(pdf.pages[:count]):
                try:
                    words = page.extract_words(x_tolerance=1.5, keep_blank_chars=True)
                    out[i] = iac_graticule.printed_scale(str(w.get('text', '')) for w in words[:3000])
                except Exception:      # noqa: BLE001  (a page that cannot be read has no scale; the others are read)
                    continue
    except Exception:      # noqa: BLE001  (no reader of pages: no scale, the calage is not concerned)
        return [None] * count
    return out


def page_text(p, reading=None, scale=None):
    cal = p.get('calibration') if isinstance(p, dict) else None
    out = {'size': [p.get('widthPt'), p.get('heightPt')] if isinstance(p, dict) else None, 'cal': {k: cal.get(k) for k in KEEP} if isinstance(cal, dict) else None}
    if out['cal'] is not None and 'blankBoundsPdf' in cal:      # a second drawing found under the map: the two go together, only then
        out['cal'].update({k: cal.get(k) for k in ('mapFrameBoundsPdf', 'blankBoundsPdf')})
    if type(scale) is int:
        out['scale'] = scale      # printed on the page: only the starting size of a hand calage
    circuits = circuits_of(p, reading)
    if circuits is not None:
        out['circuits'] = circuits
    try:
        return json.dumps(out, allow_nan=False)
    except (TypeError, ValueError):      # a number that is not finite, an object that is not plain: this page has no calage
        return json.dumps({'size': None, 'cal': None})


def read_one(PdfReader, path, max_chars):
    total = len(PdfReader(path).pages)
    if not 1 <= total <= AUTO_PAGES:
        raise ValueError('not a VAC: too many pages')
    if str(HERE / 'report-vfr') not in sys.path:
        sys.path.insert(0, str(HERE / 'report-vfr'))
    import vac_auto
    classing_apart(vac_auto)
    audit = vac_auto.automatic_seed({'icao': 'ZZZZ', 'sources': {'VAC': {'file': path}}})
    pages = audit['sources']['VAC']['pages']
    reading = (audit.get('vac') or {}).get('circuitReading')
    scales = scales_of(path, min(len(pages), AUTO_PAGES))
    return total, [page_text(p, reading, scales[i])[:max_chars] for i, p in enumerate(pages[:AUTO_PAGES])]


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--many':
        out, max_chars, dirs, paths = sys.argv[2], int(sys.argv[3]), json.loads(sys.argv[6]), sys.argv[7:]
        PdfReader, _counter = _setup(dirs)
        items = []
        for path in paths:
            try:
                total, texts = read_one(PdfReader, path, max_chars)
                items.append({'ok': True, 'pages': total, 'texts': texts, 'fonts': 0})
            except Exception:      # noqa: BLE001  (an unreadable PDF, a page the author's tool cannot read: said, the others are read)
                items.append({'ok': False})
        with open(out, 'w', encoding='utf-8') as f:
            json.dump({'items': items}, f, ensure_ascii=False, allow_nan=False)
        return
    path, out, max_chars, dirs = sys.argv[1], sys.argv[2], int(sys.argv[5]), json.loads(sys.argv[6])
    PdfReader, _counter = _setup(dirs)
    total, texts = read_one(PdfReader, path, max_chars)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump({'pages': total, 'texts': texts, 'fonts': 0}, f, ensure_ascii=False, allow_nan=False)


if __name__ == '__main__':
    main()
