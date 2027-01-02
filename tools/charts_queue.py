"""The queue of the charts to check (SOG-0903 lot 2, lot A of the calibration service; `base/charts { action: 'queue' }`, READ ONLY).

One answer for the page « Planches » (Maintenance › Cartes): every CURRENT page of the chart file (tools/aero_charts.py: the one reader, strict, bounded, revalidated on every read),
reduced to the fields the page needs and to nothing else — never a path, never the name of the PDF a page was read from, never a URL.

  · a card: `sha256`, `page`, `icao`, `kind` (the first genre of the page), `status`, and, when the index says them: `name` (a TITLE written on the page, never a file name: a title taken from the file name is
    left out), `runway`, `bytes`, `method` (`publisher` | `grid` | `manual`), `residualPt`, `controlled`, `points` (the published points that confirm an automatic calage), `cause`, `georef`
    (`{ frame: 'bl', box, corners, blank? }`), `box` (the box of the page where the index knows it: the calage frame of a calibrated page, the whole visible page of a page with no calage where its geometry was read, in points, the frame 'bl'), `print` (what defines the card: the page's verdicts are written against it, tools/charts_verdict.py),
    `verdictAt` (the instant of the owner's verdict that applies);
  · `status`: `pending` (a calage the owner has not judged), `verified` (judged good, or the owner's own calage: method `manual`), `refused` (judged bad: the calage is still shown, with its method), `not-a-map`
    (no calage, no method), `nogrid` (no frame found: a page without grid), `uncalibrated` (no calage, with its `cause` when the index says it);
  · `cause`, the closed list of the page: `few-graduations`, `no-position` (labels without a hemisphere letter and the aerodrome unknown to the base), `skewed-graduations` (the index says `not-aligned`), `no-frame`, `contradicted` (the published points refuse the calage), `no-auto` (a page with no calage of a kind for which no automatic calage is tried: APDC, GMC, `aero_chart_local.NO_AUTO_KINDS`; a VAC or VACH with no calage has no cause);
  · a page `stale` (kept from an older build, its chart reissued) is COUNTED (`stale`) and not served: the « reissued » chip waits for the link to the new page;
  · the answer is bounded (MAX_ANSWER bytes once serialised, the rest counted in `truncated`).
Nothing is written, nothing is read but the index file and the files of tracks that the reader of this workstation kept (each remembered by its signature), no network, no PDF is opened. Standard library only; the file is untrusted data (aero_charts.parse revalidates every field)."""
import json
import os
import re
import sys
import threading
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import aero_chart_local as L
import aero_charts as AC
import charts_delivery as D
import charts_tracks as CT
import charts_verdict as CV

MAX_ANSWER = 2 * 1024 * 1024      # the serialised answer; the cards that do not fit are counted in `truncated`
WHY_CAUSE = {'few-graduations': 'few-graduations', 'not-aligned': 'skewed-graduations', 'no-frame': 'no-frame', 'contradicted': 'contradicted', 'no-position': 'no-position', 'points-disagree': 'points-disagree', 'scale-break': 'scale-break', 'not-to-scale': 'not-to-scale', 'base-unreadable': 'base-unreadable', 'no-points': 'no-points', 'zone-not-read': 'zone-not-read', 'no-thresholds': 'no-thresholds', 'unreadable': 'unreadable', 'no-base': 'no-base'}
METHOD = {'native': 'publisher', 'automatic': 'grid', 'manual': 'manual'}
POINTS = 'automatic_points_fit'      # the calage by the named points: its own method, `points`, beside `grid` and `manual`
RUNWAY = 'automatic_runway_thresholds'      # the calage of the plan under a VAC by the thresholds of a runway (SOG-0947): its own method, `runway`
NO_AUTO = 'no-auto'      # the fifth cause: a page with no calage of a kind for which no automatic calage is tried (aero_chart_local.NO_AUTO_KINDS); a VAC or VACH with no calage keeps NO cause
CAUSES = tuple(sorted(set(WHY_CAUSE.values()) | {NO_AUTO}))
STATUSES = ('pending', 'verified', 'refused', 'not-a-map', 'nogrid', 'uncalibrated')


FILE_STEM = re.compile(r'AD_2_[A-Z0-9]{4}_(IAC|SID|STAR)([_ A-Za-z0-9.-]*)')      # the published name of a chart of the eAIP folder, without `.pdf`
APPROACH_WORDS = ('ILS', 'LOC', 'RNP', 'RNAV', 'VOR', 'DME', 'NDB', 'TACAN', 'GNSS', 'LPV', 'LNAV', 'VNAV')      # the words of a name that a card may say: a CLOSED list (a file name is never served)
MAX_NAME_WORDS = 6


