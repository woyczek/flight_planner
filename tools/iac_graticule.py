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
import itertools
import math
import re

LAT = re.compile(r'(\d{2})°\s*([NS])?')
MIN = re.compile(r'(\d{2})\s*[’\']\s*([NSEW])?')
LON = re.compile(r'(\d{3})°\s*(\d{2})\s*[’\']\s*([EW])?')
NOTSCALE = re.compile(r'hors\s+[eé]chelle|non\s+[aà]\s+l.[eé]chelle|not\s+to\s+scale|sin\s+escala|nicht\s+ma(?:ß|ss)st(?:a|ä)blich|nicht\s+maßstabsgetreu', re.I)      # the printed mention that a drawing is not to scale (fr, en, es, de)
SCALE = re.compile(r'(?<![0-9])1\s*[:/]\s*([1-9][0-9]{0,2}(?:[ .,\u00a0\u202f][0-9]{3}){1,2}|[1-9][0-9]{2,6})(?![0-9]|[ .,\u00a0\u202f][0-9]{3})')      # a printed scale « 1/50 000 », « 1:250000 »: the ratio, the thousands set apart by a space or a point; two groups of thousands at most (9 digits, never a giant int()), and a number that goes on by another group is none
SCALE_RANGE = (500, 2_000_000)      # the printed scales that count: 1:500 to 1:2 000 000 (anything else is a number that is not a scale)
SECONDS = re.compile(r'(\d{2})\s*(?:’’|\'\'|’\'|″|”|\x94|")')      # the seconds of a graduation (« 30’’ », « 30″ »): an ADC of the SIA graduates every 30 seconds, the seconds in a line of their own under the minutes (latitude) or after them in the same word (longitude)
LONDEG = re.compile(r'(\d{3})°\s*([EW])?')      # the degrees of a longitude written as TWO words on a line, the graduation between them (« 000° | 30' »: the tick of the meridian stands between the degrees and the minutes)
MAX_CHARS, MAX_LINES = 40000, 20000
MAX_LABELS, MAX_MARKS, MAX_FIXES, MAX_WORDS = 100, 600, 500, 3000
RATIO = (0.95, 1.05)                 # metres per point, east over north: a chart is conformal
MAX_RESIDUAL_PT = 2.0
LINE_PT = 1.0                        # the second reading of the graduation labels: pdfplumber CHAINS the lines of a whole page within 3 pt, so a chart full of text mixes the degree and its minutes into single characters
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
# the calage by the NAMED POINTS (`fit_points`, 16 Dec 2026), for a page whose graticule gives none: why it fails, once at least POINTS_MIN named symbols are points that the base knows (with fewer, the cause of the grid
# stays: it is the one to say): `points-disagree` (one scale and one turn leave a residual beyond POINTS_RESIDUAL_PT, or a scale no chart has). A turn is never a cause: the hand calage writes a turned page by its four corners, so does this one
WHY_POINTS = ('points-disagree', 'scale-break', 'not-to-scale', 'base-unreadable', 'zone-not-read', 'no-points', 'no-base')      # `no-base`: the SIA base of the cycle is not built on this station, the cause that stands for `no-position` and `no-points` then (AeroDB, 21 Dec 2026). `not-to-scale`: the chart says it is not drawn to scale (a printed mention, read: NOTSCALE): no fit is tried
GRID_OPEN = ('few-graduations', 'not-aligned', 'no-frame', 'no-position')      # the causes of the grid that leave the points a chance: a page that the published points CONTRADICT is never overruled
POINTS_MIN = 3
# the SCALE BREAK (19 Dec 2026, SOG-0963 / the user's circles on a SID of LFRZ): a leg whose last stretch is drawn off scale carries a ZIGZAG, and the symbol at the end of that stretch is not where the scale puts it. The zigzag is a run of short
# strokes of ONE stroked path (pdfplumber `pts`) that turn sharply, one way then the other; the symbol at the end of the leg that is the SHORTER one after the run is beyond it. Such a symbol is left out of the fit BEFORE it, named in `dropped`.
ZIG_TURNS = 4                         # sharp turns, alternately one way and the other, that make a zigzag (a drawn arrow head or a corner has at most two)
ZIG_TURN_DEG, ZIG_SEG_MAX_PT, ZIG_STROKE_MIN = 60.0, 12.0, 1.0      # a sharp turn; a stroke of the zigzag (the real ones are 4 to 9 pt); a stroked leg, not a hairline
ZIG_PTS = (7, 64)                     # the points of a path that holds a zigzag between two straight stretches
MAX_BREAKS, MAX_CURVES = 8, 2000
DROP_WHY = ('scale-break', 'contradicts')      # why a symbol is left out of the fit (`droppedWhy` of the facts); tools/aero_charts_plan.py DROP_WHY, the same words
BREAK_REACH_PT = 20.0                 # a symbol this close to the end of the leg beyond a zigzag is beyond it (the symbol is 9 pt, the leg stops at its edge)
POINTS_SPAN_PT = 80.0                 # the matched symbols are this far apart at least: a cluster fixes neither the scale nor the turn (the fit has the scale and the turn from the DISTANCE between its symbols: two symbols closer than this give them to within a point of noise, more than the residual below allows)
POINTS_RESIDUAL_PT = 2.0              # PROVISIONAL (the measure that the owner's proof gives sets it, it is not chosen from here). Its physical reason: the centre of a symbol is read to within its drawn size (a waypoint is 3 to 5 pt wide: 1 pt) and
#                                       the same graticule of the chart is drawn to within a line (0.5 pt); the two add up to 1.5 pt, and the name of a point of the base is published to the second (31 m: under half a point at 1:100 000 and finer). 2 pt is that sum
#                                       THE MEASURE THAT WILL FIX IT (after the alpha 7, the ergonomist, 19 Dec 2026): the calages by the points that the owner checked by eye: the largest miss (`facts.miss`) of those he verified `good`, and of those he refused; the threshold goes above the first and below the second.
POINTS_DROP_MAX = 3                   # the symbols that may be left out of a fit (SOG-0963); the fit also keeps a MAJORITY of the symbols (more kept than left out) and at least POINTS_MIN of them: two carry the fit, one controls it
POINTS_SEARCH_MAX = 12                # the symbols among which the ones to leave out are searched (the combinations are tried: 12 over 3 is 220 fits of a few points)
MAX_DROPPED = 8                       # the names of the left-out symbols that a record carries
POINTS_METRES = (3.0, 2000.0)         # metres on the ground for one point of the page, outside which no chart is drawn (1:8 000 to 1:5 600 000)


