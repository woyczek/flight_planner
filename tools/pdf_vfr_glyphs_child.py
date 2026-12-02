"""Bounded embedded holding-symbol outlines selected by their printed legend."""
import ctypes as C
import json
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from pdf_child import _setup


def main():
    path,out=sys.argv[1:3];first,last,max_chars=map(int,sys.argv[3:6]);reader_class,_=_setup(json.loads(sys.argv[6]))
    from importlib.metadata import version,PackageNotFoundError
    import pdf_guard
    try:have=version('pypdfium2')
    except PackageNotFoundError:have=None
    if pdf_guard.BOUNDS_ERROR or pdf_guard.judge('pypdfium2',have)!='ok':raise SystemExit('Declared optional PDFium version required; run installer_bibliotheques.cmd or .sh, OCR group.')
    import pypdfium2 as F
    import pypdfium2.raw as R
    from ground_pdf import plain
    from vfr_glyph_holds import select_metadata
    doc=F.PdfDocument(path);metadata=reader_class(path);texts=[]
    try:
        total=len(doc)
        for number in range(first,min(last,total)):
            page=doc[number];tp=page.get_textpage();meta=[];labels=[];tokens={};handles={};cache={}
            try:
                count=tp.count_chars()
                if count>50000:raise ValueError('native character bound')
                pieces=[];boxes=[]
                def flush():
                    value=' '.join(''.join(pieces).split())
                    if value and boxes:
                        if len(value)>500 or len(labels)>=5000:raise ValueError('native label bound')
                        labels.append({'text':value,'bbox':[min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)]})
                    pieces.clear();boxes.clear()
                for i in range(count):
                    value=tp.get_text_range(i,1)
                    if '\r' in value or '\n' in value:flush();continue
                    pieces.append(value)
                    if not value.strip():continue
                    box=list(tp.get_charbox(i));boxes.append(box)
                    if not all(math.isfinite(v) and abs(v)<100000 for v in box):raise ValueError('invalid native glyph box')
                    obj=tp.get_textobj(i)
                    if obj is None:continue
                    font=R.FPDFTextObj_GetFont(obj)
                    if not font:continue
                    pointer=C.cast(font,C.c_void_p).value
                    if pointer not in tokens:
                        if len(tokens)>=1000:raise ValueError('font count bound')
                        token='font-'+str(len(tokens));tokens[pointer]=token;handles[token]=font
                    token=tokens[pointer]
                    rgba=[C.c_uint() for _ in range(4)]
                    if not R.FPDFText_GetFillColor(tp.raw,i,*[C.byref(v) for v in rgba]):raise ValueError('unread glyph paint')
                    matrix=R.FS_MATRIX()
                    if not R.FPDFText_GetMatrix(tp.raw,i,C.byref(matrix)):raise ValueError('unread native glyph matrix')
                    x,y=C.c_double(),C.c_double()
                    if not R.FPDFText_GetCharOrigin(tp.raw,i,C.byref(x),C.byref(y)):raise ValueError('unread native glyph origin')
                    meta.append({'index':i,'text':value,'fontToken':token,'unicode':int(R.FPDFText_GetUnicode(tp.raw,i)),
                                 'fillRgba':[v.value for v in rgba],'embedded':int(R.FPDFFont_GetIsEmbedded(font)),
                                 'unicodeError':int(R.FPDFText_HasUnicodeMapError(tp.raw,i)),
                                 'generated':int(R.FPDFText_IsGenerated(tp.raw,i)),'renderMode':int(R.FPDFTextObj_GetTextRenderMode(obj)),
                                 'fontSize':R.FPDFText_GetFontSize(tp.raw,i),
                                 'matrix':[matrix.a,matrix.b,matrix.c,matrix.d,matrix.e,matrix.f],
                                 'origin':[x.value,y.value],'bbox':box})
                flush();size=list(page.get_size());viewports=json.loads(json.dumps(plain(metadata.pages[number].get('/VP',[])),allow_nan=False))
                try:selection=select_metadata(meta,labels,viewports,size)
                except ValueError as e:
                    texts.append(json.dumps({'schema':1,'glyphs':[],'sizePt':size,'labels':labels,'viewports':viewports,'unread':str(e)},allow_nan=False));continue
                glyphs=[];commands_count=0
                for g in meta:
                    if g['fontToken'] not in selection['fonts']:continue
                    if len(glyphs)>=500:raise ValueError('native glyph bound')
                    font=handles[g['fontToken']];key=(g['fontToken'],g['unicode'],g['fontSize'])
                    if key not in cache:
                        outline=R.FPDFFont_GetGlyphPath(font,g['unicode'],g['fontSize'])
                        if not outline:raise ValueError('embedded glyph outline unavailable')
                        count=R.FPDFGlyphPath_CountGlyphSegments(outline)
                        if not 0<=count<=2000:raise ValueError('glyph segment bound')
                        commands=[];curve=[]
                        for j in range(count):
                            seg=R.FPDFGlyphPath_GetGlyphPathSegment(outline,j);x,y=C.c_float(),C.c_float()
                            if not R.FPDFPathSegment_GetPoint(seg,C.byref(x),C.byref(y)):raise ValueError('unread glyph point')
                            point=[x.value,y.value];typ=R.FPDFPathSegment_GetType(seg)
                            if not all(math.isfinite(v) and abs(v)<10 for v in point):raise ValueError('glyph coordinate bound')
                            if typ==R.FPDF_SEGMENT_BEZIERTO:
                                curve.append(point)
                                if len(curve)==3:commands.append(['c',*curve]);curve=[]
                            elif not curve and typ in (R.FPDF_SEGMENT_MOVETO,R.FPDF_SEGMENT_LINETO):commands.append(['m' if typ==R.FPDF_SEGMENT_MOVETO else 'l',point])
                            else:raise ValueError('unsupported glyph command')
                            if R.FPDFPathSegment_GetClose(seg):
                                if curve:raise ValueError('close before end of glyph curve')
                                commands.append(['h'])
                        if curve:raise ValueError('incomplete glyph curve')
                        cache[key]=commands
                    commands_count+=len(cache[key])
                    if commands_count>50000:raise ValueError('glyph command bound')
                    glyphs.append({**g,'commands':cache[key]})
                body=json.dumps({'schema':1,'sizePt':size,'glyphs':glyphs,'labels':labels,'viewports':viewports},ensure_ascii=False,allow_nan=False)
                if len(body)>max_chars:raise ValueError('native output bound')
                texts.append(body)
            finally:tp.close();page.close()
        Path(out).write_text(json.dumps({'pages':total,'texts':texts,'fonts':0},ensure_ascii=False),encoding='utf-8')
    finally:doc.close()


if __name__=='__main__':main()
