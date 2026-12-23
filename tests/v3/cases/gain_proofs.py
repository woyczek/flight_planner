"""A line of gain is PROVED (SPEC § 6, « A line of gain is proved »; the ergonomist, 3 Dec 2026): for every line of `tools/base_gains.py` that offers something, a reading of INVENTED data by
today's code yields the very piece that the words of the line announce. The invented data has the structure of the publisher, field names included, or goes through the suite's converter of that
publisher. What is proved is the READING; not that the publisher fills the field.

Why: the line of version 29 announced the remarks of the areas of the United States and Canada for five versions while no reading ever brought them, and no case turned red.

Rules covered
  * K1282 the guard: every line that offers something, and each country or source of its scope, has its proof, written for the words the line has today; a re-reading line is carried by `sources`;
  * K1305 to K1309 the scope (SOG-0791): each of the five lines once scoped by country is offered with a file of its source and not on openAIP alone;
  * K1283 to K1292 the proofs, one by line (the two lines of version 34 in K1290, the two first pieces of Ireland in K1291), K1320 for version 36, and K1391 for the third piece of Ireland (the ENR 4.1);
  * K1693 the line of version 37 (the magnetic declination): the SIA and the airport layer of openAIP bring the grid `magvar`, and the line is offered with the AIXM file or the airport layer, built before 37;
  * K2803 the line of version 38 (the nature of the aerodromes of openAIP): its words in four languages, offered with the airport layer of openAIP built before 38, only offered (the status runs nothing);
  * K1321 the merge of the openAIP areas published without a kind (version 36): never a double of a named controlled airspace, never a tier lost;
  * K1325 the line of version 36 names the layer of the class E areas and the Map as the Map writes them, in the four languages, and holds only while the Map
    files an area without a type of class A to D with the TMA / CTR and one of class E in « Autres espaces ».
"""
import contextlib
import datetime
import io
import json
import os
import sys
import tempfile
import urllib.error
import urllib.parse
import zipfile
from pathlib import Path
from unittest.mock import patch

from lib import ROOT, case, tx_row

from cases.space_readers import _dah, _read, _ukmil

RULE = 'the ergonomist, 3 Dec 2026: a line of gain has a case that shows, on invented data, that the reading brings what it says'


def _tools():
    path = str(ROOT / 'tools')
    if path not in sys.path:
        sys.path.insert(0, path)


# the base file of the airspaces of a zone, as a reading writes it: the parsed objects merged into an empty base, then the bodies of the zone
_WRITTEN = """
  const written = (zone, ...parsed) => {
    const base = { airspaces: [], aero: { points: [], navaids: [], aerodromes: [], vrp: [], airways: [] } };
    for (const p of parsed) w.AeroSources.merge(base, p);
    return JSON.parse(JSON.stringify(w.SiaBase.zoneBodies(zone, base, { cycle: '2026-11-26', cities: [] }).airspaces.data));
  };
"""

# the SIA, from its two files of a cycle, through the build of the zones as the page publishes them (SiaBase.buildZones)
_SIA_BUILD = """
  const files = [new w.File([arg.xmlsia], 'XML_SIA_2026-11-26.xml', { type: 'text/xml' }), new w.File([arg.aixm], 'AIXM4.5_all_FR_OM_2026-11-26.xml', { type: 'text/xml' })];
  let out = null;
  await w.SiaBase.buildZones(files, { zones: ['fr'], cycle: '2026-11-26', onZone: (zone, texts) => { out = JSON.parse(texts['airspaces.json']).data; } });
  return out;
"""

_RING = '45.0,1.0 45.0,2.0 46.0,2.0 46.0,1.0 45.0,1.0'


def _xml_sia(spaces):
    """[(pk, type, name, usual name)] → an XML_SIA with its own tags."""
    esp = ''.join(f'<Espace pk="{pk}" lk="[LF][{t} {n}]"><Territoire pk="100" lk="[LF]"/><TypeEspace>{t}</TypeEspace><Nom>{n}</Nom></Espace>' for pk, t, n, _u in spaces)
    part = ''.join(f'<Partie pk="{pk}0"><Espace pk="{pk}"/><NomPartie>.</NomPartie>' + (f'<NomUsuel>{u}</NomUsuel>' if u else '') + f'<Geometrie>{_RING}</Geometrie></Partie>' for pk, _t, _n, u in spaces)
    return f'<?xml version="1.0" encoding="UTF-8"?><SiaExport><EspaceS>{esp}</EspaceS><PartieS>{part}</PartieS></SiaExport>'


def _ase(mid, kind, ident, name, extra='', local=''):
    return (f'<Ase><AseUid mid="{mid}"><codeType>{kind}</codeType><codeId>{ident}</codeId></AseUid>' + (f'<txtLocalType>{local}</txtLocalType>' if local else '')
            + f'<txtName>{name}</txtName>{extra}</Ase>')


def _vertical(lower, upper):
    """((code, value, unit), (code, value, unit)) → the six tags of AIXM 4.5."""
    return ''.join(f'<codeDistVer{s}>{c}</codeDistVer{s}><valDistVer{s}>{v}</valDistVer{s}><uomDistVer{s}>{u}</uomDistVer{s}>' for s, (c, v, u) in (('Upper', upper), ('Lower', lower)))


def _abd(mid):
    corners = ((45, 1), (45, 2), (46, 2), (46, 1), (45, 1))
    return f'<Abd><AbdUid><AseUid mid="{mid}"/></AbdUid>' + ''.join(f'<Avx><codeType>GRC</codeType><geoLat>{a:02d}0000N</geoLat><geoLong>{o:03d}0000E</geoLong></Avx>' for a, o in corners) + '</Abd>'


# ---------------------------------------------------------------- version 29
@case('K1283', 'Gain proved (v29, France): the usual names of the R, D and P areas reach the base, from the XML_SIA and the AIXM 4.5 of a cycle through the build of the page', 'K', tags=('aerodb', 'gains'), phone=False, rule=RULE)
def k1283(c):
    areas = (('1', 'R', '12', 'INVENTED BAY'), ('2', 'D', '3', 'INVENTED RANGE'), ('3', 'P', '4', 'INVENTED PLANT'))
    vertical = _vertical(('HEI', '0', 'FT'), ('STD', '80', 'FL'))
    aixm = ('<?xml version="1.0"?><AIXM-Snapshot>' + ''.join(_ase(pk, t, f'LF{t}{n}', n, vertical) + _abd(pk) for pk, t, n, _u in areas) + '</AIXM-Snapshot>')
    got = _read(c, _SIA_BUILD, {'xmlsia': _xml_sia(areas), 'aixm': aixm})
    c.eq(sorted((a['type'], a['key'], a.get('uname')) for a in got), [('D', 'LFD3', 'INVENTED RANGE'), ('P', 'LFP4', 'INVENTED PLANT'), ('R', 'LFR12', 'INVENTED BAY')],
         'each area of the base file of France carries its usual name', what='usual names')