def printed_scale(texts):
    """The scale PRINTED on a page (« Échelle 1/50 000 ») as an integer between SCALE_RANGE, from the texts of its words; None when there is none, or when the page prints two different ones (a scale
    of an inset beside that of the plan proves nothing). It is a printed number, read: it gives the STARTING SIZE of a hand calage, never a calage."""
    found = set()
    for text in texts:
        for m in SCALE.finditer(text):
            n = int(re.sub(r'[ .,\u00a0\u202f]', '', m.group(1)))
            if SCALE_RANGE[0] <= n <= SCALE_RANGE[1]:
                found.add(n)
    return found.pop() if len(found) == 1 else None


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
    taken, box = {}, {}
    for n, (x, y) in enumerate(marks):
        d, name, w = min(((math.hypot(max(w['x0'] - x, 0, x - w['x1']), max(w['top'] - y, 0, y - w['bottom'])), t, w) for t, w in labels), default=(math.inf, '', None), key=lambda c: c[0])
        if d <= NAME_PT and (name not in taken or d < taken[name][0]):
            taken[name] = (d, n)
            box[name] = w
    names = {n: name for name, (_d, n) in taken.items()}
    rows = [[x, y, names.get(n, '')] for n, (x, y) in enumerate(marks)]
    uses = {name: sum(1 for t, _w in labels if t == name) for name in taken}      # how many times the name is written on the page: a name written twice proves no place (`fit_points`)
    near = {name: [round((box[name]['x0'] + box[name]['x1']) / 2 - marks[n][0], 1), round((box[name]['top'] + box[name]['bottom']) / 2 - marks[n][1], 1)] for name, (_d, n) in taken.items()}      # where the word stands from its symbol, shown with the calage as a fact
    return rows, uses, near


