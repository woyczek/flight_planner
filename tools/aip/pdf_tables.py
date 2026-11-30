"""Pure page-text interpretation shared by three RNAV PDF layout families.

Extraction belongs to pdf_guard. No reader opens a file, starts a process, names
an output, or chooses code from a source identity. All regex inputs are bounded
normalised lines; multi-line fields use bounded windows, never page patterns.
"""
import math
import re
from aip.common import Refusal, lines_of, MAX_NM
import eaip_annexe15 as core

HEAD = re.compile(r'ENR (3\.[123])(?: ([A-Z]{1,2}[0-9]{1,4}[A-Z]?))? - ([0-9]{1,3})\Z',re.A)
ROUTE = re.compile(r'[A-Z]{1,2}[0-9]{1,4}[A-Z]?\Z',re.A)
SPEC = re.compile(r'\((?:RNAV|RNP) [0-9]{1,2}(?:\.[0-9])?\)\Z',re.A)
FIX = re.compile(r'[A-Z]{5}\Z',re.A)
BEACON = re.compile(r'[A-Z0-9]{2,5}\Z',re.A)
COMPACT = re.compile(r'([0-9]{6}(?:\.[0-9]{1,3})?[NS]) ([0-9]{7}(?:\.[0-9]{1,3})?[EW])\Z',re.A)
SYMBOL = re.compile(r"([0-9]{2})°([0-9]{2})'([0-9]{2})''([NS]) ([0-9]{3})°([0-9]{2})'([0-9]{2})''([EW])\Z",re.A)
TRACK_SINGLE = re.compile(r'([0-9]{3})°(?: ?([0-9]{1,4}(?:\.[0-9]{1,2})?)(?: (.{0,300}))?)?\Z',re.A)
NUMBER = re.compile(r'[0-9]{1,4}(?:\.[0-9]{1,2})?\Z',re.A)
TRACK_PAIR = re.compile(r'([0-9]{3}|-)°? ?/ ?([0-9]{3}|-)°?(?: ?([0-9]{1,4}(?:\.[0-9]{1,2})?)(?: (.{0,300}))?)?\Z',re.A)
TRACK_SPACED = re.compile(r'([0-9]{3})°(?: ([0-9]{3})°)? ([0-9]{1,4}(?:\.[0-9]{1,2})?) NM(?: (.{0,300}))?\Z',re.A)
LEVEL = r'(?:FL ?[0-9]{2,3}|[0-9]{3,5} (?:FT|ft)(?: (?:AMSL|MSL))?|UNL|SFC|GND)'
BAND = re.compile('('+LEVEL+') ?('+LEVEL+')(?: (.{0,300}))?'+r'\Z',re.A)
DATE = re.compile(r'(?:AIRAC )?([0-9]{2}) ([A-Z]{3}) ([0-9]{2}|20[0-9]{2})\Z',re.A)
AMDT_SLASH = re.compile(r'(?:AIRAC )?AMDT ([0-9]{1,3})/([0-9]{2}|20[0-9]{2})\Z',re.A)
AMDT_SPACE = re.compile(r'(?:REISSUE )?(?:AIRAC )?AMDT ([0-9]{3}) (20[0-9]{2})\Z',re.A)
AMDT_SYMBOL_REVERSE = re.compile(r'\((A?[0-9]{2}/[0-9]{2})\) [^()]{1,150}\Z',re.A)
AMDT_SYMBOL = re.compile(r'[^()]{1,150}\((A?[0-9]{2}/[0-9]{2})\)\Z',re.A)


def window(lines,start,count):
    """Join a small field only if the whole normalised field fits MAX_LINE."""
    value=' '.join(lines[start:start+count])
    return value if len(value)<=400 else ''


