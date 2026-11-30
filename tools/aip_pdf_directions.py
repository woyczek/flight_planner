"""ENR positioned columns and explicit ruled cells, shared across PDF layouts.

Only the source's route-point names and printed direction cells are used. No
permission follows from a bearing, a reciprocal course or a neighbouring route.
"""
import hashlib,json,math,re,time
from pathlib import Path
import safe_json
from aip_capture import staged_pdf
from aip_directions import columns,apply
from proc_replay import write


def _sound(pages,limit=2000):
    """The positioned pages, whatever their origin (the child, a checkpoint or the cache of a previous reading, all files that nobody has to trust): a list of at most `limit` pages, each with an integer number, finite numbers, texts of bounded length; anything else is refused (ValueError), never read."""
    num=lambda v:type(v) in (int,float) and math.isfinite(v)
    if type(pages) is not list or len(pages)>limit:raise ValueError('positioned ENR pages differ')
    for page in pages:
        if type(page) is not dict or type(page.get('page')) is not int or not num(page.get('height')) or type(page.get('words')) is not list or type(page.get('rules')) is not list:
            raise ValueError('positioned ENR page differs')
        if len(page['words'])>50000 or len(page['rules'])>100000:raise ValueError('positioned ENR page too large')
        for w in page['words']:
            if type(w) is not dict or type(w.get('text')) is not str or len(w['text'])>200 or type(w.get('font')) is not str or len(w['font'])>200 or not all(num(w.get(k)) for k in ('x0','x1','top','bottom')):
                raise ValueError('positioned ENR word differs')
        for r in page['rules']:
            if type(r) is not dict or not all(num(r.get(k)) for k in ('x0','x1','top')):raise ValueError('positioned ENR rule differs')
    return pages


def _load(path,limit):
    """The JSON object of a cache or a checkpoint, or None on ANY failure (absent, over `limit` bytes, unreadable, deeply nested, not an object): such a file is ignored and the reading is redone, never a failure of the deposit."""
    value,why=safe_json.read(path,limit)      # the ONE bounded reader of the repository (K469: no guard of its own)
    return value if not why and type(value) is dict else None


def _prune(folder,keep=8):
    """The `keep` newest entries of a folder of caches stay; the older ones (a file, or a folder of checkpoints) are removed: the cache does not grow for ever."""
    import shutil
    try:
        entries=sorted(folder.iterdir(),key=lambda p:p.stat().st_mtime,reverse=True)
        for old in entries[keep:]:
            shutil.rmtree(old,ignore_errors=True) if old.is_dir() else old.unlink(missing_ok=True)
    except OSError:pass


def _signature():
    return hashlib.sha256((Path(__file__).with_name('pdf_words_child.py')).read_bytes()).hexdigest()[:16]


def forget(digest,data):
    """Removes the cache of the native evidence of ONE document (its hash) and the checkpoints of its reading: the files of this hash only."""
    import shutil
    if not re.fullmatch(r'[0-9a-f]{64}',str(digest)):return
    cache=Path(data).resolve()/'local/directions/native'/_signature()/(digest+'.json')
    shutil.rmtree(cache.with_suffix(''),ignore_errors=True);cache.unlink(missing_ok=True)


def capture(body,data,max_pages=2000,progress=None,keep=8):
    import pdf_guard
    if type(max_pages) is not int or not 1<=max_pages<=2000:raise ValueError('positioned ENR page bound differs')
    signature=_signature()
    digest=hashlib.sha256(body).hexdigest();cache=Path(data).resolve()/'local/directions/native'/signature/(digest+'.json')
    value=_load(cache,128*1024*1024)
    if value and value.get('sha256')==digest:
        try:return _sound(value.get('pages'),max_pages)
        except ValueError:pass      # a cache that is not sound is ignored: the reading is redone
    pdf_guard.require('vectors')
    pages=[];total=None;deadline=time.monotonic()+300
    child=str(Path(__file__).with_name('pdf_words_child.py'))
    with staged_pdf(body,data) as (root,path):
        while total is None or len(pages)<total:
            first=len(pages);packet=cache.with_suffix('')/(str(first).zfill(5)+'.json')
            count=min(8,(total or max_pages)-first)
            part=_load(packet,4*1024*1024)
            if part is not None:
                try:
                    if part.get('sha256')!=digest or part.get('first')!=first or type(part.get('total')) is not int:raise ValueError('checkpoint differs')
                    _sound(part.get('pages'),8)
                except ValueError:part=None      # a checkpoint that is not sound is ignored: its pages are read again
            if part is None:
                remaining=deadline-time.monotonic()
                if remaining<1:raise ValueError('positioned ENR batch time exceeded; completed pages retained for replay')
                result=pdf_guard.read_text(str(root),str(path),first=first,count=count,timeout=min(40,remaining),child=child)
                part={'sha256':digest,'first':first,'total':result['pages'],'pages':_sound([json.loads(t) for t in result['texts']],8)}
                write(packet,part)
            if type(part.get('total')) is not int or not 1<=part['total']<=max_pages or total is not None and total!=part['total']:
                raise ValueError('positioned ENR page count differs')
            total=part['total']
            if len(part['pages'])!=min(count,total-first):raise ValueError('incomplete positioned ENR checkpoint')
            pages.extend(_sound(part['pages'],8))
            if progress:progress(len(pages),total)
    write(cache,{'sha256':digest,'pages':pages})
    import shutil
    shutil.rmtree(cache.with_suffix(''),ignore_errors=True)      # the checkpoints are of no use once the cache is written
    _prune(cache.parent,keep)
    return pages


