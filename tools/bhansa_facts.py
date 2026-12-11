"""The file of the traffic-circuit facts of an AD 4 sheet of Bosnia and Herzegovina: its form, its name, its writer and its reader (SOG-0917, lot 2).

`tools/bhansa_ad.py` reads the pages and says the facts; this module keeps them. The file lives in the zone folder `data/sia/zones/ba/` and travels like every file of
the zones: built on the workstation of the user (the deposit of the PDF), then published by HIS gesture of synchronisation; no session commits it.

The three guards of the ergonomist (11 Dec 2026):
  * the NAME holds neither the name of the PDF nor a path of the workstation: `bhansa_ad4_<ICAO>_<date of the amendment>_<day of the deposit>.json`, nothing else;
  * the file holds only the facts, the bounded quotation, the page and the amendment: no PDF, no image of a page, no text beyond the quotes;
  * it enters data/ by the deposit (the page gives the PDF to the launcher), never by a commit.

A file of the data repository is NOT to be trusted (any pilot can push there): `read` revalidates every field with the strict reader of `tools/safe_json.py`, the closed
lists of `bhansa_ad`, the bounds, the agreement of the name with the content; a file that fails any of them is ignored (never repaired, never partly used). Standard library
only; nothing here reads a PDF, opens a network or starts a process."""
import datetime
import os
import re
import secrets

import bhansa_ad as ad
import safe_json

FOLDER = ('sia', 'zones', 'ba')
SCHEMA = 'bhansa-ad4-circuit'
VERSION = 1
FILE = re.compile(r'bhansa_ad4_(LQ[A-Z]{2})_(\d{8})_(\d{8})\.json\Z', re.A)
MAX_FILE_BYTES = 64 * 1024
MAX_LISTED = 400          # names looked at in the folder
KEYS = {'schema', 'version', 'icao', 'source', 'sheet_amdt', 'sheet_date', 'amdt', 'date', 'deposited', 'state', 'facts', 'others', 'quotes'}
FACT_KEYS = {'side', 'no_turn_below', 'height'}
VALUE_KEYS = {'value', 'unit', 'ref'}
QUOTE_KEYS = {'text', 'page', 'amdt'}
_AMDT = re.compile(r'\d{3}/20\d\d\Z|NEW\Z', re.A)


def _day(s):
    """'2026-12-11' → the date, or None (a string of exactly that form and a real day)."""
    if not isinstance(s, str) or not re.fullmatch(r'20\d\d-\d\d-\d\d', s, re.A):
        return None
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        return None


def file_name(icao, sheet_date, deposited):
    """`bhansa_ad4_LQGO_20230713_20261211.json` from an ICAO code and two ISO days; None when one of them is not valid (so that nothing else can reach a name)."""
    d1, d2 = _day(sheet_date), _day(deposited)
    if not (isinstance(icao, str) and re.fullmatch(r'LQ[A-Z]{2}', icao, re.A) and d1 and d2):
        return None
    return f'bhansa_ad4_{icao}_{d1:%Y%m%d}_{d2:%Y%m%d}.json'


def document(icao, circuit, sheet, deposited):
    """The content of the file from `bhansa_ad.circuit(texts)` and `bhansa_ad.identify(texts)['latest']` and the day of the deposit; then validated like a file read back (a result
    that does not pass is a programming error: ValueError)."""
    doc = {'schema': SCHEMA, 'version': VERSION, 'icao': icao, 'source': circuit['source'], 'sheet_amdt': sheet['amdt'], 'sheet_date': sheet['date'], 'amdt': circuit['amdt'],
           'date': circuit['date'], 'deposited': deposited, 'state': circuit['state'], 'facts': circuit['facts'], 'others': circuit['others'], 'quotes': circuit['quotes']}
    clean = validate(doc)
    if clean is None:
        raise ValueError('the circuit facts do not pass their own validation')
    return clean


