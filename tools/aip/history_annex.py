"""Pure visible-history variant of the shared numbered Annex family.
READS: supplied original HTML member texts, byte provenance and declarations.
WRITES: none; returns source facts for data/sia/<zone>/<filename>.geojson assembly.
No IO, network, base, preceding output, clock or publisher dispatch.
"""
import re
from datetime import date
from aip.paired_cover import authority_statement
from aip.common import Refusal, lines_of
from aip import numbered_annex as N
from aip.notice_text import visible_notice, NoticeText
from aip.package import feed_bounded
import eaip_annexe15 as core

MAX_CELL=N.MAX_CELL
MAX_CONTEXT=N.MAX_CONTEXT
MAX_JSON=N.MAX_JSON
MAX_EDITIONS=64
TITLE=re.compile(r'([A-Z]{1,2}[0-9]{1,4}[A-Z]?) *\((?:RNAV|RNP)(?: *[1-9][0-9]?)?(?: from [A-Z][A-Z0-9]{1,5} to [A-Z][A-Z0-9]{1,5})?\)')
direction=N.direction
cells=N.cells
shape=N.shape
HEADER=N.ROUTE_HEADER[:]
HEADER[3]='Upper Limit Lower Limit Airspace Classification'
HEADER[5]='Navigation Accuracy'
POINT_HEADER=['Name-code designator','Co-ordinates','ATS route or other route','Remark']
COURSE=re.compile(r'([0-9]{1,3})°(?: / ([0-9]{1,3})°)? ([0-9]{1,4}(?:[.][0-9]{1,2})?) NM')
JOINED=re.compile(r'([A-Z][A-Z0-9]{1,5})([0-9]{6}(?:[.][0-9]{1,6})?[NS] +[0-9]{7}(?:[.][0-9]{1,6})?[EW])')


def fail(reason,text):raise Refusal(reason,text)


class Capture(N.Capture):
    def handle_starttag(self,tag,attrs):
        if len(attrs)>24 or len({k for k,v in attrs})!=len(attrs):fail('bad-values','history attributes unread')
        d=dict(attrs)
        if 'class'in d and d['class']is None:fail('bad-values','history empty class value')
        hidden=tag in ('del','s','strike') or 'hidden' in d or any('deleted' in c.lower() for c in (d.get('class')or'').split()) or bool(re.search(r'(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden)\b',d.get('style')or'',re.I))
        if hidden:attrs=[(k,v)for k,v in attrs if k!='class']+[('class','deleted')]
        if tag in ('td','th') and self.row is not None and self.target and self.depth==self.target['depth'] and len(self.row['cells'])>=64:fail('too-many-objects','history row cell bound')
        super().handle_starttag(tag,attrs)
        if hidden and self.row is not None:
            if self.cell is not None:self.cell['unqualified']=True
            else:self.row['unqualified']=True


def tables(source,points=False):
    out=[]
    for t in Capture(source).tables:
        live=t['rows'];head=POINT_HEADER if points else HEADER;spans=[1]*4 if points else [2,1,1,1,2,1,1]
        if not live or live[0]['deleted'] or any(c.get('unqualified')for c in live[0]['cells']) or N.cells(live[0])!=head or not N.shape(live[0],spans):fail('not-routes','history numbered header differs')
        start=1 if points else 2
        if not points and (len(live)<2 or live[1]['deleted'] or N.cells(live[1])!=list(map(str,range(1,8))) or not N.shape(live[1],spans)):fail('not-routes','history numbered column sequence differs')
        for row in live[start:]:
            if row.get('unqualified') or any(c.get('unqualified')for c in row['cells']):row['unqualified']=True
        out.append({**t,'rows':live[start:]})
    if not out:fail('no-routes','no history numbered table')
    return out


def kind(row):
    if row.get('unqualified'):return None
    v=N.cells(row)
    if len(v)==1 and TITLE.fullmatch(v[0]) and N.shape(row,[9]):return '1'
    return '3' if len(v)==8 and N.shape(row,[2]+[1]*7) and not v[0] else '2' if len(v)==8 and N.shape(row,[2]+[1]*7) else None


def band(text):
    return N.band(re.sub(r'\bft\b','FT',re.sub(r'([0-9])(?=[Ff][Tt](?: |$))',r'\1 ',text)))


