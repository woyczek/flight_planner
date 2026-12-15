"""The child process that reads the NATIVE calage of a chart PDF (the /VP viewports of its first pages (forty at most)): launched by `tools/pdf_guard.py` only (`python -I`, empty temporary folder, cleaned environment, time and memory bounded
by its parent), never by a page and never by a path that comes from a page. The same two forms as `pdf_child.py` (one PDF: path, output, first page, last page (excluded), characters per page, package folders; several PDFs:
`--many`, output, characters per page, pages per PDF, characters for the pack, package folders, then the paths), each writing ONE JSON file.

For each page read (the first forty at most: `NATIVE_PAGES`), the text of the page is the JSON of `{ 'viewports': [...], 'box': [...] }`: only what the calibration needs, whatever else the PDF holds is dropped here — the /BBox of the viewport
and, of its /Measure, the /Subtype, the /GCS (/Type, /EPSG), the /LPTS, the /GPTS and the /Bounds; `box` is the geometry of the page (MediaBox, CropBox, /Rotate: nine numbers) that puts a calage in the frame of the
drawn page (SOG-0843 lot 3). Counts are bounded (16 viewports, 16 numbers an array). The answer of this process is an UNTRUSTED input: the parent revalidates it
field by field (`tools/aero_chart_native.py`). It opens no network and no file other than the PDFs and its output."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pdf_child import _setup  # noqa: E402

NATIVE_PAGES = 40      # = aero_charts.NATIVE_READ_PAGES (kept equal by K1809)
MAX_VIEWPORTS = 16
MAX_NUMBERS = 16


def plain(value, depth=0):
    """pypdf objects as plain values, bounded (depth 10, 100 entries): the same bounds as `ground_pdf.plain`, written here so that the child imports nothing else of the suite."""
    if depth > 10:
        raise ValueError('metadata depth limit')
    if hasattr(value, 'get_object'):
        value = value.get_object()
    if isinstance(value, dict):
        if len(value) > 100:
            raise ValueError('metadata size limit')
        return {str(k): plain(v, depth + 1) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        if len(value) > 100:
            raise ValueError('metadata array limit')
        return [plain(v, depth + 1) for v in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def numbers(v):
    """A short list of plain numbers, or None."""
    if not isinstance(v, list) or len(v) > MAX_NUMBERS:
        return None
    out = []
    for x in v:
        if isinstance(x, bool) or not isinstance(x, (int, float)):
            return None
        out.append(x)
    return out


def viewport(vp):
    """The part of one viewport that the calibration reads, or None."""
    if not isinstance(vp, dict):
        return None
    m = vp.get('/Measure')
    out = {'/BBox': numbers(vp.get('/BBox'))}
    if isinstance(m, dict):
        gcs = m.get('/GCS') if isinstance(m.get('/GCS'), dict) else {}
        out['/Measure'] = {'/Subtype': m.get('/Subtype') if isinstance(m.get('/Subtype'), str) else None,
                           '/GCS': {'/Type': gcs.get('/Type') if isinstance(gcs.get('/Type'), str) else None, '/EPSG': gcs.get('/EPSG') if isinstance(gcs.get('/EPSG'), int) else None},
                           '/LPTS': numbers(m.get('/LPTS')), '/GPTS': numbers(m.get('/GPTS')), '/Bounds': numbers(m.get('/Bounds'))}
    return out


def box(page):
    """The geometry of the page (SOG-0843 lot 3): its MediaBox and CropBox (left, bottom, right, top, inherited, as the library normalises them) and its /Rotate, nine plain numbers, or None
    when the library gives no such thing (the parent revalidates them and draws nothing from a page without them)."""
    try:
        m, c = page.mediabox, page.cropbox
        out = [float(v) for v in (m.left, m.bottom, m.right, m.top, c.left, c.bottom, c.right, c.top)] + [int(page.rotation)]
    except Exception:      # noqa: BLE001  (a stand-in, a damaged box: no geometry for this page)
        return None
    return out if all(v == v and abs(v) < 1e9 for v in out) else None


def page_text(page):
    vps = plain(page.get('/VP', []))
    if not isinstance(vps, list):
        vps = [vps]
    out = {'viewports': [v for v in (viewport(x) for x in vps[:MAX_VIEWPORTS]) if v is not None]}
    geometry = box(page)
    if geometry is not None:
        out['box'] = geometry
    return json.dumps(out, allow_nan=False)


def read_one(PdfReader, path, first, last, max_chars):
    reader = PdfReader(path)
    total = len(reader.pages)
    texts = []
    for i in range(first, min(last, total, first + NATIVE_PAGES)):
        try:
            t = page_text(reader.pages[i])
        except Exception:      # a page whose metadata is too deep or too large has no readable calage: an empty page, the others are read
            t = json.dumps({'viewports': []})
        texts.append(t[:max_chars])
    return total, texts


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--many':
        out, max_chars, _max_pages, _max_pack, dirs, paths = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), json.loads(sys.argv[6]), sys.argv[7:]
        PdfReader, _counter = _setup(dirs)
        items = []
        for path in paths:
            try:
                total, texts = read_one(PdfReader, path, 0, NATIVE_PAGES, max_chars)
                items.append({'ok': True, 'pages': total, 'texts': texts, 'fonts': 0})
            except Exception:      # an unreadable PDF (damaged, encrypted, too deep): said, the others are read
                items.append({'ok': False})
        with open(out, 'w', encoding='utf-8') as f:
            json.dump({'items': items}, f, ensure_ascii=False, allow_nan=False)
        return
    path, out, first, last, max_chars, dirs = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), json.loads(sys.argv[6])
    PdfReader, _counter = _setup(dirs)
    total, texts = read_one(PdfReader, path, first, last, max_chars)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump({'pages': total, 'texts': texts, 'fonts': 0}, f, ensure_ascii=False, allow_nan=False)


if __name__ == '__main__':
    main()
