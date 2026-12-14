"""Pure native map observations, with no operational or marker-role inference.
READS: supplied original VAC/VACH PDF page commands and positioned source text.
WRITES: none. PRODUCT FAMILY (assembler only): data/sia/vac/<ICAO>.json
No base, file IO, previous result, clock, invented link or geographic position.
"""
import json
from vac_trace_geometry import read as read_tracks,FRAME
SCHEMA=1
MAX_OUTPUT=5000000
MAX_SOURCE_OUTPUT=10000000
MAX_LABELS=4096

def read(objects,labels,text,*,sha256,page,size,kind,bounds=None):
 # The shared native decoder validates the original collections and exact
 # commands independently for each explicit ink. Its three finite work and
 # geometry budgets are additive; no nearest-path assembly follows them.
 tracks={ink:read_tracks(objects,labels,text,sha256=sha256,page=page,size=size,kind=kind,bounds=bounds,ink=ink,styles='published') for ink in ('black','green','purple')}
 if len(labels)>MAX_LABELS:raise ValueError('map observation label bound')
 observations=[]
 for r in labels:
  xy=[r['x'],r['y']]
  if bounds is not None and not(bounds[0]<=xy[0]<=bounds[2] and bounds[1]<=xy[1]<=bounds[3]):continue
  observations.append({'text':r['text'],'pdfXY':xy,'role':'unknown'})
 observations.sort(key=lambda x:(x['pdfXY'][1],x['pdfXY'][0],x['text']))
 out={'schema':SCHEMA,'sha256':sha256,'page':page,'frame':FRAME,'tracks':tracks,'labels':observations,'requiresReview':True,'complete':False,'stats':{'labels':len(observations),'fragments':sum(len(v['fragments']) for v in tracks.values()),'checks':sum(v['stats']['checks'] for v in tracks.values())},'unread':['marker-role-unread','geographic-position-unqualified','track-meaning-unread','complete-chart-coverage-unread']}
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('map observation output bound')
 return out