def file_words(e):
    """(runway, name) that the published FILE NAME of a chart says (SOG-0954), each or None: `runway` the first `RWYnn[LRC]`; `name`, for an approach chart only, the words of APPROACH_WORDS in the order of the
    name, a variant letter (W to Z) right after one, WITHOUT the runway (the card says it apart, the screen composes « kind + name · RWY runway »). The rest of the name (the marker of the final, the category, a procedure's name, anything else) is not served: nothing
    here is the file name, and only a title taken FROM the file reaches this."""
    m = FILE_STEM.fullmatch(e['title']) if e['titleFrom'] == 'file' and len(e['title']) <= 120 else None
    if m is None:
        return None, None
    tokens, words, runways, i = [x for x in re.split(r'[_ ]+', m.group(2)) if x], [], [], 0
    while i < len(tokens):
        w = tokens[i]
        glued = re.fullmatch(r'RWY((?:0[1-9]|[12][0-9]|3[0-6])[LRC]?)', w)      # « RWY05 », or « RWY_05 »: the number is the next token
        if glued or w == 'RWY' and i + 1 < len(tokens) and AC.RUNWAY.fullmatch(tokens[i + 1]):
            runways, i = [glued.group(1) if glued else tokens[i + 1]], i + (1 if glued else 2)
            while i < len(tokens) and AC.RUNWAY.fullmatch(tokens[i]):      # « RWY17L_17R »: the other end, or the other runway
                runways.append(tokens[i])
                i += 1
            continue
        if w in APPROACH_WORDS:
            words.append(w)
            if i + 1 < len(tokens) and tokens[i + 1] in ('W', 'X', 'Y', 'Z'):
                words.append(tokens[i + 1])
                i += 1
        i += 1
    name = ' '.join(words[:MAX_NAME_WORDS]) if m.group(1) == 'IAC' and words else None
    return (runways[0] if runways else None), name


def method_of(g):
    """The word of the card for the calage record `g`: `publisher` | `grid` | `points` | `runway` | `manual`."""
    return {POINTS: 'points', RUNWAY: 'runway'}.get(g.get('method')) or METHOD[g.get('origin', 'automatic')]


def cause_of(e, kind):
    """The closed cause of a page of the index that no calage draws, or None: ONE table, for the queue of Maintenance › Cartes and for the pages that the Map reads."""
    why = e.get('why')
    if why in WHY_CAUSE:
        return WHY_CAUSE[why]
    return NO_AUTO if not why and kind in L.NO_AUTO_KINDS else None


def geometry_of(data, seen=None):
    """(boxes, read) from ONE reading of the file of local sources (validated as a whole: one bad record, none of it is trusted). `boxes`: { (sha256, page): [x0, y0, x1, y1] }, the visible page (the CropBox cut to the
    MediaBox, in PDF user space, the frame 'bl') of every page whose geometry the readers kept. `read`: { hash: page count } of the PDFs that kept the geometry of AT LEAST one page: a page of those with no box has NO FRAME
    (`no-frame`); a PDF read by older readers, with no box at all, is simply not read yet (the page is read again when it is opened) and says nothing.
    `seen`, a set, receives (sha256, page) of the pages that the readers of TODAY (`L.current`: the print of the read is the one of the code, so a reader that knows how to set `sight`) read without failure: the reader's record of the
    page is there and has its size (SOG-1051, `sightRead` of the card). It says the page was passed by the reader, never that it has no grid."""
    boxes, read = {}, {}
    man = L.read_manifest(data)
    tp = L.tool_print() if seen is not None and any(r.get('auto') for r in man['read'].values()) else None      # the print of the readers is computed once, and only when a page could be said read
    for sha, r in man['read'].items():
        if tp is not None and L.current(man, r, tp):
            seen.update((sha, a['page']) for a in r.get('auto') or [] if isinstance(a.get('size'), list))
        for n, g in r['boxes'].items():
            boxes[(sha, int(n))] = [round(float(x), 4) for x in g['crop']]
            read[sha] = r['pages']      # the page count of the PDF, as the reader kept it (an integer 1..MAX_PAGE, validated with the record): the card says it (`pages`)
    return boxes, read


def boxes_of(data):
    """{ (sha256, page): [x0, y0, x1, y1] }: the boxes of `geometry_of`."""
    return geometry_of(data)[0]


