"""Invented AIXM snapshots: no publisher names, identities or coordinates."""
def feature(i=0, ident=None, scope=None, stamp='2030-01-03T00:00:00Z', crs='urn:ogc:def:crs:EPSG::4326', position='55.0 10.0'):
    uuid='00000000-0000-4000-8000-'+format(i,'012x')
    airport='' if scope is None else '<a:airportHeliport x:href="urn:uuid:11111111-1111-4111-8111-111111111111" x:title="'+scope+'"/>'
    return ('<m:hasMember><a:DesignatedPoint><g:identifier codeSpace="urn:uuid:">'+uuid+'</g:identifier><a:timeSlice><a:DesignatedPointTimeSlice>'
            '<g:validTime><g:TimeInstant><g:timePosition>'+stamp+'</g:timePosition></g:TimeInstant></g:validTime>'
            '<a:interpretation>SNAPSHOT</a:interpretation><a:designator>'+(ident or 'Z'+str(i).zfill(5))+'</a:designator><a:name>Invented point</a:name><a:type>TERMINAL</a:type>'
            '<a:location><a:Point srsName="'+crs+'"><g:pos>'+position+'</g:pos></a:Point></a:location>'+airport+'</a:DesignatedPointTimeSlice></a:timeSlice></a:DesignatedPoint></m:hasMember>')
def document(members=None, metadata='', version='5.1.1'):
    return ('<m:AIXMBasicMessage xmlns:m="http://www.aixm.aero/schema/'+version+'/message" xmlns:a="http://www.aixm.aero/schema/'+version+'" xmlns:g="http://www.opengis.net/gml/3.2" xmlns:x="http://www.w3.org/1999/xlink">'+metadata+(feature() if members is None else members)+'</m:AIXMBasicMessage>')

def navaid(i=0, ident='ZAA', **kwargs):
    return feature(i,ident=ident,**kwargs).replace('DesignatedPoint','Navaid').replace('<a:Point ','<a:ElevatedPoint ').replace('</a:Point>','</a:ElevatedPoint>').replace('TERMINAL','VOR_DME')
