"""The child process that reads a BASULM export (SOG-0846, lot 1; tools/regen/basulm.py): started `python -I` by `pdf_guard._run_child` (empty temporary working folder, cleaned
environment, memory and time bounded by its parent, the whole tree stopped). It reads ONE file, the GPX or KML export the pilot downloaded from basulm.ffplum.fr, and writes ONE JSON file.

Arguments: the path of the export, the path of the output file.
Output (an UNTRUSTED input for the parent, which checks its shape):
  · { error: 'type' }                       not a GPX or KML document (a DOCTYPE or an ENTITY anywhere, not UTF-8, not well-formed, another root);
  · { error: 'too-many', n }               more than MAX_POINTS points (n: all the points of the file, counted without keeping them);
  · { kind: 'gpx' | 'kml', date, points, rows }   date: the AAAA-MM-JJ of the GPX header (metadata/time, or time under the root in GPX 1.0), None without one (KML: always None);
                                           rows: [[name, desc, lat, lon, ele]], one per point with a position, texts cut at TEXT + 1 signs (the parent bounds them at TEXT before
                                           folding: a longer text never matches its table), lat / lon finite numbers or None, ele a finite number or None.
It opens no network and no other file. Its errors are not told: the parent sees an exit code and says « unreadable ».
Standard library only (xml.etree on expat: a DOCTYPE is refused BEFORE parsing, so no entity is ever declared or expanded)."""
import json
import math
import re
import sys
import xml.etree.ElementTree as ET

MAX_BYTES = 20 * 1024 * 1024
MAX_POINTS = 5000
TEXT = 200
CHUNK = 1 << 16
DATE = re.compile(r'^\s*(\d{4}-\d{2}-\d{2})')


def local(tag):
    """« {namespace}wpt » → « wpt »."""
    return tag.rsplit('}', 1)[-1] if isinstance(tag, str) else ''


def text_of(el):
    """The text of an element (its own text and its children's), cut at TEXT + 1 signs ; '' without one."""
    return ''.join(el.itertext())[:TEXT + 1] if el is not None else ''


def number(v):
    """A finite float from a text, or None."""
    try:
        f = float(str(v).strip()[:40])
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def child(el, name):
    """The first direct child of `el` whose local name is `name`, or None."""
    for c in el:
        if local(c.tag) == name:
            return c
    return None


def read(raw):
    """The bytes of the export → the output object (see the docstring of the module)."""
    if len(raw) > MAX_BYTES:
        return {'error': 'type'}
    low = raw.lower()
    if b'<!doctype' in low or b'<!entity' in low:
        return {'error': 'type'}
    try:
        raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        return {'error': 'type'}
    parser = ET.XMLPullParser(events=('start', 'end'))
    kind, date, points, rows, depth, path = None, None, 0, [], 0, []
    try:
        for i in range(0, len(raw), CHUNK):
            parser.feed(raw[i:i + CHUNK])
            for ev, el in parser.read_events():
                name = local(el.tag)
                if ev == 'start':
                    if kind is None:
                        if name not in ('gpx', 'kml'):
                            return {'error': 'type'}
                        kind = name
                    path.append(name)
                    continue
                path.pop()
                if kind == 'gpx' and name == 'time' and date is None and path in (['gpx', 'metadata'], ['gpx']):
                    m = DATE.match(el.text or '')
                    date = m.group(1) if m else None
                elif kind == 'gpx' and name == 'wpt':
                    points += 1
                    if points <= MAX_POINTS:
                        e = child(el, 'ele')
                        rows.append([text_of(child(el, 'name')), text_of(child(el, 'desc')), number(el.get('lat')), number(el.get('lon')), number(e.text) if e is not None else None])
                    el.clear()
                elif kind == 'kml' and name == 'Placemark':
                    points += 1
                    pt = child(el, 'Point')
                    co = child(pt, 'coordinates') if pt is not None else None
                    if points <= MAX_POINTS and co is not None:
                        parts = (co.text or '').strip()[:120].split(',')
                        alt = number(parts[2]) if len(parts) > 2 else None
                        rows.append([text_of(child(el, 'name')), text_of(child(el, 'description')), number(parts[1]) if len(parts) > 1 else None, number(parts[0]),
                                     alt if alt else None])      # KML: an altitude of 0 is the « no altitude » of the format, never a measure
                    el.clear()
        parser.close()
    except ET.ParseError:
        return {'error': 'type'}
    if kind is None:
        return {'error': 'type'}
    if points > MAX_POINTS:
        return {'error': 'too-many', 'n': points}
    return {'kind': kind, 'date': date if kind == 'gpx' else None, 'points': points, 'rows': rows}


def main(argv):
    src, out = argv[1], argv[2]
    with open(src, 'rb') as f:
        raw = f.read(MAX_BYTES + 1)
    res = read(raw)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, allow_nan=False)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
