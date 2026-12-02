"""Bounded native blue-diagram vectors, only launched through pdf_guard.

This acquisition helper retains source commands, paint and matrices. Interpretation
of the measured diagram family lives in a pure reader. No source is installed.
"""
import ctypes as C
import json
import math
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from pdf_child import _setup


def main():
    path,out=sys.argv[1:3]
    first,last,max_chars=map(int,sys.argv[3:6])
    reader_class,_=_setup(json.loads(sys.argv[6]))
    from importlib.metadata import version,PackageNotFoundError
    import pdf_guard
    try:have=version('pypdfium2')
    except PackageNotFoundError:have=None
    if pdf_guard.BOUNDS_ERROR or pdf_guard.judge('pypdfium2',have)!='ok':
        raise SystemExit('Optional native VFR reader needs the declared PDFium version; run installer_bibliotheques.cmd or .sh, OCR group.')
    import pypdfium2 as F
    import pypdfium2.raw as R
    from ground_pdf import plain
    metadata=reader_class(path)
    doc=F.PdfDocument(path);texts=[]
    try:
        total=len(doc)
        for number in range(first,min(last,total)):
            page=doc[number];paths=[];styles=Counter();count=0;labels=[]
            try:
                tp=page.get_textpage()
                try:
                    if tp.count_chars()>50000:raise ValueError('native text bound')
                    pieces=[];boxes=[]
                    def flush():
                        text=' '.join(''.join(pieces).split())
                        if text and boxes:
                            if len(text)>500 or len(labels)>=5000:raise ValueError('native label bound')
                            box=[min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)]
                            if not all(math.isfinite(v) and abs(v)<100000 for v in box):raise ValueError('invalid native label position')
                            labels.append({'text':text,'bbox':[round(v,5) for v in box]})
                        pieces.clear();boxes.clear()
                    for i in range(tp.count_chars()):
                        text=tp.get_text_range(i,1)
                        if '\r' in text or '\n' in text:flush();continue
                        pieces.append(text)
                        if text.strip():boxes.append(list(tp.get_charbox(i)))
                    flush()
                finally:tp.close()
                for index,obj in enumerate(page.get_objects(max_depth=16)):
                    if index>=100000:raise ValueError('native object bound')
                    if obj.type!=R.FPDF_PAGEOBJ_PATH:continue
                    fill,stroke=C.c_int(),C.c_int()
                    if not R.FPDFPath_GetDrawMode(obj,C.byref(fill),C.byref(stroke)):raise ValueError('unread path paint')
                    ink=[C.c_uint() for _ in range(4)]
                    if not R.FPDFPageObj_GetStrokeColor(obj,*[C.byref(v) for v in ink]):continue
                    ink=[v.value for v in ink];width=C.c_float()
                    if not R.FPDFPageObj_GetStrokeWidth(obj,C.byref(width)):raise ValueError('unread stroke width')
                    styles[(tuple(ink),round(width.value,4),fill.value,stroke.value)]+=1
                    fill_ink=[C.c_uint() for _ in range(4)]
                    if not R.FPDFPageObj_GetFillColor(obj,*[C.byref(v) for v in fill_ink]):raise ValueError('unread fill color')
                    fill_ink=[v.value for v in fill_ink]
                    def selected(color):
                        navy=color[2]>80 and max(color[:2])<.6*color[2]
                        violet=color[2]>max(color[:2])+20 and min(color[:2])>.6*color[2]
                        dark=max(color[:3])<=50 and max(color[:3])-min(color[:3])<=12
                        magenta=color[0]>90 and color[2]>60 and color[1]<.6*min(color[0],color[2])
                        return color[3]==255 and (navy or violet or dark or magenta)
                    if not((stroke.value and selected(ink)) or (fill.value and selected(fill_ink))):continue
                    matrices=[];current=obj
                    while current is not None:
                        matrices.append(current.get_matrix());current=current.container
                        if len(matrices)>16:raise ValueError('native form depth')
                    scale=1.
                    for m in matrices:
                        a,b,c,d,_,_=m.get()
                        sx,sy=math.hypot(a,b),math.hypot(c,d)
                        if not(sx>0 and abs(sx-sy)<=1e-5*max(sx,sy) and abs(a*c+b*d)<=1e-5*sx*sy):raise ValueError('unsupported nonuniform path transform')
                        scale*=sx
                    def xy(segment):
                        x,y=C.c_float(),C.c_float()
                        if not R.FPDFPathSegment_GetPoint(segment,C.byref(x),C.byref(y)):raise ValueError('unread path point')
                        p=(x.value,y.value)
                        for m in matrices:p=m.on_point(*p)
                        if not all(math.isfinite(v) and abs(v)<100000 for v in p):raise ValueError('invalid native position')
                        return [float(v) for v in p]
                    commands=[];curve=[]
                    for n in range(R.FPDFPath_CountSegments(obj)):
                        count+=1
                        if count>250000:raise ValueError('native vector point bound')
                        seg=R.FPDFPath_GetPathSegment(obj,n);typ=R.FPDFPathSegment_GetType(seg);p=xy(seg)
                        if typ==R.FPDF_SEGMENT_BEZIERTO:
                            curve.append(p)
                            if len(curve)==3:commands.append(['c',*curve]);curve=[]
                        elif not curve and typ in (R.FPDF_SEGMENT_MOVETO,R.FPDF_SEGMENT_LINETO):commands.append(['m' if typ==R.FPDF_SEGMENT_MOVETO else 'l',p])
                        else:raise ValueError('unsupported native path command')
                        if R.FPDFPathSegment_GetClose(seg):
                            if curve:raise ValueError('close before end of native curve')
                            commands.append(['h'])
                    if curve:raise ValueError('incomplete native curve')
                    dash_count=R.FPDFPageObj_GetDashCount(obj)
                    if not 0<=dash_count<=32:raise ValueError('native dash bound')
                    dash=(C.c_float*dash_count)()
                    if dash_count and not R.FPDFPageObj_GetDashArray(obj,dash,dash_count):raise ValueError('unread dash pattern')
                    dash_values=[float(v)*scale for v in dash]
                    if not all(math.isfinite(v) and 0<=v<100000 for v in dash_values):raise ValueError('invalid dash pattern')
                    paths.append({'object':index,'dashPt':dash_values,'stroke_rgba':ink,'fill_rgba':fill_ink,'fillRule':fill.value,'stroke':bool(stroke.value),'widthPt':float(width.value)*scale,'commands':commands})
                value={'schema':1,'page':number+1,'sizePt':list(page.get_size()),'paths':paths,'labels':labels,'viewports':plain(metadata.pages[number].get('/VP',[])),
                       'styles':[{'rgba':list(k[0]),'width':k[1],'fill':k[2],'stroke':k[3],'count':v} for k,v in styles.items()]}
                body=json.dumps(value,ensure_ascii=False,allow_nan=False)
                if len(body)>max_chars:raise ValueError('native page output bound')
                texts.append(body)
            finally:page.close()
        Path(out).write_text(json.dumps({'pages':total,'texts':texts,'fonts':0},ensure_ascii=False),encoding='utf-8')
    finally:doc.close()


if __name__=='__main__':main()
