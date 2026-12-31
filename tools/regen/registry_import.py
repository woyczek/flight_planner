"""The launcher's « registry » set: the French aircraft registry taken from Downloads (SOG-0315 item 4; the ergonomist, 31 Dec 2026: every source has the same four ways, and the file the pilot downloaded was never taken).

One verb, `registry/import` {} — « Prendre le fichier téléchargé » of the register fold of Données, the way a file CHOSEN there is taken (tools/base_upload.py, the `derive` branch):
  · the file is the most recent of Downloads named export.csv (or « export (1).csv », « export (2).csv »… as a browser renames a second download) AND recognised by its header
    (registry_fr.sniff: IMMATRICULATION, CONSTRUCTEUR, MODELE in the first line); the name pattern comes from here, never a path from the page; no link, no folder;
  · what is kept is what a chosen file keeps, by the same code: registry_fr.derive (five columns, never an owner, the file of Downloads is read in place, never copied, never deleted, never changed),
    then the same publication to the data repository and the same table of models (base_upload._publish_registry / _registry_models: written to data/, pushed only by « Synchroniser »);
  · no plan and no « file shown » step: the choice is fixed by the name and the header, and the answer says the number of registrations read and the date of the data.
Result { ok, source: 'registry_fr', file: { name, size } | null, rows, skipped, date, older, published, reason? }; `older`: the date of the register that was IN PLACE when the file taken has older data (the ergonomist, 31 Dec 2026: a gesture of the pilot is never refused, but never silent: the page says it), else null; reason: 'no-file' (no export.csv in Downloads), 'unrecognised' (export*.csv files, none with the header
of the register), 'too-large' (size over registry_fr.MAX_BYTES), 'unreadable'. No path, no text of the file in any answer. Standard library only."""
import os
import re
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import registry_fr  # noqa: E402

NAME = re.compile(r'^export(?: \(\d{1,3}\))?\.csv\Z', re.I | re.A)
HEAD = 4096
DAY = re.compile(r'^\d{4}-\d{2}-\d{2}\Z', re.A)


def check(a):
    """Argument check (→ 400 if None): no argument at all."""
    return {} if isinstance(a, dict) and not a else None


def _candidates(dirs):
    """The files of Downloads that carry the name of the export (no link, no folder), most recent first (the date to the second, then the name: the same file whatever the order of the listing)."""
    found = []
    for d in dirs:
        try:
            with os.scandir(d) as it:
                for e in it:
                    if NAME.match(e.name) and e.is_file(follow_symlinks=False) and not e.is_symlink():
                        found.append((int(e.stat(follow_symlinks=False).st_mtime), e.name.lower(), e.path))
        except OSError:
            continue
    return [p for _, _, p in sorted(found, reverse=True)]


def _head(path):
    try:
        with open(path, 'rb') as f:
            return f.read(HEAD)
    except OSError:
        return b''


def _held_date(base, out):
    """The date of the data of the register IN PLACE: the most recent of the one kept on this workstation and the one published in the data repository by another workstation (the verb that reads
    the register prefers the first, so an older file would hide the second); each read by the bounded reader of the register, an unreadable one counts for nothing; None without any."""
    dates = []
    for doc in (registry_fr.load(out), registry_fr.load_published(base)):
        d = doc.get('date') if isinstance(doc, dict) else None
        if isinstance(d, str) and DAY.match(d):
            dates.append(d)
    return max(dates) if dates else None


def run(job, args, ctx):
    import base_upload      # the writer of a chosen file: its derivation's tail (publication, models) is the same code
    base = os.path.realpath(str(ctx['data']))
    empty = {'ok': False, 'source': 'registry_fr', 'file': None}
    cands = _candidates(list((ctx.get('downloads') or (lambda: []))()))
    if not cands:
        return {**empty, 'reason': 'no-file', 'expected': ['export.csv']}
    path = next((p for p in cands if registry_fr.sniff(_head(p))), '')
    if not path:
        return {**empty, 'reason': 'unrecognised'}
    try:
        shown = {'name': os.path.basename(path), 'size': os.path.getsize(path)}
    except OSError:
        return {**empty, 'reason': 'unreadable'}
    job.step(shown['name'], 0, 1, 'fichier')
    out = os.path.join(base, 'local', 'registry')
    was = _held_date(base, out)
    try:
        res = registry_fr.derive(path, out)
    except registry_fr.RegistryError as e:
        return {**empty, 'file': shown, 'reason': 'too-large' if e.code == 'size' else 'unreadable' if e.code == 'read' else 'unrecognised'}
    pub = base_upload._publish_registry(base)
    pub.setdefault('models', base_upload._registry_models(base, False))
    return {'ok': True, 'source': 'registry_fr', 'file': shown, 'rows': res['rows'], 'skipped': res['skipped'], 'date': res['date'], 'older': was if was and DAY.match(res['date']) and res['date'] < was else None, 'published': bool(pub.get('published'))}


VERBS = {('registry', 'import'): (run, check)}