def _anchor(words,ident,layout,expected=None):
    found=[]
    for w in words:
        if w['text'].strip('()\'"')!=ident or not layout['point_x'][0]<=w['x0']<=layout['point_x'][1]:continue
        before=layout.get('coordinate_before',16) if w['text'].startswith('(') else 2
        near=' '.join(q['text'] for q in words if q['x0']>=layout['point_x'][0]-1 and w['top']-before<=q['top']<=w['bottom']+layout.get('coordinate_window',20))
        if re.search(r'\d(?:[\d.\s°\'"′″])*[NS]\b',near) and re.search(r'\d(?:[\d.\s°\'"′″])*[EW]\b',near):
            found.append((w,near))
    if len(found)>1 and expected is not None:
        matched=[]
        for w,near in found:
            from eaip_annexe15 import dms
            coords=re.findall(r"(\d{2,3})[°º](\d{2})['’](\d{2}(?:\.\d+)?)(?:''|[\"”])([NSEW])",near)
            decoded=[(c[3],dms(''.join(c))) for c in coords]
            if all(any(h in hemis and value is not None and abs(value-expected[key])<.000002 for h,value in decoded)
                   for key,hemis in (('lat','NS'),('lon','EW'))):matched.append((w,near))
        found=matched
    return found[0][0] if len(found)==1 else None


def _cell(page,left,right,y,top,bottom):
    middle=(left+right)/2
    rules=[r['top'] for r in page.get('rules',[]) if r['x0']-.5<=middle<=r['x1']+.5]
    above=[v for v in rules if v<=y+.2];below=[v for v in rules if v>y+.2]
    # A merged direction cell has explicit top AND bottom rules. Otherwise only
    # the named point-to-point interval can supply evidence.
    if above and below:
        low,high=max(above),min(below)
        if high-low>3:top,bottom=low,high
    return [w for w in page['words'] if left<=((w['x0']+w['x1'])/2)<=right and top<=((w['top']+w['bottom'])/2)<=bottom]


def _page_offset(page,layout):
    header=layout.get('header_anchor');offset=0;words=[]
    if header:
        words=[w for w in page['words'] if w['text']==header['text'] and header['y'][0]<=w['top']<=header['y'][1]]
        if header.get('pick')=='leftmost' and words:words=[min(words,key=lambda w:w['x0'])]
        if len(words)!=1:return None
        offset=(words[0]['x0']+words[0]['x1'])/2-header['reference']
        if abs(offset)>80:return None
    return offset,words


