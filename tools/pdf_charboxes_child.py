"""Bounded native character boxes for chart readers, under pdf_guard only.

Uses the same optional PDFium dependency as the existing native chart builder, and
refuses a version outside the bounds of tools/requirements-optional.txt.
No network, source selection or chart interpretation occurs in this child.
One call reads ONE page. Its boxes are written in several bodies of at most
`max_chars` characters each (one JSON of schema 1 per body, in reading order):
the guard cuts a longer body, so a dense page is split, never truncated.
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pdf_child import _setup


def bodies(chars, max_chars):
    """The characters of one page as JSON bodies of schema 1, each of at most `max_chars` characters."""
    head, tail = '{"schema":1,"chars":[', ']}'
    out, part, size = [], [], len(head) + len(tail)
    for item in chars:
        one = json.dumps(item, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
        if len(head) + len(one) + len(tail) > max_chars:
            raise ValueError('native page output bound')
        if part and size + len(one) + 1 > max_chars:
            out.append(head + ','.join(part) + tail)
            part, size = [], len(head) + len(tail)
        size += len(one) + (1 if part else 0)
        part.append(one)
    out.append(head + ','.join(part) + tail)
    return out


def main():
    path, out = sys.argv[1:3]
    first, last, max_chars = map(int, sys.argv[3:6])
    if last - first != 1 or first < 0:
        raise ValueError('native page bound')
    _setup(json.loads(sys.argv[6]))
    from importlib.metadata import version, PackageNotFoundError
    import pdf_guard
    try:
        have = version('pypdfium2')
    except PackageNotFoundError:
        have = None
    if pdf_guard.BOUNDS_ERROR or pdf_guard.judge('pypdfium2', have) != 'ok':
        raise SystemExit('Declared optional PDFium version required; run installer_bibliotheques.cmd or .sh.')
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
                texts.extend(bodies(chars, max_chars))
            finally:
                text.close()
                page.close()
        Path(out).write_text(json.dumps({'pages': total, 'texts': texts, 'fonts': 0}, ensure_ascii=False), encoding='utf-8')
    finally:
        doc.close()


if __name__ == '__main__':
    main()