def point(text,bounds):
    m=JOINED.fullmatch(text)
    return N.point(m[1]+' '+m[2] if m else text,bounds)


def distance(values):
    if values[2]:return None
    m=COURSE.fullmatch(values[1])
    if not m or any(int(v)>360 for v in m.groups()[:2]if v is not None):return None
    return float(m[3])


class Links(NoticeText):
    def __init__(self,source):
        super().__init__();self.links=set();self.count=0
        visible_notice(source)
        feed_bounded(self,source);self.close()
    def handle_starttag(self,tag,attrs):
        # Menu CSS collapses whole ENR groups. Link membership is not a
        # visible data assertion; explicit hidden/deleted elements still exclude it.
        super().handle_starttag(tag,[(k,v)for k,v in attrs if k!='style'])
        if tag=='a':
            self.count+=1
            if self.count>10000:fail('too-many-objects','history menu link bound')
            link=dict(attrs).get('href')
            if not self.stack[-1][1] and isinstance(link,str) and len(link)<=240:self.links.add(link.split('#',1)[0])


def source_text(source):
    p=NoticeText();feed_bounded(p,source);p.close()
    if p.stack:fail('bad-values','unfinished history source markup')
    return ''.join(p.parts)


def identify(members,profile):
    if not isinstance(members,dict) or set(members)!={'cover','gen','datum','points','edition','menu','routes'}:fail('not-enr','history source roles differ')
    routes=members['routes'];routes=[routes]if isinstance(routes,str)else routes
    if not isinstance(routes,list)or not 1<=len(routes)<=63:fail('too-many-pages','history route member bound')
    texts=[members[k]for k in ('cover','gen','datum','points','edition','menu')]+routes
    if any(not isinstance(s,str)for s in texts):fail('bad-values','history source texts required')
    try:sizes=[len(s.encode('utf-8'))for s in texts]
    except UnicodeError:fail('bad-values','history UTF-8 required')
    if max(sizes)>N.MAX_MEMBER or sum(sizes)>N.MAX_TOTAL:fail('too-many-objects','history source byte bound')
    cover=' '.join(lines_of(visible_notice(members['cover'])));history=' '.join(lines_of(visible_notice(members['edition'])))
    gen=' '.join(lines_of(visible_notice(members['gen'])));datum=' '.join(lines_of(visible_notice(members['datum'])))
    for key in ('country','publisher'):
        v=profile.get(key)
        if not isinstance(v,str) or not 1<=len(v)<=120 or v.casefold()not in cover.casefold() or v.casefold()not in history.casefold():fail('not-enr','history source authority differs')
    authority=authority_statement(profile.get('layout',{}))
    if not isinstance(authority,str)or not 1<=len(authority)<=240 or authority not in gen:fail('not-enr','published authority statement required')
    amdt=re.findall(r'(?<!AIRAC )\bAIP AMDT ([0-9]{1,3})/([0-9]{2})(?=$|[ :.,;])',cover)
    pub=re.findall(r'Publication date: ([0-9]{2})-([0-9]{2})-(20[0-9]{2})(?=$| )',cover)
    if len(amdt)!=1 or len(re.findall(r'\bAIP AMDT\b',cover))!=1 or int(amdt[0][0])==0 or len(pub)!=1 or cover.count('Publication date:')!=1:fail('no-amendment','history cover edition unread')
    try:publication=date(int(pub[0][2]),int(pub[0][1]),int(pub[0][0])).isoformat()
    except ValueError:fail('no-amendment','history publication date invalid')
    records=[]
    for t in Capture(members['edition'],classes=('Table-all-0-left',)).tables:
        if not t['rows'] or N.cells(t['rows'][0])!=['Publication date','Effective date','Short Description'] or not N.shape(t['rows'][0],[1]*3):fail('no-amendment','history record header differs')
        pending=None
        for row in t['rows'][1:]:
            if len(records)>=MAX_EDITIONS:fail('too-many-objects','history edition count bound')
            if row['deleted'] or any(c.get('unqualified')for c in row['cells']):fail('no-amendment','history record not qualified')
            v=N.cells(row)
            if pending is not None:
                if not N.shape(row,[1]):fail('no-amendment','history split descriptor differs')
                v=pending+v;pending=None
            elif len(v)==2 and all(c['attrs'].get('rowspan')=='2' and c['attrs'].get('colspan','1')=='1'for c in row['cells']):
                pending=v;continue
            elif not N.shape(row,[1]*3):fail('no-amendment','history record shape differs')
            dates=[]
            for raw in v[:2]:
                d=re.fullmatch(r'([0-9]{2}) ([A-Z]{3}) (20[0-9]{2})',raw)
                parsed=core.date_of(*d.groups())if d else None
                if not parsed:fail('no-amendment','history record date invalid')
                dates.append(parsed)
            match=re.fullmatch(r'Non-AIRAC AMDT ([0-9]{1,3})-([0-9]{2});[^<>]{0,512}',v[2])
            if not match or int(match[1])==0 or dates[0]>dates[1] or dates[1][:4][-2:]!=match[2]:fail('no-amendment','history amendment record unread')
            records.append((dates,match.groups()))
        if pending is not None:fail('no-amendment','history split descriptor absent')
    matched=[d for d,a in records if int(a[0])==int(amdt[0][0])and a[1]==amdt[0][1]]
    if len(matched)!=1 or matched[0][0]!=publication:fail('no-amendment','history edition ambiguous or absent')
    box=profile.get('layout',{})
    if box.get('parts')!=['3.2']or box.get('datum')!='WGS84'or box.get('datumRef')!='GEN 2.1':fail('bad-values','history declaration differs')
    sections=[('GEN 0.1',members['gen']),('GEN 2.1',members['datum']),('ENR 4.4',members['points'])]+[('ENR 3.2',s)for s in routes]
    for expected,s in sections:
        heads=lines_of(source_text(s))[:8]
        if sum(bool(re.fullmatch(re.escape(expected).replace('ENR\\ ',r'ENR[ -]')+r'(?: .*)?',h))for h in heads)!=1:fail('not-enr','history member section differs')
    if len(N.DATUM.findall(datum))!=1 or re.search(r'\b(?:ED50|Pulkovo|Potsdam|local datum)\b',datum,re.I):fail('bad-values','history global WGS84 assertion unread')
    for s in [members['cover'],members['gen'],members['datum'],members['points']]+routes:
        source_lines=lines_of(source_text(s));shown=' '.join(source_lines)
        if re.search(r'\b(?:ED50|Pulkovo|Potsdam|local datum)\b',shown,re.I):fail('bad-values','history contrary datum')
        for line in source_lines:
            if re.match(r'^Datum(?:\W|$)',line,re.I) and not re.fullmatch(r'Datum *[:=,]? *WGS-?84[.]?',line,re.I):fail('bad-values','history named datum unread')
    names=profile.get('members',{});links=Links(members['menu']).links;prefixes=None
    for role in ('gen','datum','points','routes'):
        values=names.get(role);values=[values]if isinstance(values,str)else values
        if not isinstance(values,list)or len(values)!=(len(routes)if role=='routes'else 1):fail('not-enr','declared source count differs')
        for n in values:
            if not isinstance(n,str) or not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.()+ /-]{0,399}',n) or any(t in ('.','..','')for t in n.split('/')):fail('bad-values','declared source name invalid')
            own={link[:-len(n)]for link in links if re.fullmatch(r'[A-Za-z0-9_./()+ -]{1,240}',link)and (link==n or link.endswith('/'+n))}
            prefixes=own if prefixes is None else prefixes.intersection(own)
    if not prefixes or len(prefixes)!=1:fail('not-enr','unlinked or ambiguous declared source members')
    return {'latest':{'date':matched[0][1],'amdt':amdt[0][0]+'/20'+amdt[0][1]},'pages':1+len(routes)}


def provenance(members):
    origins=getattr(members,'origins',None)
    if not isinstance(origins,dict) or set(origins)!=set(members):fail('bad-values','original byte provenance required')
    for key in members:
        sources=origins[key] if isinstance(origins[key],list) else [origins[key]]
        bodies=members[key] if isinstance(members[key],list) else [members[key]]
        if len(sources)!=len(bodies):fail('bad-values','original provenance count differs')
        for entry in sources:
            if not isinstance(entry,dict) or set(entry)!={'sha256','bytes'} or not isinstance(entry['sha256'],str) or not re.fullmatch(r'[0-9a-f]{64}',entry['sha256']) or type(entry['bytes'])is not int or not 1<=entry['bytes']<=N.MAX_MEMBER:fail('bad-values','original provenance invalid')
    return origins