# What the reader kept is remembered by THIS process in ONE memory, `charts_tracks._PRINTS` (the queue and the words of the tracks read the same files: a file is read once for both; see `CT.look`). The names
# below are the same objects under their former names, so that a case that looks into the memory still does.
_FOUND = CT._PRINTS
_FOUND_LOCK = CT._PRINTS_LOCK
MAX_FOUND = AC.MAX_ENTRIES      # a mark of size, not a cut: `CT.MAX_PRINTS` is the one that counts
TRACK_BUDGET_S = 0.5      # the time a queue build may spend reading files of tracks that the memory does not know yet: the rest is said (`tracksPending`) and read by the next build
_clock = time.monotonic      # the clock of the budget (a case puts its own: no sleep in a case)


def _pages_found(root, data, sha, chain, may_read):
    """(pages, read): the pages of this PDF on which the reader found tracks (a frozenset), or None when the file must be read and `may_read` is false (the memory is `CT.look`'s)."""
    pages, read = CT.look(root, data, sha, chain, may_read)
    return (None if pages is None else frozenset(pages)), read


def found_tracks(ctx, sha, page):
    """Whether the tracks of this PDF kept by the reader hold some on `page`; False when they do not, and also when the PDF is not read YET (`ctx['tracksPending']` then holds it: the queue says so, the
    page never counts it as « without tracks »). Within ONE build each PDF is asked once (`CT.ask`); across builds the launcher remembers the answer by the signature of the file. A context with no deadline
    (the card that answers a verdict) reads what it needs."""
    pages = CT.ask(ctx['data'], sha, ctx, lambda: _clock())
    return pages is not None and page in pages


def print_found(ctx, sha, page):
    """The print of the tracks of this page, 16 hex, or None (no tracks, or the PDF is not read yet)."""
    return (CT.ask(ctx['data'], sha, ctx, lambda: _clock()) or {}).get(page)


def _forget_unasked(ctx):
    """After a COMPLETE build: the answers of this root that the build did not ask for (a PDF that left the index) are forgotten (`CT.forget_unasked`)."""
    CT.forget_unasked(ctx)


