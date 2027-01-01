"""The child process that runs the automatic calage of a VAC on ONE owned copy (SOG-0843, the relay's GO of 9 Dec 2026): `automatic_seed` of `tools/report-vfr/vac_auto.py` (the
suite's own reader since 14 December 2026). Launched by `tools/pdf_guard.py` only (`python -I`, an empty temporary folder, a cleaned environment, time and memory bounded by its parent), never by a page and never on a path
that comes from a page. The same two forms as `pdf_child.py` (one PDF: path, output, first page, last page (excluded), characters per page, package folders; several PDFs: `--many`, output, characters
per page, pages per PDF, characters for the pack, package folders, then the paths), each writing ONE JSON file.

A PDF of more than AUTO_PAGES pages is not read (a VAC has a few pages; the longest heliport book published has 15). For each page, the text of the page is the JSON of
`{ 'size': [widthPt, heightPt], 'cal': { 'longitude': [x0, lon0, x1, lon1], 'latitude': [y0, lat0, y1, lat1], 'residualPdfPt': r } | null }`: only what the calage needs (the author's tool also
finds vectors, features and texts: dropped here). `cal` also has 'mapFrameBoundsPdf' and 'blankBoundsPdf', together, only when a second drawing was found under the map. The answer of this process is an UNTRUSTED input: the parent revalidates it field by field (`tools/aero_chart_local.py`). It opens no network and no
file other than the PDF and its output. A page whose second drawing was found also gets `plan`: the runway strips of that drawing with the number printed at each end (`tools/vac_plan_facts.py`, SOG-0947)."""
import json
import math
import re
import sys
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pdf_child import _setup  # noqa: E402

AUTO_PAGES = 20
MAX_SCALE_TEXT = 200_000      # characters of a page searched for a printed scale
# The ATTRIBUTE of a VAC page, `sight` (the ergonomist, 20 Dec 2026, the user: « le tracé du tour est repéré dans la VAC du tour, les points de report dans la VAC plus large ») : which of the two published
# charts the page is, read ONCE from the text the reader of the VAC has already extracted (the PDF is not opened again, nothing changes in the author's reader). A LABEL for the display and for the
# nature of the tracks found on the page, nothing else: a hostile PDF chooses its value, so nothing that judges, calibrates, delivers or exports may rest on it. Closed: a value of SIGHT_FORMS that is
# EMITTED (SIGHT_EMITTED), or nothing. The forms are the headers as published, compared as WHOLE LINES after one normalisation (NFKC, accents removed, case folded, spaces folded): equality, never a
# pattern, so a text built for the worst case costs one pass. « ATTERRISSAGE A VUE » then « Visual landing »: the heliport VAC of LFRS, read by the relay on the user's capture. SOG-1030 (the relay, 1 Jan 2027): the
# header of the APPROACH chart (« APPROCHE A VUE », « Visual approach ») is read the same way and gives `approach`; three states, kept distinct for the screen: `landing`, `approach`, and NO value (= not recognised:
# neither header on the page, a line that says more than the header, both families at once: never the first found). The forms are those the page already named; a real extracted header has not been cited yet (asked).
SIGHT_FORMS = {'landing': ('atterrissage a vue', 'visual landing'), 'approach': ('approche a vue', 'visual approach')}
SIGHT_EMITTED = ('landing', 'approach')
SIGHT_TEXT = 100_000      # characters of the page text examined (the header is at the top right of the page: its place in the extracted text is not known, so not the first line only)
SIGHT_LINES = 800         # lines examined
SIGHT_LINE = 120          # characters of a line that can be a header: a longer line is a sentence, never one
KEEP = ('longitude', 'latitude', 'residualPdfPt')
# SOG-0855 (a): the attributes of the published final turns that `automatic_seed` reads per page (bdd6cd9ba, `circuitReading`): ONLY the runway and the hand of each row and the reason
# the page was left unread, in closed forms; the source coordinates, the identifiers and the paths of the tool are dropped here, the parent revalidates the rest
RUNWAY = re.compile(r'(0[1-9]|[12][0-9]|3[0-6])[LRC]?')
HANDS = ('MG', 'MD')
MAX_ROWS = 32
METHOD = 'published_final_turn_glyph'
SHA = re.compile(r'[0-9a-f]{64}')
UNREAD = ('unsupported-circuit-layout', 'circuit-unread', 'ambiguous-turn-association')


