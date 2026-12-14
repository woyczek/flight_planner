"""The launcher's « helistations » set: the hospital heliports of the list of the SIA (SOG-0844, lot 1) — loaded by regen_jobs.load_verbs().

One verb, `helistations/import` { dry?: true (the default), file?: { name, size, sha256 } }, on the model of basulm/import:
  · the PDF is `data/local/upload/helistations-sia.pdf`: THE name that the launcher gives to the one document of the SIA (never a path from the page; the step that fetches it is another lot, and another decision of the host).
    A missing file is `no-file`; the size is bounded before anything is read; the PDF is read in the bounded child of tools/pdf_guard.py (never pypdf here);
  · the edition of the list is the date that the address of the document says (`tools/helistations.py`, LIST_NAME); the rows are the hospital heliports of the closed pattern (tools/helistations.py);
  · the plan (dry) shows the file and its counts without writing; the take refuses a file that is no longer the one the plan showed (name, size and sha256), writes data/helistations/fr.json and commits it in the data
    repository (ONE commit by the job, in the author's name; « Publier » pushes it, as every compiled file); the same bytes again: no commit.
Result { ok, dry, file: { name, size, sha256 } | null, edition, listed, hospital, duplicates, rejected, written, commit, reason? }; reason: 'no-file', 'too-large' (size, cap), 'unreadable', 'not-the-list', 'too-many', 'not-shown', 'changed', 'failed'.
The position is NOT in the list and not in the file: the base of AeroDB holds it (`aerodb.hospitalHeliports()` links the two). Standard library only."""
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


def check(a):
    """Argument check (→ 400 if None): { dry?: boolean (true by default), file?: { name, size, sha256 } (the file of the plan) } and nothing else."""
    if not isinstance(a, dict) or not set(a) <= {'dry', 'file'}:
        return None
    dry, f = a.get('dry', True), a.get('file')
    if not isinstance(dry, bool):
        return None
    if f is not None and (not isinstance(f, dict) or set(f) != {'name', 'size', 'sha256'} or f['name'] != H.UPLOAD_NAME or not isinstance(f['size'], int) or isinstance(f['size'], bool) or f['size'] < 0 or not isinstance(f['sha256'], str) or not SHA.fullmatch(f['sha256'])):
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
    empty = {'dry': dry, 'file': None, 'edition': None, 'listed': 0, 'hospital': 0, 'duplicates': 0, 'rejected': 0, 'written': False, 'commit': None}
    if not dry and regen_jobs.merge_pending(ctx):
        return {**empty, 'ok': False, 'reason': 'failed', 'message': 'a merge is pending in data/ (interrupted synchronisation): nothing written; "Synchronise" settles it'}
    path = os.path.join(data, 'local', 'upload', H.UPLOAD_NAME)
    try:
        st = os.lstat(path)
    except OSError:
        return {**empty, 'ok': False, 'reason': 'no-file', 'expected': H.UPLOAD_NAME}
    if os.path.islink(path) or not os.path.isfile(path):
        return {**empty, 'ok': False, 'reason': 'no-file', 'expected': H.UPLOAD_NAME}
    shown = {'name': H.UPLOAD_NAME, 'size': st.st_size}
    if st.st_size > MAX_BYTES:
        return {**empty, 'ok': False, 'reason': 'too-large', 'file': shown, 'size': st.st_size, 'cap': MAX_BYTES}
    edition = H.edition_of(H.LIST_NAME)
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
        done = regen_jobs.commit_outputs(ctx, getattr(job, 'author', ''), [f'{DATA_REL}/{OUT_NAME}'], f':hospital: Hélistations hospitalières de la liste du SIA lues ({stats["hospital"]})')
        res['commit'] = done.get('commit')
        if done.get('warning'):
            job.log('git: ' + done['warning'])
    return res


VERBS = {('helistations', 'import'): (run, check)}
