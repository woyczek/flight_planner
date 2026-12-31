"""Pure automatic VAC source reader; no per-AD vector IDs.
READS: explicitly supplied published VAC/VACH PDF files and interpretation parameters.
WRITES: none; returns JSON facts only.
PRODUCT FAMILY (assembler only): data/sia/vac/<ICAO>.json
No product, previous reading, base threshold, network or host-clock input.
THE SUITE'S OWN READER (the user, 14 Dec 2026: « tu reprends l'outil vac_auto.py et tu te l'approprie, mais interne à la suite »): maintained here, no longer the author's tool called unchanged.
"""
from __future__ import annotations
import bisect,copy,hashlib,itertools,json,math,re,unicodedata
from datetime import date
from pathlib import Path
from vac_source_contract import canonical,reader_parameters,source_digest,source_metadata,source_cycle,reader_stamp
from vac_trace_geometry import TRACK_WIDTH_MIN,TRACK_WIDTH_MAX,has_no_fill_area,read as read_trace_geometry,TRACE_SCHEMA,MAX_SOURCE_OUTPUT_CHARS,MAX_OUTPUT_CHARS as TRACE_PAGE_OUTPUT_CHARS
from vac_parser import normalise,make_vertex,sample_path,sync_routes
from vac_embedded_panels import embedded_drawings,crosses_blank


def rgb(color):
    if color is None:return None
    if isinstance(color,(int,float)):return (color,)*3
    # Named PDF colour spaces can contain names or nested tint operands. Their
    # channels are not RGB values; leave those inks unresolved instead of guessing.
    if not isinstance(color,(tuple,list))or len(color)not in(1,3,4)or not all(isinstance(v,(int,float))and math.isfinite(v)for v in color):return None
    if len(color)==1:return (color[0],)*3
    if len(color)==4:
        c,m,y,k=color;return((1-c)*(1-k),(1-m)*(1-k),(1-y)*(1-k))
    return tuple(color[:3]) if len(color)>=3 else None

def ink_kind(color):
    c=rgb(color)
    if c is None:return None
    r,g,b=c
    if max(c)<.08:return 'black'
    if r<.2 and g>.5 and b<.35:return 'green'
    if .15<r<.8 and g<.25 and b>.5:return 'purple'
    return None

def blue(color):
    c=rgb(color)
    return c is not None and c[0]<.3 and .2<c[1]<.8 and c[2]>.6

def text_records(pdf_page,height):
    records=[]
    def visitor(text,cm,tm,font,size):
        value=normalise(text).strip().replace('\x92',"'")
        if not value:return
        x=tm[4]*cm[0]+tm[5]*cm[2]+cm[4]
        y=height-(tm[4]*cm[1]+tm[5]*cm[3]+cm[5])
        upright=abs(tm[1]*cm[0]+tm[3]*cm[1])<.1 and abs(tm[0]*cm[2]+tm[2]*cm[3])<.1
        records.append({'text':value,'x':x,'y':y,'upright':upright,'size':abs(tm[0]*size)or size})
    text=normalise(pdf_page.extract_text(visitor_text=visitor)or'')
    unique={}
    for r in records:unique.setdefault((r['text'],round(r['x'],1),round(r['y'],1)),r)
    return text,list(unique.values())

def glyph_maps(resources,result=None,seen=None):
    result={}if result is None else result;seen=set()if seen is None else seen
    resources=resources.get_object()
    if id(resources)in seen:return result
    seen.add(id(resources))
    for font in resources.get('/Font',{}).values():
        font=font.get_object();name=str(font.get('/BaseFont','')).lstrip('/');encoding=font.get('/Encoding');mapping={}
        if encoding and isinstance(encoding.get_object(),dict):
            index=0
            for glyph in encoding.get_object().get('/Differences',[]):
                if isinstance(glyph,int):index=glyph;continue
                m=re.fullmatch(r'/MT(\d+)',str(glyph))
                if m and int(m[1])<=0x10ffff:mapping[index]=chr(int(m[1]))
                index+=1
        if mapping:result[name]=mapping
    for obj in resources.get('/XObject',{}).values():
        obj=obj.get_object()
        if obj.get('/Resources'):glyph_maps(obj['/Resources'],result,seen)
    return result

def coordinate_records(page,pdf_page):
    """Recover only graphic coordinate labels from legacy /MT glyph encodings."""
    original_words=page.dedupe_chars(tolerance=.25).extract_words(extra_attrs=['non_stroking_color'],x_tolerance=2,y_tolerance=2)
    maps=glyph_maps(pdf_page['/Resources'])
    for char in page.chars:
        text=char['text'];match=re.fullmatch(r'\(cid:(\d+)\)',text)
        value=int(match[1])if match else ord(text)if len(text)==1 else None
        if value in maps.get(char['fontname'],{}):char['text']=maps[char['fontname']][value]
    words=original_words+page.dedupe_chars(tolerance=.25).extract_words(extra_attrs=['non_stroking_color'],x_tolerance=2,y_tolerance=2)
    for w in words:w['text']=w['text'].replace('\x92',"'")
    words=[w for w in words if blue(w['non_stroking_color'])and w['bottom']-w['top']<13]
    records=[{'text':w['text'],'x':w['x0'],'y':w['bottom'],'upright':True,'size':w['bottom']-w['top']}for w in words]
    for w in words:
        if not re.fullmatch(r'\d{3}[°º]',w['text']):continue
        next_words=[q for q in words if MIN.fullmatch(q['text'])and abs(q['top']-w['top'])<1 and -.2<q['x0']-w['x1']<7]
        if next_words:
            q=min(next_words,key=lambda q:q['x0'])
            records.append({'text':w['text']+' '+q['text'],'x':w['x0'],'y':w['bottom'],'upright':True,'size':w['bottom']-w['top']})
    return records

def arp_position(text):
    """One actual printed adjacent LAT/LONG pair, including spaced labels."""
    from vac_reference_pair import read as read_reference
    return read_reference(text)


def ticks(page):
    vertical=[];horizontal=[]
    for obj in [*page.lines,*page.curves]:
        if not obj.get('stroke')or not blue(obj.get('stroking_color')):continue
        if obj['width']<.4 and 8<=obj['height']<=14:vertical.append({'axis':obj['x0'],'lo':obj['top'],'hi':obj['bottom']})
        if obj['height']<.4 and 8<=obj['width']<=14:horizontal.append({'axis':obj['top'],'lo':obj['x0'],'hi':obj['x1']})
    def unique(rows):return list({(round(r['axis'],1),round(r['lo'],1)):r for r in rows}.values())
    return unique(vertical),unique(horizontal)

DEG=re.compile(r'^(\d{2,3})\s*[°º]\s*$')
MIN=re.compile(r"^(\d{2}(?:[.,]\d+)?)\s*['’′´?]\s*$")
FULL=re.compile(r"^(\d{2,3})\s*[°º]\s*(\d{2}(?:[.,]\d+)?)\s*['’′´?]\s*$")

def graticule_controls(records,vertical,horizontal,arp):
    lon=[];lat=[]
    for r in records:
        if not r['upright']:continue
        text=re.sub(r'\s+',' ',r['text']);m=FULL.fullmatch(text)
        if m:
            degree=int(m[1]);minute=float(m[2].replace(',','.'))
            if minute>=60:continue
            if len(m[1])==3:
                candidates=[t for t in vertical if 5<t['axis']-r['x']<26 and t['lo']-14<r['y']<t['hi']+6]
                if candidates:
                    t=min(candidates,key=lambda t:abs(t['axis']-r['x']-13.5))
                    absolute=degree+minute/60
                    signs=[-1,1]if absolute and abs(arp[0])<.2 else [-1 if arp[0]<0 else 1]
                    lon.append({'pixel':t['axis'],'values':[absolute*s for s in signs],'sourceText':text})
            else:
                candidates=[t for t in horizontal if t['lo']-3<r['x']<t['hi']+3 and abs(t['axis']-r['y'])<12]
                if candidates:
                    t=min(candidates,key=lambda t:abs(t['axis']-r['y']))
                    lat.append({'pixel':t['axis'],'values':[(degree+minute/60)*(-1 if arp[1]<0 else 1)],'sourceText':text})
        m=DEG.fullmatch(text)
        if not m or len(m[1])!=2:continue
        minute_rows=[]
        for q in records:
            minute=MIN.fullmatch(q['text'].strip())
            if q['upright']and minute and abs(q['x']-r['x'])<3 and 3<q['y']-r['y']<17:minute_rows.append((q,minute))
        if not minute_rows:continue
        q,minute=min(minute_rows,key=lambda row:row[0]['y']-r['y'])
        number=float(minute[1].replace(',','.'))
        if number>=60:continue
        candidates=[t for t in horizontal if t['lo']-3<r['x']<t['hi']+3 and r['y']-10<t['axis']<q['y']+3]
        if candidates:
            t=min(candidates,key=lambda t:abs(t['axis']-r['y']-1.5))
            lat.append({'pixel':t['axis'],'values':[(int(m[1])+number/60)*(-1 if arp[1]<0 else 1)],'sourceText':text+' '+q['text']})
    def dedupe(rows):return list({(round(r['pixel'],1),tuple(r['values'])):r for r in rows}.values())
    return dedupe(lon),dedupe(lat)

def fit_axis(controls,increasing):
    if len(controls)<2:return None
    choices=[r['values']for r in controls]
    if math.prod(map(len,choices))>256:return None
    best=None
    for values in itertools.product(*choices):
        xs=[r['pixel']for r in controls];xbar=sum(xs)/len(xs);ybar=sum(values)/len(values)
        den=sum((x-xbar)**2 for x in xs)
        if den<100:continue
        slope=sum((x-xbar)*(y-ybar)for x,y in zip(xs,values))/den
        if (slope>0)!=increasing or abs(slope)<1e-9:continue
        intercept=ybar-slope*xbar;residual=max(abs((v-intercept)/slope-x)for x,v in zip(xs,values))
        if residual>2:continue
        if best is None or residual<best['residualPdfPt']:
            left=min(range(len(xs)),key=xs.__getitem__);right=max(range(len(xs)),key=xs.__getitem__)
            best={'axis':[xs[left],intercept+slope*xs[left],xs[right],intercept+slope*xs[right]],'residualPdfPt':residual,'controls':controls}
    return best

FRAME_TOL=3

def rectangle(obj):
    """[x0, top, x1, bottom] of a drawn object that is an axis-aligned rectangle (a `rect`, or a closed curve on two x and two y), else None."""
    pts=obj.get('pts')
    if pts and not(4<=len(pts)<=6 and len({round(p[0])for p in pts})==2 and len({round(p[1])for p in pts})==2):return None
    return[obj['x0'],obj['top'],obj['x1'],obj['bottom']]

def map_frame(page,vertical,horizontal,lon,lat):
    """The DRAWN frame of a map that is graduated on two edges only (its graduations then span a few points in one direction, which says nothing of the size of the map): a rectangle of 80 pt a side at
    least that CARRIES the graduations read, every longitude tick on its top or bottom edge, every latitude tick on its left or right edge; the smallest one (a frame drawn as a ring gives two).
    None when the page draws no such rectangle: the page stays without calage."""
    used=lambda ticks_,controls:[t for t in ticks_ if any(abs(t['axis']-c['pixel'])<.5 for c in controls)]
    xs=used(vertical,lon);ys=used(horizontal,lat)
    if not(xs and ys):return None
    on=lambda t,edges:any(min(abs(t['lo']-e),abs(t['hi']-e))<=FRAME_TOL for e in edges)
    found=[]
    for obj in [*page.rects,*page.curves]:
        if obj.get('width',0)<80 or obj.get('height',0)<80:continue
        box=rectangle(obj)
        if box is None:continue
        x0,top,x1,bottom=box
        if all(x0<=t['axis']<=x1 and on(t,(top,bottom))for t in xs)and all(top<=t['axis']<=bottom and on(t,(x0,x1))for t in ys):found.append(box)
    return min(found,key=lambda b:(b[2]-b[0])*(b[3]-b[1]))if found else None

# The second drawing under the calibrated map (an aerodrome plan at another scale): what the Map must not lay on the country. The page stays whole and keeps its name; only that drawing is blanked.
TABLE_COLUMNS=4;FOOTER_PT=25;BAND_PT=60
# a blanked rectangle stops this far from the middle of the rule that bounds it: the rule stays, and nothing of the covered drawing shows between the two
EDGE_PT=.3;RULE_REACH_PT=2.5

def drawn_boxes(page):
    return[box for obj in [*page.rects,*page.curves]if obj.get('width',0)>=80 and obj.get('height',0)>=80 for box in[rectangle(obj)]if box is not None]

def long_edges(page,width):
    """(y, x0, x1) of every horizontal edge (a rule, a side of a box) at least 85 % as wide as `width`."""
    return[(y,obj['x0'],obj['x1'])for obj in [*page.lines,*page.rects,*page.curves]if obj.get('width',0)>=.85*width and(obj.get('height',0)<1.5 or rectangle(obj)is not None)for y in(obj['top'],obj['bottom'])]

def map_edge(page,bounds):
    """The frame of the calibrated map as far as its bottom matters: [x0, top, x1, bottom] where bottom is a DRAWN rule or side that coincides with the foot of the graduations; None when the page
    draws none there (the map may go lower than its last graduation: never guessed)."""
    at=[e for e in long_edges(page,bounds[2]-bounds[0])if abs(e[0]-bounds[3])<=FRAME_TOL]
    if not at:return None
    y,x0,x1=min(at,key=lambda e:(abs(e[0]-bounds[3]),e[2]-e[1]))
    return[x0,bounds[1],x1,y]

def table_top(page,frame,edges):
    """The top of the runway table under the map: the first long edge from which TABLE_COLUMNS column separators start. It is read from its shape, the text of these pages being unreadable."""
    starts=sorted((o['top'],o['x0'])for o in [*page.lines,*page.rects,*page.curves]if o.get('width',0)<1.5 and o.get('height',0)>=12 and frame[0]+2<o['x0']<frame[2]-2 and o['top']>frame[3]-3)
    # one sliding window over the sorted tops and a bisection of the edges: a page of tens of thousands of strokes stays linear, never quadratic (the child has a time limit)
    rules=sorted(edges);columns={};low=high=0
    for top,_x in starts:
        while high<len(starts)and starts[high][0]<=top+2:
            x=round(starts[high][1]);columns[x]=columns.get(x,0)+1;high+=1
        while starts[low][0]<top-2:
            x=round(starts[low][1]);columns[x]-=1
            if not columns[x]:del columns[x]
            low+=1
        if len(columns)>=TABLE_COLUMNS:
            at=bisect.bisect_left(rules,top-2.5)
            if at<len(rules)and rules[at]<=top+2.5:return top
    return None

def clear_of(rect,frame,limit):
    """THE TWO GUARDS of a blanked rectangle: it never bites the frame of the calibrated map (it starts under it) and never the cartouche (it ends above `limit`: the runway table, or the box drawn
    for the drawing itself; the header is above the map, the footer is kept by FOOTER_PT)."""
    return rect[1]>=frame[3]and rect[3]<=limit and rect[3]-rect[1]>=BAND_PT and rect[2]-rect[0]>=BAND_PT

# IS IT A MAP (14 Dec 2026, the user: « si ce n'est pas une carte en bas, on veut le voir »). What lies under the calibrated map is blanked only when it says its orientation or its scale, as a map does: a
# north arrow (an « N » alone) or a graphic scale (« 0 » and « 500 m » on one line). A part that writes the dimensions of a surface (« FATO : 15 x 15 m ») says more than the map: it stays. No text read, no
# mark found: nothing is blanked, the page stays whole.
SURFACE_SAID=re.compile(r'[:=]\s*\d+(?:[.,]\d+)?\s*[xX×]\s*\d+(?:[.,]\d+)?\s*m\b')
MAX_BAND_CHARS=20000;MAX_CUTS=16

