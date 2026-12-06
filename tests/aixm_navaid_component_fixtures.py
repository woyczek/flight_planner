"""Invented AIXM navaid/equipment structures and positions."""
from aixm_description_fixtures import document,lifetime,value
from aixm_route_fixtures import member

def component(i=0,extra='',href=None):
    href=href or 'urn:uuid:77777777-7777-4777-8777-%012d'%i
    return '<a:navaidEquipment><a:NavaidComponent>'+value('collocationGroup','1')+value('providesNavigableLocation','YES')+value('markerPosition',None)+'<a:theNavaidEquipment x:href="'+href+'"/>'+extra+'</a:NavaidComponent></a:navaidEquipment>'

def feature(i=0,kind='VOR',extra='',body=None,position='52 11',crs='EPSG:4326',accuracy='2.5',unit='M',stamp='2030-01-03T00:00:00Z'):
    if body is None:
        body=value('designator','ZQA')+value('name','Invented equipment')
        if kind in ('VOR','NDB','Localizer','Glidepath','MarkerBeacon'):body+=value('frequency','115.25','MHZ')
    location='<a:location><a:ElevatedPoint srsName="'+crs+'"><g:pos>'+position+'</g:pos>'+value('horizontalAccuracy',accuracy,unit)+value('elevation','500','FT')+value('geoidUndulation',None)+value('verticalDatum',None)+value('verticalAccuracy',None)+'</a:ElevatedPoint></a:location>'
    return member(kind,body+location+extra,i,stamp)
