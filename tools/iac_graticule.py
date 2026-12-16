"""The calage of an instrument approach chart by the graticule printed on the frame of its plan view, refused when the frame or the published points contradict it (SOG-0843, 14 December 2026).

Two halves, standard library only. `read` takes a page object of pdfplumber and gives plain numbers: it runs in the bounded child (`pdf_iac_child.py`). `fit` and `contradiction` take plain numbers: they
run in the launcher. A graticule label is a degree over its minutes, against a long horizontal tick (latitude), or « 001° 20’ » against a long vertical tick (longitude). TWO labels of different values on
EACH axis are asked for: with one label the scale would be guessed from the one-minute ticks, and a single misread label then moves the whole chart. The graduations facing each other across the plan must
be at the same place (MAX_SKEW_PT): on a wide arrival plan the meridians converge, and a calage square with the page would be wrong away from the labels.

The witness is independent of the method: the points that the procedures of the aerodrome publish, laid by the calage, against the drawn symbols of the waypoints; the graticule reads neither. A symbol
is compared with ONE point, the one whose name the chart prints beside it (NAME_PT): the published list does not hold every point that is drawn (a missed approach point, a navaid), and the nearest point
of the list is then another one. The point is ON when its symbol is within ON_PT, OFF when it is farther than OFF_PT and within REACH_PT. The calage is refused, nothing corrected, when one point is off
by FAR_M on the ground or more, when at least two are off and more are off than on, or when the symbols are turned around the points (TURN_DEG, established by three points at least): a plan can be drawn
turned inside graduations that are square with the page. A chart with no named symbol of a published point is neither confirmed nor refused: the number of points on their symbol is served as a fact."""
import math
import re

LAT = re.compile(r'(\d{2})°\s*([NS])?')
MIN = re.compile(r'(\d{2})\s*[’\']\s*([NSEW])?')
LON = re.compile(r'(\d{3})°\s*(\d{2})\s*[’\']\s*([EW])?')
LONDEG = re.compile(r'(\d{3})°\s*([EW])?')      # the degrees of a longitude written as TWO words on a line, the graduation between them (« 000° | 30' »: the tick of the meridian stands between the degrees and the minutes)
MAX_CHARS, MAX_LINES = 40000, 20000
MAX_LABELS, MAX_MARKS, MAX_FIXES, MAX_WORDS = 100, 600, 500, 3000
RATIO = (0.95, 1.05)                 # metres per point, east over north: a chart is conformal
MAX_RESIDUAL_PT = 2.0
SYMBOL_PT = (8.7, 9.1)              # the drawn symbol of a waypoint: the star in its circle, 8.9 pt square. Other small paths of a plan are too many: three of them agree by chance
ON_PT, OFF_PT, REACH_PT = 1.5, 4.0, 30.0      # a symbol on its point; beyond the drawing error; farther, the name read is that of another symbol
NAME_PT = 40.0                        # from the middle of a symbol to the nearest edge of the word that names it
NAME = re.compile(r'(?=[A-Z]*[0-9])(?=[0-9]*[A-Z])[A-Z0-9]{4,6}|[A-Z]{5}')      # a waypoint: letters and figures, or the five letters of a designated point
TOP_PT, FOOT_PT, SIDE_PT = 100.0, 200.0, 5.0      # the plan view: below the header, above the profile and the minima
MAX_SKEW_PT = 2.0                    # two graduations facing each other across the plan
FACING_PT, SEARCH_PT = 200.0, 20.0   # the far side of the plan; farther than SEARCH_PT, a tick is another graduation
FAR_M = 900.0                        # « no known offset of a kilometre passes »: under it by the accuracy of the measure
TURN_DEG, TURN_PAIRS, TURN_BASE_PT = 0.75, 3, 100.0
M_PER_DEG = 111195.0
FRAME_WIDE = 0.8                     # a horizontal rule of the frame of the plan is at least this share of the page wide
# graduations too few; graduations not aligned (or the drawing turned); no frame of a north-up chart at this scale; the published points contradict the calage
WHY = ('few-graduations', 'not-aligned', 'no-frame', 'contradicted', 'no-position')      # `no-position`: the labels have no letter of a hemisphere and the aerodrome is not in the base of this workstation (its position tells the sign): two defects are never said by one word