def _similarity(pairs, matches):
    """(a, b, miss, metres, k, lon_c, lat_c) of z = a * w + b (w = x - i y of the page, z = east + i north in metres around the centre of the points) fitted by least squares on `pairs` [(x, y, name)], `miss` the largest distance in points of the
    page between a symbol and the place of its point; None when the symbols do not fix a similitude."""
    lon_c = sum(matches[n][0] for _x, _y, n in pairs) / len(pairs)
    lat_c = sum(matches[n][1] for _x, _y, n in pairs) / len(pairs)
    k = math.cos(math.radians(lat_c))
    ws = [complex(x, -y) for x, y, _n in pairs]
    zs = [complex((matches[n][0] - lon_c) * k * M_PER_DEG, (matches[n][1] - lat_c) * M_PER_DEG) for _x, _y, n in pairs]
    wm, zm = sum(ws) / len(ws), sum(zs) / len(zs)
    var = sum(abs(v - wm) ** 2 for v in ws)
    if var <= 0:
        return None
    a = sum((v - wm).conjugate() * (z - zm) for v, z in zip(ws, zs)) / var
    b = zm - a * wm
    metres = abs(a)
    miss = max(abs(a * v + b - z) for v, z in zip(ws, zs)) / metres if metres > 0 else math.inf
    return a, b, miss, metres, k, lon_c, lat_c


def _fits(pairs, matches):
    """True and the similitude when `pairs` calibrate (a span, a scale and a residual in the bounds), else False and the similitude (or None)."""
    if len(pairs) < POINTS_MIN or max(math.dist(a[:2], b[:2]) for a in pairs for b in pairs) < POINTS_SPAN_PT:
        return False, None
    s = _similarity(pairs, matches)
    return s is not None and POINTS_METRES[0] <= s[3] <= POINTS_METRES[1] and s[2] <= POINTS_RESIDUAL_PT, s