# the 32 attributes of the public description of the layer « Special_Use_Airspace » of the FAA (read 3 Dec 2026; the two computed ones of the shape left out), with invented values
def _faa_special(name, hours):
    p = dict.fromkeys(('OBJECTID', 'GLOBAL_ID', 'NAME', 'TYPE_CODE', 'CLASS', 'UPPER_DESC', 'UPPER_VAL', 'UPPER_UOM', 'UPPER_CODE', 'LOWER_DESC', 'LOWER_VAL', 'LOWER_UOM', 'LOWER_CODE', 'LEVEL_CODE', 'CITY',
                       'STATE', 'COUNTRY', 'CONT_AGENT', 'COMM_NAME', 'SECTOR', 'ONSHORE', 'EXCLUSION', 'TIMESOFUSE', 'GMTOFFSET', 'DST_CODE', 'REMARKS', 'AK_LOW', 'AK_HIGH', 'US_LOW', 'US_HIGH', 'US_AREA', 'PACIFIC'))
    p.update(OBJECTID=1, GLOBAL_ID='INVENTED-0001', NAME=name, TYPE_CODE='R', UPPER_VAL='180', UPPER_UOM='FL', UPPER_CODE='STD', LOWER_VAL='500', LOWER_UOM='FT', LOWER_CODE='SFC',
             CONT_AGENT='INVENTED CENTER', TIMESOFUSE=hours, REMARKS='INVENTED REMARK', COUNTRY='UNITED STATES')
    ring = [[-100.0, 40.0], [-99.0, 40.0], [-99.0, 41.0], [-100.0, 41.0], [-100.0, 40.0]]
    return {'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'properties': p, 'geometry': {'type': 'Polygon', 'coordinates': [ring]}}]}


@case('K1284', 'Gain proved (v29, United States and Canada): the hours of the areas are read as hours — the Special Use Airspace of the FAA (TIMESOFUSE) and the fiches of NAV CANADA through the converter reach the base with `hours`',
      'K', tags=('aerodb', 'gains'), phone=False, rule=RULE + '; for the United States the proof is of the special use airspace: the class airspace and the military training routes have no hours read')
def k1284(c):
    canada = _dah()
    got = _read(c, _WRITTEN + """
      const us = written('us', w.AeroSources.geojson(arg.us, 'faa_sua.geojson'));
      const ca = written('ca', w.AeroSources.geojson(arg.ca, 'navcan_dah.geojson'));
      return { us: us.map(a => [a.name, a.hours || null]), ca: ca.map(a => [a.key, a.hours || null]) };
    """, {'us': _faa_special('INVENTED R-1', '0700 - 1900, MON - FRI'), 'ca': canada})
    c.eq(got['us'], [['INVENTED R-1', ['0700 - 1900, MON - FRI']]], 'United States: the base file carries the hours of the special use airspace', what='us')
    wanted = sorted([f['properties']['designator'], [f['properties']['TIMESOFUSE']]] for f in canada['features'])
    c.eq((len(wanted), sorted(got['ca'])), (4, wanted), 'Canada: the base file carries the hours of the four fiches, as the converter reads them', what='ca')


@case('K1285', 'Gain proved (v29, openAIP): the hours of the areas are better read — the days and times that openAIP publishes are written as hours, and its default « 00:00-00:00 » is not read as « all day »',
      'K', tags=('aerodb', 'gains'), phone=False, rule=RULE)
def k1285(c):
    def area(name, lat, hours, **more):      # each with its own outline: two areas of one outline are one area for the merge
        ring = [[1.0, lat], [2.0, lat], [2.0, lat + .5], [1.0, lat]]
        p = {'_id': name, 'name': name, 'type': 1, 'icaoClass': 8, 'country': 'FR', 'byNotam': False, 'onRequest': False, 'onDemand': False, 'specialAgreement': False,
             'hoursOfOperation': {'operatingHours': hours}, 'upperLimit': {'value': 100, 'unit': 6, 'referenceDatum': 2}, 'lowerLimit': {'value': 0, 'unit': 1, 'referenceDatum': 0}, **more}
        return {'type': 'Feature', 'properties': p, 'geometry': {'type': 'Polygon', 'coordinates': [ring]}}
    day = lambda d, a, b: {'dayOfWeek': d, 'startTime': a, 'endTime': b, 'byNotam': False, 'sunrise': False, 'sunset': False, 'publicHolidaysExcluded': False}
    features = [area('INVENTED WEEK', 44.0, [day(d, '08:00', '17:00') for d in range(5)]), area('INVENTED DEFAULT', 45.0, [day(d, '00:00', '00:00') for d in range(7)]),
                area('INVENTED NOTAM', 46.0, [], byNotam=True)]
    got = _read(c, _WRITTEN + "return written('fr', w.AeroSources.geojson(arg, 'fr_asp.geojson')).map(a => [a.name, a.hours || null]);", {'type': 'FeatureCollection', 'features': features})
    c.eq(sorted(got), [['INVENTED DEFAULT', None], ['INVENTED NOTAM', ['BY NOTAM']], ['INVENTED WEEK', ['MON-FRI 08:00-17:00']]],
         'the published days and times are hours of the base file; the default writes nothing; « by NOTAM » is said', what='openaip hours')


# ---------------------------------------------------------------- version 36 (openAIP, areas published without a kind)
def _area(name, kind, cls, floor=0, lat=44.0):
    """An invented openAIP area: the published numbers of its kind and class; `floor` 0 is the ground, else a flight level."""
    lower = {'value': 0, 'unit': 1, 'referenceDatum': 0} if not floor else {'value': floor, 'unit': 6, 'referenceDatum': 2}
    p = {'_id': name, 'name': name, 'type': kind, 'icaoClass': cls, 'country': 'FR', 'upperLimit': {'value': 195, 'unit': 6, 'referenceDatum': 2}, 'lowerLimit': lower}
    return {'type': 'Feature', 'properties': p, 'geometry': {'type': 'Polygon', 'coordinates': [[[1.0, lat], [2.0, lat], [2.0, lat + .5], [1.0, lat]]]}}


@case('K1320', 'Gain proved (v36, openAIP): the areas published without a kind and classed A to E are read into the base with their class and limits, the kind stays unknown; classes F and G stay out; '
      'the line is offered to a country that holds the airspace file of openAIP, built before version 36', 'K', tags=('aerodb', 'gains'), phone=False, rule=RULE)
def k1320(c):
    features = [_area(f'INVENTED CLASS {x}', 0, i, lat=40.0 + i) for i, x in enumerate('ABCDEFG')]
    got = _read(c, _WRITTEN + "return written('fr', w.AeroSources.geojson(arg, 'fr_asp.geojson')).map(a => [a.name, a.type, a.cls, a.lower, a.upper]);",
                {'type': 'FeatureCollection', 'features': features})
    c.eq(sorted(got), [[f'INVENTED CLASS {x}', 'OTHER', x, 'SFC', 'FL 195'] for x in 'ABCDE'],
         'the five controlled classes are in the base file, kind unknown, limits as published; F and G are not', what='untyped areas')
    offered = _offered('v36-openaip-untyped', {'airspaces': ('us', 35, ['openaip/us_asp.geojson']), 'airports alone': ('us', 35, ['openaip/us_apt.geojson']),
                                               'built by 36': ('us', 36, ['openaip/us_asp.geojson'])})
    c.eq(offered, {'airspaces': _SEEN, 'airports alone': _NOT, 'built by 36': _NOT}, 'offered with the airspace file of openAIP only, and not once rebuilt', what='scope')


@case('K1321', 'openAIP areas published without a kind: one of the same outline, floor and class as a named controlled airspace is its double and is left out, whatever the order of reading; '
      'another floor, another class or a restricted area of that outline keeps both', 'K', tags=('aerodb', 'gains'), phone=False, rule=RULE)
def k1321(c):
    js = _WRITTEN + """
      const ring = [[44, 1], [44, 2], [44.5, 2], [44, 1]];
      const official = (type, cls, lower) => ({ airspaces: [{ src: 'sia', type, cls, name: 'OFFICIAL ' + type, lower, upper: 'FL 195', rings: [ring] }] });
      const open = list => w.AeroSources.geojson({ type: 'FeatureCollection', features: list }, 'fr_asp.geojson');
      const names = (...parts) => written('fr', ...parts).map(a => a.name).sort();
      const [d, c, tier] = [open([arg.d]), open([arg.c]), open([arg.tier])];
      return { after: names(official('CTR', 'D', 'SFC'), d), before: names(d, official('CTR', 'D', 'SFC')), bare: names(official('TMA', '', 'SFC'), d),
        layered: names(d, { ...official('CTR', 'D', 'SFC'), layered: true }), otherClass: names(official('CTR', 'D', 'SFC'), c),
        otherFloor: names(official('CTR', 'D', 'SFC'), tier), restricted: names(official('R', '', 'SFC'), d),
        tiers: names(open([arg.d, arg.tier])), twice: names(d, d) };"""
    got = _read(c, js, {'d': _area('INVENTED AREA', 0, 3), 'c': _area('INVENTED AREA C', 0, 2), 'tier': _area('INVENTED AREA', 0, 3, floor=65)})
    c.eq(got, {'after': ['OFFICIAL CTR'], 'before': ['OFFICIAL CTR'], 'bare': ['OFFICIAL TMA'], 'layered': ['OFFICIAL CTR'],
               'otherClass': ['INVENTED AREA C', 'OFFICIAL CTR'], 'otherFloor': ['INVENTED AREA', 'OFFICIAL CTR'], 'restricted': ['INVENTED AREA', 'OFFICIAL R'],
               'tiers': ['INVENTED AREA', 'INVENTED AREA'], 'twice': ['INVENTED AREA']},
         'no double of a named controlled airspace, no tier lost', what=str(got))


_MAPS_TEXTS = 'modules/maps/texts.js'


def _unnamed(label, title, layer, layers):
    """The languages whose phrase does not say « class E: layer X of the Map » with the words the Map writes: its title, the name of the layer, the word « layer »."""
    form = (('classe E : couche « {n} » de la {m}', 'couche'), ('class E: “{n}” layer of the {m}', 'layer'), ('Klasse E: Ebene „{n}“ der {m}', 'Ebene'),
            ('clase E: capa «{n}» del {m}', 'capa'))
    return [lang for i, (lang, (phrase, word)) in enumerate(zip(('fr', 'en', 'de', 'es'), form))
            if phrase.format(m=title[i], n=layer[i]) not in label[i] or not layers[i].lower().startswith(word.lower())]


# the layer family the Map gives an airspace published without a type, class by class, through the two functions it draws with
# (MapsRender.familyType, then groupOf of layers.js); `rule` swaps the first for a wrong one, for the counter-proofs
_FAMILIES = """async (rule) => {
  const L = await import('/modules/maps/layers.js');
  const family = rule === 'none' ? a => a.type : rule === 'all' ? a => (a.type === 'OTHER' && a.cls ? 'CTA' : a.type) : window.MapsRender.familyType;
  return Object.fromEntries(['A', 'B', 'C', 'D', 'E'].map(cls => [cls, L.groupOf(family({ type: 'OTHER', cls }))]));
}"""


def _misranked(groups):
    """The classes that are not where the line of version 36 puts them: A to D without type with « Espaces TMA / CTR », E in « Autres espaces »."""
    return [cls for cls, group in sorted(groups.items()) if group != ('asOther' if cls == 'E' else 'asTma')]


@case('K1325', 'The line of gain of version 36 says where its class E airspaces are seen: the layer « Autres espaces » of the Map, each written as the Map writes it in the four languages; a layer '
      'renamed on the Map alone is red; so is a Map that no longer files an airspace without a type of class A to D with « Espaces TMA / CTR », or one of class E in « Autres espaces »', 'K', tags=('gains', 'maps'), phone=False, rule='the ergonomist, 3 Dec 2026: the line of version 36 names the layer of the Map where its class E airspaces are seen (SOG-0797: classes A to D go with the TMA / CTR); the ergonomics relay, 4 Dec 2026: the line is tied to that filing')
def k1325(c):
    _tools()
    import base_gains as G
    label = next(g for g in G.GAINS if g['id'] == 'v36-openaip-untyped')['label']
    title, layers = tx_row(_MAPS_TEXTS, 'title'), tx_row(_MAPS_TEXTS, 'layers')
    names = [tx_row(_MAPS_TEXTS, 'asOther', after='layerNames', n=n) for n in (0, 1)]
    c.eq([_unnamed(label, title, name, layers) for name in names], [[], []], 'each phrase names the class E layer and the Map, in both lists of layer names of the Map', what=str(label))
    renamed = [names[0][0], names[0][1], 'Sonstige Lufträume', names[0][3]]
    c.eq(_unnamed(label, title, renamed, layers), ['de'], 'a layer renamed on the Map alone is seen', what='counter: layer')
    c.eq(_unnamed(label, ['Plan', *title[1:]], names[0], layers), ['fr'], 'a Map renamed alone is seen', what='counter: title')
    c.eq(_unnamed(label, title, names[0], [*layers[:3], 'Niveles']), ['es'], 'another word for « layer » on the Map is seen', what='counter: word')
    c.open('maps', flight=True)
    c.ready('maps')
    c.eq(_misranked(c.js(_FAMILIES, 'map')), [], 'on the Map, an airspace without a type of class A to D goes with « Espaces TMA / CTR », one of class E with « Autres espaces »', what='filing')
    c.eq(_misranked(c.js(_FAMILIES, 'none')), ['A', 'B', 'C', 'D'], 'a Map that leaves every airspace without a type in « Autres espaces » is seen', what='counter: filing before SOG-0797')
    c.eq(_misranked(c.js(_FAMILIES, 'all')), ['E'], 'a Map that takes class E with the controlled airspaces is seen', what='counter: class E')


# ---------------------------------------------------------------- versions 30 and 31 (AIXM 5.1)
_AIXM51 = ('<?xml version="1.0"?><message:AIXMBasicMessage xmlns:message="http://www.aixm.aero/schema/5.1.1/message" xmlns:aixm="http://www.aixm.aero/schema/5.1.1" '
           'xmlns:gml="http://www.opengis.net/gml/3.2" xmlns:xlink="http://www.w3.org/1999/xlink">')


def _asp51(uid, typ, name, box=None, local='', cls='', depends=''):
    ring = ''
    if box:
        la, lo = box
        corners = ((la, lo), (la, lo + 0.5), (la + 0.5, lo + 0.5), (la + 0.5, lo), (la, lo))
        ring = ('<gml:PolygonPatch><gml:exterior><gml:Ring><gml:curveMember><gml:Curve><gml:segments><gml:GeodesicString>' + ''.join(f'<gml:pos>{a} {o}</gml:pos>' for a, o in corners)
                + '</gml:GeodesicString></gml:segments></gml:Curve></gml:curveMember></gml:Ring></gml:exterior></gml:PolygonPatch>')
    dependency = (f'<aixm:contributorAirspace><aixm:AirspaceVolumeDependency><aixm:dependency>HORZ_PROJECTION</aixm:dependency><aixm:theAirspace xlink:href="urn:uuid:{depends}"/>'
                  '</aixm:AirspaceVolumeDependency></aixm:contributorAirspace>') if depends else ''
    return (f'<message:hasMember><aixm:Airspace gml:id="id.{uid}"><gml:identifier codeSpace="urn:uuid:">{uid}</gml:identifier><aixm:timeSlice><aixm:AirspaceTimeSlice><aixm:interpretation>BASELINE</aixm:interpretation>'
            f'<aixm:type>{typ}</aixm:type><aixm:designator>{uid.upper()}</aixm:designator>' + (f'<aixm:localType>{local}</aixm:localType>' if local else '') + f'<aixm:name>{name}</aixm:name>'
            + (f'<aixm:classification>{cls}</aixm:classification>' if cls else '')
            + '<aixm:geometryComponent><aixm:AirspaceGeometryComponent><aixm:theAirspaceVolume><aixm:AirspaceVolume><aixm:upperLimit uom="FL">95</aixm:upperLimit><aixm:upperLimitReference>STD</aixm:upperLimitReference>'
              '<aixm:lowerLimit uom="FT">2500</aixm:lowerLimit><aixm:lowerLimitReference>MSL</aixm:lowerLimitReference><aixm:horizontalProjection><aixm:Surface srsName="urn:ogc:def:crs:EPSG::4326"><gml:patches>'
            + ring + '</gml:patches></aixm:Surface></aixm:horizontalProjection>' + dependency
            + '</aixm:AirspaceVolume></aixm:theAirspaceVolume></aixm:AirspaceGeometryComponent></aixm:geometryComponent></aixm:AirspaceTimeSlice></aixm:timeSlice></aixm:Airspace></message:hasMember>')


@case('K1286', 'Gain proved (v30, Germany): the controlled airspaces and areas of the DFS dataset — CTR, TMA, R, D, RMZ, TMZ, ATZ — are each read with their kind and limits into the base',
      'K', tags=('aerodb', 'gains'), phone=False, rule=RULE)
def k1286(c):
    rows = (('EDDX', 'CTR', 'INVENTED CITY', '', 'D'), ('TSTA', 'CLASS', 'INVENTED STEP', '', 'C'), ('EDR9', 'R', 'INVENTED R', '', ''), ('EDD19A', 'OTHER:D_AMC', 'INVENTED D', '', ''),
            ('RMZ1', 'RAS', 'INVENTED RADIO', 'RMZ', ''), ('TMZ1', 'RAS', 'INVENTED TRANSPONDER', 'TMZ', ''), ('ATZ1', 'RAS', 'INVENTED FIELD', 'ATZ', ''))
    xml = _AIXM51 + ''.join(_asp51(uid, typ, name, (50.0 + i, 8.0), local, cls) for i, (uid, typ, name, local, cls) in enumerate(rows)) + '</message:AIXMBasicMessage>'
    got = _read(c, _WRITTEN + "return written('de', w.AeroSources.aixm5(arg, { source: 'dfs' })).map(a => [a.type, a.lower, a.upper, a.rings.length]);", xml)
    c.eq(sorted(got), sorted([t, '2500 ft AMSL', 'FL 95', 1] for t in ('CTR', 'TMA', 'R', 'D', 'RMZ', 'TMZ', 'ATZ')), 'one space of each of the seven kinds, with its published limits and its outline', what='dfs kinds')


@case('K1287', 'Gain proved (v31, United Kingdom): the London UIR, whose outline is that of the London FIR by dependency, and the free-route areas of the AIXM 5.1 file reach the base',
      'K', tags=('aerodb', 'gains'), phone=False, rule=RULE)
def k1287(c):
    xml = (_AIXM51 + _asp51('fir1', 'FIR', 'LONDON FIR', (50.0, -2.0)) + _asp51('uir1', 'UIR', 'LONDON UIR', depends='fir1')
           + _asp51('fra1', 'RAS', 'EGTT FRA WEST (INVENTED)', (51.0, -6.0)) + '</message:AIXMBasicMessage>')
    got = _read(c, _WRITTEN + "return written('gb', w.AeroSources.aixm5(arg)).map(a => [a.type, a.name, a.rings]);", xml)
    by = {name: (kind, rings) for kind, name, rings in got}
    c.eq(sorted((k, n) for n, (k, _r) in by.items()), [('FIR', 'LONDON FIR'), ('FRA', 'EGTT FRA WEST (INVENTED)'), ('UIR', 'LONDON UIR')], 'the UIR and the free-route area are in the base file', what='uir and fra')
    c.eq(by.get('LONDON UIR', ('', None))[1], by.get('LONDON FIR', ('', []))[1], 'the UIR has the outline of the FIR it points to', what='outline')


# ---------------------------------------------------------------- version 33
@case('K1289', 'Gain proved (v33, France): the vertical limits and the hours of a FIR, a UIR and a free-route area reach the base, from the AIXM 4.5 of the SIA joined to the XML_SIA space through the build of the page',
      'K', tags=('aerodb', 'gains'), phone=False, rule=RULE)
def k1289(c):
    areas = (('1', 'FIR', 'INVENTED', ''), ('2', 'UIR', 'INVENTED', ''), ('3', 'FRA', 'INVENTED FRA - NORTH CELL', ''))
    aixm = ('<?xml version="1.0"?><AIXM-Snapshot>'
            + _ase('1', 'FIR', 'LFXX', 'INVENTED', _vertical(('HEI', '0', 'FT'), ('STD', '195', 'FL')) + '<Att><codeWorkHr>H24</codeWorkHr></Att>')
            + _ase('2', 'UIR', 'LFYY', 'INVENTED', _vertical(('STD', '195', 'FL'), ('STD', '660', 'FL')) + '<Att><txtRmkWorkHr>INVENTED HOURS</txtRmkWorkHr></Att>')
            + _ase('3', 'RAS', 'LFXXFRAN', 'INVENTED FRA - NORTH CELL', _vertical(('STD', '200', 'FL'), ('STD', '600', 'FL'))
                   + '<Att><Timsh><codeTimeRef>UTC</codeTimeRef><codeDay>MON</codeDay><codeDayTil>FRI</codeDayTil><timeWef>06:00</timeWef><timeTil>20:00</timeTil></Timsh></Att>', 'FRA')
            + '</AIXM-Snapshot>')
    got = _read(c, _SIA_BUILD, {'xmlsia': _xml_sia(areas), 'aixm': aixm})
    c.eq(sorted((a['type'], a.get('lower'), a.get('upper'), a.get('hours')) for a in got),
         [('FIR', 'SFC', 'FL 195', ['H24']), ('FRA', 'FL 200', 'FL 600', ['MON-FRI 06:00-20:00 UTC']), ('UIR', 'FL 195', 'FL 660', ['INVENTED HOURS'])],
         'the three volumes of the base file carry their published limits and hours', what='volumes')


# ---------------------------------------------------------------- version 34
@case('K1290', 'Gains proved (v34, NAV CANADA and the UK Military AIP): the remarks that their converters write — an excluded part and a ceiling set by NOTAM, the nature of an area to avoid — reach the base',
      'K', tags=('aerodb', 'gains'), phone=False, rule=RULE)
def k1290(c):
    _tools()
    import navcan_dah as NC
    at = lambda lat, lon: f'N{lat}°00\'00" W{lon:03d}°00\'00"'
    outline = f'a line beginning at {at(46, 75)} to {at(46, 74)} to {at(47, 74)} to point of beginning'
    canada = NC.geojson(NC.areas(['5.1 DANGER AREAS', '5.2 RESTRICTED AREAS', 'CYR995 INVENTED REMARK, XX', f'The airspace within the area bounded by {outline} Excluding the airspace of the invented corridor.',
                                  'Designated Altitude – Surface to 5000´ or as specified by NOTAM', 'Time of Designation – Day', 'Controlling Agency – INVENTED CENTRE', '6. DESIGNATION OF CONTROLLED AIRSPACE']))
    ukmil = _ukmil()
    got = _read(c, _WRITTEN + """
      const ca = written('ca', w.AeroSources.geojson(arg.ca, 'navcan_dah.geojson'));
      const gb = written('gb', w.AeroSources.geojson(arg.gb, 'ukmil_enr52.geojson'));
      return { ca: ca.map(a => [a.key, a.rem || []]), gb: gb.map(a => [a.name, a.rem || []]) };
    """, {'ca': canada, 'gb': ukmil})
    published = canada['features'][0]['properties']['remarks'] if canada['features'] else ''
    c.ok(published.startswith('Excluding') and 'plafond fixé par NOTAM' in published, published, 'the converter of NAV CANADA writes both remarks of the invented fiche')
    c.eq(got['ca'], [['CYR995', [published]]], 'NAV CANADA: the remarks are in the base file', what='navcan')
    wanted = {f['properties']['name']: f['properties'].get('remarks') for f in ukmil['features']}
    tvaa = 'TVAA (Thames Valley Avoidance Area)'
    c.ok(bool(wanted.get(tvaa)), wanted, 'the converter of the UK Military AIP writes the nature of the area to avoid')
    c.eq(dict((n, r) for n, r in got['gb']).get(tvaa), [wanted.get(tvaa)], 'UK Military AIP: the remarks are in the base file', what='ukmil')


# ---------------------------------------------------------------- the pieces
@case('K1291', 'Pieces proved (Ireland): a download of the AirNav pages writes a file that carries the direction of the airways, their ceilings and their minimum altitudes by leg, the status sees both pieces, and the reading of the page keeps them in the airways',
      'K', tags=('airnav', 'gains'), phone=False, rule=RULE)
def k1291(c):
    _tools()
    from cases.airnav_directions import with_mea
    from cases.base_sources import _Net, _mods
    _RJ, _BS, AF, _DS = _mods()
    import base_gains as G
    from regen import base_state as ST
    fx = ROOT / 'frame' / 'aerodb' / 'test' / 'fixtures' / 'airnav'
    routes = {'aeronautical-information-management': (fx / 'aim-extract.html').read_bytes(), 'EI-ENR-4.4-en-IE.html': (fx / 'EI-ENR-4.4-extract.html').read_bytes(),
              'EI-ENR-3.3-en-IE.html': with_mea('5000 FT').encode('utf-8'), 'EI-ENR-4.1-en-IE.html': (ROOT / 'tests' / 'fixtures' / 'enr_navaid_join' / 'navaids.html').read_bytes()}
    lines = [g for g in G.GAINS if g['id'] in ('ie-airway-direction', 'ie-airway-ceilings')]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        (data / 'sia' / 'zones' / 'ie').mkdir(parents=True)
        before = [ST.piece_present(str(data), g) for g in lines]
        with _Net(AF, routes):
            files, errors = AF.airnav(str(data))
        after = [ST.piece_present(str(data), g) for g in lines]
        c.eq((len(lines), before, errors, after), (2, [False, False], [], [True, True]), 'the two pieces are absent before the download and present after it', what='pieces')
        written = json.loads((data / 'sia' / 'zones' / 'ie' / files[0]['name']).read_text(encoding='utf-8'))
    # the two ends of the invented airway are beacon and point that the base of a station holds from its other pages and sources
    got = _read(c, """
      const p = w.AeroSources.geojson(arg, 'airnav_ie.geojson');
      p.aero.airways = w.AeroSources.resolveAirways(p.aero.airways, p.aero.points, [{ id: 'TSD', lat: 52.0, lon: -7.3 }, { id: 'TSTAC', lat: 52.5, lon: -7.0 }]);
      const base = { airspaces: [], aero: { points: [], navaids: [], aerodromes: [], vrp: [], airways: [] } };
      w.AeroSources.merge(base, p);
      return JSON.parse(JSON.stringify(w.SiaBase.zoneBodies('ie', base, { cycle: '2026-11-26', cities: [] }).airways.data));
    """, written)
    c.eq([(x['route'], x.get('dir'), x.get('levelDirections'), x.get('directionBands'), x.get('directionFloors')) for x in got],
         [('Z999', 'F', {'F': ['odd']}, {'F': {'upper': 24000, 'upperExclusive': False}}, {'F': 5000})],
         'in the airways of the base file: the direction, the ceiling of the leg and its minimum altitude', what='legs')


@case('K1391', 'Piece proved (Ireland, the ENR 4.1): the download takes the ENR 4.1 with the two other sections and gives the reader the declared datum — a route point that the ENR 3.3 names by its navaid alone gets the position of that navaid, and the two true legs go through it where the older reading jumped over it; the file carries the mark of the join, which the line « airways better read » looks for, with three documents; an ENR 4.1 that the host refuses, and a page over the bound of the request, leave the file in place',
      'K', static=True, tags=('airnav', 'gains'),
      rule='the ergonomist, 4 Dec 2026 (through the relay): the two fixes of the Irish reader enter with the intake of the ENR 4.1 and of the datum; same host; a line of gain « better », an update with download, the documents counted by the code; all or nothing')
def k1391(c):
    _tools()
    from cases.base_sources import _Net, _mods
    _RJ, BS, AF, _DS = _mods()
    import io
    from unittest.mock import patch
    import base_gains as G
    from regen import base_state as ST
    fx = ROOT / 'frame' / 'aerodb' / 'test' / 'fixtures' / 'airnav'
    nav = ROOT / 'tests' / 'fixtures' / 'enr_navaid_join'
    point = lambda name, place: f'<tr class="Table-row-type-2 "><td></td><td><span class="Significant-point-description">{name}</span></td><td colspan="3">{place}</td></tr>'
    leg = lambda nm: f'<tr class="Table-row-type-3 "><td><span class="Route-segment-length">{nm}<br/></span></td></tr>'
    route = ('<table id="Z1" class="ENR-table">' + point('AAAAA', '510000N 0070000W') + leg('57.0 NM') + point('TEST DVOR/DME (TSD)', ' ') + leg('33.0 NM')
             + point('CCCCC', '523000N 0070000W') + '</table>')      # invented: the middle point is named by its navaid, no position printed
    pages = {'aeronautical-information-management': (fx / 'aim-extract.html').read_bytes(), 'EI-ENR-4.4-en-IE.html': (fx / 'EI-ENR-4.4-extract.html').read_bytes(),
             'EI-ENR-3.3-en-IE.html': route.encode('utf-8'), 'EI-ENR-4.1-en-IE.html': (nav / 'navaids.html').read_bytes()}
    line = [g for g in G.GAINS if g['id'] == 'ie-airway-navaids']
    c.eq((len(line), line[0]['kind'], line[0]['source'], G.public(line[0]).get('pages')), (1, 'better', 'airnav', 3), 'one line, better, a piece of the source airnav: three documents, counted on the profile', what='line')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        (data / 'sia' / 'zones' / 'ie').mkdir(parents=True)
        path = data / 'sia' / 'zones' / 'ie' / 'airnav_ie_enr_20261029.geojson'
        old = json.dumps({'type': 'FeatureCollection', 'features': [], 'directionAudit': {'complete': True}, 'levelNotes': {'ceilings': 0, 'minima': 0}}).encode('utf-8')      # read without the ENR 4.1
        path.write_bytes(old)
        c.eq((AF.airnav_has_direction(str(path)), ST.piece_present(str(data), line[0])), (False, False), 'a file read without the ENR 4.1 lacks the mark: it is read again, the piece is absent', what='before')
        with _Net(AF, {**pages, 'EI-ENR-4.1-en-IE.html': ('http', 503)}):
            out, err = AF.airnav(str(data))
        c.eq((out, [BS.classify(e)['error'] for e in err], path.read_bytes() == old), ([], ['http'], True), 'the host refuses the ENR 4.1: said, nothing is written, the file in place is the same bytes', what='all or nothing')
        # a page over the bound, through the real get() of the launcher (only the opening of the request is replaced): the download stops, the file stays
        class Answer(io.BytesIO):
            headers = {}
        for big in pages:
            served = {**pages, big: pages[big] + b' ' * AF.AIRNAV_PAGE_BYTES}
            with patch.object(AF, '_open', lambda req, timeout, quiet, served=served: Answer(next(v for k, v in served.items() if req.full_url.endswith(k)))):
                out, err = AF.airnav(str(data))
            c.eq((out, len(err), 'téléchargement arrêté' in ''.join(err), path.read_bytes() == old), ([], 1, True, True), 'a page over the bound: the download stops, nothing is written, the file in place is the same bytes', what='too long ' + big)
        with _Net(AF, pages) as net:
            out, err = AF.airnav(str(data))
        c.eq((err, [f['unchanged'] for f in out], [u.rsplit('/', 1)[-1] for u, _ in net.calls]),
             ([], [False], ['aeronautical-information-management', 'EI-ENR-4.4-en-IE.html', 'EI-ENR-3.3-en-IE.html', 'EI-ENR-4.1-en-IE.html']), 'the AIM page and three sections', what='requests')
        c.eq([u for u, _ in net.calls if not u.startswith('https://www.airnav.ie/')], [], 'no other host', what='host')
        got = json.loads(path.read_text(encoding='utf-8'))
        legs = [(f['properties']['a'], f['properties']['b'], f['geometry']['coordinates']) for f in got['features'] if f['properties'].get('sog') == 'airway']
        c.eq(legs, [('AAAAA', 'TSD', [[-7.0, 51.0], [-7.0, 51.95]]), ('TSD', 'CCCCC', [[-7.0, 51.95], [-7.0, 52.5]])], 'the two legs go through the navaid at the position that the ENR 4.1 prints; no leg from AAAAA to CCCCC', what='legs')
        declared = 'WGS-84: ICAO Annex 15 horizontal reference system, stated in the AIP of Ireland, GEN 2.1; declared in the code, not read at each edition'      # the words of the ergonomist, to the letter
        c.eq((got.get('navaidJoin'), len(declared) < 200, AF.airnav_has_direction(str(path)), ST.piece_present(str(data), line[0])), ({'datum': 'WGS84', 'reference': declared}, True, True, True), 'the mark of the join, with the declared datum and its reference; the piece is there', what='mark')


@case('K1292', 'Piece proved (France): the download of the ENR 1.7.5 writes the table of the cruising levels, and with it the engine applies the semicircular rule that it did not apply without it',
      'K', static=True, tags=('route', 'gains'), rule=RULE)
def k1292(c):
    _tools()
    import aero_fetch as AF
    from route_engine import level_rule as L
    row = lambda *cells: '<tr>' + ''.join(f'<td>{x}</td>' for x in cells) + '</tr>'
    three = lambda fl: ('%d' % fl, '1 000', '{:,}'.format(fl * 100).replace(',', ' '))
    none = ('—', '—', '—')
    out = ['<html><body><table>', row('ROUTE MAGNETIQUE'), row('De 000° à 179° / From 000° to 179°', 'De 180° à 359°'), row('Vols IFR', 'Vols VFR', 'Vols IFR', 'Vols VFR')]
    for k in range(10):
        east_vfr = three(35 + 20 * (k - 1)) if k else none
        west = three(20 + 20 * k) if k < 9 else ('', '', '')
        west_vfr = three(45 + 20 * (k - 1)) if 1 <= k <= 8 else (none if k == 0 else ('', '', ''))
        out.append(row(*(three(10 + 20 * k) + east_vfr + west + west_vfr)))
    out += ['</table><table>', row('ROUTE MAGNETIQUE'), row('De 090° à 269° / From 090° to 269°', 'De 270° à 089°'), row('Vols IFR', 'Vols IFR'), row('m', 'ft', 'm', 'ft'), row('', '', '', '', *three(200), '')]
    out += [row(*three(210 + 20 * k), '', *three(220 + 20 * k), '') for k in range(10)]
    out += [row(*three(410), '', '', '', *three(430), '', '', ''), row(*three(450), '', '', '', *three(470), '', '', ''), row(*three(490), '', '', '', *three(510), '', '', ''), row('etc.', '', '', '', 'etc.', '', '', ''), '</table></body></html>']
    page = ''.join(out).encode('utf-8')
    leg = {'kind': 'AIRWAY', 'via': 'Z1', 'source_zone': 'fr', 'start': {'id': 'ZZA', 'lat': 46.0, 'lon': 1.0}, 'end': {'id': 'ZZB', 'lat': 46.0, 'lon': 3.0}}      # flown east
    aerodromes = {'ZZAA': {'lat': 46.0, 'lon': 2.0, 'magVar': 1.0}}
    saved = AF.get
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        path = os.path.join(td, 'route', 'levels_fr.json')
        without = L.fitter([leg], aerodromes, L.load(path))(0, 180)
        AF.get = lambda url, *a, **k: page
        try:
            files, errors = AF.enr17(td, today=datetime.date(2026, 11, 26))
        finally:
            AF.get = saved
        table = L.load(path)
        c.eq((errors, [f['name'] for f in files], table is not None), ([], ['levels_fr.json'], True), 'the download writes the table and the engine reads it', what='table')
        fits = L.fitter([leg], aerodromes, table)
        c.eq((without, fits(0, 170), fits(0, 180)), (True, True, False), 'without the table FL180 flown east passes unjudged; with it an odd level fits and an even one does not', what='rule')


# ---------------------------------------------------------------- version 32 : the level series by direction, source by source
# Every proof reads INVENTED input in the shape of the publisher with the profile of the source as the suite holds it: the deposit of a package or of a PDF (`base_upload.receive`), or the verb
# of the launcher on a made-up site. For a PDF, only the two bounded PDF children are replaced (the text of the pages, the positioned words, which still pass the production check).
def _v32_profile(source):
    """The profile of the source as the suite holds it, never a copy."""
    _tools()
    from aip import sources
    return sources.load()[source]


def _v32_set(source, folder):
    """The ONE derived set that the production writer laid under sia/zones/<zone of the profile>: (file name, its content)."""
    zone = _v32_profile(source)['zone']
    files = sorted((Path(folder) / 'sia' / 'zones' / zone).glob('*.geojson'))
    if len(files) != 1:
        raise AssertionError(f'{source}: one derived set expected under sia/zones/{zone}, found {[p.name for p in files]}')
    return files[0].name, json.loads(files[0].read_text(encoding='utf-8'))


def _v32_received(source, answer):
    code, body = answer
    if code != 200 or body.get('source') != source:
        raise AssertionError(f'{source}: the deposit was not taken by this source: {code} {body}')


def _v32_package(source, raw):
    """The deposit of a package, as « Choose the file » does it."""
    _tools()
    import base_upload as U
    with tempfile.TemporaryDirectory() as folder:
        _v32_received(source, U.receive(io.BytesIO(raw), len(raw), 'invented.zip', folder))
        return _v32_set(source, folder)


@contextlib.contextmanager
def _v32_pdf_seam(documents):
    """Replace the two PDF children only. `documents`: { bytes of an invented PDF: (texts of the pages, positioned pages) }."""
    _tools()
    import aip_pdf_directions as P

    def read(data, path, first=0, count=201, timeout=40):
        texts = documents[Path(path).read_bytes()][0]
        return {'pages': len(texts), 'texts': texts[first:first + count], 'fonts': 0}

    def capture(body, data, max_pages=2000, progress=None, keep=8):
        return P._sound(documents[body][1], max_pages)
    with patch('pdf_guard.read_text', side_effect=read), patch.object(P, 'capture', side_effect=capture):
        yield


def _v32_pdf(source, texts, native):
    """The deposit of a PDF of the ENR, recognised by the printed pages among ALL the profiles."""
    _tools()
    import base_upload as U
    raw = b'%PDF-1.4 invented ' + source.encode()
    with tempfile.TemporaryDirectory() as folder, _v32_pdf_seam({raw: (texts, native)}):
        _v32_received(source, U.receive(io.BytesIO(raw), len(raw), 'invented.pdf', folder))
        return _v32_set(source, folder)


def _v32_word(text, x, y, font='Verdana'):
    return {'text': text, 'font': font, 'x0': x - 4, 'x1': x + 4, 'top': y, 'bottom': y + 8}


def _v32_page(words, left, right, tops=(230, 280)):
    return {'page': 1, 'width': 600, 'height': 842, 'words': words, 'rules': [{'x0': left, 'x1': right, 'top': y} for y in tops]}


# ---------------------------------------------------------------------------------------------------------- packages
def proof_eans():
    from cases.aip_annex_package import package_zip
    return _v32_package('eans', package_zip())


def proof_lvnl():
    from cases.aip_indsub_package import package_zip
    return _v32_package('lvnl', package_zip())


def proof_sloveniacontrol():
    """The invented pages of the family with the country and the publisher of the profile printed on the cover."""
    from cases.aip_detached_package import pages
    members = pages('FB')
    members['cover'] = members['cover'].replace('Invented Republic Invented Publisher', 'Slovenia Slovenia Control')
    members['gen'] = '<p>Slovenia Control</p>'
    names = _v32_profile('sloveniacontrol')['members']
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for role, name in names.items():
            many = isinstance(name, list)
            value = members[role]
            z.writestr('invented/' + (name[0] if many else name), value[0] if isinstance(value, list) else value)
    return _v32_package('sloveniacontrol', buffer.getvalue())


# ------------------------------------------------------------------------------------------- the sites, by the verb
def _v32_site(source, site):
    _tools()
    import datetime
    import aero_fetch as AF
    with tempfile.TemporaryDirectory() as folder:
        data = Path(folder) / 'data'
        data.mkdir()
        files, errors = getattr(AF, source)(str(data), datetime.date(2026, 11, 29), site.get)
        if errors or len(files) != 1:
            raise AssertionError(f'{source}: the verb of the launcher did not write the set: {files} {errors}')
        return _v32_set(source, data)


def proof_lgs():
    from cases.aip_site_fetch import Site
    return _v32_site('lgs', Site())


def proof_avinor():
    from cases.aip_rowtype_package import Site
    return _v32_site('avinor', Site())


def proof_fintraffic():
    """A made-up site of www.ais.fi: page of the editions, menu, one invented PDF a route; the profile, the
    reserve and the assembly of the suite. Arrows as Symbol glyphs under the « Odd » / « Even » columns."""
    _tools()
    import datetime
    import aero_fetch as AF
    home = 'https://www.ais.fi/eaip/default.html'
    root = 'https://www.ais.fi/eaip/001-2026_2026_11_12/'
    documents, table = {}, {}
    routes = ['Z810', 'Z811']
    for route in routes:
        text = '\n'.join(['AIP FINLAND', f'ENR 3.2 {route} - 1', 'WEF 12 NOV 2026', 'FINTRAFFIC ANS 005/2026',
                          f'{route} Route total length: 1.0 NM', '1 2 3 4 5 6',
                          '∆ ABCDE', '620000N', '0250000E', '000°', '180°', '1.0 NM', 'FL200', 'FL100',
                          '∆ FGHIJ', '620100N', '0250000E'])
        words = [_v32_word('Odd', 337.15, 100), _v32_word(route, 100, 160),
                 _v32_word('ABCDE', 100, 200), _v32_word('620000N', 100, 211), _v32_word('0250000E', 140, 211),
                 _v32_word('FGHIJ', 100, 300), _v32_word('620100N', 100, 311), _v32_word('0250000E', 140, 311),
                 _v32_word('\uf0af', 338, 250, 'Symbol'), _v32_word('\uf0ad', 382, 250, 'Symbol')]
        raw = f'%PDF-1.4 invented {route}'.encode()
        documents[raw] = ([text], [_v32_page(words, 300, 420)])
        table[root + f'documents/PDF/EF-ENR 3.2 {route}.pdf'] = raw
    table[home] = '<div>Currently Effective Issue</div><a href="/eaip/001-2026_2026_11_12/index.html">12 NOV 2026</a><div>Next Issues</div>'
    table[root + 'eAIP/menu.html'] = ''.join(f'<a href="EF-ENR 3.2 {r}-en-GB.html">{r}</a>' for r in routes)
    table[root + 'commands.js'] = 'function readFileAsPdf(){}'
    table[root + 'navigationCommand.js'] = 'var d = "/documents/PDF/";'

    def get(raw, limit):
        url = urllib.parse.unquote(raw)
        if url not in table:
            raise urllib.error.HTTPError(url, 404, 'not found', {}, None)
        body = table[url]
        return (body if isinstance(body, bytes) else body.encode('utf-8')), raw
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder, _v32_pdf_seam(documents):
        data = Path(folder) / 'data'
        files, errors = AF.fintraffic(str(data), datetime.date(2026, 11, 30), get)
        if errors or len(files) != 1:
            raise AssertionError(f'fintraffic: the verb of the launcher did not write the set: {files} {errors}')
        return _v32_set('fintraffic', data)


# ------------------------------------------------------------------------------------------------------------- PDFs
def proof_skyguide():
    from cases.aerodb import _ch_enr_pages, _enr_native
    _tools()
    return _v32_pdf('skyguide', _ch_enr_pages(), _enr_native('skyguide'))


def proof_naviair():
    """The arrows rewritten as the glyphs that the profile declares: « U+F020 U+F0AF » (downGlyph) and U+F0AD, Symbol."""
    from cases.aerodb import _dk_enr_pages, _enr_native
    _tools()
    native = _enr_native('naviair')
    glyphs = {'↓': ''.join(chr(n) for n in _v32_profile('naviair')['layout']['downGlyph']), '↑': '\uf0ad'}
    for word in native[0]['words']:
        if word['text'] in glyphs:
            word.update(text=glyphs[word['text']], font='Symbol')
    return _v32_pdf('naviair', _dk_enr_pages(), native)


def proof_enav():
    """The general note on missing values (the profile requires it: `inheritLimits`) and the minima of the leg that the
    family reads, as in K724 but on the two pages alone. The series of a direction is that of its printed minimum."""
    from cases.aerodb import _it_enr_pages, _enr_native
    _tools()
    texts = _it_enr_pages()
    texts[0] += '\nWhen data are missing\nthe last\nreported values apply'
    native = _enr_native('enav')
    for text, x in (('100', 317), ('110', 361)):
        if not any(w['text'] == text and w['top'] == 270 for w in native[1]['words']):
            native[1]['words'].append(_v32_word(text, x, 270))
    return _v32_pdf('enav', texts, native)


def proof_austrocontrol():
    """Markers U+F070, track prefix « (RNAV) », spaced DMS, arrows as the Wingdings3 glyphs that the profile declares."""
    layout = _v32_profile('austrocontrol')['layout']
    mark = chr(layout['pointMarkers'][0])
    down = ''.join(chr(n) for n in layout['downGlyph'])
    up = ''.join(chr(n) for n in layout['upGlyph'])
    text = '\n'.join(['AIP AUSTRIA', 'Austro Control GmbH', 'Z810',
                      mark + ' ABCDE', '47 00 00.00N 014 00 00.00E', '(RNAV) 000 / 180', '1.0', 'FL200', 'FL100',
                      mark + ' FGHIJ', '47 01 00.00N 014 00 00.00E',
                      'ENR 3.2 - Z810 - 1', '12 NOV 2026', 'AIRAC AMDT 005'])
    words = [_v32_word('Odd', 382.61, 100), _v32_word('Z810', 100, 160)]
    for name, y, lat in (('ABCDE', 200, ('47', '00', '00.00N')), ('FGHIJ', 300, ('47', '01', '00.00N'))):
        words.append(_v32_word(name, 90, y))
        words.extend(_v32_word(t, 80 + 14 * i, y + 11) for i, t in enumerate(lat + ('014', '00', '00.00E')))
    words += [_v32_word(down, 382, 250, 'Wingdings3'), _v32_word(up, 411, 250, 'Wingdings3')]
    return _v32_pdf('austrocontrol', [text], [_v32_page(words, 350, 440)])


def proof_anscr():
    """Czech: marker U+0394, source tag, slash band, bilingual « Liche / Odd » and « Sude / Even » under « levels »."""
    mark = chr(_v32_profile('anscr')['layout']['pointMarkers'][0])
    text = '\n'.join(['AIP CZECH REPUBLIC', 'Air Navigation Services of the Czech Republic', 'ENR 3.2 - 1', 'Z860',
                      mark + ' ABCDE *LO 500000.0000N 0150000.0000E', '(RNAV 5) 000/180 1.0 NM FL200 / 3000 FT AMSL2900 FT AMSL',
                      mark + ' FGHIJ 500100N 0150000E', '12 NOV 26', 'AIRAC AIP AMDT 05/26'])
    words = [_v32_word('levels', 391.9, 100), _v32_word('Z860', 66, 160),
             _v32_word('ABCDE', 100, 200), _v32_word('500000.0000N', 125, 210), _v32_word('0150000.0000E', 175, 210),
             _v32_word('FGHIJ', 100, 300), _v32_word('500100N', 125, 310), _v32_word('0150000E', 175, 310),
             _v32_word('1.0', 205, 250)]
    for x, local, english in ((353, 'Liche', 'Odd'), (390, 'Sude', 'Even')):
        words += [_v32_word(local, x, 246), _v32_word('/', x + 9, 246), _v32_word(english, x, 257)]
    return _v32_pdf('anscr', [text], [_v32_page(words, 320, 420)])


def proof_lps():
    """Slovak, the wrapped variant: route total, wrapped point, stacked band, « Odd » / « Even » under « series »."""
    text = '\n'.join(['AIP SLOVAK REPUBLIC', 'Letove prevadzkove sluzby Slovenskej republiky', 'ENR 3.2-1',
                      'Z860 MODELBOUND', 'NORTHBOUND', 'Total DIST: 1,0 NM', 'ABCDE', '(FIR BDRY)', '480000N 0190000E',
                      'REF 090/20 NM', 'RNAV 5 000/180 1,0 NM FL 2003 000 ft AMSL Odd Even', 'FGHIJ 480100N 0190000EREF 090/20 NM',
                      '12 NOV 26', 'AIRAC AIP AMDT 05/26'])
    words = [_v32_word('series', 294, 120), _v32_word('Z860', 35, 160),
             _v32_word('ABCDE', 100, 200), _v32_word('480000N', 100, 210), _v32_word('0190000E', 140, 210),
             _v32_word('FGHIJ', 100, 300), _v32_word('480100N', 100, 310), _v32_word('0190000E', 140, 310),
             _v32_word('1,0', 180, 250), _v32_word('Odd', 276, 250), _v32_word('Even', 299, 250)]
    return _v32_pdf('lps', [text], [_v32_page(words, 262, 315)])


V32 = {
    'anscr': proof_anscr,
    'austrocontrol': proof_austrocontrol,
    'avinor': proof_avinor,
    'eans': proof_eans,
    'enav': proof_enav,
    'fintraffic': proof_fintraffic,
    'lgs': proof_lgs,
    'lps': proof_lps,
    'lvnl': proof_lvnl,
    'naviair': proof_naviair,
    'skyguide': proof_skyguide,
    'sloveniacontrol': proof_sloveniacontrol,
}

# a set read by the page: its airways resolved against the points and beacons of the same file, as they enter the base of the zone
_V32_PAGE = """
  const out = {};
  for (const [source, [name, set]] of Object.entries(arg)) {
    const p = w.AeroSources.geojson(set, name);
    p.aero.airways = w.AeroSources.resolveAirways(p.aero.airways, p.aero.points || [], p.aero.navaids || []);
    const base = { airspaces: [], aero: { points: [], navaids: [], aerodromes: [], vrp: [], airways: [] } };
    w.AeroSources.merge(base, p);
    const legs = JSON.parse(JSON.stringify(w.SiaBase.zoneBodies('zz', base, { cycle: '2026-11-26', cities: [] }).airways.data));
    out[source] = legs.filter(x => x.levelDirections).length;
  }
  return out;
"""


@case('K1288', 'Gain proved (v32, the twelve sources of the line): today’s reading of each, with its profile, on invented input in the shape of its publisher, writes airway legs that carry the level series by direction, consistent with their direction, and the page keeps them in the airways of the base',
      'K', tags=('aerodb', 'gains'), phone=False, rule=RULE + '; proved is the reading: not that the publisher prints the series, nor that its current edition passes the writer')
def k1288(c):
    _tools()
    from route_engine.directions import valid_metadata
    sets, failed = {}, {}
    for source, proof in sorted(V32.items()):
        try:
            sets[source] = proof()
        except Exception as e:      # one sentence by source: a source that no longer reads is named
            failed[source] = f'{type(e).__name__}: {e}'
    c.eq(failed, {}, 'every source of the line is read', what='readings')
    series = {s: [f['properties'] for f in g['features'] if f['properties'].get('sog') == 'airway' and f['properties'].get('levelDirections')] for s, (_name, g) in sets.items()}
    c.eq(sorted(s for s, legs in series.items() if not legs or not all(valid_metadata(p) for p in legs)), [], 'each writes legs with the series by direction, consistent with the direction of the leg', what='legs written')
    got = _read(c, _V32_PAGE, {s: list(v) for s, v in sets.items()})
    c.eq(got, {s: len(legs) for s, legs in series.items()}, 'in the airways of the base file: every one of these legs keeps its series', what='legs kept')


# ---------------------------------------------------------------- version 37 (the magnetic declination of the zone, SOG-0928)
@case('K1693', 'Gain proved (v37, the SIA and openAIP): the declination published with the aerodromes — `valMagVar`, `dateMagVar`, `valMagVarChg` of the AIXM file, `magneticDeclination` of the airport layer of openAIP — reaches the base as the grid `magvar` of the zone, '
      'brought to the date of the cycle for the SIA; the line is offered to a country that holds one of those two files, built before version 37, and not to one built since or on the airspace layer of openAIP alone', 'K', static=True, tags=('aerodb', 'gains'),
      rule=RULE + '; proved is the reading: not that the publisher fills the field (65 aerodromes of 874 of the SIA do not)')
def k1693(c):
    _tools()
    from cases.aerodb import _magvar_run
    out = _magvar_run(c, r"""
const W = load(['shared/carto/aero_zones_geo.js', 'shared/aero_zones.js', 'shared/carto/aero_symbols.js', 'shared/aero_sources.js', 'shared/sia_base.js']);
const ahp = (id, lat, lon, extra) => `<Ahp><AhpUid mid="1"><codeId>${id}</codeId></AhpUid><codeIcao>${id}</codeIcao><codeType>AD</codeType><txtName>${id} TEST</txtName><geoLat>${lat}</geoLat><geoLong>${lon}</geoLong><valElev>100</valElev>${extra}</Ahp>`;
const xml = '<?xml version="1.0"?><AIXM-Snapshot>' + ahp('LSXA', '461200.00N', '0060600.00E', '<valMagVar>2.0</valMagVar><dateMagVar>2025</dateMagVar><valMagVarChg>0.1</valMagVarChg>') + ahp('LSXB', '473600.00N', '0093000.00E', '<valMagVar>4.0</valMagVar>') + ahp('LSXC', '470000.00N', '0080000.00E', '') + '</AIXM-Snapshot>';
const fc = { type: 'FeatureCollection', features: [{ type: 'Feature', properties: { _id: 'd', icaoCode: 'LSXD', name: 'INVENTED D', type: 0, trafficType: 0, private: false, elevation: { value: 400, unit: 0 }, magneticDeclination: 3.0 }, geometry: { type: 'Point', coordinates: [8.5, 47.5] } },
  { type: 'Feature', properties: { _id: 'e', icaoCode: 'LSXE', name: 'INVENTED E', type: 0, trafficType: 0, private: false, elevation: { value: 500, unit: 0 } }, geometry: { type: 'Point', coordinates: [7.5, 46.5] } }] };
const written = list => Object.fromEntries(W.SiaBase.zoneBodies('ch', { airspaces: [], aero: { aerodromes: list, navaids: [], points: [], vrp: [], airways: [], obstacles: [] }, obstacleMax: {}, moraCells: [] }, { cycle: '2026-10-29', cities: [] }).magvar.data.map(x => [x.lat + '|' + x.lon, x.magVar]));
console.log(JSON.stringify({ sia: written(W.SiaAero.parseAixm(xml).aerodromes), openaip: written(W.AeroSources.geojson(fc, 'ch_apt.geojson').aero.aerodromes) }));
""")
    if out is None:
        return
    sia = out.get('sia') or {}
    c.eq((sia.get('46|6'), sia.get('47|9')), (2.18, 4), 'the SIA: the published value of LSXA brought to the cycle (2.0 + 0.1 × 1.82), that of LSXB as it is', what='sia')
    c.ok(2.18 < (sia.get('47|8') or 0) < 4 and len(sia) >= 7, str(sia), 'the SIA: the cell of LSXC (no value published) and the cells of the zone without aerodrome are interpolated from the two published, none is 0')
    c.eq(sorted(set((out.get('openaip') or {}).values())), [3], 'openAIP: the declination of the airport layer, as published, fills the grid (it is the only one of the zone); the airport that publishes none adds none', what='openaip')
    _tools()
    got = _offered('v37-magnetic-declination', {'sia': ('fr', 36, ['AIXM4.5_all_FR_OM_{cycle}.xml']), 'xml alone': ('fr', 36, ['XML_SIA_{cycle}.xml']), 'airports': ('ch', 36, ['openaip/ch_apt.geojson']),
                                               'airspaces alone': ('ch', 36, ['openaip/ch_asp.geojson']), 'built by 37': ('ch', 37, ['openaip/ch_apt.geojson'])})
    c.eq(got, {'sia': _SEEN, 'xml alone': _NOT, 'airports': _SEEN, 'airspaces alone': _NOT, 'built by 37': _NOT},
         'offered with the AIXM file of the SIA or the airport layer of openAIP, built before 37: not with the usual-names file of the SIA alone, not with the airspace layer, not once rebuilt', what='scope')


# ---------------------------------------------------------------- version 38 (the nature of the aerodromes of openAIP, 23 Dec 2026)
_NATURE_WORDS = ['les terrains fermés ne sont plus proposés ; les plates-formes ULM, les terrains de planeurs et les altiports sont reconnus',
                 'closed aerodromes are no longer offered; microlight sites, glider fields and altiports are recognised',
                 'geschlossene Flugplätze werden nicht mehr angeboten; Ultraleichtplätze, Segelfluggelände und Bergflugplätze (Altiports) werden erkannt',
                 'los aeródromos cerrados ya no se proponen; las plataformas ULM, los campos de planeadores y los altipuertos se reconocen']


@case('K2803', 'Gain proved and offered (v38, openAIP): the nature of the aerodromes (closed, microlight, glider, altiport…) is written by the reader 38 from the airport layer of openAIP; the line says it in the four languages (the words of the decision), is offered to a country built before 38 that holds that layer — '
      'not to one built since, nor to one that holds the SIA or the airspace layer alone —, and is only OFFERED: `base/status` starts no job and no browser and writes nothing; the gesture of the pilot (« Relire ce pays ») is what runs the rebuild', 'K', static=True, tags=('aerodb', 'gains'),
      rule=RULE + '; the ergonomist, 23 Dec 2026: « Reconstruire la base : les terrains fermés ne seront plus proposés, et les plates-formes ULM, terrains de planeurs et altiports seront reconnus » — OFFERED, never done on its own; the screen of a country says it after « Une relecture apporte : » (modules/data), the table of the launcher is the only place of these sentences')
def k2803(c):
    _tools()
    import importlib
    import types
    import base_gains as G
    from cases.base_sources import _built_with_record, _mods
    line = next((g for g in G.GAINS if g['id'] == 'v38-openaip-nature'), None)
    c.eq(line and line['label'], _NATURE_WORDS, 'the line of the version 38 has its sentence in fr, en, de, es (the words of the decision, as the screen says them after « Une relecture apporte : »)', what='words')
    # the screen composes « Une relecture apporte : {list}. » (modules/data/texts.js redoLine, countries.js gainsBlockHtml: the labels of the gains joined by « , ») : the full stop is the screen's, a label that carries one gives « .. »
    said = [tx_row('modules/data/texts.js', 'redoLine')[i].replace('{list}', ', '.join(x['label'][i] for x in G.GAINS if x['id'] in ('v37-magnetic-declination', 'v38-openaip-nature'))) for i in range(4)]
    c.eq(([s for s in said if '..' in s or not s.endswith('.') or s.endswith('..')], [w for w in _NATURE_WORDS if w.endswith('.')]), ([], []), 'composed by the screen after « Une relecture apporte : », the line never gives a double full stop in the four languages (one full stop, the screen\'s), and no label carries its own', what='full stop')
    c.eq(line and (line['since'], line['kind'], line['sources'], line['files']), (38, 'absent', ('openaip',), {'openaip': (r'^openaip/[a-z]{2}_apt',)}), 'since 38, a piece that was not there, carried by openAIP and by its airport layer', what='line')
    got = _offered('v38-openaip-nature', {'airports 37': ('ch', 37, ['openaip/ch_apt.geojson']), 'airports 36': ('ch', 36, ['openaip/ch_apt.geojson']), 'airports 38': ('ch', 38, ['openaip/ch_apt.geojson']),
                                         'airspaces alone': ('ch', 37, ['openaip/ch_asp.geojson']), 'sia alone': ('fr', 37, ['XML_SIA_{cycle}.xml', 'AIXM4.5_all_FR_OM_{cycle}.xml']), 'nothing held': ('no', 37, [])})
    c.eq(got, {'airports 37': _SEEN, 'airports 36': _SEEN, 'airports 38': _NOT, 'airspaces alone': _NOT, 'sia alone': _NOT, 'nothing held': _NOT},
         'offered with the airport layer of openAIP, built before 38; not once built by 38, not with the airspace layer alone, not with the SIA alone, not without a file (the SIA, authority on the aerodromes it publishes, is not a reason: K2801)', what='scope')
    # only offered: the status of the zone does not run anything
    RJ, _BS, _AF, _DS = _mods()
    SB = importlib.import_module('regen.base_state')
    cur = importlib.import_module('aero_cycles').airac_start()
    BA = types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__)
    ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
    status, check = RJ.REGISTRY[('base', 'status')]
    build_globals = RJ.REGISTRY[('base', 'build')][0].__globals__
    started, kept = [], build_globals['launch_browser']
    build_globals['launch_browser'] = lambda *a, **k: started.append(a) or None
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = Path(td) / 'data'
            data.mkdir()
            _built_with_record(data, ST, BA, SB, cur, 'ch', 37, ['openaip/ch_apt.geojson'])
            tree = lambda: sorted((str(p.relative_to(data)), p.stat().st_size) for p in data.rglob('*') if p.is_file())
            before = tree()
            seen = [[g['id'] for g in status(RJ.Job('base', 'status', {}), check({'zones': ['ch'], 'personal': []}), {'data': str(data), 'downloads': lambda: []})['zones']['ch']['gains']['redo']] for _ in range(2)]
            c.eq((seen, started, tree() == before), ([['v38-openaip-nature']] * 2, [], True), 'asked twice, the status says the line twice, launches no browser and changes no file: the rebuild is the pilot\'s gesture', what='offered only')
    finally:
        build_globals['launch_browser'] = kept


