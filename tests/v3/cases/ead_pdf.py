"""Area K - the ENR 3.2 PDF of a profile of a reader of the contract v1, taken through the EAD library (SOG-0772, 1 December 2026: « the manual deposit file by file is not the intended way; the EAD retrieval is already automated »).

`ead_take.take_pdf` gives the BYTES of ONE document (the `members.enr32` of the profile, searched by its exact name) to the writer of the deposit by hand (`base_upload.receive`: the same recognition by the content, the same bounds, the same writer, the same last refusal); the secret is read by the ONE function that opens a session (`_download`); the deposit by hand stays the way out of every refusal (`intake: [ead, deposit-pdf]`). The library, the documents and the geojson are INVENTED: no network, no real PDF.

Rules covered
  * K1036 the three profiles (Czech Republic, Slovakia, Italy): `intake` [ead, deposit-pdf], `members.enr32` = the name of the document of the reference table of the State, the plan (one document) known BEFORE the gesture; K1037 a document found is installed by the writer of the deposit, under the same names, one session; K1038 a document absent from the library is a said refusal and nothing is written; K1039 a document too big or that is not a PDF is refused; K1040 a refusal of the writer is said, noted as the last refusal, and nothing of the refused deposit is kept; K1041 a document that another source owns is refused (`wrong-source`) and the secret is read by ONE function, once a gesture, and is in no answer.
"""
import datetime
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from lib import ROOT, case

SECRET = ('invented-user', 'S3cretWord-invented')
LOT1 = {'anscr': ('cz', 'LK_ENR_3_2_en.pdf'), 'lps': ('sk', 'LZ_ENR_3_2_en.pdf'), 'enav': ('it', 'LI_ENR_3_2_en.pdf')}
LOT2 = {'naviair': ('dk', 'EK_ENR_3_2_en.pdf'), 'skyguide': ('ch', 'LS_ENR_3_2_en.pdf'), 'austrocontrol': ('at', 'LO_ENR_3_2_en.pdf'), 'aimbe': ('be', 'EB_ENR_3_2_en.pdf')}
NAMES = {**LOT1, **LOT2}


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)


def library(prefix, documents, fail=None):
    """A made-up EAD library, the five calls of `proc_ead.EadLibrary`, the requests noted in `Lib.calls`."""
    class Lib:
        calls = []

        def __init__(self, user, password, say=print, **kw):
            self.user, self.password, self.say = user, password, say
            Lib.calls.append(('new',))

        def open(self):
            self.say('open', self.user, self.password)      # a library that says its secret: the module must clean it
            Lib.calls.append(('open',))
            return True

        def authority(self, p):
            Lib.calls.append(('authority', p))
            return p == prefix

        def choose(self, kind, value):
            Lib.calls.append(('choose', kind, value))
            return value

        def search(self, name=None, all_pages=False):
            Lib.calls.append(('search', name))
            rows = [{'cells': [n, 'Invented title'], 'links': [(n, '/doc/' + n)], 'buttons': []} for n in documents if n.lower().startswith(name.lower())]
            return {'rows': rows, 'count': len(rows)}

        def fetch(self, row):
            Lib.calls.append(('fetch', row['links'][0][0]))
            if fail:
                raise OSError('connection failed for ' + self.user + ' with ' + self.password)
            return documents[row['links'][0][0]]
    return Lib


def _info(source, zone, unknown=False, day='20261126'):
    """An INVENTED set that the recognition would give: one airway whose direction is read, or not."""
    feature = {'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': [[14.0, 46.0], [14.0, 46.1]]}, 'properties': {'sog': 'airway', 'route': 'Z901', 'dir': None if unknown else 'FB'}}
    return {'source': source, 'zone': zone, 'name': f'{source}_{zone}_enr_{day}_20261201.geojson', 'cycle': None, 'pdf_enr': source,
            source: {'geojson': {'type': 'FeatureCollection', 'features': [feature], 'directionAudit': {'required': True}, 'amendment': '12/2026', 'routes': ['Z901'], 'skipped': {'unjoined': 0}},
                     'points': 2, 'segments': 1, 'info': {}, 'effective': f'{day[:4]}-{day[4:6]}-{day[6:]}', 'deposited': '2026-12-01', 'today': datetime.date(2026, 12, 1)}}


