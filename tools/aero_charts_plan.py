"""The second sheet of a VAC page, the plan of the aerodrome (SOG-0947, SPEC § 5 octies): the closed list of the sheets, the key of an entry and the checks of the plan's fields.

Pure functions, standard library only, no file, no network. `tools/aero_charts.py` is the one reader of the chart file and calls `check` from `check_entry`; the verdicts, the export, the queue
read the key from there (`AC.key_of`). Kept apart so that the reader stays under its line ceiling and the contract reads in one place."""

import math
import re

DRAWINGS = ('plan',)      # a drawing of a page other than the page itself. ABSENT = the page
THRESHOLDS = 'automatic_runway_thresholds'      # the calage of a plan by the thresholds of a runway: a plan's only
CONTROLS = ('runway', 'scale')      # what controlled the calage of a plan: a second runway, or the graphic scale of the plan
PLAN_CAUSES = ('no-thresholds', 'contradicted')      # why a plan has no calage; `no-thresholds` is a plan's only


def key_of(e):
    """The identity of an entry, of a verdict, of a row of an export: (sha256, page) for the page itself, (sha256, page, drawing) for another sheet of it. A key of two is the one that every reader had
    before, so nothing that held a page changes."""
    return (e['sha256'], e['page'], e['drawing']) if 'drawing' in e else (e['sha256'], e['page'])


def order_of(e):
    """The order of the file: the aerodrome, the PDF, the page, then the page itself before its plan."""
    return (e['aerodrome'], e['sha256'], e['page'], e.get('drawing', ''))


GAP_PT = 3.0      # the gap, in POINTS OF THE PAGE, between the calage of the publisher and another of the same page above which the page says it (SOG-1039, the ergonomist, 1 Jan 2027): the tolerance that the reader of the plans of a VAC accepts (plan_fit.TOLERANCE_PT) and the unit that the screen of the charts already uses for every gap; a gap in metres would let a taxiway pass on a chart of the ground and send every chart at 1:250 000 out
MAX_GAP = 100_000.0


def _at(g, x, y):
    """The [longitude, latitude] of the point (x, y) of the page (PDF user space) by the calage `g` (its frame: the corners of `box`, an affine map, exact at any point)."""
    x0, y0, x1, y1 = g['box']
    s, t = (x - x0) / (x1 - x0), (y - y0) / (y1 - y0)
    c0, c1, c2, c3 = g['corners']
    return [(1 - s) * (1 - t) * c0[i] + s * (1 - t) * c1[i] + s * t * c2[i] + (1 - s) * t * c3[i] for i in (0, 1)]


def _where(g, lon, lat):
    """The point (x, y) of the page where the calage `g` puts the position (lon, lat): the inverse of `_at` (an affine map of the page into degrees: the three first corners fix it)."""
    x0, y0, x1, y1 = g['box']
    c0, c1, _c2, c3 = g['corners']
    a, b, c, d = c1[0] - c0[0], c3[0] - c0[0], c1[1] - c0[1], c3[1] - c0[1]
    det = a * d - b * c
    s, t = ((lon - c0[0]) * d - (lat - c0[1]) * b) / det, ((lat - c0[1]) * a - (lon - c0[0]) * c) / det
    return x0 + s * (x1 - x0), y0 + t * (y1 - y0)


def gap_of(ours, kept):
    """How far OUR calage puts the page from the calage that is KEPT (the publisher's), in points of the page: `(gap, apart)`. `gap` is the WORST of five points (the centre of the area that the two frames share, and its four corners: the centre alone would hide a turn or a wrong scale) of the distance, on the kept calage's page, between the point and where our calage sends it; `apart` is true when the two frames share no area (the calage ours gives is elsewhere: the largest disagreement, it is said); `(None, False)` when they cannot be compared (one has no frame)."""
    try:
        ax0, ay0, ax1, ay1 = ours['box']
        bx0, by0, bx1, by1 = kept['box']
        ours['corners'], kept['corners']
        x0, y0, x1, y1 = max(ax0, bx0), max(ay0, by0), min(ax1, bx1), min(ay1, by1)
        if not (x1 - x0 >= 1 and y1 - y0 >= 1):
            return None, True
        worst = 0.0
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1), ((x0 + x1) / 2, (y0 + y1) / 2)):
            lon, lat = _at(ours, x, y)
            qx, qy = _where(kept, lon, lat)
            worst = max(worst, math.hypot(qx - x, qy - y))
        return worst, False
    except (KeyError, TypeError, ValueError, ZeroDivisionError, IndexError):
        return None, False