# ---------------------------------------------------------------- the guard
def _gaps(gains, proofs):
    """What is missing between the table of gains and the proofs: one sentence by gap."""
    lines = {g['id']: g for g in gains if not g.get('nogain')}
    out = [f'{i}: a line that offers something and has no proof' for i in sorted(set(lines) - set(proofs))]
    out += [f'{i}: a proof without a line' for i in sorted(set(proofs) - set(lines))]
    for i in sorted(set(lines) & set(proofs)):
        words, scope, _proof = proofs[i]
        if not lines[i].get('sources' if 'since' in lines[i] else 'source'):
            out.append(f'{i}: the line is not carried by a source (`sources` for a re-reading, `source` for a piece); `zones` only restricts')
        if 'since' in lines[i]:
            files, whole, named = lines[i].get('files') or {}, lines[i].get('whole') or {}, lines[i].get('sources') or ()
            out += [f'{i}: {s}: the line says neither the file that brings the gain (`files`) nor why every file of the source does (`whole`), or says both'
                    for s in named if bool(files.get(s)) == bool(str(whole.get(s) or '').strip())]
            out += [f'{i}: {s}: `files` or `whole` names a source that the line does not have' for s in sorted((set(files) | set(whole)) - set(named))]
        wanted = tuple(sorted(lines[i].get('sources') or lines[i].get('zones') or (lines[i].get('source'),)))
        if wanted != tuple(sorted(scope)):
            out.append(f'{i}: the scope of the line {wanted} is not the scope proved {tuple(sorted(scope))}')
        if lines[i]['label'][0] != words:
            out.append(f'{i}: the words of the line are not those the proof was written for')
    return out


