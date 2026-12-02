"""Bounded native character boxes for chart readers, under pdf_guard only.

Uses the same optional PDFium dependency as the existing native chart builder.
No network, source selection or chart interpretation occurs in this child.
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pdf_child import _setup


def main():
    path, out = sys.argv[1:3]
    first, last, max_chars = map(int, sys.argv[3:6])
    _setup(json.loads(sys.argv[6]))
    import pypdfium2 as F
    import pypdfium2.raw as R
    from proc_serial_positions import native_character
    doc = F.PdfDocument(path)
    texts = []
    try:
        total = len(doc)
        for number in range(first, min(last, total)):
            page = doc[number]
            text = page.get_textpage()
            try:
                count = text.count_chars()
                if count > 50000:
                    raise ValueError('native character bound')
                chars = []
                for i in range(count):
                    value = text.get_text_range(i, 1)
                    if value and value not in ('\r', '\n'):
                        hyphen_fn = getattr(R, 'FPDFText_IsHyphen', None)
                        generated_fn = getattr(R, 'FPDFText_IsGenerated', None)
                        hyphen = int(hyphen_fn(text.raw, i)) if hyphen_fn else -1
                        generated = int(generated_fn(text.raw, i)) if generated_fn else -1
                        unicode_value = int(R.FPDFText_GetUnicode(text.raw, i))
                        decoded = native_character(value, hyphen, unicode_value, generated)
                        item = {'text': decoded, 'bbox': [round(v, 4) for v in text.get_charbox(i)]}
                        if decoded != value:
                            item.update(sourceText=value, nativeHyphen=hyphen,
                                        nativeUnicode=unicode_value, nativeGenerated=generated)
                        chars.append(item)
                body = json.dumps({'schema': 1, 'chars': chars}, ensure_ascii=False, allow_nan=False)
                if len(body) > max_chars:
                    raise ValueError('native page output bound')
                texts.append(body)
            finally:
                text.close()
                page.close()
        Path(out).write_text(json.dumps({'pages': total, 'texts': texts, 'fonts': 0}, ensure_ascii=False), encoding='utf-8')
    finally:
        doc.close()


if __name__ == '__main__':
    main()