def fit_points(doc, matches):
    """({ lon, lat, residual, lonV, latU }, None, facts) or (None, why, facts): the calage of a page by its NAMED SYMBOLS, a similitude (one scale, one turn, a move: four unknowns) fitted by least squares on the
    symbols whose name is one point of `matches` { id: (lon, lat) } (the procedures' points and the base's navaids and points near the aerodrome), written ONCE on the page and beside ONE symbol
    (`uses`, `_named`) and drawn inside the plan view. It is the symbol that gives the place, never the word: the word only says which point it is (the offset of the two is a fact, `bias`). `why` is None, `few`
    (not enough of them: the caller keeps the cause of the grid), or one of WHY_POINTS. The calage reads as the graticule one (`lon`, `lat`: the axes, left and top edge) plus the two cross terms of a turned page:
    longitude = lon(x) + lonV · y, latitude = lat(y) + latU · x. The residual is the largest distance, in points of the page, between a symbol and the place that its point has under the calage.
    **A symbol that contradicts the others is left out** (SOG-0963: a name matched to the wrong symbol, a point at the end of a scale break): when the symbols do not fit together, the fewest are left out (at most POINTS_DROP_MAX, a minority,
    leaving POINTS_MIN at least: two carry the fit, one controls it) for the rest to fit, and the facts name them (`dropped`); the result is the same automatic calage, to verify. Where no such subset fits: `points-disagree`."""
    uses, near = doc.get('uses') or {}, doc.get('near') or {}
    w, h = doc['size']
    x0, y0, x1, y1 = doc['frame'] if doc['frame'] is not None else (SIDE_PT, TOP_PT, w - SIDE_PT, h)
    pairs = [(x, y, name) for x, y, name in doc['marks'][:MAX_MARKS] if name and name in matches and uses.get(name) == 1 and x0 < x < x1 and y0 < y < y1]
    breaks = (doc.get('breaks') or [])[:MAX_BREAKS]
    beyond = [n for x, y, n in pairs if any(math.dist((x, y), b) <= BREAK_REACH_PT for b in breaks)]      # SOG-0963: a symbol at the end of a leg beyond a zigzag is OFF SCALE: left out whatever it agrees with, and named
    pairs = [p for p in pairs if p[2] not in beyond]
    facts = {'n': len(pairs), **({'dropped': beyond[:MAX_DROPPED], 'droppedWhy': {n: 'scale-break' for n in beyond[:MAX_DROPPED]}} if beyond else {})}
    if len(pairs) < POINTS_MIN or max(math.dist(a[:2], b[:2]) for a in pairs for b in pairs) < POINTS_SPAN_PT:      # (`max` of nothing is a pair of the empty list: guarded by the length first)
        facts['close'] = len(pairs) >= POINTS_MIN      # enough symbols but too close together (POINTS_SPAN_PT): said to the screen with the count, never « too few » for a number that is enough
        return None, 'scale-break' if beyond else 'few', facts      # symbols were left out beyond a scale break and too few remain: the cause `scale-break` (the hand calage is the way; never two points without a control)
    ok, fit = _fits(pairs, matches)
    kept, dropped = pairs, []
    if not ok and len(pairs) <= 2 * POINTS_SEARCH_MAX:      # (more symbols than that: a page that is not a plan to calibrate, no search: `points-disagree`, and the time is that of ONE fit)
    # the symbols do not fit together: leave out the fewest that contradict the others (a minority, POINTS_MIN left at least), the best fit of that many
        pool = pairs[:POINTS_SEARCH_MAX]
        for n_out in range(1, min(POINTS_DROP_MAX, len(pool) - POINTS_MIN) + 1):
            if len(pool) - n_out <= n_out or len(pairs) - n_out <= n_out:
                break
            best = None
            for out in itertools.combinations(range(len(pool)), n_out):
                rest = [p for i, p in enumerate(pairs) if i not in out]
                good, s = _fits(rest, matches)
                if good and (best is None or s[2] < best[1][2]):
                    best = (rest, s, [pairs[i][2] for i in out])
            if best is not None:
                kept, fit, dropped, ok = best[0], best[1], best[2], True
                break
    if fit is None:
        return None, 'points-disagree', facts
    a, b, miss, metres, k, lon_c, lat_c = fit
    turn = math.degrees(math.atan2(a.imag, a.real))
    near_used = [near[n] for _x, _y, n in kept if n in near]
    facts.update(n=len(kept), metres=round(metres, 2), turn=round(turn, 2), miss=round(miss, 2), bias=[round(sum(v[i] for v in near_used) / max(1, len(near_used)), 1) for i in (0, 1)])
    if dropped or beyond:
        facts['dropped'] = (beyond + dropped)[:MAX_DROPPED]
        facts['droppedWhy'] = {n: ('scale-break' if n in beyond else 'contradicts') for n in facts['dropped']}      # the reason of each, for the screen to say
    if not ok:
        return None, 'points-disagree', facts
    m = M_PER_DEG
    east = lambda px, py: (a.real * px + a.imag * py + b.real) / (k * m) + lon_c      # noqa: E731
    north = lambda px, py: (a.imag * px - a.real * py + b.imag) / m + lat_c      # noqa: E731
    cal = {'lon': [0.0, east(0, 0), float(w), east(w, 0)], 'lat': [0.0, north(0, 0), float(h), north(0, h)], 'residual': round(miss, 3), 'lonV': a.imag / (k * m), 'latU': a.imag / m}
    return cal, None, facts


def _breaks(curves):
    """[[x, y]…] (at most MAX_BREAKS): for each stroked path that holds a zigzag between two stretches, the END of the path on the side where the stretch after the zigzag is the shorter, top-left points: the place of the symbol that
    stands beyond a scale break. A zigzag: at least ZIG_TURNS turns of more than ZIG_TURN_DEG, alternately one way and the other, between strokes of at most ZIG_SEG_MAX_PT."""
    out = []
    for o in curves[:MAX_CURVES]:
        pts = o.get('pts') if isinstance(o, dict) else None
        if not isinstance(pts, (list, tuple)) or not ZIG_PTS[0] <= len(pts) <= ZIG_PTS[1] or not o.get('stroke') or o.get('fill') or not (o.get('linewidth') or 0) >= ZIG_STROKE_MIN:
            continue
        try:
            p = [(float(a), float(b)) for a, b in pts]
        except (TypeError, ValueError):
            continue
        if not all(math.isfinite(v) for q in p for v in q):
            continue
        seg = [(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]) for i in range(len(p) - 1)]
        length = [math.hypot(*s) for s in seg]
        sign = []      # the sharp turn between a stroke and the next, +1 / -1, or 0
        for i in range(len(seg) - 1):
            cross, dot = seg[i][0] * seg[i + 1][1] - seg[i][1] * seg[i + 1][0], seg[i][0] * seg[i + 1][0] + seg[i][1] * seg[i + 1][1]
            sharp = length[i] > 0 and length[i + 1] > 0 and abs(math.degrees(math.atan2(cross, dot))) > ZIG_TURN_DEG
            sign.append((1 if cross > 0 else -1) if sharp and length[i] <= ZIG_SEG_MAX_PT and length[i + 1] <= ZIG_SEG_MAX_PT else 0)
        first = last = None
        run = 0
        for i, s in enumerate(sign):      # the longest run of alternating sharp turns
            run = run + 1 if s and (i > 0 and sign[i - 1] == -s or run == 0) else (1 if s else 0)
            if run >= ZIG_TURNS and (last is None or run > last - first + 1):
                first, last = i - run + 1, i
        if first is None:
            continue
        before, after = sum(length[:first + 1]), sum(length[last + 1:])      # the stretches either side of the run
        if before != after:
            out.append([round(p[0][0], 1), round(p[0][1], 1)] if before < after else [round(p[-1][0], 1), round(p[-1][1], 1)])
        if len(out) >= MAX_BREAKS:
            break
    return out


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


