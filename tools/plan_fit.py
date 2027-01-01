"""The calage of the plan of an aerodrome by the thresholds of its runways (SOG-0947, SPEC § 5 octies « The calage of the plan »): the parent's fit.

The child gave FACTS (`tools/vac_plan_facts.py`): the strips of the plan, each with the number printed at its two ends and the position of each end on the page. This module pairs those ends with the published
runway ends of the base, fits ONE similarity (a scale, a turn, a move: the plan is drawn to scale and never mirrored) and CHECKS it on an independent point before saying anything. Pure functions, standard library only,
no file, no network, no clock: the base rows are given.

The pairing. A number printed at the end of a strip names the end of the PAVEMENT that the strip draws. The base gives for a runway end `lat` / `lon`, the THR, which is the end of the pavement, and `dthr`, the
displaced threshold that lies `displaced` feet further on: only `lat` / `lon` is paired, never `dthr` (a displaced threshold is not the end of the pavement). A record that the base derived from a procedure
(`approx: true`) names a landing threshold, possibly displaced: it is never paired.

The fit and its control (the owner's rule: with no independent control there is no automatic calage). Two ends of ONE strip, both paired, give the similarity exactly, with no residual: its « error » is zero by
construction. The calage is therefore fitted on one strip and judged on the paired ends that it was NOT fitted on (a second strip), each strip in turn; the number kept is the largest distance, on the page, between a
control end and the place that the fit gives it. When every control passes, the calage is refitted by least squares on all the paired ends (the same similarity, a little steadier). A plan with one strip only is controlled by its
GRAPHIC SCALE when it prints one (the length of the bar on the page against the metres it says, at the scale of the fit); with neither a second strip nor a scale bar there is no control: no calage.
The NORTH ARROW, when the plan prints one, checks the TURN of every fit: the direction of north that the fit gives on the page against the arrow, 5 degrees at most; it is a check, never a control.

Why a plan stays uncalibrated, for the log (SPEC): `no-runway-drawn`, `no-published-threshold`, `one-point`, `no-control`, `north-disagrees`, `outside-tolerance`; in the file the first three are `no-thresholds`
and the others `contradicted`."""
import math
import re

M_PER_DEG = 111195.0
METHOD = 'automatic_runway_thresholds'      # the method of the calage in the chart file (`aero_charts.METHODS`)
NUMBER = re.compile(r'(0[1-9]|[12][0-9]|3[0-6])[LRC]?')
METRES_PER_PT = (1.0, 100.0)      # one point of the page on the ground: 1 : 2 800 (finer than any plan of a VAC) to 1 : 280 000 (coarser than any)
MIN_SPAN_PT = 20.0                # the two ends of the strip that carries the fit are this far apart at least on the page
TOLERANCE_PT = 3.0                # PROVISIONAL, like the one of the points fit: the measure of the owner's own proof sets it. Its reason: a control end is drawn to within one line of the fill (0.5 pt) and so are the two ends of the fit,
#                                   which the fit multiplies by two at most at a control end; the pavement edge that is drawn and the threshold that is published may differ by a stopway line or a bar (1 pt); 3 pt is their sum.
NORTH_TOLERANCE_DEG = 5.0         # the shaft of an arrow is 15 to 150 pt long and drawn to within a line (1 pt at each end: 4 degrees at the shortest, 0.8 at 80 pt) and the meridians of a chart lean by 1 degree at most across a plan; an arrow of the MAGNETIC north
#                                   (declination up to 5 degrees in the French territories) is not taken for the true north: it disagrees and the plan is left to the owner
BAR_TOLERANCE = (1.0, 0.03)      # (points, share) of the length of the bar: the larger. The bar is drawn to within a line at each end (1 pt); the scale of the fit is the one of the strip, itself drawn to within a line at each end (under 1 % of a strip of 100 pt or more)
WHY_FILE = {'no-runway-drawn': 'no-thresholds', 'no-published-threshold': 'no-thresholds', 'one-point': 'no-thresholds', 'no-control': 'contradicted', 'north-disagrees': 'contradicted', 'outside-tolerance': 'contradicted'}


def _finite(v):
    return type(v) in (int, float) and math.isfinite(v)