def card(e, v=None, extra=None, ctx=None, boxes=None, read=None, sight_read=None):
    """The card of ONE index entry (already validated by aero_charts.check_entry), `v` the verdict that applies to it (tools/charts_verdict.py `applies`) or None: only the closed fields, never a path or a file name."""
    if ctx is not None:      # the verdicts read once (tools/charts_delivery.py `context`): the owner's own, the delivered ones, the export
        v, extra = D.fields(e, ctx)
    g = e['georef']
    out = {'sha256': e['sha256'], 'page': e['page'], 'icao': e['aerodrome'], 'kind': e['genres'][0], 'print': D.card_print(e, v)}
    if ctx is not None and (e['sha256'], e['page']) in ctx['tracks']:
        out['tracks'] = ctx['tracks'][(e['sha256'], e['page'])]      # the verdict of the tracks found on the page (SOG-0960): good | bad, apart from the calage
    elif ctx is not None and 'drawing' not in e and e['genres'][0] in CT.VAC_GENRES:
        others = (ctx.get('tracksElsewhere') or {}).get((e['aerodrome'], e['page']))
        if others and e['sha256'] not in others and found_tracks(ctx, e['sha256'], e['page']):
            out['tracksNotApplied'] = 'edition'      # tracks found on this VAC, none judged, and the suite delivers a word of the same aerodrome and page under ANOTHER file: another edition of the chart (the same closed word as the calage's)
    if ctx is not None and 'drawing' not in e and e['genres'][0] in CT.VAC_GENRES and print_found(ctx, e['sha256'], e['page']):
        out['tracksFound'] = True      # the reader of this workstation found tracks on this page (SOG-0960): only when true, never false (a page without tracks, a plan sheet, a file the reader refuses say nothing; no bound cuts the queue)
        out['tracksPrint'] = print_found(ctx, e['sha256'], e['page'])      # THE tracks the screen shows (16 hex): the verdict it gives is tied to them, the launcher refuses it if they changed since
    if 'tracksPrint' in out and (e['sha256'], e['page']) in ctx.get('tracksJudged', {}):      # only with tracks to judge: without them (gone, being read, not a VAC page) the word stays in its file and is not said (the page refuses a card that says it without a print)
        said = ctx['tracksJudged'][(e['sha256'], e['page'])]
        out['tracksWas'], out['tracksWhy'] = said['verdict'], said['why']      # a word of the tracks that does NOT apply (`changed`: other tracks now; `old`: a word from before the print): the page says it and offers both gestures
    runway, name = file_words(e)
    out['titleFrom'] = e['titleFrom']      # `page` (a title written on the page) or `file` (made of the published file name): the screen composes its line from it, without guessing
    if 'sight' in e and e['genres'][0] in CT.VAC_GENRES:
        out['sight'] = e['sight']      # `approach` or `landing`, the word the reader found on the VAC page (SOG-1030; SOG-1043: Maintenance names the chart as the Map does): absent when it found none, never guessed, never on another kind
    if sight_read and (e['sha256'], e['page']) in sight_read and e['genres'][0] in CT.VAC_GENRES:
        out['sightRead'] = True      # a reader of today (the one that sets `sight`) read this page without failure (SOG-1051): only when true, never false, VAC and VACH only; it says « read », not « no grid », and changes no status or cause
    if 'drawing' in e:
        out['drawing'] = e['drawing']      # the plan sheet of a VAC page (SOG-0947): absent = the page
    if e['titleFrom'] == 'page':
        out['name'] = e['title']
    elif name:
        out['name'] = name      # made of words of a closed list read in the published name, never the name itself
    if runway and 'runway' not in e:
        out['runway'] = runway
    for k in ('runway', 'bytes'):
        if k in e:
            out[k] = e[k]
    if 'scale' in e:
        out['printedScale'] = e['scale']      # the scale printed on the page (an integer, 1:n): only the starting size of a hand calage, never a calage
    if g is not None and 'corners' in g:
        out['status'] = 'pending'
        out['method'] = method_of(g)
        if 'control' in g:
            out['control'] = g['control']      # what controlled the calage of a plan: `runway` (a second runway) or `scale` (its graphic scale)
        if 'residual' in g:
            out['controlled'] = True
            if g['unit'] == 'pt':
                out['residualPt'] = g['residual']
        if 'confirmed' in e:
            out['points'] = e['confirmed']
        if 'gap' in e:
            out['gapPt'] = e['gap']      # the publisher's calage is laid and ours differs from it by this many POINTS of the page (over aero_charts_plan.GAP_PT): the page says it (SOG-1039)
        if 'apart' in e:
            out['apart'] = True      # the publisher's calage is laid and ours puts the chart elsewhere (the two frames share no area)
        if 'facts' in e:      # the measure of a calage by the named points, beside it (the owner reads « écart restant » from it)
            out['facts'] = e['facts']
            if 'dropped' in e['facts']:
                out['dropped'], out['droppedWhy'] = e['facts']['dropped'], e['facts']['droppedWhy']      # the symbols left out, where the screen reads them whatever the card
        out['georef'] = {k: g[k] for k in ('frame', 'box', 'corners', 'blank') if k in g}
        out['box'] = g['box']
    else:      # no calage, or a calage that has no frame (the geometry of its page is not known: it cannot be drawn, so there is nothing to judge)
        why = e.get('why')
        out['status'] = 'nogrid' if why == 'no-frame' else 'uncalibrated'
        out['georef'] = None
        cause = cause_of(e, out['kind'])
        if cause:
            out['cause'] = cause
        if 'dropped' in e:
            out['dropped'], out['droppedWhy'] = e['dropped'], e['droppedWhy']      # a page with no calage: the symbols left out and why (which points not to take for a hand calage)
        if 'tried' in e:
            out['tried'] = e['tried']      # the named points were tried beside the cause of the grid: { n recognised, need, close }
    if v is not None:
        out.pop('gapPt', None)      # a card that a person has judged is not questioned again because a calculation differs from it (the ergonomist, SOG-1039): the gap is said on a card nobody judged
        out.pop('apart', None)
        if v.get('at'):
            out['verdictAt'] = v['at']
        if v['verdict'] == 'manual':      # the owner's own calage: what the index said (a method, a residual, a cause) is no longer the card's
            for k in ('residualPt', 'controlled', 'points', 'cause', 'facts', 'dropped', 'droppedWhy', 'tried'):
                out.pop(k, None)
            g = v['georef']
            out.update({'status': 'verified', 'method': 'manual', 'georef': {k: g[k] for k in ('frame', 'box', 'corners')}, 'box': g['box']})
        elif v['verdict'] == 'not-a-map':
            for k in ('method', 'residualPt', 'controlled', 'points', 'cause', 'box', 'facts', 'dropped', 'droppedWhy', 'tried'):
                out.pop(k, None)
            out.update({'status': 'not-a-map', 'georef': None})
        else:
            out['status'] = 'verified' if v['verdict'] == 'good' else 'refused'
            if v.get('georef'):      # a delivered « good », or the owner's verdict on the delivered calage, carries the calage judged where this workstation's differs or has none: that one is the card's (the reading of this workstation no longer describes it)
                for k in ('residualPt', 'controlled', 'points', 'cause', 'facts', 'dropped', 'droppedWhy', 'tried'):
                    out.pop(k, None)
                g = v['georef']
                out.update({'method': method_of(g), 'georef': {k: g[k] for k in ('frame', 'box', 'corners')}, 'box': g['box']})
    if out['georef'] is None:      # the frame of a page is the page's own, whatever the owner's verdict on it (20 Dec 2026): a page set aside (`not-a-map`) keeps it, to be shown with « Retirer ce verdict »
        if 'drawingBox' in e:
            out['box'] = e['drawingBox']      # the plan not calibrated: ITS frame, so that the owner can lay it by hand
        elif boxes and (e['sha256'], e['page']) in boxes:
            out['box'] = boxes[(e['sha256'], e['page'])]      # a page with no calage: its whole visible page, where the geometry is known, so that the owner can lay it by hand (frame 'bl', in points)
        elif read is not None and e['sha256'] in read and out['status'] in ('uncalibrated', 'nogrid') and 'cause' not in out:
            out['cause'] = 'no-frame'      # a page of a PDF whose geometry the launcher read, with no frame for it: its own closed cause, never an unknown reason (the screen offers « Passer » only)
    if isinstance(read, dict) and type(read.get(e['sha256'])) is int:
        out['pages'] = read[e['sha256']]      # the number of pages of the PDF (SOG-0932 / Cartes, 23 Dec 2026): only where the reader kept it, never a guess, never 0
    out.update(extra or {})
    return out


