"""One raster page, only under pdf_guard's isolated timed/memory-bound child."""
import base64
import io
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pdf_child import _setup


def main():
    """Render a bounded PNG without importing PDF libraries into the server."""
    path, out, number, dirs = sys.argv[1:5]
    _setup(json.loads(dirs))
    import pdf_guard
    pdf_guard.check_library('pypdfium2')      # SOG-0754 : la borne de sécurité vaut aussi pour l'aperçu ; un code de sortie dédié (pdf_guard.LIB_EXITS)
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(path)
    try:
        total = len(doc); number = int(number)
        if not 1 <= number <= min(total, 2000):
            raise ValueError('page outside preview bounds')
        page = doc[number - 1]; width, height = page.get_size()
        if not 0 < width <= 4000 or not 0 < height <= 4000:
            raise ValueError('PDF page outside preview dimensions')
        scale = min(2, 1198 / width, 1698 / height)
        image = page.render(scale=scale).to_pil(); output = io.BytesIO(); image.save(output, format='PNG')
        body = output.getvalue()
        if len(body) > 2 * 1024 * 1024:
            raise ValueError('PNG exceeds preview bound')
        value = {'pages': min(total, 2000), 'png': base64.b64encode(body).decode('ascii')}
        Path(out).write_text(json.dumps(value), encoding='utf-8')
    finally:
        doc.close()


if __name__ == '__main__':
    main()