def _run(source, documents, info=None, fail=None):
    """The gesture on the made-up library; `(result or ('refused', code, message)), the files of data, the library, the sentences said`."""
    _tools()
    import aero_cycles  # noqa: F401  (loaded before anything is replaced)
    import base_upload
    zone, name = NAMES[source]
    lib = library(name[:2], documents, fail)
    said = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, secrets = Path(td) / 'data', Path(td) / 'secrets'
        data.mkdir()
        secrets.mkdir()
        (secrets / 'ead.json').write_text(json.dumps({'user': SECRET[0], 'password': SECRET[1]}), encoding='utf-8')
        try:
            with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}), patch('personal_use.certified', return_value=True), patch('base_upload.recognise', return_value=info if info is not None else _info(source, zone)):
                out = base_upload.ead_install(str(data), source, str(secrets), library_factory=lib, say=said.append)
        except base_upload.Refused as r:
            out = ('refused', r.code, r.message)
        files = {p.relative_to(data).as_posix(): p.read_bytes() for p in data.rglob('*') if p.is_file()}
    return out, files, lib, said


def _pdf(n=0):
    return b'%PDF-1.4 invented document ' + bytes([65 + n])


@case('K1036', 'EAD PDF, SOG-0772 (1): the profiles of the Czech Republic, Slovakia and Italy take the EAD FIRST and keep the deposit by hand (`intake` [ead, deposit-pdf]); their `members.enr32` is the document of the reference table of the State; the plan — ONE document, its name — is known BEFORE the gesture, asking nothing of the EAD; the hand stays « only » (no automatic taking in « Mettre à jour »)',
      'K', static=True, tags=('ead-pdf',),
      rule='SOG-0772 (the relay, 1 Dec 2026): « les profils anscr, lps et enav passent à intake: [ead, deposit-pdf], members.enr32 = le nom de l\'atlas ; le nombre de documents est dit avant le geste »')
def k1036(c):
    _tools()
    import base_upload
    from aip import sources
    P = sources.load()
    refs = json.loads((ROOT / 'frame' / 'aerodb' / 'source_references.json').read_text(encoding='utf-8'))['states']
    got = {}
    for sid, (zone, name) in LOT1.items():
        p = P[sid]
        plan = base_upload.ead_plan(sid)
        got[sid] = (p['intake'], p.get('members'), name in {d['name'] for d in refs[zone]['documents']}, plan, sources.hand_of(p['intake']))
    c.eq(got, {sid: (['ead', 'deposit-pdf'], {'enr32': name}, True, {'source': sid, 'zone': zone, 'n': 1, 'documents': [name]}, 'only') for sid, (zone, name) in LOT1.items()},
         'EAD first, the deposit by hand as the way out; ONE document, the ENR 3.2, the one of the reference table; the plan says it before the gesture; the hand stays « only »', what='profiles')
    refused = []
    for sid in ('fintraffic', 'lvnl', 'eans', 'sloveniacontrol', 'navpt'):
        try:
            base_upload.ead_plan(sid)
            refused.append('accepted')
        except base_upload.Refused as r:
            refused.append(r.code)
    c.eq(refused, ['not-ead'] * 5, 'a source whose profile does not take the EAD (Finland: a collection by route; the packages of the Netherlands, Estonia and Slovenia; Portugal: its html pages) is refused (`not-ead`): nothing is taken by the EAD for it', what='others')


@case('K1037', 'EAD PDF, SOG-0772 (2): the document found is given as BYTES to the writer of the deposit by hand — the same recognition, the same writer, the same names (`<source>-<zone>-<sha256>.pdf`) — in ONE session of the library, ONE document searched by its exact name, and says `via: ead`, `documents: 1`',
      'K', static=True, tags=('ead-pdf',),
      rule='SOG-0772 (the relay, 1 Dec 2026): « UN document cherché par son nom exact, PDF ≤ 32 Mo, posé comme un dépôt (même nom, mêmes bornes, recognise → _write_pdf_enr) »')
def k1037(c):
    import hashlib
    for sid, (zone, name) in LOT1.items():
        body = _pdf(1)
        out, files, lib, said = _run(sid, {name: body, 'XX_ENR_3_2_en.pdf': _pdf(2)})
        sha = hashlib.sha256(body).hexdigest()
        set_name = f'sia/zones/{zone}/{sid}_{zone}_enr_20261126_20261201.geojson'
        c.eq((out.get('ok'), out.get('via'), out.get('documents'), out.get('source'), sorted(k for k in files if k.startswith('local/upload')), set_name in files, lib.calls),
             (True, 'ead', 1, sid, [f'local/upload/{sid}-{zone}-{sha}.pdf'], True, [('new',), ('open',), ('authority', name[:2]), ('choose', 'type', 'AIP'), ('choose', 'part', 'ENR'), ('search', name[:-4]), ('fetch', name)]),
             f'{sid}: one session, the document by its exact name, the original kept under the name of the deposit, the set written by the writer of the deposit', what=sid)


