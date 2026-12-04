"""Invented indexed LFN grids; names, positions and clauses are fictional."""
import copy
from aip.readers.restricted_grid import _HEADERS

def ruled(values,spans):
    rows=copy.deepcopy(values);n=len(rows[0]);step=min(16,3600/len(rows));boxes=[[[c*60,50+r*step,(c+1)*60,50+(r+1)*step] for c in range(n)] for r in range(len(rows))]
    for r,c,h,w in spans:
        boxes[r][c]=[c*60,50+r*step,(c+w)*60,50+(r+h)*step]
        for i in range(r,r+h):
            for j in range(c,c+w):
                if (i,j)!=(r,c):rows[i][j]=None;boxes[i][j]=None
    return {'bbox':[0,50,n*60,50+len(rows)*step],'rows':rows,'boxes':boxes}

def point(i,offset=0,alternating=False):
    seconds=offset+(i%2 if alternating else i)*60;degree=45+seconds//3600;minute=seconds//60%60;second=seconds%60
    return ['R','Z'+str(i).zfill(5),f'{degree:02} {minute:02} {second:04.1f} N 010 00 00.0 E',None,None,None,'',None,None,'']

def leg(i=1):return ['',None,('000°' if i%2 else '180°'),'1.0 NM','FL190\n3500 ft\nMEA = 4000 ft','MOCA = 3200 ft','Forwards Odd','','± 0.3 NM','MODEL CONTROL\n{E}']

def document(routes=1,route_pages=1,blank=False,legs_per_route=1,alternating=False):
    profile={'id':'invented','contents':['points','airways'],'country':'MODELSTATE','publisher':'MODEL AIS','zone':'zz','file':'model_{effective}_{deposit}.geojson','layout':{'parts':['3.3'],'bounds':[40,80,5,15],'coordinateDatum':'WGS84','datumReference':'GEN 2.1 section 3, invented edition 2030-01-01'}}
    pages=[];index=[['Route Designator','Page']];number=2
    for i in range(routes):index.append(['Z'+str(800+i),'ENR 3.3 - '+str(number)]);number+=route_pages
    pages.append({'schema':1,'page':1,'width':800,'height':4000,'tables':[ruled(index,[])],'context':[]})
    for r in range(routes):
        for j in range(route_pages):
            rows=copy.deepcopy(_HEADERS);spans=[(0,0,1,2),(0,2,1,8),(1,0,1,2),(1,2,1,4),(1,6,1,3),(2,0,2,2),(2,3,2,1),(2,4,2,1),(2,5,2,1),(2,6,1,2),(2,8,2,1),(2,9,2,1)]
            if j==0:
                rows.append(['Z'+str(800+r),None,'Published access note',None,None,None,None,None,None,None]);spans.extend([(4,0,1,2),(4,2,1,8)]);rows.append(point(0,alternating=alternating));spans.extend([(5,2,1,4),(5,6,1,3)])
            for k in range(legs_per_route):
                at=len(rows);rows.extend([leg(j*legs_per_route+k+1 if alternating else 1),point(j*legs_per_route+k+1,alternating=alternating)]);spans.extend([(at,0,1,2),(at+1,2,1,4),(at+1,6,1,3)])
            pages.append({'schema':1,'page':len(pages)+1,'width':800,'height':4000,'tables':[ruled(rows,spans)],'context':[]})
    if blank:pages.append({'schema':1,'page':len(pages)+1,'width':800,'height':4000,'tables':[],'context':[]})
    texts=[]
    for p in pages:
        header=['AIP MODELSTATE','MODEL AIS','ENR 3.3 - '+str(p['page'])]
        if p['page']==1:header+=['ENR 3.3 OTHER ROUTES','1. Low Flight Network (LFN) ATS Routes','Use subject to prior written clearance.','Only the printed aircraft class may enter.','2. Index of ENR 3.3 Route Tables - Low Flight Network (LFN) ATS Routes']
        content=[v for t in p['tables'] for row in t['rows'] for v in row if isinstance(v,str) and v]
        if not content:content=['THIS PAGE INTENTIONALLY LEFT BLANK']
        texts.append('\n'.join(header+content+['AIRAC AMDT 001 2030','AIRAC 01 JAN 2030']))
    return {'profile':profile,'texts':texts,'native':pages}
