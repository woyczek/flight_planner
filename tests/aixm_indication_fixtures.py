"""Invented typed AIXM indications and coherent independent point facts."""
from aixm_snapshot_fixtures import document, feature, navaid
FIX='00000000-0000-4000-8000-000000000000'
STATION='00000000-0000-4000-8000-000000000064'
def nil(field):return '<a:'+field+' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:nil="true" nilReason="unknown"/>'
def indication(i=0,kind='DistanceIndication',stamp='2030-01-03T00:00:00Z',value='1',unit='NM',angle='0',angle_type='TRUE',direction='FROM',true_angle='0',cardinal='N',distance_type='GEODETIC',choice='pointChoice_navaidSystem'):
    def cell(field,value,uom=None):
        if value is None:return nil(field)
        return '<a:'+field+(' uom="'+uom+'"' if uom is not None else '')+'>'+value+'</a:'+field+'>'
    fields=(cell('distance',value,unit)+cell('type',distance_type) if kind=='DistanceIndication' else cell('angle',angle)+cell('angleType',angle_type)+cell('indicationDirection',direction)+cell('trueAngle',true_angle)+cell('cardinalDirection',cardinal))
    return ('<m:hasMember><a:'+kind+'><g:identifier codeSpace="urn:uuid:">33333333-3333-4333-8333-'+format(i,'012x')+'</g:identifier><a:timeSlice><a:'+kind+'TimeSlice>'
            '<g:validTime><g:TimeInstant><g:timePosition>'+stamp+'</g:timePosition></g:TimeInstant></g:validTime><a:interpretation>SNAPSHOT</a:interpretation>'+fields+nil('minimumReceptionAltitude')+
            '<a:fix x:href="urn:uuid:'+FIX+'"/><a:'+choice+' x:href="urn:uuid:'+STATION+'"/></a:'+kind+'TimeSlice></a:timeSlice></a:'+kind+'></m:hasMember>')
def sample():return document(feature(position='55.016666667 10.0')+navaid(100,ident='ZAA')+indication()+indication(1,kind='AngleIndication'))