@case('K1038', 'EAD PDF, SOG-0772 (3): a document that the library does not have, or twice, is a SAID refusal (`missing-or-ambiguous-documents`), never guessed (another document of the same State is not taken), and nothing of the document is written (only the stamp of the cycle of a session that was tried, SOG-0825) — the deposit by hand stays',
      'K', static=True, tags=('ead-pdf',),
      rule='SOG-0772 (the relay): « un document absent de la bibliothèque est un refus dit, jamais deviné ; le dépôt à la main reste »')
def k1038(c):
    out, files, lib, said = _run('anscr', {'LK_ENR_3_3_en.pdf': _pdf(3), 'LK_ENR_3_2_en_old.pdf': _pdf(4)})
    c.eq((out[:2], sorted(files), [x for x in lib.calls if x[0] == 'fetch']), (('refused', 'missing-or-ambiguous-documents'), ['local/ead/anscr.json'], []), 'no document of that exact name: refused, no fetch, nothing written but the stamp of the cycle', what='absent')
    out, files, lib, said = _run('anscr', {'LK_ENR_3_2_en.pdf': _pdf(3)}, fail=True)
    c.eq((out[:2], any(SECRET[1] in str(x) or SECRET[0] in str(x) for x in (out, said)), sorted(files)), (('refused', 'failed'), False, ['local/ead/anscr.json']), 'a library that fails says its secret: the answer and the sentences are cleaned of it', what='failure')


@case('K1039', 'EAD PDF, SOG-0772 (4): a document above 32 MiB, or that is not a PDF, is refused (`document-unavailable-or-invalid`) before anything is written',
      'K', static=True, tags=('ead-pdf',),
      rule='SOG-0772 (the relay): « PDF ≤ 32 Mo, mêmes bornes que le dépôt »')
def k1039(c):
    big, not_pdf = b'%PDF-1.4 ' + b'x' * (32 * 1024 * 1024 + 1), b'<html>login page</html>'
    got = []
    for body in (big, not_pdf, b''):
        out, files, lib, said = _run('lps', {'LZ_ENR_3_2_en.pdf': body})
        got.append((out[:2], sorted(files)))
    c.eq(got, [(('refused', 'document-unavailable-or-invalid'), ['local/ead/lps.json'])] * 3, 'too big, not a PDF, empty: refused, nothing written but the stamp of the cycle (SOG-0825)', what='bounds')


@case('K1040', 'EAD PDF, SOG-0772 (5): a refusal of the writer (a direction that is not read) is SAID with its code, noted as the last refusal of the source, and nothing of the refused deposit is kept (the copy laid down by this gesture is erased, no set is installed)',
      'K', static=True, tags=('ead-pdf',),
      rule='SOG-0772 (the relay) and SOG-0766 (what nothing re-reads is not kept; the last refusal): « refus de l\'écrivain » is one of the cases of the lot')
def k1040(c):
    _tools()
    import refusals
    body = _pdf(5)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, secrets = Path(td) / 'data', Path(td) / 'secrets'
        data.mkdir()
        secrets.mkdir()
        (secrets / 'ead.json').write_text(json.dumps({'user': SECRET[0], 'password': SECRET[1]}), encoding='utf-8')
        import base_upload
        lib = library('LI', {'LI_ENR_3_2_en.pdf': body})
        try:
            with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}), patch('personal_use.certified', return_value=True), patch('base_upload.recognise', return_value=_info('enav', 'it', unknown=True)):
                out = base_upload.ead_install(str(data), 'enav', str(secrets), library_factory=lib)
        except base_upload.Refused as r:
            out = ('refused', r.code)
        files = sorted(p.relative_to(data).as_posix() for p in data.rglob('*') if p.is_file())
        last = refusals.read(str(data), 'enav')
    c.eq((out, [f for f in files if f.startswith('local/upload') or f.startswith('sia')], last['code'], last['family'], last['edition']), (('refused', 'unread-direction'), [], 'unread-direction', 'reader', '2026-11-26'),
         'the refusal is said with its code, the copy and the set are not kept, the last refusal of the source says the code, its family and the edition', what='writer refusal')


@case('K1041', 'EAD PDF, SOG-0772 (6): a document that ANOTHER source owns is refused (`wrong-source`) and nothing is installed; and the secret is read by ONE function, ONCE a gesture, and is in no answer',
      'K', static=True, tags=('ead-pdf',),
      rule='SOG-0772 (the relay): « une seule fonction lit le secret » (as K769 / the EAD lot D): `ead_take._download` is the one reader, `take` and `take_pdf` go through it')