def circuits_of(p, reading):
    """{ reading, rows: [{ id, runway, hand, page, sha256, handMethod, status }], unread: [reason] } of one page of the tool, in closed forms; None when the tool has no circuit reading (an older one).
    The source of a row (PDF coordinates, references, paths) is dropped here."""
    if type(reading) is not int or not isinstance(p, dict):
        return None
    rows, by_key = [], {}
    entries=(p.get('traceModel')or{}).get('entryIndications',[])
    observed=[]
    known={(r.get('runway'),r.get('hand')) for r in p.get('circuits',[]) if isinstance(r,dict)}
    for e in entries if isinstance(entries,list) else []:
        if e.get('hand') not in HANDS:continue
        for runway in e.get('runways',[]):
            if (runway,e['hand'])not in known:continue  # a classified branch cannot manufacture a publishable runway hand
            observed.append({'id':f"ZZZZ:{runway}:{e['hand']}:auto-p{p.get('pdfPage',1)}",'runway':runway,'hand':e['hand'],'page':p.get('pdfPage'),'sha256':e.get('source',{}).get('sha256'),'handMethod':METHOD,'status':'check','entry':e})
    for r in [*(p.get('circuits') or []),*observed]:
        if not isinstance(r,dict):continue
        runway,hand=r.get('runway'),r.get('hand');key=(runway,hand)
        if not(isinstance(runway,str) and RUNWAY.fullmatch(runway) and hand in HANDS and r.get('handMethod')==METHOD and r.get('status')=='check' and type(r.get('page'))is int and isinstance(r.get('sha256'),str) and SHA.fullmatch(r['sha256']) and isinstance(r.get('id'),str) and len(r['id'])<=40):continue
        if key not in by_key:
            if len(rows)>=MAX_ROWS:return {'reading':reading,'rows':[],'unread':['circuit-unread']}
            row={k:r[k] for k in ('id','runway','hand','page','sha256','handMethod','status')};rows.append(row);by_key[key]=row
        row=by_key[key];e=r.get('entry')
        if e:
            m=meta_of({'metadata':e['metadata']});detail={k:m[k] for k in ('aircraftTypes','aircraftBasis','altitudeFt','heightFt')}
            details=row.setdefault('details',[])
            if detail not in details:
                if len(details)>=8:return {'reading':reading,'rows':[],'unread':['circuit-unread']}
                details.append(detail)
    why = [x if x in UNREAD else ('page-bound' if 'bound' in str(x) else 'failed') for x in (p.get('circuitUnread') or [])[:4] if isinstance(x, str)]
    return {'reading': reading, 'rows': rows, 'unread': sorted(set(why))}


def classing_apart(tool):
    """The author's family classification (`circuit_family_detectors`) runs after the hands are read and only sorts them into families, which this child drops. When it gives up (one of its bounds),
    `vac_auto` would replace the reasons of the reader of the hands by that bound, and a read hand would be shown « not read »: the page keeps what the reader of the hands said (rows and reasons)."""
    detect = tool.circuit_family_detectors
    if getattr(detect, 'apart', False):
        return

    def apart(*args):
        try:
            return detect(*args)
        except ValueError:
            return {name: {'state': 'echec', 'hands': [], 'evidence': []} for name in tool.CIRCUIT_FAMILIES}
    apart.apart = True
    tool.circuit_family_detectors = apart


def page_scale(p):
    """The scale PRINTED on a page (`iac_graticule.printed_scale`), from the text the reader of the VAC has already extracted: the PDF is not opened a second time, so the calage loses no time and no memory to it.
    None without a text or without the reader; never an error. A printed number: only the starting size of a hand calage."""
    text = p.get('text') if isinstance(p, dict) else None
    if not isinstance(text, str):
        return None
    try:
        import iac_graticule
        return iac_graticule.printed_scale([text[:MAX_SCALE_TEXT]])
    except Exception:      # noqa: BLE001  (no scale: the calage of the page is not concerned)
        return None