def identify(texts,profile,style,max_pages):
    """Identify printed ownership, part, page order and every page amendment."""
    if not isinstance(texts,(list,tuple)) or not texts or any(not isinstance(t,str) for t in texts):raise Refusal('not-enr','no readable pages')
    if len(texts)>max_pages or any(len(t)>200000 for t in texts):raise Refusal('too-many-pages','page bounds exceeded')
    amendments=[];part=None
    for page,raw in enumerate(texts,1):
        lines=lines_of(raw);header=' '.join(lines[:8])
        if str(profile['country']).casefold() not in header.casefold() or 'aip' not in header.casefold() or str(profile['publisher']).casefold() not in header.casefold():raise Refusal('not-enr','printed country or publisher differs')
        headings=[]
        for line in lines[:8]:
            before,separator,tail=line.partition('ENR ')
            found=HEAD.fullmatch(('ENR '+tail).partition(' AIP ')[0]) if separator else None
            if found:headings.append(found)
        if len(headings)!=1:raise Refusal('not-enr','missing or ambiguous ENR heading')
        head=headings[0]
        if part and part!=head[1] or style!='symbol' and int(head[3])!=page:raise Refusal('not-enr','part or page sequence differs')
        part=head[1];date=None;amdt=None
        for line in (lines[:8] if style=='symbol' else lines[-10:]):
            date_line=line.partition('AIRAC effective date ')[2] if 'AIRAC effective date ' in line else line
            candidate=DATE.fullmatch(date_line.partition(' AIP ')[0])
            if candidate:
                year=int(candidate[3]);year=year+2000 if year<100 else year
                date=core.date_of(candidate[1],candidate[2],year)
            match=(AMDT_SYMBOL.fullmatch(line) or AMDT_SYMBOL_REVERSE.fullmatch(line)) if style=='symbol' else (AMDT_SPACE if style=='spaced' else AMDT_SLASH).fullmatch(('AMDT '+line.partition('AMDT ')[2]) if style=='spaced' and 'AMDT ' in line else line)
            if match:
                if style=='symbol':amdt=match[1]
                else:amdt=match[1].zfill(3)+'/'+str(int(match[2])+2000 if int(match[2])<100 else int(match[2]))
        if not date or not amdt or (profile.get('layout') or {}).get('consistentAmendmentYear') and date[:4]!=(('20'+amdt[-2:]) if style=='symbol' else amdt[-4:]):raise Refusal('no-amendment','page amendment or date unreadable')
        amendments.append({'page':page,'route':head[2],'sequence':int(head[3]),'date':date,'amdt':amdt})
    latest=max(amendments,key=lambda a:(a['date'],a['amdt']))
    return {'part':part,'pages':len(texts),'amendments':amendments,'latest':{k:latest[k] for k in ('date','amdt')}}


def nm(a,b):
    """Compute the geodesic check independently of source bearings."""
    p,q=math.radians(a['lat']),math.radians(b['lat'])
    v=math.sin((q-p)/2)**2+math.cos(p)*math.cos(q)*math.sin(math.radians(b['lon']-a['lon'])/2)**2
    return 3440.065*2*math.asin(min(1,math.sqrt(max(0,v))))


def identity(name):
    """Read a fix or an explicit beacon code, never a nearby label."""
    if name.endswith('(FIR BDRY)'):name=name[:-10].strip()
    if name.endswith('(UIR BDRY)'):name=name[:-10].strip()
    if name.endswith('(FIR/UIR BDRY)'):name=name[:-14].strip()
    if FIX.fullmatch(name):return name
    if name.endswith(')'):
        prefix,separator,code=name[:-1].rpartition('(')
    elif name.endswith("'"):
        prefix,separator,code=name[:-1].rpartition("'")
    else:return None
    types=('VOR','DVOR','DME','NDB','VORTAC')
    return code if separator and BEACON.fullmatch(code) and any(t in prefix.split() or t+'/' in prefix for t in types) else None


def position(ident,lat_text,lon_text,bounds,remarks=''):
    """Accept finite DMS endpoints only inside the profile window."""
    lat,lon=core.dms(lat_text),core.dms(lon_text)
    if not ident or lat is None or lon is None or not bounds[0]<=lat<=bounds[1] or not bounds[2]<=lon<=bounds[3]:return None
    return {'id':ident,'lat':lat,'lon':lon,'remarks':remarks}