def _proofs():
    """line → (its French words, the countries or sources proved, the case that proves)."""
    return {
        'v29-fr-usual-names': ('noms usuels des zones R, D et P (absents aujourd’hui)', ('sia',), k1283),
        'v29-us-ca-hours': ('horaires des zones mieux lus', ('faa', 'navcan'), k1284),
        'v29-openaip-hours': ('horaires des zones mieux lus', ('openaip',), k1285),
        'v30-de-airspaces': ('espaces contrôlés et zones (CTR, TMA, R, D, RMZ, TMZ, ATZ) mieux lus', ('dfs',), k1286),
        'v31-gb-uir-fra': ('UIR de Londres et zones de route libre (absentes aujourd’hui)', ('nats',), k1287),
        'v32-airway-level-series': ('niveaux des voies publiés par sens (absents aujourd’hui)', tuple(V32), k1288),
        'v33-fr-volume-limits': ('limites verticales et horaires des FIR, UIR et zones de route libre (absents aujourd’hui)', ('sia',), k1289),
        'v34-navcan-remarks': ('remarques des zones (absentes aujourd’hui)', ('navcan',), k1290),
        'v34-ukmil-remarks': ('remarques des espaces militaires (absentes aujourd’hui)', ('ukmil',), k1290),
        'v36-openaip-untyped': ('espaces de classe A à E publiés sans type (absents aujourd’hui ; classe E : couche « Autres espaces » de la Carte)', ('openaip',), k1320),
        'v37-magnetic-declination': ('cap magnétique sur la Carte (déclinaison ; absente aujourd’hui)', ('openaip', 'sia'), k1693),
        'v38-openaip-nature': (_NATURE_WORDS[0], ('openaip',), k2803),
        'ie-airway-direction': ('sens des voies (absent aujourd’hui)', ('airnav',), k1291),
        'ie-airway-ceilings': ('plafonds et altitudes minimales des voies publiés par tronçon (absents aujourd’hui)', ('airnav',), k1291),
        'ie-airway-navaids': ('voies mieux lues (tronçons faux retirés, points de balise positionnés)', ('airnav',), k1391),
        'fr-levels-table': ('règle semi-circulaire (absente aujourd’hui)', ('fr',), k1292),
    }