def lines_of(chars,rect):
    """The words of each text line printed inside `rect`, as [[[text, x0, x1]]], from the DECODED characters of the page; a glyph printed twice counts once."""
    x0,top,x1,bottom=rect
    inside=[c for c in chars if x0<=c['x0']and c['x1']<=x1 and top<=c['top']and c['bottom']<=bottom and c['text'].strip()]
    if len(inside)>MAX_BAND_CHARS:return[]
    rows=[]
    for c in sorted(inside,key=lambda c:c['top']):
        if not rows or c['top']-rows[-1][0]>2:rows.append((c['top'],[]))
        rows[-1][1].append(c)
    out=[]
    for _top,row in rows:
        words=[];last=None
        for c in sorted(row,key=lambda c:c['x0']):
            if last and c['text']==last['text']and c['x0']-last['x0']<1:continue
            if words and c['x0']-words[-1][2]<=1.5:words[-1][0]+=c['text'];words[-1][2]=c['x1']
            else:words.append([c['text'],c['x0'],c['x1']])
            last=c
        out.append(words)
    return out

def decoded_chars(page,pdf_page):
    """The page's characters as printed (a COPY, made before coordinate_records rewrites them), by the bounded font decoder; [] when it refuses (then no drawing is judged a map)."""
    from vac_font_labels import decode,font_maps
    try:return decode(page.chars,font_maps(pdf_page.get('/Resources',{})))[0]
    except ValueError:return[]

def is_map(chars,rect):
    """What is printed inside `rect` is a map: see the rule above."""
    lines=lines_of(chars,rect)
    if any(SURFACE_SAID.search(' '.join(w[0]for w in line))for line in lines):return False
    for line in lines:
        words=[w[0]for w in line]
        # an « N » alone: not the letter that ends a coordinate (« 45 54 09 N »)
        if any(w[0]=='N' and not(i and w[1]-line[i-1][2]<30 and re.search(r'[0-9°’\'"]$',line[i-1][0]))for i,w in enumerate(line)):return True
        zero=next((i for i,w in enumerate(words)if w in('0','’')),None)
        if zero is not None:
            after=words[zero+1:]
            # some subsets name the glyph of a zero « ’ » : « 500 m » may read « 5’’ m »
            if any(re.fullmatch(r'\d[\d’]{1,4}m',w)or(w=='m'and re.fullmatch(r'\d[\d’]{1,4}',v))for v,w in zip(['']+after,after)):return True
    return False

def cells_of(page,rect):
    """`rect` cut at every vertical rule that crosses it from top to bottom: the frame between a plan and what is printed beside it. The rule itself stays visible. More than MAX_CUTS such rules: no
    cell (each cell is then examined against every object of the page), the page stays whole."""
    x0,top,x1,bottom=rect
    cuts=sorted({o['x0']for o in page.lines if o['x1']-o['x0']<1.5 and o['top']<=top+8 and o['bottom']>=bottom-8 and x0+2<o['x0']<x1-2})
    if len(cuts)>MAX_CUTS:return[]
    edges=[x0-EDGE_PT,*cuts,x1+EDGE_PT]
    return[[a+EDGE_PT,top,b-EDGE_PT,bottom]for a,b in zip(edges,edges[1:])if b-a-2*EDGE_PT>=BAND_PT]

def second_drawing(page,bounds,chars=None):
    """(frame of the calibrated map, [rectangles to blank]), top-left points. Nothing is guessed: no drawn foot of the map, no limit that can be read, or nothing that says it is a map, and nothing is
    blanked (the page stays whole)."""
    frame=map_edge(page,bounds)
    if frame is None:return None,[]
    boxes=drawn_boxes(page);rules=[y for y,_a,_b in long_edges(page,frame[2]-frame[0])]
    ruled=lambda top,bottom:any(top+3<y<bottom-3 for y in rules)
    foot=page.height-FOOTER_PT
    table=table_top(page,frame,rules)
    if table is not None:
        # `table` is where the columns start: the rule drawn there may be a little above or below it, and the rectangle stops at the rule
        rule=max((y for y in rules if abs(y-table)<=RULE_REACH_PT),default=table)      # the lowest one: a shape that is not stroked may lie just above the drawn rule
        limit=min(rule,foot);found=[frame[0],frame[3]+EDGE_PT,frame[2],limit-EDGE_PT]
    else:
        # no table on the page: only a box DRAWN, one of the drawing's own under the map, or the one that holds the map and it; never one that carries a long rule (a table not recognised)
        under=[b for b in boxes if b[1]>=frame[3]-FRAME_TOL and abs(b[0]-frame[0])<=6 and abs(b[2]-frame[2])<=6 and b[3]<=foot and not ruled(b[1],b[3])]
        around=[b for b in boxes if b[0]<=frame[0]+1 and b[1]<=frame[1]+FRAME_TOL and b[2]>=frame[2]-1 and frame[3]+BAND_PT<b[3]<=foot and not ruled(frame[3],b[3])]
        if under:b=min(under,key=lambda b:b[1]);limit=b[3];found=[frame[0],max(b[1],frame[3])+EDGE_PT,frame[2],b[3]-EDGE_PT]
        elif around:limit=min(b[3]for b in around);found=[frame[0],frame[3]+EDGE_PT,frame[2],limit-EDGE_PT]
        else:
            # A VACH plan may occupy only part of the strip below the main map.
            # Its own drawn rectangle and local north/scale qualify it; no VAC
            # twin, neighbouring frame or main-map scale is used to infer it.
            candidates=sorted({tuple(b) for b in boxes if frame[0]<=b[0]<b[2]<=frame[2] and b[1]>=frame[3]-FRAME_TOL and b[3]<=foot and not ruled(b[1],b[3])})
            regions=[([b[0]+EDGE_PT,max(b[1],frame[3])+EDGE_PT,b[2]-EDGE_PT,b[3]-EDGE_PT],b[3]) for b in candidates]
            return frame,independent_drawings(page,frame,regions,chars)
    return frame,independent_drawings(page,frame,[(found,limit)],chars)


def independent_drawings(page,frame,regions,chars):
    if len(regions)>4:return []
    drawn=lambda r:sum(1 for o in [*page.curves,*page.lines]if o['x0']>=r[0]-1 and o['x1']<=r[2]+1 and o['top']>=r[1]+1 and o['bottom']<=r[3]-1)
    found=[]
    for region,limit in regions:
        if not clear_of(region,frame,limit):continue
        for rect in cells_of(page,region):
            if drawn(rect)>=10 and is_map(getattr(page,'chars',[])if chars is None else chars,rect):found.append(rect)
    # Ambiguous/nested rectangles do not select a convenient smaller plan.
    if len(found)>4 or any(a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3] for i,a in enumerate(found) for b in found[i+1:]):return []
    return found

def projected(axis,value):
    p0,v0,p1,v1=axis
    return p0+(value-v0)*(p1-p0)/(v1-v0)

def automatic_calibration(page,records,arp,chars=None):
    if arp is None:return None
    vertical,horizontal=ticks(page)
    lon,lat=graticule_controls(records,vertical,horizontal,arp)
    x=fit_axis(lon,True);y=fit_axis(lat,False)
    if not(x and y):return None
    sx=(x['axis'][3]-x['axis'][1])/(x['axis'][2]-x['axis'][0]);sy=(y['axis'][3]-y['axis'][1])/(y['axis'][2]-y['axis'][0])
    ratio=abs(sx*math.cos(math.radians(arp[1]))/sy)
    if not .5<ratio<2:return None
    bounds=[min(t['lo']for t in horizontal),min(t['lo']for t in vertical),max(t['hi']for t in horizontal),max(t['hi']for t in vertical)]
    if bounds[2]-bounds[0]<80 or bounds[3]-bounds[1]<80:
        # the graduations do not span a map (two edges only): the frame drawn, which must also hold the aerodrome reference point through the fit, else no calage
        bounds=map_frame(page,vertical,horizontal,x['controls'],y['controls'])
        if bounds is None or not(bounds[0]<=projected(x['axis'],arp[0])<=bounds[2]and bounds[1]<=projected(y['axis'],arp[1])<=bounds[3]):return None
    frame,blank=second_drawing(page,bounds,chars)
    inset=embedded_drawings(page,bounds,getattr(page,'chars',[]) if chars is None else chars)
    if inset and not blank:frame=bounds;blank=inset
    return{**({'mapFrameBoundsPdf':frame,'blankBoundsPdf':blank}if blank else{}),'method':'automatic_graticule_fit','longitude':x['axis'],'latitude':y['axis'],'mapBoundsPdf':bounds,
        'coordinateUnits':'PDF points, origin top-left','accuracyM':None,'reviewRequired':True,
        'residualPdfPt':max(x['residualPdfPt'],y['residualPdfPt']),'controls':{'longitude':x['controls'],'latitude':y['controls']}}

def candidate_vectors(page,bounds=None):
    result=[]
    for prefix,objects in [('C',page.curves),('L',page.lines)]:
        for index,obj in enumerate(objects):
            ink=ink_kind(obj.get('stroking_color'))
            if not ink or not obj.get('stroke')or not has_no_fill_area(obj)or not TRACK_WIDTH_MIN<=obj.get('linewidth',0)<=TRACK_WIDTH_MAX:continue
            pts=obj['pts'];length=sum(math.dist(a,b)for a,b in zip(pts,pts[1:]))
            if length<6 or math.dist(pts[0],pts[-1])<.1:continue
            # The small zigzags printed at Nantes' outer points are point symbols, not tracks.
            commands=[part[0]for part in obj.get('path',[])]
            if len(pts)>=8 and max(obj['width'],obj['height'])<45 and set(commands)<={'m','l'}:
                turns=[]
                for a,b,c in zip(pts,pts[1:],pts[2:]):
                    cross=(b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])
                    if abs(cross)>.01:turns.append(1 if cross>0 else-1)
                if sum(a!=b for a,b in zip(turns,turns[1:]))>=4:continue
            if bounds and not(bounds[0]-.7<=obj['x0']and obj['x1']<=bounds[2]+.7 and bounds[1]-.7<=obj['top']and obj['bottom']<=bounds[3]+.7):continue
            if not bounds and not(page.height*.08<obj['top']<page.height*.88):continue
            result.append((prefix+str(index),ink,obj))
    return result

