"""The routes and the points of the public eAIP of France (HTML pages of the SIA), read from the five pages that the launcher keeps in data/local/sia-pages/<cycle>/ (the profile
`sia_eaip_html`, contract v1-package, reader `annex_package`): the READING half of the take of tools/aero_fetch.py `sia_pages`, which asks the network and is the only one that does.

`take(data, today=None)` → `(files, errors)` as the fetchers of tools/aero_fetch.py give them (a file: { name, bytes, features, edition, unchanged }; an error: a sentence). It is called by
the launcher AFTER `sia_pages` has put its five files (and only when the box « personnel » names the profile: tools/aero_fetch.py enr51_pages), it opens NO network and reads NOTHING
else than those five files of the folder of the cycle:
  · the pages are read by a bounded child (tools/aero_eaip_html_child.py through pdf_guard._run_child: `python -I`, empty folder, cleaned environment, memory and time bounded), never here;
    its answer is an untrusted input: a closed shape, bounded sizes, dates checked, and no raw HTML anywhere in it (the reader keeps facts and a hash of each page, never the page);
  · the result is written by the ONE writer of the profiled sources (tools/base_upload.py `_write_pdf_enr`: closed schema of the file name, atomic, two sets kept, the last refusal noted);
  · the same five pages (the SHA-256 of each, kept in a small marker of the folder of the cycle) are read ONCE: a second call does nothing; the marker goes with the folder when a
    new cycle replaces it, so a new cycle is always read.
Standard library only."""
import datetime
import hashlib
import json
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import aero_cycles  # noqa: E402
import base_upload  # noqa: E402
import pdf_guard  # noqa: E402  (the bounded child: _run_child)

SOURCE = 'sia_eaip_html'
CHILD = os.path.join(TOOLS, 'aero_eaip_html_child.py')
CHILD_TIMEOUT = 180
CHILD_MEMORY = 1024 * 1024 ** 2
CHILD_OUT = 64 * 1024 * 1024      # the file of a country (France: some thousands of points and routes); beyond, the reading is refused
MAX_PAGE = 8 * 1024 * 1024
MARK = '.read.json'
KEYS = {'geojson', 'points', 'segments', 'info', 'effective', 'deposited', 'size'}
LABEL = 'SIA : routes et points de l’eAIP de France'
WRITE_FAILED = f'{LABEL} : le fichier n’a pas pu être écrit'      # the one sentence of a write that failed: the launcher gives it the code `disk` (tools/aero_fetch.py `enr51_pages`), the others `read`


def _pages(folder, profile):
    """[(name, path)] of the five pages of the profile in the folder of the cycle, or None when one is missing, is a link, is empty or is above the bound."""
    out = []
    for value in profile['members'].values():
        for name in ([value] if isinstance(value, str) else value):
            last = name.rsplit('/', 1)[-1]
            path = os.path.join(folder, last)
            try:
                if os.path.islink(path) or not os.path.isfile(path) or not 0 < os.path.getsize(path) <= MAX_PAGE:
                    return None
            except OSError:
                return None
            out.append((last, path))
    return out


def _signature(pages):
    """The SHA-256 of the five pages together (name and bytes of each, in the order of the profile)."""
    h = hashlib.sha256()
    for last, path in pages:
        h.update(last.encode('utf-8') + b'\0')
        with open(path, 'rb') as f:
            h.update(hashlib.sha256(f.read(MAX_PAGE + 1)).digest())
    return h.hexdigest()


def _date(value):
    """A date written AAAA-MM-JJ, or None."""
    try:
        return datetime.date.fromisoformat(value) if isinstance(value, str) and len(value) == 10 else None
    except ValueError:
        return None


def _shape(got):
    """True when the answer of the child has exactly the shape that the writer takes."""
    if not isinstance(got, dict) or set(got) != KEYS or not isinstance(got['geojson'], dict) or not isinstance(got['info'], dict):
        return False
    return (all(type(got[k]) is int and 0 <= got[k] <= 1_000_000 for k in ('points', 'segments', 'size'))
            and _date(got['effective']) is not None and _date(got['deposited']) is not None)


def _counts(read, unjoined):
    """`{ 'read': n, 'unjoined': m }` when both are integers in the bound, else nothing: the two numbers the screen composes its sentence from (`read` = the legs the pages print, `unjoined` = those that were not written because an end has no printed position)."""
    ok = all(type(x) is int and 0 <= x <= 1_000_000 for x in (read, unjoined))
    return {'read': read, 'unjoined': unjoined} if ok else {}


