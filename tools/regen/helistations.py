"""The launcher's « helistations » set: the heliports of the list of the SIA (SOG-0844) — loaded by regen_jobs.load_verbs().

One verb, `helistations/import` { dry?: true (the default), file?: { name, size, sha256 } }, on the model of basulm/import:
  · the document: the most recent file of the user's Downloads named `code_helistations_*.pdf` (the pattern comes from here, never a path from the page; no link, no folder; the name is bounded), COPIED, bounded, to
    `data/local/upload/helistations-sia.pdf` (THE name that the launcher gives to the one document of the SIA: the bounded child of tools/pdf_guard.py reads nothing else, never pypdf here); when Downloads holds none,
    the file already at that name (the first lot's way) is read. A missing file is `no-file` (`expected`: the pattern); the size is bounded before anything is copied or read; the fetch by the launcher itself is another lot,
    and another decision of the host;
  · the edition of the list is the date that the name of the document says (`tools/helistations.py`, LIST_NAME when the name says none); the rows are ALL the heliports of the list, each with its closed `hospital` fact (tools/helistations.py);
  · the plan (dry) shows the file and its counts without writing; the take refuses a file that is no longer the one the plan showed (name, size and sha256), writes data/helistations/fr.json and commits it in the data
    repository (ONE commit by the job, in the author's name; « Publier » pushes it, as every compiled file); the same bytes again: no commit.
Result { ok, dry, file: { name, size, sha256 } | null, edition, listed, kept, hospital, duplicates, rejected, written, commit, reason? }; reason: 'no-file', 'too-large' (size, cap), 'unreadable', 'not-the-list', 'too-many', 'not-shown', 'changed', 'failed'.
The position is NOT in the list and not in the file: the base of AeroDB holds it (`aerodb.hospitalHeliports()` links the two). Standard library only."""
import fnmatch
import hashlib
import json
import os
import re
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import helistations as H  # noqa: E402
import regen_jobs  # noqa: E402  (the base: commit_outputs, merge_pending, inside)
import safe_json  # noqa: E402  (SOG-0468: the one bounded reader of the JSON files of the data repository)

MAX_BYTES = 8 * 1024 * 1024
SHA = re.compile(r'[0-9a-f]{64}')
DATA_REL = 'helistations'
OUT_NAME = 'fr.json'


def _latest(dirs):
    """The most recent file of the folders that the launcher knows (Downloads) named `code_helistations_*.pdf` (case ignored; no link, no folder, a bounded name), or ''; on the same second, the name."""
    found = []
    for d in dirs:
        try:
            with os.scandir(d) as it:
                for e in it:      # the date is read here, inside the try: a file that a browser renames or removes under our feet is passed over, never a failure of the job
                    try:
                        if fnmatch.fnmatch(e.name.lower(), H.PATTERN) and H.NAME.match(e.name) and e.is_file(follow_symlinks=False) and not e.is_symlink():
                            found.append((int(e.stat(follow_symlinks=False).st_mtime), e.name.lower(), e.path))
                    except OSError:
                        continue
        except OSError:
            continue
    return max(found)[2] if found else ''


def _copy(src, dest):
    """The file of Downloads copied to the one name under data/local/upload/ (a temporary name freed then opened in exclusive mode, then put in place; a link at the destination is replaced, never followed); False when it cannot."""
    tmp = dest + '.tmp'
    try:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        if os.path.lexists(tmp):
            os.remove(tmp)
        with open(src, 'rb') as a, open(tmp, 'xb') as b:
            left = MAX_BYTES + 1
            while left > 0:
                block = a.read(min(1 << 20, left))
                if not block:
                    break
                b.write(block)
                left -= len(block)
        os.replace(tmp, dest)
        return True
    except OSError:
        try:
            os.remove(tmp)      # a copy that failed half way leaves nothing behind (up to the bound of bytes)
        except OSError:
            pass
        return False


def check(a):
    """Argument check (→ 400 if None): { dry?: boolean (true by default), file?: { name, size, sha256 } (the file of the plan) } and nothing else."""
    if not isinstance(a, dict) or not set(a) <= {'dry', 'file'}:
        return None
    dry, f = a.get('dry', True), a.get('file')
    if not isinstance(dry, bool):
        return None
    if f is not None and (not isinstance(f, dict) or set(f) != {'name', 'size', 'sha256'} or not (f['name'] == H.UPLOAD_NAME or (isinstance(f['name'], str) and fnmatch.fnmatch(f['name'].lower(), H.PATTERN) and H.NAME.match(f['name']))) or not isinstance(f['size'], int) or isinstance(f['size'], bool) or f['size'] < 0 or not isinstance(f['sha256'], str) or not SHA.fullmatch(f['sha256'])):
        return None
    return {'dry': dry, **({'file': {'name': f['name'], 'size': f['size'], 'sha256': f['sha256']}} if f is not None else {})}