def compact_point(lines,index,bounds):
    """Read the name immediately before one compact coordinate row."""
    match=COMPACT.fullmatch(lines[index])
    if not match:return None
    name=lines[index-1] if index else '';ident=identity(name)
    if ident is None and index>=2:ident=identity(window(lines,index-2,2))
    return position(ident,match[1],match[2],bounds,'FIR BDRY' if 'FIR BDRY' in name else '')


def block_point(lines,bounds,style):
    """Read a wrapped symbolic/spaced point in at most six bounded lines."""
    for end in range(1,min(6,len(lines))+1):
        value=window(lines,0,end)
        if not value:continue
        if style=='symbol':
            match=SYMBOL.fullmatch(lines[end-1])
            if not match:continue
            name=window(lines,0,end-1);ident=identity(name);g=match.groups()
            return position(ident,''.join(g[:4]),''.join(g[4:]),bounds),end
        fields=value.split()
        if len(fields)<9:continue
        tail=fields[-8:];name=' '.join(fields[:-8])
        if tail[3] not in ('N','S') or tail[7] not in ('E','W'):continue
        if any(not NUMBER.fullmatch(tail[n]) for n in (0,1,2,4,5,6)):continue
        lat=tail[0].zfill(2)+tail[1].zfill(2)+tail[2].zfill(2)+tail[3]
        lon=tail[4].zfill(3)+tail[5].zfill(2)+tail[6].zfill(2)+tail[7]
        return position(identity(name),lat,lon,bounds,'FIR BDRY' if 'BDRY' in name else ''),end
    return None,0


def track_at(lines,index,style):
    """Decode a leg's own printed track/distance without borrowing a neighbour."""
    if style=='spaced':
        match=TRACK_SPACED.fullmatch(lines[index]);consumed=1
        if not match and index+1<len(lines):
            match=TRACK_SPACED.fullmatch(window(lines,index,2));consumed=2
        if not match:return None
        tracks=[int(x) for x in match.groups()[:2] if x is not None];distance=float(match[3]);tail=match[4] or ''
    else:
        own=lines[index]
        if style=='compact' and '°' in own:own=own[max(0,own.find('°')-3):]
        match=TRACK_PAIR.fullmatch(own);single=False;consumed=1
        if not match and style=='compact':match=TRACK_SINGLE.fullmatch(own);single=bool(match)
        if not match:return None
        distance_group=2 if single else 3
        if match[distance_group] is None and index+1<len(lines):
            match=(TRACK_SINGLE if single else TRACK_PAIR).fullmatch((own+' '+lines[index+1]) if len(own)+len(lines[index+1])<400 else '');consumed=2
        if not match or match[distance_group] is None:return None
        tracks=[int(match[1])] if single else [int(x) for x in match.groups()[:2] if x!='-']
        distance=float(match[distance_group]);tail=match[distance_group+1] or ''
    if not tracks or any(t>360 for t in tracks) or not 0<distance<=MAX_NM:return None
    return {'nm':distance,'trk':tracks[0],'magTracks':tracks},consumed,tail


def band(lines):
    """Read an upper/lower pair; never replace an unread level by a minimum FL."""
    for count in (1,2,3):
        value=window(lines,0,count);match=BAND.fullmatch(value) if value else None
        if match:
            upper,lower=(core.level_ft(x.upper().replace('AMSL','').replace('MSL','').strip()) for x in match.groups()[:2])
            if upper is not None and lower is not None and lower<=upper:return lower,upper
    return None


def named_level(lines,label):
    """Read an explicitly named MEA/MOCA without constructing a pattern."""
    for value in lines:
        before,separator,tail=value.partition(label)
        if not separator:continue
        tail=tail.lstrip(' =');tokens=tail.split()
        for count in (1,2,3):
            candidate=' '.join(tokens[:count]).upper()
            level=core.level_ft(candidate)
            if level is not None:return level
    return None