def take(data, today=None):
    """Reads the five pages of the cycle and writes the file of the zone `fr` of the profile; (files, errors), never an exception. A file read carries `read` and `unjoined` (integers, see `_counts`), also when the pages are not read again."""
    from aip import sets, sources
    profile = sources.load().get(SOURCE)
    if profile is None:
        return [], []
    day = datetime.date.fromisoformat(today) if isinstance(today, str) else today.date() if isinstance(today, datetime.datetime) else today or datetime.datetime.now(datetime.timezone.utc).date()      # the day in UTC, as `sia_pages` takes it (a cycle begins at 00 h UTC): the folder of the cycle and the day of the deposit are the same
    cycle = aero_cycles.airac_start(day)
    base = os.path.realpath(data)
    folder = os.path.join(base, 'local', 'sia-pages', cycle)
    try:
        if os.path.islink(folder) or not os.path.isdir(folder) or os.path.commonpath([os.path.realpath(folder), base]) != base:
            return [], []
    except (OSError, ValueError):
        return [], []
    pages = _pages(folder, profile)
    if pages is None:
        return [], []      # nothing to read (the launcher put none, or not the five): not an error of this reading
    try:
        signature = _signature(pages)
    except OSError:
        return [], [f'{LABEL} : une page n’a pas pu être relue']
    mark = os.path.join(folder, MARK)
    rule = sets.Rule(profile)
    try:
        with open(mark, encoding='utf-8') as f:
            held = json.load(f)
    except (OSError, ValueError):
        held = None
    if isinstance(held, dict) and held.get('signature') == signature and isinstance(held.get('name'), str):
        out = os.path.join(base, 'sia', 'zones', profile['zone'], held['name'])
        if rule.dates_of(held['name']) is not None and os.path.isfile(out) and not os.path.islink(out):
            return [{'name': held['name'], 'bytes': os.path.getsize(out), 'unchanged': True, **_counts(held.get('read'), held.get('unjoined'))}], []
    try:
        got = pdf_guard._run_child(lambda out: [out, folder, day.isoformat()], CHILD_TIMEOUT, CHILD_MEMORY, child=CHILD, max_out=CHILD_OUT)
    except pdf_guard.PdfError as e:
        return [], [f'{LABEL} : lecture abandonnée ({e.args[0] if e.args else "failed"}) ; rien n’est remplacé']
    if isinstance(got, dict) and set(got) == {'refusal'} and isinstance(got['refusal'], dict):
        reason = got['refusal'].get('reason')
        return [], [f'{LABEL} : pages refusées à la lecture ({reason if isinstance(reason, str) and len(reason) <= 40 else "unrecognised"}) ; rien n’est remplacé']
    if not _shape(got):
        return [], [f'{LABEL} : la lecture a rendu une forme inattendue ; rien n’est remplacé']
    eff, dep = _date(got['effective']), _date(got['deposited'])
    name = rule.file_name(**{rule.start: eff, **({'deposit': dep} if 'deposit' in rule.names else {})})
    packet = {'source': SOURCE, 'zone': profile['zone'], 'name': name, SOURCE: {'geojson': got['geojson'], 'points': got['points'], 'segments': got['segments'], 'info': got['info'], 'effective': eff, 'deposited': dep, 'today': day}}
    try:
        base_upload._write_pdf_enr(base, packet, got['size'], signature, SOURCE)
    except base_upload.Refused as r:
        return [], [f'{LABEL} : {r.message or r.reason} ({r.code or r.reason})']
    except (OSError, AttributeError, TypeError, ValueError):      # an answer of a shape that the writer does not know (a `directionAudit` that is not an object…): one sentence, the other files of the same take are kept
        return [], [WRITE_FAILED]
    out = os.path.join(base, 'sia', 'zones', profile['zone'], name)
    skipped = got['geojson'].get('skipped')
    unjoined = skipped.get('unjoined') if isinstance(skipped, dict) else None
    counts = _counts(got['segments'] + unjoined, unjoined) if type(unjoined) is int else {}      # the reader counts the legs it dropped (`unjoined`): the legs printed are those kept plus those
    part = os.path.join(folder, f'.read-{os.getpid()}.part')      # a temporary file then a replace: never through a link put there
    try:
        if os.path.islink(mark) or os.path.lexists(part):
            os.remove(mark if os.path.islink(mark) else part)
        with open(part, 'x', encoding='utf-8') as f:
            json.dump({'signature': signature, 'name': name, **counts}, f)
        os.replace(part, mark)
    except OSError:
        try:
            os.remove(part)
        except OSError:
            pass      # without the marker the next call reads again: slower, never wrong
    return [{'name': name, 'bytes': os.path.getsize(out) if os.path.isfile(out) else 0, 'features': got['points'] + got['segments'], 'edition': got['effective'], 'unchanged': False, **counts}], []