def paired(plan, runways):
    """[{ runway, xy, at: (lon, lat), axis }]: the ends of the plan whose number has a published end in `runways` ({ number: { lat, lon, approx? } }); an `approx` record, a position outside the earth, one that is
    not finite is never paired."""
    out = []
    for i, axis in enumerate(plan['axes']):
        for end in axis['ends']:
            r = runways.get(end['runway'])
            if isinstance(r, dict) and not r.get('approx') and _finite(r.get('lon')) and _finite(r.get('lat')) and -180 <= r['lon'] <= 180 and -90 <= r['lat'] <= 90:
                out.append({'runway': end['runway'], 'xy': end['xy'], 'at': (float(r['lon']), float(r['lat'])), 'axis': i})
    return out


def _similarity(points, lon_c, lat_c):
    """(a, b) of z = a * w + b (complex: w = x - i y of the page, z = east + i north in metres around (lon_c, lat_c)) fitted by least squares on `points`; None when the points do not fix it."""
    k = math.cos(math.radians(lat_c))
    ws = [complex(p['xy'][0], -p['xy'][1]) for p in points]
    zs = [complex((p['at'][0] - lon_c) * k * M_PER_DEG, (p['at'][1] - lat_c) * M_PER_DEG) for p in points]
    wm, zm = sum(ws) / len(ws), sum(zs) / len(zs)
    var = sum(abs(w - wm) ** 2 for w in ws)
    if var <= 0:
        return None
    a = sum((w - wm).conjugate() * (z - zm) for w, z in zip(ws, zs)) / var
    return a, zm - a * wm, ws, zs


def _miss(fit, points, lon_c, lat_c):
    """The largest distance, in points of the page, between each of `points` and the place that `fit` gives it."""
    a, b = fit[0], fit[1]
    k = math.cos(math.radians(lat_c))
    worst = 0.0
    for p in points:
        w = complex(p['xy'][0], -p['xy'][1])
        z = complex((p['at'][0] - lon_c) * k * M_PER_DEG, (p['at'][1] - lat_c) * M_PER_DEG)
        worst = max(worst, abs(a * w + b - z) / abs(a))
    return worst


def _north_gap(a, arrow):
    """The angle, in degrees, between the north that the fit `a` gives on the page and the arrow { tail, head }: (arrow - north) wrapped to -180..180."""
    w = 1j / a      # the page vector of one unit of ground north: w = x - i y
    north = math.atan2(-w.imag, w.real)
    drawn = math.atan2(arrow['head'][1] - arrow['tail'][1], arrow['head'][0] - arrow['tail'][0])
    return (math.degrees(drawn - north) + 180) % 360 - 180


def _bar_miss(a, bar):
    """The distance, in points, between the length that the fit gives to the bar (its metres at the scale of the fit) and the length drawn, and the most that it may be."""
    return abs(bar['metres'] / abs(a) - bar['pt']), max(BAR_TOLERANCE[0], BAR_TOLERANCE[1] * bar['pt'])


WITNESS_M = 150.0      # PROVISIONAL (the owner's eye sets it, in Maintenance › Cartes): a calage by the graduations of an ADC is refused when the published runway ends that it lays are this far, on average, from the ends drawn. Its reason: the
#                        pavement drawn and the threshold published differ by a stopway, a clearway or a displaced threshold, which moves ONE end by a hundred metres or more and never all of them the same way; a calage that is WRONG moves
#                        them all the same way, and a mean above this is a shift of the whole chart, not of one end


def witness(cal, plan, runways):
    """{ checked, on, mean } or None: a calage by graduations `cal` ({ lon: [x0, lon0, x1, lon1], lat: [y0, lat0, y1, lat1] }, the axes of `iac_graticule.fit`) judged by the runway ends that the plan of an ADC draws (`plan`, the facts of
    `vac_plan_facts.read_adc_page`) against the published ends `runways` (`paired`: the THR, never `dthr`, never an `approx` record). `checked` ends were paired; `on` of them lie within TOLERANCE_PT of the place that the calage gives them
    (a fact beside the calage, as the symbols of the published points are for an approach chart); `mean` is the mean distance, in metres of the ground, of every paired end to that place. None when the plan draws nothing that is paired
    (neither confirmed nor refused). It corrects nothing."""
    if not isinstance(plan, dict) or not plan.get('axes') or not runways:
        return None
    pts = paired(plan, runways)
    if not pts:
        return None
    (x0, lon0, x1, lon1), (y0, lat0, y1, lat1) = cal['lon'], cal['lat']
    kx, ky = (x1 - x0) / (lon1 - lon0), (y1 - y0) / (lat1 - lat0)      # points of the page for one degree
    metres = M_PER_DEG / abs(ky)
    gaps = [math.dist(p['xy'], (x0 + (p['at'][0] - lon0) * kx, y0 + (p['at'][1] - lat0) * ky)) for p in pts]
    return {'checked': len(pts), 'on': sum(g <= TOLERANCE_PT for g in gaps), 'mean': round(sum(gaps) / len(gaps) * metres, 1)}


