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