def _skew(mine, ticks):
    """How far the tick `mine` (position, place across, length) is from the nearest tick of its length on the far side of the plan; 0 when that side has fewer than two of them (nothing to compare)."""
    pos, across, length = mine
    far = [p for p, a, n in ticks if abs(a - across) > FACING_PT and abs(n - length) < 0.3]
    if len({round(p) for p in far}) < 2:
        return 0.0
    shift = min(abs(p - pos) for p in far)
    return shift if shift <= SEARCH_PT else 0.0


def _named(marks, words):
    """[[x, y, name]]: each symbol with the point name printed nearest to it within NAME_PT, '' when none; a name goes to one symbol only, the closest."""
    labels = [(t, w) for w in words for t in re.findall(r'[A-Z0-9]+', w['text']) if NAME.fullmatch(t)][:MAX_WORDS]
    taken = {}
    for n, (x, y) in enumerate(marks):
        d, name = min(((math.hypot(max(w['x0'] - x, 0, x - w['x1']), max(w['top'] - y, 0, y - w['bottom'])), t) for t, w in labels), default=(math.inf, ''))
        if d <= NAME_PT and (name not in taken or d < taken[name][0]):
            taken[name] = (d, n)
    names = {n: name for name, (_d, n) in taken.items()}
    return [[x, y, names.get(n, '')] for n, (x, y) in enumerate(marks)]


def _frame(page, ys):
    """[x0, y0, x1, y1] of the plan: the rules as wide as the frame that enclose the latitude graduations `ys`, the page where there is none; None without graduations."""
    if not ys:
        return None
    w, h = float(page.width), float(page.height)
    rules = [(float(y), float(o['x0']), float(o['x1'])) for o in [*page.lines, *page.rects] if o['width'] >= FRAME_WIDE * w and (o['height'] < 0.3 or o.get('object_type') == 'rect')
             for y in (o['top'], o['top'] + o['height'])]      # both sides of a box
    above = max((r for r in rules if r[0] <= min(ys) + 1), default=(0.0, 0.0, w))
    below = min((r for r in rules if r[0] >= max(ys) - 1), default=(h, 0.0, w))
    return [round(max(above[1], below[1]), 2), round(above[0], 2), round(min(above[2], below[2]), 2), round(below[0], 2)]