def k1041(c):
    _tools()
    out, files, lib, said = _run('anscr', {'LK_ENR_3_2_en.pdf': _pdf(6)}, info=_info('lps', 'sk'))
    c.eq((out[:2], [f for f in files if f.startswith('sia')]), (('refused', 'wrong-source'), []), 'the content says another source: refused, no set', what='wrong source')
    import regen_jobs
    from aip import ead_take
    calls = []
    real = regen_jobs._ead_credentials
    with patch('regen_jobs._ead_credentials', side_effect=lambda f: (calls.append(f), real(f))[1]):
        out, files, lib, said = _run('anscr', {'LK_ENR_3_2_en.pdf': _pdf(7)})
    c.eq((out.get('ok'), len(calls), SECRET[1] in json.dumps(out, default=str) or SECRET[1] in ' '.join(map(str, said)), SECRET[0] in json.dumps(out, default=str)), (True, 1, False, False), 'the secret is read once for the gesture and is in no answer and no sentence said', what='one reading')
    text = Path(ead_take.__file__).read_text(encoding='utf-8')
    c.eq((len(re.findall(r'_ead_credentials\(', text)), 'ead.json' in text, 'secrets_folder' in text), (1, False, True), 'the module has ONE call of the function that reads the secret, and no other way to the folder of secrets', what='source')


@case('K1042', 'EAD PDF, SOG-0772 lot 2 (1): the profiles of Denmark (naviair), Switzerland (skyguide), Austria (austrocontrol) and Belgium (aimbe) take the EAD FIRST and keep the deposit by hand (`intake` [ead, deposit-pdf]); `members.enr32` is the document of the reference table of the State; the plan (ONE document) is known BEFORE the gesture; the hand stays « only »',
      'K', static=True, tags=('ead-pdf',),
      rule='SOG-0772 (the relay, 1 Dec 2026, lot 2): « naviair EK_ENR_3_2_en.pdf, skyguide LS_…, austrocontrol LO_…, aimbe seulement si son lecteur passe par le chemin du dépôt PDF que take_pdf alimente » (it does: `receive` recognises the Belgian PDF by its title)')
def k1042(c):
    _tools()
    import base_upload
    from aip import sources
    P = sources.load()
    refs = json.loads((ROOT / 'frame' / 'aerodb' / 'source_references.json').read_text(encoding='utf-8'))['states']
    got = {}
    for sid, (zone, name) in LOT2.items():
        p = P[sid]
        got[sid] = (p['intake'], p.get('members'), name in {d['name'] for d in refs[zone]['documents']}, base_upload.ead_plan(sid), sources.hand_of(p['intake']))
    c.eq(got, {sid: (['ead', 'deposit-pdf'], {'enr32': name}, True, {'source': sid, 'zone': zone, 'n': 1, 'documents': [name]}, 'only') for sid, (zone, name) in LOT2.items()},
         'EAD first, the deposit by hand as the way out; ONE document, the ENR 3.2, the one of the reference table; the plan says it before the gesture; the hand stays « only »', what='profiles')


@case('K1043', 'EAD PDF, SOG-0772 lot 2 (2): the gesture on a made-up library installs the set of each of the four sources through the writer of the deposit by hand (the Belgian one included: its reader recognises the PDF by its title in `receive`), one session, the document by its exact name, `via: ead`, `documents: 1`; a document of another source is refused',
      'K', static=True, tags=('ead-pdf',),
      rule='SOG-0772 (the relay, lot 2): the same path as lot 1, for the readers of the contract v1 and for the Belgian reader (legacy, recognised by `_aim_be`)')
def k1043(c):
    import hashlib
    for sid, (zone, name) in LOT2.items():
        body = _pdf(2)
        info = _info(sid, zone)
        if sid == 'aimbe':
            info.pop('pdf_enr')      # the Belgian recognition has no `pdf_enr`: `receive` takes its branch `aimbe`
        out, files, lib, said = _run(sid, {name: body, 'XX_ENR_3_2_en.pdf': _pdf(3)}, info=info)
        sets = sorted(k for k in files if k.startswith(f'sia/zones/{zone}/'))
        c.eq((out.get('ok'), out.get('via'), out.get('documents'), out.get('source'), len(sets), [x for x in lib.calls if x[0] in ('new', 'search', 'fetch')]),
             (True, 'ead', 1, sid, 1, [('new',), ('search', name[:-4]), ('fetch', name)]), f'{sid}: installed through the writer of the deposit, one session, the document by its exact name', what=sid)
        other, files2, lib2, said2 = _run(sid, {name: body}, info=_info('lps' if sid != 'lps' else 'anscr', 'sk'))
        c.eq((other[:2], [f for f in files2 if f.startswith('sia')]), (('refused', 'wrong-source'), []), f'{sid}: a document that another source owns is refused', what=sid + ' wrong source')
