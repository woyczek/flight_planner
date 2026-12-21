"""Pure, bounded procedure-plan reference signs, shared by IAC/SID/STAR.
READS: one supplied original PDF page, resources, byte sha256 and physical page.
WRITES: none; source facts for data/local/charts/local-sources.json assembly.
No AeroDB, prior output, network, clock or implicit position/datum.
"""
import json,math,re,sys
from pathlib import Path
VERSION=1
MAX_ROWS=64
MAX_OUTPUT=64000
REASONS=('page-image','source-bound','source-unread')
REF=re.compile(r'[CL][0-9]{1,6}:[0-9]{1,4}')

def check(v,*,sha256=None,page=None):
    if not isinstance(v,dict) or set(v)!={'schema','reader','sha256','page','cycle','verdict','reason','rows'} or type(v['schema'])is not int or v['schema']!=1 or not isinstance(v['reader'],dict) or type(v['reader'].get('version'))is not int or v['reader']!={'name':'chart_reference_facts','version':VERSION}:raise ValueError('chart reference shape')
    if not isinstance(v['sha256'],str) or not re.fullmatch('[a-f0-9]{64}',v['sha256']) or type(v['page'])is not int or not 1<=v['page']<=2000 or sha256 is not None and v['sha256']!=sha256 or page is not None and v['page']!=page:raise ValueError('chart reference identity')
    if v['verdict'] not in ('read','unread') or (v['reason'] is not None if v['verdict']=='read' else v['reason'] not in REASONS) or not isinstance(v['rows'],list) or len(v['rows'])>MAX_ROWS or v['verdict']=='unread' and v['rows']:raise ValueError('chart reference verdict')
    if v['cycle'] is not None:
        from datetime import date
        if not isinstance(v['cycle'],str) or not re.fullmatch('[0-9]{4}-[0-9]{2}-[0-9]{2}',v['cycle']) or date.fromisoformat(v['cycle']).isoformat()!=v['cycle']:raise ValueError('chart reference cycle')
    seen=set()
    def xy(p):return isinstance(p,list) and len(p)==2 and all(type(n) in (int,float) and -4000<=n<=4000 and math.isfinite(n) for n in p)
    for r in v['rows']:
        if not isinstance(r,dict) or set(r)!={'fragment','target','labelBoxPdf','startPdf','endPdf','axisPdf','symbolPointsPdf','drawable','requiresReview'} or not isinstance(r['fragment'],str) or not REF.fullmatch(r['fragment']) or r['fragment'] in seen or r['drawable'] is not False or r['requiresReview'] is not True:raise ValueError('chart reference row')
        seen.add(r['fragment'])
        if r['target'] is not None and (not isinstance(r['target'],str) or not re.fullmatch('[A-Z][A-Z0-9]{0,5}',r['target'])):raise ValueError('chart reference target')
        box=r['labelBoxPdf']
        if (box is None)!=(r['target']is None) or box is not None and (not isinstance(box,list) or len(box)!=4 or not xy(box[:2]) or not xy(box[2:]) or box[0]>=box[2] or box[1]>=box[3]):raise ValueError('chart reference label')
        if any(not xy(r[k]) for k in ('startPdf','endPdf','axisPdf')) or not .99<=math.hypot(*r['axisPdf'])<=1.01 or r['startPdf']==r['endPdf'] or not isinstance(r['symbolPointsPdf'],list) or len(r['symbolPointsPdf'])!=10 or not all(xy(p) for p in r['symbolPointsPdf']):raise ValueError('chart reference positions')
    if len(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('chart reference output bound')
    return v

def unread(sha256,page,reason):
    return check({'schema':1,'reader':{'name':'chart_reference_facts','version':VERSION},'sha256':sha256,'page':page,'cycle':None,'verdict':'unread','reason':reason,'rows':[]})

def read(page,resources,*,sha256,number):
    out=unread(sha256,number,'source-unread')
    if page.images:return unread(sha256,number,'page-image')
    # Standard-library helpers are loaded only in the bounded PDF child.
    folder=str(Path(__file__).resolve().parent/'report-vfr')
    if folder not in sys.path:sys.path.insert(0,folder)
    from vac_trace_capture import read as capture
    from vac_cartographic_symbols import classify
    from vac_track_words import read as words_read
    from vac_track_geometry import Budget
    try:
        objects=page.curves;lines=page.lines
        if len(objects)+len(lines)>6000:raise ValueError('chart native object bound')
        keys=('path','linewidth','stroke','fill','stroking_color','non_stroking_color','dash')
        native=[dict({k:o.get(k) for k in keys},ref=prefix+str(i)) for prefix,items in (('C',objects),('L',lines)) for i,o in enumerate(items)]
        report=capture(native,[],'',sha256=sha256,page=number,size=[page.width,page.height],kind='procedure-plan',ink='black',styles='published')
        fragments=[{'id':f['id'],'ink':'black','closed':f['closed'],'points':f['pdfXY'],'strokeWidthPt':f['strokeWidthPt'],'strokePattern':f['strokePattern']} for f in report['fragments']]
        arrows={('black',r['objectRef']):r for r in report['arrows']}
        words=words_read(page,resources,sha256=sha256,number=number)['words']
        source_text=' '.join(w['text'] for w in words)
        cycles=set(re.findall(r'\bAIRAC\s+(?:EFFECTIVE\s+)?([0-9]{4}-[0-9]{2}-[0-9]{2})\b',source_text,re.I))
        if len(cycles)==1:out['cycle']=next(iter(cycles))
        facts=classify(fragments,arrows,words,native,sha256=sha256,page=number,kind='procedure-plan',budget=Budget(1000000))
        rows=[]
        for r in facts['references']:
            target=r.get('target');stem=r['stem']
            rows.append({'fragment':r['source']['fragment'],'target':target['id'] if target else None,'labelBoxPdf':target['label']['box'] if target else None,'startPdf':stem['startPdf'],'endPdf':stem['endPdf'],'axisPdf':stem['axisPdf'],'symbolPointsPdf':r['source']['symbolPointsPdf'],'drawable':False,'requiresReview':True})
        out.update(verdict='read',reason=None,rows=rows)
        return check(out)
    except ValueError as error:
        return unread(sha256,number,'source-bound' if 'bound' in str(error) or 'budget' in str(error) else 'source-unread')