def _fold(line):
    """A line of text in the one normal form that the headers are compared in (NFKC, accents removed, case folded, spaces folded)."""
    s = unicodedata.normalize('NFKD', unicodedata.normalize('NFKC', line))
    return ' '.join(''.join(c for c in s if not unicodedata.combining(c)).casefold().split())


def sight_of(text):
    """'landing' when the text of the page has, as a WHOLE LINE, the header of the chart of the circuit (SIGHT_FORMS) and no other family's; None otherwise, and None when both families are there (ambiguous: never
    the first found). Bounded: SIGHT_TEXT characters, SIGHT_LINES lines of at most SIGHT_LINE characters, compared by equality. Never returns, logs or keeps any text."""
    if not isinstance(text, str):
        return None
    found = set()
    for line in text[:SIGHT_TEXT].split('\n')[:SIGHT_LINES]:
        if 0 < len(line.strip()) <= SIGHT_LINE:
            s = _fold(line)
            for family, forms in SIGHT_FORMS.items():
                if s in forms:
                    found.add(family)
    return next(iter(found)) if len(found) == 1 and next(iter(found)) in SIGHT_EMITTED else None


def page_text(p, reading=None):
    cal = p.get('calibration') if isinstance(p, dict) else None
    out = {'size': [p.get('widthPt'), p.get('heightPt')] if isinstance(p, dict) else None, 'cal': {k: cal.get(k) for k in KEEP} if isinstance(cal, dict) else None}
    if out['cal'] is not None and 'blankBoundsPdf' in cal:      # a second drawing found under the map: the two go together, only then
        out['cal'].update({k: cal.get(k) for k in ('mapFrameBoundsPdf', 'blankBoundsPdf')})
    scale = page_scale(p)
    if scale is not None:
        out['scale'] = scale      # printed on the page: only the starting size of a hand calage
    sight = sight_of(p.get('text') if isinstance(p, dict) else None)
    if sight is not None:
        out['sight'] = sight      # which chart the page is (a label: nothing is calibrated, judged or delivered by it)
    circuits = circuits_of(p, reading)
    if circuits is not None:
        out['circuits'] = circuits
    try:
        return json.dumps(out, allow_nan=False)
    except (TypeError, ValueError):      # a number that is not finite, an object that is not plain: this page has no calage
        return json.dumps({'size': None, 'cal': None})


# The tracks that the reader found on a page and that nobody reviewed, kept for the page that shows them (16 Dec 2026). Bounds, each with its reason:
MAX_DRAWN = 250              # over that many drawn rows `vac_auto` groups nothing: an empty list would read « none found » though it gave up
MAX_TRACKS = 256             # tracks of a page: no more than the reader can make from MAX_DRAWN rows
MAX_TRACK_POINTS = 20_000    # points of a page: what the page can draw and the launcher revalidate at once
TRACK_CHARS = 150_000        # text of one page: under the guard's 200 000 characters a page, the calage included
PDF_TRACK_CHARS = 1_000_000  # text of one PDF: twenty pages stay far under the guard's 4 000 000 bytes of an answer, which would lose the whole PDF