def enrich(segments,pages,layout):
    by_page={p['page']:p for p in pages};updated=0
    route_names={s['route'] for s in segments}
    previous=None;inherited={}
    for segment in segments:
        if not previous or previous['route']!=segment['route'] or previous['b']!=segment['a'] or segment['page']-previous['page'] not in (0,1):inherited={}
        previous=segment
        page=by_page.get(segment.get('page'))
        if not page:
            inherited={};continue
        position=_page_offset(page,layout)
        if position is None:
            inherited={};continue
        offset,header_words=position
        shifted=dict(layout,point_x=[x+offset for x in layout['point_x']])
        route_x=[x+offset for x in layout.get('route_x',layout['point_x'])]
        heads=[w for w in page['words'] if w['text'] in route_names and route_x[0]<=w['x0']<=route_x[1]]
        own=[w for w in heads if w['text']==segment['route']]
        words=page['words']
        if len(own)==1:
            top=own[0]['top'];bottom=min((w['top'] for w in heads if w['top']>top+1),default=page['height'])
            words=[w for w in words if top<=w['top']<bottom]
        a=_anchor(words,segment['a']['id'],shifted,segment['a']);b=_anchor(words,segment['b']['id'],shifted,segment['b'])
        continuation=False;next_page=None;next_anchor=None
        if a and not b and layout.get('cross_page') and segment.get('_endPage')==page['page']+1:
            next_page=by_page.get(segment['_endPage']);next_offset=_page_offset(next_page,layout) if next_page else None
            if next_offset is not None:
                next_layout=dict(layout,point_x=[x+next_offset[0] for x in layout['point_x']])
                next_anchor=_anchor(next_page['words'],segment['b']['id'],next_layout,segment['b'])
                if next_anchor:
                    b={'top':page['height']-layout.get('footer_height',30)};continuation=True
        if not a or not b or a['top']>=b['top']:
            inherited={};continue
        y=a['bottom']+layout.get('leg_inset',25) if continuation else (a['bottom']+b['top'])/2
        values=[];evidence=[];minimums={};unsupported=[]
        for label,bounds in layout['columns'].items():
            bounds=[x+offset for x in bounds]
            cell_page=page;cell_bounds=bounds
            words=_cell(page,*bounds,y,a['bottom'],b['top'])
            if layout['mode']=='minimum-by-direction':
                arrow_words=[w for w in page['words'] if w['text'] in ('↑','↓') and bounds[0]<=(w['x0']+w['x1'])/2<=bounds[1] and a['bottom']<w['top']<b['top']]
                if not arrow_words and continuation:
                    cell_page=next_page;cell_bounds=[x+next_offset[0] for x in layout['columns'][label]]
                    arrow_words=[w for w in next_page['words'] if w['text'] in ('↑','↓') and cell_bounds[0]<=(w['x0']+w['x1'])/2<=cell_bounds[1] and layout['body_top']<w['top']<next_anchor['top']]
                if len(arrow_words)==1:
                    arrow=arrow_words[0]
                    words=_cell(cell_page,*cell_bounds,(arrow['top']+arrow['bottom'])/2,arrow['top']-5,arrow['bottom']+5)
                elif arrow_words:unsupported.extend(arrow_words)
            words=sorted(words,key=lambda w:(round(w['top']/2),w['x0']))
            tokens=[]
            if layout['mode']=='arrows-by-series':
                for w in words:
                    text=w['text']
                    for glyph in layout.get('glyphs',[]):
                        if text==glyph['text'] and glyph['font'] in w['font']:text=glyph['arrow']
                    if text in ('\uf0ad','\uf0af') and not any(font in w['font'] for font in layout.get('native_arrow_fonts',['Symbol'])):
                        unsupported.append(w);continue
                    if text in ('↑','↓','\uf0ad','\uf0af'):tokens.append(text)
                    elif any(0xe000<=ord(c)<=0xf8ff for c in text):unsupported.append(w)
            elif layout['mode']=='series-by-direction':
                # Some source fonts split O d d into three positioned words.
                joined=''.join(w['text'] for w in words if w['bottom']-w['top']>=layout.get('series_min_height',5))
                tokens=re.findall(r'Odd|Even',joined,re.I)
            elif layout['mode']=='minimum-by-direction':
                arrows=[w for w in words if w['text'] in ('↑','↓')]
                numbers=[w for w in words if re.fullmatch(r'(?:FL)?\d{1,5}',w['text'])]
                if numbers:
                    values_ft={int(w['text'].removeprefix('FL'))*(100 if w['text'].startswith('FL') or int(w['text'])<1000 else 1) for w in numbers}
                    if len(values_ft)==1 and 0<next(iter(values_ft))<=66000:
                        inherited[label]={'minimum':next(iter(values_ft)),'page':page['page'],'words':numbers}
                    else:inherited.pop(label,None)
                elif any(w['text'] not in ('↑','↓') for w in words):inherited.pop(label,None)
                if arrows and any(w['text']!=('↓' if label=='F' else '↑') for w in arrows):unsupported.extend(arrows)
                if arrows and (numbers or layout.get('inherit_minimum')) and label in inherited:
                    minimum=inherited[label]['minimum'];minimums[label]=minimum
                    # This layout prints the minimum of its directional
                    # cruising series, instead of the words ODD/EVEN.
                    if minimum%1000==0:tokens=['Odd' if minimum%2000 else 'Even']
                    else:unsupported.extend(words or arrows)
                if arrows and not tokens:unsupported.extend(arrows)
            values.append(' '.join(tokens))
            evidence.append({'column':label,'page':cell_page['page'],'boundsPdf':cell_bounds,'words':words})
        mode='series-by-direction' if layout['mode']=='minimum-by-direction' else layout['mode']
        facts=columns(values,{'mode':mode,'columns':{k:i for i,k in enumerate(layout['columns'])}})
        if unsupported:
            segment['directionUnread']=['unsupported-published-arrow-glyph'];segment.pop('dir',None);segment.pop('levelDirections',None)
            inherited={}
            continue
        if facts.get('dir'):
            facts['directionEvidence']={'method':'published-ruled-PDF-columns','page':page['page'],
                'reference':'printed-route-point-order','columns':evidence,'header':header_words}
            if continuation:facts['directionEvidence']['endPage']=segment['_endPage']
            if minimums:facts['directionFloors']=minimums
            if layout.get('inherit_minimum') and minimums:
                facts['directionEvidence']['minimumOrigins']={k:inherited[k] for k in minimums}
            apply(segment,facts);updated+=1
    return updated