def fit(plan, runways, size):
    """({ lon, lat, lonV, latU, residual, facts }, None) or (None, why): the calage of the plan of a page of `size` [w, h] (points, from the top-left) by the thresholds of `runways`. `lon` and `lat` are the two axis fits
    of the author's calages (`[0, value at 0, size, value at size]`) with the cross terms of a turned drawing (`lonV`, `latU`): longitude = lon(x) + lonV * y, latitude = lat(y) + latU * x, the form of
    `iac_graticule.fit_points`. `residual` is the largest distance on the page between a CONTROL end and the place that the fit gives it (points). `facts`: { metres, turn, paired, controlled }."""
    if not isinstance(plan, dict) or not plan.get('axes'):
        return None, 'no-runway-drawn'
    pts = paired(plan, runways)
    if not pts:
        return None, 'no-published-threshold'
    whole = [a for a in range(len(plan['axes'])) if sum(p['axis'] == a for p in pts) == 2]
    if not whole:
        return None, 'one-point'
    lon_c, lat_c = sum(p['at'][0] for p in pts) / len(pts), sum(p['at'][1] for p in pts) / len(pts)
    worst, controlled, bars, bar = 0.0, set(), [], plan.get('bar')
    for a in whole:
        mine = [p for p in pts if p['axis'] == a]
        if math.dist(mine[0]['xy'], mine[1]['xy']) < MIN_SPAN_PT:
            return None, 'one-point'
        fitted = _similarity(mine, lon_c, lat_c)
        if fitted is None or not METRES_PER_PT[0] <= abs(fitted[0]) <= METRES_PER_PT[1]:
            return None, 'outside-tolerance'
        others = [p for p in pts if p['axis'] != a]
        if others:
            worst = max(worst, _miss(fitted, others, lon_c, lat_c))
            controlled.update(p['runway'] for p in others)
        if bar:
            miss, most = _bar_miss(fitted[0], bar)
            if miss > most:
                return None, 'outside-tolerance'
            bars.append(miss)
    if not controlled and not bars:
        return None, 'no-control'
    if worst > TOLERANCE_PT:
        return None, 'outside-tolerance'
    a, b, _ws, _zs = _similarity(pts, lon_c, lat_c)
    if not METRES_PER_PT[0] <= abs(a) <= METRES_PER_PT[1]:
        return None, 'outside-tolerance'
    if plan.get('north') and abs(_north_gap(a, plan['north'])) > NORTH_TOLERANCE_DEG:
        return None, 'north-disagrees'
    k = math.cos(math.radians(lat_c))
    w, h = float(size[0]), float(size[1])
    east = lambda px, py: (a.real * px + a.imag * py + b.real) / (k * M_PER_DEG) + lon_c      # noqa: E731
    north = lambda px, py: (a.imag * px - a.real * py + b.imag) / M_PER_DEG + lat_c      # noqa: E731
    control = 'runway' if controlled and worst >= max(bars, default=0.0) else 'scale'      # the control that gives the number kept (`residual`): the one that the owner reads
    cal = {'lon': [0.0, east(0, 0), w, east(w, 0)], 'lat': [0.0, north(0, 0), h, north(0, h)], 'lonV': a.imag / (k * M_PER_DEG), 'latU': a.imag / M_PER_DEG, 'residual': round(max([worst, *bars]), 3),
           'facts': {'metres': round(abs(a), 3), 'turn': round(math.degrees(math.atan2(a.imag, a.real)), 2), 'paired': sorted(p['runway'] for p in pts), 'controlled': sorted(controlled), 'controls': [k for k, v in (('runway', controlled), ('scale', bars)) if v], 'control': control, 'north': round(_north_gap(a, plan['north']), 2) if plan.get('north') else None}}
    return cal, None
