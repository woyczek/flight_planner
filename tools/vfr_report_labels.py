"""Pure visible VRP label reader; no route or coordinate inference.

Marker/label shape: a standalone VRP line, then a short uppercase
multiline place name. Every marker is accounted for. Original positions, arrows,
altitudes and route geometry still require the chart reader; labels are never
published as located fixes or joined into DCT routes by this component.
"""
import unicodedata

MAX_PAGES = 64
MAX_CHARS = 2000000
MAX_LABELS = 6000
def _name(value):
    value = unicodedata.normalize('NFC', value)
    return (bool(value) and value[0].isalpha() and value.isupper()
            and all(c.isalpha() or c.isdigit() or c in " /()'’-" for c in value))


def read(pages):
    if (not isinstance(pages,(list,tuple)) or not 1<=len(pages)<=MAX_PAGES
            or any(not isinstance(p,str) for p in pages) or sum(map(len,pages))>MAX_CHARS):
        return {'points':[],'routes':[],'warnings':['invalid or oversized VRP pages'],
                'counts':{'markers':0,'labels':0,'unreadMarkers':0},'complete':False}
    points,warnings,markers=[],[],0
    for number,page in enumerate(pages,1):
        rows=[unicodedata.normalize('NFC',' '.join(r.split())) for r in page.splitlines()]
        for i,row in enumerate(rows):
            if row!='VRP':
                continue
            markers+=1
            if markers>MAX_LABELS:
                return {'points':[],'routes':[],'warnings':['VRP marker bound'],
                        'counts':{'markers':markers,'labels':0,'unreadMarkers':markers},'complete':False}
            label=[]
            for j in range(i+1,min(i+7,len(rows))):
                value=rows[j]
                if value=='VRP' or not value or not _name(value):
                    break
                label.append(value)
                if len(label)>5 or sum(map(len,label))>80:
                    break
            if not label or len(label)>5 or sum(map(len,label))>80:
                warnings.append({'page':number,'row':i+1,'reason':'unread VRP label'})
                continue
            points.append({'label':' '.join(label),'role':'reporting-point',
                           'page':number,'sourceRows':rows[i:i+1+len(label)],
                           'position':None,'status':'unpositioned'})
    if not markers:
        warnings.append({'reason':'no standalone VRP marker'})
    return {'points':points,'routes':[],'warnings':warnings,
            'counts':{'markers':markers,'labels':len(points),'unreadMarkers':markers-len(points)},
            'complete':False,'unread':['point-positions','drawn-traces','direction','altitudes']}