def validate(doc):
    """The document, rebuilt field by field from what is allowed, or None. Nothing outside the closed lists and the bounds passes; no extra key; the quotes carry no invisible character."""
    if not isinstance(doc, dict) or set(doc) != KEYS or doc['schema'] != SCHEMA or doc['version'] != VERSION or type(doc['version']) is not int:
        return None
    icao, sheet_date, deposited = doc['icao'], doc['sheet_date'], doc['deposited']
    if not (isinstance(icao, str) and re.fullmatch(r'LQ[A-Z]{2}', icao, re.A)) or doc['source'] != ad.SOURCE:
        return None
    if not (_day(sheet_date) and _day(deposited) and isinstance(doc['sheet_amdt'], str) and _AMDT.match(doc['sheet_amdt'])):
        return None
    if doc['state'] not in ad.STATES or type(doc['others']) is not bool or not isinstance(doc['facts'], dict) or not isinstance(doc['quotes'], list):
        return None
    amdt, date = doc['amdt'], doc['date']
    if (amdt is None) != (date is None) or (amdt is not None and not (isinstance(amdt, str) and _AMDT.match(amdt) and _day(date))):
        return None
    facts = {}
    for k, v in doc['facts'].items():
        if k not in FACT_KEYS:
            return None
        if k == 'side':
            if v not in ad.SIDES:
                return None
            facts[k] = v
        else:
            if not (isinstance(v, dict) and set(v) == VALUE_KEYS and type(v['value']) is int and 1 <= v['value'] <= 99999 and v['unit'] in ad.UNITS and v['ref'] in ad.REFS):
                return None
            facts[k] = {'value': v['value'], 'unit': v['unit'], 'ref': v['ref']}
    if len(doc['quotes']) > ad.MAX_QUOTES:
        return None
    quotes = []
    for q in doc['quotes']:
        if not (isinstance(q, dict) and set(q) == QUOTE_KEYS and isinstance(q['text'], str) and 1 <= len(q['text']) <= ad.MAX_QUOTE + 2 and ad._CTRL.search(q['text']) is None):
            return None
        if not (type(q['page']) is int and 1 <= q['page'] <= ad.MAX_PAGES and isinstance(q['amdt'], str) and _AMDT.match(q['amdt'])):
            return None
        quotes.append({'text': q['text'], 'page': q['page'], 'amdt': q['amdt']})
    if (doc['state'] == 'facts') != bool(facts) or (doc['state'] == 'none') != (not quotes) or (doc['state'] == 'none' and (doc['others'] or amdt is not None)):
        return None      # the state says what the file holds, nothing else
    return {'schema': SCHEMA, 'version': VERSION, 'icao': icao, 'source': ad.SOURCE, 'sheet_amdt': doc['sheet_amdt'], 'sheet_date': sheet_date, 'amdt': amdt, 'date': date,
            'deposited': deposited, 'state': doc['state'], 'facts': facts, 'others': doc['others'], 'quotes': quotes}


MAX_AHEAD_DAYS = 56      # an amendment may be published up to two cycles ahead of the day it takes effect (as for the other readers); a file dated later than that is not read
KEEP = 1


def _today(today=None):
    return today if isinstance(today, datetime.date) else datetime.date.today()


def _folder(data, create=False):
    """The folder of the zone, checked LEVEL BY LEVEL before anything is created: `data`, `sia`, `zones`, `ba` are real folders inside data/ (never a link, never another drive). OSError otherwise."""
    try:
        base = os.path.realpath(str(data))
        path = base
        for part in FOLDER:
            path = os.path.join(path, part)
            if os.path.islink(path) or (os.path.lexists(path) and os.path.commonpath([os.path.realpath(path), base]) != base):
                raise OSError('a link or a junction in the way of the folder')      # islink does not see a Windows junction: the realpath of EACH level is checked before the next mkdir
            if not os.path.isdir(path):
                if not create:
                    raise OSError('no folder')
                os.mkdir(path)
        if os.path.commonpath([os.path.realpath(path), base]) != base:
            raise OSError('folder outside data/')
        return path
    except ValueError:
        raise OSError('folder outside data/') from None