def _digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def _put(out, body):
    """`body` put at `out` (a temporary name freed then opened in exclusive mode, then put in place: a left-over or a link at the temporary name is removed, never followed); False when it cannot."""
    tmp = out + '.tmp'
    try:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if os.path.lexists(tmp):
            os.remove(tmp)      # a left-over, or a link put at this name (data/helistations/ is in the shared repository): removed, never followed
        with open(tmp, 'xb') as f:      # exclusive: never opens what exists
            f.write(body)
        os.replace(tmp, out)
        return True
    except OSError:
        return False


def _held(out):
    """The file in place, read as untrusted bytes (bounded, a link never followed), checked with the strict shape: the document, or None (no file, a file that is not this one, a first set)."""
    if os.path.islink(out):
        return None
    doc, why = safe_json.read(out, 4 * 1024 * 1024, encoding='utf-8')      # SOG-0468: the ONE bounded reader of the files of the data repository; never raises, says the cause: a file that is missing, too big, damaged or not UTF-8 is « none », as before
    if why:
        return None
    try:
        return H.check(doc)
    except H.Refused:
        return None


def take_auto(data, ctx, path, name=None):
    """The AUTOMATIC chain (P4, the ergonomist, 23 Dec 2026): the document that the launcher took at `path` (under data/local/upload/, THE name `H.UPLOAD_NAME`) is read in the bounded child and, if the guard lets it, written at data/helistations/fr.json: the plan AND the take in one call (the file is the one that this call digests: no screen between), NO commit (the job that calls it commits once with the other files of its gesture, `files`).
    The guard, for this chain only (the hand gesture `run` stays as it is): the first set enters without a guard; a list of FEWER than the half of the codes in place is refused (`shorter`); an edition OLDER than the one in place is refused (`older`); the SAME edition replaces nothing and says nothing (`unchanged`); an edition that the name does not say lets the count decide alone; a refusal leaves the set in place.
    Answer { ok, state: 'accepted' | 'unchanged' | 'refused' | 'failed', reason?, files: [], file: { name, size, sha256 }, edition, edition_read, kept, hospital, old: { edition, kept } | None } : the numbers and the editions are for the journal and the line of the screen, never the pilot's."""
    empty = {'ok': False, 'state': 'failed', 'files': [], 'file': None, 'edition': None, 'edition_read': False, 'kept': 0, 'hospital': 0, 'old': None}
    if regen_jobs.merge_pending(ctx):
        return {**empty, 'reason': 'merge-pending'}
    real = os.path.realpath(path)
    if os.path.islink(path) or not regen_jobs.inside(real, os.path.realpath(os.path.join(data, 'local', 'upload'))) or os.path.basename(real) != H.UPLOAD_NAME or not os.path.isfile(real):
        return {**empty, 'reason': 'no-file'}
    name = os.path.basename(name) if isinstance(name, str) and name else H.LIST_NAME
    out = os.path.join(data, DATA_REL, OUT_NAME)
    if not regen_jobs.inside(os.path.dirname(out), os.path.realpath(data)):
        return {**empty, 'reason': 'unsafe-path'}
    old = _held(out)
    try:
        size = os.path.getsize(real)
        if size > MAX_BYTES:
            return {**empty, 'reason': 'too-large', 'file': {'name': name, 'size': size}}
        read = H.edition_of(name)
        sha = _digest(real)      # BEFORE the reading, and again after it: the file is the one that this call digests (Sécurisation, 23 Dec 2026), never one replaced between the two
        texts = H.read_pdf(data, real)
        if _digest(real) != sha:
            return {**empty, 'reason': 'changed', 'file': {'name': name, 'size': size}}
        doc, stats = H.compile_doc(texts, read or (old['edition'] if old else H.edition_of(H.LIST_NAME)))      # a name that says no edition keeps the one in place (the edition never goes back by a missing word)
        meta = {'name': name, 'size': size, 'sha256': sha}
    except H.Refused as e:
        return {**empty, 'reason': str(e)}
    except OSError:
        return {**empty, 'reason': 'unreadable'}
    res = {**empty, 'file': meta, 'edition': doc['edition'] if read else None, 'edition_read': bool(read), 'kept': stats['kept'], 'hospital': stats['hospital'],
           'old': {'edition': old['edition'], 'kept': len(old['helistations'])} if old else None}
    if old and read and old['edition'] == doc['edition']:
        return {**res, 'ok': True, 'state': 'unchanged'}
    if old and read and doc['edition'] < old['edition']:
        return {**res, 'state': 'refused', 'reason': 'older'}
    if old and stats['kept'] * 2 < len(old['helistations']):
        return {**res, 'state': 'refused', 'reason': 'shorter'}
    body = (json.dumps(H.check(doc), ensure_ascii=False, indent=1) + '\n').encode('utf-8')
    try:
        with open(out, 'rb') as f:
            same = not os.path.islink(out) and f.read(len(body) + 1) == body
    except OSError:
        same = False
    if same:
        return {**res, 'ok': True, 'state': 'unchanged'}
    if not _put(out, body):
        return {**res, 'reason': 'write'}
    return {**res, 'ok': True, 'state': 'accepted', 'files': [f'{DATA_REL}/{OUT_NAME}']}


