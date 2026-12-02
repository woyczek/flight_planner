"""Pure direction reader for the nested Annex-15 HTML cruising-series layout.

The parent heading and its two arrow subheaders establish column ownership.
Each physical leg row stands alone: blank cells never inherit permission. The
caller binds the facts when it constructs that row's next-point leg.
"""
import re
from aip.html_tables import Tables, cell_text, cells, grid, MAX_PARTS
from aip_directions import columns
import eaip_annexe15 as core


class _Tables(Tables):
    def handle_starttag(self,tag,attrs):
        super().handle_starttag(tag,attrs)
        if tag=='tr' and self.target and self.depth==self.target['depth'] and self.row is not None:
            self.row['sourceTag']=self.get_starttag_text()


def _header(rows):
    matches=[]
    for i,row in enumerate(rows[:-1]):
        if row['deleted']:continue
        expanded=next(grid([row]))[1]
        if len(expanded)!=9:continue
        heading=expanded[5]
        if (heading is None or expanded[6] is not heading or cell_text(heading)!='Direction of cruising levels'
                or cell_text(expanded[2])!='Track MAG ↓ ↑'):continue
        arrows=rows[i+1]
        if arrows['deleted']:continue
        values=cells(arrows)
        if len(values)!=2 or set(values)!={'↓','↑'}:continue
        if any(c['attrs'].get('colspan','1')!='1' or c['attrs'].get('rowspan','1')!='1' for c in arrows['cells']):continue
        matches.append({'mode':'series-by-direction','columns':{('F' if a=='↓' else 'B'):5+j for j,a in enumerate(values)}})
    return matches[0] if len(matches)==1 else None


def read(page,identify):
    """Facts by (printed table route, exact physical row opening tag)."""
    if not isinstance(page,str) or len(page)>8_000_000:raise ValueError('ENR HTML page bound')
    if not callable(identify):raise ValueError('point-label interpreter required')
    facts={};seen=set()
    for table in _Tables(page,{'ENR-table'}).tables:
        route=table['attrs'].get('id','')
        if not re.fullmatch(r'[A-Z]{1,2}\d{1,4}[A-Z]?',route):continue
        layout=_header(table['rows'])
        for row in table['rows']:
            if 'Table-row-type-3' not in row['attrs'].get('class','').split():continue
            key=(route,row['sourceTag'])
            value={'directionUnread':['unread-cruising-series-header']}
            if layout and not row['deleted']:
                expanded=next(grid([row]))[1]
                if len(expanded)==9 and all(c['attrs'].get('rowspan','1')=='1' for c in row['cells']):
                    # No cut-to-fit cell can become a published permission.
                    if any(len(c['parts'])>=MAX_PARTS or len(' '.join(''.join(c['parts']).split()))>400 for c in row['cells']):
                        value={'directionUnread':['oversize-direction-row']}
                    else:value=columns([cell_text(c) for c in expanded],layout)
                else:value={'directionUnread':['unsupported-direction-row-spans']}
            elif row['deleted']:value={'directionUnread':['hidden-or-deleted-direction-row']}
            if key in seen:value={'directionUnread':['duplicate-direction-row-identity']}
            seen.add(key);facts[key]=value
        # Independently bind each physical leg row to its visible source points.
        # A legacy token scanner must not transfer its permission to another edge.
        previous=None;pending=[]
        for row in table['rows']:
            if row['deleted']:continue
            kinds=row['attrs'].get('class','').split()
            if 'Table-row-type-2' in kinds:
                values=cells(row)
                match=re.fullmatch(r'(\d{6}(?:\.\d+)?[NS])\s+(\d{7}(?:\.\d+)?[EW])',values[2]) if len(values)>=3 else None
                pt=None
                if match:
                    lat,lon=core.dms(match[1]),core.dms(match[2]);pid=identify(values[1])
                    if lat is not None and lon is not None and isinstance(pid,str) and 0<len(pid)<=80:
                        pt={'id':pid,'lat':lat,'lon':lon}
                if previous and pt and len(pending)==1:facts[pending[0]]['_endpoints']=[previous,pt]
                elif len(pending)>1:
                    for key in pending:facts[key]={'directionUnread':['multiple-direction-rows-for-leg']}
                previous=pt;pending=[]
            elif 'Table-row-type-3' in kinds:
                pending.append((route,row['sourceTag']))
    return facts