def remember(points,conflicts,point):
    """Drop every conflicting identity rather than retaining one location."""
    if point is None:return
    old=points.get(point['id'])
    if old and (old['lat'],old['lon'])!=(point['lat'],point['lon']):conflicts.add(point['id'])
    elif not old:points[point['id']]=point


def valid_leg(a,b,leg):
    """Require consecutive valid points and agreement with the printed distance."""
    return a is not None and b is not None and a['id']!=b['id'] and abs(nm(a,b)-leg['nm'])<=max(.25,leg['nm']*.02)


def route_starts(lines):
    """Locate route declarations by their own designator and navigation specification."""
    return [i for i in range(len(lines)-1) if ROUTE.fullmatch(lines[i]) and SPEC.fullmatch(lines[i+1])]


def read_compact(texts,layout):
    """Read grouped compact coordinates and leg lists, requiring their exact count."""
    points={};conflicts=set();segments=[];unjoined=0
    for page,text in enumerate(texts,1):
        lines=lines_of(text);starts=route_starts(lines)
        for n,start in enumerate(starts):
            stop=starts[n+1] if n+1<len(starts) else len(lines);block=lines[start:stop];route=block[0]
            pts=[compact_point(block,i,layout['bounds']) for i,line in enumerate(block) if COMPACT.fullmatch(line)]
            for point in pts:remember(points,conflicts,point)
            legs=[];index=0
            while index<len(block):
                found=track_at(block,index,'compact')
                if found:legs.append((index,*found));index+=found[1]
                else:index+=1
            if len(pts)<2 or len(legs)!=len(pts)-1 or not any(l.startswith('Total DIST:') for l in block):unjoined+=max(1,len(pts)-1);continue
            for i,(at,leg,consumed,tail) in enumerate(legs):
                a,b=pts[i:i+2]
                if not valid_leg(a,b,leg):unjoined+=1;continue
                end=legs[i+1][0] if i+1<len(legs) else len(block)
                limits=band(([tail] if tail else [])+block[at+consumed:end])
                lo,up=limits or (None,None)
                segments.append(dict(leg,route=route,a=a,b=b,lower=lo,upper=up,page=page))
    return finish(points,conflicts,segments,unjoined)


def marked_events(lines,style,bounds,page):
    """Keep every reporting marker as a barrier, including an unreadable point."""
    starts=[i for i,line in enumerate(lines) if (style=='symbol' and line[0] in '▲∆Δ') or (style=='spaced' and line.split()[0] in ('R','C'))]
    events=[]
    for n,start in enumerate(starts):
        end=starts[n+1] if n+1<len(starts) else len(lines)
        block=[lines[start][1:].strip(),*lines[start+1:end]]
        block=[line for line in block if line]
        point,consumed=block_point(block,bounds,style)
        events.append((point,block[consumed:],page))
    return events


def read_spaced(texts,layout):
    """Read marker/coordinate rows without joining through unreadable events."""
    points={};conflicts=set();segments=[];unjoined=0
    for page,text in enumerate(texts,1):
        lines=lines_of(text);starts=route_starts(lines)
        if len(starts)!=1:continue
        route=lines[starts[0]];events=marked_events(lines[starts[0]+2:],'spaced',layout['bounds'],page)
        for point,row,event_page in events:remember(points,conflicts,point)
        for (a,row,event_page),(b,next_row,end_page) in zip(events,events[1:]):
            found=track_at(row,0,'spaced') if row else None
            if not found or not valid_leg(a,b,found[0]):unjoined+=1;continue
            leg,consumed,tail=found;lo,up=band(([tail] if tail else [])+row[consumed:]) or (None,None)
            segments.append(dict(leg,route=route,a=a,b=b,lower=lo,upper=up,page=page,mea=named_level(row,'MEA'),moca=named_level(row,'MOCA')))
    return finish(points,conflicts,segments,unjoined)


