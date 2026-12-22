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
        tmp = out + '.tmp'
        try:
            os.makedirs(os.path.dirname(out), exist_ok=True)
            if os.path.lexists(tmp):
                os.remove(tmp)      # a left-over, or a link put at this name (data/helistations/ is in the shared repository): removed, never followed
            with open(tmp, 'xb') as f:      # exclusive: never opens what exists
                f.write(body)
            os.replace(tmp, out)
        except OSError:
            return {**res, 'ok': False, 'reason': 'failed', 'message': 'the file could not be written'}
        res['written'] = True
        done = regen_jobs.commit_outputs(ctx, getattr(job, 'author', ''), [f'{DATA_REL}/{OUT_NAME}'], f':hospital: Hélistations de la liste du SIA lues ({stats["kept"]}, dont {stats["hospital"]} d\'hôpital)')
        res['commit'] = done.get('commit')
        if done.get('warning'):
            job.log('git: ' + done['warning'])
    return res


VERBS = {('helistations', 'import'): (run, check)}