def _graduations(labels, hz, vt):
    """(lats, lons, skew) of the graduation `labels` (words of the page) against the short ticks `hz` (horizontal) and `vt` (vertical), as `read` returns them."""
    lats, lons, skew = [], [], 0.0
    mins = [v for v in labels if MIN.fullmatch(v['text'])]      # the minutes, sorted out ONCE: searched for each degree (a page full of labels made the search quadratic on all of them)
    for w in labels:
        m = LAT.fullmatch(w['text'])
        if m:
            below = next((v for v in mins if abs(v['x0'] - w['x0']) < 4 and -2 < v['top'] - w['bottom'] < 5), None)
            if below is not None:
                edge = (w['bottom'] + below['top']) / 2
                near = [l for l in hz if abs(l['top'] - edge) < 3 and (abs(l['x1'] - w['x0']) < 8 or abs(l['x0'] - w['x1']) < 8 or l['x0'] < w['x0'] < l['x1'] + 8)]
                if near:
                    minutes = MIN.fullmatch(below['text'])
                    letter = m.group(2) or (minutes.group(2) if minutes.group(2) in ('N', 'S') else None)
                    tick = max(near, key=lambda l: l['width'])
                    seconds = next((SECONDS.fullmatch(v['text']) for v in labels if abs(v['x0'] - w['x0']) < 4 and -2 < v['top'] - below['bottom'] < 5 and SECONDS.fullmatch(v['text'])), None)
                    lats.append([int(m.group(1)) + int(minutes.group(1)) / 60 + (int(seconds.group(1)) / 3600 if seconds else 0.0), letter, float(tick['top'])])
                    if len(lats) <= MAX_LABELS:
                        skew = max(skew, _skew((tick['top'], tick['x0'], tick['width']), [(l['top'], l['x0'], l['width']) for l in hz]))
        m = LON.match(w['text'])
        if m:
            near = [l for l in vt if w['x0'] - 1 < l['x0'] < w['x1'] + 4 and (abs(l['bottom'] - w['top']) < 9 or abs(l['top'] - w['bottom']) < 9)]
            if near:
                tick = max(near, key=lambda l: l['height'])
                more = SECONDS.search(w['text'][m.end():])      # « 001° 15’ 30″ »: the seconds that follow the minutes in the same word
                lons.append([int(m.group(1)) + int(m.group(2)) / 60 + (int(more.group(1)) / 3600 if more else 0.0), m.group(3), float(tick['x0'])])
                if len(lons) <= MAX_LABELS:
                    skew = max(skew, _skew((tick['x0'], tick['top'], tick['height']), [(l['x0'], l['top'], l['height']) for l in vt]))
        elif LONDEG.fullmatch(w['text']):
            v = next((v for v in mins if abs(v['top'] - w['top']) < 3 and -1 <= v['x0'] - w['x1'] < 10), None)
            near = [l for l in vt if v is not None and w['x1'] - 2 < l['x0'] < v['x0'] + 2 and (abs(l['bottom'] - w['top']) < 9 or abs(l['top'] - w['bottom']) < 9 or l['top'] < w['bottom'] and l['bottom'] > w['top'])]
            if near:
                tick, minutes = max(near, key=lambda l: l['height']), MIN.fullmatch(v['text'])
                lons.append([int(LONDEG.fullmatch(w['text']).group(1)) + int(minutes.group(1)) / 60, LONDEG.fullmatch(w['text']).group(2) or (minutes.group(2) if minutes.group(2) in ('E', 'W') else None), float(tick['x0'])])
                if len(lons) <= MAX_LABELS:
                    skew = max(skew, _skew((tick['x0'], tick['top'], tick['height']), [(l['x0'], l['top'], l['height']) for l in vt]))
    return lats, lons, skew