def read(page):
    """{ size: [w, h], lats: [[degrees, letter, y]…], lons: [[degrees, letter, x]…], marks: [[x, y, name]…], skew, frame }, top-left points, degrees without a sign; `name`: the point name printed beside
    the symbol, or ''; `skew`: how far apart the graduations facing each other are at most, in points; `frame`: the plan [x0, y0, x1, y1] (`_frame`), or None."""
    out = {'size': [float(page.width), float(page.height)], 'lats': [], 'lons': [], 'marks': [], 'skew': 0.0, 'frame': None}
    lines = page.lines
    if len(page.chars) > MAX_CHARS or len(lines) > MAX_LINES:
        return out
    words = page.dedupe_chars(tolerance=1).extract_words(x_tolerance=1.5, keep_blank_chars=True)
    for w in words:
        w['text'] = w['text'].replace('\x92', '’').strip()
    hz = [l for l in lines if l['height'] < 0.3 and 2 <= l['width'] <= 14]
    vt = [l for l in lines if l['width'] < 0.3 and 2 <= l['height'] <= 14]
    for w in words:
        m = LAT.fullmatch(w['text'])
        if m:
            below = next((v for v in words if MIN.fullmatch(v['text']) and abs(v['x0'] - w['x0']) < 4 and -2 < v['top'] - w['bottom'] < 5), None)
            if below is not None:
                edge = (w['bottom'] + below['top']) / 2
                near = [l for l in hz if abs(l['top'] - edge) < 3 and (abs(l['x1'] - w['x0']) < 8 or abs(l['x0'] - w['x1']) < 8 or l['x0'] < w['x0'] < l['x1'] + 8)]
                if near:
                    minutes = MIN.fullmatch(below['text'])
                    letter = m.group(2) or (minutes.group(2) if minutes.group(2) in ('N', 'S') else None)
                    tick = max(near, key=lambda l: l['width'])
                    out['lats'].append([int(m.group(1)) + int(minutes.group(1)) / 60, letter, float(tick['top'])])
                    if len(out['lats']) <= MAX_LABELS:
                        out['skew'] = max(out['skew'], _skew((tick['top'], tick['x0'], tick['width']), [(l['top'], l['x0'], l['width']) for l in hz]))
        m = LON.match(w['text'])
        if m:
            near = [l for l in vt if w['x0'] - 1 < l['x0'] < w['x1'] + 4 and (abs(l['bottom'] - w['top']) < 9 or abs(l['top'] - w['bottom']) < 9)]
            if near:
                tick = max(near, key=lambda l: l['height'])
                out['lons'].append([int(m.group(1)) + int(m.group(2)) / 60, m.group(3), float(tick['x0'])])
                if len(out['lons']) <= MAX_LABELS:
                    out['skew'] = max(out['skew'], _skew((tick['x0'], tick['top'], tick['height']), [(l['x0'], l['top'], l['height']) for l in vt]))
        elif LONDEG.fullmatch(w['text']):
            v = next((v for v in words if MIN.fullmatch(v['text']) and abs(v['top'] - w['top']) < 3 and -1 <= v['x0'] - w['x1'] < 10), None)
            near = [l for l in vt if v is not None and w['x1'] - 2 < l['x0'] < v['x0'] + 2 and (abs(l['bottom'] - w['top']) < 9 or abs(l['top'] - w['bottom']) < 9 or l['top'] < w['bottom'] and l['bottom'] > w['top'])]
            if near:
                tick, minutes = max(near, key=lambda l: l['height']), MIN.fullmatch(v['text'])
                out['lons'].append([int(LONDEG.fullmatch(w['text']).group(1)) + int(minutes.group(1)) / 60, LONDEG.fullmatch(w['text']).group(2) or (minutes.group(2) if minutes.group(2) in ('E', 'W') else None), float(tick['x0'])])
                if len(out['lons']) <= MAX_LABELS:
                    out['skew'] = max(out['skew'], _skew((tick['x0'], tick['top'], tick['height']), [(l['x0'], l['top'], l['height']) for l in vt]))
    for o in page.curves:
        if SYMBOL_PT[0] <= o['width'] <= SYMBOL_PT[1] and SYMBOL_PT[0] <= o['height'] <= SYMBOL_PT[1]:
            mark = [round((o['x0'] + o['x1']) / 2, 1), round((o['top'] + o['bottom']) / 2, 1)]
            if mark not in out['marks']:      # a symbol drawn twice (fill, then stroke) is one symbol
                out['marks'].append(mark)
            if len(out['marks']) >= MAX_MARKS:
                break
    out['lats'], out['lons'] = out['lats'][:MAX_LABELS], out['lons'][:MAX_LABELS]
    out['marks'] = _named(out['marks'], words)
    out['skew'] = round(float(out['skew']), 2)
    out['frame'] = _frame(page, [y for _v, _l, y in out['lats']])
    return out


def _line(pairs):
    """(a, b, worst residual in pt) of value = a * position + b over [(value, position)], or None."""
    n = len(pairs)
    mv, mp = sum(v for v, _p in pairs) / n, sum(p for _v, p in pairs) / n
    spread = sum((p - mp) ** 2 for _v, p in pairs)
    a = sum((p - mp) * (v - mv) for v, p in pairs) / spread if spread else 0.0
    if not a:
        return None
    b = mv - a * mp
    return a, b, max(abs((v - b) / a - p) for v, p in pairs)


def fit(doc, arp):
    """({ lon: [x0, lon0, x1, lon1], lat: [y0, lat0, y1, lat1], residual }, None) or (None, why). `arp`: (longitude, latitude) of the aerodrome, or None; it gives the hemisphere of a label printed
    without its letter, and the calage must put it inside the page."""
    axes = []
    for key, positive, negative, i in (('lats', 'N', 'S', 1), ('lons', 'E', 'W', 0)):
        pairs = []
        for value, letter, pos in doc[key]:
            if letter is None and arp is None:
                return None, 'no-position'
            minus = letter == negative if letter in (positive, negative) else arp[i] < 0
            pairs.append((-value if minus else value, pos))
        axes.append(pairs)
    counts = [len({round(v, 5) for v, _p in pairs}) for pairs in axes]
    if 0 in counts or 1 in counts:
        return None, 'few-graduations'
    fy, fx = _line(axes[0]), _line(axes[1])
    if fy is None or fx is None or fy[0] >= 0 or fx[0] <= 0:
        return None, 'no-frame'
    if max(fy[2], fx[2]) > MAX_RESIDUAL_PT or doc['skew'] > MAX_SKEW_PT:
        return None, 'not-aligned'
    lat_mid = sum(v for v, _p in axes[0]) / len(axes[0])
    ratio = fx[0] * math.cos(math.radians(lat_mid)) / -fy[0]
    if not RATIO[0] <= ratio <= RATIO[1]:
        return None, 'no-frame'
    w, h = doc['size']
    if arp is not None and not (0 <= (arp[0] - fx[1]) / fx[0] <= w and 0 <= (arp[1] - fy[1]) / fy[0] <= h):
        return None, 'no-frame'
    spans = [(min(p for _v, p in pairs), max(p for _v, p in pairs)) for pairs in axes]
    lat, lon = ([p0, a * p0 + b, p1, a * p1 + b] for (a, b, _r), (p0, p1) in ((fy, spans[0]), (fx, spans[1])))
    return {'lon': lon, 'lat': lat, 'residual': round(max(fy[2], fx[2]), 3)}, None


