"""Bounded OCR words for reader evidence; fixed child under pdf_guard only."""
import json,math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pdf_child import _setup
MAX_RENDERED_PIXELS=7000000
EXIT_PAGE_TOO_LARGE=23      # Q-0193: this one refusal is told to the guard by a fixed exit code; nothing the child writes is read for it


class PageTooLarge(ValueError):
    """The rendered page would pass the pixel bound."""


def main():
    path,out=sys.argv[1:3];first,last,max_chars=map(int,sys.argv[3:6]);_setup(json.loads(sys.argv[6]))
    from importlib.metadata import version,PackageNotFoundError
    import pdf_guard
    for name in ('pypdfium2','rapidocr-onnxruntime','Pillow'):
        try:have=version(name)
        except PackageNotFoundError:have=None
        if pdf_guard.BOUNDS_ERROR or pdf_guard.judge(name,have)!='ok':
            raise SystemExit('Declared optional OCR versions required; run installer_bibliotheques.cmd or .sh, OCR group.')
    import pypdfium2 as F
    import numpy as np
    from rapidocr_onnxruntime import RapidOCR
    engine=RapidOCR(intra_op_num_threads=1,inter_op_num_threads=1,det_limit_side_len=960,det_model_path=None)
    doc=F.PdfDocument(path);texts=[]
    try:
        total=len(doc)
        if last-first>4:raise ValueError('OCR page batch bound')
        for number in range(first,min(last,total)):
            page=doc[number]
            try:
                width,height=page.get_size()
                if not all(math.isfinite(v) and 20<=v<=4000 for v in (width,height)):raise ValueError('OCR dimensions')
                scale=min(3,math.sqrt(12_000_000/(width*height)))
                if math.ceil(width*scale)*math.ceil(height*scale)>MAX_RENDERED_PIXELS:raise PageTooLarge('OCR pixel bound')
                image=page.render(scale=scale).to_pil().convert('RGB')
                if image.width*image.height>MAX_RENDERED_PIXELS:raise PageTooLarge('OCR pixel bound')
                result,_=engine(np.asarray(image));words=[]
                for box,text,score in result or []:
                    if len(words)>=5000 or not isinstance(text,str) or len(text)>400:raise ValueError('OCR word bound')
                    if len(box)!=4 or any(len(p)!=2 for p in box):raise ValueError('OCR box shape')
                    coords=[float(v) for p in box for v in p];score=float(score)
                    if any(not math.isfinite(v) or abs(v)>16000 for v in coords) or not math.isfinite(score) or not 0<=score<=1:raise ValueError('OCR values')
                    words.append({'text':text,'x0':min(p[0] for p in box)/scale,'x1':max(p[0] for p in box)/scale,
                                  'top':min(p[1] for p in box)/scale,'bottom':max(p[1] for p in box)/scale,'confidence':score})
                # Independent recognition of a padded detection box. Keep both
                # readings: a parser must reject conflicting numeric readings.
                crops=[];pixels=0
                for word in words:
                    box=(max(0,int(word['x0']*scale)-3),max(0,int(word['top']*scale)-3),
                         min(image.width,int(word['x1']*scale)+3),min(image.height,int(word['bottom']*scale)+3))
                    if box[2]<=box[0] or box[3]<=box[1]:raise ValueError('OCR empty crop')
                    pixels+=(box[2]-box[0])*(box[3]-box[1])
                    if pixels>20_000_000:raise ValueError('OCR crop pixel bound')
                    crops.append(np.asarray(image.crop(box)))
                reread,_=engine.text_recognizer(crops) if crops else ([],0)
                if len(reread)!=len(words):raise ValueError('OCR independent count mismatch')
                for word,(text,confidence) in zip(words,reread):
                    confidence=float(confidence)
                    if not isinstance(text,str) or len(text)>400 or not math.isfinite(confidence) or not 0<=confidence<=1:raise ValueError('OCR independent output bound')
                    word['alternatives']=[{'text':text,'confidence':confidence}]
                payload={'schema':1,'page':number+1,'sizePt':[width,height],'engine':'rapidocr','dpi':scale*72,'words':words,'status':'ocr-unverified'}
                body=json.dumps(payload,ensure_ascii=False,allow_nan=False)
                if len(body)>max_chars:raise ValueError('OCR output bound')
                texts.append(body)
            finally:page.close()
        Path(out).write_text(json.dumps({'pages':total,'texts':texts,'fonts':0},ensure_ascii=False,allow_nan=False),encoding='utf-8')
    finally:doc.close()


if __name__=='__main__':
    try:main()
    except PageTooLarge:raise SystemExit(EXIT_PAGE_TOO_LARGE) from None