def _in_time(doc, today):
    """A file dated in the future (the day of the deposit, or an amendment more than MAX_AHEAD_DAYS ahead) is not read: the latest no longer wins for sure."""
    return _day(doc['deposited']) <= today + datetime.timedelta(days=1) and _day(doc['sheet_date']) <= today + datetime.timedelta(days=MAX_AHEAD_DAYS)


def _valid(folder, today, icao=None):
    """[((sheet_date, deposited), name, document)] of the files of the folder that PASS: a name of the form, a JSON that the strict reader accepts, a document that validates, a name that says what
    the file holds, dates not in the future. The names are filtered by their FORM first, then bounded: files that do not look like ours never hide one that does."""
    names = [n for n in sorted(os.listdir(folder)) if FILE.fullmatch(n)][:MAX_LISTED]
    out = []
    for n in names:
        m = FILE.fullmatch(n)
        if icao is not None and m.group(1) != icao:
            continue
        p = os.path.join(folder, n)
        if os.path.islink(p) or not os.path.isfile(p):
            continue
        value, why = safe_json.read(p, MAX_FILE_BYTES)
        doc = validate(value) if not why else None
        if doc is None or doc['icao'] != m.group(1) or file_name(doc['icao'], doc['sheet_date'], doc['deposited']) != n or not _in_time(doc, today):
            continue      # never counted, never repaired, never removed by us
        out.append(((doc['sheet_date'], doc['deposited']), n, doc))
    return out


def write(data, icao, circuit, sheet, deposited, today=None):
    """Write the file of an aerodrome (atomic: a part file, then a replace), then keep only the latest VALID set of this aerodrome (the latest amendment, then the latest deposit); a file that does
    not pass the reading is never counted and never removed. { name, state: 'new' | 'older' } : `older` only when a VALID file of a later amendment (or the same one, deposited later) is there.
    ValueError when the document or its dates are not acceptable (nothing written); OSError on a disk failure or a folder in the way."""
    today = _today(today)
    doc = document(icao, circuit, sheet, deposited)
    name = file_name(icao, sheet['date'], deposited)
    if name is None or not _in_time(doc, today):
        raise ValueError('no name for this file, or a date in the future')
    folder = _folder(data, create=True)
    body = safe_dump(doc)
    part = os.path.join(folder, f'.recv-{secrets.token_hex(6)}.part')
    try:
        with open(part, 'wb') as out:
            out.write(body)
        os.replace(part, os.path.join(folder, name))
    finally:
        try:
            os.remove(part)
        except OSError:
            pass
    mine = sorted(_valid(folder, today, icao), key=lambda x: x[0], reverse=True)
    keep = {n for _, n, _ in mine[:KEEP]}
    for _, n, _ in mine[KEEP:]:
        try:
            os.remove(os.path.join(folder, n))
        except OSError:
            pass
    return {'name': name, 'state': 'new' if name in keep else 'older'}


def safe_dump(doc):
    import json
    return json.dumps(doc, ensure_ascii=False, allow_nan=False, sort_keys=True).encode('utf-8')


def read(data, icao, today=None):
    """What the folder says about one aerodrome: { state: 'ok', circuit: <document> } (the latest VALID file), or { state: 'none' } (no valid file for this aerodrome: the page shows nothing,
    which is never an absence of circuit). Never raises, never writes. A valid file is valid in its FORM: it does not prove where it comes from (any pilot can push to the data repository): the
    screen presents these facts as read by the page of the deposit, never as a guarantee."""
    if not (isinstance(icao, str) and re.fullmatch(r'LQ[A-Z]{2}', icao, re.A)):
        return {'state': 'none'}
    try:
        found = _valid(_folder(data), _today(today), icao)
    except (OSError, ValueError):
        return {'state': 'none'}
    best = max(found, key=lambda x: x[0], default=None)
    return {'state': 'ok', 'circuit': best[2]} if best else {'state': 'none'}