def laid(cal, points, size):
    """{ id: (x, y) }: where the calage puts the published points { id: (lon, lat) } that fall on the plan view of the page."""
    (x0, v0, x1, v1), (y0, u0, y1, u1) = cal['lon'], cal['lat']
    w, h = size
    out = {}
    for name in sorted(points):
        lon, lat = points[name]
        x, y = x0 + (lon - v0) * (x1 - x0) / (v1 - v0), y0 + (lat - u0) * (y1 - y0) / (u1 - u0)
        if SIDE_PT < x < w - SIDE_PT and TOP_PT < y < h - FOOT_PT and len(out) < MAX_FIXES:
            out[name] = (x, y)
    return out


def framed(here, frame):
    """The laid points `here` whose symbol can be drawn whole inside `frame` [x0, y0, x1, y1]: the others are not compared (the chart brings them inside its frame, out of scale). No frame: all of them."""
    if frame is None:
        return here
    x0, y0, x1, y1 = frame
    half = SYMBOL_PT[1] / 2
    return {name: (x, y) for name, (x, y) in here.items() if x0 + half < x < x1 - half and y0 + half < y < y1 - half}


def scale(cal):
    """Metres on the ground for one point of the page."""
    (y0, u0, y1, u1) = cal['lat']
    return M_PER_DEG * abs((u1 - u0) / (y1 - y0))


def turn(pairs):
    """The angle (degrees) by which the symbols are turned around their points, over [(laid point, symbol)]: 0 unless TURN_PAIRS of them at least, TURN_BASE_PT apart, say TURN_DEG or more AND a turn
    explains them all within MAX_RESIDUAL_PT."""
    if len(pairs) < TURN_PAIRS or max(math.dist(a, b) for a, _s in pairs for b, _t in pairs) < TURN_BASE_PT:
        return 0.0
    ca = [sum(a[i] for a, _b in pairs) / len(pairs) for i in (0, 1)]
    cb = [sum(b[i] for _a, b in pairs) / len(pairs) for i in (0, 1)]
    moved = [((a[0] - ca[0], a[1] - ca[1]), (b[0] - cb[0], b[1] - cb[1])) for a, b in pairs]
    angle = math.atan2(sum(u[0] * v[1] - u[1] * v[0] for u, v in moved), sum(u[0] * v[0] + u[1] * v[1] for u, v in moved))
    cos, sin = math.cos(angle), math.sin(angle)
    if abs(math.degrees(angle)) < TURN_DEG or max(math.dist((cos * u[0] - sin * u[1], sin * u[0] + cos * u[1]), v) for u, v in moved) > MAX_RESIDUAL_PT:
        return 0.0
    return round(math.degrees(angle), 2)


def contradiction(here, marks, metres):
    """{ on, off, far, turn } of the points `here` (laid) against the named symbols `marks` [[x, y, name]], `metres` being those of one point of the page: how many points have their symbol on them, how
    many have it OFF_PT to REACH_PT away, how many of those are FAR_M or more on the ground, and the turn of the symbols around their points (`turn`)."""
    pairs = {name: (math.hypot(mx - here[name][0], my - here[name][1]), (mx, my)) for mx, my, name in marks[:MAX_MARKS] if name in here}
    pairs = {name: (d, m) for name, (d, m) in pairs.items() if d <= REACH_PT}
    away = [d for d, _m in pairs.values() if d > OFF_PT]
    return {'on': sum(d <= ON_PT for d, _m in pairs.values()), 'off': len(away), 'far': sum(d * metres >= FAR_M for d in away), 'turn': turn([(here[name], m) for name, (_d, m) in sorted(pairs.items())])}


def refused(c):
    """Why the published points refuse the calage (`contradiction`): a closed cause of WHY, or None."""
    if c['far'] or (c['off'] >= 2 and c['off'] > c['on']):
        return 'contradicted'
    return 'not-aligned' if c['turn'] else None
