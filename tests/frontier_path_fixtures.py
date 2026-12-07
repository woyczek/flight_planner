"""Invented open GRC/END borders and airspace FNT instructions."""
from control_volume_fixtures import document,uid

def pos(i):return f'{52+i//3600:02d}{i//60%60:02d}{i%60:02d}N'
def vertex(i=0,kind='GRC',tag='Gbv',extra=''):
    return f'<{tag}><codeType>{kind}</codeType><geoLat>{pos(i)}</geoLat><geoLong>0110000E</geoLong><codeDatum>WGE</codeDatum>{extra}</{tag}>'
def border(mid=1,count=4,name=None):
    return f'<Gbr><GbrUid mid="{mid}"><txtName>{name or "INVENTED_BORDER_"+str(mid)}</txtName></GbrUid><codeType>OTHER</codeType>'+''.join(vertex(i,'END' if i==count-1 else 'GRC') for i in range(count))+'</Gbr>'
def avx(i,kind='GRC',border_mid=1,name=None):
    extra=f'<GbrUid mid="{border_mid}"><txtName>{name or "INVENTED_BORDER_"+str(border_mid)}</txtName></GbrUid>' if kind=='FNT' else ''
    return vertex(i,kind,'Avx',extra)
def boundary(mid=10,start=0,end=2,body=None):
    return f'<Abd><AbdUid mid="{mid}">'+uid()+'</AbdUid>'+(avx(start,'FNT')+avx(end)+avx(1) if body is None else body)+'</Abd>'
def sample():return document(border()+boundary())
