"""The space readers, kind by kind and reader by reader (SOG-0782: the register « Espaces » and « P R D »): for each pair a case on INVENTED data says the kind that the reader gives and the SHAPE written in the base.

No reader is changed by these cases. The pairs that a case of the repository already proves are not repeated here: the SIA R, D, P (K124, K350, K353) and FIR, UIR, FRA (K730); AIXM 5.1 FIR (K130), UIR by projection
and FRA (K393), CTR, CTA, R, P, A (K113, the path of any AIXM 5.1 file); the DFS CTR, TMA, R, D, RMZ, TMZ, ATZ (K113); the FAA R (K350) and the class E cap (K66); openAIP FIR, UIR, CTA, CTR (K130)."""
import json
import sys

from lib import ROOT, case


def _tools():
    path = str(ROOT / 'tools')
    if path not in sys.path:
        sys.path.insert(0, path)


def _read(c, body, arg=None):
    """The readers of the page (shared/sia_base.js, shared/aero_sources.js) in a fresh frame; `body` is the JavaScript that reads `arg` and returns the answer."""
    c.page.goto(f'{c.base}/frame/aerodb/test/procedures.html', wait_until='load')
    return c.js("""async (arg) => {
      const fr = document.createElement('iframe'); document.body.appendChild(fr); const w = fr.contentWindow;
      const load = src => new Promise((ok, no) => { const s = w.document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => no(new Error(src)); w.document.head.appendChild(s); });
      await load('/shared/sia_base.js'); await load('/shared/aero_sources.js');
    """ + body + "}", arg)


def _pick(space, keys):
    return {k: space.get(k) for k in keys}


# ---------------------------------------------------------------- SIA (AIXM 4.5): the base as the build writes it
def _limit(side, code, value, unit):
    return f'<codeDistVer{side}>{code}</codeDistVer{side}><valDistVer{side}>{value}</valDistVer{side}><uomDistVer{side}>{unit}</uomDistVer{side}>'


def _sia(c, kind, ident, name, cls, lower, upper, lat):
    ring = [(lat, 1), (lat, 2), (lat + 1, 2), (lat + 1, 1)]
    vertices = ''.join(f'<Avx><codeType>GRC</codeType><geoLat>{a:02d}0000N</geoLat><geoLong>{b:03d}0000E</geoLong></Avx>' for a, b in ring)
    xml = (f'<?xml version="1.0"?><AIXM-Snapshot><Ase><AseUid mid="1"><codeType>{kind}</codeType><codeId>{ident}</codeId></AseUid><txtName>{name}</txtName>'
           + (f'<codeClass>{cls}</codeClass>' if cls else '') + _limit('Lower', *lower) + _limit('Upper', *upper) + f'</Ase><Abd><AbdUid><AseUid mid="1"/></AbdUid>{vertices}</Abd></AIXM-Snapshot>')
    got = _read(c, """
      const file = new w.File([arg], 'AIXM4.5_all_FR_OM_2026-11-26.xml', { type: 'text/xml' });
      const built = await w.SiaBase.build([file]);
      return built.base.airspaces;
    """, xml)
    return got, [list(p) for p in ring]


def _sia_case(c, kind, ident, name, cls, lower, upper, lat, wanted_lower, wanted_upper):
    got, ring = _sia(c, kind, ident, name, cls, lower, upper, lat)
    c.eq(len(got), 1, 'one space in the base', what='count')
    c.eq(_pick(got[0], ('type', 'cls', 'name', 'key', 'lower', 'upper', 'rings', 'src')),
         {'type': kind, 'cls': cls, 'name': name, 'key': ident, 'lower': wanted_lower, 'upper': wanted_upper, 'rings': [ring], 'src': 'sia'},
         f'the SIA reader gives the kind {kind} with its class, name, identifier, published limits and outline, from the source sia', what=f'sia {kind}')


@case('K1222', 'Space readers, SIA (AIXM 4.5): a CTR is written in the base as type CTR with its class, identifier, published limits (SFC, feet AMSL) and outline', 'K', tags=('aerodb',), phone=False,
      rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a)): a proof case for each kind and each reader, on invented data, the kind and the shape written in the base')
def k1222(c):
    _sia_case(c, 'CTR', 'LFXXCTR', 'INVENTED CTR', 'D', ('HEI', '0', 'FT'), ('ALT', '2500', 'FT'), 45, 'SFC', '2500 ft AMSL')


