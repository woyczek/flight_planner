"""Pure explicit Annex-15 navaid-coordinate join, never an identity/name guess."""
import re
from aip.html_tables import Tables, cells
MAX_CHARS=1000000
MAX_OUTPUT_CHARS=1100000
MAX_NAVAIDS=2000
MAX_JOINS=2000
_KIND=r'(?:DVORDME|VORDME|DVOR|VOR|NDB|DME|TACAN|VORTAC)'
_ROW=re.compile(r'^SP-([A-Z0-9]{2,5})-('+_KIND+r')$')
_DMS=re.compile(r'^([0-9]{6}(?:[.][0-9]{1,4})?[NS])\s*([0-9]{7}(?:[.][0-9]{1,4})?[EW])$')
_BLANK=re.compile(r'(class="Significant-point-description">([^<]{1,400})</span></td><td colspan="3">)((?:\s|&nbsp;|&#160;|&#xA0;)*(?:<div align="center"/>)?</td>)')
_LABEL=re.compile(r'^.{1,300} (DVOR/DME|VOR/DME|DVOR|VOR|NDB|DME|TACAN|VORTAC) \(([A-Z0-9]{2,5})\)$')
def _text(page):
    if not isinstance(page,str) or len(page)>MAX_CHARS:raise ValueError('navaid page input bound or type')
    return page

def _valid(value,width,limit):
    degree=int(value[:width]);minute=int(value[width:width+2]);second=float(value[width+2:-1])
    return degree<=limit and minute<60 and second<60 and (degree!=limit or not(minute or second))

def read(page):
    page=_text(page);out={};bad=set();count=0
    for table in Tables(page).tables:
        for row in table['rows']:
            match=_ROW.fullmatch((row['attrs'].get('id') or ''))
            if not match:continue
            count+=1
            if count>MAX_NAVAIDS:raise ValueError('navaid object bound')
            ident,kind=match.groups();values=cells(row)
            if row['deleted'] or len(values)!=7 or values[1]!=ident:
                bad.add(ident);continue
            position=_DMS.fullmatch(values[4])
            if not position or not _valid(position[1],2,90) or not _valid(position[2],3,180):
                bad.add(ident);continue
            value={'id':ident,'kind':kind,'latDms':position[1],'lonDms':position[2]}
            if ident in out and out[ident]!=value:bad.add(ident)
            out[ident]=value
    for ident in bad:out.pop(ident,None)
    return {'navaids':out,'unread':sorted(bad)}

class _Routes(Tables):
    def __init__(self,page):
        self.page=page;self.starts=[0]+[m.end() for m in re.finditer('\n',page)]
        super().__init__(page,{'ENR-table'})
    def _offset(self):
        line,column=self.getpos();return self.starts[line-1]+column
    def handle_starttag(self,tag,attrs):
        super().handle_starttag(tag,attrs)
        if tag=='tr' and self.target and self.depth==self.target['depth'] and self.row is not None:self.row['start']=self._offset()
    def handle_endtag(self,tag):
        if tag=='tr' and self.target and self.depth==self.target['depth'] and self.row is not None:
            end=self.page.find('>',self._offset(),self._offset()+2049)
            if end<0:raise ValueError('unread row end')
            self.row['end']=end+1
        super().handle_endtag(tag)

def _blanks(page):
    out=[]
    for table in _Routes(page).tables:
        if not re.fullmatch(r'[A-Z]{1,2}[0-9]{1,4}[A-Z]?',(table['attrs'].get('id') or '')):continue
        for row in table['rows']:
            if row['deleted'] or 'Table-row-type-2' not in (row['attrs'].get('class') or '').split():continue
            if 'end' not in row:raise ValueError('unfinished route point row')
            text=page[row['start']:row['end']]
            if re.match(r'<tr\b[^<>]{0,2048}>\s*<th\b',text):continue
            values=cells(row)
            if len(values)<3 or not values[1]:raise ValueError('unread route point identity')
            if values[2].strip():
                position=_DMS.fullmatch(values[2])
                if not position or not _valid(position[1],2,90) or not _valid(position[2],3,180):raise ValueError('unread route point coordinates')
                continue
            if 'end' not in row:raise ValueError('unfinished route point row')
            text=page[row['start']:row['end']]
            matches=list(_BLANK.finditer(text))
            if len(matches)!=1:raise ValueError('ambiguous blank point markup')
            match=matches[0];label=' '.join(match[2].split());visible=' '.join(values[1].split())
            visible=re.sub(r'^unknown reference:\s*','',visible,flags=re.I)
            if visible!=label:raise ValueError('hidden or inconsistent route point identity')
            out.append((row['start']+match.start(),row['start']+match.end(),match,label))
            if len(out)>MAX_JOINS:raise ValueError('navaid join bound')
    return out

def fill(page, navaid_page, *, datum, datum_reference):
    page=_text(page)
    if datum!='WGS84' or not isinstance(datum_reference,str) or not 1<=len(datum_reference.strip())<=200:
        raise ValueError('referenced WGS84 datum required for navaid join')
    points=read(navaid_page)['navaids'];size=len(page);parts=[];previous=0
    for start,end,match,label in _blanks(page):
        name=_LABEL.fullmatch(label)
        if not name:raise ValueError('unresolved blank route point')
        kind,ident=name.groups();point=points.get(ident)
        if not point or point['kind']!=kind.replace('/',''):raise ValueError('unresolved or conflicting navaid reference: '+ident)
        value=match[1]+point['latDms']+' '+point['lonDms']+match[3];size+=len(value)-(end-start)
        if size>MAX_OUTPUT_CHARS:raise ValueError('navaid join output bound')
        parts.extend((page[previous:start],value));previous=end
    parts.append(page[previous:]);return ''.join(parts)

def has_blank(page):return bool(_blanks(_text(page)))