@case('K1282', 'Gains, the guard: every line of the table that offers something, and each country or source of its scope, has its proof, written for the words the line has today; a line or a source added without one, or words changed, is red; so is a re-reading line not carried by `sources` (SOG-0791); so is a source of a re-reading line that says neither its file nor why every file of it brings the gain',
      'K', static=True, tags=('gains',), rule=RULE)
def k1282(c):
    _tools()
    import base_gains as G
    proofs = _proofs()
    c.eq(_gaps(G.GAINS, proofs), [], 'the table and the proofs agree', what='gaps')
    new = {'id': 'v99-invented', 'since': 99, 'kind': 'absent', 'sources': ('zz',), 'label': ['mots inventés', 'a', 'b', 'c']}
    c.eq(_gaps(tuple(G.GAINS) + (new,), proofs), ['v99-invented: a line that offers something and has no proof'], 'a line added without a proof is seen', what='counter: line')
    bare = tuple({**g, 'sources': g['sources'] + ('zz',)} if g['id'] == 'v32-airway-level-series' else g for g in G.GAINS)
    wider = tuple({**g, 'whole': {**g['whole'], 'zz': 'invented: every file of this source'}} if g['id'] == 'v32-airway-level-series' else g for g in bare)
    c.eq([x.split(' (')[0] for x in _gaps(wider, proofs)], ['v32-airway-level-series: the scope of the line'], 'a source added to a line without its proof is seen, also when the line says why its files bring the gain', what='counter: source')
    c.eq([x.split(' (')[0].split(' the line says neither')[0] for x in _gaps(bare, proofs)], ['v32-airway-level-series: zz:', 'v32-airway-level-series: the scope of the line'],
         'SOG-0791: a source added with neither its file nor its reason is seen for that too: both gaps are said', what='counter: bare source')
    other = tuple({**g, 'label': ['d’autres mots', *g['label'][1:]]} if g['id'] == 'v29-us-ca-hours' else g for g in G.GAINS)
    c.eq(_gaps(other, proofs), ['v29-us-ca-hours: the words of the line are not those the proof was written for'], 'words changed without the proof are seen', what='counter: words')
    by_country = tuple({**{k: v for k, v in g.items() if k != 'sources'}, 'zones': ('de',)} if g['id'] == 'v30-de-airspaces' else g for g in G.GAINS)
    c.eq([x.split(';')[0] for x in _gaps(by_country, proofs)][:1], ['v30-de-airspaces: the line is not carried by a source (`sources` for a re-reading, `source` for a piece)'],
         'SOG-0791: a re-reading line scoped by country alone is seen', what='counter: country')
    unsaid = tuple({k: v for k, v in g.items() if k != 'files'} if g['id'] == 'v31-gb-uir-fra' else g for g in G.GAINS)
    one = tuple({**g, 'whole': {k: v for k, v in g['whole'].items() if k != 'enav'}} if g['id'] == 'v32-airway-level-series' else g for g in G.GAINS)
    stray = tuple({**g, 'files': {**g['files'], 'openaip': ('x',)}} if g['id'] == 'v30-de-airspaces' else g for g in G.GAINS)
    c.eq([[x.split(':')[:2] for x in _gaps(t, proofs)] for t in (unsaid, one, stray)],
         [[['v31-gb-uir-fra', ' nats']], [['v32-airway-level-series', ' enav']], [['v30-de-airspaces', ' openaip']]],
         'SOG-0791: a source of a re-reading line without its file and without the reason, and a file named for a source the line does not have, are seen', what='counter: file')