NAME = re.compile(r'[A-Z0-9]{2,8}')      # the name of a point of the base: letters and figures
DROP_WHY = ('scale-break', 'contradicts')      # why a symbol was left out of the fit by the named points: beyond a zigzag (a scale break) of its leg, or it contradicts the others (tools/iac_graticule.py DROP_WHY, the same words)


def check_dropped(f, refused, maximum=8):
    """The optional `dropped` of the facts of a calage by the named points (SOG-0963): the names of the symbols that were left out of the fit, one to `maximum` different names, and `droppedWhy` (with it, never without it):
    the reason of each, a word of DROP_WHY, for exactly those names. For the entry and for the stored record."""
    if 'dropped' in f:
        d = f['dropped']
        if not isinstance(d, list) or not 1 <= len(d) <= maximum or len(set(d)) != len(d) or not all(isinstance(n, str) and NAME.fullmatch(n) for n in d):
            raise refused('bad-value')
        w = f.get('droppedWhy')
        if not isinstance(w, dict) or set(w) != set(d) or not all(isinstance(v, str) and v in DROP_WHY for v in w.values()):
            raise refused('bad-value')
    elif 'droppedWhy' in f:
        raise refused('bad-value')


def check_tried(t, refused, need, maximum):
    """The optional `tried` of a page left without a calage after the NAMED POINTS were tried and were too few: { n: the symbols recognised on the page, need: how many the fit needs, close: whether the ones found are too close together }.
    `need` is the one of the code (tools/iac_graticule.py POINTS_MIN), `n` below it or `close` true (enough of them, but a cluster fixes neither the scale nor the turn)."""
    if not isinstance(t, dict) or set(t) != {'n', 'need', 'close'} or type(t['n']) is not int or not 0 <= t['n'] <= maximum or t['need'] != need or type(t['close']) is not bool:
        raise refused('bad-value')
    if t['close'] != (t['n'] >= need):
        raise refused('bad-value')


def check(e, refused, number, limit):
    """Raises `refused(code)` for an entry `e` (its shape already closed) whose sheet fields are not the contract's: `drawing` and `drawingBox` together, a sheet of the list on a VAC, a box of some extent, a calage with
    no `blank` and whose box is the plan's frame, the thresholds and `no-thresholds` on a plan only, and no cause but the two of a plan."""
    plan = 'drawing' in e
    if isinstance(e['georef'], dict) and 'control' in e['georef'] and (not plan or e['georef'].get('method') != THRESHOLDS or e['georef']['control'] not in CONTROLS or e['georef'].get('residual') is None):
        raise refused('bad-value')      # the control that gave the number kept, on the calage of a plan only
    if plan != ('drawingBox' in e):
        raise refused('bad-shape')
    g = e['georef']
    if not plan:
        if isinstance(g, dict) and g.get('method') == THRESHOLDS or e.get('why') == 'no-thresholds':
            raise refused('bad-value')      # the thresholds fit a plan, never a page
        return
    b = e['drawingBox']
    if e['drawing'] not in DRAWINGS or e['genres'] != ['VAC'] or not isinstance(b, list) or len(b) != 4:
        raise refused('bad-value')
    for v in b:
        number(v, -limit, limit)
    if not (b[2] - b[0] >= 1 and b[3] - b[1] >= 1):
        raise refused('bad-value')
    if isinstance(g, dict) and ('blank' in g or ('box' in g and any(abs(x - y) > 1e-3 for x, y in zip(g['box'], b)))):
        raise refused('bad-value')      # the calage of the plan is the plan's own: its box is the frame of the plan, nothing is left to patch
    if 'why' in e and e['why'] not in PLAN_CAUSES:
        raise refused('bad-value')


def framed(rows, frames, geometry, author_frame, check_georef, errors):
    """The rows with the frame of their calage where the geometry of the page is known (`aero_charts.framed`). A PLAN row (`drawing`) has its `drawingBox` put here, from the frame the producer made for it (`frames` is keyed by
    `key_of`, the geometry by the page): a plan whose frame cannot be made is dropped (nothing says where it is); a plan whose calage the file would refuse keeps its sheet and loses the calage (`contradicted`)."""
    out = []
    for e in rows:
        f, g = frames.get(key_of(e)), geometry.get((e['sha256'], e['page']))
        plan = 'drawing' in e
        try:
            frame = author_frame(f, g) if f is not None and g is not None else None
        except errors:
            frame = None
        if plan:
            if frame is None:
                continue      # no box, no sheet
            e['drawingBox'] = frame['box']
        if e['georef'] is not None and frame is not None:
            try:
                e['georef'] = check_georef({**e['georef'], **frame})
            except errors:
                if plan:
                    e['georef'], e['why'] = None, 'contradicted'
        out.append(e)
    return out