def read_symbol(texts,layout,info):
    """Continue only adjacent same-route pages, inheriting limits only when declared."""
    points={};conflicts=set();segments=[];unjoined=0;groups=[];current=None
    for text,meta in zip(texts,info['amendments']):
        route=meta['route'];lines=lines_of(text)
        marker=next((i for i,line in enumerate(lines) if line==layout.get('bodyHeader','1 2 3 4 5 6')),None)
        if not route or marker is None:current=None;continue
        if current is None or current['route']!=route or meta['sequence']!=current['sequence']+1:
            current={'route':route,'sequence':meta['sequence'],'events':[],'valid':meta['sequence']==1};groups.append(current)
            current['valid']=current['valid'] and len(lines)>marker+2 and lines[marker+1]==route and bool(SPEC.fullmatch(lines[marker+2]))
        current['sequence']=meta['sequence'];current['events']+=marked_events(lines[marker+1:],'symbol',layout['bounds'],meta['page'])
    inherit=bool(layout.get('inheritLimits'))
    if inherit:
        first=[lines_of(t) for t in texts[:2]]      # cut ONCE: a page of 100 000 short lines was cut again at every line (quadratic, Sécurisation)
        def printed(lines,i):
            text=window(lines,i,3);return 'When data are missing' in text and 'last' in text and 'reported values' in text
        if not any(printed(lines,i) for lines in first for i in range(len(lines))):raise Refusal('not-enr','printed numeric inheritance rule absent')
    for group in groups:
        if not group['valid']:unjoined+=max(1,len(group['events'])-1);continue
        inherited=None
        for point,row,page in group['events']:remember(points,conflicts,point)
        for (a,row,page),(b,next_row,end_page) in zip(group['events'],group['events'][1:]):
            found=[(i,track_at(row,i,'symbol')) for i in range(len(row))]
            found=[(i,value) for i,value in found if value is not None]
            if len(found)!=1 or not valid_leg(a,b,found[0][1][0]) or any('NOTE REMARKS' in line for line in row):inherited=None;unjoined+=1;continue
            index,(leg,consumed,tail)=found[0];remaining=([tail] if tail else [])+row[index+consumed:]
            limits=band(remaining)
            if limits is not None or remaining and remaining[0].startswith(('FL','UNL','SFC','GND')):inherited=limits
            lo,up=limits or (inherited if inherit and inherited is not None else (None,None))
            segments.append(dict(leg,route=group['route'],a=a,b=b,lower=lo,upper=up,page=page,_endPage=end_page))
    return finish(points,conflicts,segments,unjoined)


def finish(points,conflicts,segments,unjoined):
    """Remove all conflicting positions and their incident edges after the scan."""
    for ident in conflicts:points.pop(ident,None)
    kept=[s for s in segments if s['a']['id'] not in conflicts and s['b']['id'] not in conflicts]
    return {'points':list(points.values()),'segments':kept,'stats':{'unjoined':unjoined+len(segments)-len(kept),'conflicting_points':len(conflicts)}}


def read(texts,profile,style,max_pages,native=None):
    """Read one layout family, preserving unread directions for the mandatory writer gate."""
    info=identify(texts,profile,style,max_pages);layout=profile.get('layout') or {};box=layout.get('bounds')
    if not isinstance(box,list) or len(box)!=4 or any(type(v) is not int for v in box) or not -90<=box[0]<box[1]<=90 or not -180<=box[2]<box[3]<=180:raise Refusal('bad-values','invalid layout bounds')
    if info['part'] not in layout.get('parts',['3.2']):raise Refusal('not-routes','the printed ENR part is not a route source')
    got=read_compact(texts,layout) if style=='compact' else read_spaced(texts,layout) if style=='spaced' else read_symbol(texts,layout,info)
    from aip.native_columns import enrich
    known=enrich(got['segments'],native,layout,texts)
    got['stats'].update(direction_read=known,direction_unknown=len(got['segments'])-known)
    got['extra']=('nm','trk','page','magTracks','mea','moca','dir','levelDirections','directionFloors','directionBands','directionEvidence')
    for segment in got['segments']:
        for key in got['extra']:segment.setdefault(key,None)
    return got
