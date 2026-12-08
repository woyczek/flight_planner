"""The child process that runs the author's automatic calage of a VAC on ONE owned copy (SOG-0843, the relay's GO of 9 Dec 2026): `automatic_seed` of `tools/report-vfr/vac_auto.py`, called as
it is and never changed. Launched by `tools/pdf_guard.py` only (`python -I`, an empty temporary folder, a cleaned environment, time and memory bounded by its parent), never by a page and never on a path
that comes from a page. The same two forms as `pdf_child.py` (one PDF: path, output, first page, last page (excluded), characters per page, package folders; several PDFs: `--many`, output, characters
per page, pages per PDF, characters for the pack, package folders, then the paths), each writing ONE JSON file.

A PDF of more than AUTO_PAGES pages is not read (a VAC has a few pages). For each page, the text of the page is the JSON of
`{ 'size': [widthPt, heightPt], 'cal': { 'longitude': [x0, lon0, x1, lon1], 'latitude': [y0, lat0, y1, lat1], 'residualPdfPt': r } | null }`: only what the calage needs (the author's tool also
finds vectors, features and texts: dropped here). The answer of this process is an UNTRUSTED input: the parent revalidates it field by field (`tools/aero_chart_local.py`). It opens no network and no
file other than the PDF and its output."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pdf_child import _setup  # noqa: E402

AUTO_PAGES = 12
KEEP = ('longitude', 'latitude', 'residualPdfPt')


def page_text(p):
    cal = p.get('calibration') if isinstance(p, dict) else None
    out = {'size': [p.get('widthPt'), p.get('heightPt')] if isinstance(p, dict) else None, 'cal': {k: cal.get(k) for k in KEEP} if isinstance(cal, dict) else None}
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
    audit = vac_auto.automatic_seed({'icao': 'ZZZZ', 'sources': {'VAC': {'file': path}}})
    pages = audit['sources']['VAC']['pages']
    return total, [page_text(p)[:max_chars] for p in pages[:AUTO_PAGES]]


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