def cluster_vectors(rows):
    """Group only same-ink endpoints; do not infer a junction at a crossing."""
    parent=list(range(len(rows)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for i,(ref,ink,obj)in enumerate(rows):
        for j,(other,other_ink,other_obj)in enumerate(rows[:i]):
            if ink!=other_ink:continue
            ends=[obj['pts'][0],obj['pts'][-1]];other_ends=[other_obj['pts'][0],other_obj['pts'][-1]]
            connected=any(math.dist(a,b)<1.5 for a in ends for b in other_ends)
            if not connected:
                # Test masked straight continuations before grouping, with the same constraints as the reviewed parser.
                for ia,near_a in [(0,1),(-1,-2)]:
                    for ib,near_b in [(0,1),(-1,-2)]:
                        a,aa=obj['pts'][ia],obj['pts'][near_a];b,bb=other_obj['pts'][ib],other_obj['pts'][near_b]
                        gap=math.dist(a,b);la=math.dist(a,aa);lb=math.dist(b,bb)
                        if not(.2<gap<=35 and la>0 and lb>0):continue
                        da=sum((a[k]-aa[k])*(b[k]-a[k])for k in (0,1))/(la*gap)
                        db=sum((b[k]-bb[k])*(a[k]-b[k])for k in (0,1))/(lb*gap)
                        if da>math.cos(math.radians(12))and db>math.cos(math.radians(12)):connected=True
            if connected:parent[find(i)]=find(j)
    groups={}
    for i,row in enumerate(rows):groups.setdefault(find(i),[]).append(row)
    return list(groups.values())

def automatic_features(page,cal,code,kind,page_no):
    """Legacy stroke diagnostics only; primary drawings use drawn_features."""
    rows=candidate_vectors(page,cal['mapBoundsPdf']);features=[]
    if len(rows)>250:return features
    for group in cluster_vectors(rows):
        ink=group[0][1];key='auto-p'+str(page_no)+'-'+group[0][0]
        f={'key':key,'id':f'{code}:{kind}:{key}','label':('Départ violet candidat'if ink=='purple'else'Tracé candidat')+' · p.'+str(page_no)+' · '+group[0][0],
            'chartKind':kind,'kind':'automatic_track_candidate','pdfPage':page_no,'sourceSha256':None,'extractionMethod':'automatic_stroke_candidate','sourceOnly':True,'drawable':False,
            'status':'candidate','direction':'unknown','runways':None,'mandatory':None,'phase':'departure_candidate'if ink=='purple'else None,
            'accuracyM':None,'geometryPartial':True,'reviewRequired':['semantic_identity','runway_assignment','direction','restrictions','georeferencing'],
            'segments':[],'directionArrows':[],'displayColor':'#972e9d'if ink=='purple'else'#009c48'if kind=='VACH'or ink=='green'else'#181818'}
        for ref,ink,obj in group:
            try:paths=sample_path(obj.get('path')or[('m',obj['pts'][0]),('l',obj['pts'][1])])
            except ValueError:continue
            for index,path in enumerate(paths):
                f['segments'].append({'id':ref+':'+str(index),'vertices':[make_vertex(f'{code}:{kind}:p{page_no}:{ref}:s{index}:v{i}',xy,cal,'automatic_pdf_vector',sourceVector=ref)for i,xy in enumerate(path)],
                    'pdfStyle':{'stroke':obj.get('stroking_color'),'width':obj.get('linewidth'),'dash':obj.get('dash')}})
        if f['segments']:
            features.append(f)
    return features


def drawn_features(model,cal,code,kind,page_no,map_id=None):
    """Only drawn tracks become geometry; entry indications have no vertices."""
    if cal is None:return []
    features=[]
    for trace in model.get('traces',[]):
        if crosses_blank(trace['pointsPdf'],cal.get('blankBoundsPdf',[])):continue
        key=trace['id']+('-'+map_id if map_id and trace.get('mapId')!=map_id else '')+'-'+model['sha256'][:12];meta=trace['metadata'];ink=trace['source']['ink']
        features.append({'key':key,'id':f'{code}:{kind}:{key}','label':code+' '+kind+' '+trace['id'],
            'chartKind':kind,'kind':'automatic_track_candidate','pdfPage':page_no,'page':page_no,'sha256':model['sha256'],'sourceSha256':model['sha256'],
            'extractionMethod':'source_drawn_track_model','status':'candidate','direction':'unknown','runways':meta['runways'] or None,'mandatory':None,
            'phase':meta['phase'],'aircraftTypes':meta['aircraftTypes'],'metadata':copy.deepcopy(meta),'source':copy.deepcopy(trace['source']),
            'accuracyM':None,'geometryPartial':not trace['closed'],'geometryCompleteness':trace['geometryCompleteness'],
            'reviewRequired':['semantic_identity','runway_assignment','direction','restrictions','georeferencing',*trace['unread']],
            'simplification':copy.deepcopy(trace['simplification']),'reconstructions':copy.deepcopy(trace['reconstructions']),
            'segments':[{'id':key,'vertices':[make_vertex(f'{code}:{kind}:{key}:v{i}',xy,cal,'source_drawn_track',sha256=model['sha256'],page=page_no) for i,xy in enumerate(trace['pointsPdf'])]}],
            'directionArrows':[],'displayColor':'#972e9d' if ink=='purple' else '#009c48' if ink=='green' else '#181818'})
    if map_id:
        for f in features:f['mapId']=map_id;f['calibrationId']=map_id;f['source']['mapId']=map_id
    return features


def drawn_model(native,records,text,words,glyphs,*,sha256,page,kind,size,bounds,turns=(),auxiliary_context=None,auxiliary_objects=None,auxiliary_bounds=None,classify_symbols=False):
    from vac_trace_capture import read as capture
    from vac_drawn_tracks import read as model_read
    parameters=dict(sha256=sha256,page=page,size=size,kind=kind,bounds=bounds,styles='published')
    tracks={ink:capture(native,records,text,ink=ink,**parameters) for ink in ('black','green','purple')}
    extras=[{'ink':ink,'family':'thin-dash','report':capture(native,records,text,ink=ink,stroke_family='thin-dash',**parameters)} for ink in tracks]
    extras.append({'ink':'black','family':'short-dash','report':capture(native,records,text,stroke_family='short-dash',**parameters)})
    auxiliary=None;auxiliary_report=None
    if auxiliary_context is not None and auxiliary_context.get('reservations'):
        from vac_auxiliary_entries import read as read_auxiliary
        try:
            auxiliary_report=read_auxiliary(auxiliary_objects if auxiliary_objects is not None else native,records,extras[0]['report'],auxiliary_context,bounds=auxiliary_bounds if auxiliary_bounds is not None else bounds,sha256=sha256,page=page,kind=kind)
            if auxiliary_report['rows']:auxiliary=auxiliary_report
        except ValueError as error:
            auxiliary_report={'schema':1,'sha256':sha256,'page':page,'chartKind':kind,'rows':[],'unresolved':['auxiliary-source-unread'],'detail':str(error),'requiresReview':True}
    model=model_read(tracks,words,glyphs,sha256=sha256,page=page,kind=kind,text=text,additional=extras,turns=turns,reader_version=CIRCUIT_READING,auxiliary=auxiliary,native=[{k:o.get(k) for k in ('ref','path','stroke','fill','linewidth','stroking_color','non_stroking_color')} for o in native] if classify_symbols else None)
    if auxiliary_report is not None:model['auxiliaryEntryEvidence']=auxiliary_report
    model['captureStats']=[{'ink':ink,'family':family,**report['captureStats']} for ink,report,family in [(ink,report,'standard') for ink,report in tracks.items()]+[(e['ink'],e['report'],e['family']) for e in extras]]
    for report in glyphs:
        if report.get('detail'):model['unread'].append('aircraft-symbol-detector-unread')
    return model


def map_panel_models(plan,native,records,words,text,*,sha256,page,kind,size,code):
    """One independent source model and affine grid per disjoint map."""
    from vac_source_frames import scope_native
    from vac_trace_geometry import LANDING
    from vac_glider_glyphs import read as gliders_read
    from vac_aircraft_glyphs import read as aircraft_read
    maps=plan['maps'];scoped,scope=scope_native(native,maps);models=[];features=[]
    heading=re.compile(r'VISUAL\s+(?:LANDING|APPROACH)|(?:ATTERRISSAGE|APPROCHE)\s+[AÀ]\s+VUE',re.I)
    headings=list(heading.finditer(text));types={bool(LANDING.search(m[0])) for m in headings}
    common=headings[0][0] if len(types)==1 and headings else None
    for panel in maps:
        b=panel['boundsPdf'];inside=lambda x,y:b[0]<=x<=b[2] and b[1]<=y<=b[3]
        local_records=[r for r in records if inside(r['x'],r['y'])]
        local_words={**words,'words':[w for w in words['words'] if inside((w['box'][0]+w['box'][2])/2,(w['box'][1]+w['box'][3])/2)]}
        local_text=' '.join(w['text'] for w in local_words['words']);layout_scope='local'
        if not heading.search(local_text) and common:local_text=common+'\n'+local_text;layout_scope='shared-page-heading'
        model={'schema':1,'sha256':sha256,'page':page,'chartKind':kind,'cycle':None,'reader':{'name':'vac_auto','version':CIRCUIT_READING,'schema':1},'traces':[],'entryIndications':[],'unresolved':[],'unread':['panel-layout-unread'],'requiresReview':True,'stats':{}}
        try:
            if heading.search(local_text):
                glyphs=[]
                for detector in (gliders_read,aircraft_read):
                    try:glyphs.append(detector(scoped[panel['id']],sha256=sha256,page=page,**({'bounds':b} if detector is aircraft_read else {})))
                    except ValueError as error:glyphs.append({'sha256':sha256,'page':page,'symbols':[],'detail':str(error)})
                model=drawn_model(scoped[panel['id']],local_records,local_text,local_words,glyphs,sha256=sha256,page=page,kind=kind,size=size,bounds=b,classify_symbols=True)
        except ValueError as error:model['detail']=str(error)
        if not heading.search(local_text):model['detail']='panel-layout-unread'
        model.update(mapId=panel['id'],mapBoundsPdf=b,layoutScope=layout_scope)
        if panel['reason']:model['unread'].append(panel['reason'])
        for row in [*model['traces'],*model['entryIndications'],*model.get('pointReferences',[]),*model.get('cartographicSymbols',[])]:
            row['mapId']=panel['id'];row['source']['mapId']=panel['id']
            if row.get('id'):row['id']=panel['id']+'-'+row['id']
        models.append(model);features.extend(drawn_features(model,panel['calibration'],code,kind,page,panel['id']))
    traces=[t for m in models for t in m['traces']];entries=[t for m in models for t in m['entryIndications']];references=[t for m in models for t in m.get('pointReferences',[])]
    if len(traces)>250 or len(entries)>128 or sum(m['stats'].get('sourcePoints',0) for m in models)>60000:raise ValueError('multi-map page fact bound')
    aggregate={'schema':1,'sha256':sha256,'page':page,'chartKind':kind,'cycle':None,'reader':{'name':'vac_auto','version':CIRCUIT_READING,'schema':1},'scope':'multi-map','traces':traces,'entryIndications':entries,'pointReferences':references,'unresolved':scope['unread'],'unread':sorted({u for m in models for u in m['unread']}),'requiresReview':True,'stats':{'traces':len(traces),'entryIndications':len(entries),'maps':len(maps),'outsideOrAmbiguousObjects':scope['outsideOrAmbiguousObjects']}}
    if all(m.get('detail') for m in models):aggregate['detail']='all-map-models-unread'
    if len(json.dumps([aggregate,models,features],ensure_ascii=False,allow_nan=False,separators=(',',':')))>8000000:raise ValueError('multi-map page output bound')
    return aggregate,models,features


MAX_CIRCUIT_OBJECTS=6000
MAX_CIRCUIT_LABELS=4096
MAX_CIRCUIT_COMMANDS=32768
MAX_CIRCUIT_SAMPLES=4096
MAX_CIRCUIT_CHECKS=20000
MAX_CIRCUIT_ROWS=32
CIRCUIT_READING=57
MAX_CONVENTION_SOURCE_CHARS=3000000
MAX_ROUTE_LEGEND_SOURCE_CHARS=3000000
MAX_ENDPOINT_SOURCE_CHARS=3000000
MAX_HEADING_SOURCE_CHARS=3000000
MAX_FORWARD_SOURCE_CHARS=3000000
MAX_CAPTION_SOURCE_CHARS=3000000
MAX_SHORT_DASH_SOURCE_CHARS=8000000
MAX_RETURN_LOOP_SOURCE_CHARS=3000000
MAX_ARROW_PATH_SOURCE_CHARS=3000000
MAX_PUBLISHED_SOURCE_CHARS=8000000
MAX_PICTOGRAM_SOURCE_CHARS=3000000
CIRCUIT_RW=re.compile(r'(0[1-9]|[12][0-9]|3[0-6])([LRC]?)$')
CIRCUIT_QFU=re.compile(r'([0-3][0-9]{2})[°º]$')

def _black(color):
 if isinstance(color,(int,float)):color=[color]
 if not isinstance(color,(list,tuple)) or len(color) not in (1,3,4) or any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1 for v in color):return False
 if len(color)==4:
  c,m,y,k=color;color=[(1-c)*(1-k),(1-m)*(1-k),(1-y)*(1-k)]
 return max(color)<.08

def _point(p):return isinstance(p,(tuple,list)) and len(p)==2 and all(type(v) in (int,float) and math.isfinite(v) and abs(v)<=10000 for v in p)
def _v(a,b):return [b[0]-a[0],b[1]-a[1]]
def _dot(a,b):return a[0]*b[0]+a[1]*b[1]
def _cross(a,b):return a[0]*b[1]-a[1]*b[0]
def _unit(v):
 length=math.hypot(*v)
 return [x/length for x in v] if length>.01 else None

def circuit_rows(objects,labels,text,code,kind,page,sha256=None):
 """Return source circuit attributes only; never close or georeference a circuit."""
 if not isinstance(objects,list) or len(objects)>MAX_CIRCUIT_OBJECTS or not isinstance(labels,list) or len(labels)>MAX_CIRCUIT_LABELS:raise ValueError('circuit page object bound')
 if not isinstance(text,str) or len(text)>200000:raise ValueError('circuit page text bound')
 if not isinstance(code,str) or not re.fullmatch(r'[A-Z0-9]{4,5}',code) or kind not in ('VAC','VACH') or type(page)is not int or not 1<=page<=2000:raise ValueError('invalid circuit source')
 if sha256 is not None and (not isinstance(sha256,str) or not re.fullmatch(r'[a-f0-9]{64}',sha256)):raise ValueError('invalid circuit source digest')
 stats={'objects':len(objects),'commands':0,'samples':0,'checks':0,'arrows':0,'circuits':0}
 def check():
  stats['checks']+=1
  if stats['checks']>MAX_CIRCUIT_CHECKS:raise ValueError('circuit page matching bound')
 clean=[]
 for r in labels:
  if not isinstance(r,dict) or not isinstance(r.get('text'),str) or len(r['text'])>500:raise ValueError('invalid circuit label')
  if not _point([r.get('x'),r.get('y')]):raise ValueError('invalid circuit label position')
  clean.append(r)
 if not re.search(r'VISUAL\s+LANDING|ATTERRISSAGE\s+[AÀ]\s+VUE',text.upper()):return {'circuits':[],'unread':['unsupported-circuit-layout'],'stats':stats}
 lines=[];turns=[];arrows=[]
 for o in objects:
  if not isinstance(o,dict):raise ValueError('invalid circuit object')
  path=o.get('path') or []
  if not isinstance(path,(tuple,list)):raise ValueError('invalid circuit commands')
  stats['commands']+=len(path)
  if stats['commands']>MAX_CIRCUIT_COMMANDS:raise ValueError('circuit page command bound')
  if not 2<=len(path)<=8:continue
  ref=o.get('ref')
  if not isinstance(ref,str) or not re.fullmatch(r'[CL][0-9]{1,6}',ref):raise ValueError('invalid circuit vector reference')
  valid=True
  for cmd in path:
   if not isinstance(cmd,(tuple,list)) or not cmd or cmd[0] not in ('m','l','c','v','y','h') or len(cmd)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[cmd[0]] or any(not _point(p) for p in cmd[1:]):valid=False;break
  if not valid:continue
  if o.get('fill') and _black(o.get('non_stroking_color')):
   points=[list(c[1]) for c in path if c[0] in ('m','l')]
   if any(c[0] not in ('m','l','h') for c in path):continue
   if len(points)>1 and math.dist(points[0],points[-1])<.01:points.pop()
   if len(points)!=4:continue
   crosses=[_cross(_v(points[i-1],points[i]),_v(points[i],points[(i+1)%4])) for i in range(4)]
   signs=[1 if x>1e-6 else -1 if x< -1e-6 else 0 for x in crosses]
   if signs.count(1)==1 and signs.count(-1)==3:notch=signs.index(1)
   elif signs.count(-1)==1 and signs.count(1)==3:notch=signs.index(-1)
   else:continue
   tip=points[(notch+2)%4];base=[(points[(notch-1)%4][k]+points[(notch+1)%4][k])/2 for k in (0,1)];vector=_v(base,tip);length=math.hypot(*vector);unit=_unit(vector)
   width=math.dist(points[(notch-1)%4],points[(notch+1)%4])
   if unit and 4<=length<=16 and .2<=width/length<=1 and 0<_dot(_v(base,points[notch]),unit)<length*.5:arrows.append((ref,tip,unit,length))
  dash=o.get('dash');width=o.get('linewidth')
  if not o.get('stroke') or not has_no_fill_area(o) or not _black(o.get('stroking_color')) or type(width) not in (int,float) or not TRACK_WIDTH_MIN<=width<=TRACK_WIDTH_MAX:continue
  if dash and (not isinstance(dash,(list,tuple)) or dash[0]):continue
  if path[0][0]!='m' or any(c[0] in ('m','h') for c in path[1:]):continue
  previous=list(path[0][1]);points=[previous];curved=False
  for c in path[1:]:
   if c[0]=='l':lines.append((previous,list(c[1]),ref));points.append(list(c[1]));previous=list(c[1]);continue
   if c[0] not in ('c','v','y'):break
   curved=True
   controls=list(c[1:]) if c[0]=='c' else [previous,c[1],c[2]] if c[0]=='v' else [c[1],c[2],c[2]]
   a,b,d,e=previous,*controls
   for i in range(1,9):
    t=i/8;points.append([(1-t)**3*a[k]+3*(1-t)**2*t*b[k]+3*(1-t)*t*t*d[k]+t**3*e[k] for k in (0,1)])
   previous=list(c[-1])
  stats['samples']+=len(points)
  if stats['samples']>MAX_CIRCUIT_SAMPLES:raise ValueError('circuit page sample bound')
  if curved:turns.append((ref,points,path))
 if len(arrows)>64 or len(turns)>128 or len(lines)>2048:raise ValueError('circuit page candidate bound')
 stats['arrows']=len(arrows);rows=[];unread=[]
 runway_labels=[(r,m) for r in clean if (m:=CIRCUIT_RW.fullmatch(r['text'].strip()))]
 heading_labels=[(r,m) for r in clean if (m:=CIRCUIT_QFU.fullmatch(r['text'].strip()))]
 for arrow,tip,unit,length in arrows:
  associations=[]
  for r,rw in runway_labels:
   check();xy=[r['x'],r['y']];toward=_unit(_v(tip,xy))
   if not toward or not 2<=math.dist(tip,xy)<=30 or _dot(unit,toward)<math.cos(math.radians(50)):continue
   headings=[]
   for h,match in heading_labels:
    check();q=int(match[1]);delta=abs((q-int(rw[1])*10+180)%360-180)
    if q<=360 and delta<=5 and math.dist(xy,[h['x'],h['y']])<=25:headings.append(h)
   if len(headings)==1:associations.append((r,headings[0]))
  if len(associations)!=1:continue
  r,h=associations[0];intervals=[];primary=[]
  # The painted dart may be slightly asymmetric: its attached shaft supplies
  # the precise page direction, still oriented by the published arrowhead.
  for a,b,ref in lines:
   check();v=_unit(_v(a,b))
   if v and abs(_dot(v,unit))>=math.cos(math.radians(8)) and min(math.dist(tip,a),math.dist(tip,b))<=length*1.15 and abs(_cross(_v(a,tip),v))<=1.5:
    primary.append(v if _dot(v,unit)>0 else [-x for x in v])
  if len(primary)!=1:continue
  unit=primary[0]
  def projection(p):return _dot(_v(tip,p),unit)
  def offaxis(p):return abs(_cross(_v(tip,p),unit))
  for a,b,ref in lines:
   check();v=_unit(_v(a,b))
   if v and offaxis(a)<=1.5 and offaxis(b)<=1.5 and abs(_dot(v,unit))>=math.cos(math.radians(8)):
    lo,hi=sorted([projection(a),projection(b)]);intervals.append((lo,hi,{ref}))
  merged=[]
  for lo,hi,refs in sorted(intervals,key=lambda x:x[:2]):
   if merged and lo<=merged[-1][1]+1.5:old=merged[-1];merged[-1]=(old[0],max(hi,old[1]),old[2]|refs)
   else:merged.append((lo,hi,refs))
  shafts=[v for v in merged if -length*1.15<=v[1]<=.5 and v[1]-v[0]>=15]
  if len(shafts)!=1:continue
  lo,hi,refs=shafts[0]
  for ref,points,path in turns:
   check();oriented=[]
   for pts in (points,list(reversed(points))):
    tangent=_unit(_v(pts[-2],pts[-1]))
    if tangent and _dot(tangent,unit)>=math.cos(math.radians(15)) and offaxis(pts[-1])<=1.5 and lo-1.5<=projection(pts[-1])<=hi+1.5:oriented.append(pts)
   if len(oriented)!=1:continue
   pts=oriented[0]
   if not 4<=offaxis(pts[0])<=40:continue
   vectors=[_v(a,b) for a,b in zip(pts,pts[1:]) if math.dist(a,b)>.05]
   angles=[math.degrees(math.atan2(_cross(a,b),_dot(a,b))) for a,b in zip(vectors,vectors[1:])];signs={1 if a>0 else -1 for a in angles if abs(a)>.5};total=sum(angles)
   if len(signs)!=1 or not 55<=abs(total)<=125:continue
   runway=r['text'].strip();hand='MD' if total>0 else 'MG'
   rows.append({'id':f'{code}:{runway}:{hand}:auto-p{page}','runway':runway,'hand':hand,'altitudeFt':None,'heightFt':None,'altitudeReference':None,'heightReference':None,'chartKind':kind,'page':page,'sha256':sha256,'handMethod':'published_final_turn_glyph','status':'check','requiresReview':True,'unread':['altitude-unassigned','conditions-unread','circuit-geometry-unread'],'source':{'sha256':sha256,'page':page,'arrowRef':arrow,'shaftRefs':sorted(refs),'turnRef':ref,'arrowTipPdfXY':tip,'runwayPdfXY':[r['x'],r['y']],'runwayText':runway,'headingText':h['text'],'turnPath':[[c[0],*[list(p) for p in c[1:]]] for c in path]}})
   if len(rows)>MAX_CIRCUIT_ROWS:raise ValueError('circuit page output bound')
 keys={}
 for row in rows:keys[row['id']]=keys.get(row['id'],0)+1
 if any(n>1 for n in keys.values()):unread.append('ambiguous-turn-association')
 rows=[r for r in rows if keys[r['id']]==1];stats['circuits']=len(rows)
 if not rows:unread.append('circuit-unread')
 return {'circuits':rows,'unread':unread,'stats':stats}


# Closed lexical indicators. A match is evidence to review, never a permission.
CIRCUIT_TEXT_TERMS=(
 ('tour-de-piste',r"\btours?\s+de\s+piste\b"),
 ('tdp',r"\btdp\b"),
 ('circuit',r"\bcircuits?\b"),
 ('main',r"\bmains?\s+(?:a\s+)?(?:droites?|gauches?)\b"),
 ('hand',r"\b(?:left|right)[ -]+hand\b"),
 ('east-west-runway',r"\b(?:a\s+l[' ](?:est|ouest|nord|sud)|au\s+(?:nord|sud))\s+de\s+la\s+piste\b"),
 ('east-west-runway-en',r"\b(?:east|west|north|south)\s+of\s+(?:the\s+)?runway\b"),
 ('traffic-pattern',r"\btraffic\s+patterns?\b"),
)
CIRCUIT_TEXT_PATTERNS=tuple((name,re.compile(pattern)) for name,pattern in CIRCUIT_TEXT_TERMS)
MAX_CIRCUIT_ASSESSMENT_PAGES=2000
MAX_CIRCUIT_TEXT_TOTAL=2000000
MAX_CIRCUIT_TEXT_MATCHES=256

def circuit_assessment(pages,expected_pages,native_pages,source_sha,cycle=None):
    """Evidence for reviewing absence. No absence certificate is issued yet."""
    cycle_ok=False
    if isinstance(cycle,str) and re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}',cycle):
        try:date.fromisoformat(cycle);cycle_ok=True
        except ValueError:pass
    if not cycle_ok:cycle=None
    reasons=['vector-planche-unverified','runway-base-crosscheck-missing','detector-coverage-incomplete','family-reference-proofs-incomplete']
    if cycle is None:reasons.append('cycle-missing')
    complete=type(expected_pages)is int and type(native_pages)is int and 1<=expected_pages<=MAX_CIRCUIT_ASSESSMENT_PAGES and expected_pages==native_pages==len(pages) and [p.get('pdfPage') for p in pages]==list(range(1,expected_pages+1))
    if not complete:reasons.append('all-pages-not-read')
    mentions=[];scanned=[];total=0;scan_ok=True;evidence=[]
    if len(pages)>MAX_CIRCUIT_ASSESSMENT_PAGES:scan_ok=False
    for p in pages[:MAX_CIRCUIT_ASSESSMENT_PAGES]:
        n=p.get('pdfPage');text=p.get('text')
        evidence.append({'page':n,'nativePathCount':p.get('nativePathCount'),'rasterImageCount':p.get('rasterImageCount')})
        if not isinstance(text,str) or len(text)>200000 or total+len(text)>MAX_CIRCUIT_TEXT_TOTAL:scan_ok=False;continue
        total+=len(text);scanned.append(n)
        text=''.join(c for c in unicodedata.normalize('NFKD',text.casefold()) if not unicodedata.combining(c)).replace('’',"'")
        for term,pattern in CIRCUIT_TEXT_PATTERNS:
            for m in pattern.finditer(text):
                if len(mentions)>=MAX_CIRCUIT_TEXT_MATCHES:scan_ok=False;break
                mentions.append({'page':n,'term':term})
    if not scan_ok:reasons.append('text-scan-incomplete')
    indications=sum(len(p.get('circuits',[])) for p in pages)
    if mentions:reasons.append('text-mentions-uninterpreted')
    if mentions and not indications:reasons.append('text-without-read-drawing')
    return {'status':'check','cycle':cycle,'reader':{'name':'vac_auto','version':CIRCUIT_READING},'sha256':source_sha,
        'expectedPages':expected_pages,'readPages':len(pages),'allPagesRead':complete,'pageEvidence':evidence,
        'textScan':{'complete':scan_ok and complete,'pages':scanned,'mentions':mentions},'indicationsRead':indications,
        'families':{'drawn-loop':'not-implemented','final-fork':'indications' if indications else'no-indication','direction-arrows':'not-implemented','written-mention':'lexical-only'},'reasons':reasons}