@case('K1223', 'Space readers, SIA (AIXM 4.5): a TMA is written as type TMA with its class and limits (feet AMSL, a flight level of the standard pressure)', 'K', tags=('aerodb',), phone=False,
      rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1223(c):
    _sia_case(c, 'TMA', 'LFXXTMA', 'INVENTED TMA 1', 'C', ('ALT', '2500', 'FT'), ('STD', '195', 'FL'), 46, '2500 ft AMSL', 'FL 195')


@case('K1224', 'Space readers, SIA (AIXM 4.5): a CTA is written as type CTA with its class and its two flight levels', 'K', tags=('aerodb',), phone=False,
      rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1224(c):
    _sia_case(c, 'CTA', 'LFXXCTA', 'INVENTED CTA', 'E', ('STD', '115', 'FL'), ('STD', '195', 'FL'), 47, 'FL 115', 'FL 195')


@case('K1225', 'Space readers, SIA (AIXM 4.5): a TRA with no class is written as type TRA, a floor at the surface and a ceiling above the ground (ASFC)', 'K', tags=('aerodb',), phone=False,
      rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1225(c):
    _sia_case(c, 'TRA', 'LFTRA99', 'INVENTED TRA', '', ('HEI', '0', 'FT'), ('HEI', '3000', 'FT'), 48, 'SFC', '3000 ft ASFC')


# ---------------------------------------------------------------- AIXM 5.1 (any file: NATS, ENAIRE)
def _aixm5(c, kind, name, designator, cls, lower, upper, lat):
    value = lambda side, v: f'<aixm:{side}Limit uom="{v[1]}">{v[0]}</aixm:{side}Limit><aixm:{side}LimitReference>{v[2]}</aixm:{side}LimitReference>'
    xml = ('<message:AIXMBasicMessage xmlns:message="urn:message" xmlns:aixm="http://www.aixm.aero/schema/5.1" xmlns:gml="http://www.opengis.net/gml/3.2"><message:hasMember><aixm:Airspace gml:id="invented"><aixm:timeSlice><aixm:AirspaceTimeSlice>'
           f'<aixm:type>{kind}</aixm:type><aixm:name>{name}</aixm:name><aixm:designator>{designator}</aixm:designator>' + (f'<aixm:classification>{cls}</aixm:classification>' if cls else '')
           + '<aixm:geometryComponent><aixm:AirspaceGeometryComponent><aixm:theAirspaceVolume><aixm:AirspaceVolume>' + value('upper', upper) + value('lower', lower)
           + f'<aixm:horizontalProjection><aixm:Surface><gml:patches><gml:PolygonPatch><gml:exterior><gml:Ring><gml:curveMember><gml:LineString><gml:segments><gml:LineStringSegment><gml:posList>{lat} 1 {lat} 2 {lat + 1} 2 {lat + 1} 1 {lat} 1</gml:posList>'
           + '</gml:LineStringSegment></gml:segments></gml:LineString></gml:curveMember></gml:Ring></gml:exterior></gml:PolygonPatch></gml:patches></aixm:Surface></aixm:horizontalProjection></aixm:AirspaceVolume></aixm:theAirspaceVolume></aixm:AirspaceGeometryComponent></aixm:geometryComponent>'
           + '</aixm:AirspaceTimeSlice></aixm:timeSlice></aixm:Airspace></message:hasMember></message:AIXMBasicMessage>')
    return _read(c, 'return w.AeroSources.aixm5(arg).airspaces;', xml)


def _aixm5_case(c, source_kind, kind, name, designator, cls, lower, upper, lat, wanted_lower, wanted_upper):
    got = _aixm5(c, source_kind, name, designator, cls, lower, upper, lat)
    c.eq(len(got), 1, 'one space read', what='count')
    c.eq(_pick(got[0], ('type', 'cls', 'name', 'key', 'code', 'lower', 'upper', 'src')) | {'points': len(got[0]['rings'][0]), 'first': got[0]['rings'][0][0]},
         {'type': kind, 'cls': cls, 'name': name, 'key': designator, 'code': designator, 'lower': wanted_lower, 'upper': wanted_upper, 'src': 'aixm5', 'points': 5, 'first': [lat, 1]},
         f'the AIXM 5.1 reader gives the kind {kind} with its class, name, designator, published limits and outline', what=f'aixm5 {source_kind}')


@case('K1226', 'Space readers, AIXM 5.1: a TMA is read as type TMA, and the part type TMA_P is read as TMA too', 'K', tags=('aerodb',), phone=False,
      rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1226(c):
    _aixm5_case(c, 'TMA', 'TMA', 'INVENTED TMA', 'XXTMA1', 'C', ('2500', 'FT', 'MSL'), ('195', 'FL', 'STD'), 45, '2500 ft AMSL', 'FL 195')
    _aixm5_case(c, 'TMA_P', 'TMA', 'INVENTED TMA PART', 'XXTMA2', 'D', ('3000', 'FT', 'MSL'), ('100', 'FL', 'STD'), 50, '3000 ft AMSL', 'FL 100')


@case('K1227', 'Space readers, AIXM 5.1: a D (danger area) with no class is read as type D, floor at the surface, ceiling in feet AMSL', 'K', tags=('aerodb',), phone=False,
      rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1227(c):
    _aixm5_case(c, 'D', 'D', 'INVENTED DANGER', 'XXD1', '', ('0', 'FT', 'SFC'), ('5000', 'FT', 'MSL'), 46, 'SFC', '5000 ft AMSL')


@case('K1228', 'Space readers, AIXM 5.1: a TRA is read as type TRA between its two flight levels', 'K', tags=('aerodb',), phone=False,
      rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1228(c):
    _aixm5_case(c, 'TRA', 'TRA', 'INVENTED TRA', 'XXTRA1', '', ('100', 'FL', 'STD'), ('200', 'FL', 'STD'), 47, 'FL 100', 'FL 200')


@case('K1229', 'Space readers, AIXM 5.1: a TSA is read as type TSA, from the surface to a height above the ground (ASFC)', 'K', tags=('aerodb',), phone=False,
      rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1229(c):
    _aixm5_case(c, 'TSA', 'TSA', 'INVENTED TSA', 'XXTSA1', '', ('0', 'FT', 'SFC'), ('3000', 'FT', 'SFC'), 48, 'SFC', '3000 ft ASFC')


@case('K1230', 'Space readers, AIXM 5.1: an ATZ is read as type ATZ with its class, from the surface to a height above the ground', 'K', tags=('aerodb',), phone=False,
      rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1230(c):
    _aixm5_case(c, 'ATZ', 'ATZ', 'INVENTED ATZ', 'XXATZ1', 'G', ('0', 'FT', 'SFC'), ('2000', 'FT', 'SFC'), 49, 'SFC', '2000 ft ASFC')


# ---------------------------------------------------------------- FAA ADDS (GeoJSON): Special Use Airspace, Class Airspace, military training routes
def _square(lat):
    return {'type': 'Polygon', 'coordinates': [[[-90, lat], [-89, lat], [-89, lat + 1], [-90, lat + 1], [-90, lat]]]}


def _faa(c, feature):
    return _read(c, "return w.AeroSources.geojson({ type: 'FeatureCollection', features: [arg] }, 'faa_sua.geojson').airspaces;", feature)


def _sua_case(c, code, lat):
    name = f'INVENTED {code}'
    got = _faa(c, {'type': 'Feature', 'geometry': _square(lat), 'properties': {'TYPE_CODE': code, 'NAME': name, 'IDENT': f'X{code}1', 'UPPER_VAL': '180', 'UPPER_UOM': 'FL', 'UPPER_CODE': 'STD',
                                                                               'LOWER_VAL': '500', 'LOWER_UOM': 'FT', 'LOWER_CODE': 'SFC', 'TIMESOFUSE': 'BY NOTAM', 'CONT_AGENT': 'INVENTED CENTER'}})
    c.eq(len(got), 1, 'one space read', what='count')
    c.eq(_pick(got[0], ('type', 'name', 'key', 'lower', 'upper', 'act', 'admin', 'hours')) | {'points': len(got[0]['rings'][0])},
         {'type': code, 'name': name, 'key': f'X{code}1', 'lower': '500 ft ASFC', 'upper': 'FL 180', 'act': 'NOTAM', 'admin': 'INVENTED CENTER', 'hours': ['BY NOTAM'], 'points': 5},
         f'the Special Use Airspace of the FAA of TYPE_CODE {code}: the kind, name, identifier, limits (above the ground, flight level), BY NOTAM, the controlling agency and the hours as published', what=f'faa {code}')


@case('K1231', 'Space readers, FAA Special Use Airspace: TYPE_CODE D is a danger area D in the base', 'K', tags=('aerodb',), phone=False, rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1231(c):
    _sua_case(c, 'D', 30)


@case('K1232', 'Space readers, FAA Special Use Airspace: TYPE_CODE P is a prohibited area P in the base', 'K', tags=('aerodb',), phone=False, rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1232(c):
    _sua_case(c, 'P', 31)


@case('K1233', 'Space readers, FAA Special Use Airspace: TYPE_CODE W is a warning area W in the base', 'K', tags=('aerodb',), phone=False, rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1233(c):
    _sua_case(c, 'W', 32)


@case('K1234', 'Space readers, FAA Special Use Airspace: TYPE_CODE A is an alert area A in the base', 'K', tags=('aerodb',), phone=False, rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1234(c):
    _sua_case(c, 'A', 33)


@case('K1235', 'Space readers, FAA Special Use Airspace: TYPE_CODE MOA is a military operations area MOA in the base', 'K', tags=('aerodb',), phone=False, rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1235(c):
    _sua_case(c, 'MOA', 34)


def _class_case(c, cls, local, kind, upper, lat):
    got = _faa(c, {'type': 'Feature', 'geometry': _square(lat), 'properties': {'CLASS': cls, 'LOCAL_TYPE': local, 'NAME': f'INVENTED CLASS {cls}', 'IDENT': f'XC{cls}', 'UPPER_VAL': '100', 'UPPER_UOM': 'FL', 'UPPER_CODE': 'STD',
                                                                               'LOWER_VAL': '0', 'LOWER_UOM': 'FT', 'LOWER_CODE': 'SFC'}})
    c.eq(len(got), 1, 'one space read', what='count')
    c.eq(_pick(got[0], ('type', 'cls', 'name', 'key', 'lower', 'upper')) | {'points': len(got[0]['rings'][0])},
         {'type': kind, 'cls': cls, 'name': f'INVENTED CLASS {cls}', 'key': f'XC{cls}', 'lower': 'SFC', 'upper': upper, 'points': 5},
         f'the Class Airspace of the FAA of class {cls} ({local}) is the kind {kind} with its class and limits', what=f'faa class {cls}')


@case('K1236', 'Space readers, FAA Class Airspace: a class D (LOCAL_TYPE CLASS_D) is a CTR of class D in the base', 'K', tags=('aerodb',), phone=False, rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1236(c):
    _class_case(c, 'D', 'CLASS_D', 'CTR', 'FL 100', 35)


@case('K1237', 'Space readers, FAA Class Airspace: a class E (LOCAL_TYPE CLASS_E2) under the class A floor is a CTA of class E in the base', 'K', tags=('aerodb',), phone=False, rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1237(c):
    _class_case(c, 'E', 'CLASS_E2', 'CTA', 'FL 100', 36)


@case('K1238', 'Space readers, FAA military training routes: a route segment (IDENT, MTR_TYPE, widths) is a corridor of kind MTR named IR, VR or SR and its number, with its limits', 'K', tags=('aerodb',), phone=False,
      rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1238(c):
    got = _faa(c, {'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': [[-90, 40], [-89, 40]]},
                   'properties': {'IDENT': '999', 'MTR_TYPE': 0, 'WIDTHLEFT': 4, 'WIDTHRIGHT': 4, 'UPPER_VAL': '60', 'UPPER_UOM': 'FL', 'UPPER_CODE': 'ALT', 'LOWER_VAL': '100', 'LOWER_UOM': 'FT', 'LOWER_CODE': 'HEI'}})
    c.eq(len(got), 1, 'one corridor read', what='count')
    ring = got[0]['rings'][0]
    c.eq(_pick(got[0], ('type', 'name', 'lower', 'upper', 'act')) | {'closed': ring[0] == ring[-1], 'area': min(p[0] for p in ring) < 40 < max(p[0] for p in ring)},
         {'type': 'MTR', 'name': 'IR999', 'lower': '100 ft ASFC', 'upper': 'FL 60', 'act': 'activable', 'closed': True, 'area': True}, 'the kind, name, limits and a closed corridor around the segment', what='faa MTR')


# ---------------------------------------------------------------- NAV CANADA (Designated Airspace Handbook): the converter of the launcher, then the reader of the page
def _dah():
    _tools()
    import navcan_dah as NC
    at = lambda lat, lon: f'N{lat}°00\'00" W{lon:03d}°00\'00"'
    triangle = lambda lat: f'a line beginning at {at(lat, 75)} to {at(lat, 74)} to {at(lat + 1, 74)} to point of beginning'
    disc = lambda lat, nm: f'a circle of {nm} nautical miles radius centred on {at(lat, 75)}'
    lines = ['5.1 DANGER AREAS', 'CYD999 INVENTED RANGE, XX', f'The airspace within the area bounded by {disc(45, 5)}', 'Designated Altitude – Surface to 5000´', 'Time of Designation – Continuous', 'Controlling Agency – INVENTED CENTRE',
             '5.2 RESTRICTED AREAS', 'CYR998 INVENTED TEST, XX', f'The airspace within the area bounded by {triangle(46)}', 'Designated Altitude – FL230 to FL600', 'Time of Designation – 1300-2100 weekdays', 'User/Controlling Agency – INVENTED USER',
             '5.3 ADVISORY AREAS', 'CYA997(M) INVENTED MILITARY, XX', f'A military operations airspace within the area bounded by {triangle(48)}', 'Designated Altitude – 7000´ to below 18,000´', 'Time of Designation – By NOTAM', 'Controlling Agency – INVENTED CENTRE',
             'CYA996(P) INVENTED PARACHUTE, XX', f'The airspace within the area bounded by {disc(50, 3)}', 'Designated Altitude – Surface to 12,500´', 'Time of Designation – Day', 'Controlling Agency – INVENTED CENTRE',
             '6. DESIGNATION OF CONTROLLED AIRSPACE']
    return NC.geojson(NC.areas(lines))


def _navcan_case(c, designator, kind, name, lower, upper, act, admin, hours, points):
    collection = _dah()
    feature = [f for f in collection['features'] if f['properties']['designator'] == designator]
    c.eq((len(collection['features']), len(feature), feature[0]['properties']['type'] if feature else None), (4, 1, kind), 'the converter reads the four fiches and gives this one the kind', what='converter')
    got = _read(c, "return w.AeroSources.geojson({ type: 'FeatureCollection', features: arg }, 'navcan_dah.geojson').airspaces;", feature)
    c.eq(len(got), 1, 'one space read', what='count')
    c.eq(_pick(got[0], ('type', 'name', 'key', 'lower', 'upper', 'act', 'admin', 'hours')) | {'points': len(got[0]['rings'][0])},
         {'type': kind, 'name': name, 'key': designator, 'lower': lower, 'upper': upper, 'act': act, 'admin': admin, 'hours': [hours], 'points': points},
         'the shape in the base: kind, name, designator, limits as published, activation, agency, hours, outline', what=f'navcan {kind}')


@case('K1239', 'Space readers, NAV CANADA: a CYD fiche (a circle) is a danger area D in the base, surface to feet AMSL', 'K', tags=('aerodb',), phone=False, rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1239(c):
    _navcan_case(c, 'CYD999', 'D', 'CYD999 INVENTED RANGE, XX', 'SFC', '5000 ft AMSL', 'activable', 'INVENTED CENTRE', 'Continuous', 73)


@case('K1240', 'Space readers, NAV CANADA: a CYR fiche (a polygon) is a restricted area R in the base, between two flight levels', 'K', tags=('aerodb',), phone=False, rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1240(c):
    _navcan_case(c, 'CYR998', 'R', 'CYR998 INVENTED TEST, XX', 'FL 230', 'FL 600', 'activable', 'INVENTED USER', '1300-2100 weekdays', 4)


@case('K1241', 'Space readers, NAV CANADA: a CYA fiche flagged (M) is a military operations area MOA in the base, activated by NOTAM', 'K', tags=('aerodb',), phone=False, rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1241(c):
    _navcan_case(c, 'CYA997(M)', 'MOA', 'CYA997(M) INVENTED MILITARY, XX', '7000 ft AMSL', '18000 ft AMSL', 'NOTAM', 'INVENTED CENTRE', 'By NOTAM', 4)


@case('K1242', 'Space readers, NAV CANADA: a CYA fiche flagged (P) is an alert / advisory area A in the base', 'K', tags=('aerodb',), phone=False, rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1242(c):
    _navcan_case(c, 'CYA996(P)', 'A', 'CYA996(P) INVENTED PARACHUTE, XX', 'SFC', '12500 ft AMSL', 'activable', 'INVENTED CENTRE', 'Day', 73)


# ---------------------------------------------------------------- UK Military AIP (ENR 5.2.7): the converter of the launcher, then the reader of the page
def _ukmil():
    _tools()
    import ukmil_aip as U
    triangle = lambda lat, a, b: f'{lat}0000N {a} - {lat}0000N {b} - {lat + 1}0000N {b} - {lat}0000N {a}'
    text = ('GENERAL TEXT 5.2.7 MILITARY EXERCISE AND TRAINING AREAS '
            f'LOW FLYING AREA - 99T {triangle(52, "0020000W", "0010000W")} SFC-2000FT AGL By NOTAM '
            f'VALLEY AERIAL TACTICS AREA (VATA) - NORTH {triangle(53, "0040000W", "0030000W")} FL100-FL285 By NOTAM '
            f'LOW FLYING AREA - TVAA {triangle(51, "0010000W", "0003000W")} SFC-2000FT AGL Activated H24')
    return U.geojson(U.areas(text))


def _ukmil_case(c, name, kind, lower, upper):
    collection = _ukmil()
    feature = [f for f in collection['features'] if f['properties']['name'] == name]
    c.eq((len(collection['features']), len(feature), feature[0]['properties']['type'] if feature else None), (3, 1, kind), 'the converter reads the three areas and gives this one the kind', what='converter')
    got = _read(c, "return w.AeroSources.geojson({ type: 'FeatureCollection', features: arg }, 'ukmil_enr52.geojson').airspaces;", feature)
    c.eq(len(got), 1, 'one space read', what='count')
    c.eq(_pick(got[0], ('type', 'name', 'key', 'lower', 'upper')) | {'points': len(got[0]['rings'][0])},
         {'type': kind, 'name': name, 'key': name, 'lower': lower, 'upper': upper, 'points': 4}, 'the kind, name, identifier, limits (written like every limit) and outline in the base', what=f'ukmil {kind}')


@case('K1243', 'Space readers, UK Military AIP: a Low Flying Area is a MOA in the base, from the surface to 2000 feet above the ground', 'K', tags=('aerodb',), phone=False, rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1243(c):
    _ukmil_case(c, 'LFA 99T', 'MOA', 'SFC', '2000 ft ASFC')


@case('K1244', 'Space readers, UK Military AIP: a Valley Aerial Tactics Area is a TRA in the base, between two flight levels', 'K', tags=('aerodb',), phone=False, rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1244(c):
    _ukmil_case(c, 'VATA NORTH', 'TRA', 'FL 100', 'FL 285')


@case('K1245', 'Space readers, UK Military AIP: the Thames Valley Avoidance Area is an area to avoid R in the base', 'K', tags=('aerodb',), phone=False, rule='SOG-0782 (the ergonomist, 3 Dec 2026, (a))')
def k1245(c):
    _ukmil_case(c, 'TVAA (Thames Valley Avoidance Area)', 'R', 'SFC', '2000 ft ASFC')


# ---------------------------------------------------------------- SOG-0783: the remarks and the published limits of the GeoJSON airspaces
def _published(properties):
    ring = [[1.0, 45.0], [2.0, 45.0], [2.0, 46.0], [1.0, 46.0], [1.0, 45.0]]
    return {'type': 'Feature', 'properties': properties, 'geometry': {'type': 'Polygon', 'coordinates': [ring]}}


@case('K1300', 'Space readers, GeoJSON airspaces: the remarks of the file reach the base (NAV CANADA and UK Military AIP: approximate outline, ceiling set by NOTAM, nature of the area), line by line; a `remarks` that is not a text is ignored, an empty one writes nothing, a very long one is bounded', 'K', tags=('aerodb',), phone=False,
      rule='SOG-0783 (found by AeroDB with SOG-0782): the generic GeoJSON branch of shared/aero_sources.js never kept `remarks`, so the pilot was not told of an approximate outline')
def k1300(c):
    _tools()
    import navcan_dah as N
    ring = [(45.0, 1.0), (45.0, 2.0), (46.0, 2.0), (45.0, 1.0)]
    navcan = N.geojson([{'type': 'R', 'designator': 'CYR990', 'name': 'CYR990 INVENTED', 'rings': [ring], 'upper': 'FL 230', 'lower': 'SFC', 'time': 'By NOTAM', 'agency': 'INVENTED',
                         'remark': 'contour approché (limites décrites en toutes lettres dans le DAH : segments droits) — plafond fixé par NOTAM'}])['features']
    ukmil = [f for f in _ukmil()['features'] if f['properties']['name'] == 'TVAA (Thames Valley Avoidance Area)']
    c.ok(ukmil[0]['properties']['remarks'].startswith('zone d’évitement'), ukmil[0]['properties']['remarks'], 'the UK converter writes the nature of the area in `remarks`')
    odd = [_published({'type': 'R', 'name': 'ODD OBJECT', 'remarks': {'a': 1}}), _published({'type': 'R', 'name': 'ODD EMPTY', 'remarks': '   '}), _published({'type': 'R', 'name': 'ODD NONE'}),
           _published({'type': 'R', 'name': 'ODD LONG', 'remarks': 'x' * 100000}), _published({'type': 'R', 'name': 'ODD LINES', 'remarks': 'first  line\nsecond line'})]
    got = _read(c, "return w.AeroSources.geojson({ type: 'FeatureCollection', features: arg }, 'invented.geojson').airspaces;", navcan + ukmil + odd)
    rem = {a['name']: a.get('rem') for a in got}
    c.eq(rem['CYR990 INVENTED'], ['contour approché (limites décrites en toutes lettres dans le DAH : segments droits) — plafond fixé par NOTAM'], 'NAV CANADA: the remarks of the fiche are in the base', what='navcan')
    c.eq(rem['TVAA (Thames Valley Avoidance Area)'], [ukmil[0]['properties']['remarks']], 'UK Military AIP: the remarks of the area are in the base', what='ukmil')
    c.eq([rem['ODD OBJECT'], rem['ODD EMPTY'], rem['ODD NONE']], [None, None, None], 'not a text, blank or absent: nothing is written', what='odd')
    c.eq([len(rem['ODD LONG']), len(rem['ODD LONG'][0])], [1, 400], 'a very long remark: one line of 400 signs at most', what='long')
    c.eq(rem['ODD LINES'], ['first line', 'second line'], 'one entry a line, spaces collapsed', what='lines')


@case('K1301', 'Space readers, GeoJSON airspaces: a limit published as a text is read as a value, a unit and a reference and written like every limit (« FL 100 », « 2000 ft ASFC », « 5000 ft AMSL », « SFC », « UNL »); a text outside this closed grammar stays as published', 'K', tags=('aerodb',), phone=False,
      rule='SOG-0783 (the ergonomist, 3 Dec 2026): one notion, one writing; a limit that cannot be read stays as it is published, never guessed')
def k1301(c):
    table = [('FL100', 'FL 100'), ('FL 285', 'FL 285'), ('fl65', 'FL 65'), ('2000 FT AGL', '2000 ft ASFC'), ('2000FT AGL', '2000 ft ASFC'), ('5000 ft AMSL', '5000 ft AMSL'), ('3500 FT ALT', '3500 ft AMSL'),
             ('1500 FT MSL', '1500 ft AMSL'), ('2000 ft ASFC', '2000 ft ASFC'), ('Surface', 'SFC'), ('GND', 'SFC'), ('Unlimited', 'UNL'),
             ('2000 FT', '2000 FT'), ('250 FT MSD', '250 FT MSD'), ('13,500 FT AGL', '13,500 FT AGL'), ('By NOTAM', 'By NOTAM'), ('FL100 - FL200', 'FL100 - FL200'), ('FL 7', 'FL 7'), ('FL1000', 'FL1000'), ('', '')]
    feats = [_published({'type': 'R', 'name': f'L{i}', 'lower': text, 'upper': text}) for i, (text, _) in enumerate(table)]
    got = _read(c, "return w.AeroSources.geojson({ type: 'FeatureCollection', features: arg }, 'invented.geojson').airspaces;", feats)
    byname = {a['name']: (a['lower'], a['upper']) for a in got}
    c.eq([(table[i][0], byname[f'L{i}']) for i in range(len(table))], [(text, (want, want)) for text, want in table], 'floor and ceiling alike', what='limits')


@case('K1302', 'Gains of version 34 (SOG-0783): the remarks are offered to a country by the SOURCE of its file (NAV CANADA, UK Military AIP), one line each in the words of the ergonomist; a country without that source is offered nothing; the sources of the two lines are those of the files whose airspace reader writes `remarks`', 'K', static=True,
      rule='SOG-0783 (the ergonomist, 3 Dec 2026): « La portée se lit des SOURCES, jamais d’une liste de zones recopiée. Un cas la compare. Un pays ne passe pas en « relecture possible » pour une source qu’il n’a pas. »')
def k1302(c):
    _tools()
    import re as _re
    sys.path.insert(0, str(ROOT / 'tools' / 'regen'))
    import base_gains as BG
    import base_sources as BS
    lines = [g for g in BG.GAINS if g.get('since') == 34]
    c.eq([(g['kind'], g.get('sources'), 'zones' in g, g['label']) for g in lines], [
        ('absent', ('navcan',), False, ['remarques des zones (absentes aujourd’hui)', 'remarks of the areas (not there today)', 'Hinweise der Gebiete (heute nicht vorhanden)', 'observaciones de las zonas (hoy ausentes)']),
        ('absent', ('ukmil',), False, ['remarques des espaces militaires (absentes aujourd’hui)', 'remarks of the military airspaces (not there today)', 'Hinweise der militärischen Lufträume (heute nicht vorhanden)', 'observaciones de los espacios militares (hoy ausentes)'])],
        'two lines, kind absent, scoped by source, the words in the four languages', what='lines')
    writers = {}
    for module in sorted((ROOT / 'tools').glob('*.py')):
        src = module.read_text(encoding='utf-8')
        if _re.search(r"'remarks': z\['remark'\]", src):      # an airspace reader that writes remarks into its GeoJSON
            writers[module.stem] = {'navcan_dah': 'zones/ca/navcan_dah.geojson', 'ukmil_aip': 'zones/gb/ukmil_enr52.geojson'}.get(module.stem)
    c.eq(sorted(writers), ['navcan_dah', 'ukmil_aip'], 'the airspace readers that write remarks (a new one is to be added to the table of gains)', what='readers')
    c.eq(sorted(BS.file_source(rel)['source'] for rel in writers.values()), sorted(s for g in lines for s in g['sources']), 'the sources of the two lines are the sources of the files of those readers', what='scope')
    c.eq([bool(_re.search(g['files'][s][0], rel)) for g, s, rel in zip(lines, ('navcan', 'ukmil'), (writers['navcan_dah'], writers['ukmil_aip']))], [True, True],
         'SOG-0791: the file that each line names is the file its reader writes', what='files')
    held = [*writers.values(), 'zones/gb/EG_AIP_DS_FULL_20261001.xml']
    redo = lambda zone, built, sources, files=held: [g['id'] for g in BG.pending(zone, built, sources, lambda g: True, files=files)['redo'] if g['id'].startswith('v34')]
    c.eq([redo('ca', 33, ['navcan']), redo('gb', 33, ['ukmil', 'nats']), redo('gb', 33, ['nats']), redo('ca', 33, ['openaip']), redo('us', 33, ['faa', 'faaclass']), redo('ca', 34, ['navcan'])],
         [['v34-navcan-remarks'], ['v34-ukmil-remarks'], [], [], [], []], 'offered by the source held, once; never to a country without it', what='offered')
    c.eq(redo('gb', 33, ['ukmil'], ['zones/gb/ukmil_aara-tracks.xml']), [], 'SOG-0791: the tracks of the same source carry no airspace remark', what='other file')


# ---------------------------------------------------------------- the publisher of an airspace (SOG-0789)
_PUBLISHERS = ['DFS', 'ENAIRE', 'FAA', 'NATS', 'NAV CANADA', 'SIA', 'UK Military AIP', 'X-Plane', 'openAIP']
_PUB_RULE = ('SOG-0789 (the ergonomist, 3 Dec 2026): the line of a space says the PUBLISHER, never a format; the build keeps it only when the name of the file designates the source; an unknown file gets NO name, '
             'never the fallback « nats »; one short proper name per source, the same in the four languages')


@case('K1310', 'Space publisher: the table of the zones names a publisher only for a file whose name designates its source (an unknown file of zones/gb/ is not « NATS »), and each name is one that the catalogue or the table already writes', 'K',
      tags=('aerodb',), phone=False, rule=_PUB_RULE)
def k1310(c):
    import re as _re
    c.page.goto(f'{c.base}/frame/aerodb/test/vrp_sources.html', wait_until='load')
    c.page.add_script_tag(url=f'{c.base}/shared/carto/aero_zones_geo.js')
    c.page.add_script_tag(url=f'{c.base}/shared/aero_zones.js')
    named = {'XML_SIA_2026-11-26.xml': 'SIA', 'AIXM4.5_all_FR_OM_2026-11-26.xml': 'SIA', 'sia-airspaces-2026-11-26.xml': 'SIA', 'openaip/gb_asp.geojson': 'openAIP',
             'aixm5/LE_invented_AIP_DS_FULL_Airspace.xml': 'ENAIRE', 'geojson/faa_sua.geojson': 'FAA', 'geojson/faa_class.geojson': 'FAA', 'zones/ca/navcan_dah.geojson': 'NAV CANADA',
             'zones/gb/ukmil_enr52.geojson': 'UK Military AIP', 'zones/gb/EG_AIP_DS_FULL_20261126.xml': 'NATS', 'zones/gb/nats_invented.xml': 'NATS', 'zones/de/dfs_ED_Airspace.xml': 'DFS'}
    unknown = ['zones/gb/invented.geojson', 'zones/gb/gb_asp.geojson', 'zones/gb/navcan_invented.geojson', 'zones/gb/EG_invented_DS.xml', 'zones/ca/EG_AIP_invented.xml', 'zones/ca/invented.geojson',
               'zones/de/invented.xml', 'geojson/invented.geojson', 'aixm5/invented.xml', 'openaip/invented.geojson', 'invented.xml']
    got = c.js("""(paths) => { const A = window.AeroZones, S = A.SOURCES;
      return { of: paths.map(p => A.publisherOf(p)), names: [...new Set(Object.values(S).map(s => s.publisher).filter(Boolean))], xplane: S.xplane.label,
               silent: Object.keys(S).filter(id => (S[id].content || []).includes('airspace') && !S[id].publisher) }; }""", [*named, *unknown])
    c.eq(list(zip(named, got['of'][:len(named)])), list(named.items()), 'a file whose name designates its source has the name of its publisher', what='named')
    c.eq(list(zip(unknown, got['of'][len(named):])), [(p, '') for p in unknown], 'a file whose name designates no source has no publisher, never the fallback of its zone', what='unknown')
    c.eq(sorted(got['names']), sorted(_PUBLISHERS), 'the short names of the table', what='names')
    written = _re.findall(r"\bpub: '([^']+)'", (ROOT / 'frame' / 'aerodb' / 'catalogue.js').read_text(encoding='utf-8')) + got['xplane']
    c.eq([n for n in got['names'] if not any(w.startswith(n) for w in written)], [], 'each name begins a publisher that the catalogue writes (X-Plane: the label of its source)', what='verified')
    c.eq(got['silent'], ['enr51'], 'every source that gives airspaces has a name; the ENR 5.1 only completes spaces already read', what='sources')


def _geo(kind, name, lat, lon):
    ring = [[lon, lat], [lon + 1, lat], [lon + 1, lat + 1], [lon, lat + 1], [lon, lat]]
    return {'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'properties': {'type': kind, 'name': name, 'lower': 'SFC', 'upper': 'FL100'}, 'geometry': {'type': 'Polygon', 'coordinates': [ring]}}]}


def _aixm5_text(name, designator, lat):
    value = lambda side, v: f'<aixm:{side}Limit uom="{v[1]}">{v[0]}</aixm:{side}Limit><aixm:{side}LimitReference>{v[2]}</aixm:{side}LimitReference>'
    return ('<message:AIXMBasicMessage xmlns:message="urn:message" xmlns:aixm="http://www.aixm.aero/schema/5.1" xmlns:gml="http://www.opengis.net/gml/3.2"><message:hasMember><aixm:Airspace gml:id="invented"><aixm:timeSlice><aixm:AirspaceTimeSlice>'
            f'<aixm:type>R</aixm:type><aixm:name>{name}</aixm:name><aixm:designator>{designator}</aixm:designator>'
            + '<aixm:geometryComponent><aixm:AirspaceGeometryComponent><aixm:theAirspaceVolume><aixm:AirspaceVolume>' + value('upper', ('100', 'FL', 'STD')) + value('lower', ('0', 'FT', 'SFC'))
            + f'<aixm:horizontalProjection><aixm:Surface><gml:patches><gml:PolygonPatch><gml:exterior><gml:Ring><gml:curveMember><gml:LineString><gml:segments><gml:LineStringSegment><gml:posList>{lat} 1 {lat} 2 {lat + 1} 2 {lat + 1} 1 {lat} 1</gml:posList>'
            + '</gml:LineStringSegment></gml:segments></gml:LineString></gml:curveMember></gml:Ring></gml:exterior></gml:PolygonPatch></gml:patches></aixm:Surface></aixm:horizontalProjection></aixm:AirspaceVolume></aixm:theAirspaceVolume></aixm:AirspaceGeometryComponent></aixm:geometryComponent>'
            + '</aixm:AirspaceTimeSlice></aixm:timeSlice></aixm:Airspace></message:hasMember></message:AIXMBasicMessage>')


@case('K1311', 'Space publisher: the zones built as the page publishes them carry `publisher` on each airspace read from a file whose name designates its source (SIA, NATS, ENAIRE, FAA, NAV CANADA, UK Military AIP, openAIP, X-Plane); '
      'a file dropped by hand under zones/gb/ with another name gives a space with no publisher, and `src` is unchanged', 'K', tags=('aerodb',), phone=False, rule=_PUB_RULE)
def k1311(c):
    ring = ''.join(f'<Avx><codeType>GRC</codeType><geoLat>{a:02d}0000N</geoLat><geoLong>{b:03d}0000E</geoLong></Avx>' for a, b in [(45, 1), (45, 2), (46, 2), (46, 1)])
    sia = ('<?xml version="1.0"?><AIXM-Snapshot><Ase><AseUid mid="1"><codeType>CTR</codeType><codeId>LFXXCTR</codeId></AseUid><txtName>INVENTED SIA</txtName>'
           + _limit('Lower', 'HEI', '0', 'FT') + _limit('Upper', 'ALT', '2500', 'FT') + f'</Ase><Abd><AbdUid><AseUid mid="1"/></AbdUid>{ring}</Abd></AIXM-Snapshot>')
    air = 'AC R\nAN INVENTED XP\nAL SFC\nAH FL100\nDP 46:00:00 N 003:00:00 E\nDP 46:00:00 N 004:00:00 E\nDP 47:00:00 N 004:00:00 E\nDP 46:00:00 N 003:00:00 E\n'
    extra = {'aixm5': [['zones/ca/navcan_dah.geojson', json.dumps(_geo('R', 'INVENTED CA', 50, -100))], ['zones/gb/ukmil_enr52.geojson', json.dumps(_geo('MOA', 'INVENTED MIL', 52, -2))],
                       ['zones/gb/invented.geojson', json.dumps(_geo('D', 'INVENTED HAND', 54, -2))], ['zones/gb/EG_AIP_DS_FULL_20261126.xml', _aixm5_text('INVENTED NATS', 'EGR001', 52)],
                       ['aixm5/LE_invented_AIP_DS_FULL_Airspace.xml', _aixm5_text('INVENTED LE', 'LER001', 39)]],
             'geojson': [['geojson/faa_sua.geojson', json.dumps(_geo('R', 'INVENTED FAA', 40, -100))]],
             'openaip': [['openaip/gb_asp.geojson', json.dumps(_geo('R', 'INVENTED OA', 55, -3))]],
             'xplane': [['airspace.txt', air]]}
    got = _read(c, """
      const out = {}, extra = {};
      for (const [k, list] of Object.entries(arg.extra))
        extra[k] = list.map(([rel, text]) => { const f = new w.File([text], rel.split('/').pop()); if (k !== 'xplane') f.__rel = rel; return f; });
      await w.SiaBase.buildZones([new w.File([arg.sia], 'AIXM4.5_all_FR_OM_2026-11-26.xml', { type: 'text/xml' })], { zones: ['fr', 'ca', 'es', 'gb', 'us'], cycle: '2026-11-26',
        personal: ['enaire', 'nats', 'xplane'], extra, onZone: (zone, texts) => { for (const a of JSON.parse(texts['airspaces.json']).data) out[a.name] = ['publisher' in a ? a.publisher : null, a.src]; } });
      return out;
    """, {'sia': sia, 'extra': extra})
    c.eq(got, {'INVENTED SIA': ['SIA', 'sia'], 'INVENTED CA': ['NAV CANADA', 'geojson'], 'INVENTED MIL': ['UK Military AIP', 'geojson'], 'INVENTED HAND': [None, 'geojson'],
               'INVENTED NATS': ['NATS', 'aixm5'], 'INVENTED LE': ['ENAIRE', 'aixm5'], 'INVENTED FAA': ['FAA', 'geojson'], 'INVENTED OA': ['openAIP', 'openaip'], 'INVENTED XP': ['X-Plane', 'xplane']},
         'each space of the published zones: its publisher (none for the unknown file) and its src, unchanged', what='published')


@case('K1312', 'Gains of version 35 (SOG-0789): the publisher arrives with the next cycle; the version has its line, marked `nogain`: no country is offered a re-reading or a download for it', 'K', static=True, tags=('gains',),
      rule='SOG-0789, point 4 (the ergonomist, 3 Dec 2026): « La ligne de gain est nogain : le nom arrive de lui-même au cycle suivant. Elle existe quand même »')
def k1312(c):
    _tools()
    import base_gains as BG
    c.eq([g for g in BG.GAINS if g.get('since') == 35], [{'id': 'v35-airspace-publisher', 'since': 35, 'kind': 'absent', 'nogain': True}], 'one line, nogain', what='line')
    held = ['zones/ca/navcan_dah.geojson', 'zones/gb/ukmil_enr52.geojson', 'zones/gb/EG_AIP_DS_FULL_20261001.xml']
    c.eq([BG.pending(z, 34, s, lambda g: True, files=held) for z, s in (('ca', ['navcan']), ('gb', ['ukmil', 'nats']))],
         [{'redo': [], 'update': []}] * 2, 'a country built by 34 on these sources is offered nothing', what='offered')


@case('K1316', 'Space publisher read from an older base (SOG-0789): a file written before reader 35 has no `publisher`; the reader of aerodb says it when `src` alone names the publisher (sia and dircam: SIA; openaip; dfs; '
      'xplane), never for a format (geojson, aixm5, openair); a publisher already written is kept; a file of reader 35 that says none gets none; the base is served frozen, as on the device, and nothing is written into it', 'K', tags=('aerodb',), phone=False,
      rule='the ergonomist, 3 Dec 2026, through the relay: a base built before reader 35 must not say « Source non nommée » for data of the SIA; deduced at the READING, in one place, when `src` alone names the publisher, never '
           'for a `src` that names nobody')
def k1316(c):
    c.page.goto(f'{c.base}/frame/aerodb/test/procedures.html', wait_until='load')
    got = c.js("""async () => {
      const C = '2026-10-29', space = (name, x, src, more) => ({ type: 'R', name, key: name, ...(src === undefined ? {} : { src }), rings: [[[45, x], [45, x + 0.5], [45.5, x + 0.5], [45, x]]], ...more });
      const before = [space('SIA', 1, 'sia'), space('AZBA', 2, 'dircam', { azba: true }), space('OPENAIP', 3, 'openaip'), space('DFS', 4, 'dfs'), space('XPLANE', 5, 'xplane'), space('GEOJSON', 6, 'geojson'),
        space('AIXM5', 7, 'aixm5'), space('OPENAIR', 8, 'openair'), space('NO SRC', 9), space('HELD', 10, 'sia', { publisher: 'NATS' }), space('ODD', 11, 'constructor')];
      const files = { ['sia/base/fr/' + C + '/meta.json']: { data: {} }, ['sia/base/fr/' + C + '/airspaces.json']: { parserVersion: 34, data: before },
        ['sia/base/gb/' + C + '/meta.json']: { data: {} }, ['sia/base/gb/' + C + '/airspaces.json']: { parserVersion: 35, data: [space('OF 35', 12, 'openaip')] },
        ['sia/base/es/' + C + '.json']: { parserVersion: 33, airspaces: [space('WHOLE', 13, 'sia')], aero: {} },
        ['sia/base/it/' + C + '/meta.json']: { data: {} }, ['sia/base/it/' + C + '/airspaces.json']: { data: [space('UNDATED', 14, 'sia')] } };
      files['sia/base/index.json'] = { zones: Object.fromEntries(['fr', 'gb', 'es', 'it'].map(z => [z, { cycle: C, prefixes: [], kb: {}, cells: { '45': [[0, 16]] } }])) };
      const freeze = v => { if (v && typeof v === 'object') { Object.values(v).forEach(freeze); Object.freeze(v); } return v; };
      freeze(files);   // as the frame serves a base on the device (frame/store/frame_data.js): deep frozen, the same value to every reader
      const reader = { read: async p => p in files ? { value: files[p], rev: 'r' } : null, list: async prefix => Object.keys(files).filter(p => p.startsWith(prefix)), watch: () => () => {} };
      const db = AeroDB.create({ reader, lnmperf: false, now: () => Date.parse('2026-11-14T12:00:00Z') });
      const list = await db.airspaces({ bbox: [0, 44, 16, 46] });
      const held = Object.values(files).flatMap(f => Array.isArray(f.data) ? f.data : f.airspaces || []).filter(a => 'publisher' in a).map(a => a.name);
      return { read: Object.fromEntries(list.map(a => [a.name, [a.publisher ?? null, a.src ?? null]])), held, loose: list.filter(a => !Object.isFrozen(a)).map(a => a.name) };
    }""")
    c.eq(got['read'], {'SIA': ['SIA', 'sia'], 'AZBA': ['SIA', 'dircam'], 'OPENAIP': ['openAIP', 'openaip'], 'DFS': ['DFS', 'dfs'], 'XPLANE': ['X-Plane', 'xplane'], 'GEOJSON': [None, 'geojson'], 'AIXM5': [None, 'aixm5'],
               'OPENAIR': [None, 'openair'], 'NO SRC': [None, None], 'HELD': ['NATS', 'sia'], 'ODD': [None, 'constructor'], 'OF 35': [None, 'openaip'], 'WHOLE': ['SIA', 'sia'], 'UNDATED': ['SIA', 'sia']},
         'each space as aerodb reads it: [publisher, src]; split files of 34, of 35 and without a version, and a whole zone file of 33', what='read')
    c.eq((got['held'], got['loose']), (['HELD'], []), 'the files still carry only the publisher they were written with; every space answered is frozen, the copy that received a name included', what='frozen')


@case('K1317', 'A file of the data repository is not trusted: a record of airspaces.json that is null or not an object is set aside and counted in one warning; `airspaces(q)` still answers every other space', 'K',
      tags=('aerodb',), phone=False,
      rule='ordered by the ergonomist through the relay, 3 Dec 2026: a file of data/ is not reliable; a null record, or one that is not an object, is set aside with a counted warning and no longer fails the whole of airspaces(q)')
def k1317(c):
    c.page.goto(f'{c.base}/frame/aerodb/test/procedures.html', wait_until='load')
    got = c.js("""async () => {
      const C = '2026-10-29', space = (name, x) => ({ type: 'R', name, key: name, src: 'sia', rings: [[[45, x], [45, x + 0.5], [45.5, x + 0.5], [45, x]]] });
      const files = { ['sia/base/fr/' + C + '/meta.json']: { data: {} }, ['sia/base/fr/' + C + '/airspaces.json']: { parserVersion: 35, data: [space('FIRST', 1), null, 7, 'text', true, [[45, 2]], space('LAST', 3)] },
        ['sia/base/es/' + C + '.json']: { parserVersion: 34, airspaces: [null, space('WHOLE', 9)], aero: {} },
        ['sia/base/it/' + C + '/meta.json']: { data: {} }, ['sia/base/it/' + C + '/airspaces.json']: { parserVersion: 35, data: 'not a list' } };
      files['sia/base/index.json'] = { zones: Object.fromEntries(['fr', 'es', 'it'].map(z => [z, { cycle: C, prefixes: [], kb: {}, cells: { '45': [[0, 16]] } }])) };
      const reader = { read: async p => p in files ? { value: files[p], rev: 'r' } : null, list: async prefix => Object.keys(files).filter(p => p.startsWith(prefix)), watch: () => () => {} };
      const db = AeroDB.create({ reader, lnmperf: false, now: () => Date.parse('2026-11-14T12:00:00Z') });
      const said = [], warn = console.warn;
      console.warn = (...a) => said.push(a.join(' '));
      try {
        const ask = () => db.airspaces({ bbox: [0, 44, 16, 46] }), first = await ask(), again = await ask();
        return { error: null, names: first.map(a => a.name).sort(), again: again.length, warned: said.filter(s => s.startsWith('aerodb: airspaces of')).sort() };
      } catch (e) {
        return { error: e.constructor.name };
      } finally {
        console.warn = warn;
      }
    }""")
    line = lambda zone, n: f'aerodb: airspaces of {zone} 2026-10-29: {n} record(s) set aside, not a readable record'
    c.eq(got, {'error': None, 'names': ['FIRST', 'LAST', 'WHOLE'], 'again': 3, 'warned': [line('es', 1), line('fr', 5), line('it', 1)]},
         'the other spaces are answered; each zone says once how many records it set aside (split file, whole zone file, a part that is not a list)', what='set aside')


@case('K1318', 'A file of the data repository is not trusted: an airspace whose outline cannot be read (rings that are not lists of positions of finite numbers, latitude ±90, longitude ±360) is set aside as a whole and counted; the other spaces are answered, a record without outline is neither given nor counted', 'K',
      tags=('aerodb',), phone=False,
      rule='proposal of AeroDB agreed by the relay, 3 Dec 2026: the whole record is set aside and counted, never cleaned in part (a truncated outline would be drawn as another space)')
def k1318(c):
    c.page.goto(f'{c.base}/frame/aerodb/test/procedures.html', wait_until='load')
    got = c.js("""async () => {
      const C = '2026-10-29', ring = x => [[45, x], [45, x + 0.4], [45.4, x + 0.4], [45, x]];
      const space = (name, rings) => ({ type: 'R', name, key: name, src: 'sia', rings });
      const bad = [5, 'ring', {}, [5], [[null]], [[5, 6]], [[[45]]], [[['45', '2']]], [[[95, 2], [45, 2]]], [[[45, 400], [45, 2]]], [[[45, Infinity], [45, 2]]], [ring(1), [[45, 2], [null, 3]]], [ring(1), 'second']];
      const none = [{ type: 'R', name: 'NO RINGS', key: 'n', src: 'sia' }, space('NULL RINGS', null), space('EMPTY', []), space('EMPTY RING', [[]])];
      const good = [space('PLAIN', [ring(3)]), space('THREE', [ring(5).map(p => [...p, 1500])]), space('TWO RINGS', [ring(7), ring(8)])];
      const files = { ['sia/base/fr/' + C + '/meta.json']: { data: {} }, ['sia/base/fr/' + C + '/airspaces.json']: { parserVersion: 35, data: [...bad.map((r, i) => space('BAD' + i, r)), ...none, ...good] } };
      files['sia/base/index.json'] = { zones: { fr: { cycle: C, prefixes: [], kb: {}, cells: { '45': [[0, 16]] } } } };
      const reader = { read: async p => p in files ? { value: files[p], rev: 'r' } : null, list: async prefix => Object.keys(files).filter(p => p.startsWith(prefix)), watch: () => () => {} };
      const db = AeroDB.create({ reader, lnmperf: false, now: () => Date.parse('2026-11-14T12:00:00Z') });
      const said = [], warn = console.warn;
      console.warn = (...a) => said.push(a.join(' '));
      try {
        const list = await db.airspaces({ bbox: [0, 44, 16, 46] });
        return { error: null, names: list.map(a => a.name).sort(), warned: said.filter(s => s.startsWith('aerodb: airspaces of')), bad: bad.length };
      } catch (e) {
        return { error: e.constructor.name };
      } finally {
        console.warn = warn;
      }
    }""")
    c.eq(got, {'error': None, 'names': ['PLAIN', 'THREE', 'TWO RINGS'], 'warned': ['aerodb: airspaces of fr 2026-10-29: 13 record(s) set aside, not a readable record'], 'bad': 13},
         'the three readable spaces are answered; the thirteen unreadable outlines are counted once; the records without outline are neither given nor counted', what='outlines')


@case('K1319', 'A space of a base built before parser 35, from its file to its sheet (SOG-0789): read by aerodb, then written by the sheet of Maps, an SIA space says « Source : SIA »; the witness of the same file, a GeoJSON space, says « Source non nommée »', 'K',
      tags=('aerodb', 'maps'), designs=('standard',), night=False, screens=False,
      rule='the ergonomist through the relay, 3 Dec 2026 (condition of train 45 on the sheet of SOG-0789): on a base from before parser 35 the sheet of a space of the SIA says « Source : SIA », by the deduction made at reading; the whole chain, no publisher written into the file nor into the record')
def k1319(c):
    c.open('maps', flight=True, airfields=True, wait=False)   # the sheet is written in the language and with the writers of the running module
    c.ready('maps', sheet=True)
    got = c.js("""async () => {
      const L = await import('/modules/maps/lv.js');
      const C = '2026-10-29', space = (name, src, x) => ({ type: 'TMA', cls: 'D', name, key: name, src, lower: 'FL195', upper: 'FL300', rings: [[[45, x], [45, x + 0.5], [45.5, x + 0.5], [45, x]]] });
      const files = { ['sia/base/fr/' + C + '/meta.json']: { data: {} },
        ['sia/base/fr/' + C + '/airspaces.json']: { schema: 2, zone: 'fr', cycle: C, kind: 'airspaces', parserVersion: 34, data: [space('OFFICIAL', 'sia', 1), space('LOCAL', 'geojson', 2)] },
        'sia/base/index.json': { zones: { fr: { cycle: C, prefixes: [], kb: {}, cells: { '45': [[0, 4]] } } } } };
      const carried = files['sia/base/fr/' + C + '/airspaces.json'].data.filter(a => 'publisher' in a).length;   // counted BEFORE the reading
      const reader = { read: async p => p in files ? { value: files[p], rev: 'r' } : null, list: async prefix => Object.keys(files).filter(p => p.startsWith(prefix)), watch: () => () => {} };
      const db = AeroDB.create({ reader, lnmperf: false, now: () => Date.parse('2026-11-14T12:00:00Z') });
      const read = await db.airspaces({ bbox: [0, 44, 4, 46] });
      const sheet = name => {
        const a = read.find(s => s.name === name);
        if (!a) return null;
        const d = document.createElement('div');
        d.innerHTML = L.spaceCardHtml(a);
        return d.querySelector('.mp-sp-src').textContent.replace(/\\s+/g, ' ').trim();
      };
      return { carried, official: sheet('OFFICIAL'), local: sheet('LOCAL') };
    }""")
    c.eq(got, {'carried': 0, 'official': 'Source : SIA', 'local': 'Source non nommée'},
         'no publisher in the file; the sheet of the SIA space names the SIA, the sheet of the GeoJSON space names no source', what='sheet')