def run(job, args, ctx):
    data, dry = ctx['data'], args['dry']
    empty = {'dry': dry, 'file': None, 'edition': None, 'listed': 0, 'kept': 0, 'hospital': 0, 'duplicates': 0, 'rejected': 0, 'written': False, 'commit': None}
    if not dry and regen_jobs.merge_pending(ctx):
        return {**empty, 'ok': False, 'reason': 'failed', 'message': 'a merge is pending in data/ (interrupted synchronisation): nothing written; "Synchronise" settles it'}
    path = os.path.join(data, 'local', 'upload', H.UPLOAD_NAME)
    given = _latest(list((ctx.get('downloads') or (lambda: []))()))      # the document of Downloads, by its own name
    name = os.path.basename(given) if given else H.UPLOAD_NAME
    if given:
        try:
            size = os.path.getsize(given)
        except OSError:
            return {**empty, 'ok': False, 'reason': 'no-file', 'expected': H.PATTERN}
        if size > MAX_BYTES:
            return {**empty, 'ok': False, 'reason': 'too-large', 'file': {'name': name, 'size': size}, 'size': size, 'cap': MAX_BYTES}
        if not _copy(given, path):
            return {**empty, 'ok': False, 'reason': 'failed', 'file': {'name': name, 'size': size}, 'message': 'the file could not be copied'}
    try:
        st = os.lstat(path)
    except OSError:
        return {**empty, 'ok': False, 'reason': 'no-file', 'expected': H.PATTERN}
    if os.path.islink(path) or not os.path.isfile(path):
        return {**empty, 'ok': False, 'reason': 'no-file', 'expected': H.PATTERN}
    shown = {'name': name, 'size': st.st_size}
    if st.st_size > MAX_BYTES:
        return {**empty, 'ok': False, 'reason': 'too-large', 'file': shown, 'size': st.st_size, 'cap': MAX_BYTES}
    edition = H.edition_of(name) or H.edition_of(H.LIST_NAME)
    job.step(H.UPLOAD_NAME, 0, 1, 'fichier')
    try:
        texts = H.read_pdf(data, path)
        doc, stats = H.compile_doc(texts, edition)
        meta = {**shown, 'sha256': _digest(path)}
    except H.Refused as e:
        return {**empty, 'ok': False, 'reason': str(e), 'file': shown}
    except OSError:
        return {**empty, 'ok': False, 'reason': 'unreadable', 'file': shown}
    res = {**empty, 'ok': True, 'file': meta, 'edition': edition, **stats}
    if dry:
        return res
    want = args.get('file')
    if want is None:
        return {**res, 'ok': False, 'reason': 'not-shown', 'message': 'no file chosen: ask for the plan (dry) first, then pass the file to take'}
    if (want['name'], want['size'], want['sha256']) != (meta['name'], meta['size'], meta['sha256']):
        return {**res, 'ok': False, 'reason': 'changed', 'message': 'the file is not the one the plan showed: ask for the plan again'}
    out = os.path.join(data, DATA_REL, OUT_NAME)
    if not regen_jobs.inside(os.path.dirname(out), os.path.realpath(data)):
        return {**res, 'ok': False, 'reason': 'failed', 'message': 'unsafe path'}
    body = (json.dumps(H.check(doc), ensure_ascii=False, indent=1) + '\n').encode('utf-8')
    old = None      # the file already there comes from the data repository, so untrusted: bytes, bounded, never decoded
    if not os.path.islink(out):      # a link is never read through (a pipe behind it would hang the job); os.replace puts the file in place of the link itself
        try:
            with open(out, 'rb') as f:
                old = f.read(len(body) + 1)
        except (OSError, ValueError):
            pass
    if old != body:
        if not _put(out, body):
            return {**res, 'ok': False, 'reason': 'failed', 'message': 'the file could not be written'}
        res['written'] = True
        done = regen_jobs.commit_outputs(ctx, getattr(job, 'author', ''), [f'{DATA_REL}/{OUT_NAME}'], f':hospital: Hélistations de la liste du SIA lues ({stats["kept"]}, dont {stats["hospital"]} d\'hôpital)')
        res['commit'] = done.get('commit')
        if done.get('warning'):
            job.log('git: ' + done['warning'])
    return res


VERBS = {('helistations', 'import'): (run, check)}