CIRCUIT_VERDICTS=('main-gauche','main-droite','deux-mains','absence','doute')
CIRCUIT_DOUBTS=('page-image','piste-non-trouvee','texte-et-dessin-en-conflit','plusieurs-candidats','detecteur-en-echec','page-illisible')
CIRCUIT_FAMILIES=('boucle','fourche-finale','fleches','mention-ecrite')
MAX_CIRCUIT_RUNWAYS=32
# This identifies the measured-family test protocol, not an AD whitelist.
CIRCUIT_REFERENCE_PROTOCOL='vac-circuit-four-families-1'

def _circuit_flat(path):
    points=[];previous=None
    for c in path:
        if c[0]=='m':
            if points:raise ValueError('multiple circuit subpaths')
            previous=list(c[1]);points=[previous]
        elif c[0]=='l' and previous is not None:previous=list(c[1]);points.append(previous)
        elif c[0] in ('c','v','y') and previous is not None:
            controls=list(c[1:]) if c[0]=='c' else [previous,c[1],c[2]] if c[0]=='v' else [c[1],c[2],c[2]]
            a,b,d,e=previous,*controls
            for i in range(1,9):
                t=i/8;points.append([(1-t)**3*a[k]+3*(1-t)**2*t*b[k]+3*(1-t)*t*t*d[k]+t**3*e[k] for k in (0,1)])
            previous=list(c[-1])
        elif c[0]=='h' and points:points.append(points[0][:]);previous=points[-1]
        else:raise ValueError('unread circuit command')
    return points

def _circuit_dart(obj):
    path=obj.get('path') or []
    if not obj.get('fill') or not _black(obj.get('non_stroking_color')) or not 3<=len(path)<=6:return None
    if any(c[0] not in ('m','l','h') for c in path):return None
    points=[list(c[1]) for c in path if len(c)>1]
    if points and points[0]==points[-1]:points.pop()
    if len(points)==3:
        lengths=[math.dist(points[(i+1)%3],points[(i+2)%3]) for i in range(3)];order=sorted(range(3),key=lambda i:lengths[i])
        if lengths[order[1]]<lengths[order[0]]*1.3:return None
        tip=points[order[0]];base=[sum(points[i][k] for i in range(3) if i!=order[0])/2 for k in (0,1)]
    elif len(points)==4:
        signs=[_cross(_v(points[i-1],points[i]),_v(points[i],points[(i+1)%4])) for i in range(4)]
        positive=[i for i,v in enumerate(signs) if v>1e-6];negative=[i for i,v in enumerate(signs) if v< -1e-6]
        if len(positive)==1 and len(negative)==3:notch=positive[0]
        elif len(negative)==1 and len(positive)==3:notch=negative[0]
        else:return None
        tip=points[(notch+2)%4];base=[(points[(notch-1)%4][k]+points[(notch+1)%4][k])/2 for k in (0,1)]
    else:return None
    axis=_unit(_v(base,tip));length=math.dist(base,tip)
    return (tip,base,axis) if axis and 4<=length<=20 else None

def circuit_family_detectors(objects,labels,text,fork,page):
    """One bounded native-page pass, four independent measured-family reports."""
    result={name:{'state':'rien','hands':[],'evidence':[]} for name in CIRCUIT_FAMILIES}
    if not isinstance(objects,list) or not isinstance(labels,list) or len(labels)>MAX_CIRCUIT_LABELS:raise ValueError('circuit family input bound')
    if any(not isinstance(o,dict) or not isinstance(o.get('path',[]),(tuple,list)) for o in objects):raise ValueError('invalid circuit family object')
    if len(objects)>MAX_CIRCUIT_OBJECTS or sum(len(o.get('path') or []) for o in objects)>MAX_CIRCUIT_COMMANDS:raise ValueError('circuit family page bound')
    strokes=[];arrows=[];loops=[];samples=fork.get('stats',{}).get('samples',0)
    for o in objects:
        path=o.get('path') or []
        if not path:continue
        if len(path)>128:raise ValueError('circuit family path bound')
        if any(not isinstance(c,(list,tuple)) or not c or c[0] not in ('m','l','c','v','y','h') or len(c)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[c[0]] or any(not _point(p) for p in c[1:]) for c in path):raise ValueError('unread family command')
        dart=_circuit_dart(o)
        if dart:arrows.append((o['ref'],dart))
        width=o.get('linewidth')
        if not o.get('stroke') or not has_no_fill_area(o) or not _black(o.get('stroking_color')) or type(width) not in (int,float) or not TRACK_WIDTH_MIN<=width<=TRACK_WIDTH_MAX:continue
        if o.get('dash') and o['dash'][0]:continue
        points=_circuit_flat(path);samples+=len(points)
        if samples>MAX_CIRCUIT_SAMPLES:raise ValueError('circuit family sample bound')
        if len(points)<2:continue
        strokes.append((o['ref'],points))
        box=[min(p[0] for p in points),min(p[1] for p in points),max(p[0] for p in points),max(p[1] for p in points)]
        length=sum(math.dist(a,b) for a,b in zip(points,points[1:]));diagonal=math.hypot(box[2]-box[0],box[3]-box[1])
        if box[2]-box[0]>=20 and box[3]-box[1]>=20 and diagonal>0 and length>=1.5*diagonal and (any(c[0] in ('c','v','y','h') for c in path) or math.dist(points[0],points[-1])<=1.5):loops.append((o['ref'],points,box))
    if len(arrows)>64 or len(loops)>32 or len(strokes)>2048:raise ValueError('circuit family candidate bound')
    checks=fork.get('stats',{}).get('checks',0);attached=[]
    for ref,(tip,base,axis) in arrows:
        support=[]
        for sid,points in strokes:
            for a,b in zip(points,points[1:]):
                checks+=1
                if checks>MAX_CIRCUIT_CHECKS:raise ValueError('circuit family comparison bound')
                v=_unit(_v(a,b))
                if not v:continue
                t=_dot(_v(a,tip),v);length=math.dist(a,b)
                if -12<=t<=length+12 and abs(_cross(_v(a,tip),v))<=1.5 and abs(_dot(v,axis))>=math.cos(math.radians(15)):support.append((sid,v))
        if support:attached.append((ref,tip,axis,support))
    for ref,points,box in loops:
        hands=[]
        for arrow,tip,axis,support in attached:
            directions=[_dot(v,axis) for sid,v in support if sid==ref]
            if not directions:continue
            orientation=1 if directions[0]>=0 else -1
            vectors=[_v(a,b) for a,b in zip(points,points[1:]) if math.dist(a,b)>.05]
            turn=sum(math.degrees(math.atan2(_cross(a,b),_dot(a,b))) for a,b in zip(vectors,vectors[1:]))*orientation
            if abs(turn)>=135:hands.append('MD' if turn>0 else 'MG')
        result['boucle']['evidence'].append({'page':page,'vectorRef':ref,'boundsPdf':box,'hands':sorted(set(hands))})
    if loops:result['boucle'].update(state='signe',hands=sorted({h for e in result['boucle']['evidence'] for h in e['hands']}))
    for ref,tip,axis,support in attached:
        hands={c['hand'] for c in fork.get('circuits',[]) if c['source']['arrowRef']==ref}
        hands.update(result['boucle']['hands'] if any(sid in {x[0] for x in loops} for sid,v in support) else [])
        result['fleches']['evidence'].append({'page':page,'vectorRef':ref,'tipPdfXY':tip,'runways':sorted({c['runway'] for c in fork.get('circuits',[]) if c['source']['arrowRef']==ref}),'hands':sorted(hands)})
    if attached:result['fleches'].update(state='signe',hands=sorted({h for e in result['fleches']['evidence'] for h in e['hands']}))
    if not fork.get('stats'):result['fourche-finale']['state']='echec'
    elif fork.get('circuits'):result['fourche-finale'].update(state='signe',hands=sorted({c['hand'] for c in fork['circuits']}),evidence=[{'page':page,'runway':c['runway'],'hand':c['hand'],'vectorRef':c['source']['turnRef']} for c in fork['circuits']])
    if not isinstance(text,str) or len(text)>200000:raise ValueError('written circuit text bound')
    normalized=''.join(c for c in unicodedata.normalize('NFKD',text.casefold()) if not unicodedata.combining(c)).replace('’',"'")
    for line in normalized.splitlines():
        if len(line)>500:raise ValueError('written circuit line bound')
        mentions=[term for term,pattern in CIRCUIT_TEXT_PATTERNS if pattern.search(line)]
        if not mentions:continue
        match=re.fullmatch(r"(?:circuit(?: de piste)?|tdp|tour de piste)\s+(?:rwy|piste)\s+((?:0[1-9]|[12][0-9]|3[0-6])[lrc]?(?:/(?:0[1-9]|[12][0-9]|3[0-6])[lrc]?)?)\s*[:\-]?\s*(?:main\s+)?(gauche|droite|left hand|right hand|deux mains)",line.strip())
        hands=[] if not match else ['MG','MD'] if match[2]=='deux mains' else ['MG'] if match[2] in ('gauche','left hand') else ['MD']
        result['mention-ecrite']['evidence'].append({'page':page,'terms':mentions,'runways':match[1].upper().split('/') if match else [],'hands':hands})
        if len(result['mention-ecrite']['evidence'])>MAX_CIRCUIT_TEXT_MATCHES:raise ValueError('written circuit evidence bound')
    if result['mention-ecrite']['evidence']:result['mention-ecrite'].update(state='signe',hands=sorted({h for e in result['mention-ecrite']['evidence'] for h in e['hands']}))
    return result

def resolve_runway_verdict(runway,proof):
    """Closed reducer over reader-generated, per-runway evidence (no default hand)."""
    failures=[];families=proof.get('detectors',{})
    if proof.get('allPagesRead') is not True or proof.get('textComplete') is not True:failures.append('page-illisible')
    if proof.get('pageImage'):failures.append('page-image')
    if proof.get('runwayMatched') is not True:failures.append('piste-non-trouvee')
    valid_cycle=False
    try:valid_cycle=isinstance(proof.get('cycle'),str) and date.fromisoformat(proof['cycle']).isoformat()==proof['cycle']
    except ValueError:pass
    if not valid_cycle or proof.get('vectorPlanche') is not True:failures.append('detecteur-en-echec')
    if not isinstance(proof.get('sha256'),str) or not re.fullmatch(r'[a-f0-9]{64}',proof['sha256']) or not CIRCUIT_RW.fullmatch(runway):raise ValueError('invalid runway verdict identity')
    if set(families)!=set(CIRCUIT_FAMILIES) or any(v.get('state') not in ('rien','signe') for v in families.values()):failures.append('detecteur-en-echec')
    graphic=set();written=set();unknown=False
    for family,result in families.items():
        if result.get('state')!='signe':continue
        hands=set(result.get('hands',[]))
        if not hands or not hands<={'MG','MD'}:unknown=True
        if family=='mention-ecrite':written.update(hands)
        else:graphic.update(hands)
        if result.get('multipleCandidates'):failures.append('plusieurs-candidats')
    if proof.get('textMentions') and not graphic:failures.append('texte-et-dessin-en-conflit')
    if graphic and written and graphic!=written:failures.append('texte-et-dessin-en-conflit')
    if unknown:failures.append('detecteur-en-echec')
    if not graphic and not written and proof.get('referenceProtocol')!=CIRCUIT_REFERENCE_PROTOCOL:failures.append('detecteur-en-echec')
    if failures:verdict='doute';reason=next(x for x in CIRCUIT_DOUBTS if x in failures)
    else:
        hands=graphic|written;verdict='deux-mains' if hands=={'MG','MD'} else'main-gauche' if hands=={'MG'} else'main-droite' if hands=={'MD'} else'absence';reason=None
    return {'runway':runway,'verdict':verdict,'reason':reason,'sha256':proof.get('sha256'),'cycle':proof.get('cycle'),'reader':{'name':'vac_auto','version':CIRCUIT_READING},'proof':{**proof,'failures':sorted(set(failures))}}