def _distinct(found):
    """How many graduations `found` (`[degrees, letter, position]`) holds: the same value west and east of Greenwich is two; a label with no letter beside the same value with one is that one, printed twice."""
    signed = {(round(v, 5), l) for v, l, _p in found}
    return len({(v, l) for v, l in signed if l or not any(w == v and m for w, m in signed)})


def read(page):
    """{ size: [w, h], lats: [[degrees, letter, y]…], lons: [[degrees, letter, x]…], marks: [[x, y, name]…], skew, frame }, top-left points, degrees without a sign; `name`: the point name printed beside
    the symbol, or ''; `skew`: how far apart the graduations facing each other are at most, in points; `frame`: the plan [x0, y0, x1, y1] (`_frame`), or None."""
    out = {'size': [float(page.width), float(page.height)], 'lats': [], 'lons': [], 'marks': [], 'skew': 0.0, 'frame': None, 'uses': {}, 'near': {}, 'notScale': False, 'scale': None, 'breaks': []}
    lines = page.lines
    if len(page.chars) > MAX_CHARS or len(lines) > MAX_LINES:
        return out
    text = page.dedupe_chars(tolerance=1)
    words = text.extract_words(x_tolerance=1.5, keep_blank_chars=True)
    for w in words:
        w['text'] = w['text'].replace('\x92', '’').strip()
    out['notScale'] = any(NOTSCALE.search(w['text']) for w in words)
    out['scale'] = printed_scale(w['text'] for w in words)
    hz = [l for l in lines if l['height'] < 0.3 and 2 <= l['width'] <= 14]
    vt = [l for l in lines if l['width'] < 0.3 and 2 <= l['height'] <= 14]
    lats, lons, skew = _graduations(words, hz, vt)
    if min(_distinct(lats), _distinct(lons)) < 2:      # this reading cannot calibrate the page (`fit`): only THEN read again, so that no calibrated page ever changes
        close = text.extract_words(x_tolerance=1.5, y_tolerance=LINE_PT, keep_blank_chars=True)
        for w in close:
            w['text'] = w['text'].replace('\x92', '’').strip()
        label = lambda t: LAT.fullmatch(t) or MIN.fullmatch(t) or LON.match(t) or LONDEG.fullmatch(t)      # noqa: E731
        have = {(round(w['x0']), round(w['top'])) for w in words if label(w['text'])}
        lats, lons, skew = _graduations(words + [w for w in close if label(w['text']) and (round(w['x0']), round(w['top'])) not in have], hz, vt)      # what the first reading lost, added
    out['lats'], out['lons'], out['skew'] = lats, lons, skew
    for o in page.curves:
        if SYMBOL_PT[0] <= o['width'] <= SYMBOL_PT[1] and SYMBOL_PT[0] <= o['height'] <= SYMBOL_PT[1]:
            mark = [round((o['x0'] + o['x1']) / 2, 1), round((o['top'] + o['bottom']) / 2, 1)]
            if mark not in out['marks']:      # a symbol drawn twice (fill, then stroke) is one symbol
                out['marks'].append(mark)
            if len(out['marks']) >= MAX_MARKS:
                break
    out['lats'], out['lons'] = out['lats'][:MAX_LABELS], out['lons'][:MAX_LABELS]
    out['marks'], out['uses'], out['near'] = _named(out['marks'], words)
    out['skew'] = round(float(out['skew']), 2)
    out['frame'] = _frame(page, [y for _v, _l, y in out['lats']])
    out['breaks'] = _breaks(page.curves)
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
