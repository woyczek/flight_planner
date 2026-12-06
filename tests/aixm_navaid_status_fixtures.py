"""Invented status/schedule/source-note structures, never original values."""
from aixm_navaid_component_fixtures import document,feature,value
from aixm_description_fixtures import note

def sheet(body=None):
    if body is None:body=value('timeReference','UTC')+value('startDate','02-01')+value('endDate','11-30')+value('day','MON')+value('startTime','07:15')+value('endTime','18:45')+value('excluded','NO')
    return '<a:timeInterval><a:Timesheet>'+body+'</a:Timesheet></a:timeInterval>'

def status(extra='',body=None):
    return '<a:availability><a:NavaidOperationalStatus>'+value('operationalStatus','OPERATIONAL')+(sheet() if body is None else body)+extra+'</a:NavaidOperationalStatus></a:availability>'

def authority(href='urn:uuid:99999999-9999-4999-8999-000000000001'):
    return '<a:authority><a:AuthorityForNavaidEquipment><a:theOrganisationAuthority x:href="'+href+'" x:title="Invented authority"/></a:AuthorityForNavaidEquipment></a:authority>'