def circuit_runway_labels(records):
    """Only a positioned runway/QFU pair establishes a direction label."""
    if len(records)>MAX_CIRCUIT_LABELS:raise ValueError('runway label bound')
    found=[];checks=0
    headings=[h for h in records if isinstance(h.get('text'),str) and CIRCUIT_QFU.fullmatch(h['text'].strip())]
    for r in records:
        text=r.get('text','').strip().upper()
        if not CIRCUIT_RW.fullmatch(text):continue
        checks+=len(headings)
        if checks>MAX_CIRCUIT_CHECKS:raise ValueError('runway label comparison bound')
        q=[h for h in headings if CIRCUIT_QFU.fullmatch(h.get('text','').strip()) and math.dist([r['x'],r['y']],[h['x'],h['y']])<=25 and abs((int(CIRCUIT_QFU.fullmatch(h['text'].strip())[1])-int(text[:2])*10+180)%360-180)<=5]
        if len(q)==1:found.append({'runway':text,'pdfXY':[r['x'],r['y']]})
    if len(found)>MAX_CIRCUIT_RUNWAYS*4:raise ValueError('runway label candidate bound')
    return found


def circuit_runway_verdicts(pages,assessment):
    """Compile complete per-direction evidence; no guessed map/base alignment."""
    labels={r['runway'] for p in pages for r in p.get('circuits',[])}
    from vac_trace_geometry import LANDING
    landing=[p for p in pages if LANDING.search(p.get('text',''))]
    labels.update(r['runway'] for p in landing for r in p.get('runwayTableEvidence',{}).get('rows',[]))
    labels.update(r['runway'] for p in pages for r in p.get('nativeTrackGeometry',{}).get('directedTurns',[]))
    labels.update(r['runway'] for p in landing for r in p.get('nativeTrackGeometry',{}).get('runwayAxes',[]))
    if len(labels)>MAX_CIRCUIT_RUNWAYS:raise ValueError('runway verdict bound')
    rows=[]
    for runway in sorted(labels):
        detectors={name:{'state':'rien','hands':[],'evidence':[]} for name in CIRCUIT_FAMILIES}
        for p in pages:
            for name in CIRCUIT_FAMILIES:
                part=p.get('circuitDetectors',{}).get(name,{'state':'echec','hands':[],'evidence':[]})
                evidence=[e for e in part['evidence'] if (e.get('runway')==runway or runway in e.get('runways',[]))]
                unassigned=[e for e in part['evidence'] if not e.get('runway') and not e.get('runways')]
                # Unassigned signs are a doubt on all runways, never a borrowed hand.
                if part['state']=='echec':detectors[name]['state']='echec'
                elif evidence or unassigned:
                    if detectors[name]['state']!='echec':detectors[name]['state']='signe'
                    detectors[name]['evidence'].extend(evidence+unassigned)
                    detectors[name]['hands']=sorted(set(detectors[name]['hands'])|{h for e in evidence for h in (e.get('hands') or ([e['hand']] if 'hand' in e else []))})
                    if unassigned:detectors[name]['multipleCandidates']=True
                if len(detectors[name]['evidence'])>MAX_CIRCUIT_TEXT_MATCHES:
                    detectors[name]['evidenceOverflow']=detectors[name].get('evidenceOverflow',0)+len(detectors[name]['evidence'])-MAX_CIRCUIT_TEXT_MATCHES
                    detectors[name]['evidence']=detectors[name]['evidence'][:MAX_CIRCUIT_TEXT_MATCHES];detectors[name]['state']='echec'
        for part in detectors.values():part['hands']=sorted(set(part['hands']))
        proof={'sha256':assessment['sha256'],'cycle':assessment['cycle'],'allPagesRead':assessment['allPagesRead'],'textComplete':assessment['textScan']['complete'],
            'pageImage':any(p.get('rasterImageCount',0)>0 for p in pages),'vectorPlanche':any(p.get('runwayLabels') and p.get('nativePathCount',0)>0 for p in pages),
            'runwayMatched':False,'assemblyChecks':['runway-base-crosscheck','absence-reference-qualification'],
            'referenceProtocol':None,'detectors':detectors,'textMentions':bool(assessment['textScan']['mentions']),
            'unread':['assembler-runway-crosscheck-pending','family-reference-qualification-incomplete'],'pages':assessment['pageEvidence'],
            'sourceHandEvidence':[r for p in pages for r in p.get('nativeTrackGeometry',{}).get('directedTurns',[]) if r['runway']==runway],
            'sourceRunwayTableEvidence':[r for p in landing for r in p.get('runwayTableEvidence',{}).get('rows',[]) if r['runway']==runway],
            'sourceRunwayAxes':[dict(r,sha256=assessment['sha256'],page=p['pdfPage']) for p in landing for r in p.get('nativeTrackGeometry',{}).get('runwayAxes',[]) if r['runway']==runway]}
        rows.append(resolve_runway_verdict(runway,proof))
    return rows


def circuit_source_sha(path):
    return source_digest(path)


def circuit_source_indication(row):
    # The observed hand is retained as source evidence, never as a global verdict.
    return {**row,'sourceOnly':True,'verdict':'doute','verdictReason':'detecteur-en-echec','sourceRole':'unqualified-turn'}


