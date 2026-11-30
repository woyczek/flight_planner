"""Bounded positioned ENR words; called only through pdf_guard's fixed child."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pdf_child import _setup

def main():
    path,out=sys.argv[1:3];first,last,max_chars=map(int,sys.argv[3:6]);_setup(json.loads(sys.argv[6]))
    import pdfplumber
    texts=[]
    with pdfplumber.open(path) as pdf:
        total=len(pdf.pages)
        for number in range(first,min(last,total)):
            p=pdf.pages[number]
            if len(p.chars)>50000:raise ValueError('positioned ENR character limit')
            words=p.extract_words(x_tolerance=1,y_tolerance=2,extra_attrs=['fontname'])
            records=[{'text':w['text'],'x0':round(w['x0'],3),'x1':round(w['x1'],3),'top':round(w['top'],3),'bottom':round(w['bottom'],3),'font':w['fontname']} for w in words]
            edges=p.edges
            if len(edges)>100000:raise ValueError('positioned ENR rule limit')
            rules=[{'x0':round(e['x0'],3),'x1':round(e['x1'],3),'top':round(e['top'],3)} for e in edges if e.get('orientation')=='h' and e['x1']-e['x0']>8]
            value={'page':number+1,'width':p.width,'height':p.height,'words':records,'rules':rules}
            encoded=json.dumps(value,separators=(',',':'),ensure_ascii=False,allow_nan=False)
            if len(encoded)>max_chars:raise ValueError('positioned ENR payload limit')
            texts.append(encoded)
            p.close()
    Path(out).write_text(json.dumps({'pages':total,'texts':texts,'fonts':0},ensure_ascii=False,allow_nan=False),encoding='utf-8')

if __name__=='__main__':main()
