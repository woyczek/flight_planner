"""The child process that reads the plan view of an approach chart on ONE owned copy (SOG-0843, 14 December 2026): the labels of its graticule and the drawn symbols of its waypoints
(`iac_graticule.read`). Launched by `tools/pdf_guard.py` only (`python -I`, an empty temporary folder, a cleaned environment, time and memory bounded by its parent), never by a page and never on a path that
comes from a page. The same two forms as `pdf_child.py` (one PDF: path, output, first page, last page (excluded), characters per page, package folders; several PDFs: `--many`, output, characters per page,
pages per PDF, characters for the pack, package folders, then the paths), each writing ONE JSON file.

For each of the first IAC_PAGES pages, the text of the page is the JSON of `iac_graticule.read`: numbers and the letters N S E W, nothing else leaves. The SIA draws these charts with glyph names `/MTnnn`
(the code of the character, no table to Unicode): they are declared to pdfminer here, in this process alone. The answer of this process is an UNTRUSTED input: the parent revalidates it field by field
(`tools/aero_chart_local.py`). It opens no network and no file other than the PDF and its output."""
import json
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pdf_child import _setup  # noqa: E402

IAC_PAGES = 2
MAX_DOCUMENT_PAGES = 12


def read_one(PdfReader, path, max_chars):
    raw = PdfReader(path)
    total = len(raw.pages)
    if not 1 <= total <= MAX_DOCUMENT_PAGES:
        raise ValueError('not an approach chart: too many pages')
    import pdfplumber
    from pdfminer.glyphlist import glyphname2unicode
    import iac_graticule
    glyphname2unicode.update({f'MT{n}': chr(n) for n in range(32, 8500)})
    import chart_reference_facts as R
    hasher = hashlib.sha256()
    with open(path, 'rb') as original:
        for block in iter(lambda: original.read(1024 * 1024), b''): hasher.update(block)
    digest = hasher.hexdigest()
    texts = []
    with pdfplumber.open(path) as pdf:
        for number, page in enumerate(pdf.pages[:IAC_PAGES], 1):
            try:
                doc = iac_graticule.read(page)
                doc['pointReferences'] = R.read(page, raw.pages[number-1].get('/Resources', {}), sha256=digest, number=number)
                text = json.dumps(doc, allow_nan=False)
                if len(text) > max_chars:
                    doc['pointReferences'] = R.unread(digest, number, 'source-bound')
                    text = json.dumps(doc, allow_nan=False)
            except (TypeError, ValueError):      # a number that is not finite: this page has no reading
                text = ''
            texts.append(text if len(text) <= max_chars else '')
    return total, texts


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--many':
        out, max_chars, dirs, paths = sys.argv[2], int(sys.argv[3]), json.loads(sys.argv[6]), sys.argv[7:]
        PdfReader, _counter = _setup(dirs)
        items = []
        for path in paths:
            try:
                total, texts = read_one(PdfReader, path, max_chars)
                items.append({'ok': True, 'pages': total, 'texts': texts, 'fonts': 0})
            except Exception:      # noqa: BLE001  (an unreadable PDF: said, the others are read)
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