def automatic_seed(entry):
    """Return transient selections, based on graphics and graticules only. Never mark these as reviewed."""
    import pdfplumber
    from pypdf import PdfReader
    entry=reader_parameters(entry)
    result={};audit={'sources':{},'candidateCount':0}
    if any(key in entry for key in ('procedureFile','runwayThresholds')):raise ValueError('VAC reader accepts published sources only; base crosscheck belongs to the assembler')
    for kind,source in entry['sources'].items():
        if source.get('drawingConvention') not in (None,'circuit-strokes-v1'):raise ValueError('unsupported VAC drawing convention')
        digest=circuit_source_sha(source['file'])
        if source.get('sha256') not in (None,digest):raise ValueError('automatic VAC source digest changed')
        reader=PdfReader(source['file']);pages=[];texts=[];page_failures=[];arp=None;reference_pair=None;expected_pages=len(reader.pages);trace_chars=0;trace_budget_failed=False;font_chars=0;runway_table_chars=0;native_axis_chars=0;pictogram_chars=0;published_chars=0;arrow_path_chars=0;stroke_hand_chars=0;short_dash_chars=0;return_loop_chars=0;caption_chars=0;map_observation_chars=0;source_frame_chars=0;style_role_chars=0;forward_category_chars=0;heading_caption_chars=0;endpoint_chars=0;route_legend_chars=0;convention_chars=0;drawn_model_chars=0;panel_chars=0
        auxiliary_context=None;auxiliary_context_error=None
        try:
            from vac_auxiliary_entries import context as auxiliary_source_context,MAX_CONTEXT_PAGES,MAX_CONTEXT_PAGE_CHARS,MAX_CONTEXT_CHARS
            if expected_pages>MAX_CONTEXT_PAGES:raise ValueError('auxiliary source page bound')
            context_pages=[];context_size=0
            for source_page in reader.pages:
                value=normalise(source_page.extract_text() or '')
                if len(value)>MAX_CONTEXT_PAGE_CHARS or context_size+len(value)>MAX_CONTEXT_CHARS:raise ValueError('auxiliary source text bound')
                context_size+=len(value);context_pages.append(value)
            auxiliary_context=auxiliary_source_context(context_pages,sha256=digest)
            del context_pages
        except ModuleNotFoundError as error:
            if error.name!='vac_auxiliary_entries':raise
            auxiliary_context_error='auxiliary-reader-unavailable'
        except ValueError as error:auxiliary_context_error=str(error)
        with pdfplumber.open(source['file'])as pdf:
            native_pages=len(pdf.pages)
            for n,(raw,p)in enumerate(zip(reader.pages,pdf.pages),1):
                text,records=text_records(raw,p.height)
                if len(text)>200000:
                    texts.append('');page_failures.append({'sha256':digest,'page':n,'chartKind':kind,'reason':'page-text-bound','characters':len(text)});continue
                texts.append(text)
                if arp is None:
                    from vac_reference_pair import evidence as reference_evidence
                    try:reference_pair=reference_evidence(text,sha256=digest,page=n)
                    except ValueError:
                        page_failures.append({'sha256':digest,'page':n,'chartKind':kind,'reason':'reference-pair-unread'});continue
                    arp=reference_pair['position'] if reference_pair else None
                # Decode a COPY before coordinate_records touches its page chars.
                from vac_font_labels import read as read_font_labels,merge as merge_font_labels
                font_labels={'schema':1,'sha256':digest,'page':n,'labels':[],'stats':{},'requiresReview':True,'unread':'encoded-labels-unread'}
                try:
                    if font_chars>=1000000:raise ValueError('font source evidence bound')
                    decoded=read_font_labels(p,raw.get('/Resources',{}),sha256=digest,number=n)
                    encoded_size=len(json.dumps(decoded,ensure_ascii=False,allow_nan=False,separators=(',',':')))
                    if font_chars+encoded_size>1000000:font_chars=1000000;raise ValueError('font source evidence bound')
                    font_chars+=encoded_size;font_labels=decoded
                except ValueError as error:font_labels['detail']=str(error)
                style_words={'sha256':digest,'page':n,'words':[],'stats':{}}
                try:
                    from vac_trace_roles import source_words as read_style_words
                    if re.search(r'VISUAL\s+(?:LANDING|APPROACH)|(?:ATTERRISSAGE|APPROCHE)\s+[AÀ]\s+VUE',text,re.I) and not p.images:style_words=read_style_words(p,raw.get('/Resources',{}),sha256=digest,number=n)
                except ValueError as error:style_words['detail']=str(error)
                track_words={'sha256':digest,'page':n,'words':[],'stats':{}}
                try:
                    from vac_track_words import read as read_track_words
                    if re.search(r'VISUAL\s+(?:LANDING|APPROACH)|(?:ATTERRISSAGE|APPROCHE)\s+[AÀ]\s+VUE',text,re.I) and not p.images:track_words=read_track_words(p,raw.get('/Resources',{}),sha256=digest,number=n)
                except ValueError as error:track_words['detail']=str(error)
                vertical,horizontal=ticks(p)
                from vac_graticule_labels import native_words as graticule_words_read
                graticule_words={'sha256':digest,'page':n,'words':[],'uprightOnly':True}
                try:
                    if len(vertical)>=2 and len(horizontal)>=2:graticule_words=graticule_words_read(p,raw.get('/Resources',{}),sha256=digest,page=n)
                except ValueError as error:graticule_words['detail']=str(error)
                # Only map pages carry a usable calibrated graticule; tables and profiles are not map geometry.
                said=[]
                if len(vertical)>=2 and len(horizontal)>=2:said=decoded_chars(p,raw);records.extend(coordinate_records(p,raw))
                cal=automatic_calibration(p,records,arp,said)if len(vertical)>=2 and len(horizontal)>=2 else None
                graticule_evidence={'schema':1,'sha256':digest,'page':n,'records':[],'evidence':[],'unread':[],'stats':{}}
                if cal is None and len(vertical)>=2 and len(horizontal)>=2:
                    try:
                        from vac_graticule_labels import read as read_graticule_labels
                        if graticule_words.get('detail'):raise ValueError(graticule_words['detail'])
                        graticule_evidence=read_graticule_labels(graticule_words,sha256=digest,page=n)
                        cal=automatic_calibration(p,records+graticule_evidence['records'],arp,said)
                        if cal is not None:cal={**cal,'sourceCaptionEvidence':graticule_evidence['evidence']}
                    except ValueError as error:graticule_evidence['detail']=str(error)
                panel_plan={'schema':1,'sha256':digest,'page':n,'maps':[],'unread':[],'stats':{}}
                try:
                    from vac_source_frames import calibrate_panels
                    panel_plan=calibrate_panels(p,records+graticule_evidence['records'],arp,sha256=digest,number=n)
                    if len(panel_plan['maps'])>1 and not graticule_evidence['records'] and not graticule_words.get('detail'):
                        from vac_graticule_labels import read as read_graticule_labels
                        graticule_evidence=read_graticule_labels(graticule_words,sha256=digest,page=n)
                        panel_plan=calibrate_panels(p,records+graticule_evidence['records'],arp,sha256=digest,number=n)
                    if cal and cal.get('blankBoundsPdf'):
                        panel_plan['unreadDrawings']=[{'sha256':digest,'page':n,'boundsPdf':box,'reason':'independent-calibration-unread'} for box in cal['blankBoundsPdf']]
                    panel_size=len(json.dumps(panel_plan,ensure_ascii=False,allow_nan=False,separators=(',',':')))
                    if panel_chars+panel_size>2000000:raise ValueError('map panel source output bound')
                    panel_chars+=panel_size
                except ValueError as error:panel_plan={'schema':1,'sha256':digest,'page':n,'maps':[],'unread':['map-panel-inventory-unread'],'stats':{},'detail':str(error)}
                multi_map=len(panel_plan['maps'])>1
                if panel_plan.get('detail'):cal=None
                if multi_map:cal=next((m['calibration'] for m in panel_plan['maps'] if m['calibration']),None)
                candidates=candidate_vectors(p,cal['mapBoundsPdf']if cal else None)
                circuit_records=records
                try:circuit_records=merge_font_labels(records,font_labels)
                except ValueError as error:font_labels['detail']=str(error);font_labels['unread']='encoded-labels-unread'
                from vac_runway_table import read as read_runway_table
                runway_table={'schema':1,'sha256':digest,'page':n,'header':None,'rows':[],'rejected':[],'stats':{},'requiresReview':True,'unread':['table-reader-refused']}
                try:
                    if runway_table_chars>=1000000:raise ValueError('runway table source evidence bound')
                    table=read_runway_table(circuit_records,sha256=digest,page=n)
                    encoded_size=len(json.dumps(table,ensure_ascii=False,allow_nan=False,separators=(',',':')))
                    if runway_table_chars+encoded_size>1000000:runway_table_chars=1000000;raise ValueError('runway table source evidence bound')
                    runway_table_chars+=encoded_size;runway_table=table
                except ValueError as error:runway_table['detail']=str(error)
                native=[]
                families={name:{'state':'echec','hands':[],'evidence':[]} for name in CIRCUIT_FAMILIES}
                circuit_read={'circuits':[],'unread':['circuit-unread'],'stats':{}}
                try:
                    if len(p.curves)+len(p.lines)+len(p.rects)>MAX_CIRCUIT_OBJECTS:raise ValueError('circuit page object bound')
                    native=[dict(o,ref=prefix+str(i)) for prefix,items in [('C',p.curves),('L',p.lines)] for i,o in enumerate(items)]
                    circuit_read=circuit_rows(native,circuit_records,text,entry['icao'],kind,n,digest)
                    families=circuit_family_detectors(native,circuit_records,text,circuit_read,n)
                except ValueError as error:
                    circuit_read['unread']=[str(error)]

                if circuit_read['circuits'] and families['fourche-finale']['state']=='echec':families['fourche-finale']={'state':'signe','hands':sorted({c['hand'] for c in circuit_read['circuits']}),'evidence':[{'page':n,'runway':c['runway'],'hand':c['hand'],'vectorRef':c['source']['turnRef']} for c in circuit_read['circuits']]}
                trace_geometry={'schema':TRACE_SCHEMA,'sha256':digest,'page':n,'verdict':'doute','reason':'detecteur-en-echec','complete':False,'nativeGeometryRead':False,'fragments':[],'components':[],'arrows':[],'labels':[],'rejected':[],'stats':{},'unread':['native-trace-page-unread']}
                try:
                    if len(p.curves)+len(p.lines)+len(p.rects)>MAX_CIRCUIT_OBJECTS:raise ValueError('native-page-object-bound')
                    if trace_budget_failed:raise ValueError('source-trace-output-bound')
                    traces=read_trace_geometry(native,circuit_records,text,sha256=digest,page=n,size=[p.width,p.height],kind=kind,bounds=cal['mapBoundsPdf'] if cal else None)
                    if p.images:
                        traces['reason']='page-image';traces['unread'].append('raster-image-observed')
                    chars=len(json.dumps(traces,ensure_ascii=False,allow_nan=False,separators=(',',':')))
                    if chars>TRACE_PAGE_OUTPUT_CHARS:raise ValueError('page-trace-output-bound')
                    if trace_chars+chars>MAX_SOURCE_OUTPUT_CHARS:
                        trace_budget_failed=True;raise ValueError('source-trace-output-bound')
                    trace_chars+=chars;trace_geometry=traces
                except ValueError as error:trace_geometry['detail']=str(error)
                source_frame={'schema':1,'sha256':digest,'page':n,'frames':[],'rejected':[],'stats':{},'requiresReview':True,'unread':['source-frame-not-needed' if cal else 'source-frame-unread']}
                axis_bounds=cal['mapBoundsPdf'] if cal else None
                try:
                    from vac_source_frames import read as read_source_frames,MAX_SOURCE_OUTPUT as FRAME_SOURCE_LIMIT
                    from vac_trace_geometry import LANDING
                    if axis_bounds is None and LANDING.search(text) and not p.images:
                        if source_frame_chars>=FRAME_SOURCE_LIMIT:raise ValueError('source frame evidence bound')
                        observed=read_source_frames(native+[dict(o,ref='R'+str(i)) for i,o in enumerate(p.rects)],text,sha256=digest,page=n)
                        encoded_size=len(json.dumps(observed,ensure_ascii=False,allow_nan=False,separators=(',',':')))
                        if source_frame_chars+encoded_size>FRAME_SOURCE_LIMIT:source_frame_chars=FRAME_SOURCE_LIMIT;raise ValueError('source frame evidence bound')
                        source_frame_chars+=encoded_size;source_frame=observed
                        if len(observed['frames'])==1:axis_bounds=observed['frames'][0]['boundsPdf']
                except ValueError as error:source_frame['detail']=str(error)
                from vac_runway_axes import read as read_runway_axes
                from vac_circuit_indications import read as read_native_indications
                axis_records=circuit_records
                heading_overprints={'schema':1,'sha256':digest,'page':n,'records':[],'groups':[],'stats':{},'requiresReview':True,'unread':['heading-overprints-unread']}
                try:
                    from vac_heading_overprints import read as read_heading_overprints
                    if heading_caption_chars>=MAX_HEADING_SOURCE_CHARS:raise ValueError('heading caption source bound')
                    observed=read_heading_overprints(circuit_records,sha256=digest,page=n)
                    encoded_size=len(json.dumps(observed,ensure_ascii=False,allow_nan=False,separators=(',',':')))
                    if heading_caption_chars+encoded_size>MAX_HEADING_SOURCE_CHARS:heading_caption_chars=MAX_HEADING_SOURCE_CHARS;raise ValueError('heading caption source bound')
                    heading_caption_chars+=encoded_size;heading_overprints=observed;axis_records=observed['records']
                except ValueError as error:heading_overprints['detail']=str(error)
                runway_axes={'schema':1,'sha256':digest,'page':n,'strips':[],'axes':[],'stats':{},'unread':['runway-axis-unresolved'],'requiresReview':True}
                native_indications={'schema':1,'sha256':digest,'page':n,'rows':[],'candidates':[],'rejected':[],'stats':{},'unread':['native-indications-unread'],'requiresReview':True}
                try:
                    from vac_trace_geometry import LANDING
                    if LANDING.search(text):
                        if native_axis_chars>=2000000:raise ValueError('native axis source evidence bound')
                        strip_objects=native+[dict(o,ref='R'+str(i)) for i,o in enumerate(p.rects)]
                        axes_candidate=read_runway_axes(strip_objects,circuit_records,bounds=axis_bounds,sha256=digest,page=n,table=runway_table)
                        if heading_overprints['stats'].get('merged',0):
                            retry=read_runway_axes(strip_objects,axis_records,bounds=axis_bounds,sha256=digest,page=n,table=runway_table)
                            named={tuple(a['stripRefs']) for a in axes_candidate['axes'] if len(a['runways'])==1}
                            additions=[a for a in retry['axes'] if len(a['runways'])==1 and tuple(a['stripRefs']) not in named]
                            replaced={tuple(a['stripRefs']) for a in additions}
                            merged=[a for a in axes_candidate['axes'] if tuple(a['stripRefs']) not in replaced]+additions
                            if len(merged)>64:raise ValueError('heading retry axis bound')
                            axes_candidate['axes']=merged;axes_candidate['stats']['axes']=len(merged)
                            for strip in axes_candidate['strips']:
                                if tuple(x['ref'] for x in strip['source']) in replaced:strip.pop('unread',None)
                            axes_candidate['stats']['unresolved']=sum(bool(s.get('unread')) for s in axes_candidate['strips'])
                            if merged:axes_candidate['unread']=[v for v in axes_candidate['unread'] if v!='runway-axis-unresolved']
                        indications_candidate=read_native_indications(trace_geometry,axes_candidate,icao=entry['icao'],kind=kind,existing=circuit_read['circuits'])
                        encoded_size=len(json.dumps([axes_candidate,indications_candidate],ensure_ascii=False,allow_nan=False,separators=(',',':')))
                        if native_axis_chars+encoded_size>2000000:native_axis_chars=2000000;raise ValueError('native axis source evidence bound')
                        native_axis_chars+=encoded_size;runway_axes=axes_candidate;native_indications=indications_candidate
                        circuit_read['circuits'].extend(native_indications['rows'])
                        if native_indications['rows']:circuit_read['unread']=[r for r in circuit_read['unread'] if r!='circuit-unread']
                        if 'circuits' in circuit_read['stats']:circuit_read['stats']['circuits']=len(circuit_read['circuits'])
                        if native_indications['rows']:
                            part=families['fourche-finale']
                            if part['state']=='rien':part['state']='signe'
                            part['hands']=sorted(set(part['hands'])|{r['hand'] for r in native_indications['rows']})
                            part['evidence'].extend({'page':n,'runway':r['runway'],'hand':r['hand'],'vectorRef':r['source']['turnRef']} for r in native_indications['rows'])
                except ValueError as error:native_indications['detail']=str(error)
                # Pictograms orient source fragments; they never bridge the masked gap.
                glyphs={'schema':1,'sha256':digest,'page':n,'symbols':[],'rejected':[],'stats':{},'unread':['aircraft-glyphs-unread'],'requiresReview':True}
                green={'schema':TRACE_SCHEMA,'sha256':digest,'page':n,'fragments':[],'unread':['green-tracks-unread'],'requiresReview':True}
                pictograms={'schema':1,'sha256':digest,'page':n,'observations':[],'unresolved':[],'stats':{},'verdict':'doute','reason':'detecteur-en-echec','requiresReview':True}
                try:
                    from vac_aircraft_glyphs import read as read_glyphs
                    from vac_pictogram_paths import read as read_pictogram_paths
                    if LANDING.search(text) and not p.images:
                        if pictogram_chars>=MAX_PICTOGRAM_SOURCE_CHARS:raise ValueError('pictogram source evidence bound')
                        objects=native+[dict(o,ref='R'+str(i)) for i,o in enumerate(p.rects)]
                        glyph_bounds=cal['mapBoundsPdf'] if cal else axis_bounds if axis_bounds is not None else [0,0,p.width,p.height]
                        glyph_candidate=read_glyphs(objects,sha256=digest,page=n,bounds=glyph_bounds)
                        if cal is None and axis_bounds is None:glyph_candidate['unread'].append('source-page-scope-unqualified')
                        green_candidate=read_trace_geometry(native,circuit_records,text,sha256=digest,page=n,size=[p.width,p.height],kind=kind,bounds=cal['mapBoundsPdf'] if cal else axis_bounds,ink='green')
                        direction_candidate=read_pictogram_paths(glyph_candidate,{'black':trace_geometry,'green':green_candidate},runway_axes)
                        encoded_size=len(json.dumps([glyph_candidate,green_candidate,direction_candidate],ensure_ascii=False,allow_nan=False,separators=(',',':')))
                        if pictogram_chars+encoded_size>MAX_PICTOGRAM_SOURCE_CHARS:pictogram_chars=MAX_PICTOGRAM_SOURCE_CHARS;raise ValueError('pictogram source evidence bound')
                        pictogram_chars+=encoded_size;glyphs=glyph_candidate;green=green_candidate;pictograms=direction_candidate
                except ValueError as error:pictograms['detail']=str(error)
                published_tracks={'schema':TRACE_SCHEMA,'sha256':digest,'page':n,'fragments':[],'arrows':[],'directedBends':[],'unread':['published-tracks-unread'],'requiresReview':True}
                published_turns={'schema':1,'sha256':digest,'page':n,'rows':[],'unresolved':[],'stats':{},'unread':['published-turns-unread'],'requiresReview':True}
                try:
                    from vac_published_turns import read as read_published_turns
                    if LANDING.search(text) and not p.images:
                        if published_chars>=MAX_PUBLISHED_SOURCE_CHARS:raise ValueError('published tracks source evidence bound')
                        styled=read_trace_geometry(native,circuit_records,text,sha256=digest,page=n,size=[p.width,p.height],kind=kind,bounds=cal['mapBoundsPdf'] if cal else None,styles='published')
                        turns=read_published_turns(styled,icao=entry['icao'],kind=kind,existing=circuit_read['circuits'],runway_table=runway_table)
                        if len(turns['rows'])+len(circuit_read['circuits'])>MAX_CIRCUIT_ROWS:raise ValueError('circuit page output bound')
                        encoded_size=len(json.dumps([styled,turns],ensure_ascii=False,allow_nan=False,separators=(',',':')))
                        if published_chars+encoded_size>MAX_PUBLISHED_SOURCE_CHARS:published_chars=MAX_PUBLISHED_SOURCE_CHARS;raise ValueError('published tracks source evidence bound')
                        published_chars+=encoded_size;published_tracks=styled;published_turns=turns
                        circuit_read['circuits'].extend(turns['rows'])
                        if turns['rows']:
                            circuit_read['unread']=[v for v in circuit_read['unread'] if v!='circuit-unread']
                            circuit_read['stats']['circuits']=len(circuit_read['circuits']);part=families['fourche-finale']
                            if part['state']=='rien':part['state']='signe'
                            part['hands']=sorted(set(part['hands'])|{r['hand'] for r in turns['rows']})
                            part['evidence'].extend({'page':n,'runway':r['runway'],'hand':r['hand'],'vectorRef':r['source']['turnRef']} for r in turns['rows'])
                except ValueError as error:published_turns['detail']=str(error)
                arrow_paths={'schema':1,'sha256':digest,'page':n,'rows':[],'unresolved':[],'stats':{},'requiresReview':True,'unread':['arrow-paths-unread']}
                try:
                    from vac_arrow_path_turns import read as read_arrow_paths
                    if LANDING.search(text) and not p.images:
                        if arrow_path_chars>=MAX_ARROW_PATH_SOURCE_CHARS:raise ValueError('arrow path source evidence bound')
                        directed=read_arrow_paths(published_tracks,runway_axes,icao=entry['icao'],kind=kind,existing=circuit_read['circuits'])
                        if len(directed['rows'])+len(circuit_read['circuits'])>MAX_CIRCUIT_ROWS:raise ValueError('circuit page output bound')
                        encoded_size=len(json.dumps(directed,ensure_ascii=False,allow_nan=False,separators=(',',':')))
                        if arrow_path_chars+encoded_size>MAX_ARROW_PATH_SOURCE_CHARS:arrow_path_chars=MAX_ARROW_PATH_SOURCE_CHARS;raise ValueError('arrow path source evidence bound')
                        arrow_path_chars+=encoded_size;arrow_paths=directed;circuit_read['circuits'].extend(directed['rows'])
                        if directed['rows']:
                            circuit_read['stats']['circuits']=len(circuit_read['circuits']);part=families['fourche-finale']
                            if part['state']=='rien':part['state']='signe'
                            part['hands']=sorted(set(part['hands'])|{r['hand'] for r in directed['rows']})
                            part['evidence'].extend({'page':n,'runway':r['runway'],'hand':r['hand'],'vectorRef':r['source']['turnRef']} for r in directed['rows'])
                except ValueError as error:arrow_paths['detail']=str(error)
                stroke_hands={'schema':1,'sha256':digest,'page':n,'rows':[],'unresolved':[],'stats':{},'requiresReview':True,'unread':['stroke-hand-evidence-unread']}
                try:
                    from vac_stroke_hand_evidence import read as read_stroke_hands
                    if LANDING.search(text) and not p.images:
                        if stroke_hand_chars>=MAX_ARROW_PATH_SOURCE_CHARS:raise ValueError('stroke hand source evidence bound')
                        observed=read_stroke_hands(published_tracks,icao=entry['icao'],kind=kind,runway_table=runway_table)
                        encoded_size=len(json.dumps(observed,ensure_ascii=False,allow_nan=False,separators=(',',':')))
                        if stroke_hand_chars+encoded_size>MAX_ARROW_PATH_SOURCE_CHARS:stroke_hand_chars=MAX_ARROW_PATH_SOURCE_CHARS;raise ValueError('stroke hand source evidence bound')
                        stroke_hand_chars+=encoded_size;stroke_hands=observed
                except ValueError as error:stroke_hands['detail']=str(error)
                short_tracks={'schema':TRACE_SCHEMA,'sha256':digest,'page':n,'fragments':[],'arrows':[],'directedBends':[],'unread':['short-dash-tracks-unread'],'requiresReview':True}
                short_turns={'schema':1,'sha256':digest,'page':n,'rows':[],'unresolved':[],'stats':{},'unread':['short-dash-turns-unread'],'requiresReview':True}
                try:
                    if LANDING.search(text) and not p.images:
                        if short_dash_chars>=MAX_SHORT_DASH_SOURCE_CHARS:raise ValueError('short dash source evidence bound')
                        short=read_trace_geometry(native,circuit_records,text,sha256=digest,page=n,size=[p.width,p.height],kind=kind,bounds=cal['mapBoundsPdf'] if cal else None,styles='published',stroke_family='short-dash')
                        turns=read_published_turns(short,icao=entry['icao'],kind=kind,existing=circuit_read['circuits'],runway_table=runway_table)
                        if len(turns['rows'])+len(circuit_read['circuits'])>MAX_CIRCUIT_ROWS:raise ValueError('circuit page output bound')
                        encoded_size=len(json.dumps([short,turns],ensure_ascii=False,allow_nan=False,separators=(',',':')))
                        if short_dash_chars+encoded_size>MAX_SHORT_DASH_SOURCE_CHARS:short_dash_chars=MAX_SHORT_DASH_SOURCE_CHARS;raise ValueError('short dash source evidence bound')
                        short_dash_chars+=encoded_size;short_tracks=short;short_turns=turns;circuit_read['circuits'].extend(turns['rows'])
                        if turns['rows']:
                            circuit_read['stats']['circuits']=len(circuit_read['circuits']);part=families['fourche-finale']
                            if part['state']=='rien':part['state']='signe'
                            part['hands']=sorted(set(part['hands'])|{r['hand'] for r in turns['rows']})
                            part['evidence'].extend({'page':n,'runway':r['runway'],'hand':r['hand'],'vectorRef':r['source']['turnRef']} for r in turns['rows'])
                except ValueError as error:short_turns['detail']=str(error)
                return_loops={'schema':1,'sha256':digest,'page':n,'observations':[],'unresolved':[],'stats':{},'requiresReview':True,'unread':['return-loops-unread']}
                try:
                    from vac_return_loops import read as read_return_loops
                    if re.search(r'VISUAL\s+(?:LANDING|APPROACH)|(?:ATTERRISSAGE|APPROCHE)\s+[AÀ]\s+VUE',text,re.I) and not p.images:
                        if return_loop_chars>=MAX_RETURN_LOOP_SOURCE_CHARS:raise ValueError('return loop source evidence bound')
                        loops=read_return_loops(trace_geometry,circuit_records)
                        encoded_size=len(json.dumps(loops,ensure_ascii=False,allow_nan=False,separators=(',',':')))
                        if return_loop_chars+encoded_size>MAX_RETURN_LOOP_SOURCE_CHARS:return_loop_chars=MAX_RETURN_LOOP_SOURCE_CHARS;raise ValueError('return loop source evidence bound')
                        return_loop_chars+=encoded_size;return_loops=loops
                except ValueError as error:return_loops['detail']=str(error)
                caption_turns={'schema':1,'sha256':digest,'page':n,'frame':trace_geometry.get('frame'),'rows':[],'unresolved':[],'stats':{},'requiresReview':True,'unread':['caption-interruptions-unread']}
                try:
                    from vac_caption_mask_turns import read as read_caption_turns
                    if LANDING.search(text) and not p.images:
                        if caption_chars>=MAX_CAPTION_SOURCE_CHARS:raise ValueError('caption interruption source evidence bound')
                        observed=read_caption_turns(published_tracks,runway_axes,font_labels,icao=entry['icao'],kind=kind,existing=circuit_read['circuits'])
                        if len(observed['rows'])+len(circuit_read['circuits'])>MAX_CIRCUIT_ROWS:raise ValueError('circuit page output bound')
                        encoded_size=len(json.dumps(observed,ensure_ascii=False,allow_nan=False,separators=(',',':')))
                        if caption_chars+encoded_size>MAX_CAPTION_SOURCE_CHARS:caption_chars=MAX_CAPTION_SOURCE_CHARS;raise ValueError('caption interruption source evidence bound')
                        caption_chars+=encoded_size;caption_turns=observed;circuit_read['circuits'].extend(observed['rows'])
                        if observed['rows']:
                            circuit_read['stats']['circuits']=len(circuit_read['circuits']);part=families['fourche-finale']
                            if part['state']=='rien':part['state']='signe'
                            part['hands']=sorted(set(part['hands'])|{r['hand'] for r in observed['rows']})
                            part['evidence'].extend({'page':n,'runway':r['runway'],'hand':r['hand'],'vectorRef':r['source']['turnRef']} for r in observed['rows'])
                except ValueError as error:caption_turns['detail']=str(error)
                map_observations={'schema':1,'sha256':digest,'page':n,'tracks':{},'labels':[],'complete':False,'requiresReview':True,'unread':['map-observations-unread']}
                try:
                    from vac_map_observations import read as read_map_observations,MAX_SOURCE_OUTPUT as MAP_SOURCE_LIMIT
                    if re.search(r'VISUAL\s+(?:LANDING|APPROACH)|(?:ATTERRISSAGE|APPROCHE)\s+[AÀ]\s+VUE',text,re.I) and not p.images:
                        if map_observation_chars>=MAP_SOURCE_LIMIT:raise ValueError('map observation source evidence bound')
                        observed=read_map_observations(native,circuit_records,text,sha256=digest,page=n,size=[p.width,p.height],kind=kind,bounds=cal['mapBoundsPdf'] if cal else None)
                        encoded_size=len(json.dumps(observed,ensure_ascii=False,allow_nan=False,separators=(',',':')))
                        if map_observation_chars+encoded_size>MAP_SOURCE_LIMIT:map_observation_chars=MAP_SOURCE_LIMIT;raise ValueError('map observation source evidence bound')
                        map_observation_chars+=encoded_size;map_observations=observed
                except ValueError as error:map_observations['detail']=str(error)
                endpoint_turns={'schema':1,'sha256':digest,'page':n,'rows':[],'unresolved':[],'stats':{},'requiresReview':True,'unread':['endpoint-turns-unread']}
                try:
                    from vac_endpoint_turns import read as read_endpoint_turns
                    if LANDING.search(text) and not p.images:
                        if endpoint_chars>=MAX_ENDPOINT_SOURCE_CHARS:raise ValueError('endpoint turn source bound')
                        observed=read_endpoint_turns(trace_geometry,runway_axes,icao=entry['icao'],kind=kind,existing=circuit_read['circuits'])
                        encoded_size=len(json.dumps(observed,ensure_ascii=False,allow_nan=False,separators=(',',':')))
                        if endpoint_chars+encoded_size>MAX_ENDPOINT_SOURCE_CHARS:endpoint_chars=MAX_ENDPOINT_SOURCE_CHARS;raise ValueError('endpoint turn source bound')
                        endpoint_chars+=encoded_size;endpoint_turns=observed;circuit_read['circuits'].extend(observed['rows'])
                        if observed['rows']:
                            circuit_read['stats']['circuits']=len(circuit_read['circuits']);part=families['fourche-finale']
                            if part['state']=='rien':part['state']='signe'
                            part['hands']=sorted(set(part['hands'])|{r['hand'] for r in observed['rows']})
                            part['evidence'].extend({'page':n,'runway':r['runway'],'hand':r['hand'],'vectorRef':r['source']['turnRef']} for r in observed['rows'])
                except ValueError as error:endpoint_turns['detail']=str(error)
                glider_glyphs={'schema':1,'sha256':digest,'page':n,'symbols':[],'rejected':[],'stats':{},'requiresReview':True,'unread':['glider-glyphs-unread']}
                style_roles={'schema':1,'sha256':digest,'page':n,'chartKind':kind,'rows':[],'legends':[],'unresolved':[],'stats':{},'requiresReview':True,'unread':['trace-roles-unread']}
                try:
                    from vac_glider_glyphs import read as read_gliders
                    from vac_trace_roles import read as read_style_roles,MAX_SOURCE_OUTPUT as ROLE_SOURCE_LIMIT
                    if re.search(r'VISUAL\s+(?:LANDING|APPROACH)|(?:ATTERRISSAGE|APPROCHE)\s+[AÀ]\s+VUE',text,re.I) and not p.images:
                        if style_role_chars>=ROLE_SOURCE_LIMIT:raise ValueError('trace role source evidence bound')
                        try:gs=read_gliders(native+[dict(o,ref='R'+str(i)) for i,o in enumerate(p.rects)],sha256=digest,page=n)
                        except ValueError as error:gs={**glider_glyphs,'detail':str(error)}
                        rs=read_style_roles(map_observations['tracks'],style_words,[gs,glyphs],sha256=digest,page=n,kind=kind,text=text,circuits=circuit_read['circuits'],additional_black=short_tracks if short_tracks.get('fragments') else None)
                        if gs.get('detail'):rs['unread'].append('glider-detector-unread')
                        if style_words.get('detail'):rs['unread'].append('legend-words-unread');rs['unresolved'].append({'reason':'legend-words-unread','detail':style_words['detail']})
                        encoded_size=len(json.dumps([gs,rs],ensure_ascii=False,allow_nan=False,separators=(',',':')))
                        if style_role_chars+encoded_size>ROLE_SOURCE_LIMIT:style_role_chars=ROLE_SOURCE_LIMIT;raise ValueError('trace role source evidence bound')
                        style_role_chars+=encoded_size;glider_glyphs=gs;style_roles=rs
                except ValueError as error:style_roles['detail']=str(error)
                forward_categories={'schema':1,'sha256':digest,'page':n,'chartKind':kind,'rows':[],'unresolved':[],'stats':{},'requiresReview':True,'unread':['forward-categories-unread']}
                try:
                    from vac_forward_categories import read as read_forward_categories
                    if LANDING.search(text) and not p.images:
                        if forward_category_chars>=MAX_FORWARD_SOURCE_CHARS:raise ValueError('forward category source bound')
                        observed=read_forward_categories([glider_glyphs,glyphs],style_roles,circuit_read['circuits'])
                        encoded_size=len(json.dumps(observed,ensure_ascii=False,allow_nan=False,separators=(',',':')))
                        if forward_category_chars+encoded_size>MAX_FORWARD_SOURCE_CHARS:forward_category_chars=MAX_FORWARD_SOURCE_CHARS;raise ValueError('forward category source bound')
                        forward_category_chars+=encoded_size;forward_categories=observed
                except ValueError as error:forward_categories['detail']=str(error)
                route_legends={'schema':1,'sha256':digest,'page':n,'chartKind':kind,'legends':[],'rows':[],'unresolved':[],'stats':{},'requiresReview':True,'unread':['route-legends-unread']}
                try:
                    from vac_route_legends import read as read_route_legends
                    if route_legend_chars>=MAX_ROUTE_LEGEND_SOURCE_CHARS:raise ValueError('route legend source bound')
                    observed=read_route_legends(style_roles,style_words)
                    encoded_size=len(json.dumps(observed,ensure_ascii=False,allow_nan=False,separators=(',',':')))
                    if route_legend_chars+encoded_size>MAX_ROUTE_LEGEND_SOURCE_CHARS:route_legend_chars=MAX_ROUTE_LEGEND_SOURCE_CHARS;raise ValueError('route legend source bound')
                    route_legend_chars+=encoded_size;route_legends=observed
                except ValueError as error:route_legends['detail']=str(error)
                drawing_convention={'schema':1,'sha256':digest,'page':n,'chartKind':kind,'convention':source.get('drawingConvention'),'rows':[],'unresolved':[],'stats':{},'requiresReview':True,'unread':['drawing-convention-unread']}
                try:
                    from vac_drawing_conventions import read as read_drawing_convention
                    if convention_chars>=MAX_CONVENTION_SOURCE_CHARS:raise ValueError('drawing convention source bound')
                    observed=read_drawing_convention(style_roles,circuit_read['circuits'],convention=source.get('drawingConvention'))
                    encoded_size=len(json.dumps(observed,ensure_ascii=False,allow_nan=False,separators=(',',':')))
                    if convention_chars+encoded_size>MAX_CONVENTION_SOURCE_CHARS:convention_chars=MAX_CONVENTION_SOURCE_CHARS;raise ValueError('drawing convention source bound')
                    convention_chars+=encoded_size;drawing_convention=observed
                except ValueError as error:drawing_convention['detail']=str(error)
                runway_labels=[]
                try:runway_labels=circuit_runway_labels(circuit_records)
                except ValueError as error:circuit_read['unread'].append(str(error))
                trace_model={'schema':1,'sha256':digest,'page':n,'chartKind':kind,'cycle':None,'reader':{'name':'vac_auto','version':CIRCUIT_READING,'schema':1},'traces':[],'entryIndications':[],'unresolved':[],'unread':['drawn-model-unread'],'requiresReview':True,'stats':{}}
                empty_model=trace_model
                try:
                    if LANDING.search(text) or re.search(r'VISUAL\s+APPROACH|APPROCHE\s+[AÀ]\s+VUE',text,re.I):
                        if p.images:raise ValueError('page-image')
                        trace_model=drawn_model(native,circuit_records,text,track_words,[glider_glyphs,glyphs],sha256=digest,page=n,kind=kind,size=[p.width,p.height],bounds=cal['mapBoundsPdf'] if cal else None,turns=circuit_read['circuits'],auxiliary_context=auxiliary_context if not multi_map else None,auxiliary_objects=native+[dict(o,ref='R'+str(i)) for i,o in enumerate(p.rects)],auxiliary_bounds=axis_bounds,classify_symbols=True)
                        # Same-fragment pictogram evidence supplies category, not a
                        # guessed runway or permission. Preserve conflicting evidence.
                        for entry_row in trace_model['entryIndications']:
                            refs=set(entry_row['source']['fragments']);matches=[r for r in forward_categories['rows'] if r['fragment'] in refs]
                            types=sorted({r['family'] for r in matches})
                            if len(types)==1:
                                m=entry_row['metadata']
                                if m['aircraftScope']=='explicit' and m['aircraftTypes']!=types:m['unread'].append('aircraft-category-conflict')
                                else:m.update(aircraftTypes=types,aircraftScope='explicit',aircraftBasis='trace')
                                m['aircraftEvidence'].extend({'kind':'forward-pictogram','source':r['source'],'symbolId':r['symbolId']} for r in matches)
                        if auxiliary_context_error:trace_model['unread'].append('auxiliary-context-unread');trace_model['auxiliaryContextDetail']=auxiliary_context_error
                        if track_words.get('detail'):trace_model['unread'].append('track-words-unread');trace_model['wordDetail']=track_words['detail']
                        encoded_size=len(json.dumps(trace_model,ensure_ascii=False,allow_nan=False,separators=(',',':')))
                        if drawn_model_chars+encoded_size>16000000:raise ValueError('drawn model source output bound')
                        drawn_model_chars+=encoded_size
                except ValueError as error:trace_model={**empty_model,'detail':str(error)}
                if panel_plan.get('detail'):trace_model['unread'].append('map-panel-inventory-unread')
                map_models=[];features=drawn_features(trace_model,cal,entry['icao'],kind,n)
                if multi_map:
                    try:
                        trace_model,map_models,features=map_panel_models(panel_plan,native,circuit_records,track_words,text,sha256=digest,page=n,kind=kind,size=[p.width,p.height],code=entry['icao'])
                        if auxiliary_context and auxiliary_context['reservations']:trace_model['unread'].append('auxiliary-multi-map-unread')
                        extra_size=len(json.dumps([trace_model,map_models,features],ensure_ascii=False,allow_nan=False,separators=(',',':')))
                        if drawn_model_chars+extra_size>16000000:raise ValueError('multi-map source output bound')
                        drawn_model_chars+=extra_size
                    except ValueError as error:trace_model={**empty_model,'detail':str(error)};features=[];map_models=[]
                    circuit_read['unread'].append('multiple-map-source-review')
                    for family in families.values():family['state']='echec'
                pages.append({'pdfPage':n,'widthPt':p.width,'heightPt':p.height,'text':text,'calibration':None if multi_map else cal,'calibrations':panel_plan['maps'] if multi_map else [],'mapModels':map_models,'mapPanelEvidence':panel_plan,'vectors':[(r,ink)for r,ink,obj in candidates],
                    'features':features,'traceModel':trace_model,'graticuleCaptionEvidence':graticule_evidence,
                    'calibrationStatus':'candidate'if cal else'not_resolved','circuits':circuit_read['circuits'],'circuitUnread':circuit_read['unread'],'circuitStats':circuit_read['stats'],'nativeTrackGeometry':trace_geometry,'fontLabelEvidence':font_labels,'runwayTableEvidence':runway_table,'gliderGlyphEvidence':glider_glyphs,'traceRoleEvidence':style_roles,'forwardCategoryEvidence':forward_categories,'routeLegendEvidence':route_legends,'drawingConventionEvidence':drawing_convention,'sourceFrameEvidence':source_frame,'runwayAxisEvidence':runway_axes,'headingOverprintEvidence':heading_overprints,'nativeCircuitEvidence':native_indications,'endpointTurnEvidence':endpoint_turns,'mapObservationEvidence':map_observations,'captionInterruptionEvidence':caption_turns,'shortDashTrackEvidence':short_tracks,'shortDashTurnEvidence':short_turns,'returnLoopEvidence':return_loops,'strokeHandEvidence':stroke_hands,'arrowPathEvidence':arrow_paths,'publishedTrackEvidence':published_tracks,'publishedTurnEvidence':published_turns,'aircraftGlyphEvidence':glyphs,'greenTrackEvidence':green,'pictogramDirectionEvidence':pictograms,'circuitDetectors':families,'runwayLabels':runway_labels,'nativePathCount':len(p.curves)+len(p.lines)+len(p.rects),'rasterImageCount':len(p.images)})
        audit['sources'][kind]={'pages':pages,'pageFailures':page_failures,'arp':arp,'referencePairEvidence':reference_pair,'terrainElevationFt':None,'fatoElevationFt':None,'sha256':digest,'circuits':[circuit_source_indication(row) for page in pages for row in page['circuits']]}
        first='\n'.join(texts[:2]);alt=re.search(r'ALT\s+AD\s*:\s*(\d+)',first);fato=re.search(r'ALT\s+FATO\s*:\s*(\d+)',first)
        if alt:audit['sources'][kind]['terrainElevationFt']=int(alt[1])
        if fato:audit['sources'][kind]['fatoElevationFt']=int(fato[1])
        metadata=source_metadata(source,texts)
        if metadata['sha256']!=digest:raise ValueError('VAC source changed during reading')
        audit['sources'][kind]['source']=metadata
        source_reference_points=None
        try:
            from vac_named_references import read as read_reference_points, resolve as resolve_references
            source_reference_points=read_reference_points(texts,sha256=digest,kind=kind)
        except (ValueError,ModuleNotFoundError):pass
        for page_row in pages:
            model=page_row['traceModel'];model['cycle']=metadata['cycle']
            for reference_model,reference_cal in ([(m,c['calibration']) for m,c in zip(page_row['mapModels'],page_row['calibrations'])] if page_row['mapModels'] else [(model,page_row['calibration'])]):
                references=reference_model.get('pointReferences',[])
                if references and source_reference_points is not None:
                    try:reference_model['pointReferences']=resolve_references(references,source_reference_points,reference_cal,sha256=digest,page=page_row['pdfPage'],kind=kind)
                    except ValueError:
                        for ref in references:ref['unread'].append('reference-resolution-unread')
                elif references:
                    for ref in references:ref['unread'].append('reference-point-source-unread')
            if page_row['mapModels']:model['pointReferences']=[r for m in page_row['mapModels'] for r in m.get('pointReferences',[])]
            for local_model in page_row['mapModels']:local_model['cycle']=metadata['cycle']
            for row in [*model['traces'],*model['entryIndications'],*model.get('pointReferences',[]),*model.get('cartographicSymbols',[])]:row['source']['cycle']=metadata['cycle']
            for f in page_row['features']:f['source']['cycle']=metadata['cycle']
        audit['sources'][kind]['circuitAssessment']=circuit_assessment(pages,expected_pages,native_pages,digest,metadata['cycle'])
        audit['sources'][kind]['runwayVerdicts']=circuit_runway_verdicts(pages,audit['sources'][kind]['circuitAssessment'])
        from vac_circuit_text import read as read_circuit_text
        try:audit['sources'][kind]['circuitText']=read_circuit_text([{'page':i,'text':t} for i,t in enumerate(texts,1)],sha256=digest,kind=kind)
        except ValueError as error:audit['sources'][kind]['circuitText']={'schema':1,'sha256':digest,'chartKind':kind,'verdict':'doute','rows':[],'unreadPages':[],'stats':{},'requiresReview':True,'unread':['circuit-text-unread'],'detail':str(error)}
        from vac_family_directions import read as read_family_directions
        try:audit['sources'][kind]['familyDirections']=read_family_directions(pages,sha256=digest,kind=kind)
        except ValueError as error:audit['sources'][kind]['familyDirections']={'schema':1,'sha256':digest,'chartKind':kind,'runways':[],'stats':{},'requiresReview':True,'unread':['family-directions-unread'],'detail':str(error)}
        audit['candidateCount']+=sum(len(p['features'])for p in pages)
    audit['vac']={'drawingConventionCandidates':{kind:[p['drawingConventionEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'routeLegendCandidates':{kind:[p['routeLegendEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'endpointTurnCandidates':{kind:[p['endpointTurnEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'headingOverprintCandidates':{kind:[p['headingOverprintEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'circuitTextCandidates':{kind:chart['circuitText'] for kind,chart in audit['sources'].items()},'forwardCategoryCandidates':{kind:[p['forwardCategoryEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'circuitsScope':'source-indications-not-runway-verdicts','familyDirectionCandidates':{kind:chart['familyDirections'] for kind,chart in audit['sources'].items()},'gliderGlyphCandidates':{kind:[p['gliderGlyphEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'traceRoleCandidates':{kind:[p['traceRoleEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'sourceFrameCandidates':{kind:[p['sourceFrameEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'mapObservationCandidates':{kind:[p['mapObservationEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'captionInterruptionCandidates':{kind:[p['captionInterruptionEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'shortDashTrackCandidates':{kind:[p['shortDashTrackEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'shortDashTurnCandidates':{kind:[p['shortDashTurnEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'returnLoopCandidates':{kind:[p['returnLoopEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'strokeHandCandidates':{kind:[p['strokeHandEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'arrowPathCircuitCandidates':{kind:[p['arrowPathEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'publishedTrackCandidates':{kind:[p['publishedTrackEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'publishedTurnCandidates':{kind:[p['publishedTurnEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'aircraftGlyphCandidates':{kind:[p['aircraftGlyphEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'greenTrackCandidates':{kind:[p['greenTrackEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'pictogramCircuitObservations':{kind:[p['pictogramDirectionEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'runwayAxisCandidates':{kind:[p['runwayAxisEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'nativeCircuitCandidates':{kind:[p['nativeCircuitEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'runwayTableCandidates':{kind:[p['runwayTableEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'fontLabelCandidates':{kind:[p['fontLabelEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'nativeTrackCandidates':{kind:[p['nativeTrackGeometry'] for p in chart['pages']] for kind,chart in audit['sources'].items()},'runwayVerdicts':{kind:chart['runwayVerdicts'] for kind,chart in audit['sources'].items()},'circuitAssessments':{kind:chart['circuitAssessment'] for kind,chart in audit['sources'].items()},'circuitReading':CIRCUIT_READING,'circuits':[row for chart in audit['sources'].values() for row in chart['circuits']]}
    audit['vac']['mapPanelEvidence']={kind:[p['mapPanelEvidence'] for p in chart['pages']] for kind,chart in audit['sources'].items()}
    audit['vac']['pageFailures']=[failure for chart in audit['sources'].values() for failure in chart['pageFailures']]
    audit['vac']['traceModels']={kind:[p['traceModel'] for p in chart['pages']] for kind,chart in audit['sources'].items()}
    audit['vac']['entryIndications']=[row for models in audit['vac']['traceModels'].values() for model in models for row in model['entryIndications']]
    audit['vac']['pointReferences']=[row for models in audit['vac']['traceModels'].values() for model in models for row in model.get('pointReferences',[])]
    audit['readerStamp']=reader_stamp('vac_auto',CIRCUIT_READING,[x['source'] for x in audit['sources'].values()])
    return canonical(audit)

def extract_automatic(entry):
    from vac_parser import extract_points
    entry=reader_parameters(entry)
    audit=automatic_seed(entry);code=entry['icao'];a={'schema':2,'ad':code,'status':'candidate','label':'Extraction automatique, à relire',
        'analysis':{'status':'calculé','scope':'none','notes':['Sélections automatiques candidates ; pistes, sens et conditions non validés.']},
        'source':entry['sources'].get('VAC')or next(iter(entry['sources'].values())),'generatedAt':None,'points':[],'routes':[],'notes':[],
        'vac':{'schemaVersion':'1.0','sources':copy.deepcopy(entry['sources']),'charts':{},'circuits':[],'circuitCandidates':[],'terrainElevationFt':None,'fatoElevationFt':None,
            'extractionMode':'automatic_candidates','circuitReading':CIRCUIT_READING,'drawingConventionCandidates':copy.deepcopy(audit['vac']['drawingConventionCandidates']),'routeLegendCandidates':copy.deepcopy(audit['vac']['routeLegendCandidates']),'endpointTurnCandidates':copy.deepcopy(audit['vac']['endpointTurnCandidates']),'headingOverprintCandidates':copy.deepcopy(audit['vac']['headingOverprintCandidates']),'circuitTextCandidates':copy.deepcopy(audit['vac']['circuitTextCandidates']),'forwardCategoryCandidates':copy.deepcopy(audit['vac']['forwardCategoryCandidates']),'circuitsScope':audit['vac']['circuitsScope'],'familyDirectionCandidates':copy.deepcopy(audit['vac']['familyDirectionCandidates']),'gliderGlyphCandidates':copy.deepcopy(audit['vac']['gliderGlyphCandidates']),'traceRoleCandidates':copy.deepcopy(audit['vac']['traceRoleCandidates']),'sourceFrameCandidates':copy.deepcopy(audit['vac']['sourceFrameCandidates']),'mapObservationCandidates':copy.deepcopy(audit['vac']['mapObservationCandidates']),'captionInterruptionCandidates':copy.deepcopy(audit['vac']['captionInterruptionCandidates']),'shortDashTrackCandidates':copy.deepcopy(audit['vac']['shortDashTrackCandidates']),'shortDashTurnCandidates':copy.deepcopy(audit['vac']['shortDashTurnCandidates']),'returnLoopCandidates':copy.deepcopy(audit['vac']['returnLoopCandidates']),'strokeHandCandidates':copy.deepcopy(audit['vac']['strokeHandCandidates']),'arrowPathCircuitCandidates':copy.deepcopy(audit['vac']['arrowPathCircuitCandidates']),'publishedTrackCandidates':copy.deepcopy(audit['vac']['publishedTrackCandidates']),'publishedTurnCandidates':copy.deepcopy(audit['vac']['publishedTurnCandidates']),'aircraftGlyphCandidates':copy.deepcopy(audit['vac']['aircraftGlyphCandidates']),'greenTrackCandidates':copy.deepcopy(audit['vac']['greenTrackCandidates']),'pictogramCircuitObservations':copy.deepcopy(audit['vac']['pictogramCircuitObservations']),'runwayAxisCandidates':copy.deepcopy(audit['vac']['runwayAxisCandidates']),'nativeCircuitCandidates':copy.deepcopy(audit['vac']['nativeCircuitCandidates']),'runwayTableCandidates':copy.deepcopy(audit['vac']['runwayTableCandidates']),'fontLabelCandidates':copy.deepcopy(audit['vac']['fontLabelCandidates']),'nativeTrackCandidates':copy.deepcopy(audit['vac']['nativeTrackCandidates']),'circuitAssessments':copy.deepcopy(audit['vac']['circuitAssessments']),'runwayVerdicts':copy.deepcopy(audit['vac']['runwayVerdicts']),'corrections':{'applied':0,'stale':[]},'quality':{'reviewRequired':True,'unresolvedMapPages':[]}}}
    for kind,chart in audit['sources'].items():
        source=copy.deepcopy(chart['source']);pages=[]
        a['vac']['sources'][kind]=source
        a['vac']['circuits'].extend(copy.deepcopy(chart['circuits']))
        # Some heliports have an AIP data chapter alongside their graphic VAC.
        # Its page numbers belong to that supplemental file, never to the map.
        if entry['sources'][kind].get('supplements'):
            from pypdf import PdfReader
            extras=[]
            for extra in entry['sources'][kind]['supplements']:
                metadata=source_metadata(extra);extra_texts=[]
                extra_pdf=PdfReader(extra['file'])
                if len(extra_pdf.pages)>MAX_CIRCUIT_ASSESSMENT_PAGES:raise ValueError('supplementary VAC page bound')
                for number,raw in enumerate(extra_pdf.pages,1):
                    extra_texts.append(normalise(raw.extract_text()or''))
                    a['notes'].append({'chartKind':kind,'page':number,'title':extra['name']+' · p.'+str(number),
                        'sourceSupplement':True,'sourceFile':extra['file'],'sha256':metadata['sha256'],'text':extra_texts[-1]})
                after=source_metadata(extra,extra_texts)
                if after['sha256']!=metadata['sha256']:raise ValueError('supplementary VAC changed during reading')
                extras.append(after)
            source['supplements']=extras
        texts=['']*chart['circuitAssessment']['expectedPages']
        for source_page in chart['pages']:texts[source_page['pdfPage']-1]=source_page['text']
        reporting={}
        for number,text in enumerate(texts,1):
            try:read_points=extract_points([text],code,kind,sha256=source['sha256'])
            except ValueError:
                audit['vac']['pageFailures'].append({'sha256':source['sha256'],'page':number,'chartKind':kind,'reason':'report-points-unread'})
                continue
            for observed in read_points:
                observed['page']=observed['pdfPage']=number;reporting[observed['code']]=observed
        a['points'].extend(reporting.values())
        if chart['terrainElevationFt']is not None:a['vac']['terrainElevationFt']=chart['terrainElevationFt']
        if chart['fatoElevationFt']is not None:a['vac']['fatoElevationFt']=chart['fatoElevationFt']
        if chart['arp']:a['vac'].setdefault('referencePoints',{})[kind]=chart['arp']
        if chart.get('referencePairEvidence'):a['vac'].setdefault('referencePairEvidence',{})[kind]=copy.deepcopy(chart['referencePairEvidence'])
        for p in chart['pages']:
            a['notes'].append({'chartKind':kind,'page':p['pdfPage'],'title':kind+' · p.'+str(p['pdfPage']),'text':p['text']})
            for m in re.finditer(r'(?<!\d)(\d{3,5})\s*\(\s*(\d{2,5})\s*\)',p['text']):
                alt,hgt=map(int,m.groups())
                if 100<=alt<=20000 and 50<=hgt<=10000:
                    feet=bool(re.search(r'ALT\s*/\s*HGT\s*[:=]\s*(?:FT|FEET)\b',p['text'],re.I))
                    from vac_track_metadata import pair_values
                    altitude,height,unread=pair_values(alt,hgt,feet)
                    a['vac']['circuitCandidates'].append({'chartKind':kind,'pdfPage':p['pdfPage'],'page':p['pdfPage'],'sha256':source['sha256'],'altitudeFt':altitude,'heightFt':height,'runways':None,'hand':None,'sourceText':m[0],'status':'unassigned_candidate','unread':['numeric-label-role-unqualified']+unread})
            if (p['calibration'] or any(m.get('calibration') for m in p.get('calibrations',[]))) and not p['traceModel'].get('detail'):
                for f in p['features']:f['sourceSha256']=source['sha256']
                pages.append({'pdfPage':p['pdfPage'],'widthPt':p['widthPt'],'heightPt':p['heightPt'],'calibration':p['calibration'],
                    'image':f'{kind}-{code}-{p["pdfPage"]}.png','features':p['features'],'traceModel':p['traceModel'],'calibrations':p.get('calibrations',[]),'mapModels':p.get('mapModels',[])})
            elif p['vectors']:a['vac']['quality']['unresolvedMapPages'].append({'chartKind':kind,'pdfPage':p['pdfPage'],'rawVectorCount':len(p['vectors']),'reason':'Graticule non résolu ; géométrie non positionnée.'})
        a['vac']['quality'].setdefault('circuitUnread',[]).extend({'chartKind':kind,'page':p['pdfPage'],'reasons':p['circuitUnread']} for p in chart['pages'] if p['circuitUnread'])
        a['vac']['charts'][kind]={'status':'automatic_candidate','source':source,'pages':pages,'notes':['Tracés détectés par couleur et épaisseur ; identité et restrictions à contrôler.'],'displayColor':'#181818'if kind=='VAC'else'#009c48'}
    a['vac']['mapPanelEvidence']=copy.deepcopy(audit['vac']['mapPanelEvidence'])
    a['vac']['pageFailures']=copy.deepcopy(audit['vac']['pageFailures'])
    a['vac']['quality']['unreadPages']=copy.deepcopy(audit['vac']['pageFailures'])
    a['vac']['traceModels']=copy.deepcopy(audit['vac']['traceModels'])
    a['vac']['entryIndications']=copy.deepcopy(audit['vac']['entryIndications'])
    a['vac']['pointReferences']=copy.deepcopy(audit['vac']['pointReferences'])
    a['source']=a['vac']['sources'].get('VAC') or next(iter(a['vac']['sources'].values()))
    all_sources=[s for source in a['vac']['sources'].values() for s in [source,*source.get('supplements',[])]]
    a['readerStamp']=reader_stamp('vac_auto',CIRCUIT_READING,all_sources)
    sync_routes(a)
    return canonical(a)