# ---------------------------------------------------------------- the scope of a line (SOG-0791): the source that brings the gain, never the country alone
_SCOPE_RULE = ('the ergonomist, 3 Dec 2026 (SOG-0791): a line of gain is carried by what BRINGS the gain: the SOURCE and, when the source has several files and only one brings it, that FILE; it is offered only to a '
               'station that holds it for that country. Five lines scoped by country were offered to countries built on another source; a country can also hold a file of the source that brings nothing (a deposit by hand)')


def _offered(line, countries, personal=()):
    """countries: { label: (zone, the reader that built it, its raw files under data/sia, `{cycle}` / `{ymd}` = the cycle) } → { label: (state, is the line a relecture) }, as `base/status` says it,
    each country built on its own invented data folder, with the record that `base/build` writes."""
    import importlib
    import types
    from cases.base_sources import _built_with_record, _mods
    RJ, _BS, _AF, _DS = _mods()
    cur = importlib.import_module('aero_cycles').airac_start()
    SB = importlib.import_module('regen.base_state')
    BA = types.SimpleNamespace(**RJ.REGISTRY[('base', 'build')][0].__globals__)
    ST = types.SimpleNamespace(**RJ.REGISTRY[('base', 'status')][0].__globals__)
    status, check = RJ.REGISTRY[('base', 'status')]
    out = {}
    for label, (zone, version, files) in countries.items():
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = Path(td) / 'data'
            data.mkdir()
            _built_with_record(data, ST, BA, SB, cur, zone, version, [f.replace('{cycle}', cur).replace('{ymd}', cur.replace('-', '')) for f in files], personal)
            z = status(RJ.Job('base', 'status', {}), check({'zones': [zone], 'personal': list(personal)}), {'data': str(data), 'downloads': lambda: []})['zones'][zone]
            out[label] = (z['state'], line in [g['id'] for g in z['gains']['redo']])
    return out


