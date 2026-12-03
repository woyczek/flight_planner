"""Area D - the vertical profile of the studio (`shared/carto/vertical_profile.js`, the V2 screens that still load it): which airspaces the cut holds.

Rules covered
  * D358 a space is in the cut when its outline touches the box of the route or holds it, with or without a corner near the route (SOG-0800).
The Map of the V3 has its own copy (modules/maps/lib/vertical_profile.js) and its own cases.
"""
from lib import case

_CUT_JS = r"""async (arg) => {
  const f = document.createElement('iframe'); document.body.appendChild(f); const w = f.contentWindow;
  await new Promise((ok, no) => { const s = w.document.createElement('script'); s.src = '/shared/carto/vertical_profile.js'; s.onload = ok; s.onerror = () => no(new Error(s.src)); w.document.head.appendChild(s); });
  const out = {};
  for (const [name, points] of Object.entries(arg.routes)) {
    const r = await w.SiaProfile.build({ points, elevation: async () => 0, airspaces: arg.airspaces });
    const n = r.samples.length - 1;
    out[name] = r.crossed.map(x => [x.a.name, x.i0 === 0 ? 'start' : x.i0 / n > .4 && x.i0 / n < .6 ? 'middle' : 'later', x.i1 === n ? 'end' : 'before']).sort();
  }
  return out;
}"""


def _box(la0, la1, lo0, lo1):
    return [[la0, lo0], [la0, lo1], [la1, lo1], [la1, lo0], [la0, lo0]]


@case('D358', 'The cut of the studio keeps an airspace whose outline crosses the box of the route, or holds it: a large space around a short route is in it though none of its corners is near; a space that '
      'only shares the frame of the box, a far one and a ring across the date line stay out', 'D', tags=('maps',), designs=('standard',), night=False, screens=False,
      rule='SOG-0800 (Features, 3 Dec 2026, on v3): a sector of 44.5° to 45.5° around a route at 45° was missing from the cut')
def d358(c):
    rings = {'AROUND': _box(40, 50, -3, 8),                                   # holds the whole box: no corner, no side in it
             'BAND': _box(44.9, 45.1, -5, 10),                                # two long sides through the box
             'EDGES': _box(44.5, 45.5, 0, 4.4),                               # the sector of the report: its sides on the edges of the box
             'EAST': _box(44, 46, 2.2, 6),                                    # one side through the box, the route enters it half way
             'SMALL': _box(44.9, 45.1, 2.25, 2.3),                            # corners in the box (found before too)
             'FRAME': [[47, 2], [47, 6], [43, 6], [47, 2]],                   # its frame overlaps the box, its outline stays off it
             'FAR': _box(50, 51, 10, 11),
             'DATELINE': [[44, 179], [44, -179], [46, -179], [46, 179], [44, 179]]}   # across the date line: read in straight degrees it would go round the world
    spaces = [{'type': 'CTA', 'name': k, 'lower': 'FL065', 'upper': 'FL145', 'rings': [v]} for k, v in rings.items()]
    # a space of two rings, one far, one around the whole box
    spaces.append({'type': 'CTA', 'name': 'TWO', 'lower': 'FL065', 'upper': 'FL145', 'rings': [_box(50, 51, 10, 11), _box(40, 50, -3, 8)]})
    c.page.goto(f'{c.base}/frame/aerodb/test/procedures.html', wait_until='load')
    got = c.js(_CUT_JS, {'routes': {'short': [{'lat': 45.0, 'lon': 2.0, 'name': 'AAA'}, {'lat': 45.0, 'lon': 2.4, 'name': 'BBB'}]}, 'airspaces': spaces})
    c.eq(got['short'], [['AROUND', 'start', 'end'], ['BAND', 'start', 'end'], ['EAST', 'middle', 'end'], ['EDGES', 'start', 'end'], ['SMALL', 'later', 'before'], ['TWO', 'start', 'end']],
         'the spaces around the route and across it, over their own part of it; nothing else', what=str(got['short']))
