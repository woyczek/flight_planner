"""The queue of the charts to check (SOG-0903 lot 2, lot A of the calibration service; `base/charts { action: 'queue' }`, READ ONLY).

One answer for the page « Planches » (Maintenance › Cartes): every CURRENT page of `data/local/charts/pages.json` (tools/aero_charts.py: the one reader, strict, bounded, revalidated on every read),
reduced to the fields the page needs and to nothing else — never a path, never the name of the PDF a page was read from, never a URL.

  · a card: `sha256`, `page`, `icao`, `kind` (the first genre of the page), `status`, and, when the index says them: `name` (a TITLE written on the page, never a file name: a title taken from the file name is
    left out), `runway`, `bytes`, `method` (`publisher` | `grid` | `manual`), `residualPt`, `controlled`, `points` (the published points that confirm an automatic calage), `cause`, `georef`
    (`{ frame: 'bl', box, corners, blank? }`), `box` (the box of the page where the index knows it);
  · `status`: `pending` (a calage the owner has not judged: every calage today — no verdict exists yet, lot B1), `nogrid` (no frame found: a page without grid), `uncalibrated` (no calage, with its
    `cause` when the index says it);
  · `cause`, the closed list of the page: `few-graduations`, `skewed-graduations` (the index says `not-aligned`), `no-frame`, `contradicted` (the published points refuse the calage);
  · a page `stale` (kept from an older build, its chart reissued) is COUNTED (`stale`) and not served: the « reissued » chip waits for the link to the new page;
  · the answer is bounded (MAX_ANSWER bytes once serialised, the rest counted in `truncated`).
Nothing is written, nothing is read but the index file, no network, no PDF is opened. Standard library only; the file is untrusted data (aero_charts.parse revalidates every field)."""
import json
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import aero_charts as AC

MAX_ANSWER = 2 * 1024 * 1024      # the serialised answer; the cards that do not fit are counted in `truncated`
WHY_CAUSE = {'few-graduations': 'few-graduations', 'not-aligned': 'skewed-graduations', 'no-frame': 'no-frame', 'contradicted': 'contradicted'}
METHOD = {'native': 'publisher', 'automatic': 'grid', 'manual': 'manual'}
CAUSES = tuple(sorted(set(WHY_CAUSE.values())))
STATUSES = ('pending', 'nogrid', 'uncalibrated')


def card(e):
    """The card of ONE index entry (already validated by aero_charts.check_entry): only the closed fields, never a path or a file name."""
    g = e['georef']
    out = {'sha256': e['sha256'], 'page': e['page'], 'icao': e['aerodrome'], 'kind': e['genres'][0]}
    if e['titleFrom'] == 'page':
        out['name'] = e['title']
    for k in ('runway', 'bytes'):
        if k in e:
            out[k] = e[k]
    if g is not None:
        out['status'] = 'pending'
        out['method'] = METHOD[g['origin']]
        if 'residual' in g:
            out['controlled'] = True
            if g['unit'] == 'pt':
                out['residualPt'] = g['residual']
        if 'confirmed' in e:
            out['points'] = e['confirmed']
        if 'corners' in g:
            out['georef'] = {k: g[k] for k in ('frame', 'box', 'corners', 'blank') if k in g}
            out['box'] = g['box']
        else:
            out['georef'] = None
    else:
        why = e.get('why')
        out['status'] = 'nogrid' if why == 'no-frame' else 'uncalibrated'
        out['georef'] = None
        if why in WHY_CAUSE:
            out['cause'] = WHY_CAUSE[why]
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
    cards, size, stale, cut = [], 0, 0, 0
    for e in doc['pages']:
        if e['state'] != 'current':
            stale += 1
            continue
        c = card(e)
        n = len(json.dumps(c, ensure_ascii=False, separators=(',', ':')).encode('utf-8')) + 1
        if cut or size + n > MAX_ANSWER:
            cut += 1
            continue
        size += n
        cards.append(c)
    return {'ok': True, 'present': True, 'built': doc['built'], 'cards': cards, 'stale': stale, 'truncated': cut}