_SEEN, _NOT = ('up-to-date', True), ('up-to-date', False)


@case('K1305', 'Gain scoped by source (v29, France): a France built on the XML_SIA of the SIA is offered the usual names; the same France built on openAIP alone, or on the AIXM file alone, is not', 'K', static=True, tags=('gains',), rule=_SCOPE_RULE)
def k1305(c):
    _tools()
    got = _offered('v29-fr-usual-names', {'sia': ('fr', 28, ['XML_SIA_{cycle}.xml']), 'openaip': ('fr', 28, ['openaip/fr_asp.geojson']), 'aixm alone': ('fr', 28, ['AIXM4.5_all_FR_OM_{cycle}.xml'])})
    c.eq(got, {'sia': _SEEN, 'openaip': _NOT, 'aixm alone': _NOT}, 'offered with the XML_SIA of the SIA only: the AIXM file of the same source has no usual name', what='scope')


@case('K1306', 'Gain scoped by source and file (v29, hours): offered to a country built on the airspace file of the FAA, of NAV CANADA or of openAIP; not to one built on another source or on another file of the source alone (NASR, openAIP airports)', 'K', static=True, tags=('gains',), rule=_SCOPE_RULE)
def k1306(c):
    _tools()
    got = _offered('v29-us-ca-hours', {'faa': ('us', 28, ['geojson/faa_sua.geojson']), 'us openaip': ('us', 28, ['openaip/us_asp.geojson']), 'nasr alone': ('us', 28, ['geojson/faa_nasr.geojson']),
                                       'navcan': ('ca', 28, ['zones/ca/navcan_dah.geojson']), 'ca openaip': ('ca', 28, ['openaip/ca_asp.geojson'])})
    c.eq(got, {'faa': _SEEN, 'us openaip': _NOT, 'nasr alone': _NOT, 'navcan': _SEEN, 'ca openaip': _NOT},
         'offered with the airspace file of the FAA or of NAV CANADA only: the United States with the NASR file alone (points and airways, no hours) do not see the line', what='scope')
    got = _offered('v29-openaip-hours', {'airspaces': ('us', 28, ['openaip/us_asp.geojson']), 'airports alone': ('us', 28, ['openaip/us_apt.geojson'])})
    c.eq(got, {'airspaces': _SEEN, 'airports alone': _NOT}, 'the hours of openAIP are in its airspace layer', what='openaip layer')


