"""Reuse coherent invented RNAV fixtures, adding independent point documents."""
import copy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests/v3'))
from cases import aip_interleaved_fixtures as I,aip_marked_fixtures as S
from designator_fixtures import page


def data(style='interleaved',first=False,flow='FB'):
    if style=='interleaved':profile=I.profile();route=I.page(date='06 JUN 30',amdt='17/30');native=I.native(flow)
    else:profile=S.profile('split_rnav');route=S.split(day='06 JUN 2030',amdt='017/2030');native=S.native(flow)
    profile=copy.deepcopy(profile);profile['layout'].update(routeStyle=style,coordinateDatum='WGS84',datumReference='GEN 2.1 model point datum');profile['reader']='indexed_point_sections'
    point=page(['ABCDE 450000N 0100000E model first point','FGHIJ 450100N 0100000E','KLMNO 450200N 0100000E'],style='short').replace('MODEL COUNTRY','XLAND')
    if first:
        for p in native:p['page']+=1
    return {'texts':[point,route] if first else [route,point],'profile':profile,'native':native}
