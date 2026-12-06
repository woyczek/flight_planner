"""Invented AIXM description structure; no source identities/text/counts."""
from xml.sax.saxutils import escape
from aixm_snapshot_fixtures import document,feature
from aixm_route_fixtures import member,value

def note(text='An invented route note.',lang='eng',language_on_note=True):
    attrs='' if lang is None or not language_on_note else ' lang="'+lang+'"'
    language=value('lang',lang) if lang is not None and not language_on_note else ''
    return '<a:annotation><a:Note>'+value('propertyName','usage')+value('purpose','REMARK')+'<a:translatedNote><a:LinguisticNote>'+language+'<a:note'+attrs+'>'+escape(text)+'</a:note></a:LinguisticNote></a:translatedNote></a:Note></a:annotation>'

def route(i=0,extra='',stamp='2030-01-03T00:00:00',body=None):
    if body is None:body=''.join(value(k,v) for k,v in [('designatorPrefix',None),('designatorSecondLetter','Z'),('designatorNumber',str(301+i%900)),('multipleIdentifier',None),('locationDesignator','XX-YY'),('name','Invented route'),('type','RNAV'),('flightRule','IFR'),('internationalUse','YES'),('militaryUse',None),('militaryTrainingType',None)])
    return member('Route',body+extra,i,stamp)

def point(i=0,extra='',stamp='2030-01-03T00:00:00Z',accuracy='25',unit='M',scope='ZZZZ'):
    text=feature(i,scope=scope,stamp=stamp)
    text=text.replace('</a:Point>',value('horizontalAccuracy',accuracy,unit)+'</a:Point>')
    return text.replace('</a:DesignatedPointTimeSlice>',extra+'</a:DesignatedPointTimeSlice>')

def lifetime(begin='2020-01-03T00:00:00',end=None):
    finish='<g:endPosition indeterminatePosition="unknown"/>' if end is None else '<g:endPosition>'+end+'</g:endPosition>'
    return '<a:featureLifetime><g:TimePeriod><g:beginPosition>'+begin+'</g:beginPosition>'+finish+'</g:TimePeriod></a:featureLifetime>'
