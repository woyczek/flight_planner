"""Bounded ruled PDF tables for pure readers; launched by pdf_guard only.

Optional PDF libraries stay in this isolated child. No source/country dispatch,
interpretation, network access or active-data installation occurs here.
"""
import json
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from pdf_child import _setup


def preflight(page):
    edges=page.edges
    if not (20<=page.width<=4000 and 20<=page.height<=4000) or len(page.chars)>50000 or len(edges)>20000:raise ValueError('grid page complexity bound')
    horizontal=set();vertical=set()
    for edge in edges:
        axis=edge.get('orientation')
        if axis not in ('h','v'):continue
        value=edge.get('top' if axis=='h' else 'x0')
        if type(value) not in (int,float) or not -2<=value<=4002 or not math.isfinite(value):raise ValueError('grid edge position bound')
        (horizontal if axis=='h' else vertical).add(round(value))
        if len(horizontal)*len(vertical)>10000:raise ValueError('grid position product bound')


def main():
    path,out=sys.argv[1:3];first,last,max_chars=map(int,sys.argv[3:6])
    if first<0 or not first<last<=first+4:raise ValueError('grid page batch bound')
    _setup(json.loads(sys.argv[6]))
    from importlib.metadata import version,PackageNotFoundError
    import pdf_guard
    for name in ('pdfplumber','pdfminer.six','Pillow'):
        try:have=version(name)
        except PackageNotFoundError:have=None
        if pdf_guard.BOUNDS_ERROR or pdf_guard.judge(name,have)!='ok':
            raise SystemExit('Declared optional PDF vector versions required; run installer_bibliotheques.cmd or .sh.')
    import pdfplumber
    texts=[]
    with pdfplumber.open(path) as doc:
        total=len(doc.pages)
        for p in doc.pages[first:min(last,total)]:
            preflight(p)
            found=p.find_tables()
            if len(found)>64:raise ValueError('grid table bound')
            tables=[]
            for table in found:
                rows=table.extract(x_tolerance=1,y_tolerance=2)
                if len(rows)>4000 or any(len(row)>32 or any(v is not None and len(v)>4000 for v in row) for row in rows):
                    raise ValueError('grid cell bound')
                tables.append({'bbox':list(table.bbox),'rows':rows,'boxes':[list(row.cells) for row in table.rows]})
            words=p.extract_words(x_tolerance=1,y_tolerance=2)
            if len(words)>10000:raise ValueError('grid context word bound')
            context=[{'text':w['text'],'box':[w['x0'],w['top'],w['x1'],w['bottom']]} for w in words
                     if not any(t['bbox'][0]<=(w['x0']+w['x1'])/2<=t['bbox'][2] and t['bbox'][1]<=(w['top']+w['bottom'])/2<=t['bbox'][3] for t in tables)]
            value={'schema':1,'page':p.page_number,'width':p.width,'height':p.height,'tables':tables,'context':context}
            text=json.dumps(value,ensure_ascii=False,allow_nan=False)
            if len(text)>max_chars:raise ValueError('grid output bound')
            texts.append(text);p.close()
    Path(out).write_text(json.dumps({'pages':total,'texts':texts,'fonts':0},ensure_ascii=False,allow_nan=False),encoding='utf-8')


if __name__=='__main__':main()
