"""What the plan of an aerodrome says about its runways, read by the child of the VAC (SOG-0947, SPEC § 5 octies « The calage of the plan »).

The plan is the second drawing under the map of a VAC page (`vac_auto.second_drawing`, its rectangle `blankBoundsPdf`). This module gives FACTS about it and nothing else: the runway strips drawn inside
the rectangle, and for each strip the runway number printed at each of its two ends. It never reads a base, never guesses a runway that nothing prints, and never fits: the parent pairs the ends with the
published thresholds and fits (`tools/plan_fit.py`). The author's reader of the axes (`vac_runway_axes`) pairs a strip with the published headings (« 094° ») printed at its ends; a plan of the
SIA prints only the two numbers (« 10 », « 28 »), so this reader pairs them by the RECIPROCAL numbers instead (10 and 28, 10L and 28R) and says nothing when they are not found at both ends, once.

Pure functions on plain lists (`axes_of`), and one reader of a page (`read_page`, pdfplumber and the author's text records, called by `tools/pdf_vac_child.py` only). Coordinates are those of the author's
reader: points from the TOP-LEFT of the page, as drawn (the MediaBox after /Rotate). Bounded: every list and every loop has its ceiling, and an object that is not of the expected form is left aside."""
import itertools
import math
import re

MAX_OBJECTS = 6000
MAX_STRIPS = 16
MAX_AXES = 8
MAX_LABELS = 64
STRIP_LENGTH_PT = (20.0, 450.0)      # a runway on a plan of a page of A5 to A4 size: under 20 pt it is a symbol, over 450 pt it is no strip of the page
STRIP_WIDTH_PT = (0.8, 14.0)         # a pavement 30 to 60 m wide at the scale of the plans of an aerodrome (1 : 5 000 to 1 : 25 000) is one to a dozen points
STRIP_SLENDER = 8.0                  # the length of a strip is at least eight times its width: a taxiway stub, an apron or a building is not a runway
LABEL_REACH_PT = 32.0                # the number of a runway is printed within this distance beyond the end of its strip, along its axis
LABEL_SIDE_PT = 12.0                 # and within this distance of the axis, besides half the width of the strip
NUMBER = re.compile(r'(0[1-9]|[12][0-9]|3[0-6])([LRC]?)')
SIDE = {'L': 'R', 'R': 'L', 'C': 'C', '': ''}
REF = re.compile(r'[A-Za-z]{1,2}[0-9]{1,6}')


def black(c):
    """A colour that prints black: grey, RGB or CMYK components in 0..1, none above 0.08 (the colour of a runway strip of a published plan)."""
    if type(c) in (int, float):
        c = [c]
    if not isinstance(c, (list, tuple)) or len(c) not in (1, 3, 4) or any(type(v) not in (int, float) or not 0 <= v <= 1 for v in c):
        return False
    if len(c) == 4:
        c = [(1 - c[i]) * (1 - c[3]) for i in range(3)]
    return max(c) < .08


def points_of(o):
    """The vertices of a drawn object, [(x, y)] from the top-left, or None: a rectangle gives its four corners, a path its points; a coordinate that is not finite, a path too long or one with a curve is left aside."""
    try:
        pts = o.get('pts')
        if isinstance(pts, (list, tuple)) and 2 <= len(pts) <= 64 and all(isinstance(p, (list, tuple)) and len(p) == 2 and all(type(v) in (int, float) and math.isfinite(v) for v in p) for p in pts):
            return [(float(p[0]), float(p[1])) for p in pts]
        x0, x1, top, bottom = (o.get(k) for k in ('x0', 'x1', 'top', 'bottom'))
        if all(type(v) in (int, float) and math.isfinite(v) for v in (x0, x1, top, bottom)):
            return [(x0, top), (x1, top), (x1, bottom), (x0, bottom)]
    except (AttributeError, TypeError):
        return None
    return None


