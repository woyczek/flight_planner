"""Invented route metadata: explicit references and independently chosen facts."""
from aixm_snapshot_fixtures import document

FIX = '00000000-0000-4000-8000-000000000000'
END = '00000000-0000-4000-8000-000000000001'
ROUTE = '77777777-7777-4777-8777-000000000000'
COLUMN = '55555555-5555-4555-8555-000000000000'
TABLE = '66666666-6666-4666-8666-000000000000'

def value(name, text=None, unit=None):
    attrs = '' if unit is None else ' uom="'+unit+'"'
    if text is None:
        return '<a:'+name+attrs+' xmlns:i="http://www.w3.org/2001/XMLSchema-instance" i:nil="true" nilReason="unknown"/>'
    return '<a:'+name+attrs+'>'+str(text)+'</a:'+name+'>'

def link(name, uuid):
    return '<a:'+name+' x:href="urn:uuid:'+uuid+'"/>'

def member(kind, body, i=0, stamp='2030-01-03T00:00:00', prefix='44444444-4444-4444-8444-'):
    uuid=prefix+format(i,'012x')
    return ('<m:hasMember><a:'+kind+'><g:identifier codeSpace="urn:uuid:">'+uuid+'</g:identifier><a:timeSlice><a:'+kind+'TimeSlice>'
            '<g:validTime><g:TimeInstant><g:timePosition>'+stamp+'</g:timePosition></g:TimeInstant></g:validTime>'
            '<a:interpretation>SNAPSHOT</a:interpretation>'+body+'</a:'+kind+'TimeSlice></a:timeSlice></a:'+kind+'></m:hasMember>')

def note(text='Consult the invented availability bulletin.', lang='eng'):
    return '<a:annotation><a:Note>'+value('propertyName','status')+value('purpose','REMARK')+'<a:translatedNote><a:LinguisticNote>'+value('lang',lang)+value('note',text)+'</a:LinguisticNote></a:translatedNote></a:Note></a:annotation>'

def layer(floor='6400', unit='FT', ref='MSL', ceiling='410', series=COLUMN):
    return '<a:levels><a:AirspaceLayer>'+value('lowerLimit',floor,unit)+value('lowerLimitReference',ref)+value('upperLimit',ceiling,'FL')+value('upperLimitReference','STD')+value('altitudeInterpretation','BETWEEN')+('' if series is None else link('discreteLevelSeries',series))+'</a:AirspaceLayer></a:levels>'

def sheet(extra=''):
    return '<a:timeInterval><a:Timesheet>'+value('timeReference','UTC')+value('startDate','02-04')+value('endDate','16-09')+value('day','ANY')+value('startTime','00:00')+value('endTime','00:00')+value('excluded','NO')+extra+'</a:Timesheet></a:timeInterval>'

def availability(direction='FORWARD', status='OPEN', layers=None, sheets=None, annotations=''):
    return '<a:availability><a:RouteAvailability>'+value('direction',direction)+value('cardinalDirection')+value('status',status)+(layer() if layers is None else layers)+(sheet() if sheets is None else sheets)+annotations+'</a:RouteAvailability></a:availability>'

def segment(i=0, av=None, extra='', stamp='2030-01-03T00:00:00', length='1', unit='NM'):
    endpoint=lambda name,uuid: '<a:'+name+'><a:EnRouteSegmentPoint>'+link('pointChoice_fixDesignatedPoint',uuid)+'</a:EnRouteSegmentPoint></a:'+name+'>'
    body=(value('level','BOTH')+value('lowerLimit','5800','FT')+value('lowerLimitReference','MSL')+value('upperLimit',None,'FL')+value('upperLimitReference','STD')+value('length',length,unit)+value('trueTrack','0')+value('reverseTrueTrack','179.8')+value('magneticTrack')+value('reverseMagneticTrack')+endpoint('start',FIX)+endpoint('end',END)+link('routeFormed',ROUTE)+(availability() if av is None else av)+extra)
    return member('RouteSegment',body,i,stamp)

def column(i=0, levels=None, extra=''):
    if levels is None: levels=[('330','FL'),('450','FL'),('490','FL')]
    body=value('series','ODD')+value('separation','RVSM')+value('unitOfMeasurement','FL')+link('levelTable',TABLE)+''.join('<a:level><a:StandardLevel>'+value('verticalDistance',v,u)+'</a:StandardLevel></a:level>' for v,u in levels)+extra
    return member('StandardLevelColumn',body,i,prefix='55555555-5555-4555-8555-')

def table(i=0, extra=''):
    return member('StandardLevelTable',value('name','Invented cruising levels')+value('standardICAO')+extra,i,prefix='66666666-6666-4666-8666-')

def sample():
    return document(segment(av=availability()+availability('BACKWARD','OTHER:CDR1',layer('5800'),annotations=note()))+column()+table())