def queue(data, cancelled=None):
    """`{ ok: True, present: True, built, cards, stale, truncated }`, `{ ok: True, present: False }` (no file, or a file the reader refuses: `refused` = its closed code), `{ ok: False, reason: 'busy' }` or
    `{ ok: False, cancelled: True }`; never an exception, never a path."""
    try:
        doc, _st = AC._load(data, cancelled)
    except AC.Cancelled:
        return {'ok': False, 'cancelled': True}
    except (AC.Refused, OSError) as r:
        if getattr(r, 'code', None) == 'busy':
            return {'ok': False, 'reason': 'busy'}
        return {'ok': True, 'present': False, 'refused': getattr(r, 'code', 'unreadable')}
    if doc is None:
        return {'ok': True, 'present': False}
    seen = set()
    boxes, read = geometry_of(data, seen)
    # the files of tracks that the memory does not know are read within this time (by the words of the tracks as by the cards); the rest is said (`tracksPending`). While the memory of this root is EMPTY (the first
    # build after the launcher starts) the budget is nil: ONE file is read (the progress is guaranteed) and the list comes at once, as it did before the field; the next builds have their budget.
    root = os.path.realpath(data)      # once, out of the lock
    with _FOUND_LOCK:
        cold = not any(k[0] == root for k in _FOUND)
    ctx = D.context(data, deadline=_clock() + (0 if cold else TRACK_BUDGET_S), clock=lambda: _clock())      # the owner's verdicts and the delivered ones (untrusted files: revalidated, an invalid entry is counted, never served)
    ctx['tracksElsewhere'] = CT.elsewhere(CT.read_delivered()['entries'])      # the words of the tracks that the suite delivers, by aerodrome and page (the cause `edition`)
    cards, size, stale, cut = [], 0, 0, 0
    for e in doc['pages']:
        if e['state'] != 'current':
            stale += 1
            continue
        c = card(e, ctx=ctx, boxes=boxes, read=read, sight_read=seen)
        n = len(json.dumps(c, ensure_ascii=False, separators=(',', ':')).encode('utf-8')) + 1
        if cut or size + n > MAX_ANSWER:
            cut += 1
            continue
        size += n
        cards.append(c)
    _forget_unasked(ctx)
    pending = {'tracksPending': len(ctx['tracksPending'])} if ctx.get('tracksPending') else {}      # present only when there is some: the PDFs of VAC whose tracks are not read yet (the page asks again)
    return {'ok': True, 'present': True, 'built': doc['built'], 'cards': cards, 'stale': stale, 'truncated': cut, 'verdictsDropped': ctx['localDropped'], **pending,
            'delivered': {'entries': len(ctx['delivered']), 'dropped': ctx['deliveredDropped'], 'far': len(ctx['far']), 'refused': ctx['deliveredRefused']}}