def shape_of(pts, linewidth=None):
    """(a, b, width) of a drawn shape that is a strip, or None. The axis is the direction of its LONGEST straight edge (a pavement drawn with a small mark on one end is still a strip: the mark does not tilt it); the two ends are the
    extremes of that edge and of the longest edge parallel to it on the other side, the centre line is half way between the two, the width is their distance (a wide stroke: its own width, the line is the axis)."""
    closed = pts + [pts[0]] if linewidth is None else pts
    edges = [(math.dist(p, q), p, q) for p, q in zip(closed, closed[1:]) if math.dist(p, q) > 1e-6]
    if not edges:
        return None
    length, p, q = max(edges, key=lambda e: e[0])
    ux, uy = (q[0] - p[0]) / length, (q[1] - p[1]) / length
    along = lambda r: (r[0] - p[0]) * ux + (r[1] - p[1]) * uy
    across = lambda r: -(r[0] - p[0]) * uy + (r[1] - p[1]) * ux
    if linewidth is not None:
        lo, hi, mid, side = min(along(p), along(q)), max(along(p), along(q)), 0.0, float(linewidth)
    else:
        twin = [e for e in edges if e[1] is not p and abs((e[2][0] - e[1][0]) * uy - (e[2][1] - e[1][1]) * ux) <= .035 * e[0] and abs(across(e[1])) >= STRIP_WIDTH_PT[0]]
        if not twin:
            return None
        other = max(twin, key=lambda e: e[0])
        side = abs(across(other[1]))
        lo, hi = min(map(along, (p, q, other[1], other[2]))), max(map(along, (p, q, other[1], other[2])))
        mid = across(other[1]) / 2
    if not STRIP_LENGTH_PT[0] <= hi - lo <= STRIP_LENGTH_PT[1] or not STRIP_WIDTH_PT[0] <= side <= STRIP_WIDTH_PT[1] or hi - lo < STRIP_SLENDER * side:
        return None
    point = lambda s: [p[0] + ux * s - uy * mid, p[1] + uy * s + ux * mid]
    return point(lo), point(hi), side


def strips_of(objects, frame):
    """The runway strips drawn in `frame` ([x0, top, x1, bottom]): [{ a: [x, y], b: [x, y], width }], the two ends of the axis of each. A strip is a BLACK object, filled or stroked wide, whose points all stand in the frame, at least
    STRIP_SLENDER times longer than wide; two objects that draw the same strip (a fill and its outline) are one."""
    out = []
    for o in objects[:MAX_OBJECTS]:
        if not isinstance(o, dict):
            continue
        wide = o.get('stroke') and not o.get('fill') and type(o.get('linewidth')) in (int, float) and 2 <= o['linewidth'] <= 8 and black(o.get('stroking_color'))
        filled = o.get('fill') and black(o.get('non_stroking_color'))
        if not (wide or filled):
            continue
        pts = points_of(o)
        if pts is None or any(not (frame[0] <= x <= frame[2] and frame[1] <= y <= frame[3]) for x, y in pts):
            continue
        found = shape_of(pts, o['linewidth'] if wide else None)
        if found is None:
            continue
        a, b, side = found
        if any(math.dist(a, s['a']) <= .75 and math.dist(b, s['b']) <= .75 or math.dist(a, s['b']) <= .75 and math.dist(b, s['a']) <= .75 for s in out):
            continue
        out.append({'a': a, 'b': b, 'width': side})
        if len(out) > MAX_STRIPS:
            return None      # a page that draws that many strips is no plan: nothing is read
    return out


def labels_of(records, frame):
    """The runway numbers printed in `frame`: [{ name, at: [x, y] }], `at` the middle of the word (the record gives its start and its base line). More than MAX_LABELS: None (nothing is read)."""
    out = []
    for r in records:
        if not isinstance(r, dict) or not isinstance(r.get('text'), str) or len(r['text']) > 8:
            continue
        m = NUMBER.fullmatch(r['text'].strip())
        x, y, size = r.get('x'), r.get('y'), r.get('size')
        if not m or any(type(v) not in (int, float) or not math.isfinite(v) for v in (x, y)) or type(size) not in (int, float) or not 1 <= size <= 40:
            continue
        at = [x + .3 * size * len(r['text'].strip()), y - .35 * size]
        if frame[0] <= at[0] <= frame[2] and frame[1] <= at[1] <= frame[3]:
            out.append({'name': m[0], 'at': at})
            if len(out) > MAX_LABELS:
                return None
    return out