@case('K1307', 'Gain scoped by source (v30, Germany): the controlled airspaces are offered to a Germany built on the airspace set of the DFS; the same Germany built on openAIP alone, or on the routes of the DFS alone, is not', 'K', static=True, tags=('gains',), rule=_SCOPE_RULE)
def k1307(c):
    _tools()
    got = _offered('v30-de-airspaces', {'dfs': ('de', 29, ['zones/de/dfs_ED_Airspace.xml']), 'openaip': ('de', 29, ['openaip/de_asp.geojson']), 'routes alone': ('de', 29, ['zones/de/dfs_ED_Routes.xml'])})
    c.eq(got, {'dfs': _SEEN, 'openaip': _NOT, 'routes alone': _NOT}, 'offered with the airspace set of the DFS only', what='scope')


@case('K1308', 'Gain scoped by source (v31, United Kingdom): the London UIR is offered to a United Kingdom built on the AIP dataset of NATS; the same country built on openAIP alone, on the UK Military AIP, or on the obstacle dataset of NATS alone, is not', 'K', static=True, tags=('gains', 'personal-use'), rule=_SCOPE_RULE)
def k1308(c):
    _tools()
    got = _offered('v31-gb-uir-fra', {'nats': ('gb', 30, ['zones/gb/EG_AIP_DS_FULL_{ymd}.xml']), 'openaip': ('gb', 30, ['openaip/gb_asp.geojson']),
                                      'ukmil': ('gb', 30, ['zones/gb/ukmil_enr52.geojson']), 'obstacles alone': ('gb', 30, ['zones/gb/EG_OBS_DS_FULL_{ymd}.xml'])}, personal=('nats',))
    c.eq(got, {'nats': _SEEN, 'openaip': _NOT, 'ukmil': _NOT, 'obstacles alone': _NOT}, 'offered with the AIP dataset of NATS only', what='scope')


@case('K1309', 'Gain scoped by source (v33, France): the limits and hours of the FIRs, UIRs and free-route areas are offered to a France built on the AIXM file of the SIA and a file of contours; not to one with only one of the two, nor on openAIP alone', 'K', static=True, tags=('gains',), rule=_SCOPE_RULE)
def k1309(c):
    _tools()
    got = _offered('v33-fr-volume-limits', {'sia': ('fr', 32, ['XML_SIA_{cycle}.xml', 'AIXM4.5_all_FR_OM_{cycle}.xml']), 'openaip': ('fr', 32, ['openaip/fr_asp.geojson']),
                                            'old contours': ('fr', 32, ['sia-airspaces-{cycle}.xml', 'AIXM4.5_all_FR_OM_{cycle}.xml']),
                                            'xml alone': ('fr', 32, ['XML_SIA_{cycle}.xml']), 'aixm alone': ('fr', 32, ['AIXM4.5_all_FR_OM_{cycle}.xml'])})
    c.eq(got, {'sia': _SEEN, 'openaip': _NOT, 'old contours': _SEEN, 'xml alone': _NOT, 'aixm alone': _NOT},
         'offered with the AIXM file (the limits and hours) AND a file of contours (the FIRs that receive them): neither alone', what='scope')
