"""Invented source permissions through the real browser parser, builder and export."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from lib import ROOT, case


def tools():
    if str(ROOT / 'tools') not in sys.path:
        sys.path.insert(0, str(ROOT / 'tools'))


def permissions():
    return dict(dir='FB', levelDirections={'F':['odd'],'B':['even']},
                directionFloors={'F':11000,'B':12000},
                directionBands={'F':{'lower':11000,'upper':30000,'lowerExclusive':True},
                                'B':{'lower':12000,'upper':28000,'upperExclusive':True}})


def source():
    p = dict(sog='airway',route='Z901',a='AXOPA',b='AXOPB',lower=3000,upper=40000,nm=1,**permissions())
    return dict(type='FeatureCollection', features=[
        dict(type='Feature',geometry=dict(type='Point',coordinates=[14,46]),properties=dict(sog='point',id='AXOPA')),
        dict(type='Feature',geometry=dict(type='Point',coordinates=[14,46+1/60]),properties=dict(sog='point',id='AXOPB')),
        dict(type='Feature',geometry=dict(type='LineString',coordinates=[[14,46],[14,46+1/60]]),properties=p)])


@case('K896', 'Source flow: published directions and directional altitudes survive parse, resolve, merge and base export', 'K', tags=('airways-readers',), designs=('standard',))
def k896(c):
    c.page.goto(c.base+'/frame/manifest.webmanifest', wait_until='load')
    for f in ('shared/aero_sources.js','shared/sia_base.js'):
        c.page.add_script_tag(url=c.base+'/'+f)
    got=c.js('''obj => {
      const A=window.AeroSources, p=A.geojson(obj,'invented.geojson');
      p.aero.airways=A.resolveAirways(p.aero.airways,p.aero.points,[]);
      const base=A.merge({airspaces:[],aero:{points:[],navaids:[],aerodromes:[],vrp:[],airways:[]}},p);
      const doc=window.SiaBase.zoneBodies('xx',base,{cycle:'2026-11-26',cities:[]}).airways;
      const properties=JSON.parse(JSON.stringify(doc)).data[0];
      obj.features[2].properties.directionBands.F.lower=999;
      return {properties,version:doc.parserVersion};
    }''',source())
    c.eq({k:got['properties'].get(k) for k in permissions()},permissions(),what='published restrictions, exact values')
    c.eq((got['properties']['lower'],got['properties']['upper']),(3000,40000),what='general band remains distinct')
    c.ok(got['version']>=32,str(got['version']),'old bases need rebuilding')
    for change in ({'dir':'both'},{'directionFloors':{'F':True}},{'directionBands':{'F':{'lower':30000,'upper':10000}}},{'levelDirections':{'F':['odd']}}):
        bad=source();bad['features'][2]['properties'].update(change)
        result=c.js("o => {try{AeroSources.geojson(o,'invented.geojson');return 'accepted'}catch(e){return e.message}}",bad)
        c.eq(result,'airway-direction',what='invalid restrictions never silently widened')
    absent=source()
    for k in permissions():absent['features'][2]['properties'].pop(k)
    got=c.js("o => {const e=AeroSources.geojson(o).aero.airways[0];return {has:Object.hasOwn(e,'dir'),count:1}}",absent)
    c.eq(got,{'has':False,'count':1},what='unknown stays unknown, never FB')
    c.check_errors()


@case('K897', 'Source volumes: exact official designators and unambiguous SIA code joins survive base export', 'K', designs=('standard',))
def k897(c):
    c.page.goto(c.base+'/frame/manifest.webmanifest', wait_until='load')
    for f in ('shared/aero_sources.js','shared/sia_base.js'):
        c.page.add_script_tag(url=c.base+'/'+f)
    got=c.js("""() => {
      const xml = code => `<message:AIXMBasicMessage xmlns:message="urn:message" xmlns:aixm="http://www.aixm.aero/schema/5.1" xmlns:gml="http://www.opengis.net/gml/3.2">
        <message:hasMember><aixm:Airspace gml:id="invented"><aixm:timeSlice><aixm:AirspaceTimeSlice>
        <aixm:type>RAS</aixm:type><aixm:name>XXZZ FRA INVENTED CELL</aixm:name><aixm:designator>${code}</aixm:designator>
        <aixm:geometryComponent><aixm:AirspaceGeometryComponent><aixm:theAirspaceVolume><aixm:AirspaceVolume>
        <aixm:upperLimit uom="FL">600</aixm:upperLimit><aixm:upperLimitReference>STD</aixm:upperLimitReference>
        <aixm:lowerLimit uom="FL">200</aixm:lowerLimit><aixm:lowerLimitReference>STD</aixm:lowerLimitReference>
        <aixm:horizontalProjection><aixm:Surface><gml:patches><gml:PolygonPatch><gml:exterior><gml:Ring><gml:curveMember><gml:LineString><gml:segments><gml:LineStringSegment><gml:posList>50 1 50 2 51 2 51 1 50 1</gml:posList></gml:LineStringSegment></gml:segments></gml:LineString></gml:curveMember></gml:Ring></gml:exterior></gml:PolygonPatch></gml:patches></aixm:Surface></aixm:horizontalProjection>
        </aixm:AirspaceVolume></aixm:theAirspaceVolume></aixm:AirspaceGeometryComponent></aixm:geometryComponent>
        </aixm:AirspaceTimeSlice></aixm:timeSlice></aixm:Airspace></message:hasMember></message:AIXMBasicMessage>`;
      const A=AeroSources,B=SiaBase, good=A.aixm5(xml('XXCTRL01')).airspaces;
      const bad=A.aixm5(xml('invalid.code')).airspaces;
      const source=`<AIXM><Ase><AseUid><codeType>RAS</codeType><codeId>XXFRA01</codeId></AseUid><txtLocalType>FRA</txtLocalType><txtName>Invented North Cell</txtName><codeDistVerLower>STD</codeDistVerLower><valDistVerLower>200</valDistVerLower><uomDistVerLower>FL</uomDistVerLower><codeDistVerUpper>STD</codeDistVerUpper><valDistVerUpper>600</valDistVerUpper><uomDistVerUpper>FL</uomDistVerUpper><codeWorkHr>H24</codeWorkHr></Ase></AIXM>`;
      const codes=B.parseAixmCodes(new DOMParser().parseFromString(source,'application/xml'));
      const badUnit=B.parseAixmCodes(new DOMParser().parseFromString(source.replace('<uomDistVerLower>FL','<uomDistVerLower>INVALID'),'application/xml'))[0].volume.lower;
      const badRef=B.parseAixmCodes(new DOMParser().parseFromString(source.replace('<codeDistVerLower>STD','<codeDistVerLower>HEI'),'application/xml'))[0].volume.lower;
      const row={type:'FRA',name:'INVENTED NORTH CELL',rings:[[[50,1],[50,2],[51,2],[50,1]]]};
      const matched=structuredClone(row),ambiguous=structuredClone(row),wrong={...structuredClone(row),name:'Another cell'};
      const count=B.joinCodes([matched,wrong],codes);
      B.joinCodes([ambiguous],[...codes,{...codes[0],code:'XXFRA02'}]);
      const conflicting=structuredClone(row),old={...structuredClone(row),lower:'FL 300'};
      B.joinCodes([conflicting],[...codes,{...codes[0],volume:{...codes[0].volume,upper:'FL 610'}}]);
      B.joinCodes([old],codes);
      const exported=B.zoneBodies('xx',{airspaces:[...good,matched],aero:{aerodromes:[]}},{cycle:'2026-11-26',cities:[]}).airspaces.data;
      return {good:good.map(s=>({code:s.code,key:s.key,type:s.type,rings:s.rings.length})),bad:bad.map(s=>Object.hasOwn(s,'code')),
        count,matched:matched.code,wrong:Object.hasOwn(wrong,'code'),ambiguous:Object.hasOwn(ambiguous,'code'),unreadLimits:[badUnit,badRef],conflicts:[Object.hasOwn(conflicting,'code'),Object.hasOwn(conflicting,'lower'),old.lower,Object.hasOwn(old,'upper')],metadata:[matched.lower,matched.upper,matched.hours,matched.act,matched.rem],exported:exported.map(s=>s.code),geometry:JSON.stringify(row.rings)===JSON.stringify(matched.rings)};
    }""")
    c.eq(got['good'],[{'code':'XXCTRL01','key':'XXCTRL01','type':'FRA','rings':1}],what='official designator, no invented name alias')
    c.eq(got['bad'],[False],what='invalid source identity not published as code')
    c.eq([got['count'],got['matched'],got['wrong'],got['ambiguous'],got['geometry']],[1,'XXFRA01',False,False,True],what='exact type/name join only, no geometry change')
    c.eq(got['exported'],['XXCTRL01','XXFRA01'],what='codes retained by publication')
    c.eq(got['metadata'],['FL 200','FL 600',['H24'],'',[]],what='published vertical range and hours retained, no contour change')
    c.eq(got['conflicts'],[False,False,'FL 300',False],what='conflicting source metadata is ambiguous; existing range never blended')
    c.eq(got['unreadLimits'],['',''],what='unknown units or contradictory vertical references never become guessed limits')
    c.check_errors()