# What the reader READ about a drawn track, kept with it (maps.16, 19 Dec 2026): the closed vocabulary of tools/aero_chart_local.py `check_meta`, which revalidates every value. Nothing is guessed: what the reader did not give is `unknown`,
# empty or null, and a feature without metadata (an older reader, a legacy stroke) says nothing.
META_RUNWAY = re.compile(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?')
META_HANDS = ('MD', 'MG')
META_PHASES = ('departure', 'arrival', 'mixed')
META_TYPES = ('all', 'glider', 'helicopter', 'jet', 'powered-aircraft', 'towing', 'turboprop', 'ultralight')
META_SCOPES = ('default-all', 'explicit')
META_BASES = ('trace', 'heading', 'none')
META_FEET = 60000
MAX_META_RUNWAYS = 8


def _listed(values, allowed):
    return sorted({v for v in values if isinstance(v, str) and v in allowed}) if isinstance(values, list) else []


def _cotes(rows):
    """(altitudeFt, heightFt) of a track from the readings that the reader gave it, each an integer from 0 to 60 000 feet or None.

    The altitude (AMSL) and the height (AGL) are TWO attributes of the track (R6 lifted, 22 Dec 2026): each is kept as soon as it is read for THIS track, together or apart. A height that is not under the altitude
    is read by no line (a row that says both, or the two values once they are put together: which of the two is wrong is not known, so neither is served). Two values of the SAME kind read for the same aircraft types and the
    same hand are no choice to make: none is served. Values that differ by type or by hand belong to other attributes: the record has one cote, so none is put on it. Nothing is composed between two tracks
    (the attachment is judged once, at the source)."""
    def feet(v):
        return v if type(v) is int and 0 <= v <= META_FEET else None

    def listed(v):
        return tuple(sorted(x for x in v if isinstance(x, str))) if isinstance(v, list) else ()

    groups = {}
    for r in rows if isinstance(rows, list) else []:
        if not isinstance(r, dict):
            continue
        a, h = feet(r.get('altitudeFt')), feet(r.get('heightFt'))
        nothing = (a, h) == (None, None)
        impossible = a is not None and h is not None and h >= a

        if not nothing and not impossible:
            seen = groups.setdefault((listed(r.get('aircraftTypes')), listed(r.get('hands'))), ([], []))
            if a is not None:
                seen[0].append(a)
            if h is not None:
                seen[1].append(h)

    served = []
    for alts, heights in groups.values():
        a = alts[0] if len(set(alts)) == 1 else None
        h = heights[0] if len(set(heights)) == 1 else None

        if a is not None and h is not None and h >= a:
            a = h = None

        if (a, h) != (None, None):
            served.append((a, h))

    return served[0] if len(groups) == 1 and len(served) == 1 else (None, None)


def vertical_of(metadata):
    out=[];types=_listed(metadata.get('aircraftTypes'),META_TYPES)
    for r in metadata.get('altitudes',[]) if isinstance(metadata.get('altitudes'),list) else []:
        if not isinstance(r,dict):continue
        a,h=(r.get(k) if type(r.get(k))is int and 0<=r[k]<=META_FEET else None for k in ('altitudeFt','heightFt'))
        if a is None and h is None:continue
        src=r.get('source',{});b=src.get('box');sha=src.get('sha256');page=src.get('page')
        if not isinstance(sha,str) or not re.fullmatch('[0-9a-f]{64}',sha) or type(page)is not int or not 1<=page<=2000 or not isinstance(b,list) or len(b)!=4 or any(type(n)not in (int,float) or not math.isfinite(n) or abs(n)>10000 for n in b):continue
        own=_listed(r.get('aircraftTypes'),META_TYPES);basis='caption' if own else 'unknown'
        if not own and metadata.get('aircraftBasis')=='trace' and len(types)==1 and types!=['all']:own=types;basis='trace'
        if len(out)>=128:raise ValueError('vertical observation count bound')
        out.append({'altitudeFt':a,'heightFt':h,'altitudeReference':r.get('altitudeReference') if r.get('altitudeReference')in ('AMSL','MSL','STD') else None,
            'heightReference':r.get('heightReference') if r.get('heightReference')in ('AGL','ASFC','AAL') else None,'aircraftTypes':own,'aircraftBasis':basis,
            'source':{'sha256':sha,'page':page,'box':list(b)}})
    return out


def meta_of(f):
    """What the reader read about the drawn track `f`, as the closed record of the kept file: { runways, hands, phase, aircraftTypes, aircraftScope, aircraftBasis, closed, altitudeFt, heightFt }."""
    m = f.get('metadata') if isinstance(f.get('metadata'), dict) else {}
    runways = sorted({r for r in m['runways'] if isinstance(r, str) and META_RUNWAY.fullmatch(r)}) if isinstance(m.get('runways'), list) else []
    rows = m.get('altitudes')
    altitude,height=_cotes(rows)
    if altitude is not None and height is not None and height>altitude:altitude=height=None
    return {'runways': runways[:MAX_META_RUNWAYS], 'hands': _listed(m.get('hands'), META_HANDS), 'phase': m['phase'] if m.get('phase') in META_PHASES else 'unknown',
            'aircraftTypes': _listed(m.get('aircraftTypes'), META_TYPES), 'aircraftScope': m['aircraftScope'] if m.get('aircraftScope') in META_SCOPES else 'default-all',
            'aircraftBasis': m['aircraftBasis'] if m.get('aircraftBasis') in META_BASES else 'none',
            'verticalObservations':vertical_of(m),
            'closed': (not f['geometryPartial']) if type(f.get('geometryPartial')) is bool else None, 'altitudeFt': altitude, 'heightFt': height}


MAX_META_ARROWS = 16      # the direction signs kept for ONE track (tools/aero_chart_local.py META_ARROWS)
ARROW_PAGE_LIMIT = 10000      # points of the page: the bound of the closed form of a position of the kept file


def arrows_of(f):
    """The direction signs of the drawn track `f` that the reader already read (`metadata.directionSigns`, tools/report-vfr/vac_drawn_tracks.py; the reader is not changed): [{ at: [x, y], axis: [dx, dy] }], in points of the page,
    `at` the tip of the arrow, `axis` its UNIT direction (tail to tip). Only the signs the reader does NOT say ambiguous, finite, within the page bounds and with an axis that has a length; each tip once; at most MAX_META_ARROWS;
    anything else is dropped (nothing is guessed). A hostile or damaged sign is dropped, never repaired."""
    m = f.get('metadata') if isinstance(f.get('metadata'), dict) else {}
    signs = m.get('directionSigns')
    if not isinstance(signs, list) or len(signs) > 256:
        return []
    num = lambda v: type(v) in (int, float) and -1e9 <= v <= 1e9  # noqa: E731      # a comparison, never `isfinite`: a huge integer would raise OverflowError there; NaN and infinity fail it
    out, seen = [], set()
    for s in signs:
        if not isinstance(s, dict) or s.get('ambiguous') is not False:
            continue
        tip, axis = s.get('tipPdfXY'), s.get('axisPdf')
        if not all(isinstance(p, list) and len(p) == 2 and all(num(v) for v in p) for p in (tip, axis)) or any(abs(v) > ARROW_PAGE_LIMIT for v in tip):
            continue
        length = math.hypot(axis[0], axis[1])
        at = [round(float(tip[0]), 2), round(float(tip[1]), 2)]
        if length < 1e-9 or tuple(at) in seen:
            continue
        seen.add(tuple(at))
        out.append({'at': at, 'axis': [round(axis[0] / length, 4), round(axis[1] / length, 4)]})
    return sorted(out, key=lambda a: a['at'])[:MAX_META_ARROWS]


MAX_AIRCRAFT = 16      # the aircraft symbols kept for ONE page (tools/aero_chart_local.py META_AIRCRAFT)
AIRCRAFT_STATES = ('read', 'doubt')


def aircraft_of(p):
    """The aircraft symbols of a page that the reader already read (`aircraftGlyphEvidence.symbols`, the pictogram evidence `pictogramDirectionEvidence`, tools/report-vfr: the reader is not changed): [{ at: [x, y], axis, state }], `at` the
    centre of the footprint in points of the page, `state` `read` (the symbol has its nose, its tail AND an independent direction observation: the pictogram evidence names it, status `check`) with `axis` its UNIT direction (tail to nose,
    in the frame of the page: the Map turns it into an azimuth with the calage, as for the direction signs), or `doubt` (the direction comes from the form alone) with `axis: None`. A symbol without a finite nose, tail, footprint and direction is not served; a rejected
    pictogram (`rejected`) is not a symbol; each centre once; at most MAX_AIRCRAFT; hostile or damaged values are dropped, never repaired. `requiresReview` (a mark of every page, the reader's own) is not a doubt and says nothing here."""
    ev = p.get('aircraftGlyphEvidence') if isinstance(p.get('aircraftGlyphEvidence'), dict) else {}
    symbols = ev.get('symbols')
    if not isinstance(symbols, list) or len(symbols) > 32:
        return []
    pe = p.get('pictogramDirectionEvidence') if isinstance(p.get('pictogramDirectionEvidence'), dict) else {}
    seen_obs = pe.get('observations') if isinstance(pe.get('observations'), list) and len(pe['observations']) <= 64 else []
    observed = {o.get('symbolId') for o in seen_obs if isinstance(o, dict) and o.get('status') == 'check' and o.get('handMethod') == 'published_aircraft_pictogram' and isinstance(o.get('symbolId'), str)}
    num = lambda v: type(v) in (int, float) and -1e9 <= v <= 1e9  # noqa: E731      # a comparison, never `isfinite`: a huge integer would raise OverflowError there; NaN and infinity fail it
    pair = lambda v: isinstance(v, list) and len(v) == 2 and all(num(c) for c in v)  # noqa: E731
    out, seen = [], set()
    for s in symbols:
        if not isinstance(s, dict) or not isinstance(s.get('id'), str):
            continue
        foot, nose, tail, direction = s.get('footprintPdf'), s.get('nosePdf'), s.get('tailPdf'), s.get('directionPdf')
        if not (isinstance(foot, list) and len(foot) == 4 and all(num(c) for c in foot) and pair(nose) and pair(tail) and pair(direction)) or any(abs(c) > ARROW_PAGE_LIMIT for c in foot):
            continue
        length = math.hypot(direction[0], direction[1])
        at = [round((foot[0] + foot[2]) / 2, 2), round((foot[1] + foot[3]) / 2, 2)]
        if length < 1e-9 or tuple(at) in seen:
            continue
        seen.add(tuple(at))
        read = s['id'] in observed
        out.append({'at': at, 'axis': [round(direction[0] / length, 4), round(direction[1] / length, 4)] if read else None, 'state': 'read' if read else 'doubt'})
    return sorted(out, key=lambda a: a['at'])[:MAX_AIRCRAFT]


ROUTE_ROLES = ('arrival', 'departure')
ROUTE_POINT = re.compile(r'[A-Z][A-Z0-9]{0,4}')      # a named point of the legend (« ARR POINT N RWY 27 »): one to five capitals or digits, the first a capital
ROUTE_FRAGMENT = re.compile(r'[CL][0-9]{1,6}:[0-9]{1,4}')
MAX_ROUTE_ROWS = 1536      # the reader's own bound (vac_route_legends MAX_PATHS)


def route_legends_of(p):
    """{ fragment: (role, point) } read from `routeLegendEvidence.rows` of the page the reader returned: the legends that the reader BOUND to a drawn path (role `arrival` or `departure`, the named point). A row out of its
    closed form binds nothing; a fragment bound to two different legends is bound to none (nothing is guessed). The reader is not changed: this only reads what it already returns."""
    rows = p.get('routeLegendEvidence', {}).get('rows') if isinstance(p.get('routeLegendEvidence'), dict) else None
    if not isinstance(rows, list) or len(rows) > MAX_ROUTE_ROWS:
        return {}
    found, refused = {}, set()
    for r in rows:
        if not isinstance(r, dict) or not isinstance(r.get('fragment'), str) or not ROUTE_FRAGMENT.fullmatch(r['fragment']):
            continue
        role, point = r.get('role'), r.get('point')
        if role not in ROUTE_ROLES or not isinstance(point, str) or not ROUTE_POINT.fullmatch(point):
            continue
        if found.setdefault(r['fragment'], (role, point)) != (role, point):
            refused.add(r['fragment'])
    return {k: v for k, v in found.items() if k not in refused}


def route_of(f, legends):
    """{ role, point } of the drawn track `f` when its fragments (`source.fragments`) are bound to ONE route legend, else None: no legend, fragments bound to two different legends, or none of them bound."""
    fragments = f.get('source', {}).get('fragments') if isinstance(f.get('source'), dict) else None
    if not legends or not isinstance(fragments, list) or len(fragments) > 256:
        return None
    bound = {legends[x] for x in fragments if isinstance(x, str) and x in legends}
    return {'role': next(iter(bound))[0], 'point': next(iter(bound))[1]} if len(bound) == 1 else None


def tracks_of(p):
    """The candidates of one page as compact JSON, [[id, [[[u, v], …], …], meta], …] in the reader's frame (`meta`: what the reader read about the track, `meta_of`); None when they are not kept (no calage, the reader gave up, a bound passed): never cut, never « none »."""
    if not isinstance(p, dict) or not isinstance(p.get('calibration'), dict) or not isinstance(p.get('features'), list):
        return None
    if len(p.get('vectors') or []) > MAX_DRAWN or len(p['features']) > MAX_TRACKS:
        return None
    out, points = [], 0
    legends = route_legends_of(p)
    try:
        for f in p['features']:
            segments = [[[round(float(v['pdfXY'][0]), 2), round(float(v['pdfXY'][1]), 2)] for v in s['vertices']] for s in f['segments']]
            points += sum(len(s) for s in segments)
            if points > MAX_TRACK_POINTS:
                return None
            meta = meta_of(f)
            route = route_of(f, legends)
            if route:
                meta['route'] = route      # only when a legend binds the track: the meta of every other track is the one of before
            arrows = arrows_of(f)
            if arrows:
                meta['arrows'] = arrows      # only when the reader read a sign of direction for the track: the meta of every other track is the one of before
            out.append([str(f['id'])[:96], segments, meta])
        from chart_reference_facts import compact_link
        model=p.get('traceModel',{});references=model.get('pointReferences',[]) if isinstance(model,dict) else []
        if not isinstance(references,list) or len(references)>64:return None
        for r in references:
            link=compact_link(r)
            if link is None:continue
            stem=r.get('stem',{});start=stem.get('startPdf');end=stem.get('endPdf')
            if any(not isinstance(q,list) or len(q)!=2 or any(type(v) not in (int,float) or not -10000<=v<=10000 for v in q) for q in (start,end)):return None
            ident='ZZZZ:'+r['chartKind']+':'+r.get('id','')+'-'+r['source']['sha256'][:12]
            if not 0<len(ident)<=96 or len(out)>=MAX_TRACKS or points+2>MAX_TRACK_POINTS:return None
            out.append([ident,[[start,end]],meta_of({'metadata':r.get('metadata',{'aircraftTypes':['all']})}),link]);points+=2
        return json.dumps(out, allow_nan=False, separators=(',', ':'))
    except (KeyError, TypeError, ValueError, IndexError):
        return None


def with_tracks(text, p, left, max_chars):
    """(the page's text with its tracks when they fit, what is left of the PDF's budget). The calage of the page never pays for them."""
    tracks = tracks_of(p)
    if tracks is None or len(tracks) > min(left, TRACK_CHARS) or not text.endswith('}') or len(text) + len(tracks) + 12 > max_chars:
        return text, left
    aircraft = aircraft_of(p)
    extra = ',"aircraft":' + json.dumps(aircraft, allow_nan=False, separators=(',', ':')) if aircraft else ''      # only on a page that has tracks; an empty list is no key
    if len(text) + len(tracks) + len(extra) + 12 > max_chars:
        extra = ''
    return text[:-1] + ',"tracks":' + tracks + extra + '}', left - len(tracks)


PLAN_SECONDS = 30.0          # the time that the plans may take, at most: the child has 120 s in all (pdf_guard.TIMEOUT) for every page of the PDF, and loses EVERYTHING when it overruns
CHILD_SECONDS = 120.0        # pdf_guard.TIMEOUT
STARTED = time.monotonic()   # the child starts at its import
PLAN_CHARS = 4000            # the facts of one plan: at most MAX_AXES axes of two ends each, a few hundred characters; the page keeps its calage whatever the plan costs


def plans_of(path, pages, clock=time.monotonic):
    """{ page number: { frame, axes } } for the pages of `pages` (the author's pages) whose second drawing was found, read from the PDF again (pdfplumber, the author's text records): only the plans that hold at least one
    runway axis. Never raises: a page that cannot be read has no plan, and keeps its calage. It has a BUDGET: at most PLAN_SECONDS, and at most half of what is left of the 120 s of the child, tested before
    each page; past it the pages that are left have no plan and the answer comes whole."""
    frames = {}
    for n, p in enumerate(pages[:AUTO_PAGES], 1):
        cal = p.get('calibration') if isinstance(p, dict) else None
        if isinstance(cal, dict) and isinstance(cal.get('blankBoundsPdf'), list) and cal['blankBoundsPdf']:
            frames[n] = cal['blankBoundsPdf']
    if not frames:
        return {}
    out = {}
    deadline = clock() + min(PLAN_SECONDS, max(0.0, CHILD_SECONDS - (clock() - STARTED)) / 2)
    if str(HERE / 'report-vfr') not in sys.path:
        sys.path.insert(0, str(HERE / 'report-vfr'))
    try:
        import pdfplumber
        import vac_auto
        from pypdf import PdfReader
        import vac_plan_facts
        reader = PdfReader(path)
        with pdfplumber.open(path) as pdf:
            for n, rects in frames.items():
                if clock() > deadline:
                    break
                try:
                    _text, records = vac_auto.text_records(reader.pages[n - 1], pdf.pages[n - 1].height)
                    plan = vac_plan_facts.read_page(pdf.pages[n - 1], records, rects)
                    if plan.get('axes'):
                        out[n] = plan
                except Exception:      # noqa: BLE001  (one page that cannot be read: no plan on it, the others are read)
                    continue
    except Exception:      # noqa: BLE001  (no pdfplumber, an unreadable file: no plans, the calages stand)
        return {}
    return out


def with_plan(text, plan, max_chars):
    """The page's text with its plan facts when they fit. The calage of the page never pays for them."""
    if plan is None:
        return text
    try:
        extra = json.dumps(plan, allow_nan=False, separators=(',', ':'))
    except (TypeError, ValueError):
        return text
    if len(extra) > PLAN_CHARS or not text.endswith('}') or len(text) + len(extra) + 10 > max_chars:
        return text
    return text[:-1] + ',"plan":' + extra + '}'


def read_one(PdfReader, path, max_chars):
    total = len(PdfReader(path).pages)
    if not 1 <= total <= AUTO_PAGES:
        raise ValueError('not a VAC: too many pages')
    if str(HERE / 'report-vfr') not in sys.path:
        sys.path.insert(0, str(HERE / 'report-vfr'))
    import vac_auto
    classing_apart(vac_auto)
    audit = vac_auto.automatic_seed({'icao': 'ZZZZ', 'sources': {'VAC': {'file': path}}})
    pages = audit['sources']['VAC']['pages']
    reading = (audit.get('vac') or {}).get('circuitReading')
    texts, left = [], PDF_TRACK_CHARS
    plans = plans_of(path, pages)
    for n, p in enumerate(pages[:AUTO_PAGES], 1):
        text, left = with_tracks(with_plan(page_text(p, reading)[:max_chars], plans.get(n), max_chars), p, left, max_chars)
        texts.append(text)
    return total, texts


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--many':
        out, max_chars, dirs, paths = sys.argv[2], int(sys.argv[3]), json.loads(sys.argv[6]), sys.argv[7:]
        PdfReader, _counter = _setup(dirs)
        items = []
        for path in paths:
            try:
                total, texts = read_one(PdfReader, path, max_chars)
                items.append({'ok': True, 'pages': total, 'texts': texts, 'fonts': 0})
            except Exception:      # noqa: BLE001  (an unreadable PDF, a page the author's tool cannot read: said, the others are read)
                items.append({'ok': False})
        with open(out, 'w', encoding='utf-8') as f:
            json.dump({'items': items}, f, ensure_ascii=False, allow_nan=False)
        return
    path, out, max_chars, dirs = sys.argv[1], sys.argv[2], int(sys.argv[5]), json.loads(sys.argv[6])
    PdfReader, _counter = _setup(dirs)
    total, texts = read_one(PdfReader, path, max_chars)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump({'pages': total, 'texts': texts, 'fonts': 0}, f, ensure_ascii=False, allow_nan=False)


if __name__ == '__main__':
    main()