def reciprocal(n):
    """The number printed at the other end of a runway (10 → 28, 09L → 27R, 36 → 18)."""
    m = NUMBER.fullmatch(n)
    return f'{(int(m[1]) + 17) % 36 + 1:02d}' + SIDE[m[2]]


def axes_of(strips, labels):
    """[{ ends: [{ runway, xy }, { runway, xy }], width }]: the strips whose two ends each have ONE runway number within reach, the two numbers being reciprocal. A number stands for the end that it is nearest to; a number within reach of two
    ends is claimed by neither (nothing says which end it names). The two ends are given in the order of their numbers (the lower number first), whatever the order of the drawing."""
    claims = {}
    for i, s in enumerate(strips):
        u = [s['b'][0] - s['a'][0], s['b'][1] - s['a'][1]]
        n = math.hypot(*u)
        u = [u[0] / n, u[1] / n]
        for e, (end, out) in enumerate(((s['a'], [-u[0], -u[1]]), (s['b'], u))):
            for j, lab in enumerate(labels):
                d = [lab['at'][0] - end[0], lab['at'][1] - end[1]]
                beyond, side = d[0] * out[0] + d[1] * out[1], abs(-d[0] * out[1] + d[1] * out[0])
                if -3 <= beyond <= LABEL_REACH_PT and side <= LABEL_SIDE_PT + s['width'] / 2:
                    claims.setdefault(j, []).append((math.hypot(beyond, side), i, e))
    mine = {}
    for j, c in claims.items():
        c.sort()
        if len(c) > 1 and c[1][0] - c[0][0] < 2:
            continue      # two ends within two points of the same distance: nobody
        mine.setdefault((c[0][1], c[0][2]), []).append(labels[j]['name'])
    axes = []
    for i, s in enumerate(strips):
        a, b = mine.get((i, 0), []), mine.get((i, 1), [])
        if len(a) == 1 and len(b) == 1 and reciprocal(a[0]) == b[0]:
            ends = sorted([{'runway': a[0], 'xy': [round(v, 2) for v in s['a']]}, {'runway': b[0], 'xy': [round(v, 2) for v in s['b']]}], key=lambda e: e['runway'])
            axes.append({'ends': ends, 'width': round(s['width'], 2)})
    names = [e['runway'] for a in axes for e in a['ends']]
    if len(axes) > MAX_AXES or len(set(names)) != len(names):
        return []      # one number at two ends of the page: the plan says nothing it can be trusted for
    return axes


def read_frame(objects, records, frame):
    """{ axes, why? } of one rectangle of the page: the axes found, else why none (`no-strip`, `no-number`, `no-pair`); the facts of the parent's fit."""
    strips = strips_of(objects, frame)
    if not strips:
        return {'axes': [], 'why': 'no-strip'}
    labels = labels_of(records, frame)
    if not labels:
        return {'axes': [], 'why': 'no-number'}
    axes = axes_of(strips, labels)
    return {'axes': axes} if axes else {'axes': [], 'why': 'no-pair'}


def read_page(plumber_page, records, frames):
    """The plan of ONE page of a VAC, { frame: [x0, top, x1, bottom], axes: [...] } or { why }: `frames` are the rectangles under the calibrated map (`blankBoundsPdf`), the plan is the one that holds the axes; two that do
    are ambiguous (`two-plans`). `records` are the text records of the author's reader (`vac_auto.text_records`). Never raises on a page it cannot read."""
    try:
        objects = [dict(o) for o in itertools.islice(itertools.chain(plumber_page.curves, plumber_page.lines, plumber_page.rects), MAX_OBJECTS)]      # only MAX_OBJECTS are copied
        found = [(f, read_frame(objects, records, f)) for f in frames[:4]]
    except (AttributeError, TypeError, ValueError):
        return {'why': 'unreadable'}
    held = [(f, r) for f, r in found if r['axes']]
    if len(held) > 1:
        return {'why': 'two-plans'}
    if held:
        return {'frame': [round(v, 2) for v in held[0][0]], 'axes': held[0][1]['axes']}
    return {'why': found[0][1].get('why', 'no-strip') if found else 'no-strip'}
